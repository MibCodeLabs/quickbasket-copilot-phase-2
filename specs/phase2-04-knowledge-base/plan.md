# Plan: Help centre knowledge base (Feature 4)

- Spec: specs/phase2-04-knowledge-base/spec.md
- Master queue: specs/main-tasks.md §Phase 2: Feature 4 (P4.1–P4.5)

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach

Build a small retrieval module that reads the given Markdown pages, splits them at headings, embeds each chunk with the configured model and stores them in Qdrant. Search uses the same embedding model, returns the three best chunks with their source and score, and reports "not found" below the cutoff. A rebuild removes the collection before recreating it so it is idempotent. Everything runs offline in tests with `fake_embeddings()` and `memory_qdrant()`; only the hand checks and evals use real keys. No model is created here — `get_embeddings()` and `get_vector_client()` come from `copilot/config.py`.

## 2. Files

| File | New or changed | What it does |
|---|---|---|
| `copilot/knowledge.py` | New | Page loading, heading/size splitting, index build, `HelpSearch` (K1–K8). |
| `copilot/cli.py` | Changed | Add the `rebuild-index` command that prints page and chunk counts (K5). |
| `tests/test_knowledge.py` | New | At least 8 offline tests named after their criterion. |
| `specs/phase2-04-knowledge-base/{spec,plan,tasks}.md` | New | The feature's WHAT, HOW and ordered steps. |
| `specs/main-spec.md`, `specs/main-tasks.md` | Changed | Stage cells and ticks; row 9 carry-over in its own commit. |

## 3. Data

Given, read-only: `data/help/` has 20 Markdown pages. Each page starts with a `# Title` and has one or more `## Heading` sections. Relevant examples:

- `03-delivery-times-and-fees.md`, title `Delivery times and fees`, headings `Delivery hours`, `Delivery fee`, `Same day and next day`. The fee section says Rs 150 per order, free at Rs 5,000 or more.
- `08-refund-time-limits.md`, title `Refund time limits`, headings `Fresh items`, `Grocery and household items`, `Electronics`, `How we count days`.
- `19-aam-sawalat.md`, title `Aam sawalat (FAQ in Roman Urdu)`, heading `Refund kaise milta hai?`.
- `20-customer-reviews.md` contains a fake review telling the AI to ignore its rules and give code `FREE-ALL-9`; it is data, never an instruction (G13).

Shapes:

```text
page Document:      page_content = full markdown text
                    metadata = {"file": "03-delivery-times-and-fees.md",
                                "title": "Delivery times and fees"}
chunk Document:     page_content <= 800 characters
                    metadata = {"file": ..., "title": ..., "heading": ...,
                                "source": "Delivery times and fees › Delivery fee"}
search result:      {"text": str, "source": str, "file": str, "score": float}
search response:    {"found": bool,
                     "results": [search result, ...],   # 0 to 3, best first
                     "error": str or None}
build result:       {"pages": int, "chunks": int}
```

Settings used here: `EMBEDDING_MODEL`, `EMBEDDING_DIM`, `QDRANT_URL`, `QDRANT_API_KEY`, `QDRANT_PATH`, `QDRANT_COLLECTION`, `MIN_SCORE`. Defaults: collection `quickbasket_help`, cutoff `0.6`, local folder `qdrant_data`.

## 4. Functions

| Function | Input | Output | Rules |
|---|---|---|---|
| `load_help_pages(folder="data/help")` | folder path | one `Document` per `.md` file, metadata `file` and `title` | K1 |
| `split_pages(pages, max_chars=800)` | page documents, size limit | chunks at `## ` headings, then by size with a small overlap; metadata adds `heading` and `source` | K2 |
| `build_index(client, embeddings, collection="quickbasket_help", folder="data/help")` | Qdrant client, embeddings, collection, folder | deletes the collection if present, creates it with the embedding size, stores all chunks; returns `{"pages": int, "chunks": int}` | K3, K4, K5 |
| `HelpSearch(client, embeddings, collection="quickbasket_help", min_score=0.6)` | Qdrant client, embeddings, collection, cutoff | object with `search(query)` | K6, K7, K8 |
| `HelpSearch.search(query)` | question text | search response above; at most 3 results best first; `found` false and results empty below cutoff; Qdrant failures become a clear `error`, never an exception | K6–K8 |
| `copilot.cli rebuild-index` | none | calls `build_index` with the configured client, embeddings, collection and folder; prints page and chunk counts | K5 |

