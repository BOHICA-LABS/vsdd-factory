"""The story unit and the story's position (topics/story-life.md, topics/
story-script.md; plans survey.md 3.5 and survey-2.md 3.3).

The position is computed from records and git, never from what a script
reports: :func:`ladder` lays one rung per row of ``STAGES`` over the evidence
and the tool's verdict, and :func:`position` reads the last rung that still
holds. ``delivered`` is read from the closure alone, before any evidence is
touched — delivery removes the worktree, and the evidence lookup answers
``None`` without one.

The unit carries the fields the story script reads as ``K.*``, resolved from
the story's ``[[story-kind]]`` row: the agents and methods of its tests and
implement stages and whether the kind has a red gate. The tool owns the paths
the methods need — ``bc_paths``, ``conventions``, ``demo_dir`` (S5P-N1,
S5P-N11) — and the verdict's book-keeping: ``waived``, ``guidance``,
``rounds_used`` and ``blocked`` (P3OPS-09).
"""

from __future__ import annotations

import re
from pathlib import Path

from .store import root_of, safe_segment

__all__ = ["story_kind", "kind_has_red_gate"]  # the facade lists only state-api names

_POSITIONS = ("ready", "red", "green", "reviewed", "evidenced", "delivered")

#: ``(position, stage entry, gate)`` for every rung of the ladder, in order.
#: The one definition of a story's stage names (step-4 ORDER.md, rule 1):
#: the survey, the checkpoint and the re-measure read them here.
STAGES = (
    ("red", "tests", "red"),
    ("green", "implement", "green"),
    ("reviewed", "review", "review"),
    ("evidenced", "evidence", "demo"),
    ("delivered", "deliver", None),
)

#: The stage entry each gate's evidence writes, the ladder's inverse, and the
#: gateless last row (``deliver``), which the close writes. The re-measure, the
#: checkpoint and the delivered assessment read the stage names from these and
#: nowhere else (step-4 ORDER.md, rule 1).
STAGE_FOR = {gate: stage for _position, stage, gate in STAGES if gate is not None}
DELIVER_STAGE = next(stage for _position, stage, gate in STAGES if gate is None)

#: The kinds whose ``<kind>.<story>`` decisions belong to one unit (plan
#: survey-2.md 3.3): the one tuple; the survey's decision check and the
#: failed-runs count build their id lists from it. A ``merge`` settlement
#: restarts the count (plan widen/wave-3/survey-build.md 3.3).
UNIT_DECISION_KINDS = ("spec-gap", "blocked", "finding", "merge")


def merge_story(bare: str) -> str:
    """The story a ``merge`` decision names: ``<S>`` only when the bare id
    is ``merge.<S>`` and ``S`` fits the project's story grammar
    (wave-4 ORDER.md 9.3, ORCH-43). A decision whose unit is no story — the
    release frame's ``merge.back@<c>``, the maintain run's
    ``merge.maintain`` — names none, and every reader of the story
    decisions leaves it alone: the merge branch of the story's own
    decisions, and the failed-runs restart on a merge settlement."""
    kind, _, unit = str(bare).partition(".")
    if kind != "merge":
        return ""
    from ..project import STORY_GRAMMAR

    return unit if STORY_GRAMMAR.fullmatch(unit) else ""


def story_decision_id(kind: str, unit: str) -> str:
    """The ``<kind>.<unit>`` id of one unit's decision, for the readers
    that collect them: a ``merge`` decision belongs to the unit only when
    its unit fits the story grammar (ORCH-43). Public beside
    ``merge_story`` — ``unit_outcome`` and ``surveys.outcome`` import it,
    and a module's underscore names have one home (widen-survey-build-r3-
    C1-4)."""
    if kind == "merge" and not merge_story(f"{kind}.{unit}"):
        return ""
    return f"{kind}.{unit}"


_AC_RE = re.compile(r"^#{2,6}\s+(AC-\d+)\b")

_REVIEW_RULES_REL = ".factory/specs/architecture/review-rules.md"
_CONVENTIONS_REL = ".factory/specs/architecture/conventions.md"


def _load_config(root: Path):
    from ..config import load

    return load(root / ".factory" / "factory.toml")


def _story_meta(root: Path, story: str) -> tuple[dict, str]:
    """The story file's frontmatter and its project-relative path; ``({}, "")``
    when there is no story file — the position degrades, admission refuses."""
    from .artifacts import ArtifactError, load_artifact

    try:
        artifact = load_artifact(root, story)
    except ArtifactError:
        return {}, ""
    if artifact.kind != "story":
        return {}, ""
    return dict(artifact.frontmatter), artifact.rel


