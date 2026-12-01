"""E5 - a gate whose verdict does not depend on whichever record arrived first.

This answers the three follow-ups UC11 readers sent in. No model is involved:
the point is that the deciding evidence is outside the conversation entirely.

  A. The idempotency key is minted and written to disk by the caller BEFORE
     the call, not carried with the request.
  B. Readback settles the state only when the remote indexes receipts by the
     caller's key. When the remote uses its own receipt id, the same readback
     cannot tell a lost write from an unknown one.
  C. When the local record and the remote record disagree, the gate STOPS and
     names both records. It never silently picks the one that arrived first.
"""

from __future__ import annotations

import json
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import emit, note, reset_state, timeline

CALLER = "caller-A"
LOCAL_DECISION = "committed"


def mint_key() -> str:
    """A: caller creates and persists the key before any call is made."""
    key = f"k-{uuid.uuid4().hex[:10]}"
    data = {"caller": CALLER, "key": key, "minted_before_call": True}
    from common import CALLER_KEY_FILE

    CALLER_KEY_FILE.write_text(json.dumps(data), encoding="utf-8")
    note("key_minted", **data)
    return key


def readback(remote: dict, key: str, indexed_by: str) -> dict:
    """B: same receipt store, two indexing choices."""
    if indexed_by == "caller_key":
        hit = remote.get(key)
        note("readback", indexed_by=indexed_by, found=bool(hit), key=key)
        return {"indexed_by": indexed_by, "found": bool(hit), "state": "committed" if hit else "unused"}
    # remote indexes by its own receipt id, so a caller-key lookup cannot decide
    note("readback", indexed_by=indexed_by, found=False, key=key)
    return {"indexed_by": indexed_by, "found": False, "state": "unknown"}


def gate(local: str, remote_state: dict) -> dict:
    """C: stop and name both records when they disagree."""
    if remote_state["state"] == "unknown":
        decision = {
            "verdict": "STOP",
            "reason": "remote indexed by its own receipt id; readback cannot settle state",
            "local_record": {"decision": local, "source": "caller disk"},
            "remote_record": {"state": "unknown", "source": "remote store"},
        }
    elif local != remote_state["state"]:
        decision = {
            "verdict": "STOP",
            "reason": "local and remote records disagree",
            "local_record": {"decision": local, "source": "caller disk"},
            "remote_record": {"state": remote_state["state"], "source": "remote store"},
        }
    else:
        decision = {
            "verdict": "SETTLE",
            "state": remote_state["state"],
            "local_record": {"decision": local, "source": "caller disk"},
            "remote_record": {"state": remote_state["state"], "source": "remote store"},
        }
    note("gate_decision", verdict=decision["verdict"], reason=decision.get("reason", "records agree"))
    return decision


def main() -> None:
    reset_state()
    key = mint_key()

    remote_by_key = {key: {"receipt_id": "r-991", "caller": CALLER}}
    remote_by_own_id = {"r-991": {"caller_key": key, "caller": CALLER}}

    settle = gate(LOCAL_DECISION, readback(remote_by_key, key, "caller_key"))
    unknown = gate(LOCAL_DECISION, readback(remote_by_own_id, key, "remote_id"))
    disagree = gate(LOCAL_DECISION, readback({"other": 1}, key, "caller_key"))

    record = {
        "claim": "The gate's verdict depends on independent records, not on who spoke first.",
        "caller_key": key,
        "key_persisted_before_call": json.loads(Path("/tmp/uc12-gates/caller-key.json").read_text()),
        "settle_when_indexed_by_caller_key": settle,
        "stop_when_indexed_by_remote_id": unknown,
        "stop_when_records_disagree": disagree,
        "timeline": timeline(),
    }
    emit("e5-independent-gate", record)
    assert settle["verdict"] == "SETTLE"
    assert unknown["verdict"] == "STOP" and "local_record" in unknown and "remote_record" in unknown
    assert disagree["verdict"] == "STOP" and "local_record" in disagree and "remote_record" in disagree
    print(json.dumps(record, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
