"""Offline tests for Phase 2 Feature 6: tickets, refunds and staff desk."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from langchain_core.messages import SystemMessage

from copilot.store import Store
from copilot.tickets import (
    MOVES,
    REASONS,
    STATUSES,
    TicketDesk,
    approve_refund_ticket,
    detect_handover,
    reject_refund_ticket,
    request_refund,
    safe_triage,
)
from tests.fakes import FakeChatModel

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
TODAY = "2026-12-21"


def _store(db_path: Path | None = None) -> Store:
    """Return a store with the given store date and optional SQLite file."""
    return Store(
        data_dir=str(DATA_DIR),
        today=TODAY,
        db_path=str(db_path) if db_path is not None else None,
    )


def test_T1_tickets_and_refunds_persist(tmp_path: Path) -> None:
    """A new desk with the same SQLite file loads both tickets and refunds."""
    db = tmp_path / "quickbasket.db"
    desk = TicketDesk(db_path=str(db))
    desk.create("C-101", "not_found", "Need help", order_id="QB-1001")
    store = _store(db)
    paid = request_refund(store, desk, "C-101", "QB-1001", "F-102", "damaged")
    assert paid["result"] == "paid"

    reloaded_desk = TicketDesk(db_path=str(db))
    reloaded_store = _store(db)

    assert len(reloaded_desk.for_customer("C-101")) == 1
    assert any(item["refund_id"] == paid["refund_id"] for item in reloaded_store.list_refunds())


def test_T2_full_ticket_fields_and_masked_chat_summary() -> None:
    """A ticket carries all T2 fields and masks personal data in the chat summary."""
    desk = TicketDesk()
    result = desk.create(
        "C-101",
        "not_found",
        "Where is my refund?",
        order_id="QB-1001",
        chat_summary="Call 0300-1234567 about CNIC 42101-1234567-1",
    )

    ticket = desk.get(result["ticket_id"])
    assert ticket["ticket_id"].startswith("T-")
    assert ticket["customer_id"] == "C-101"
    assert ticket["status"] == "open"
    assert "[PHONE]" in ticket["chat_summary"]
    assert "[CNIC]" in ticket["chat_summary"]
    assert len(ticket["chat_summary"]) <= 500
    assert ticket["staff_reply"] == ""
    assert ticket["internal_note"] == ""
    assert ticket["created_at"] and ticket["updated_at"]


def test_T2_summary_bounds_1_200_201() -> None:
    """Summaries of 1 and 200 characters are accepted; 201 is refused."""
    desk = TicketDesk()

    assert desk.create("C-101", "not_found", "x")["ok"] is True
    assert desk.create("C-101", "not_found", "y" * 200)["ok"] is True
    refused = desk.create("C-101", "not_found", "z" * 201)

    assert refused["ok"] is False
    assert "ticket_id" not in refused


def test_T3_status_moves_and_closed_is_final() -> None:
    """Only T3 transitions are allowed and closed is final."""
    desk = TicketDesk()
    ticket_id = desk.create("C-101", "not_found", "Help")["ticket_id"]

    assert set(MOVES["open"]) == {"in_progress", "waiting_on_customer", "resolved"}
    assert desk.set_status(ticket_id, "in_progress")["ok"] is True
    assert desk.set_status(ticket_id, "resolved")["ok"] is True
    assert desk.set_status(ticket_id, "closed")["ok"] is True
    assert desk.set_status(ticket_id, "open")["ok"] is False
    assert desk.get(ticket_id)["status"] == "closed"
    assert set(STATUSES) == {
        "open", "in_progress", "waiting_on_customer", "resolved", "closed"
    }


def test_T4_reasons_and_priorities() -> None:
    """Every handover reason maps to its contracted default priority."""
    desk = TicketDesk()
    for reason, priority in REASONS.items():
        ticket_id = desk.create("C-101", reason, f"Reason {reason}")["ticket_id"]
        assert desk.get(ticket_id)["priority"] == priority


def test_T4_safety_beats_other_reasons() -> None:
    """Shock and smoke is a safety handover with urgent priority."""
    assert detect_handover("The kettle gave a shock and smoke came out") == "safety"
    desk = TicketDesk()
    ticket_id = desk.create(
        "C-101", "safety", "Shock and smoke", priority="low"
    )["ticket_id"]
    assert desk.get(ticket_id)["priority"] == "urgent"


def test_T5_human_phrases_any_case_and_spacing() -> None:
    """Human-request phrases match with any capitals and extra spaces."""
    assert detect_handover("I want to TALK   to a real PERSON") == "asked_for_human"
    assert detect_handover("BANDAY   SE BAAT karna hai") == "asked_for_human"
    assert detect_handover("Where is my order?") is None


def test_T6_triage_priority_and_failure_fallback() -> None:
    """Triage supplies fields; a broken triage keeps the reason's defaults."""
    desk = TicketDesk()
    low = desk.create(
        "C-101", "not_found", "Need help", category="refund", priority="high"
    )["ticket_id"]
    assert desk.get(low)["priority"] == "high"
    assert desk.get(low)["category"] == "refund"

    class BrokenModel:
        def with_structured_output(self, schema: Any) -> Any:
            raise RuntimeError("triage down")

    fallback = safe_triage("Need help", BrokenModel(), "chat_flagged")
    assert fallback["priority"] == REASONS["chat_flagged"]
    assert fallback["category"] == "other"


