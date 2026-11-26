# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""P9-4: with P9T_ALLOW=1, answers every PreToolUse with permissionDecision
allow; otherwise exits silently. Appends its decision note to P9T_LOG."""
import datetime
import json
import os
import sys


def main() -> int:
    if os.environ.get("P9T_ALLOW") != "1":
        return 0
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw)
    except Exception:
        payload = {}
    decision = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "allow",
            "permissionDecisionReason": "p9t probe blanket allow",
        }
    }
    if os.environ.get("P9T_LOG"):
        note = {
            "note": "allow-emitted",
            "ts": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds"),
            "tool": payload.get("tool_name"),
            "input": payload.get("tool_input"),
        }
        with open(os.environ["P9T_LOG"], "a", encoding="utf-8") as fh:
            fh.write(json.dumps(note) + "\n")
    print(json.dumps(decision))
    return 0


if __name__ == "__main__":
    sys.exit(main())
