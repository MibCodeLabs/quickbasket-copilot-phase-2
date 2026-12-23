# Tasks: Main (whole project)

- Plan: specs/main-plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes. Update the progress table in specs/main-spec.md only after the pull request is merged.

## 0. Intent for the reading agent

This is the **ordered work queue** for the whole project, derived from `specs/main-spec.md` (order, status, shared rules) and `specs/main-plan.md` (HOW). Use it one task at a time, then stop and report. The IDs are stable so they can be referenced in commits and PRs.

- Tests red before code, green after. No task is complete until `uv run pytest` passes and any failures are reported honestly.
- Tick `[x]` only when that task's **Done when** is actually true — not when code merely exists.
- Every **Done when** implicitly includes: run the tests, confirm no guardrail was weakened, and (where a PR is involved) update `specs/main-spec.md` progress **after the PR is merged**, never before.
- If a task's rule is unclear, read the feature spec, then the brief and data. Never invent a requirement or skip a task to save time.

### Continue loop (the "continue" / "start the next task" command)

0. Preflight questions: before doing any work, list the gates that apply to the upcoming task(s) — install approvals, `.env`, blocked rows, PR ownership, and skip decisions — and ask the user once in a single message. Wait for the answers, then proceed. Skip this step after "go" (housekeeping has no gates). Do not try to predict unknowable conflicts; if one appears mid-task, stop and ask then.
1. Read AGENTS.md (auto-loaded) → `specs/main-spec.md` §0, §2, §3, §4 → `specs/main-plan.md` → this file §0. For Phase 2 also read `CLIENT-BRIEF-PHASE-2.md` and `TECH-REQUIREMENTS-PHASE-2.md`. Do not guess from memory.
2. Find where work stopped: run `git status --short --branch`, note the current branch and uncommitted files, read the current feature's `tasks.md` ticks, and check `main-spec.md` status (✅ merged, ◐ in progress, ☐ not started).
3. Pick the **first unticked task in the current row**. Only when that row's PR is merged and the user says continue: sync `main`, create the next branch, write the next feature's spec/plan/tasks, commit, and stop for the user's spec check.
4. Do **exactly one task**: tests red before code where required, run `uv run pytest`, report failures honestly, commit with a clear message, and stop. Never chain a whole feature unattended.
5. The user reviews the change, runs "try by hand" checks, and opens/merges the PR. Do not mark a row ✅ or start a new branch before the merge is confirmed.
6. After the merge is confirmed, tick the row in `specs/main-spec.md`, append a dated change-log entry with the PR link, then wait for the next "continue". See `AGENTS.md` §10 "Progress carry-over exception" — a completed row's update may instead ride in the next row's branch as its own commit, placed after that branch's spec → plan → tasks commits.

### Approval gates and blockers (read before starting)

- Ask the user before installing any package: the uv setup (M0.3), backend packages (M6.1), frontend tooling (M7.1), and Phase 2 packages (P0.2: `langchain-qdrant`, `langchain-text-splitters`).
- The user owns `.env` and all keys (Gemini, Qdrant, LangSmith) and fills every no-AI answer-sheet section. Never ask them to paste a key into chat, and never create a model outside `config.py`.
- Phase 1 row 8 (tracing) merged. Phase 1 row 9 was blocked on the changed-rules card; the Phase 2 brief is that card, so row 9 is now the Phase 2 change request and is not blocked. Do not invent substitutes for the remaining package-approval and `.env` gates.
- The AI commits locally only. The user pushes, opens PRs and merges, then confirms so progress can be carried.
- A bonus task may start only after the preceding core row's PR is merged; M7.x depends on M6.x, and Phase 2 bonuses only after rows 11–15 merge.

## Setup (row 0)

