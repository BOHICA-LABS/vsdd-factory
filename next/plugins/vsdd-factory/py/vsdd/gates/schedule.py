"""``plan schedule``'s work (commands/plan-schedule.md): the wave layering
(D11), the scenario assignment (D13), the estimate (D5), the baseline check,
and the two names ``gate wave`` consumes (P4).

The heavy half runs as the job's work (:func:`work`): it layers the plan
first and measures the plan gate over that layout in the worker — the waves
the job is about to store, judged even when nothing is stored yet
(fix-gate-plan-C2-2) —, stores those waves once the plan's digest still
equals the job's (5.2, T25), and records the baseline suite measured at the
integration head. :func:`layer` and :func:`estimate` are pure.
"""

from __future__ import annotations

from pathlib import Path

from . import planlib as PL

_GATE = "plan"
_COMMAND = "plan schedule"

_MAX_WAVES = 99

_STAGE_CHORES = ("repo-setup", "toolchain")


# --------------------------------------------------------------------------
# The layering (D11) — pure


def layer(rows, *, fixed, done, limit) -> dict[str, list[str]]:
    """Layer the stories by dependency, priority and the stories-per-wave
    limit (D11). ``rows`` maps the story id to ``{priority, depends_on,
    kind, method, done, placed}``; ``fixed`` maps wave ids to the stories
    already placed there (a wave with a closure record, and a story's place
    in ``moved``); ``done`` is the ids whose delivery meets a dependency —
    a story done in an earlier cycle, or admitted elsewhere (D11 puts it in
    no wave) yet delivered; ``limit`` the stories-per-wave limit. Pure:
    nothing is read, nothing is written. The new waves follow the highest
    fixed number; first each unplaced ``repo-setup`` chore alone, then each
    ``toolchain`` chore alone, by id; then a wave takes the stories whose
    dependencies are done or placed earlier, by priority then id, up to
    ``limit``. Raises ``ValueError`` naming the stories it could not place —
    never a silent drop (a ring is P-GRAPH's; anything else unplaced is a
    finding)."""
    waves: dict[str, list[str]] = {}
    placed: set[str] = set(done if isinstance(done, (set, frozenset)) else set(done))
    number = _highest_number(fixed)
    for wave, ids in sorted((fixed or {}).items()):
        waves[wave] = list(ids)
        placed |= {str(one) for one in ids}
    todo = {
        sid: row for sid, row in (rows or {}).items()
        if sid not in placed and not row.get("done")
    }
    for method in _STAGE_CHORES:
        for sid in sorted(_of_method(todo, method)):
            number = _bump(number)
            name = f"W-{number:02d}"
            waves[name] = [sid]
            placed.add(sid)
            del todo[sid]
    while todo:
        ready = [sid for sid, row in todo.items() if _dependencies_met(row, placed)]
        if not ready:
            raise ValueError(
                "the plan does not layer; no wave can take: "
                + ", ".join(sorted(todo))
            )
        ready.sort(key=lambda sid: (todo[sid].get("priority", (0, [sid])),
                                    PL.natural(sid)))
        take = ready[: max(limit, 1)]
        number = _bump(number)
        name = f"W-{number:02d}"
        waves[name] = list(take)  # already in priority-then-natural-id order
        placed |= set(take)
        for sid in take:
            del todo[sid]
    return waves


def done_ids(root, rows) -> set[str]:
    """The ids whose delivery meets a dependency (D11): every dependency
    named in ``rows`` — and every row itself — that ``decisions.story_done``
    holds for. One home; the layering and the wave count read it."""
    from ..state.decisions import story_done

    named: set[str] = set()
    for sid, row in (rows or {}).items():
        if row.get("done"):
            named.add(sid)
        named.update(str(one) for one in (row.get("depends_on") or []))
    return {sid for sid in named if story_done(root, sid)}


def _bump(number: int) -> int:
    if number + 1 > _MAX_WAVES:
        raise ValueError(f"the plan layers into more than {_MAX_WAVES} waves; split it")
    return number + 1


