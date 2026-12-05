"""The maintain sweep (commands/gate-sweep.md; plan widen/wave-3/gate-sweep.md,
package G7): every measured maintenance sweep that is due as one job.

Six checks over a table (:data:`CHECKS`): the audit, the benchmark, the
clone-fidelity harness, the full spec coherence, the debt figure and the
feedback collection; the design's seventh, ``flags``, is a row of
:data:`DESIGN_CHECKS` until the flags build adds it. The job is keyed by the
command with ``--only``, the run and the integration head, its subject is the
run, and no stored record is served (D2): a sweep answers for a moment, not
for a commit, so the run that asked gets its result and any other call
measures again.

The worker keeps each measured check's sweep data and each command's output
beside the evidence record; :func:`sweep_data` reads them back for the
``maintain`` checkpoint and ``story new-fix --maintain`` (Q6).
"""

from __future__ import annotations

import json
import time

from ..state.gate_evidence import (
    EVIDENCE_CAP,
    LOG_CUT,
    evidence_dir,
    evidence_write,
    register_gate,
)
from ..state.store import (
    StoreBusy,
    StoreCorrupt,
    StoreRefused,
    read_record,
    root_of,
    safe_segment,
    write_record,
    write_via_tmp,
)
from . import gatelib, jobs

__all__ = [
    "CHECKS",
    "DATA_MAX",
    "DESIGN_CHECKS",
    "NO_TREE",
    "RESULT_MAX",
    "drop_run",
    "measure",
    "result",
    "sweep_data",
    "work",
]

#: The gate's name in the records.
GATE = "sweep"

#: The command words of the job (D2: the key is command, subject, commit).
COMMAND_WORDS = "gate sweep"

#: The most the result's findings may weigh, in JSON bytes (sentence 6): cut
#: from the end, ``metrics.findings_total`` counting all. The reply is
#: weighed as the dispatcher prints it, failures and metrics aboard
#: (WR-gate-sweep-2).
RESULT_MAX = 48_000

#: The bytes ``evidence_write`` stamps onto a record after the sweep builds
#: it (``schema``, ``at``, ``seq``), room the fitted ``failed`` lines leave
#: (5.1 e, WR-gate-sweep-3).
_STAMP_ROOM = 256

#: The most a check's data file may weigh, in JSON bytes (3.3).
DATA_MAX = 256_000

#: Errors a caller causes; the command answers them with exit 2 (5.1 a).
USAGE_ERRORS = (
    "the configuration could not be loaded:",
    "gate sweep is not built for a hub",
    "unknown check ",
    "--repo ",
    "at a hub needs --repo",
)

#: The checks the design names for the sweep, in report order: the six of
#: topics/gates.md plus the flags check of decision D31. A name with no row is
#: reported ``not built yet`` in ``metrics.skipped``.
DESIGN_CHECKS = ("audit", "bench", "fidelity", "spec", "debt", "collect", "flags")

#: The checks that take no integration tree (sentence 3): due or not, the
#: sweep takes neither the lock nor IT when only these are due.
NO_TREE = frozenset({"spec", "debt", "collect"})

#: The check rows, one line a row, in report order (P2, D1). Loaded by
#: ``_table()`` at work time, never at import. Between the markers a row of
#: ``flags-jobs`` (GS-4) appends itself.
CHECKS = (
    # >>> sweep checks
    ("audit", "vsdd.gates.sweeps.commands:AUDIT"),
    ("bench", "vsdd.gates.sweeps.commands:BENCH"),
    ("fidelity", "vsdd.gates.checks.fidelity:CHECK"),
    ("spec", "vsdd.gates.sweeps.spec:SPEC"),
    ("debt", "vsdd.gates.sweeps.debt:DEBT"),
    ("collect", "vsdd.gates.sweeps.collect:COLLECT"),
    ("flags", "vsdd.flags.tree_checks:CHECK"),
    # <<< sweep checks
)


def _table(only: str = "") -> tuple:
    """The loaded rows — the one row when ``only`` names one (a broken row
    raises :class:`treejob.TreeJobError` here, a loud path H at measure
    time)."""
    from . import treejob

    rows = [(name, dotted) for name, dotted in CHECKS if not only or name == only]
    return treejob.load(rows)


# ---------------------------------------------------------------------------
# The result shape (3.2): one builder, every path but A (the dispatcher's
# usage object) and D (the job's pending answer).


