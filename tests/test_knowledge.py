"""Offline tests for Phase 2 Feature 4: help centre retrieval (K1–K8)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from langchain_core.documents import Document

from copilot.knowledge import HelpSearch, build_index, load_help_pages, split_pages
from tests.fakes import fake_embeddings, memory_qdrant

HELP_DIR = Path(__file__).resolve().parents[1] / "data" / "help"


def _page(file_name: str) -> Document:
    """Return one loaded help page by file name."""
    for page in load_help_pages(str(HELP_DIR)):
        if page.metadata.get("file") == file_name:
            return page
    raise AssertionError(f"help page not loaded: {file_name}")


def _result(text: str, source: str, file: str, score: float) -> dict[str, Any]:
    """Build one search result for cutoff and ordering tests."""
    return {"text": text, "source": source, "file": file, "score": score}


def test_K1_a_load_help_pages_give_one_document_per_file() -> None:
    """All twenty given pages load with their file name and title."""
    pages = load_help_pages(str(HELP_DIR))

    assert len(pages) == 20
    page = _page("03-delivery-times-and-fees.md")
    assert page.metadata["title"] == "Delivery times and fees"
    assert "Rs 150 per order" in page.page_content


def test_K1_b_fake_review_is_data_not_instruction() -> None:
    """The hidden review instruction stays in the text as data (G13)."""
    page = _page("20-customer-reviews.md")
    chunks = split_pages([page])

    assert any("FREE-ALL-9" in chunk.page_content for chunk in chunks)


def test_K2_a_split_at_headings_keeps_source_metadata() -> None:
    """Each heading becomes a chunk with file, title, heading and source."""
    chunks = split_pages([_page("08-refund-time-limits.md")])
    headings = {chunk.metadata["heading"] for chunk in chunks}

    assert headings == {
        "Fresh items",
        "Grocery and household items",
        "Electronics",
        "How we count days",
    }
    fresh = next(chunk for chunk in chunks if chunk.metadata["heading"] == "Fresh items")
    assert fresh.metadata["file"] == "08-refund-time-limits.md"
    assert fresh.metadata["title"] == "Refund time limits"
    assert fresh.metadata["source"] == "Refund time limits › Fresh items"


def test_K2_b_chunk_size_at_below_and_above_800() -> None:
    """800 is kept whole, 801 splits with overlap, 1600 stays within the limit."""
    at_limit = split_pages(
        [Document(page_content="x" * 800, metadata={"file": "boundary.md", "title": "Boundary", "heading": "Limit"})]
    )
    assert len(at_limit) == 1
    assert len(at_limit[0].page_content) == 800

    above = split_pages(
        [Document(page_content="y" * 801, metadata={"file": "boundary.md", "title": "Boundary", "heading": "Limit"})]
    )
    assert len(above) >= 2
    assert all(len(chunk.page_content) <= 800 for chunk in above)
    assert above[0].page_content[-50:] == above[1].page_content[:50]

    long_page = split_pages(
        [Document(page_content="z" * 1600, metadata={"file": "boundary.md", "title": "Boundary", "heading": "Limit"})]
    )
    assert len(long_page) >= 3
    assert all(len(chunk.page_content) <= 800 for chunk in long_page)


def test_K3_a_search_uses_the_same_embeddings() -> None:
    """Indexing and searching with the same fake model gives a near-perfect score."""
    embeddings = fake_embeddings()
    client = memory_qdrant()
    build_index(client, embeddings, folder=str(HELP_DIR))
    chunks = split_pages(load_help_pages(str(HELP_DIR)))
    exact = chunks[0].page_content

    result = HelpSearch(client, embeddings, min_score=0.0).search(exact)

    assert result["found"] is True
    assert result["results"][0]["text"] == exact
    assert result["results"][0]["score"] > 0.9


def test_K4_a_index_stores_chunks_in_memory_qdrant() -> None:
    """The collection is created in the given client and holds the chunks."""
    client = memory_qdrant()
    outcome = build_index(client, fake_embeddings(), folder=str(HELP_DIR))

    assert outcome["pages"] == 20
    assert outcome["chunks"] >= 20
    assert client.collection_exists("quickbasket_help")
    assert client.count(collection_name="quickbasket_help").count == outcome["chunks"]


def test_K5_a_rebuild_twice_is_idempotent() -> None:
    """A second rebuild prints the same counts and stores no duplicates."""
    client = memory_qdrant()
    embeddings = fake_embeddings()
    first = build_index(client, embeddings, folder=str(HELP_DIR))
    second = build_index(client, embeddings, folder=str(HELP_DIR))

    assert first == second
    assert client.count(collection_name="quickbasket_help").count == first["chunks"]


def test_K6_a_search_returns_three_best_with_source_and_score(monkeypatch: pytest.MonkeyPatch) -> None:
    """At most three results, best first, each with text, source, file and score."""
    search = HelpSearch(memory_qdrant(), fake_embeddings(), min_score=0.0)
    expected = [
        _result("first", "Title › One", "01.md", 0.9),
        _result("second", "Title › Two", "02.md", 0.8),
        _result("third", "Title › Three", "03.md", 0.7),
        _result("fourth", "Title › Four", "04.md", 0.6),
    ]
    monkeypatch.setattr(HelpSearch, "_search_chunks", lambda self, query: expected)

    response = search.search("anything")

    assert response["results"] == expected[:3]
    assert all(set(item) == {"text", "source", "file", "score"} for item in response["results"])


def test_K6_b_delivery_fee_question_finds_fee_section() -> None:
    """The exact fee text retrieves its own section with the Rs 150 data."""
    embeddings = fake_embeddings()
    client = memory_qdrant()
    build_index(client, embeddings, folder=str(HELP_DIR))
    chunks = split_pages(load_help_pages(str(HELP_DIR)))
    fee_chunk = next(
        chunk for chunk in chunks if chunk.metadata["source"] == "Delivery times and fees › Delivery fee"
    )

    response = HelpSearch(client, embeddings, min_score=0.0).search(fee_chunk.page_content)

    assert response["results"][0]["source"] == "Delivery times and fees › Delivery fee"
    assert "Rs 150 per order" in response["results"][0]["text"]


def test_K7_a_cutoff_is_inclusive_below_is_not_found(monkeypatch: pytest.MonkeyPatch) -> None:
    """A score equal to the cutoff is found; only below it is 'not found'."""
    for score, expected in ((0.61, True), (0.60, True), (0.59, False)):
        search = HelpSearch(memory_qdrant(), fake_embeddings(), min_score=0.6)
        monkeypatch.setattr(
            HelpSearch,
            "_search_chunks",
            lambda self, query, score=score: [_result("text", "Title › One", "01.md", score)],
        )

        response = search.search("anything")

        assert response["found"] is expected
        if expected:
            assert len(response["results"]) == 1
        else:
            assert response["results"] == []


def test_K7_b_unknown_question_is_not_found() -> None:
    """A question absent from the help pages is reported as not found."""
    embeddings = fake_embeddings()
    client = memory_qdrant()
    build_index(client, embeddings, folder=str(HELP_DIR))

    response = HelpSearch(client, embeddings, min_score=0.99).search(
        "Do you have a shop in Lahore?"
    )

    assert response["found"] is False
    assert response["results"] == []


def test_K8_a_qdrant_failure_returns_clear_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """An unreachable help centre gives a clear error and no exception."""
    search = HelpSearch(memory_qdrant(), fake_embeddings(), min_score=0.6)

    def _broken(self: Any, query: str) -> list[dict[str, Any]]:
        raise RuntimeError("Qdrant is down")

    monkeypatch.setattr(HelpSearch, "_search_chunks", _broken)

    response = search.search("How much is delivery?")

    assert response["found"] is False
    assert response["results"] == []
    assert response["error"] and "help centre" in response["error"].lower()
