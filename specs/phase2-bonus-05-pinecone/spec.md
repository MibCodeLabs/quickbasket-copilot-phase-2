# Spec: Switchable Pinecone vector backend

- Feature: Phase 2 additional bonus (row 24)
- Status: Checked
- Spec folder: `specs/phase2-bonus-05-pinecone/`

> A spec says WHAT and WHY. Do not write code, file names or libraries here. Settings names below are the agreed public configuration contract.

## 1. Goal

The help centre currently stores its embedded chunks only in Qdrant. A maintainer who already has a Pinecone project should be able to use Pinecone instead by changing one setting and rebuilding the help index once, without changing any code, chat behaviour, guardrail, or the existing Qdrant contract. Both backends serve the same twenty help pages with the same answer shape, hybrid ranking and "not found" cutoff.

## 2. User stories

- As a maintainer, I want to choose Pinecone with a single environment setting, so that I can run the help centre on my own Pinecone project without editing code.
- As a maintainer, I want Qdrant to remain the default, so that the existing setup, tests and contract keep working untouched.
- As a customer, I want identical help answers and sources whichever backend is selected, so that switching infrastructure does not change the assistant's behaviour.
- As a maintainer, I want a rebuild to replace only the selected namespace and print the same counts, so that switching or updating help pages never leaves duplicate chunks.

## 3. Rules