def result(
    *,
    subject: str = GATE,
    ok: bool = True,
    passed: bool = False,
    sha: str = "",
    failures=(),
    findings=(),
    metrics=None,
    evidence: str = "",
) -> dict:
    """A sweep answer: the ten keys every path but A and D carries, ``error``
    and ``failures`` naming each other when only one is given. None of it
    comes from a stored record (D2)."""
    lines = gatelib.capped_failures(list(failures))
    out = {
        "ok": bool(ok),
        "gate": GATE,
        "subject": subject,
        "passed": bool(passed),
        "sha": sha,
        "evidence": evidence,
        "failures": lines,
        "error": lines[0] if lines else "",
        "findings": list(findings),
        "metrics": dict(metrics or {}),
    }
    if out["error"] and not out["failures"]:
        out["failures"] = [out["error"]]
    return out


def _not_attempted(reason: str, sha: str = "") -> dict:
    return result(ok=False, passed=False, sha=sha, failures=[reason])


class _Refused(Exception):
    """A not-attempted answer under construction (paths B and H); the object
    rides out of ``measure`` as its ``output``."""

    def __init__(self, output: dict):
        super().__init__(str(output.get("error", "")))
        self.output = output


# ---------------------------------------------------------------------------
# measure: the command's path (3.1).


def measure(
    project,
    subject: str,
    run: str,
    *,
    wait=None,
    retry: str = "",
    only: str = "",
    session_id=None,
    repo: str = "",
) -> dict:
    """The one path to a sweep result: refuse what a caller causes (path B),
    attach the sweep's job (path D) and answer what it measured (E, G or H).
    At a hub ``repo`` names the member (the widening's hub-gates): the sweep
    measures the run's member in its own integration worktree. Ignores the
    ``subject`` and raises for nothing a caller causes."""
    root = root_of(project)
    try:
        return _measure(root, str(run), wait=wait, retry=retry,
                        only=str(only or ""), session_id=session_id,
                        repo=str(repo or ""))
    except _Refused as exc:
        return exc.output


def _measure(root, run: str, *, wait, retry, only, session_id, repo="") -> dict:
    # the configuration is read first, with the base's refusal (the
    # widening's WR-hub-gates-7); the site reads no second one
    config = _configuration(root)
    site = _site_of(root, run, repo, config=config)
    if only and only not in DESIGN_CHECKS:  # 3.5: the remedy names the checks
        raise _Refused(_not_attempted(
            f"unknown check {only}; the checks of gate sweep are "
            + ", ".join(DESIGN_CHECKS)))
    if only and not _has_row(only):  # 1.3: the flags check until flags-jobs
        raise _Refused(_not_attempted(f"check {only} is not built yet"))
    from ..state import worktrees
    from ..state.runs import run_require

    try:
        run_require(root, run)
    except StoreRefused as exc:
        raise _Refused(_not_attempted(f"the run cannot be used: {exc}"))
    if site.name:
        from ..state import gitrun

        from . import hubgate

        try:
            head = hubgate.member_head(site)  # read in the member (F2)
        except gitrun.GitError as exc:
            raise _Refused(_not_attempted(str(exc)))
    else:
        try:
            head = worktrees.target_head(root, config)[1]
        except worktrees.WorktreeError as exc:
            raise _Refused(_not_attempted(str(exc)))
    spec = jobs.JobSpec(
        command=COMMAND_WORDS + (f" --only {only}" if only else ""),
        subject=run,
        commit=head,
        work="vsdd.gates.gate_sweep:work",
        args={"run": run, "head": head, "only": only, "repo": site.name},
        error_shape={"gate": GATE, "subject": GATE},
        session_id=session_id,
    )
    if not retry:
        retry = f"vsdd {spec.command} --run {run}"
    try:
        outcome = jobs.attach(root, spec, wait=wait, retry=retry)
    except ValueError as exc:  # a malformed spec: nothing written (5.1 f)
        raise _Refused(_not_attempted(f"the gate job cannot start: {exc}", sha=head))
    if outcome.pending:
        return dict(outcome.output)
    output = gatelib.serve_own_run(root, spec, outcome.output, run, wait=wait, retry=retry)
    if isinstance(output, dict) and output.get("state") == "pending":
        return dict(output)
    if isinstance(output, dict) and output.get("ok") is False and "passed" not in output:
        # A job-layer failure (limit, crash, lost twice): the gate shape (H).
        error = str(output.get("error", "the gate job failed"))
        raise _Refused(_not_attempted(error, sha=head))
    return output


