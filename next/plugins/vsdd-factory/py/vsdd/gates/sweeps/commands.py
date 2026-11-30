"""The sweep's two command checks (plan gate-sweep.md 3.4, sentence 2;
RESOLUTIONS-gates Q5): ``audit`` and ``bench``.

Each is one configured command run once in the integration tree at the
integration head, judged by its exit status; the tool reads no audit report
and no benchmark report (D4). ``commands.bench`` names ``{report}`` — the
gate puts the quoted path of a file of its own there and keeps the report
beside the record, but does not read it: the release gate's ``perf`` is the
comparison.
"""

from __future__ import annotations

from dataclasses import replace

from ..checks import command_row
from ..checks import component_sets, reports

__all__ = ["AUDIT", "BENCH"]


def _due(key: str):
    def due(scope) -> str:
        if scope.config.command(key) or component_sets(scope.config, key):
            # a [[component]] that sets the key is due too (5.1 g), so the
            # judge fails naming it (WR-gate-sweep-4)
            return ""
        return f"commands.{key} is not configured (set it and the check measures)"

    return due


#: The dependency audit: ``commands.audit`` in the shared tree, exit status
#: only (5.4 (1)). An audit that exits 0 while it reports passes is GS-6, the
#: ledger's entry — no grammar is read here.
AUDIT = replace(command_row("audit", "audit", _due("audit")), fix_group="")

#: The benchmark: ``commands.bench`` naming ``{report}`` (Q5), judged by exit
#: status; never ``perf.CHECK`` — a sweep's scope has ``base == head``, so a
#: regression check would compare a run with itself.
BENCH = replace(
    command_row("bench", "bench", _due("bench"),
                shell=reports.shell("bench", "bench", "json")),
    fix_group="",
)
