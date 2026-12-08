"""The ``maintain`` frame (plan widen/wave-3/survey-build.md 3.1, 3.2; RS
P9 c, P3 d).

``--report-only`` — asked, implied while a cycle of another kind is open,
or true while ``[commands]`` of the configuration the run reads holds no
``test`` or no ``test_report`` (ORCH-305: a fix story would stop at the
green gate) — runs the survey with no lock. The close reads the run's sweep
facts: a done record valid as sweep-data, or ``gate_sweep.sweep_data``
non-empty (RS P9 c; the gate-sweep promise stood in by the cross test until
``gate-sweep`` lands). The close writes the closure's ``report``, opens
``finding.maintain`` for a critical finding no ``fixable`` list holds, and
drops the run's sweep data. Each waiting story of the run gets its own
``merge.<s>`` (RS P3 d); the one batched decision is ``wf-maintain``'s (4).
"""

from __future__ import annotations

import sys

__all__: list[str] = []

from . import Frame  # noqa: E402


def _report_only_state(ctx, *, supply: bool = True) -> tuple[bool, str, str]:
    """``(report_only, reason, lines)`` in one read. Asked with
    ``--report-only``; a cycle of another kind than ``maintenance`` open;
    or ``[commands]`` of the configuration the run reads holding no
    ``test`` or no ``test_report`` — the lines to add to factory.toml
    riding in the route row's own words, from the one home
    :func:`state.route.missing_commands_line` keeps (ORCH-305). The
    configuration the run reads is the member's view when the run's site
    names a member, and the root's otherwise — as
    :func:`state.surveys.row_maintain.frame_row` reads it (hub-state 3.6;
    fix-upkeep-riders-C1-5). At a member whose ``[[repo]]`` entry carries
    its own ``commands``, the reason and the lines name that entry: its
    commands table replaces ``[commands]`` whole in the member's view, so
    the keys are owed there and not in the root's table (round 2 of
    fix-upkeep-riders-C1-5). The
    project's root rides with the call, without the route's plan-row
    bound: a maintain run that is not report-only takes its own lock, and
    its settle step applies the approved toolchain file (ORCH-357). An
    explicit ``--report-only`` and the open cycle of another kind keep
    their own reasons. A configuration that does not load is no reason
    here: the loader's ``ConfigError`` (a file it cannot read or TOML that
    does not parse) and a non-UTF-8 file answer ``(False, "", "")`` — the
    run is not report-only, and the fault surfaces where the run reads the
    configuration. ``supply`` rides to
    :func:`state.route.missing_commands_line`: the begin and
    ``survey_request`` read with the pending plan's supply, while
    ``frame_config`` reads without it (fix-route-toolchain-C2-2) — the
    pending plan stands for the person only until this run's settle step
    has run, so a refused application answers report-only at answer time,
    with the lines beside the settle step's note."""
    if bool(getattr(ctx.args, "report_only", False)):
        return True, "the run was asked with --report-only", ""
    from .steps import open_cycles

    if any(record.get("kind", "") != "maintenance"
           for record in open_cycles(ctx.root)):
        return True, "a cycle of another kind than maintenance is open", ""
    from ...config import ConfigError, load
    from ..route import missing_commands_line

    site = getattr(ctx, "site", None)
    name = getattr(site, "name", "") if site is not None else ""
    # The configuration the run reads: the member's view when the run's
    # site names a member — ``ctx.site`` is then the member's ``Site``,
    # read as ``row_maintain.frame_row`` reads it (hub-state 3.6) — and
    # the root's otherwise (fix-upkeep-riders-C1-5).
    member_config = getattr(site, "config", None) if name else None
    try:
        config = load(ctx.root / ".factory" / "factory.toml")
    except (ConfigError, UnicodeDecodeError):
        return False, "", ""
    root_config = config
    if member_config is not None:
        config = member_config
    lines = missing_commands_line(config, ctx.root, supply=supply)
    if lines:
        reason = "[commands] holds no test or no test_report command"
        if member_config is not None:
            from ...hub import member_entry

            entry = member_entry(root_config, name)
            if entry is not None and "commands" in entry:
                clause = (f" (in the [[repo]] entry {name}: its commands"
                          f" table replaces [commands] for this member)")
                reason += clause
                lines += clause
        return True, reason, lines
    return False, "", ""


