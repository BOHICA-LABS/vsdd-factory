"""The units under a parent run (plan widen/wave-3/survey-build.md 3.3;
RS P3, P11).

``cycle_units`` lists a cycle's open story units; ``admit_units`` admits
them into a run of a parent frame — the wave survey calls it at its settle
step, and the story whose blocking decision is stored ``rejected`` is
descoped instead (P11, the one predicate at the base). ``descope`` is the
parent's act, under its lock: ``close_pull`` first, then one
``closure_update`` — ``state: closed``, ``closed``, ``descoped: <decision>``
(D2) — then the worktree, never forced. ``spikes_used`` counts the unit's
spike ledger entries.
"""

from __future__ import annotations

from ..store import root_of

__all__: list[str] = []


def cycle_units(root, cycle: str, workflow: str, subject: str, repo: str = "") -> list[str]:
    """The cycle's open story units (3.3). For ``wave``: the stories the
    plan lists under ``subject`` that are neither delivered nor descoped —
    the closure absent, a planned story never run, counts as open — and of
    the admissions, each open closure whose ``admitted_by`` is not
    ``plan``: a fix story a run admitted joins the wave that runs again
    (3.3, row 3; WR-survey-build-3). A plan-admitted story listed under
    another wave stays out. For the other frames: the story closures with
    ``admitted_by``, no ``delivery.merged_sha`` and no descope. At a hub,
    ``repo`` names the run's member: the units are those whose story names
    it (plan widen/wave-4/hub-state.md 3.6); without it every story counts."""
    root = root_of(root)
    from ..cycles import closures_list, closure_read

    def of_repo(story: str) -> bool:
        if not repo:
            return True
        from .. import hub as sh
        from ...config import ConfigError
        from ...hub import HubError
        from ..artifacts import ArtifactError

        try:
            return sh.unit_site(root, "story", story).name == repo
        except (HubError, ConfigError, ArtifactError, OSError):
            # an unreadable story is a unit fault, not a filter hit
            return False

    units: list[str] = []
    if workflow == "wave":
        from ...hub import split_subject

        plan = closure_read(root, cycle, "plan", "") or {}
        # the plan lists its waves by their own ids; a part's subject
        # ``W-NN.<repo>`` (D4) reads the wave it is a part of (WR-hub-state-1)
        listed = (plan.get("waves") or {}).get(split_subject(str(subject))[0]) or []
        if not isinstance(listed, list):
            listed = []
        for story in listed:
            story = str(story)
            if not of_repo(story):
                continue
            if _wave_unit(closure_read(root, cycle, "story", story)):
                units.append(story)
        admitted: list[str] = []
        for closure in closures_list(root, cycle):
            if str(closure.get("workflow", "")) != "story":
                continue
            story = str(closure.get("subject", ""))
            by = str(closure.get("admitted_by", "") or "")
            if not by or by == "plan" or story in units or story in admitted:
                continue
            if not of_repo(story):
                continue
            if _wave_unit(closure):
                admitted.append(story)
        return units + sorted(admitted)
    for closure in closures_list(root, cycle):
        if str(closure.get("workflow", "")) != "story":
            continue
        if _open_unit(closure):
            story = str(closure.get("subject", ""))
            if of_repo(story):
                units.append(story)
    return sorted(units)


def _wave_unit(closure: dict | None) -> bool:
    """A listed story is a wave unit while it is neither delivered nor
    descoped; a closure absent — the planned story no run admitted yet —
    is open (WR-survey-build-3)."""
    if not closure:
        return True
    if (closure.get("delivery") or {}).get("merged_sha"):
        return False
    return not closure.get("descoped")


def _open_unit(closure: dict) -> bool:
    if not closure.get("admitted_by"):
        return False
    if (closure.get("delivery") or {}).get("merged_sha"):
        return False
    if closure.get("descoped"):
        return False
    return True


