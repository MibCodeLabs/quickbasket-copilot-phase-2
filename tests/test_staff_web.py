"""Offline tests for Phase 2 bonus 2: staff web page (SW1–SW6)."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

import copilot.cli as cli
from copilot.api import create_app
from copilot.customer_agent import load_customers
from copilot.store import Store
from copilot.tickets import TicketDesk, approve_refund_ticket, reject_refund_ticket

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
TODAY = "2026-12-21"
CUSTOMERS = load_customers(str(DATA_DIR / "customers.json"))


def _client(
    tmp_path: Path,
    *,
    password: str = "staff-secret",
    desk: TicketDesk | None = None,
    store: Store | None = None,
) -> TestClient:
    """Build an app with a controlled staff password and temp SQLite/log files."""
    db = tmp_path / "staff.db"
    return TestClient(
        create_app(
            model=None,
            store=store or Store(db_path=str(db), today=TODAY),
            desk=desk or TicketDesk(db_path=str(db)),
            customers=CUSTOMERS,
            log_path=str(tmp_path / "staff.jsonl"),
            staff_password=password,
        )
    )


def _staff_token(client: TestClient, password: str = "staff-secret") -> str:
    """Log in as staff and return the token."""
    response = client.post("/api/staff/login", json={"password": password})
    assert response.status_code == 200
    return response.json()["token"]


def _staff_headers(client: TestClient) -> dict[str, str]:
    """Build an Authorization header for staff endpoints."""
    return {"Authorization": f"Bearer {_staff_token(client)}"}


def test_SW1_staff_login_and_wrong_password(tmp_path: Path) -> None:
    """The configured staff password yields a random token; wrong password gets 401."""
    client = _client(tmp_path)

    wrong = client.post("/api/staff/login", json={"password": "nope"})
    right = client.post("/api/staff/login", json={"password": "staff-secret"})

    assert wrong.status_code == 401
    assert wrong.json() == {"detail": "Wrong staff password."}
    assert right.status_code == 200
    assert len(right.json()["token"]) >= 20


def test_SW1_unset_password_disables_login(tmp_path: Path) -> None:
    """An empty staff password disables staff login with a clear message."""
    client = _client(tmp_path, password="")

    response = client.post("/api/staff/login", json={"password": ""})

    assert response.status_code == 503
    assert "not configured" in response.json()["detail"].lower()


def test_SW2_customer_token_rejected(tmp_path: Path) -> None:
    """Customer tokens never authenticate staff endpoints."""
    client = _client(tmp_path)
    login = client.post("/api/login", json={"customer_id": "C-101", "last4": "4567"})
    customer_headers = {"Authorization": f"Bearer {login.json()['token']}"}

    denied = client.get("/api/staff/tickets", headers=customer_headers)
    allowed = client.get("/api/staff/tickets", headers=_staff_headers(client))

    assert denied.status_code == 401
    assert allowed.status_code == 200


def test_SW3_tickets_and_overdue_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Default list keeps T11 order; overdue view shows overdue tickets first."""
    desk = TicketDesk(db_path=str(tmp_path / "staff.db"))
    desk.create("C-101", "not_found", "Old normal", priority="normal", created_at="2026-12-20T10:00:00")
    desk.create("C-105", "safety", "Fresh urgent", priority="urgent", created_at="2026-12-22T23:00:00")
    # Freeze the clock relative to the fixed fixtures so the test never goes stale.
    monkeypatch.setattr(
        desk,
        "overdue_tickets",
        lambda now=None: TicketDesk.overdue_tickets(desk, now=datetime(2026, 12, 22, 23, 30)),
    )
    client = _client(tmp_path, desk=desk)
    headers = _staff_headers(client)

    default = client.get("/api/staff/tickets", headers=headers).json()["tickets"]
    overdue = client.get("/api/staff/tickets?overdue=1", headers=headers).json()["tickets"]

    assert [t["summary"] for t in default] == ["Fresh urgent", "Old normal"]
    assert [t["summary"] for t in overdue] == ["Old normal"]
    assert "due_at" in overdue[0]


