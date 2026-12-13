"""The route: the rows of ``tables/routes.toml`` the slice builds, as an
ordered list of named predicate functions (plan survey.md 3.5, decision D12).

Built: rows 1 and 2 (not initialised; a live lock), rows 10 (feature with
amend), 12 to 16 (spec, missing commands, plan — with the amendment clause,
waiting on decisions, wave) and the spike line between the plan row and row
15, in the table's order; and the guard D12 adds after row 2, which answers
out loud for every state a built row does not match. Never raises for a
readable project: a store this walk cannot read answers the human line
naming the file (5.1), and the walk ends at the guard's answer.
"""

from __future__ import annotations

from .store import StoreError, root_of

__all__: list[str] = []  # the facade lists only state-api names

_NOT_BUILT = "this project state needs a route row that is not built yet"

#: Row 13's paths words (ORCH-523): the ``[paths]`` line the human answer
#: names beside the ``[commands]`` lines, the factory lines a person adds.
#: Laid for the route's row 13 alone — the maintain survey's report-only
#: frame reads :func:`missing_commands_line`, which carries the commands'
#: words alone (the ruling's (Q2)).
_TESTS_ASK = "[paths] tests = <the globs of the tests class>"

#: The base's clause for what the toolchain file supplies, as
#: :func:`missing_commands_line` spells it: the splice of row 13's paths
#: words sits before this clause, where the line carries one.
_SUPPLY_CLAUSE = " (the toolchain file supplies none of them: "


def _decisions_first(walk):
    """ORCH-165: the route never names a survey that refuses the state.
    Every call passes through unchanged (``*args, **kwargs`` — the ``def``
    line is another round's to change), and the answer that comes back is
    read, when it is of kind ``workflow``, against the survey's own wait
    predicate (:func:`surveys.steps.waiting_decision`) for the unit and the
    cycle that survey would read — one rule for every row at once, the
    before-rows and the tail among them. A store the predicate cannot read
    answers as the walk's rows do (5.1), never a silent pass."""

    def walked(*args, **kwargs):
        answer = walk(*args, **kwargs)
        root = kwargs.get("root", args[0] if args else None)
        if (root is None or not isinstance(answer, dict)
                or answer.get("kind") != "workflow"):
            return answer
        try:
            return _held_by_decision(root, answer)
        except StoreError as exc:
            return _human(f"the route cannot read the store: {exc}")

    return walked


