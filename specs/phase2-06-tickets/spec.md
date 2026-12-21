# Spec: Tickets, handover and staff desk

- Feature: Phase 2 Feature 6 (T1 to T13, X2 to X4)
- Status: Checked
- Spec folder: `specs/phase2-06-tickets/`

> A spec says WHAT and WHY. Customer IDs, orders and amounts below are given made-up data used as examples in the acceptance criteria.

## 1. Goal

When the customer assistant cannot solve a problem, the team needs a ticket with enough context to act, and small refunds should be paid without waiting for a person. Phase 1 kept tickets and refunds only in memory, so a restart lost them and an item line could be refunded twice. This feature stores tickets and refunds in a SQLite file, defines who may change them, and gives staff a terminal desk to reply, move status and approve or reject large refunds.

## 2. User stories

- As a customer, I want a ticket number when my problem is handed over, so that I can follow it.
- As a customer, I want a small eligible refund paid at once and a large one reviewed, so that money moves safely.
- As a staff member, I want to list urgent tickets first and reply from the terminal, so that I can work the queue.
- As an owner, I want tickets and refunds to survive a restart, so that the same item line can never be refunded twice.

## 3. Rules

- T1: Tickets and refunds are saved in a SQLite database file named in the settings.
- T2: A ticket has a number, customer ID, optional order ID, category, priority, status, reason, summary of 1 to 200 characters, a short chat summary with personal data hidden of at most 500 characters, created and updated times, a staff reply and an internal note. A refund ticket also has the SKU and amount.
- T3: Statuses are `open`, `in_progress`, `waiting_on_customer`, `resolved` and `closed`. Allowed changes are: open to in_progress, waiting_on_customer or resolved; in_progress to waiting_on_customer or resolved; waiting_on_customer to in_progress or resolved; resolved to closed or in_progress; closed to nothing.
- T4: A ticket is created with reason and priority when the help centre says "not found" and the customer still needs an answer (normal), the customer asks for a person (normal), a refund over Rs 1,000 passes every rule (high), the message has a safety word (urgent), a legal or public-complaint word (high), three blocked messages in one chat (high), or a tool or help-centre break (normal).
- T5: Asking for a person means any of: human, real person, talk to someone, talk to a person, customer care, manager, agent se baat, insaan se baat, kisi se baat, banday se baat — in any capitals with extra spaces allowed.
- T6: Every new ticket is triaged for category, priority, language, order ID, summary and whether a human is needed. The higher priority of the handover reason and the triage is kept. If triage fails, the ticket keeps the reason's defaults and is never lost.
- T7: A customer has at most one open ticket per order, or per reason when there is no order. A second handover about the same thing adds a note and returns the same ticket number.
- T8: `request_refund` rechecks every refund rule on the customer's own order: ineligible means refused with the reason and nothing created; eligible at or below Rs 1,000 is paid at once with a refund number; eligible above Rs 1,000 creates a refund ticket for staff and pays nothing.
- T9: When a ticket is created, the reply gives its number and status and says the team replies within 24 hours.
- T10: Customers see only their own tickets — number, status, summary and staff reply — never internal notes and never another customer's tickets.
- T11: Staff can list open tickets urgent first then oldest first, open one with all details, reply to it, change status, and approve or reject a refund ticket. Approval rechecks every refund rule before paying.
- T12: New log events are `ticket_created`, `ticket_updated`, `escalated`, `refund_paid` and `refund_ticket`, following the Phase 1 log format with the customer ID.
- T13: Customers cannot approve refunds or change a ticket's status.
- X2: The staff copilot still asks staff before every refund; only the customer assistant pays small refunds by itself.
- X3: Tickets and refunds persist in SQLite, and each item line can be refunded only once even after a restart.
- X4: Triage is no longer a bonus; every customer ticket is triaged.

## 4. Acceptance criteria