def _kind_rows() -> list[dict]:
    from ..policy import load as load_policy

    rows = load_policy("artifacts").get("story-kind", [])
    return [row for row in rows if isinstance(row, dict)]


def _kind_row(kind: str) -> dict:
    for row in _kind_rows():
        if row.get("id") == kind:
            return row
    return {}


def story_kind(root, story: str) -> str:
    """The story file's ``kind``; empty without a story file or a kind."""
    meta, _ = _story_meta(Path(root_of(root)), story)
    return str(meta.get("kind", "") or "")


def kind_has_red_gate(kind: str) -> bool:
    """Whether the kind's ``[[story-kind]]`` row carries a red gate. A kind
    with no row reads as False; admission refuses such a kind first."""
    return bool(_kind_row(kind).get("red_gate", False))


def stage_method(root, story: str, agent: str) -> str:
    """The method of the stage the story's kind gives ``agent`` — an
    ``agent_type``, its ``vsdd-factory:`` prefix dropped: the kind row's
    ``implement_method`` (the story's ``impl_method`` key first) for its
    ``implement_agent``, the ``tests_method`` pair for its ``tests_agent``.
    ``""`` for another agent, a story with no file, or a kind with no row
    (plan rules-order 3.4). Raises what the policy load raises."""
    meta, _rel = _story_meta(Path(root_of(root)), story)
    if not meta:
        return ""
    row = _kind_row(str(meta.get("kind", "") or ""))
    if not row:
        return ""
    bare = agent.rpartition("vsdd-factory:")[2] if agent else ""
    if bare and bare == str(row.get("implement_agent", "") or ""):
        return str(meta.get("impl_method") or row.get("implement_method", "") or "")
    if bare and bare == str(row.get("tests_agent", "") or ""):
        return str(meta.get("tests_method") or row.get("tests_method", "") or "")
    return ""


# ---------------------------------------------------------------- the ladder ---


def ladder(root, cycle: str, story: str) -> list[dict]:
    """One rung per row of :data:`STAGES`:
    ``{position, stage, gate, needed, holds, sha, record}``.

    ``record`` is ``evidence(root, gate, story)`` — for ``review`` G3's
    ``covering`` — and ``sha`` its ``sha`` (the covering verdict's ``head``).
    A rung is not needed, and holds, for ``red`` when the kind has no red gate
    and for ``evidenced`` when the story's ``demo`` is false. With
    ``delivery.merged_sha`` set every rung holds and no evidence is read.
    Raises what ``evidence`` raises: a corrupt record stops the caller loudly
    (a silent rung would rerun finished stages).
    """
    root = root_of(root)
    from .cycles import closure_read

    closure = closure_read(root, cycle, "story", story) or {}
    delivery = closure.get("delivery") or {}
    merged = str(delivery.get("merged_sha", "") or "")
    meta, _rel = _story_meta(root, story)
    has_red = kind_has_red_gate(story_kind(root, story))
    demo = bool(meta.get("demo", False))
    rungs: list[dict] = []
    for pos, stage, gate in STAGES:
        if gate is None:  # delivered: read from the closure alone
            rungs.append(
                {
                    "position": pos,
                    "stage": stage,
                    "gate": None,
                    "needed": True,
                    "holds": bool(merged),
                    "sha": merged,
                    "record": None,
                }
            )
            continue
        needed = has_red if gate == "red" else (demo if pos == "evidenced" else True)
        if merged:
            rungs.append(
                {
                    "position": pos,
                    "stage": stage,
                    "gate": gate,
                    "needed": needed,
                    "holds": True,
                    "sha": "",
                    "record": None,
                }
            )
            continue
        if not needed:  # not needed, and holds: no evidence is read for it
            rungs.append(
                {
                    "position": pos,
                    "stage": stage,
                    "gate": gate,
                    "needed": False,
                    "holds": True,
                    "sha": "",
                    "record": None,
                }
            )
            continue
        record = _gate(root, gate, story)
        sha_field = "head" if pos == "reviewed" else "sha"
        rungs.append(
            {
                "position": pos,
                "stage": stage,
                "gate": gate,
                "needed": needed,
                "holds": record is not None,
                "sha": str((record or {}).get(sha_field, "") or ""),
                "record": record,
            }
        )
    return rungs


