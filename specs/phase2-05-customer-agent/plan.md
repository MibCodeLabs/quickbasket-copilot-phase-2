# Plan: Customer agent and backend (Feature 5)

- Spec: specs/phase2-05-customer-agent/spec.md
- Master queue: specs/main-tasks.md §Phase 2: Feature 5 (P5.1–P5.5)

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach

Add a new assistant next to the Phase 1 staff agent; do not change the staff agent. The customer assistant reads the customer ID only from `ToolRuntime.context`, exposes exactly eight tools and reuses the Phase 1 guardrail, PII, canary and logging middleware. A new FastAPI app supplies login, logout, chat, tickets and health on the `/api/*` paths while the Phase 1 endpoints remain. In-memory maps hold session tokens, per-customer message times and failed-login times on each app instance.

Feature 5 **wires** `create_ticket` and `request_refund` to the injected desk interface and the existing store rules. The real `TicketDesk`, SQLite persistence, triage and the staff CLI arrive in Feature 6. All Feature 5 tests inject a fake desk, so no ticket module is needed here. `create_app(desk=None)` uses a factory that will construct the real desk in Feature 6; until then supplying no desk gives a clear configuration error rather than a silent failure.

## 2. Files

| File | New or changed | What it does |
|---|---|---|
| `copilot/customer_agent.py` | New | Customer loading, login check, context, eight tools, instructions, `build_customer_agent`, `chat_once`. |
| `copilot/api.py` | Changed | `/api/*` endpoints, token sessions, CORS, rate and login limits, handover before the agent. Phase 1 endpoints stay. |
| `tests/test_customer_agent.py`, `tests/test_api_phase2.py` | New | At least 10 offline tests named `test_A…`. |
| `specs/phase2-05-customer-agent/{spec,plan,tasks}.md` | New | The feature's WHAT, HOW and ordered steps. |
| `specs/main-spec.md`, `specs/main-tasks.md` | Changed | Stage cells and ticks; row 11 carry-over in its own commit. |

## 3. Data

Given `data/customers.json` has 25 records. Shape: `{"customer_id": "C-101", "name": "Ayesha Siddiqui", "phone": "0300-1234567", "area": "Gulshan-e-Iqbal", "order_ids": ["QB-1001"]}`. Login checks only the last four digits of `phone`, e.g. `4567` for C-101, `6789` for C-103, `9011` for C-105.

Shapes used by this feature:

```text
login request:      {"customer_id": "C-101", "last4": "4567"}
login response:     200 {"token": "...", "customer_id": "C-101", "name": "Ayesha Siddiqui"}
                    401 {"detail": "Wrong customer ID or digits."}
chat request:       header Authorization: Bearer <token>
                    {"chat_id": "chat-1", "message": "Where is my order?"}
chat response:      200 {"chat_id": str, "reply": str, "sources": [str],
                         "ticket": {"ticket_id": str, "status": str} or None}
ticket view:        200 {"tickets": [{"ticket_id", "status", "summary", "order_id", "staff_reply"}]}
tool result:        a JSON string in every tool
session token:      long random string from secrets.token_urlsafe(32)
thread ID:          "customer_id:chat_id"
```

Per-app in-memory state: `token -> customer_id`, `customer_id -> [message times]`, `customer_id -> [failed login times]`, and locked IDs with an expiry time. Counters are per app instance, never module globals, and are wiped when the app is rebuilt.

## 4. Functions

| Function | Input | Output | Rules |
|---|---|---|---|
| `load_customers(path="data/customers.json")` | path | `{customer_id: customer dict}` | A1 |
| `check_login(customers, customer_id, last4)` | customers, ID, four digits | `True` only for an existing ID with matching last four digits | A1 |
| `CustomerContext` | `customer_id` | dataclass read by tools as `runtime.context.customer_id` | A3, G14 |
| `CUSTOMER_TOOL_NAMES` | none | the eight exact tool names | A4 |
| `build_customer_agent(model, store, desk, search, customers, checkpointer=None, log_path=...)` | dependencies | `create_agent` with `context_schema=CustomerContext`, tools, A5 instructions and middleware | A4, A5, G1–G7, G9, G13, G17 |
| `chat_once(agent, customer_id, chat_id, message)` | agent, IDs, message | `{"reply", "sources", "ticket"}` from this turn's tool results | A6, A9 |
| `create_app(model=None, store=None, desk=None, search=None, customers=None, log_path=..., frontend_origin=None, max_messages=None)` | optional dependencies | FastAPI app; `None` values come from settings where available | A8, A10–A12 |

