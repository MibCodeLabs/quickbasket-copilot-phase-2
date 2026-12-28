# Plan: Switchable Pinecone vector backend (row 24)

- Spec: `specs/phase2-bonus-05-pinecone/spec.md`
- Master queue: `specs/main-tasks.md` §Pinecone backend (P5.1–P5.6)

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach

Keep the entire Qdrant path as the default and untouched in behaviour. Add one configuration setting, `VECTOR_BACKEND`, and a thin Pinecone adapter that implements only the small surface `copilot/knowledge.py` already calls on its client and vector store: `collection_exists`, `delete_collection`, `create_collection`, `add_documents` and `similarity_search_with_score`. `knowledge.py` dispatches store creation by client type (Qdrant client → existing `QdrantVectorStore`; Pinecone adapter → itself). Because `QdrantVectorStore` stays imported and used in the Qdrant branch, existing tests that monkeypatch it keep working. Hybrid keyword scoring, `MIN_SCORE`, K6/K7/K8 error shapes, guardrails and all contract names stay unchanged.

Use the `pinecone` Python SDK only (approved by the user); no `langchain-pinecone`, no `langchain-community`. No model or SDK client is created outside `copilot/config.py` except the injectable test fake; keys are read only there (G18).

## 2. Files

| File | New or changed | What it does |
|---|---|---|
| `specs/phase2-bonus-05-pinecone/{spec,plan,tasks}.md` | New | The feature's WHAT, HOW and ordered steps. |
| `specs/main-spec.md`, `specs/main-plan.md`, `specs/main-tasks.md` | Changed | Row 24, test prefix `test_V…`, planned HOW and ordered tasks. |
| `pyproject.toml`, `uv.lock` | Changed | `uv add pinecone` (approved). |
| `.env.example` | Changed | Documents `VECTOR_BACKEND`, `PINECONE_API_KEY`, `PINECONE_INDEX`, `PINECONE_NAMESPACE`, `PINECONE_CLOUD`, `PINECONE_REGION`. |
| `copilot/pinecone_store.py` | New | `PineconeHelpStore`: index/namespace management, deterministic upsert, cosine query mapped to LangChain documents. |
| `copilot/config.py` | Changed | Add `_backend()`, `get_collection_name()`, `get_help_backend()`; keep `get_vector_client()` exactly as is; `rag` reports the selected backend. |
| `copilot/knowledge.py` | Changed | Add `_store_for()` dispatch; `build_index` and `HelpSearch._search_chunks` call it instead of constructing `QdrantVectorStore` inline. |
| `copilot/cli.py` | Changed | `rebuild_index()` uses `get_help_backend()` and `get_collection_name()`, and prints a clear error instead of crashing (V7-b). |
| `copilot/api.py` | Changed | `_get_search()` uses `get_help_backend()` and `get_collection_name()`. |
| `evals/run_phase2.py` | Changed | E1 uses `get_help_backend()` and `get_collection_name()`. |
| `tests/test_pinecone.py` | New | Offline tests named `test_V…` using an in-memory fake Pinecone client and `fake_embeddings()`. |
| `README.md`, `evals/results_phase2.md` | Changed | Document the switch (settings, one-time rebuild) and record the Pinecone E1 score and cutoff. |

## 3. Data and settings

```dotenv
VECTOR_BACKEND=qdrant       # qdrant (default) | pinecone, case-insensitive
PINECONE_API_KEY=           # user-owned, never in Git, web/, replies or logs
PINECONE_INDEX=quickbasket-help
PINECONE_NAMESPACE=         # empty means QDRANT_COLLECTION (default quickbasket_help)
PINECONE_CLOUD=aws
PINECONE_REGION=us-east-1
```

Existing `EMBEDDING_MODEL=gemini-embedding-001`, `EMBEDDING_DIM=768`, `QDRANT_COLLECTION=quickbasket_help`, `MIN_SCORE=0.68`, `HYBRID_KEYWORD_WEIGHT=0.25` stay. One Pinecone index holds namespaces named by the collection; metadata on each vector is flat strings only (Pinecone does not allow nested metadata, and chunks are ≤800 characters so they stay well under its metadata limit):

```text
chunk:     page_content <= 800 chars
           metadata = {"file": "03-delivery-times-and-fees.md",
                       "title": "Delivery times and fees",
                       "heading": "Delivery fee",
                       "source": "Delivery times and fees › Delivery fee"}
pinecone:  {"id": "<stable sha256 prefix>", "values": [floats], "metadata": flat dict}
search:    {"found": bool,
            "results": [{"text", "source", "file", "score"}],  # 0..3, best first
            "error": str or None}
```

