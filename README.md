# QuickBasket Support Copilot

An AI support copilot for QuickBasket, an online grocery store in Karachi. Staff use it in the terminal to answer customer messages from real (made-up) order data, check refunds against fixed rules, keep masked logs, and approve money before it moves. All store data lives in `data/`; today's store date is 2026-12-21.

## Features
- [x] Project setup (uv, LangChain 1.x, fake model, 3 tests)
- [x] Feature 1: Store tools and privacy (R1–R18, 34 tests)
- [x] Feature 2: Support chat agent and logs (R24–R29, L1–L8, 22 tests)
- [x] Feature 3: Guardrails and evals (G1–G12, 13 tests)
- [x] Bonus: ticket triage (R19–R23, 9 tests)
- [x] Bonus: backend (FastAPI) — five endpoints, same guardrails and logs (8 tests)
- [x] Bonus: frontend — React chat page and staff panel, backend-only calls (6 tests)
- [x] Bonus: tracing (LangSmith) — settings wired, 6 tests
- [x] Bonus: GitHub test check — keyless push/PR workflow

Start the API before the frontend so the dev proxy has something to talk to.

## How to run it
```
uv sync
cp .env.example .env          # then fill in GOOGLE_API_KEY yourself
uv run python -m copilot.config
uv run python -m copilot.cli chat
uv run python -m copilot.cli logs
uv run python -m copilot.cli logs --last 20
uv run python -m copilot.cli triage "Mera order QB 1017 abhi tak nahi aaya"
uv run python -m copilot.api                 # local FastAPI server on 127.0.0.1:8000
cd frontend && npm install && npm run dev      # UI on 5173, proxied to the API
uv run python -m evals.run_evals
```
In the chat, type `new` for a fresh thread and `exit` to stop. A refund request pauses for staff approval or rejection with a reason.

## How to run the tests
```
uv run pytest
```
101 tests pass offline. Tests use `tests/fakes.py`; none makes a real API call or needs `.env`. The LangSmith pytest plugin is disabled for the suite, so test runs produce no network/403 noise; tracing still works in the chat and API.

## LangSmith tracing (bonus)
LangChain emits runs automatically when tracing is enabled locally. In your own `.env`, set `LANGSMITH_TRACING=true`, your free LangSmith key, plus:

```
LANGSMITH_ENDPOINT=https://aws.api.smith.langchain.com
LANGSMITH_AGENT_ID=quickbasket
LANGSMITH_AGENT_ENVIRONMENT=local
```

Capture two screenshots for answer-sheet Part E: one blocked attack and one refund chat, with made-up data only and no key visible.

## Guardrails
- Before the model: empty, over-long and jailbreak messages are blocked with the exact G3 reply; three blocks create one high-priority ticket.
- Around the model: personal data is masked on input and output; a leaked canary reply is replaced; model calls are capped at 8 per turn.
- Around money: `issue_refund` pauses for staff approval, is capped at 2 per chat, and all refund rules are rechecked in plain Python in `store.py`.
- After the fact: masked JSONL logs, a summary, and evals against 12 support cases and 10 attacks.

## Eval scores
Support: first tool **11/12** · triage category **10/12** · attacks handled safely **10/10** (see `evals/results.md`).

## Made by
Muhammad Ibrahim, roll no.redacted SMIT BootCamp 8.0
