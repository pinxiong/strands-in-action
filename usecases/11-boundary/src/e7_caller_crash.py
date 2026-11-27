"""E7 — the write outlives the caller: a guarantee the boundary gives for free.

A child process starts a remote write whose receipt lands immediately and
whose reply is delayed. The parent kills the child mid-call. The remote
expert does not notice and does not care: its write is already on disk. A
fresh caller then reads the receipt back.

In a single process, the caller's death and the write's completion share a
fate — you cannot kill one without the other. Splitting them is what the
process boundary is for.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import (
    base,
    disk_truth,
    emit,
    readback,
    receipts,
    reset_state,
    start_server,
    stop_server,
)

PORT = 9260

CHILD_CODE = """
import sys, json
sys.path.insert(0, {src!r})
from common import call_remote
result = call_remote(
    "Call slow_save with text 'the write that outlived its caller' and key 'e7' and seconds=6. Report the tool result verbatim.",
    timeout=30,
    endpoint={endpoint!r},
)
print(json.dumps(result))
"""


def main() -> None:
    reset_state()
    proc = start_server("slow", PORT, quota_max=3)
    record = base("E7 caller crash: the remote write survives", PORT)
    record["remote_pid"] = proc.pid
    started = time.time()
    child = None
    try:
        src = str(Path(__file__).resolve().parent)
        endpoint = f"http://127.0.0.1:{PORT}"
        code = CHILD_CODE.format(src=src, endpoint=endpoint)
        child = subprocess.Popen(
            [sys.executable, "-c", code],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        record["child_pid"] = child.pid
        # Give the child enough time to reach the remote and for the remote to
        # start its tool call (receipt written first), then kill the caller.
        time.sleep(3.0)
        child.kill()
        child.wait(timeout=5)
        record["child_killed_at_s"] = round(time.time() - started, 2)
        record["child_returncode"] = child.returncode
        # The remote is still sleeping. Wait for its turn to finish.
        time.sleep(5.5)
        record["disk_after_child_death"] = disk_truth()
        # A brand-new caller reads back through the wire.
        read = readback(endpoint=endpoint, timeout=30)
        record["readback_by_new_caller"] = read
    finally:
        record["elapsed_s"] = round(time.time() - started, 2)
        stop_server(proc)

    truth = record["disk_after_child_death"]
    read_text = record["readback_by_new_caller"].get("visible", {}).get("text", "")
    record["assertions"] = {
        "child_was_killed": record["child_returncode"] is not None and record["child_returncode"] != 0,
        "receipt_survived_caller_death": len(truth["receipts"]) == 1,
        "receipt_key_is_e7": bool(truth["receipts"]) and truth["receipts"][0]["key"] == "e7",
        "quota_consumed": truth["quota"]["used"] == 1,
        "new_caller_can_read_receipt": "e7" in read_text,
    }
    emit("e7-caller-crash", record)
    assert all(record["assertions"].values()), f"E7 assertions failed: {record['assertions']}"


if __name__ == "__main__":
    main()
