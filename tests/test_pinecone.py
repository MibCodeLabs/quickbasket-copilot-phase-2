"""Offline tests for the switchable Pinecone vector backend (V1–V8)."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any

import pytest
from langchain_core.documents import Document
from qdrant_client import QdrantClient

import copilot.config as config
import copilot.pinecone_store as pinecone_store
from copilot import cli, knowledge
from copilot.knowledge import HelpSearch, build_index, load_help_pages, split_pages
from tests.fakes import fake_embeddings

HELP_DIR = Path(__file__).resolve().parents[1] / "data" / "help"
INDEX_NAME = "quickbasket-help"
API_KEY = "pcsk_fake_key_for_offline_tests"
COLLECTION = "quickbasket_help"


class _IndexModel:
    """The small part of a Pinecone index description used by the adapter."""

    def __init__(self, name: str, dimension: int, metric: str = "cosine", host: str = "") -> None:
        self.name = name
        self.dimension = dimension
        self.metric = metric
        self.host = host or f"{name}.svc.pinecone.io"
        self.status = {"ready": True}


class _IndexList:
    """The small part of Pinecone's index list."""

    def __init__(self, models: list[_IndexModel]) -> None:
        self._models = models

    def names(self) -> list[str]:
        return [model.name for model in self._models]


class _Match:
    """One Pinecone query match."""

    def __init__(self, match_id: str, score: float, metadata: dict[str, Any] | None) -> None:
        self.id = match_id
        self.score = score
        self.metadata = metadata


class _QueryResponse:
    """The small part of Pinecone's query response."""

    def __init__(self, matches: list[_Match]) -> None:
        self.matches = matches


def _cosine(left: list[float], right: list[float]) -> float:
    """Return cosine similarity between two equal-length vectors."""
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = sum(a * a for a in left) ** 0.5
    right_norm = sum(b * b for b in right) ** 0.5
    if not left_norm or not right_norm:
        return 0.0
    return dot / (left_norm * right_norm)


class _FakeIndex:
    """An in-memory Pinecone index data plane."""

    def __init__(self, state: FakePinecone, name: str) -> None:
        self._state = state
        self._name = name

    def delete(
        self,
        *,
        delete_all: bool = False,
        namespace: str = "",
        **kwargs: Any,
    ) -> None:
        self._state.calls.append(("delete", {"namespace": namespace, "delete_all": delete_all}))
        if "delete" in self._state.fail_on:
            raise ConnectionError("Pinecone unreachable")
        if delete_all:
            self._state.vectors[namespace].clear()

    def upsert(
        self,
        *,
        vectors: list[dict[str, Any]],
        namespace: str = "",
        **kwargs: Any,
    ) -> None:
        self._state.calls.append(("upsert", {"namespace": namespace, "count": len(vectors)}))
        if "upsert" in self._state.fail_on:
            raise ConnectionError("Pinecone unreachable")
        for item in vectors:
            self._state.vectors[namespace][str(item["id"])] = (
                list(item["values"]),
                dict(item["metadata"]),
            )

    def query(
        self,
        *,
        top_k: int,
        vector: list[float],
        namespace: str = "",
        include_metadata: bool = False,
        **kwargs: Any,
    ) -> _QueryResponse:
        self._state.calls.append(("query", {"namespace": namespace, "top_k": top_k}))
        if "query" in self._state.fail_on:
            raise ConnectionError("Pinecone unreachable")
        scored = [
            (_cosine(vector, values), match_id, metadata)
            for match_id, (values, metadata) in self._state.vectors[namespace].items()
        ]
        scored.sort(key=lambda item: (-item[0], item[1]))
        matches = [
            _Match(match_id, score, metadata if include_metadata else None)
            for score, match_id, metadata in scored[:top_k]
        ]
        return _QueryResponse(matches)


