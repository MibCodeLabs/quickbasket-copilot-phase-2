# Plan: Staff web page (row 21)

- Spec: specs/phase2-bonus-04-staff-web-page/spec.md
- Master queue: specs/main-tasks.md §Phase 2 bonuses (B4)

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach

Add a separate staff token store and `/api/staff/*` endpoints to `create_app`, backed by the existing `TicketDesk`, `Store`, `approve_refund_ticket` and `reject_refund_ticket`. The password is read only from `STAFF_PASSWORD` (or injected in tests) and compared with `hmac.compare_digest`. A new React view `web/src/StaffWeb.jsx` uses those endpoints; the existing terminal `staff` commands and `StaffDesk` component stay untouched.

## 2. Files

| File | New or changed | What it does |
|---|---|---|
| `copilot/api.py` | Changed | `create_app(..., staff_password=None)`, staff token store, `/api/staff/login|logout|tickets|ticket/{id}|reply|status|approve|reject`. |
| `.env.example` | Changed | Commented `STAFF_PASSWORD=` placeholder (non-secret). |
| `web/src/StaffWeb.jsx` | New | Password login, ticket list (normal + overdue), detail, reply, status, approve/reject. |
| `web/src/App.jsx` | Changed | Third view button for the staff web page. |
| `web/src/styles.css` | Changed | Styles for the staff web panel. |
| `tests/test_staff_web.py` | New | Offline tests named `test_SW…`. |
| `tests/test_frontend.py` | Changed | Structural checks for `StaffWeb.jsx` and no secret. |
| `specs/phase2-bonus-04-staff-web-page/{spec,plan,tasks}.md` | New | WHAT, HOW, ordered steps. |
| `specs/main-spec.md`, `specs/main-tasks.md` | Changed | Row 21 stage cells and ticks; row 20 carry-over in its own commit. |

## 3. Data

```text
STAFF_PASSWORD from settings (empty disables staff login -> 503)
staff_tokens: dict[token, expiry_monotonic]    # 8 h lifetime
login request:  {"password": "..."} -> 200 {"token": "..."} | 401 {"detail": "Wrong staff password."}
staff auth:     Authorization: Bearer <staff token>
GET /api/staff/tickets?overdue=1 -> {"tickets": desk.overdue_tickets()}
GET /api/staff/tickets          -> {"tickets": desk.open_tickets()}
GET /api/staff/ticket/{id}      -> full T2 dict or 404
POST /api/staff/reply           {"ticket_id", "text"}
POST /api/staff/status          {"ticket_id", "status"}
POST /api/staff/approve         {"ticket_id"} -> approve_refund_ticket(desk, store, ticket_id)
POST /api/staff/reject          {"ticket_id", "reason"} -> reject_refund_ticket(desk, ticket_id, reason)
```

Staff tokens and customer tokens live in separate dictionaries; neither is ever logged. `STAFF_PASSWORD` is never echoed in a response or stored in `web/`.

## 4. Functions

| Function | Input | Output | Rules |
|---|---|---|---|
| `create_app(..., staff_password=None)` | optional password override | app with staff endpoints | SW1, SW2 |
| `_staff_from_header(authorization)` | header | staff token or 401 | SW2 |
| `/api/staff/login` | password | staff token, 401 wrong, 503 unset | SW1 |
| `/api/staff/logout` | staff token | `{"ok": true}` | SW2 |
| `/api/staff/tickets` | staff token, `overdue` flag | open tickets or overdue-first tickets | SW3 |
| `/api/staff/ticket/{ticket_id}` | staff token, ID | full T2 dict or 404 | SW4 |
| `/api/staff/reply` | staff token, ID, text | `desk.reply` result | SW4 |
| `/api/staff/status` | staff token, ID, status | `desk.set_status` result (T3 enforced) | SW4 |
| `/api/staff/approve` | staff token, ID | `approve_refund_ticket` result | SW5 |
| `/api/staff/reject` | staff token, ID, reason | `reject_refund_ticket` result | SW5 |
| `StaffWeb` component | staff interactions | login, list, detail, reply, status, decisions | SW3–SW6 |

No model is created here; all ticket and refund rules come from `copilot/tickets.py` and `copilot/store.py`.

## 5. Screens

"Staff web" view in `web/`: password login, refreshable ticket list with an "Overdue first" toggle, selected ticket detail (all T2 fields including internal note), reply input, status select and Approve/Reject controls for `refund_review` tickets. Single-column layout under 600 px.

## 6. Test plan

| Test name | Checks criterion | Test file |
|---|---|---|
| `test_SW1_staff_login_and_wrong_password` | SW1-a | `tests/test_staff_web.py` |
| `test_SW1_unset_password_disables_login` | SW1-b | `tests/test_staff_web.py` |
| `test_SW2_customer_token_rejected` | SW2-a | `tests/test_staff_web.py` |
| `test_SW2_no_secret_in_web_files` | SW2-b | `tests/test_frontend.py` |
| `test_SW3_tickets_and_overdue_order` | SW3-a | `tests/test_staff_web.py` |
| `test_SW4_ticket_detail_reply_and_status` | SW4 | `tests/test_staff_web.py` |
| `test_SW5_approve_rechecks_and_pays` | SW5-a, SW5-b | `tests/test_staff_web.py` |
| `test_SW5_reject_writes_reply` | SW5-c | `tests/test_staff_web.py` |
| `test_SW6_terminal_commands_share_db` | SW6 | `tests/test_staff_web.py` |

All tests use `TicketDesk(tmp_path)`, `Store(db_path=...)`, `TestClient` and temp logs; no Gemini, Qdrant Cloud or `.env`.

## 7. Risks

- Customer tokens must never authenticate staff endpoints; keep two independent token dicts.
- Do not inject `STAFF_PASSWORD` into `web/` or error text; compare in backend only with `hmac.compare_digest`.
- Approve must call `store.issue_refund` so R7–R13 are rechecked, never a direct ticket update.
- T3 status transitions are enforced by `desk.set_status`; the UI shows only allowed moves but the backend is authoritative.
- Staff web and terminal `staff` commands must open the same `DB_PATH` so actions are visible in both.
- `/api/staff/tickets?overdue=1` uses `desk.overdue_tickets()` from bonus 5, preserving T11 order for the default view.