def admit_units(root, cycle: str, stories, run: str, *, wait: int, retry: str = "") -> dict:
    """Admit each story into the parent's run, under its lock: the descope
    when its blocking decision is ``rejected`` (P11), then ``admit`` with
    the stored ``admitted_by`` — a story in the open wave keeps ``plan`` —
    and the re-measure. Answers ``{units, notes, pending}``: the story units
    built, the loud notes, and the stories whose re-measure answered
    pending. ``survey-upkeep`` adds its adoption call before ``admit`` (the
    one place, its hunk)."""
    root = root_of(root)
    from ..admission import AdmissionError, admit
    from ..adoption import AdoptionError as _AdoptionError
    from ..adoption import apply as _adopt_apply
    from ..adoption import decide as _decide
    from ..adoption import look as _look
    from ...config import load
    from ..store import StoreError as _StoreError
    from ..store import now as now_stamp
    from ..worktrees import WorktreeError as _WorktreeError
    from ..cycles import closure_read, closure_update
    from .. import handcommits as HC
    from ..remeasure import settle
    from ..story_unit import build, unit_decisions

    config = load(root / ".factory" / "factory.toml")
    units: list = []
    notes: list = []
    pending: list = []

    from .. import claims as _claims

    def _adopt(story: str, state: str) -> bool:
        """Survey-upkeep 3.4, the one adoption call (D33-26: the claim's
        own state is passed in — ``none`` while no claim store exists).
        A conflict writes
        the closure key ``adoption`` and the story stays out of the run —
        no delivery state is ever written for it (RS P4); every other
        answer empties the key. Answers whether to go on admitting."""
        facts = _look(root, config, cycle, story)
        if facts.local_mode:
            return True  # no remote, no adoption question, nothing written
        verdict = _decide(state, facts)
        if verdict.action == "conflict":
            text = verdict.reason
        elif verdict.action == "adopt":
            try:
                _adopt_apply(root, facts)
            except _AdoptionError as exc:
                notes.append(f"story {story} was not adopted: {exc.message}")
                return False
            text = ""
        else:
            text = ""
        stamp = now_stamp()

        def mutate(record: dict) -> None:
            record["adoption"] = (
                {"kind": "conflict", "detail": text, "at": stamp}
                if text else {}
            )

        closure_update(root, cycle, "story", story, mutate)
        if text:
            notes.append(text)
            return False
        return True

    for story in stories:
        story = str(story)
        # The claim's state is read before the admission (D2, team-claims'
        # hunk 6): a story another clone holds is no unit of this run and
        # no note; a free story is listed and not admitted, so the script
        # starts nothing unclaimed.
        state = _claims.state_of(root, cycle, story)
        if state == "elsewhere":
            continue
        if state == "free":
            units.append(build(root, cycle, story))
            continue
        blocking = unit_decisions(root, cycle, story)["blocking"]
        if blocking is not None and blocking["status"] == "rejected":
            answer = descope(root, cycle, story, blocking, config=config)
            if answer.get("state") == "descoped":
                # row 8: the story is closed, in no unit list; a worktree
                # the removal could not take is loud (WR-survey-build-14),
                # and the answer's sentence names the stories that named
                # the descoped one as a dependency (ORCH-1467, D2)
                if answer.get("error"):
                    notes.append(answer["error"])
                if answer.get("note"):
                    notes.append(answer["note"])
                continue
            notes.append(answer.get("error") or f"story {story} was kept")
            continue
        try:
            if not _adopt(story, state):
                continue
        except _AdoptionError as exc:
            notes.append(f"story {story} could not be adopted: {exc.message}")
            continue
        closure = closure_read(root, cycle, "story", story) or {}
        by = str(closure.get("admitted_by", "") or "plan")
        try:
            admit(root, cycle=cycle, story=story, run=run, admitted_by=by)
        except (AdmissionError, _WorktreeError, _StoreError) as exc:
            notes.append(f"story {story} could not be admitted: {exc}")
            continue
        HC.note_at_begin(root, cycle, story, run)
        try:
            measured = settle(root, cycle=cycle, story=story, run=run,
                              wait=wait, retry=retry)
        except _StoreError as exc:
            notes.append(f"story {story} could not be measured again: {exc}")
            continue
        if measured.get("state") == "pending":
            pending.append(story)
            continue
        units.append(build(root, cycle, story))
    return {"units": units, "notes": notes, "pending": pending}


def dependents_sentence(root, cycle: str, story: str, road: str = "settle") -> str:
    """The one sentence of ORCH-1467 (D2): the stories of ``cycle`` that name
    ``story`` in ``depends_on`` — ``''`` when the id is no story or no story
    of the cycle names it. Answered by ``vsdd decide``'s settle of a descope
    road and by the survey's own descope, so both name the dependents in the
    same words (the sentence is defined here, once). ORCH-1609: the sentence
    says what then happens and nothing more — it names only the dependents
    that are neither delivered (a merged delivery) nor descoped themselves
    (:func:`_settled`), and it says of them only that they no longer wait
    on the descoped one, never that they are admitted: at the settle (road
    ``"settle"``, the default) the survey has taken nothing out yet, so the
    words are conditional; the survey's own answer (road ``"survey"``) speaks
    after the mark."""
    from ...project import STORY_GRAMMAR

    if not STORY_GRAMMAR.fullmatch(story):
        return ""
    from ..catalogue import entries

    dependents = sorted(
        str(one.id) for one in entries(root, "story")
        if str(one.frontmatter.get("cycle", "") or "") == str(cycle)
        and story in [str(dep) for dep in
                      (one.frontmatter.get("depends_on") or [])]
        and not _settled(root, one)
    )
    if not dependents:
        return ""
    names = ", ".join(dependents[:-1])
    names = (f"{names} and {dependents[-1]}"
             if len(dependents) > 1 else dependents[0])
    many = len(dependents) > 1
    verb = "name" if many else "names"
    wait = "wait" if many else "waits"
    if road == "survey":
        return (f"{names} {verb} {story} as a dependency and no longer "
                f"{wait} on it.")
    pronoun = "they" if many else "it"
    return (f"{names} {verb} {story} as a dependency: once the wave survey "
            f"has taken {story} out, {pronoun} no longer {wait} on it.")


