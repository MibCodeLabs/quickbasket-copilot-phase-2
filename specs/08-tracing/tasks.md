# Tasks: LangSmith tracing (bonus 5)

- Plan: specs/08-tracing/plan.md
- Master queue: specs/main-tasks.md §Bonuses (M8.1)

> Each task takes 30 minutes or less. Tests before code. Tick [x] only when the check passes.

- [x] M8.1a: Branch `bonus/tracing`, write and check the spec | Files: specs/08-tracing/spec.md | Done when: Status Checked, committed.
- [x] M8.1b: Write the plan | Files: specs/08-tracing/plan.md | Done when: committed, no tracing code.
- [x] M8.1c: Write this ordered task list | Files: specs/08-tracing/tasks.md | Done when: committed, no tracing code.
- [x] Carry-over (AGENTS.md §10 exception): commit row 7 ✅, dated changelog with the PR #10 link, M7.1g ticks and feature-7 spec `Done` | Files: specs/main-spec.md, specs/main-tasks.md, specs/07-frontend/tasks.md | Done when: PR #10 confirmed merged; own commit after spec/plan/tasks and before tests.
- [x] M8.1d: Write failing tracing tests | Files: tests/test_tracing.py | Done when: `uv run pytest` shows the new tests red, committed.
- [x] M8.1e: Add tracing settings, thread metadata and flush | Files: .env.example, copilot/cli.py, copilot/api.py, README.md | Done when: tests green, no key in source, one trace per chat with thread ID.
- [x] M8.1f (superseded): Screenshot deliverable removed from the repository; any evidence belongs to the answer sheet, not GitHub or CI.
- [x] M8.1g: PR, merge, update row 8 in main-spec.md | Done when: PR #11 merged, progress carried per AGENTS.md §10.
- [x] Last: confirm spec, plan, tasks and code agree | Done when: all tests green and no guardrail weakened.
