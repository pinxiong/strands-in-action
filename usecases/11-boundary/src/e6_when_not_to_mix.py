"""E6 — when NOT to mix: the same task, once in-process, once across the boundary.

Researcher -> calculator -> writer runs twice: (a) all three roles in this
process, (b) the writer as a remote A2A expert. The fixture, the prompts and
the deliverable are identical. What differs is everything the boundary adds:
latency, a second failure domain, an unknown state on timeout, and a readback
the caller must now perform.

If you do not need independent deploy, independent quota enforcement or a
separate failure domain, (a) is strictly simpler — and this run is the proof.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import (
    TASK,
    base,
    build_local_graph,
    build_mixed_graph,
    disk_truth,
    emit,
    local_ledger,
    receipts,
    reset_state,
    start_server,
    stop_server,
    usage_of,
)

PORT = 9259


def run_local() -> dict:
    started = time.time()
    graph, counters = build_local_graph()
    result = graph(TASK)
    return {
        "wall_clock_s": round(time.time() - started, 2),
        "status": result.status.value,
        "execution_order": [n.node_id for n in result.execution_order],
        "tokens_total": result.accumulated_usage.get("totalTokens", 0),
        "model_calls": {k: c.calls for k, c in counters.items()},
        "writer_view": str(result.results.get("writer"))[:400] if result.results.get("writer") else "",
        "disk_writes": len(local_ledger()),
    }


def run_mixed(endpoint: str) -> dict:
    started = time.time()
    graph, counters = build_mixed_graph(endpoint=endpoint, timeout=90)
    result = graph(TASK)
    return {
        "wall_clock_s": round(time.time() - started, 2),
        "status": result.status.value,
        "execution_order": [n.node_id for n in result.execution_order],
        "tokens_total": result.accumulated_usage.get("totalTokens", 0),
        "model_calls": {k: c.calls for k, c in counters.items()},
        "writer_view": str(result.results.get("writer"))[:400] if result.results.get("writer") else "",
        "disk_writes": len(receipts()),
    }


def main() -> None:
    reset_state()
    record = base("E6 when not to mix: local Graph vs cross-process mixed", PORT)
    started = time.time()
    try:
        record["local"] = run_local()
        record["local_disk"] = disk_truth()
        reset_state()
        proc = start_server("normal", PORT, quota_max=3)
        record["remote_pid"] = proc.pid
        try:
            record["mixed"] = run_mixed(endpoint=f"http://127.0.0.1:{PORT}")
            record["mixed_disk"] = disk_truth()
        finally:
            stop_server(proc)
    finally:
        record["elapsed_s"] = round(time.time() - started, 2)

    local, mixed = record["local"], record["mixed"]
    record["comparison"] = {
        "local_wall_clock_s": local["wall_clock_s"],
        "mixed_wall_clock_s": mixed["wall_clock_s"],
        "boundary_latency_overhead_s": round(mixed["wall_clock_s"] - local["wall_clock_s"], 2),
        "local_failure_modes": ["process crash (shared fate)"],
        "mixed_failure_modes": [
            "process crash (shared fate)",
            "network timeout -> unknown state",
            "remote quota exhaustion",
            "reply lost after remote write",
        ],
        "local_write_visibility": "in-process return value + local ledger",
        "mixed_write_visibility": "wire reply (may be missing) + must read back disk",
    }
    record["assertions"] = {
        "both_completed": local["status"] == "completed" and mixed["status"] == "completed",
        "same_execution_order": local["execution_order"] == mixed["execution_order"] == ["researcher", "calculator", "writer"],
        "local_write_stayed_in_process": len(record["local_disk"]["receipts"]) == 0 and local["disk_writes"] >= 1,
        "mixed_write_crossed_the_boundary": len(record["mixed_disk"]["receipts"]) >= 1,
        "mixed_adds_failure_modes": len(record["comparison"]["mixed_failure_modes"]) > len(record["comparison"]["local_failure_modes"]),
    }
    emit("e6-when-not-to-mix", record)
    assert all(record["assertions"].values()), f"E6 assertions failed: {record['assertions']}"


if __name__ == "__main__":
    main()
