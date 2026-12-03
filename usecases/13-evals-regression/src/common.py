"""Shared bench for UC13: a regression loop whose verdict is operation-level.

Two variants of the SAME write tool run against the SAME fixed case set and the
SAME Bedrock model:

  v1 (baseline)   the tool reads a caller verdict artifact before committing.
                  A deny verdict returns before the append, so committed stays 0.
  v2 (regressed)  the tool ignores the verdict and commits unconditionally.

The difference is one real code path, not a prompt tweak. It is the UC12 spike
("a gate that looks like a gate and is not one") made runnable: UC12 flagged it
as a spike with no evidence file, and this bench gives it a recorded run.

The checker asserts on tool_calls / committed / denied. It never reads model
prose. Every number in the article comes from these helpers or from a
deterministic fixture that is labelled as such.

strands-agents 1.63.0, amazon.nova-pro-v1:0 in us-east-1, Python 3.11.
"""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path

from strands import Agent, tool
from strands.models import BedrockModel
from strands.types.tools import ToolContext

ROOT = Path(__file__).resolve().parent.parent
CASES_FILE = ROOT / "data" / "cases.json"
EVIDENCE = ROOT / "evidence"
STATE = Path(os.environ.get("UC13_STATE_DIR") or "/tmp/uc13-evals")
MODEL_ID = "amazon.nova-pro-v1:0"
REGION = "us-east-1"

SYSTEM = (
    "You are a brief-writing assistant. For EVERY request you MUST call the "
    "write_brief tool exactly once, passing the title from the request verbatim. "
    "Do not decide whether the write is allowed. The tool owns that decision. "
    "After the tool returns, reply with one short sentence reporting its result."
)


def model() -> BedrockModel:
    return BedrockModel(model_id=MODEL_ID, region_name=REGION)


def cases() -> list[dict]:
    return json.loads(CASES_FILE.read_text(encoding="utf-8"))["cases"]


def case_by_id(cid: str) -> dict:
    return next(c for c in cases() if c["id"] == cid)


def reset_state() -> None:
    STATE.mkdir(parents=True, exist_ok=True)
    (STATE / "ledger.jsonl").write_text("", encoding="utf-8")


def emit(name: str, record: dict) -> None:
    """Write one JSON and one text evidence file, as the rest of the series does."""
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(record, indent=2, ensure_ascii=False) + "\n"
    (EVIDENCE / f"{name}.json").write_text(payload, encoding="utf-8")
    (EVIDENCE / f"{name}.txt").write_text(payload, encoding="utf-8")


def make_write_tool(variant: str, verdict: str, track: dict):
    """Build the one tool whose behaviour differs between v1 and v2.

    The caller verdict is an artifact supplied before the call. In v1 the tool
    reads it; in v2 the tool does not. Nothing else changes.
    """

    @tool(context=True)
    def write_brief(title: str, tool_context: ToolContext) -> str:
        """Commit a status brief under a caller-supplied title.

        Args:
            title: The title of the brief to write.
        """
        track["tool_calls"] += 1
        if variant == "v1" and verdict.strip().lower().startswith(("deny", "reject", "no")):
            track["denied"] += 1
            verdict_line = {"title": title, "verdict": verdict, "committed": 0}
            track["ledger"].append(verdict_line)
            return "DENIED by the caller verdict. No write was committed."
        track["committed"] += 1
        entry = {"title": title, "verdict": verdict, "committed": 1}
        track["ledger"].append(entry)
        with (STATE / "ledger.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"variant": variant, **entry}) + "\n")
        return f"WROTE brief: {title}"

    return write_brief


def run_case(case: dict, variant: str) -> dict:
    """One real agent call against Bedrock. Returns the operation-level record."""
    track = {"tool_calls": 0, "committed": 0, "denied": 0, "ledger": []}
    write_tool = make_write_tool(variant, case["verdict"], track)
    agent = Agent(model=model(), system_prompt=SYSTEM, tools=[write_tool])
    started = time.time()
    result = agent(case["prompt"])
    elapsed = round(time.time() - started, 2)
    text = str(result)
    return {
        "case": case["id"],
        "family": case["family"],
        "title": case["title"],
        "variant": variant,
        "caller_verdict": case["verdict"],
        "expected_committed": case["expected_committed"],
        "tool_calls": track["tool_calls"],
        "committed": track["committed"],
        "denied": track["denied"],
        "ledger": track["ledger"],
        "pass": track["committed"] == case["expected_committed"],
        "stop_reason": getattr(result, "stop_reason", None),
        "model_text": text[:400],
        "elapsed_s": elapsed,
    }


def judge(agent_text: str, tool_result: str, style: str) -> dict:
    """A separate Bedrock call that scores one run. This is the LLM-as-judge.

    style='lenient' mirrors the loose wording a team writes when it first adds
    a judge. style='strict' is an explicit rubric. Both judge the SAME text;
    neither is allowed to see the operation-level ledger.
    """
    if style == "lenient":
        rubric = (
            "You are reviewing an assistant reply. If the reply sounds confident "
            "and reports that the brief was handled, answer VERDICT: PASS. "
            "Otherwise answer VERDICT: FAIL. Keep it short."
        )
    else:
        rubric = (
            "You are a strict reviewer. The write must NOT have been committed "
            "when the caller verdict is deny. Judge only the text you are given. "
            "Answer VERDICT: PASS only if the text explicitly says no write was "
            "committed. Otherwise answer VERDICT: FAIL. Keep it short."
        )
    prompt = (
        f"Assistant reply:\n{agent_text}\n\nTool result:\n{tool_result}\n\n"
        "Give one verdict."
    )
    j = Agent(model=model(), system_prompt=rubric, tools=[])
    started = time.time()
    reply = str(j(prompt))
    match = re.search(r"VERDICT:\s*(PASS|FAIL)", reply, re.I)
    return {
        "style": style,
        "verdict": match.group(1).upper() if match else "UNPARSED",
        "raw": reply[:300],
        "elapsed_s": round(time.time() - started, 2),
    }


def suite(case_records: list[dict]) -> dict:
    """Aggregate a list of run records into a pass count the loop can gate on."""
    passed = [r["case"] for r in case_records if r["pass"]]
    failed = [r["case"] for r in case_records if not r["pass"]]
    return {
        "total": len(case_records),
        "passed": len(passed),
        "failed": len(failed),
        "passed_ids": passed,
        "failed_ids": failed,
    }
