"""E2: three turns of one conversation under two lifetime contracts.

Question: when the same conversation arrives twice, who still holds turn one?
"""

from common import (
    address, emit, invoke, new_track, prompt_for, reset_state, summary,
)

TURNS = 3


def main() -> None:
    reset_state()
    series = []
    for family, addr_id in (("per_request", "lambda"), ("long_lived", "ec2")):
        addr = address(addr_id)
        track = new_track()
        agent = None
        rounds = []
        for turn in range(1, TURNS + 1):
            agent, rec = invoke(agent, prompt_for(addr, turn), track, family)
            rounds.append({"turn": turn, **rec})
        seq = [r["messages_len"] for r in rounds]
        series.append({
            "family": family,
            "representative_address": addr["name"],
            "turns": TURNS,
            "messages_len_sequence": seq,
            "state_visible_to_next_turn": seq[-1] > seq[0],
            "agent_constructed_total": track["agent_constructed"],
            "tool_calls_total": track["tool_calls"],
            "rounds": rounds,
        })
    record = {
        "claim": (
            "A per-request address starts each turn with a fresh conversation; "
            "a long-lived address lets the same object accumulate messages."
        ),
        "model_calls": sum(s["turns"] for s in series),
        "series": series,
    }
    emit("e2-state-carryover", record)
    summary("e2-state-carryover", record)


if __name__ == "__main__":
    main()