def position(root, cycle: str, story: str) -> str:
    """The story's position, by the ladder of ``topics/story-life.md``:
    ``delivered``; else the position of the last rung before the first that
    does not hold; else ``ready``."""
    seen = "ready"
    for rung in ladder(root, cycle, story):
        if not rung["holds"]:
            return seen
        seen = rung["position"]
    return seen


def tool_verdict(root, story: str) -> dict:
    """The tool's verdict about the story — ``vsdd.state.verdict``, through
    S1's facade, always an object. Reached nowhere else in this unit; a
    missing facade name raises."""
    import vsdd.state as _state

    fn = getattr(_state, "verdict", None)
    if fn is None:
        raise RuntimeError("vsdd.state.verdict is missing from the state facade")
    return fn(root, story)


def _gate(root: Path, gate: str, story: str):
    """The gate's evidence for the story, or ``None`` when nothing covers
    the head. Only the absence of evidence is ``None``: a corrupt record or
    a faulty registered gate rises, and the command that computes the
    position reports it (a silent ``None`` would rerun finished stages)."""
    from .gate_evidence import evidence

    return evidence(root, gate, story)


# ---------------------------------------------------------------- decisions ---


def unit_decisions(root, cycle: str, story: str) -> dict:
    """The story's decisions: ``{blocking, guidance, owed_pass}``.

    The unit's decisions are the cycle's ``spec-gap.<s>``, ``blocked.<s>``
    and ``finding.<s>``. ``blocking`` is ``{id, kind, status, reason, note,
    settled}`` of the one the closure's ``decision`` names, else of the first
    that is ``open``, else ``None``. When it is ``revise`` (a person's
    ``direct``), ``guidance`` is its note and ``owed_pass`` is true; a
    revise's note wins where a settled ``retry``'s stands too. Otherwise
    ``guidance`` is the note of the story's newest settled ``retry`` of a
    ``blocked`` decision, by :func:`surveys.done.retry_guidance`'s one rule
    (ORCH-790, ORCH-206) — never beside a ``finding`` block, whose note the
    story script would read as a person's direct.

    Beside the story's own, the note of the newest settled ``retry`` or
    ``direct`` of a ``blocked`` decision of the story's WAVE whose blocked
    step the decision's packet names — ORCH-1486, the wave stuck
    decision's promise — joins the guidance, the newer first; never beside
    a ``finding`` block of the story, and never to a story the packet did
    not name (:func:`_wave_guidance`).
    """
    root = root_of(root)
    from .cycles import closure_read
    from .decisions import decision_status, decisions_list

    wanted = tuple(filter(None, (story_decision_id(kind, story)
                                 for kind in UNIT_DECISION_KINDS)))
    records: dict[str, dict] = {}
    for qualified, record in decisions_list(root, cycle=cycle):
        ident = qualified.split("@", 1)[0]
        if ident in wanted:
            records[ident] = record
    closure = closure_read(root, cycle, "story", story) or {}
    named = str(closure.get("decision", "") or "")

    order = [ident for ident in (named,) if ident in records]
    order += [ident for ident in wanted if ident in records and ident != named]
    blocking = None
    for ident in order:
        record = records[ident]
        status = decision_status(root, f"{ident}@{cycle}")
        # The closure's pointer nominates whatever its status; without it the
        # first open decision waits, and a rejected one refuses too — running
        # a descoped story would be wrong (D6).
        if blocking is None and (named == ident or status in ("open", "rejected")):
            blocking = {
                "id": ident,
                "kind": str(record.get("kind", "") or ""),
                "status": status,
                "reason": str(record.get("reason", "") or ""),
                "note": str(record.get("note", "") or ""),
                "settled": str(record.get("settled", "") or ""),
            }
        if named == ident:
            break
    revise = blocking is not None and blocking["status"] == "revise"
    finding_block = blocking is not None and blocking["kind"] == "finding"
    if revise:  # a person's direct: its note rides, and wins where both stand
        guidance = blocking["note"]
        own_at = blocking["settled"]
    else:
        # ORCH-790: the note of the story's newest settled `retry` reaches
        # the task the packet promises, through the one reader a frame
        # answers its config.guidance from — the call, never a copied rule.
        from .surveys.done import retry_guidance

        guidance = retry_guidance(root, cycle, story, story, "story")
        own_at = _story_retry_stamp(root, cycle, story)
        if guidance and finding_block:
            guidance = ""  # the script reads (guidance, finding) as a direct
    # ORCH-1486: the note of the wave's settled retry or direct whose
    # blocked step the decision's packet names rides beside the story's own
    # (the newer first), guarded off beside a finding block.
    wave_at, wave_note = _wave_guidance(root, cycle, story)
    if finding_block:
        wave_note = ""
    if wave_note:
        newer, older = ((wave_note, guidance)
                        if not own_at or wave_at > own_at else (guidance, wave_note))
        guidance = "\n".join(part for part in (newer, older) if part)
    return {
        "blocking": blocking,
        "guidance": guidance,
        "owed_pass": revise,
    }


