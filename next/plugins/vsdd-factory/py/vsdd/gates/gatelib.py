"""What the three story gates share (plan gates.md 3.1, D1, D3-D8, D17).

Not named ``gate_*``: the records' registry imports those by file name. Here
live the shapes (the result builder, the failure caps), the paths (the report
path, the evidence and tmp directories), the clean-worktree rule
(``dirty_files``, the one copy), the measure path the commands and the
registered functions both take, and the work bodies the job workers run.
"""

from __future__ import annotations

import hashlib
import os
import time
from pathlib import Path

from ..state import worktrees as _worktrees
from ..state.gate_evidence import evidence_dir, evidence_read, evidence_write, patch_id
from ..state.store import StoreRefused, locked, root_of, safe_segment, write_via_tmp
from ..state.worktrees import WorktreeError
from . import jobs
from .junit import JUnitError, file_from_classname, read_report

__all__ = ["STUB", "serve_own_run"]

#: The stub marker the test-writer puts on every stub it writes and the green
#: gate searches for in ``source``-class files (finding P3SEAM-16). Spliced
#: so this source file does not itself carry the marker.
STUB = "VSDD-" + "STUB"

FAILURES_MAX = 20
FAILURE_LENGTH = 400

_REPORT_PREFIX = "junit:"


# ---------------------------------------------------------------------------
# Shapes


def result(
    gate: str,
    subject: str,
    sha: str,
    *,
    passed: bool,
    failures,
    metrics=None,
    evidence_path: str = "",
    diff_patch: str = "",
    test_output: str = "",
    flaky=None,
    changed_files=None,
) -> dict:
    """A gate result: ``ok`` true, at least one failure line when not passed
    (D3), ``error`` equal to the first failure."""
    failures = capped_failures([one for one in failures if one])
    built = {
        "ok": True,
        "gate": gate,
        "subject": subject,
        "passed": bool(passed),
        "sha": sha,
        "evidence": evidence_path,
        "diff_patch": diff_patch,
        "test_output": test_output,
        "failures": failures,
        "flaky": list(flaky or []),
        "metrics": dict(metrics or {}),
    }
    if changed_files is not None:
        built["changed_files"] = list(changed_files)
    if not passed and failures:
        built["error"] = failures[0]
    return built


def not_attempted(gate: str, subject: str, reason: str, sha: str = "") -> dict:
    """The gate was not attempted: ``ok`` false, exit 1, one failure line."""
    return {
        "ok": False,
        "gate": gate,
        "subject": subject,
        "passed": False,
        "sha": sha,
        "evidence": "",
        "failures": capped_failures([reason]),
        "error": reason,
        "metrics": {},
    }


def normalize(gate: str, subject: str, sha: str, output: dict) -> dict:
    """A job-layer failure (limit, crash, lost twice) keeps the gate shape
    (D3): the job's ``error`` is copied into ``failures``. A pending object
    or an ordinary result passes as it stands."""
    if output.get("state") == "pending" or output.get("ok"):
        return output
    failures = list(output.get("failures") or ())
    error = str(output.get("error") or "the gate job failed")
    if not failures:
        failures = [error]
    return {
        "ok": False,
        "gate": output.get("gate", gate),
        "subject": output.get("subject", subject),
        "passed": False,
        "sha": output.get("sha") or sha,
        "evidence": "",
        "failures": capped_failures(failures),
        "error": failures[0],
        "metrics": dict(output.get("metrics") or {}),
    }


def capped_failures(lines) -> list[str]:
    """At most 20 lines of 400 characters; beyond that, one final
    ``and <n> more``."""
    lines = [str(one)[:FAILURE_LENGTH] for one in lines if one]
    if len(lines) > FAILURES_MAX - 1:
        more = len(lines) - (FAILURES_MAX - 1)
        lines = lines[: FAILURES_MAX - 1] + [f"and {more} more"]
    return lines


def record_path(project, subject: str, gate: str, sha: str) -> str:
    """The absolute path of that gate and commit's evidence record."""
    target = evidence_dir(project, subject) / f"{safe_segment(gate)}.{str(sha)[:12]}.json"
    return str(target if target.is_absolute() else os.path.abspath(target))


def absolute(path) -> str:
    return str(path if Path(path).is_absolute() else os.path.abspath(path))


# ---------------------------------------------------------------------------
# Configuration and the clean-worktree rule


def report_relative(config) -> str:
    """The JUnit report path inside the worktree, from ``commands.test_report``
    (``junit:<path>``); ``""`` when unset or not a ``junit:`` path."""
    raw = config.command("test_report")
    if not raw.startswith(_REPORT_PREFIX):
        return ""
    relative = raw[len(_REPORT_PREFIX):].strip()
    if not relative or os.path.isabs(relative) or ".." in Path(relative).parts:
        return ""
    return Path(relative).as_posix()


def dirty_files(tree, config) -> list[str]:
    """The worktree's uncommitted files (D5): ``git status --porcelain -z
    --untracked-files=all``, the JUnit report path excepted — it is the one
    untracked file a gate may write. The one copy; delivery's clean check
    calls it too. The records come from the one -z parser,
    ``vsdd.state.handoff.uncommitted_records`` (WR-team-handoff-13: one
    parser of the design's fact, its rename rule read on the flag's first
    column); the report rule and the sorted, de-duplicated view stay this
    function's."""
    from ..state.handoff import uncommitted_records

    report = report_relative(config) if config is not None else ""
    paths: list[str] = []
    for status, path in uncommitted_records(tree):
        if report and path == report and set(status) <= {"?", "!"}:
            continue  # an untracked (or ignored-marked) report file alone is not dirt
        if path:
            paths.append(path)
    return sorted(set(paths))


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def tracked_of_class(tree, config, wanted: str) -> list[str]:
    """Every tracked file of one product class in ``tree``, worktree-relative."""
    from .. import project as project_mod
    from ..state import gitrun

    out: list[str] = []
    for path in sorted({one for one in gitrun.git(tree, "ls-files", "-z").split("\0") if one}):
        if project_mod.path_class(Path(tree) / path, root=Path(tree), config=config) == wanted:
            out.append(path)
    return out


def frozen_set(tree, config, base: str, head: str) -> tuple[list[dict], list[str]]:
    """The files the diff from ``base`` to ``head`` adds or changes that are of
    class ``tests``, with the SHA-256 of each at ``head``; and the
    extension-less paths of every tracked ``tests``-class file, for the
    classname-to-file rule (VSA-12)."""
    from .. import project as project_mod
    from ..state import gitrun

    frozen: list[dict] = []
    names_raw = gitrun.git(tree, "diff", "--name-only", "-z", base, head)
    for path in sorted({one for one in names_raw.split("\0") if one}):
        absolute = Path(tree) / path
        if not absolute.is_file():
            continue
        if project_mod.path_class(absolute, root=Path(tree), config=config) == "tests":
            frozen.append({"file": path, "sha": sha256_of(absolute)})
    tests_files = tracked_of_class(tree, config, "tests")
    return frozen, tests_files