def report_only(ctx) -> bool:
    """Asked with ``--report-only``, implied while a cycle of another kind
    than ``maintenance`` is open, or true while ``[commands]`` of the
    configuration the run reads — the member's view at a member run, the
    root's otherwise (fix-upkeep-riders-C1-5) — holds no ``test`` or no
    ``test_report`` (ORCH-305). The reason is :func:`_report_only_state`'s."""
    asked, _reason, _lines = _report_only_state(ctx)
    return asked


def survey_request(ctx) -> None:
    """The cycle: an open ``maintenance`` cycle, else the standing cycle."""
    from ..cycles import STANDING, cycles_open
    from . import pick_cycle

    ctx.texts["report_only"] = "yes" if report_only(ctx) else ""
    ctx.cycle = pick_cycle(ctx.root, ctx.args)
    for record in cycles_open(ctx.root):
        if record.get("kind", "") == "maintenance":
            ctx.cycle = str(record.get("id", ""))
            return
    ctx.cycle = STANDING


def frame_config(ctx) -> dict:
    """The frame the script reads: ``report_only`` and — beside it
    (ORCH-305) — the reason the run is report-only, and, when
    ``[commands]`` holds no ``test`` or no ``test_report``, the lines to
    add to factory.toml in the route row's words. The answer-time read
    asks without the supply (fix-route-toolchain-C2-2): a pending plan
    stands for the person only until this run's settle step has run, so a
    refused application is report-only here."""
    report, reason, lines = _report_only_state(ctx, supply=False)
    return {
        "report_only": report,
        "report_only_reason": reason,
        "report_only_lines": lines,
    }


def _begin(ctx) -> None:
    """Report-only takes no lock and opens the session's run without one
    (WR-survey-build-13: the checkpoint writes the report, so a run exists
    for the step records to name); otherwise the built-in ``begin`` stands
    (3.1: the lock is the frame's, unless report-only)."""
    from . import steps as builtin

    if not report_only(ctx):
        builtin.survey_begin(ctx)
        return
    from ..runs import run_open
    from .steps import resumable

    session = (ctx.marker or {}).get("session_id", "")
    run = resumable(ctx, session)
    if run is None:
        run = run_open(
            ctx.root,
            workflow=ctx.frame.workflow,
            cycle=ctx.cycle,
            session=session,
            subject=ctx.subject,
            request="",
        )
    ctx.run_id = run.get("id", "")


def units(ctx) -> list:
    """3.3's units: the cycle's open story units (WR-survey-build-13). At a
    hub with ``--repo`` the run's member's stories only (hub-state 3.6).
    Each story handed is admitted into the run it hands with — the wave
    survey's own admission call, the closure's ``admitted_by`` kept
    (P3OPS-07, P3REQ-07: the child's gates and ``story deliver`` read the
    story in the run it is given); never under report-only, where the run
    takes no lock and hands no child. Admitting again changes nothing, so
    a survey of the same run admits nothing twice."""
    from ..story_unit import build
    from .units import cycle_units

    repo = str(getattr(getattr(ctx, "site", None), "name", "") or "")
    stories = _admit_into_run(ctx, cycle_units(ctx.root, ctx.cycle, "maintain",
                                               "", repo=repo))
    return [build(ctx.root, ctx.cycle, story, note_unrecorded="" if ctx.texts.get("report_only") else ctx.run_id)
            for story in stories]