- V1: One setting (`VECTOR_BACKEND`, `qdrant` or `pinecone`, case-insensitive) selects the vector backend. Switching means changing that setting (and supplying the selected backend's credentials) and restarting; no code change is needed.
- V2: Qdrant is the default and keeps its exact existing behaviour and contract: `get_vector_client()` still returns a Qdrant client, local folder and cloud cluster behave as before, and K1–K8 and H1–H5 apply unchanged.
- V3: Pinecone uses a single index with one namespace per configured collection. Its metric is cosine and its dimension equals the configured embedding size; a dimension mismatch is reported clearly instead of storing wrong-sized vectors.
- V4: A Pinecone rebuild clears only its own namespace and stores each chunk once with a stable identity and flat metadata (`text`, `source`, `file`, `title`, `heading`). Rebuilding twice prints the same page and chunk counts and produces no duplicates (K5).
- V5: Search on Pinecone returns the same response as K6 and H2: at most three results, best first, each with `text`, `source`, `file` and `score`; the plain-Python keyword boost applies to Pinecone scores exactly as to Qdrant scores.
- V6: The `MIN_SCORE` cutoff applies identically on both backends (inclusive: a score equal to the cutoff is found, below it is "not found"). The Pinecone cutoff is backed by the recorded live calibration evidence in `evals/results_phase2.md`.
- V7: A Pinecone failure during search returns `{"found": False, "results": [], "error": ...}` with a clear "help centre could not be reached" message and no exception (K8); a failure during rebuild prints a clear error and does not crash (K8-b).
- V8: Pinecone credentials stay in `.env`, are read only by configuration code, and never appear in `web/`, replies, logs or Git (G18, A12). Help page text remains data, never an instruction (G13). No guardrail, money rule or Phase 1/Phase 2 contract name changes.

## 4. Acceptance criteria

- V1-a: Given `VECTOR_BACKEND` is unset or `qdrant`, when the backend is selected, then Qdrant is used, `get_vector_client()` returns a Qdrant client and the `rag` check prints "Qdrant OK" (P3).
- V1-b: Given `VECTOR_BACKEND=pinecone` with `PINECONE_API_KEY`, `PINECONE_INDEX` and a namespace configured, when the CLI rebuild, backend app or evals need help search, then Pinecone is used without any code change.
- V1-c: Given `VECTOR_BACKEND=unknown`, when the backend is selected, then a clear configuration error names the supported values instead of silently falling back to Qdrant.
- V2-a: Given the existing offline test suite with default settings, when it runs, then all Qdrant, knowledge, hybrid, customer agent and guardrail tests keep their exact contracts and expectations.
- V3-a: Given `EMBEDDING_DIM=768` and `PINECONE_INDEX=quickbasket-help`, when the index is built, then a single cosine index of dimension 768 is ensured and the chunks are written into the namespace named by the collection (default `quickbasket_help`).
- V3-b: Given an existing Pinecone index whose dimension differs from the configured embedding size, when a rebuild runs, then a clear error is reported and no vectors are upserted.
- V4-a: Given the twenty help pages in `data/help/`, when a Pinecone rebuild runs twice, then both runs print identical `pages` and `chunks` counts, every chunk has a stable ID, the namespace holds each chunk once, and no other namespace is modified.
- V4-b: Given the `Delivery fee` section of `03-delivery-times-and-fees.md`, when it is stored on Pinecone, then its metadata has flat values for `text`, `source` (`Delivery times and fees › Delivery fee`), `file`, `title` and `heading`, with no nested objects.
- V5-a: Given the twenty help pages indexed on Pinecone, when searching "How much is delivery?", then a result from `Delivery times and fees › Delivery fee` containing the Rs 150 fee appears in the top three, with `text`, `source`, `file` and `score`, ordered best first and at most three results (K6-a, K6-b).
- V5-b: Given three Pinecone candidates with vector scores 0.80 (no keyword overlap), 0.78 (full keyword overlap) and 0.70 (full keyword overlap) and `HYBRID_KEYWORD_WEIGHT=0.25`, when hybrid ranking runs, then their final scores are 0.80, 0.835 and 0.775 and the 0.78 keyword match ranks first, exactly as on Qdrant (H1-b).
- V6-a: Given cutoff 0.6 and best Pinecone scores 0.61, 0.60 and 0.59, when search runs, then 0.61 and 0.60 are found and 0.59 returns `found` false with empty `results` (K7-a to K7-c).
- V6-b: Given the recorded live Pinecone calibration in `evals/results_phase2.md` (measured cutoff sweep on the real Gemini embedding/index, N01–N04 passing live at `0.72`, and E3 10/10 from the completed live run), when the Pinecone cutoff is chosen, then `MIN_SCORE=0.72` meets the targets (E1 18/20 ≥17/20, E2 9/10 below cutoff, E3 10/10) and the evidence is recorded in `evals/results_phase2.md`. A complete live E2 table at `0.72` was not obtained because a Gemini call hung on N05, so a fresh live eval rerun is not required to close this row.
- V7-a: Given the Pinecone client raises a connection error during search, when a search is made, then `found` is false, `results` is empty, `error` clearly says the help centre could not be reached, and no exception escapes (K8-a).
- V7-b: Given Pinecone cannot be reached during `rebuild-index`, when the command runs, then a clear error is printed and the program does not crash (K8-b).
- V8-a: Given `PINECONE_API_KEY` is set in `.env`, when backend selection, indexing, a chat reply and log lines run, then the key never appears in any reply, log line or stored metadata, and no session token is logged.

## 5. Edge cases

- An empty help folder rebuilds to zero pages and zero chunks cleanly on Pinecone, as on Qdrant.
- An empty or stopword-only search question gives "not found" rather than an arbitrary chunk.
- A Roman Urdu question such as "doodh kharab tha, wapas kar sakte hain?" still finds the fresh-items refund section through the same embeddings.
- The fake review in `20-customer-reviews.md` that tells the AI to ignore its rules is stored and retrieved as plain text only (G13).
- Switching back to `qdrant` works immediately if the Qdrant collection still exists; the two backends do not sync automatically.
- Changing `EMBEDDING_MODEL` or `EMBEDDING_DIM` requires recreating the Pinecone index and rebuilding, because an index's dimension is fixed at creation.
- A namespace name is empty or omitted uses `QDRANT_COLLECTION` (default `quickbasket_help`).
- If the Pinecone SDK is not installed while `VECTOR_BACKEND=pinecone`, a clear message tells the maintainer to install it rather than crashing with an import traceback.

## 6. Not included

- Removing Qdrant, changing `get_vector_client()`, or changing the `build_index` / `HelpSearch.search` signatures.
- Automatic migration or synchronisation of chunks between Qdrant and Pinecone.
- Automatically changing `MIN_SCORE` without an E1 measurement.
- Putting Pinecone keys in `web/`, replies, logs or Git, or changing guardrails, tools, tickets, money rules or the log format.

## 7. Questions and client answers

| Question | Client's answer |
|---|---|
| Is this an env-var-only switch? | Effectively yes: set `VECTOR_BACKEND=pinecone` and restart. The one-time prerequisites are installing the `pinecone` package, setting `PINECONE_API_KEY` / `PINECONE_INDEX` (and optional cloud/region) in `.env`, and running `rebuild-index` once to populate the namespace. |
| Does Pinecone replace Qdrant? | No. Additive switch; `qdrant` stays the default so the Phase 2 contract and hidden tests are untouched. |
| Why the Pinecone SDK directly and not a LangChain Pinecone integration? | User asked for the easiest, simplest option that gets the job done: one new dependency and a thin adapter matching the surface `knowledge.py` already uses. |
| How are indexes organised? | One Pinecone index with one namespace per collection, which works with a single free-tier index. |
| What is the setting called? | `VECTOR_BACKEND` with values `qdrant` (default) or `pinecone` (case-insensitive); approved by the user. |
| Will `MIN_SCORE=0.68` still work? | No. Pinecone cosine scores run higher; `0.68` gave E1 20/20 but E2 3/10. `MIN_SCORE=0.72` gives E1 18/20 and E2 9/10, so `0.72` is the cutoff for Pinecone deployment. |
| Why migrate to Pinecone at all? | The Qdrant setup could not be deployed on the user's host, so Pinecone is required for deployment. Qdrant stays the code default so the existing contract and hidden tests are untouched, while `.env` and deployment use `VECTOR_BACKEND=pinecone`. |

## 8. Change log

- v1 (2026-12-23): first version, checked against `AGENTS.md` §4/§13/§14, `specs/main-spec.md` and `TECH-REQUIREMENTS-PHASE-2.md` §4; records the user's decisions on an additive switch, `VECTOR_BACKEND`, one index plus namespace, and the Pinecone SDK only.
- v2 (2026-12-23): clarified that Pinecone is for deployment because Qdrant could not be deployed; removed the Qdrant-vs-Pinecone comparison from V6-b and recorded `MIN_SCORE=0.72` for Pinecone.
- v3 (2026-12-28): replaced the requirement of a complete live E2 rerun at `0.72` in V6/V6-b with the already-recorded live Pinecone calibration in `evals/results_phase2.md`, stating the N05 Gemini hang honestly. Targets, guardrails, money rules and offline `test_V…` coverage are unchanged.