def _story_retry_stamp(root, cycle: str, story: str) -> str:
    """The settle stamp of the story's newest settled ``retry`` of a
    ``blocked`` decision — the word the wave's note is weighed against in
    the join of ORCH-1486; ``""`` where none stands."""
    from .decisions import decisions_list

    stamp = ""
    for _qualified, record in decisions_list(root, cycle=cycle, kind="blocked"):
        if str(record.get("id", "")) != f"blocked.{story}":
            continue
        if str(record.get("choice", "")) != "retry":
            continue
        settled = str(record.get("settled", "") or "")
        if settled > stamp:
            stamp = settled
    return stamp


def _wave_guidance(root, cycle: str, story: str) -> tuple[str, str]:
    """ORCH-1486: the note of the newest settled ``retry`` or ``direct`` of
    a ``blocked`` decision of the story's WAVE whose blocked step is a step
    of THIS story, as ``(settled, note)`` — ``("", "")`` where none stands
    or where the once rule :func:`surveys.done.retry_guidance` holds ends
    it: a stage entry of the story's closure stamped after the settlement,
    or a newer decision of the story or of the wave settled.

    The tie is the decision's own page: the wave run whose stop opened the
    decision (the wave's newest run begun by the record's ``opened`` stamp),
    and the page the opening wrote beside the decision's record — the
    reader reads the page's ``the blocked step is`` line and, behind it,
    its ``the step's whole reason:`` line against every blocked step record
    of the run (ORCH-2731), and no file's time — where every record the
    page fits carries the story as its ``step.subject``. The decisions of
    the wave are the cycle's
    ``blocked.<wave>`` records, a wave being an id of the plan closure's
    ``waves`` (a hub part's ``W-NN.<repo>`` read by :func:`hub.split_subject`,
    as the wave survey reads its own subject)."""
    from ..hub import split_subject
    from .cycles import closure_read
    from .decisions import decisions_list
    from .surveys.done import revise_records

    waves = (closure_read(root, cycle, "plan", "") or {}).get("waves") or {}
    if not isinstance(waves, dict):
        return "", ""
    newest, note, wave_unit = "", "", ""
    for _qualified, record in decisions_list(root, cycle=cycle, kind="blocked"):
        bare = str(record.get("id", "") or "")
        unit = bare[len("blocked."):] if bare.startswith("blocked.") else ""
        listed = waves.get(split_subject(unit)[0])
        if not isinstance(listed, list):
            continue  # a story's own decision, or another frame's
        if str(record.get("choice", "")) not in ("retry", "direct"):
            continue
        settled = str(record.get("settled", "") or "")
        text = str(record.get("note", "") or "")
        if not settled or not text.strip() or settled <= newest:
            continue
        if not _decision_names_story(root, cycle, story, unit,
                                     str(record.get("opened", "") or ""), settled):
            continue
        newest, note, wave_unit = settled, text, unit
    if not note:
        return "", ""
    latest = newest
    closure = closure_read(root, cycle, "story", story) or {}
    for entry in (closure.get("stages") or {}).values():
        at = str((entry or {}).get("at", "") or "") if isinstance(entry, dict) else ""
        if at > latest:
            latest = at
    for unit_id in (story, wave_unit):
        for _qualified, record in revise_records(root, cycle, unit_id, "story"):
            settled = str(record.get("settled", "") or "")
            if settled > latest:
                latest = settled
    if latest > newest:
        return "", ""  # the once rule: a later stage entry or a newer
    return newest, note  # decision of the story or of the wave ends the note