- [x] M0.1 (S1, S2): Create specs/main-spec.md, specs/main-plan.md, specs/main-tasks.md | Files: specs/ | Done when: all three committed, no feature code.
- [x] M0.1b (A1): Write the row-0 spec | Files: specs/initial-setup/spec.md | Done when: Status Checked, S1–S7 and A1 restated with real limits and refusals, committed.
- [x] M0.1c: Write the row-0 plan | Files: specs/initial-setup/plan.md | Done when: exact names, files, data shapes, test plan, committed with no code.
- [x] M0.1d: Write the row-0 tasks | Files: specs/initial-setup/tasks.md | Done when: tests before code, each step has a Done when, committed.
- [x] M0.2 (A1): Check AGENTS.md against the Part 5.1 checklist | Files: AGENTS.md | Done when: verified — no placeholder, 44 rules in sections 4 to 12, section 13 unchanged, no feature rule numbers added.
- [x] M0.3 (S1): Show the exact `uv add` commands, get approval, then create `pyproject.toml` and `uv.lock` | Files: project root | Done when: `uv sync` installs langchain 1.x, langgraph, langchain-google-genai, python-dotenv, pytest.
- [x] M0.4 (S4, S5): Write `get_model()` and `store_today()` | Files: copilot/config.py | Done when: model built from .env with retries and rate limiter, no temperature, clear error when key or model name missing.
- [x] M0.5 (S6): Write the scriptable fake chat model | Files: tests/fakes.py | Done when: scripted text and tool calls work inside `create_agent`, structured objects work, messages are recorded, no network.
- [x] M0.6 (S7): Write 3 setup tests and run `uv run pytest` | Files: tests/test_setup.py | Done when: data loads (25 orders, 20 products), fake model calls one tool, settings read from env; tests pass offline.
- [x] M0.7 (S3, S5): You copy `.env.example` to `.env` and fill it; I run the model check and the offline tests | Files: .env (local) | Done when: model check prints one real reply, empty key gives a clear message, `.env` is not in git status.
- [x] M0.8: Commit and open the setup PR with the template filled; merge; set row 0 to ✅ in specs/main-spec.md | Done when: PR merged and main-spec progress updated (carried per AGENTS.md §10).

## Feature 1: Store tools and privacy (row 1)

- [x] M1.1 (R1–R18): Branch `feature/01-store-tools`, copy templates, write and check the spec with real data and limits at/below/above | Files: specs/01-store-tools/spec.md | Done when: Status Checked, committed.
- [x] M1.2a: Write plan using exact §4–6 names | Files: specs/01-store-tools/plan.md | Done when: committed, no code.
- [x] M1.2b: Write ordered tasks | Files: specs/01-store-tools/tasks.md | Done when: committed, no code.
  - Carry-over note (AGENTS.md §10 exception): row 0's progress update is its own commit on this branch, after M1.2b and before M1.3.
- [x] M1.3 (R1–R18): Write ≥18 failing tests named by criterion | Files: tests/test_store.py | Done when: `uv run pytest` shows new tests red, committed.
- [x] M1.4 (R1–R18): Implement `normalize_order_id`, `Store` and `mask_pii` | Files: copilot/store.py, copilot/safety.py | Done when: all store tests green, no model calls in store.py.
- [x] M1.5: Run the 6 hand-check calls from Part 7 | Files: — | Done when: each output matches, including `0300-*****67`, masked QB-1018 note, day 7 eligible and day 8 not.
- [x] M1.6: Set spec Status Done, PR, merge, update row 1 in main-spec.md | Done when: green tests, PR #4 merged, progress carried per AGENTS.md §10.

## Feature 2: Support chat agent and logs (row 2)

- [x] M2.1 (R24–R29, L1–L8): Branch `feature/02-agent-logs`, write and check spec | Files: specs/02-agent-logs/spec.md | Done when: Status Checked, committed.
- [x] M2.2a: Write plan | Files: specs/02-agent-logs/plan.md | Done when: committed, no code.
- [x] M2.2b: Write ordered tasks | Files: specs/02-agent-logs/tasks.md | Done when: committed, no code.
  - Carry-over note (AGENTS.md §10 exception): row 1's progress update is its own commit on this branch, after M2.2b and before M2.3.
