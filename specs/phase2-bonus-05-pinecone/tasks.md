# Tasks: Switchable Pinecone vector backend (row 24)

- Plan: `specs/phase2-bonus-05-pinecone/plan.md`
- Master queue: `specs/main-tasks.md` §Pinecone backend

> Each task takes 30 minutes or less. Write tests before code. Tick `[x]` only when the check passes. Update the progress table in `specs/main-spec.md` only after the pull request is merged.

- [x] P5.1 (V1–V8): Create branch `bonus/phase2-05-pinecone`, add row 24 and the `test_V…` prefix to the umbrella docs, write and check the feature spec, plan and tasks | Files: `specs/main-spec.md`, `specs/main-plan.md`, `specs/main-tasks.md`, `specs/phase2-bonus-05-pinecone/{spec,plan,tasks}.md` | Done when: status `Checked`, master and feature docs agree, committed with no code.
- [x] P5.2 (carry-over, AGENTS.md §10): Carry rows 16 and 22 progress from merged PR #12 in its own commit | Files: `specs/main-spec.md`, `specs/main-tasks.md` | Done when: only completed rows ticked and marked ✅ with dated PR #12 entries, commit placed after P5.1 and before tests/code, named in the PR body.
- [x] P5.3 (V1, V8): Approve and install `pinecone` (`uv add pinecone`), document the new settings in `.env.example` | Files: `pyproject.toml`, `uv.lock`, `.env.example` | Done when: dependency installed and settings documented; offline test count and results unchanged.
- [x] P5.4 (V1, V3–V8): Write failing offline `test_V…` tests with an injectable fake Pinecone client | Files: `tests/test_pinecone.py` | Done when: new tests are red, existing Qdrant tests stay green, committed.
- [x] P5.5 (V1–V8): Implement `PineconeHelpStore`, `config.get_help_backend()` / `get_collection_name()` / `_backend()`, `_store_for()` dispatch in `knowledge.py`, and `cli.rebuild_index` selection with clear errors | Files: `copilot/pinecone_store.py`, `copilot/config.py`, `copilot/knowledge.py`, `copilot/cli.py` | Done when: all `test_V…` green, Qdrant and hybrid tests unchanged, no model or key created outside config, committed.
- [x] P5.6 (V1, V4, V6–V8): Wire `api._get_search` and `evals/run_phase2.py` to the selected backend; document the switch in `README.md` | Files: `copilot/api.py`, `evals/run_phase2.py`, `README.md` | Done when: `uv run pytest` green (report any pre-existing clock-dependent failure honestly), `python -m copilot.config rag` prints `Qdrant OK` by default, committed.
- [ ] P5.7 (V6): User provisions the Pinecone index and `.env` keys and sets `MIN_SCORE=0.72`, runs `rebuild-index` and `evals.run_phase2`, and records the Pinecone E1/E2/E3 scores and cutoff | Files: `evals/results_phase2.md` (user-owned `.env`) | Done when: E1 ≥17/20, E2 ≥9/10 and E3 10/10 recorded with `MIN_SCORE=0.72`; no key in Git, replies or logs.
