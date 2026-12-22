# Plan: Streaming web replies (row 20)

- Spec: specs/phase2-bonus-03-streaming/spec.md
- Master queue: specs/main-tasks.md §Phase 2 bonuses (B3)

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach

Add `POST /api/chat/stream` next to `/api/chat`, sharing the same auth, G15 rate check, handover detection and ticket notice. Run the customer agent to completion first (with its existing G1–G7/G9/G17 middleware), then emit SSE `step` events for tool names used, `chunk` events of the already-checked reply and a final `done` event with sources and ticket. This satisfies "show tool steps while working; the reply only after the output checks" without exposing raw model text. The React customer view reads the SSE stream with `fetch` + `ReadableStream`.

## 2. Files

| File | New or changed | What it does |
|---|---|---|
| `copilot/customer_agent.py` | Changed | `chat_steps(agent, customer_id, chat_id, message)` returns `{"reply", "sources", "ticket", "steps"}`; `chat_once` calls it and drops `steps`, preserving its exact contract. |
| `copilot/api.py` | Changed | Shared turn preparation helper plus `POST /api/chat/stream` SSE generator; `/api/chat` behaviour unchanged. |
| `web/src/CustomerChat.jsx` | Changed | Reads `/api/chat/stream`, shows tool steps and progressive reply, sources and ticket at `done`. |
| `web/src/styles.css` | Changed | Style for the tool-step line. |
| `tests/test_frontend.py` | Changed | Structural checks include the stream endpoint and step token. |
| `tests/test_streaming.py` | New | Offline tests named `test_ST…`. |
| `specs/phase2-bonus-03-streaming/{spec,plan,tasks}.md` | New | WHAT, HOW, ordered steps. |
| `specs/main-spec.md`, `specs/main-tasks.md` | Changed | Row 20 stage cells and ticks; row 19 carry-over in its own commit. |

## 3. Data

SSE event shapes:

```text
event: step
data: {"tool": "search_help"}

event: chunk
data: {"text": "From: Refund policy › How refunds are paid. "}

event: done
data: {"reply": "...", "sources": ["..."], "ticket": {"ticket_id": "T-0001", "status": "open"} or null}
```

`chat_steps` derives `steps` from `ToolMessage.name` in this turn's messages. `chunk` events split the checked reply into ~60-character pieces on whitespace where possible; concatenating them reproduces `reply` exactly. `done.reply` already includes the ticket notice when a ticket exists, matching `/api/chat`.

## 4. Functions

| Function | Input | Output | Rules |
|---|---|---|---|
| `chat_steps(agent, customer_id, chat_id, message)` | agent, IDs, message | `{"reply", "sources", "ticket", "steps"}` | ST2, ST3, ST4 |
| `chat_once(agent, customer_id, chat_id, message)` | same | `{"reply", "sources", "ticket"}` unchanged | A9 |
| `create_app` turn helper | request, token, message | validates token/G15, detects handover, returns prepared agent and ticket | ST5 |
| `POST /api/chat/stream` | header + `{"chat_id", "message"}` | `StreamingResponse` with `text/event-stream` and named SSE events | ST1–ST5 |
| `CustomerChat.send` | message text | reads SSE, renders steps/chunks/sources/ticket | ST6 |

No model is created here; the app uses the injected model, store, desk, search and customers.

## 5. Screens

The customer chat view shows a subtle "Using search_help…" step line while steps arrive, then the progressive reply; Send stays disabled with "typing…" until `done`.

## 6. Test plan

| Test name | Checks criterion | Test file |
|---|---|---|
| `test_ST1_stream_endpoint_returns_sse` | ST1 | `tests/test_streaming.py` |
| `test_ST2_step_before_reply_chunks` | ST2 | `tests/test_streaming.py` |
| `test_ST3_canary_and_pii_never_streamed` | ST3-a | `tests/test_streaming.py` |
| `test_ST3_chunks_concat_to_checked_reply` | ST3-b | `tests/test_streaming.py` |
| `test_ST4_done_has_sources_and_ticket` | ST4 | `tests/test_streaming.py` |
| `test_ST5_auth_and_rate_limit` | ST5-a | `tests/test_streaming.py` |
| `test_ST5_tool_error_apology_streamed` | ST5-b | `tests/test_streaming.py` |
| `test_ST6_frontend_stream_tokens` | ST6 | `tests/test_frontend.py` |

All tests use `FakeChatModel`, fake desk/search, `TestClient` and temp logs; no keys or network. Browser proof is a manual check against the built `web/dist`.

## 7. Risks

- Never stream model text token-by-token before G6/G7/G3 checks; steps (tool names only) may stream while the agent works, then checked reply chunks.
- `StreamingResponse` generator exceptions after headers are sent cannot return a 401/429; all auth and rate checks must happen before constructing the response.
- SSE framing must end with `\n\n` per event and set `Cache-Control: no-cache` so proxies do not buffer.
- Preserve `chat_once`'s exact return keys for hidden tests and A9.
- Keep `/api/chat` unchanged so Feature 5/6/8 tests remain green.