@_decisions_first
def next_step(root, _hub: bool = True) -> dict:
    """The first matching row, as ``{kind, command, args}``; of kind ``human``
    the ``args.reason`` is the line for the person (decision D10). At a hub
    the walk is widened by :func:`vsdd.state.hub.route` (hub-state 3.7);
    ``_hub=False`` walks it as a single project — the hub route's own
    recursion, not a caller's keyword."""
    root = root_of(root)
    if not _initialised(root):
        return _human("the project is not initialised; run /vsdd-factory:setup",
                      command="/vsdd-factory:setup")
    answer = _live_lock_answer(root)
    if answer is not None:
        return answer
    from .surveys.routes import second_cycle

    config = _config(root)
    if config is None:
        # S3B-survey-2: the real state is a broken configuration, not an
        # unbuilt route row — the answer names the fault and the file.
        return _human(
            f"the configuration does not load: {_config_fault(root)}; "
            "fix .factory/factory.toml before anything runs"
        )
    try:
        layout = config.data["project"]["layout"]
    except (KeyError, TypeError):
        layout = "single"
    if layout == "hub" and _hub:
        from . import hub as SH

        return SH.route(root, config, lambda: next_step(root, _hub=False))
    from .surveys.routes import before_rows

    # HR-8 (RESOLUTIONS-hub.md 4.6, the plan's 1.3): the hotfix branch's hub
    # refusal. A hotfix cycle at a hub is not built in this release: the walk
    # answers the refusal line the release command spells, the request that
    # would open one stays queued (the base's M5 answered), and no wave,
    # verify or release run is served for the cycle at the hub. The kind
    # alone refuses (widen-hub-deliver-r1-C1-2): a feature cycle whose route
    # is hotfix — the critical-bug-fix fast route — walks, as the release
    # command releases it.
    if layout == "hub":
        for one in _cycles(root):
            if str(one.get("kind", "") or "") == "hotfix":
                return _human("a hotfix cycle at a hub is not built in this release")
    answer = before_rows(root, config)
    if answer is not None:
        return answer
    cycles = _cycles(root)
    picked = second_cycle(root, cycles)
    if picked is None:
        return _guard()
    cycle, cycle_arg = picked
    cycle_id = str(cycle.get("id", ""))
    kind = str(cycle.get("kind", "") or "")
    # WR-survey-build-17: the default only when the key is absent — an empty
    # route is no route, and rows 12 to 16 serve it not, as at the base; the
    # tail's rows answer for it, the guard behind them (ORCH-107).
    route_name = str(cycle.get("route", "standard"))
    # R2: a feature cycle walks the standard rows with the product's; the
    # verify rows serve a cycle of no plan too — route trivial, bugfix or
    # hotfix, or kind maintenance (3.6).
    standard = kind in ("product", "feature") and route_name == "standard"
    if not (standard or route_name in ("trivial", "bugfix", "hotfix")
            or kind in ("maintenance", "hotfix")):
        # ORCH-107: the last row cannot be carried by tail_rows for this
        # cycle alone — the admission here would cut it off before the
        # tail — so the cycle goes to the tail's rows, whose decision row
        # answers for its own open decisions (a change-request cycle's
        # among them), and the guard answers behind them.
        from .surveys.routes import tail_rows

        return tail_rows(root, cycle, cycle_arg) or _guard()

    # The rows a store fault can stand behind, one handler for all of them:
    # a record this walk cannot read answers the human line naming the file
    # (5.1), like the before-rows hook.
    try:
        # Ahead of row 12 (ORCH-156): a change request's specification is
        # `feature`'s to write and to revise — the workflow whose checkpoint
        # opened the cycle's own spec decision — and `spec` is for a cycle
        # that began with a brief. No brief clause: a project that never
        # had a brief is sent here too.
        if kind == "feature" and standard and _own_spec(root, cycle) in ("", "revise"):
            return _workflow("feature", cycle_arg)
        # Row 12: the brief is approved and the cycle's own specification is
        # not converged, or its decision asked for revision (CL-R2: the
        # cycle's own decision is the one in cycles/<cycle>/decisions/).
        # A standard cycle's row: a hotfix or a maintenance cycle is cut
        # from its tag and owes no specification of its own, and a fast
        # route's cycle (bugfix, trivial or hotfix) owes no specification
        # either (ORCH-140).
        if (
            standard
            and _brief_approved(root)
            and _own_spec(root, cycle) in ("", "revise")
        ):
            return _workflow("spec", cycle_arg)
        # Row 13: the specification is approved and [commands] has no test
        # or test_report. The plan is read whenever a key is missing, so a
        # refused file is named with its error whichever row would answer;
        # while the plan row answers in this row's place, the keys the
        # approved toolchain's pending plan supplies are not asked: that
        # survey holds the run's lock, and its settle step applies the file
        # (ORCH-357). In every other state the row asks as it would
        # without the plan.
        if _spec_ok(root):
            # The R4 region, in the table's order (WR-survey-story-1): row
            # 10, then the plan row (row 14), then the spike line and rows
            # 15 and 16. Read once, for the bound and the rows alike.
            wave, waiting, runnable, held, effective = _wave_walk_state(root, cycle_id)
            phase = _amendment_phase(root, cycle_id)
            plan_next = not (phase == "open" and wave and not effective) and (
                (standard and not _plan_closed(root, cycle_id)) or phase == "approved"
            )
            line = missing_commands_line(config, root, supply=plan_next)
            # Row 13's paths words (ORCH-523, ruling (Q1)) are laid here, on
            # a line of their own behind the call — the call keeps every
            # byte (the landed rows frt-route-plan-not-read and
            # frt-route-bound-taken-off are anchored on it). Where the
            # commands stand (no line), the route answers as on the base:
            # the empty tests class is said by the status's readiness row
            # and by the surveys' precondition, not by the route. The
            # words sit behind the commands' words and before the
            # toolchain file's refusal where the line carries one.
            if line:
                words = _tests_ask(config, root, plan_next)
                if words:
                    head, clause, tail = line.partition(_SUPPLY_CLAUSE)
                    line = f"{head} and {words}{clause}{tail}"
            if line:
                return _human(line)
            # Row 10: the amendment request is in flight and the cycle's own
            # specification is not approved again after it — the amendment
            # survey, with nothing else in the open wave able to run.
            if phase == "open" and wave and not effective:
                answer = {"kind": "workflow", "command": "feature",
                          "args": {"amend": True}}
                if cycle_arg:
                    answer["args"]["cycle"] = cycle_arg
                return answer
            # Row 14: the plan unit not closed, or an amendment approved
            # after the plan's ``closed`` stamp (the plan not re-traced) —
            # in a cycle whose route is standard, which is what needs a plan.
            if (standard and not _plan_closed(root, cycle_id)) or phase == "approved":
                return _workflow("plan", cycle_arg)
            answer = _wave_rows(root, cycle_id, wave, waiting, runnable, held,
                                effective, cycle_arg)
            if answer is not None:
                return answer
    except StoreError as exc:
        return _human(f"the route cannot read the store: {exc}")
    from .surveys.routes import tail_rows

    return tail_rows(root, cycle, cycle_arg) or _guard()


