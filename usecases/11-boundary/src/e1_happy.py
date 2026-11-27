"""E1 — the cross-process mixed happy path.

A local Graph runs researcher -> calculator in this process, then the writer
node calls the remote write expert over A2A. One quota-limited write crosses
the boundary. Records what the caller saw (wire) vs what landed (disk), and
the two PIDs that prove the processes really were separate.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import (
    TASK,
    base,
    build_mixed_graph,
    disk_truth,
    emit,
    receipts,
    reset_state,
    start_server,
    stop_server,
    usage_of,
)

PORT = 9254


def main() -> None:
    reset_state()
    proc = start_server("normal", PORT, quota_max=3)
    record = base("E1 cross-process mixed happy path", PORT)
    record["remote_pid"] = proc.pid
    record["different_pids"] = proc.pid != record["caller_pid"]
    started = time.time()
    try:
        graph, counters = build_mixed_graph(endpoint=f"http://127.0.0.1:{PORT}", timeout=90)
        result = graph(TASK)
        record["wall_clock_s"] = round(time.time() - started, 2)
        record["status"] = result.status.value
        record["execution_order"] = [n.node_id for n in result.execution_order]
        record["per_node"] = {
            name: {
                **usage_of(result.results.get(name)),
                "status": result.results[name].status.value,
                "wall_ms": result.results[name].execution_time,
            }
            for name in ("researcher", "calculator", "writer")
            if name in (result.results or {})
        }
        record["tokens_total"] = {
            "inputTokens": result.accumulated_usage.get("inputTokens", 0),
            "outputTokens": result.accumulated_usage.get("outputTokens", 0),
            "totalTokens": result.accumulated_usage.get("totalTokens", 0),
        }
        record["model_calls"] = {k: c.calls for k, c in counters.items()}
        writer_node = result.results.get("writer")
        record["writer_node_text"] = str(writer_node)[:600] if writer_node else ""
    finally:
        # Read the wire view and the disk view before tearing the server down.
        record["disk_after_graph"] = disk_truth()
        record["receipt_count"] = len(receipts())
        stop_server(proc)

    truth = record["disk_after_graph"]
    record["assertions"] = {
        "exactly_one_receipt": len(truth["receipts"]) == 1,
        "quota_one_of_three": truth["quota"] == {"used": 1, "max": 3},
        "receipt_has_remote_pid": bool(truth["receipts"]) and truth["receipts"][0]["pid"] == proc.pid,
        "processes_were_separate": proc.pid != record["caller_pid"],
    }
    emit("e1-happy", record)
    assert all(record["assertions"].values()), f"E1 assertions failed: {record['assertions']}"


if __name__ == "__main__":
    main()