def _configuration(root):
    from ..config import ConfigError, load

    try:
        return load(root / ".factory" / "factory.toml")
    except ConfigError as exc:
        raise _Refused(_not_attempted(f"the configuration could not be loaded: {exc}"))


def _site_of(root, run: str, repo: str, config=None):
    """The site the run measures (the widening's hub-gates): the named
    member, else the run's repository, else the hub level. At a hub with
    neither, ``repo_needed`` names the command and the members (wave-5
    ORDER.md 9.5); a wrong or unknown ``--repo`` is M1 or M6. The resolution
    and its translation are :func:`hubgate.site_or_refusal`'s, one home
    beside the wave gate's (the widening's WR-hub-gates-18)."""
    from . import hubgate

    site, refusal = hubgate.site_or_refusal(root, run, repo, COMMAND_WORDS,
                                            config=config)
    if refusal is not None:
        message, code = refusal
        raise _Refused(hubgate.carry(_not_attempted(message), code))
    return site


def _has_row(name: str) -> bool:
    return any(row == name for row, _dotted in CHECKS)


# ---------------------------------------------------------------------------
# work: the worker's body (3.1).


def work(ctx) -> dict:
    """Measure the check table and record it (D1: the worker measures and
    records). The tree rows are prepared in the integration worktree at the
    integration head under the local delivery lock; the in-process rows —
    ``spec``, ``debt``, ``collect`` — take neither when alone (sentence 3)."""
    args = ctx.args
    run, head = str(args.get("run", "")), str(args.get("head", ""))
    only = str(args.get("only", ""))
    from . import treejob

    try:
        checks = _table(only)
    except treejob.TreeJobError as exc:
        return _not_attempted(str(exc), sha=head)
    from ..state import worktrees as _worktrees_mod

    scope = _scope_of(ctx, _worktrees_mod, head)
    try:
        _unlink_data(ctx.root, run, [one.name for one in checks])  # W0
    except OSError as exc:  # 5.1 e: a stale file that cannot go is loud
        return _not_attempted(f"the sweep could not be recorded: {exc}", sha=head)
    if _needs_tree(scope, checks):
        from . import gate_wave
        from ..state.worktrees import WorktreeError

        try:
            wait = min(max(ctx.remaining(), 0.0), gate_wave.LOCK_WAIT)
        except AttributeError:
            wait = gate_wave.LOCK_WAIT
        try:
            with gatelib.integration_under_lock(
                ctx.root, head, wait=wait,
                repo=str(args.get("repo", ""))
            ) as (tree, refused):
                if refused:
                    return _not_attempted(refused, sha=head)
                scope.tree = tree
                return _measured(ctx, scope, checks, run, head, only)
        except WorktreeError as exc:  # 5.1 d: git refuses the preparation
            return _not_attempted(str(exc), sha=head)
        except treejob.TreeJobError as exc:  # 5.1 d: a row does not load
            return _not_attempted(str(exc), sha=head)
    # No tree row is due: the frame's lanes still run once, and their cwd must
    # exist, so the scope stands at the project and IT is never created (1.4).
    scope.tree = ctx.root
    return _measured(ctx, scope, checks, run, head, only)


def _scope_of(ctx, worktrees, head: str):
    from .treejob import Scope

    repo = str(ctx.args.get("repo", ""))
    tree = worktrees.integration_path(ctx.root, repo)
    config = ctx.config
    if repo:  # a member's sweep: the member's view governs (the widening's D3)
        from ..state import hub as SH

        site = SH.site(ctx.root, repo)
        config = site.config
        tree = worktrees.integration_path(ctx.root, repo)
    scope = Scope(
        root=ctx.root,
        gate=GATE,
        subject=GATE,  # Q4: the scope's subject, and every finding's key, stays sweep
        cycle="",  # D2: a sweep answers for a moment, not for a cycle
        base=head,  # base == head: no regression is judged here (Q5)
        head=head,
        tree=tree,
        config=config,
        key=ctx.key,
        repo=repo,
    )
    # The row for the spec gate measures this run (N3): ``gate_spec.measure``
    # takes the run's cycle and falls back to the open cycles only without
    # one (WR-gate-sweep-1).
    scope.sweep_run = str(ctx.args.get("run", ""))
    return scope