def _of_method(todo: dict, method: str) -> list[str]:
    return [sid for sid, row in sorted(todo.items(),
                                       key=lambda pair: PL.natural(pair[0]))
            if row.get("method") == method]


def _dependencies_met(row: dict, placed: set) -> bool:
    return all(dep in placed for dep in (row.get("depends_on") or []))


def _highest_number(fixed: dict) -> int:
    number = 0
    for wave in (fixed or {}):
        digits = "".join(ch for ch in str(wave) if ch.isdigit())
        if digits:
            number = max(number, int(digits))
    return number


def estimate(rows, waves, config) -> dict:
    """D5's estimate, on a layering already computed: ``{stories, waves,
    agents}``; a story counts 4, 1 for a tests stage, ``convergence.passes``
    for its passes, 1 if ``demo``; plus 3 a wave."""
    from ..config import ConfigError

    try:
        passes = int(config.get("convergence", "passes"))
    except (ConfigError, TypeError, ValueError):
        passes = PL.DEFAULT_CONVERGENCE_PASSES
    agents = 0
    for row in (rows or {}).values():
        weight = 4
        if row.get("tests_stage"):
            weight += 1
        weight += passes
        if row.get("demo"):
            weight += 1
        agents += weight
    return {"stories": len(rows or {}), "waves": len(waves or {}),
            "agents": agents + 3 * len(waves or {})}


# --------------------------------------------------------------------------
# What the cycle holds now


def layer_now(root, cycle: str) -> dict[str, list[str]]:
    """The layout the plan layers into now (D11): the fixed waves and the
    ``moved`` places of the stored schedule, everything else placed afresh.
    A dependency ``story_done`` holds — delivered in an earlier cycle, or
    admitted by another run — and meets the stories that name it
    (WR-gate-plan-4). Raises ``ValueError`` over the wave limit, and over
    the stories no wave can take."""
    from ..state.cycles import closure_read
    from ..state.decisions import story_done
    from ..state.store import root_of

    root = Path(root_of(root))
    closure = closure_read(root, cycle, "plan", "") or {}
    stored = closure.get("waves") or {}
    moved = closure.get("moved") or {}
    fixed: dict[str, list[str]] = {}
    for wave, ids in sorted(stored.items()):
        if _wave_fixed(root, cycle, str(wave)):
            fixed[str(wave)] = list(ids or [])
    for sid, wave in sorted(moved.items()):
        fixed.setdefault(str(wave), [])
        if sid not in fixed[str(wave)]:
            fixed[str(wave)].append(str(sid))
    rows = {}
    for story in PL.stories_of(root, cycle):
        admitted = PL.admitted_by(root, cycle, story["id"])
        if admitted and admitted != "plan":
            continue
        meta = story["meta"]
        rows[story["id"]] = {
            "priority": PL.priority(meta),
            "depends_on": PL.depend_ids(meta),
            "kind": str(meta.get("kind", "")),
            "method": PL.impl_method(meta),
            "done": story_done(root, story["id"]),
            "placed": story["id"] in moved,
        }
    from ..config import load

    config = load(root / ".factory" / "factory.toml")
    from ..config import ConfigError

    try:
        limit = int(config.get("limits", "stories_per_wave_run"))
    except (ConfigError, TypeError, ValueError):
        limit = PL.DEFAULT_STORIES_PER_WAVE
    return layer(rows, fixed=fixed, done=done_ids(root, rows), limit=limit)


def _wave_fixed(root, cycle: str, wave: str) -> bool:
    """Whether the wave's layer stands (the widening's hub-gates): at a hub
    a member's part of the wave holds a closure — ``SH.wave_parts``, so an
    in-progress wave is laid out afresh; in a single project the wave
    closure's own existence."""
    from ..config import load
    from ..hub import is_hub
    from ..state.cycles import closure_read
    from ..state.store import root_of

    root = root_of(root)
    if is_hub(load(root / ".factory" / "factory.toml")):
        from ..state import hub as SH

        return any(part is not None
                   for _name, part in SH.wave_parts(root, cycle, str(wave)))
    return closure_read(root, cycle, "wave", str(wave)) is not None


