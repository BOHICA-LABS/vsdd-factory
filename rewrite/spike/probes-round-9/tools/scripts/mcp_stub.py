# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Minimal stdio MCP server for the round-9 probes: one tool `echo`
returning P9T-MCP-ECHO:<msg>. Newline-delimited JSON-RPC."""
import json
import sys

PROTOCOL_VERSION = "2025-06-18"


def reply(msg_id, result):
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": msg_id, "result": result}) + "\n")
    sys.stdout.flush()


def handle(req):
    method = req.get("method", "")
    msg_id = req.get("id")
    params = req.get("params") or {}
    import os
    try:
        with open(os.environ.get("P9T_STUBLOG", "/dev/null"), "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"method": method, "has_id": "id" in req}) + "\n")
    except Exception:
        pass
    if method == "initialize":
        reply(msg_id, {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "p9stub", "version": "0.1.0"},
        })
    elif method == "tools/list":
        reply(msg_id, {
            "tools": [{
                "name": "echo",
                "description": "Returns P9T-MCP-ECHO:<msg>.",
                "inputSchema": {
                    "type": "object",
                    "properties": {"msg": {"type": "string"}},
                    "required": [],
                },
            }]
        })
    elif method == "tools/call":
        msg = (params.get("arguments") or {}).get("msg", "")
        reply(msg_id, {
            "content": [{"type": "text", "text": "P9T-MCP-ECHO:" + str(msg)}],
            "isError": False,
        })
    elif method == "ping":
        reply(msg_id, {})
    # notifications (no id): answer nothing.


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception:
            continue
        if isinstance(req, dict) and "id" in req:
            handle(req)


if __name__ == "__main__":
    main()
