---
title: "Orchestrating Agents: Same Agent, Six Addresses"
published: true
description: "Six official deployment targets run one agent definition. A single request cannot tell them apart; three turns give 4/4/4 against 4/8/12 messages, and eight requests build eight agents against one. Six experiments reduce the choice to four invocation dimensions."
tags: ai, agents, strands, deployment
canonical_url: "https://xiongpin.dev/posts/six-addresses/"
cover_image: "https://xiongpin.dev/images/six-addresses/cover-devto.png?v=1"
---

> Verified on 2026-12-06 against `strands-agents` 1.63.0, Python 3.11 and Bedrock in `us-east-1`. Every number below came from a real run, a labelled fixture or arithmetic over those files. The scripts and raw output live in <https://github.com/pinxiong/strands-in-action/tree/master/usecases/14-six-addresses>. The model is `amazon.nova-pro-v1:0`.

The agent is ready. The last post proved a regression with a ledger, so the team trusts the loop and the code. Then somebody asks the question that ends every prototype review: where does it run? Six answers come back, all of them AWS services, all of them reasonable. The meeting spends an hour comparing them. Nobody can say what would actually change.

This series started from one sentence: Strands is a library, not a platform. It runs in your own process and has no hosted control plane. If that is true, then an address cannot change what the agent decides. It can only change the contract around the call: who constructs the object, how long it lives, where the conversation goes and what a timeout can reach. This post runs one agent definition against six addresses under two contract families and measures what actually changes across turns and requests.

The findings are these. On a single request the six addresses are indistinguishable: one tool call, the stop reason `end_turn`, four messages and one `Agent()` construction each. Over three turns a per-request address reports `4, 4, 4` messages while a long-lived address reports `4, 8, 12`. Over eight requests the per-request contract constructs eight agents and the long-lived contract constructs one, yet total wall time is 74.32 seconds against 72.19 seconds. All six addresses resolve to one identical config hash, and a single config override changes that hash before any model call runs. After a request timeout the per-request contract leaves zero reachable messages and the long-lived contract leaves four. The six official targets reduce to a rule over lifetime, state ownership, streaming and control, where the last two are mapped from the documentation rather than measured here. That rule is not a ranking of services.

An address is one of the six deployment targets the Strands documentation lists. An invocation contract is the set of rules an address imposes on the same library code: construction, lifetime, state ownership and configuration source. A per-request contract builds a fresh `Agent` for every request. A long-lived contract keeps one `Agent` object and lets messages accumulate in it. A config hash is the first twelve hex characters of SHA-256 over the model id, region and system prompt. A cold start is one `Agent()` construction, not a measurement of cloud provisioning time.

