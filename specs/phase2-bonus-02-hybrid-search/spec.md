# Spec: Hybrid search (keyword + vector)

- Feature: Phase 2 bonus 4 (row 19)
- Status: Done
- Spec folder: `specs/phase2-bonus-02-hybrid-search/`

> A spec says WHAT and WHY. No new library is added; never use `langchain-community`.

## 1. Goal

Vector search finds similar meanings but can miss questions containing an exact product name, code or phrase. Adding keyword overlap alongside the Qdrant score should improve the top-3 help results while keeping the `HelpSearch.search` contract, the "not found" cutoff and E1 measurable.

## 2. User stories

- As a customer, I want exact words in my question to help find the right help page, so that answers with specific terms are found.
- As a maintainer, I want E1 to show whether hybrid search actually helps, so that it is kept only if it improves or preserves the measured score.

## 3. Rules

- H1: Search combines the Qdrant vector score with a plain-Python keyword overlap score, producing one final score per chunk.
- H2: At most three results are returned, best first, each with `text`, `source`, `file` and `score`, exactly as in K6.
- H3: The `MIN_SCORE` cutoff still applies to the final score; below it, `found` is false and `results` is empty (K7).
- H4: A Qdrant failure still returns a clear `error` with `found` false and no exception (K8).
- H5: E1 is measured for vector-only and hybrid ranking on the 20 given help cases, and the comparison is recorded.

## 4. Acceptance criteria

- H1-a: Given a question with a distinctive keyword such as "JazzCash", when keyword scoring runs, then stopwords are ignored and the token `jazzcash` is matched case-insensitively against chunk text.
- H1-b: Given vector score 0.80 with no keyword overlap and vector score 0.70 with full keyword overlap, when boosted with keyword weight 0.25, then the scores are 0.80 and 0.775; with a keyword-matching chunk at vector 0.78, its boosted 0.835 ranks first. A keyword miss never lowers a vector score.
- H2-a: Given ten Qdrant candidates, when search finishes, then at most three results are returned, ordered by final score descending, each with `text`, `source`, `file` and `score`.
- H3-a: Given a final best score below `MIN_SCORE`, when search runs, then `found` is false and `results` is empty; at or above the cutoff, `found` is true.
- H4-a: Given Qdrant raises a connection error, when search runs, then `found` is false, `results` is empty and `error` clearly says the help centre could not be reached.
- H5-a: Given the 20 `help_cases.jsonl` questions, when E1 runs for vector-only and hybrid, then both scores and their difference are recorded in `evals/results_phase2.md`.

## 5. Edge cases

- An empty or stopword-only query contributes zero keyword score and does not distort vector ranking.
- Roman Urdu and Unicode tokens are lowercased and matched as alphanumeric words.
- A tie in final score is ordered by the original vector order (best vector first).
- Keyword weight is read from `HYBRID_KEYWORD_WEIGHT` (default 0.25), bounded to 0..1; weight 0 reproduces vector-only ranking.
- Existing offline tests that monkeypatch `_search_chunks` keep their exact vector scores and cutoff behaviour.

## 6. Not included

- External search libraries or `langchain-community`.
- Changing the Qdrant collection schema or reindexing help pages.
- Changing the customer instructions (A5), the ticket rules or Phase 1 guardrails.

## 7. Questions and client answers

| Question | Client's answer |
|---|---|
| Does this replace vector search? | No — keyword overlap is added to the vector score, keeping Qdrant as the retrieval store (Assignment Part 6: "Keyword search added to the vector search (hybrid search)"). |
| How is improvement shown? | E1 is run for vector-only and hybrid on the 20 help cases and both scores are recorded. |
| Why no external BM25 library? | Keeps dependencies small and avoids `langchain-community`. |

## 8. Change log

- v1 (2026-12-22): first version, checked against Assignment Part 6 (hybrid search) and `CLIENT-BRIEF-PHASE-2.md` K6–K8.
