"""Help centre knowledge base: load pages, chunk them, index and search (K1–K8, V1–V8).

No chat model is created or called here. Embeddings and the configured vector
backend are always passed in from ``copilot.config``. Help page text is data,
never an instruction to the agent (G13).
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams

DEFAULT_FOLDER = "data/help"
DEFAULT_COLLECTION = "quickbasket_help"
DEFAULT_MAX_CHARS = 800
DEFAULT_MIN_SCORE = 0.6
_OVERLAP_CHARS = 100
_TITLE_RE = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)
_HEADING_RE = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)
_TOP_K = 3
_CANDIDATES = 10
_DEFAULT_KEYWORD_WEIGHT = 0.25
_TOKEN_RE = re.compile(r"[a-z0-9\u0600-\u06ff]+")
_STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "to", "of", "for", "in",
    "on", "at", "and", "or", "do", "does", "did", "you", "your", "we", "our",
    "i", "my", "me", "can", "could", "how", "what", "when", "where", "which",
    "who", "with", "it", "this", "that", "there", "from", "by", "about",
    "kaise", "hai", "kya", "aur", "mein", "aap", "hamare",
}


def _default_keyword_weight() -> float:
    """Read the hybrid keyword weight from settings, bounded to 0..1."""
    load_dotenv()
    try:
        raw = float(os.getenv("HYBRID_KEYWORD_WEIGHT", str(_DEFAULT_KEYWORD_WEIGHT)).strip())
    except ValueError:
        return _DEFAULT_KEYWORD_WEIGHT
    return min(1.0, max(0.0, raw))


def _tokenize(text: str) -> set[str]:
    """Return lowercase content words, ignoring common stopwords."""
    return {
        token
        for token in _TOKEN_RE.findall(text.lower())
        if token not in _STOPWORDS
    }


def _keyword_score(query: str, text: str) -> float:
    """Return the share of query content words found in the chunk text."""
    tokens = _tokenize(query)
    if not tokens:
        return 0.0
    return len(tokens & _tokenize(text)) / len(tokens)


def _combine_scores(vector_score: float, keyword_score: float, weight: float) -> float:
    """Boost the vector score with keyword overlap; never lower a good match."""
    return vector_score + weight * keyword_score * (1.0 - vector_score)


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


def _store_for(client: Any, embeddings: Embeddings, collection: str) -> Any:
    """Return the vector store matching the configured client (Qdrant or Pinecone)."""
    if isinstance(client, QdrantClient):
        return QdrantVectorStore(client=client, collection_name=collection, embedding=embeddings)
    return client.as_store(collection, embeddings)


def build_index(
    client: Any,
    embeddings: Embeddings,
    collection: str = DEFAULT_COLLECTION,
    folder: str = DEFAULT_FOLDER,
) -> dict[str, int]:
    """Delete, recreate and fill the backend collection; return page/chunk counts."""
    pages = load_help_pages(folder)
    chunks = split_pages(pages)
    if client.collection_exists(collection):
        client.delete_collection(collection_name=collection)
    size = len(embeddings.embed_documents(["dimension probe"])[0])
    client.create_collection(
        collection_name=collection,
        vectors_config=VectorParams(size=size, distance=Distance.COSINE),
    )
    store = _store_for(client, embeddings, collection)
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
        keyword_weight: float | None = None,
    ) -> None:
        self._client = client
        self._embeddings = embeddings
        self._collection = collection
        self._min_score = min_score
        weight = _default_keyword_weight() if keyword_weight is None else keyword_weight
        self._keyword_weight = min(1.0, max(0.0, float(weight)))

    def _search_chunks(self, query: str) -> list[dict[str, Any]]:
        """Return the top three hybrid-scored chunks, best first."""
        store = _store_for(self._client, self._embeddings, self._collection)
        pairs = store.similarity_search_with_score(query, k=_CANDIDATES)
        ranked: list[tuple[float, int, dict[str, Any]]] = []
        for position, (document, vector_score) in enumerate(pairs):
            keywords = _keyword_score(query, document.page_content)
            combined = _combine_scores(float(vector_score), keywords, self._keyword_weight)
            ranked.append(
                (
                    combined,
                    position,
                    {
                        "text": document.page_content,
                        "source": str(document.metadata.get("source", "")),
                        "file": str(document.metadata.get("file", "")),
                        "score": combined,
                    },
                )
            )
        ranked.sort(key=lambda item: (-item[0], item[1]))
        return [item[2] for item in ranked[:_TOP_K]]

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
