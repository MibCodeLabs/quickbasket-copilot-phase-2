# Tasks: Tickets, handover and staff desk (Feature 6)

- Plan: specs/phase2-06-tickets/plan.md
- Master queue: specs/main-tasks.md §Phase 2: Feature 6 (P6.1–P6.5)

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] P6.1 (T1–T13, X2–X4): Write and check the spec with real customers, refund amounts, status moves and restart cases | Files: specs/phase2-06-tickets/spec.md | Done when: Status Checked, committed, checked by the user (No AI).
- [x] Docs sync: tick P6.1 in the master queue and set row 13's Spec cell to `Checked` | Files: specs/main-tasks.md, specs/main-spec.md | Done when: tracking docs match the committed checked spec.
- [x] P6.2a: Write the plan with exact TECH-REQUIREMENTS-PHASE-2 §4 names, SQLite shapes, triage fallback and per-criterion test plan | Files: specs/phase2-06-tickets/plan.md | Done when: committed, no code.
- [x] P6.2b: Write this ordered task list, tests before code, each step with a Done when | Files: specs/phase2-06-tickets/tasks.md | Done when: committed, no code.
- [ ] Carry-over (AGENTS.md §10 exception): commit row 12 ✅, dated changelog with the merged PR #4 link, P5.6 tick and row 12 PR cell | Files: specs/main-spec.md, specs/main-tasks.md, specs/phase2-05-customer-agent/tasks.md | Done when: PR #4 confirmed merged; change is its own commit after spec/plan/tasks and before tests/code.
- [x] P6.3 (T1–T13): Write ≥12 failing `test_T…`/`test_X…` tests with `TicketDesk(":memory:")`, `tmp_path` SQLite and the scripted fake | Files: tests/test_tickets.py | Done when: `uv run pytest` shows the new tests red, committed.
- [x] P6.4 (T1–T13, X2–X4): Implement `tickets.py`, `Store(db_path=...)`, real desk wiring in the customer agent and API, and the `staff` CLI commands | Files: copilot/tickets.py, copilot/store.py, copilot/customer_agent.py, copilot/api.py, copilot/cli.py | Done when: green; Phase 1 G8 unchanged; no model created outside config.py.
- [x] P6.5: Try by hand — small refund, large refund plus staff approval, "talk to a person" twice, shock ticket, restart | Done when: every result matches the spec.
- [ ] P6.6: Set spec Status Done, commit, hand PR and merge to the user | Done when: all tests green including Phase 1, spec/plan/tasks and code agree, PR merged, row 13 progress carried per AGENTS.md §10.
- [x] Last: run `uv run pytest`, confirm the spec, plan, tasks and code agree | Done when: all tests green and no guardrail weakened.

## Hand-check record (2026-12-21)

Run with a temporary SQLite file shared by `Store`, `TicketDesk` and the staff CLI:

- C-101 milk in QB-1001 → `RF-0001`, Rs 520 paid at once, no ticket.
- C-103 kettle in QB-1003 → `T-0001`, `refund_review`, high, Rs 6,500, nothing paid.
- "Talk to a person" twice for C-103 → both returned `T-0002`, `existing: true` on the second.
- "The kettle gave a shock and smoke came out" → `T-0003`, urgent.
- `python -m copilot.cli staff tickets` → urgent `T-0003` first, then high `T-0001`, then normal `T-0002`.
- `python -m copilot.cli staff approve T-0001` → `RF-0002`, Rs 6,500; ticket status `resolved` after reopening the desk.
- After rebuilding both `Store` and `TicketDesk` from the same SQLite file, both refunds and all three tickets were present, and the refunded line stayed refunded.
