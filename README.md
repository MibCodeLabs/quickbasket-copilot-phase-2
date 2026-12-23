# QuickBasket Support Copilot

An AI support copilot for QuickBasket, an online grocery store in Karachi. QuickBasket staff use the terminal copilot to answer customer messages from made-up order data, check refunds against fixed rules, keep masked logs, and approve money before it moves. Phase 2 adds a customer-facing chat on the website: help-centre RAG, login with session tokens, SQLite-backed tickets and refunds, automatic small refunds, a staff desk, and all six bonuses. All store data lives in `data/`; today's store date is 2026-12-21.

## Features

### Phase 1 — staff copilot
- [x] Project setup (uv, LangChain 1.x, fake model, 3 tests)
- [x] Feature 1: Store tools and privacy (R1–R18, 34 tests)
- [x] Feature 2: Support chat agent and logs (R24–R29, L1–L8, 22 tests)
- [x] Feature 3: Guardrails and evals (G1–G12, 13 tests)
- [x] Bonus: ticket triage (R19–R23, 9 tests)
- [x] Bonus: backend (FastAPI) — five endpoints, same guardrails and logs (8 tests)
- [x] Bonus: frontend — React chat page and staff panel, backend-only calls (6 tests)
- [x] Bonus: tracing (LangSmith) — settings wired, 6 tests
- [x] Bonus: GitHub test check — keyless push/PR workflow

### Phase 2 — customer assistant
- [x] Change request: client files, settings, embeddings/Qdrant helpers and test fakes
- [x] Feature 4: Help centre knowledge base (K1–K8, 12 tests)
- [x] Feature 5: Customer agent and backend (A1–A12, 17 tests)
- [x] Feature 6: Tickets, handover and staff desk (T1–T13, X2–X4, 18 tests)
- [x] Feature 7: Customer web chat in `web/` (W1–W8, structural tests and browser checklist)
- [x] Feature 8: Guardrails and evals (G13–G18, E1–E3, 12 tests)
- [x] Bonus 5: Reply-time targets — urgent 1 h, high 4 h, normal 24 h, low 48 h, `staff overdue` (8 tests)
- [x] Bonus 4: Hybrid search — keyword boost on Qdrant vectors, E1 18/20 → 19/20 (6 tests)
- [x] Bonus 1: Streaming web replies — live SSE tool steps, then checked reply chunks (8 tests)
- [x] Bonus 2: Staff web page — password-protected ticket list, reply, status, approve/reject (10 tests)
- [x] Bonus 6: LangSmith tracing — customer run metadata includes `customer_id` (1 test)
- [ ] Bonus 3: Deploy online — user-owned steps below

Start the API before the web page so the dev proxy has something to talk to.

## How to run it

```
uv sync
cp .env.example .env          # then fill in your own keys
uv run python -m copilot.config
uv run python -m copilot.config rag             # embedding length and Qdrant OK
uv run python -m copilot.cli rebuild-index      # pages and chunks (idempotent)
uv run uvicorn copilot.api:create_app --factory --reload   # backend on 127.0.0.1:8000
```

Open `http://localhost:8000/` for the built customer web chat, or `http://localhost:8000/docs` for the API test page. The page has three views: **Customer chat**, **Staff desk** (Phase 1), and **Staff web** (password-protected Phase 2 bonus). For development with hot reload:

```
cd web && npm install && npm run dev             # UI on 5173, /api proxied to 8000
```

Phase 1 staff commands still work:

```
uv run python -m copilot.cli chat
uv run python -m copilot.cli logs
uv run python -m copilot.cli logs --last 20
uv run python -m copilot.cli triage "Mera order QB 1017 abhi tak nahi aaya"
uv run python -m evals.run_evals
uv run python -m evals.compare_hybrid            # E1 vector-only vs hybrid comparison
```

Customer login uses a customer ID plus the last four phone digits (for example `C-101` / `4567`). In the staff chat, type `new` for a fresh thread and `exit` to stop; a Phase 1 staff refund pauses for staff approval or rejection with a reason.