# ``admitted_by``, ``priority`` and ``depend_ids`` live in :mod:`planlib`
# (one home; WR-gate-plan-23) — the layering reads them from there.


# --------------------------------------------------------------------------
# The scenarios (D13)


def nothing_to_start(root) -> bool:
    """The ``nothing to start`` predicate (ORCH-427, way A for 1.0): the
    project's ``[commands] run`` is empty — a library, a product nothing
    starts — read through the loader; an unreadable configuration answers
    false, so that nothing is hidden by a fault. One home: the scenario
    reader, the assignment and the stored counts read it here, and the plan
    gate's P-DEMO and P-SCEN read the same predicate, never a second
    spelling."""
    from ..config import ConfigError, load
    from ..state.store import root_of

    try:
        config = load(Path(root_of(root)) / ".factory" / "factory.toml")
    except (ConfigError, OSError):
        return False
    return not str(config.command("run") or "")


def _scenarios(root) -> dict[str, set[str]]:
    """The ``active`` scenarios and the contracts each cites: the holdout
    files' own frontmatter, one home."""
    from ..policy import load as load_policy
    from ..globs import glob_regex
    from ..state.store import root_of

    root = Path(root_of(root))
    globs = [glob_regex(str(one))
             for one in (load_policy("classes").get("holdout", {}).get("globs", []) or [])]
    out: dict[str, set[str]] = {}
    if nothing_to_start(root):
        # the reason ``nothing to start`` (ORCH-427): a product with nothing
        # to start has no evaluated scenario — the assignment, the stored
        # counts and the wave gate's sample answer none
        return out
    base = root / ".factory"
    if not base.is_dir():
        return out
    for path in sorted((base / "holdout").rglob("*.md")) if (base / "holdout").is_dir() else []:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        meta = _frontmatter(text, path=path)
        if str(meta.get("status", "")) != "active":
            continue
        rel = path.relative_to(root).as_posix()
        if not any(g.fullmatch(rel) for g in globs):
            continue
        ident = str(meta.get("id", "") or path.stem)
        out[ident] = {str(one) for one in (meta.get("contracts") or ())}
    return out


def _frontmatter(text: str, *, path: Path | None = None) -> dict:
    """The scenario's frontmatter, by the artifacts library's own reader —
    the one frontmatter grammar (never a second one here)."""
    from ..frontmatter import FrontmatterError, split as split_frontmatter

    try:
        frontmatter, _body = split_frontmatter(text)
    except FrontmatterError as exc:
        # A scenario the tool cannot read is loud: it hides no coverage gap.
        raise PL.PlanRefused(
            "scenario_unreadable",
            f"the scenario {path or 'file'} does not parse: {exc}",
        ) from exc
    return frontmatter if isinstance(frontmatter, dict) else {}


def scenario_contracts_by_id(root) -> dict[str, set[str]]:
    """The active scenarios' cited contracts, for the P-SCEN reason rule. No
    handler here: a scenario that does not parse is the loud
    :class:`PL.PlanRefused` of ``_scenarios`` (5.1 — a measured input is
    never invented out of an error)."""
    return _scenarios(root)


def stories_by_wave(waves: dict, stories: list[dict]) -> dict[str, list[dict]]:
    by_id = {story["id"]: story for story in stories}
    out: dict[str, list[dict]] = {}
    for wave, ids in (waves or {}).items():
        out[str(wave)] = [by_id[sid] for sid in (ids or []) if sid in by_id]
    return out


def build_by_wave(waves: dict, stories: list[dict]) -> dict[str, set[str]]:
    """The contracts each wave has built once its stories are done: the first
    wave that carries a story citing a contract builds it (D13)."""
    out: dict[str, set[str]] = {}
    for wave, members in stories_by_wave(waves, stories).items():
        cited: set[str] = set()
        for story in members:
            cited |= {str(one) for one in (story["meta"].get("contracts") or ())}
        out[str(wave)] = cited
    return out


