"""The survey's preconditions (tables/preconditions.toml; plan survey.md 3.1,
decision D2).

One function per predicate and ``check`` over them, in the order the plan
fixes, evaluated before anything is written — an unmet precondition stops the
survey with every row listed and only the caller marker consumed. The route's
"could run" test is the same ``check`` with ``hooks_alive=None``, which leaves
that row out.
"""

from __future__ import annotations

from .store import root_of

__all__: list[str] = []  # the facade lists only state-api names


#: The named rows a frame may ask for (plan survey-plan.md 3.4):
#: ``fn(root, cycle, subject) -> (met, detail)``. A frame names its rows;
#: ``COMMON`` holds those of all. One home per row.
ROWS: dict[str, object] = {}

#: The rows every frame is checked against beyond its own.
COMMON: tuple[str, ...] = ()

#: Marks a ``check`` call that judges no verdict: the row ``shipped_script``
#: stays out (the route's "could run" form leaves it out as it leaves
#: ``hooks_alive`` out; plan widen/wave-4/origin-refusals.md 2). A caller
#: that passes a verdict — the marker's ``origin``, ``None`` included —
#: gets the row.
LEFT_OUT = object()

#: What the ``hooks_alive`` row says when unmet: the survey's no-marker
#: error carries it before the ``shipped_script`` row (RS P4), so the bound
#: test builds the same prefix from this constant.
HOOKS_ALIVE_UNMET = "no caller marker: the hooks are not active for this session"


def _row_cycle_open(root, cycle: str, subject: str) -> tuple[bool, str]:
    """One open cycle, no hotfix."""
    del subject
    from .cycles import cycles_open

    try:
        open_cycles = cycles_open(root)
    except Exception as exc:
        return False, f"the cycles cannot be read: {exc}"
    if not open_cycles:
        return False, "no cycle is open"
    if len(open_cycles) > 1:
        return False, "more than one cycle is open"
    if open_cycles[0].get("kind") == "hotfix":
        return False, "a hotfix cycle is open"
    return True, ""


def _row_picked_cycle_open(root, cycle: str, subject: str) -> tuple[bool, str]:
    """The picked cycle is an open cycle: a hotfix cycle the survey picked
    meets it too, also beside an open product cycle (D3). ``verify`` and
    ``release`` ask for it in place of ``cycle_open`` (plan survey.md 3.1 as
    widened, widen-survey-build-r4-C1-2); a frame whose row is the one open
    cycle, no hotfix, keeps ``cycle_open``."""
    del subject
    from .cycles import cycles_open

    if not cycle:
        return False, "no cycle is open"
    try:
        open_cycles = cycles_open(root)
    except Exception as exc:
        return False, f"the cycles cannot be read: {exc}"
    for record in open_cycles:
        if str(record.get("id", "")) == cycle:
            return True, ""
    return False, f"the picked cycle {cycle} is not open"


def _row_brief_approved(root, cycle: str, subject: str) -> tuple[bool, str]:
    """The open cycle's ``brief`` decision reads ``approved``."""
    del subject
    from .decisions import decision_status, decisions_list

    try:
        for qualified, _record in decisions_list(root, cycle=cycle, kind="brief"):
            return decision_status(root, qualified) == "approved", "" if decision_status(
                root, qualified
            ) == "approved" else f"the brief decision is {decision_status(root, qualified)}"
    except Exception as exc:
        return False, f"the decisions cannot be read: {exc}"
    return False, "no brief decision is open for the cycle"


def _row_spec_approved(root, cycle: str, subject: str) -> tuple[bool, str]:
    del cycle, subject
    try:
        return _spec_approved(root)
    except Exception as exc:
        return False, f"the decisions cannot be read: {exc}"


def _row_own_spec(root, cycle: str, subject: str) -> tuple[bool, str]:
    """The request is not ``brief``, or ``own_spec_status`` is ``approved``
    (finding CL-R2)."""
    from .cycles import cycle_read, own_spec_status

    del subject
    try:
        record = cycle_read(root, cycle) or {}
        if str(record.get("request", "")) != "brief":
            return True, ""
        return own_spec_status(root, cycle) == "approved", (
            "" if own_spec_status(root, cycle) == "approved"
            else "the cycle began with a brief and has no approved spec decision of its own"
        )
    except Exception as exc:
        return False, f"the cycle cannot be judged: {exc}"


def _row_baseline_exists(root, cycle: str, subject: str) -> tuple[bool, str]:
    del cycle, subject
    try:
        from .surveys.feature import baseline_of

        name = baseline_of(root)
    except Exception as exc:
        return False, f"the baseline cannot be judged: {exc}"
    return bool(name), "" if name else "no baseline exists (a release, an ingest, or an import)"