def _own_spec(root, cycle: dict) -> str:
    """The open cycle's own ``spec`` decision's status (CL-R2's one
    predicate, R3). A store it cannot read raises ``StoreError``: the walk
    answers the human line naming the file (5.1, WR-survey-story-13) —
    no row is skipped without a word."""
    from .cycles import own_spec_status

    return own_spec_status(root, str(cycle.get("id", "")))


def _amendment_phase(root, cycle_id: str) -> str:
    """Where the cycle's active amendment request stands, one predicate for
    rows 10 and 14 (R4, WR-survey-story-1): ``"open"`` when an active
    amendment request's cycle's own ``spec`` decision is not approved again
    after the request's ``received`` — the amendment survey is owed, row
    10; ``"approved"`` when it was settled after both the request's
    ``received`` and the plan closure's ``closed`` stamp — the amended
    specification approved, the plan not re-traced, row 14's second clause;
    ``""`` when no active amendment request answers. The comparison is
    surveys.plan's checkpoint_closure (D10), shared
    (:func:`surveys.plan.own_spec_settled`)."""
    from .cycles import closure_read, own_spec_status
    from .requests import amendments_active
    from .surveys.plan import own_spec_settled

    active = amendments_active(root, cycle_id)
    if not active:
        return ""
    if own_spec_status(root, cycle_id) != "approved":
        return "open"
    settled = own_spec_settled(root, cycle_id)
    closure = closure_read(root, cycle_id, "plan", "") or {}
    closed = str(closure.get("closed", "") or "")
    for item in active:
        received = str(item.get("received", "") or "")
        if settled > received and (not closed or settled > closed):
            return "approved"
        return "open"
    return ""


def _held_stories(root, cycle_id: str, runnable: list[str]) -> list[dict]:
    """The runnable stories an active settlement request holds, read
    without a lock or a write through the survey's read-only hold
    (P3OPS-14 part 2, WR-survey-story-2): each answer carries the request's
    id and its spike name, ``""`` for an amendment."""
    from .surveys.settle import held_by

    held = []
    for story in runnable:
        answer = held_by(root, cycle_id, story)
        if answer:
            held.append(
                {"story": story, "request": answer["request"], "spike": answer["spike"]}
            )
    return held


def _wave_walk_state(root, cycle_id: str) -> tuple:
    """``(wave, waiting, runnable, held, effective)`` — the open wave's
    inputs of rows 10, 14's clause, the spike line and rows 15 and 16,
    computed once per walk."""
    wave, waiting, runnable = _wave_state(root, cycle_id)
    held = _held_stories(root, cycle_id, runnable) if wave else []
    held_ids = {item["story"] for item in held}
    effective = [story for story in runnable if story not in held_ids]
    return wave, waiting, runnable, held, effective


