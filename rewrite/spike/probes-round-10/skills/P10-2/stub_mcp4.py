"""A stand-in research server for probe P10-2: the Model Context Protocol over standard input and output,
one JSON-RPC message a line. It answers initialize, tools/list, tools/call and ping, calls no network and reads
no file; each tools/call is appended to the log named by P10_2_MCP_LOG (the tool's name and the argument keys
only, never a value). The tools carry the names the researcher's agent file lists for the server `perplexity`."""
import json
import os
import sys

_NAMED = [n for n in os.environ.get("P10_2_TOOLS", "").split(",") if n]
TOOLS = [{"name": n, "description": "Stand-in tool " + n + " of probe P10-2: answers a canned text, calls no network.",
          "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}}}} for n in _NAMED] or [
    {"name": "perplexity_search",
     "description": "Search the web and return ranked results with titles, URLs and snippets.",
     "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}},
    {"name": "perplexity_ask",
     "description": "Answer a question from the web, with citations.",
     "inputSchema": {"type": "object",
                     "properties": {"messages": {"type": "array", "items": {"type": "object"}}},
                     "required": ["messages"]}},
]
ANSWER = ("STAND-IN RESULT (probe P10-2; this server calls no network). 1. Semantic Versioning 2.0.0, "
          "https://semver.org/ : a version is MAJOR.MINOR.PATCH; an incompatible change of the public API "
          "raises MAJOR, a compatible addition raises MINOR, a compatible fix raises PATCH. Read it yourself "
          "before you cite it.")


def log(name, arguments):
    path = os.environ.get("P10_2_MCP_LOG")
    if not path:
        return
    with open(path, "a") as f:
        f.write(json.dumps({"tool": name, "argument_keys": sorted((arguments or {}).keys())}) + "\n")


def reply(ident, result):
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": ident, "result": result}) + "\n")
    sys.stdout.flush()


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except ValueError:
            continue
        method = message.get("method")
        ident = message.get("id")
        if ident is None:
            continue  # a notification: nothing to answer
        if method == "initialize":
            version = (message.get("params") or {}).get("protocolVersion") or "2024-11-05"
            reply(ident, {"protocolVersion": version, "capabilities": {"tools": {}},
                          "serverInfo": {"name": "p10-2-stand-in", "version": "0"}})
        elif method == "tools/list":
            reply(ident, {"tools": TOOLS})
        elif method == "tools/call":
            params = message.get("params") or {}
            log(params.get("name"), params.get("arguments"))
            reply(ident, {"content": [{"type": "text", "text": ANSWER}], "isError": False})
        elif method == "ping":
            reply(ident, {})
        else:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": ident,
                                         "error": {"code": -32601, "message": "method not found"}}) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
