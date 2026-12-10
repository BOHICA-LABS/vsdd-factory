"""The wave gate's mutation check (plan wave-checks.md 3.2, 3.3, 3.6,
sentences 1 and 2 of the command's page).

Due when ``commands.mutation`` is set and the wave's range changed a file of
a module of the module map. The command must name ``{report}``; it runs at
the root of a detached worktree of its own at the measured commit, because
mutation tools rewrite source, and writes the
``mutation-testing-elements`` JSON report the gate reads there. Each module
the range touched must reach ``mutation.kill_rate`` for its criticality;
rates are compared as exact fractions (D6).
"""

from __future__ import annotations

import shlex
from fractions import Fraction
from pathlib import Path

from .. import treejob
from ..gatelib import REPORT_PLACEHOLDER
from . import modules, report
from . import component_sets, repro
from ...config import ConfigError
from ...state.store import root_of, safe_segment

__all__ = ["PLACEHOLDER", "Unmeasured", "CHECK", "scores"]

#: The placeholder the command names where its report path goes (G-P): the
#: gates' shared home in :mod:`vsdd.gates.gatelib`, pointed at, not spelled
#: again (GR-5, WR-gate-sweep-8).
PLACEHOLDER = REPORT_PLACEHOLDER

#: At most 20 paths in the check's metrics (plan 3.3).
_METRIC_PATHS = 20


class Unmeasured(Exception):
    """The check is due and cannot measure (plan 5.1, rows 2, 3, 6 and 7,
    and WR-wave-checks-2's range): ``clause`` keys the finding, ``lines``
    are the failure lines, ``path`` is the finding's location."""

    def __init__(self, clause: str, lines, path: str = ""):
        super().__init__("; ".join(lines))
        self.clause = clause
        self.lines = tuple(lines)
        self.path = path


def report_path(scope) -> Path:
    """The path of this job's report, built from the job key (plan 5.3): the
    one file the check writes and reads beside the measurement. A key that is
    no safe segment raises ``StoreRefused("unsafe_id")`` and nothing is
    touched."""
    segment = safe_segment(scope.key)
    return root_of(scope.root) / ".factory" / "local" / "tmp" / f"{segment}.mutation.json"


def _commands(scope) -> list:
    """The check's commands (plan 3.3): ``[]`` when a due check cannot run —
    a ``[[component]]`` sets the key (WR-wave-checks-5), the command names no
    ``{report}`` or the module map cannot be read (WR-wave-checks-6). Step
    (a) of plan 5.2 removes the old report, so no stale one is read; an old
    report that cannot be removed is not a crash here (the frame answers a
    raised one with a failure that carries no finding, WR-wave-checks-12):
    no command runs, and ``_measure`` answers the report still lying at the
    path with its cannot-measure."""
    shell = scope.config.command("mutation")
    if not shell or component_sets(scope.config, "mutation"):
        return []
    if PLACEHOLDER not in shell:
        return []
    try:
        modules.read(scope.root)
    except modules.ModuleMapError:
        return []
    path = report_path(scope)
    try:  # step (a) of plan 5.2: the old report goes, so no stale one is read
        if path.is_file():
            path.unlink()
    except OSError:
        return []  # no command runs; the judge answers the stale report
    return [treejob.Cmd("mutation", shell.replace(PLACEHOLDER, shlex.quote(str(path))),
                        tree=treejob.OWN)]


def _due(scope) -> str:
    """The due rule (plan 3.2): a line saying why not, or ``""``. It runs no
    command and never raises for what a project file holds; where it cannot
    tell it answers ``""``, and ``judge`` fails loud."""
    from ...state.verdicts import changed_files

    if not scope.config.command("mutation") and not component_sets(scope.config, "mutation"):
        return "commands.mutation is not configured"
    changed = changed_files(scope.root, scope.base, scope.head)
    if changed is None:
        return ""  # the range cannot be listed: due, and the judge fails loud
    if not changed:
        return "the range changed no file of a module"
    try:
        mods = modules.read(scope.root)
    except modules.ModuleMapError:
        return ""  # the map cannot be read: due, and the judge fails loud
    for relative in changed:
        if modules.module_of(mods, relative) is not None:
            return ""
        try:
            if _is_source(scope, relative):
                return ""  # an unmapped source file fails the check, never skips it
        except (ConfigError, ValueError):
            return ""  # the class cannot be told: due, and the judge fails loud
    return "the range changed no file of a module"


