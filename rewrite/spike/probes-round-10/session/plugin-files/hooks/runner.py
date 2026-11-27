# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Round-10 probe hook runner (session group): logs the whole payload of every
event to P10_LOG, one JSON line per event, UTC timestamp. Records only the
NAMES of the hook process's CLAUDECODE/CLAUDE_- variables, never a value, plus
the value of the probe's own literal-valued variable R10P7 (empty when unset)
whose provenance the P10-7 legs trace. Always exits 0."""
import datetime
import json
import os
import sys


def main() -> int:
    path = os.environ.get("P10_LOG")
    raw = sys.stdin.read()
    if not path:
        return 0
    try:
        payload = json.loads(raw)
    except Exception:
        payload = raw
    probe = {
        "pid": os.getpid(),
        "p10_envnames": sorted(
            k for k in os.environ
            if k == "CLAUDECODE" or k.startswith("CLAUDE_")
        ),
        "p10_r10p7": os.environ.get("R10P7", ""),
    }
    record = {
        "ts": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds"),
        "payload": payload,
        "probe": probe,
    }
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")
    except Exception as exc:
        print(f"p10 logger: {exc}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
