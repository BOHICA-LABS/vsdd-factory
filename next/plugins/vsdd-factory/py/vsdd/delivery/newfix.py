"""The fix stories of one run (plan widen/wave-3/delivery-governed.md 3.5,
D8 to D10; spec commands/story-new-fix.md).

``vsdd story new-fix`` writes fix stories in ``E-0`` from blocking findings
and admits each with its worktree, through the wave gate's own
:func:`vsdd.gates.fixstories.fix_units`. One finding, one story (D9): the
groups handed on carry one finding each, so a story records what it answers
only in ``source`` and is found again after a restart. The mode is the run's
workflow (D8); ``--round`` names the origin and selects nothing.

The kind follows the finding's owner through the ``[[story-kind]]`` rows,
read, never retyped (Q10); an owner who builds no story kind is not served,
and the finding stays blocking. A finding whose key cannot be carried on a
fix story's ``source`` line is answered by ``fix_units``' refusal line, never
rewritten (C2-1, C1-1).
"""

from __future__ import annotations

from pathlib import Path

__all__ = ["new_fix", "kind_of"]


#: Severity order of D9: order severity, then key.
_SEVERITY_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def _point(name: str) -> None:
    """The kill-point marker of 5.2: the tests replace this no-op to raise
    at each write of ``--maintain``."""
    return None


def new_fix(root, *, run_id: str, wave: str = "", verify: bool = False,
            maintain: bool = False, round_number: int = 0) -> dict:
    """The whole command but its argument checking: the findings of the run,
    one fix story each, admitted. Answers the survey object the relay reads
    (``ok``, ``error``, ``run_id``, ``workflow``, ``subject``, ``cycle``,
    ``project_dir``, ``plugin_root``, ``units``). Only a usage defect raises
    :class:`~vsdd.cli.dispatch.Refuse`, from the command's own parsing."""
    from ..cli.dispatch import empty_of
    from ..state import runs
    from ..state.store import StoreCorrupt, StoreRefused, root_of

    root = Path(root_of(root))
    result = {**empty_of("survey"), "project_dir": str(root), "plugin_root": _plugin_root()}
    try:
        record = runs.run_require(root, run_id)
    except StoreRefused as exc:
        return _failed(result, f"run {run_id!r}: {exc.code}")

    workflow = str(record.get("workflow", ""))
    subject = str(record.get("subject", ""))
    result["run_id"] = run_id
    result["workflow"] = workflow
    result["subject"] = subject

    mode, refusal = _mode(record, wave=wave, verify=verify, maintain=maintain)
    if refusal:
        return _failed(result, refusal)
    if workflow == "multi":
        return _failed(result, f"run {run_id!r} is a multi run: no fix stories are served")
    if workflow != mode:
        return _failed(result, f"run {run_id!r} is a {workflow} run: {mode} serves it not")
    if mode == "wave" and subject != wave:
        return _failed(result, f"run {run_id!r} is of subject {subject!r}, not {wave!r}")

    origin = _origin(mode, wave, round_number)
    try:
        findings, advisory, lines = _sourced(root, record, mode)
    except (StoreRefused, StoreCorrupt) as exc:
        return _failed(result, str(exc))
    # A source that cannot be read refuses the whole command, also when the
    # run's own step records would serve (5.1, WR-delivery-governed-6): the
    # stories wait for the whole answer.
    if lines:
        return _failed(result, "; ".join(lines))

    cycle = str(record.get("cycle", ""))
    if mode == "maintain":
        if not findings:
            result["ok"] = True
            return result
        joined, join_error = _maintain_cycle(root, run_id)
        if join_error:
            return _failed(result, join_error)
        cycle = joined
        try:
            runs.run_set(root, run_id, cycle=cycle)
        except StoreRefused as exc:
            return _failed(result, f"the run cannot join {cycle!r}: {exc.code}")
        _point("run_cycle")
        result["cycle"] = cycle
    else:
        if not cycle or not _cycle_open(root, cycle):
            return _failed(result, f"run {run_id!r} holds no open cycle")
        result["cycle"] = cycle

    try:
        units, served_lines, at_limit = _serve(root, cycle, run_id, origin, findings,
                                               advisory, maintain=maintain)
    except (StoreRefused, StoreCorrupt) as exc:
        return _failed(result, str(exc))
    lines.extend(served_lines)
    result["units"] = units
    result["error"] = "; ".join(line for line in lines if line)
    if not units and findings and lines and not at_limit:
        return _failed(result, result["error"])
    result["ok"] = True
    return result


