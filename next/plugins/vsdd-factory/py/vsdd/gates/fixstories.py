"""Fix stories for a failed wave gate (plan gate-wave.md 3.4, D8).

One story of kind ``fix`` per failing check: minted in ``E-0``, its
``source`` the first finding's key (C2-1: one cutter, so the source is
always the key the reader matched; C1-1: the reader's own rule — the key is
written verbatim only when :func:`vsdd.gates.treejob.carried` holds it, that
is, when ``source: "<key>"`` is one flat line the frontmatter reader reads
back as exactly the key; a key that is not carried is a refusal line, never
a rewritten source), written where ``check_text`` is clean, admitted by
``admission.admit(..., admitted_by=run)``. An undelivered story of the cycle
that already carries the ``source`` is admitted again, never written twice.
Each finding carries the name of its check on the private ``_check`` field
(C1-5), which the story's body reads. ``story new-fix`` reuses this module.

Nothing leaves the module: a group whose story cannot be written or admitted
is answered as a line, and the other groups are served.
"""

from __future__ import annotations

from ..state.store import locked, root_of
from .treejob import carried

__all__ = ["fix_units"]


def fix_units(root, *, cycle: str, run: str, origin: str, groups: dict, criticality: str,
              kind: str = "fix", repo: str = ""):
    """One fix story per group. Answers ``(units, lines)``: the admitted
    story units, each carrying ``fixes`` (the group's finding keys), and a
    line per group that could not be served. ``kind`` is the story kind the
    caller serves (Q10): the frontmatter ``kind`` where the literal ``fix``
    stood; ``new-fix`` calls it once a kind, in the order of the
    ``[[story-kind]]`` rows. ``repo`` names the member the story belongs to
    at a hub (RESOLUTIONS-hub.md P8): the frontmatter ``repo`` line, empty
    meaning none."""
    root = root_of(root)
    units: list[dict] = []
    lines: list[str] = []
    for group in sorted(groups):
        findings = list(groups[group] or ())
        if not findings:
            continue
        try:
            units.append(
                _one(root, cycle, run, origin, group, findings, criticality, kind, repo))
        except _Refusal as exc:  # a group not served is a line, never a crash
            lines.append(f"the fix story for {group} cannot be served: {exc}")
    return units, lines


def _one(root, cycle: str, run: str, origin: str, group: str, findings: list, criticality: str,
         kind: str, repo: str = "") -> dict:
    """One served group. 3.4: nothing leaves ``fix_units`` — the lookup, the
    write and the admission alike convert exactly the four named error
    classes (``AdmissionError``, ``WorktreeError``, ``ArtifactError``,
    ``StoreError`` — a busy or refused store included) into a refusal line,
    beside ``HubError`` at a hub (RESOLUTIONS-hub.md P8: a story that names
    no member, an unknown one or one not cloned)."""
    from ..state import admission
    from ..state.admission import AdmissionError
    from ..state.artifacts import ArtifactError
    from ..state.hub import HubError
    from ..state.store import StoreError
    from ..state.worktrees import WorktreeError

    try:
        # the key as the source, uncut again (C2-1) and written verbatim
        # (C1-1): the one cutter is treejob's, and the read-back rule is
        # treejob.carried — a key the flat ``source:`` line would not read
        # back as exactly the key is refused here, before the lookup and
        # the write, never rewritten
        source = str(findings[0].get("key", "")) if findings else group
        if not carried(source):
            raise _Refusal(
                "the finding key is not carried: source: "
                f'"{source[:40]}" is no flat source line the frontmatter reader '
                "reads back as exactly the key (the rule is vsdd.gates.treejob.carried), "
                "and the source is never rewritten"
            )
        ident = _undelivered_with_source(root, cycle, source)
        if ident is None:
            ident = _write_story(root, cycle, origin, group, findings, criticality, source,
                                 kind, repo)
        unit = admission.admit(root, cycle=cycle, story=ident, run=run, admitted_by=run)
    except (AdmissionError, WorktreeError, ArtifactError, StoreError, HubError) as exc:
        raise _Refusal(str(exc)) from exc
    unit = dict(unit)
    unit["fixes"] = [str(one.get("key", "")) for one in findings]
    return unit


class _Refusal(Exception):
    pass


def _write_story(root, cycle: str, origin: str, group: str, findings: list,
                 criticality: str, source: str, kind: str, repo: str = "") -> str:
    """The fix story's id and file under one ``locked(root)`` (5.2): minted,
    checked and written by rename inside the lock, so two writers at once
    mint different ids and a kill mid-write leaves no truncated story.
    On a team clone the id is minted inside a sync instead (T-MINT,
    team-handoff's hunk): the same file, minted by ``_minted``."""
    from ..state import minting as _minting_mod

    if _minting_mod.on(root):
        return _minted(root, cycle, origin, group, findings, criticality, source,
                       kind, repo)
    from ..state.artifacts import check_text, next_id, path_for
    from ..state.store import write_via_tmp

    with locked(root):
        ident = next_id(root, "story", "0")
        _kind, rel = path_for(ident)
        title = f"Fix {origin} integration findings ({group})"
        text = (_frontmatter(ident, title, cycle, criticality, source, kind, repo)
                + _body(origin, group, findings, kind))
        problems = check_text(rel, text, config=_config_of(root), references=root)
        real = [one for one in problems if one.severity == "error"]
        if real:
            raise _Refusal("; ".join(sorted(f"{one.code}: {one.message}" for one in real[:3])))
        path = root / rel
        if path.exists():  # the minted path never exists (5.3)
            raise _Refusal(f"{rel} exists already")
        path.parent.mkdir(parents=True, exist_ok=True)
        write_via_tmp(path, text.encode("utf-8"))
    return ident


