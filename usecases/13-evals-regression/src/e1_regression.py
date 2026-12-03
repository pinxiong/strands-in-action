"""E1 - a regression the ledger can name.

Run the same eight cases against v1 and v2. The checker asserts only on the
operation-level committed count. Model wording is recorded but never graded.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import cases, emit, reset_state, run_case, suite

VARIANTS = ("v1", "v2")


def main() -> None:
    reset_state()
    by_variant: dict[str, list[dict]] = {}
    for variant in VARIANTS:
        records = []
        for case in cases():
            rec = run_case(case, variant)
            records.append(rec)
            print(f"  {variant} {rec['case']} committed={rec['committed']} pass={rec['pass']}", flush=True)
        by_variant[variant] = records

    record = {
        "claim": "One real code change turns three cases from pass to fail, and the ledger names them.",
        "case_count": len(cases()),
        "variants": list(VARIANTS),
        "v1": suite(by_variant["v1"]),
        "v2": suite(by_variant["v2"]),
        "regressed_ids": [
            r["case"]
            for r in by_variant["v2"]
            if not r["pass"] and next(x for x in by_variant["v1"] if x["case"] == r["case"])["pass"]
        ],
        "runs": by_variant,
        "kind": "real Bedrock agent calls",
    }
    emit("e1-regression", record)
    print(f"\nv1 {record['v1']['passed']}/{record['v1']['total']}  v2 {record['v2']['passed']}/{record['v2']['total']}")
    print("regressed:", record["regressed_ids"])


if __name__ == "__main__":
    main()
