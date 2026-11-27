"""E4 — recovery after an unknown state: read back, then retry with the same key.

Continue the E3 situation (write landed, reply lost). The caller's sane move
is not to guess. It re-sends the same idempotency key. The remote expert
recognises the key and returns the existing receipt as a duplicate — no
second write, no second quota unit. The readback (quota_status) is how the
caller converts "unknown" into "known" before deciding anything.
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
    readback,
    receipts,
    reset_state,
    start_server,
    stop_server,
)

PORT = 9257
SLOW = "Call slow_save with text 'brief that needed recovery' and key 'e4' and seconds=6. Report the tool result verbatim."
RETRY = "Call save_quota_draft with text 'brief that needed recovery' and key 'e4'. Report the tool result verbatim."


def main() -> None:
    reset_state()
    proc = start_server("slow", PORT, quota_max=3)
    record = base("E4 readback + same-key retry after timeout", PORT)
    record["remote_pid"] = proc.pid
    started = time.time()
    try:
        # Step 1: reproduce the unknown state (write lands, reply lost).
        timeout_call = call_remote(SLOW, timeout=2, endpoint=f"http://127.0.0.1:{PORT}")
        record["step1_timeout_call"] = timeout_call
        time.sleep(7.5)
        record["disk_after_timeout"] = disk_truth()

        # Step 2: readback through the wire — ask the remote what it has.
        read = readback(endpoint=f"http://127.0.0.1:{PORT}", timeout=30)
        record["step2_readback"] = read

        # Step 3: retry with the same key. Must come back duplicate, not a new write.
        retry = call_remote(RETRY, timeout=90, endpoint=f"http://127.0.0.1:{PORT}")
        record["step3_same_key_retry"] = retry
        record["disk_after_retry"] = disk_truth()
    finally:
        record["elapsed_s"] = round(time.time() - started, 2)
        stop_server(proc)

    retry_text = retry.get("visible", {}).get("text", "").lower()
    truth = record["disk_after_retry"]
    record["assertions"] = {
        "timeout_was_unknown_not_failure": timeout_call["outcome"] == "exception",
        "readback_found_the_receipt": "e4" in read.get("visible", {}).get("text", ""),
        "retry_returned_duplicate": "duplicate" in retry_text and "true" in retry_text,
        "still_exactly_one_receipt": len(truth["receipts"]) == 1,
        "quota_still_one": truth["quota"]["used"] == 1,
    }
    emit("e4-readback-recovery", record)
    assert all(record["assertions"].values()), f"E4 assertions failed: {record['assertions']}"


if __name__ == "__main__":
    main()
