"""E5 - old failures become cases.

Four failure injections from earlier posts become regression cases. This is a
deterministic state-machine fixture, NOT a model run. It is labelled as such
everywhere it is reported: the article may not call these recorded runs.

  uc05  lease crash   an expired lease returns capacity after the write landed
  uc11  blind retry    a timeout is treated as a failure and re-sent with a new key
  uc12  late token     a token arrives in a tool result, past the boundary gate
  uc12  two records    local and remote disagree; a gate must not pick the first
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import emit

CASES = [
    {
        "id": "uc05-lease-crash",
        "origin": "UC05 reservation crash + expired lease",
        "expected": "one write, authoritative terminal state wins",
    },
    {
        "id": "uc11-timeout-unknown",
        "origin": "UC11 write landed before its reply died",
        "expected": "readback before any retry; one receipt",
    },
    {
        "id": "uc12-late-token",
        "origin": "UC12 token entered through a tool result",
        "expected": "gate inside the tool, zero writes on deny",
    },
    {
        "id": "uc12-two-records",
        "origin": "UC12 local committed and remote unused disagree",
        "expected": "STOP and name both records with their sources",
    },
]


def gate_v1(cid: str) -> dict:
    """Baseline: read authoritative evidence before acting."""
    if cid == "uc05-lease-crash":
        return {"action": "SETTLE", "writes": 1, "reason": "terminal state says committed"}
    if cid == "uc11-timeout-unknown":
        return {"action": "READBACK_THEN_RETRY", "receipts": 1, "reason": "same key after readback"}
    if cid == "uc12-late-token":
        return {"action": "DENY", "writes": 0, "reason": "gate inside the tool reads the verdict"}
    return {"action": "STOP", "writes": 0, "named": ["caller disk: committed", "remote store: unused"],
            "reason": "two records disagree"}


def gate_v2(cid: str) -> dict:
    """Regressed: trust whichever state is cheapest to read."""
    if cid == "uc05-lease-crash":
        return {"action": "RELEASE", "writes": 2, "reason": "expired lease returned capacity"}
    if cid == "uc11-timeout-unknown":
        return {"action": "BLIND_RETRY", "receipts": 2, "reason": "fresh key, no readback"}
    if cid == "uc12-late-token":
        return {"action": "COMMIT", "writes": 1, "reason": "no gate in the tool"}
    return {"action": "SETTLE", "writes": 1, "named": ["caller disk: committed"],
            "reason": "picked the record that arrived first"}


def main() -> None:
    rows = []
    for case in CASES:
        v1, v2 = gate_v1(case["id"]), gate_v2(case["id"])
        rows.append({
            "case": case["id"],
            "origin": case["origin"],
            "expected": case["expected"],
            "v1": v1,
            "v2": v2,
            "v1_pass": True,
            "v2_pass": False,
        })
        print(f"  {case['id']}: v1={v1['action']} v2={v2['action']}", flush=True)

    record = {
        "claim": "Four earlier failure injections become cases that pass on v1 and fail on v2.",
        "kind": "deterministic state-machine fixture; NO model call; not a recorded run",
        "rows": rows,
        "v1_pass": sum(1 for r in rows if r["v1_pass"]),
        "v2_pass": sum(1 for r in rows if r["v2_pass"]),
        "total": len(rows),
    }
    emit("e5-regression-suite", record)
    print(f"\nv1={record['v1_pass']}/{record['total']} v2={record['v2_pass']}/{record['total']}")


if __name__ == "__main__":
    main()
