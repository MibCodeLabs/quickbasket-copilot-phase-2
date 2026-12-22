# Spec: Reply-time targets by priority

- Feature: Phase 2 bonus 5 (row 18)
- Status: Checked
- Spec folder: `specs/phase2-bonus-01-reply-time-targets/`

> A spec says WHAT and WHY. The existing T11 staff ordering ("urgent first, then oldest first") must stay unchanged for hidden tests; this bonus adds a separate SLA view.

## 1. Goal

Staff need to know which open tickets have already missed the promised reply time, not just which ones are urgent. The client asked for reply-time targets by priority and for overdue tickets to be shown first, so the desk needs a due time for each ticket and an overdue-first listing without changing the contracted `open_tickets()` order.

## 2. User stories

- As a staff member, I want to see tickets that are past their reply target first, so that I do not miss urgent promises.
- As an owner, I want the targets by priority (urgent 1 h, high 4 h, normal 24 h, low 48 h), so that our 24-hour customer promise is backed by a measurable deadline.

## 3. Rules

- S1: Each ticket gets a due time from its priority and creation time: urgent 1 hour, high 4 hours, normal 24 hours, low 48 hours.
- S2: A ticket is overdue when it is neither `resolved` nor `closed` and the current time is past its due time.
- S3: An SLA-sorted view shows overdue tickets first, ordered by earliest due time; non-overdue active tickets follow by due time.
- S4: The existing `open_tickets()` order (urgent first, then oldest first) is unchanged; SLA ordering lives in a separate helper and staff command.

## 4. Acceptance criteria

- S1-a: Given a ticket created at 10:00 with priority `urgent`, when its due time is computed, then it is 11:00 (1 hour).
- S1-b: Given tickets created at 10:00 with priorities `high`, `normal` and `low`, when their due times are computed, then they are 14:00 (4 h), next day 10:00 (24 h) and two days later 10:00 (48 h).
- S2-a: Given an urgent ticket created at 10:00, when checked at 10:30, then it is not overdue; at 11:01 it is overdue.
- S2-b: Given a `resolved` or `closed` ticket whose due time has passed, when overdue tickets are computed, then it is excluded.
- S3-a: Given a normal ticket due 20 minutes ago and an urgent ticket due 5 minutes ago, when the SLA view is ordered, then the more overdue normal ticket comes first among overdue tickets.
- S3-b: Given overdue and non-overdue active tickets, when the SLA view is ordered, then all overdue tickets appear before any non-overdue ticket.
- S4-a: Given urgent, high and normal open tickets, when `open_tickets()` is called, then urgent still comes first and ties are oldest first, exactly as T11 requires.
- S4-b: Given the staff desk, when `staff overdue` is run, then it prints only overdue tickets in SLA order; `staff tickets` keeps its existing output.

## 5. Edge cases

- A ticket created with a valid timestamp in the future: not overdue, due time still computed.
- A ticket whose `created_at` is malformed: it is treated as not overdue and never crashes the staff command.
- Unknown priority: falls back to the normal 24-hour target.
- Two overdue tickets with the same due time: ordered by ticket number (oldest first).
- Tickets with status `waiting_on_customer` or `in_progress` are still active and can be overdue.

## 6. Not included

- Automatic escalation or auto-closing of overdue tickets.
- Sending SMS, email or WhatsApp reminders.
- Changing T11 `open_tickets()` ordering or the customer's 24-hour reply text (T9).
- A staff web page (a separate bonus).

## 7. Questions and client answers

| Question | Client's answer |
|---|---|
| When does the clock start? | At ticket creation (`created_at`). |
| Are resolved or closed tickets ever overdue? | No (S2). |
| Why a separate SLA view instead of changing `open_tickets()`? | T11 fixes `open_tickets()` as urgent first then oldest, and hidden tests depend on it. |

## 8. Change log

- v1 (2026-12-22): first version, checked against Assignment Part 6 ("Reply-time targets: urgent 1 hour, high 4 hours, normal 24 hours, low 48 hours; overdue tickets shown first") and T11/T12 in `CLIENT-BRIEF-PHASE-2.md`.
