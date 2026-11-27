"""Shared bench for UC11: a local Graph that calls a remote A2A expert across a process boundary.

The orchestrator (Graph) runs in this process. The write expert runs in
src/remote_server.py, a genuinely separate OS process. The task carries one
quota-limited write. Every crossing of the boundary is observable twice: what
the caller saw on the wire vs what landed on disk. The gap between those two
views is the article.

    per_node_tokens   [1180, 940, 1520]     total 3640
    price_per_1k      0.0008                cost  0.002912

Same brief fixture as UC06-UC10, so the numbers stay comparable.

strands-agents 1.63.0, a2a-sdk 0.3.26, fastapi 0.163.2,
amazon.nova-pro-v1:0 in us-east-1, Python 3.11. Every number in the article
comes out of a run of these helpers. Nothing here is simulated.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from strands import Agent, tool
from strands.hooks import (
    AfterInvocationEvent,
    AfterModelCallEvent,
    BeforeNodeCallEvent,
    AfterNodeCallEvent,
    HookProvider,
)
from strands.models import BedrockModel

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "data" / "brief-input.json"
EVIDENCE = ROOT / "evidence"
STATE = Path(os.environ.get("UC11_STATE_DIR") or "/tmp/uc11-boundary")
RECEIPTS = STATE / "receipts.jsonl"
QUOTA_FILE = STATE / "quota.json"
REMOTE_USAGE = STATE / "remote-usage.jsonl"
LOCAL_LEDGER = STATE / "local-ledger.jsonl"
MODEL_ID = "amazon.nova-pro-v1:0"
REGION = "us-east-1"
HOST = "127.0.0.1"
PORT = int(os.environ.get("UC11_PORT") or 9253)
BASE = f"http://{HOST}:{PORT}"
CARD_PATH = "/.well-known/agent-card.json"
QUOTA_MAX = int(os.environ.get("UC11_QUOTA_MAX") or 3)

# Wall-clock entry/exit of Graph node turns.
NODE_TURNS: list[dict] = []


def model() -> BedrockModel:
    return BedrockModel(model_id=MODEL_ID, region_name=REGION)


def fixture() -> dict:
    return json.loads(FIXTURE.read_text())


# --------------------------------------------------------------------------
# Authoritative disk state — the ground truth, independent of any reply.
# --------------------------------------------------------------------------

def reset_state() -> None:
    STATE.mkdir(parents=True, exist_ok=True)
    RECEIPTS.write_text("", encoding="utf-8")
    REMOTE_USAGE.write_text("", encoding="utf-8")
    LOCAL_LEDGER.write_text("", encoding="utf-8")
    QUOTA_FILE.write_text(json.dumps({"used": 0, "max": QUOTA_MAX}), encoding="utf-8")


def receipts() -> list[dict]:
    if not RECEIPTS.exists():
        return []
    return [json.loads(line) for line in RECEIPTS.read_text().splitlines() if line.strip()]


def remote_usage() -> list[dict]:
    if not REMOTE_USAGE.exists():
        return []
    return [json.loads(line) for line in REMOTE_USAGE.read_text().splitlines() if line.strip()]


def local_ledger() -> list[dict]:
    if not LOCAL_LEDGER.exists():
        return []
    return [json.loads(line) for line in LOCAL_LEDGER.read_text().splitlines() if line.strip()]


def quota_state() -> dict:
    if not QUOTA_FILE.exists():
        return {"used": 0, "max": QUOTA_MAX}
    return json.loads(QUOTA_FILE.read_text())


def consume_quota() -> bool:
    """One write = one quota unit. Duplicate keys do not consume. Returns False when exhausted."""
    state = quota_state()
    if state["used"] >= state["max"]:
        return False
    state["used"] += 1
    QUOTA_FILE.write_text(json.dumps(state), encoding="utf-8")
    return True


def disk_truth() -> dict:
    """What actually landed on disk — read directly, bypassing every reply channel."""
    return {"receipts": receipts(), "quota": quota_state(), "remote_usage": remote_usage()}


# --------------------------------------------------------------------------
# Remote-side tools. These run inside the remote_server.py process only.
# --------------------------------------------------------------------------

@tool
def save_quota_draft(text: str, key: str) -> str:
    """Save a finished brief under an idempotency key. Costs one quota unit unless the key exists.

    Args:
        text: The finished brief.
        key: Caller-supplied idempotency key for this write.
    """
    existing = [r for r in receipts() if r["key"] == key]
    if existing:
        return json.dumps({"receipt": existing[0]["receipt"], "duplicate": True, "quota": quota_state()})
    if not consume_quota():
        raise RuntimeError(f"quota exhausted: {quota_state()['used']}/{quota_state()['max']} writes used")
    receipt = f"R-{len(receipts()) + 1:03d}"
    with RECEIPTS.open("a", encoding="utf-8") as handle:
        handle.write(
            json.dumps(
                {
                    "receipt": receipt,
                    "key": key,
                    "words": len(text.split()),
                    "text": text[:300],
                    "pid": os.getpid(),
                    "t": round(time.time(), 3),
                    "phase": "saved",
                }
            )
            + "\n"
        )
    return json.dumps({"receipt": receipt, "duplicate": False, "quota": quota_state()})


@tool
def slow_save(text: str, key: str, seconds: int = 6) -> str:
    """Write the receipt first, then sleep before replying. Separates the write from the reply.

    Args:
        text: The finished brief.
        key: Caller-supplied idempotency key for this write.
        seconds: How long to block after the write before returning.
    """
    existing = [r for r in receipts() if r["key"] == key]
    if existing:
        receipt, duplicate = existing[0]["receipt"], True
    else:
        if not consume_quota():
            raise RuntimeError(f"quota exhausted: {quota_state()['used']}/{quota_state()['max']} writes used")
        receipt, duplicate = f"R-{len(receipts()) + 1:03d}", False
        with RECEIPTS.open("a", encoding="utf-8") as handle:
            handle.write(
                json.dumps(
                    {
                        "receipt": receipt,
                        "key": key,
                        "words": len(text.split()),
                        "pid": os.getpid(),
                        "t": round(time.time(), 3),
                        "phase": "written_before_reply",
                    }
                )
                + "\n"
            )
    time.sleep(seconds)
    return json.dumps({"receipt": receipt, "duplicate": duplicate, "quota": quota_state()})


@tool
def quota_status() -> str:
    """Report how much write quota remains and every receipt on disk. This is a readback."""
    return json.dumps({"quota": quota_state(), "receipts": receipts()})


# --------------------------------------------------------------------------
# Local-side tools. These run inside the caller process (in-process baseline).
# --------------------------------------------------------------------------

@tool
def read_brief_input() -> str:
    """Read the fixed brief input: topic, raw points and the per-node token counts."""
    return FIXTURE.read_text()


@tool
def sum_tokens(counts: list[int]) -> str:
    """Add the per-node token counts and price the total.

    Args:
        counts: Token counts, one per node.
    """
    data = fixture()
    total = sum(counts)
    cost = round(total / 1000 * data["price_per_1k_tokens"], 6)
    return json.dumps({"total": total, "cost_usd": cost})


@tool
def save_local(text: str) -> str:
    """Save the final brief locally, in this process. No quota, no boundary.

    Args:
        text: The finished brief.
    """
    entry = {"tool": "save_local", "t": round(time.time(), 3), "words": len(text.split()), "text": text[:300]}
    with LOCAL_LEDGER.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry) + "\n")
    return f"saved {entry['words']} words locally"


def make_consult_tool(endpoint: str | None = None, timeout: int = 90):
    """Build the bridge tool a Graph node uses to reach the remote expert."""

    @tool
    def consult_remote_writer(task: str) -> str:
        """Send one task to the remote write expert and return everything the caller can see.

        Args:
            task: The instruction for the remote expert, e.g. "Call save_quota_draft with ..." .
        """
        return json.dumps(call_remote(task, timeout=timeout, endpoint=endpoint), default=str)

    return consult_remote_writer


# --------------------------------------------------------------------------
# The wire. call_remote is the ONLY path from caller to remote. Its return
# value is exactly what the caller can know; disk_truth() is what is real.
# --------------------------------------------------------------------------

def call_remote(instruction: str, timeout: int = 90, endpoint: str | None = None) -> dict:
    """Send one instruction to the remote expert. Returns the caller's complete view."""
    from strands.agent.a2a_agent import A2AAgent

    client = A2AAgent(endpoint=endpoint or BASE, timeout=timeout)
    started = time.time()
    try:
        result = client(instruction)
        return {
            "outcome": "returned",
            "elapsed_s": round(time.time() - started, 2),
            "visible": agent_result_summary(result),
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "outcome": "exception",
            "elapsed_s": round(time.time() - started, 2),
            "exception": f"{type(exc).__name__}: {exc}",
        }