class FakePinecone:
    """An injectable Pinecone control and data plane; no network or key needed."""

    def __init__(
        self,
        indexes: dict[str, _IndexModel] | None = None,
        fail_on: set[str] | None = None,
    ) -> None:
        self.indexes = indexes or {}
        self.vectors: dict[str, dict[str, tuple[list[float], dict[str, Any]]]] = defaultdict(dict)
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.fail_on = fail_on or set()
        self.configured: dict[str, Any] = {}

    def list_indexes(self) -> _IndexList:
        return _IndexList(list(self.indexes.values()))

    def describe_index(self, name: str) -> _IndexModel:
        if name not in self.indexes:
            raise KeyError(name)
        return self.indexes[name]

    def create_index(
        self,
        *,
        name: str,
        dimension: int | None = None,
        metric: str = "cosine",
        spec: Any = None,
        **kwargs: Any,
    ) -> _IndexModel:
        self.calls.append(
            ("create_index", {"name": name, "dimension": dimension, "metric": metric, "spec": spec})
        )
        if "create_index" in self.fail_on:
            raise ConnectionError("Pinecone unreachable")
        self.indexes[name] = _IndexModel(name, dimension or 64, metric)
        return self.indexes[name]

    def Index(self, *, name: str = "", host: str = "", **kwargs: Any) -> _FakeIndex:
        target = name or next((model.name for model in self.indexes.values() if model.host == host), "")
        return _FakeIndex(self, target)


def _pinecone_env(monkeypatch: pytest.MonkeyPatch, fake: FakePinecone) -> None:
    """Point config at the fake Pinecone client with no external calls."""
    monkeypatch.setattr(config, "load_dotenv", lambda *args: None)
    monkeypatch.setenv("VECTOR_BACKEND", "pinecone")
    monkeypatch.setenv("PINECONE_API_KEY", API_KEY)
    monkeypatch.setenv("PINECONE_INDEX", INDEX_NAME)
    monkeypatch.setenv("PINECONE_NAMESPACE", "")
    monkeypatch.setenv("PINECONE_CLOUD", "aws")
    monkeypatch.setenv("PINECONE_REGION", "us-east-1")
    monkeypatch.setenv("QDRANT_COLLECTION", COLLECTION)
    monkeypatch.setenv("QDRANT_URL", "")
    monkeypatch.setenv("GOOGLE_API_KEY", "fake-key")
    monkeypatch.setenv("EMBEDDING_MODEL", "gemini-embedding-001")
    monkeypatch.setenv("EMBEDDING_DIM", "64")
    def _factory(*, api_key: str) -> FakePinecone:
        fake.configured["api_key"] = api_key
        return fake

    monkeypatch.setattr(pinecone_store, "Pinecone", _factory)


def _store(fake: FakePinecone) -> Any:
    """Build the configured Pinecone help backend with the injected fake."""
    from copilot.pinecone_store import PineconeHelpStore

    return PineconeHelpStore(
        api_key=API_KEY,
        index_name=INDEX_NAME,
        embeddings=fake_embeddings(),
        client=fake,
    )


def _result(source: str, score: float) -> dict[str, Any]:
    """Return one canned hybrid-scored search result."""
    return {"text": "text", "source": source, "file": "01.md", "score": score}