def scenario_assignment(root, waves: dict, stories: list[dict]) -> tuple[dict[str, list[str]], list[str]]:
    """D13: an ``active`` scenario belongs to the first wave by which every
    contract it cites is built; a scenario citing nothing belongs to the
    first wave. Returns ``{wave: [sorted scenario ids]}`` and the unassigned."""
    built_by_wave = build_by_wave(waves, stories)
    order = sorted(waves or {})
    assigned: dict[str, list[str]] = {wave: [] for wave in order}
    unassigned: list[str] = []
    for ident, contracts in sorted(_scenarios(root).items()):
        wave_of = _first_wave_building(order, built_by_wave, contracts)
        if wave_of is None:
            unassigned.append(ident)
        else:
            assigned.setdefault(wave_of, []).append(ident)
    return assigned, unassigned


def _first_wave_building(order: list[str], built_by_wave: dict, contracts: set[str]):
    for wave in order:
        built: set[str] = set()
        for earlier in order:
            built |= built_by_wave.get(earlier, set())
            if earlier == wave:
                break
        if contracts <= built:
            return wave
    return None


def scenario_counts(root, waves: dict, stories) -> dict:
    """The counts the results carry, never an id (D13): ``{wave: count}``
    plus ``unassigned`` — and, where the project has nothing to start
    (ORCH-427), the reason ``nothing to start`` beside them."""
    assigned, unassigned = scenario_assignment(root, waves, stories)
    counts = {wave: len(ids) for wave, ids in assigned.items()}
    counts["unassigned"] = len(unassigned)
    if nothing_to_start(root):
        counts["reason"] = "nothing to start"
    return counts


def wave_scenarios(project, cycle: str, wave: str) -> list[str]:
    """P4: the sorted ids of the ``active`` scenarios that belong to ``wave``
    by the stored waves (D13)."""
    from ..state.cycles import closure_read
    from ..state.store import root_of

    root = Path(root_of(project))
    stored = (closure_read(root, cycle, "plan", "") or {}).get("waves") or {}
    stories = PL.stories_of(root, cycle)
    assigned, _unassigned = scenario_assignment(root, stored, stories)
    return sorted(assigned.get(str(wave), []))


def move_stories(project, cycle: str, wave: str, stories: list[str]) -> str:
    """P4: move ``stories`` out of ``wave`` into the next wave in id order (a
    new last wave after the last), note each in the closure's ``moved``, and
    return that wave's id. ``StoreRefused("not_in_wave")``, nothing written,
    for a story not in ``wave``."""
    from ..state.cycles import closure_read, closure_update
    from ..state.store import StoreRefused

    stored = (closure_read(project, cycle, "plan", "") or {}).get("waves") or {}
    if wave not in stored:
        raise StoreRefused("not_in_wave", f"{cycle} has no stored wave {wave!r}")
    members = [str(one) for one in (stored[wave] or [])]
    for sid in stories:
        if str(sid) not in members:
            raise StoreRefused("not_in_wave", f"{sid} is not in the wave {wave!r}")
    following = _following_wave(stored, wave)

    def mutate(record: dict) -> None:
        body = record.setdefault("waves", {})
        for sid in stories:
            body[wave] = [one for one in body.get(wave, []) if one != sid]
            body.setdefault(following, [])
            if sid not in body[following]:
                body[following].append(sid)
            moved = record.setdefault("moved", {})
            moved[str(sid)] = following

    closure_update(project, cycle, "plan", "", mutate)
    return following


def _following_wave(stored: dict, wave: str) -> str:
    number = _highest_number(stored)
    digits = "".join(ch for ch in str(wave) if ch.isdigit())
    mine = int(digits) if digits else 0
    names = sorted(
        (w for w in stored if "".join(ch for ch in str(w) if ch.isdigit())),
        key=lambda w: int("".join(ch for ch in str(w) if ch.isdigit())),
    )
    after = [w for w in names if int("".join(ch for ch in str(w) if ch.isdigit())) > mine]
    if after:
        return str(after[0])
    return f"W-{number + 1:02d}"


# --------------------------------------------------------------------------
# The job's work


