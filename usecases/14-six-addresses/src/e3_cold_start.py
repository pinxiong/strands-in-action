"""E3: eight requests, two lifetime contracts, count the constructions.

Question: what does a cold start actually cost, measured as Agent() calls?
"""

from common import (
    address, emit, invoke, new_track, prompt_for, reset_state, summary,
)

REQUESTS = 8


def main() -> None:
    reset_state()
    series = []
    for family, addr_id in (("per_request", "lambda"), ("long_lived", "ec2")):
        addr = address(addr_id)
        track = new_track()
        agent = None
        rounds = []
        for i in range(1, REQUESTS + 1):
            agent, rec = invoke(agent, prompt_for(addr, i), track, family)
            rounds.append({"request": i, **rec})
        series.append({
            "family": family,
            "representative_address": addr["name"],
            "requests": REQUESTS,
            "agent_constructed_total": track["agent_constructed"],
            "messages_len_first": rounds[0]["messages_len"],
            "messages_len_last": rounds[-1]["messages_len"],
            "tool_calls_total": track["tool_calls"],
            "elapsed_total_s": round(sum(r["elapsed_s"] for r in rounds), 2),
            "rounds": rounds,
        })
    record = {
        "claim": (
            "Construction count, not the address name, is what scales with "
            "request volume under a per-request contract."
        ),
        "model_calls": sum(s["requests"] for s in series),
        "series": series,
    }
    emit("e3-cold-start", record)
    summary("e3-cold-start", record)


if __name__ == "__main__":
    main()
