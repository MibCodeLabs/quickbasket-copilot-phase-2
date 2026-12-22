# Tasks: Streaming web replies (row 20)

- Plan: specs/phase2-bonus-03-streaming/plan.md
- Master queue: specs/main-tasks.md §Phase 2 bonuses (B3)

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] B3.1 (ST1–ST6): Write and check the spec with checked-text streaming and SSE event shapes | Files: specs/phase2-bonus-03-streaming/spec.md | Done when: Status Checked, committed, checked by the user (No AI).
- [x] B3.2a: Write the plan with exact helper names, SSE shapes and per-criterion test plan | Files: specs/phase2-bonus-03-streaming/plan.md | Done when: committed, no code.
- [x] B3.2b: Write this ordered task list, tests before code | Files: specs/phase2-bonus-03-streaming/tasks.md | Done when: committed, no code.
- [ ] Carry-over (AGENTS.md §10 exception): commit row 19 ✅, dated changelog with the merged PR #9 link and B2.6 tick | Files: specs/main-spec.md, specs/phase2-bonus-02-hybrid-search/tasks.md | Done when: PR #9 confirmed merged; change is its own commit after spec/plan/tasks and before tests/code.
- [x] B3.3 (ST1–ST6): Write ≥7 failing `test_ST…` tests and update frontend structural checks | Files: tests/test_streaming.py, tests/test_frontend.py | Done when: `uv run pytest` shows the new tests red, committed.
- [x] B3.4 (ST1–ST5): Implement `chat_steps` and `POST /api/chat/stream` with SSE events | Files: copilot/customer_agent.py, copilot/api.py | Done when: all tests green; `/api/chat` unchanged; no raw text streamed.
- [x] B3.5 (ST6): Read SSE in `web/src/CustomerChat.jsx`, show steps and progressive reply, style the step line | Files: web/src/CustomerChat.jsx, web/src/styles.css | Done when: `npm run build` succeeds; browser check shows steps, progressive reply, sources and ticket.
- [x] B3.6: Set spec Status Done, commit, hand PR and merge to the user | Done when: all tests green, PR merged, row 20 progress carried per AGENTS.md §10.
- [x] Last: run `uv run pytest`, confirm the spec, plan, tasks and code agree | Done when: all tests green and no guardrail weakened.

## Browser check record (2026-12-22)

Built `web/dist` served by FastAPI with a delayed fake help search:

- Wait for "Using search_help" succeeded while the search was in flight; Send was disabled with "typing…".
- Network body for `/api/chat/stream` had `event: step` at byte 0, `event: chunk` at 43 and `event: done` at 192; final view showed "From: Delivery times and fees › Delivery fee" with no console errors.
- Steps are emitted live from `CustomerMiddleware.wrap_tool_call` via a queue/thread while the agent works; reply chunks are emitted only after G3/G6/G7 checks pass on the full reply.