def _settled(root, one) -> bool:
    """Whether the dependent ``one`` stands to be admitted no longer:
    delivered (a merged delivery, by the row's own reader
    :func:`decisions.story_done`) or descoped itself (by
    :func:`catalogue.story_descoped`, a merged delivery winning) —
    ORCH-1609's filter, the readers the dependency row itself asks. A
    dependent whose closure cannot be read counts as unsettled, and the
    sentence names it: a written settle never fails for the sentence's
    sake (co-final-product-290-r2-C1-2)."""
    from ..catalogue import story_descoped
    from ..decisions import story_done
    from ..store import StoreCorrupt

    try:
        done = story_done(root, one.id)
    except StoreCorrupt:
        done = False
    return bool(done or story_descoped(root, one))


def descope(root, cycle: str, story: str, decision, *, config) -> dict:
    """Take a rejected story out of the cycle (D2): the worktree's proofs
    (5.3 — the story's own worktree of this project, on the story's
    branch), then ``close_pull`` (RS P3 b), then the closure —
    ``state: closed``, ``closed``, ``descoped: <the decision's qualified
    id>`` — then the worktree, never forced, which a killed call leaves
    standing until ``survey-upkeep``'s repair. Answers
    ``{"state": "descoped"}``; a proof that fails, or a pull request the
    tool cannot close, keeps the story — ``{"state": "kept", "error": ...}``
    — and the next survey repeats."""
    root = root_of(root)
    from ..cycles import closure_update
    from ..store import now as now_stamp
    from .. import worktrees

    ident = str(decision.get("id", "") or "")
    if "@" not in ident and decision.get("kind"):
        ident = f"{decision.get('kind', '')}.{story}"
    qual = ident if "@" in ident else f"{ident}@{cycle}"

    # ORCH-729: nothing of a story another clone holds is touched by a
    # descope. The claim is read first among the proofs, before the
    # worktree and before the host is asked: held elsewhere, the story is
    # kept with the claim's own refusal (M-HELD) and its ways on.
    from .. import claims as _claims

    if _claims.state_of(root, cycle, story) == "elsewhere":
        held = _claims.read(root, cycle, f"story.{story}") or {}
        return {"state": "kept",
                "error": _claims.m_held(f"story.{story}", cycle, held)}

    tree = worktrees.story_path(root, story)
    if (tree / ".git").exists():
        from ... import project

        branch = worktrees.branch_name(config, story)
        if project.main_checkout(tree) != root or project.read_branch(tree) != branch:
            return {
                "state": "kept",
                "error": (f"the worktree at {tree} is not the story's work "
                          f"on {branch}: nothing is touched"),
            }

    from ...delivery.governed import close_pull

    closed = close_pull(root, cycle, story)
    if not closed.get("ok"):
        return {"state": "kept", "error": closed.get("error")
                or "the pull request could not be closed"}

    stamp = now_stamp()

    def mutate(record: dict) -> None:
        record["state"] = "closed"
        record["closed"] = stamp
        record["descoped"] = qual

    closure_update(root, cycle, "story", story, mutate)
    error = ""
    try:
        worktrees.remove_story(root, story, force=False)
    except worktrees.WorktreeError as exc:
        # 5.2: a worktree a killed descope left stays
        error = f"the worktree could not be removed: {exc}"
    # (D2) of ORCH-1467: nothing of a descope is silent. The survey's own
    # answer names, in one sentence, the stories of the cycle that named the
    # descoped one as a dependency and say that they no longer wait on it
    # (ORCH-1609: the mark stands by then, so the words speak outright) —
    # the settle road's sentence of the decide command and of the typed road
    # is conditional; every road to a descope passes through this function,
    # and the sentence is the one :func:`dependents_sentence` composes.
    note = dependents_sentence(root, str(cycle), story, road="survey")
    answer = {"state": "descoped"}
    if note:
        answer["note"] = note
    if error:
        answer["error"] = error
    return answer


def spikes_used(root, cycle: str, workflow: str, subject: str) -> int:
    """The unit's spike ledger entries — ``spikes.unit_of(asker)`` names the
    unit — opened in the cycle: the entry's run, when it names one, belongs
    to the cycle; an entry without a run counts for the unit it names."""
    root = root_of(root)
    from ..runs import run_read
    from ..spikes import spikes_list, unit_of

    want = unit_of(f"{workflow}/{subject}" if workflow else str(subject))
    count = 0
    for entry in spikes_list(root):
        if unit_of(str(entry.get("asker", ""))) != want:
            continue
        run = str(entry.get("run", "") or "")
        if not run:
            count += 1
            continue
        record = run_read(root, run)
        if record is None or str(record.get("cycle", "")) == cycle:
            count += 1
    return count