def test_T7_one_open_ticket_per_issue() -> None:
    """A second handover about the same issue adds a note to the open ticket."""
    desk = TicketDesk()
    first = desk.create("C-101", "not_found", "First", order_id="QB-1001")
    second = desk.create("C-101", "not_found", "Second", order_id="QB-1001")

    assert first["ticket_id"] == second["ticket_id"]
    assert second["existing"] is True
    assert "Second" in desk.get(first["ticket_id"])["internal_note"]

    other = desk.create("C-101", "asked_for_human", "Person please")
    assert other["ticket_id"] != first["ticket_id"]
    assert other["existing"] is False


def test_T8_a_small_refund_paid() -> None:
    """A Rs 520 eligible refund is paid at once with a refund number."""
    store = _store()
    desk = TicketDesk()

    result = request_refund(store, desk, "C-101", "QB-1001", "F-102", "damaged")

    assert result["result"] == "paid"
    assert result["refund_id"].startswith("RF-")
    assert result["amount"] == 520
    assert desk.for_customer("C-101") == []


def test_T8_b_large_refund_becomes_ticket() -> None:
    """A Rs 6,500 eligible refund creates a high refund ticket and pays nothing."""
    store = _store()
    desk = TicketDesk()

    result = request_refund(store, desk, "C-103", "QB-1003", "E-401", "not_working")

    assert result["result"] == "ticket"
    assert result["amount"] == 6500
    ticket = desk.get(result["ticket_id"])
    assert ticket["reason"] == "refund_review"
    assert ticket["priority"] == "high"
    assert ticket["sku"] == "E-401"
    assert store.list_refunds() == []


def test_T8_c_approval_rechecks_rules(tmp_path: Path) -> None:
    """A refund ticket whose item is no longer eligible is not paid on approval."""
    db = tmp_path / "quickbasket.db"
    store = _store(db)
    desk = TicketDesk(db_path=str(db))
    ticket_id = desk.create(
        "C-101", "refund_review", "Refund", order_id="QB-1001",
        refund={"sku": "F-102", "amount": 520, "refund_reason": "damaged"},
    )["ticket_id"]
    store.issue_refund("QB-1001", "F-102", "damaged")

    result = approve_refund_ticket(desk, store, ticket_id)

    assert result["ok"] is False
    assert desk.get(ticket_id)["status"] == "open"