def _decision_names_story(root, cycle: str, story: str, unit: str, opened: str,
                          settled: str = "") -> bool:
    """Whether the packet of the wave's ``blocked.<unit>`` decision names a
    step of THIS story (ORCH-2731): the decision's own page — the file
    ``blocked.<unit>.md`` the opening wrote beside the record — prints the
    blocked step's name, method and reason, and the run's blocked step
    record that the page printed carries the story as its
    ``step.subject``.

    The opener is read from the ENDED wave runs of the unit in the cycle,
    and beside them — ORCH-2665 — from a wave run of the unit with no end
    stamp: the run whose lock release failed because a flush held the
    store, which a later survey of the same session enters again
    (:func:`state.locks.run_begin`). Such a run counts among the possible
    openers where its begin stamp is not later than the opened stamp and
    earlier than the settled one — a run begun at or behind the
    settlement (a survey's fresh run) never counts — and it can only
    take the note away: the answer stands where the ended runs alone
    answer True, and beside them where every such run names the story
    by the same reader.
    A run can be the opener where the whole-second stamps allow
    it: it was live at the opening — its start at or before the opened
    stamp and its end at or behind it, both ends counted, the reading of
    :func:`state.decisions._cap_opening_runs` (ORCH-1153) — and every other
    ended run of the unit either ended at or before its start or began at
    or behind both its end and the decision's settled stamp. The
    checkpoint opens the decision at its step decide and ends the run only
    at release, behind closure, notify, flush and push, so the run whose
    records print the packet's step line may end a second or more behind
    the opening: the opener is therefore read by its start, never by its
    end. One run that can be the opener is it; where several can be (an
    equal second, and nothing else), the story is named only where every
    one of them names it — never to a story one of them does not name."""
    from .decisions import _decision_path
    from .packets import _cut_word
    from .steps import steps_list
    from .store import StoreCorrupt
    from .surveys.packet import WALL_LINE, _walled_loop

    if not opened:
        return False
    from .runs import runs_list

    closed, unended = [], []
    for record in runs_list(root, workflow="wave"):
        if str(record.get("cycle", "")) != cycle:
            continue
        if str(record.get("subject", "")) != unit:
            continue
        # The run whose checkpoint opened the decision is ended by its own
        # release — or, where that release failed because a flush held the
        # store, it stayed live with no end stamp (ORCH-2665) and is kept
        # beside the ended ones, to weigh by its begin stamp below.
        if not str(record.get("ended", "") or ""):
            unended.append(record)
            continue
        closed.append(record)
    live = [record for record in closed
            if str(record.get("start", "") or "") <= opened
            <= str(record.get("ended", "") or "")]
    # The guard of the equal seconds: where the stamps cannot order two
    # runs apart, neither is trusted alone. A run keeps its candidacy only
    # where every other ended run of the unit lies wholly before it or
    # wholly after it and the settlement.
    candidates = [
        record for record in live
        if not [other for other in closed
                if str(other.get("id", "")) != str(record.get("id", ""))
                and not (str(other.get("ended", "") or "")
                         <= str(record.get("start", "") or "")
                         or (str(other.get("start", "") or "")
                             >= str(record.get("ended", "") or "")
                             and str(other.get("start", "") or "") >= settled))]
    ]
    if not candidates:
        return False

    def names_the_story(opener) -> bool:
        """Whether the decision's own page, as it stands beside the
        decision's record at this survey, prints the blocked step of THIS
        story (ORCH-2731): every blocked step record of the opener's run
        is matched against the page's two lines, ``the blocked step is``
        and, behind it, ``the step's whole reason:`` — the record's own
        step name and method, and the record's own reason as the page cuts
        it, the wall's line for a walled review loop's record, the stuck
        rule's sentence where the record carries no reason — and the story
        is named only where every record the page fits is the story's own.
        A record whose reason is the first line of the page's printed
        reason fits nothing, for the page's kind line stands behind the
        reason. No file's time is read. The page cannot be read, or a
        record of the run cannot be read: nobody, and nothing raised."""
        run_id = str(opener.get("id", "") or "")
        try:
            printed = _decision_path(  # the page beside the record
                root, cycle, f"blocked.{unit}").with_suffix(
                ".md").read_text(encoding="utf-8")
        except (OSError, ValueError):
            return False  # the page cannot be read: nobody is handed the note
        try:
            records = steps_list(root, run_id)
        except (OSError, StoreCorrupt):
            return False  # a record of the run that cannot be read: nobody
        fitting: set[str] = set()
        for record in records:
            if str(record.get("status", "") or "") != "blocked":
                continue  # a record of another status fits nothing
            step = record.get("step") or {}
            head_line = (f"\n- the blocked step is "
                         f"{str(step.get('name', '') or '')} "
                         f"(method {str(step.get('method', '') or '')})\n")
            reason = str((record.get("blocked") or {}).get("reason", "") or "")
            shown = _cut_word(WALL_LINE if _walled_loop(step, record) else reason,
                              600)  # the cut the page's own writer makes
            fitted = False
            at = printed.find(head_line)
            while at >= 0 and not fitted:
                body = printed[at + len(head_line):]
                said = ""
                if body.startswith("- the step's whole reason: "):
                    body = body[len("- the step's whole reason: "):]
                    kind = body.find("\n- the kind is ")
                    if kind >= 0:
                        said = body[:kind]
                if not reason:
                    # the record carries no reason: the page prints the
                    # stuck rule's own sentence in the reason's place
                    mark = f"the {unit} unit is at "
                    tail = " runs without progress"
                    fitted = (said.startswith(mark) and said.endswith(tail)
                              and said[len(mark):-len(tail)].isdigit())
                else:
                    fitted = said == shown
                at = printed.find(head_line, at + 1)
            if fitted:
                fitting.add(str(step.get("subject", "") or ""))
        if not fitting:
            return False  # no record fits the page: nobody is handed the note
        return fitting == {story}

    # ORCH-2665: a run with no end stamp counts among the possible openers
    # where its begin stamp is not later than the opening and earlier than
    # the settlement — a run begun at or behind the settlement (a survey's
    # fresh run) never counts. It can only take the note away: the answer
    # stands where the ended runs alone stand, and beside them where every
    # such run names the story by the same reader.
    still_live = [record for record in unended
                  # The clause on the opening's stamp is defensive and
                  # turns no test when dropped: a wave survey stops on
                  # its wave's open decision before it begins a run
                  # (tests/unit/test_route_blocked_waiting.py::
                  # test_g_no_named_survey_refuses_for_a_waiting_decision).
                  if str(record.get("start", "") or "") <= opened
                  and str(record.get("start", "") or "") < settled]
    return (all(names_the_story(record) for record in candidates)
            and all(names_the_story(record) for record in still_live))