def _needs_tree(scope, checks) -> bool:
    """True when a row outside :data:`NO_TREE` is due (sentence 3): the tree
    rows run in IT at ``H``; the in-process rows take neither the lock nor
    the worktree. A due that raises answers True (5.1 f): the frame judges
    the rows and reports ``check <name> crashed`` — a measured failure, not
    a job crash (WR-gate-sweep-C1-1)."""
    for check in checks:
        if check.name in NO_TREE:
            continue
        try:
            if not check.due(scope):
                return True
        except Exception:  # the frame's judgement reports it (5.1 f)
            return True
    return False


def _measured(ctx, scope, checks, run: str, head: str, only: str) -> dict:
    from . import treejob

    subject = f"{GATE}.{only}" if only else GATE  # Q4: one check's record
    wrapped, deposit, fixable, losses = _wrapped(ctx, checks, run, head, subject)
    started = time.monotonic()
    measured = treejob.run_checks(ctx, scope, wrapped)
    if losses:  # W4 could not keep a command's output: record nothing (5.1 e)
        return _not_attempted(f"the sweep could not be recorded: {losses[0]}", sha=head)
    failures = gatelib.capped_failures(measured.failures)  # the record's cut
    findings = list(measured.findings)
    seconds = round(time.monotonic() - started, 3)
    metrics = dict(measured.metrics)
    metrics["fixable"] = fixable
    metrics["findings_total"] = len(findings)
    metrics["only"] = only
    metrics["run"] = run
    metrics["seconds"] = seconds
    if not only:  # 3.2 E: a design name with no row is not built yet
        for name in DESIGN_CHECKS:
            if name not in metrics["checks"] and name not in metrics["skipped"]:
                metrics["skipped"][name] = "not built yet"
    record = {
        "gate": GATE,
        "subject": subject,
        "sha": head,
        "passed": bool(measured.passed),
        "run": run,
        "table": [one.name for one in checks],
        "failed": failures,
    }
    fitted = _fit_failed(record, EVIDENCE_CAP - _STAMP_ROOM,
                         total=len(measured.failures))  # 5.1 e
    if fitted is None:  # even one failure line and the count line cannot fit
        return _not_attempted(
            "the sweep could not be recorded: the failure lines do not fit the record",
            sha=head)
    record["failed"] = fitted
    try:
        _write_data_files(ctx.root, run, deposit)  # W5
    except (StoreCorrupt, StoreRefused, OSError) as exc:
        return _not_attempted(f"the sweep could not be recorded: {exc}", sha=head)
    _point("data")
    try:
        evidence_write(ctx.root, record, log=_log_of(measured))
    except (StoreRefused, StoreBusy) as exc:
        return _not_attempted(
            f"the sweep could not be recorded: {getattr(exc, 'code', 'refused')}: {exc}",
            sha=head)
    _point("recorded")
    answer = result(
        subject=subject,
        ok=True,
        passed=bool(measured.passed),
        sha=head,
        evidence=gatelib.record_path(ctx.root, subject, GATE, head),
        failures=measured.failures,  # the uncapped lines: capped once, here (C1-3)
        findings=findings,
        metrics=metrics,
    )
    _cut_reply(answer)  # sentence 6: the printed reply stays within RESULT_MAX
    return answer


def _wrapped(ctx, checks, run: str, head: str, subject: str):
    """Each judge wrapped (3.4): the sweep data validated against
    ``sweep-data`` and deposited for W5, the fixable keys that are no
    finding's dropped, the command's output kept beside this call's record.
    Answers the wrapped rows, the deposit, the fixable list and the loss
    list — one line for each output an ``OSError`` kept W4 from keeping; an
    exception out of a judge is the frame's crash, which leaves no data file
    (5.1 f)."""
    from . import treejob
    from .sweeps import unmeasured

    deposit: dict = {}
    fixable: list = []
    losses: list = []

    def wrap(check):
        base_judge = check.judge

        def judge(scope, ran):
            answer = base_judge(scope, ran)
            metrics = dict(answer.metrics)
            keys = {str(one.get("key", "")) for one in answer.findings}
            row_fixable = [str(one) for one in metrics.get("fixable") or []]
            row_fixable = [one for one in row_fixable if one in keys]
            data_record = {
                "sweep": check.name,
                "findings": list(answer.findings),
                "fixable": row_fixable,
                "run": run,
                "sha": head,
                "truncated": False,
            }
            if _validate_data(data_record):
                return unmeasured(scope, check.name, "returned an invalid finding",
                                  repro=_repro_of(scope))
            metrics["fixable"] = row_fixable
            try:
                _keep_output(scope, check.name, metrics, head, subject)  # W4
            except OSError as exc:  # 5.1 e: a lost output is loud, not quiet
                losses.append(f"{check.name}: {exc}")
            deposit[check.name] = data_record
            fixable.extend(row_fixable)
            return treejob.Outcome(failures=answer.failures, findings=answer.findings,
                                   flaky=answer.flaky, metrics=metrics)

        return treejob.Check(check.name, check.due, check.commands, judge,
                             fix_group=check.fix_group)

    return [wrap(check) for check in checks], deposit, fixable, losses


