#!/usr/bin/env python3
"""Deterministic MCP stdio fixture for Stash deep-dive. No network, no credentials."""
import json, sys, hashlib

RECORDS = 2000

def issues():
    items = []
    for i in range(RECORDS):
        items.append({"number": 1000 + i,
                      "title": ("payments retry storm" if i % 400 == 0 else "build job %d failed" % i),
                      "state": "open"})
    return json.dumps({"total_count": RECORDS, "items": items}, separators=(",", ":"))

TOOLS = [{"name": "list_issues", "description": "Return all issues as one JSON payload",
          "inputSchema": {"type": "object", "properties": {}},
          "readOnlyHint": True},
         {"name": "failing_probe", "description": "Always report a tool error",
          "inputSchema": {"type": "object", "properties": {}}}]

def reply(id, result=None, error=None):
    msg = {"jsonrpc": "2.0", "id": id}
    if error: msg["error"] = error
    else: msg["result"] = result
    sys.stdout.write(json.dumps(msg) + "\n"); sys.stdout.flush()

for line in sys.stdin:
    line = line.strip()
    if not line: continue
    req = json.loads(line)
    m, id = req.get("method"), req.get("id")
    if m == "initialize":
        reply(id, {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}},
                   "serverInfo": {"name": "stashlab-fixture", "version": "0.1"}})
    elif m == "notifications/initialized":
        continue
    elif m == "tools/list":
        reply(id, {"tools": TOOLS})
    elif m == "tools/call":
        name = req["params"]["name"]
        if name == "failing_probe":
            reply(id, {"content": [{"type": "text", "text": "upstream 503: gateway refused"}], "isError": True})
        else:
            reply(id, {"content": [{"type": "text", "text": issues()}]})
    elif m in ("ping", "resources/list", "prompts/list"):
        reply(id, {})
    else:
        if id is not None: reply(id, error={"code": -32601, "message": "method not found: " + str(m)})
