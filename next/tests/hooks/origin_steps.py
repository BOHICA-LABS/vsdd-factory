"""The shipped-call session of the hook-runner tests (RS P5, form F4; plan
widen/wave-4/origin-refusals.md 3.5).

:data:`SHIPPED_ROW` is the stand-in rule a fixture registry carries so a
call whose payload sends a step identity is judged as a step of a shipped
run; :func:`session` builds the session folder, the launch record through
the real recorder and the saved copy that the real judge
(``vsdd.hooks.origin.judge``) reads — a shipped launch by name, or, with
``shipped=False``, the improvised launch of the same shape.
"""

from __future__ import annotations

from pathlib import Path

from vsdd.hooks.model import RuleEntry

__all__ = ["SHIPPED_ROW", "session"]

#: The stand-in row: form F3. Its module sets ``ctx.origin`` to the shipped
#: verdict, what the real rule's judge answers for a session :func:`session`
#: builds.
SHIPPED_ROW = RuleEntry(
    id="script-origin",
    on=(("PreToolUse", ("StructuredOutput",)), ("PreToolUse", ("Bash",))),
    kind="recorder",
    fail="open",
    locked=True,
    summary="stand-in: sets the shipped verdict of a shipped run's step",
    module="tests.hooks.origin_standin",
)


def session(tmp, root, *, shipped: bool = True, keys: tuple[str, ...] = ("name",),
            session_id: str, agent_id: str, run: str) -> dict:
    """The payload keys of a step of the run ``run``: ``session_id``,
    ``agent_id`` and the ``transcript_path`` of a session folder whose
    records judge ``shipped``. The launch goes through the real recorder
    with the text of the plugin's ``story.js`` (edited when ``shipped`` is
    false); the step's transcript lies in the run directory; the saved copy
    is there unless ``scriptPath`` is a key."""
    folder = Path(tmp) / f"session-{agent_id or 'main'}"
    (folder / "subagents" / "workflows" / run).mkdir(parents=True, exist_ok=True)
    transcript = folder.with_name(folder.name + ".jsonl")
    transcript.write_text("", encoding="utf-8")
    (folder / "subagents" / "workflows" / run / f"agent-{agent_id}.jsonl").write_text(
        "", encoding="utf-8"
    )

    from vsdd.hooks import launches
    from vsdd.hooks import origin as ORIGIN
    from vsdd.hooks.caller import PLUGIN_ROOT
    from vsdd.hooks.workflow_manifest import read as read_manifest

    text = (PLUGIN_ROOT / "workflows" / "story.js").read_text(encoding="utf-8")
    if not shipped:
        text += "\n// improvised: the session's own copy\n"
    tool_input = {"script": text}
    for key in keys:
        if key == "scriptPath":
            tool_input["scriptPath"] = "scripts/own-copy.js"
        elif key == "resumeFromRunId":
            tool_input["resumeFromRunId"] = run
        elif key == "name":
            tool_input["name"] = "vsdd-factory:story"
        else:
            tool_input[key] = "x"
    payload = {
        "session_id": session_id,
        "tool_input": tool_input,
        "tool_response": {"runId": run},
    }
    manifest = None
    try:
        manifest = read_manifest(PLUGIN_ROOT)
    except Exception:
        manifest = None
    line, _unread = ORIGIN.launch_line(payload, manifest, ts=launches.stamp())
    launches.append(root, session_id, line)
    if "scriptPath" not in keys:
        scripts = folder / "workflows" / "scripts"
        scripts.mkdir(parents=True, exist_ok=True)
        (scripts / f"story-{run}.js").write_text(
            text, encoding="utf-8"
        )
    return {
        "session_id": session_id,
        "agent_id": agent_id,
        "transcript_path": str(transcript),
    }
