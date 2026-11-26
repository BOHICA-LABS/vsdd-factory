# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Round-8 probe hook runner: logs the whole payload of every event to
P8_LOG, one JSON line per event, with a UTC timestamp; always exits 0."""
import datetime
import json
import os
import sys


def main() -> int:
    path = os.environ.get("P8_LOG")
    raw = sys.stdin.read()
    if not path:
        return 0
    try:
        payload = json.loads(raw)
    except Exception:
        payload = raw
    probe = {
        "tmpdir": os.environ.get("TMPDIR"),
        "pid": os.getpid(),
        "p8_env": {
            k: v
            for k, v in sorted(os.environ.items())
            if k.startswith(("P8_", "VSDD_", "CLAUDE_PLUGIN"))
        },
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
        print(f"p8 logger: {exc}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
