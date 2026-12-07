"""E4: six addresses read one env-sourced config; one drift is detectable.

Question: is configuration part of the address contract, or part of the agent?
"""

from common import (
    ADDRESSES, address, config_with, default_config, emit, invoke,
    new_track, prompt_for, reset_state, summary,
)


def main() -> None:
    reset_state()
    base = default_config()
    rows = []
    for addr in ADDRESSES:
        cfg = config_with()  # env-sourced, identical for all six addresses
        rows.append({
            "address": addr["id"],
            "config_hash": cfg["config_hash"],
            "model_id": cfg["model_id"],
            "region": cfg["region"],
        })
    drifted = config_with(region="eu-west-1")

    # One real call proves the env-sourced config actually reaches the model.
    track = new_track()
    _, real = invoke(None, prompt_for(address("lambda")), track, "per_request", base)

    record = {
        "claim": (
            "All six addresses resolve to one identical config hash. A single "
            "environment override produces a different hash before any call runs."
        ),
        "model_calls": 1,
        "distinct_config_hashes": sorted({r["config_hash"] for r in rows}),
        "base_config_hash": base["config_hash"],
        "drifted_config_hash": drifted["config_hash"],
        "drift_detected": drifted["config_hash"] != base["config_hash"],
        "real_call": real,
        "rows": rows,
        "note": (
            "The drifted config is compared as a fixture only; it was never "
            "sent to Bedrock, so the article does not claim a eu-west-1 run."
        ),
    }
    emit("e4-config-contract", record)
    summary("e4-config-contract", record)


if __name__ == "__main__":
    main()