def _admit_into_run(ctx, stories: list) -> list:
    """The units' admission into the run the survey opened (P3OPS-07,
    P3REQ-07), before the unit is built: the same :func:`state.admission.
    admit` the wave survey's admission makes, with the closure's own
    ``admitted_by`` kept, so the story stands in the new run's stories.
    Not under report-only — that run takes no lock and admits nothing
    (ORCH-1392): beside the begin's stored text, which a pending plan's
    supply may have cleared, the guard asks the answer-time read
    :func:`_report_only_state` makes for the frame, without the supply, and
    admits nothing where the run's own answer says report-only. A story the
    admission refuses is named in the notes and handed to no run; the rest
    keep the cycle-units order."""
    if (not stories or ctx.texts.get("report_only")
            or _report_only_state(ctx, supply=False)[0]):
        return list(stories)
    from ..admission import AdmissionError, admit
    from ..cycles import closure_read
    from ..store import StoreError as _StoreError
    from ..worktrees import WorktreeError as _WorktreeError

    handed: list = []
    for story in stories:
        closure = closure_read(ctx.root, ctx.cycle, "story", story) or {}
        by = str(closure.get("admitted_by", "") or "plan")
        try:
            admit(ctx.root, cycle=ctx.cycle, story=story, run=ctx.run_id,
                  admitted_by=by)
        except (AdmissionError, _WorktreeError, _StoreError) as exc:
            ctx.errors.append(f"story {story} could not be admitted: {exc}")
            continue
        handed.append(story)
    return handed


def _sweep_records(ctx) -> list:
    """The run's done records valid as sweep-data — against
    ``sweep-data.schema.json`` with the shipped registry (WR-survey-build-13:
    the three required keys of the schema, not a wider key list), in stored
    order."""
    from ...schema import load_registry, validate
    from ..steps import steps_list
    from ..store import SCHEMA_DIR, schema_of

    registry = load_registry(SCHEMA_DIR)
    found = []
    for record in steps_list(ctx.root, ctx.run_id):
        if record.get("status", "") != "done":
            continue
        data = record.get("data")
        if not isinstance(data, dict):
            continue
        if validate(data, schema_of("sweep-data"), registry):
            continue  # a record of another shape is no sweep record
        found.append(record)
    return found


def close_rule(ctx) -> bool:
    """Done records valid as sweep-data, or ``GS.sweep_data`` non-empty
    (RS P9 c); every sweep record counts (WR-survey-build-13), and the
    gate's absence is no fault — the records stand alone until
    ``gate-sweep`` lands. A hold keeps the close standing (P15): an open
    merge decision of the cycle that names no story among them
    (``merge.maintain``, ORCH-43)."""
    from . import held
    from .steps import hold_story_less_merges

    hold_story_less_merges(ctx)
    if held(ctx):
        return False
    records = _sweep_records(ctx)
    if records:
        ctx.measured["sweep"] = _merged(records)
        return True
    try:
        from ...gates import gate_sweep as GS
    except ImportError:
        return False
    data = GS.sweep_data(ctx.root, ctx.run_id)
    if data:
        # Every check's record, as the step records' are: one check's
        # findings alone left a critical finding of any other check
        # unreported and undecided (widen-survey-build-r3-C1-3).
        ctx.measured["sweep"] = _merged_data(
            [one if isinstance(one, dict) else {} for one in data])
        return True
    return False


def _merged(records: list) -> dict:
    """All sweep records as one: the findings and fixable keys of each,
    each finding carrying its record's sweep name, and the newest record's
    ``sweep`` as the name."""
    return _merged_data([record.get("data") or {} for record in records])


def _merged_data(datas: list) -> dict:
    """Every sweep-data record as one, whatever carried it — a step
    record's ``data`` or one of ``gate_sweep.sweep_data``'s answers: the
    findings and fixable keys of each, each finding carrying its record's
    sweep name, the newest record's ``sweep`` as the name, and ``measured``
    the sweep name of every check that measured — the clean ones included
    (widen-survey-build-r4-C1-3: the audit line reads the measured checks,
    not the findings)."""
    findings: list = []
    fixable: list = []
    measured: list = []
    name = ""
    for data in datas:
        data = data or {}
        if str(data.get("sweep", "")) and data.get("sweep") not in measured:
            measured.append(str(data.get("sweep", "")))
        name = str(data.get("sweep", "")) or name
        for finding in data.get("findings") or []:
            one = dict(finding) if isinstance(finding, dict) else finding
            if isinstance(one, dict) and one.get("sweep", "") == "":
                one["sweep"] = str(data.get("sweep", ""))
            if one not in findings:
                findings.append(one)
        for key in data.get("fixable") or []:
            if key not in fixable:
                fixable.append(key)
    return {"sweep": name, "findings": findings, "fixable": fixable,
            "measured": measured}


