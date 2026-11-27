"""UC10 comment probe: H1-H4 from already-persisted real evidence + verbatim SDK source.

No LLM / Bedrock calls. Reads only:
  - usecases/10-mixed/evidence/e7-failure-inner-swarm.json
  - usecases/10-mixed/evidence/e8-failure-workflow-condition.json
  - the installed SDK source files (verbatim lines printed with real line numbers)

Usage:
  ../../.venv/bin/python probe_evidence.py H1   # one hypothesis per invocation
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
EVID = REPO / "usecases/10-mixed/evidence"
SDK = REPO / ".venv/lib/python3.11/site-packages"
WF = SDK / "strands_tools/workflow.py"
GRAPH = SDK / "strands/multiagent/graph.py"
BASE = SDK / "strands/multiagent/base.py"
E7SRC = REPO / "usecases/10-mixed/src/e7_failure_inner_swarm.py"
E8SRC = REPO / "usecases/10-mixed/src/e8_failure_workflow_condition.py"

e7 = json.loads((EVID / "e7-failure-inner-swarm.json").read_text())
e8 = json.loads((EVID / "e8-failure-workflow-condition.json").read_text())


def val(v) -> str:
    """Exact JSON value, no truncation, no rewriting."""
    return json.dumps(v, ensure_ascii=False)


def verbatim(path: Path, needle: str) -> str:
    for n, line in enumerate(path.read_text().splitlines(), 1):
        if needle in line:
            return f"VERBATIM {path.relative_to(REPO)}:{n}: {line}"
    raise SystemExit(f"NEEDLE NOT FOUND in {path}: {needle!r}")


def show(h: str, title: str) -> None:
    print(f"=== {h} | {title} ===")
    print(f"evidence_json = {EVID.relative_to(REPO)}/e7-failure-inner-swarm.json , e8-failure-workflow-condition.json")


def verdict(label: str, ok: bool) -> None:
    print(f"VERDICT {label}: {'PASS' if ok else 'FAIL'}")


def h1() -> None:
    show("H1", "swallowed failure: status fields say completed/success while actually failed")
    print("-- SDK verbatim source (status chain) --")
    print(verbatim(WF, 'status = "success" if stop_reason != "error" else "error"'))
    print(verbatim(WF, '"status": ("completed" if result["status"] == "success" else "error")'))
    print(verbatim(WF, 'workflow["status"] = "completed"'))
    print(verbatim(WF, 'success_rate = (completed_count / total_tasks) * 100 if total_tasks > 0 else 0'))
    print(verbatim(GRAPH, "agent_status = Status.COMPLETED"))
    print(verbatim(BASE, 'COMPLETED = "completed"'))
    print("-- E8 real evidence fields (verbatim values) --")
    print(f"E8 inner_task_status_on_disk = {val(e8['inner_task_status_on_disk'])}")
    print(f"E8 inner_workflow_status = {val(e8['inner_workflow_status'])}")
    print(f"E8 inner_workflow_reported = {val(e8['inner_workflow_reported'])}")
    print(f"E8 inner_workflow_reports_100pct_success = {val(e8['inner_workflow_reports_100pct_success'])}")
    print(f"E8 inner_actually_failed = {val(e8['inner_actually_failed'])}")
    statuses = list(e8["inner_task_status_on_disk"].values())
    all_success = all(s in ("completed", "success") for s in statuses)
    print("-- deterministic check --")
    print(f"CHECK every task_results[*].status in (completed, success)? {all_success}  values={val(statuses)}")
    print(f"CHECK inner_workflow_reports_100pct_success and inner_actually_failed both True? "
          f"{bool(e8['inner_workflow_reports_100pct_success'] and e8['inner_actually_failed'])}")
    verdict("H1", all_success and bool(e8["inner_workflow_reports_100pct_success"] and e8["inner_actually_failed"]))
    print("MEANING: option A's 'check status' half cannot detect this failure: every status is honest-looking.")


def h2() -> None:
    show("H2", "on-disk record carries the error marker (read-disk can catch it)")
    print("-- probe definition verbatim --")
    print(verbatim(E8SRC, 'ERROR_MARKER = "injected tool failure"'))
    marker = "injected tool failure"
    print("-- E8 real evidence fields (verbatim values) --")
    print(f"E8 inner_error_marker_in_researcher_disk_text = {val(e8['inner_error_marker_in_researcher_disk_text'])}")
    print(f"E8 inner_researcher_disk_text = {val(e8['inner_researcher_disk_text'])}")
    print(f"E8 inner_task_status_on_disk = {val(e8['inner_task_status_on_disk'])}")
    print(f"E8 inner_workflow_reported = {val(e8['inner_workflow_reported'])}")
    print("-- deterministic check --")
    disk_text = e8["inner_researcher_disk_text"]
    status_text = " ".join(str(v) for v in e8["inner_task_status_on_disk"].values())
    wob_text = str(e8["inner_workflow_reported"])
    print(f"CHECK '{marker}' in inner_researcher_disk_text? {marker in disk_text}")
    print(f"CHECK '{marker}' in any status value? {marker in status_text}  (control: status alone stays clean)")
    print(f"CHECK '{marker}' in inner_workflow_reported? {marker in wob_text}")
    verdict("H2", marker in disk_text and marker not in status_text and marker not in wob_text)
    print("MEANING: disk text is the only honest signal here; status/report strings do not contain it.")


def h3() -> None:
    show("H3", "Graph completion status keys on NodeResult.status (from stop_reason); a condition predicate does read state.results text, but E8's text held no error marker")
    print("-- SDK verbatim source --")
    print(verbatim(GRAPH, "completed_batch = [node for node in completed_batch if node.execution_status != Status.FAILED]"))
    print(verbatim(GRAPH, "if node_result.status == Status.FAILED:"))
    print(verbatim(GRAPH, "node.execution_status = Status.COMPLETED"))
    print(verbatim(E8SRC, 'return " ".join(str(nr) for nr in (state.results or {}).values())'))
    print("-- E7 swallowed: error TEXT reaches sink, Graph still COMPLETED --")
    print(f"E7 swallowed.inner_error_marker_in_graph_node_text = {val(e7['swallowed']['inner_error_marker_in_graph_node_text'])}")
    print(f"E7 swallowed.inner_error_marker_reaches_sink_prompt = {val(e7['swallowed']['inner_error_marker_reaches_sink_prompt'])}")
    print(f"E7 swallowed.graph_node_text_swarm_src = {val(e7['swallowed']['graph_node_text_swarm_src'])}")
    print(f"E7 swallowed.graph_status = {val(e7['swallowed']['graph_status'])}")
    print(f"E7 swallowed.graph_treated_inner_failure_as_success = {val(e7['swallowed']['graph_treated_inner_failure_as_success'])}")
    print(f"E7 swallowed.execution_order = {val(e7['swallowed']['execution_order'])}")
    print("-- E8 condition predicate: cannot see inner failure in state.results text --")
    print(f"E8 wf_stage_node_text = {val(e8['wf_stage_node_text'])}")
    print(f"E8 inner_error_marker_in_wf_stage_node_text = {val(e8['inner_error_marker_in_wf_stage_node_text'])}")
    print(f"E8 predicate_saw_inner_failure_marker = {val(e8['predicate_saw_inner_failure_marker'])}")
    print(f"E8 condition_could_classify_inner_failure = {val(e8['condition_could_classify_inner_failure'])}")
    print(f"E8 branch_taken = {val(e8['branch_taken'])}")
    print(f"E8 graph_status = {val(e8['graph_status'])}")
    ok = (
        e7["swallowed"]["inner_error_marker_reaches_sink_prompt"] is True
        and e7["swallowed"]["graph_treated_inner_failure_as_success"] is True
        and e7["swallowed"]["graph_status"] == "completed"
        and e8["predicate_saw_inner_failure_marker"] is False
        and e8["condition_could_classify_inner_failure"] is False
        and e8["graph_status"] == "completed"
    )
    print("-- deterministic check --")
    print(f"CHECK prose marker reached sink but Graph completed? "
          f"{e7['swallowed']['inner_error_marker_reaches_sink_prompt'] and e7['swallowed']['graph_status'] == 'completed'}")
    print(f"CHECK predicate saw no marker yet Graph completed? "
          f"{not e8['predicate_saw_inner_failure_marker'] and e8['graph_status'] == 'completed'}")
    verdict("H3", ok)
    print("MEANING: an audit node that only writes 'I found an error' as text will still leave the Graph COMPLETED.")


def h4() -> None:
    show("H4", "agent-level exception -> inner Swarm failed -> outer Graph failed + downstream pruned")
    print("-- probe mechanism verbatim (AfterModelCallEvent hook) --")
    print(verbatim(E7SRC, "raise RuntimeError(\"injected agent-level failure\")"))
    print(verbatim(E7SRC, "swarm_agents[\"scout\"].hooks.add_callback(AfterModelCallEvent, crash)"))
    print("-- SDK verbatim source: failed node prunes downstream --")
    print(verbatim(GRAPH, "if node_result.status == Status.FAILED:"))
    print(verbatim(GRAPH, "completed_batch = [node for node in completed_batch if node.execution_status != Status.FAILED]"))
    print("-- E7 agent_raise real evidence fields (verbatim values) --")
    for k in (
        "inner_swarm_status", "graph_status", "execution_order", "failed_nodes",
        "downstream_sink_ran", "graph_raised", "graph_treated_inner_failure_as_success",
    ):
        print(f"E7 agent_raise.{k} = {val(e7['agent_raise'][k])}")
    print("-- control group: swallowed (same inner failure, no agent-level exception) --")
    for k in ("inner_swarm_status", "graph_status", "failed_nodes", "downstream_sink_ran"):
        print(f"E7 swallowed.{k} = {val(e7['swallowed'][k])}")
    ar = e7["agent_raise"]
    ok = (
        ar["inner_swarm_status"] == "failed"
        and ar["graph_status"] == "failed"
        and ar["downstream_sink_ran"] is False
        and ar["failed_nodes"] == 1
        and ar["execution_order"] == ["swarm_src"]
        and e7["swallowed"]["graph_status"] == "completed"
        and e7["swallowed"]["downstream_sink_ran"] is True
    )
    print("-- deterministic check --")
    print(f"CHECK agent_raise inner failed AND graph failed AND sink pruned? {ok}")
    verdict("H4", ok)
    print("MEANING: agent-level exception is the verified channel that makes the Graph SEE the failure.")


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in {"H1", "H2", "H3", "H4"}:
        raise SystemExit("usage: probe_evidence.py H1|H2|H3|H4")
    globals()[sys.argv[1].lower()]()