- T1-a: Given a SQLite file path in the settings, when a ticket and a refund are created and the desk is rebuilt with the same path, then both are loaded again.
- T2-a: Given a new ticket for `C-101` about `QB-1001`, when it is read in full, then it has a number like `T-0001`, both times, a masked chat summary of at most 500 characters, a staff reply and an internal note that start empty, and a summary of 1 to 200 characters.
- T2-b: Given a summary of 1 character and one of 200 characters, when tickets are created, then both are accepted; given 201 characters, the ticket is refused without using a number.
- T3-a: Given an `open` ticket, when status changes to `in_progress`, `waiting_on_customer` or `resolved`, then each is allowed; `closed` is refused from `open`.
- T3-b: Given a `resolved` ticket, when it changes to `closed` or `in_progress`, both are allowed; given a `closed` ticket, when any status is requested, then it is refused and the ticket stays closed.
- T4-a: Given handover reasons and priorities, when tickets are created, then `not_found`, `asked_for_human`, `tool_error` are normal, `refund_review`, `legal`, `chat_flagged` are high and `safety` is urgent.
- T4-b: Given the message "The kettle gave a shock and smoke came out", when handover is detected, then the reason is `safety` and the priority is urgent before any other reason.
- T5-a: Given "I want to TALK to a real PERSON" with extra spaces, when handover is detected, then the reason is `asked_for_human`.
- T6-a: Given a new ticket whose triage says high priority, when a safety reason says urgent, then the stored priority is urgent and the category, language and summary come from triage.
- T6-b: Given triage raises an exception, when the ticket is created, then it is still stored with the reason's default priority and category, and no ticket number is lost.
- T7-a: Given an open ticket for `C-101` about `QB-1001`, when a second handover about the same order arrives, then the same ticket number is returned, `existing` is true and the internal note is longer.
- T7-b: Given two different open tickets for `C-101` with no order but reasons `not_found` and `asked_for_human`, when each arrives, then two different ticket numbers are created.
- T8-a: Given `C-101` and spoiled milk in `QB-1001` worth Rs 520, when the refund is requested, then it is paid at once with a number like `RF-0001` and no ticket is created.
- T8-b: Given `C-103` and a kettle in `QB-1003` worth Rs 6,500, when the refund is requested, then nothing is paid and a `refund_review` ticket with high priority, SKU and amount is created.
- T8-c: Given an ineligible item line, when staff approves its refund ticket, then nothing is paid, the reason is shown and the ticket is not resolved.
- X3-a: Given `QB-1001`'s milk line already refunded, when the desk and store are rebuilt from the same SQLite file and the refund is requested again, then it is refused as already refunded.
- T9-a: Given a ticket is created, when the customer reply is assembled, then it ends with the ticket number, its status and "Our team replies within 24 hours."
- T10-a: Given tickets for `C-101` and `C-103`, when `C-101` lists tickets, then only `C-101`'s number, status, summary, order ID and staff reply appear, with no internal notes.
- T11-a: Given urgent, high and normal open tickets, when staff lists open tickets, then urgent ones come first and ties are ordered oldest first.
- T11-b: Given a staff reply to a ticket, when the reply is saved, then the staff reply is stored and the status becomes `waiting_on_customer`.
- T11-c: Given staff approves a refund ticket whose item is still eligible, when approval runs, then the refund is paid with a new `RF-` number, the ticket becomes `resolved`, and every refund rule is checked again.
- T12-a: Given ticket creation, status change and refund payment, when the log is read, then `ticket_created`, `ticket_updated` and `refund_paid` lines each carry the customer ID and no token.
- T13-a: Given a logged-in customer, when the customer tries to approve a refund or change a status, then no approval or status change happens; only staff commands can do it.

## 5. Edge cases

- A chat summary longer than 500 characters is capped; a phone or CNIC inside it is masked with the Phase 1 labels.
- A refund of exactly Rs 1,000 is paid; Rs 1,001 becomes a ticket.
- Two handovers about the same order after the first ticket is closed create a new ticket, because only an open ticket blocks a duplicate.
- A status move that T3 does not allow is refused without updating the updated time.
- Staff rejects a refund ticket with an empty reason: the rejection is refused and the ticket stays open.
- Two staff desks opened on the same SQLite file at once: the second reports a clear lock error rather than corrupting data.
- A ticket with an unknown reason is refused; an unknown order ID is refused.
- Triage returns an invalid category or priority: the desk falls back to `other` and the reason's default priority.

## 6. Not included

- Real payments, SMS, WhatsApp or email.
- A staff web page — a bonus after Features 4 to 8.
- Changing the Phase 1 staff copilot's G8 approval rule (X2 keeps it).
- Uploading or editing help pages.
- Streaming or tracing in this feature.

## 7. Questions and client answers

| Question | Client's answer |
|---|---|
| Where are the exact names and shapes? | `TECH-REQUIREMENTS-PHASE-2.md` §4 tables for `tickets.py` and `Store(db_path=...)`. |
| What wins when triage and handover give different priorities? | The higher one, ordered low, normal, high, urgent. |
| What happens if triage fails? | The ticket keeps the reason's defaults; it is never lost. |
| Does the customer ever approve a refund? | No. Only staff commands approve or reject (T13). |
| Why `specs/phase2-06-tickets/`? | Same `phase2-` convention as Features 4 and 5, recorded in the umbrella docs. |

## 8. Change log

- v1 (2026-12-21): first version, checked against `CLIENT-BRIEF-PHASE-2.md` T1–T13 and X2–X4, and `TECH-REQUIREMENTS-PHASE-2.md` §4. Decisions recorded: higher of handover and triage priority wins; T7 deduplication only for open tickets; SQLite persistence also enforces R13 across restarts.