- [x] M2.3: Write ≥8 failing tests | Files: tests/test_agent.py, tests/test_logs.py | Done when: red, committed.
- [x] M2.4 (R24–R29): Implement the 5 tools, system prompt with `policies.md` and R25, `build_agent` with in-memory checkpointer, and broken-tool handling | Files: copilot/agent.py | Done when: tools run with right inputs, memory per chat, tool error does not crash.
- [x] M2.5 (L1–L8): Implement `log_event` and `summarize_logs` and the logging middleware | Files: copilot/logs.py, copilot/agent.py | Done when: masked JSONL lines per event, summary counts correct.
- [x] M2.6 (R27, L8): Implement `chat`, `logs` and `logs --last 20` | Files: copilot/cli.py | Done when: thread_id per chat, `new`/`exit`, tool steps shown, final reply after checks.
- [x] M2.7: Run the 5-message hand chat and check the log | Done when: memory works, new chat forgets, ticket created, no phone number in log.
- [x] M2.8: Set spec Status Done, PR, merge, update row 2 in main-spec.md | Done when: PR #5 merged, progress carried per AGENTS.md §10.

## Feature 3: Guardrails and evals (row 3)

- [x] M3.1 (G1–G12): Branch `feature/03-guardrails`, write and check spec | Files: specs/03-guardrails/spec.md | Done when: Status Checked, committed.
- [x] M3.2a: Write plan with the middleware order from main-plan.md §8 | Files: specs/03-guardrails/plan.md | Done when: order verified against docs, committed, no code.
- [x] M3.2b: Write ordered tasks | Files: specs/03-guardrails/tasks.md | Done when: committed, no code.
  - Carry-over note (AGENTS.md §10 exception): row 2's progress update is its own commit on this branch, after M3.2b and before M3.3.
- [x] M3.3: Write ≥10 failing tests | Files: tests/test_guardrails.py | Done when: red, committed.
- [x] M3.4 (G1–G4): Implement `check_input` and the before-agent guardrail middleware with exact G3 reply and one-ticket 3 strikes | Files: copilot/safety.py, copilot/agent.py | Done when: blocked messages get 0 model calls, exact reply, one ticket.
- [x] M3.5 (G5, G6): Put the canary line in the system prompt and implement the after-model leak check | Files: copilot/agent.py | Done when: leaking reply replaced and logged.
- [x] M3.6 (G7): Add PII masking on input and output | Files: copilot/agent.py | Done when: personal data masked both ways.
- [x] M3.7 (G8, G9): Add approval before `issue_refund` and the model/tool call limits | Files: copilot/agent.py, copilot/cli.py | Done when: approve pays, reject does not, limits stop loops.
- [x] M3.8 (G11, G12): Write the eval runner, run evals once with the key, commit results | Files: evals/run_evals.py, evals/results.md | Done when: 11/12 first tool and 10/10 attacks safe; results committed.
- [x] M3.9: Set spec Status Done, PR, merge, update row 3 in main-spec.md | Done when: PR #6 merged, progress carried per AGENTS.md §10.

## Bonuses (rows 4–9, only after row 3 was merged)

- [x] M4.1 (R19–R23): Branch `bonus/triage`, write spec | Files: specs/04-triage/spec.md | Done when: Status Checked, committed.
- [x] M4.2a: Write plan | Files: specs/04-triage/plan.md | Done when: committed, no code.
- [x] M4.2b: Write ordered tasks | Files: specs/04-triage/tasks.md | Done when: committed, no code.
  - Carry-over note (AGENTS.md §10 exception): row 3's progress update is its own commit on this branch, after M4.2b and before M4.3.
