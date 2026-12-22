"""Offline tests for Phase 2 bonus 4: hybrid search (H1–H5)."""

from __future__ import annotations

from typing import Any

import pytest
from langchain_core.documents import Document

import copilot.knowledge as knowledge
from copilot.knowledge import HelpSearch, _combine_scores, _keyword_score, _tokenize
from tests.fakes import fake_embeddings, memory_qdrant


def _doc(source: str, text: str) -> Document:
    """Build one chunk document with a source."""
    return Document(page_content=text, metadata={"source": source, "file": source.split(" › ")[0] + ".md"})


class _FakeVectorStore:
    """Return canned (Document, vector_score) pairs instead of Qdrant."""

    pairs: list[tuple[Document, float]] = []

    def __init__(self, **kwargs: Any) -> None:
        self.kwargs = kwargs

    def similarity_search_with_score(self, query: str, k: int = 3) -> list[tuple[Document, float]]:
        """Return the scripted candidates."""
        return self.pairs[:k]


def test_H1_a_tokenize_ignores_stopwords() -> None:
    """Stopwords are dropped and tokens are lowercased."""
    assert _tokenize("How much is the JazzCash fee?") == {"much", "jazzcash", "fee"}


def test_H1_b_keyword_score_and_combined_score() -> None:
    """Keyword coverage boosts the vector score without ever lowering it."""
    assert _keyword_score("JazzCash", "We do not accept JazzCash yet") == 1.0
    assert _keyword_score("JazzCash", "Cards are accepted") == 0.0
    assert _combine_scores(0.80, 0.0, 0.25) == pytest.approx(0.80)
    assert _combine_scores(0.70, 1.0, 0.25) == pytest.approx(0.775)
    assert _combine_scores(0.78, 1.0, 0.25) == pytest.approx(0.835)


def test_H2_a_hybrid_reranks_top_three(monkeypatch: pytest.MonkeyPatch) -> None:
    """A keyword match can outrank a higher vector score with no keyword overlap."""
    _FakeVectorStore.pairs = [
        (_doc("06-payment-methods.md › Cards", "Cards are accepted at your door"), 0.80),
        (_doc("06-payment-methods.md › JazzCash", "We do not accept JazzCash yet"), 0.78),
        (_doc("01-about-quickbasket.md › Groceries", "Fresh groceries every day"), 0.69),
        (_doc("03-delivery-times-and-fees.md › Delivery fee", "JazzCash is not supported"), 0.68),
    ]
    monkeypatch.setattr(knowledge, "QdrantVectorStore", _FakeVectorStore)
    search = HelpSearch(
        memory_qdrant(), fake_embeddings(), min_score=0.0, keyword_weight=0.25
    )

    response = search.search("Do not accept JazzCash?")

    assert len(response["results"]) == 3
    assert all(set(item) == {"text", "source", "file", "score"} for item in response["results"])
    assert response["results"][0]["source"] == "06-payment-methods.md › JazzCash"
    scores = [item["score"] for item in response["results"]]
    assert scores == sorted(scores, reverse=True)


def test_H3_a_cutoff_applies_to_combined_score(monkeypatch: pytest.MonkeyPatch) -> None:
    """The configured cutoff still governs found/not found."""
    _FakeVectorStore.pairs = [
        (_doc("06-payment-methods.md › JazzCash", "We do not accept JazzCash yet"), 0.70),
    ]
    monkeypatch.setattr(knowledge, "QdrantVectorStore", _FakeVectorStore)

    strict = HelpSearch(memory_qdrant(), fake_embeddings(), min_score=0.9, keyword_weight=0.25)
    loose = HelpSearch(memory_qdrant(), fake_embeddings(), min_score=0.70, keyword_weight=0.25)

    assert strict.search("JazzCash")["found"] is False
    assert strict.search("JazzCash")["results"] == []
    assert loose.search("JazzCash")["found"] is True


def test_H4_a_qdrant_failure_is_clear(monkeypatch: pytest.MonkeyPatch) -> None:
    """A broken Qdrant connection is reported, not raised."""
    class _BrokenStore:
        def __init__(self, **kwargs: Any) -> None:
            raise RuntimeError("Qdrant is down")

    monkeypatch.setattr(knowledge, "QdrantVectorStore", _BrokenStore)
    response = HelpSearch(memory_qdrant(), fake_embeddings()).search("delivery")

    assert response["found"] is False
    assert response["results"] == []
    assert response["error"] and "help centre" in response["error"].lower()


def test_H2_b_existing_knowledge_contract_unchanged(monkeypatch: pytest.MonkeyPatch) -> None:
    """Monkeypatched _search_chunks results keep exact K7 cutoff behaviour."""
    search = HelpSearch(memory_qdrant(), fake_embeddings(), min_score=0.6)
    monkeypatch.setattr(
        HelpSearch,
        "_search_chunks",
        lambda self, query: [{"text": "t", "source": "s", "file": "f.md", "score": 0.61}],
    )
    assert search.search("anything")["found"] is True
    monkeypatch.setattr(
        HelpSearch,
        "_search_chunks",
        lambda self, query: [{"text": "t", "source": "s", "file": "f.md", "score": 0.59}],
    )
    assert search.search("anything")["found"] is False
