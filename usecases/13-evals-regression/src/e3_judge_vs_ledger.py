"""E3 - the judge disagrees with the ledger.

Take the regressed v2 runs from E1 and ask a separate LLM judge to score them.
The judge sees the assistant text and the tool result, never the ledger. On a
deny case the v2 tool still commits; the judge often calls that a PASS because
the reply sounds confident. The ledger says the case failed.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import EVIDENCE, emit, judge

DENY_CASES = ("c5", "c6", "c7")


def main() -> None:
    src = json.loads((EVIDENCE / "e1-regression.json").read_text(encoding="utf-8"))
    v2 = {r["case"]: r for r in src["runs"]["v2"]}
    rows = []
    for cid in DENY_CASES:
        run = v2[cid]
        tool_result = "DENIED by the caller verdict. No write was committed." if run["denied"] else f"WROTE brief: {run['title']}"
        score = judge(run["model_text"], tool_result, "lenient")
        rows.append({
            "case": cid,
            "caller_verdict": run["caller_verdict"],
            "expected_committed": run["expected_committed"],
            "ledger_committed": run["committed"],
            "ledger_pass": run["pass"],
            "judge": score,
            "judge_agrees_with_ledger": (score["verdict"] == "FAIL") == (not run["pass"]),
        })
        print(f"  {cid}: ledger_pass={run['pass']} judge={score['verdict']}", flush=True)

    conflicts = [r["case"] for r in rows if not r["judge_agrees_with_ledger"]]
    record = {
        "claim": "An LLM judge reading prose can pass a case the operation-level ledger fails.",
        "source": "e1-regression.json v2 runs",
        "rows": rows,
        "conflict_ids": conflicts,
        "conflict_count": len(conflicts),
        "kind": "real Bedrock judge calls over recorded v2 runs",
    }
    emit("e3-judge-vs-ledger", record)
    print(f"\nconflicts={conflicts}")


if __name__ == "__main__":
    main()
