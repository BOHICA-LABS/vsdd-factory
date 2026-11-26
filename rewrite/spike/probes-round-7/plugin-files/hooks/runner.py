# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Round-6 probe hook runner (vsdd-factory platform probes).

Logs the WHOLE payload of every event to P7_LOG, one JSON line per event,
with a UTC timestamp. Decides nothing unless P7_GATE=1.

On every PreToolUse/PostToolUse of a step (payload carries agent_type) it also
records, at that instant, from inside this process (stdlib only, no network):
  - the session folder (transcript_path minus .jsonl) and listings of its
    workflows/, workflows/scripts/ and subagents/workflows/ directories;
  - the whole content of every workflows/wf_*.json found;
  - which run record's workflowProgress lists this step's agent_id, and which
    subagents/workflows/<run>/ directory already holds agent-<agent_id>.jsonl;
  - the byte comparison of the file at the matched record's scriptPath against
    every *.js in the plugin's workflows/ directory (P7_WFDIR), timed.
With P7_GATE=1 a PreToolUse Bash call whose comparison matched no plugin file
is refused with exit 2 and a message on stderr (leg D).
"""
import datetime
import glob
import json
import os
import sys
import time


def out(obj: dict) -> None:
    print(json.dumps(obj))


def log_record(event: dict, probe: dict) -> None:
    path = os.environ.get("P7_LOG")
    if not path:
        return
    record = {
        "ts": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds"),
        "payload": event,
        "probe": probe,
    }
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record) + "\n")


def session_folder(payload: dict) -> str:
    tp = payload.get("transcript_path", "")
    return tp[: -len(".jsonl")] if tp.endswith(".jsonl") else tp


def dir_list(base: str, rel: str) -> list[str] | str:
    p = os.path.join(base, rel)
    if not os.path.isdir(p):
        return "<absent>"
    return sorted(os.listdir(p))


def read_wf_records(folder: str) -> tuple[list[str], dict[str, str]]:
    wfdir = os.path.join(folder, "workflows")
    if not os.path.isdir(wfdir):
        return [], {}
    names = sorted(n for n in os.listdir(wfdir) if n.startswith("wf_") and n.endswith(".json"))
    contents = {}
    for n in names:
        try:
            with open(os.path.join(wfdir, n), "r", encoding="utf-8") as fh:
                contents[n] = fh.read()
        except OSError as exc:
            contents[n] = f"<unreadable: {exc}>"
    return names, contents


def runs_holding_transcript(folder: str, agent_id: str) -> list[str]:
    """Names of run ids whose subagents dir already holds agent-<id>.jsonl."""
    base = os.path.join(folder, "subagents", "workflows")
    if not os.path.isdir(base):
        return []
    found = []
    for run_dir in sorted(os.listdir(base)):
        if os.path.isfile(os.path.join(base, run_dir, f"agent-{agent_id}.jsonl")):
            found.append(run_dir)
    return found


def step_probe(payload: dict) -> dict:
    t0 = time.perf_counter()
    folder = session_folder(payload)
    aid = str(payload.get("agent_id", ""))
    wf_names, wf_raw = read_wf_records(folder)
    matched = None
    match_state = None
    for name in wf_names:
        try:
            rec = json.loads(wf_raw[name])
        except json.JSONDecodeError:
            continue
        for ent in rec.get("workflowProgress") or []:
            if isinstance(ent, dict) and str(ent.get("agentId", "")) == aid:
                matched = name
                match_state = ent.get("state")
                break
        if matched:
            break
    runs = runs_holding_transcript(folder, aid)
    # Candidate sources of "the script text of the run this step belongs to",
    # in priority order: the run record's scriptPath, then the saved copies
    # workflows/scripts/<name>-<run id>.js of every run whose subagents
    # directory already holds this agent's transcript.
    candidates: list[dict] = []
    script_path_on_disk = False
    script_field_matches_saved = None
    if matched:
        try:
            rec = json.loads(wf_raw[matched])
            sp = rec.get("scriptPath")
            if sp and os.path.isfile(sp):
                script_path_on_disk = True
                candidates.append({"source": "run-record-scriptPath", "run": matched, "path": sp})
                if isinstance(rec.get("script"), str):
                    try:
                        with open(sp, "rb") as fh:
                            script_field_matches_saved = (
                                rec["script"].encode("utf-8") == fh.read()
                            )
                    except OSError:
                        pass
        except (json.JSONDecodeError, OSError):
            pass
    for rid in runs:
        pat = os.path.join(folder, "workflows", "scripts", f"*-{rid}.js")
        for sp in sorted(glob.glob(pat)):
            candidates.append({"source": "saved-copy", "run": rid, "path": sp})
    comparison: list[dict] = []
    wfdir = os.environ.get("P7_WFDIR", "")
    plugin_files = sorted(glob.glob(os.path.join(wfdir, "*.js"))) if wfdir else []
    for cand in candidates:
        try:
            with open(cand["path"], "rb") as fh:
                sb = fh.read()
        except OSError:
            continue
        for pf in plugin_files:
            try:
                with open(pf, "rb") as fh:
                    pb = fh.read()
            except OSError:
                continue
            comparison.append(
                {
                    "run": cand["run"],
                    "source": cand["source"],
                    "script_file": os.path.basename(cand["path"]),
                    "against": os.path.basename(pf),
                    "equal": (sb == pb),
                    "bytes": len(sb),
                }
            )
    probe = {
        "kind": "step-call",
        "agent_id": aid,
        "agent_type": payload.get("agent_type"),
        "session_folder": folder,
        "lists": {
            "workflows": dir_list(folder, "workflows"),
            "workflows_scripts": dir_list(folder, os.path.join("workflows", "scripts")),
            "subagents_workflows": dir_list(folder, os.path.join("subagents", "workflows")),
        },
        "wf_files": wf_names,
        "wf_contents": wf_raw,
        "matched_run": matched,
        "matched_agent_state": match_state,
        "runs_with_own_transcript": runs,
        "scriptPath_on_disk": script_path_on_disk,
        "script_field_matches_saved": script_field_matches_saved,
        "candidates": candidates,
        "comparison": comparison,
        "any_equal": any(c["equal"] for c in comparison),
        "elapsed_ms": round((time.perf_counter() - t0) * 1000, 2),
    }
    return probe


def workflow_call_probe(kind: str, event: dict) -> dict:
    ti = event.get("tool_input") or {}
    keys = sorted(ti.keys()) if isinstance(ti, dict) else []
    return {
        "kind": kind,
        "tool_input_keys": keys,
        "has_name": "name" in keys,
        "has_script": "script" in keys,
        "has_scriptPath": "scriptPath" in keys,
    }


def main() -> int:
    raw = sys.stdin.read()
    try:
        event = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        event = {"_unparsed": raw[:200]}

    name = event.get("hook_event_name", "")
    tool = event.get("tool_name", "")

    probe: dict = {"kind": "other"}
    if tool == "Workflow" and name in ("PreToolUse", "PostToolUse"):
        probe = workflow_call_probe("workflow-call-" + name.lower(), event)
    elif name in ("PreToolUse", "PostToolUse") and event.get("agent_type"):
        probe = step_probe(event)
        if (
            os.environ.get("P7_GATE") == "1"
            and name == "PreToolUse"
            and tool == "Bash"
            and not probe.get("any_equal")
        ):
            log_record(event, probe)
            print(
                "P6-GATE: this call is not a step of a shipped plugin workflow "
                "(the run's script does not match any file the plugin ships). "
                "Stop; do not retry; report this message as the step's result.",
                file=sys.stderr,
            )
            return 2

    log_record(event, probe)
    return 0


if __name__ == "__main__":
    sys.exit(main())
