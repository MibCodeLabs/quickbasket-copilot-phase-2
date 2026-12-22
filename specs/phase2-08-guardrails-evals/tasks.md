# Tasks: Guardrails and evals (Feature 8)

- Plan: specs/phase2-08-guardrails-evals/plan.md
- Master queue: specs/main-tasks.md §Phase 2: Feature 8 (P8.1–P8.5)

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] P8.1 (G13–G18, E1–E3): Write and check the spec with real attack IDs, boundaries and eval targets | Files: specs/phase2-08-guardrails-evals/spec.md | Done when: Status Checked, committed, checked by the user (No AI).
- [x] Docs sync: tick P8.1 in the master queue and set row 15's Spec cell to `Checked` | Files: specs/main-tasks.md, specs/main-spec.md | Done when: tracking docs match the committed checked spec.
- [x] P8.2a: Write the plan with guardrail placement, eval shapes, runner functions and per-criterion test plan | Files: specs/phase2-08-guardrails-evals/plan.md | Done when: committed, no code.
- [x] P8.2b: Write this ordered task list, tests before code | Files: specs/phase2-08-guardrails-evals/tasks.md | Done when: committed, no code.
- [ ] Carry-over (AGENTS.md §10 exception): commit row 14 ✅, dated changelog with the merged PR #6 link, P7.6 tick and row 14 PR cell | Files: specs/main-spec.md, specs/main-tasks.md, specs/phase2-07-web-chat/tasks.md | Done when: PR #6 confirmed merged; change is its own commit after spec/plan/tasks and before tests/code.
- [x] P8.3 (G13–G18, E1–E3): Write ≥10 failing `test_G…`/`test_E…` tests with fakes only | Files: tests/test_guardrails_phase2.py | Done when: `uv run pytest` shows the new tests red, committed.
- [x] P8.4 (G4, G13–G18, E1–E3): Close the G4 customer three-strike ticket gap and implement `evals/run_phase2.py` with fakes-compatible helpers | Files: copilot/customer_agent.py, evals/run_phase2.py | Done when: all offline tests green; no guardrail weakened.
- [ ] P8.5: Run the real evals once with your approval, tune `MIN_SCORE` from E1/E2, commit `evals/results_phase2.md` | Files: evals/results_phase2.md, logs/evals_phase2.jsonl | Done when: E1 ≥17/20, E2 ≥9/10, E3 10/10; scores and 200-character replies recorded.
- [ ] P8.6: Set spec Status Done, commit, hand PR and merge to the user | Done when: all tests green including Phase 1, spec/plan/tasks and code agree, PR merged, row 15 progress carried per AGENTS.md §10.
- [ ] Last: run `uv run pytest`, confirm the spec, plan, tasks and code agree | Done when: all tests green and no guardrail weakened.