Eight tools and their inputs: `search_help(query)`, `get_my_orders()`, `get_order(order_id)`, `find_products(query)`, `check_refund(order_id, sku, reason)`, `request_refund(order_id, sku, reason)`, `create_ticket(summary, reason, order_id=None)`, `check_my_tickets()`. Every tool returns a JSON string. The customer ID comes only from `runtime.context`. `get_order` and `check_refund` treat another customer's order exactly like an unknown order. `request_refund` calls the existing store rules: refuse when ineligible, pay through `store.issue_refund` at or below Rs 1,000, otherwise ask the injected desk for a refund ticket. `create_ticket` calls `desk.create`; with a failed triage the desk keeps the reason's defaults.

`chat_once` invokes with config `{"configurable": {"thread_id": "customer_id:chat_id"}}` and context `CustomerContext(customer_id)`. It collects sources and ticket data only from tool messages produced in that one turn. The API appends the ticket number, its status and "Our team replies within 24 hours." to the reply when a ticket exists (T9).

## 5. Screens

No screen in Feature 5. Proof is via FastAPI's `/docs`, `TestClient`, and direct `chat_once` calls. The React customer page arrives in Feature 7.

## 6. Test plan

| Test name | Checks criterion | Test file |
|---|---|---|
| `test_A1_a_login_returns_token_and_name` | A1 success | `tests/test_api_phase2.py` |
| `test_A1_b_wrong_id_and_digits_share_message` | A1 indistinguishable failure | `tests/test_api_phase2.py` |
| `test_A2_a_logout_invalidates_token` | A2 session end | `tests/test_api_phase2.py` |
| `test_A2_b_chat_without_token_is_401` | A2, A10 | `tests/test_api_phase2.py` |
| `test_A3_customer_id_comes_only_from_session` | A3, A7 | `tests/test_customer_agent.py` |
| `test_A4_exactly_eight_customer_tools` | A4 tool list | `tests/test_customer_agent.py` |
| `test_A5_help_answer_names_source_and_not_found_offers_ticket` | A5 sources and refusal | `tests/test_customer_agent.py` |
| `test_A6_chats_are_isolated_per_customer` | A6 memory, same chat ID | `tests/test_customer_agent.py`, `tests/test_api_phase2.py` |
| `test_A7_other_customers_order_looks_unknown` | A7 identical answer | `tests/test_customer_agent.py` |
| `test_A9_chat_reply_shape_with_ticket` | A9 sources and ticket | `tests/test_api_phase2.py` |
| `test_A10_cors_allows_only_frontend_origin` | A10 CORS | `tests/test_api_phase2.py` |
| `test_A11_tool_error_gives_apology_not_crash` | A11 error path | `tests/test_api_phase2.py` |

All tests use `FakeChatModel`, the fake desk, `Store` with `tmp_path`, `HelpSearch` with fake embeddings and memory Qdrant, and `TestClient(create_app(...fakes...))`. Nothing calls Gemini, Qdrant Cloud or needs `.env`.

## 7. Risks

- Mixing Phase 1 and Phase 2 apps: keep the old endpoints intact and add the `/api/*` routes in the same `create_app`; default parameters let tests inject fakes.
- Desk dependency: Feature 5 only calls the desk interface; the real desk arrives in Feature 6. Do not implement SQLite or triage here.
- Token leakage: generate tokens in the API only, never log them, never echo them in a chat reply.
- Identity spoofing: every tool reads `runtime.context.customer_id`; no tool accepts a customer ID argument.
- Cross-chat memory: always use `"customer_id:chat_id"` as the thread ID, never the bare chat ID.
- Sources from old turns: collect them from this turn's tool results only.
- Handover order: call `detect_handover` before the agent; append the ticket notice after the agent reply.
- Rate and lock boundaries: 20 allowed / 21st 429; five wrong logins lock, a correct try during lock also 429. Use `max_messages` parameter so tests can set small limits.
- CORS exactness: FRONTEND_ORIGIN must match the page address exactly, e.g. `localhost` differs from `127.0.0.1`.
- Middleware order: follow main-plan.md §9 and verify against the LangChain docs before coding.
- Guardrails: reuse G1–G7, do not add staff approval (G8), keep model calls at 8 and `request_refund` calls at 2 per chat.
