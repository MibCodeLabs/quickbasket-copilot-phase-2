# Spec: Staff web page

- Feature: Phase 2 bonus 2 (row 21)
- Status: Checked
- Spec folder: `specs/phase2-bonus-04-staff-web-page/`

> A spec says WHAT and WHY. The password lives only in the backend's `.env`; no secret is placed in `web/`. Terminal `staff` commands keep working.

## 1. Goal

Staff currently work tickets only from the terminal. A password-protected web page in `web/` lets them see the ticket queue, open details, reply, move status and approve or reject refund tickets, including the overdue-first view from the reply-time bonus. Money and status rules stay in plain Python in `copilot/tickets.py`.

## 2. User stories

- As a staff member, I want to work tickets from a browser, so that I can reply and approve refunds without a terminal.
- As an owner, I want the page protected by a staff password from the backend settings, so that customers cannot approve their own refunds.

## 3. Rules

- SW1: Staff log in with `STAFF_PASSWORD` from `.env` and receive an unguessable staff token; a wrong password gets 401, and an unset password disables staff login with a clear message.
- SW2: Every `/api/staff/*` endpoint requires a staff token; customer tokens and unauthenticated requests get 401. No key or password appears in `web/`, replies or logs.
- SW3: The page lists open tickets urgent first then oldest first (T11), and offers an overdue-first view using the reply-time helper (bonus 5).
- SW4: Staff can open one ticket with all T2 fields (including the internal note), reply to it (status becomes `waiting_on_customer`) and change status only along T3's allowed moves.
- SW5: For a `refund_review` ticket, staff can approve (all rules rechecked before paying, ticket resolved on success) or reject with a reason (staff reply and resolved). If the item is no longer eligible, nothing is paid and the reason is shown.
- SW6: The terminal `staff` commands remain unchanged, and the staff view works on a phone-sized screen.

## 4. Acceptance criteria

- SW1-a: Given `STAFF_PASSWORD=secret` in the backend environment, when `/api/staff/login` receives the correct password, then 200 with a long random token; a wrong password returns 401 "Wrong staff password."
- SW1-b: Given `STAFF_PASSWORD` is empty, when `/api/staff/login` is called, then 503 with a clear message and no token.
- SW2-a: Given a logged-in customer token and no staff token, when `/api/staff/tickets` is called, then 401; with a valid staff token, then 200.
- SW2-b: Given all files under `web/`, when searched, then no `STAFF_PASSWORD` value, `AIza` or API key appears.
- SW3-a: Given urgent, high and normal open tickets, when the staff page lists tickets, then urgent comes first and ties are oldest first; switching to overdue view shows overdue tickets first by due time.
- SW4-a: Given a ticket, when staff opens it, then all T2 fields including `internal_note` appear; replying saves `staff_reply` and sets status `waiting_on_customer`.
- SW4-b: Given a `closed` ticket, when staff requests `open`, then 400 or `{"ok": false}` and the ticket stays closed; allowed moves such as `open → in_progress` succeed.
- SW5-a: Given a `refund_review` ticket for `C-103` / `QB-1003` / Rs 6,500, when staff approves, then `store.issue_refund` rechecks all rules, pays `RF-0002` and resolves the ticket.
- SW5-b: Given an item already refunded, when staff approves its refund ticket, then nothing is paid, the reason is returned and the ticket is not resolved.
- SW5-c: Given a refund ticket, when staff rejects with "Not eligible", then the staff reply contains the reason and the ticket becomes `resolved`; an empty reason is refused.
- SW6-a: Given `python -m copilot.cli staff tickets` and `staff approve`, when run after web actions, then they see the same persisted tickets and refunds.

## 5. Edge cases

- Staff token expires after 8 hours and requires a new staff login.
- Two staff logins issue different tokens; logging out invalidates that token only.
- A ticket ID that does not exist returns 404 on detail, reply, status, approve or reject.
- A non-refund ticket sent to approve/reject is refused without paying.
- A customer password entered on the staff login page is simply rejected; no customer data is returned.

## 6. Not included

- Staff sign-up or password reset; one shared password in `.env`.
- Automatic refund approval by staff web without rechecking R7–R13.
- Real payments, SMS or email.
- Changing the customer chat or terminal staff copilot rules.

## 7. Questions and client answers

| Question | Client's answer |
|---|---|
| Where does the staff password live? | Only in the backend `.env` as `STAFF_PASSWORD`; the web page sends it to `/api/staff/login` and never stores it. |
| Can customers reach staff endpoints? | No; `/api/staff/*` uses its own token store, separate from customer sessions (SW2, T13). |
| Does this replace the terminal staff desk? | No; `python -m copilot.cli staff ...` keeps working against the same SQLite file (SW6). |

## 8. Change log

- v1 (2026-12-22): first version, checked against Assignment Part 6 ("A staff web page: ticket list, reply, approve or reject refunds, protected by a staff password in the settings") and T3/T11/T13/T14 in `CLIENT-BRIEF-PHASE-2.md`.
