"""The wave gate's clone-fidelity check (plan wave-checks.md, sentence 3 of
the command's page; key ``commands.fidelity`` of P3COV-04).

Due when ``commands.fidelity`` is set, a ``[[component]]`` sets it
(WR-wave-checks-5: due, so the judge fails naming it), the wave holds a
``facade`` story, or a ``harness`` story of method ``clone-fidelity``
(WR-wave-checks-14: the kind decides, an overridden ``impl_method`` on a
facade story does not hide it). The tool cannot tell which files are a
clone's, so once the command is set it runs at every wave gate, in the
shared tree; it passes on exit 0 and no report is specified (D9).
"""

from __future__ import annotations

from . import command_row, component_sets

__all__ = ["CHECK"]


def _due(scope) -> str:
    if scope.config.command("fidelity"):
        return ""
    if component_sets(scope.config, "fidelity"):
        return ""  # due, so the judge fails naming the component commands
    for unit in scope.stories:
        kind = str(unit.get("kind", ""))
        if kind == "facade":
            return ""
        if kind == "harness" and str(unit.get("impl_method", "")) == "clone-fidelity":
            return ""
    return "commands.fidelity is not configured"


CHECK = command_row("fidelity", "fidelity", _due)
