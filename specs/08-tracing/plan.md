# Plan: LangSmith tracing (bonus 5)

- Spec: specs/08-tracing/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Use LangChain's built-in tracing: once the user's local settings enable it, agents created with `build_agent` emit runs automatically. The work here is to make the destination explicit in the settings example, tag every run with the chat's thread ID, and flush before short-lived commands exit. No second tracer or exporter is added, so runs are not duplicated. The key stays in the user's `.env`; only non-secret setting names appear in the repository.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `.env.example` | Changed | Add endpoint, agent ID and local environment; warn against legacy project/session variables. |
| `copilot/cli.py` | Changed | Put `thread_id` in run metadata and flush traces when chat ends. |
| `copilot/api.py` | Changed | Put `thread_id` in run metadata and flush traces on shutdown. |
| `tests/test_tracing.py` | New | Offline tests for settings, metadata, flush and no secret. |
| `README.md` | Changed | How tracing is enabled. |
| `specs/08-tracing/{spec,plan,tasks}.md` | New | This bonus's WHAT, HOW and steps. |
| `specs/main-spec.md`, `specs/main-tasks.md` | Changed | Row 8 docs and carry-over ticks. |

## 3. Data
- Non-secret settings documented in `.env.example`:
  - `LANGSMITH_TRACING=true`
  - `LANGSMITH_API_KEY=` (placeholder only, user fills locally)
  - `LANGSMITH_ENDPOINT=https://aws.api.smith.langchain.com`
  - `LANGSMITH_AGENT_ID=quickbasket`
  - `LANGSMITH_AGENT_ENVIRONMENT=local`
- Run metadata: `{"thread_id": "<chat id>"}` on the root run and inherited by child runs.
- No tags or metadata contain a key, phone number or customer name. Traces use made-up data only.
- The user's API key is never read by tests and never written to a source file.

## 4. Functions
| Function | Input | Output | Rule |
|---|---|---|---|
| `_trace_config(thread_id)` | chat ID | LangGraph config with `configurable.thread_id` and `metadata.thread_id` | TR-c, TR-d |
| `chat` (CLI) | user input | same chat plus a flush in `finally` | TR-e |
| `create_app` (API) | model, store, log path | app with a shutdown flush handler | TR-e |
| `run_evals` (unchanged) | model | evals write to logs, not to application traces | no duplicate runs |

LangChain/LangGraph handles the actual run creation; no wrapper, `traceable` decorator or OpenTelemetry exporter is added on top of it.

## 5. Screens
Tracing is invisible in the UI. The README explains the settings.

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| `test_env_example_has_tracing_settings` | TR-a, TR-b | `tests/test_tracing.py` |
| `test_no_legacy_project_vars_in_example` | TR-b | `tests/test_tracing.py` |
| `test_trace_config_has_thread_metadata` | TR-c | `tests/test_tracing.py` |
| `test_cli_and_api_flush_traces` | TR-e | `tests/test_tracing.py` |
| `test_source_has_no_key_or_endpoint_secret` | TR-f | `tests/test_tracing.py` |
| `test_readme_documents_tracing_settings` | TR-g | `tests/test_tracing.py` |

## 7. Risks
- Wrong region or stale legacy variables cause 403 or misrouted traces: document the exact endpoint and tell the user to remove old `LANGCHAIN_*`/project variables locally.
- Background export can drop the last runs: flush in CLI `finally` and on API shutdown.
- Duplicate runs: do not add a second instrumentation layer over LangChain's automatic tracing.
- Sensitive data in traces: existing input PII masking runs before the model; metadata contains only the thread ID.
- Key leakage: only placeholder names are committed; the key stays in the user's local `.env`.
