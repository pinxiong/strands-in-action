"""H5 — minimal no-LLM Graph + mock MultiAgentBase nodes.

Direct control experiment: the SAME on-disk error record (taken verbatim from the
real E8 evidence) is read by an audit node. One variable changes: how the audit
node reports what it read.

  mode=text_report  -> MultiAgentResult(status=COMPLETED), text carries the marker
  mode=agent_raise  -> agent-level RuntimeError, caught at the outer orchestrator
                       boundary and converted to MultiAgentResult(status=FAILED)
                       (this is the E7-verified Swarm behaviour; no exception
                       escapes to the Graph, so graph_raised stays "")

No LLM / Bedrock calls. Nothing under usecases/10-mixed is modified.
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from strands.agent.agent_result import AgentResult
from strands.multiagent.base import MultiAgentBase, MultiAgentResult, NodeResult, Status
from strands.multiagent.graph import GraphBuilder
from strands.telemetry.metrics import EventLoopMetrics

REPO = Path(__file__).resolve().parents[2]
E8 = json.loads((REPO / "usecases/10-mixed/evidence/e8-failure-workflow-condition.json").read_text())
MARKER = "injected tool failure"  # verbatim from e8_failure_workflow_condition.py:30


def agent_text(text: str) -> AgentResult:
    return AgentResult(
        stop_reason="end_turn",
        message={"role": "assistant", "content": [{"text": text}]},
        metrics=EventLoopMetrics(),
        state={},
    )


class AuditNode(MultiAgentBase):
    """Reads the on-disk record; mode decides whether failure is text or agent-level."""

    def __init__(self, node_id: str, mode: str, disk_path: Path) -> None:
        super().__init__()
        self.id = node_id
        self.mode = mode
        self.disk_path = disk_path
        self.caught: str = ""
        self.disk_text_seen: str = ""

    async def invoke_async(self, task, invocation_state=None, **kwargs) -> MultiAgentResult:
        self.disk_text_seen = self.disk_path.read_text()
        found = MARKER in self.disk_text_seen

        if self.mode == "text_report":
            text = f"AUDIT: read disk record; error_marker_found={found}; marker={MARKER}"
            return MultiAgentResult(
                status=Status.COMPLETED,
                results={self.id: NodeResult(result=agent_text(text), status=Status.COMPLETED)},
            )

        # agent_raise: the agent-level exception escapes the agent's own loop; the
        # enclosing orchestrator catches it and marks the node FAILED (mirrors E7).
        try:
            if found:
                raise RuntimeError(f"agent-level exception: {MARKER} found in disk record")
        except RuntimeError as exc:
            self.caught = f"{type(exc).__name__}: {exc}"
            return MultiAgentResult(
                status=Status.FAILED,
                results={self.id: NodeResult(result=exc, status=Status.FAILED)},
            )

        return MultiAgentResult(
            status=Status.COMPLETED,
            results={self.id: NodeResult(result=agent_text("AUDIT: clean"), status=Status.COMPLETED)},
        )

    async def stream_async(self, task, invocation_state=None, **kwargs):
        yield {"result": await self.invoke_async(task, invocation_state, **kwargs)}


class SinkNode(MultiAgentBase):
    def __init__(self, node_id: str) -> None:
        super().__init__()
        self.id = node_id
        self.ran = False

    async def invoke_async(self, task, invocation_state=None, **kwargs) -> MultiAgentResult:
        self.ran = True
        return MultiAgentResult(
            status=Status.COMPLETED,
            results={self.id: NodeResult(result=agent_text("SINK RAN"), status=Status.COMPLETED)},
        )

    async def stream_async(self, task, invocation_state=None, **kwargs):
        yield {"result": await self.invoke_async(task, invocation_state, **kwargs)}


def one_run(mode: str, disk_path: Path) -> dict:
    audit = AuditNode("audit", mode, disk_path)
    sink = SinkNode("sink")
    gb = GraphBuilder()
    gb.add_node(audit, "audit")
    gb.add_node(sink, "sink")
    gb.add_edge("audit", "sink")
    gb.set_entry_point("audit")
    gb.set_max_node_executions(10)
    graph = gb.build()

    raised = ""
    try:
        result = graph("probe task (no LLM)")
    except Exception as exc:  # noqa: BLE001
        result = None
        raised = f"{type(exc).__name__}: {exc}"

    if result is None:
        return {"mode": mode, "graph_raised": raised}

    nr = result.results.get("audit")
    return {
        "mode": mode,
        "graph_raised": raised,
        "audit_node_status": nr.status.value if nr else None,
        "audit_node_text": str(nr) if nr else "",
        "audit_disk_text_seen": audit.disk_text_seen,
        "audit_caught": audit.caught,
        "audit_marker_found_on_disk": MARKER in audit.disk_text_seen,
        "graph_status": result.status.value,
        "execution_order": [n.node_id for n in result.execution_order],
        "downstream_sink_ran": sink.ran,
        "failed_nodes": result.failed_nodes,
        "completed_nodes": result.completed_nodes,
        "marker_in_audit_result_text": MARKER in (str(nr) if nr else ""),
    }


def main() -> None:
    # The fixture is the REAL E8 disk text, so the mock never invents evidence.
    disk_text = E8["inner_researcher_disk_text"]
    tmpdir = Path(tempfile.mkdtemp(prefix="uc10-h5-"))
    disk_path = tmpdir / "researcher-disk-record.txt"
    disk_path.write_text(disk_text + "\n")

    print("=== H5 | minimal no-LLM Graph: text report vs agent-level exception ===")
    print(f"fixture = E8.inner_researcher_disk_text (verbatim) = {json.dumps(disk_text, ensure_ascii=False)}")
    print(f"disk_record_path = {disk_path}")
    print(f"marker = {json.dumps(MARKER)} (verbatim from e8_failure_workflow_condition.py:30)")
    print("control variable = ONLY the audit node's reporting channel; disk record is byte-identical.")
    print()

    text_case = one_run("text_report", disk_path)
    raise_case = one_run("agent_raise", disk_path)

    for rec in (text_case, raise_case):
        print(f"--- mode={rec['mode']} ---")
        for k, v in rec.items():
            if k == "mode":
                continue
            print(f"{k} = {json.dumps(v, ensure_ascii=False)}")
        print()

    ok = (
        text_case["audit_marker_found_on_disk"] is True
        and raise_case["audit_marker_found_on_disk"] is True
        and text_case["graph_status"] == "completed"
        and text_case["downstream_sink_ran"] is True
        and text_case["marker_in_audit_result_text"] is True
        and raise_case["audit_caught"] != ""
        and raise_case["audit_node_status"] == "failed"
        and raise_case["graph_status"] == "failed"
        and raise_case["downstream_sink_ran"] is False
        and raise_case["execution_order"] == ["audit"]
        and raise_case["graph_raised"] == ""
    )
    print(f"CHECK same disk record in both modes? "
          f"{text_case['audit_disk_text_seen'] == raise_case['audit_disk_text_seen']}")
    print(f"CHECK text report -> Graph completed + downstream ran? "
          f"{text_case['graph_status'] == 'completed' and text_case['downstream_sink_ran'] is True}")
    print(f"CHECK agent-level exception -> Graph failed + downstream pruned + no raise? "
          f"{raise_case['graph_status'] == 'failed' and raise_case['downstream_sink_ran'] is False and raise_case['graph_raised'] == ''}")
    print(f"VERDICT H5: {'PASS' if ok else 'FAIL'}")
    print("MEANING: reading disk finds the error either way; in the two reporting channels tested, the text-only report left the Graph COMPLETED while the agent-level exception (surfaced as a FAILED node) made it FAILED.")


if __name__ == "__main__":
    main()
