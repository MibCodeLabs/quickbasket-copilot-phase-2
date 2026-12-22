# Tasks: Hybrid search (row 19)

- Plan: specs/phase2-bonus-02-hybrid-search/plan.md
- Master queue: specs/main-tasks.md §Phase 2 bonuses (B2)

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] B2.1 (H1–H5): Write and check the spec with the keyword-weight formula and E1 comparison rule | Files: specs/phase2-bonus-02-hybrid-search/spec.md | Done when: Status Checked, committed, checked by the user (No AI).
- [x] B2.2a: Write the plan with exact helper names, score shapes and per-criterion test plan | Files: specs/phase2-bonus-02-hybrid-search/plan.md | Done when: committed, no code.
- [x] B2.2b: Write this ordered task list, tests before code | Files: specs/phase2-bonus-02-hybrid-search/tasks.md | Done when: committed, no code.
- [ ] Carry-over (AGENTS.md §10 exception): commit row 18 ✅, dated changelog with the merged PR #8 link and B1.6 tick | Files: specs/main-spec.md, specs/phase2-bonus-01-reply-time-targets/tasks.md | Done when: PR #8 confirmed merged; change is its own commit after spec/plan/tasks and before tests/code.
- [x] B2.3 (H1–H5): Write ≥6 failing `test_H…` tests with fakes only | Files: tests/test_hybrid_search.py | Done when: `uv run pytest` shows the new tests red, committed.
- [x] B2.4 (H1–H4): Implement keyword scoring and hybrid ranking inside `HelpSearch._search_chunks` | Files: copilot/knowledge.py | Done when: all tests green; Phase 2 contract and 0.68 cutoff behaviour preserved.
- [x] B2.5 (H5): Run the real E1 comparison (vector-only vs hybrid) and append results to `evals/results_phase2.md` | Files: evals/compare_hybrid.py, evals/results_phase2.md | Done when: both E1 scores and the difference are recorded.
- [x] B2.6: Set spec Status Done, commit, hand PR and merge to the user | Done when: all tests green, PR merged, row 19 progress carried per AGENTS.md §10.
- [x] Last: run `uv run pytest`, confirm the spec, plan, tasks and code agree | Done when: all tests green and no guardrail weakened.

## E1 comparison record (2026-12-22)

Real Gemini embeddings, 20 pages / 53 chunks, cutoff 0.68, keyword weight 0.25:

- Vector-only E1: 18/20; hybrid E1: **19/20** (+1, H17 "How do I log in to the chat?").
- A first linear-blend formula diluted cosine scores and dropped E1 to 3/20; replaced with an additive keyword boost `vector + weight * keyword * (1 - vector)` so a keyword miss never lowers a good vector match.
- Repeated live embedding calls also hit the free-tier 100 req/min quota; `evals/compare_hybrid.py` now paces queries at 0.8 s and the final comparison ran cleanly with `LANGSMITH_TRACING=false`.
