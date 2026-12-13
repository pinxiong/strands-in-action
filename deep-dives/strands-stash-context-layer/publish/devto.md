---
title: "Inside Strands Stash: A Source-Level Reading of AWS's Newest Context Layer"
published: true
description: "Strands Stash keeps agent context in files instead of the context window. A source-level reading of the new 0.1 release: a virtual-memory analogy tested against 16 Rust crates and 25 local evidence files, then checked with one deterministic run that prints 11% of 122 KiB."
tags: ai, agents, strands, context
canonical_url: "https://xiongpin.dev/posts/strands-stash/"
cover_image: "https://xiongpin.dev/images/strands-stash/cover-devto.png?v=1"
---

> "An agent's context window is its only state." — Strands Stash README, `README.md:35`

That is the opening line of the README's Overview for a new open-source project from AWS, published in December 2026. Stash's bet is that state can live outside that window, in files, so the window is also what you pay for on every call: each tool result sits there, is billed on each model call and is gone when the session ends (`README.md:35-37`). The README's answer is one line: "Give your agent its context as files" (`README.md:13`). Memory, knowledge bases and Model Context Protocol (MCP) tools then share one directory. Code and raw output live in the [strands-in-action repo](https://github.com/pinxiong/strands-in-action/tree/master/deep-dives/strands-stash-context-layer).

The usual fixes for a large result truncate it, summarise it or widen the window. All three decide that part of the answer should not reach the model. Stash takes a fourth path. A tool returns 2,000 issues in one payload; Stash writes the whole answer to a file and prints a view that covers 11% of it. That 11% is a character share from the bench below, not a measured token saving.

That project is **Strands Stash**. The overview defines it as a stateful workspace for agents (`docs/user/overview.md:7`). It is a 0.1 preview from the Strands team: Apache 2.0, about 125,000 lines of Rust across 16 workspace crates (`Cargo.toml:3-20`), Linux and macOS, no AWS account. I start with a mental model, put four falsifiable claims in front of the code, let the code confirm or correct each one, then check the reading against a real run.

## What Strands Stash is

Strands today is a family of projects. `README.md:46` names four harnesses Stash works with and `docs/user/overview.md:100-101` names the `StrandsStash` memory manager. The **SDK** supplies the parts of an agent loop. The **harness** assembles them. The **Box** isolates the process at the OS level with the Dogwood sandbox policy. **Stash** decides where working state lives. Evals and Decider sit outside this reading. Stash answers "where", not "what" or "who".

An agent accumulates tool results, search hits, documents and sub-agent reports. Many harnesses push them into the window on every turn. The bill repeats. Detail sinks into stale material and compaction destroys the plan. A larger window postpones all three. Stash has a local daemon keep a mounted directory of files. The agent already knows `ls`, `cat`, `grep` and `jq`, so the interface costs no tool schema.

One boundary comes first. Stash does not decide what enters the context window; the harness does (`docs/user/how-it-works.md:17-19`). Stash prepares files and previews.

