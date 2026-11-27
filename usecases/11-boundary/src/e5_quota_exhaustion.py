"""E5 — quota lives on the far side of the boundary, and it interacts with the key.

Two writes with different keys fill a quota of 2. A third write fails with a
quota error — the caller sees a failure that is really "no capacity left",
not "your request was wrong". Then the key shows its second job: re-sending
the FIRST write's key returns a duplicate instead of a quota error, so a
retry after a timeout never burns the last quota unit.

The remote expert enforces the quota server-side. No amount of caller-side
retrying can bypass it — which is exactly the property the boundary buys.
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

PORT = 9258
W1 = "Call save_quota_draft with text 'brief number one' and key 'e5-first'. Report the tool result verbatim."
W2 = "Call save_quota_draft with text 'brief number two' and key 'e5-second'. Report the tool result verbatim."
W3 = "Call save_quota_draft with text 'brief number three' and key 'e5-third'. Report the tool result verbatim."
RETRY_W1 = "Call save_quota_draft with text 'brief number one' and key 'e5-first'. Report the tool result verbatim."


def main() -> None:
    reset_state()
    proc = start_server("normal", PORT, quota_max=2)
    record = base("E5 quota exhaustion and the idempotency key", PORT)
    record["remote_pid"] = proc.pid
    record["quota_max"] = 2
    started = time.time()
    try:
        c1 = call_remote(W1, timeout=90, endpoint=f"http://127.0.0.1:{PORT}")
        c2 = call_remote(W2, timeout=90, endpoint=f"http://127.0.0.1:{PORT}")
        c3 = call_remote(W3, timeout=90, endpoint=f"http://127.0.0.1:{PORT}")
        record["three_writes"] = {"first": c1, "second": c2, "third": c3}
        record["disk_after_three"] = disk_truth()

        # The rescue: retry an already-completed write under its original key.
        retry = call_remote(RETRY_W1, timeout=90, endpoint=f"http://127.0.0.1:{PORT}")
        record["retry_first_key_after_exhaustion"] = retry
        record["disk_after_retry"] = disk_truth()
    finally:
        record["elapsed_s"] = round(time.time() - started, 2)
        stop_server(proc)

    c3_text = c3.get("visible", {}).get("text", "").lower()
    retry_text = retry.get("visible", {}).get("text", "").lower()
    truth = record["disk_after_retry"]
    record["assertions"] = {
        "two_writes_landed": len(record["disk_after_three"]["receipts"]) == 2,
        "third_write_failed_on_quota": c3["outcome"] == "returned" and (
            "quota" in c3_text or "exhausted" in c3_text or "error" in c3_text
        ),
        "retry_of_first_key_is_duplicate": "duplicate" in retry_text and "true" in retry_text,
        "still_two_receipts": len(truth["receipts"]) == 2,
        "quota_still_two_of_two": truth["quota"]["used"] == 2,
    }
    emit("e5-quota-exhaustion", record)
    assert all(record["assertions"].values()), f"E5 assertions failed: {record['assertions']}"


if __name__ == "__main__":
    main()