def _passes_cap(root: Path) -> int:
    """The story's convergence cap: verdicts' one reader of
    ``convergence.passes`` (step-4 ORDER.md, rule 1)."""
    from . import verdicts

    return verdicts._config_cap(root)


# ------------------------------------------------------------------ build ---


def build(root, cycle: str, story: str, *, note_unrecorded: str = "") -> dict:
    """The story unit, valid against ``story-unit.schema.json``.

    ``note_unrecorded`` is the id of the run that runs the story, passed by
    the units steps whose admission and build stand with no measure between
    (ORCH-626): ``surveys/story.py::units``, ``surveys/feature.py::units``
    (a fast route) and ``surveys/maintain.py::units`` — which passes none
    while its survey is report-only: the run it opens takes no lock, and
    the session's live locking run it may resume would read as begun.
    Through the writer's one switch (``HC.note_in_run``), the commits on the
    story's branch that no step of the story recorded are written once into
    the closure's hand commits before the unit's items are read: all of them
    when the survey began that run (``HC.run_begun``: new or taken over),
    those made before the run began when it re-entered it — a first call
    that stopped pending or died before its write leaves them to the call
    that re-enters the run; a stage's commit made since is never named. The
    story's own survey and the wave's admission write first, in the call
    that begins the run and before the story is measured again
    (``HC.note_at_begin``); a second call here finds nothing new and
    rewrites nothing. ``""``, the default, calls no writer: the wave's build
    after its re-measure, a free story's, admission's and the gates' builds
    stand while a stage's own commits, made and not yet recorded, may
    stand, and those are never named. The limits that stay: a commit made
    between two steps of a live run, or by hand after the run began while
    no step of it is recorded; a merge's own conflict resolution; the lock's
    whole-second stamps (a re-entry within the take's own second reads as
    begun) and a committer time set back; a hub presents no member's
    item."""
    root = root_of(root)
    from . import verdicts
    from .cycles import closure_read

    closure = closure_read(root, cycle, "story", story) or {}
    delivery = closure.get("delivery") or {}
    adoption = closure.get("adoption")
    config = _load_config(root)
    from . import worktrees

    branch = worktrees.branch_name(config, story)
    tree = worktrees.story_path(root, story)
    meta, rel = _story_meta(root, story)
    kind = str(meta.get("kind", "") or "")
    row = _kind_row(kind)
    if (tree / ".git").exists():
        from . import gitrun

        head = gitrun.git(tree, "rev-parse", "HEAD")
        dirty = bool(gitrun.git(tree, "status", "--porcelain").strip())
    else:
        head = str(delivery.get("merged_sha", "") or delivery.get("head", ""))
        dirty = False
    green = _gate(root, "green", story) or {}
    decisions = unit_decisions(root, cycle, story)
    blocking = decisions["blocking"]
    rounds = verdicts.rounds_used(root, story)
    if decisions["owed_pass"]:
        # A direct grants exactly one more round: the counter is capped at
        # cap - 1 (P3OPS-09) — the one clamp, shared with the wave's and
        # verify's counter row (ORCH-40).
        rounds = verdicts.granted_rounds(rounds, _passes_cap(root))
    unit = {
        "id": story,
        "position": position(root, cycle, story),
        "worktree": str(tree),
        "tree": str(tree),
        "branch": branch,
        "base": str(delivery.get("base", "")),
        "head": head,
        "story_path": str(root / rel) if rel else "",
        "bcs": [str(item) for item in (meta.get("contracts") or [])],
        "bc_paths": [_bc_path(root, str(item)) for item in (meta.get("contracts") or [])],
        "acs": acs(_body(root, rel)),
        "conventions": _conventions(root),
        "demo_dir": demo_dir(root, cycle, story),
        "criticality": str(meta.get("criticality", "")),
        "kind": kind,
        "tests_agent": str(row.get("tests_agent", "") or ""),
        "tests_method": _method(meta, row, "tests_method", "tests_method",
                                has_stage=bool(row.get("tests_agent", ""))),
        "impl_agent": str(row.get("implement_agent", "") or ""),
        "impl_method": _method(meta, row, "impl_method", "implement_method", has_stage=True),
        "red_gate": bool(row.get("red_gate", False)),
        "repo": str(meta.get("repo", "") or ""),
        "security": bool(meta.get("security", False)),
        "ui": bool(meta.get("ui", False)),
        "demo_required": bool(meta.get("demo", False)),
        "waived": verdicts.waivers(root, story),
        "guidance": decisions["guidance"],
        "descope_notes": _descope_lines(root, cycle, meta),
        "deferred": _deferred_findings(root, story),
        "diff_patch": str(green.get("diff_patch", "") or ""),
        "test_output": _test_output(root, green),
        "review_rules": _review_rules(root),
        "dirty": dirty,
        "open_pr": str(delivery.get("pr", "") or ""),
        "rounds_used": rounds,
        "blocked": _blocked(adoption, blocking),
        "fixes": [str(meta["source"])] if meta.get("source") else [],
    }
    unit["review_items"] = _flag_items(root, story, head if (tree / ".git").exists() else "")
    # ORCH-626: the survey of the run that runs the story writes the commits
    # no step of the story recorded, before the closure's hand items are read.
    from . import handcommits as HC

    if note_unrecorded:
        HC.note_in_run(root, cycle, story, head, note_unrecorded)
    if not delivery.get("merged_sha"):
        # T-ITEMS (H4): a story not yet delivered owes the hand items its
        # closure records, patch and all — a delivered story, all a gate
        # builds, costs no git call and no file (D6).
        from . import handcommits as HC

        unit["review_items"] = list(unit.get("review_items") or []) + HC.unit_items(
            root, cycle, story, head, write=True
        )
    _validate(unit)
    return unit


