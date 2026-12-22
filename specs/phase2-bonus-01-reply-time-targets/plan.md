# Plan: Reply-time targets by priority (row 18)

- Spec: specs/phase2-bonus-01-reply-time-targets/spec.md
- Master queue: specs/main-tasks.md §Phase 2 bonuses (B1)

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach

Add due-time calculation in `copilot/tickets.py` using the ticket's priority and `created_at`, plus an SLA-sorted overdue view on `TicketDesk`. Leave `open_tickets()` and the customer's T9 reply untouched so the Phase 2 contract and hidden tests stay green. Expose the overdue list through a new `staff overdue` terminal command.

## 2. Files

| File | New or changed | What it does |
|---|---|---|
| `copilot/tickets.py` | Changed | `TARGET_HOURS`, `due_at`, `is_overdue`, `TicketDesk.overdue_tickets`. |
| `copilot/cli.py` | Changed | `staff overdue` subcommand. |
| `tests/test_reply_time_targets.py` | New | Offline tests named `test_S…`. |
| `specs/phase2-bonus-01-reply-time-targets/{spec,plan,tasks}.md` | New | WHAT, HOW, ordered steps. |
| `specs/main-spec.md`, `specs/main-plan.md`, `specs/main-tasks.md` | Changed already | Row 18 and bonus queue in commit `f5e00c5`; stage cells updated as work progresses. |

## 3. Data

```text
TARGET_HOURS = {"urgent": 1, "high": 4, "normal": 24, "low": 48}
due_at(ticket) -> datetime   # created_at + TARGET_HOURS[priority], normal fallback
is_overdue(ticket, now=None) -> bool
TicketDesk.overdue_tickets(now=None) -> list[dict]  # active tickets past due,
                                                    # ordered by due_at asc, then seq asc
```

Each returned dict includes all T2 fields plus `due_at` as an ISO string. `created_at` uses `datetime.now().isoformat(timespec="seconds")`. Tests create tickets with explicit `created_at` values or pass `now` to the helpers, so no sleeping or real clock dependency is needed.

## 4. Functions

| Function | Input | Output | Rules |
|---|---|---|---|
| `due_at(ticket)` | ticket dict | `datetime` due time | S1 |
| `is_overdue(ticket, now=None)` | ticket dict, optional `datetime` | `bool` | S2 |
| `TicketDesk.overdue_tickets(now=None)` | optional `datetime` | overdue active tickets with `due_at`, earliest due first | S2, S3 |
| `copilot.cli staff overdue` | none | prints overdue tickets in SLA order | S4 |

Private helpers may parse timestamps safely and normalise a priority fallback. `open_tickets()` is not modified.

## 5. Screens

No screen in this bonus. Proof is `python -m copilot.cli staff overdue` and the offline tests. Future staff web page (row 21) can reuse `overdue_tickets()`.

## 6. Test plan

| Test name | Checks criterion | Test file |
|---|---|---|
| `test_S1_a_urgent_due_one_hour` | S1-a | `tests/test_reply_time_targets.py` |
| `test_S1_b_high_normal_low_due_times` | S1-b | `tests/test_reply_time_targets.py` |
| `test_S2_a_urgent_not_overdue_then_overdue` | S2-a | `tests/test_reply_time_targets.py` |
| `test_S2_b_resolved_and_closed_excluded` | S2-b | `tests/test_reply_time_targets.py` |
| `test_S3_a_more_overdue_first` | S3-a | `tests/test_reply_time_targets.py` |
| `test_S3_b_overdue_before_non_overdue` | S3-b | `tests/test_reply_time_targets.py` |
| `test_S4_a_open_tickets_order_unchanged` | S4-a | `tests/test_reply_time_targets.py` |
| `test_S4_b_staff_overdue_command` | S4-b | `tests/test_reply_time_targets.py` |

All tests use `TicketDesk(":memory:")`, fixed timestamps and `capsys` for the CLI; no keys or network.

## 7. Risks

- Changing `open_tickets()` sorting would break T11 and hidden tests — keep it untouched and use `overdue_tickets()` for SLA views.
- Malformed `created_at` must not crash the staff desk; catch `ValueError` and treat as not overdue.
- Unknown priority falls back to 24 hours, not an exception.
- `staff overdue` must call the same `TicketDesk(db_path)` and `Store(db_path)` as the other staff commands, so it sees persisted tickets.
- Priority rank still follows Phase 2 (`low`, `normal`, `high`, `urgent`); S1 targets are independent of that rank.