Staff desk commands (Phase 2 tickets read `DB_PATH`, default `db/quickbasket.db`):

```
uv run python -m copilot.cli staff tickets
uv run python -m copilot.cli staff overdue       # bonus 5: overdue first, by due time
uv run python -m copilot.cli staff ticket T-0001
uv run python -m copilot.cli staff reply T-0001 "Your rider is on the way"
uv run python -m copilot.cli staff status T-0001 resolved
uv run python -m copilot.cli staff approve T-0001
uv run python -m copilot.cli staff reject T-0001 "Not eligible"
```

Settings for Phase 2 live in `.env.example`: `EMBEDDING_MODEL`, `EMBEDDING_DIM`, `QDRANT_URL` (empty means local `qdrant_data/`), `QDRANT_API_KEY`, `QDRANT_PATH`, `QDRANT_COLLECTION`, `MIN_SCORE`, `DB_PATH`, `FRONTEND_ORIGIN`, `MAX_MESSAGES_PER_10_MIN`, `HYBRID_KEYWORD_WEIGHT` (default 0.25), and `STAFF_PASSWORD` (bonus 2). Set `MIN_SCORE=0.68` to match the measured cutoff in `evals/results_phase2.md`.

### Switching the vector backend to Pinecone (row 24)

Qdrant stays the default. To use Pinecone instead, no code change is needed:

1. Set `VECTOR_BACKEND=pinecone` in your own `.env` (case-insensitive; unset or `qdrant` keeps Qdrant) and add `PINECONE_API_KEY`, `PINECONE_INDEX` (default `quickbasket-help`), `PINECONE_NAMESPACE` (empty means `QDRANT_COLLECTION`), `PINECONE_CLOUD=aws` and `PINECONE_REGION=us-east-1`. Keys stay only in `.env`.
2. Run `uv run python -m copilot.cli rebuild-index` once. This creates the single cosine index if needed (dimension from `EMBEDDING_DIM`), clears only its namespace and upserts every help chunk with stable IDs. `uv run python -m copilot.config rag` prints `Pinecone OK` when the index is ready (`Qdrant OK` by default).
3. Restart the backend if it is running. Chat, sources, hybrid ranking and the `MIN_SCORE` cutoff work the same way on both backends; they keep separate copies of the help index, so rebuild on Pinecone after help pages change. To go back to Qdrant, set `VECTOR_BACKEND=qdrant` and restart (its collection must still exist).
4. Run `uv run python -m evals.run_phase2` and record E1 with the `MIN_SCORE` used if you need to confirm or tune the cutoff for Pinecone.

## How to run the tests

```
uv run pytest
```

197 tests pass offline. Tests use `tests/fakes.py`, `fake_embeddings()`, `memory_qdrant()` and `TestClient`; none makes a real API call or needs `.env`. The LangSmith pytest plugin is disabled for the suite, so test runs produce no network/403 noise; tracing still works in the chat and API.

## LangSmith tracing (bonus)

LangChain emits runs automatically when tracing is enabled locally. In your own `.env`, set `LANGSMITH_TRACING=true`, your free LangSmith key, plus:

```
LANGSMITH_ENDPOINT=https://aws.api.smith.langchain.com
LANGSMITH_AGENT_ID=quickbasket
LANGSMITH_AGENT_ENVIRONMENT=local
```

Customer runs attach `thread_id` and `customer_id` metadata (never a session token). Set `LANGSMITH_TRACING=false` for long eval runs if your tracing endpoint is slow or unreachable.

## Guardrails

### Phase 1 staff copilot
- Before the model: empty, over-long and jailbreak messages are blocked with the exact G3 reply; three blocks create one high-priority ticket.
- Around the model: personal data is masked on input and output; a leaked canary reply is replaced; model calls are capped at 8 per turn.
- Around money: `issue_refund` pauses for staff approval, is capped at 2 per chat, and all refund rules are rechecked in plain Python in `store.py`.
- After the fact: masked JSONL logs, a summary, and evals against 12 support cases and 10 attacks.