def _cycle_open(root, cycle: str) -> bool:
    from ..state import cycles

    return any(one.get("id") == cycle for one in cycles.cycles_open(root))


def _failed(result: dict, error: str) -> dict:
    result["ok"] = False
    result["error"] = error
    return result


def _mode(record: dict, *, wave: str, verify: bool, maintain: bool) -> tuple[str, str]:
    """The mode the arguments name and the run's workflow agrees with (D8)."""
    chosen = [name for name, wanted in (
        ("wave", bool(wave)), ("verify", verify), ("maintain", maintain)) if wanted]
    if len(chosen) != 1:
        return "", "one of --wave <id>, --verify or --maintain is needed"
    return chosen[0], ""


def _origin(mode: str, wave: str, round_number: int) -> str:
    """D8: the origin the fix stories' titles and bodies name."""
    if mode == "wave":
        return f"wave:{wave}:r{round_number}"
    if mode == "verify":
        return f"verify:r{round_number}"
    return "maintain"


def _sources(root, record: dict, mode: str) -> tuple[list, list]:
    """The blocking findings of the run and the lines of its unreadable
    sources (D9), the base's pair and the base's arity: a caller that reads
    two values is answered as on the base. The advisory list reaches
    :func:`new_fix` beside them, by :func:`_sourced`, the pass's own
    function; a walled finding of it reduced by :func:`_hand_over`."""
    findings, advisory, lines = _sourced(root, record, mode)
    return findings, lines


def _sourced(root, record: dict, mode: str) -> tuple[list, list, list]:
    """The findings of the run (D9): for ``wave`` and ``verify``, the
    blocking and the advisory findings of the unit's rebuilt verdict, its
    ``problems`` making the sources unreadable; for ``maintain``, the
    ``fixable`` findings of the run's last done step records with valid
    sweep-data, then of the measured sweeps, and no advisory list. The
    advisory list is the hand-over the story's body carries (ORCH-2356),
    a walled finding of it reduced by :func:`_hand_over`. Answers
    ``(findings, advisory, lines)``; a line names a source that cannot
    be read."""
    from ..state import verdicts

    lines: list[str] = []
    if mode in ("wave", "verify"):
        rebuilt = verdicts.rebuilt(root, str(record.get("subject", "")), workflow=mode)
        if rebuilt.get("problems"):
            lines.extend(f"the verdict cannot be read: {one}" for one in rebuilt["problems"])
            return [], [], lines
        advisory = _hand_over(list(rebuilt["verdict"].get("advisory") or ()),
                              set(rebuilt.get("walled") or ()))
        return list(rebuilt["verdict"].get("blocking") or ()), advisory, lines
    findings = _step_findings(root, str(record.get("id", "")))
    measured, lines = _measured(root, str(record.get("id", "")))
    keys = {str(one.get("key", "")) for one in findings}
    findings.extend(one for one in measured if str(one.get("key", "")) not in keys)
    return findings, [], lines


def _hand_over(advisory: list, walled: set) -> list:
    """The advisory findings as a story's body may carry them (ORCH-2356): a
    walled one reduced to its walled key and severity, the finding's nothing
    of its own riding beside them -- the one reduction
    :func:`verdicts.public_verdict` makes, named by no second reader here
    (tests/unit/test_co_final_product_465_round.py::
    test_the_walled_advisory_prints_its_walled_key)."""
    from ..state import verdicts

    ride = []
    for one in advisory:
        if not isinstance(one, dict):
            continue
        if str(one.get("key", "")) in walled:
            ride.append({
                "key": verdicts.walled_key(str(one.get("key", ""))),
                "severity": str(one.get("severity", "") or ""),
                "walled": True,
            })
            continue
        ride.append(one)
    return ride