def _wave_rows(root, cycle_id: str, wave, waiting, runnable, held, effective,
               cycle_arg: str = "") -> dict | None:
    """The spike line (R4) ahead of the built rows 15 and 16, in the table's
    order; ``None`` when none of them matches. Row 10 is the caller's, ahead
    of the plan row. Every story here is held by its spike request: an
    amendment hold in ``held`` means an active amendment request in the
    cycle, and then row 10 or the plan row has answered already. The wave's
    own open decision answers before row 16: a survey of the wave would
    refuse on it."""
    if not wave:
        return None
    # The spike line: every story that could run is held by its active
    # settlement request; the line names the spikes to close.
    if held and not effective:
        answer = _human(
            "the stories wait on their settlement requests: "
            + "; ".join(f"{item['story']} on spike {item['spike']}" for item in held)
        )
        answer["args"]["spikes"] = [item["spike"] for item in held]
        return answer
    # Rows 15 and 16: the open wave.
    if waiting and not runnable:
        # ORCH-597: the wave's own open decisions are named after the
        # stories', the story's first — a person who settles one is not
        # sent round for the other.
        listed = list(waiting) + [dec for dec in _open_decisions_on(root, wave)
                                  if dec not in waiting]
        answer = _human("the decisions: " + ", ".join(dec for dec in listed))
        answer["args"]["decisions"] = listed  # D10: the ids are listed
        return answer
    wave_decisions = _open_decisions_on(root, wave)
    if wave_decisions:
        answer = _human("the wave's decision: " + ", ".join(wave_decisions))
        answer["args"]["decisions"] = wave_decisions
        return answer
    return _workflow("wave", cycle_arg)  # a wave is open, or a later wave has runnable stories


# --------------------------------------------------------------- helpers ---


def _human(reason: str, command: str = "") -> dict:
    return {"kind": "human", "command": command, "args": {"reason": reason}}


def _workflow(command: str, cycle_arg: str = "") -> dict:
    args = {"cycle": cycle_arg} if cycle_arg else {}
    return {"kind": "workflow", "command": command, "args": args}


def _guard() -> dict:
    return _human(_NOT_BUILT)


def _initialised(root) -> bool:
    return (root / ".factory" / "factory.toml").is_file()


def _live_lock_answer(root) -> dict | None:
    """The human answer while a live run lock stands (ORCH-197): the reason
    says until when the wait lasts — ``stale_at``, computed by the one
    function of state/locks.py that computes it — that a run stopped in
    this session continues when its command is typed again, that the held
    workflow's command typed again once the lock is stale takes it over,
    and the person's ``vsdd lock release --force``. The stamp and the
    workflow are the FIRST live entry's — the entry the status report's
    ``running`` names — not the earliest stamp over all entries
    (fix-upkeep-riders-C1-2). ``None`` when no live entry stands any more
    (the lock was freed as the answer was built): the walk goes on."""
    from .locks import _stale_at, lock_entries, lock_is_stale

    try:
        live = [entry for entry in lock_entries(root)
                if not lock_is_stale(root, entry)]
    except Exception:
        live = []
    if not live:
        return None
    first = live[0]
    at = str(_stale_at(root, first) or "")
    workflow = str(first.get("workflow", ""))
    when = f"wait until {at}" if at else "wait"
    return _human(
        f"a run lock is held by a live run: {when}; "
        "a run that stopped in this session continues when its command is "
        "typed again; once the lock is stale, "
        f"/vsdd-factory:{workflow} typed again takes it over; "
        "to free it by hand: vsdd lock release --force"
    )


def _config(root):
    from ..config import load

    try:
        return load(root / ".factory" / "factory.toml")
    except Exception:
        return None


def _config_fault(root) -> str:
    """Why the configuration does not load, for the route's answer
    (finding S3B-survey-2): the ConfigError's own line, or the reason the
    file cannot be read."""
    from ..config import ConfigError, load

    try:
        load(root / ".factory" / "factory.toml")
    except ConfigError as exc:
        return str(exc)
    except OSError as exc:
        return f"the file cannot be read ({exc.strerror or exc})"
    except Exception as exc:
        return str(exc)
    return "the file cannot be read"


def _request_queued(root) -> bool:
    """Kept for the story tests that read it directly; the route itself
    asks ``surveys.routes.before_rows`` (R1 of the wave's ORDER.md 1)."""
    requests = root / ".factory" / "requests"
    if not requests.is_dir():
        return False
    return any(requests.glob("*.md"))


def _cycles(root) -> list[dict]:
    from .cycles import cycles_open

    try:
        return cycles_open(root)
    except Exception:
        return []


