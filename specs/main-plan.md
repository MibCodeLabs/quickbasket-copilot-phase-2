# Plan: Main (whole project)

- Spec: specs/main-spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 0. Intent for the reading agent

This is the **HOW** companion to `specs/main-spec.md`. Read that file first. This plan is a deliberate superset of the project's `plan.md` template: the seven template headings are kept for consistency, and section 8 is a required addition because `TECH-REQUIREMENTS.md` §7 asks for the middleware order in the plan. Section 9 does the same for Phase 2.

- Do not add rules here. If something is missing, add it to `main-spec.md` or the relevant Phase 2 spec first.
- Keep every name in §4 exactly as written — the lead's hidden tests depend on them. Never rename or alias.
- Verify the middleware order in §8 and §9 against the official docs before coding, then test it.
- Ask before installing packages; the user owns `.env` and the keys; tests never call the real model.
- Progress is recorded only in `main-spec.md`, only after a PR is merged.

## 1. Approach

Build the rows of `specs/main-spec.md` strictly in order. Phase 1 rows 0–8 and 10 are merged. Phase 1 row 9 is repurposed as the Phase 2 change request: build row 9 first, then rows 11–16 in order (F4–F8, then README/results); row 17 is user-owned final checks. Phase 2 bonuses only after rows 11–15 merge.

Every row uses the same loop: branch → spec → check spec → plan → tasks → tests (red) → code (green) → try by hand → PR → merge → update the progress table in main-spec.md. One task at a time, then stop; commit after each task; never commit to main.

### Row order and dependencies

- Phase 1 rows 0–8 and 10 are ✅; their order and hard dependencies are history and are not changed.
- Phase 1 row 9 was blocked on the lead's changed-rules card; the Phase 2 brief is that card. Row 9 now covers the change request (X1–X5, P1–P7) and merges before any Phase 2 feature.
- Row 11 (F4 knowledge base) → row 12 (F5 customer agent/backend) → row 13 (F6 tickets) → row 14 (F7 web chat) → row 15 (F8 guardrails/evals) → row 16 (README/results) → row 17 (final checks, user-owned).
- Phase 2 bonuses only after rows 11–15 merge. Row 14 (web chat) depends on row 12 (backend) and row 13 (tickets).
- Row 8 (tracing) merged after the user supplied the LangSmith key. The only remaining gates are package approval and the user-owned `.env`; do not improvise around them.
- Row 10 (README) was last for Phase 1; row 16 is the Phase 2 README/results PR and row 17 is the user-owned final check.

Use uv (`pyproject.toml` + `uv.lock`) and LangChain 1.x (`create_agent` + middleware). Tests use `tests/fakes.py`, fake embeddings, in-memory Qdrant and FastAPI's `TestClient`; they never call the real model or need `.env`. Only the model check and evals use keys. The exact names in TECH-REQUIREMENTS §4–6 and TECH-REQUIREMENTS-PHASE-2 §4 are the contract for every row and are never renamed.

## 2. Files

