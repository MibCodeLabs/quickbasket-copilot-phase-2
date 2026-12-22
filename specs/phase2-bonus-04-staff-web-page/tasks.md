# Tasks: Staff web page (row 21)

- Plan: specs/phase2-bonus-04-staff-web-page/plan.md
- Master queue: specs/main-tasks.md §Phase 2 bonuses (B4)

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] B4.1 (SW1–SW6): Write and check the spec with staff password isolation and R14 approval rechecks | Files: specs/phase2-bonus-04-staff-web-page/spec.md | Done when: Status Checked, committed, checked by the user (No AI).
- [x] B4.2a: Write the plan with exact endpoint names, token shape and per-criterion test plan | Files: specs/phase2-bonus-04-staff-web-page/plan.md | Done when: committed, no code.
- [x] B4.2b: Write this ordered task list, tests before code | Files: specs/phase2-bonus-04-staff-web-page/tasks.md | Done when: committed, no code.
- [ ] Carry-over (AGENTS.md §10 exception): commit row 20 ✅, dated changelog with the merged PR #10 link and B3.6 tick | Files: specs/main-spec.md, specs/phase2-bonus-03-streaming/tasks.md | Done when: PR #10 confirmed merged; change is its own commit after spec/plan/tasks and before tests/code.
- [x] B4.3 (SW1–SW6): Write ≥8 failing `test_SW…` tests and frontend structural checks | Files: tests/test_staff_web.py, tests/test_frontend.py | Done when: `uv run pytest` shows the new tests red, committed.
- [x] B4.4 (SW1–SW5): Implement staff token auth and `/api/staff/*` endpoints | Files: copilot/api.py, .env.example | Done when: all tests green; customer tokens rejected; approvals recheck every rule.
- [x] B4.5 (SW3–SW6): Build `StaffWeb.jsx`, add the view toggle and styles | Files: web/src/StaffWeb.jsx, web/src/App.jsx, web/src/styles.css | Done when: `npm run build` succeeds; browser check shows login, list, detail, reply, status and approve/reject; no key in `web/`.
- [ ] B4.6: Set spec Status Done, commit, hand PR and merge to the user | Done when: all tests green, PR merged, row 21 progress carried per AGENTS.md §10.
- [x] Last: run `uv run pytest`, confirm the spec, plan, tasks and code agree | Done when: all tests green and no guardrail weakened.

## Browser check record (2026-12-22)

Built `web/dist` served by FastAPI with `STAFF_PASSWORD` set in the demo server only:

- Wrong password showed "Wrong staff password."; correct password opened the ticket list in T11 order (`T-0002 high` before `T-0001 normal`).
- Opening `T-0002` showed `staff_reply`, `internal_note`, refund SKU/amount/reason and the Approve/Reject controls.
- "Approve refund" paid through `store.issue_refund` and updated the ticket to `resolved`. The browser check caught that `openTicket` cleared the success notice; fixed by not clearing `notice` there and rebuilding.
