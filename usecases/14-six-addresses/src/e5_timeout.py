"""E5: one real slow tool call plus a labelled contract fixture.

Question: after a request times out, is the conversation still reachable?
"""

import json
import time

from strands import Agent, tool
from strands.models import BedrockModel

from common import (
    MODEL_ID, REGION, SYSTEM, emit, messages_len, reset_state, summary,
)


def make_slow_tool(track: dict):
    @tool
    def slow_probe(label: str) -> str:
        """Stand in for a slow side effect that a request timeout can interrupt.

        Args:
            label: A short name for the side effect.
        """
        time.sleep(1.0)
        track["tool_calls"] += 1
        return f"slow side effect finished for {label}"

    return slow_probe


def main() -> None:
    reset_state()
    track = {"tool_calls": 0}
    agent = Agent(
        model=BedrockModel(model_id=MODEL_ID, region_name=REGION),
        system_prompt=SYSTEM,
        tools=[make_slow_tool(track)],
    )
    started = time.time()
    result = agent(
        "Call the slow_probe tool once with label set to 'timeout-probe'. "
        "Then answer in one short sentence."
    )
    real = {
        "tool_calls": track["tool_calls"],
        "stop_reason": getattr(result, "stop_reason", None),
        "messages_len": messages_len(agent),
        "elapsed_s": round(time.time() - started, 2),
    }

    # Contract fixture: no model call. It reasons about object reachability
    # after a caller-side timeout, using the measured message count above.
    contracts = {
        "per_request": {
            "object_owner": "the request",
            "state_after_timeout": 0,
            "why": "The request constructs and discards its own Agent; a timeout drops the only reference.",
        },
        "long_lived": {
            "object_owner": "the process",
            "state_after_timeout": real["messages_len"],
            "why": "The process still holds the same Agent object, so the accumulated messages survive the failed request.",
        },
    }
    record = {
        "claim": (
            "A timeout reaches the request in both contracts, but only the "
            "long-lived contract leaves conversation state reachable afterwards."
        ),
        "model_calls": 1,
        "real_run": real,
        "fixture_model_calls": 0,
        "contracts": contracts,
        "note": (
            "The two contract rows are a labelled fixture derived from object "
            "ownership and the measured message count, not two timed-out runs."
        ),
    }
    emit("e5-timeout", record)
    summary("e5-timeout", record)


if __name__ == "__main__":
    main()
