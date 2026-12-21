"""Offline setup tests for row 0 (S7)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from langchain.agents import create_agent
from langchain.tools import tool

from copilot.config import get_embeddings, get_model, get_vector_client, store_today
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams
from tests.fakes import FakeChatModel, fake_embeddings, memory_qdrant

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def test_S7_a_data_loads() -> None:
    """The given made-up data has 25 orders and 20 products."""
    orders = json.loads((DATA_DIR / "orders.json").read_text(encoding="utf-8"))
    products = json.loads((DATA_DIR / "products.json").read_text(encoding="utf-8"))

    assert len(orders) == 25
    assert len(products) == 20


def test_S7_b_fake_model_calls_one_tool() -> None:
    """The fake drives exactly one tool call inside create_agent, offline."""
    seen: list[str] = []

    @tool
    def get_order(order_id: str) -> str:
        """Look up an order by its id."""
        seen.append(order_id)
        return f"Order {order_id}"

    fake = FakeChatModel(
        script=[
            {"tool": "get_order", "args": {"order_id": "QB-1001"}},
            "Order QB-1001 found",
        ]
    )
    agent = create_agent(model=fake, tools=[get_order])
    result = agent.invoke(
        {"messages": [{"role": "user", "content": "Where is QB-1001?"}]}
    )

    assert seen == ["QB-1001"]
    assert "QB-1001" in result["messages"][-1].content
    assert len(fake.calls) == 2


def test_S7_c_settings_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Settings are read from the environment, without a real call."""
    monkeypatch.setenv("STORE_TODAY", "2026-12-21")
    assert store_today() == "2026-12-21"

    monkeypatch.setenv("STORE_TODAY", "2026-01-01")
    assert store_today() == "2026-01-01"

    monkeypatch.setenv("GOOGLE_API_KEY", "fake-key")
    monkeypatch.setenv("MODEL", "google_genai:gemini-3.1-flash-lite")
    model = get_model()

    assert model is not None


def test_P4_a_fake_embeddings_are_deterministic() -> None:
    """The fake gives the same numbers for the same text, different for other text."""
    embeddings = fake_embeddings()
    first = embeddings.embed_query("How much is delivery?")
    again = embeddings.embed_query("How much is delivery?")
    other = embeddings.embed_query("Refund policy")

    assert len(first) == 64
    assert first == again
    assert first != other


def test_P4_b_memory_qdrant_is_usable() -> None:
    """The in-memory Qdrant client can hold a collection without a server."""
    client = memory_qdrant()
    assert isinstance(client, QdrantClient)
    client.create_collection(
        collection_name="test_help",
        vectors_config=VectorParams(size=64, distance=Distance.COSINE),
    )
    assert client.collection_exists("test_help")


def test_P3_c_config_builds_embeddings_and_client(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Phase 2 helpers read their settings from the environment, offline."""
    monkeypatch.setenv("GOOGLE_API_KEY", "fake-key")
    monkeypatch.setenv("EMBEDDING_MODEL", "gemini-embedding-001")
    monkeypatch.setenv("EMBEDDING_DIM", "768")
    monkeypatch.setenv("QDRANT_URL", "")
    monkeypatch.setenv("QDRANT_PATH", str(tmp_path / "qdrant"))

    embeddings = get_embeddings()
    client = get_vector_client()

    assert embeddings.model == "gemini-embedding-001"
    assert embeddings.output_dimensionality == 768
    assert isinstance(client, QdrantClient)