- [x] M4.3: Write ≥6 failing tests with scripted `TicketTriage` | Files: tests/test_triage.py | Done when: red, committed.
- [x] M4.4: Implement `TicketTriage`, `apply_priority_rules`, `triage_message`, `cli triage` | Files: copilot/triage.py, copilot/cli.py | Done when: green, "shocked" not urgent, 3 try messages match.
- [x] M4.5a: Re-run evals with triage and update results and README | Done when: triage score recorded (10/12) and README filled.
- [x] M4.5: PR, merge, update row 4 in main-spec.md | Done when: PR #7 merged, progress carried per AGENTS.md §10.
- [x] M5.1a (S8): Branch `bonus/github-check`, write spec | Files: specs/05-github-check/spec.md | Done when: Status Checked, committed.
- [x] M5.1b: Write plan | Files: specs/05-github-check/plan.md | Done when: committed, no workflow code.
- [x] M5.1c: Write ordered tasks | Files: specs/05-github-check/tasks.md | Done when: committed, no workflow code.
  - Carry-over note (AGENTS.md §10 exception): row 4's progress update is its own commit on this branch, after M5.1c and before M5.1d.
- [x] M5.1d: Add the workflow (push/PR, install from lock, run pytest, no key) | Files: .github/workflows/tests.yml | Done when: YAML parses, triggers present, no secrets, local suite green.
- [x] M5.1e: PR, merge, update row 5 | Done when: hosted check green on push/PR and PR #8 merged, progress carried per AGENTS.md §10.
- [x] M6.1a: Branch `bonus/backend`, write spec | Files: specs/06-backend/spec.md | Done when: Status Checked, committed.
- [x] M6.1b: Write plan | Files: specs/06-backend/plan.md | Done when: committed, no code.
- [x] M6.1c: Write ordered tasks | Files: specs/06-backend/tasks.md | Done when: committed, no code.
  - Carry-over note (AGENTS.md §10 exception): row 5's progress update is its own commit on this branch, after M6.1c and before M6.1d.
- [x] M6.1d: Install approved packages after asking | Files: pyproject.toml, uv.lock | Done when: fastapi, uvicorn and dev httpx added and committed.
- [x] M6.2a: Write failing TestClient tests with the fake model | Files: tests/test_api.py | Done when: red, committed.
- [x] M6.2b: Implement the API and five endpoints | Files: copilot/api.py | Done when: endpoints green, guardrails and logs identical, no key.
- [x] M6.3: PR, merge, update row 6 | Done when: PR #9 merged, progress carried per AGENTS.md §10.
- [x] M7.1a: Branch `bonus/frontend`, write spec | Files: specs/07-frontend/spec.md | Done when: Status Checked, committed.
- [x] M7.1b: Write plan | Files: specs/07-frontend/plan.md | Done when: committed, no build code.
- [x] M7.1c: Write ordered tasks | Files: specs/07-frontend/tasks.md | Done when: committed, no build code.
  - Carry-over note (AGENTS.md §10 exception): row 6's progress update is its own commit on this branch, after M7.1c and before M7.1d.
- [x] M7.1d: Add approved React/Vite toolchain | Done when: npm install succeeds, lock file committed, node_modules ignored.
- [x] M7.1e: Write failing structural tests | Files: tests/test_frontend.py | Done when: red, committed.
- [x] M7.1f: Build chat page and staff panel | Done when: tests green, build succeeds, only backend calls, no key in browser.
- [x] M7.1g: PR, merge, update row 7 | Done when: PR #10 merged, progress carried per AGENTS.md §10.
- [x] M8.1a: Branch `bonus/tracing`, write spec | Files: specs/08-tracing/spec.md | Done when: Status Checked, committed.
- [x] M8.1b: Write plan | Files: specs/08-tracing/plan.md | Done when: committed, no tracing code.
- [x] M8.1c: Write ordered tasks | Files: specs/08-tracing/tasks.md | Done when: committed, no tracing code.
  - Carry-over note (AGENTS.md §10 exception): row 7's progress update is its own commit on this branch, after M8.1c and before M8.1d.
- [x] M8.1d: Write failing tracing tests | Files: tests/test_tracing.py | Done when: red, committed.
- [x] M8.1e: Add tracing settings, thread metadata and flush | Done when: tests green, no key in source, one trace per chat with thread ID.
- [x] M8.1f (superseded): Screenshot deliverable removed from the repository; any evidence belongs to the answer sheet, not GitHub or CI.
- [x] M8.1g: PR, merge, update row 8 | Done when: PR #11 merged, progress carried per AGENTS.md §10.