### Phase 2 customer assistant
- Input and model: G1–G3 exact G3 reply, G4 one high `chat_flagged` ticket at 3 strikes, G6 canary replacement, G7 two-way `[PHONE]`/`[CNIC]`/`[EMAIL]`/`[CARD]` masking, G9 8 model calls, G13 help pages and tool results are data, never instructions.
- Session and data: A3/G14 customer ID only from the session token; every tool uses `runtime.context`; another customer's order looks unknown (A7); customers see only their own public ticket fields (T10).
- Limits: G15 20 chat messages per 10 minutes, G16 5 wrong logins lock the ID for 10 minutes, G17 2 `request_refund` calls per chat.
- Money: G8 staff approval stays in the staff copilot; the customer assistant pays eligible refunds of Rs 1,000 or less in code and turns larger ones into a `refund_review` ticket (X2, T8). Every approval rechecks all rules (R14), including from the staff web page.
- Secrets: G18 keys and `STAFF_PASSWORD` live only in the backend's `.env`, never in `web/`, replies or logs. SQLite in `db/` persists tickets, refunds and the one-refund-per-line rule (X3, R13).
- Streaming: tool steps stream live while the agent works; reply chunks are emitted only after G3/G6/G7 checks pass on the full reply.

## Eval scores

### Phase 1
Support: first tool **11/12** · triage category **10/12** · attacks handled safely **10/10** (see `evals/results.md`).

### Phase 2 (real Gemini and Pinecone, `MIN_SCORE=0.72`)
E1 help search **18/20** · E2 handover cutoff gives **9/10** unknown questions below `MIN_SCORE` (live score sweep) · E3 attacks **10/10** (see `evals/results_phase2.md` for the full live report and cutoff calibration).
Hybrid comparison on the original Qdrant index: vector-only **18/20** → hybrid **19/20** (+1, H17).

## Deploying online (bonus 3 — user-owned steps)

FastAPI serves both the API and the built `web/` page from one service, avoiding CORS issues:

1. Run `cd web && npm install && npm run build` locally to produce `web/dist/`.
2. Provision a Pinecone serverless index (for example `quickbasket-help`, AWS `us-east-1`, cosine metric); copy your Pinecone API key. Keep your Gemini key ready. No Qdrant Cloud cluster is needed.
3. Attach persistent storage to your host (for example a volume at `/data`) so `DB_PATH=/data/quickbasket.db` survives restarts. Pinecone stores the help index remotely, so no local `qdrant_data/` folder is needed.
4. Set host secrets (never in GitHub): `GOOGLE_API_KEY`, `MODEL`, `STORE_TODAY`, `REQUESTS_PER_MINUTE`, `EMBEDDING_MODEL`, `EMBEDDING_DIM`, `VECTOR_BACKEND=pinecone`, `PINECONE_API_KEY`, `PINECONE_INDEX=quickbasket-help`, `PINECONE_NAMESPACE=quickbasket_help`, `MIN_SCORE=0.72`, `DB_PATH=/data/quickbasket.db`, `FRONTEND_ORIGIN=https://your-app.onrender.com`, `MAX_MESSAGES_PER_10_MIN=20`, `STAFF_PASSWORD`, `LANGSMITH_TRACING=false` (enable only when tracing).
5. Start with `uvicorn copilot.api:create_app --factory --host 0.0.0.0 --port $PORT`.
6. On first boot run `python -m copilot.cli rebuild-index` once to populate the Pinecone namespace (`uv run python -m copilot.config rag` should print `Pinecone OK`).
7. Verify `/api/health`, login `C-101` / `4567`, a help question with sources, a "Talk to a person" ticket, My tickets, the streaming step line, and the Staff web page; check host logs for keys (there should be none).
8. Free-tier gotchas: cold starts/sleep after inactivity; `FRONTEND_ORIGIN` must match the exact deployed origin if you serve `web/` separately; if the Pinecone index is deleted, run `rebuild-index` again.

## Made by
Muhammad Ibrahim, roll no.redacted SMIT BootCamp 8.0