Score direction: Pinecone index metric `cosine` returns higher-is-better similarity, matching Qdrant `Distance.COSINE`, so `_combine_scores` and `best >= min_score` need no changes.

## 4. Functions

| Function | Input | Output | Rules |
|---|---|---|---|
| `config._backend()` | none | `"qdrant"` or `"pinecone"`; `ValueError` naming valid values otherwise | V1, V2 |
| `config.get_collection_name()` | none | `PINECONE_NAMESPACE` or `QDRANT_COLLECTION` (default `quickbasket_help`) | V3, V4 |
| `config.get_help_backend()` | none | `QdrantClient` for `qdrant`, `PineconeHelpStore` for `pinecone`; clear `ImportError`/`ValueError` when key/index/SDK missing | V1, V2, V8 |
| `config.rag()` | none | embeds one query, checks selected backend, prints `Qdrant OK` (default) or `Pinecone OK` | V1, V2 |
| `PineconeHelpStore(api_key, index_name, cloud, region, embeddings, client=None)` | settings; injectable `client` for offline tests | object with `collection_exists`, `delete_collection`, `create_collection`, `as_store(collection)` and `index_exists()` | V1, V3, V8 |
| `PineconeHelpStore.collection_exists(collection)` | namespace | True when the configured index exists | V3 |
| `PineconeHelpStore.delete_collection(collection_name=...)` | namespace | `index.delete(delete_all=True, namespace=...)`, touching no other namespace | V4 |
| `PineconeHelpStore.create_collection(collection_name=..., vectors_config=...)` | namespace, size/distance | ensure index exists with `dimension=size`, `metric="cosine"`, `ServerlessSpec(cloud, region)`; wait until ready; `ValueError` on dimension mismatch | V3 |
| `PineconeHelpStore.as_store(collection, embeddings)` | namespace, embeddings | bound object with `add_documents(chunks)` and `similarity_search_with_score(query, k)` | V4, V5 |
| `bound.add_documents(chunks)` | LangChain `Document`s | embed in batches (100), `upsert` with deterministic IDs (sha256 of `file`, `heading`, position and text prefix) and flat metadata | V4, V8 |
| `bound.similarity_search_with_score(query, k)` | question, k | `index.query(vector=..., top_k=k, namespace=..., include_metadata=True)` mapped to `(Document, float(score))` pairs | V5, V7 |
| `knowledge._store_for(client, embeddings, collection)` | client, embeddings, namespace | `QdrantVectorStore` when `isinstance(client, QdrantClient)`, else `client.as_store(collection, embeddings)` | V2, V5 |
| `cli.rebuild_index()` | none | calls `build_index(get_help_backend(), get_embeddings(), collection=get_collection_name())`; prints counts or a clear error | V1, V4, V7 |
| `api._get_search()` | none | `HelpSearch(get_help_backend(), get_embeddings(), collection=get_collection_name(), min_score=...)` | V1, V5 |
| `evals/run_phase2.py:main()` | none | builds `HelpSearch` from `get_help_backend()` and `get_collection_name()` for E1 | V6 |

`knowledge.build_index` keeps its `collection_exists` → `delete_collection` → `create_collection` sequence and its embedding dimension probe (`len(embeddings.embed_documents(["dimension probe"])[0])`), so both backends share one rebuild routine. `HelpSearch.search` keeps its try/except around `_search_chunks`, so Pinecone errors become K8 responses automatically. No global state holds clients or data; each call builds its own objects.

## 5. Test plan

All new tests live in `tests/test_pinecone.py`, pass offline, and use `fake_embeddings()` (size 64), the real 20 pages in `data/help/`, and an injectable `FakePinecone` client that stores vectors per namespace and computes cosine similarity on `query`. No test calls Pinecone Cloud, Gemini or `.env`.