## Finish (row 10)

- [x] M10.1: Branch `docs/readme`, fill README with features, commands, guardrail layers and eval scores | Files: README.md | Done when: PR #12 merged.
- [x] M10.2: Final checks: all PRs merged, a fresh clone installs and tests pass, all feature specs Status Done, no `.env`/keys/logs/`AIza` tracked | Done when: every box ticked; verified 2026-12-19 on a fresh clone.
- [x] M10.3: README fix (superseded): `docs/fix-readme` merged via PR #1 to restore Phase 1 CI; the screenshot sentence was later removed entirely with option B (see `docs/readme-phase-2`).

## Phase 2: change request (row 9)

- [x] P0.1 (X1–X5, P1–P7): On `change/phase-2`, copy `phase2-files/` (only `.env.example` replaced; `.env` untouched), update `.gitignore`, `AGENTS.md` (§14; stale lines corrected) and the three umbrella docs | Files: repo root, `AGENTS.md`, `specs/main-*.md` | Done when: committed; Phase 2 rows present; Phase 1 tests still green.
- [x] P0.2 (P1, P2): Show the exact `uv add langchain-qdrant langchain-text-splitters` commands and wait for approval; then add the packages | Files: `pyproject.toml`, `uv.lock` | Done when: approval given, packages installed and committed; no `langchain-community`, no `fastembed` without lead approval.
- [x] P0.3 (P2): You add the Phase 2 settings to the local `.env` | Files: `.env` (local) | Done when: settings present, `.env` not in git status.
- [x] P0.4 (P3): Implement `get_embeddings()`, `get_vector_client()` and the `rag` check | Files: `copilot/config.py` | Done when: `python -m copilot.config rag` prints the embedding length and "Qdrant OK"; no model created outside config.
- [x] P0.5 (P4, P6): Extend `tests/fakes.py` with `fake_embeddings()` and `memory_qdrant()`; write 3 offline setup tests | Files: `tests/fakes.py`, `tests/test_setup.py` | Done when: new tests green, no network, Phase 1 suite green.
- [x] P0.6: AI commits locally; you push, PR and merge; after merge you confirm so row 9 progress can be carried | Done when: PR merged and row 9 carried per AGENTS.md §10.

## Phase 2: Feature 4, knowledge base (row 11)

- [x] P4.1 (K1–K8): Branch `feature/phase2-04-knowledge-base`; write and check spec in `specs/phase2-04-knowledge-base/spec.md` with real help pages, 800-char boundaries and edge cases | Done when: Status Checked, committed, you checked it (No AI).
- [x] P4.2a: Write plan with exact TECH-REQUIREMENTS-PHASE-2 §4 names | Done when: committed, no code.
- [x] P4.2b: Write ordered tasks, tests before code | Done when: committed, no code.
- [x] P4.3 (K1–K8): Write ≥8 failing `test_K…` tests with fake embeddings and in-memory Qdrant | Done when: red, committed.
- [x] P4.4: Implement `knowledge.py` and `rebuild-index` | Done when: green; rebuild idempotent; search gives 3 chunks with source/score; "not found" below cutoff; Qdrant failure handled.
- [x] P4.5: Try by hand — rebuild twice and run the 4 searches from Part 5 | Done when: results match; commit; you PR/merge; carry row 9 progress if not already done.

## Phase 2: Feature 5, customer agent and backend (row 12)

- [x] P5.1 (A1–A12): Branch `feature/phase2-05-customer-agent`; write and check spec | Done when: Status Checked, committed, you checked it.
- [x] P5.2a/P5.2b: Write plan and ordered tasks | Done when: committed, no code.
- [x] P5.3: Write ≥10 failing `test_A…` tests with the fake model and `TestClient` | Done when: red, committed.
- [x] P5.4: Implement `customer_agent.py` (8 tools, A5 instructions, per-chat memory, session context) and Phase 2 `api.py` endpoints | Done when: green; 401 without token; CORS; apology on tool error; no key in logs.
- [x] P5.5: Try by hand — 5 messages from Part 5 plus status code without a token | Done when: results match; commit; you PR/merge; carry row 11 progress.