def readback(endpoint: str | None = None, timeout: int = 30) -> dict:
    """Ask the remote, through the wire, to report its own quota and receipts."""
    return call_remote("Call quota_status exactly once and report the result verbatim.", timeout=timeout, endpoint=endpoint)


# --------------------------------------------------------------------------
# Remote server process management (same pattern as UC09).
# --------------------------------------------------------------------------

class UsageRecorder(HookProvider):
    """Write the remote agent's real token usage to disk from inside the server process."""

    def register_hooks(self, registry, **kwargs) -> None:  # noqa: ANN001, ANN003
        registry.add_callback(AfterInvocationEvent, self.record)

    def record(self, event) -> None:  # noqa: ANN001
        agent = getattr(event, "agent", None)
        metrics = getattr(agent, "event_loop_metrics", None)
        with REMOTE_USAGE.open("a", encoding="utf-8") as handle:
            handle.write(
                json.dumps(
                    {
                        "pid": os.getpid(),
                        "accumulated_usage": json.loads(
                            json.dumps(getattr(metrics, "accumulated_usage", None), default=str)
                        ),
                        "cycle_count": getattr(metrics, "cycle_count", None),
                    },
                    default=str,
                )
                + "\n"
            )


def remote_agent(mode: str) -> Agent:
    """Build the remote write expert. UC11_REMOTE_MODE picks its tool set."""
    tools = [save_quota_draft, quota_status]
    if mode == "slow":
        tools = [slow_save, quota_status]
    return Agent(
        model=model(),
        tools=tools,
        name="remote-writer",
        description="Applies one quota-limited write and returns its receipt.",
        system_prompt=(
            "You execute one deterministic step. Call the named tool exactly once "
            "and report its result verbatim. Do not add commentary."
        ),
        hooks=[UsageRecorder()],
        callback_handler=None,
    )


