#!/usr/bin/env python3
"""The facts plugin's one hook: each payload is appended to ``$OFACTS_LOG``
with what it computed in process (RP 5.4) -- the digest, length and code
points above 127 of ``tool_input.script`` and of the named file, the
directories holding the agent's transcript, and the session's own saved
copies, run records and run directories on disk: what a hook can see
while a run goes on (items 56, 57 and 59). It answers ``allow`` and
never raises."""

import hashlib
import json
import os
import sys
from pathlib import Path


def main() -> int:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw)
    except ValueError:
        payload = {"raw": raw[:200]}
    entry = {"payload": payload, "computed": _computed(payload, os.environ)}
    log = os.environ.get("OFACTS_LOG", "")
    if log:
        Path(log).parent.mkdir(parents=True, exist_ok=True)
        with open(log, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, sort_keys=True) + "\n")
    print(json.dumps({"continue": True, "suppressOutput": True}))
    return 0


def _computed(payload: dict, environ: dict) -> dict:
    tool_input = payload.get("tool_input") or {}
    script = tool_input.get("script")
    named = _named_file(payload, tool_input, environ)
    out = {
        "digest": None, "length": None, "above_ascii": None,
        "named": named, "named_digest": None, "named_above_ascii": None,
        "transcript_dirs": _transcript_dirs(payload),
        "copies": _on_disk(payload, "scripts"),
        "records": _on_disk(payload, "wf_"),
        "run_dirs": _run_dirs(payload),
    }
    if isinstance(script, str):
        data = script.encode("utf-8", "surrogatepass")
        out["digest"] = hashlib.sha256(data).hexdigest()
        out["length"] = len(data)
        out["above_ascii"] = sum(1 for ch in script if ord(ch) > 127)
    if named and Path(named).is_file():
        data = Path(named).read_bytes()
        out["named_digest"] = hashlib.sha256(data).hexdigest()
        out["named_above_ascii"] = sum(1 for ch in data.decode("utf-8", "replace") if ord(ch) > 127)
    return out


def _named_file(payload: dict, tool_input: dict, environ: dict) -> str:
    name = tool_input.get("name") or ""
    if not name:
        return ""
    stem = name.split(":")[-1]
    root = environ.get("CLAUDE_PLUGIN_ROOT", "")
    candidate = Path(root) / "workflows" / f"{stem}.js" if root else Path(f"workflows/{stem}.js")
    return str(candidate)


def _transcript_dirs(payload: dict) -> list:
    """The run directories that hold the payload's agent transcript, by
    the product's own ``ties()`` rule (item 56; WR-origin-proof-7): the
    directories under ``<transcript_path less .jsonl>/subagents/workflows/``
    that list ``agent-<agent_id>.jsonl`` -- the step's own ties, not
    every run directory beside the transcript. A payload of no agent id,
    or a transcript of no such directory, ties nothing."""
    transcript = payload.get("transcript_path") or ""
    agent_id = str(payload.get("agent_id") or "")
    if not transcript or not agent_id:
        return []
    here = Path(transcript)
    stem = here.name[:-len(".jsonl")] if here.name.endswith(".jsonl") else here.name
    session = here.parent / stem
    nested = session / "subagents" / "workflows"
    if not nested.is_dir():
        return []
    hits = set()
    for one in sorted(nested.iterdir()):
        if one.is_dir() and (one / f"agent-{agent_id}.jsonl").is_file():
            hits.add(str(one))
    return sorted(hits)


def _session_of_transcript(transcript: str) -> Path:
    """The session's own folder: ``<transcript_path less .jsonl>/`` (item
    56) -- the folder whose ``workflows/`` holds the run records and the
    saved copies, beside the transcript it belongs to."""
    here = Path(transcript)
    stem = here.name[:-len(".jsonl")] if here.name.endswith(".jsonl") else here.name
    return here.parent / stem


def _on_disk(payload: dict, kind: str) -> list:
    """The run records (``kind="wf_"``) and the saved copies
    (``kind="scripts"``) the session's own folder holds, each named
    relative to that folder: the records are the files
    ``workflows/wf_*.json``, the copies the files under
    ``workflows/scripts/`` (items 57, 59). The place and the name are
    matched, never a part of the absolute path -- a home or a project
    folder whose own name holds ``wf_`` or ``scripts`` adds nothing
    (ORCH-2334: a substring of the whole path made every session file a
    record or a copy)."""
    transcript = payload.get("transcript_path") or ""
    if not transcript:
        return []
    session = _session_of_transcript(transcript)
    if kind == "wf_":
        place, pattern = session / "workflows", "wf_*.json"
    elif kind == "scripts":
        place, pattern = session / "workflows" / "scripts", "*"
    else:
        return []
    if not place.is_dir():
        return []
    return [one.relative_to(session).as_posix()
            for one in sorted(place.glob(pattern)) if one.is_file()]


def _run_dirs(payload: dict) -> list:
    """The session's own run directories: the directories under
    ``subagents/workflows/`` of the session's own folder, each named
    relative to that folder (items 56, 57). From the launch on, the
    parent's run directory holds a step's transcript ``agent-<agent
    id>.jsonl`` at the step's first call, and a nested child makes no
    run directory of its own: its step's transcript sits in the
    parent's (item 59), so a directory whose name names another run is
    the mark of a child given a run of its own. The place and the name
    are matched, never a part of the absolute path."""
    transcript = payload.get("transcript_path") or ""
    if not transcript:
        return []
    session = _session_of_transcript(transcript)
    place = session / "subagents" / "workflows"
    if not place.is_dir():
        return []
    return [one.relative_to(session).as_posix()
            for one in sorted(place.iterdir()) if one.is_dir()]


if __name__ == "__main__":
    sys.exit(main())