def stub_files(tree, config) -> list[str]:
    """Tracked ``source``-class files at the head that hold the stub marker
    (finding P3SEAM-16)."""
    found: list[str] = []
    for path in tracked_of_class(tree, config, "source"):
        try:
            text = (Path(tree) / path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if STUB in text:
            found.append(path)
    return found


# ---------------------------------------------------------------------------
# The measure path: taken by the commands and by the registered functions


class Refused(Exception):
    """The gate cannot be attempted; the message is the one failure line."""


def resolve_since(tree, since: str, head: str) -> str:
    """``--since`` resolved to a commit that is an ancestor of the head
    (D17); raises :class:`Refused` for anything else."""
    from ..state import gitrun

    if not since:
        return ""
    try:
        resolved = gitrun.git(tree, "rev-parse", "--verify", f"{since}^{{commit}}").strip()
    except gitrun.GitError as exc:
        raise Refused(f"--since {since!r} names no commit: {exc}") from exc
    if not _worktrees.is_ancestor(tree, resolved, head):
        raise Refused(f"--since {since[:12]} is not an ancestor of the head {head[:12]}")
    return resolved


def resolve_story(root, subject: str, run: str) -> dict:
    """``require_story`` plus the configuration, raising :class:`Refused` for
    anything a caller can cause. The configuration is the story's site's
    (D3, the widening's hub-gates): a story of a member measures in the
    member's view, under ``spec["repo"]``."""
    from ..hub import HubError
    from ..state import hub as SH
    from ..state.admission import AdmissionError, require_story

    try:
        spec = require_story(root, run, subject)
        site = SH.unit_site(root, "", subject)
    except (AdmissionError, WorktreeError, HubError) as exc:
        message = getattr(exc, "message", "") or str(exc)
        raise Refused(f"admission refused: {message}") from exc
    spec["story"] = subject
    spec["repo"] = site.name
    spec["config"] = site.config
    return spec


def _resolve_at(spec: dict, at: str, refreeze: bool, gate: str = "") -> str:
    """``--at`` resolved (the widening's D10): ``rev-parse --verify
    <at>^{commit}`` — a branch name or a tag resolves too, a commit id is
    expected — the base a strict ancestor of it, it an ancestor of the head.
    ``""`` (as built) without one, or at the head itself. Anything else is a
    refusal: not between the base and the head (R4), and never with
    ``--refreeze``."""
    from ..state import gitrun

    if not at:
        return ""
    if gate and gate != "red":
        # the review's finding 16 part 3: ``at`` reaches no gate it is not for
        raise Refused(f"--at restores a red record: the {gate} gate takes no --at")
    if refreeze:
        raise Refused(
            "--refreeze measures the head; --at restores a red record at an earlier "
            "commit: run them one at a time"
        )
    tree, base, head = spec["worktree"], spec["base"], spec["head"]
    try:
        resolved = gitrun.git(tree, "rev-parse", "--verify", f"{at}^{{commit}}").strip()
    except gitrun.GitError as exc:
        raise Refused(f"--at {at!r} names no commit: {exc}") from exc
    if resolved == head:
        return ""
    if (
        resolved == base
        or not _worktrees.is_ancestor(tree, base, resolved)
        or not _worktrees.is_ancestor(tree, resolved, head)
    ):
        raise Refused(
            f"--at {resolved[:12]} is not between the base {base[:12]} and "
            f"the head {head[:12]}"
        )
    return resolved


def _measure_at(root, subject: str, run: str, spec: dict, at: str, *, wait, retry,
                session_id) -> dict:
    """The red result at a recorded commit (the widening's 3.6): a passing
    record there returned unmeasured, else one job, keyed by the commit,
    whose work measures in a detached tree at it."""
    cached = evidence_read(root, subject, "red", at)
    if cached is not None and cached.get("passed"):
        return result(
            "red", subject, at, passed=True, failures=[],
            evidence_path=record_path(root, subject, "red", at),
        )
    job = jobs.JobSpec(
        command=f"gate red --at {at}",
        subject=subject,
        commit=at,
        work="vsdd.gates.gate_red:work_at",
        args={
            "gate": "red",
            "story": subject,
            "run": run,
            "head": at,
            "base": spec["base"],
            "cycle": spec["cycle"],
            "since": "",
            "refreeze": False,
            "at": at,
            "session": session_id or "",
        },
        error_shape={"gate": "red"},
        session_id=session_id,
    )
    if not retry:
        # The job re-attaches by key; the text names no command line, for the
        # registered-function caller has none with ``--at`` (WB-baseline-2,
        # the review's finding 16 part 1).
        retry = f"red at {at[:12]} re-attaches by key: rerun the registered red gate"
    try:
        outcome = jobs.attach(root, job, wait=wait, retry=retry)
    except ValueError as exc:  # a malformed spec: nothing written
        return not_attempted("red", subject, f"the gate job cannot start: {exc}", sha=at)
    if outcome.pending:
        return dict(outcome.output)
    output = serve_own_run(root, job, outcome.output, run, wait=wait, retry=retry)
    return normalize("red", subject, at, output)


def work_context_at(ctx) -> dict:
    """The worker's body for a red measure at a recorded commit (D10):
    ``_measured`` on the story's spec with the worktree and the head replaced
    by a detached tree at the commit, under the story's gate lock. A kill
    leaves ``.worktrees/_tmp-red-<key>`` behind, which
    :func:`worktrees.detached` removes before the next measure at that key."""
    args = ctx.args
    try:
        spec = resolve_story(ctx.root, args["story"], args["run"])
    except Refused as exc:
        return _with_run(args, not_attempted("red", args["story"], str(exc)))
    at = args["at"]
    with locked(ctx.root, f"gate-{args['story']}.lock", wait=max(ctx.remaining(), 0.0)):
        with _worktrees.detached(ctx.root, at, f"red-{ctx.key}",
                                 repo=str(spec.get("repo", ""))) as tmp:
            at_spec = dict(spec)
            at_spec["worktree"] = str(tmp)
            at_spec["head"] = at
            try:
                output = _measured(ctx, at_spec)
            except WorkFailed as exc:
                output = result(
                    "red", args["story"], at, passed=False,
                    failures=tuple(exc.args[0]), metrics=exc.metrics,
                )
            return _with_run(args, output)


def measure(
    project,
    subject: str,
    run: str,
    *,
    gate: str,
    wait: int | None = None,
    retry: str = "",
    refreeze: bool = False,
    since: str = "",
    at: str = "",
    session_id: str | None = None,
) -> dict:
    """The one path to a gate result (D1): resolve the story, refuse what a
    caller caused, return a cached record, attach to the gate's job. Taken by
    the command, by the registry function and by S3's second part; it never
    measures in the caller's process, and raises for nothing a caller causes."""
    root = root_of(project)
    spec: dict | None = None
    try:
        spec = resolve_story(root, subject, run)
        if gate == "red":
            from ..state.story_unit import kind_has_red_gate, story_kind

            if not kind_has_red_gate(story_kind(root, subject)):
                # D16: a red gate, or a re-freeze, for a story kind with none
                # fails out loud — measured-and-failed (ok true), no record.
                return result(
                    gate, subject, spec["head"], passed=False,
                    failures=[f"story kind {story_kind(root, subject) or '(none)'} "
                              "has no red gate"],
                )
        _require_report(spec["config"])
        since_full = resolve_since(spec["worktree"], since, spec["head"]) if since else ""
        at_full = _resolve_at(spec, at, refreeze, gate)
    except Refused as exc:
        # The story resolved: the head is named even on a refusal (plan
        # gates.md 3.1 — sha is "" only when the story could not be resolved).
        return not_attempted(gate, subject, str(exc), sha=spec["head"] if spec else "")
    if at_full:
        return _measure_at(root, subject, run, spec, at_full, wait=wait, retry=retry,
                           session_id=session_id)
    tree, head = spec["worktree"], spec["head"]
    dirty = dirty_files(tree, spec["config"])
    if dirty:
        return _dirty_result(gate, subject, head, dirty)
    cached = _cached(root, spec, gate, since_full=since_full)
    cached = _flag_cached(root, spec, gate, cached, since_full)
    if cached is not None:
        return cached
    command_words = _command_words(gate, refreeze=refreeze, since_full=since_full)
    job = jobs.JobSpec(
        command=command_words,
        subject=subject,
        commit=head,
        work={"red": "vsdd.gates.gate_red:work", "green": "vsdd.gates.gate_green:work"}[gate],
        args={
            "gate": gate,
            "story": subject,
            "run": run,
            "head": head,
            "base": spec["base"],
            "cycle": spec["cycle"],
            "since": since_full,
            "refreeze": bool(refreeze),
            "session": session_id or "",
        },
        error_shape={"gate": gate},
        session_id=session_id,
    )
    if not retry:
        retry = f"vsdd {command_words} --story {subject} --run {run}"
    try:
        outcome = jobs.attach(root, job, wait=wait, retry=retry)
    except ValueError as exc:  # a malformed spec: nothing written
        return not_attempted(gate, subject, f"the gate job cannot start: {exc}", sha=head)
    if outcome.pending:
        return dict(outcome.output)
    output = serve_own_run(root, job, outcome.output, run, wait=wait, retry=retry)
    return normalize(gate, subject, head, output)


def _require_report(config) -> str:
    if not config.command("test"):
        raise Refused("commands.test is not configured; the gate cannot measure")
    report = report_relative(config)
    if not report:
        raise Refused("commands.test_report must be junit:<path inside the worktree>")
    return report


def _dirty_result(gate: str, subject: str, head: str, dirty: list[str]) -> dict:
    lines = ["uncommitted changes: commit them, then run the gate again"] + sorted(dirty)
    return result(gate, subject, head, passed=False, failures=lines)


def _command_words(gate: str, *, refreeze: bool, since_full: str) -> str:
    words = f"gate {gate}"
    if gate == "red" and refreeze:
        words += " --refreeze"
    if gate == "green" and since_full:
        words += f" --since {since_full}"
    return words


def _cached(project, spec: dict, gate: str, *, since_full: str = "") -> dict | None:
    """The passing record for exactly this head (D4), never one found by
    patch id. Green writes the whole patch again on every call, and with
    ``--since`` the range patch too; the result's ``diff_patch`` is the range
    patch with ``--since``, the whole patch without it."""
    subject, head = spec["story"], spec["head"]
    record = evidence_read(project, subject, gate, head)
    if record is None or not record.get("passed"):
        return None
    diff_patch = ""
    test_output = ""
    changed_files: list[str] = []
    if gate == "green":
        from .diffpatch import write_patch

        if not (evidence_dir(project, subject) / f"green.{head[:12]}.xml").is_file():
            # D4: green's cached record also needs its report at this head;
            # a lost .xml is measured again.
            return None
        diff_patch = write_patch(project, subject, spec["base"], head, tree=spec["worktree"])
        if since_full:
            diff_patch = write_patch(
                project, subject, spec["base"], head, tree=spec["worktree"], since=since_full
            )
            from ..state.verdicts import changed_files as changed_files_of

            computed = changed_files_of(project, since_full, head)
            if computed is None:
                return None
            changed_files = computed
        test_output = absolute(evidence_dir(project, subject) / f"green.{head[:12]}.log")
    return result(
        gate,
        subject,
        head,
        passed=True,
        failures=[],
        evidence_path=record_path(project, subject, gate, head),
        diff_patch=diff_patch,
        test_output=test_output,
        flaky=record.get("flaky") or [],
        # changed_files is a green field (plan gates.md 3.1): a cached red
        # keeps the red shape, like the freshly measured result.
        changed_files=changed_files if gate == "green" else None,
    )


def serve_own_run(root, job: jobs.JobSpec, output: dict, run: str, *, wait, retry) -> dict:
    """A result made for another run is not served (D1, PL4-16): attach again,
    once, then strip the private ``run`` key either way. The one definition:
    the story gates and the wave gate both call it (C1-4)."""
    served = output
    if isinstance(served, dict) and served.get("run") and run and served["run"] != run:
        outcome = jobs.attach(root, job, wait=wait, retry=retry)
        served = outcome.output
    if isinstance(served, dict):
        served.pop("run", None)
    return served


# ---------------------------------------------------------------------------
# The work bodies


class WorkFailed(Exception):
    """Ends the work with a measured failure: ``ok`` true, ``passed`` false,
    no record written."""


def _failed(lines, metrics=None) -> WorkFailed:
    failure = WorkFailed(tuple(lines))
    failure.metrics = dict(metrics or {})
    return failure


def _not_ok(gate: str, subject: str, sha: str, reason: str) -> dict:
    """A measured-but-not-answerable outcome: ``ok`` false, exit 1."""
    return not_attempted(gate, subject, reason, sha=sha)


def work_context(ctx: jobs.JobContext) -> dict:
    """The worker's body (D1: the worker repeats the checks and measures),
    under the one-measurer lock of the story worktree (D6). A WorktreeError —
    a git failure, the sandbox wording included, ORDER rule 7 — and a
    :class:`StoreBusy` rise: the job layer's error line carries their
    message."""
    args = ctx.args
    try:
        spec = resolve_story(ctx.root, args["story"], args["run"])
    except Refused as exc:
        return _with_run(args, not_attempted(args["gate"], args["story"], str(exc)))
    with locked(ctx.root, f"gate-{args['story']}.lock", wait=max(ctx.remaining(), 0.0)):
        try:
            output = _measured(ctx, spec)
        except WorkFailed as exc:
            output = result(
                args["gate"], args["story"], spec["head"], passed=False,
                failures=tuple(exc.args[0]), metrics=exc.metrics,
            )
        return _with_run(args, output)


def _with_run(args: dict, output: dict) -> dict:
    """Carry the private ``run`` key in the worker's result (D1): the command
    and the registry function serve no result made for another run."""
    output = dict(output)
    if args.get("run"):
        output["run"] = args["run"]
    return output


def _measured(ctx: jobs.JobContext, spec: dict) -> dict:
    gate = ctx.args["gate"]
    tree, head = Path(spec["worktree"]), spec["head"]
    report_rel = _require_report(spec["config"])
    dirty = dirty_files(tree, spec["config"])
    if dirty:
        raise _failed(_dirty_result(gate, spec["story"], head, dirty)["failures"])
    cached = _cached(ctx.root, spec, gate, since_full=ctx.args.get("since", ""))
    cached = _flag_cached(ctx.root, spec, gate, cached, ctx.args.get("since", ""))
    if cached is not None:
        return cached
    started = time.monotonic()
    outputs: list[str] = []
    if gate == "red":
        if ctx.args.get("refreeze"):
            record, metrics = _refreeze(ctx, spec, report_rel, outputs)
            failures: list[str] = []
        else:
            record, metrics, failures = _red(ctx, spec, report_rel, outputs)
    else:
        record, metrics, failures = _green(ctx, spec, report_rel, outputs)
    metrics["seconds"] = round(time.monotonic() - started, 3)
    moved = _worktrees.head(tree)
    if moved != head:
        # After measuring, a head that moved is a failure with no record (D5).
        raise _failed(
            [f"the head moved while the gate ran ({moved[:12]}): run the gate again"],
            metrics,
        )
    log = "\n".join(outputs)
    extra: dict = {}
    baseline = metrics.pop("_baseline", "")
    if gate == "green":
        from .diffpatch import write_patch

        # D4: every call writes the whole base-to-head patch again, and with
        # --since the range patch too; the result's diff_patch is the range
        # patch with --since, the whole patch without it (D17, PL4-6). The
        # record itself always carries the whole patch (plan gates.md 3.3),
        # so it is written before the record is.
        record["diff_patch"] = write_patch(ctx.root, spec["story"], spec["base"], head, tree=tree)
    # ORCH-1730, ruling (T1): the bound of ``checks`` is decided here, where
    # the record is whole, against the store's own measure: while the store
    # refuses the whole record with ``over_cap``, the map gives way — the
    # named entries of the longest ``new`` list first (the count line
    # rewritten, as today), then every ``new`` list, each row keeping
    # ``passed`` and ``exit``, then the map itself. Nothing else of the
    # record moves to make room, and a record that is over the cap without
    # ``checks`` is answered below in the base's words. Another refusal code
    # is answered as it is: nothing is shed for it (the record reached the
    # writer whole).
    while True:
        try:
            evidence_write(ctx.root, record, log=log, report=tree / report_rel)
            break
        except StoreRefused as exc:
            if exc.code == "over_cap" and gate == "green" and _shed_checks(record):
                continue
            if exc.code == "over_cap" and gate == "red":
                raise _failed(
                    [f"the red record is over its cap ({len(record['tests'])} new tests): "
                     "split the story"],
                    metrics,
                ) from exc
            raise _failed([f"the evidence record was refused: {exc.code}: {exc}"], metrics) from exc
    _commit_made_event(ctx, spec)
    if gate == "green":
        extra["diff_patch"] = record["diff_patch"]
        extra["changed_files"] = []
        if ctx.args.get("since"):
            from .diffpatch import write_patch

            extra["diff_patch"] = write_patch(
                ctx.root, spec["story"], spec["base"], head, tree=tree,
                since=ctx.args["since"],
            )
            from ..state.verdicts import changed_files as changed_files_of

            computed = changed_files_of(ctx.root, ctx.args["since"], head)
            if computed is None:
                return _not_ok(gate, spec["story"], head,
                               f"the files changed since {ctx.args['since'][:12]} "
                               "cannot be listed")
            extra["changed_files"] = computed
        extra["test_output"] = absolute(
            evidence_dir(ctx.root, spec["story"]) / f"green.{head[:12]}.log"
        )
        if baseline and not record.get("passed"):
            failures.append("the cycle has a baseline, and the comparison is not built: "
                            "every failure counts")
    if gate == "green" and not record.get("passed"):
        # HC-4 (D10, H9): the story's hand commits beside the failure —
        # information, never a second failure of its own.
        failures = _hand_beside(ctx.root, spec, failures)
    built = result(
        gate,
        spec["story"],
        head,
        passed=bool(record.get("passed")),
        failures=failures,
        metrics=metrics,
        evidence_path=record_path(ctx.root, spec["story"], gate, head),
        flaky=record.get("flaky") or [],
    )
    built.update(extra)
    return built


def _hand_beside(root, spec: dict, failures) -> list:
    """The story's hand commits beside a failed green result (3.8, HC-4):
    ``HC.failure_line``'s one line, placed second, so ``error`` stays the
    gate's first failure and the list stays inside the cap of 20. An empty
    line — no hand commit the closure records and the head holds — leaves
    the failures as they were; the result's ``passed``, ``metrics`` and
    record are untouched, and a gate that passed gains nothing."""
    from ..state.handcommits import failure_line

    line = failure_line(root, spec["cycle"], spec["story"], spec["head"])
    if not line:
        return failures
    return failures[:1] + [line] + failures[1:]


def _commit_made_event(ctx, spec: dict) -> None:
    """The ``commit.made`` event (finding ORCH-106): a story gate that has
    measured writes it here, where its record stands written. Once for a head
    of a story: the log is read first, and a second gate, a re-freeze or a
    re-run that measures the same head of the same story writes no second
    event, so the count of the events is the count of the commits the gates
    measured. The four extras of [[table:event-types]]: the head measured
    (never the base), the story's branch as its specification holds it, the
    story, and no url — a gate knows no page of a commit; a host's link is
    delivery's to write. The read is the log's own reader (OBS-2): a torn
    line is skipped, a byte that is not UTF-8 is replaced, a day file that
    cannot be read answers empty, and it never raises. The edge catches
    whatever still rises, of any class: the record stands written before the
    helper runs, and a failure of the log never changes the gate's answer
    or its exit. The helper adds no git call."""
    from ..events import TERMINAL_SESSION, EventLog, events_dir_for

    story, head = spec["story"], spec["head"]
    try:
        session = str(ctx.args.get("session", "") or "") or TERMINAL_SESSION
        log = EventLog(events_dir_for(ctx.root), session)
        for day in log.days():
            for event in log.read(day):
                if (event.get("type") == "commit.made"
                        and event.get("story") == story
                        and event.get("head") == head):
                    return  # once for a head of a story
        log.log(
            "commit.made", head=head, branch=spec["branch"], story=story, url=""
        )
    except Exception:
        pass  # the record stands written; an event failure never stops the gate


def _run_command(ctx, name: str, command: str, cwd: Path) -> str:
    """One configured command inside the job; its output lands in
    ``.factory/local/tmp/<job key>.<name>.out`` (D6) and is returned."""
    output = ctx.root / ".factory" / "local" / "tmp" / f"{ctx.key}.{name}.out"
    ctx.run(command, cwd=cwd, output=output)
    try:
        return output.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _head_report(ctx, spec: dict, report_rel: str, outputs: list[str]):
    """Delete the report, run the test command, read it (D7: never an old
    report). Raises :class:`WorkFailed` when no readable report is there."""
    report = Path(spec["worktree"]) / report_rel
    try:
        report.unlink()
    except FileNotFoundError:
        pass
    outputs.append(_run_command(ctx, "test", spec["config"].command("test"), spec["worktree"]))
    try:
        return read_report(report)
    except JUnitError as exc:
        raise _failed(
            [f"the test command wrote no JUnit report at {report_rel} ({exc})"]) from None


def _base_cases(ctx, spec: dict, report_rel: str, outputs: list[str]) -> dict:
    """The base set: the test command's report at the base commit, kept as
    ``evidence_dir(project, "_base")/<base12>.xml`` and so measured once (D7).
    No report at the base means an empty base set and nothing kept. A kept
    report that does not parse (a kill mid-write, two stories cut from one
    base measured at once) is deleted and the base measured again — never
    read as an empty set."""
    base = spec["base"]
    directory = evidence_dir(ctx.root, "_base")
    kept = directory / f"{base[:12]}.xml"
    if kept.is_file():
        try:
            cases = read_report(kept)
        except JUnitError:
            try:
                kept.unlink()
            except OSError:
                pass
        else:
            outputs.append(f"# base report reused from local/evidence/_base/{base[:12]}.xml")
            return cases
    name = f"base-{ctx.key}"  # D6: the base report runs in _tmp-base-<job key>
    with _worktrees.detached(ctx.root, base, name,
                             repo=str(spec.get("repo", ""))) as tmp:
        report = Path(tmp) / report_rel
        try:
            report.unlink()
        except FileNotFoundError:
            pass
        outputs.append(_run_command(ctx, "base", spec["config"].command("test"), Path(tmp)))
        if not report.is_file():
            outputs.append("# no report at the base; the base set is empty")
            return {}
        directory.mkdir(parents=True, exist_ok=True)
        _retain_old_base_reports(directory)
        write_via_tmp(kept, report.read_bytes())
        return _read_or_empty(kept)


def _read_or_empty(path) -> dict:
    """The report just measured at the base; unusable bytes are an empty set
    (D7: no usable report at the base, nothing kept)."""
    try:
        return read_report(path)
    except JUnitError:
        return {}


def _retain_old_base_reports(directory) -> None:
    """Base reports older than ``state.retain_runs_days`` are deleted when a
    new one is written (D7). The job's own configuration is read; anything
    unreadable falls back to the default of 30 days, out loud in neither
    direction."""
    from ..config import ConfigError, load

    root = directory.parent.parent.parent.parent  # evidence/_base sits four under the project
    try:
        config = load(root / ".factory" / "factory.toml")
        days = int(config.get("state", "retain_runs_days"))
    except ConfigError:
        days = 30
    deadline = time.time() - days * 86400
    for path in directory.glob("*.xml"):
        try:
            if path.stat().st_mtime < deadline:
                path.unlink()
        except OSError:
            continue


# ----------------------------------------------------------------- red -----


def _red(ctx, spec: dict, report_rel: str, outputs: list[str]):
    """The red rule (D9): new tests that fail on assertions and not on build
    errors, at least half of the non-exempt ones. A passing measurement
    freezes the new tests; a failing one is recorded with no frozen set."""
    tree, base, head = Path(spec["worktree"]), spec["base"], spec["head"]
    config = spec["config"]
    head_cases = _head_report(ctx, spec, report_rel, outputs)
    # The base report's cases in the report's own order: the gone tests a
    # holder's excuse does not cover are named in it (ORCH-727).
    base_report = _base_cases(ctx, spec, report_rel, outputs)
    base_identities = set(base_report)
    frozen, tests_files = frozen_set(tree, config, base, head)

    counted = _new_cases(tree, config, head_cases, base_identities, tests_files)
    flags = _flag_gate(ctx, spec, report_rel, outputs)
    if flags is not None:
        early = flags.red(head_cases, base_identities, counted, frozen, tests_files)
        if early is not None:
            return early
        counted = flags.counted
    metrics = {"new": len(counted), "red": 0, "exempt": 0, "base_tests": len(base_identities),
               "no_file": sum(1 for _, file in counted if not file), "seconds": 0.0}
    red = [case for case, _ in counted if case.red]
    harness = [(case, _) for case, _ in counted if case.harness_error]
    exempt = sum(1 for case, _ in counted if case.exempt)
    non_exempt = sum(1 for case, _ in counted if not case.exempt)
    metrics["red"] = len(red)
    metrics["exempt"] = exempt
    failures: list[str] = []
    # A new test the report holds as skipped cannot be judged: it is a
    # failure of its own, exempt or not (a green-by-design test that passes
    # is not skipped), beside the half rule and the one-red rule.
    for case, _ in counted:
        if case.skipped:
            failures.append(
                f"new test is skipped: {case.identity}: "
                "it cannot be judged; make it run or take it out"
            )
    metrics["skipped"] = sum(1 for case, _ in counted if case.skipped)
    # Red by removal (ORCH-538), beside the skipped new test's failure above:
    # the tests step adds a stub, it does not take the story's base apart.
    # Two clauses, appended here so a failing measurement freezes nothing.
    # Source: one failure line a file of class `source` in the diff from the
    # base, read as flags/scanner.py reads a diff (plan D11): the names and
    # statuses from one `--name-status -z` pass that refuses output outside
    # its grammar, each file's hunks from its own patch (`--no-color
    # --no-ext-diff --text --no-textconv`, no context lines asked, no
    # rename detection, the pathspec read literally whatever the person's
    # pathspec settings: the four settings of gitrun.LITERAL_PATHSPECS ride
    # the call's env, and the name is never spelled `:(literal)`, which an
    # inherited GIT_LITERAL_PATHSPECS blinds), the lines
    # of a hunk counted out by the counts of its `@@` header, the bytes
    # split on b"\n" alone. A hunk of the reading is a run of changed lines:
    # a context line the person's git prints anyway (GIT_DIFF_OPTS,
    # diff.interHunkContext), and a blank context line printed bare
    # (diff.suppressBlankEmpty), ends the run and never stands on both
    # sides, so no setting can fuse two runs into one hunk. A hunk takes text out
    # when the text it removes, blank lines aside, does not stand, character
    # for character and in order, in the text the same hunk adds -- a line
    # that only gains text is a stub's (a name in an import list, a
    # parameter in a signature), and a deleted line, a replaced body, a
    # reworded line and a deleted file are removals. A carriage return at a
    # line's end is set aside on both sides: the text of a line is what
    # stands before its line end, `\r\n` or `\n`; a carriage return inside a
    # line stays text. Gone test: an identity of the base report the head no
    # longer holds; a flag story's moved test is held, read with the flags
    # package's own reading of a moved name. The holder is the file that
    # held the test at the base, read out of the base tree's own files as
    # the gate reads a head case's file; where the classname rule finds
    # several files, the holder is one of them and counts as changed when
    # any of them is in the step's diff. A holder the step changed or
    # deleted excuses its gone tests only up to the number of red, counted,
    # non-exempt new tests of the step in it (ORCH-727, one for one): a fix
    # story's regression test takes the base test's place in its own file,
    # and the gone tests beyond that number are named; the excuse is
    # counted per file and spent once, whatever the candidate sets
    # (ORCH-1507). Where the holder is one of several files, a red, counted,
    # non-exempt new test of no file -- two files and more answer its
    # classname, read against the base tree's own files -- whose classname
    # answers the same several files is spent on a gone test of those
    # candidates before a red new test told in one of those files
    # (ORCH-1734), and only within what the base counted: no more gone
    # tests of those candidates are excused than red, counted, non-exempt
    # new tests are told in those files. What stays refused under a report
    # with no file names: a replaced test of a file whose classname a
    # like-named file also answers, where no red new test is told in either
    # file -- a person answers it with a report that carries file
    # attributes. A holder the step did not change excuses its gone tests
    # one for one, up to the number of new identities the head's report
    # holds in it, spent in the base report's order (ORCH-1478; a
    # run-dependent name the shape of it: one identity gone, one new,
    # ORCH-728), and when the head's report holds the holder's module as
    # not imported -- the import break, the loader's failed-import case of
    # that module, read whole (ORCH-1479); an erroring test of the holder's
    # own file, the holder's other tests having run, is no build error of
    # the module (ORCH-1540). Otherwise the gone test is named. A base
    # identity the
    # head's report holds as skipped, when the base's report did not, is
    # named `red by removal: <identity>: a test of the story's base is
    # skipped`. The removal lines come after the build or harness errors,
    # the half rule and `no red test`: a head that did not build says so
    # first.
    import re

    from .. import project as project_mod
    from ..state import gitrun

    def _stands_in(needle: str, hay: str) -> bool:
        found = 0
        for character in hay:
            if found < len(needle) and character == needle[found]:
                found += 1
        return found == len(needle)

    def _classname_candidates(classname: str, files: list[str]) -> list[str]:
        # junit.file_from_classname's walk (VSA-12) giving the matches it
        # found: its one answer as a one-element list; the several matches
        # that named no file are the candidates the holder is one of.
        first = file_from_classname(classname, files)
        if first:
            return [first]
        path = classname.replace("::", "/").replace(".", "/")
        parts = path.split("/")
        for cut in range(len(parts), 0, -1):
            prefix = "/".join(parts[:cut])
            matches = [
                one for one in files
                if Path(one).with_suffix("").as_posix() == prefix
                or Path(one).with_suffix("").as_posix().endswith("/" + prefix)
            ]
            if matches:
                return matches
        return []

    def _error_of_module(case, candidates: list[str]) -> bool:
        # The build-error excuse is the import break's and nothing wider
        # (ORCH-1540): the head's report holds the holder's module as not
        # imported -- the loader's `unittest.loader._FailedTest.<module>`
        # case, an error of a type no not-implemented stub raises -- and
        # not where one test of the holder errors while others of it ran.
        # The module is read whole (ORCH-1479): the case's own file where
        # the report gives one, else the text after the prefix, compared
        # for equality with the holder's dotted path, never a bare tail (a
        # module whose dotted path merely ends as the holder's is another
        # module's).
        if case.harness_error and not case.classname:
            # pytest's collection-error case of the same import break: the
            # classname empty, the module read whole as the case's name, an
            # error of no type. The name is compared for equality with the
            # holder's dotted path, never by a tail, and the case's own
            # file where the report gives one names the holder too.
            if _file_of(case, tree, tests_files) in candidates:
                return True
            module = case.name
            return any(module == Path(one).with_suffix("").as_posix().replace("/", ".")
                       for one in candidates)
        if not case.harness_error:
            return False
        prefix = "unittest.loader._FailedTest."
        dotted = case.identity.replace("::", ".")
        if not dotted.startswith(prefix):
            return False
        if _file_of(case, tree, tests_files) in candidates:
            return True
        module = dotted[len(prefix):]
        return any(module == Path(one).with_suffix("").as_posix().replace("/", ".")
                   for one in candidates)

    move_key = flags.scope.k if flags is not None else ""
    if move_key:
        from ..flags.story_checks import tokens as flag_tokens
    records = gitrun.git_bytes(
        tree, "diff", "--name-status", "-z", "--no-renames", base, head
    ).split(b"\0")
    per_file: dict = {}
    changed_paths: set[str] = set()  # every file the step's diff names, any status
    index = 0
    while index < len(records):
        status = records[index]
        index += 1
        if not status:
            continue
        if index >= len(records):
            raise gitrun.GitError(
                "name-status records outside the grammar: "
                f"the status {status!r} has no name record", 0, "")
        # The name comes from the -z record, never from a patch header: a
        # header is quoted, padded and prefixed as the person's git pleases.
        name = os.fsdecode(records[index])
        index += 1
        if not name:
            raise gitrun.GitError(
                "name-status records outside the grammar: "
                f"the status {status!r} carries no name", 0, "")
        changed_paths.add(name)
        if project_mod.path_class(
                tree / name, root=tree, config=config) != "source":
            continue
        patch = gitrun.git_bytes(
            tree, "diff", "--no-color", "--no-ext-diff", "--no-renames", "--text",
            "--no-textconv", "-U0", "--inter-hunk-context=0", base, head,
            "--", name, env=gitrun.LITERAL_PATHSPECS)
        pairs: list = []  # one (base line, taken, added) per run of changes
        taken: list[str] = []
        added: list[str] = []
        old_left = new_left = 0
        next_old = 0  # the base line the hunk's next taken line sits at
        for raw in patch.split(b"\n"):  # b"\n" only: a form feed is text
            if old_left == 0 == new_left:
                hunk = re.match(
                    rb"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", raw)
                if hunk is None:
                    continue
                old_left = int(hunk.group(2)) if hunk.group(2) is not None else 1
                new_left = int(hunk.group(4)) if hunk.group(4) is not None else 1
                next_old = int(hunk.group(1))  # ORCH-740: the hunk's base line
                taken, added = [], []
                pairs.append((next_old, taken, added))
            else:
                mark, text = raw[:1], raw[1:].decode("utf-8", "surrogateescape")
                if text.endswith("\r"):
                    text = text[:-1]  # a line end is \r\n or \n, never text
                if mark == b"-":
                    taken.append(text)
                    old_left -= 1
                    next_old += 1
                elif mark == b"+":
                    added.append(text)
                    new_left -= 1
                elif raw == b"" or mark == b" ":
                    # A context line ends the run (fix-red-by-removal-C2-1):
                    # a blank context line printed bare --
                    # diff.suppressBlankEmpty=true -- reads as one, and a
                    # context line never stands on both sides, so no context
                    # setting -- GIT_DIFF_OPTS, diff.interHunkContext, a
                    # dropped -U0 -- can fuse two runs into one hunk of the
                    # reading. The line's own base line is stepped past
                    # before the pair of the run after it starts
                    # (co-final-product-237-C1-1): the lines a run takes are
                    # counted from the base line after the context's.
                    old_left -= 1
                    new_left -= 1
                    next_old += 1
                    taken, added = [], []
                    pairs.append((next_old, taken, added))
                # else b"\\": "No newline at end of file", neither side's line
        per_file[name] = pairs
    removals: list[str] = []
    took: dict = {}  # ORCH-740: the base lines, blanks aside, the removing hunks took out
    for changed, pairs in per_file.items():
        for start, taken, added in pairs:
            take = "".join(one for one in taken if one.strip())
            give = "".join(one for one in added if one.strip())
            if take and not _stands_in(take, give):
                if changed not in removals:
                    removals.append(changed)
                took.setdefault(changed, []).extend(
                    start + offset
                    for offset, one in enumerate(taken) if one.strip())
    gone: list[str] = []
    skipped_base: list[str] = []  # ORCH-728: base tests the head holds skipped
    # The tests-class files of the base tree: the file that held a base test
    # is read as the gate reads a head case's file, against the base tree's
    # own files. The base cases come from the kept report of D7, read again
    # here and never measured again: an unreadable one leaves every holder
    # untold and the gone identities unnamed.
    base_cases: dict = {}
    if base_identities:
        try:
            base_cases = read_report(
                evidence_dir(ctx.root, "_base") / f"{base[:12]}.xml")
        except JUnitError:
            base_cases = {}
    base_tests_files = [
        one for one in gitrun.git(
            tree, "ls-tree", "-r", "--name-only", "-z", base).split("\0")
        if one and project_mod.path_class(
            tree / one, root=tree, config=config) == "tests"
    ]
    # ORCH-727 and ORCH-1478, one for one in both legs of the removal rule:
    # every gone test of a holder is excused by one new test of its own and
    # by no test that already excuses another, in a holder the step changed
    # and in one it did not, whatever the candidate sets (ORCH-1507). The
    # stock is counted per file and the spent excuses beside it; a gone
    # test takes its excuse from the first of its candidates that still has
    # one, and the gone tests are walked and spent in the base report's
    # order. One place: the green gate's round lifts the whole of it
    # (ORCH-1498). The stock of a holder the step changed is the red,
    # counted, non-exempt new tests of the step in it; the stock of a
    # holder it did not change is the new identities the head's report
    # holds in it, keyed by the file the report tells -- a new test of no
    # file (two candidates answer its classname, the reviewer's O3) stands
    # in no holder.
    red_in_file: dict = {}
    for case, place in counted:
        if case.red and not case.exempt:
            red_in_file[place] = red_in_file.get(place, 0) + 1
    new_in_file: dict = {}
    for case, place in counted:
        new_in_file[place] = new_in_file.get(place, 0) + 1
    # ORCH-1734: the red, counted, non-exempt new tests the report tells
    # with no file -- two files and more answer their classname -- by the
    # several files the classname rule gives them, read against the base
    # tree's own files, as a gone test's holder is read; the ones already
    # spent; and, per several set of candidates, the gone tests of it
    # already excused, the bound of what the base counted for the set.
    fileless_by_key: dict = {}
    for case, place in counted:
        if place or not case.red or case.exempt:
            continue
        own = _classname_candidates(case.classname, base_tests_files)
        if len(own) > 1:
            fileless_by_key.setdefault(tuple(sorted(own)), []).append(
                case.identity)
    spent_fileless: set = set()
    taken_by_tuple: dict = {}
    spent: dict = {}

    def spare(candidates: list[str], stock_in_file: dict) -> bool:
        # The leg of a holder the step changed (the stock is the red one)
        # spends a red, counted, non-exempt new test of no file whose
        # classname answers the same several candidates BEFORE a red new
        # test told in one of those files (ORCH-1734), and only within what
        # the base counted: no more gone tests of those candidates are
        # excused -- by the test of no file or by a told test -- than red,
        # counted, non-exempt new tests are told in those files by the
        # report's file or by the classname rule's one answer. A new test of
        # no file stands in no holder of the other leg and in no holder the
        # step did not change.
        #
        # Two loosenings of this branch pass a step that takes a delivered
        # test out, and each is held by a world of like-named files nested
        # inside each other (ORCH-1953), in
        # tests/unit/test_fix_red_by_removal.py. Matching the two candidate
        # sets loosely -- a subset, a file in common, the first file alone,
        # their number, case-folded -- spends a test of no file of other
        # candidates for the gone test, and a deleted test passes with no
        # test of its own in its place
        # (test_a_test_of_no_file_is_spent_for_its_own_candidates_alone,
        # test_a_test_of_no_file_of_another_pair_excuses_nothing,
        # test_candidates_that_differ_by_case_alone_are_other_candidates).
        # Opening the branch for the unchanged leg: a red test of no file
        # that a new tests file plants excuses the test that file took out
        # at import (test_the_unchanged_leg_spends_no_test_of_no_file). A
        # third loosening moves no answer: opening the branch for a gone
        # test of one candidate, since the file-less stock holds no one-file
        # key, so the branch spends the told stock exactly as the loop below
        # spends it and its extra bookkeeping is read by nobody.
        several = tuple(sorted(candidates)) if len(candidates) > 1 else ()
        if several and stock_in_file is red_in_file:
            if taken_by_tuple.get(several, 0) >= sum(
                    stock_in_file.get(one, 0) for one in candidates):
                return False
            for key_id in fileless_by_key.get(several, ()):
                if key_id not in spent_fileless:
                    spent_fileless.add(key_id)
                    taken_by_tuple[several] = taken_by_tuple.get(several, 0) + 1
                    return True
            for one in candidates:
                if stock_in_file.get(one, 0) - spent.get(one, 0) > 0:
                    spent[one] = spent.get(one, 0) + 1
                    taken_by_tuple[several] = taken_by_tuple.get(several, 0) + 1
                    return True
            return False
        for one in candidates:
            if stock_in_file.get(one, 0) - spent.get(one, 0) > 0:
                spent[one] = spent.get(one, 0) + 1
                return True
        return False
    for identity in base_report:
        head_case = head_cases.get(identity)
        if head_case is not None:
            # The test still runs; the tests step disabled it in place when
            # the head's report holds it skipped and the base's did not
            # (ORCH-728): a delivered test switched off is a removal, said
            # in its own words.
            if head_case.skipped and not base_report[identity].skipped:
                skipped_base.append(identity)
            continue
        if move_key:
            found = flag_tokens(identity, move_key)
            if found.moved:
                if found.own in head_cases:  # come back under its own name
                    continue
            elif any((other_tokens := flag_tokens(other, move_key)).moved
                     and other_tokens.own == identity
                     for other in head_cases):
                continue  # the head holds it under the moved token
        # The holder is the file that held the test at the base, read out of
        # the base tree's own files (the base report is measured in a
        # detached worktree of the base, never under the story's worktree,
        # so an absolute `file` attribute of a base case is read against the
        # base tree's own files): the one base test file the absolute path
        # ends with, else the classname rule; a relative attribute stays as
        # _file_of reads it. Where the classname rule finds several files,
        # the holder is one of them (ORCH-728): changed when any of them is
        # in the step's diff. A base case whose file cannot be told names
        # no removal.
        base_case = base_cases.get(identity)
        candidates: list[str] = []
        if base_case is not None:
            raw = base_case.file_attr or ""
            if raw and Path(raw).is_absolute():
                ends = [one for one in base_tests_files
                        if raw.endswith("/" + one)]
                candidates = ([ends[0]] if len(ends) == 1
                              else _classname_candidates(
                                  base_case.classname, base_tests_files))
            else:
                told = _file_of(base_case, tree, base_tests_files)
                candidates = [told] if told else _classname_candidates(
                    base_case.classname, base_tests_files)
        if not candidates:
            continue
        if any(one in changed_paths for one in candidates):
            # The holder changed: a base test replaced in its own file by a
            # red new test of the step is not gone (ORCH-628), one for one
            # (ORCH-727); the gone tests beyond that count are named.
            if spare(candidates, red_in_file):
                continue
            gone.append(identity)
            continue
        # The step did not change the holder (ORCH-728): still named, unless
        # the head's report holds the holder's module as not imported (the
        # import break: _error_of_module, the loader's failed-import case of
        # that module, read whole), or a new identity stands in it and one
        # is still unspent -- one for one here too, spent in the base
        # report's order (ORCH-1478, way (A)).
        # An error case the base's report already holds as a build or
        # harness error excuses no holder (co-final-product-301-C2-2): a
        # module that did not import at the base held no test that ran at
        # the base, so it explains no gone test.
        if any(_error_of_module(case, candidates)
               for case in head_cases.values()
               if not (case.identity in base_report
                       and base_report[case.identity].harness_error)):
            continue
        if spare(candidates, new_in_file):
            continue
        gone.append(identity)
    metrics["removed"] = len(removals) + len(gone) + len(skipped_base)
    # ORCH-740: the removal line names, directly after its first clause and
    # before the instruction, who wrote the lines taken out -- so the cap of
    # 400 characters cuts the instruction and never a name -- and no step
    # searches the history for the delivering story.
    from . import delivered as delivered_mod
    removal_lines = [
        f"red by removal: {place}: the tests step took out what the story's "
        f"base holds{delivered_mod.wrote(ctx.root, tree, base, place, took.get(place, ()))}"
        "; a stub adds and takes nothing out; a story whose new tests all "
        "pass on its base is delivered already: return blocked, kind "
        "conflict, saying which behaviour stands on the base; do not "
        "search the history for its story"
        for place in sorted(removals)
    ] + [
        f"red by removal: {identity}: a test of the story's base is gone; "
        "a wrong test of the base is the test-defects step's, after the "
        "first freeze"
        for identity in gone
    ] + [
        f"red by removal: {identity}: a test of the story's base is skipped"
        for identity in skipped_base
    ]
    if not counted:
        failures.append("no new tests")
    failures.extend(
        f"build or harness error in {case.identity}: "
        f"{case.error_types[0] if case.error_types else 'unknown'}"
        for case, _ in harness
    )
    # The half rule over the non-exempt tests alone (D9): a red exempt
    # test does not make a non-exempt passing test acceptable.
    red_non_exempt = sum(1 for case, _ in counted if case.red and not case.exempt)
    if red_non_exempt * 2 < non_exempt:
        failures.append(f"fewer than half of the non-exempt new tests are red "
                        f"({red_non_exempt} of {non_exempt})")
    if counted and not red:
        failures.append("no red test")
    # The removal lines come last (ORCH-627): a head that did not build says
    # so before anything of a removal.
    failures.extend(removal_lines)
    if flags is not None:
        failures.extend(flags.failures)
    record = {
        "gate": "red",
        "subject": spec["story"],
        "sha": head,
        "passed": not failures,
        "patch_id": patch_id(tree, base, head),
    }
    if not failures:
        record["frozen"] = frozen
        record["tests"] = [case.identity for case, _ in counted]
        record["criteria"] = _criteria_map(counted)
    if flags is not None:
        flags.stamp(record, metrics)
    return record, metrics, failures


def _refreeze(ctx, spec: dict, report_rel: str, outputs: list[str]):
    """The re-freeze (D10): the frozen set computed afresh from the base to
    the head; a file the earlier record froze that is gone is a refusal, and
    a refused re-freeze writes no record, so the earlier one stands. With no
    file changed or added the record is written at the head with the earlier
    tests and criteria, and the suite does not run. Otherwise the suite runs
    once: each earlier identity must still exist and either pass or fail on
    an assertion (a skipped changed test fails), and each new test in a
    changed or unknown file must pass or be red in D9's sense."""
    from ..state.gate_evidence import evidence

    root, tree = ctx.root, Path(spec["worktree"])
    base, head, story = spec["base"], spec["head"], spec["story"]
    red = evidence(root, "red", story)
    if red is None:
        raise _failed(["no red record"], {"changed": 0, "seconds": 0.0})
    frozen, tests_files = frozen_set(tree, spec["config"], base, head)
    fresh = {entry["file"]: entry["sha"] for entry in frozen}
    earlier = {entry["file"]: entry["sha"] for entry in red.get("frozen", [])}
    changed = [one for one in fresh if one in earlier and fresh[one] != earlier[one]]
    added = [one for one in fresh if one not in earlier]
    metrics = {"changed": len(changed), "added": len(added), "seconds": 0.0}
    gone = [one for one in earlier if one not in fresh]
    if gone:
        raise _failed([f"frozen test file removed: {one}" for one in gone], metrics)
    flags = _flag_gate(ctx, spec, report_rel, outputs)
    counted: list[tuple] = []
    if changed or added:
        head_cases = _head_report(ctx, spec, report_rel, outputs)
        base_identities = set(_base_cases(ctx, spec, report_rel, outputs))
        counted = _new_cases(tree, spec["config"], head_cases, base_identities, tests_files)
        if flags is not None:
            early = flags.refreeze(red, head_cases, base_identities, counted, frozen,
                                   tests_files)
            if early is not None:
                # A withdrawal answers the whole (record, metrics, failures):
                # the record stands when it passes, a refusal is _failed
                # (WR-flags-story-2).
                record_w, metrics_w, failures_w = early
                if failures_w:
                    raise _failed(failures_w, metrics_w)
                # WR-flags-story-C1-2: the re-freeze's withdrawal carries the
                # mark and this head's patch id, as every re-freeze record
                # does.
                record_w["refreeze"] = True
                record_w["patch_id"] = patch_id(tree, base, head)
                return record_w, metrics_w
            counted = flags.counted
        # D10: every earlier identity must still be reported; the skip and
        # harness checks belong to the changed or added files alone (and to
        # tests with no file), so an unchanged test broken by half-done code
        # does not refuse the re-freeze.
        checked: set = set(changed) | set(added)
        failures: list[str] = []
        for identity in red.get("tests", []):
            case = head_cases.get(identity)
            if case is None:
                failures.append(f"frozen test did not run: {identity}")
                continue
            file = _file_of(case, tree, tests_files)
            if file and file not in checked:
                continue
            if case.skipped:
                failures.append(f"frozen test is skipped: {identity}")
            elif case.harness_error:
                types = case.error_types
                failures.append(
                    f"build or harness error in {identity}: {types[0] if types else 'unknown'}"
                )
        for case, file in counted:
            if file and file not in checked:  # a changed or unknown file: D10
                continue
            if case.passed or case.red:
                continue
            failures.append(f"the new test {case.identity} neither passes nor is red")
        if flags is not None:
            failures.extend(flags.failures)
        if failures:
            raise _failed(failures, metrics)
    record = {
        "gate": "red",
        "subject": story,
        "sha": head,
        "passed": True,
        "refreeze": True,
        "patch_id": patch_id(tree, base, head),
        "frozen": [{"file": one, "sha": fresh[one]} for one in sorted(fresh)],
        "tests": [case.identity for case, _ in counted] if counted else list(red.get("tests", [])),
        "criteria": _criteria_map(counted) if counted else dict(red.get("criteria", {})),
    }
    if not (changed or added):
        outputs.append("# nothing changed since the latest red record; the suite does not run")
    if flags is not None:
        flags.stamp(record, metrics, earlier=red)
    return record, metrics


def _file_of(case, tree: Path, tests_files: list[str]) -> str:
    """The file of a test: its ``file`` attribute made relative to the
    worktree, else the classname rule (D8)."""
    raw = case.file_attr
    if raw:
        path = Path(raw)
        if path.is_absolute():
            try:
                path = path.relative_to(tree)
            except ValueError:
                return ""
        return path.as_posix()
    return file_from_classname(case.classname, tests_files)


def _new_cases(tree, config, head_cases: dict, base_identities: set, tests_files: list[str]):
    """The head's new tests that red and the re-freeze count with (D8, D9):
    the identities the base report lacks, and none of a source-class file —
    the one copy, so the two gates agree on which tests are new."""
    from .. import project as project_mod

    counted: list[tuple] = []
    for identity, case in head_cases.items():
        if identity in base_identities:
            continue
        file = _file_of(case, tree, tests_files)
        if file and project_mod.path_class(tree / file, root=tree, config=config) == "source":
            continue  # a test in a source-class file does not count
        counted.append((case, file))
    return counted


def _criteria_map(counted) -> dict:
    from .junit import criteria_of

    mapping: dict[str, list[str]] = {}
    for case, _ in counted:
        criterion = criteria_of(case.name)
        if criterion:
            mapping.setdefault(criterion, []).append(case.identity)
    return mapping


# --------------------------------------------------------------- green -----


def _green(ctx, spec: dict, report_rel: str, outputs: list[str]):
    """The green rule (D12, D13): the static checks first — if one fails, no
    command runs and the failing record is written — then the configured
    commands. The suite passes on exit 0 and a report with no failed case."""
    root, tree = ctx.root, Path(spec["worktree"])
    story, base, head = spec["story"], spec["base"], spec["head"]
    config = spec["config"]
    metrics: dict = {"tests": 0, "failed": 0, "skipped": [], "seconds": 0.0, "baseline": ""}
    static: list[str] = []
    codes: dict = {}
    flags = _flag_gate(ctx, spec, report_rel, outputs)
    if flags is not None:
        flags._green = True
    red_record = None
    from ..state.gate_evidence import evidence
    from ..state.story_unit import kind_has_red_gate, story_kind

    if kind_has_red_gate(story_kind(root, story)):
        red_record = evidence(root, "red", story)
        if red_record is None:
            static.append("no red record")
    if red_record is not None:
        for entry in red_record.get("frozen", []):
            file = entry.get("file", "")
            current = _hash_at(tree, file)
            if current is None or current != entry.get("sha"):
                static.append(f"frozen test changed: {file}")
    for file in stub_files(tree, config):
        static.append(f"the stub marker remains in {file}")
    static.extend(_required_check_failures(root, story, config))
    if flags is not None:
        static.extend(flags.static())
    failures: list[str] = list(static)
    passed = False
    flaky: list[str] = []
    applied_name = ""
    applied = None
    if not static:
        baseline_record = _baseline_prepare(ctx, spec, metrics)
        if flags is not None:
            flags.set_baseline(baseline_record)
        _drop_finding_reports(spec)  # D7: deleted before their commands run
        failures = _green_commands(ctx, spec, report_rel, outputs, metrics, red_record)
        if flags is not None and not failures:
            failures = list(failures) + flags.suite()
        passed = not failures
        cases = metrics.pop("_cases", {})
        codes = metrics.pop("_codes", {})
        applied = _with_baseline(ctx, spec, baseline_record, failures, cases, codes,
                                 red_record, report_rel, outputs, metrics)
        if applied is not None:
            failures, flaky, applied_name = applied
            passed = not failures
    new_findings = metrics.pop("_new_findings", {})
    record = {
        "gate": "green",
        "subject": story,
        "sha": head,
        "passed": passed,
        "patch_id": patch_id(tree, base, head),
        "flaky": [],
    }
    if flaky:
        record["flaky"] = flaky
    if not passed:
        # (E2)(b) of ORCH-1620: a failed gate's kept evidence names its
        # failed checks and, for lint, the findings that are new against the
        # baseline, in the form the wave record's ``checks`` map uses; the
        # passing record keeps its shape, and no verdict moves.
        checks = _failed_check_rows(failures, codes, new_findings)
        if checks:
            record["checks"] = checks
    from ..state.cycles import cycle_read

    baseline = (cycle_read(root, spec["cycle"]) or {}).get("baseline", "")
    if baseline:
        metrics["baseline"] = "not applied"
    metrics["_baseline"] = baseline
    if applied is not None:
        metrics["baseline"] = applied_name
        metrics["_baseline"] = ""
    if flags is not None:
        flags.stamp(record, metrics)
    return record, metrics, failures


def _line_failed(identity: str) -> str:
    """The failure line of one test identity, as ``_green_commands`` writes it."""
    return f"failed: {identity}"


def _line_command(name: str, code: int) -> str:
    """The failure line of one command's exit code, as ``_green_commands``
    writes it."""
    return f"commands.{name} failed (exit {code})"


#: The gate's command for a findings part of the baseline: ``_with_baseline``
#: speaks the part's name in its ``new <name> finding`` additions and its
#: report-lost lines, while a row names the command, as the gate's own
#: command failure lines do. The name-to-command rows are derived from
#: ``baseline.PARTS``, not spelled a second time (the round's C1-2); the
#: import is lazy because the checks package imports this module back.
def _part_commands() -> dict:
    from . import baseline as _bl

    return {row.name: row.command for row in _bl.PARTS}

#: The bound of a row's ``new`` findings (ORCH-1620): at most ``ITEMS_MAX``
#: entries of ``ITEM_CUT`` UTF-8 bytes each, with one final ``and <n> more``
#: line that carries the count — nineteen named entries and the count line,
#: twenty in all, the ``capped_failures`` idiom at a tighter cut. The whole
#: ``checks`` map is bounded to ``CHECKS_BYTES`` encoded bytes as well (the
#: rider on ruling (E2)(b): a record stays under its caps): while the map is
#: over budget, the last named entry of the longest row's list leaves and the
#: count line is rewritten, so a failed record with many new findings keeps
#: its place under the evidence store's 8,000-byte cap. ``CHECKS_BYTES`` is
#: the map's ordinary budget only: where the record is whole, the green job
#: bounds ``checks`` once more against the store's own measure (ORCH-1730,
#: ruling (T1)).
ITEMS_MAX = 20
ITEM_CUT = 200
CHECKS_BYTES = 2_000


def _bounded_row_items(items) -> list[str]:
    """At most ``ITEMS_MAX`` entries, each cut to ``ITEM_CUT`` UTF-8 bytes,
    one final ``and <n> more`` line carrying the count of the rest."""
    lines = [_cut_bytes(str(one)) for one in items]
    if len(lines) > ITEMS_MAX - 1:
        more = len(lines) - (ITEMS_MAX - 1)
        lines = lines[:ITEMS_MAX - 1] + [f"and {more} more"]
    return lines


def _cut_bytes(text: str) -> str:
    """``text`` cut to at most ``ITEM_CUT`` UTF-8 bytes — the store measures
    bytes, and a cut by characters can still multiply them (a CJK path is
    about three bytes a character) — never mid-character."""
    return text.encode("utf-8")[:ITEM_CUT].decode("utf-8", errors="ignore")


def _is_more_line(one: str) -> bool:
    """True for the ``and <n> more`` count line ``_bounded_row_items`` writes."""
    return (one.startswith("and ") and one.endswith(" more")
            and one[len("and "):-len(" more")].isdigit())


def _checks_bytes(checks: dict) -> int:
    """The size of the ``checks`` map encoded, as the store measures the
    record it rides in."""
    import json

    return len(json.dumps(checks, separators=(",", ":"),
                          ensure_ascii=False).encode("utf-8"))


def _drop_one_named(checks: dict) -> bool:
    """Drop the last named entry of the longest ``new`` list, the ``and <n>
    more`` count rewritten to cover it; False when no named entry is left.
    Every row keeps its ``passed`` and ``exit``: only named entries move."""
    longest = None
    for name, row in checks.items():
        items = row.get("new") or []
        named = len(items) - (1 if items and _is_more_line(items[-1]) else 0)
        if named and (longest is None or len(checks[longest]["new"]) < len(items)):
            longest = name
    if longest is None:
        return False
    items = checks[longest]["new"]
    tail = 1 if _is_more_line(items[-1]) else 0
    del items[len(items) - tail - 1]
    if tail:
        more = int(items[-1][len("and "):-len(" more")]) + 1
        items[-1] = f"and {more} more"
    else:
        items.append("and 1 more")
    return True


def _bound_checks(checks: dict) -> dict:
    """The map bounded to ``CHECKS_BYTES`` encoded bytes (the rider on
    ruling (E2)(b): no answer of a gate moves; a record stays under its
    caps). While the map is over budget, named entries leave from the end of
    the longest ``new`` list and the count line is rewritten; a list that
    holds no named entry any more is left, and so is every row."""
    while _checks_bytes(checks) > CHECKS_BYTES and _drop_one_named(checks):
        pass
    return checks


def _shed_checks(record: dict) -> bool:
    """One step of the ruled order of ORCH-1730 (ruling (T1)) against the
    record's own ``checks`` map — the named entries of the longest ``new``
    list first (the count line rewritten, as today), then every ``new`` list,
    each row keeping ``passed`` and ``exit``, then the map itself — and
    False when nothing is left to shed, so the caller answers the store's
    refusal in the base's words. A row without ``new`` (a ``test`` row, a
    ``static`` row, a findings row whose command failed naming nothing) is
    left as it stands; only rows that hold one lose it."""
    checks = record.get("checks")
    if not checks:
        return False
    if _drop_one_named(checks):
        return True
    if any("new" in row for row in checks.values()):
        for row in checks.values():
            row.pop("new", None)
        return True
    del record["checks"]
    return True


def _failed_check_of(line: str, codes: dict) -> str:
    """The name of the check a kept failure line names — the suite, a
    command, a findings part — or the static block, when no generated form
    claims the line. The generated forms are spelled once: the two helpers
    above, the additions and report-lost lines ``_with_baseline``
    writes, its refusal lines, and the flags' suite (``F-ON:``)."""
    if line.startswith("failed: "):
        return "test"
    for name, code in codes.items():
        exact = _line_command(name, code)
        if line == exact or line.startswith(exact + ": "):
            return name
    if line.startswith("commands.") and " exited " in line:
        # ``commands.<name> exited 0 and its report names failing cases:``,
        # the tests part's refusal line ``_with_baseline`` writes when a
        # mode-`exit` part's suite exits 0 over failing cases (ORCH-683's
        # way (A)) — the word after ``commands.`` names the command, as the
        # exit lines above do.
        return line[len("commands."):].split(" ", 1)[0]
    if line.startswith("new ") and " finding: " in line:
        part = line[len("new "):line.index(" finding: ")]
        return _part_commands().get(part, "static")
    if line.startswith("no readable ") and " report at " in line:
        part = line[len("no readable "):line.index(" report at ")]
        return _part_commands().get(part, "static")
    if line.startswith("F-ON: "):
        # the flags' suite runs the story's own tests with the override, so
        # its failures belong to the tests row
        return "test"
    for prefix in ("the test command wrote no JUnit report",
                   "the suite's second run wrote no JUnit report",
                   "frozen test did not run: ",
                   "frozen test did not pass: "):
        if line.startswith(prefix):
            return "test"
    return "static"


def _failed_check_rows(failures: list[str], codes: dict, new_findings: dict) -> dict:
    """The checks a failed green gate names, in the form the wave record's
    ``checks`` map uses (``treejob._judge_all`` writes that form: one row per
    check, ``passed`` beside ``exit`` and the judge's own counts) — the
    product's part (b) of the orchestrating session's ruling (E2) (ORCH-1620):
    the record of a failed gate gains the names of the checks that failed
    and, for lint, the findings that are new against the baseline, and no
    verdict, exit status or answer moves. ``failures`` is the gate's final
    failure lines, the comparison's survivors included; a line no check
    claims is the static block's. ``new_findings`` carries the named new
    findings by check name, as ``_with_baseline`` measured them against the
    baseline, and the whole map is bounded to ``CHECKS_BYTES`` encoded
    bytes."""
    rows: dict = {}
    for line in failures:
        name = _failed_check_of(line, codes)
        rows.setdefault(name, {"passed": False})
    for name, items in (new_findings or {}).items():
        rows.setdefault(name, {"passed": False})["new"] = _bounded_row_items(items)
    for name, row in rows.items():
        if name in codes:
            row["exit"] = codes[name]
    return _bound_checks(rows)


def _baseline_prepare(ctx, spec: dict, metrics: dict):
    """Load the cycle's baseline and, in the job, take at the story's base the
    parts that can rise under today's configuration (D3), then read the
    record the take wrote: the gate compares against what it took, not
    against the stale parts (the review's finding 1). A part that stands
    excused is measured again at the story's base (ORCH-664: the excuse ends
    when the part first passes there). A corrupt record leaves
    the gate strict with ``metrics.baseline_error`` (3.5); the store's own
    failures rise to the job layer."""
    from . import baseline as _bl

    try:
        record = (_bl.load(ctx.root, spec["cycle"], repo=str(spec.get("repo", "")))
                  if spec.get("repo")
                  else _bl.load(ctx.root, spec["cycle"]))  # the base shape (WR-hub-gates-8)
        if record is None:
            return None
        risable = _bl.story_parts(
            _bl.risable_parts(ctx.root, record, spec["config"], spec["base"],
                              tests_need_kept_report=True,
                              remeasure_excused=True))
        if risable:
            if spec.get("repo"):
                # the member's record ingest.<repo> (the widening's
                # WR-hub-gates-C2-2)
                _bl.take(ctx, record.name, spec["base"], config=spec["config"],
                         outputs=[], parts=risable, repo=spec["repo"],
                         remeasure_excused=True)
            else:
                # the base's call shape in a single project (the widening's
                # WR-hub-gates-r1-C1-4): hub-state's take knows no repo
                _bl.take(ctx, record.name, spec["base"], config=spec["config"],
                         outputs=[], parts=risable, remeasure_excused=True)
            return (_bl.load(ctx.root, spec["cycle"], repo=str(spec.get("repo", "")))
                    if spec.get("repo")
                    else _bl.load(ctx.root, spec["cycle"]))
        return record
    except _bl.BaselineError as exc:
        metrics["baseline_error"] = str(exc)
        return None


def _with_baseline(ctx, spec: dict, record, failures: list[str], cases: dict,
                   codes: dict, red_record, report_rel: str, outputs: list[str],
                   metrics: dict) -> tuple | None:
    """The comparison (the widening's D4 to D8), ``None`` without a record.
    A ``failed:`` line survives when its identity is new or inherited by the
    verdict; the suite's exit-code line survives when the report lists no
    failed case (D6); a findings command's exit line survives when its verdict
    failed, and a failed verdict with no exit line speaks for itself; a
    findings command that cannot start (exit 126 or 127) keeps its line
    whatever the verdict, and so does the tests part's command at a present
    126 or 127, whoever the record matched (the fourth round's Y7); a findings
    command whose exit is another status than the record holds refuses with
    one line that names both statuses and the remedy (way (A) of ORCH-662);
    every new finding is added by name.
    Writes ``inherited``, ``fixed`` and ``notes`` into ``metrics`` and answers
    ``(failures, flaky, name)``."""
    if record is None:
        return None
    from . import baseline as _bl

    tree = Path(spec["worktree"])
    keep_failed: set = set()
    keep_command: set = set()
    additions: list[str] = []
    missed: list[str] = []
    flaky: list[str] = []
    notes: list[str] = []
    inherited = 0
    refusal_lines: dict[str, str] = {}
    fixed: list[str] = []
    named: dict[str, list[str]] = {}
    failing_now = [one.identity for one in cases.values() if one.failed or one.harness_error]

    tests_part = record.parts.get("tests")
    if tests_part is not None and failing_now:
        reference = base_cases(ctx, spec, report_rel, outputs) or None
        # ORCH-683 (the ruling (R3) of 2026-12-06): the gate hands the suite's
        # present exit, so the tests part in mode `exit` is judged by the same
        # three rules the findings part is.
        verdict = _bl.judge_tests(tests_part, failing_now, reference=reference,
                                  own=_own_tests(spec, red_record, cases),
                                  exit_code=codes.get("test"), story_green=True)
        if verdict.rerun:
            second = _rerun_suite(ctx, spec, report_rel, outputs)
            if second is None:
                # D5: not passed again — a suite that wrote no readable second
                # report leaves every rerun identity new, and says so (the
                # review's finding 3). The verdict's own news keep their line
                # beside the rerun's (the review's finding C1-2): a story's
                # own failing test is not silenced by a lost second report.
                verdict = _bl.TestVerdict(
                    new=list(verdict.new) + list(verdict.rerun), flaky=[],
                    inherited=verdict.inherited, fixed=verdict.fixed, rerun=[],
                    note=verdict.note,
                )
                missed.append(f"the suite's second run wrote no JUnit report at {report_rel}")
            else:
                verdict = _bl.judge_tests(
                    tests_part, failing_now, second=second,
                    reference=reference, own=_own_tests(spec, red_record, cases),
                    exit_code=codes.get("test"), story_green=True,
                )
        keep_failed.update(verdict.new)
        flaky = list(verdict.flaky)
        inherited = len(verdict.inherited)
        fixed = list(verdict.fixed)[:50]
        if (verdict.note and tests_part.mode == "exit"
                and (tests_part.exit or 0) != 0 and codes.get("test") is not None
                and (codes["test"] in (126, 127)
                     or codes["test"] != (tests_part.exit or 0)
                     or _bl.signal_ended(tests_part.exit or 0))):
            # ORCH-683's third-round check, part 3: the refusal's own line at
            # this gate, the way (A) form the findings parts hold — beside
            # the bare `failed:` lines, not in metrics.notes alone. It says
            # what happened (the fourth round's Y7): a suite that exited 0
            # while its report names failing cases is not said to have
            # failed, and a cannot-start code keeps the command's line with
            # the cannot-start sentence, whoever the record matched — the
            # ruling puts no condition on the record for those two codes.
            # The fifth round's (Z5): a record that holds a death by signal
            # in either shape — a negative value, or the shell's 128-above
            # answer — keeps the line too, whatever the present value
            # answers, the head killed by the same signal after its report
            # included — so the death sentence is said in a failure line,
            # not in metrics.notes alone. No verdict moves by the clause.
            if codes["test"] == 0:
                refusal_lines["test"] = (
                    f"commands.test exited 0 and its report names failing "
                    f"cases: {verdict.note}")
            else:
                refusal_lines["test"] = (f"{_line_command('test', codes['test'])}: "
                                         f"{verdict.note}")
        if verdict.note:
            notes.append(verdict.note)

    for name in ("lint", "format", "scan"):
        part = record.parts.get(name)
        row = next(one for one in _bl.PARTS if one.name == name)
        if part is None or row.command not in codes:
            if row.command in codes:
                # a part the comparison cannot judge keeps its command's
                # failure line: a check may not pass because it could not be
                # measured (the review's finding C1-1)
                keep_command.add(row.command)
            continue  # judged only where green ran the command (finding 2)
        rel = _bl.sarif_relative(spec["config"], row.report)
        now_findings: list = []
        now = None
        if rel:
            try:
                now_findings = _bl.read_sarif(tree / rel, tree)
                now = [one.identity for one in now_findings]
            except _bl.ReportError:
                now = None
            _bl._drop_report(tree, rel)  # D7: the report is deleted after it is read
        verdict = _bl.judge_findings(part, exit_code=codes[row.command], now=now)
        if (verdict.failed and part.mode == "exit" and (part.exit or 0) != 0
                and codes[row.command] not in (126, 127)
                and codes[row.command] != (part.exit or 0)):
            # Way (A) of ORCH-662: the refusal's one line at this gate — the
            # command's line keeps its beginning, which other code and tests
            # read, and names the status the record holds and the remedy. For
            # a death by signal in either shape — a negative value, or the
            # shell's 128-above answer — the line says what the judge's note
            # says (the ruling (R2) of 2026-12-06: a death by signal, or a
            # command that did not run — never "another status").
            if _bl.signal_ended(codes[row.command]):
                refusal_lines[row.command] = (
                    f"{_line_command(row.command, codes[row.command])}: "
                    f"{verdict.note}"
                )
            else:
                refusal_lines[row.command] = (
                    f"{_line_command(row.command, codes[row.command])}: it exited "
                    f"{part.exit} at the baseline, and another status is not excused; "
                    f"configure commands.{row.report}, which compares findings by name"
                )
        if codes[row.command] in (126, 127):
            # A command that cannot start at the story's head is no inherited
            # failure: the tool never ran, and a check may not pass because
            # it could not be measured (ruling 1 of 2026-12-05, extended to
            # the head by the confirm's C1-2 part 2). The failure line stays
            # whatever the verdict reads, and the judge's note — the
            # cannot-start sentence — is no excuse.
            keep_command.add(row.command)
        if verdict.failed:
            keep_command.add(row.command)
            if _line_command(row.command, codes[row.command]) not in failures:
                missed.append(f"no readable {name} report at {rel}")
        by_identity = {one.identity: one for one in now_findings}
        for identity in verdict.new:
            found = by_identity.get(identity)
            if found is not None:
                spoken = f"{found.tool} {found.rule} {found.path}:{found.line}"
                additions.append(f"new {name} finding: {spoken}")
                # (E2)(b) of ORCH-1620: the new findings ride named, under
                # the part's command, into the failed record's checks row.
                named.setdefault(row.command, []).append(spoken)
        if verdict.note:
            notes.append(verdict.note)

    # D8: the lines _green_commands writes are rebuilt through the two helpers,
    # so the wording is spelled once; the verdicts decide which return.
    judged = ("test", "lint", "format_check", "scan")
    written = {_line_failed(one) for one in cases}
    written |= {_line_command(key, code) for key, code in codes.items()}
    survivors = {_line_command(key, code) for key, code in codes.items()
                 if key not in judged}
    if "test" in codes and not any(one.failed or one.harness_error
                                   for one in cases.values()):
        survivors.add(_line_command("test", codes["test"]))  # D6: cases or exit
    survivors |= {_line_failed(one) for one in keep_failed}
    survivors |= {_line_command(key, codes[key]) for key in keep_command
                  if key not in refusal_lines}

    built: list[str] = []
    for line in failures:
        if line in written and line not in survivors:
            continue
        built.append(line)
    built.extend(additions)
    built.extend(missed)
    built.extend(refusal_lines.values())
    metrics["inherited"] = inherited
    metrics["fixed"] = fixed
    metrics["notes"] = [one for one in notes if one]
    if named:
        # a private key ``_green`` pops (the ``_cases``/``_codes`` way):
        # nothing rides into a passing record or a passing result
        metrics["_new_findings"] = named
    return built, flaky, record.name


def _own_tests(spec: dict, red_record, cases: dict) -> frozenset:
    """The story's own tests (D5): the red record's tests, and each test whose
    file the diff from the base to the head adds or changes of class
    ``tests``."""
    own = set(red_record.get("tests", [])) if red_record else set()
    tree = Path(spec["worktree"])
    frozen, tests_files = frozen_set(tree, spec["config"], spec["base"], spec["head"])
    files = {entry["file"] for entry in frozen}
    for case in cases.values():
        if _file_of(case, tree, tests_files) in files:
            own.add(case.identity)
    return frozenset(own)


def _rerun_suite(ctx, spec: dict, report_rel: str, outputs: list[str]):
    """One more run of ``commands.test`` (D5): the failing identities of the
    second report, or ``None`` when it wrote no readable one. The first
    report is written back on every path, so the record's copy is the first
    report (the review's finding 3)."""
    tree = Path(spec["worktree"])
    report = tree / report_rel
    try:
        first = report.read_bytes()
    except OSError:
        first = None
    try:
        report.unlink()
    except FileNotFoundError:
        pass
    _coded_command(ctx, "test", spec["config"].command("test"), tree, outputs)
    try:
        try:
            cases = read_report(report)
        except JUnitError:
            return None
        return [one.identity for one in cases.values() if one.failed or one.harness_error]
    finally:
        if first is not None:
            try:
                report.write_bytes(first)
            except OSError:
                pass



def _drop_finding_reports(spec: dict) -> None:
    """Each findings report is deleted before its command runs (D7), so a
    report a killed earlier run or a hand left in the worktree is never read
    as today's (the review's finding 2 part 4)."""
    from . import baseline as _bl

    tree = Path(spec["worktree"])
    for row in _bl.PARTS:
        if row.measure != "sarif":
            continue
        rel = _bl.sarif_relative(spec["config"], row.report)
        if rel:
            _bl._drop_report(tree, rel)


#: The commands the green gate runs, in order (D12) — the one table the
#: widths read: ``_green_commands`` runs exactly these, and the ingest
#: packet's excuse line and the baseline's re-measure of an excused part read
#: the same tuple, so no gate is named that does not judge the part (ORCH-664).
GREEN_COMMANDS = ("build", "test", "lint", "format_check", "ui_check",
                  "docs_check")


def _green_commands(ctx, spec, report_rel, outputs, metrics, red_record) -> list[str]:
    """Every configured command runs; each failure is named (D12). The suite
    passes on exit 0 and a report with no failed case."""
    tree = Path(spec["worktree"])
    config = spec["config"]
    report = tree / report_rel
    failures: list[str] = []
    codes: dict[str, int] = {}
    try:
        report.unlink()  # never an old report (D7)
    except FileNotFoundError:
        pass
    for name in GREEN_COMMANDS:
        command = config.command(name)
        if not command:
            if name in ("build", "lint", "format_check"):
                metrics["skipped"].append(name)
            continue
        codes[name] = _coded_command(ctx, name, command, tree, outputs)
        if codes[name] != 0:
            failures.append(f"commands.{name} failed (exit {codes[name]})")
    cases: dict = {}
    try:
        cases = read_report(report)
    except JUnitError as exc:
        failures.append(f"the test command wrote no JUnit report at {report_rel} ({exc})")
    failed_cases = [case for case in cases.values() if case.failed or case.harness_error]
    metrics["tests"] = len(cases)
    metrics["failed"] = len(failed_cases)
    for case in failed_cases:
        failures.append(f"failed: {case.identity}")
    if red_record is not None:
        for identity in red_record.get("tests", []):
            case = cases.get(identity)
            if case is None:
                failures.append(f"frozen test did not run: {identity}")
            elif not case.passed:
                failures.append(f"frozen test did not pass: {identity}")
    # The comparison reads the report's cases and the commands' exit codes
    # (the widening's h4); the two private keys are popped by _green.
    metrics["_cases"] = cases
    metrics["_codes"] = codes
    return failures


def _coded_command(ctx, name: str, command: str, tree: Path, outputs: list[str]) -> int:
    """One configured command; its output is collected for the record's
    ``.log``, its exit code returned."""
    output = ctx.root / ".factory" / "local" / "tmp" / f"{ctx.key}.{name}.out"
    outcome = ctx.run(command, cwd=tree, output=output)
    try:
        outputs.append(output.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        outputs.append("")
    return outcome.returncode


def _required_check_failures(root, story: str, config) -> list[str]:
    """A story with ``ui`` also needs ``ui_check``; a ``docs`` story needs
    ``docs_check`` as well as the others (finding AU-P2-07, D12)."""
    from ..state.artifacts import ArtifactError, load_artifact

    try:
        meta = load_artifact(root, story).frontmatter
    except ArtifactError:
        return []
    lines: list[str] = []
    if meta.get("ui") and not config.command("ui_check"):
        lines.append("the story has ui, and commands.ui_check is not configured")
    if str(meta.get("kind", "")) == "docs" and not config.command("docs_check"):
        lines.append("a docs story needs commands.docs_check")
    return lines


def _hash_at(tree: Path, file: str) -> str | None:
    path = Path(tree) / file
    if not path.is_file():
        return None
    try:
        return sha256_of(path)
    except OSError:
        return None


# ---------------------------------------------------------------------------
# The public names of the private implementations (promises P12, P18 and P24;
# finding WR-gate-wave-F1-1): the base-case runner, the coded-command runner
# and the test-file rule under their promised spellings, each the one
# definition beside its private name. ``base_cases`` is a real function that
# calls the private name, so a patch of either spelling holds (the review's
# finding 21 part 4).

def base_cases(ctx, spec: dict, report_rel: str, outputs: list[str]) -> dict:
    """The base-case runner under its public name (promise P3's consumer)."""
    return _base_cases(ctx, spec, report_rel, outputs)


coded_command = _coded_command
file_of = _file_of
retain_old_base_reports = _retain_old_base_reports

__all__ += ["base_cases", "coded_command", "file_of", "retain_old_base_reports"]


# ---------------------------------------------------------------------------
# The shared homes of the story gates (GR-5, the wave-3 launch notes), added
# by the unit gate-sweep: the wave gate and the release gate work through
# them, as the sweep does. Additions only: no statement above changes.

from contextlib import contextmanager  # noqa: E402 - the additions' own import

#: The placeholder a report-writing command names where the gate puts the
#: quoted path of its report: the one home, spelled by
#: ``checks.mutation.PLACEHOLDER`` and ``checks.reports.PLACEHOLDER`` alike
#: (WR-gate-release-F1-1 and -F1-2 moved the gates onto it).
REPORT_PLACEHOLDER = "{report}"


@contextmanager
def integration_under_lock(root, head: str, *, wait: float, prepare=None, repo: str = ""):
    """The integration worktree under the delivery lock (GR-5): the one home
    of the wave gate's prepare sequence. Takes
    :data:`vsdd.delivery.local.LOCK` — waiting ``wait`` seconds, a busy lock
    answered, never raised — proves ``.worktrees/_integration`` is the tool's
    with :func:`vsdd.gates.gate_wave.integration_is_ours` (the same proof, so
    the same refusals on the same projects), forces it to ``head`` with
    :func:`vsdd.state.worktrees.set_integration`, and yields ``(tree,
    refused)``: ``refused`` ``""`` when the tree stands at ``head``, else the
    line the gate answers — the busy-delivery line, the not-our-worktree line,
    or the worktree error's text. ``prepare``, when given, runs once between
    the proof and the forcing, still under the lock — the wave gate's
    stale-tree drop (fix-gate-release's one keyword); without it the sequence
    is the one the sweep runs. With ``repo`` — the widening's hub-gates —
    the worktree is the member's own ``_integration/<repo>/``: the proof, the
    forcing and the path all take the member. The lock is released when the
    body leaves, whatever it does with the refusal."""
    from ..delivery.local import LOCK
    from ..state.store import StoreBusy
    from . import gate_wave

    path = _worktrees.integration_path(root, repo)
    lock = locked(root, LOCK, wait=max(float(wait), 0.0))
    try:
        lock.__enter__()
    except StoreBusy as exc:
        yield path, (
            "a delivery holds .worktrees/_integration; "
            f"run the same command again ({exc})"
        )
        return
    try:
        if repo:
            own, what = gate_wave.integration_is_ours(root, repo=repo)
        else:
            own, what = gate_wave.integration_is_ours(root)
    except WorktreeError as exc:
        # a stranger repository at the member's path is answered, never a
        # crash: the proof's own text carries the remedy (5.3); the lock is
        # released here, not by the garbage collection of an abandoned
        # context manager (the widening's WR-hub-gates-20)
        lock.__exit__(None, None, None)
        yield path, str(exc)
        return
    try:
        if not own:
            # the answer names the worktree it met, the member's own at a
            # hub (the widening's WR-hub-gates-20): the tree named relative
            # to the root, the base's words in a single project and
            # `.worktrees/_integration/<repo>` at a member (the widening's
            # WR-hub-gates-C1-1)
            lock.__exit__(None, None, None)
            yield path, (
                f"{path.relative_to(root_of(root)).as_posix()} is not the tool's worktree ({what})"
            )
            return
        if prepare is not None:
            prepare()
        try:
            if repo:
                # the member's own integration worktree; the single-project
                # call shape is kept for the stand-ins of the tests (the
                # widening's WR-hub-gates-8)
                _worktrees.set_integration(root, head, repo)
            else:
                _worktrees.set_integration(root, head)
        except WorktreeError as exc:
            # the proof stood and git still refused the preparation (5.1 d):
            # the refusal carries the worktree error's text, as the wave
            # gate's answer does (WR-gate-sweep-8)
            yield path, str(exc)
            return
        yield path, ""
    finally:
        lock.__exit__(None, None, None)


__all__ += ["REPORT_PLACEHOLDER", "integration_under_lock"]


# ---------------------------------------------------------------------------
# The flags side of the story gates (package F2; tables/flag-story-checks.toml).
# `_flag_gate` builds the flags Gate or answers None while flags are not on
# (D1: such a project runs the base's code, insertion points under
# `if flags is not None`). `_flag_suite` is F-ON's run (D7, 5.2, 5.3) and
# `_flag_cached` the cached record's settings rule (D10).


def _flag_gate(ctx, spec, report_rel: str, outputs: list[str]):
    """The flags Gate of one measurement, ``None`` while flags are not on
    (a story that names no flag keeps its gate: the every-story clauses run
    in it). The five callables are this module's: the suite's on-run, a
    configured command, the base-case runner, the base worktree and the
    judge of the on-run's comparison."""
    from ..flags import story_checks as _flags
    from ..flags.story_checks import FlagsUnmeasured

    try:
        gate = _flags.Gate.open(
            ctx.root,
            spec,
            since=ctx.args.get("since", ""),
            suite=lambda override: _flag_suite(ctx, spec, report_rel, outputs, override),
            command=lambda name, text: _coded_command(
                ctx, name, text, Path(spec["worktree"]), outputs
            ),
            base_cases=lambda: base_cases(ctx, spec, report_rel, outputs),
            base_tree=lambda name: _worktrees.detached(
                ctx.root, spec["base"], name, repo=str(spec.get("repo", ""))),
            job_key=getattr(ctx, "key", ""),
        )
    except FlagsUnmeasured as exc:
        # 3.3, the FlagsUnmeasured row: ok true, passed false, the text the
        # one failure line, no record -- a reading that cannot be said is a
        # loud failure, never a silent pass.
        raise _failed([f"cannot measure: {exc}"]) from exc
    if gate is None:
        return None
    gate.judge = _flag_judge_of(gate)
    return gate


def _flag_judge_of(gate):
    """The judge of F-ON's comparison (D7): the gate's own, its rerun
    included — the baseline's tests verdict over the failures that are left,
    the plain run's reference beside it. Without a baseline record every
    on-run failure stands. The judge is handed the on-run's exit code (the
    status ``_flag_suite`` answered; ``Gate.suite`` keeps it on the gate as
    ``_on_code`` and the rerun hands the second run's), so the tests part in
    mode ``exit`` is judged by the three rules of ORCH-683 at F-ON's
    comparison as at the green gate (finding fix-baseline-exit-r3-C1-3), and
    it names itself a story's green gate (``story_green``, finding
    ORCH-1178: the refusal's remedy is this gate's sentence, not the wave
    gate's). A rerun identity is run again (WR-flags-story-3): the on-suite
    runs a second time and the verdict is asked with its report, so a flaky
    identity is not held against the story."""

    def judge(failing_now, cases):
        from . import baseline as _bl

        record = gate._baseline_record
        part = record.parts.get("tests") if record is not None else None
        if part is None or not failing_now:
            return list(failing_now), [], ""
        try:
            reference = gate._base_cases() or None
        except (OSError,):
            reference = None
        own = _own_tests(gate.spec, None, cases)
        code = getattr(gate, "_on_code", None)
        verdict = _bl.judge_tests(
            part, failing_now, reference=reference,
            own=own, exit_code=code, story_green=True,
        )
        if not verdict.rerun or not hasattr(gate, "_override"):
            return list(verdict.new), list(verdict.flaky), (verdict.note or "")
        cases_second, _code = gate._suite_run(dict(gate._override))
        second = [
            identity for identity, case in cases_second.items()
            if case.failed or case.harness_error
        ]
        verdict = _bl.judge_tests(
            part, failing_now, second=second, reference=reference, own=own,
            exit_code=_code, story_green=True,
        )
        return list(verdict.new), list(verdict.flaky), (verdict.note or "")

    return judge


def _flag_suite(ctx, spec, report_rel: str, outputs: list[str], override: dict):
    """F-ON's run (D7): the plain report read into memory, the suite run
    with the override environment, its report read, the plain report written
    back (5.2, 5.3: only the path ``_require_report`` gave). Answers the
    on-run's cases and its exit code."""
    tree = Path(spec["worktree"])
    report = tree / report_rel
    first = None
    if report.is_file():
        first = report.read_bytes()
    try:
        report.unlink()
    except FileNotFoundError:
        pass
    output = ctx.root / ".factory" / "local" / "tmp" / f"{ctx.key}.flags_on.out"
    code = ctx.run(spec["config"].command("test"), cwd=tree, output=output,
                   env=dict(override or {})).returncode
    try:
        outputs.append(output.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        outputs.append("")
    try:
        try:
            return read_report(report), code
        except JUnitError:
            return {}, code
    finally:
        if first is not None:
            try:
                report.write_bytes(first)
            except OSError:
                pass


def _flag_cached(root, spec: dict, gate: str, cached, since: str):
    """The cached record under the flags rule (D10): a project whose flags
    are not on is served as built; on, a cached passing record is served
    only with today's ``settings`` — one measured before, or with another
    configuration, is measured again. The stamp is compared on the stored
    record read here with ``evidence_read`` (WR-flags-story-C2-1: the
    result ``_cached`` builds carries no metrics, so it is no record of what
    was measured). A reading that cannot be said is no silent serve and no
    caller-side failure: the record is measured again, and the job's own
    flags gate fails it by 3.3's row (5.1, WR-flags-story-9,
    WR-flags-story-C1-3). On serve the result carries the record's
    ``metrics.flags`` — at green with this ``--since``'s review items
    (3.3, WR-flags-story-C1-1). A story that names no flag keeps the empty
    scope (WR-flags-story-C1-1), so its cached green record is served the
    same way."""
    if cached is None:
        return None
    from ..flags import story_checks as _flags
    from ..flags.story_checks import FlagsUnmeasured

    try:
        scope = _flags.story_scope(root, spec["story"], spec["config"])
    except FlagsUnmeasured:
        # the job measures, and its flags gate fails the reading out loud
        return None
    if scope is None:
        return cached
    record = evidence_read(root, spec["story"], gate, spec["head"])
    record_metrics = dict(((record or {}).get("metrics") or {}).get("flags") or {})
    if record_metrics.get("settings", "") != _flags.settings_stamp(spec, scope):
        return None
    built = dict(cached)
    metrics = dict(built.get("metrics") or {})
    if gate != "green":
        metrics["flags"] = record_metrics
        built["metrics"] = metrics
        return built
    try:
        items = _flags.review_items(root, spec["story"], since=since, head=spec["head"])
    except FlagsUnmeasured:
        items = _flags.unit_items(root, spec["story"], spec["head"])
    record_metrics["review_items"] = items
    metrics["flags"] = record_metrics
    built["metrics"] = metrics
    return built
