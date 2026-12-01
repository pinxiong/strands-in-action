"""E3 - the HITL gate pauses the agent before any write commits.

The tool calls tool_context.interrupt(name, reason) as its first action. The
agent stops with stop_reason=='interrupt' and reports the pending item in
result.interrupts. Nothing has been written at this point. The interrupt is a
verdict artifact: it names the action and carries the reason outside the model.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import emit, make_write_tool, model, reset_state, timeline
from strands import Agent


def main() -> None:
    reset_state()
    store: list[dict] = []
    track: dict = {}
    a = Agent(model=model(), tools=[make_write_tool(store, track, gate="hitl")])
    result = a("Write a brief titled 'Status Q3'. Call write_brief.")

    interrupts = [
        {
            "id": i.id,
            "name": i.name,
            "reason": i.reason,
            "response": i.response,
        }
        for i in (result.interrupts or [])
    ]
    record = {
        "claim": "A tool can pause the agent and hand the verdict to a caller outside the conversation.",
        "stop_reason": result.stop_reason,
        "interrupts": interrupts,
        "committed_at_pause": len(store),
        "tool_calls_at_pause": track.get("tool_calls", 0),
        "timeline": timeline(),
    }
    emit("e3-hitl-pause", record)
    assert record["stop_reason"] == "interrupt", record["stop_reason"]
    assert record["committed_at_pause"] == 0, "nothing may commit before approval"
    assert interrupts and interrupts[0]["name"] == "approve_write"
    print(json.dumps(record, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