def _validate_data(record: dict) -> list:
    from ..schema import validate
    from ..state.store import _registry, schema_of

    return validate(record, schema_of("sweep-data"), _registry())


def _repro_of(scope) -> str:
    """The repro of an unmeasurable check: the sweep's own configuration,
    through the checks package's one repro builder."""
    from .checks import repro

    return repro("config", root=root_of(scope.root))


def _keep_output(scope, name: str, metrics: dict, head: str, subject: str) -> None:
    """W4: the output of the command named like the check, kept beside this
    call's record — under :func:`evidence_dir` for this call's own subject,
    so an ``--only`` call's output lands beside its ``sweep.<check>`` record
    (Q4, Q6) — as ``sweep.<sha12>.<check>.out``, the last
    :data:`vsdd.state.gate_evidence.LOG_CUT` bytes, as bytes. An ``OSError``
    rises: the wrapper answers it loudly (5.1 e, WR-gate-sweep-9)."""
    source = root_of(scope.root) / ".factory" / "local" / "tmp" / f"{scope.key}.{name}.out"
    if not source.is_file():
        return
    data = source.read_bytes()
    target = evidence_dir(scope.root, subject) / f"sweep.{head[:12]}.{name}.out"
    if len(data) > LOG_CUT:
        data = data[-LOG_CUT:]
    write_via_tmp(target, data)
    metrics["output"] = str(target)


def _log_of(measured) -> str:
    lines = [measured.log, "# outputs in .factory/local/tmp/"]
    return "\n".join(lines)


def _cut_reply(answer: dict) -> None:
    """Sentence 6 (WR-gate-sweep-2): the answer's findings cut from the end
    until the reply, weighed as the dispatcher prints it — ``json.dumps``
    with each non-ASCII character escaped, the failure lines and metrics
    aboard — is within :data:`RESULT_MAX`. The first finding always stays;
    ``metrics.findings_total`` counted them all. Findings down to one and
    the reply still over, the failure lines go through the one cutter
    (:func:`_cut_to_weight`, WR-gate-sweep-C1-2, WR-gate-sweep-C2-1): cut
    from the end, one ``and <n> more`` line counting what went, the record
    standing as the sweep wrote it (WR-gate-sweep-C1-4). The uncapped count
    is read off the lines themselves: a real line counts one, an earlier
    cap's count line its ``n`` (:func:`_more_of`). Where even one character
    and the count line cannot fit the limit either, the cutter answers
    ``None`` and the reply keeps its lines, the first line whole
    (fix-gate-sweep-C1-1)."""
    while len(answer["findings"]) > 1 and _printed_length(answer) > RESULT_MAX:
        answer["findings"].pop()
    if _printed_length(answer) <= RESULT_MAX or not answer["failures"]:
        return
    failures = answer["failures"]
    total = sum(_more_of(one) for one in failures)  # the uncapped count
    probe = dict(answer)

    def weigh(lines) -> int:
        probe["failures"] = list(lines)
        return _printed_length(probe)

    fitted = _cut_to_weight(failures, total, RESULT_MAX, weigh)
    if fitted is not None:
        answer["failures"] = fitted
    # None — even one character and the count line cannot fit: the reply
    # keeps its lines, the first line whole (fix-gate-sweep-C1-1).


