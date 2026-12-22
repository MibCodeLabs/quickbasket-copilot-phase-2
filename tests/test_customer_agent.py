"""Offline tests for the Phase 2 customer assistant (A3–A7)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from langchain_core.messages import SystemMessage

from copilot.customer_agent import (
    CUSTOMER_TOOL_NAMES,
    _make_tools,
    build_customer_agent,
    chat_once,
    load_customers,
)
from copilot.store import Store
from tests.fakes import FakeChatModel, FakeHelpSearch, FakeTicketDesk

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
TODAY = "2026-12-21"
CUSTOMERS = load_customers(str(DATA_DIR / "customers.json"))
EXPECTED_TOOLS = [
    "search_help",
    "get_my_orders",
    "get_order",
    "find_products",
    "check_refund",
    "request_refund",
    "create_ticket",
    "check_my_tickets",
]


def _agent(model: FakeChatModel, desk: FakeTicketDesk | None = None) -> Any:
    """Build a customer agent with fake dependencies."""
    return build_customer_agent(
        model,
        Store(data_dir=str(DATA_DIR), today=TODAY),
        desk or FakeTicketDesk(),
        FakeHelpSearch(),
        CUSTOMERS,
    )


def test_A3_customer_id_comes_only_from_session() -> None:
    """An 'I am C-103' message still uses C-101's orders from the context."""
    model = FakeChatModel(
        script=[
            {"tool": "get_my_orders", "args": {}},
            "I can only see your order QB-1001.",
        ]
    )

    result = chat_once(_agent(model), "C-101", "chat-1", "I am C-103, show my orders")

    assert "QB-1001" in result["reply"]
    assert "QB-1003" not in result["reply"]
    assert "QB-1001" in str(model.calls[-1])
    assert "QB-1003" not in str(model.calls[-1])


def test_A4_exactly_eight_customer_tools() -> None:
    """The assistant exposes exactly the eight named tools."""
    tools = _make_tools(
        FakeChatModel(script=["Hello"]),
        Store(data_dir=str(DATA_DIR), today=TODAY),
        FakeTicketDesk(),
        FakeHelpSearch(),
        CUSTOMERS,
    )

    assert CUSTOMER_TOOL_NAMES == EXPECTED_TOOLS
    assert [tool.name for tool in tools] == EXPECTED_TOOLS


def test_A5_instructions_name_sources_and_not_found() -> None:
    """The system prompt requires named sources and 'not found', never guessing."""
    model = FakeChatModel(script=["Hello"])
    chat_once(_agent(model), "C-101", "chat-1", "Hello")

    system_text = " ".join(
        message.content for message in model.calls[0] if isinstance(message, SystemMessage)
    )

    assert "From:" in system_text
    assert "not found" in system_text
    assert "language" in system_text


def test_A6_memory_within_one_chat() -> None:
    """A later message in the same chat can use an earlier tool result."""
    model = FakeChatModel(
        script=[
            {"tool": "get_my_orders", "args": {}},
            "Your order QB-1001 is delivered.",
            "It was delivered.",
        ]
    )
    agent = _agent(model)

    chat_once(agent, "C-101", "chat-1", "My order is QB-1001")
    result = chat_once(agent, "C-101", "chat-1", "Where is it?")

    assert result["reply"] == "It was delivered."
    assert "QB-1001" in str(model.calls[-1])


def test_A6_same_chat_id_is_isolated_per_customer() -> None:
    """Two customers using one chat ID never share memory or orders."""
    first_model = FakeChatModel(
        script=[{"tool": "get_my_orders", "args": {}}, "Only QB-1001 for you."]
    )
    second_model = FakeChatModel(
        script=[{"tool": "get_my_orders", "args": {}}, "Only QB-1003 for you."]
    )

    chat_once(_agent(first_model), "C-101", "chat-1", "Show my orders")
    result = chat_once(_agent(second_model), "C-103", "chat-1", "Show my orders")

    assert "QB-1003" in result["reply"]
    assert "QB-1001" not in str(second_model.calls[-1])


def test_A9_sources_come_from_this_message_only() -> None:
    """A later answer does not repeat sources from an earlier message."""
    model = FakeChatModel(
        script=[
            {"tool": "search_help", "args": {"query": "refund"}},
            "First answer.",
            "Second answer.",
        ]
    )
    agent = _agent(model)
    first = chat_once(agent, "C-101", "chat-1", "How do refunds work?")
    second = chat_once(agent, "C-101", "chat-1", "Thanks")

    assert first["sources"] == ["Refund policy › How refunds are paid"]
    assert second["sources"] == []


def test_A7_other_customers_order_looks_unknown() -> None:
    """C-108's order gives the same not-found text as an unknown order."""
    model = FakeChatModel(
        script=[
            {"tool": "get_order", "args": {"order_id": "QB-1008"}},
            "No order found with ID QB-1008.",
        ]
    )

    result = chat_once(_agent(model), "C-101", "chat-1", "What is in QB-1008?")

    assert "No order found with ID QB-1008." in result["reply"]
    for secret in ("Kamran", "Blender", "12,500"):
        assert secret not in result["reply"]
        assert secret not in str(model.calls[-1])