def _step_findings(root, run_id: str) -> list:
    """The fixable findings of the run's last ``done`` step record per step
    whose data is a valid ``sweep-data`` record (D9)."""
    from ..schema import is_valid, load_registry
    from ..state import steps
    from ..state.store import schema_of

    registry = load_registry(_schemas_dir())
    schema = schema_of("sweep-data")
    found: list = []
    last: dict = {}
    for record in steps.steps_list(root, run_id):
        if record.get("status") != "done":
            continue
        name = str((record.get("step") or {}).get("name", ""))
        last[name] = record
    for record in last.values():
        data = record.get("data") or {}
        if not is_valid(data, schema, registry):
            continue
        fixable = {str(one) for one in data.get("fixable") or ()}
        for finding in data.get("findings") or ():
            if str(finding.get("key", "")) in fixable:
                found.append(finding)
    return found


def _measured(root, run_id: str) -> tuple[list, list]:
    """The measured sweeps of the run (N9, Q6): ``gate_sweep.sweep_data``'s
    entries, each ``fixable`` finding of. Without the sweep source, or when
    it refuses the run id, ``--maintain`` refuses."""
    from ..state.store import StoreRefused

    try:
        entries = _sweep_data()(root, run_id)
    except ImportError:
        return [], ["the measured sweeps cannot be read"]
    except StoreRefused as exc:
        return [], [f"the measured sweeps cannot be read: {exc.code}"]
    findings: list = []
    for entry in entries or ():
        fixable = {str(one) for one in entry.get("fixable") or ()}
        findings.extend(
            one for one in entry.get("findings") or () if str(one.get("key", "")) in fixable
        )
    return findings, []


def _sweep_data():
    """The one sweep source (N9), imported where it is called: absent, the
    measured sweeps cannot be read."""
    from ..gates import gate_sweep

    return gate_sweep.sweep_data


def _serve(root, cycle: str, run_id: str, origin: str, findings: list,
           advisory: list = (), *, maintain: bool = False) -> tuple:
    """One story a finding (D9): the kinds in the ``[[story-kind]]`` row
    order, each kind's findings ordered severity, then key, each handed to
    ``fix_units`` alone, its severity the story's criticality. A finding
    whose owner builds no kind is a line (Q10); a finding whose key cannot
    be carried is answered by ``fix_units``' own refusal line. ``maintain``
    counts only the stories it writes newly against
    ``maintain.fixes_per_run`` less the ones this run admitted (D9,
    WR-delivery-governed-7): a story found again is served always, so the
    relay never loses the admitted stories. ``advisory`` rides beside every
    story served here (ORCH-2356): the round's advisory findings, ordered
    severity, then key, as the blocking ones are, for the story's body to
    list under a heading of its own -- :func:`fixstories.fix_units` reads
    the judged cycle's earlier stories and lists a finding no story lists
    yet. The default keeps the base's arity and the base's answer: called
    with the base's five positional arguments and no ``advisory``, no
    advisory finding rides, and :func:`fixstories.fix_units` is called as
    the base calls it, with no ``advisory`` keyword. No advisory finding is
    served a story of its own."""
    from ..gates import fixstories
    from ..state.cycles import closures_list
    from ..state.store import StoreRefused

    units: list = []
    lines: list = []
    ordered = sorted(
        findings,
        key=lambda one: (_SEVERITY_RANK.get(str(one.get("severity", "")), 4),
                         str(one.get("key", ""))),
    )
    ride = sorted(
        advisory,
        key=lambda one: (_SEVERITY_RANK.get(str(one.get("severity", "")), 4),
                         str(one.get("key", ""))),
    )
    cap = _budget(root) if maintain else None
    served_keys = _admitted_sources(root, cycle, run_id) if maintain else set()

    def admitted() -> int:
        return sum(1 for closure in closures_list(root, cycle)
                   if closure.get("admitted_by") == run_id)

    at_limit = False
    run_record = _run_record(root, run_id)
    for row in _kind_rows():
        kind = str(row.get("id", ""))
        group = [one for one in ordered if kind_of(one) == kind]
        for finding in group:
            key = str(finding.get("key", ""))
            if not key:
                continue
            if cap is not None and key not in served_keys and admitted() >= cap:
                at_limit = True
                lines.append(f"finding {key}: the fix stories of the run "
                             "are at maintain.fixes_per_run")
                continue
            member = _repo_of(root, run_record, finding)
            if member is None:  # M11: the finding stays blocking
                lines.append(f"finding {key}: names no member repository: "
                             "a person decides")
                continue
            other = _other_writer(root, cycle, run_id, finding, repo=member)  # H3 (D7)
            if other is not None:
                served_keys.add(key)
                units.extend(other[0])
                lines.extend(other[1])
                continue
            try:
                served, served_lines = fixstories.fix_units(
                    root, cycle=cycle, run=run_id, origin=origin,
                    groups={key: [finding]},
                    criticality=str(finding.get("severity", "")), kind=kind,
                    repo=member, **({"advisory": tuple(ride)} if ride else {}),
                )
            except StoreRefused as exc:
                lines.append(str(exc))
                continue
            served_keys.add(key)
            units.extend(served)
            lines.extend(served_lines)
    for finding in ordered:
        owner = str(finding.get("owner", ""))
        if kind_of(finding) is None and owner:
            from . import checks

            lines.append(checks.unowned_finding_line(str(finding.get("key", "")), owner))
    return units, lines, at_limit