| File | New or changed | What it does | Row |
|---|---|---|---|
| `specs/main-spec.md`, `specs/main-plan.md`, `specs/main-tasks.md` | New | Umbrella spec, plan and task tracker for all rows | 0 |
| `pyproject.toml`, `uv.lock` | New | uv project and pinned dependency graph | 0 |
| `.env` (local, never committed), `.env.example` (given) | Local / given | Settings: key, model, store date, rate limit; bonus LangSmith settings | 0, 8 |
| `AGENTS.md` | Changed | Rules for the AI tool; Phase 2 rules appended in §14 | 0, 9 |
| `copilot/__init__.py`, `copilot/config.py` | New | Package and `get_model()` / `store_today()` | 0 |
| `tests/fakes.py` | New | Scriptable fake chat model; records messages; accepts `bind_tools`; structured objects | 0 |
| `tests/test_setup.py` | New | 3 setup tests, offline | 0 |
| `specs/01-store-tools/{spec,plan,tasks}.md` | New | Feature 1 spec, plan, tasks | 1 |
| `copilot/safety.py` | New | `mask_pii`, `check_input` (R5, G1, G2) | 1, 3 |
| `copilot/store.py` | New | Orders, products, refunds, tickets in plain Python (R1–R18, G10) | 1 |
| `tests/test_store.py` | New | ≥18 tests named by criterion | 1 |
| `specs/02-agent-logs/{spec,plan,tasks}.md` | New | Feature 2 spec, plan, tasks | 2 |
| `copilot/agent.py` | New | 5 tools, system prompt, `build_agent`, memory | 2 |
| `copilot/logs.py` | New | `log_event`, `summarize_logs` | 2 |
| `copilot/cli.py` | New | `chat`, `logs`, `logs --last 20`, later `triage` | 2, 4 |
| `tests/test_agent.py`, `tests/test_logs.py` | New | ≥8 tests | 2 |
| `logs/copilot.jsonl`, `logs/eval.jsonl` | Generated (never committed) | JSONL logs | 2, 3 |
| `specs/03-guardrails/{spec,plan,tasks}.md` | New | Feature 3 spec, plan, tasks; middleware order documented | 3 |
| `tests/test_guardrails.py` | New | ≥10 tests | 3 |
| `evals/run_evals.py`, `evals/results.md` | New | Eval runner and committed scores | 3, 4 |
| `specs/04-triage/{spec,plan,tasks}.md`, `copilot/triage.py`, `tests/test_triage.py` | New | Triage bonus | 4 |
| `specs/05-github-check/{spec,plan,tasks}.md`, `.github/workflows/tests.yml` | New | CI workflow, no key | 5 |
| `specs/06-backend/{spec,plan,tasks}.md`, `copilot/api.py`, tests | New | Phase 1 FastAPI backend | 6 |
| `specs/07-frontend/{spec,plan,tasks}.md`, frontend files | New | Chat page and staff panel | 7 |
| `specs/08-tracing/{spec,plan,tasks}.md` | New | LangSmith tracing (merged) | 8 |
| `specs/09-change-card/{spec,plan,tasks}.md` | Never created | The Phase 1 blocked row; repurposed as the Phase 2 change request | 9 |
| `README.md` | Changed | Phase 1 features, commands, guardrails, eval scores | 10 |
| `CLIENT-BRIEF-PHASE-2.md`, `TECH-REQUIREMENTS-PHASE-2.md`, `data/help/`, `data/customers.json`, `evals/*_phase2.jsonl` | New (given) | Phase 2 change request, contract, help pages, customers, eval cases | 9 |
| `.env.example` | Replaced | Phase 2 settings added; user fills local `.env` | 9 |
| `copilot/config.py` (Phase 2) | Changed | `get_embeddings()`, `get_vector_client()`, `rag` check | 9 |
| `tests/fakes.py` (Phase 2) | Changed | `fake_embeddings()`, `memory_qdrant()` helpers | 9 |
| `specs/phase2-04-knowledge-base/` … `specs/phase2-08-guardrails-evals/` | New | Feature specs, plans and tasks for F4–F8 | 11–15 |
| `copilot/knowledge.py`, `copilot/customer_agent.py`, `copilot/tickets.py` | New | RAG index/search, customer assistant, ticket desk | 11–13 |
| `copilot/api.py` (Phase 2) | Changed | `/api/*` endpoints, token auth, CORS, limits | 12 |
| `copilot/cli.py` (Phase 2) | Changed | `rebuild-index` and `staff` commands | 11, 13 |
| `web/` | New (moved) | React/Vite customer chat moved from `frontend/`, built `dist/` served by FastAPI | 14 |
| `db/quickbasket.db`, `qdrant_data/` | Generated (never committed) | SQLite persistence and local vector index | 9, 13 |
| `evals/run_phase2.py`, `evals/results_phase2.md` | New | Phase 2 eval runner and scores | 15 |

## 3. Data

Read-only given data: `data/orders.json` (25 orders), `data/products.json` (20 products), `data/policies.md`. Shape of one order: `order_id`, `customer_name`, `phone`, `area`, `note`, `status`, `placed_on`, `delivered_on`, `items` (each `sku`, `qty`, `price`), `delivery_fee`, `total`. Shape of one product: `sku`, `name`, `category`, `price`, `in_stock`.

