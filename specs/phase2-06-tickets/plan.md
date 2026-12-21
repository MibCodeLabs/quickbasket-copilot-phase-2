# Plan: Tickets, handover and staff desk (Feature 6)

- Spec: specs/phase2-06-tickets/spec.md
- Master queue: specs/main-tasks.md §Phase 2: Feature 6 (P6.1–P6.5)

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach

Replace the Feature 5 fake-desk wiring with a real `TicketDesk` backed by SQLite, and add a `db_path` to `Store` so refunds and their "already refunded" lines survive a restart. Handover detection becomes a shared function used by the API; triage is wrapped so a failed structured call never loses a ticket. Money is still decided in plain Python by `Store.check_refund` and `Store.issue_refund` — the desk only records tickets and staff decisions. The Phase 1 staff copilot and its G8 approval rule stay untouched.

## 2. Files

| File | New or changed | What it does |
|---|---|---|
| `copilot/tickets.py` | New | `REASONS`, `STATUSES`, `MOVES`, `detect_handover`, `TicketDesk`, approval/rejection helpers. |
| `copilot/store.py` | Changed | `Store(..., db_path=None)` loads and saves refunds and tickets in SQLite; R13 holds after restart. |
| `copilot/agent.py`, `copilot/api.py` | Changed | F5 tools and API handover now use the real desk; API imports the real `detect_handover`. |
| `copilot/customer_agent.py` | Changed | Tool uses real desk and adds triage to new tickets. |
| `copilot/cli.py` | Changed | `staff tickets`, `staff ticket`, `staff reply`, `staff status`, `staff approve`, `staff reject`. |
| `tests/test_tickets.py` | New | At least 12 offline tests named `test_T…`, `test_X…`. |
| `specs/phase2-06-tickets/{spec,plan,tasks}.md` | New | The feature's WHAT, HOW and ordered steps. |
| `specs/main-spec.md`, `specs/main-tasks.md` | Changed | Stage cells and ticks; row 12 carry-over in its own commit. |

## 3. Data

Priority rank: `low` 0, `normal` 1, `high` 2, `urgent` 3. The higher of handover reason and triage wins.

```text
REASONS = {"not_found": "normal", "asked_for_human": "normal",
           "refund_review": "high", "safety": "urgent", "legal": "high",
           "chat_flagged": "high", "tool_error": "normal"}
STATUSES = open, in_progress, waiting_on_customer, resolved, closed
MOVES = {open: [in_progress, waiting_on_customer, resolved],
         in_progress: [waiting_on_customer, resolved],
         waiting_on_customer: [in_progress, resolved],
         resolved: [closed, in_progress], closed: []}

ticket row: ticket_id, customer_id, order_id (nullable), reason, category,
            priority, status, summary, chat_summary, created_at, updated_at,
            staff_reply, internal_note, sku (nullable), amount (nullable),
            refund_reason (nullable)
refund row: refund_id, order_id, sku, reason, amount, customer_id
create result: {"ok": True, "ticket_id": "T-0001", "status": "open", "existing": False}
customer view: {"ticket_id", "status", "summary", "order_id", "staff_reply"}
```

Staff desk ordering: tickets whose status is not `resolved` or `closed`, sorted by priority rank descending, then `created_at` ascending. `chat_summary` is masked with Phase 1 `mask_pii` and capped at 500 characters; `summary` must be 1 to 200 characters.

## 4. Functions

| Function | Input | Output | Rules |
|---|---|---|---|
| `detect_handover(text)` | message | `safety`, `legal`, `asked_for_human` or `None`, in that order | T4, T5 |
| `TicketDesk(db_path=":memory:")` | SQLite path | desk with its own persisted tickets | T1, T3 |
| `desk.create(customer_id, reason, summary, category="other", priority=None, order_id=None, chat_summary="", refund=None)` | ticket fields | create result with `existing` flag | T2, T4, T6, T7 |
| `desk.get(ticket_id)` | number | full T2 dict or `None` | T2, T11 |
| `desk.for_customer(customer_id)` | ID | public fields only | T10 |
| `desk.open_tickets()` | none | open tickets, urgent first then oldest | T11 |
| `desk.set_status(ticket_id, status)` | number, status | `{"ok": True}` or error when T3 forbids it | T3 |
| `desk.reply(ticket_id, text)` | number, text | saves staff reply, status becomes `waiting_on_customer` | T11 |
| `desk.add_note(ticket_id, text)` | number, text | appends to internal note | T7 |
| `approve_refund_ticket(desk, store, ticket_id)` | desk, store, number | pays after all rules are rechecked, resolves ticket, or returns error | T8, T11, X3 |
| `reject_refund_ticket(desk, ticket_id, reason)` | desk, number, reason | staff reply with reason, resolves ticket | T11 |
| `Store(data_dir="data", today=None, db_path=None)` | data folder, date, SQLite path | store that reloads refunds and refunded lines | X3, R13 |

