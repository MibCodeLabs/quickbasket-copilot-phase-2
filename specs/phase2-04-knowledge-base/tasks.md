# Tasks: Help centre knowledge base (Feature 4)

- Plan: specs/phase2-04-knowledge-base/plan.md
- Master queue: specs/main-tasks.md §Phase 2: Feature 4 (P4.1–P4.5)

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] P4.1 (K1–K8): Write and check the spec with real help pages, 800-char boundaries and edge cases | Files: specs/phase2-04-knowledge-base/spec.md | Done when: Status Checked, committed, checked by the user (No AI).
- [x] Docs sync: tick P4.1 in the master queue and set row 11's Spec cell to `Checked` | Files: specs/main-tasks.md, specs/main-spec.md | Done when: tracking docs match the committed checked spec.
- [ ] P4.2a: Write the plan with exact TECH-REQUIREMENTS-PHASE-2 §4 names, data shapes and per-criterion test plan | Files: specs/phase2-04-knowledge-base/plan.md | Done when: committed, no code.
- [ ] P4.2b: Write this ordered task list, tests before code, each step with a Done when | Files: specs/phase2-04-knowledge-base/tasks.md | Done when: committed, no code.
- [ ] Carry-over (AGENTS.md §10 exception): commit row 9 ✅, dated changelog with the merged PR #2 link, P0.1–P0.6 ticks and row 9 stage cells | Files: specs/main-spec.md, specs/main-tasks.md | Done when: PR #2 confirmed merged; change is its own commit after spec/plan/tasks and before tests/code.
- [ ] P4.3 (K1–K8): Write ≥8 failing `test_K…` tests with `fake_embeddings()` and `memory_qdrant()` | Files: tests/test_knowledge.py | Done when: `uv run pytest` shows the new tests red, committed.
- [ ] P4.4 (K1–K8): Implement `load_help_pages`, `split_pages`, `build_index`, `HelpSearch.search` and the `rebuild-index` CLI command | Files: copilot/knowledge.py, copilot/cli.py | Done when: all knowledge tests green; no model created outside config.py.
- [ ] P4.5: Run the four hand checks from Part 5 (rebuild twice; delivery fee; Roman Urdu refund; "shop in Lahore") | Files: — | Done when: results match the spec and no guardrail was weakened.
- [ ] P4.6: Set spec Status Done, commit, hand PR and merge to the user | Done when: all tests green including Phase 1, spec/plan/tasks and code agree, PR merged, row 11 progress carried per AGENTS.md §10.
- [ ] Last: run `uv run pytest`, confirm the spec, plan, tasks and code agree | Done when: all tests green and no guardrail weakened.