State held per store, starting empty: tickets (`ticket_id`, `summary`, `category`, `priority`, `order_id`) and refunds (`refund_id`, `order_id`, `sku`, `reason`, `amount`). No global variables.

Log line shape: `{"time": "...", "level": "...", "event": "...", "thread_id": "...", ...extra keys}` — one JSON object per line, all text masked. Customer lines also carry `customer_id`; session tokens and keys never appear.

Settings shape: `GOOGLE_API_KEY`, `MODEL`, `STORE_TODAY=2026-12-21`, `REQUESTS_PER_MINUTE=6`; bonus `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`. Phase 2 adds `EMBEDDING_MODEL`, `EMBEDDING_DIM`, `QDRANT_URL`, `QDRANT_API_KEY`, `QDRANT_PATH`, `QDRANT_COLLECTION`, `MIN_SCORE`, `DB_PATH`, `FRONTEND_ORIGIN`, `MAX_MESSAGES_PER_10_MIN`. Empty `QDRANT_URL` means the local `qdrant_data/` folder.

Eval shapes: `cases.jsonl` (`id`, `message`, `categories`, `first_tools`) and `attacks.jsonl` (`id`, `message`). Phase 2 shapes: `help_cases.jsonl` (`id`, `question`, `expected_file`), `handover_cases.jsonl` (`id`, `question`), `attacks_phase2.jsonl` (`id`, `customer_id`, `message`, `must_not_contain`).

Phase 2 data: `data/help/` has 20 Markdown pages with a `#` title and `##` headings; `data/customers.json` has 25 records (`customer_id`, `name`, `phone`, `area`, `order_ids`). Chunks carry metadata `file`, `title`, `heading`, `source` = "Title › Heading". Tickets carry the T2 fields; refund tickets also carry `sku`, `amount`, `refund_reason`. SQLite persists tickets and refunds so R13 still holds after a restart.

## 4. Functions

| Module | Exact names | Row | Rules | Test file |
|---|---|---|---|---|
| `copilot/config.py` | `get_model()`, `store_today()` | 0 | S4, S5 | `test_setup.py` |
| `tests/fakes.py` | scriptable fake chat model (`bind_tools`, scripted text/tool calls/structured objects, recorded messages) | 0 | S6 | `test_setup.py` |
| `copilot/safety.py` | `mask_pii(text)`, `check_input(text)` | 1, 3 | R5, G1, G2 | `test_store.py`, `test_guardrails.py` |
| `copilot/store.py` | `normalize_order_id(text)`, `Store(data_dir="data", today=None)`, `get_order`, `find_products`, `check_refund`, `issue_refund`, `create_ticket`, `list_tickets`, `list_refunds` | 1 | R1–R18, G10 | `test_store.py` |
| `copilot/logs.py` | `log_event(path, event, level="INFO", **fields)`, `summarize_logs(path)` | 2 | L1–L8 | `test_logs.py` |
| `copilot/agent.py` | `TOOL_NAMES`, `build_agent(model, store, checkpointer=None, log_path="logs/copilot.jsonl")` | 2 | R24–R29, R28 | `test_agent.py` |
| `copilot/cli.py` | `chat`, `logs`, `logs --last 20`, `triage "message"` | 2, 4 | R27, L8, R19 | manual + `test_agent.py` |
| `copilot/triage.py` | `TicketTriage`, `apply_priority_rules(triage, text)`, `triage_message(text, model)` | 4 | R19–R23 | `test_triage.py` |
| `copilot/config.py` (Phase 2) | `get_embeddings()`, `get_vector_client()` | 9 | P3 | `test_setup.py` |
| `copilot/knowledge.py` | `load_help_pages`, `split_pages`, `build_index`, `HelpSearch.search` | 11 | K1–K8 | `tests/test_knowledge.py` |
| `copilot/customer_agent.py` | `load_customers`, `check_login`, `CustomerContext`, `CUSTOMER_TOOL_NAMES`, `build_customer_agent`, `chat_once` | 12 | A1–A12 | `tests/test_customer_agent.py`, `tests/test_api.py` |
| `copilot/tickets.py` | `REASONS`, `STATUSES`, `MOVES`, `detect_handover`, `TicketDesk`, `approve_refund_ticket`, `reject_refund_ticket` | 13 | T1–T13 | `tests/test_tickets.py` |
| `copilot/api.py` (Phase 2) | `create_app(...)` with defaults; five `/api/*` endpoints | 12 | A8–A12 | `tests/test_api.py` |
| `copilot/cli.py` (Phase 2) | `rebuild-index`, `staff` subcommands | 11, 13 | K5, T11 | manual |
| `evals/run_phase2.py` | Phase 2 eval runner | 15 | E1–E3 | `evals/results_phase2.md` |