![The Strands component family: the SDK supplies parts; the harness assembles them; the Box isolates the process at the OS level with the Dogwood sandbox policy; Stash owns where context lives. Evals and Decider are side modules. Stash is orthogonal to the harness, which owns the context window. Stash prepares files and previews](https://xiongpin.dev/images/strands-stash/F1-component-family.png)

## A working analogy: virtual memory

My first reaction to the mount was that it behaves like virtual memory. A small, expensive layer sits in front of a larger, cheaper layer on disk. The full answer stays in the large one. The small one holds a preview plus an address, and the agent walks to the large layer when it needs more.

A metaphor that only decorates the prose is worthless, so I wrote it as four claims the source can disprove:

- **H1 — Two layers, with a budget.** A bounded amount reaches the window; the whole answer stays addressable elsewhere while the cache cap holds.
- **H2 — A working set is prepared.** Something like prefetch puts likely material in place before it is asked for.
- **H3 — Recent reads are kept.** A read record survives eviction longer than one the agent never touched, as an accessed bit would do.
- **H4 — Clean and dirty are distinguished.** Some content can be recomputed from its source; some exists in one copy and must not be discarded.

Three differences are visible before reading any code. **D1 — no page fault.** Virtual memory swaps in a page on a fault the process never sees; here the agent issues an explicit `grep`, `jq`, `cat` or `search`, which costs a turn and its own tokens. **D2 — no central decision maker.** The OS kernel owns paging centrally; here the harness owns the window and Stash calls no model. **D3 — eviction is inside the mount.** Page replacement moves data between the two layers; Stash's `cache_max_bytes` governs capacity within the mount. Stash is explicit I/O with semantic addressing and a passive supplier, not transparent paging. **This is a structural intuition, not a description of the mechanism.** The next chapter tests it.

![Virtual memory and Stash side by side. Both have a small layer, a large layer, prefetch and recent-use retention. H1 to H4 are hypotheses to test in the source chapter and the ≈ marks a structural parallel. D1: no page fault. D2: no central decision maker. D3: eviction inside the mount](https://xiongpin.dev/images/strands-stash/F2-virtual-memory.png)

## Reading the source

The clone I read is `main@1ccb53d` from 2026-12-10. Its `Cargo.toml:23` declares workspace version `0.0.0` while the installed binary reports `0.1.0`; I keep the two apart throughout.

`docs/user/how-it-works.md:45-71` describes an eight-step lifecycle. Here is the map; the H1, H2 and H3 tags on the steps point to hypotheses, not to verified results. Hydration means pre-filling the mounted directory from a source before the agent asks for it.

![The lifecycle has eight steps from docs/user/how-it-works.md:45-71: create, hydrate, session start, work, notes, turn end, write-back and next session. Three owners sit below. The harness owns the window, steering and hooks. It decides what enters model context. The daemon writes files, search results and hydration. It owns cache policy and write-back. Sources keep the data, retention, deletion and access control; the mount is a view. Step tags point to H1, H2 and H3](https://xiongpin.dev/images/strands-stash/F3-lifecycle.png)

I read the crate that prints results first, because "11%" is the most surprising number here. `shown.rs` has two output paths. `viewed()` (`shown.rs:203-220`) rewrites each JSON part of a result that fits whole, but only when `view::shorter()` saves at least `MIN_SAVING` characters:

```rust
# crates/stash-backend/src/shown/view.rs:22, 87-94 -- stash 0.1.0, verbatim, two excerpts

const MIN_SAVING: usize = 300;

pub fn shorter(json: &str) -> Option<String> {
    serde_json::from_str::<serde::de::IgnoredAny>(json).ok()?;
    let compact = minify(json);
    let view = whole_blocks(&compact)
        .map(|blocks| render(&blocks))
        .unwrap_or(compact);
    (view.chars().count() + MIN_SAVING <= json.chars().count()).then_some(view)
}
```

`previews()` (`shown.rs:367-410`) handles a result too long to print whole. It caps one file's room at `FILL_LIMIT` (`shown.rs:28`, `:408`) and calls `fit::fit()`, which cuts rows with `Built::within()`. My 2,000-record result takes this second path, so `shorter()` is evidence for the encoding but not the source of this 11%.

```rust
# crates/stash-backend/src/shown.rs:28 -- stash 0.1.0, verbatim

const FILL_LIMIT: usize = 15_000;
```

```rust
# crates/stash-backend/src/shown/fit.rs:64-67, 80-81 -- stash 0.1.0, verbatim, two excerpts

    let reserved = note(text, 0, search).chars().count();
    let mut budget = room.checked_sub(around + reserved)?;
    let built = Built::of_minified(&compact)?;
    let first = built.within(budget)?;
...
        let shown = lead.chars().count() + within.view.chars().count() + around;
        let note = note(text, shown, search);
```

`Built::within()` (`view.rs:118-141`) pops rows from the largest tables until the view fits and `drop_rows()` (`view.rs:158`) does the popping. So 480 rows come from a character budget, not a model decision. An easy misattribution lives nearby: `BUDGET = 2_000` (`preview.rs:13`) bounds a card's field lines and `TEXT_ROOM = 5_000` (`preview.rs:23`) bounds the start of a text field. Neither cuts the table.

The percentage and the hint that gives the rest an address come from `note()`:

```rust
# crates/stash-backend/src/shown/preview.rs:82-89 -- stash 0.1.0, verbatim

pub(super) fn note(whole: &str, shown: usize, hint: &str) -> String {
    let percent = (shown * 100)
        .checked_div(whole.chars().count())
        .unwrap_or(0)
        .clamp(1, 99);
    format!("{percent}% of {}; {hint}", super::size(whole.len()))
}
```

`checked_div` truncates, so the printed 11% is an integer floor, not a rounded value. Its numerator is `shown` from `fit.rs:80-81`, which includes the card in `lead` and is about 14,925 characters. That is a derived estimate, not a number in `evidence/`; `review/evidence-index.md` shows the arithmetic. The 14,595 in my evidence is the reconstructed table view alone. Both use the 124,920-character file as the denominator. `122 KiB` is its byte size in KiB.

H1 said the small layer holds a bounded, addressable part of the answer. `decode()` reverses the table into minified JSON, and a test pins the rule that a view which cannot decode back is never printed.

```rust
# crates/stash-backend/src/shown/view.rs:579-588 -- stash 0.1.0, verbatim, excerpt

fn decode(view: &str) -> Option<String> {
    let body = view.strip_prefix(LEGEND)?.strip_prefix('\n')?;
    let mut lines = body.lines().peekable();
    let first = *lines.peek()?;
    if first.starts_with('[') || first.starts_with('{') {
        let (path, json) = decode_table(&mut lines)?;
        return (path.is_empty() && lines.next().is_none()).then_some(json);
    }
    let mut members = Vec::new();
    while let Some(line) = lines.peek().copied() {
```

`record_of()` at `view.rs:645-660` restores each field from the row or from the `same` values shared by every record. The test `a_view_that_does_not_decode_back_is_not_printed()` sits at `view.rs:898`. For the rows a view keeps, every value survives: field names are written once for a whole table and values identical across all rows go into a `same` clause. **H1 holds with a correction: the preview is a reversible encoding for the rows it keeps, not a lossy summary.** Most of the 110,325 characters that did not print are the 1,520 records the view names as left out; they stay in `content/1.json`. The encoding change accounts for the rest.

![A 2,000-record result of 124,920 chars becomes a 480-row table view of 14,595 chars as rebuilt by Python. The binary stdout also has a header, a card and a trailing line. It names 1,520 records left out and shows 11% with 122 KiB on disk; the header hint is search .items with jq. decode restores the kept rows byte for byte. One jq filter adds only the 5 payments rows the task needs](https://xiongpin.dev/images/strands-stash/F4-reversible-view.png)

The other three claims live in the lifecycle document.

```text
# docs/user/how-it-works.md:50-53 -- stash 0.1.0, verbatim

2. **Hydrate.** Each source runs its hydration plan. A memory source lists recent
   records and runs its configured prefetch searches. A source that only answers
   queries, such as web search, stays empty until the agent searches it. See
   [Hydration](capabilities/hydration.md).
```

```text
# docs/user/how-it-works.md:63-65 -- stash 0.1.0, verbatim

6. **Turn end.** The integration saves the turn to the queue on disk. The daemon also
   reads the tool calls of the turn to learn which files the agent read, which keeps them
   in the cache.
```

**H2 holds as a source reading**: hydration lists recent records and runs prefetch searches, while query-only sources stay empty until asked. **H3 holds as a source reading too**: the daemon infers reads from tool calls in the transcript, and the test suite states the eviction rule.

```rust
# crates/stash-tests/tests/core/reads.rs:1-4 -- stash 0.1.0, verbatim

//! Which files of the mount a turn of the agent read, as the read tracker finds
//! them in the tool calls of a Claude Code transcript. A read file is the most
//! recently used, so the next eviction keeps it. No agent runs, and the memory
//! is a `MockGateway`.
```

**D3 holds as a source reading.** The cap is `cache_max_bytes`; an eviction keeps 80% of the cap and the new record (`reads.rs:24-25`). That is LRU-like retention, the closest the source comes to an accessed bit. Inference happens in `crates/stash-core/src/read_detection/`, so a read can be missed or counted when it did not happen. My bench runs no hydration and no eviction experiment, so H2 and H3 are source readings, not recorded runs.

H4 is explicit in the design documents. A file is changed only while it still holds the bytes Stash wrote.

```text
# docs/design/product.md:89-97 -- stash 0.1.0, verbatim, excerpt

### Stash changes only what it wrote

Stash changes or removes a file, or text in a harness file, only while it is
still the bytes that Stash wrote. A file or an edit that someone else made is
theirs, and Stash leaves it. Stash also never discards a write that it has not
sent, unless a person tells it to. `delete --remove-data` is the one command
that removes what Stash did not write, and it says so first.
**Cost:** Stash keeps a record of each file and block that it wrote, and checks
it before each change.
```

The projection manifest stores that record as a one-element SHA-256 array per file with a `kind`. Generated pages are `virtual` and can be recomputed. Tool results are `snapshot`, and `decisions.md:266-268` says an evicted tool result comes back only through a new call, which can act again. The queue that `product.md:40-42` calls its only copy is an unsent write or note, not a saved tool result. **H4 holds as a structural parallel, not an equivalence**: `projection.json` tells Stash which bytes it may drop, but these are files and encoded views of varying length, not fixed-size pages swapped by a kernel. In that manifest `_sources/` holds generated virtual pages and `_tools_results/` holds tool-call snapshots.

```json
# evidence/12-projection.json -- reformatted, verbatim fields

"files":{"_sources/local.md":{"kind":{"type":"virtual"},
"sha256":["a886764b504ac41821afa44f3b5c1b00987885d763bc91af9c7520f47c7df86c"]},
"mcp/issues/_tools_results/list_issues/20261212T232531042Z-d309cb58/content/1.json":
{"kind":{"type":"snapshot"},
"sha256":["27a3378950765ce17115115bfb36f57a0dd75975e73104ed0a6138fe9fdcfd26"]}}
```

![The ownership ledger. projection.json records a SHA-256 array per file with kind virtual or snapshot. Generated pages are virtual and recomputable. Tool results are snapshot and an evicted one needs a new call. The ≈ to clean and dirty pages is a structural parallel, not an equivalence. An append to a Stash-written page is denied and a user file survives an update](https://xiongpin.dev/images/strands-stash/F5-ownership.png)

D2 is written down, not inferred. Stash is not a governance layer (`docs/design/product.md:46`) and it calls no model (`product.md:77`). The harness owns the window. The source also holds two behaviours my analogy did not predict, which a reading that only confirmed the analogy would miss.

```text
# docs/design/decisions.md:314-321 -- stash 0.1.0, verbatim

Each call writes its own folder under `_tools_results/`, in one layout for
each kind, and a failed call still gives a folder whose metadata says why.
`stash tool call` exits `0` when the tool ran, also when the tool reports an
error, times out, or its result cannot be written
(`a_result_that_cannot_be_written_is_still_a_call_that_ran`). It exits `1`
only when nothing was called. An exit `1` for a failed call lost: an agent or
a script that sees it calls a tool with side effects again. The daemon never
retries a call.
```

The reason is at `decisions.md:322`: a script reads `is_error` in `call_metadata.json` to tell a failed call from a good one.

```text
# docs/user/commands.md:38-39 -- stash 0.1.0, verbatim

No command exits `2`, because some harnesses read `2` from a hook as "stop the
turn". Each command section below names its other `0` and `1` cases.
```

`hook.rs:170-179` encodes the exceptions for Kiro, an AWS coding agent, and for tool-end events. A failure of Stash must never stop the agent. The second unmatched behaviour is lifecycle safety: `create` is an idempotent ensure, because a harness retry would otherwise restart a serving mount (`decisions.md:92-102`). Neither is a paging rule. Both follow from a supplier that sits beside the agent rather than under it.

## Verifying the reading with real cases

The source says what the code guarantees. A bench checks whether the 0.1 binary does it. A deterministic local MCP fixture, a small stdio server that stands in for a real tool source, returns 2,000 issues as one payload, plus a second tool that always reports an error, against isolated `STASH_DATA_ROOT` and `STASH_CONTROL_ROOT`. The task is to find the five records whose title mentions payments. `src/run_bench.sh` writes 25 files under `evidence/`, including `exit-codes.txt`. Each case names the source line it verifies.

| Source claim | What the run did | Evidence |
|---|---|---|
| `decode()` is reversible | Wrote 124,920 chars, printed a view; rebuilt JSON matches the leading 480 records byte for byte | `e1-reversible.json`, `06-tool-call.txt` |
| `FILL_LIMIT` + `note()` | Header `11% of 122 KiB; search .items with jq`, ends `… and 1520 more records of items`; one `jq` returns 5 payments rows | `06-tool-call.txt`, `07-jq-filter.txt` |
| exit policy | `isError: true` still exits `0`; `is_error` only in metadata; two malformed invocations exit `1`, none exits `2` | `08-*`, `09`, `10`, `exit-codes.txt` |
| `create` is an ensure | Same config returns `Exists … starting`; a changed one exits `1` and prints `stash update` | `02`, `03`, `12-update.txt` |
| ownership ledger | SHA-256 per file; Stash-written page refuses append; my own `mine.txt` survives update | `12-*` |
| harness owns the window | `stash mcp` offers instructions plus five tools; Stash itself calls no model | `13-mcp-tools.txt` |

The first case changed my mind. I expected `decode()` to be an approximation, because a bounded preview normally means information was thrown away. `evidence/e1-reversible.json` reports `decode_matches_leading_records: true`, 480 rows kept, 1,520 left out and 110,325 characters saved. The 14,595 there is the reconstructed table view; the binary's stdout also carries a header, a card and the `… and` line, so it is longer. The header comes from the binary:

```text
# evidence/06-tool-call.txt -- verbatim, excerpt

[partial view, the whole answer is in the folder above:
  content/1.json: 11% of 122 KiB; search .items with jq]
[preview: 2000 records in .items]
...
items[2000]{number,title,state} same {"state":"open"}
[1000,"payments retry storm"]
...
… and 1520 more records of items
```

The hint is executable. `src/run_bench.sh:52-53` runs a `jq` filter over the saved `content/1.json` and returns exactly five rows (`evidence/07-jq-filter.txt`). That is the analogy's address made literal: a path and a `jq` expression, resolved by an explicit tool call. D1 says there is no page fault and no transparent swap.

The exit-policy case would fool a script that trusted the shell. `stash tool call` prints `[the tool reported an error]`, writes `content/1.txt` and exits `0`. The only machine-readable signal is `is_error` in the metadata:

```json
# evidence/08-call-metadata.json -- verbatim, excerpt

  "is_error": true,
  "structured": null,
  "tool": "failing_probe"
```

`evidence/exit-codes.txt` records `03-create-changed`, `09-bad-log-level` and `10-hook-bad-source` each exiting `1`. The append to `_sources/local.md` also exits `1`. No command exits `2`. Ownership is concrete: that append returns `Permission denied` (`12-readonly-edit.txt`); my `mine.txt` survives `stash update` (`12-scratchpad-mine.txt`); an unchanged config answers `no change` (`12-update.txt`). Finally `stash mcp` lists `search`, `status`, `save_note`, `issues__failing_probe` and `issues__list_issues` (`13-mcp-tools.txt`). `StrandsStash` in `integrations/strands-memory-store` registers them with a Strands agent (`memory_manager.py:117`, `memory-manager.ts:124`). The harness still chooses what to inject.

![Six source claims map to evidence files: decode reversible to e1-reversible.json and 06-tool-call; FILL_LIMIT and note to 06-tool-call and 07-jq-filter; exit policy to 08, 09, 10 and exit-codes; create ensure to 02, 03 and 12-update; ownership to 12-projection and 12-readonly-edit; harness owns window to 13-mcp-tools. H2 and H3 are source readings only. D2 is confirmed. Two behaviours were not predicted by the analogy](https://xiongpin.dev/images/strands-stash/F6-source-to-evidence.png)

## What this means

Four hypotheses went in. H1 held with two corrections. The bounded view is a reversible encoding for the rows it keeps, not a summary. The whole answer stays addressable only while the cache cap holds, so an evicted tool result needs a new call. H2 and H3 held as source readings and H4 held as a structural parallel. D1, D2 and D3 were confirmed while reading the source, not by the bench. The source also added a failure policy and an idempotent `create` that no paging metaphor would have predicted.

So the short version is this: **Stash changed where the answer lives, not who decides.** The mount gives a large result an address. The harness still owns the context window. A bigger window postpones the problem; a file gives it an address. An explicit tool call pays for the walk.

Use it for large structured results over many steps, where `grep` and `jq` can retrieve a subset. Do not use it for a short question or for long prose that must be read whole: steering costs context and a full read adds a read-back call. Do not treat the mount as a governance layer; the tenets say it is not one (`product.md:46`). The 0.1 preview runs on Linux and macOS only (`README.md:46-47`, `docs/user/overview.md:98`). SSE transport and OAuth credentials for remote MCP servers are unsupported (`skills/setup/stash-import-mcp-servers/SKILL.md:76`, `docs/user/sources/mcp.md:105`). The Strands harness built-in sub-agent gets no mount in 0.1.

## Limits and measurement

This bench makes no model call. There is no token count, no latency, no task success rate and no with/without comparison. The 11% is a character share of one file, not a measured saving. The binary's truncated integer share is 11% and the Python ratio over the reconstructed view is 11.7%. `122 KiB` is the byte size of the same 124,920-character file. The official metric `stash.content.estimated_tokens_deferred` is an upper bound, not a measured saving, and `agent_read` is an estimate from transcript tool calls. I did not test write-back, hydration, cache eviction or the sub-agent gap. One local MCP fixture stands in for the external data sources Stash can connect to (AgentCore Memory, Gateway, Knowledge Bases, Web Search and AWS Context), none of which was configured here.

## Try it yourself

```bash
git clone https://github.com/pinxiong/strands-in-action.git
cd strands-in-action/deep-dives/strands-stash-context-layer
curl -fsSL https://github.com/strands-agents/stash/releases/latest/download/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
./src/run_bench.sh
```

The bench writes into `/tmp/stash-deepdive` and `evidence/`. It needs `jq`, Python 3 and no AWS account. `01-create.txt` records the anonymous analytics pings: one five minutes after the first mount is ready, then one a day; `stash usage-analytics disable` turns them off.

## Verification and references

**How the numbers were produced.** Verified on 2026-12-12 and re-run on 2026-12-13 against the `stash` 0.1.0 binary. The bench ran on macOS with Apple silicon and Python 3.11; that is an environment note, not a measured result. No AWS account, no Bedrock call and no model call was used. Every measured number came from `src/run_bench.sh` or from arithmetic over its output; the 25 raw files are under `evidence/`.

**Source read.** A clone of `github.com/strands-agents/stash` at `main@1ccb53d` (2026-12-10), whose `Cargo.toml:23` declares workspace version `0.0.0`. The installed binary reports `0.1.0`. I keep the two versions separate on purpose. Every code and documentation excerpt above cites a path and line number in that clone.

**Official material.** The opening line and the tagline come from `README.md:35` and `README.md:13`; the definition from `docs/user/overview.md:7`; the lifecycle from `docs/user/how-it-works.md`; the tenets from `docs/design/product.md`; the exit and eviction decisions from `docs/design/decisions.md`. Project site: <https://strandsagents.com>. Source repository: <https://github.com/strands-agents/stash>.

**Article repository.** Scripts, evidence, the six figures, the cover and this reading:
<https://github.com/pinxiong/strands-in-action/tree/master/deep-dives/strands-stash-context-layer>.
