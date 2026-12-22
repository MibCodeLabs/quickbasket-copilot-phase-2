"""Compare vector-only and hybrid E1 scores and append the result to results_phase2.md."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from qdrant_client import QdrantClient

from copilot.config import get_embeddings
from copilot.knowledge import DEFAULT_COLLECTION, HelpSearch, build_index
from copilot.logs import log_event
from evals.run_phase2 import EVAL_LOG, RESULTS_PATH, _load_jsonl, _setting, run_e1

MIN_SCORE = float(_setting("MIN_SCORE", "0.68"))
WEIGHT = float(_setting("HYBRID_KEYWORD_WEIGHT", "0.25"))
ROOT = Path(__file__).resolve().parents[1]


class _PacedSearch:
    """Throttle real embedding queries to stay inside the free-tier quota."""

    def __init__(self, search: HelpSearch) -> None:
        self.search_engine = search

    def search(self, query: str) -> dict[str, Any]:
        """Pause briefly, then run the underlying search."""
        time.sleep(0.8)
        return self.search_engine.search(query)


def main() -> None:
    """Run E1 twice on the same index and record the comparison."""
    cases = _load_jsonl("help_cases.jsonl")
    embeddings = get_embeddings()
    client = QdrantClient(":memory:")
    built = build_index(client, embeddings, collection=DEFAULT_COLLECTION, folder=str(ROOT / "data" / "help"))

    vector = _PacedSearch(
        HelpSearch(
            client, embeddings, collection=DEFAULT_COLLECTION, min_score=MIN_SCORE, keyword_weight=0.0
        )
    )
    hybrid = _PacedSearch(
        HelpSearch(
            client, embeddings, collection=DEFAULT_COLLECTION, min_score=MIN_SCORE, keyword_weight=WEIGHT
        )
    )
    vector_result = run_e1(cases, vector)
    hybrid_result = run_e1(cases, hybrid)

    lines = [
        "",
        "## Bonus: hybrid search E1 comparison (2026-12-22)",
        "",
        f"- Vector-only E1: **{vector_result['score']}/{vector_result['total']}**",
        f"- Hybrid E1 (keyword weight {WEIGHT}, cutoff {MIN_SCORE}): **{hybrid_result['score']}/{hybrid_result['total']}**",
        f"- Difference: **{hybrid_result['score'] - vector_result['score']:+d}**",
        f"- Index: {built['pages']} pages, {built['chunks']} chunks",
        "",
        "| ID | Question | Vector hit | Hybrid hit |",
        "|---|---|---|---|",
    ]
    for v_row, h_row in zip(vector_result["rows"], hybrid_result["rows"]):
        lines.append(
            f"| {v_row['id']} | {v_row['question']} | "
            f"{'yes' if v_row['hit'] else 'no'} | {'yes' if h_row['hit'] else 'no'} |"
        )
    lines.append("")
    with RESULTS_PATH.open("a", encoding="utf-8") as handle:
        handle.write("\n".join(lines))

    log_event(
        EVAL_LOG,
        "eval_hybrid_comparison",
        vector_score=vector_result["score"],
        hybrid_score=hybrid_result["score"],
        min_score=MIN_SCORE,
        keyword_weight=WEIGHT,
    )
    print(
        f"Vector {vector_result['score']}/{vector_result['total']}  "
        f"Hybrid {hybrid_result['score']}/{hybrid_result['total']}",
        flush=True,
    )


if __name__ == "__main__":
    main()
