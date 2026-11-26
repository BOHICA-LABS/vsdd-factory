#!/usr/bin/env python3
"""show-leg.py <leg> [<leg>...] — print the probe-relevant records of each leg:
SessionStart/Stop, every Bash tool_response stdout, and the env NAMES the hook
process saw. Never prints a variable value. Folds the home directory to ~."""
import json
import os
import sys

S = "/Users/home/.vsdd-probes/round-9-session.Dj8xfI"
HOME = os.path.expanduser("~")


def fold(text):
    return text.replace(HOME, "~")


def main():
    for leg in sys.argv[1:]:
        print(f"===== {leg}")
        path = f"{S}/logs/{leg}-hooklog.jsonl"
        if not os.path.exists(path):
            print("  (no hook log)")
        else:
            for line in open(path, encoding="utf-8"):
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                p = r.get("payload", {})
                ev = p.get("hook_event_name", "?")
                if ev == "PostToolUse":
                    tr = p.get("tool_response", {})
                    out = tr.get("stdout", "") if isinstance(tr, dict) else str(tr)
                    tool = p.get("tool_name", "?")
                    print(f"  [PostToolUse {tool}]")
                    for ln in fold(str(out)).splitlines():
                        print("    " + ln[:380])
                elif ev in ("SessionStart", "SessionEnd", "SubagentStop"):
                    print(f"  [{ev}] hookenv-names={' '.join(r['probe']['p9_envnames'])}")
        res = f"{S}/logs/{leg}-result.json"
        if os.path.exists(res) and os.path.getsize(res) > 0:
            try:
                j = json.load(open(res))
                print(f"  [result] cost={j.get('total_cost_usd')} dur={j.get('duration_ms')}")
                err = j.get("is_error")
                if err:
                    print(f"  [result] IS_ERROR: {fold(str(j.get('result')))[:300]}")
                denies = j.get("permission_denials") or []
                if denies:
                    print(f"  [result] permission_denials={len(denies)}")
            except Exception as e:
                print(f"  [result unreadable: {e}]")


if __name__ == "__main__":
    main()
