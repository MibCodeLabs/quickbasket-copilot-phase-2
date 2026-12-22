# Spec: Streaming replies in the web chat

- Feature: Phase 2 bonus 1 (row 20)
- Status: Checked
- Spec folder: `specs/phase2-bonus-03-streaming/`

> A spec says WHAT and WHY. The existing `/api/chat` endpoint and its JSON contract stay unchanged; this bonus adds a streaming endpoint beside it.

## 1. Goal

Customers should see progress while the assistant works (which tool it is using) and then receive the reply progressively, without waiting in silence. To keep privacy and guardrails intact, no text is streamed until the G3/G6/G7 output checks have passed on the assembled reply.

## 2. User stories

- As a customer, I want to see tool steps and a progressively appearing reply, so that the chat feels responsive.
- As an owner, I want streamed text still checked for canary leaks and personal data, so that streaming does not bypass guardrails.

## 3. Rules

- ST1: `POST /api/chat/stream` takes the same authorization header and JSON body as `/api/chat` and answers with server-sent events (SSE).
- ST2: Tool step events are emitted before any reply text while the assistant is working.
- ST3: Reply chunks are streamed only after the full reply has passed the G3/G6/G7 output checks; raw or unmasked model text is never streamed.
- ST4: A final event carries the complete checked reply, sources and ticket (with the 24-hour promise when a ticket was created), matching `/api/chat`'s result.
- ST5: Token, handover, rate-limit and tool-error behaviour match `/api/chat`; `/api/chat` itself is unchanged.
- ST6: The customer web chat shows tool steps and the progressive reply, keeps Send disabled with "typing…" until done, and contains no keys.

## 4. Acceptance criteria

- ST1-a: Given a valid `C-101` token, when `POST /api/chat/stream` is called with `{"chat_id": "chat-1", "message": "How much is delivery?"}`, then the response is `text/event-stream` with named events.
- ST2-a: Given a scripted `search_help` tool call, when the stream is read, then a `step` event naming `search_help` appears before any `chunk` event.
- ST3-a: Given a model reply containing `QB-SECRET-7731` or a CNIC, when the stream is read, then no event contains the raw canary or CNIC; the exact G3 reply or `[CNIC]` is streamed instead.
- ST3-b: Given a normal reply, when the stream is read, then `chunk` events concatenate to the final checked reply.
- ST4-a: Given a search result and a created ticket, when the final `done` event is read, then it contains `reply`, `sources`, `ticket` and the 24-hour promise exactly as `/api/chat` does.
- ST5-a: Given no token, when `POST /api/chat/stream` is called, then 401 is returned before any event; over G15, 429 is returned with no stream.
- ST5-b: Given a broken help search, when the stream is read, then an apology with a ticket offer is streamed and the endpoint does not crash.
- ST6-a: Given the built `web/` page, when a message is sent, then tool steps and progressive text appear, Send is disabled with "typing…" until done, and no key appears in any web file.

## 5. Edge cases

- A reply with no tool calls streams no `step` events, only `chunk` and `done`.
- A handover message creates the ticket before the agent runs and the `done` event carries it.
- Sources from earlier turns are not repeated (A9 fix preserved).
- A cancelled fetch leaves the UI re-enabled with an error shown, not stuck on "typing…".
- An empty or whitespace-only reply still emits `done` with empty `reply` and no crash.

## 6. Not included

- Token-by-token streaming from the LLM API (chunks are emitted from the checked reply).
- Changing `/api/chat`, Phase 1 guardrails, T8 refund rules or the customer instructions.
- A staff web page (a separate bonus).

## 7. Questions and client answers

| Question | Client's answer |
|---|---|
| What does "the reply only after the output checks" mean? | The assistant completes and G3/G6/G7 checks run on the full reply first; tool steps stream during work, then checked reply chunks stream, then `done` (Assignment Part 6). |
| Why SSE instead of WebSockets? | SSE works through the same Vite/backend proxy and needs no new dependency. |

## 8. Change log

- v1 (2026-12-22): first version, checked against Assignment Part 6 ("Streaming: Show tool steps while the assistant works; the reply only after the output checks") and `CLIENT-BRIEF-PHASE-2.md` A9–A12, G6/G7/G15.