def _closure_step(ctx) -> None:
    """The close only when the close rule closed (WR-survey-build-13: a
    hold closes nothing, and the closed closure carries ``state`` and
    ``closed`` as every frame's does). It writes (1) the closure's
    ``report``; (2) ``finding.maintain`` for a critical finding whose key
    no ``fixable`` list holds; (3) the sweep data of the run drops
    (RS P9 c). Named apart from the machine's hook ``checkpoint_closure``,
    which would run the step a second time (WR-survey-build-27)."""
    if not getattr(ctx, "closed", False):
        return
    from ..cycles import closure_update
    from ..store import StoreCorrupt, now as now_stamp
    from .packet import open_unit_decision

    sweep = ctx.measured.get("sweep") or {}
    entries = list(sweep.get("findings") or [])
    fixable: list = []
    for item in sweep.get("fixable") or []:
        if item not in fixable:
            fixable.append(item)
    report = [_finding_line(entry) for entry in entries]
    if not report:
        report = ["- no sweep finding"]
    measured = list(sweep.get("measured") or [])
    if not any(_is_audit_check(name) for name in measured):
        # decisions-later-2.md row 7: the audit was not measured — the line
        # is the audit check's absence, not an empty finding list
        # (widen-survey-build-r4-C1-3). A clean audit's check measured, so
        # its clean result keeps the line out.
        report.append("- the dependency audit was not measured")

    stamp = now_stamp()

    def mutate(record: dict) -> None:
        record["report"] = report
        record["state"] = "closed"
        record["closed"] = stamp

    closure_update(ctx.root, ctx.cycle, "maintain", ctx.subject, mutate)

    critical = _critical_unfixed(entries, fixable)
    if critical:
        ctx.opened.append(open_unit_decision(
            ctx.root, cycle=ctx.cycle, kind="finding", unit="maintain",
            detail={
                "summary": "the maintenance sweep left a critical finding",
                "review": [_finding_line(one) for one in critical],
            },
            run=ctx.run_id,
        ))
    try:
        from ...gates import gate_sweep as GS

        GS.drop_run(ctx.root, ctx.run_id)
    except StoreCorrupt as exc:
        ctx.errors.append(f"the sweep data could not be dropped: {exc}")
    except ImportError:
        pass


def _finding_line(finding) -> str:
    """One report line of a finding: the key, the severity, the title when
    the finding carries one — never a dictionary's repr
    (WR-survey-build-13)."""
    if not isinstance(finding, dict):
        return f"- {finding}"
    bits = [str(finding.get("key", "") or finding.get("id", "")),
            str(finding.get("severity", ""))]
    title = str(finding.get("title", "") or finding.get("summary", "") or "")
    if title:
        bits.append(title)
    return "- " + ": ".join(bit for bit in bits if bit)


def _is_audit_check(name: str) -> bool:
    """Whether a measured check's sweep name is the dependency audit's."""
    return str(name).endswith("audit")


def _critical_unfixed(entries, fixable) -> list:
    """The critical findings of the sweep whose key no ``fixable`` list
    holds; each entry of the sweep's ``findings`` is one finding."""
    fixable_keys: set = set()
    for item in fixable:
        fixable_keys.add(str(item.get("key", "")) if isinstance(item, dict)
                         else str(item))
    out = []
    for finding in entries:
        if not isinstance(finding, dict):
            continue
        if (str(finding.get("severity", "")) == "critical"
                and str(finding.get("key", "")) not in fixable_keys):
            out.append(finding)
    return out


def _done(ctx) -> None:
    """A report-only survey measures no stages: there is no run to read."""
    if not ctx.run_id:
        return
    from . import steps as builtin

    builtin.survey_done(ctx)


def _preconditions(ctx) -> None:
    from . import preconditions_step

    preconditions_step(ctx, pick=False)


ROWS = ()

FRAME = Frame(
    workflow="maintain",
    lock=True,
    options=(),
    preconditions=(),
    gates=(),
    decision="",
    module=sys.modules[__name__],
    steps={
        ("survey", "begin"): _begin,
        ("survey", "preconditions"): _preconditions,
        ("survey", "done"): _done,
        ("checkpoint", "closure"): _closure_step,
    },
)