def job_spec(*, cycle: str, plan_digest: str, run: str, sha: str):
    """The schedule job (plan gate-plan.md 3.4): keyed by ``plan schedule``,
    the cycle and the plan's digest; its failure keeps the plan gate's
    shape."""
    from .jobs import JobSpec

    return JobSpec(
        command=_COMMAND,
        subject=cycle,
        commit=plan_digest,
        work="vsdd.gates.schedule:work",
        args={"cycle": cycle, "digest": plan_digest, "run": run, "sha": sha},
        error_shape={"gate": "plan", "subject": "plan"},
    )


def attach(root, job, *, wait, retry):
    """The job layer's attach, unchanged (the schedule adds none of its
    own behaviour to it)."""
    from .jobs import attach as jobs_attach

    return jobs_attach(root, job, wait=wait, retry=retry)


def work(ctx) -> dict:
    """The job's work (plan gate-plan.md 3.4): the baseline suite measured
    first — a failing baseline fails the job before anything is stored —
    then the layout computed and the plan gate's checks judged over it, the
    waves the job is about to store and not the stored ones a first
    schedule has none of (fix-gate-plan-C2-2), with the measured suite the
    readiness lacks read (D9); the same layout stored when the gate passes
    and the plan's digest still equals the job's (5.2), and the one
    evidence record last. A plan no wave can take is judged as it lies: the
    checks name it — P-GRAPH's ring, a dependency neither in the cycle nor
    done — the gate fails on their findings and nothing is stored, and the
    layering's ``ValueError`` is raised only when every check passed
    (fix-plan-schedule-C1-1). The job's kill point sits between the
    evaluation and the store: a killed worker leaves nothing stored and no
    record, and the next run layers, evaluates and stores the same layout
    again — ``attach`` restarts it and it writes the same (T25)."""
    from ..config import load
    from ..state.store import root_of

    root = Path(root_of(ctx.root))
    cycle = str(ctx.args["cycle"])
    digest_at_key = str(ctx.args["digest"])
    config = load(root / ".factory" / "factory.toml")

    head, baseline = _baseline(root, config, ctx)
    from . import gate_plan

    layout, unlayered = {}, None
    try:
        layout = layer_now(root, cycle)
    except ValueError as exc:
        # a plan no wave can take is judged as it lies: the checks name it
        # (P-GRAPH's ring, a dependency neither in the cycle nor done) and
        # the gate fails with their findings (fix-plan-schedule-C1-1)
        unlayered = exc
    result = gate_plan.evaluate(root, cycle, for_schedule=True, waves=layout,
                                measured_suite=str(baseline.get("suite", "")))
    passed, findings, failures, metrics = result
    if unlayered is not None and passed:
        raise unlayered
    if passed:
        stored = _store_waves(root, cycle, digest_at_key, config, layout)
        metrics.update(stored)
        metrics["baseline"] = {"head": head, **baseline}
    # the job's own answer: ``scheduled`` keeps its one meaning — gate-plan.md
    # 3.3's waves stored and current, what ``evaluate`` computes as
    # ``bool(waves)`` (C1-2: a failing job scheduled nothing). Past the store
    # the metric holds the stored map ``_store_waves`` read back, so a layout
    # that holds no wave answers false, as the plain gate plan over the same
    # stored state does (fix-plan-schedule-C2-1)
    metrics["scheduled"] = bool(passed and metrics.get("waves"))
    record_sha = str(ctx.args.get("sha", ""))
    evidence_path = PL.stamp(root, gate=_GATE, subject=_GATE, sha=record_sha, passed=passed)
    output = PL.gate_result(
        _GATE, _GATE, record_sha,
        passed=passed,
        failures=failures,
        findings=findings,
        metrics=metrics,
        evidence=evidence_path,
    )
    output["run"] = str(ctx.args.get("run", ""))
    return output