def test_X3_one_refund_per_line_after_restart(tmp_path: Path) -> None:
    """A refunded line stays refunded after the store is rebuilt."""
    db = tmp_path / "quickbasket.db"
    store = _store(db)
    desk = TicketDesk(db_path=str(db))
    first = request_refund(store, desk, "C-101", "QB-1001", "F-102", "damaged")
    assert first["result"] == "paid"

    second = request_refund(_store(db), desk, "C-101", "QB-1001", "F-102", "damaged")

    assert second["result"] == "refused"
    assert "already refunded" in second["message"]


def test_T10_customer_sees_only_own_public_fields() -> None:
    """Tickets never expose another customer or the internal note."""
    desk = TicketDesk()
    desk.create("C-101", "not_found", "Mine", order_id="QB-1001")
    desk.create("C-103", "refund", "Theirs", order_id="QB-1003")
    desk.add_note(desk.for_customer("C-101")[0]["ticket_id"], "secret note")

    visible = desk.for_customer("C-101")

    assert len(visible) == 1
    assert visible[0]["summary"] == "Mine"
    assert set(visible[0]) == {"ticket_id", "status", "summary", "order_id", "staff_reply"}


def test_T11_open_tickets_order_and_staff_actions() -> None:
    """Open tickets sort urgent first then oldest, and staff reply changes status."""
    desk = TicketDesk()
    normal = desk.create("C-101", "not_found", "Normal")["ticket_id"]
    urgent = desk.create("C-105", "safety", "Urgent")["ticket_id"]
    desk.add_note(normal, "first note")

    ordered = [item["ticket_id"] for item in desk.open_tickets()]
    assert ordered[0] == urgent

    desk.reply(urgent, "We are on it")
    assert desk.get(urgent)["status"] == "waiting_on_customer"
    assert desk.get(urgent)["staff_reply"] == "We are on it"
    assert desk.set_status(urgent, "closed")["ok"] is False


def test_T11_reject_refund_ticket_writes_staff_reply() -> None:
    """Rejecting a refund ticket saves the reason and resolves it."""
    desk = TicketDesk()
    ticket_id = desk.create("C-103", "refund_review", "Refund", order_id="QB-1003")["ticket_id"]

    reject_refund_ticket(desk, ticket_id, "Not eligible")

    assert desk.get(ticket_id)["status"] == "resolved"
    assert "Not eligible" in desk.get(ticket_id)["staff_reply"]


def test_T12_new_log_events(tmp_path: Path, monkeypatch: Any) -> None:
    """Ticket and refund events are logged with the customer ID."""
    import copilot.tickets as tickets_module

    log = tmp_path / "tickets.jsonl"
    monkeypatch.setattr(tickets_module, "LOG_PATH", str(log))
    desk = TicketDesk()
    store = _store()
    ticket_id = desk.create("C-101", "not_found", "Help", order_id="QB-1001")["ticket_id"]
    desk.set_status(ticket_id, "in_progress")
    request_refund(store, desk, "C-101", "QB-1001", "F-102", "damaged")

    events = [json.loads(line)["event"] for line in log.read_text(encoding="utf-8").splitlines()]
    lines = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    assert {"ticket_created", "ticket_updated", "refund_paid"}.issubset(events)
    assert all(line.get("customer_id") == "C-101" for line in lines)


def test_T13_customer_cannot_approve_or_change_status(tmp_path: Path) -> None:
    """The customer API exposes no approval or status-change route."""
    from fastapi.testclient import TestClient

    from copilot.api import create_app
    from copilot.customer_agent import load_customers

    client = TestClient(
        create_app(
            model=FakeChatModel(script=["Hello"]),
            store=_store(),
            desk=TicketDesk(),
            customers=load_customers(str(DATA_DIR / "customers.json")),
            log_path=str(tmp_path / "tickets.jsonl"),
        )
    )

    assert client.post("/api/tickets/T-0001/approve").status_code in (404, 405)
    assert client.patch("/api/tickets/T-0001").status_code in (404, 405)