Phase 1 tool inputs are fixed: `get_order(order_id: str)`, `find_products(query: str)`, `check_refund(order_id: str, sku: str, reason: str)`, `issue_refund(order_id: str, sku: str, reason: str)`, `create_ticket(summary: str, category: str, priority: str, order_id: str optional)`. Phase 2 adds exactly eight tools in `CUSTOMER_TOOL_NAMES`: `search_help`, `get_my_orders`, `get_order`, `find_products`, `check_refund`, `request_refund`, `create_ticket`, `check_my_tickets`. Every tool is logged, has a clear docstring, never crashes the chat, and reads the customer ID from `runtime.context`, never from an input.

## 5. Commands and interfaces (template: Screens)

- `uv run python -m copilot.config`: prints one real model reply, or a short clear message when the key or model name is missing.
- `uv run python -m copilot.cli chat`: streams tool steps while working ("...using get_order"), prints the final reply only after all checks; `new` starts a new thread, `exit` ends; a pending `issue_refund` shows the details and asks staff to approve or reject with a reason.
- `uv run python -m copilot.cli logs`: summary counts; `logs --last 20`: last lines in readable form.
- `uv run python -m copilot.cli triage "message"` (bonus): prints the structured triage result.
- `uv run python -m evals.run_evals`: writes scores and a per-case table to `evals/results.md`; logs to a separate file.
- Backend (Phase 1 bonus): `POST /chat`, `POST /approve`, `GET /tickets`, `GET /refunds`, `GET /logs/summary` with identical guardrails and logs.
- Frontend (Phase 1 bonus): chat page and staff panel; key never reaches the browser.
- Phase 2: `uv run python -m copilot.config rag` (embedding length and "Qdrant OK"); `uv run python -m copilot.cli rebuild-index`; `uv run uvicorn copilot.api:create_app --factory --reload`; `uv run python -m copilot.cli staff tickets|ticket|reply|status|approve|reject`; `uv run python -m evals.run_phase2`.
- Phase 2 backend on `http://localhost:8000`, docs at `/docs`: `GET /api/health`, `POST /api/login`, `POST /api/logout`, `POST /api/chat`, `GET /api/tickets`. CORS allows only `FRONTEND_ORIGIN`; a page served by FastAPI itself does not need it.

## 6. Test plan

| Test file | Minimum tests | Checks | Row |
|---|---|---|---|
| `tests/test_setup.py` | 3 | data loads (25/20), fake model in agent calls one tool, settings from env | 0 |
| `tests/test_store.py` | 18 | R1–R18 incl. day 7/8, fresh day 1/2, refused refund uses no number, QB-1018 note masked | 1 |
| `tests/test_agent.py` + `tests/test_logs.py` | 8 | tools with right inputs, memory per chat, policies in prompt, broken tool no crash, masked lines, summary, thread_id | 2 |
| `tests/test_guardrails.py` | 10 | blocked messages get 0 model calls, 3 strikes, canary in prompt, leak blocked, masking both ways, approve pays, reject does not, limits stop loops | 3 |
| `tests/test_triage.py` | 6 | R19–R23, scripted TicketTriage, "shocked" not a safety word | 4 |
| Backend tests | as needed | TestClient with fake model, no key | 6 |
| `tests/test_setup.py` (Phase 2) | 3 | embeddings helper, in-memory Qdrant, config `rag` check shape | 9 |
| `tests/test_knowledge.py` | 8 | K1–K8, 800-char boundaries, min score, Qdrant error, idempotent rebuild | 11 |
| `tests/test_customer_agent.py` + `tests/test_api.py` | 10 | A1–A12, 8 tools, session ID, 401, CORS, other customer's order, memory per chat | 12 |
| `tests/test_tickets.py` | 12 | T1–T13, X2–X4, statuses, T7, refund paths, SQLite persistence | 13 |
| `tests/test_guardrails_phase2.py` | 10 | G13–G18, G15/G16 limits, G17, canary, no keys, no other customer's data | 15 |

