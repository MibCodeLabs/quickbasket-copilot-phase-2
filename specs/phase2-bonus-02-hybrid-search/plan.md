# Plan: Hybrid search (row 19)

- Spec: specs/phase2-bonus-02-hybrid-search/spec.md
- Master queue: specs/main-tasks.md §Phase 2 bonuses (B2)

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach

Keep `HelpSearch.search` as the single public entry point with its existing shape and cutoff. Do the hybrid work inside `HelpSearch._search_chunks`: fetch more Qdrant candidates, score keyword overlap in plain Python, combine with the vector score and return the best three. Existing tests that monkeypatch `_search_chunks` therefore keep their exact vector-only behaviour. Add an E1 comparison script that records vector-only and hybrid scores in `evals/results_phase2.md`.

## 2. Files

| File | New or changed | What it does |
|---|---|---|
| `copilot/knowledge.py` | Changed | `_keyword_score`, `_tokenize`, `_combine_scores`, `HelpSearch.__init__` keyword weight, hybrid ranking in `_search_chunks`. |
| `evals/compare_hybrid.py` | New | Runs E1 for vector-only (`keyword_weight=0.0`) and hybrid (`HYBRID_KEYWORD_WEIGHT`), appends the comparison to `evals/results_phase2.md`. |
| `tests/test_hybrid_search.py` | New | Offline tests named `test_H…`. |
| `specs/phase2-bonus-02-hybrid-search/{spec,plan,tasks}.md` | New | WHAT, HOW, ordered steps. |
| `specs/main-spec.md`, `specs/main-tasks.md` | Changed | Row 19 stage cells and ticks; row 18 carry-over in its own commit. |

## 3. Data

```text
keyword_weight = float(HYBRID_KEYWORD_WEIGHT or "0.25"), clamped to [0.0, 1.0]
tokenize(text) -> set[str]   # lowercase alphanumeric/Unicode words, stopwords removed
_keyword_score(query, text)  # |query tokens ∩ text tokens| / max(1, |query tokens|)
combined = vector_score + weight * keyword_score * (1 - vector_score)
```

Candidate pool: `_CANDIDATES = 10` Qdrant results, reranked to the top `_TOP_K = 3`. Each returned dict still has `text`, `source`, `file` and `score` (the combined score). Ties keep Qdrant's original order.

## 4. Functions

| Function | Input | Output | Rules |
|---|---|---|---|
| `_tokenize(text)` | text | set of lowercase content tokens | H1 |
| `_keyword_score(query, text)` | query, chunk text | float in 0..1 | H1 |
| `_combine_scores(vector_score, keyword_score, weight)` | two scores, weight | float | H1 |
| `HelpSearch(client, embeddings, collection, min_score, keyword_weight=None)` | dependencies | same object; weight from settings when omitted | H1–H4 |
| `HelpSearch._search_chunks(query)` | question | top 3 hybrid-scored result dicts | H1, H2 |
| `HelpSearch.search(query)` | question | `{"found", "results", "error"}` with cutoff on combined score | H3, H4 |
| `evals/compare_hybrid.py` | real keys | E1 vector-only vs hybrid comparison in `evals/results_phase2.md` | H5 |

`search()` is unchanged apart from the score source, so the K7 cutoff and K8 error behaviour hold. No model is created here; embeddings and client are passed in.

## 5. Screens

No screen in this bonus. Proof is the offline test suite plus the recorded E1 comparison.

## 6. Test plan

| Test name | Checks criterion | Test file |
|---|---|---|
| `test_H1_a_tokenize_ignores_stopwords` | H1-a | `tests/test_hybrid_search.py` |
| `test_H1_b_keyword_score_and_combined_score` | H1-b | `tests/test_hybrid_search.py` |
| `test_H2_a_hybrid_reranks_top_three` | H2-a | `tests/test_hybrid_search.py` |
| `test_H3_a_cutoff_applies_to_combined_score` | H3-a | `tests/test_hybrid_search.py` |
| `test_H4_a_qdrant_failure_is_clear` | H4-a | `tests/test_hybrid_search.py` |
| `test_H2_b_existing_knowledge_contract_unchanged` | H2, K6/K7/K8 | `tests/test_hybrid_search.py` |

All tests use `fake_embeddings()`, `memory_qdrant()` and canned candidate lists; no Gemini, Qdrant Cloud or `.env`.

## 7. Risks

- Changing score meaning can break the 0.68 cutoff chosen in Feature 8 — the E1 comparison and E2 spot-check must confirm the cutoff still works, or the weight must be lowered.
- Modifying `_search_chunks` signature would break existing K6/K7/K8 monkeypatches; keep it `_search_chunks(query)`.
- Stopwords must not remove meaningful words such as "not", "no" or product names.
- Qdrant `similarity_search_with_score` with `k=10` when the collection has fewer than 10 chunks returns fewer; handle any count gracefully.
- Keep `langchain-community` out; implement keyword scoring in plain Python.
