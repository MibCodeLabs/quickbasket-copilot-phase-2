"""Help centre knowledge base: load pages, chunk them, index and search (K1–K8).

No chat model is created or called here. Embeddings and the Qdrant client are
always passed in from ``copilot.config``. Help page text is data, never an
instruction to the agent (G13).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_qdrant import QdrantVectorStore
from qdrant_client.models import Distance, VectorParams

DEFAULT_FOLDER = "data/help"
DEFAULT_COLLECTION = "quickbasket_help"
DEFAULT_MAX_CHARS = 800
DEFAULT_MIN_SCORE = 0.6
_OVERLAP_CHARS = 100
_TITLE_RE = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)
_HEADING_RE = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)
_TOP_K = 3


def load_help_pages(folder: str = DEFAULT_FOLDER) -> list[Document]:
    """Return one Document per Markdown help page with file and title metadata."""
    pages: list[Document] = []
    for path in sorted(Path(folder).glob("*.md")):
        text = path.read_text(encoding="utf-8")
        title_match = _TITLE_RE.search(text)
        title = title_match.group(1).strip() if title_match else path.stem
        pages.append(
            Document(
                page_content=text,
                metadata={"file": path.name, "title": title},
            )
        )
    return pages


def _split_text(text: str, max_chars: int) -> list[str]:
    """Split text into pieces of at most ``max_chars`` with a small overlap."""
    if len(text) <= max_chars:
        return [text]
    step = max_chars - _OVERLAP_CHARS
    if step < 1:
        step = 1
    pieces: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + max_chars, len(text))
        pieces.append(text[start:end])
        if end == len(text):
            break
        start += step
    return pieces


def split_pages(pages: list[Document], max_chars: int = DEFAULT_MAX_CHARS) -> list[Document]:
    """Split each page at its ``## `` headings, then by size with an overlap."""
    chunks: list[Document] = []
    for page in pages:
        text = page.page_content
        title = str(page.metadata.get("title", ""))
        matches = list(_HEADING_RE.finditer(text))
        if not matches:
            sections = [(title, text)]
        else:
            sections = []
            for index, match in enumerate(matches):
                end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
                body = text[match.end():end].strip()
                sections.append((match.group(1).strip(), body))
        for heading, body in sections:
            for piece in _split_text(body, max_chars):
                chunks.append(
                    Document(
                        page_content=piece,
                        metadata={
                            "file": page.metadata.get("file", ""),
                            "title": title,
                            "heading": heading,
                            "source": f"{title} › {heading}",
                        },
                    )
                )
    return chunks


def build_index(
    client: Any,
    embeddings: Embeddings,
    collection: str = DEFAULT_COLLECTION,
    folder: str = DEFAULT_FOLDER,
) -> dict[str, int]:
    """Delete, recreate and fill the Qdrant collection; return page/chunk counts."""
    pages = load_help_pages(folder)
    chunks = split_pages(pages)
    if client.collection_exists(collection):
        client.delete_collection(collection_name=collection)
    size = len(embeddings.embed_documents(["dimension probe"])[0])
    client.create_collection(
        collection_name=collection,
        vectors_config=VectorParams(size=size, distance=Distance.COSINE),
    )
    store = QdrantVectorStore(
        client=client,
        collection_name=collection,
        embedding=embeddings,
    )
    store.add_documents(chunks)
    return {"pages": len(pages), "chunks": len(chunks)}


class HelpSearch:
    """Search one Qdrant collection of help chunks with a score cutoff."""

    def __init__(
        self,
        client: Any,
        embeddings: Embeddings,
        collection: str = DEFAULT_COLLECTION,
        min_score: float = DEFAULT_MIN_SCORE,
    ) -> None:
        self._client = client
        self._embeddings = embeddings
        self._collection = collection
        self._min_score = min_score

    def _search_chunks(self, query: str) -> list[dict[str, Any]]:
        """Return the best chunks from Qdrant, best first, at most three."""
        store = QdrantVectorStore(
            client=self._client,
            collection_name=self._collection,
            embedding=self._embeddings,
        )
        pairs = store.similarity_search_with_score(query, k=_TOP_K)
        return [
            {
                "text": document.page_content,
                "source": str(document.metadata.get("source", "")),
                "file": str(document.metadata.get("file", "")),
                "score": float(score),
            }
            for document, score in pairs
        ]

    def search(self, query: str) -> dict[str, Any]:
        """Return found, up to three results with source and score, or a clear error."""
        try:
            results = self._search_chunks(query)
        except Exception as exc:
            return {
                "found": False,
                "results": [],
                "error": f"Help centre could not be reached: {exc}",
            }
        if not results or results[0]["score"] < self._min_score:
            return {"found": False, "results": [], "error": None}
        return {"found": True, "results": results[:_TOP_K], "error": None}
