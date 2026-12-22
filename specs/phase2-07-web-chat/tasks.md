# Tasks: Customer web chat (Feature 7)

- Plan: specs/phase2-07-web-chat/plan.md
- Master queue: specs/main-tasks.md §Phase 2: Feature 7 (P7.1–P7.5)

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] P7.1 (W1–W8): Write and check the spec with the react-to-web move, same-origin proxy and in-memory token decisions | Files: specs/phase2-07-web-chat/spec.md | Done when: Status Checked, committed, checked by the user (No AI).
- [x] Docs sync: tick P7.1 in the master queue and set row 14's Spec cell to `Checked` | Files: specs/main-tasks.md, specs/main-spec.md | Done when: tracking docs match the committed checked spec.
- [x] P7.2a: Write the plan with files, endpoints, browser state and per-check test plan | Files: specs/phase2-07-web-chat/plan.md | Done when: committed, no UI code.
- [x] P7.2b: Write this ordered task list and the W1–W8 checklist below | Files: specs/phase2-07-web-chat/tasks.md | Done when: committed, no UI code.
- [ ] Carry-over (AGENTS.md §10 exception): commit row 13 ✅, dated changelog with the merged PR #5 link, P6.6 tick and row 13 PR cell | Files: specs/main-spec.md, specs/main-tasks.md, specs/phase2-06-tickets/tasks.md | Done when: PR #5 confirmed merged; change is its own commit after spec/plan/tasks and before tests/code.
- [x] P7.3 (W1–W8): Write failing structural tests for `web/`, the `/api/*` calls, the customer tokens and the Vite proxy | Files: tests/test_frontend.py | Done when: red, committed.
- [x] P7.4: Move `frontend/` to `web/`, build the customer view, keep the staff view, and serve built `dist` from FastAPI | Files: web/, copilot/api.py, .gitignore | Done when: tests green; no key in `web/`; `npm run build` succeeds.
- [x] P7.5: Try by hand in a browser and tick the checklist below | Files: this file | Done when: every W1–W8 step is observed.
- [ ] P7.6: Set spec Status Done, commit, hand PR and merge to the user | Done when: all tests green including Phase 1, spec/plan/tasks and code agree, PR merged, row 14 progress carried per AGENTS.md §10.
- [x] Last: run `uv run pytest`, confirm the spec, plan, tasks and code agree | Done when: all tests green and no guardrail weakened.

## W1–W8 manual checklist

- [x] W1: Login with `C-101` / `4567` opens the chat with name `Ayesha Siddiqui`; wrong digits show "Wrong customer ID or digits."
- [x] W2: A question appears in the conversation; Send is disabled and "typing…" shows while waiting, then both clear.
- [x] W3: Sources appear under the answer that used them; no empty source area on other replies.
- [x] W4: A handover reply shows the ticket number and status plus the 24-hour promise.
- [x] W5: My tickets lists only this customer's number, status, summary and staff reply.
- [x] W6: Talk to a person creates an `asked_for_human` ticket and shows its number.
- [x] W7: New chat clears the conversation with a fresh chat ID; Log out calls `/api/logout` and returns to login.
- [x] W8: No key in any `web/` file; all calls go to the backend; a 375 px viewport works without horizontal scrolling.

## Browser check record (2026-12-22)

Run against the built `web/dist` served by FastAPI with a scripted fake model and fake help search:

- Network requests were only `/`, two local assets, `/api/login`, `/api/chat`, `/api/tickets` and `/api/logout`, all on `localhost:8000`. The served JS bundle contained no `AIza`, key name, `import.meta.env` or model-provider host; the CSS contained the 600 px and 800 px responsive rules and no horizontal overflow was observed.
- The browser check found that `chat_once` collected sources from earlier turns; fixed to collect only this turn's tool results, with regression test `test_A9_sources_come_from_this_message_only`.
- Screenshot with a source and a ticket: `/home/first/.cache/opencode/browser-exports/9e3a819a4e3d2c77c31c588f8f3ecd9bd62460a2c8d9772b53bcb72656b333b1/4ac87850-a492-439d-b71c-e9c4665328b2/0/screenshot.jpeg`.
