"""E1: one agent definition, six addresses, one fixed input.

Question: does changing the address change the decision the agent makes?
"""

from common import ADDRESSES, emit, invoke, new_track, prompt_for, reset_state, summary


def main() -> None:
    reset_state()
    rows = []
    for addr in ADDRESSES:
        track = new_track()
        agent, rec = invoke(None, prompt_for(addr), track, addr["lifetime"])
        rows.append({
            "address": addr["id"],
            "name": addr["name"],
            "lifetime": addr["lifetime"],
            "state": addr["state"],
            "streaming": addr["streaming"],
            **rec,
        })
    record = {
        "claim": (
            "On a single request the six addresses are indistinguishable: one "
            "tool call, end_turn, four messages and one Agent construction each. "
            "The difference only appears when the conversation repeats."
        ),
        "model_calls": len(rows),
        "distinct_tool_call_counts": sorted({r["tool_calls"] for r in rows}),
        "distinct_stop_reasons": sorted({str(r["stop_reason"]) for r in rows}),
        "distinct_agent_constructed": sorted({r["agent_constructed"] for r in rows}),
        "distinct_messages_len": sorted({r["messages_len"] for r in rows}),
        "rows": rows,
    }
    emit("e1-same-agent", record)
    summary("e1-same-agent", record)


if __name__ == "__main__":
    main()
