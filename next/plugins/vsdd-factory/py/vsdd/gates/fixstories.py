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

The advisory hand-over is harmless to the story by construction (ORCH-2356,
the unit's second pass): a line the story kind's own write-time checks would
refuse is written as the finding's key and severity alone; the block is
bounded to what fits under the kind's own size cap beside the criteria; and
where the kind's own check still refuses the text with the block and passes
the text without it, the story is written without the block, its body the
base's byte for byte. A finding that got no line is not counted as handed
over, and the block's last line and the command's answer say how many were
not listed.
"""

from __future__ import annotations

from ..state.store import locked, root_of
from .treejob import carried

__all__ = ["fix_units"]


def fix_units(root, *, cycle: str, run: str, origin: str, groups: dict, criticality: str,
              kind: str = "fix", repo: str = "", advisory: tuple = ()):
    """One fix story per group. Answers ``(units, lines)``: the admitted
    story units, each carrying ``fixes`` (the group's finding keys), and a
    line per group that could not be served. ``kind`` is the story kind the
    caller serves (Q10): the frontmatter ``kind`` where the literal ``fix``
    stood; ``new-fix`` calls it once a kind, in the order of the
    ``[[story-kind]]`` rows. ``repo`` names the member the story belongs to
    at a hub (RESOLUTIONS-hub.md P8): the frontmatter ``repo`` line, empty
    meaning none. ``advisory`` is the round's advisory hand-over (ORCH-2356):
    the body of every story written here lists, after the acceptance
    criteria, each finding of it that no earlier fix story of the judged
    cycle lists (``_handed_over`` reads those stories), under a heading of
    its own, with no criterion and no claim owed. Empty, every body is the
    base's byte for byte.

    The listing never costs the blocking finding its story: a line the
    story kind's own checks would refuse is the key and the severity alone
    (``_advisory_line``); the block may be shorter than the round's list --
    the lines that do not fit under the kind's own size cap are left
    unlisted -- or absent, where the kind's own write-time check refuses
    the body with the block and passes it without. What is then said: the
    block's last line and one line of the caller's answer, each naming how
    many advisory findings of the round stand unlisted (they stand in the
    review's own record; ``_handed_over`` counts a finding handed over only
    where the story's block lists its key, so an unlisted one is offered to
    a later round again).

    Each group is served on copies of its findings: the private fields the
    hand-over stamps (``_advisory``, ``_advisory_unlisted``,
    ``_advisory_written``) are laid on the tool's own dicts, and no private
    field reaches a record a caller handed in -- the contracts gate serves
    the dicts of its own answer here, and a mark on them would be a key of
    no schema. Held by
    tests/unit/test_co_final_product_465_round.py::
    test_fix_units_leaves_the_callers_records_untouched and
    tests/unit/test_co_final_product_465_round.py::
    test_the_contracts_answer_holds_only_its_schema_keys."""
    root = root_of(root)
    units: list[dict] = []
    lines: list[str] = []
    listed = _not_handed_yet(root, cycle, advisory)
    dropped = sum(1 for one in listed if _advisory_line(one) is None)
    listed = [one for one in listed if _advisory_line(one) is not None]
    for group in sorted(groups):
        findings = [dict(one) for one in groups[group] or ()]
        if not findings:
            continue
        if listed or dropped:
            # the hand-over rides the group's own copies of the findings as
            # a private field, as the check's name rides on ``_check``
            # (C1-5), so the render and the minted values carry it argument
            # for argument and no private field reaches a caller's record
            # (held by
            # tests/unit/test_co_final_product_465_round.py::
            # test_fix_units_leaves_the_callers_records_untouched and
            # tests/unit/test_co_final_product_465_round.py::
            # test_the_contracts_answer_holds_only_its_schema_keys)
            for one in findings:
                one["_advisory"] = listed
                one["_advisory_unlisted"] = dropped
        try:
            units.append(
                _one(root, cycle, run, origin, group, findings, criticality, kind, repo))
        except _Refusal as exc:  # a group not served is a line, never a crash
            lines.append(f"the fix story for {group} cannot be served: {exc}")
        else:
            # the count is said where a story is written at this call and
            # nowhere else: a story found again, not written, says nothing
            unlisted = int(findings[0].get("_advisory_unlisted") or 0)
            if unlisted and findings[0].get("_advisory_written"):
                ident = str(units[-1].get("id", ""))
                lines.append(
                    f"Advisory findings of the round not listed in {ident}: "
                    f"{unlisted}; they stand in the review's own record")
    return units, lines


def _not_handed_yet(root, cycle: str, advisory: tuple) -> list:
    """The advisory findings a story written now still lists (ORCH-2356):
    the ones ``_handed_over`` does not name -- handed over in no earlier fix
    story of the judged cycle. The read stands before the first write of
    this serving, so every story of it argues from the same page, and the
    rendered list is carried into the story whole."""
    if not advisory:
        return []
    handed = _handed_over(root, cycle)
    if not handed:
        return list(advisory)
    return [one for one in advisory if str(one.get("key", "")) not in handed]


def _handed_over(root, cycle: str) -> set:
    """The advisory keys the judged cycle's fix stories list under the
    advisory heading already (ORCH-2356: the hand-over happens once, the
    convergence page's "handed over once, to fix where cheap"): every story
    file of the cycle is read for the keys its ``## Advisory, fix where
    cheap`` section lists, its status left out of the reading -- a story
    delivered handed the advice over as one still a draft did. The frontmatter
    cycle names the judged cycle; a file that cannot be read hands nothing
    over (tests/unit/test_co_final_product_465_round.py::
    test_a_second_rounds_story_does_not_list_them_again)."""
    from ..state.artifacts import ArtifactError, load_artifact

    directory = root / ".factory" / "stories"
    if not directory.is_dir():
        return set()
    handed: set = set()
    for path in sorted(directory.glob("*/[SVCDFHM]*.md")):
        try:
            meta = load_artifact(root, path.stem).frontmatter
        except ArtifactError:
            continue
        if str(meta.get("cycle", "")) != cycle:
            continue  # an earlier cycle's story is another loop's
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        section = False
        for line in text.splitlines():
            if line.startswith("## "):
                section = line.startswith("## Advisory, fix where cheap")
                continue
            if section and "(" in line:
                handed.add(line.split(" (", 1)[0])
    return handed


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
        text = _fitted(root, rel, text, findings, lambda: (
            _frontmatter(ident, title, cycle, criticality, source, kind, repo)
            + _body(origin, group, findings, kind)))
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
        text = _fitted(root, rel, text, findings, lambda: (
            _frontmatter(ident, title, cycle, criticality, source, kind, repo)
            + _body(origin, group, findings, kind)))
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
    ``[[story-kind]]`` row has ``red_gate`` true. After the criteria the
    round's advisory findings stand under a heading of their own
    (``_advisory_block``, ORCH-2356, ridden on the private ``_advisory``
    field the caller stamps, as ``_check`` is); with none, the body is the
    base's. The block may be shorter than the round's list -- a line the
    story kind's own checks would refuse is the finding's key and severity
    alone, and lines that do not fit under the kind's own size cap are left
    unlisted -- or absent; the private ``_advisory_unlisted`` count the
    caller stamps says how many stand unlisted, and the block's last line
    says it where a block stands."""
    from .treejob import command_of

    ride = list(findings[0].get("_advisory") or ()) if findings else ()
    unlisted = int(findings[0].get("_advisory_unlisted") or 0) if findings else 0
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
    lines.extend(_advisory_block(ride, unlisted))
    return "\n".join(lines)


def _advisory_block(advisory: list, unlisted: int = 0) -> list:
    """The hand-over of ORCH-2356: ``## Advisory, fix where cheap``, one
    line a finding, ``<key> (<severity>): <title>`` -- no criterion and no
    claim owed, a story of its own none of it. A walled finding's line is
    its walled key and its severity with the wall's line -- the packet's one
    constant, ``WALL_LINE`` -- and no title, no path, no quote of it stands
    in the body
    (tests/unit/test_co_final_product_465_round.py::
    test_the_walled_advisory_prints_its_walled_key). A line the story kind's
    own checks would refuse is the finding's key and severity alone, and a
    finding whose key and severity alone are still refused gets no line
    (``_advisory_line``); where the block stands shorter than the round's
    list, its last line says how many advisory findings of the round are not
    listed and that they stand in the review's own record -- a line that is
    no key to ``_handed_over``, which takes every line of the section that
    holds an opening parenthesis. Empty, the block is empty: a round with
    no advisory finding keeps the base's body."""
    if not advisory:
        return []
    lines = ["## Advisory, fix where cheap", ""]
    for one in advisory:
        line = _advisory_line(one)
        if line is None:
            continue  # a finding whose key and severity alone are refused
        lines.append(line)
    if unlisted:
        lines.append(f"Advisory findings of this round not listed here: {unlisted}; "
                     "they stand in the review's own record.")
    lines.append("")
    return lines


def _advisory_line(one) -> str | None:
    """The body line of one advisory finding of the round (ORCH-2356): the
    full ``<key> (<severity>): <title>`` where the story kind's own checks
    take it; a line the kind's forbid patterns -- read from the artifact
    registry at the call, never a copy -- or the body line limit would
    refuse is the finding's key and severity alone; ``None`` where even the
    key and severity alone are refused, the finding then getting no line."""
    from ..state.artifacts import LINE_LIMIT, registry

    finding = one if isinstance(one, dict) else {"key": str(one)}
    key = str(finding.get("key", ""))
    severity = str(finding.get("severity", "") or "") or "-"
    if finding.get("walled"):
        from ..state.surveys.packet import WALL_LINE

        line = f"{key} ({severity}): {WALL_LINE}"
    else:
        title = " ".join(str(finding.get("title", "")).split())
        line = f"{key} ({severity}): {title}"

    def refused(text: str) -> bool:
        if len(text) > LINE_LIMIT:
            return True
        try:
            forbid = registry().kinds["story"].forbid
        except Exception:  # noqa: BLE001 -- a fault of the read decides nothing
            return False
        return any(pattern.search(text) for pattern in forbid)

    if not refused(line):
        return line
    if not refused(f"{key} ({severity})"):
        return f"{key} ({severity})"
    return None


def _fitted(root, rel: str, text: str, findings: list, again) -> str:
    """The text the writer's own check is then asked for (ORCH-2356, the
    unit's second pass): the body's advisory block never costs the blocking
    finding its story. The story kind's own write-time check
    (:func:`vsdd.state.artifacts.check_text`, asked as the writer asks it,
    with the path, the configuration and the references of this write) is
    asked of the text with the block: clean, it stands as rendered. Where
    it refuses, the longest opening run of the block's lines the check
    passes is kept -- the cap asked of the check for this path, never
    retyped as a number -- and where no opening run passes, the text is the
    one without the block, the base's byte for byte, whose refusal, should
    the check refuse it too, is the one the writer's own check then answers
    with. A fault of the added check itself decides nothing and raises
    nothing: the writer's own check answers as on the base. ``again`` is
    the writer's own two calls, ``_frontmatter`` and ``_body``, which read
    the stamped private fields back."""
    if not findings:
        return text
    for one in findings:
        one["_advisory_written"] = True
    ride = list(findings[0].get("_advisory") or ())
    if not ride:
        return text
    from ..state.artifacts import check_text

    def clean(candidate: str) -> bool:
        try:
            problems = check_text(rel, candidate, config=_config_of(root),
                                  references=root)
        except Exception:  # noqa: BLE001 -- the writer's own check answers for it
            return False
        return not [one for one in problems if one.severity == "error"]

    if clean(text):
        return text
    total = len(ride) + int(findings[0].get("_advisory_unlisted") or 0)

    def put(listed: list) -> str:
        for one in findings:
            one["_advisory"] = listed
            one["_advisory_unlisted"] = total - len(listed)
        return again()

    low, high = 0, len(ride) - 1
    while low < high:
        mid = (low + high + 1) // 2
        if clean(put(ride[:mid])):
            low = mid
        else:
            high = mid - 1
    if low:
        return put(ride[:low])
    return put([])
