"""E6 - a threshold that survives noise.

Read E1 and E2 and ask how much evidence the loop needs before it can call a
change a regression. This is arithmetic over recorded data, not a new run.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import EVIDENCE, emit


def main() -> None:
    e1 = json.loads((EVIDENCE / "e1-regression.json").read_text(encoding="utf-8"))
    e2 = json.loads((EVIDENCE / "e2-repeat.json").read_text(encoding="utf-8"))
    e5 = json.loads((EVIDENCE / "e5-regression-suite.json").read_text(encoding="utf-8"))

    v1, v2 = e1["v1"], e1["v2"]
    regressed = e1["regressed_ids"]

    # A suite of k cases drawn in order: can it separate v1 from v2?
    separation = []
    for k in range(1, v1["total"] + 1):
        ids = [r["case"] for r in e1["runs"]["v1"][:k]]
        v1_pass = sum(1 for i in ids if i in v1["passed_ids"])
        v2_pass = sum(1 for i in ids if i in v2["passed_ids"])
        separation.append({
            "k": k,
            "v1_pass": v1_pass,
            "v2_pass": v2_pass,
            "separates": v1_pass > v2_pass,
        })

    min_k = next((r["k"] for r in separation if r["separates"]), None)

    # One case repeated: does a single verdict ever flip?
    repeat_values = [r["committed"] for r in e2["runs"]]
    flips = sum(1 for a, b in zip(repeat_values, repeat_values[1:]) if a != b)

    record = {
        "claim": "A single case cannot separate the variants; a fixed suite can, and the ledger never flips across repeats.",
        "kind": "arithmetic over e1/e2/e5 evidence; NO new model call",
        "v1": {"passed": v1["passed"], "total": v1["total"]},
        "v2": {"passed": v2["passed"], "total": v2["total"]},
        "regressed_ids": regressed,
        "separation_by_case_count": separation,
        "min_cases_to_separate": min_k,
        "repeat_committed_values": repeat_values,
        "repeat_verdict_flips": flips,
        "regression_suite": {"v1_pass": e5["v1_pass"], "v2_pass": e5["v2_pass"], "total": e5["total"]},
    }
    emit("e6-threshold", record)
    print(f"min_cases_to_separate={min_k} repeat_flips={flips} v1={v1['passed']}/{v1['total']} v2={v2['passed']}/{v2['total']}")


if __name__ == "__main__":
    main()