Private helpers may compare priority ranks, mask/cap the chat summary, build SQL rows, wrap `triage_message` with a fallback and emit log events. They stay inside the module. Triage runs through a helper that calls `triage_message(text, model)` with `TicketTriage` from Phase 1; on any failure it returns reason defaults. Callers that have a model (API handover and the customer agent) supply it; no model is created outside `config.py`.

## 5. Screens

No screen in Feature 6. Proof is through `python -m copilot.cli staff …`, the API, and pytest. The staff web page is a bonus.

## 6. Test plan

| Test name | Checks criterion | Test file |
|---|---|---|
| `test_T1_tickets_and_refunds_persist` | T1, X3 | `tests/test_tickets.py` |
| `test_T2_full_ticket_fields_and_masked_chat_summary` | T2 | `tests/test_tickets.py` |
| `test_T2_summary_bounds_1_200_201` | T2 limits | `tests/test_tickets.py` |
| `test_T3_status_moves_and_closed_is_final` | T3 | `tests/test_tickets.py` |
| `test_T4_reasons_and_priorities` | T4 | `tests/test_tickets.py` |
| `test_T4_safety_beats_other_reasons` | T4, T5 | `tests/test_tickets.py` |
| `test_T5_human_phrases_any_case_and_spacing` | T5 | `tests/test_tickets.py` |
| `test_T6_triage_priority_and_failure_fallback` | T6, X4 | `tests/test_tickets.py` |
| `test_T7_one_open_ticket_per_issue` | T7 | `tests/test_tickets.py` |
| `test_T8_a_small_refund_paid` | T8, X2 | `tests/test_tickets.py` |
| `test_T8_b_large_refund_becomes_ticket` | T8 | `tests/test_tickets.py` |
| `test_T8_c_approval_rechecks_rules` | T8, T11 | `tests/test_tickets.py` |
| `test_X3_one_refund_per_line_after_restart` | X3, R13 | `tests/test_tickets.py` |
| `test_T9_reply_has_ticket_and_24_hours` | T9 | `tests/test_tickets.py` |
| `test_T10_customer_sees_only_own_public_fields` | T10 | `tests/test_tickets.py` |
| `test_T11_open_tickets_order_and_staff_actions` | T11 | `tests/test_tickets.py` |
| `test_T12_new_log_events` | T12 | `tests/test_tickets.py` |
| `test_T13_customer_cannot_approve_or_change_status` | T13 | `tests/test_tickets.py` |

All tests use `TicketDesk(":memory:")`, `Store` with `tmp_path` SQLite files where persistence is needed, `FakeChatModel` for triage and the scripted fake for agent runs. No Gemini, Qdrant Cloud or `.env`.

## 7. Risks

- SQLite file locking: use one desk per path at a time; tests use `:memory:` or `tmp_path`. Close connections after each call.
- Refund idempotency: persist both refund rows and the refunded-line set, and reload both when `Store` is built with `db_path`.
- Priority comparison: keep one rank table; never compare priority strings alphabetically.
- Triage failure: catch broadly around `with_structured_output` and fall back to the reason's defaults, never drop the ticket.
- Dedup scope: only an open ticket with the same order (or the same reason without an order) blocks a new ticket; closed tickets allow a fresh one.
- PII in chat summary: mask before storing and cap at 500; cap `summary` check before allocating a ticket number.
- Circular imports: `tickets.py` imports `store.normalize_order_id` only; `store.py` must not import `tickets.py`.
- F5 compatibility: the API's try-import of `detect_handover` will pick up the real function; keep tool signatures unchanged so F5 tests still pass.
- Staff approval rechecks `store.issue_refund`; if the item is no longer eligible, pay nothing and show the reason.
- Logging: new events carry `customer_id`; never log a session token or key.