| Test name | Checks criterion | What it does |
|---|---|---|
| `test_V1_a_default_backend_is_qdrant` | V1, V2 | `VECTOR_BACKEND` unset/`qdrant` → `get_vector_client()` is `QdrantClient`, `get_help_backend()` returns a Qdrant client. |
| `test_V1_b_pinecone_selected_from_env` | V1 | `VECTOR_BACKEND=pinecone` with `copilot.config.Pinecone` monkeypatched → `get_help_backend()` returns `PineconeHelpStore` using the configured index/key. |
| `test_V1_c_unknown_backend_raises_clear_error` | V1 | `VECTOR_BACKEND=unknown` → `ValueError` naming `qdrant` and `pinecone`. |
| `test_V3_a_index_created_with_cosine_and_dimension` | V3 | Build index with fake 64-dim embeddings → single serverless index, `metric="cosine"`, `dimension=64`, chunks in the configured namespace. |
| `test_V3_b_dimension_mismatch_raises_clear_error` | V3 | Existing index dimension 384 with 64-dim embeddings → clear error, no upsert. |
| `test_V4_a_rebuild_twice_is_idempotent` | V4 | Two rebuilds → identical `pages`/`chunks`, deterministic IDs, same vector count, other namespace untouched. |
| `test_V4_b_metadata_is_flat_and_complete` | V4 | Delivery fee chunk metadata has `text`, `source`, `file`, `title`, `heading`, all flat strings. |
| `test_V5_a_delivery_fee_question_finds_fee_section` | V5, K6 | Real help pages indexed in fake Pinecone → "How much is delivery?" returns ≤3 results best first with the Rs 150 fee section. |
| `test_V5_b_hybrid_boost_applies_on_pinecone` | V5, H1 | Canned candidates 0.80/no overlap, 0.78/full overlap, 0.70/full overlap → final scores 0.80, 0.835, 0.775; 0.78 ranks first. |
| `test_V6_a_cutoff_is_inclusive` | V6, K7 | Best scores 0.61 / 0.60 / 0.59 at cutoff 0.6 → found, found, not found with empty results. |
| `test_V7_a_pinecone_failure_returns_clear_error` | V7, K8 | Fake query raises connection error → `found` false, empty results, clear `error`, no exception. |
| `test_V7_b_rebuild_failure_prints_clear_error` | V7, K8-b | Fake `create_index` raises → `cli.rebuild_index` prints an error and returns without raising. |
| `test_V8_a_key_never_in_logs_or_metadata` | V8, G18 | Key from settings appears in no stored metadata, chat log line or error message. |

## 6. Risks

- **Contract drift**: `get_vector_client()` must keep returning `QdrantClient` and `knowledge.QdrantVectorStore` must stay referenced on the Qdrant branch; tests monkeypatch it.
- **Score meaning**: Pinecone index must use `metric="cosine"` so scores compare with Qdrant cosine similarity and `MIN_SCORE`; `dotproduct` would break the cutoff.
- **Namespace safety**: rebuild calls `delete(delete_all=True, namespace=...)` only — never deletes the whole index or another namespace.
- **Index dimension**: fixed at Pinecone index creation; mismatch must surface as a clear error instead of a server-side vector error.
- **Index readiness**: a newly created serverless index needs a short readiness wait before the first `Index()` call; bound the wait and fail with a clear message.
- **SDK absence**: `VECTOR_BACKEND=pinecone` without the approved `pinecone` package must raise a clear `ImportError` message, not an unhandled traceback.
- **Cutoff calibration**: Pinecone cosine scores run higher than Qdrant's, so `MIN_SCORE=0.68` gave E1 20/20 but E2 3/10; `0.72` gives E1 18/20 and E2 9/10 and is the cutoff for Pinecone deployment. The live calibration evidence in `evals/results_phase2.md` (cutoff sweep, N01–N04 live at `0.72`, E3 10/10) closes V6-b; a complete live E2 table at `0.72` was not obtained (Gemini hung on N05) and is not a closure gate.
- **uv in this workspace**: the checkout path contains a colon (`Phase 2:`), which `uv` 0.13.15 rejects as a path segment; run offline tests from a colon-free symlink workspace (e.g. `/tmp/opencode/qbtest`) if needed, without changing the project files.
- **Pre-existing clock-dependent test**: `tests/test_staff_web.py::test_SW3_tickets_and_overdue_order` fails when the real clock is later than its due-time window; report this honestly and do not change that test as part of this task.

## 7. Carry-over of merged rows

PR #12 (`docs/readme-phase-2`) merged rows 16 (Phase 2 README and results) and 22 (LangSmith tracing metadata), but `specs/main-spec.md` and `specs/main-tasks.md` still show them open. Under `AGENTS.md` §10 "Progress carry-over exception", this branch carries those two completed rows' updates in their own commit, placed after the spec → plan → tasks commits and before any tests/code commits, updating only those rows and citing PR #12 in the PR body.