def _range(scope) -> list:
    """The range's changed files, read once for the verdict
    (WR-wave-checks-2): git that cannot list ``base..head`` is a
    cannot-measure with its finding, never an empty range that passes."""
    from ...state.verdicts import changed_files

    changed = changed_files(scope.root, scope.base, scope.head)
    if changed is None:
        raise Unmeasured(
            "range",
            (f"mutation: the range {scope.base}..{scope.head} cannot be listed: "
             "git answered no files, so no module can be judged",),
        )
    return list(changed)


def _is_source(scope, relative: str) -> bool:
    """True when the range's changed file is of the ``source`` class (plan
    4: ``V/project.py::path_class``); a file of no class is no source. A
    fault of ``path_class`` — a configuration or class table it cannot read
    (``ConfigError``, a glob ``ValueError``, WR-wave-checks-12) — leaves it;
    the callers answer it loud, the check never passes by default."""
    from ...project import path_class

    kind = path_class(Path(scope.root) / relative, root=Path(scope.root),
                      config=scope.config)
    return kind == "source"


def _measure(scope, ran):
    """Everything the verdict needs but the verdict itself: the module rows
    and the report's counts per tree-relative file. Raises
    :class:`Unmeasured` for plan 5.1's rows 2, 3, 6 and 7, a component that
    sets the key (WR-wave-checks-5) and a range git cannot list
    (WR-wave-checks-2). It only reads: the report is unlinked by ``judge``
    after the verdict (WR-wave-checks-15), and on a refused read it is kept
    for the person."""
    if component_sets(scope.config, "mutation"):
        raise Unmeasured(
            "component",
            ("mutation: a [[component]] sets commands.mutation: "
             "component commands are not built",),
        )
    shell = scope.config.command("mutation")
    if shell and PLACEHOLDER not in shell:
        raise Unmeasured(
            "placeholder",
            (
                f"mutation: commands.mutation does not name {PLACEHOLDER}: put "
                f"{PLACEHOLDER}, unquoted, where the command takes the path of its report",
            ),
        )
    where = modules.map_path(scope.root)
    try:
        mods = modules.read(scope.root)
    except modules.ModuleMapError as exc:
        raise Unmeasured(
            "module-map",
            (f"mutation: the module map {where} cannot be read: {exc.fault}",),
            path=_map_location(scope) if exc.path else "",
        ) from exc

    path = report_path(scope)
    entry = ran.get("mutation")
    exit_code = entry.code if entry is not None else -1
    if not path.is_file():
        raise Unmeasured(
            "no-report", (f"mutation: the command wrote no report (exit {exit_code})",)
        )
    if entry is None or entry.code == -1:
        # no command ran, yet a report lies at the path: an old one that step
        # (a) could not remove (WR-wave-checks-12) — it is never trusted
        raise Unmeasured(
            "old-report",
            (_fitted("mutation: the old report cannot be removed: no command "
                     "ran and one still lies at", "", str(path), " "),),
        )
    tree = Path(getattr(entry, "cwd", "") or scope.tree)
    try:
        counts = report.read(path, tree)
    except report.ReportError as exc:
        raise Unmeasured(
            "report",
            (_fitted("mutation: the report cannot be read: ", str(exc),
                     str(path)),),
        ) from exc
    return counts, mods


_KEPT_AT = "; it is kept at "