def _descope_lines(root, cycle: str, meta: dict) -> list[str]:
    """The lines a unit carries for the dependencies the person took out
    (D2 of ORCH-1467): one line for each ``depends_on`` story of the unit's
    cycle that :func:`catalogue.story_descoped` answers true for, and none
    otherwise — a dependency that is delivered, open, or descoped outside
    the cycle lays no line, and ``guidance`` stays the person's word alone.
    The reader is the dependents sentence's own
    (:func:`surveys.units.dependents_sentence`), so a line and the sentence
    name the same world."""
    deps = [str(one) for one in (meta.get("depends_on") or [])]
    if not deps:
        return []
    from .catalogue import entries, story_descoped

    of_cycle = {}
    for one in entries(root, "story"):
        if one.id in deps and str(one.frontmatter.get("cycle", "") or "") == str(cycle):
            of_cycle[one.id] = one
    return [
        f"admitted over a descoped dependency: {one} was descoped by the "
        f"person's settled decision, and this story stands by its own gates."
        for one in deps
        if one in of_cycle and story_descoped(root, of_cycle[one])
    ]


def _flag_items(root, story: str, head: str) -> list:
    """The flag items of the story unit (F-ITEMS; plan
    widen/wave-3/flags-story.md 3.5): the key-decided items and
    ``not-a-flag``, said from the worktree where one stands. Never raises."""
    from ..flags.story_checks import unit_items

    return unit_items(root, story, head)


