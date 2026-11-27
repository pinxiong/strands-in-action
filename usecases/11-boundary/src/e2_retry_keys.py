"""E2 — retry semantics across the boundary: the idempotency key is the difference.

Phase A (same key): two identical writes. The second must return duplicate=True
and cost no quota. Phase B (different keys, fresh state): the "blind retry"
pattern after an ambiguous failure. Both land. Two receipts, two quota units.

The key does not cross the boundary by itself — the caller has to put it in
every attempt. That is the whole retention mechanism.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import (
    base,
    call_remote,
    disk_truth,
    emit,
    receipts,
    reset_state,
    start_server,
    stop_server,
)

PORT = 9255
SAME = "Call save_quota_draft with text 'brief for the shared key run' and key 'e2-shared'. Report the tool result verbatim."
DIFF_A = "Call save_quota_draft with text 'brief attempt one' and key 'e2-first'. Report the tool result verbatim."
DIFF_B = "Call save_quota_draft with text 'brief attempt two' and key 'e2-second'. Report the tool result verbatim."


def main() -> None:
    reset_state()
    proc = start_server("normal", PORT, quota_max=3)
    record = base("E2 retries: same key vs different keys", PORT)
    record["remote_pid"] = proc.pid
    started = time.time()
    try:
        # Phase A: same key twice.
        call_a1 = call_remote(SAME, timeout=90, endpoint=f"http://127.0.0.1:{PORT}")
        call_a2 = call_remote(SAME, timeout=90, endpoint=f"http://127.0.0.1:{PORT}")
        record["phase_a_same_key"] = {
            "first": call_a1,
            "second": call_a2,
            "receipts_after": len(receipts()),
            "quota_after": disk_truth()["quota"],
        }
        text2 = call_a2.get("visible", {}).get("text", "").lower()
        record["phase_a_second_was_duplicate"] = "duplicate" in text2 and "true" in text2

        # Phase B: fresh state, blind retry with different keys.
        reset_state()
        call_b1 = call_remote(DIFF_A, timeout=90, endpoint=f"http://127.0.0.1:{PORT}")
        call_b2 = call_remote(DIFF_B, timeout=90, endpoint=f"http://127.0.0.1:{PORT}")
        record["phase_b_diff_keys"] = {
            "first": call_b1,
            "second": call_b2,
            "receipts_after": len(receipts()),
            "quota_after": disk_truth()["quota"],
        }
    finally:
        record["disk_final"] = disk_truth()
        record["elapsed_s"] = round(time.time() - started, 2)
        stop_server(proc)

    a = record["phase_a_same_key"]
    b = record["phase_b_diff_keys"]
    record["assertions"] = {
        "same_key_wrote_once": a["receipts_after"] == 1,
        "same_key_second_was_duplicate": record["phase_a_second_was_duplicate"],
        "same_key_quota_stayed_one": a["quota_after"]["used"] == 1,
        "diff_keys_wrote_twice": b["receipts_after"] == 2,
        "diff_keys_quota_two": b["quota_after"]["used"] == 2,
    }
    emit("e2-retry-keys", record)
    assert all(record["assertions"].values()), f"E2 assertions failed: {record['assertions']}"


if __name__ == "__main__":
    main()