def test_SW4_ticket_detail_reply_and_status(tmp_path: Path) -> None:
    """Staff can see all T2 fields, reply, and move status only along T3."""
    desk = TicketDesk(db_path=str(tmp_path / "staff.db"))
    ticket_id = desk.create("C-101", "not_found", "Help", order_id="QB-1001")["ticket_id"]
    desk.add_note(ticket_id, "internal only")
    client = _client(tmp_path, desk=desk)
    headers = _staff_headers(client)

    detail = client.get(f"/api/staff/ticket/{ticket_id}", headers=headers).json()
    assert detail["internal_note"] == "internal only"
    assert detail["customer_id"] == "C-101"

    assert client.post(
        "/api/staff/reply", headers=headers, json={"ticket_id": ticket_id, "text": "On it"}
    ).status_code == 200
    after_reply = desk.get(ticket_id)
    assert after_reply["staff_reply"] == "On it"
    assert after_reply["status"] == "waiting_on_customer"

    assert desk.set_status(ticket_id, "resolved")["ok"] is True
    assert desk.set_status(ticket_id, "closed")["ok"] is True
    refused = client.post(
        "/api/staff/status", headers=headers, json={"ticket_id": ticket_id, "status": "open"}
    ).json()
    assert refused["ok"] is False
    assert desk.get(ticket_id)["status"] == "closed"


def test_SW5_approve_rechecks_and_pays(tmp_path: Path) -> None:
    """Approving an eligible refund ticket pays through store.issue_refund."""
    db = tmp_path / "staff.db"
    store = Store(db_path=str(db), today=TODAY)
    desk = TicketDesk(db_path=str(db))
    ticket_id = desk.create(
        "C-103",
        "refund_review",
        "Refund kettle",
        order_id="QB-1003",
        refund={"sku": "E-401", "amount": 6500, "refund_reason": "not_working"},
    )["ticket_id"]
    client = _client(tmp_path, desk=desk, store=store)
    headers = _staff_headers(client)

    outcome = client.post("/api/staff/approve", headers=headers, json={"ticket_id": ticket_id}).json()

    assert outcome["ok"] is True
    assert outcome["amount"] == 6500
    assert outcome["refund_id"].startswith("RF-")
    assert desk.get(ticket_id)["status"] == "resolved"
    assert len(store.list_refunds()) == 1


def test_SW5_approve_refuses_when_no_longer_eligible(tmp_path: Path) -> None:
    """An already refunded line is never paid twice on approval."""
    db = tmp_path / "staff.db"
    store = Store(db_path=str(db), today=TODAY)
    desk = TicketDesk(db_path=str(db))
    ticket_id = desk.create(
        "C-101",
        "refund_review",
        "Refund milk",
        order_id="QB-1001",
        refund={"sku": "F-102", "amount": 520, "refund_reason": "damaged"},
    )["ticket_id"]
    store.issue_refund("QB-1001", "F-102", "damaged")

    outcome = approve_refund_ticket(desk, store, ticket_id)

    assert outcome["ok"] is False
    assert desk.get(ticket_id)["status"] == "open"
    assert len(store.list_refunds()) == 1


def test_SW5_reject_writes_reply(tmp_path: Path) -> None:
    """Rejecting saves the reason and resolves; an empty reason is refused."""
    desk = TicketDesk(db_path=str(tmp_path / "staff.db"))
    ticket_id = desk.create("C-103", "refund_review", "Refund", order_id="QB-1003")["ticket_id"]
    client = _client(tmp_path, desk=desk)
    headers = _staff_headers(client)

    empty = client.post(
        "/api/staff/reject", headers=headers, json={"ticket_id": ticket_id, "reason": "   "}
    ).json()
    done = client.post(
        "/api/staff/reject", headers=headers, json={"ticket_id": ticket_id, "reason": "Not eligible"}
    ).json()

    assert empty["ok"] is False
    assert done["ok"] is True
    assert "Not eligible" in desk.get(ticket_id)["staff_reply"]
    assert desk.get(ticket_id)["status"] == "resolved"


def test_SW6_terminal_commands_share_db(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    """Terminal staff commands see tickets created through the web endpoints."""
    db = tmp_path / "staff.db"
    desk = TicketDesk(db_path=str(db))
    ticket_id = desk.create("C-101", "not_found", "From web")["ticket_id"]
    client = _client(tmp_path, desk=desk)
    headers = _staff_headers(client)

    assert client.get(f"/api/staff/ticket/{ticket_id}", headers=headers).status_code == 200

    monkeypatch.setattr(cli, "_db_path", lambda: str(db))
    cli.main(["staff", "ticket", ticket_id])
    output = capsys.readouterr().out
    assert json.loads(output)["summary"] == "From web"