def _method(meta: dict, row: dict, story_key: str, row_key: str, *, has_stage: bool) -> str:
    """The story's method override, else the kind row's; empty when the kind
    has no such stage (decision D14)."""
    if not has_stage:
        return ""
    return str(meta.get(story_key) or row.get(row_key, "") or "")


def _deferred_findings(root, story: str) -> list:
    """The verdict's deferred findings as the objects the schema asks for,
    each walled one masked as every packet carries it (plan
    widen/wave-3/survey-build.md 2, ``build``'s literal;
    WR-survey-build-2: the keys alone fail story-unit.schema.json). A
    corrupt record rises to the caller's checked end (5.1,
    WR-survey-build-18); no verdict is no deferral."""
    from . import verdicts
    from .store import StoreRefused

    try:
        return list(verdicts.public_verdict(root, story)["deferred"])
    except StoreRefused:
        return []


def _blocked(adoption, blocking: dict | None) -> dict:
    """The blocking decision's reading; a closure whose ``adoption`` names
    a conflict is a unit blocked of kind ``conflict``, no decision, open —
    only when no decision blocks (P4, WR-survey-build-16: the conflict
    never shadows a blocking decision). An ``adoption`` that is no object
    reads as no conflict."""
    if blocking is not None:
        return {
            "kind": blocking["kind"],
            "decision": blocking["id"],
            "open": blocking["status"] == "open",
        }
    if isinstance(adoption, dict) and adoption.get("kind") == "conflict":
        return {"kind": "conflict", "decision": "", "open": True}
    return {"kind": "", "decision": "", "open": False}


def _body(root: Path, rel: str) -> str:
    if not rel:
        return ""
    try:
        return (root / rel).read_text(encoding="utf-8")
    except OSError:
        return ""


def acs(body: str) -> list[str]:
    """Criterion ids (``AC-1``) read from the ``### AC-N`` headings outside
    code fences, because the verdict compares them as items (decision D15).
    The one reader of its kind: the verdict's ``_story_acs`` calls this, so
    the two cannot drift (S4R-verdicts-7)."""
    found: list[str] = []
    fence = None
    for line in body.splitlines():
        stripped = line.strip()
        if fence is None:
            if stripped.startswith("```") or stripped.startswith("~~~"):
                fence = stripped[:3]
                continue
            match = _AC_RE.match(stripped)
            if match:
                found.append(match.group(1))
        elif stripped.startswith(fence):
            fence = None
    return found


def _test_output(root: Path, green: dict) -> str:
    """The raw output beside the green record that covers the head; empty
    until it does (decision D16)."""
    sha = str(green.get("sha", "")) if green else ""
    if not sha or len(sha) < 12:
        return ""
    from .gate_evidence import evidence_dir

    path = evidence_dir(root, str(green.get("subject", ""))) / f"green.{sha[:12]}.log"
    return str(path) if path.is_file() else ""


def _review_rules(root: Path) -> str:
    path = root / _REVIEW_RULES_REL
    return str(path) if path.is_file() else ""


def _conventions(root: Path) -> str:
    path = root / _CONVENTIONS_REL
    return str(path) if path.is_file() else ""


def _bc_path(root: Path, ident: str) -> str:
    """The absolute project path of one contract id (S1's ``path_for``);
    empty when the id does not derive to a project file."""
    from .artifacts import path_for

    derived = path_for(ident)
    if derived is None:
        return ""
    _kind, rel = derived
    return str(root / rel)


def _validate(unit: dict) -> None:
    from ..schema import validate
    from .store import schema_of

    problems = validate(unit, schema_of("story-unit"))
    if problems:  # a malformed unit must stop its own builder, loudly
        raise ValueError(
            "story unit fails story-unit.schema.json: "
            + "; ".join(str(problem) for problem in problems[:5])
        )


def demo_dir(root, cycle: str, story: str) -> str:
    """The absolute demo-evidence directory of one story,
    ``.factory/demo/<cycle>/<story>`` — the one builder of that path
    (S5P-N1); the demo gate reads the directory it names."""
    return str(root_of(root) / ".factory" / "demo" / safe_segment(cycle) / safe_segment(story))