def _store_waves(root, cycle: str, digest_at_key: str, config,
                 layout: dict) -> dict:
    """Waves inside ``closure_update`` once the digest computed there equals
    the job's (5.2); the layout stored is the one the gate judged — the
    digest covers the story files only, so inside the lock the plan is
    layered again (the layering also reads ``moved``, the stored waves, the
    wave closures, ``admitted_by``, ``story_done`` and the
    stories-per-wave limit) and a layout other than the judged one refuses
    (fix-plan-schedule-C1-3). Nothing stored when the gate fails is
    enforced by the caller. Raises :class:`PlanRefused` when the plan
    changed."""
    from ..state import digests
    from ..state.cycles import closure_update

    def mutate(record: dict) -> None:
        stories = PL.stories_of(root, cycle)
        rels = [one["rel"] for one in stories if (root / one["rel"]).is_file()]
        current = digests.digest(rels, root=root) if rels else ""
        if current != digest_at_key:
            raise PL.PlanRefused("plan_moved", "the plan changed during scheduling; "
                                 "run this again")
        if layer_now(root, cycle) != layout:
            raise PL.PlanRefused("plan_moved", "the plan changed during scheduling; "
                                 "run this again")
        record["waves"] = dict(layout)
        record["digest"] = current

    closure_update(root, cycle, "plan", "", mutate)
    metrics: dict = {}
    waves = _stored_waves(root, cycle)
    metrics["waves"] = waves
    stories = PL.stories_of(root, cycle)
    metrics["scenarios"] = scenario_counts(root, waves, stories)
    return metrics


def _stored_waves(root, cycle: str) -> dict:
    from ..state.cycles import closure_read

    return (closure_read(root, cycle, "plan", "") or {}).get("waves") or {}


def _baseline(root, config, ctx) -> tuple[str, dict]:
    """The suite on the integration branch (commands/plan-schedule.md): the
    head, and ``suite`` one of ``none``, ``no_report``, ``passing``,
    ``failing``, with the test and failure counts. The report is the one
    ``gatelib.base_cases`` (P12, the baseline package's) keeps at
    ``evidence_dir(root, "_base")/<head12>.xml`` (D9); no test command is
    suite ``none``; a report absent or unreadable is ``no_report``, never
    ``passing`` (5.1)."""
    from ..state.worktrees import WorktreeError, target_head

    try:
        _branch, head = target_head(root, config)
    except WorktreeError as exc:
        raise PL.PlanRefused(
            "no_integration_head", f"cannot tell whether the repository is empty: {exc}"
        ) from exc
    test_command = str(config.command("test") or "")
    if not test_command:
        return head[:12], {"suite": "none", "tests": 0, "failed": 0}
    report_rel = _report_relative(config)
    if not report_rel:
        # a command with nowhere to write its report measures no suite:
        # ``no_report`` without calling the baseline runner (5.1, T24)
        return head[:12], {"suite": "no_report", "tests": 0, "failed": 0}
    from .junit import JUnitError, read_report
    from ..state.gate_evidence import evidence_dir

    try:
        from .gatelib import base_cases  # P24; present once the baseline unit landed
    except ImportError as exc:
        raise PL.PlanRefused(
            "no_base_cases",
            f"gatelib.base_cases is not built yet: {exc}; the baseline check waits "
            "for the baseline package",
        ) from exc
    kept = evidence_dir(root, "_base") / f"{head[:12]}.xml"
    spec = {"base": head, "head": head, "config": config, "story": "plan",
            "worktree": str(root), "cycle": ""}
    outputs: list[str] = []
    try:
        base_cases(ctx, spec, report_rel, outputs)
    except Exception as exc:  # noqa: BLE001 - the job's failure (5.1, T24)
        raise PL.PlanRefused(
            "base_cases_failed", f"the baseline suite could not be measured: {exc}"
        ) from exc
    if not kept.is_file():
        return head[:12], {"suite": "no_report", "tests": 0, "failed": 0}
    try:
        cases = read_report(kept)
    except JUnitError:
        return head[:12], {"suite": "no_report", "tests": 0, "failed": 0}
    failed = sum(1 for case in cases.values() if case.failed or case.harness_error)
    return head[:12], {"suite": "failing" if failed else "passing",
                       "tests": len(cases), "failed": failed}


def _report_relative(config) -> str:
    from .gatelib import report_relative

    return report_relative(config)
