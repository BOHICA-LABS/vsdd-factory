"""The ``origin.install`` row of ``vsdd doctor`` (O-INSTALL in
tables/script-origin-proof-checks.toml; plan origin-manifest.md 3.3).

One row, one function: :func:`install` reads nothing itself — it turns
:func:`vsdd.hooks.workflow_manifest.install_report`'s lines into the table's
:class:`Line` grammar. It never raises and never gives ``fail``: the row
refuses nothing, so the exit status is left alone. Its one broad
``except`` around the call of :func:`install_report` is 5.1's row for the
row's own answer, as WR-origin-manifest-17 records it, and is held by a
test of its own.

Until origin-verdict (P4) wires the PostToolUse tool for ``Workflow``, the
shipped ``hooks.json`` holds no wire, so every install shows the
``origin.install.wire`` warning; the line is one of this stage's known
lines, and it disappears with P4's wiring (WR-origin-manifest-13).
"""

from __future__ import annotations

from .table import Line

__all__ = ["TESTED_THROUGH", "install"]

#: The Claude Code version this plugin was tested through. Empty until
#: origin-proof measures a genuine run on Linux (ledger D36-16: the macOS leg
#: agreed in probe round 9); while it is empty the row answers ``unmeasured``.
TESTED_THROUGH = ""


def install(env) -> list:
    """O-INSTALL's lines, one :class:`Line` each: ``origin.install.<subject>``
    with ``:`` as ``.`` (``origin.install.script`` alone when the name is no
    script name), ``ok`` for ``matches``, ``unmeasured`` for ``unmeasured``
    and ``unreadable``, else ``warn``, the text as the summary and the
    subject and state in ``data``."""
    from ..hooks import workflow_manifest
    from . import checks_machine

    try:
        report = workflow_manifest.install_report(
            env.plugin_root,
            claude_version=checks_machine.claude_version(env.environ)["version"],
            tested_through=TESTED_THROUGH,
            environ=env.environ,
        )
    except Exception as exc:  # never raises: the exit status is left alone
        return [Line("origin.install", "unmeasured",
                     f"the installed plugin could not be inspected: {type(exc).__name__}")]
    lines = []
    for subject, state, text in report:
        name = subject.split(":", 1)[1] if ":" in subject else ""
        ident = "origin.install." + subject.replace(":", ".")
        if name and not workflow_manifest.NAME_RE.fullmatch(name):
            ident = "origin.install.script"
        if state == "matches":
            status = "ok"
        elif state in ("unmeasured", "unreadable"):
            status = "unmeasured"
        else:
            status = "warn"
        lines.append(Line(ident, status, text, fix="",
                          data={"subject": subject, "state": state}))
    return lines