def _decisions_of(root, kind: str) -> list[tuple[str, dict]]:
    from .decisions import decisions_list

    try:
        return decisions_list(root, kind=kind)
    except Exception:
        return []


def _latest_status(root, kind: str) -> tuple[str, str]:
    """The status of the newest decision of the kind, and its qualified id."""
    found = _decisions_of(root, kind)
    if not found:
        return "", ""
    from .decisions import order_key

    found.sort(key=order_key(found))
    qualified, record = found[-1]
    from .decisions import decision_status

    try:
        return decision_status(root, qualified), qualified
    except Exception:
        return "", qualified


def _brief_approved(root) -> bool:
    status, _ = _latest_status(root, "brief")
    return status == "approved"


def _spec_ok(root) -> bool:
    from .decisions import spec_approved

    try:
        return bool(spec_approved(root)[0])
    except Exception:
        return False


def _missing_commands(config) -> list[str]:
    commands = config.data.get("commands", {}) if hasattr(config, "data") else {}
    return [key for key in ("test", "test_report") if not commands.get(key)]


def asked_commands(config, root=None, *, supply=True) -> tuple[list[str], str]:
    """The ``[commands]`` keys a person is asked for, and the refusal of the
    toolchain file when its plan refuses it (ORCH-357). With ``root`` the
    plan is read once, and only when a key is missing. A refused file comes
    back as the second answer, with every key still asked, whichever row
    would answer next. Under ``supply`` — the plan row answering in this
    row's place, the route's bound — a key the pending lines of the table
    ``commands`` supply is not asked (an env or paths line of the same name
    supplies no command). Without ``root`` nothing more is read."""
    missing = _missing_commands(config)
    if not missing or root is None:
        return missing, ""
    from .toolchain import TOOLCHAIN_REL, toolchain_plan

    plan = toolchain_plan(root)
    state = str(plan.get("state", ""))
    if state == "refused":
        return missing, f"{TOOLCHAIN_REL} is refused: {plan.get('error', '')}"
    if state == "pending" and supply:
        supplied = {
            str(line.get("key", ""))
            for line in plan.get("lines", [])
            if line.get("table") == "commands"
        }
        return [key for key in missing if key not in supplied], ""
    return missing, ""


def _tests_ask(config, root, supply: bool) -> str:
    """Row 13's own paths words (ORCH-523, the ruling's (Q1)): asked only
    beside a commands ask — the caller carries them behind the commands'
    words of :func:`missing_commands_line`, which itself answers as on the
    base for every input and stays the one home of the commands' wording
    and of the maintain survey's reader. The [paths] words alone, or
    ``""``: the class's emptiness is a file read; the plan is read only
    where the class is empty, under the same bound as the commands — a
    ``tests`` key the approved toolchain file's pending lines supply is
    not asked while the plan row answers next (``supply``, ORCH-357). A
    refused file is named with its error on the line through
    :func:`asked_commands` alone, and the words stand. Not built for a
    hub: where the project's layout is ``hub`` there are no paths words,
    the line being the base's."""
    from .. import hub as vh
    from .status_readiness import _empty

    if vh.is_hub(config) or not _empty(config, "tests"):
        return ""
    from .toolchain import toolchain_plan

    asked_plan = toolchain_plan(root)
    state = str(asked_plan.get("state", ""))
    if state == "pending" and supply:
        supplied = any(
            str(line.get("key", "")) == "tests"
            for line in asked_plan.get("lines", [])
            if line.get("table") == "paths"
        )
        if supplied:
            return ""
    return _TESTS_ASK


def missing_commands_line(config, root=None, *, supply=True) -> str:
    """Row 13's line, the one home of the wording (ORCH-305): the route's
    human answer and the maintain survey's report-only frame say the lines
    to add to factory.toml alike. ``root`` lets the toolchain's pending
    plan stand for the person's keys, under the route's bound (``supply``,
    ORCH-357); ``""`` when no key is asked."""
    missing, refusal = asked_commands(config, root, supply=supply)
    if not missing:
        return ""
    line = (
        "the lines to add to factory.toml: [commands] "
        + " and ".join(
            f"{key} = <the project's {key} command>" for key in missing
        )
    )
    if refusal:
        line += f" (the toolchain file supplies none of them: {refusal})"
    return line