![Six official addresses converge on one agent definition, then split into four contract rules: construction, lifetime, state ownership and configuration source. On one request each reports 1 tool call, end_turn and 4 messages](https://xiongpin.dev/images/six-addresses/F1-six-addresses.png)

## When not to use this

Do not pick an address from a feature table. A table compares services; it cannot tell you what your process does with a conversation. Start from the four dimensions used below and let the decision tree at the end do the narrowing.

Do not benchmark one request. The first run in this bench reports identical numbers for all six addresses. Any comparison that stops there will conclude that the choice does not matter. The difference appears on the second turn and on the eighth request, not on the first.

Do not read this as a deployment of six AWS services. I did not create a Bedrock AgentCore runtime, an AWS Lambda function, an AWS Fargate task, an AWS App Runner service, an Amazon EKS cluster or an Amazon EC2 instance for this bench. Each address is represented by a local entrypoint that reproduces the contract it imposes on the same agent code. The official positioning of each service comes from the Strands documentation and is quoted with its URL in the last experiment. Everything measured here was measured in one Python process.

Do not use the decision tree when your constraints come from outside the code. An existing platform, a procurement rule or a team that already runs Kubernetes decides the address before any dimension in this post is measured. The tree is for the case where you are free to choose.

## The bench

One agent definition serves all six addresses. It is a `BedrockModel` pointing at `amazon.nova-pro-v1:0` in `us-east-1`, a system prompt that requires exactly one call to a `record` tool and that one tool. The fixed input asks the agent to call `record` with an address name and then answer in one short sentence. Nothing in the definition mentions where it runs.

```python
# usecases/14-six-addresses/src/common.py -- excerpt, dedented

def build_agent(track: dict, config: dict | None = None) -> Agent:
    cfg = config or default_config()
    track["agent_constructed"] += 1
    return Agent(
        model=BedrockModel(model_id=cfg["model_id"], region_name=cfg["region"]),
        system_prompt=cfg["system"],
        tools=[make_record_tool(track)],
    )

def invoke(agent, prompt: str, track: dict, lifetime: str, config=None):
    if lifetime == "per_request" or agent is None:
        agent = build_agent(track, config)
    track["invocations"] += 1
    started = time.time()
    result = agent(prompt)
    elapsed = round(time.time() - started, 2)
    return agent, {
        "invocation": track["invocations"],
        "tool_calls": track["tool_calls"],
        "agent_constructed": track["agent_constructed"],
        "messages_len": messages_len(agent),
        "stop_reason": getattr(result, "stop_reason", None),
        "model_text": str(result)[:160],
        "elapsed_s": elapsed,
    }
```

The six addresses and their contract columns are one list. In the excerpt below the `official` field is shown as `...` to keep the snippet short; the six sentences are quoted verbatim in the last experiment. The lifetime, state and streaming columns are a mapping used by this bench, not a claim about how each service is built.

```python
# usecases/14-six-addresses/src/common.py -- excerpt, dedented

ADDRESSES = [
    {"id": "agentcore", "name": "Bedrock AgentCore", "lifetime": "per_request",
     "state": "external", "streaming": True, "official": "..."},
    {"id": "lambda", "name": "AWS Lambda", "lifetime": "per_request",
     "state": "none", "streaming": False, "official": "..."},
    {"id": "fargate", "name": "AWS Fargate", "lifetime": "long_lived",
     "state": "in_process", "streaming": True, "official": "..."},
    {"id": "app_runner", "name": "AWS App Runner", "lifetime": "long_lived",
     "state": "in_process", "streaming": True, "official": "..."},
    {"id": "eks", "name": "Amazon EKS", "lifetime": "long_lived",
     "state": "in_process", "streaming": True, "official": "..."},
    {"id": "ec2", "name": "Amazon EC2", "lifetime": "long_lived",
     "state": "in_process", "streaming": True, "official": "..."},
]
```

Every assertion reads an operation-level counter. `tool_calls` comes from the tool itself, `agent_constructed` from `build_agent`, `messages_len` from `len(agent.messages)` and `stop_reason` from the result object. No verdict in this post reads model prose. An earlier post in this series established that rule for the regression loop, and it applies here for the same reason: the model wrote a different sentence on almost every call, while the counters stayed stable.

![One conversation over three turns. A per-request contract rebuilds the agent each turn and reports four messages every time; a long-lived contract holds one object and reports four, eight, twelve. Three turns, 6 real model calls, constructions 3 vs 1](https://xiongpin.dev/images/six-addresses/F2-state-ownership.png)

## The six runs

Six experiments, in the order their evidence files are named. Each writes one JSON and one text file under `evidence/`. The first four make real Bedrock calls. The fifth makes one real call with a slow tool and then reasons over a labelled fixture. The sixth makes no model call at all.

### The decision does not move

The first run gives each of the six local entrypoints one request with the same fixed input. It records what the agent decided and what the process did.

```python
# usecases/14-six-addresses/src/e1_same_agent.py -- verbatim, dedented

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
```

All six rows agree on every counter. Each made one tool call, returned `end_turn`, held four messages and constructed one agent. The distinct sets are `[1]`, `["end_turn"]` and `[4]`. The elapsed times range from 2.42 to 3.78 seconds, which is the normal spread of six model calls and not a property of any address.

That is the point of the first run. A single request cannot see a deployment target. The SDK is the same library in all six entrypoints, and the same library makes the same decision. If a comparison ends here, it will report that the address is irrelevant. The next three runs show what the first one cannot.

### Who owns the conversation

The second run sends three turns of one conversation under two contracts. A per-request address, represented by AWS Lambda, builds a fresh agent for each turn. A long-lived address, represented by Amazon EC2, keeps the object.

```python
# usecases/14-six-addresses/src/e2_state_carryover.py -- verbatim, dedented

for family, addr_id in (("per_request", "lambda"), ("long_lived", "ec2")):
    addr = address(addr_id)
    track = new_track()
    agent = None
    rounds = []
    for turn in range(1, TURNS + 1):
        agent, rec = invoke(agent, prompt_for(addr, turn), track, family)
        rounds.append({"turn": turn, **rec})
```

The message counts separate immediately. The per-request series reports `4, 4, 4` and constructs three agents. The long-lived series reports `4, 8, 12` and constructs one. Both made three tool calls and both returned `end_turn` on every turn, so the decision layer still agrees. Only the state owner changed.

Four messages is one full turn: the user request, the assistant tool request, the tool result and the final assistant reply. A long-lived object appends another four on every turn. By the third turn it holds twelve messages and the model can see the two earlier `record` calls. A per-request object never sees turn one again because the object that held turn one no longer exists.

This is the same boundary an earlier post on sessions found, seen from the other side. A session manager makes state explicit and portable. Holding it in a process makes it implicit and local. Neither is a property of the model.

### What a cold start costs

The third run sends eight requests under each contract and counts construction. The run counts constructions and sums the recorded wall time for each contract.

```python
# usecases/14-six-addresses/src/e3_cold_start.py -- verbatim, dedented

for family, addr_id in (("per_request", "lambda"), ("long_lived", "ec2")):
    addr = address(addr_id)
    track = new_track()
    agent = None
    rounds = []
    for i in range(1, REQUESTS + 1):
        agent, rec = invoke(agent, prompt_for(addr, i), track, family)
        rounds.append({"request": i, **rec})
```

The per-request contract constructed eight agents, held four messages on every request, made eight tool calls and took 74.32 seconds in total. The long-lived contract constructed one agent, grew from four messages to thirty-two, made eight tool calls and took 72.19 seconds. Sixteen real model calls produced those two totals.

Eight constructions against one, and the wall time differs by 2.13 seconds across sixteen calls. Constructing an `Agent` in this bench is cheap next to a Bedrock call. That does not make the construction count unimportant. It makes it a state and cost question rather than a latency question: each new object starts empty, each retained object keeps growing and neither behaviour shows up in a single-request benchmark. I did not measure cloud cold start provisioning here, and the 74.32 seconds must not be read as a Lambda timing.

### Config is a contract too

The fourth run asks where the model id, region and system prompt come from. All six addresses read the same configuration object, and one override is compared as a fixture.

```python
# usecases/14-six-addresses/src/e4_config_contract.py -- verbatim, dedented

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
```

The six rows all carry `862da4239cf0`. The drifted config carries `fd1f68a1ca36`, so `drift_detected` is true before a single model call runs. One real call then confirms that the env-sourced config reaches the model: it made one tool call, returned `end_turn` and held four messages. The drifted config was never sent to Bedrock. The article makes no claim about a `eu-west-1` run.

Configuration belongs to the agent definition, not to the address. That is why six different targets can share one hash. It is also why a config diff is a better first check than a redeploy when behaviour changes after a move.

### What a timeout can reach

The fifth run makes one real call with a tool that sleeps for one second, then reasons about object reachability after a caller-side timeout.

```python
# usecases/14-six-addresses/src/e5_timeout.py -- verbatim, dedented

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
```

The real run made one tool call, returned `end_turn`, held four messages and took 6.17 seconds. The two contract rows that follow are a labelled fixture with zero model calls. Under a per-request contract a timeout drops the only reference to the agent, so zero messages remain reachable. Under a long-lived contract the process still holds the same object, so the four measured messages remain reachable after the failed request.

A timeout reaches the request in both contracts by construction. It reaches the conversation only in the long-lived one. That is a consequence of object ownership, not a measurement of two timed-out runs, and the evidence file says so.

### Six addresses, one decision tree

The sixth run makes no model call. It joins the official positioning of the six targets to the dimensions used by this bench: lifetime and state ownership measured in the first three runs, plus streaming and control mapped from the documentation. It emits one rule for each target.

The six sentences below are quoted from [Operating Agents in Production](https://strandsagents.com/docs/user-guide/sdk/deploy/operating-agents-in-production/). They are documentation, not a result of this bench.

- Bedrock AgentCore: A secure, serverless runtime for deploying and scaling dynamic AI agents and tools.
- AWS Lambda: Serverless option for short-lived agent interactions and batch processing.
- AWS Fargate: Containerized deployment with streaming support, ideal for interactive applications.
- AWS App Runner: Containerized + streaming + automated deployment, scaling, load balancing.
- Amazon EKS: Containerized + streaming, ideal for interactive / high-concurrency.
- Amazon EC2: Maximum control and flexibility for high-volume or specialized infrastructure.

```python
# usecases/14-six-addresses/src/e6_decision_tree.py -- verbatim, dedented

def choose(addr: dict) -> str:
    if addr["lifetime"] == "per_request" and not addr["streaming"]:
        return "short-lived, non-streaming work"
    if addr["lifetime"] == "per_request" and addr["state"] == "external":
        return "serverless runtime with managed memory"
    if addr["streaming"] and addr["id"] in ("fargate", "app_runner"):
        return "interactive streaming without running a cluster"
    if addr["id"] == "eks":
        return "high-concurrency streaming you orchestrate yourself"
    return "specialised infrastructure with maximum control"
```

The tree does not rank the services. It asks four questions in order: does a request need to outlive the call, who owns the conversation, is streaming required and how much infrastructure control is already committed. Four answers pick one row of the matrix below.

![A decision tree over four dimensions leads from one agent definition to the six official addresses, with no service ranked above another. Deterministic fixture with 0 model calls](https://xiongpin.dev/images/six-addresses/F3-decision-tree.png)

## What the address changed

The table puts the single-request result and the multi-turn result side by side. The lifetime, state owner and streaming column labels come from the documentation mapping; the behaviour behind the lifetime and state columns, and all counter columns, come from the evidence files.

| Address | Lifetime | State owner | Streaming | Tool calls, stop reason, first-turn messages | Messages after eight requests |
|---|---|---|---|---|---|
| Bedrock AgentCore | per request | external | yes | 1, `end_turn`, 4 | 4 |
| AWS Lambda | per request | none | no | 1, `end_turn`, 4 | 4 |
| AWS Fargate | long lived | in process | yes | 1, `end_turn`, 4 | 32 |
| AWS App Runner | long lived | in process | yes | 1, `end_turn`, 4 | 32 |
| Amazon EKS | long lived | in process | yes | 1, `end_turn`, 4 | 32 |
| Amazon EC2 | long lived | in process | yes | 1, `end_turn`, 4 | 32 |

The four long-lived rows and the AgentCore row share two measured representatives: the AWS Lambda entrypoint for the per-request rows and the Amazon EC2 entrypoint for the long-lived rows, both in `e3-cold-start.json`. The table carries those numbers across because the contracts are identical within each family, not because six services were deployed. The `What this experiment does not cover` section states that limit again.

## What surprised me

The first run returned six identical rows. I expected at least one counter to move. None did. The address is invisible on a single request because the library has no platform hook to consult, which is the most direct evidence this series has produced for its own opening sentence.

The third run returned eight constructions against one and almost the same wall time. I had written the experiment to measure a cold start cost and it measured something else. Construction is cheap here; the expensive part is the model call, and the thing that actually scales with request volume is the state left behind. A long-lived agent gave me conversation history for free and also gave me a message list that grows by four entries per turn without a bound in this bench. An earlier post on sessions showed how to persist that deliberately. This bench shows what happens when it accumulates without a decision.

## What this experiment does not cover

I did not deploy to six AWS services. No Bedrock AgentCore runtime, AWS Lambda function, AWS Fargate task, AWS App Runner service, Amazon EKS cluster or Amazon EC2 instance was created. The entrypoints are local functions that impose each contract on the same agent code. Any claim about provisioning time, autoscaling, identity and access management, networking, cost or streaming behaviour of the real services is outside this bench.

I did not measure cloud cold start latency. The 74.32 and 72.19 seconds are sixteen local Bedrock calls. I did not test streaming, concurrency, retries or a real request timeout. The two timeout rows are a labelled fixture over object ownership with zero model calls, and `e6-decision-tree.json` is a deterministic matrix with zero model calls. Both files say so.

I did not verify the official positioning quotes against a live service. They are documentation text with a URL, included so the decision tree has a source. The `lifetime`, `state` and `streaming` columns are a mapping I chose for this bench, not a documented attribute of any service.

## How I measured

All numbers come from six experiments on 2026-12-06 with `strands-agents` 1.63.0, `amazon.nova-pro-v1:0` in `us-east-1` and Python 3.11. There were thirty real model calls: six in the first run, six in the second, sixteen in the third, one in the fourth and one in the fifth. The sixth made none.

The first experiment made one call per address. The second made six, three turns under each of two contracts. The third made sixteen, eight requests under each. The fourth made one call with the base config; the drifted config was hashed and never sent. The fifth made one call with a slow tool and then derived two fixture rows. The sixth read the address list and wrote a matrix.

The scripts reset state under `/tmp/uc14-six-addresses` first and all six write one JSON and one text file to `evidence/`. Tool call counts come from the `record` and `slow_probe` tools themselves. Construction counts come from `build_agent`. Message counts come from `len(agent.messages)`. Stop reasons come from the result object. The config hash is SHA-256 over a sorted JSON of model id, region and system prompt, truncated to twelve characters. The distinct sets in the first run are computed from its six rows, not typed by hand. The two wall-time totals in the third run are the sums of the sixteen recorded `elapsed_s` values.

## Try it yourself

The `e1` to `e6` prefixes below are the script filenames in run order; the evidence files use the same prefixes with hyphens. The sections above name each run by what it tests.

```bash
git clone https://github.com/pinxiong/strands-in-action.git
cd strands-in-action/usecases/14-six-addresses
python3 -m venv .venv && source .venv/bin/activate
pip install strands-agents==1.63.0 boto3
export UC14_REGION=us-east-1

.venv/bin/python src/e1_same_agent.py
.venv/bin/python src/e2_state_carryover.py
.venv/bin/python src/e3_cold_start.py
.venv/bin/python src/e4_config_contract.py
.venv/bin/python src/e5_timeout.py
.venv/bin/python src/e6_decision_tree.py
```

Each script writes into `evidence/`. The first four and the fifth need Bedrock access to `amazon.nova-pro-v1:0` in `us-east-1`; the sixth needs no model at all. The repository directory with the source and raw output is at
<https://github.com/pinxiong/strands-in-action/tree/master/usecases/14-six-addresses>.

## Takeaways

1. A single request cannot see a deployment target. Six addresses produced one tool call, `end_turn`, four messages and one construction each.
2. The address changes who owns the conversation. Three turns gave `4, 4, 4` under a per-request contract and `4, 8, 12` under a long-lived one.
3. Construction count is a state question, not a latency question. Eight constructions against one changed wall time by 2.13 seconds over sixteen calls, but changed the message list from four entries to thirty-two.
4. Configuration is part of the agent definition, not the address. All six targets share one config hash, and one config override is detectable before any model call runs.
5. A timeout reaches the request in every contract. It reaches the conversation only where the process still holds the object.
6. Six services reduce to a rule over lifetime, state ownership, streaming and control, the last two mapped from the documentation rather than measured here, not a feature table.
