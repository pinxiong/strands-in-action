#!/usr/bin/env python3
"""Re-run the decode rule of stash-backend/src/shown/view.rs on a real preview.

Reads the stdout of `stash tool call` and the content/1.json it wrote, rebuilds
the JSON that the printed view stands for, and compares it byte for byte with
the leading records of the saved result. Every number printed here is measured
from files this bench produced.
"""
import glob
import json
import os
import sys

UC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(UC, "evidence")
LEGEND = "[table of the JSON, every value kept:"


def literal(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


def decode(lines):
    """The subset of view.rs::decode() that a tool result with one table uses."""
    members = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("… and "):
            break
        if line.startswith("items[") or line.startswith("["):
            header = line
            # items[2000]{number,title,state} same {"state":"open"}
            count = int(header.split("[")[1].split("]")[0])
            fields = header.split("]{")[1].split("}")[0].split(",")
            same = {}
            if " same " in header:
                plain = json.loads(header.split(" same ", 1)[1])
                same = {'"' + k + '"': v for k, v in plain.items()}
            rows = []
            i += 1
            while i < len(lines) and lines[i].startswith("[") and not lines[i].startswith(LEGEND):
                if lines[i].startswith("… and "):
                    break
                cells = json.loads(lines[i])
                it = iter(cells)
                record = {}
                for field in fields:
                    key = '"' + field + '"'
                    record[field] = same[key] if key in same else next(it)
                rows.append("{" + ",".join(literal(k) + ":" + literal(v) for k, v in record.items()) + "}")
                i += 1
            members.append(("items", "[" + ",".join(rows) + "]", count, len(rows)))
            continue
        if ": " in line:
            path, value = line.split(": ", 1)
            members.append((path, value, None, None))
        i += 1
    return members


def main():
    preview = open(os.path.join(EV, "06-tool-call.txt"), encoding="utf-8").read()
    lines = preview.splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith(LEGEND))
    body = lines[start + 1:]
    members = decode(body)

    files = glob.glob(os.path.join(os.environ["BENCH_ROOT"], "mount", "mcp", "issues",
                                  "_tools_results", "list_issues", "*", "content", "1.json"))
    if not files:
        sys.exit("no saved tool result found; run run_bench.sh first")
    whole = open(files[0], encoding="utf-8").read()
    parsed = json.loads(whole)

    view = lines[start] + "\n" + "\n".join(l for l in body if not l.startswith("… and "))
    kept = next(m[3] for m in members if m[0] == "items")
    declared = next(m[2] for m in members if m[0] == "items")
    rebuilt = "{" + ",".join(
        literal(m[0]) + ":" + (m[1] if m[0] != "items" else m[1]) for m in members
    ) + "}"
    expected_items = [literal(r) if isinstance(r, str) else
                      json.dumps(r, separators=(",", ":"), ensure_ascii=False)
                      for r in parsed["items"][:kept]]
    expected = "{" + ",".join(
        literal(m[0]) + ":" + ("[" + ",".join(expected_items) + "]" if m[0] == "items" else m[1])
        for m in members
    ) + "}"

    out = {
        "source": "evidence/06-tool-call.txt plus " + os.path.relpath(files[0], os.environ["BENCH_ROOT"]),
        "whole_chars": len(whole),
        "whole_bytes": os.path.getsize(files[0]),
        "records_in_result": len(parsed["items"]),
        "records_declared_in_view": declared,
        "records_kept_in_view": kept,
        "records_left_out": declared - kept,
        "view_chars": len(view),
        "view_share_percent": round(100 * len(view) / len(whole), 1),
        "chars_saved": len(whole) - len(view),
        "min_saving_threshold": 300,
        "clears_min_saving": len(whole) - len(view) >= 300,
        "decode_matches_leading_records": rebuilt == expected,
    }
    with open(os.path.join(EV, "e1-reversible.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
        f.write("\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