def _fitted(fixed: str, reason: str, path: str, sep: str = _KEPT_AT) -> str:
    """One fitting helper for the two failure lines of the check that name a
    path (WR-wave-checks-13, WR-wave-checks-C2-1): the line is ``fixed`` +
    ``reason`` + ``sep`` + ``path``, within ``FAILURE_LENGTH``. The head's
    fixed clause survives whole, so the line begins ``mutation: `` (plan
    3.3); the path is cut to its end, which names the file, whenever the room
    left is less than that clause — not only when the room is negative — and
    the reason keeps what the room holds."""
    from .. import gatelib

    tail = f"{sep}{path}"
    room = gatelib.FAILURE_LENGTH - len(tail)
    if room < len(fixed):
        keep = max(gatelib.FAILURE_LENGTH // 2 - len(sep), 1)
        tail = f"{sep}{path[-keep:]}"
        room = gatelib.FAILURE_LENGTH - len(tail)
    return f"{fixed}{reason[:max(room - len(fixed), 0)]}{tail}"


def scores(scope, ran) -> dict:
    """Every module of the map, name to ``(detected, valid)``, counted over
    every file of the module in the report the command wrote (plan 3.6).
    Raises :class:`Unmeasured` when the check cannot measure; ``judge`` is
    these pairs plus the verdict per module. It only reads: the report
    survives ``scores`` (WR-wave-checks-15, gate-release layers over it)."""
    counts, mods = _measure(scope, ran)
    sums = _sums(counts, mods)
    return {module.name: sums.get(module.name, (0, 0)) for module in mods}


def _sums(counts: dict, mods) -> dict:
    """Module name to ``(detected, valid)`` over every report file of the
    module; a report file in no module counts for nothing here (R6 is the
    unmapped source files' own failure)."""
    detected: dict[str, int] = {}
    valid: dict[str, int] = {}
    for relative, tally in counts.items():
        module = modules.module_of(mods, relative)
        if module is None:
            continue
        detected[module.name] = detected.get(module.name, 0) + tally.detected
        valid[module.name] = valid.get(module.name, 0) + tally.detected + tally.undetected
    return {name: (got, valid.get(name, 0)) for name, got in detected.items()}


_FINDING_FIELDS = {
    "placeholder": ("spec", "spec", "architect"),
    "component": ("spec", "spec", "architect"),
    "module-map": ("traceability", "spec", "architect"),
    "no-report": ("test", "integration", "verifier"),
    "report": ("test", "integration", "verifier"),
    "range": ("test", "integration", "verifier"),
    "old-report": ("test", "integration", "verifier"),
}


def _finding_fields(clause: str, path: str) -> dict:
    """Category, level, owner and location of a cannot-measure finding, per
    the table of plan 3.5; the location is the project configuration unless
    the case names another file."""
    category, level, owner = _FINDING_FIELDS.get(
        clause, ("integration", "integration", "implementer")
    )
    return {"category": category, "level": level, "owner": owner,
            "path": path or ".factory/factory.toml"}


def _head_range(scope) -> str:
    """The range in the HEAD forms a session may run (the rider of
    ORCH-1538): ``HEAD~<n>..HEAD`` where the scope's head is its own tree's
    ``HEAD`` and ``HEAD~<n>`` reads back the base's own commit — the only
    case where the printed form lists the commits ``<base>..<head>`` lists,
    a merge in the range included (co-final-product-329-C1-2: the count a
    plain ``rev-list --count`` gives sweeps the commits a merge brings in,
    so ``HEAD~<n>`` walks first parents past the base; the count candidacy
    is a first-parent walk, and ``rev-parse`` holds it to the base).
    ``""`` where the ids must stand: a head the tree does not sit on, a
    base off the first-parent chain, an uncountable range."""
    from ...state.gitrun import GitError, git

    try:
        if str(scope.head) != git(scope.root, "rev-parse", "HEAD").strip():
            return ""
        count = int(git(scope.root, "rev-list", "--count", "--first-parent",
                        f"{scope.base}..{scope.head}").strip())
        if count < 1:
            return ""
        if git(scope.root, "rev-parse",
               f"HEAD~{count}").strip() != str(scope.base):
            return ""
    except (GitError, ValueError):
        return ""
    return f"HEAD~{count}..HEAD"


#: The person's words a finding carries in its ``suggestion`` when the step
#: its repro names is one the walls refuse a session (the rider of
#: ORCH-1538, the ruled second pass): the repro line itself stays a line a
#: person pastes whole, cut by the finding's cap with the mark saying so,
#: and the suggestion names whose step the refused command is.
_PERSONS_STEP = "run it in your own terminal: the walls refuse it to a session"


def _repro_command(scope, shell: str) -> str:
    """The repro of a measured-run finding (WR-wave-checks-13), through the
    package's one repro builder (WR-wave-checks-C1-1): the command rewrites
    source, so the repro builds a detached worktree of its own — a fresh tree
    per use from a mktemp template, so two findings of one job, or a second
    run, never meet a tree that is already there — and runs the command in
    it, with the report path substituted, never a literal ``{report}`` in the
    shared tree. Root, tree and ``cd`` target are quoted absolute paths, so a
    root with a space survives and the ``cd`` holds from any directory the
    reader starts in."""
    substituted = shell.replace(PLACEHOLDER, shlex.quote(str(report_path(scope))))
    return repro("measured", root=root_of(scope.root), head=scope.head,
                 key=safe_segment(scope.key), shell=substituted)


def _repro_of(scope, exc: Unmeasured) -> str:
    if exc.clause in ("placeholder", "module-map", "component"):
        return repro("config", root=root_of(scope.root))
    if exc.clause == "range":
        rng = _head_range(scope)
        if rng:
            return repro("range", root=root_of(scope.root), rng=rng)
        return repro("range", root=root_of(scope.root),
                     rng=f"{scope.base}..{scope.head}")
    return _repro_command(scope, scope.config.command("mutation") or "true")


def _persons_suggestion(scope, exc: Unmeasured) -> str:
    """The person's words for a finding whose repro names a step the walls
    refuse a session: the measured-run line and the ids form of the range
    are such steps; the config repro is a ``vsdd`` read and the HEAD form of
    the range is a session's to run (the rider of ORCH-1538, ruled)."""
    if exc.clause in ("placeholder", "module-map", "component"):
        return ""
    if exc.clause == "range" and _head_range(scope):
        return ""
    return _PERSONS_STEP


def _map_location(scope) -> str:
    """The map's project-relative path, for a finding that sits at it."""
    where = modules.map_path(scope.root)
    try:
        return str(where.relative_to(Path(scope.root)))
    except ValueError:
        return ".factory/factory.toml"


def _judge(scope, ran) -> treejob.Outcome:
    try:
        counts, mods = _measure(scope, ran)
        thresholds = _thresholds(scope, mods)
        changed = _range(scope)
    except Unmeasured as exc:
        made = treejob.finding(
            scope,
            "mutation",
            title=f"mutation cannot measure ({exc.clause})",
            observed="; ".join(exc.lines),
            repro=_repro_of(scope, exc),
            clause=exc.clause,
            suggestion=_persons_suggestion(scope, exc),
            **_finding_fields(exc.clause, exc.path),
        )
        return treejob.Outcome(failures=list(exc.lines), findings=[made])
    sums = _sums(counts, mods)
    pendings = _pendings(counts, mods)
    files_of = _files_of(counts, mods)
    command = scope.config.command("mutation")

    failures: list[str] = []
    findings: list[dict] = []
    metric_rows: dict = {}

    touched = _touched(changed, mods)
    for module in mods:
        detected, valid = sums.get(module.name, (0, 0))
        not_run = pendings.get(module.name, 0)
        threshold = thresholds[module.name]
        if module.name not in touched:
            verdict = "passed"  # an untouched module is not judged (D3)
        elif valid == 0 or not_run:
            verdict = "unscored"
            line = (
                f"mutation: module {module.name} was touched and has no kill rate: "
                f"{valid} valid mutants, {not_run} not run"
            )
            failures.append(line)
            findings.append(
                treejob.finding(
                    scope,
                    "mutation",
                    title=f"module {module.name} has no kill rate",
                    observed=line,
                    repro=_repro_command(scope, command),
                    clause=f"unscored:{module.name}",
                    category="test",
                    level="integration",
                    owner="verifier",
                    expected=f"module {module.name} reaches {float(threshold):g} at {module.criticality}",
                    suggestion=("run every mutant of the module, or grow its valid count; "
                                + _PERSONS_STEP),
                )
            )
        else:
            rate = Fraction(detected, valid)
            verdict = "passed" if rate >= threshold else "under"
            if verdict == "under":
                line = (
                    f"mutation: module {module.name} ({module.criticality}) kill rate "
                    f"{float(rate):.4g} is under {float(threshold):g}: "
                    f"{detected} of {valid} mutants detected"
                )
                failures.append(line)
                findings.append(
                    treejob.finding(
                        scope,
                        "mutation",
                        title=f"module {module.name} is under its kill rate",
                        observed=line,
                        repro=_repro_command(scope, command),
                        clause=f"kill-rate:{module.name}",
                        category="test",
                        level="integration",
                        owner="test-writer",
                        path=_worst_file(files_of.get(module.name, ())),
                        expected=f"module {module.name} reaches {float(threshold):g} at {module.criticality}",
                        suggestion=("write tests that kill the module's surviving mutants; "
                                    + _PERSONS_STEP),
                    )
                )
        metric_rows[module.name] = {
            "criticality": module.criticality,
            "threshold": float(threshold),
            "detected": detected,
            "valid": valid,
            "score": round(detected / valid, 4) if valid else None,
            "verdict": verdict,
        }

    try:
        failures, findings, unmapped = _unmapped(scope, mods, changed,
                                                 failures, findings)
    except (ConfigError, ValueError) as exc:
        made = treejob.finding(
            scope,
            "mutation",
            title="the source class cannot be told",
            observed=f"mutation: the source class cannot be told: {exc}",
            repro=repro("config", root=root_of(scope.root)),
            clause="source-class",
            category="traceability",
            level="spec",
            owner="architect",
            path=_map_location(scope),
            expected="every changed file's class can be read from the configuration",
            suggestion="repair the [_product] precedence globs in .factory/factory.toml",
        )
        return treejob.Outcome(
            failures=[f"mutation: the source class cannot be told: {exc}"],
            findings=[made],
        )

    # step (e) of plan 5.2: the read report goes after the verdict
    # (WR-wave-checks-15); on a refused read it was kept for the person.
    try:
        report_path(scope).unlink()
    except OSError:
        pass

    return treejob.Outcome(
        failures=failures,
        findings=findings,
        metrics={
            # every module of the map (WR-wave-checks-10); the unmapped
            # changed paths ride beside them, at most 20, sorted
            "modules": metric_rows,
            "unmapped": sorted(unmapped)[:_METRIC_PATHS],
        },
    )


def _unmapped(scope, mods, changed, failures: list, findings: list):
    """R6: a changed source file in no module has no criticality, and none is
    assumed (D8) — the check fails as a missing traceability link. Answers
    the failures, findings and unmapped relatives."""
    unmapped = [
        relative
        for relative in changed
        if modules.module_of(mods, relative) is None and _is_source(scope, relative)
    ]
    if not unmapped:
        return failures, findings, unmapped
    listed = ", ".join(sorted(unmapped)[:_METRIC_PATHS])
    line = f"mutation: {len(unmapped)} changed source files are in no module: {listed}"
    failures.append(line)
    findings.append(
        treejob.finding(
            scope,
            "mutation",
            title="changed source files are in no module",
            observed=line,
            repro=repro("config", root=root_of(scope.root)),
            clause="unmapped",
            category="traceability",
            level="spec",
            owner="architect",
            path=_map_location(scope),
            expected="every changed source file is a file of a module of the module map",
            suggestion="put the files into a module of the module map",
        )
    )
    return failures, findings, unmapped


def _touched(changed, mods) -> set:
    """The names of the modules the wave's range touched (D3); the range is
    read once, by ``_judge`` (WR-wave-checks-2)."""
    touched = set()
    for relative in changed:
        module = modules.module_of(mods, relative)
        if module is not None:
            touched.add(module.name)
    return touched


def _pendings(counts: dict, mods) -> dict:
    pending: dict[str, int] = {}
    for relative, tally in counts.items():
        module = modules.module_of(mods, relative)
        if module is not None:
            pending[module.name] = pending.get(module.name, 0) + tally.pending
    return pending


def _files_of(counts: dict, mods) -> dict:
    """Module name to its ``(relative, undetected)`` pairs, for the finding
    that must sit at the module's file with the most undetected mutants."""
    files: dict[str, list] = {}
    for relative, tally in counts.items():
        module = modules.module_of(mods, relative)
        if module is not None:
            files.setdefault(module.name, []).append((relative, tally.undetected))
    return files


def _worst_file(pairs) -> str:
    """The module's file with the most undetected mutants; ties take the
    lexicographically first, so the path is stable."""
    if not pairs:
        return ".factory/factory.toml"
    return sorted(pairs, key=lambda one: (-one[1], one[0]))[0][0]


def _thresholds(scope, mods) -> dict:
    """Module name to its kill rate as an exact fraction (D6, plan 4: the
    ``Fraction(repr(rate))`` form is exact where a float multiply is not).
    A criticality with no rate is a cannot-measure (WR-wave-checks-12): no
    default rate passes every module."""
    rates = scope.config.get("mutation", "kill_rate")
    try:
        return {module.name: Fraction(repr(float(rates[module.criticality])))
                for module in mods}
    except KeyError as exc:
        raise Unmeasured(
            "module-map",
            (f"mutation: criticality {exc.args[0]!r} of the module map has no "
             "kill rate in mutation.kill_rate",),
        ) from exc


CHECK = treejob.Check(
    "mutation",
    _due,
    _commands,
    _judge,
    fix_group="integration",
)


thresholds = _thresholds
#: ...under its public name (WR-gate-release-F1-2, WR-gate-release-F2-2); the
#: baseline's part calls this, not the private one.

__all__ += ["thresholds"]
