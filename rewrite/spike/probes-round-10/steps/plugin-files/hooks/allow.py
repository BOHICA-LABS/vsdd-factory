# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Round-10 probe allow hook: answers every PreToolUse with permissionDecision
allow when P10_ALLOW=1, so a headless default-mode session can run the probe
steps. Prints nothing otherwise. Always exits 0."""
import json
import os
import sys


def main() -> int:
    if os.environ.get("P10_ALLOW") != "1":
        return 0
    try:
        json.loads(sys.stdin.read())
    except Exception:
        return 0
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "allow",
        }
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