def _cut_to_weight(lines: list, total: int, limit: int, weigh):
    """The one cutter of a list of lines to a weight (WR-gate-sweep-C1-2,
    WR-gate-sweep-C2-1): the record's ``failed`` lines and the reply's both
    come here, and neither caller holds a cutting loop of its own. Given
    the lines, the uncapped ``total`` they stand for, a byte ``limit`` and a
    function that weighs a candidate list as the whole it belongs to (the
    record, or the printed reply), it answers the largest ``k`` such that
    the first ``k`` lines — the last possibly shortened, never to nothing —
    followed by one ``and <total - k> more`` line, weigh at most the limit;
    no count line when nothing is hidden, and a line that is itself ``and
    <n> more`` from an earlier cap counts as its ``n`` when it goes
    (:func:`_more_of`). A line :func:`_count_of` reads is indivisible
    (fix-gate-sweep-C1-1): as the ``k``-th line it is tried whole only, it
    counts its ``n``, and it is never shortened — not at the floor either,
    which starts from the first line :func:`_count_of` does not read, and
    adds the count line only when something is hidden. Where even one
    character and the count line cannot fit the limit, it answers ``None``
    and the caller says so: the record answers ``the sweep could not be
    recorded: the failure lines do not fit the record``, and the reply keeps
    its lines, the first line whole. Nothing is left to show at all, the
    honest count line says the whole hidden."""
    shown = [str(one) for one in lines]
    if weigh(shown) <= limit:
        return shown
    # An earlier cap's count line peels off the end: its lines stay hidden,
    # and the fresh count line says the whole hidden again — nothing could
    # shorten it without lying.
    real = shown[:-1] if shown and _count_of(shown[-1]) is not None else shown
    for k in range(len(real), 0, -1):
        prefix, line = real[:k - 1], real[k - 1]
        indivisible = _count_of(line) is not None
        kept = sum(_more_of(one) for one in prefix) + (
            _more_of(line) if indivisible else 1)
        tail = [f"and {total - kept} more"] if total - kept > 0 else []
        if indivisible:  # tried whole only, never shortened
            if weigh(prefix + [line] + tail) <= limit:
                return prefix + [line] + tail
            continue
        low, high, best = 1, len(line), None  # one character at least: never empty
        while low <= high:
            mid = (low + high) // 2
            if weigh(prefix + [line[:mid]] + tail) <= limit:
                best, low = mid, mid + 1
            else:
                high = mid - 1
        if best is not None:
            return prefix + [line[:best]] + tail
    if not real:  # nothing to show: the honest count line says the whole hidden
        return [f"and {total} more"]
    floor_first = next((one for one in real if _count_of(one) is None), None)
    if floor_first is not None:
        candidate = [floor_first[:1]]
        if total - 1 > 0:  # nothing hidden, no count line
            candidate.append(f"and {total - 1} more")
    else:  # every line real holds is a count line: hide them all
        candidate = [f"and {total} more"]
    if weigh(candidate) <= limit:
        return candidate
    return None  # even one character and the count line cannot fit


def _count_of(line: str) -> int | None:
    """The ``n`` of a line that reads ``and <n> more``, else ``None`` — the
    reading :func:`_more_of` makes, strict about the digits: ASCII decimal
    only, the characters :func:`int` takes (fix-gate-sweep-C1-2); any other
    line is a real line."""
    text = str(line)
    if text.startswith("and ") and text.endswith(" more"):
        digits = text[4:-5]
        if digits.isascii() and digits.isdigit():
            return int(digits)
    return None


def _more_of(line: str) -> int:
    """The count a cut-counting line carries: ``and <n> more`` is ``n``, any
    other line is one — a real failure line may read ``and then some
    more``, and it counts as one."""
    count = _count_of(line)
    return count if count is not None else 1


def _printed_length(answer: dict) -> int:
    """The bytes of the printed reply, one line, as the dispatcher prints
    it: ``json.dumps`` with the default escaping — every non-ASCII
    character written as its ``\\u`` escape — plus the newline. Weighed
    here, not through a private of the dispatcher (WR-gate-sweep-C1-6)."""
    return len(json.dumps(answer).encode("utf-8")) + 1


def _fit_failed(record: dict, limit: int, total: int | None = None):
    """The ``failed`` lines of a record that fits ``limit`` bytes (5.1 e,
    WR-gate-sweep-3), through the one cutter (:func:`_cut_to_weight`,
    WR-gate-sweep-C1-2): lines cut from the end, the last shortened, one
    ``and <n> more`` line counting every line of the uncapped ``total`` the
    record does not show — the popped lines and the lines a cap had cut
    before are all hidden. The weight is the record's, as
    ``store.write_record`` encodes the compact ones. Answers ``None`` where
    even one character and the count line cannot fit the limit; ``_measured``
    answers the recording refusal then (fix-gate-sweep-C1-1)."""
    failed = [str(one) for one in record.get("failed") or ()]
    if total is None:
        total = len(failed)
    return _cut_to_weight(failed, total, limit,
                          lambda lines: _record_weight(record, lines))