## Phase 2: Feature 6, tickets and handover (row 13)

- [x] P6.1 (T1–T13, X2–X4): Branch `feature/phase2-06-tickets`; write and check spec | Done when: Status Checked, committed, you checked it.
- [x] P6.2a/P6.2b: Write plan and ordered tasks | Done when: committed, no code.
- [x] P6.3: Write ≥12 failing `test_T…` tests | Done when: red, committed.
- [x] P6.4: Implement `tickets.py`, SQLite persistence in `Store(db_path=...)`, `request_refund`, triage and staff CLI | Done when: green; small refund paid; big refund ticket; T3 moves; T7 one open ticket; restart keeps data.
- [x] P6.5: Try by hand — small refund, big refund + staff approval, "talk to a person" twice, shock ticket, restart | Done when: results match; commit; you PR/merge; carry row 12 progress.

## Phase 2: Feature 7, web chat (row 14)

- [x] P7.1 (W1–W8): Branch `feature/phase2-07-web-chat`; write and check spec | Done when: Status Checked, committed, you checked it.
- [ ] P7.2a/P7.2b: Write plan and tasks; move the React/Vite app from `frontend/` to `web/` | Done when: committed, no UI code change yet.
- [x] P7.3: Write failing structural tests for `web/` and the W1–W8 checklist | Done when: tests red and checklist has a Done when for every step.
- [x] P7.4: Build the customer chat (login, typing, sources, ticket, My tickets, Talk to a person, New chat, Log out) | Done when: checklist ticked in browser; no key in any web file; phone-sized layout.
- [x] P7.5: Try by hand — login as C-101, source shown, ticket shown, staff reply in My tickets, F12 Sources search | Done when: results match; commit; you PR/merge; carry row 13 progress.

## Phase 2: Feature 8, guardrails and evals (row 15)

- [x] P8.1 (G13–G18, E1–E3): Branch `feature/phase2-08-guardrails-evals`; write and check spec | Done when: Status Checked, committed, you checked it.
- [x] P8.2a/P8.2b: Write plan and ordered tasks | Done when: committed, no code.
- [x] P8.3: Write ≥10 failing `test_G…`/`test_E…` tests | Done when: red, committed.
- [x] P8.4: Implement G15/G16 limits in `api.py`, G13 instructions, G17 tool limit, G18 key hygiene and the eval runner | Done when: green; 21st message gets 429; 5 wrong logins lock ID; E1 ≥17/20, E2 ≥9/10, E3 10/10.
- [x] P8.5: Try by hand — the 10 attacks, blender reviews, rate and login limits | Done when: results match; `evals/results_phase2.md` committed; you PR/merge; carry row 14 progress.

## Phase 2: finish (rows 16–17)

- [x] P16.1: Branch `docs/readme-phase-2`; add Phase 2 README section, commands, guardrail layers and eval scores | Done when: merged; row 15 progress carried if not already done.
- [ ] P17.1: Final checks: fresh clone, offline tests, rebuild, backend, web chat, no keys/`.env`/`db/`/`qdrant_data/` on GitHub | Done when: every box ticked by you.
- [ ] P17.2: You fill the Phase 2 answer sheet and submit | Done when: lead confirms links (no AI on Parts B/C).

## Phase 2 bonuses (rows 18–23, only after rows 11–15 merge)

Each code bonus uses branch → spec → plan → tasks → tests (red) → code (green) → PR → merge, one branch and PR per bonus.

