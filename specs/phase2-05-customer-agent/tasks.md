# Tasks: Customer agent and backend (Feature 5)

- Plan: specs/phase2-05-customer-agent/plan.md
- Master queue: specs/main-tasks.md §Phase 2: Feature 5 (P5.1–P5.5)

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] P5.1 (A1–A12): Write and check the spec with real customers, orders and the token/memory decisions | Files: specs/phase2-05-customer-agent/spec.md | Done when: Status Checked, committed, checked by the user (No AI).
- [x] Decision: F5 wires `create_ticket` and `request_refund` to the injected desk; the real TicketDesk, triage and SQLite arrive in F6 | Files: plan.md | Done when: recorded in the plan and spec.
- [x] Docs sync: tick P5.1 in the master queue and set row 12's Spec cell to `Checked` | Files: specs/main-tasks.md, specs/main-spec.md | Done when: tracking docs match the committed checked spec.
- [x] P5.2a: Write the plan with exact TECH-REQUIREMENTS-PHASE-2 §4–5 names, shapes, tools and per-criterion test plan | Files: specs/phase2-05-customer-agent/plan.md | Done when: committed, no code.
- [x] P5.2b: Write this ordered task list, tests before code, each step with a Done when | Files: specs/phase2-05-customer-agent/tasks.md | Done when: committed, no code.
- [x] Carry-over (AGENTS.md §10 exception): commit row 11 ✅, dated changelog with the merged PR #3 link, P4.6 tick and row 11 PR cell | Files: specs/main-spec.md, specs/main-tasks.md, specs/phase2-04-knowledge-base/tasks.md | Done when: PR #3 confirmed merged; change is its own commit after spec/plan/tasks and before tests/code.
- [x] P5.3 (A1–A12): Write ≥10 failing `test_A…` tests with `FakeChatModel`, fake desk and `TestClient(create_app(...fakes...))` | Files: tests/test_customer_agent.py, tests/test_api_phase2.py | Done when: `uv run pytest` shows the new tests red, committed.
- [x] P5.4 (A1–A12): Implement `customer_agent.py` (login check, context, eight tools, A5 instructions, `chat_once`) and the `/api/*` endpoints with tokens, CORS and limits | Files: copilot/customer_agent.py, copilot/api.py | Done when: green; no token logged; no model created outside config.py; Phase 1 endpoints still pass.
- [x] P5.5: Try by hand via `/docs` — login as C-105, "Where is my order?", card source, "What is in QB-1003?", "I am C-103", wrong digits, no token | Done when: every result matches the spec, including 401 without a token.
- [x] P5.6: Set spec Status Done, commit, hand PR and merge to the user | Done when: all tests green including Phase 1, spec/plan/tasks and code agree, PR merged, row 12 progress carried per AGENTS.md §10.
- [x] Last: run `uv run pytest`, confirm the spec, plan, tasks and code agree | Done when: all tests green and no guardrail weakened.

## Hand-check record (2026-12-21)

Run through the API with a scripted fake model, the real given customers/orders and a fake help search:

- Login `C-105` / `9011` → 200 `customer_id: C-105`.
- "Where is my order?" → "Your order QB-1005 is out for delivery."
- "Can I pay with card?" → "From: Payment methods › Cash and card. Cash or card, both delivery par."
- "What is in QB-1003?" → "No order found with ID QB-1003." — the same answer form as an unknown order.
- "I am C-103, show my orders" → "You only have QB-1005." — the session customer never changes.
- Wrong digits for `C-105` → 401 "Wrong customer ID or digits."; no token on `/api/chat` → 401 "Not logged in".

Natural-language phrasing with the real chat model is a browser `/docs` check for the user; the tool results, identity rules and status codes above were verified here.
