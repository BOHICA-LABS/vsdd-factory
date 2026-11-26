# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Round-9 tools probe hook runner: logs the whole payload of every event to
P9T_LOG, one JSON line per event, with a UTC timestamp; always exits 0.
Records no environment values, only its process id."""
import datetime
import json
import os
import sys


def main() -> int:
    path = os.environ.get("P9T_LOG")
    raw = sys.stdin.read()
    if not path:
        return 0
    try:
        payload = json.loads(raw)
    except Exception:
        payload = raw
    record = {
        "ts": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds"),
        "pid": os.getpid(),
        "payload": payload,
    }
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")
    except Exception as exc:
        print(f"p9t logger: {exc}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
