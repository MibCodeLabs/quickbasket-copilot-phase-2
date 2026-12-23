"""Settings and chat model construction for the QuickBasket support copilot."""

from __future__ import annotations

import os
import sys
from typing import Any

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.rate_limiters import InMemoryRateLimiter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from qdrant_client import QdrantClient

DEFAULT_STORE_TODAY = "2026-12-21"
DEFAULT_REQUESTS_PER_MINUTE = 6
DEFAULT_EMBEDDING_MODEL = "gemini-embedding-001"
DEFAULT_EMBEDDING_DIM = 768
DEFAULT_QDRANT_PATH = "qdrant_data"
DEFAULT_VECTOR_BACKEND = "qdrant"
DEFAULT_COLLECTION = "quickbasket_help"
DEFAULT_PINECONE_INDEX = "quickbasket-help"
DEFAULT_PINECONE_CLOUD = "aws"
DEFAULT_PINECONE_REGION = "us-east-1"
MAX_RETRIES = 3


def _setting(name: str, default: str = "") -> str:
    """Read one setting from the environment, trimmed."""
    load_dotenv()
    return os.getenv(name, default).strip()


def _requests_per_minute() -> float:
    """Return the configured request rate, or a safe default if it is invalid."""
    raw = _setting("REQUESTS_PER_MINUTE", str(DEFAULT_REQUESTS_PER_MINUTE))
    try:
        value = float(raw)
    except ValueError:
        return float(DEFAULT_REQUESTS_PER_MINUTE)
    return value if value > 0 else float(DEFAULT_REQUESTS_PER_MINUTE)


def _embedding_dim() -> int:
    """Return the configured embedding size, or 768 when it is invalid."""
    raw = _setting("EMBEDDING_DIM", str(DEFAULT_EMBEDDING_DIM))
    try:
        value = int(raw)
    except ValueError:
        return DEFAULT_EMBEDDING_DIM
    return value if value > 0 else DEFAULT_EMBEDDING_DIM


def store_today() -> str:
    """Return the store's 'today' date as set in the environment."""
    return _setting("STORE_TODAY", DEFAULT_STORE_TODAY)


def get_model() -> BaseChatModel:
    """Build the chat model named in the settings.

    The model name and key come only from the environment, never from code.
    Retries and a rate limiter keep calls inside the free-tier limit.
    Temperature is deliberately left unset so the model's default is used.

    Raises:
        ValueError: If the API key or the model name is missing.
    """
    api_key = _setting("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError(
            "GOOGLE_API_KEY is missing. Copy .env.example to .env and add your key."
        )

    model_name = _setting("MODEL")
    if not model_name:
        raise ValueError(
            "MODEL is missing. Copy .env.example to .env and set MODEL, e.g. "
            "google_genai:gemini-3.1-flash-lite."
        )

    limiter = InMemoryRateLimiter(
        requests_per_second=_requests_per_minute() / 60,
        check_every_n_seconds=0.1,
        max_bucket_size=1,
    )
    return init_chat_model(
        model_name,
        api_key=api_key,
        max_retries=MAX_RETRIES,
        rate_limiter=limiter,
    )


def get_embeddings() -> GoogleGenerativeAIEmbeddings:
    """Build the embedding model named in the Phase 2 settings.

    The model and API key come only from the environment. The size is
    `EMBEDDING_DIM` (768 for Gemini). No task type is set: LangChain marks
    pages and questions correctly.

    Raises:
        ValueError: If the API key or the embedding model name is missing.
    """
    api_key = _setting("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError(
            "GOOGLE_API_KEY is missing. Copy .env.example to .env and add your key."
        )
    model_name = _setting("EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL)
    if not model_name:
        raise ValueError(
            "EMBEDDING_MODEL is missing. Copy .env.example to .env and set it."
        )
    return GoogleGenerativeAIEmbeddings(
        model=model_name,
        api_key=api_key,
        output_dimensionality=_embedding_dim(),
    )


def get_vector_client() -> QdrantClient:
    """Build the Qdrant client from the settings.

    With `QDRANT_URL` set, use the cloud cluster and `QDRANT_API_KEY`.
    Otherwise use the local `QDRANT_PATH` folder. No key is written to code.
    """
    url = _setting("QDRANT_URL")
    if url:
        return QdrantClient(url=url, api_key=_setting("QDRANT_API_KEY") or None)
    return QdrantClient(path=_setting("QDRANT_PATH", DEFAULT_QDRANT_PATH))


def _backend() -> str:
    """Return the selected vector backend, or raise a clear configuration error."""
    name = _setting("VECTOR_BACKEND", DEFAULT_VECTOR_BACKEND).lower()
    if name not in ("qdrant", "pinecone"):
        raise ValueError(f"VECTOR_BACKEND must be 'qdrant' or 'pinecone', got {name!r}.")
    return name


def get_collection_name() -> str:
    """Return the collection or Pinecone namespace named in the settings."""
    if _backend() == "pinecone":
        return _setting("PINECONE_NAMESPACE") or _setting("QDRANT_COLLECTION", DEFAULT_COLLECTION)
    return _setting("QDRANT_COLLECTION", DEFAULT_COLLECTION)


def get_help_backend() -> Any:
    """Build the configured vector backend for help indexing and search.

    Qdrant stays the default and returns ``get_vector_client()`` so the Phase 2
    contract is unchanged. ``VECTOR_BACKEND=pinecone`` builds the Pinecone
    adapter using keys read only here from ``.env`` (G18).
    """
    if _backend() == "qdrant":
        return get_vector_client()
    try:
        from copilot.pinecone_store import PineconeHelpStore
    except ImportError as exc:
        raise ImportError(
            "VECTOR_BACKEND=pinecone needs the pinecone package: run 'uv add pinecone'."
        ) from exc
    return PineconeHelpStore(
        api_key=_setting("PINECONE_API_KEY"),
        index_name=_setting("PINECONE_INDEX", DEFAULT_PINECONE_INDEX),
        cloud=_setting("PINECONE_CLOUD", DEFAULT_PINECONE_CLOUD),
        region=_setting("PINECONE_REGION", DEFAULT_PINECONE_REGION),
        embeddings=get_embeddings(),
    )


def rag() -> None:
    """Make one real embedding and check the configured vector store."""
    try:
        backend = _backend()
    except ValueError as exc:
        print(f"Configuration error: {exc}")
        return
    try:
        vector = get_embeddings().embed_query("QuickBasket copilot ready.")
    except Exception as exc:
        print(f"Embedding error: {exc}")
        return
    print(len(vector))
    if backend == "pinecone":
        try:
            store = get_help_backend()
            if store.index_exists():
                print("Pinecone OK")
            else:
                print(
                    f"Pinecone index {store.index_name} is missing; "
                    "run 'python -m copilot.cli rebuild-index'."
                )
        except Exception as exc:
            print(f"Pinecone error: {exc}")
        return
    try:
        get_vector_client().get_collections()
    except Exception as exc:
        print(f"Qdrant error: {exc}")
        return
    print("Qdrant OK")


def main(argv: list[str] | None = None) -> None:
    """Check the chat model, or run the Phase 2 `rag` check."""
    args = sys.argv[1:] if argv is None else argv
    if args and args[0] == "rag":
        rag()
        return
    try:
        model = get_model()
    except (ValueError, ImportError) as exc:
        print(f"Configuration error: {exc}")
        return
    reply = model.invoke("Reply with exactly: QuickBasket copilot ready.")
    print(reply.content)


if __name__ == "__main__":
    main()
