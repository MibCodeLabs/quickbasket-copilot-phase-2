"""Offline tests for the Phase 2 customer API (A1, A2, A8–A12 and limits)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from copilot.api import create_app
from copilot.customer_agent import load_customers
from copilot.store import Store
from tests.fakes import FakeChatModel, FakeHelpSearch, FakeTicketDesk

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
TODAY = "2026-12-21"
ORIGIN = "http://localhost:3000"


def _client(
    tmp_path: Path,
    model: FakeChatModel,
    *,
    desk: FakeTicketDesk | None = None,
    search: FakeHelpSearch | None = None,
    max_messages: int | None = None,
) -> TestClient:
    """Build a customer API client with fake dependencies and a temp log."""
    customers = load_customers(str(DATA_DIR / "customers.json"))
    return TestClient(
        create_app(
            model=model,
            store=Store(data_dir=str(DATA_DIR), today=TODAY),
            desk=desk or FakeTicketDesk(),
            search=search or FakeHelpSearch(),
            customers=customers,
            log_path=str(tmp_path / "phase2.jsonl"),
            frontend_origin=ORIGIN,
            max_messages=max_messages,
        )
    )


def _token(client: TestClient, customer_id: str = "C-101", last4: str = "4567") -> str:
    """Log in and return the session token."""
    response = client.post(
        "/api/login", json={"customer_id": customer_id, "last4": last4}
    )
    assert response.status_code == 200
    return response.json()["token"]


def _auth(token: str) -> dict[str, str]:
    """Build an Authorization header."""
    return {"Authorization": f"Bearer {token}"}


def test_A1_a_login_returns_token_customer_and_name(tmp_path: Path) -> None:
    """A real customer ID and the correct last four digits log in."""
    client = _client(tmp_path, FakeChatModel(script=["Hello"]))

    response = client.post("/api/login", json={"customer_id": "C-101", "last4": "4567"})

    assert response.status_code == 200
    data = response.json()
    assert data["customer_id"] == "C-101"
    assert data["name"] == "Ayesha Siddiqui"
    assert data["token"]


def test_A1_b_wrong_id_and_digits_share_message(tmp_path: Path) -> None:
    """Wrong digits and an unknown ID give the same 401 detail."""
    client = _client(tmp_path, FakeChatModel(script=["Hello"]))

    wrong_digits = client.post("/api/login", json={"customer_id": "C-101", "last4": "0000"})
    unknown_id = client.post("/api/login", json={"customer_id": "C-999", "last4": "0000"})

    assert wrong_digits.status_code == unknown_id.status_code == 401
    assert wrong_digits.json() == unknown_id.json() == {
        "detail": "Wrong customer ID or digits."
    }


def test_A2_a_logout_invalidates_the_token(tmp_path: Path) -> None:
    """A logged-out token cannot be used for chat."""
    client = _client(tmp_path, FakeChatModel(script=["Hello"]))
    token = _token(client)

    logout = client.post("/api/logout", headers=_auth(token))
    chat = client.post(
        "/api/chat",
        headers=_auth(token),
        json={"chat_id": "chat-1", "message": "Hello"},
    )

    assert logout.json() == {"ok": True}
    assert chat.status_code == 401


def test_A2_b_chat_without_token_is_401(tmp_path: Path) -> None:
    """No token means 401 without running the assistant."""
    client = _client(tmp_path, FakeChatModel(script=["Hello"]))

    response = client.post(
        "/api/chat", json={"chat_id": "chat-1", "message": "Hello"}
    )

    assert response.status_code == 401


def test_A8_health_endpoint(tmp_path: Path) -> None:
    """The health check is public and reports ok."""
    client = _client(tmp_path, FakeChatModel(script=["Hello"]))

    assert client.get("/api/health").json() == {"status": "ok"}


def test_A9_chat_reply_shape_with_ticket(tmp_path: Path) -> None:
    """A chat reply carries sources and a created ticket with status."""
    model = FakeChatModel(
        script=[
            {
                "tool": "create_ticket",
                "args": {"summary": "Need help", "reason": "not_found", "order_id": None},
            },
            "I created a ticket.",
        ]
    )
    client = _client(tmp_path, model)
    token = _token(client)

    response = client.post(
        "/api/chat",
        headers=_auth(token),
        json={"chat_id": "chat-1", "message": "Do you have a shop in Lahore?"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["chat_id"] == "chat-1"
    assert isinstance(data["sources"], list)
    assert data["ticket"]["ticket_id"] == "T-0001"
    assert data["ticket"]["status"] == "open"
    assert data["reply"].strip().endswith("Our team replies within 24 hours.")


def test_A10_cors_blocks_other_origins(tmp_path: Path) -> None:
    """Only the configured frontend origin may call the API from a browser."""
    client = _client(tmp_path, FakeChatModel(script=["Hello", "Hello"]))
    token = _token(client)

    blocked = client.post(
        "/api/chat",
        headers={**_auth(token), "Origin": "http://evil.test"},
        json={"chat_id": "chat-1", "message": "Hello"},
    )
    allowed = client.post(
        "/api/chat",
        headers={"Origin": ORIGIN},
        json={"chat_id": "chat-1", "message": "Hello"},
    )

    assert "access-control-allow-origin" not in blocked.headers
    assert allowed.headers.get("access-control-allow-origin") == ORIGIN
    assert allowed.status_code == 401


def test_A11_help_failure_gives_apology_not_crash(tmp_path: Path) -> None:
    """A broken help centre returns an apology and a ticket offer, not a 500."""
    model = FakeChatModel(
        script=[
            {"tool": "search_help", "args": {"query": "refund"}},
            "Sorry, I cannot reach the help centre. I can create a ticket for our staff.",
        ]
    )
    client = _client(tmp_path, model, search=FakeHelpSearch(error="help down"))
    token = _token(client)

    response = client.post(
        "/api/chat",
        headers=_auth(token),
        json={"chat_id": "chat-1", "message": "How do refunds work?"},
    )

    assert response.status_code == 200
    reply = response.json()["reply"].lower()
    assert "sorry" in reply
    assert "ticket" in reply


def test_A12_logs_carry_customer_id_and_no_token(tmp_path: Path) -> None:
    """Every customer log line has the ID; tokens and keys never appear."""
    client = _client(tmp_path, FakeChatModel(script=["Hello"]))
    token = _token(client)
    client.post(
        "/api/chat",
        headers=_auth(token),
        json={"chat_id": "chat-1", "message": "Hello"},
    )

    text = (tmp_path / "phase2.jsonl").read_text(encoding="utf-8")
    lines: list[dict[str, Any]] = [json.loads(line) for line in text.splitlines()]

    assert any(line.get("event") == "login" and line.get("customer_id") == "C-101" for line in lines)
    assert any(
        line.get("event") != "login" and line.get("customer_id") == "C-101" for line in lines
    )
    assert token not in text
    assert "AIza" not in text


def test_G15_message_limit_returns_429(tmp_path: Path) -> None:
    """The 21st message in ten minutes is refused (small limit in the test)."""
    client = _client(tmp_path, FakeChatModel(script=["one", "two", "three"]), max_messages=2)
    token = _token(client)
    headers = _auth(token)

    first = client.post("/api/chat", headers=headers, json={"chat_id": "chat-1", "message": "one"})
    second = client.post("/api/chat", headers=headers, json={"chat_id": "chat-1", "message": "two"})
    third = client.post("/api/chat", headers=headers, json={"chat_id": "chat-1", "message": "three"})

    assert first.status_code == second.status_code == 200
    assert third.status_code == 429


def test_G16_five_wrong_logins_lock_the_id(tmp_path: Path) -> None:
    """Five wrong tries lock the ID even when the next try is correct."""
    client = _client(tmp_path, FakeChatModel(script=["Hello"]))

    for _ in range(5):
        wrong = client.post("/api/login", json={"customer_id": "C-101", "last4": "0000"})
        assert wrong.status_code == 401

    correct = client.post("/api/login", json={"customer_id": "C-101", "last4": "4567"})

    assert correct.status_code == 429
