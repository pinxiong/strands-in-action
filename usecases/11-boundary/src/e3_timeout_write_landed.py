"""E3 — timeout: the write landed, the reply did not. The caller is now in an unknown state.

The remote expert writes the receipt first and only then sleeps past the
caller's timeout. The caller gets an exception. The disk says the write
happened. Neither view is wrong — they just answer different questions, and
the caller cannot tell "never happened" from "happened but reply lost" by
itself.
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

PORT = 9256
SLOW = "Call slow_save with text 'the brief that outlived its reply' and key 'e3' and seconds=6. Report the tool result verbatim."


def main() -> None:
    reset_state()
    proc = start_server("slow", PORT, quota_max=3)
    record = base("E3 timeout with the write already on disk", PORT)
    record["remote_pid"] = proc.pid
    record["client_timeout_s"] = 2
    started = time.time()
    try:
        call = call_remote(SLOW, timeout=2, endpoint=f"http://127.0.0.1:{PORT}")
        record["caller_view"] = call
        record["receipts_at_exception"] = receipts()
        # The server is still running its sleep. Wait past it so the remote turn
        # finishes, then look at what actually landed.
        time.sleep(7.5)
        record["disk_after_wait"] = disk_truth()
    finally:
        record["elapsed_s"] = round(time.time() - started, 2)
        stop_server(proc)

    truth = record["disk_after_wait"]
    record["assertions"] = {
        "caller_saw_exception": call["outcome"] == "exception",
        "write_landed_without_reply": len(truth["receipts"]) == 1,
        "receipt_phase_written_before_reply": truth["receipts"][0]["phase"] == "written_before_reply",
        "quota_consumed_despite_exception": truth["quota"]["used"] == 1,
        "caller_could_know_from_result_alone": False,
    }
    emit("e3-timeout-write-landed", record)
    assert all(v for k, v in record["assertions"].items() if k != "caller_could_know_from_result_alone"), (
        f"E3 assertions failed: {record['assertions']}"
    )


if __name__ == "__main__":
    main()