def _row_gap_amended(root, cycle: str, subject: str) -> tuple[bool, str]:
    """An ``active`` amendment request, read through the one typed query
    (WR-survey-story-C1-4 part 2: ``requests.amendments_active`` over the
    frame's cycle)."""
    from .requests import amendments_active

    try:
        rows = amendments_active(root, cycle)
    except Exception as exc:
        return False, f"the requests cannot be read: {exc}"
    return bool(rows), "" if rows else "no amendment request is active"


def _row_reference_present(root, cycle: str, subject: str) -> tuple[bool, str]:
    """``.reference/<ref>`` is a git work tree; with no reference the run
    reads the project itself and the row holds. A subject naming a hub's
    member is that member's project run (WR-hub-state-C1-2): its inventory
    is the member's directory, no reference of it is read."""
    del cycle
    if not subject:
        return True, ""
    from ..config import ConfigError, load as load_config
    from ..hub import is_hub, member_entry

    try:
        config = load_config(root / ".factory" / "factory.toml")
    except (ConfigError, OSError):
        config = None
    if config is not None and is_hub(config) and member_entry(config, str(subject)):
        return True, ""
    tree = root / ".reference" / subject
    if not tree.is_dir():
        return False, f".reference/{subject} is not there"
    if not (tree / ".git").exists():
        return False, f".reference/{subject} is not a git work tree"
    return True, ""


def _row_story_admitted(root, cycle: str, subject: str) -> tuple[bool, str]:
    """The story is in the open wave, or its closure carries
    ``admitted_by`` (decision D4, ``admission.admissible``)."""
    if not cycle:
        return False, "no cycle is open"
    return admissible_row(root, cycle, subject)


def _row_dependencies_delivered(root, cycle: str, subject: str) -> tuple[bool, str]:
    """Every ``depends_on`` story holds ``delivery.merged_sha``."""
    if not cycle:
        return False, "no cycle is open"
    return _dependencies(root, cycle, subject)


def _row_commands_configured(root, cycle: str, subject: str) -> tuple[bool, str]:
    """``[commands]`` names ``test`` and ``test_report`` — at a hub, the
    run's member's view (hub-state 3.6)."""
    del cycle
    return _commands(root, subject)


def _row_layout_hub(root, cycle: str, subject: str) -> tuple[bool, str]:
    """The project's layout is ``hub`` (plan widen/wave-4/hub-state.md 3.6:
    the ``multi`` survey's own row) — the one layout test, ``VH.is_hub``
    (WR-hub-state-23)."""
    del cycle, subject
    from .. import hub as vh
    from ..config import ConfigError, load

    try:
        met = vh.is_hub(load(root / ".factory" / "factory.toml"))
    except (ConfigError, OSError) as exc:
        return False, f"the configuration does not load: {exc}"
    return met, "" if met else "the project's layout is not hub: run vsdd init --hub"


def _row_plan_ready(root, cycle: str, subject: str) -> tuple[bool, str]:
    """The plan unit is closed and no ``plan`` decision is open — the
    routes table's "the plan is ready" (``surveys.plan.plan_ready``)."""
    del subject
    try:
        from .surveys.plan import plan_ready

        met = plan_ready(root, cycle)
    except Exception as exc:
        return False, f"the plan cannot be judged: {exc}"
    return met, "" if met else "the plan is not ready"


def _row_baseline_check(root, cycle: str, subject: str) -> tuple[bool, str]:
    """D5 (SB-F1): the plan closure carries ``waves`` — ``plan schedule``
    measures the baseline in the job that writes them and stores nothing
    else."""
    del subject
    from .cycles import closure_read

    try:
        plan = closure_read(root, cycle, "plan", "") or {}
    except Exception as exc:
        return False, f"the plan closure cannot be read: {exc}"
    waves = plan.get("waves")
    met = isinstance(waves, dict) and bool(waves)
    return met, "" if met else "the plan closure has no waves"


def _row_earlier_waves_closed(root, cycle: str, subject: str) -> tuple[bool, str]:
    """The subject is a key of ``waves``, not closed, and each key sorting
    before it is closed (3.1). A member's part subject ``W-NN.<repo>`` reads
    as its wave — the part's run is judged by the wave it belongs to
    (WR-hub-state-1)."""
    from .admission import _wave_closed
    from .cycles import closure_read
    from ..hub import split_subject

    try:
        plan = closure_read(root, cycle, "plan", "") or {}
    except Exception as exc:
        return False, f"the plan closure cannot be read: {exc}"
    waves = plan.get("waves") or {}
    subject = split_subject(str(subject or ""))[0]
    if not subject:
        return True, ""
    if subject not in waves:
        return False, f"wave {subject!r} is not in the plan closure"
    for name in sorted(waves):
        if str(name) == subject:
            break
        try:
            closed = _wave_closed(root, cycle, str(name))
        except Exception as exc:
            return False, f"the wave closure cannot be read: {exc}"
        if not closed:
            return False, f"wave {name} is open"
    return True, ""


