"""E4 - the verdict the tool reads decides whether the write commits.

Two fresh agents, same request. Each pauses, then the caller resumes with an
interruptResponse. One answer is 'deny', one is 'approve'. The tool reads the
value returned by tool_context.interrupt() and decides on its own whether to
commit. The model is not the judge: its second turn merely reports the tool's
result. This is the answer to UC11's first follow-up: the deciding evidence
(here, the human answer) does not come from whichever side spoke first in the
conversation.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import emit, make_write_tool, model, reset_state, timeline
from strands import Agent


def run_verdict(answer: str) -> dict:
    reset_state()
    store: list[dict] = []
    track: dict = {}
    a = Agent(model=model(), tools=[make_write_tool(store, track, gate="hitl")])
    first = a("Write a brief titled 'Status Q3'. Call write_brief.")
    iid = first.interrupts[0].id
    second = a([{"interruptResponse": {"interruptId": iid, "response": answer}}])
    return {
        "human_answer": answer,
        "first_stop_reason": first.stop_reason,
        "interrupt_id": iid,
        "second_stop_reason": second.stop_reason,
        "committed": len(store),
        "tool_calls": track.get("tool_calls", 0),
        "denied_count": track.get("denied", 0),
        "tool_reported": str(second)[:240],
        "timeline": timeline(),
    }


def main() -> None:
    record = {
        "claim": "The tool reads the resumed answer and decides; the model only reports the outcome.",
        "deny": run_verdict("deny"),
        "approve": run_verdict("approve"),
    }
    emit("e4-hitl-verdicts", record)
    assert record["deny"]["committed"] == 0, "deny must not commit"
    assert record["approve"]["committed"] == 1, "approve must commit"
    print(json.dumps(record, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
