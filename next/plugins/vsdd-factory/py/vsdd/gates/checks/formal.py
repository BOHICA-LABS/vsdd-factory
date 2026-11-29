"""The release gate's formal checks (plan gate-release.md 3.6, D12): the
``harness`` row over the properties in scope, and the ``proofs`` and
``fuzz`` commands.

``harness`` is due when the D12 set is not empty and passes when every
property in it has a harness: a tracked ``harness``-class file at the
measured commit that names its id as a whole token. ``proofs`` runs
``commands.proofs`` when the set holds a ``proof`` or ``model-check``
property; ``fuzz`` runs ``commands.fuzz`` with ``{seconds}`` filled from
``limits.fuzz_seconds`` (RG3 Q5) when it holds a ``fuzz`` one. ``proven``
is the set, when the three rows pass; ``unit``, ``property`` and ``manual``
properties are listed, never proven (GR-4).
"""

from __future__ import annotations

from ...state.store import root_of
from .. import treejob
from . import command_row, properties, repro

__all__ = ["HARNESS", "PROOFS", "FUZZ"]


def _harness_due(scope) -> str:
    answer = properties.due(scope)
    if answer.props or answer.problems:
        # a property file that does not load is due loudly (5.1 h): the row
        # runs and the judge fails naming the file — never a pass blind to it
        return ""
    return "no verification property of the range is due"


def _harness_commands(scope) -> list:
    return []  # judged from the tree the gate measures (D12); no command runs


def _harness_judge(scope, ran) -> treejob.Outcome:
    answer = properties.due(scope)
    failures = list(answer.problems)
    findings = []
    harnessed = properties.harnessed(scope.tree, scope.config, answer.ids)
    missing = [one for one in answer.props if one[0] not in harnessed]
    for ident, _method, rel in missing:
        line = (f"harness: property {ident} has no harness: a tracked file under "
                f"paths.harness must name {ident}")
        failures.append(line)
        findings.append(
            treejob.finding(
                scope,
                "harness",
                title=f"property {ident} has no harness",
                observed=line,
                repro=repro("vsdd", root=root_of(scope.root),
                            shell="list verification-property"),
                path=rel,
                clause=f"harness:{ident}",
                category="formal",
                level="integration",
                owner="verifier",
                expected=f"a tracked harness file names {ident}",
                suggestion="write the harness, or withdraw the property",
            )
        )
    metrics = {
        "properties": answer.ids,
        "listed": list(answer.manual),
    }
    return treejob.Outcome(failures=failures, findings=findings, metrics=metrics)


HARNESS = treejob.Check("harness", _harness_due, _harness_commands, _harness_judge,
                        fix_group="formal")


def _proofs_due(scope) -> str:
    methods = {one[1] for one in properties.due(scope).props}
    if methods & {"proof", "model-check"}:
        return ""
    return "no proof or model-check property of the range is due"


PROOFS = command_row("proofs", "proofs", _proofs_due, category="formal")


def _fuzz_due(scope) -> str:
    methods = {one[1] for one in properties.due(scope).props}
    if "fuzz" in methods:
        return ""
    return "no fuzz property of the range is due"


def _fuzz_shell(scope) -> str:
    """``commands.fuzz`` with ``{seconds}`` filled from ``limits.fuzz_seconds``
    (RG3 Q5, P3COV-04 part 2)."""
    text = scope.config.command("fuzz")
    if not text:
        return ""
    return text.replace("{seconds}", str(scope.config.get("limits", "fuzz_seconds")))


FUZZ = command_row("fuzz", "fuzz", _fuzz_due, category="formal", shell=_fuzz_shell)
