"""The wave gate's three measured checks beyond suite, lint and build
(plan wave-checks.md, package G6a): ``mutation``, ``fidelity`` for clone
fidelity and ``ui``.

Each module here holds one :class:`vsdd.gates.treejob.Check` named
``CHECK``, joined to the wave gate's check table by one row line of
``vsdd.gates.gate_wave.CHECKS``. The rows and the shared row builder live
here; the readers of the module map and of a mutation report are
:mod:`modules` and :mod:`report`.
"""

from __future__ import annotations

from ...state.store import root_of
from .. import treejob

__all__ = ["NAMES", "ROWS", "command_row", "component_sets"]

#: The three checks of this package, in table order (plan 3.1).
NAMES = ("mutation", "fidelity", "ui")

#: The check-table rows, one line of ``gate_wave.CHECKS`` a row, in report
#: order after ``lint`` (ORDER.md 6.2, R2).
ROWS = (
    ("mutation", "vsdd.gates.checks.mutation:CHECK"),
    ("fidelity", "vsdd.gates.checks.fidelity:CHECK"),
    ("ui", "vsdd.gates.checks.ui:CHECK"),
)


def command_row(check: str, key: str, due) -> treejob.Check:
    """A check that is one configured command (plan 3.4): due is the caller's
    rule, the command is ``commands.<key>`` run once in the shared tree, and
    the verdict is the command's exit. The judge reads a ``[[component]]``
    that sets the key first (sentence 5 of the command's page: the check
    fails naming it, top-level key set or not), then the not-configured case,
    then the exit. ``ui.CHECK`` and ``fidelity.CHECK`` are a due rule and
    this; ``gate-release`` reuses them."""

    def commands(scope) -> list:
        shell = scope.config.command(key)
        if not shell:
            return []
        return [treejob.Cmd(check, shell)]

    def judge(scope, ran) -> treejob.Outcome:
        shell = scope.config.command(key)
        if component_sets(scope.config, key):
            line = f"{check}: a [[component]] sets commands.{key}: component commands are not built"
            return treejob.Outcome(
                failures=[line],
                findings=[
                    treejob.finding(
                        scope,
                        check,
                        title=f"a [[component]] sets commands.{key}",
                        observed=line,
                        repro=f"vsdd -C {root_of(scope.root)} config --json",
                        clause="component",
                        category="spec",
                        level="spec",
                        owner="architect",
                        expected=f"commands.{key} is set in .factory/factory.toml alone",
                        suggestion=("move the command out of the [[component]] into "
                                    ".factory/factory.toml"),
                    )
                ],
            )
        if not shell:
            line = (f"{check}: commands.{key} is not configured, and the check is due: "
                    "set it in .factory/factory.toml")
            return treejob.Outcome(
                failures=[line],
                findings=[
                    treejob.finding(
                        scope,
                        check,
                        title=f"commands.{key} is not configured",
                        observed=line,
                        repro=f"vsdd -C {root_of(scope.root)} config --json",
                        clause="unset",
                        category="spec",
                        level="spec",
                        owner="architect",
                        expected=f"commands.{key} holds the command the check runs",
                        suggestion="set it in .factory/factory.toml",
                    )
                ],
            )

        entry = ran.get(check)
        if entry is None or entry.code == -1:
            line = f"{check}: the command did not run"
            return treejob.Outcome(
                failures=[line],
                findings=[
                    treejob.finding(
                        scope,
                        check,
                        title=f"commands.{key} did not run",
                        observed=line,
                        repro=f"cd {scope.tree} && {shell}",
                        clause="not-run",
                        category="integration",
                        level="integration",
                        owner="implementer",
                        expected=f"commands.{key} runs at the wave gate",
                        suggestion="run the command in the integration tree and read its exit",
                    )
                ],
            )
        if entry.code != 0:
            line = f"{check}: commands.{key} failed (exit {entry.code})"
            return treejob.Outcome(
                failures=[line],
                findings=[
                    treejob.finding(
                        scope,
                        check,
                        title=f"commands.{key} failed",
                        observed=line,
                        repro=f"cd {entry.cwd} && {shell}",
                        clause=key,
                        category="integration",
                        level="integration",
                        owner="implementer",
                        expected=f"commands.{key} exits 0 on the integration head",
                        suggestion="read the command's output at .factory/local/tmp/",
                    )
                ],
            )
        return treejob.Outcome()

    return treejob.Check(check, due, commands, judge, fix_group="integration")


def component_sets(config, key: str) -> bool:
    """True when a ``[[component]]`` row sets ``commands.<key>`` (plan 1.3,
    sentence 5, WC-3): no gate reads component commands, so a due check whose
    key one sets fails naming them, whether or not the top-level key is set
    as well. The commands of a component live in its nested ``commands``
    table."""
    components = config.get("component") or []
    if not isinstance(components, list):
        return False
    for entry in components:
        if not isinstance(entry, dict):
            continue
        nested = entry.get("commands")
        if isinstance(nested, dict) and str(nested.get(key, "")):
            return True
    return False