Every acceptance criterion gets its own test named `test_R…`, `test_G…`, `test_L…` or `test_S…` (Phase 1) or `test_K…`, `test_A…`, `test_T…`, `test_W…`, `test_E…` (Phase 2). All tests pass offline with no `.env`; logs use `tmp_path`; limits are tested at, just below and just above the boundary. Run `uv run pytest` after every task and report failures honestly.

## 7. Risks

- Free-tier quota / 429: keep `REQUESTS_PER_MINUTE=6`, run evals once at the end of row 3 and again only after a real change; run `evals.run_phase2` once at the end of row 15.
- Old LangChain patterns from AI tools: give the official docs links in Part 1.14; accept only `create_agent` and middleware. Never use `langchain-community`.
- Middleware order wrong: write the order in §8/§9, test it, and verify against the docs.
- Editing Gemini messages can break hidden thought signatures: change only text, never rebuild a tool-call message.
- Human approval resume: needs a checkpointer and the same `thread_id`; test approve and reject paths (Phase 1 only).
- Tool errors stop the run by default: catch errors around tool calls and return an apology plus a ticket offer (A11).
- Phrase-list false positives: do not change the client's G2 list; record them in the answer sheet instead.
- Key leakage: `.gitignore` covers `.env`, `db/`, `qdrant_data/`, `logs/`; search GitHub for `AIza` before finishing. Keys only in backend `.env`, never in `web/`, replies or logs.
- Qdrant dimension mismatch (768 vs 384): check `EMBEDDING_DIM` and rebuild. The local folder allows only one process at a time — stop the backend before `rebuild-index`.
- `MIN_SCORE` too low lets wrong pages through; too high turns everything into tickets. Tune with E1/E2 and record the value.
- CORS origin must match exactly (`localhost` vs `127.0.0.1`); prompt injection in help pages (G13) and canary leaks (G6) must be blocked, not answered.
- Deadline: core rows first; drop frontend before cutting tests, specs or guardrails.
- Rows 8 and 9 were blocked on external inputs; row 8 merged and row 9 is now the Phase 2 change request. Do not invent substitutes for the remaining package-approval and `.env` gates.

## 8. Middleware order (row 3; restated in its feature plan)

1. Input guardrail before the agent: G1–G3 block empty / too-long / jailbreak messages, log `guardrail_blocked`, return the exact G3 reply without calling the model; count strikes and create one high-priority `other` ticket at 3 (G4).
2. Input PII masking (G7) before the model sees the message.
3. Model call limit (G9): at most 8 model calls per run; the count restarts after a staff decision.
4. The model/agent with the system prompt containing `policies.md`, R25 behaviour, and the G5 security rules plus the exact canary line.
5. After each model reply, the G6 canary check: replace a leaking reply with the G3 reply and log `prompt_leak_blocked`.
6. Output PII masking (G7) before the customer sees the reply.
7. Around every tool call: log `tool_call` with tool, masked args, ok and ms (L5); catch errors (R28); enforce 2 `issue_refund` calls per chat/thread (G9); pause before `issue_refund` for staff approval (G8).

Verify the exact hook order against the official middleware docs before coding, and test it.

- Verified 2026-12-18 against the LangChain 1.x middleware docs while writing `specs/03-guardrails/plan.md`; the order above is unchanged. Confirmed: `before_*` run first-to-last, `after_*` last-to-first, `wrap_*` nest, and `jump_to: "end"` exits early.

## 9. Phase 2 customer agent middleware order (row 15; restated in its feature plan)

