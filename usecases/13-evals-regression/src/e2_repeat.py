"""E2 - one run cannot prove anything.

Repeat one case five times against v1. The model text varies between runs;
the operation-level assertion does not. This is the noise the loop must beat.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import case_by_id, emit, reset_state, run_case

REPEATS = 5


def main() -> None:
    reset_state()
    case = case_by_id("c1")
    runs = []
    for i in range(REPEATS):
        rec = run_case(case, "v1")
        rec["repeat"] = i + 1
        runs.append(rec)
        print(f"  repeat {i + 1}: text_len={len(rec['model_text'])} committed={rec['committed']}", flush=True)

    texts = [r["model_text"] for r in runs]
    distinct_texts = len(set(texts))
    committed = sorted({r["committed"] for r in runs})
    record = {
        "claim": "Model wording varies between identical runs; the ledger count does not.",
        "case": case["id"],
        "repeats": REPEATS,
        "distinct_model_texts": distinct_texts,
        "committed_values": committed,
        "all_pass": all(r["pass"] for r in runs),
        "runs": runs,
        "kind": "real Bedrock agent calls",
    }
    emit("e2-repeat", record)
    print(f"\ndistinct texts={distinct_texts} committed_values={committed} all_pass={record['all_pass']}")


if __name__ == "__main__":
    main()