def _admitted_units_of(root, cycle: str) -> list:
    """The cycle's admitted, not descoped story closures."""
    from .cycles import closures_list

    units = []
    for closure in closures_list(root, cycle):
        if str(closure.get("workflow", "")) != "story":
            continue
        if closure.get("admitted_by") and not closure.get("descoped"):
            units.append(str(closure.get("subject", "")))
    return sorted(units)


def _done_or_descoped(root, cycle: str, story: str) -> bool:
    from .cycles import closure_read

    closure = closure_read(root, cycle, "story", story) or {}
    if closure.get("descoped"):
        return True
    return bool((closure.get("delivery") or {}).get("merged_sha"))


def _row_verify_ready(root, cycle: str, subject: str) -> tuple[bool, str]:
    """Row 17's first clause (3.6): a ``standard`` product or feature cycle
    with its plan and every wave closed; or — route ``trivial``, ``bugfix``
    or ``hotfix``, or kind ``maintenance`` — a story admitted, each admitted
    one delivered or descoped. And the release decision absent, ``stale`` or
    ``revise``: an approved one is row 18's."""
    del subject
    from .cycles import cycle_read
    from .decisions import decision_status

    try:
        record = cycle_read(root, cycle) or {}
        kind = str(record.get("kind", "") or "")
        route = str(record.get("route", "standard") or "standard")
        if kind in ("product", "feature") and route == "standard":
            from .admission import open_wave as _open_wave
            from .cycles import closure_read as _closure_read

            plan = _closure_read(root, cycle, "plan", "") or {}
            closed = str(plan.get("state", "")) == "closed"
            open_name = _open_wave(root, cycle)
            met = closed and not open_name
            detail = "" if closed else "the plan is not closed"
            if closed and open_name:
                detail = f"wave {open_name} is open"
        else:
            units = _admitted_units_of(root, cycle)
            met = bool(units) and all(
                _done_or_descoped(root, cycle, story) for story in units)
            detail = "" if units else "no story is admitted to the cycle"
            if units and not met:
                detail = ("a story admitted to the cycle is neither delivered "
                          "nor descoped")
        if not met:
            return False, detail
        from .store import StoreRefused

        try:
            status = decision_status(root, f"release@{cycle}")
        except StoreRefused:
            status = ""  # no release decision yet: row 17's last clause
        if status in ("", "stale", "revise"):
            return True, ""
        return False, f"the release decision is {status}"
    except Exception as exc:
        return False, f"the cycle cannot be judged: {exc}"


def _row_release_approved(root, cycle: str, subject: str) -> tuple[bool, str]:
    """M10: the release decision reads ``approved``; the remedy is the
    decide line, and for a stale one the verify workflow."""
    del subject
    from .decisions import decision_status
    from .store import StoreRefused

    try:
        status = decision_status(root, f"release@{cycle}")
    except StoreRefused:
        return False, "no release decision is open for the cycle"
    except Exception as exc:
        return False, f"the decisions cannot be read: {exc}"
    if status == "approved":
        return True, ""
    remedy = ": /vsdd-factory:verify" if status == "stale" else (
        f": vsdd decide release@{cycle} approve")
    return False, f"decision release@{cycle} is {status or 'absent'}{remedy}"


ROWS.update(
    {
        "cycle_open": _row_cycle_open,
        "picked_cycle_open": _row_picked_cycle_open,
        "brief_approved": _row_brief_approved,
        "spec_approved": _row_spec_approved,
        "own_spec": _row_own_spec,
        "baseline_exists": _row_baseline_exists,
        "gap_amended": _row_gap_amended,
        "reference_present": _row_reference_present,
        "story_admitted": _row_story_admitted,
        "dependencies_delivered": _row_dependencies_delivered,
        "commands_configured": _row_commands_configured,
        "plan_ready": _row_plan_ready,
        "baseline_check": _row_baseline_check,
        "earlier_waves_closed": _row_earlier_waves_closed,
        "verify_ready": _row_verify_ready,
        "release_approved": _row_release_approved,
        "layout_hub": _row_layout_hub,
    }
)