def test_V1_a_default_backend_is_qdrant(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Qdrant stays the default and get_vector_client() keeps its Qdrant contract."""
    monkeypatch.setattr(config, "load_dotenv", lambda *args: None)
    monkeypatch.delenv("VECTOR_BACKEND", raising=False)
    monkeypatch.setenv("QDRANT_URL", "")
    monkeypatch.setenv("QDRANT_PATH", str(tmp_path / "qdrant"))

    assert isinstance(config.get_vector_client(), QdrantClient)
    assert isinstance(config.get_help_backend(), QdrantClient)

    monkeypatch.setenv("VECTOR_BACKEND", "qdrant")
    assert isinstance(config.get_help_backend(), QdrantClient)


def test_V1_b_pinecone_selected_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """The backend setting selects Pinecone case-insensitively without code changes."""
    from copilot.pinecone_store import PineconeHelpStore

    fake = FakePinecone(indexes={INDEX_NAME: _IndexModel(INDEX_NAME, 64)})
    _pinecone_env(monkeypatch, fake)
    monkeypatch.setenv("VECTOR_BACKEND", "PiNeCoNe")

    backend = config.get_help_backend()

    assert isinstance(backend, PineconeHelpStore)
    assert fake.configured["api_key"] == API_KEY
    assert config.get_collection_name() == COLLECTION


def test_V1_c_unknown_backend_raises_clear_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """An unknown backend name fails clearly instead of silently using Qdrant."""
    monkeypatch.setenv("VECTOR_BACKEND", "weaviate")

    with pytest.raises(ValueError) as error:
        config.get_help_backend()

    assert "qdrant" in str(error.value)
    assert "pinecone" in str(error.value)


def test_V3_a_index_created_with_cosine_and_dimension() -> None:
    """One cosine index of the embedding size holds the collection namespace."""
    fake = FakePinecone()
    store = _store(fake)
    embeddings = fake_embeddings()

    outcome = build_index(store, embeddings, collection=COLLECTION, folder=str(HELP_DIR))

    assert outcome["pages"] == 20
    assert outcome["chunks"] == len(split_pages(load_help_pages(str(HELP_DIR))))
    assert INDEX_NAME in fake.indexes
    assert fake.indexes[INDEX_NAME].dimension == 64
    assert fake.indexes[INDEX_NAME].metric == "cosine"
    assert ("create_index", {"name": INDEX_NAME, "dimension": 64, "metric": "cosine", "spec": fake.calls[0][1]["spec"]}) in fake.calls
    assert set(fake.vectors) == {COLLECTION}
    assert len(fake.vectors[COLLECTION]) == outcome["chunks"]


def test_V3_b_dimension_mismatch_raises_clear_error() -> None:
    """An existing index of a different dimension is reported before any upsert."""
    fake = FakePinecone(indexes={INDEX_NAME: _IndexModel(INDEX_NAME, 384)})
    store = _store(fake)

    with pytest.raises(ValueError, match="dimension"):
        build_index(store, fake_embeddings(), collection=COLLECTION, folder=str(HELP_DIR))

    assert not any(operation == "upsert" for operation, _ in fake.calls)


def test_V4_a_rebuild_twice_is_idempotent() -> None:
    """Two rebuilds give the same counts and IDs, and leave other namespaces alone."""
    fake = FakePinecone(indexes={INDEX_NAME: _IndexModel(INDEX_NAME, 64)})
    fake.vectors["other"]["keep"] = ([0.1] * 64, {"text": "keep"})
    store = _store(fake)
    embeddings = fake_embeddings()

    first = build_index(store, embeddings, collection=COLLECTION, folder=str(HELP_DIR))
    first_ids = set(fake.vectors[COLLECTION])
    second = build_index(store, embeddings, collection=COLLECTION, folder=str(HELP_DIR))

    assert first == second
    assert set(fake.vectors[COLLECTION]) == first_ids
    assert len(fake.vectors[COLLECTION]) == first["chunks"]
    assert "keep" in fake.vectors["other"]


def test_V4_b_metadata_is_flat_and_complete() -> None:
    """Stored chunks carry flat text, source, file, title and heading metadata."""
    fake = FakePinecone()
    build_index(_store(fake), fake_embeddings(), collection=COLLECTION, folder=str(HELP_DIR))

    matches = [
        metadata
        for _, metadata in fake.vectors[COLLECTION].values()
        if metadata["source"] == "Delivery times and fees › Delivery fee"
    ]

    assert matches
    metadata = matches[0]
    assert set(("text", "source", "file", "title", "heading")) <= set(metadata)
    assert all(isinstance(value, str) for value in metadata.values())
    assert metadata["file"] == "03-delivery-times-and-fees.md"
    assert metadata["title"] == "Delivery times and fees"
    assert metadata["heading"] == "Delivery fee"


def test_V5_a_delivery_fee_question_finds_fee_section() -> None:
    """Search on Pinecone returns up to three best-first hits with the Rs 150 fee."""
    fake = FakePinecone()
    embeddings = fake_embeddings()
    build_index(_store(fake), embeddings, collection=COLLECTION, folder=str(HELP_DIR))
    fee_chunk = next(
        chunk
        for chunk in split_pages(load_help_pages(str(HELP_DIR)))
        if chunk.metadata["source"] == "Delivery times and fees › Delivery fee"
    )

    response = HelpSearch(
        _store(fake), embeddings, collection=COLLECTION, min_score=0.0, keyword_weight=0.0
    ).search(fee_chunk.page_content)

    assert response["error"] is None
    assert response["found"] is True
    assert 1 <= len(response["results"]) <= 3
    assert response["results"][0]["source"] == "Delivery times and fees › Delivery fee"
    assert "Rs 150 per order" in response["results"][0]["text"]
    assert set(response["results"][0]) == {"text", "source", "file", "score"}
    scores = [result["score"] for result in response["results"]]
    assert scores == sorted(scores, reverse=True)


def test_V5_b_hybrid_boost_applies_on_pinecone(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keyword boosting on Pinecone matches the Qdrant hybrid score formula."""
    query = "JazzCash refund"
    candidates = [
        (Document(page_content="something else", metadata={"source": "A"}), 0.80),
        (Document(page_content="JazzCash refund", metadata={"source": "B"}), 0.78),
        (Document(page_content="JazzCash refund", metadata={"source": "C"}), 0.70),
    ]

    class _CannedStore:
        def similarity_search_with_score(self, text: str, k: int) -> list[tuple[Document, float]]:
            return candidates

    monkeypatch.setattr(knowledge, "_store_for", lambda client, embeddings, collection: _CannedStore())

    response = HelpSearch(
        _store(FakePinecone()), fake_embeddings(), collection=COLLECTION,
        min_score=0.0, keyword_weight=0.25,
    ).search(query)

    assert [result["source"] for result in response["results"]] == ["B", "A", "C"]
    assert [result["score"] for result in response["results"]] == pytest.approx([0.835, 0.80, 0.775])


def test_V6_a_cutoff_is_inclusive(monkeypatch: pytest.MonkeyPatch) -> None:
    """The MIN_SCORE cutoff is inclusive on Pinecone, as on Qdrant."""
    for score, expected in ((0.61, True), (0.60, True), (0.59, False)):
        search = HelpSearch(_store(FakePinecone()), fake_embeddings(), min_score=0.6)
        monkeypatch.setattr(
            HelpSearch,
            "_search_chunks",
            lambda self, query, score=score: [_result("Title › One", score)],
        )

        response = search.search("anything")

        assert response["found"] is expected
        assert len(response["results"]) == (1 if expected else 0)


def test_V7_a_pinecone_failure_returns_clear_error() -> None:
    """An unreachable Pinecone index gives a clear error and no exception."""
    fake = FakePinecone(indexes={INDEX_NAME: _IndexModel(INDEX_NAME, 64)}, fail_on={"query"})
    store = _store(fake)
    build_index(store, fake_embeddings(), collection=COLLECTION, folder=str(HELP_DIR))

    response = HelpSearch(store, fake_embeddings(), collection=COLLECTION, min_score=0.6).search(
        "How much is delivery?"
    )

    assert response["found"] is False
    assert response["results"] == []
    assert response["error"] and "help centre" in response["error"].lower()


def test_V7_b_rebuild_failure_prints_clear_error(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A failed rebuild prints a clear error instead of crashing."""
    fake = FakePinecone(fail_on={"create_index"})
    _pinecone_env(monkeypatch, fake)
    monkeypatch.setattr(cli, "get_help_backend", config.get_help_backend)
    monkeypatch.setattr(cli, "get_embeddings", fake_embeddings)
    monkeypatch.setattr(cli, "get_collection_name", config.get_collection_name)

    cli.rebuild_index()

    output = capsys.readouterr().out.lower()
    assert "error" in output
    assert "help" in output or "pinecone" in output


def test_V8_a_key_never_in_logs_or_metadata(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The Pinecone key is read in config only and never reaches data or output."""
    fake = FakePinecone(fail_on={"query"})
    _pinecone_env(monkeypatch, fake)
    store = config.get_help_backend()
    build_index(store, fake_embeddings(), collection=COLLECTION, folder=str(HELP_DIR))

    assert API_KEY not in repr(store)
    assert all(API_KEY not in str(metadata) for _, metadata in fake.vectors[COLLECTION].values())

    response = HelpSearch(store, fake_embeddings(), collection=COLLECTION).search("delivery")
    monkeypatch.setattr(cli, "get_help_backend", lambda: store)
    monkeypatch.setattr(cli, "get_embeddings", fake_embeddings)
    monkeypatch.setattr(cli, "get_collection_name", config.get_collection_name)
    cli.rebuild_index()
    output = capsys.readouterr().out

    assert API_KEY not in str(response)
    assert API_KEY not in output
