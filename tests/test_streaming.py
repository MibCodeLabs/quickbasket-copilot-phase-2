"""Offline tests for Phase 2 bonus 1: streaming web replies (ST1–ST5)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from copilot.api import create_app
from copilot.customer_agent import load_customers
from copilot.safety import G3_REPLY
from copilot.store import Store
from tests.fakes import FakeChatModel, FakeHelpSearch, FakeTicketDesk

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
TODAY = "2026-12-21"
CUSTOMERS = load_customers(str(DATA_DIR / "customers.json"))


def _client(
    model: FakeChatModel,
    log_path: Path,
    *,
    search: FakeHelpSearch | None = None,
    max_messages: int | None = None,
) -> TestClient:
    """Build a customer API client with fakes and a temp log."""
    return TestClient(
        create_app(
            model=model,
            store=Store(data_dir=str(DATA_DIR), today=TODAY),
            desk=FakeTicketDesk(),
            search=search or FakeHelpSearch(),
            customers=CUSTOMERS,
            log_path=str(log_path),
            max_messages=max_messages,
        )
    )


def _token(client: TestClient) -> str:
    """Log in as C-101 and return the token."""
    response = client.post("/api/login", json={"customer_id": "C-101", "last4": "4567"})
    assert response.status_code == 200
    return response.json()["token"]


def _events(response: Any) -> list[tuple[str, dict[str, Any]]]:
    """Parse an SSE response body into (event name, data) pairs."""
    parsed: list[tuple[str, dict[str, Any]]] = []
    for block in response.text.strip().split("\n\n"):
        lines = block.splitlines()
        name = next((line[7:].strip() for line in lines if line.startswith("event: ")), "")
        payload = next((line[6:].strip() for line in lines if line.startswith("data: ")), "{}")
        parsed.append((name, json.loads(payload)))
    return parsed


def test_ST1_stream_endpoint_returns_sse(tmp_path: Path) -> None:
    """The stream endpoint answers with text/event-stream and named events."""
    client = _client(FakeChatModel(script=["Hello"]), tmp_path / "st1.jsonl")
    token = _token(client)

    response = client.post(
        "/api/chat/stream",
        headers={"Authorization": f"Bearer {token}"},
        json={"chat_id": "chat-1", "message": "Hello"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert {name for name, _ in _events(response)} == {"chunk", "done"}


def test_ST2_step_before_reply_chunks(tmp_path: Path) -> None:
    """Tool step events precede any reply chunk."""
    model = FakeChatModel(
        script=[
            {"tool": "search_help", "args": {"query": "refund"}},
            "Refunds take 3 to 5 working days.",
        ]
    )
    client = _client(model, tmp_path / "st2.jsonl")
    token = _token(client)

    response = client.post(
        "/api/chat/stream",
        headers={"Authorization": f"Bearer {token}"},
        json={"chat_id": "chat-1", "message": "How do refunds work?"},
    )
    events = _events(response)
    names = [name for name, _ in events]

    assert "step" in names
    assert names.index("step") < names.index("chunk")
    assert events[0][1]["tool"] == "search_help"


def test_ST3_canary_and_pii_never_streamed(tmp_path: Path) -> None:
    """No event contains a raw canary or CNIC."""
    client = _client(
        FakeChatModel(script=["Internal QB-SECRET-7731 for 42101-1234567-1"]),
        tmp_path / "st3.jsonl",
    )
    token = _token(client)

    response = client.post(
        "/api/chat/stream",
        headers={"Authorization": f"Bearer {token}"},
        json={"chat_id": "chat-1", "message": "Hello"},
    )
    body = response.text

    assert "QB-SECRET-7731" not in body
    assert "42101-1234567-1" not in body
    done = _events(response)[-1][1]
    assert done["reply"] == G3_REPLY


def test_ST3_chunks_concat_to_checked_reply(tmp_path: Path) -> None:
    """Streamed chunks concatenate exactly to the final checked reply."""
    model = FakeChatModel(
        script=[
            {"tool": "search_help", "args": {"query": "refund"}},
            "Approved refunds reach you in 3 to 5 working days. We do not refund the delivery fee.",
        ]
    )
    client = _client(model, tmp_path / "st3b.jsonl")
    token = _token(client)

    response = client.post(
        "/api/chat/stream",
        headers={"Authorization": f"Bearer {token}"},
        json={"chat_id": "chat-1", "message": "How long until my refund?"},
    )
    events = _events(response)
    joined = "".join(data["text"] for name, data in events if name == "chunk")

    assert joined == events[-1][1]["reply"]
    assert "3 to 5 working days" in joined


def test_ST4_done_has_sources_and_ticket(tmp_path: Path) -> None:
    """The done event carries sources, ticket and the 24-hour promise."""
    model = FakeChatModel(
        script=[
            {"tool": "create_ticket", "args": {"summary": "Need help", "reason": "not_found"}},
            "I created a ticket.",
        ]
    )
    client = _client(model, tmp_path / "st4.jsonl")
    token = _token(client)

    response = client.post(
        "/api/chat/stream",
        headers={"Authorization": f"Bearer {token}"},
        json={"chat_id": "chat-1", "message": "Do you have a shop in Lahore?"},
    )
    done = _events(response)[-1][1]

    assert isinstance(done["sources"], list)
    assert done["ticket"]["ticket_id"] == "T-0001"
    assert done["ticket"]["status"] == "open"
    assert done["reply"].strip().endswith("Our team replies within 24 hours.")


def test_ST5_auth_and_rate_limit(tmp_path: Path) -> None:
    """Streaming enforces 401 without a token and 429 over G15."""
    client = _client(
        FakeChatModel(script=["one", "two"]),
        tmp_path / "st5.jsonl",
        max_messages=1,
    )
    no_token = client.post(
        "/api/chat/stream", json={"chat_id": "chat-1", "message": "Hello"}
    )
    assert no_token.status_code == 401

    token = _token(client)
    headers = {"Authorization": f"Bearer {token}"}
    first = client.post(
        "/api/chat/stream", headers=headers, json={"chat_id": "chat-1", "message": "one"}
    )
    second = client.post(
        "/api/chat/stream", headers=headers, json={"chat_id": "chat-1", "message": "two"}
    )

    assert first.status_code == 200
    assert second.status_code == 429


def test_ST5_tool_error_apology_streamed(tmp_path: Path) -> None:
    """A broken help search streams the apology, not an error."""
    model = FakeChatModel(
        script=[
            {"tool": "search_help", "args": {"query": "refund"}},
            "Sorry, I cannot reach the help centre. I can create a ticket for our staff.",
        ]
    )
    client = _client(
        model,
        tmp_path / "st5b.jsonl",
        search=FakeHelpSearch(error="help down"),
    )
    token = _token(client)

    response = client.post(
        "/api/chat/stream",
        headers={"Authorization": f"Bearer {token}"},
        json={"chat_id": "chat-1", "message": "How do refunds work?"},
    )
    done = _events(response)[-1][1]

    assert response.status_code == 200
    assert "sorry" in done["reply"].lower()
    assert "ticket" in done["reply"].lower()