def start_server(mode: str, port: int = PORT, quota_max: int | None = None) -> subprocess.Popen:
    """Start the remote expert in a genuinely separate OS process."""
    STATE.mkdir(parents=True, exist_ok=True)
    if quota_max is not None:
        QUOTA_FILE.write_text(json.dumps({"used": 0, "max": quota_max}), encoding="utf-8")
    env = os.environ.copy()
    env["UC11_REMOTE_MODE"] = mode
    env["UC11_PORT"] = str(port)
    env["UC11_STATE_DIR"] = str(STATE)
    env["UC11_QUOTA_MAX"] = str(quota_max if quota_max is not None else QUOTA_MAX)
    log = STATE / f"server-{mode}-{port}.log"
    handle = log.open("w", encoding="utf-8")
    proc = subprocess.Popen(
        [sys.executable, str(ROOT / "src" / "remote_server.py")],
        env=env,
        stdout=handle,
        stderr=subprocess.STDOUT,
    )
    wait_ready(port, proc)
    return proc


def wait_ready(port: int, proc: subprocess.Popen, timeout: float = 60.0) -> None:
    deadline = time.time() + timeout
    url = f"http://{HOST}:{port}{CARD_PATH}"
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"remote server exited early with {proc.returncode}; see {STATE}/server-*.log")
        try:
            with urllib.request.urlopen(url, timeout=1.0) as response:
                if response.status == 200:
                    return
        except Exception:  # noqa: BLE001 - port not listening yet
            time.sleep(0.2)
    raise TimeoutError(f"remote agent card did not appear at {url} within {timeout}s")


def stop_server(proc: subprocess.Popen) -> None:
    proc.terminate()
    try:
        proc.wait(timeout=6)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=3)


# --------------------------------------------------------------------------
# Graph helpers for the local-vs-mixed comparison.
# --------------------------------------------------------------------------

class NodeRecorder(HookProvider):
    """Wall-clock start and stop of every Graph node turn."""

    def register_hooks(self, registry, **kwargs) -> None:  # noqa: ANN001
        registry.add_callback(BeforeNodeCallEvent, self._before)
        registry.add_callback(AfterNodeCallEvent, self._after)

    def _before(self, event) -> None:  # noqa: ANN001
        NODE_TURNS.append({"node": event.node_id, "start": time.time()})

    def _after(self, event) -> None:  # noqa: ANN001
        for turn in reversed(NODE_TURNS):
            if turn["node"] == event.node_id and "stop" not in turn:
                turn["stop"] = time.time()
                break