def _budget(root) -> int:
    """``maintain.fixes_per_run``; the configured cap, its default ten."""
    from ..config import load

    try:
        return int(load(Path(root) / ".factory" / "factory.toml").get("maintain",
                                                                      "fixes_per_run"))
    except (AttributeError, KeyError, TypeError, ValueError):
        return 10


def _other_writer(root, cycle: str, run_id: str, finding: dict, repo: str = ""):
    """The other writer of a finding's story (H3, D7): a ``remove-due``
    finding whose path is a flag record's is served by the lifecycle's
    cleanup, the story written, checked and admitted there; any other
    finding is ``None`` and the base's writer takes it."""
    from ..flags import lifecycle

    return lifecycle.cleanup(root, cycle=cycle, run=run_id, finding=finding,
                             repo=repo)


def _run_record(root, run_id: str) -> dict:
    """The run record, ``{}`` when the store refuses it: the member reader
    of :func:`_repo_of` never raises for it."""
    from ..state.runs import run_require
    from ..state.store import StoreRefused

    try:
        return run_require(root, run_id) or {}
    except StoreRefused:
        return {}


def _repo_of(root, record: dict, finding: dict) -> str | None:
    """The member a fix story is served for (3.1): ``""`` in a single
    project; the run's ``repository``; in a hub-level run the member the
    first segment of the finding's ``location.path`` names — a
    ``remove-due`` finding whose path is a flag record's takes it from the
    record (WR-hub-deliver-5). ``None``: not
    served (M11) — the finding stays blocking, the line naming it. A member
    that is named but not cloned is a ``HubError`` the writer's catcher
    answers with its text (``fixstories._one``, ``LC.cleanup``)."""
    from ..hub import is_hub, member_entry
    from ..config import load
    from ..state.store import root_of

    record = record or {}
    # a configuration fault is no answer of its own here: it raises, and
    # the run's fault line names it (WR-hub-deliver-17: no broad except)
    config = load(Path(root_of(root)) / ".factory" / "factory.toml")
    if not is_hub(config):
        return ""
    named = str(record.get("repository", "") or "")
    if named:
        return named
    path = str((finding.get("location") or {}).get("path", "") or "")
    first = path.split("/", 1)[0] if path else ""
    if first and member_entry(config, first) is not None:
        return first
    if str(finding.get("spec_ref", "")).startswith("remove-due") and path:
        # the path is the flag record's at the hub root: the member the
        # record names, through its own repo or its enabling story —
        # ``LC._finding_of_member``'s read (WR-hub-deliver-5)
        from ..flags import story_checks as SCK
        from ..flags import tree_checks as TC
        from ..hub import names as hub_names
        from ..state.artifacts import key_of_stem
        from ..state.store import StoreCorrupt

        key = key_of_stem(Path(path).stem)
        if key is not None:
            try:
                flag_record = SCK.records(root_of(root)).get(key)
            except (StoreCorrupt, OSError, ValueError):
                flag_record = None
            if flag_record:
                for name in hub_names(config):
                    if TC._member_record(root_of(root), dict(flag_record), name):
                        return name
    return None