def _plan_closed(root, cycle: str) -> bool:
    from .cycles import closure_read

    closure = closure_read(root, cycle, "plan", "")
    return closure is not None and closure.get("state") == "closed"


def _wave_state(root, cycle: str) -> tuple[str, list[str], list[str]]:
    """``(open wave, open decisions, runnable stories)`` — the inputs of rows
    15 and 16 (D12). The wave is open while its closure is not ``closed``,
    whatever its stories' deliveries; the wave row owes a run of the wave's
    gate even after every story of the wave is delivered. The stories walked
    are the wave's survey units (ORCH-597): the plan's members and, after
    them, every story a run of the wave admitted."""
    from .admission import open_wave
    from .cycles import closure_read
    from .story_unit import position

    wave = open_wave(root, cycle)
    if not wave:
        return "", [], []
    plan = closure_read(root, cycle, "plan", "") or {}
    stories = ((plan.get("waves") or {}).get(wave)) or []
    if not isinstance(stories, list):
        return wave, [], []
    # ORCH-597: the survey's units of the wave stand beside the plan's
    # members, in the plan's order first: a fix story a round of the wave
    # admitted is a unit of the wave for the survey, and for the route
    # beside it, read through the survey's own reader (the one reading,
    # ORCH-165) so the two cannot drift.
    from .surveys.units import cycle_units

    stories = [str(story) for story in stories]
    for story in cycle_units(root, cycle, "wave", wave):
        if story not in stories:
            stories.append(story)
    waiting: list[str] = []
    runnable: list[str] = []
    for story in stories:
        story = str(story)
        if position(root, cycle, story) == "delivered":
            continue
        holders = _open_decisions_on(root, story)
        if holders:
            waiting.extend(holders)
            continue
        if _could_run(root, cycle, story):
            runnable.append(story)
    return wave, waiting, runnable


def _could_run(root, cycle: str, story: str) -> bool:
    """The route's "could run" test, the same ``preconditions.check`` the
    survey answers on with ``hooks_alive=None``, which leaves that row out."""
    from .preconditions import check

    try:
        rows = check(root, "story", subject=story, cycle=cycle, hooks_alive=None)
    except Exception:
        return False
    return all(row["met"] for row in rows)


def _open_decisions_on(root, story: str) -> list[str]:
    """Qualified ids of open decisions whose subject is ``story``."""
    from .decisions import decisions_list, decision_status

    found: list[str] = []
    try:
        pairs = decisions_list(root)
    except Exception:
        return []
    for qualified, record in pairs:
        ident = qualified.split("@", 1)[0]
        subject = ident.split(".", 1)[1] if "." in ident else ""
        if subject != story:
            continue
        try:
            if decision_status(root, qualified) == "open":
                found.append(qualified)
        except Exception:
            continue
    return found