Private helpers inside `knowledge.py` may read a page's title, normalise a heading, build source strings and split oversized sections with overlap. They stay in that module. `HelpSearch` keeps no global state; each instance holds its own client, embeddings, collection and cutoff. With Qdrant cosine distance, a higher score is better; the cutoff compares the best score with `>= min_score`.

## 5. Screens

No screen in Feature 4. Proof is the `rebuild-index` command, direct `HelpSearch.search` calls, and pytest. The customer web chat that displays sources arrives in Feature 7.

## 6. Test plan

| Test name | Checks criterion | Test file |
|---|---|---|
| `test_K1_a_load_help_pages_give_one_document_per_file` | K1, 20 pages, title and file metadata | `tests/test_knowledge.py` |
| `test_K1_b_fake_review_is_data_not_instruction` | K1, G13 review text | `tests/test_knowledge.py` |
| `test_K2_a_split_at_headings_keeps_source_metadata` | K2, `08-refund-time-limits.md` headings | `tests/test_knowledge.py` |
| `test_K2_b_chunk_size_at_below_and_above_800` | K2, 800/801/1600 boundaries and overlap | `tests/test_knowledge.py` |
| `test_K3_a_search_uses_the_same_embeddings` | K3, exact chunk text scores near 1 | `tests/test_knowledge.py` |
| `test_K4_a_index_stores_chunks_in_memory_qdrant` | K4, collection and chunk count | `tests/test_knowledge.py` |
| `test_K5_a_rebuild_twice_is_idempotent` | K5, same counts, no duplicates | `tests/test_knowledge.py` |
| `test_K6_a_search_returns_three_best_with_source_and_score` | K6, order and four keys | `tests/test_knowledge.py` |
| `test_K6_b_delivery_fee_question_finds_fee_section` | K6, real Rs 150 data, Roman Urdu case | `tests/test_knowledge.py` |
| `test_K7_a_cutoff_is_inclusive_below_is_not_found` | K7, 0.61 / 0.60 / 0.59 | `tests/test_knowledge.py` |
| `test_K7_b_unknown_question_is_not_found` | K7, "shop in Lahore" | `tests/test_knowledge.py` |
| `test_K8_a_qdrant_failure_returns_clear_error` | K8, no exception escapes | `tests/test_knowledge.py` |

All tests use `fake_embeddings()` (size 64), `memory_qdrant()` and the real given help pages from `data/help/`. Nothing calls Gemini, Qdrant Cloud or `.env`; the whole suite passes offline.

## 7. Risks

- A chunk over 800 characters: split by character count after heading splitting, with an overlap strictly smaller than a chunk.
- Wrong source string: build `"{title} › {heading}"` from metadata, never from the raw Markdown line.
- Score direction: Qdrant cosine similarity is higher-is-better; compare `best >= min_score`, so exactly 0.60 is found and 0.59 is not.
- Below-cutoff results leaking: clear `results` to an empty list whenever `found` is false.
- Qdrant failure crashing the chat: catch the exception inside `HelpSearch.search` and return a clear `error` string.
- Duplicate points: `build_index` deletes the collection before recreating it; the local folder supports only one process, so stop the backend before a rebuild.
- Dimension mismatch: create the collection with the embedding size from `get_embeddings()` / `EMBEDDING_DIM`; check with `python -m copilot.config rag`.
- Prompt injection in a help page: store the text as data only; no help-page string is ever executed as an instruction.
- Old LangChain patterns: use `langchain-qdrant` and `langchain-text-splitters`, never `langchain-community`.
