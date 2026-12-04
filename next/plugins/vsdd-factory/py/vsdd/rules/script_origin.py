"""The rule ``script-origin`` ([[rule:script-origin]]; decision D36).

A locked recorder that fails open. On ``PostToolUse`` of ``Workflow`` it
appends one line to the session's launch record (O-LAUNCH in
tables/script-origin-checks.toml); on ``SessionStart`` of a cleared session it
notes the clear (decision D5); on ``PreToolUse`` it computes the verdict for an
acceptance call and for no other, and sets it as ``origin`` on the hook context
(O-VERDICT), where the runner's marker duty and the rule `step-results` read it
in the same call. A call the rule did not judge carries none, and no verdict is
a refusal at every place that reads one, so what the rule guards fails closed
while the rule itself only logs.

The one refusal the rule speaks itself (ORCH-158) is at the launch: a
``Workflow`` call that resumes a shipped workflow with the platform's own
resume (``resumeFromRunId``) is blocked before its first agent starts, with the
remedy to start the workflow again by its name — the survey continues the run
from its records, and a resumed script works against a run the product may
have closed, every step result of it refused. A resume whose script is not the
plugin's is not this rule's.

Its imports of the recorder's neighbours are lazy on purpose: a ``Bash`` call
that is no ``vsdd`` call returns after the caller test and imports nothing of
them ([[rule:script-origin]]; the lint test ``RN::lazy``). It reads no
configuration and no environment variable: the verdict's inputs are the
payload and the session's records (O-LOCK, the syntax-tree lint).
"""

from __future__ import annotations

from ..hooks.model import EVENT_WORKFLOW_LAUNCH_UNREAD, EVENT_WORKFLOW_LAUNCHED

__all__ = ["check"]

#: The block code of the refusal at the launch (ORCH-158).
PLATFORM_RESUME = "platform_resume"

_REMEDY = (
    "Start it again by its name: /vsdd-factory:{workflow} (the survey "
    "continues the run from its records)."
)


def check(ctx, cfg):
    """The rule's one entry point. Prints nothing; the return value is
    ``None`` on every path but the one refusal at the launch, whose block is
    the rule's own (ORCH-158)."""
    if ctx.event == "PostToolUse":
        _record(ctx)
    elif ctx.event == "SessionStart":
        _begun(ctx)
    elif ctx.event == "PreToolUse":
        if ctx.tool == "Workflow":
            return _resume_refusal(ctx)
        _judge(ctx)
    return None


def _record(ctx) -> None:
    """O-LAUNCH: one line for the ``Workflow`` call the tool accepted, and the
    event beside it. Nothing a launch shows stops the run: a person's own
    script launches as before."""
    if ctx.tool != "Workflow":
        return
    from ..hooks import origin as _origin
    from ..hooks import launches as _launches
    from ..hooks.caller import PLUGIN_ROOT
    from ..hooks.launches import LaunchesUnreadable
    from ..hooks.workflow_manifest import ManifestUnreadable, read as read_manifest

    manifest = None
    try:
        manifest = read_manifest(PLUGIN_ROOT)
    except ManifestUnreadable:
        manifest = None  # the line says so; the run's steps meet no_reference
    # The read is the caller's (O-LAUNCH): a launch by name alone carries no
    # script text, so the saved copy the response names is read here and its
    # text handed in; a payload with a script, or with no usable copy named,
    # gets the empty text and the line it always made.
    line, unread = _origin.launch_line(
        ctx.raw,
        manifest,
        ts=_launches.stamp(),
        saved_script=_origin.saved_copy_text(ctx.raw),
    )
    try:
        _launches.append(ctx.root, ctx.session_id, line)
    except (LaunchesUnreadable, OSError):
        # One append, one handler (WR-origin-verdict-C2-2): launch_line
        # returns only lines the writer accepts, so the append raises when the
        # write itself cannot — an unsafe session id, which is
        # ``LaunchesUnreadable``, or a record that cannot be written, which is
        # ``OSError``. No line anywhere either way, and the two faults part
        # where the run's steps read them: the step's payload carries the same
        # unsafe id, so O-VERDICT's second row answers platform_unrecognised;
        # a write that failed left no record, so the run's steps meet
        # no_launch_record, as O-LAUNCH says. ``failed`` says what could not
        # be written — the launch line here, the began line in ``_begun``
        # (WR-origin-report-C1-4) — so the report counts only launch faults.
        ctx.log(EVENT_WORKFLOW_LAUNCH_UNREAD, "warn", reason="write", failed="launch")
        return
    if unread:
        ctx.log(EVENT_WORKFLOW_LAUNCH_UNREAD, "warn", reason=unread)
        return
    ctx.log(
        EVENT_WORKFLOW_LAUNCHED,
        "info",
        run=line["run"],
        workflow=line["workflow"],
        resume=line["resume"],
        keys=line["keys"],
    )


def _begun(ctx) -> None:
    """The session began again (decision D5): one line noting the clear, so
    the surviving run's steps are told ``session_cleared`` and not
    ``platform_unrecognised``. Any other source writes nothing; a fault here
    is logged and the briefing is unchanged."""
    if ctx.raw.get("source") != "clear":
        return
    try:
        from ..hooks import launches as _launches

        _launches.append(
            ctx.root,
            ctx.session_id,
            {
                "v": 1,
                "ts": _launches.stamp(),
                "session_id": ctx.session_id,
                "began": "clear",
            },
        )
    except Exception:
        ctx.log(EVENT_WORKFLOW_LAUNCH_UNREAD, "warn", reason="write", failed="began")


