# Spec: Customer web chat

- Feature: Phase 2 Feature 7 (W1 to W8)
- Status: Checked
- Spec folder: `specs/phase2-07-web-chat/`

> A spec says WHAT and WHY. Customer IDs and page names below are given made-up data used as examples in the acceptance criteria.

## 1. Goal

Customers should chat with the assistant on the website instead of in a terminal. The page needs a pretend login, a conversation, visible sources under each answer, ticket numbers when a handover happens, and a small "My tickets" view. It must never hold an API key or talk to Gemini or Qdrant directly — every call goes to our own backend. Staff keep their terminal desk.

## 2. User stories

- As a customer, I want to log in with my ID and the last four phone digits, so that I can chat without a password.
- As a customer, I want to see the source under an answer and a ticket number when one is created, so that I know what to trust and how to follow up.
- As a customer, I want "Talk to a person", "New chat" and "Log out" buttons, so that I control the conversation.
- As an owner, I want no keys in the browser and a layout that works on a phone, so that the page is safe and usable.

## 3. Rules

- W1: A login screen asks for customer ID and the last four phone digits and shows a clear message when login fails.
- W2: A chat screen shows the conversation, a message box and a Send button. While the assistant works, the button is disabled and a "typing…" note shows.
- W3: Under each answer, the sources used are shown.
- W4: When a ticket is created, the chat shows its number and status.
- W5: A "My tickets" view lists the customer's tickets with status and staff reply.
- W6: A "Talk to a person" button hands the chat to the team with reason `asked_for_human`.
- W7: A "New chat" button starts a fresh chat and a "Log out" button forgets the session.
- W8: The page has no API keys or secrets and only talks to our backend. It works on a phone-sized screen.

## 4. Acceptance criteria

- W1-a: Given the login screen, when `C-101` and `4567` are entered, then the chat screen appears with the customer name `Ayesha Siddiqui`.
- W1-b: Given wrong digits or an unknown ID, when login is submitted, then the page stays on login and shows the backend's message "Wrong customer ID or digits."
- W2-a: Given the chat screen, when "Where is my order?" is sent, then the customer message and the assistant reply both appear in the conversation.
- W2-b: Given a request is in flight, when the user looks at the page, then Send is disabled and "typing…" is visible; both disappear when the reply arrives.
- W3-a: Given an answer that used help search, when the reply is shown, then its sources appear under that answer, for example "From: Refund policy › How refunds are paid".
- W3-b: Given a reply with no sources, when it is shown, then no empty source area is displayed.
- W4-a: Given a handover created ticket `T-0001` with status `open`, when the reply arrives, then the chat shows the number and status and the 24-hour reply promise.
- W5-a: Given tickets exist for the logged-in customer, when "My tickets" is opened, then each ticket's number, status, summary and staff reply are shown; internal notes and other customers' tickets never appear.
- W6-a: Given a logged-in customer, when "Talk to a person" is pressed, then the chat sends a handover message, the API creates a ticket with reason `asked_for_human` and the number appears in the conversation.
- W7-a: Given messages in chat `chat-1`, when "New chat" is pressed, then a new chat ID is used and the conversation is empty.
- W7-b: Given a logged-in session, when "Log out" is pressed, then the token is discarded, `/api/logout` was called and the login screen returns; reusing the old token fails.
- W8-a: Given all files under the web folder, when they are searched for keys, then no `AIza`, Gemini key or Qdrant key appears and every request URL points at our backend.
- W8-b: Given a 375-pixel-wide viewport, when the chat is opened, then login, message box, Send, sources and tickets are readable without horizontal scrolling.

## 5. Edge cases

- An empty message: Send does nothing and no request is made.
- Login while locked after five wrong tries: the page shows the 429 message and does not retry in a loop.
- 429 from the 20-message limit: the page shows the polite message and re-enables Send.
- A tool error becomes an apology with a ticket offer; the page shows that reply normally.
- A reply creates no ticket: the ticket area stays hidden.
- A ticket is created on the server but the reply arrives late: the page still shows the number and status from the response.
- The browser is refreshed: the in-memory token is gone, so the login screen returns.
- Two customers use the same browser tab in turn: logout must clear the old session before the next login.

## 6. Not included

- A staff web page — a bonus after Features 4 to 8.
- Streaming replies — a bonus.
- Deploying the backend or page online — a bonus.
- Next.js: this feature extends the existing React/Vite app.
- Real sign-up, passwords or password reset; login is pretend.

## 7. Questions and client answers

| Question | Client's answer |
|---|---|
| The brief says plain HTML/JS or Next.js. Can we keep React? | The agreed decision is to move the existing React/Vite app from `frontend/` to `web/` and serve its built output from FastAPI. This keeps the work already done and satisfies the named `web/` folder; recorded as a deviation from the listed choices. |
| How does the browser call the backend? | Through same-origin paths such as `/api/chat`, proxied by Vite in development. No key is needed in the browser and CORS is not involved for same-origin requests. |
| Where is the session token kept? | In page state only, sent in the `Authorization: Bearer` header; logout clears it. It is never written to storage or logged. |
| What does "Talk to a person" send? | A normal chat message that the API's handover detector recognises as `asked_for_human`. |
| Why `specs/phase2-07-web-chat/`? | Same `phase2-` convention as earlier features. |

## 8. Change log

- v1 (2026-12-22): first version, checked against `CLIENT-BRIEF-PHASE-2.md` W1–W8 and `TECH-REQUIREMENTS-PHASE-2.md` §2 and §3. Decisions recorded: move React/Vite to `web/`, same-origin Vite proxy to the backend, in-memory token only.
