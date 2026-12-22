# Plan: Customer web chat (Feature 7)

- Spec: specs/phase2-07-web-chat/spec.md
- Master queue: specs/main-tasks.md §Phase 2: Feature 7 (P7.1–P7.5)

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach

Move the existing React/Vite app from `frontend/` to `web/`, keep the staff panel as one view, and add a customer view that calls only the Phase 2 `/api/*` endpoints. The browser holds the session token in component state and sends it in the Authorization header; it never reads `.env` or calls a model provider. Vite proxies `/api` to the backend in development, so requests are same-origin. FastAPI serves the built `web/dist` folder when it exists. No backend guardrail or money rule changes here.

## 2. Files

| File | New or changed | What it does |
|---|---|---|
| `web/` | Moved from `frontend/` | React/Vite app at the folder name required by TECH-REQUIREMENTS-PHASE-2 §2. |
| `web/src/CustomerChat.jsx` | New | Login, chat, typing state, sources, ticket, My tickets, buttons. |
| `web/src/StaffDesk.jsx` | New | Existing staff panel code moved out of `App.jsx`, endpoints unchanged. |
| `web/src/App.jsx` | Changed | Switches between the customer chat and staff desk views. |
| `web/src/styles.css` | Changed | Responsive layout for a 375 px viewport. |
| `web/vite.config.js` | Changed | Proxy `/api` plus the Phase 1 staff paths to `http://127.0.0.1:8000`. |
| `copilot/api.py` | Changed | Optionally serve built `web/dist` at `/` for a same-origin page. |
| `tests/test_frontend.py` | Changed | Structural checks use `web/` and the new `/api/*` tokens. |
| `specs/phase2-07-web-chat/{spec,plan,tasks}.md` | New | The feature's WHAT, HOW and checklist. |
| `specs/main-spec.md`, `specs/main-tasks.md` | Changed | Stage cells and ticks; row 13 carry-over in its own commit. |

## 3. Data

Login request `{"customer_id": "C-101", "last4": "4567"}` → 200 `{"token", "customer_id", "name"}`. Chat request `{"chat_id": "chat-1", "message": "..."}` with `Authorization: Bearer <token>` → 200 `{"chat_id", "reply", "sources": [str], "ticket": {"ticket_id", "status"} or None}`. Tickets response `{"tickets": [{"ticket_id", "status", "summary", "order_id", "staff_reply"}]}`.

Browser state per session: `token`, `customer_id`, `name`, `chat_id` (a `crypto.randomUUID()`), `messages` list, `busy` flag and the last ticket. No token is written to localStorage or logged; a refresh returns to login. Each reply stores its own `sources` so W3 shows only the sources for that answer.

## 4. Functions

| Component / function | Input | Output | Rules |
|---|---|---|---|
| `login(customerId, last4)` | two strings | sets token/name on 200, shows backend detail on failure | W1 |
| `send(message)` | text | appends customer and assistant messages, sources and ticket; sets busy while awaiting | W2, W3, W4 |
| `loadTickets()` | none | GET `/api/tickets` and renders public ticket fields | W5 |
| `talkToPerson()` | none | calls `send("I want to talk to a real person")` so the API detects `asked_for_human` | W6 |
| `newChat()` | none | new `chat_id`, clears messages and ticket | W7 |
| `logout()` | none | POST `/api/logout`, clears token and messages | W7 |
| `api(path, body, token)` | path, body, token | JSON response or thrown error with the backend detail | W1–W7 |
| `mount built web/dist` | FastAPI app | optional static route when the folder exists | W8 |

The staff desk keeps its existing endpoints `POST /chat`, `POST /approve`, `GET /tickets`, `GET /refunds`, `GET /logs/summary`. Customer calls use `/api/login`, `/api/chat`, `/api/tickets`, `/api/logout` and `/api/health` only.

## 5. Screens

One page with two views: customer chat (default) and staff desk. The customer view has a login card, the conversation, a message box with Send, a sources line under each answer, a ticket badge when present, a "My tickets" panel and three buttons: Talk to a person, New chat, Log out. While a request is in flight, Send is disabled and "typing…" is shown. The layout uses a single column under 600 px.

## 6. Test plan

| Check | What to verify | Where |
|---|---|---|
| `test_frontend_files_exist` | moved `web/` shell and source files | `tests/test_frontend.py` |
| `test_frontend_uses_only_backend_endpoints` | all `/api/*` paths and staff paths, no `data/` or provider host | `tests/test_frontend.py` |
| `test_frontend_has_no_secret_or_provider_call` | no `AIza`, key, `import.meta.env` or model SDK in `web/` | `tests/test_frontend.py` |
| `test_frontend_customer_view_tokens` | login, typing, sources, ticket, My tickets and the three buttons appear in source | `tests/test_frontend.py` |
| `test_frontend_vite_proxies_api` | Vite config proxies `/api` to the backend | `tests/test_frontend.py` |
| W1–W8 manual checklist | login, typing, sources, ticket, tickets, buttons, keys, phone layout | `specs/phase2-07-web-chat/tasks.md` |

Tests are structural and run offline without Node. Real browser proof is the manual checklist; any answer-sheet evidence is supplied by the user outside GitHub.

## 7. Risks

- Folder move breaks imports or tests: update `tests/test_frontend.py` and `.gitignore` paths together; keep `frontend/dist` ignored and ignore `web/dist`.
- Vite dev proxy on 5173 versus backend 8000: proxy `/api` and keep the Phase 1 paths; same-origin avoids CORS.
- FRONTEND_ORIGIN must match the served address if CORS is used; the proxied page does not need it.
- Token in memory only: a refresh loses the session, which matches W7; never store it in browser storage.
- Busy state stuck on error: clear `busy` in a `finally` block and show the backend detail.
- Ticket notice duplication: the backend appends the 24-hour promise, so the page must not append its own.
- Staff desk regression: keep its endpoints and pending-refund fields untouched in `StaffDesk.jsx`.
- Keys: grep the whole `web/` folder for `AIza`, key names and provider hosts before finishing.