def _judge(ctx) -> None:
    """O-VERDICT: the verdict for an acceptance call, and for no other, set as
    ``origin`` on the hook context — never overwritten, never an empty
    default: a call the rule did not judge carries no verdict."""
    command = None
    if ctx.tool == "Bash":
        command = ctx.command
        if command is None:
            return
        from ..hooks.caller import is_vsdd_call

        if not is_vsdd_call(command):
            return  # a Bash call that is no vsdd call: nothing else is read
    elif ctx.tool != "StructuredOutput":
        return
    from ..hooks import origin as _origin

    if not _origin.is_acceptance_call(ctx):
        return
    _record_late(ctx)
    # The wait is paid once per call (C2-2): the judge reads the record only
    # past the rows that run without it, and those all hold when the call
    # has one tie — and with one tie the late read above has already waited
    # the wait of O-VERDICT on this very record and found no entry for the
    # run (had it found one, or written one, the judge's first read meets
    # it). The judge therefore reads what the record now holds without
    # waiting again: the miss path, a recordless run, slept twice inside
    # the deadline before.
    ctx.origin = _origin.judge(ctx.raw, ctx.root, wait=0.0)


def _record_late(ctx) -> None:
    """The recorder's second chance (ORCH-163): at the first acceptance call
    of a run whose line the session's record holds not, the run's saved copy
    is read and the launch line written then, marked late — the recorder does
    not depend on one ``PostToolUse`` call, whose capture under load the
    platform sometimes cancels. Only a copy the manifest names writes: a copy
    missing, unreadable or of no shipped workflow leaves the judge to the
    rows, whose answer for a recordless run is the truthful one."""
    from ..hooks import launches as _launches
    from ..hooks import origin as _origin

    line = _origin.late_line(ctx.raw, ctx.root, ts=_launches.stamp())
    if line is None:
        return
    try:
        _launches.append(ctx.root, ctx.session_id, line)
    except Exception:
        return  # a record that cannot take the line leaves the judge to the rows


# --- the refusal at the launch (ORCH-158) ---------------------------------------


def _resume_refusal(ctx):
    """The platform's own resume of a shipped workflow, refused before the
    first agent starts (ORCH-158): the call carries ``resumeFromRunId`` and
    the script it runs digests to a name in the manifest — the plugin's own
    workflow — so the resumed agents work against a run the product may have
    closed and every step result of theirs is refused. The block's remedy is
    the way back the product keeps: the workflow started again by its name,
    the survey continuing the run from its records. Every other resume — a
    script of the session's own, an edited copy, a call with no readable
    script — is not this rule's: the launch is recorded, and the judge reads
    the launch as anywhere else."""
    tool_input = ctx.tool_input if isinstance(ctx.tool_input, dict) else {}
    run = tool_input.get("resumeFromRunId")
    if not isinstance(run, str) or not run:
        return None
    text = _resume_script_text(ctx, run)
    if not text:
        return None  # no readable script of the call: nothing is judged here
    from ..hooks import workflow_manifest as WM
    from ..hooks.caller import PLUGIN_ROOT

    try:
        workflow = WM.read(PLUGIN_ROOT).name_of(WM.text_digest(text)[0])
    except Exception:
        return None  # the manifest unreadable: the judge's word later, not a block here
    if not workflow:
        return None  # a script that is not the plugin's is not this rule's
    from ..hooks.model import Block

    return [
        Block(
            PLATFORM_RESUME,
            f"this Workflow call continues the run {run} with the platform's own "
            f"resume of the shipped workflow {workflow}; a resumed script works "
            "against a run the product may have closed, and every step result of "
            "it is refused.",
            _REMEDY.format(workflow=workflow),
        )
    ]


def _resume_script_text(ctx, run: str) -> str:
    """The text the resume runs: the payload's own script when it carries
    one, else the file its ``scriptPath`` names, resolved against the
    payload's cwd — the session's own edited copy, wherever the platform
    keeps it, is what the resume would run, and a resume of a script that is
    not the plugin's is not this rule's. The run's saved copy is read only
    when the call names neither: the one copy that ends ``-<run>.js`` in the
    session folder's ``workflows/scripts/``, its listing and its read the
    recorder's own (:mod:`vsdd.hooks.origin`). ``""`` when nothing usable is
    there."""
    import os

    from ..hooks import origin as _origin

    tool_input = ctx.tool_input if isinstance(ctx.tool_input, dict) else {}
    script = tool_input.get("script")
    if isinstance(script, str) and script:
        return script
    path = tool_input.get("scriptPath")
    if isinstance(path, str) and path:
        cwd = ctx.raw.get("cwd") if isinstance(ctx.raw, dict) else ""
        cwd = cwd if isinstance(cwd, str) and cwd else ""
        resolved = os.path.join(cwd, path) if cwd and not os.path.isabs(path) else path
        return _origin.read_capped(resolved)
    transcript = ctx.raw.get("transcript_path") if isinstance(ctx.raw, dict) else None
    if not isinstance(transcript, str) or not transcript.endswith(".jsonl"):
        return ""
    copies = _origin.saved_copies_of(transcript[: -len(".jsonl")], run)
    if len(copies) != 1:
        return ""
    return _origin.read_capped(
        os.path.join(transcript[: -len(".jsonl")], "workflows", "scripts", copies[0])
    )
