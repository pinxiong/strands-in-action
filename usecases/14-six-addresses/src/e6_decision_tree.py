"""E6: six addresses, four invocation dimensions, one decision tree.

Deterministic fixture. No model call. Official positioning comes from
strands-facts-baseline.md section 5, which carries the source URL.
Two dimensions (streaming, control) are mapped from the documentation,
not measured in this bench.
"""

from common import ADDRESSES, emit, summary

DIMENSIONS = ["lifetime", "state", "streaming", "control"]

CONTROL = {
    "agentcore": "managed runtime",
    "lambda": "least control",
    "fargate": "container",
    "app_runner": "container + autoscale",
    "eks": "orchestration",
    "ec2": "maximum control",
}


def choose(addr: dict) -> str:
    """A decision rule over the four invocation dimensions."""
    if addr["lifetime"] == "per_request" and not addr["streaming"]:
        return "short-lived, non-streaming work"
    if addr["lifetime"] == "per_request" and addr["state"] == "external":
        return "serverless runtime with managed memory"
    if addr["streaming"] and addr["id"] in ("fargate", "app_runner"):
        return "interactive streaming without running a cluster"
    if addr["id"] == "eks":
        return "high-concurrency streaming you orchestrate yourself"
    return "specialised infrastructure with maximum control"


def main() -> None:
    matrix = []
    for addr in ADDRESSES:
        matrix.append({
            "address": addr["id"],
            "name": addr["name"],
            "lifetime": addr["lifetime"],
            "state": addr["state"],
            "streaming": addr["streaming"],
            "control": CONTROL[addr["id"]],
            "official": addr["official"],
            "choose_when": choose(addr),
        })
    record = {
        "claim": (
            "The six official addresses reduce to four invocation dimensions: "
            "lifetime and state are measured in e1-e3, streaming and control "
            "are mapped from the documentation. The choice is a rule over "
            "those dimensions, not a ranking of services."
        ),
        "model_calls": 0,
        "source": (
            "Official positioning: strands-facts-baseline.md section 5, "
            "https://strandsagents.com/docs/user-guide/sdk/deploy/"
            "operating-agents-in-production/ ; lifetime and state measured "
            "in e1-e3, streaming and control mapped from documentation."
        ),
        "dimensions": DIMENSIONS,
        "matrix": matrix,
        "note": (
            "Deterministic fixture. It does not rank the services and does not "
            "claim any of them was deployed in this bench."
        ),
    }
    emit("e6-decision-tree", record)
    summary("e6-decision-tree", record)


if __name__ == "__main__":
    main()
