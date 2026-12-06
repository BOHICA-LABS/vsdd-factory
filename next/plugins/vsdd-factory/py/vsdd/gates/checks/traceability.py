"""The release gate's traceability check (plan gate-release.md 3.6, D9): a
contract the cycle's delivered stories list is missing its link when the
catalogue's coverage view leaves it uncovered, or when any contract file is
unreadable. With a baseline record only the contracts it does not list are
judged; a baseline that cannot be read is strict — every listed contract
counts (D9). A contract descoped with its story (ORCH-726) is named in the
check's row, and is never a failure of it. """

from __future__ import annotations

from ...state.store import root_of
from .. import treejob
from . import repro

__all__ = ["CHECK"]

_CATEGORY = "traceability"


def _due(scope) -> str:
    return ""  # always due


def _commands(scope) -> list:
    return []  # judged from the catalogue; no command runs


def _scope_contracts(scope) -> list:
    """Every contract the scope's delivered stories list, in id order."""
    from ...state.catalogue import entries

    wanted = [str(story.get("id", "")) for story in scope.stories]
    listed: set = set()
    for entry in entries(root_of(scope.root), "story"):
        if entry.id not in wanted:
            continue
        meta = entry.frontmatter if isinstance(entry.frontmatter, dict) else {}
        listed |= {str(one) for one in (meta.get("contracts") or [])}
    return sorted(listed)


def _judge(scope, ran) -> treejob.Outcome:
    from ...state import catalogue
    from .. import baseline as bl

    root = root_of(scope.root)
    view = catalogue.coverage(root, include_walled=False)
    listed = _scope_contracts(scope)
    judged = list(listed)
    # at a member the baseline is the member's (the widening's
    # WR-hub-gates-SO-1); the base shape stands in a single project
    repo = str(getattr(scope, "repo", "") or "")
    try:
        record = bl.load(root, scope.cycle, repo=repo) if repo \
            else bl.load(root, scope.cycle)
    except bl.BaselineError:
        record = None  # strict: every listed contract counts
    if record is not None:
        judged = [one for one in judged if one not in record.contracts]
    uncovered = set(view["uncovered"])
    missing = [one for one in judged if one in uncovered]
    lines = [
        f"traceability: the contract {one} is uncovered: no reaching story, criterion, "
        "property or scenario"
        for one in missing
    ]
    if view["unreadable"]:
        lines.append(
            f"traceability: {len(view['unreadable'])} contract files cannot be read: "
            + ", ".join(str(one) for one in view["unreadable"][:5])
        )
    named = _descoped_named(scope, view)
    if not lines:
        metrics = {"contracts": len(listed)}
        if named:  # ORCH-726: named, never a failure
            metrics["descoped"] = named
        return treejob.Outcome(metrics=metrics)
    where = _contract_path(root, missing[0] if missing else "")
    made = treejob.finding(
        scope,
        "traceability",
        title=f"the contract {missing[0] if missing else 'set'} is not traced",
        observed=lines[0],
        repro=repro("vsdd", root=root, shell="coverage --json"),
        path=where,
        clause=f"uncovered:{missing[0]}" if missing else "unreadable",
        category=_CATEGORY,
        level="spec",
        owner="story-writer",
        expected="every contract the cycle's stories list is reached by the artifacts of the catalogue",
        suggestion="give the contract a reaching acceptance criterion, or drop it from the story",
    )
    if named:  # ORCH-726: the line rides in the failing answer too, a failure for nothing else
        return treejob.Outcome(failures=lines, findings=[made], metrics={"descoped": named})
    return treejob.Outcome(failures=lines, findings=[made])


def _descoped_named(scope, view) -> list:
    """One line a contract the coverage view reads as descoped with its
    story where a story of the scope's cycle is among them (ORCH-726): the
    contract no story of the cycle delivered. A line, never a failure."""
    from ...state.catalogue import entries

    apart = set(view.get("descoped") or ())
    if not apart:
        return []
    of_cycle = {entry.id for entry in entries(root_of(scope.root), "story")
                if str((entry.frontmatter or {}).get("cycle", "")) == str(scope.cycle)}
    named = []
    for row in view["contracts"]:
        stories = [one for one in row.get("descoped") or [] if one in of_cycle]
        if row["id"] in apart and stories:
            named.append(f"{row['id']}: descoped with its story {', '.join(stories)}: "
                         "no story of the cycle delivered it")
    return named


def _contract_path(root, ident: str) -> str:
    """The contract artifact's project-relative path; the configuration when
    the id is unknown (the finding needs a file of the measured tree)."""
    from ...state.catalogue import entries

    if ident:
        for entry in entries(root, "contract"):
            if entry.id == ident:
                return entry.rel
    return ".factory/factory.toml"


CHECK = treejob.Check("traceability", _due, _commands, _judge, fix_group="traceability")
