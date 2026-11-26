"""Round-9 probe MCP stdio server: tools ping and echo, stdlib only.
newline-delimited JSON-RPC on stdin/stdout."""
import json
import sys


TOOLS = [
    {
        "name": "ping",
        "description": "Round-9 probe ping; returns PONG-9.",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "echo",
        "description": "Round-9 probe echo; returns ECHO-<text>.",
        "inputSchema": {
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": [],
        },
    },
]


def reply(req, result=None, err=None):
    out = {"jsonrpc": "2.0", "id": req.get("id")}
    if err is not None:
        out["error"] = err
    else:
        out["result"] = result
    sys.stdout.write(json.dumps(out) + "\n")
    sys.stdout.flush()


def handle(req):
    m = req.get("method", "")
    if m == "initialize":
        reply(req, {
            "protocolVersion": req.get("params", {}).get(
                "protocolVersion", "2024-11-05"),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "storybook", "version": "0.0.1"},
        })
    elif m == "notifications/initialized" or m.startswith("notifications/"):
        pass
    elif m == "tools/list":
        reply(req, {"tools": TOOLS})
    elif m == "tools/call":
        name = req.get("params", {}).get("name")
        args = req.get("params", {}).get("arguments") or {}
        if name == "ping":
            reply(req, {"content": [{"type": "text", "text": "PONG-9"}]})
        elif name == "echo":
            reply(req, {"content": [{"type": "text",
                                     "text": "ECHO-" + str(args.get("text", ""))}]})
        else:
            reply(req, err={"code": -32602, "message": "unknown tool"})
    elif m == "resources/list":
        reply(req, {"resources": []})
    elif m == "prompts/list":
        reply(req, {"prompts": []})
    else:
        if "id" in req:
            reply(req, err={"code": -32601, "message": "no such method"})


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception:
            continue
        handle(req)


if __name__ == "__main__":
    main()
