# Spec: LangSmith tracing (bonus 5)

- Feature: 08 Tracing (Bonus 5)
- Status: Done

> A spec says WHAT and WHY. No code, file names or libraries here.

## 1. Goal
The team wants to see what the copilot did on a real run: which tools it called, what it blocked, and what it replied. LangSmith tracing sends those runs to the team's workspace for online review. Tracing must use the right region, workspace and agent address, keep one chat's runs together, and never send a secret.

## 2. User stories
- As a lead, I want traces in the correct LangSmith workspace and agent environment, so that I can find and review them.
- As a staff member, I want every turn in one chat tagged with its thread ID, so that thread-level filtering works.
- As a user, I want no key or personal data in traces, because traces are stored online.

## 3. Rules
- Tracing uses the two settings already in the settings example plus the organisation's endpoint, agent ID and agent environment. The key stays in the user's local settings file, never in code, tests or Git.
- The endpoint must match the organisation's region. The user supplies the correct URL; the project documents it without guessing another region.
- Traces are addressed to one agent with a stable ID and the `local` environment on a developer machine. Legacy project, session and chain project settings are not combined with that address.
- LangChain/LangGraph tracing is used directly; no second wrapper or exporter is added for the same calls, so runs are not duplicated.
- Every run in a chat carries that chat's thread ID as metadata, including child runs. Stable metadata keys only; no secrets or raw personal data in tags or metadata.
- Short-lived commands flush tracing before exit so the last runs are not lost.
- The user creates a free LangSmith account and keeps the key locally. Only made-up data appears in traces.

## 4. Acceptance criteria
- TR-a: Given the settings example, when it is read, then it lists tracing on/off, the key placeholder, the endpoint, the agent ID and the local environment.
- TR-b: Given no legacy project or session variables in the runtime settings, when tracing starts, then traces go to the addressed agent, not a leftover project.
- TR-c: Given the agent code, when a turn runs, then the LangGraph config carries `thread_id` in metadata as well as the chat config.
- TR-d: Given a chat thread, when its trace is inspected, then child runs also carry the thread ID.
- TR-e: Given the terminal commands, when a chat ends, then tracing is flushed before exit.
- TR-f: Given the source files, when they are searched, then no API key, hard-coded endpoint key or secret appears.
- TR-g: Given the README, when it is read, then it explains how tracing is enabled.

## 5. Edge cases
- A 403 from the ingest endpoint means the region, key or agent address is wrong; fix the settings before claiming tracing works.
- A trace that lands in the wrong workspace is treated as a configuration error, not a code error.
- If the key is absent, tracing stays off and the copilot still works — tracing is bonus behaviour only.
- Exiting the chat immediately after a reply must not drop the last trace.

## 6. Not included
- Creating the LangSmith account and obtaining the key — those belong to the user.
- Evaluators, monitoring dashboards or online evaluation.
- Real customer data, real payments or any provider key in the browser or Git.

## 7. Questions and answers
| Question | Answer and source |
|---|---|
| Which settings identify the destination? | Endpoint, agent ID and agent environment (current LangSmith tracing guidance). |
| Who owns the LangSmith account and key? | The user; assignment Part 8 Bonus 5. |
| Which skill guidance applies? | The old `langsmith-trace` skill is deprecated; `langchain-agent-tracing` in `langchain-ai/langchain-skills` replaces it. |

## 8. Change log
- v1 (2026-12-19): first version, checked against Bonus 5 and the current LangSmith tracing guidance.
- v2 (2026-12-22): removed the screenshot deliverable (TR-h and TR-g's screenshot clause); evidence belongs to the answer sheet, not the repository or CI.