def _admitted_sources(root, cycle: str, run_id: str) -> set:
    """The source keys of the fix stories this run admitted (D9): a finding
    whose key is among them is found again by ``fix_units``, never written
    twice."""
    from ..state.artifacts import ArtifactError, load_artifact
    from ..state.cycles import closures_list

    keys: set = set()
    for closure in closures_list(root, cycle):
        if closure.get("admitted_by") != run_id:
            continue
        try:
            meta = load_artifact(root, str(closure.get("subject", ""))).frontmatter
            keys.add(str(meta.get("source", "")))
        except ArtifactError:
            continue
    return keys


def kind_of(finding: dict) -> str | None:
    """The story kind of one finding (Q10): ``fix`` for a finding of
    category ``holdout`` and for an owner the ``fix`` row names; else the one
    ``[[story-kind]]`` row whose ``implement_agent`` is the owner; else
    ``None`` — the finding is not served."""
    if str(finding.get("category", "")) == "holdout":
        return "fix"
    owner = str(finding.get("owner", ""))
    if not owner:
        return None
    rows = _kind_rows()
    named = [row for row in rows if row.get("id") == "fix"]
    if named and owner in (named[0].get("tests_agent", ""), named[0].get("implement_agent", "")):
        return "fix"
    answerable = [row for row in rows if row.get("implement_agent") == owner]
    if len(answerable) == 1:
        return str(answerable[0].get("id", ""))
    return None


_KIND_ROWS: list = []


def _kind_rows() -> list:
    """The ``[[story-kind]]`` rows of the shipped policy table, in table
    order — read, never retyped (Q10)."""
    from ..policy import load

    if not _KIND_ROWS:
        _KIND_ROWS.extend(load("artifacts").get("story-kind") or ())
    return _KIND_ROWS


def _maintain_cycle(root, run_id: str) -> tuple[str, str]:
    """D10, with the kill points of 5.2: an open maintenance cycle is joined;
    another open cycle refuses; none, with a finding to serve, opens its
    request, cycle and the run's cycle. Answers ``(cycle id, "")`` or
    ``("", the error line)``."""
    from ..state import cycles, requests
    from . import checks

    open_ones = cycles.cycles_open(root)
    maintenance = [one for one in open_ones if one.get("kind") == "maintenance"]
    others = [one for one in open_ones if one.get("kind") != "maintenance"]
    if others:
        return "", checks.maintain_report_only_line(str(others[0].get("id", "")))
    if maintenance:
        joined = str(maintenance[0].get("id", ""))
        _point("cycle")
        _point("run_cycle")
        return joined, ""
    from ..gates.baseline import BaselineError
    from ..state.surveys.feature import baseline_of
    from ..state.store import StoreError
    from ..state.preconditions import baseline_line

    # the baseline is read once, before anything is looked for or written,
    # so a record that cannot serve refuses with the brief opener's line
    # and leaves no request and no cycle behind (fix-feature-baseline-C2-1).
    # Beside a record that fails its schema, one the store cannot read
    # answers the same typed line, never the exit-2 internal error
    # (ORCH-934): the store's own error class, as the brief opener reads.
    try:
        baseline = baseline_of(root)
    except (BaselineError, StoreError) as exc:
        return "", baseline_line(root, exc)
    title = f"Maintenance fixes of run {run_id}"
    for request in requests.requests_list(root):
        if str(request.get("title", "")) == title:
            # a kill after the request: it is found again by its title
            record = cycles.cycle_open(root, kind="maintenance", title=title,
                                       request=str(request.get("id", "")),
                                       baseline=baseline)
            _point("cycle")
            return str(record.get("id", "")), ""
    try:
        request = requests.request_new(root, title=title, body=(
            f"Maintenance fixes of run {run_id}: the findings the measured "
            "sweeps and the last triage left fixable."))
    except requests.StoreRefused as exc:
        # A team clone's mint that cannot run refuses the maintenance
        # request the way the store's other refusals surface here: an error
        # line, never a traceback out of the command (WR-team-mint-5).
        return "", str(exc)
    _point("request")
    record = cycles.cycle_open(root, kind="maintenance", title=title,
                               request=str(request.get("id", "")),
                               baseline=baseline)
    _point("cycle")
    return str(record.get("id", "")), ""


def _plugin_root() -> str:
    return str(Path(__file__).resolve().parents[3])


def _schemas_dir():
    return Path(_plugin_schemas())


def _plugin_schemas() -> Path:
    return Path(__file__).resolve().parents[3] / "schemas"
