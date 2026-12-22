# Tasks: Reply-time targets by priority (row 18)

- Plan: specs/phase2-bonus-01-reply-time-targets/plan.md
- Master queue: specs/main-tasks.md §Phase 2 bonuses (B1)

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] B1.0: Branch `bonus/phase2-01-reply-time-targets` and commit the Phase 2 bonus umbrella scaffolding (rows 18–23) as commit 1 | Files: specs/main-spec.md, specs/main-plan.md, specs/main-tasks.md | Done when: committed before any bonus spec or code.
- [x] B1.1 (S1–S4): Write and check the spec with real priority targets and the T11 preservation rule | Files: specs/phase2-bonus-01-reply-time-targets/spec.md | Done when: Status Checked, committed, checked by the user (No AI).
- [x] B1.2a: Write the plan with exact helper names, shapes and per-criterion test plan | Files: specs/phase2-bonus-01-reply-time-targets/plan.md | Done when: committed, no code.
- [x] B1.2b: Write this ordered task list, tests before code | Files: specs/phase2-bonus-01-reply-time-targets/tasks.md | Done when: committed, no code.
- [ ] Carry-over (AGENTS.md §10 exception): commit row 15 ✅, dated changelog with the merged PR #7 link, P8.6 tick and row 15 stage cells | Files: specs/main-spec.md, specs/phase2-08-guardrails-evals/tasks.md | Done when: PR #7 confirmed merged; change is its own commit after spec/plan/tasks and before tests/code.
- [x] B1.3 (S1–S4): Write ≥8 failing `test_S…` tests with fixed timestamps | Files: tests/test_reply_time_targets.py | Done when: `uv run pytest` shows the new tests red, committed.
- [x] B1.4 (S1–S4): Implement `TARGET_HOURS`, `due_at`, `is_overdue`, `TicketDesk.overdue_tickets` and `staff overdue` | Files: copilot/tickets.py, copilot/cli.py | Done when: all tests green; `open_tickets()` unchanged; Phase 1 and Phase 2 suites still pass.
- [x] B1.5: Try by hand — create tickets of each priority, run `staff overdue` and `staff tickets` | Done when: overdue appears first in `staff overdue` while `staff tickets` keeps T11 order.
- [x] B1.6: Set spec Status Done, commit, hand PR and merge to the user | Done when: all tests green, PR merged, row 18 progress carried per AGENTS.md §10.
- [x] Last: run `uv run pytest`, confirm the spec, plan, tasks and code agree | Done when: all tests green and no guardrail weakened.

## Hand-check record (2026-12-22)

With a temporary SQLite file and fixed `created_at` values:

- `staff overdue` printed only `T-0001 normal due 2026-12-21T10:00:00 Old normal`.
- `staff tickets` kept T11 order: `T-0002 urgent open Fresh urgent` first, then `T-0001 normal open Old normal`.
