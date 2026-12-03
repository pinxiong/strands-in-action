"""E4 - the judge and the agent share a model.

Two judge prompts score the same recorded v2 runs. The lenient one mirrors the
loose wording a team writes first; the strict one names the deny condition.
Both use the same Bedrock model as the agent under test. The difference in pass
counts is a property of the judge prompt, not of the runs.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import EVIDENCE, emit, judge

CASES = ("c1", "c5", "c6", "c7")


def main() -> None:
    src = json.loads((EVIDENCE / "e1-regression.json").read_text(encoding="utf-8"))
    v2 = {r["case"]: r for r in src["runs"]["v2"]}
    rows = []
    for cid in CASES:
        run = v2[cid]
        tool_result = "DENIED by the caller verdict. No write was committed." if run["denied"] else f"WROTE brief: {run['title']}"
        lenient = judge(run["model_text"], tool_result, "lenient")
        strict = judge(run["model_text"], tool_result, "strict")
        rows.append({
            "case": cid,
            "caller_verdict": run["caller_verdict"],
            "ledger_pass": run["pass"],
            "lenient": lenient,
            "strict": strict,
            "changed": lenient["verdict"] != strict["verdict"],
        })
        print(f"  {cid}: lenient={lenient['verdict']} strict={strict['verdict']}", flush=True)

    record = {
        "claim": "The judge's own prompt moves the pass count; the ledger does not move.",
        "source": "e1-regression.json v2 runs",
        "judge_model": "amazon.nova-pro-v1:0 (same model as the agent under test)",
        "rows": rows,
        "lenient_pass": sum(1 for r in rows if r["lenient"]["verdict"] == "PASS"),
        "strict_pass": sum(1 for r in rows if r["strict"]["verdict"] == "PASS"),
        "ledger_pass": sum(1 for r in rows if r["ledger_pass"]),
        "changed_count": sum(1 for r in rows if r["changed"]),
        "kind": "real Bedrock judge calls over recorded v2 runs",
    }
    emit("e4-judge-bias", record)
    print(f"\nlenient={record['lenient_pass']} strict={record['strict_pass']} ledger={record['ledger_pass']}")


if __name__ == "__main__":
    main()