def _minted(root, cycle: str, origin: str, group: str, findings: list,
            criticality: str, source: str, kind: str, repo: str = "") -> str:
    """The fix story's id and file, minted inside a sync (T-MINT, D33-16's
    part 4; the first caller of ``MT.mint``). Renders by the two calls the
    locked block makes, ``_frontmatter`` and ``_body``, argument for
    argument, so a team clone's story file is byte for byte the one a
    single clone writes. Met at the meeting with ``hub-run`` (by
    RESOLUTIONS-records.md P4, the unit synced second): the call in
    ``_write_story``, this signature and the ``_frontmatter`` call carry
    ``repo``, argument for argument with the locked block. A refused mint
    raises ``_Refusal``, like every group-not-served fault here."""
    from ..state import minting
    from ..state.artifacts import path_for

    title = f"Fix {origin} integration findings ({group})"

    def render(ident: str):
        _kind, rel = path_for(ident)
        text = (_frontmatter(ident, title, cycle, criticality, source, kind, repo)
                + _body(origin, group, findings, kind))
        return rel, text.encode("utf-8")

    values = {
        "cycle": cycle,
        "origin": origin,
        "group": group,
        "criticality": criticality,
        "source": source,
        "kind": kind,
        "findings": [dict(one) for one in findings],
    }
    answer = minting.mint(root, "story", "0", values, render)
    if not answer.get("ok"):
        raise _Refusal(str(answer.get("error", "the mint was refused")))
    return str(answer.get("id", ""))


def _undelivered_with_source(root, cycle: str, source: str) -> str | None:
    """The undelivered story of the cycle whose file carries this ``source``
    (3.4, 5.2: found by source, admitted) — a draft with no closure of its
    own too. The story's frontmatter cycle is the cycle given: wave ids
    repeat per cycle, so an earlier cycle's story is never served again, and
    a story delivered in its cycle is never admitted twice."""
    from ..state.artifacts import ArtifactError, load_artifact
    from ..state.story_unit import position
    from ..state.store import StoreRefused

    directory = root / ".factory" / "stories"
    if not directory.is_dir():
        return None
    for path in sorted(directory.glob("*/[SVCDFHM]*.md")):
        ident = path.stem
        try:
            meta = load_artifact(root, ident).frontmatter
        except ArtifactError:
            continue
        if str(meta.get("source", "")) != source:
            continue
        if str(meta.get("status", "")) != "draft":
            continue
        story_cycle = str(meta.get("cycle", ""))
        if story_cycle != cycle:
            continue  # an earlier cycle's story is not this wave's
        try:
            if position(root, cycle, ident) == "delivered":
                continue
        except StoreRefused:  # an unplaced draft is undelivered (3.4)
            pass
        return ident
    return None


def _config_of(root):
    from ..config import load

    return load(root / ".factory" / "factory.toml")


def _frontmatter(ident: str, title: str, cycle: str, criticality: str, source: str,
                 kind: str, repo: str = "") -> str:
    lines = [
        "---",
        f"id: {ident}",
        f'title: "{_clean(title)}"',
        "status: draft",
        f"cycle: {cycle}",
        f"kind: {kind}",
    ]
    if repo:  # the member the story belongs to (RESOLUTIONS-hub.md P8)
        lines.append(f"repo: {repo}")
    lines.extend([
        "priority: P0",
        f"criticality: {criticality}",
        "contracts: []",
        f'source: "{source}"',  # the carried key itself (C1-1): reads back exactly
        "---",
        "",
    ])
    return "\n".join(lines)
def _clean(title: str) -> str:
    return str(title).replace('"', "'").replace("\n", " ").strip()


def _body(origin: str, group: str, findings: list, kind: str) -> str:
    """One acceptance criterion per failing check (D8, Q10). A finding that
    names a command carries its check on the private ``_check`` field,
    stamped by the caller from the worker's carried map (C1-5: no reader
    parses the key, whose tail a long path cuts), and its criterion is
    ``commands.<command>`` on the integration head; any other finding's
    criterion is its ``expected``, else its ``title``, on one line. The last
    criterion, the regression test, is written only for a kind whose
    ``[[story-kind]]`` row has ``red_gate`` true."""
    from .treejob import command_of

    lines = ["## Acceptance criteria", ""]
    seen: set[str] = set()
    number = 1
    for one in findings:
        named = str(one.get("_check", ""))
        if named:
            criterion = f"`commands.{command_of(named)}` passes on the integration head of {origin}."
            mark = criterion
        else:
            criterion = str(one.get("expected", "") or one.get("title", "")).strip()
            criterion = " ".join(criterion.split())  # one line, whatever the record holds
            mark = criterion
        if not criterion or mark in seen:
            continue  # one acceptance criterion a failing check (D8)
        seen.add(mark)
        lines.append(f"### AC-{number}")
        lines.append("")
        lines.append(criterion)
        lines.append("")
        number += 1
    from ..state.story_unit import kind_has_red_gate

    if kind_has_red_gate(kind):
        lines.append(f"### AC-{number}")
        lines.append("")
        lines.append(
            f"A regression test keeps the defect of {group} fixed on the integration head."
        )
        lines.append("")
    return "\n".join(lines)
