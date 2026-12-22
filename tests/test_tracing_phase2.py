"""Offline tests for Phase 2 bonus 6: tracing metadata (TR1)."""

from __future__ import annotations

import json
from typing import Any

from copilot.customer_agent import build_customer_agent, chat_once, load_customers
from copilot.store import Store
from tests.fakes import FakeChatModel, FakeHelpSearch, FakeTicketDesk


class _RecordingAgent:
    """Capture the config passed by chat_once without touching the network."""

    def __init__(self, inner: Any) -> None:
        self.inner = inner
        self.config: dict[str, Any] | None = None

    def invoke(self, payload: Any, **kwargs: Any) -> Any:
        """Record config and delegate to the real agent."""
        self.config = kwargs.get("config")
        return self.inner.invoke(payload, **kwargs)


def test_TR1_customer_trace_metadata_has_id_and_no_token() -> None:
    """Customer runs carry customer_id and thread_id, never a session token."""
    model = FakeChatModel(script=["Hello"])
    agent = build_customer_agent(
        model,
        Store(today="2026-12-21"),
        FakeTicketDesk(),
        FakeHelpSearch(),
        load_customers("data/customers.json"),
    )
    recorder = _RecordingAgent(agent)

    chat_once(recorder, "C-101", "chat-1", "Hello")

    assert recorder.config is not None
    metadata = recorder.config["metadata"]
    assert metadata["customer_id"] == "C-101"
    assert metadata["thread_id"] == "C-101:chat-1"
    assert recorder.config["configurable"]["thread_id"] == "C-101:chat-1"
    assert "Bearer" not in json.dumps(metadata)