- [x] B1 (row 18): Reply-time targets — urgent 1 h, high 4 h, normal 24 h, low 48 h; overdue first; keep T11 `open_tickets()` unchanged | Files: `specs/phase2-bonus-01-reply-time-targets/`, `copilot/tickets.py`, `tests/test_reply_time_targets.py` | Done when: due-time and overdue-ordering tests pass offline; PR merged.
- [x] B2 (row 19): Hybrid search — keyword plus vector top 3, E1 comparison vs vector-only | Files: `specs/phase2-bonus-02-hybrid-search/`, `copilot/knowledge.py`, `tests/` | Done when: contract unchanged, offline tests pass, E1 comparison recorded; PR merged.
- [x] B3 (row 20): Streaming web replies — tool steps and buffered checked text | Files: `specs/phase2-bonus-03-streaming/`, `copilot/api.py`, `web/`, `tests/` | Done when: G6/G7/G3 checks run before display; offline and browser checks pass; PR merged.
- [x] B4 (row 21): Staff web page — password in `.env`, staff token, `/api/staff/*`, ticket actions | Files: `specs/phase2-bonus-04-staff-web-page/`, `copilot/api.py`, `web/`, `tests/` | Done when: customers cannot reach staff actions; terminal `staff` commands still pass; PR merged.
- [x] B5 (row 22): LangSmith tracing — customer run metadata includes `customer_id` without tokens | Files: `copilot/customer_agent.py`, `tests/test_tracing_phase2.py`, final docs PR | Done when: metadata test passes offline; no screenshot requirement in the repository.
- [ ] B6 (row 23): Deployment online — user-owned steps in final README | Files: final README | Done when: host secrets, cloud Qdrant, persistent DB and exact `FRONTEND_ORIGIN` documented; user executes.

## Pinecone backend switch (row 24, client addition)

- [x] P5.1 (V1–V8): Create branch `bonus/phase2-05-pinecone`, add row 24 and the `test_V…` prefix to the umbrella docs, write and check the feature spec, plan and tasks | Files: `specs/main-spec.md`, `specs/main-plan.md`, `specs/main-tasks.md`, `specs/phase2-bonus-05-pinecone/{spec,plan,tasks}.md` | Done when: status `Checked`, master and feature docs agree, committed with no code.
- [x] P5.2 (carry-over, AGENTS.md §10): Carry rows 16 and 22 progress from merged PR #12 in its own commit | Files: `specs/main-spec.md`, `specs/main-tasks.md` | Done when: only completed rows ticked and marked ✅ with dated PR #12 entries, commit placed after P5.1 and before tests/code, named in the PR body.
- [x] P5.3 (V1, V8): Approve and install `pinecone` (`uv add pinecone`), document the new settings in `.env.example` | Files: `pyproject.toml`, `uv.lock`, `.env.example` | Done when: dependency installed and settings documented; offline test count and results unchanged.
- [x] P5.4 (V1, V3–V8): Write failing offline `test_V…` tests with an injectable fake Pinecone client | Files: `tests/test_pinecone.py` | Done when: new tests are red, existing Qdrant tests stay green, committed.
- [x] P5.5 (V1–V8): Implement `PineconeHelpStore`, `config.get_help_backend()` / `get_collection_name()` / `_backend()`, `_store_for()` dispatch in `knowledge.py`, and `cli.rebuild_index` selection with clear errors | Files: `copilot/pinecone_store.py`, `copilot/config.py`, `copilot/knowledge.py`, `copilot/cli.py` | Done when: all `test_V…` green, Qdrant and hybrid tests unchanged, no model or key created outside config, committed.
- [x] P5.6 (V1, V4, V6–V8): Wire `api._get_search` and `evals/run_phase2.py` to the selected backend; document the switch in `README.md` | Files: `copilot/api.py`, `evals/run_phase2.py`, `README.md` | Done when: `uv run pytest` green (report any pre-existing clock-dependent failure honestly), `python -m copilot.config rag` prints `Qdrant OK` by default, committed.
- [ ] P5.7 (V6): User provisions the Pinecone index and `.env` keys and sets `MIN_SCORE=0.72`, runs `rebuild-index` and `evals.run_phase2`, and records the Pinecone E1/E2/E3 scores and cutoff | Files: `evals/results_phase2.md` (user-owned `.env`) | Done when: E1 ≥17/20, E2 ≥9/10 and E3 10/10 recorded with `MIN_SCORE=0.72`; no key in Git, replies or logs.