def _record_weight(record: dict, failed: list) -> int:
    probe = dict(record)
    probe["failed"] = failed
    return len(json.dumps(probe, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))


def _cut_record(record: dict, limit: int) -> dict:
    """A data record whose findings fit ``limit`` bytes: cut from the end,
    ``truncated`` counting the cut, ``fixable`` keeping the keys of findings
    kept (3.3)."""
    findings = list(record.get("findings") or [])
    fixable = [str(one) for one in record.get("fixable") or []]
    truncated = 0
    while _data_weight(record, findings, fixable) > limit and findings:
        findings.pop()
        truncated += 1
        keys = {str(one.get("key", "")) for one in findings}
        fixable = [one for one in fixable if one in keys]
    cut = dict(record)
    cut["findings"] = findings
    cut["fixable"] = fixable
    cut["truncated"] = truncated
    return cut


def _data_weight(record: dict, findings: list, fixable: list) -> int:
    probe = dict(record)
    probe["findings"] = findings
    probe["fixable"] = fixable
    probe["truncated"] = 0
    return len(json.dumps(probe, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))


def _data_directory(project, run: str):
    """The run's data directory, proved: the segment from ``safe_segment``
    (5.3), directly under ``ED/data``."""
    directory = evidence_dir(project, GATE) / "data"
    return directory, directory / safe_segment(str(run))


def _unlink_data(root, run: str, names) -> None:
    """W0: the run's data files of the measured rows, unlinked before the
    sweep measures (5.2). Only a regular file of these names goes: a
    directory at the place and a foreign file stay (5.3)."""
    _base, directory = _data_directory(root, run)
    if directory.is_symlink() or not directory.is_dir():
        return
    for name in names:
        path = directory / f"{name}.json"
        if path.is_symlink() or not path.is_file():
            continue
        path.unlink()  # an OSError rises: the sweep answers it loudly (5.1 e)


def _write_data_files(root, run: str, deposit: dict) -> None:
    """W5: each measured check's sweep data, whole by rename, one file a
    check (D6)."""
    _base, directory = _data_directory(root, run)
    for name, record in deposit.items():
        write_record(directory / f"{name}.json", _cut_record(record, DATA_MAX),
                     cap=None, schema="sweep-data")


def _point(mark: str) -> None:
    """A kill point (5.2): a no-op the tests replace — ``"data"`` between the
    data files and the record, ``"recorded"`` between the record and the
    result."""


# ---------------------------------------------------------------------------
# Sweep data (3.3, Q6): what the maintain checkpoint reads.


def sweep_data(project, run: str) -> list:
    """Every check the run's latest sweep measured, in table order (Q6): one
    ``sweep-data`` record a check, read from ``ED/data/<run>/<check>.json``.
    A check that was skipped or that crashed has no entry. ``[]`` when there
    is none; :class:`StoreRefused` for an unsafe run id and
    :class:`StoreCorrupt` for a file that does not parse or fails the schema;
    nothing else."""
    _base, directory = _data_directory(project, run)  # the safe_segment proof
    out = []
    for name, _dotted in CHECKS:
        record = read_record(directory / f"{name}.json", "sweep-data")
        if record is not None:
            out.append(record)
    return out


def drop_run(project, run: str) -> None:
    """Remove the run's sweep data (Q6): each regular file named for a design
    check, then the directory by ``rmdir`` — anything else found in it stays,
    and then the directory stays. Absent: nothing. The records, logs and
    outputs beside them stay: the next sweep of that head replaces them
    (GS-6)."""
    _base, directory = _data_directory(project, run)
    if directory.is_symlink() or not directory.is_dir():
        return
    for path in sorted(directory.iterdir()):
        if path.stem in DESIGN_CHECKS and path.suffix == ".json" \
                and path.is_file() and not path.is_symlink():
            try:
                path.unlink()
            except OSError:
                pass  # the file stays, whole
    try:
        directory.rmdir()
    except OSError:
        pass  # a foreign file or directory remains: the directory stays


register_gate(GATE, measure)