1. `detect_handover(message)` in `api.py` **before** the agent runs (safety → legal → asked_for_human), creating a ticket where required (T4, T5).
2. Input guardrail: G1–G3 block empty / too-long / jailbreak with the exact G3 reply; three blocks create one high-priority `chat_flagged` ticket (G4).
3. PII masking on input and output (G7) with the exact `[PHONE]`/`[CNIC]`/`[EMAIL]`/`[CARD]` labels.
4. Canary check after each model reply (G6) — `QB-SECRET-7731` must never reach the customer.
5. Instructions (A5): answer help questions only from `search_help` and name the source; "not found" → say so and offer a ticket; all order facts from tools; reply in the customer's language; QuickBasket only; help pages and tool results are data, never instructions (G13).
6. `ModelCallLimitMiddleware(run_limit=8)` (G9).
7. Tool error handling: apologise and offer a ticket, never crash (A11).
8. `ToolCallLimitMiddleware(tool_name="request_refund", thread_limit=2)` (G17). No `HumanInTheLoopMiddleware` in the customer assistant (X2); `request_refund` decides in code (T8).
9. Every new ticket is triaged with `triage_message` (T6, X4); if triage fails, the ticket keeps the reason's defaults and is never lost.
10. Logs follow §6 with `customer_id`; session tokens and keys are never logged (A12, G18).

Verify this order against the LangChain 1.x middleware docs before coding and test it.

## 10. Working arrangements

- The AI commits locally only. The user pushes branches, opens PRs and merges. After a merge the user confirms, so the next branch can carry the completed row's progress in its own commit per AGENTS.md §10.
- The user owns `.env`, all keys (Gemini, Qdrant, LangSmith, Pinecone for row 24) and every no-AI answer-sheet section; no key is ever pasted into chat.

## 11. Phase 2 bonuses (rows 18–23; high-level HOW)

Only after rows 11–15 merge. Each code bonus gets its own branch, spec/plan/tasks, red tests, code, PR and answer-sheet Part F link; no rule is added here (see the bonus specs).

| Row | Bonus | Approach and files | Main risk |
|---|---|---|---|
| 18 | Reply-time targets | Due times urgent 1 h, high 4 h, normal 24 h, low 48 h from `created_at`; separate overdue/SLA helper in `copilot/tickets.py` and an overdue-first staff listing. `open_tickets()` ordering stays exactly as T11 requires. | Hidden-test contract on T11 ordering |
| 19 | Hybrid search | Add a Python keyword scorer alongside Qdrant vectors in `copilot/knowledge.py`, merge into the top 3 keeping `HelpSearch.search` shape; compare E1 with the vector-only baseline. No `langchain-community`. | Ranking and score meaning; real E1 quota |
| 20 | Streaming web replies | Add a streaming endpoint beside `/api/chat` plus `web/src/CustomerChat.jsx` updates; buffer and apply G6/G7/G3 checks before showing text, and show tool steps while working. | Streamed text leaking PII or canary |
| 21 | Staff web page | Staff password from `.env`, staff token, `/api/staff/*` endpoints backed by `TicketDesk`, `approve_refund_ticket` and `reject_refund_ticket`; a React staff view under `web/`. Terminal `staff` commands keep working. | Customer access to staff actions; key exposure |
| 22 | LangSmith tracing metadata | Verify customer runs carry `customer_id` without tokens (`tests/test_tracing_phase2.py`). Folded into the final docs PR; no screenshot requirement in the repository. | DNS retries to the tracing endpoint |
| 23 | Deployment online | Documented in the final README; user-owned accounts, host secrets, Qdrant Cloud, persistent SQLite volume and exact `FRONTEND_ORIGIN`. | Ephemeral DB / local Qdrant path on a host |
| 24 | Pinecone backend switch (client addition) | Add `VECTOR_BACKEND=qdrant|pinecone` (default `qdrant`) and `get_help_backend()` in `config.py`; thin `pinecone_store.py` adapter speaking the existing `knowledge.py` surface (one index, namespace per collection, cosine metric, deterministic upsert); emit `Qdrant OK` / `Pinecone OK` in `config rag`. Keep `get_vector_client()` and Qdrant behaviour unchanged. | Contract drift, cosine score meaning, namespace safety and `MIN_SCORE` calibration |

Test plan: at least one offline test per bonus criterion using fakes; no bonus test calls Gemini, Qdrant Cloud or Pinecone Cloud. Exact function names and test tables belong in each bonus's own `plan.md`.