def _held_by_decision(root, answer: dict) -> dict:
    """The answer when a decision holds the workflow's survey (ORCH-165):
    kind ``human`` with the reason ``the decisions: <ids>`` and the ids in
    ``args.decisions`` (D10: the ids are listed, so the driver pauses at
    the first) — the standing ``spec`` row's form, the last row's. The unit
    and the cycle are the survey's own, resolved as the frames resolve them
    (:func:`surveys.steps._cycle_for`, :func:`surveys.pick_cycle`): the
    answer's ``cycle`` argument, else the single open cycle for ``spec``,
    ``plan`` and ``feature``, ``pick_cycle``'s for ``wave``, ``verify`` and
    ``release``, an open maintenance cycle else the standing cycle for
    ``maintain`` (fix-route-blocked-C1-1: the maintain survey's request
    step, :func:`surveys.maintain.survey_request`, reads an open
    maintenance cycle where one is open and the standing cycle only
    otherwise, and its wait step reads that cycle — the route reads the
    decisions of the same cycle, so it never names a survey that refuses
    the state; and the base's read is kept beside it
    (co-final-product-29-C1-1): when that cycle holds no wait and is not
    the standing cycle, the standing cycle's wait on the unit is read
    still, as the base d1413e4a read it — with a decision open, no answer
    moves from the human line to the workflow), the standing cycle for the
    rest; the wave's subject is the open wave (its request step refuses
    when none is open, before the wait)."""
    from .cycles import STANDING, cycles_open
    from .surveys import FRAMES
    from .surveys.steps import waiting_decision

    command = str(answer.get("command", ""))
    frame = FRAMES.get(command)
    if frame is None:
        return answer
    cycle = str((answer.get("args") or {}).get("cycle", "") or "")
    if not cycle:
        cycles = cycles_open(root)
        if command in ("spec", "plan", "feature"):
            cycle = str(cycles[0].get("id", "")) if len(cycles) == 1 else ""
        elif command in ("wave", "verify", "release"):
            plain = [str(one.get("id", "")) for one in cycles
                     if one.get("kind", "") != "hotfix"]
            if plain:
                cycle = plain[0]
            else:
                hotfix = [str(one.get("id", "")) for one in cycles
                          if one.get("kind", "") == "hotfix"]
                cycle = hotfix[0] if hotfix else ""
        elif command == "maintain":
            maint = [str(one.get("id", "")) for one in cycles
                     if one.get("kind", "") == "maintenance"]
            cycle = maint[0] if maint else STANDING
        else:
            cycle = STANDING
    unit = command
    if command == "wave":
        from .admission import open_wave

        unit = open_wave(root, cycle) or command
    waiting = waiting_decision(root, frame.decision, cycle, unit)
    if not waiting and command == "maintain" and cycle != STANDING:
        # the base's read, kept beside the maintenance cycle's: a decision
        # on the maintain unit in the standing cycle held the route before
        # the maintain resolution and holds it still (no answer moves from
        # the human line to the workflow)
        waiting = waiting_decision(root, frame.decision, STANDING, unit)
    if not waiting and frame.workflow in ("feature", "verify"):
        # ORCH-600: a child of the frame's runs whose merge decision is open
        # is the stop — the survey answers for it and the person's word is
        # what waits, as the wave's rows answer its stories'.
        from .surveys.row_units import waiting_child

        waiting = waiting_child(root, cycle, frame.workflow)
    if not waiting:
        # ORCH-1516's rule, the wrap's second hold: an open blocked decision
        # of a frame of the cycle the survey reads — blocked.<frame>,
        # whatever frame the route is at — answers the person's line before
        # any row's workflow answer stands; the checkpoint's `blocked` and
        # the status name the decision with it, and the cycle is not driven
        # past a frame blocked for a reason. A story's or a wave's own
        # blocked decision stays with the rows that name it (the subjects
        # here are the frames), and the standing cycle is no open cycle.
        blocked = _open_blocked_frames(root, cycle)
        if blocked:
            held = _human("the decisions: " + ", ".join(blocked))
            held["args"]["decisions"] = blocked  # D10: the ids are listed
            return held
        return answer
    held = _human("the decisions: " + waiting)
    held["args"]["decisions"] = [waiting]  # D10: the ids are listed
    return held


def _open_blocked_frames(root, cycle: str) -> list[str]:
    """Bare ids of the open ``blocked.<frame>`` decisions of the cycle, the
    frames only (ORCH-1516: the route names an open blocked decision of any
    frame of the cycle, before any row answers a workflow). No cycle, no
    hold; the standing cycle is not an open cycle, and a decision of
    another cycle is not read — the bound's own words. A record the read
    cannot answer rises as the walk's rows' reads do: the wrap answers the
    human line naming the fault (5.1)."""
    from .cycles import STANDING
    from .decisions import decision_status, decisions_list
    from .surveys import FRAMES

    if not cycle or cycle == STANDING:
        return []
    # The frames whose unit is the frame's own name. The wave's, story's and
    # spike's units are the open wave's, the story's and the spike's own
    # names, never the command's, so a blocked decision whose subject is one
    # of those three names is no frame's own decision and holds nothing (the
    # wave row names the open wave outright):
    # test_blocked_wave_still_answers_the_wave_workflow.
    unit_frames = frozenset(FRAMES) - {"wave", "story", "spike"}
    found: list[str] = []
    for qualified, _record in decisions_list(root, kind="blocked", cycle=cycle):
        bare = qualified.split("@", 1)[0]
        subject = bare.split(".", 1)[1] if "." in bare else ""
        if subject not in unit_frames:
            continue
        if decision_status(root, qualified) == "open":
            found.append(bare)
    return found
