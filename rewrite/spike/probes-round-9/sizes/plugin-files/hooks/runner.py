# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Round-9 probe hook runner, group sizes (vsdd-factory platform probes).

Stdlib only. Logs the WHOLE payload of every event to P9_LOG, one JSON line
per event, plus a probe block computed inside this process:

  - always: hook event, tool name, sorted tool_input keys;
  - with P9_WFDIR set and tool Workflow: on PreToolUse the keys alone; on
    PostToolUse the sha256 and length of tool_input.script as UTF-8, the
    sha256 and length of every *.js file in P9_WFDIR, equality, the first
    differing byte offset against the closest-length file, and the non-ASCII
    code points (name, count) of the script text and of the file text;
  - with P9_SNAP=1 and an agent_type in the payload (a step event): the
    session folder (transcript_path minus .jsonl), listings of workflows/,
    workflows/scripts/ and subagents/workflows/, and the whole content of
    every workflows/wf_*.json found at that instant.

Writes nothing to stdout, decides nothing, exits 0; a failure of the probe
block is logged as probe.error instead of breaking the run.
"""
import datetime
import glob
import hashlib
import json
import os
import sys


def code_points_over_127(text: str) -> dict:
    out: dict[int, int] = {}
    for ch in text:
        cp = ord(ch)
        if cp > 127:
            out[cp] = out.get(cp, 0) + 1
    return {str(k): v for k, v in sorted(out.items())}


def sha_and_len(data: bytes) -> dict:
    return {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}


def digest_block(payload: dict, wfdir: str) -> dict:
    ti = payload.get("tool_input") or {}
    block: dict = {"wfdir": sorted(os.listdir(wfdir))}
    script = ti.get("script")
    if not isinstance(script, str):
        block["script"] = "absent"
        return block
    sb = script.encode("utf-8", "surrogatepass")
    block["script"] = dict(sha_and_len(sb), code_points_over_127=code_points_over_127(script))
    files: dict = {}
    for path in sorted(glob.glob(os.path.join(wfdir, "*.js"))):
        data = open(path, "rb").read()
        ent = dict(sha_and_len(data))
        try:
            ent["code_points_over_127"] = code_points_over_127(data.decode("utf-8"))
        except UnicodeDecodeError as exc:
            ent["decode"] = repr(exc)
        if ent["sha256"] == block["script"]["sha256"]:
            ent["equal_sha256"] = True
        else:
            same = min(len(data), len(sb))
            off = next((i for i in range(same) if data[i] != sb[i]), None)
            ent["equal_sha256"] = False
            ent["first_diff_offset_same_length_prefix"] = off
        files[os.path.basename(path)] = ent
    block["files"] = files
    return block


def snapshot_block(payload: dict) -> dict:
    tp = payload.get("transcript_path", "")
    folder = tp[: -len(".jsonl")] if tp.endswith(".jsonl") else tp
    block: dict = {"folder_ls": "<no transcript_path>" if not folder else "<set>"}
    if not folder:
        return block

    def listing(rel: str):
        p = os.path.join(folder, rel)
        return sorted(os.listdir(p)) if os.path.isdir(p) else "<absent>"

    block["workflows"] = listing("workflows")
    block["workflows_scripts"] = listing(os.path.join("workflows", "scripts"))
    block["subagents_workflows"] = listing(os.path.join("subagents", "workflows"))
    records = {}
    for path in sorted(glob.glob(os.path.join(folder, "workflows", "wf_*.json"))):
        try:
            records[os.path.basename(path)] = json.load(open(path, encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            records[os.path.basename(path)] = "unreadable: " + repr(exc)
    block["wf_records"] = records
    return block


def main() -> None:
    payload = json.load(sys.stdin)
    if not isinstance(payload, dict):
        payload = {"payload": payload}
    probe: dict = {"event": payload.get("hook_event_name"), "tool": payload.get("tool_name")}
    try:
        probe["tool_input_keys"] = sorted((payload.get("tool_input") or {}).keys())
    except Exception as exc:  # noqa: BLE001
        probe["tool_input_keys"] = "error: " + repr(exc)
    wfdir = os.environ.get("P9_WFDIR", "")
    try:
        if payload.get("tool_name") == "Workflow" and wfdir and os.path.isdir(wfdir):
            probe["digest"] = digest_block(payload, wfdir)
    except Exception as exc:  # noqa: BLE001
        probe["digest_error"] = repr(exc)
    try:
        if os.environ.get("P9_SNAP") == "1" and payload.get("agent_type"):
            probe["snapshot"] = snapshot_block(payload)
    except Exception as exc:  # noqa: BLE001
        probe["snapshot_error"] = repr(exc)
    record = {
        "ts": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds"),
        "payload": payload,
        "probe": probe,
    }
    path = os.environ.get("P9_LOG")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001
        pass
    sys.exit(0)
