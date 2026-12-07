"""Shared bench for UC14: one agent definition, six deployment addresses.

Strands is a library, not a platform. The SDK does not know where the process
runs. What differs between the six official deployment targets is the
invocation contract: who constructs the Agent, how long that object lives,
where conversation state goes, and what a timeout can reach.

The entrypoints below reproduce those contracts locally against real Bedrock
calls. This bench did NOT deploy to six AWS services; the article states that
boundary explicitly. Every number in the article comes from evidence/ written
by these scripts or from a labelled fixture.

strands-agents 1.63.0, amazon.nova-pro-v1:0 in us-east-1, Python 3.11.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

from strands import Agent, tool
from strands.models import BedrockModel

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / "evidence"
STATE = Path(os.environ.get("UC14_STATE_DIR") or "/tmp/uc14-six-addresses")
MODEL_ID = os.environ.get("UC14_MODEL_ID", "amazon.nova-pro-v1:0")
REGION = os.environ.get("UC14_REGION", "us-east-1")
SYSTEM = os.environ.get(
    "UC14_SYSTEM",
    "You are a deployment probe. For EVERY request you MUST call the record "
    "tool exactly once with the address name from the request. Do not make "
    "any other tool call. After the tool returns, reply with one short sentence.",
)

# Official positioning, verbatim, from
# https://strandsagents.com/docs/user-guide/sdk/deploy/operating-agents-in-production/
# The last three columns are the invocation contract each address imposes on
# the same library code. They are a mapping used by this bench, not a claim
# that the services themselves were deployed.
ADDRESSES = [
    {
        "id": "agentcore",
        "name": "Bedrock AgentCore",
        "lifetime": "per_request",
        "state": "external",
        "streaming": True,
        "official": "A secure, serverless runtime for deploying and scaling dynamic AI agents and tools",
    },
    {
        "id": "lambda",
        "name": "AWS Lambda",
        "lifetime": "per_request",
        "state": "none",
        "streaming": False,
        "official": "Serverless option for short-lived agent interactions and batch processing",
    },
    {
        "id": "fargate",
        "name": "AWS Fargate",
        "lifetime": "long_lived",
        "state": "in_process",
        "streaming": True,
        "official": "Containerized deployment with streaming support, ideal for interactive applications",
    },
    {
        "id": "app_runner",
        "name": "AWS App Runner",
        "lifetime": "long_lived",
        "state": "in_process",
        "streaming": True,
        "official": "Containerized + streaming + automated deployment, scaling, load balancing",
    },
    {
        "id": "eks",
        "name": "Amazon EKS",
        "lifetime": "long_lived",
        "state": "in_process",
        "streaming": True,
        "official": "Containerized + streaming, ideal for interactive / high-concurrency",
    },
    {
        "id": "ec2",
        "name": "Amazon EC2",
        "lifetime": "long_lived",
        "state": "in_process",
        "streaming": True,
        "official": "Maximum control and flexibility for high-volume or specialized infrastructure",
    },
]


def address(addr_id: str) -> dict:
    return next(a for a in ADDRESSES if a["id"] == addr_id)


def reset_state() -> None:
    STATE.mkdir(parents=True, exist_ok=True)
    (STATE / "ledger.jsonl").write_text("", encoding="utf-8")


def emit(name: str, record: dict) -> None:
    """Write one JSON and one text evidence file, as the rest of the series does."""
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(record, indent=2, ensure_ascii=False) + "\n"
    (EVIDENCE / f"{name}.json").write_text(payload, encoding="utf-8")
    (EVIDENCE / f"{name}.txt").write_text(payload, encoding="utf-8")


def default_config() -> dict:
    cfg = {"model_id": MODEL_ID, "region": REGION, "system": SYSTEM}
    digest = hashlib.sha256(
        json.dumps(cfg, sort_keys=True).encode("utf-8")
    ).hexdigest()[:12]
    return {**cfg, "config_hash": digest}


def config_with(**overrides) -> dict:
    cfg = {"model_id": MODEL_ID, "region": REGION, "system": SYSTEM}
    cfg.update(overrides)
    digest = hashlib.sha256(
        json.dumps(cfg, sort_keys=True).encode("utf-8")
    ).hexdigest()[:12]
    return {**cfg, "config_hash": digest}


def make_record_tool(track: dict):
    @tool
    def record(address_name: str) -> str:
        """Record that one invocation reached this address.

        Args:
            address_name: The deployment address handling this request.
        """
        track["tool_calls"] += 1
        entry = {"address": address_name, "at": round(time.time(), 3)}
        track["ledger"].append(entry)
        with (STATE / "ledger.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry) + "\n")
        return f"RECORDED at {address_name}"

    return record


def new_track() -> dict:
    return {
        "agent_constructed": 0,
        "tool_calls": 0,
        "ledger": [],
        "invocations": 0,
    }


def build_agent(track: dict, config: dict | None = None) -> Agent:
    cfg = config or default_config()
    track["agent_constructed"] += 1
    return Agent(
        model=BedrockModel(model_id=cfg["model_id"], region_name=cfg["region"]),
        system_prompt=cfg["system"],
        tools=[make_record_tool(track)],
    )


def messages_len(agent: Agent) -> int:
    try:
        return len(agent.messages)
    except Exception:
        return -1


def invoke(agent, prompt: str, track: dict, lifetime: str, config=None):
    """One real Bedrock agent call under one invocation contract.

    per_request constructs a fresh Agent for every request. long_lived keeps
    the object and lets conversation state accumulate inside it.
    """
    if lifetime == "per_request" or agent is None:
        agent = build_agent(track, config)
    track["invocations"] += 1
    started = time.time()
    result = agent(prompt)
    elapsed = round(time.time() - started, 2)
    return agent, {
        "invocation": track["invocations"],
        "tool_calls": track["tool_calls"],
        "agent_constructed": track["agent_constructed"],
        "messages_len": messages_len(agent),
        "stop_reason": getattr(result, "stop_reason", None),
        "model_text": str(result)[:160],
        "elapsed_s": elapsed,
    }


def prompt_for(addr: dict, turn: int = 1) -> str:
    return (
        f"Turn {turn}. Call the record tool once with address_name set exactly "
        f"to '{addr['name']}'. Then answer in one short sentence."
    )


def summary(name: str, record: dict) -> None:
    print(f"[{name}] " + json.dumps(
        {k: v for k, v in record.items() if k not in ("rows", "series", "matrix")},
        ensure_ascii=False,
    )[:600])
