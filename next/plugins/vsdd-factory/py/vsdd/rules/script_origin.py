"""The rule ``script-origin`` ([[rule:script-origin]]; decision D36).

A locked recorder that fails open: it refuses nothing itself. On
``PostToolUse`` of ``Workflow`` it appends one line to the session's launch
record (O-LAUNCH in tables/script-origin-checks.toml); on ``SessionStart`` of
a cleared session it notes the clear (decision D5); on ``PreToolUse`` it
computes the verdict for an acceptance call and for no other, and sets it as
``origin`` on the hook context (O-VERDICT), where the runner's marker duty and
the rule `step-results` read it in the same call. A call the rule did not judge
carries none, and no verdict is a refusal at every place that reads one, so
what the rule guards fails closed while the rule itself only logs.

Its imports of the recorder's neighbours are lazy on purpose: a ``Bash`` call
that is no ``vsdd`` call returns after the caller test and imports nothing of
them ([[rule:script-origin]]; the lint test ``RN::lazy``). It reads no
configuration and no environment variable: the verdict's inputs are the
payload and the session's records (O-LOCK, the syntax-tree lint).
"""

from __future__ import annotations

from ..hooks.model import EVENT_WORKFLOW_LAUNCH_UNREAD, EVENT_WORKFLOW_LAUNCHED

__all__ = ["check"]


def check(ctx, cfg):
    """The rule's one entry point. Prints nothing and exits 0 on every path;
    the return value is ``None`` on every path."""
    if ctx.event == "PostToolUse":
        _record(ctx)
    elif ctx.event == "SessionStart":
        _begun(ctx)
    elif ctx.event == "PreToolUse":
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
        # no_launch_record, as O-LAUNCH says.
        ctx.log(EVENT_WORKFLOW_LAUNCH_UNREAD, "warn", reason="write")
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
        ctx.log(EVENT_WORKFLOW_LAUNCH_UNREAD, "warn", reason="write")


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
    ctx.origin = _origin.judge(ctx.raw, ctx.root)