def check(root, workflow: str, *, subject: str = "", cycle: str = "", hooks_alive=None,
          origin=LEFT_OUT, row_names=None) -> list[dict]:
    """Every precondition of ``workflow`` as ``{name, met, detail}`` rows.

    ``hooks_alive=None`` leaves that row out — the route's "could run" form.
    ``story`` keeps the slice's rows; a workflow of the frame machine gets
    ``COMMON`` and the rows its frame names, and a caller that names rows —
    a frame's own preconditions step names ``COMMON`` and its frame's —
    gets exactly those. ``origin=LEFT_OUT`` leaves the row
    ``shipped_script`` out; a verdict given — the marker's ``origin``,
    ``None`` for a call that carries none — is judged and listed first with
    the rows that read only the marker (O-OPEN; decision D2).
    """
    root = root_of(root)
    rows = [_project_ready(root)]
    if hooks_alive is not None:
        rows.append(
            {
                "name": "hooks_alive",
                "met": bool(hooks_alive),
                "detail": "" if hooks_alive else HOOKS_ALIVE_UNMET,
            }
        )
    if origin is not LEFT_OUT:
        from . import origin_refusal as _origin_refusal

        rows.append(_origin_refusal.survey_row(origin, workflow=workflow, subject=subject))
    if workflow == "story":
        ok, detail = _spec_approved(root)
        rows.append({"name": "spec_approved", "met": ok, "detail": detail})
        ok, detail = admissible_row(root, cycle, subject)
        rows.append({"name": "story_admitted", "met": ok, "detail": detail})
        ok, detail = _dependencies(root, cycle, subject)
        rows.append({"name": "dependencies_delivered", "met": ok, "detail": detail})
        ok, detail = _commands(root, subject)
        rows.append({"name": "commands_configured", "met": ok, "detail": detail})
    elif _framed(workflow):
        # WR-survey-build-1: the framed branch is kept — a caller that names
        # rows gets exactly those, and the frame machine's own steps (which
        # pass none) get ``COMMON`` and the frame's rows, as at the base.
        from .surveys import FRAMES

        names = tuple(row_names) if row_names is not None else (
            COMMON + FRAMES[workflow].preconditions
        )
        for name in names:
            fn = ROWS.get(name)
            if fn is None:
                rows.append({"name": name, "met": False,
                             "detail": "the row is not built"})
                continue
            ok, detail = fn(root, cycle, subject)
            rows.append({"name": name, "met": bool(ok), "detail": detail})
    return rows


def _framed(workflow: str) -> bool:
    from .surveys import FRAMES

    return workflow in FRAMES


def _project_ready(root) -> dict:
    from .mount import detect

    condition = detect(root)
    met = condition == "ready"
    detail = "" if met else f"the project is {condition}"
    return {"name": "project_ready", "met": met, "detail": detail}


def _spec_approved(root) -> tuple[bool, str]:
    from .decisions import spec_approved

    try:
        return spec_approved(root)
    except Exception as exc:  # a corrupt record is an unmet row, not a crash
        return False, f"the decisions cannot be read: {exc}"


def admissible_row(root, cycle: str, story: str) -> tuple[bool, str]:
    if not cycle:
        return False, "no cycle is open"
    from .admission import admissible

    try:
        return admissible(root, cycle, story)
    except Exception as exc:
        return False, f"the story cannot be judged: {exc}"


def _dependencies(root, cycle: str, story: str) -> tuple[bool, str]:
    """The closure of every ``depends_on`` story holds ``delivery.merged_sha``.

    The one predicate is ``decisions.story_done`` (WB-catalogue-3): a
    dependency a cycle closed earlier has delivered meets the stories that
    name it, as the plan gate and the schedule already hold
    (WR-gate-plan-4, D11). The import sits in the function beside the
    file's other row imports."""
    if not cycle:
        return False, "no cycle is open"
    from .artifacts import ArtifactError, load_artifact
    from .decisions import story_done

    try:
        meta = load_artifact(root, story).frontmatter
    except ArtifactError:
        return True, ""  # the missing file is story_admitted's refusal to name
    waiting = []
    for dep in meta.get("depends_on") or []:
        dep = str(dep)
        if not story_done(root, dep):
            waiting.append(dep)
    if waiting:
        return False, "waiting on " + ", ".join(waiting)
    return True, ""


def _commands(root, subject: str = "") -> tuple[bool, str]:
    """``[commands]`` of the configuration the unit runs under: the member's
    view at a hub (hub-state 3.6), the project's own otherwise."""
    from ..config import ConfigError

    try:
        from . import hub as SH

        config = SH.subject_config(root, subject)
        commands = config.data["commands"]
    except ConfigError as exc:
        return False, f"the configuration does not load: {exc}"
    missing = [key for key in ("test", "test_report") if not commands.get(key)]
    if missing:
        return False, "[commands] is missing " + ", ".join(missing)
    return True, ""