class ModelCalls(HookProvider):
    """Count how many times one agent called the model."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.calls = 0

    def register_hooks(self, registry, **kwargs) -> None:  # noqa: ANN001
        registry.add_callback(AfterModelCallEvent, self._on_call)

    def _on_call(self, event) -> None:  # noqa: ANN001
        self.calls += 1


TASK = (
    "Produce the brief described in data/brief-input.json. "
    "Research first, then compute the totals, then write the brief."
)

ROLE_INSTRUCTIONS = {
    "researcher": (
        "You are the researcher. Call read_brief_input exactly once. "
        "Then state the three points in one short sentence. "
        "Do not call any other tool and do not write a brief."
    ),
    "calculator": (
        "You are the calculator. Call sum_tokens with the per-node token counts "
        "[1180, 940, 1520]. Then report the total and the cost in one short sentence. "
        "Do not call any other tool."
    ),
    "writer_local": (
        "You are the writer. Call save_local with a brief of at most 40 words that "
        "states: three nodes cost 3640 tokens in total, 0.002912 USD. Then stop."
    ),
    "writer_remote": (
        "You are the writer. The write expert is remote. Call consult_remote_writer "
        "exactly once with the task: \"Call save_quota_draft with text 'Brief: three "
        "nodes cost 3640 tokens in total, 0.002912 USD.' and key 'uc11-e1'\". "
        "Then report the tool result verbatim."
    ),
}


def _build_graph(agents: dict[str, Agent]):
    from strands.multiagent.graph import GraphBuilder

    gb = GraphBuilder()
    gb.add_node(agents["researcher"], "researcher")
    gb.add_node(agents["calculator"], "calculator")
    gb.add_node(agents["writer"], "writer")
    gb.add_edge("researcher", "calculator")
    gb.add_edge("calculator", "writer")
    gb.set_entry_point("researcher")
    gb.set_max_node_executions(10)
    gb.set_hook_providers([NodeRecorder()])
    return gb.build()


def build_local_graph() -> tuple:
    """All three roles in this process. The in-process baseline."""
    NODE_TURNS.clear()
    counters = {}
    agents = {}
    for name, tools in (
        ("researcher", [read_brief_input]),
        ("calculator", [sum_tokens]),
        ("writer", [save_local]),
    ):
        counter = ModelCalls(name)
        counters[name] = counter
        agents[name] = Agent(
            model=model(),
            tools=tools,
            system_prompt=ROLE_INSTRUCTIONS[f"{name}_local"] if name == "writer" else ROLE_INSTRUCTIONS[name],
            name=name,
            hooks=[counter],
            callback_handler=None,
        )
    return _build_graph(agents), counters


def build_mixed_graph(endpoint: str | None = None, timeout: int = 90) -> tuple:
    """researcher and calculator local, writer across the boundary."""
    NODE_TURNS.clear()
    counters = {}
    agents = {}
    for name, tools in (
        ("researcher", [read_brief_input]),
        ("calculator", [sum_tokens]),
        ("writer", [make_consult_tool(endpoint=endpoint, timeout=timeout)]),
    ):
        counter = ModelCalls(name)
        counters[name] = counter
        agents[name] = Agent(
            model=model(),
            tools=tools,
            system_prompt=ROLE_INSTRUCTIONS["writer_remote"] if name == "writer" else ROLE_INSTRUCTIONS[name],
            name=name,
            hooks=[counter],
            callback_handler=None,
        )
    return _build_graph(agents), counters


# --------------------------------------------------------------------------
# Small readers.
# --------------------------------------------------------------------------

def agent_result_summary(result) -> dict:
    """Everything the caller can see after one A2A call, flattened."""
    message = result.message
    content = message.get("content", []) if isinstance(message, dict) else []
    return {
        "stop_reason": getattr(result, "stop_reason", None),
        "text": "\n".join(
            block.get("text", "") for block in content if isinstance(block, dict) and "text" in block
        ),
        "metrics": json.loads(json.dumps(getattr(result, "metrics", None), default=str)),
    }


def usage_of(node_result) -> dict:
    u = getattr(node_result, "accumulated_usage", {}) or {}
    return {
        "inputTokens": u.get("inputTokens", 0),
        "outputTokens": u.get("outputTokens", 0),
        "totalTokens": u.get("totalTokens", 0),
    }


def base(mode: str, port: int | None = None) -> dict:
    return {
        "verified_on": "2026-11-26",
        "sdk": "strands-agents 1.63.0 / a2a-sdk 0.3.26 / fastapi 0.163.2",
        "model": "amazon.nova-pro-v1:0 (us-east-1)",
        "python": "3.11",
        "mode": mode,
        "endpoint": f"http://{HOST}:{port if port is not None else PORT}",
        "caller_pid": os.getpid(),
    }


# --------------------------------------------------------------------------
# Evidence writer (same style as UC09/UC10).
# --------------------------------------------------------------------------

def emit(name: str, record: dict) -> None:
    """Write one run's raw fields to evidence/ and echo a readable stdout line."""
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / f"{name}.json").write_text(
        json.dumps(record, indent=2, default=str), encoding="utf-8"
    )
    lines: list[str] = []

    def walk(prefix: str, value) -> None:  # noqa: ANN001
        if isinstance(value, dict):
            for key, item in value.items():
                walk(f"{prefix}.{key}" if prefix else key, item)
        elif isinstance(value, list):
            lines.append(f"{prefix} = {json.dumps(value, default=str)}")
        else:
            lines.append(f"{prefix} = {value}")

    walk("", record)
    text = "\n".join(lines) + "\n"
    (EVIDENCE / f"{name}.txt").write_text(text, encoding="utf-8")
    print(text, end="")
