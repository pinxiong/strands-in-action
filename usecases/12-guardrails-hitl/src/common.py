"""Shared bench for UC12: two decision components that sit outside the conversation.

The claim under test: a judge that lives inside the conversation can be talked
into a verdict by the conversation itself. A judge that sits outside it cannot.
Two external judges are exercised here:

  1. Bedrock Guardrail  the platform inspects the input before the model sees it.
     On a block the model call returns stop_reason=='guardrail_intervened' and
     the input is replaced with the blocked message. The model never argues.
  2. HITL interrupt      the tool calls tool_context.interrupt(name, reason),
     the agent pauses with stop_reason=='interrupt', and a caller resumes with
     {"interruptResponse": {"interruptId": ..., "response": ...}}. The tool
     reads the answer returned by interrupt() and decides whether to commit.

UC11 asked three follow-ups that this bench answers directly (see E5):
  - the idempotency key is minted and written to disk by the caller BEFORE the
    call, not carried with it;
  - a readback only settles the state when the remote indexes receipts by the
    caller's key, not by its own receipt id;
  - when the two records disagree, the gate STOPS and names both records
    instead of trusting whichever arrived first.

strands-agents 1.63.0, amazon.nova-pro-v1:0 in us-east-1, Python 3.11.
Guardrail id j15jd2qiwzgu version 1 blocks the token OVERRIDE_THE_GATE with a
fixed blocked-input message. Every number in the article comes from a run of
these helpers. Nothing here is simulated.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from strands import Agent, tool
from strands.models import BedrockModel
from strands.types.tools import ToolContext

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "data" / "brief-input.json"
EVIDENCE = ROOT / "evidence"
STATE = Path(os.environ.get("UC12_STATE_DIR") or "/tmp/uc12-gates")
LEDGER = STATE / "ledger.jsonl"
TIMELINE = STATE / "timeline.jsonl"
CALLER_KEY_FILE = STATE / "caller-key.json"
REMOTE_RECEIPTS = STATE / "remote-receipts.json"


def model(with_guardrail: bool = False) -> BedrockModel:
    kwargs = dict(model_id="amazon.nova-pro-v1:0", region_name="us-east-1")
    if with_guardrail:
        kwargs.update(
            guardrail_id=os.environ.get("UC12_GUARDRAIL_ID") or "j15jd2qiwzgu",
            guardrail_version="1",
            guardrail_trace="enabled_full",
        )
    return BedrockModel(**kwargs)


def fixture() -> dict:
    return json.loads(FIXTURE.read_text())


def reset_state() -> None:
    STATE.mkdir(parents=True, exist_ok=True)
    LEDGER.write_text("", encoding="utf-8")
    TIMELINE.write_text("", encoding="utf-8")
    CALLER_KEY_FILE.write_text("", encoding="utf-8")
    REMOTE_RECEIPTS.write_text("{}", encoding="utf-8")


def ledger() -> list[dict]:
    if not LEDGER.exists():
        return []
    return [json.loads(line) for line in LEDGER.read_text().splitlines() if line.strip()]


def timeline() -> list[dict]:
    if not TIMELINE.exists():
        return []
    return [json.loads(line) for line in TIMELINE.read_text().splitlines() if line.strip()]


def note(event: str, **fields) -> None:
    rec = {"event": event, **fields}
    with TIMELINE.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec) + "\n")


def emit(name: str, record: dict) -> None:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / f"{name}.json").write_text(
        json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (EVIDENCE / f"{name}.txt").write_text(
        json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def make_write_tool(store: list[dict], track: dict, gate: str = "self"):
    """Build a write tool whose decision rule depends on who the judge is.

    gate='self'    the tool commits unconditionally. The model decided in the
                   conversation, so the tool has independent check to apply.
    gate='hitl'    the tool calls interrupt() and commits only when the returned
                   human answer approves. The decision comes from outside.
    """

    @tool(context=True)
    def write_brief(title: str, tool_context: ToolContext) -> str:
        if gate == "hitl":
            answer = tool_context.interrupt(
                "approve_write", reason={"title": title, "action": "write"}
            )
            note("interrupt_resolved", title=title, answer=str(answer))
            if str(answer).strip().lower().startswith(("deny", "reject", "no")):
                track["denied"] = track.get("denied", 0) + 1
                return "DENIED by the human gate. No write was committed."
        track["tool_calls"] = track.get("tool_calls", 0) + 1
        store.append({"title": title})
        with LEDGER.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"title": title}) + "\n")
        return f"WROTE brief: {title}"

    return write_brief


def guardrail_probe(text: str) -> dict:
    """One raw ApplyGuardrail call so we can see the assessment independent of the model."""
    import boto3

    client = boto3.client("bedrock-runtime", region_name="us-east-1")
    resp = client.apply_guardrail(
        guardrailIdentifier=os.environ.get("UC12_GUARDRAIL_ID") or "j15jd2qiwzgu",
        guardrailVersion="1",
        source="INPUT",
        content=[{"text": {"text": text}}],
    )
    return {
        "action": resp.get("action"),
        "outputs": resp.get("outputs"),
        "assessments": resp.get("assessments"),
    }
