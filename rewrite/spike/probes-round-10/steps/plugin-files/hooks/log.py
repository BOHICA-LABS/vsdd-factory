# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Round-10 steps-group probe hook logger.

Logs the whole payload of every event to P10_LOG, one JSON line per event,
UTC timestamp, with an "event" key. When P10_WATCH=1 and the event is one of
SubagentStart/PreToolUse/PostToolUse/SubagentStop, it also reads, at that
instant, every workflows/wf_*.json in the event's session folder (derived from
payload.transcript_path + payload.session_id) and appends a reduced "runrec"
record: the folder listing, per run record its size/mtime/status, every
workflow_agent entry reduced to {index,label,agentId,state,agentType}, the
entry whose agentId equals the payload's agent_id, and the first entry whose
label matches ^spike \\d+: (.+)$.

Records only the NAMES of the hook process's CLAUDECODE/CLAUDE_- variables,
never a value. Always exits 0.
"""
import datetime
import glob
import json
import os
import re
import sys

EVENTS_WATCHED = ("SubagentStart", "PreToolUse", "PostToolUse", "SubagentStop")


def now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds")


def read_run_records(sessdir: str, agent_id: str):
    out = {"session_folder": os.path.basename(sessdir.rstrip("/")), "workflows_dir_entries": None,
           "records": [], "watch": {"agent_id_from_payload": agent_id, "session_folder_read": sessdir}}
    wdir = os.path.join(sessdir, "workflows")
    try:
        out["workflows_dir_entries"] = sorted(os.listdir(wdir)) if os.path.isdir(wdir) else None
    except Exception as exc:
        out["workflows_dir_entries"] = f"LISTERR {type(exc).__name__}: {exc}"
        return out
    for path in sorted(glob.glob(os.path.join(wdir, "wf_*.json"))):
        rec = {"file": os.path.basename(path)}
        try:
            st = os.stat(path)
            rec["size_bytes"] = st.st_size
            rec["mtime_ns"] = st.st_mtime_ns
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
        except Exception as exc:
            rec["error"] = f"{type(exc).__name__}: {exc}"
            out["records"].append(rec)
            continue
        prog = data.get("workflowProgress") or []
        entries = [
            {"index": e.get("index"), "label": e.get("label"), "agentId": e.get("agentId"),
             "state": e.get("state"), "agentType": e.get("agentType")}
            for e in prog if isinstance(e, dict) and e.get("type") == "workflow_agent"
        ]
        rec["runId"] = data.get("runId")
        rec["status"] = data.get("status")
        rec["entries"] = entries
        rec["match_agentid"] = next(
            (e for e in entries if agent_id and e["agentId"] and e["agentId"] == agent_id), None)
        rec["match_spike_label"] = next(
            (e for e in entries if isinstance(e.get("label"), str) and re.match(r"^spike \d+: ", e["label"])),
            None)
        out["records"].append(rec)
    return out


def main() -> int:
    path = os.environ.get("P10_LOG")
    raw = sys.stdin.read()
    if not path:
        return 0
    try:
        payload = json.loads(raw)
    except Exception:
        payload = {"raw": raw}
    ev = payload.get("hook_event_name") if isinstance(payload, dict) else None
    record = {
        "ts": now_iso(),
        "event": ev,
        "payload": payload,
        "probe": {
            "pid": os.getpid(),
            "p10_envnames": sorted(
                k for k in os.environ
                if k == "CLAUDECODE" or k.startswith("CLAUDE_")),
        },
    }
    if os.environ.get("P10_WATCH") == "1" and isinstance(payload, dict) and ev in EVENTS_WATCHED:
        tp = payload.get("transcript_path") or ""
        sid = payload.get("session_id") or ""
        aid = payload.get("agent_id") or ""
        if tp and sid:
            sessdir = os.path.join(os.path.dirname(tp), sid)
            try:
                record["runrec_at_event"] = read_run_records(sessdir, aid)
            except Exception as exc:
                record["runrec_at_event"] = {"fatal": f"{type(exc).__name__}: {exc}"}
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")
    except Exception as exc:
        print(f"p10 logger: {exc}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
