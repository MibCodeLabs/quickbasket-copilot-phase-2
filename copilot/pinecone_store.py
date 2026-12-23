"""Pinecone adapter for the help centre (V1–V8).

No chat model is created or called here. The Pinecone client and embeddings are
passed in from ``copilot.config``. Help page text is data, never an instruction
(G13). One index holds one namespace per configured collection.
"""

from __future__ import annotations

import hashlib
import time
from typing import Any

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from pinecone import Pinecone, ServerlessSpec

_BATCH_SIZE = 100
_READY_TIMEOUT_SECONDS = 30
_READY_POLL_SECONDS = 1
_METADATA_KEYS = ("file", "title", "heading", "source")


class _BoundPineconeStore:
    """One Pinecone namespace bound to an embedding model."""

    def __init__(self, index: Any, namespace: str, embeddings: Embeddings) -> None:
        self._index = index
        self._namespace = namespace
        self._embeddings = embeddings

    @staticmethod
    def _chunk_id(chunk: Document, position: int) -> str:
        """Return a stable ID so repeated rebuilds never duplicate chunks."""
        raw = "|".join(
            (
                str(chunk.metadata.get("file", "")),
                str(chunk.metadata.get("heading", "")),
                str(position),
                chunk.page_content[:80],
            )
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]

    @staticmethod
    def _metadata(chunk: Document) -> dict[str, str]:
        """Return flat string metadata; Pinecone does not allow nested values."""
        return {
            "text": chunk.page_content,
            **{key: str(chunk.metadata.get(key, "")) for key in _METADATA_KEYS},
        }

    def add_documents(self, chunks: list[Document]) -> None:
        """Embed and upsert every chunk in batches into the bound namespace."""
        if not chunks:
            return
        vectors = self._embeddings.embed_documents([chunk.page_content for chunk in chunks])
        for start in range(0, len(chunks), _BATCH_SIZE):
            batch = [
                {
                    "id": self._chunk_id(chunk, start + offset),
                    "values": [float(value) for value in vectors[start + offset]],
                    "metadata": self._metadata(chunk),
                }
                for offset, chunk in enumerate(chunks[start : start + _BATCH_SIZE])
            ]
            self._index.upsert(vectors=batch, namespace=self._namespace, show_progress=False)

    def similarity_search_with_score(self, query: str, k: int) -> list[tuple[Document, float]]:
        """Return the top k documents with cosine scores, best first."""
        vector = [float(value) for value in self._embeddings.embed_query(query)]
        response = self._index.query(
            vector=vector,
            top_k=k,
            namespace=self._namespace,
            include_metadata=True,
        )
        pairs: list[tuple[Document, float]] = []
        for match in response.matches:
            metadata = match.metadata or {}
            pairs.append(
                (
                    Document(
                        page_content=str(metadata.get("text", "")),
                        metadata={key: str(metadata.get(key, "")) for key in _METADATA_KEYS},
                    ),
                    float(match.score),
                )
            )
        return pairs


class PineconeHelpStore:
    """Pinecone backend speaking the small client surface ``knowledge.py`` uses."""

    def __init__(
        self,
        api_key: str,
        index_name: str,
        embeddings: Embeddings,
        cloud: str = "aws",
        region: str = "us-east-1",
        client: Any = None,
    ) -> None:
        if not api_key or not index_name:
            raise ValueError("PINECONE_API_KEY and PINECONE_INDEX are required for the pinecone backend.")
        self.index_name = index_name
        self._cloud = cloud
        self._region = region
        self._embeddings = embeddings
        self._client = client if client is not None else Pinecone(api_key=api_key)

    def index_exists(self) -> bool:
        """Return whether the configured Pinecone index exists."""
        return self.index_name in self._client.list_indexes().names()

    def _describe(self) -> Any:
        return self._client.describe_index(self.index_name)

    def _index(self) -> Any:
        """Target the configured index by host, waiting until it is ready."""
        deadline = time.monotonic() + _READY_TIMEOUT_SECONDS
        while True:
            description = self._describe()
            status = getattr(description, "status", None)
            ready = (
                status.get("ready", True)
                if isinstance(status, dict)
                else getattr(status, "ready", True)
            )
            if ready:
                return self._client.Index(host=description.host)
            if time.monotonic() >= deadline:
                raise RuntimeError(f"Pinecone index {self.index_name} did not become ready in time.")
            time.sleep(_READY_POLL_SECONDS)

    def collection_exists(self, collection: str) -> bool:
        """Return whether the configured index exists; namespaces are lightweight."""
        return self.index_exists()

    def delete_collection(self, collection_name: str) -> None:
        """Clear only this collection's namespace, leaving other namespaces intact."""
        if not self.index_exists():
            return
        self._index().delete(delete_all=True, namespace=collection_name)

    def create_collection(self, collection_name: str, vectors_config: Any = None) -> None:
        """Ensure a cosine index of the embedding size; reject dimension mismatches."""
        size = int(getattr(vectors_config, "size", 0))
        if self.index_exists():
            existing = int(self._describe().dimension)
            if size and existing != size:
                raise ValueError(
                    f"Pinecone index {self.index_name} has dimension {existing}, "
                    f"but the configured embeddings need {size}. Recreate the index and rebuild."
                )
            return
        self._client.create_index(
            name=self.index_name,
            dimension=size,
            metric="cosine",
            spec=ServerlessSpec(cloud=self._cloud, region=self._region),
        )
        self._index()

    def as_store(self, collection: str, embeddings: Embeddings | None = None) -> _BoundPineconeStore:
        """Bind a namespace to an embedding model for indexing and search."""
        return _BoundPineconeStore(self._index(), collection, embeddings or self._embeddings)
