#!/usr/bin/env python3
"""The brownfield proof's checks (E4; plan widen/wave-7/proof-brown.md).

One command that judges what a run of ``tests/e2e/proofs/run.py`` left in a
run directory, again and on demand::

    cd next && uv run --no-sync python -B tests/e2e/proofs/brown_checks.py <D> [--json]

The assertions of the proof's page (``rewrite/spec/packaging/proof-brownfield.md``)
are code here, as functions ``fn(evidence) -> PR.Result`` over the record the
driver leaves and the tracked records the project's stores hold; the command
starts nothing: no session, no driver (D5). It writes nothing. Every ``vsdd``
module is imported inside the function that uses it, so a part of the design
that does not stand yet reads as "not measurable", never as a crash.

Exits: 0 every counted check passed; 1 a check failed or could not measure;
2 the directory is no brownfield run's record (M1 on standard error, no
report printed), or the usage is wrong.

The limit of the reader's bound (K3): a process the project starts in a
session of its own is not ended by the judge and is not waited for.
"""

from __future__ import annotations

import argparse
import ast
import json
import math
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tarfile
import tempfile
from collections import namedtuple
from io import BytesIO
from pathlib import Path

PROOFS = Path(__file__).resolve().parent
NEXT = PROOFS.parents[2]

if __package__ in (None, ""):
    sys.path.insert(0, str(NEXT / "plugins" / "vsdd-factory" / "py"))
    sys.path.insert(0, str(NEXT))

from tests.e2e import probe as PR  # noqa: E402
from tests.e2e.proofs import green_checks as GC  # noqa: E402
from tests.e2e.proofs import record as RC  # noqa: E402

PROOF = "brown"
#: The fast routes (3.2; ``t::tie_routes`` holds this against the shipped
#: route schema's enum less the empty word and ``standard``).
FAST = ("trivial", "bugfix", "hotfix")
#: The routes a stored analysis may name (3.2, B10: "route one of the four
#: words") -- the schema's enum less the empty word; ``t::tie_routes`` holds
#: it against the schema too.
ROUTES = ("standard",) + FAST
#: The scripts of E4, by the run number each is (N2's names).
RUNS = {"brown-ingest": 1, "brown-bare": 2, "brown-import": 3, "brown-hub": 4}
#: The sha256 of each script as the sealed unit ``fix-proof-request-effects``
#: leaves it (the launch's ruling (J2), copied from it: THE SCRIPTS A PROOF IS
#: PLAYED FROM ONCE THAT UNIT AND THIS ONE STAND ON ONE TREE). The check
#: ``record`` reads a record's script against this table, so a leg played
#: from another script, or from the tree's script with a row changed, is no
#: proof; the round that changes a script moves this table.
SCRIPT_DIGESTS = {
    "brown-ingest": "9068a42850fe46d7c33552dea0411fb6017590f2466b650585f6881b0c45ad8d",
    "brown-bare": "c1fa8b05beeba3246814b5652a70dd7611eab585a122e5cc69e141f4392cac7f",
    "brown-import": "95a7e675457baf1b495b9e0749fe26c9c241a435ffd6a13a05241bce9a50ab3e",
    "brown-hub": "fcf6fad20c8c292871e331f77374128c064921cd69a364b9ea4d1fe6da09bc74",
}
#: Where the judge reads the tree's own scripts from ((J7.1)): the tree's
#: ``tests/e2e/proofs/scripts``. A test points it at scripts of its own.
SCRIPTS_DIR = PROOFS / "scripts"

Check = namedtuple("Check", "name fn")

GROUP = "brown"
LINT_SECONDS = 120  # 4.4: the lint run the check itself may make
_STOP_DETAIL_CHARS = 300  # (J4): the stop's detail is read, cut at 300
_STOP_DETAIL_MARK = " [...]"
_SPOKEN_CHARS = 96  # ORCH-1307: a version or a tag's name is cut at 96
_SPOKEN_MARK = " [... {} characters]"
_HEXDIGITS = re.compile(r"[0-9a-f]{40}\Z")
_ROUND = re.compile(r"gate-r(\d+)\Z")


# --------------------------------------------------------------------------
# The result helpers: one shape, names the plan's table gives


def _ok(name: str, text: str) -> PR.Result:
    return PR.Result(name, GROUP, True, text)


def _no(name: str, text: str) -> PR.Result:
    return PR.Result(name, GROUP, False, text)


def _unmeasurable(name: str, why: str) -> PR.Result:
    return PR.Result(name, GROUP, False, f"not measurable: {why}")


class _CannotMeasure(Exception):
    """Why one check cannot measure; its message is the check's text."""


# --------------------------------------------------------------------------
# B0, B0b: the record and the driver's verdict


def check_record(evidence) -> PR.Result:
    """B0: the record is a brownfield run's, its commit 40 hex (N2, N3), and
    the script it names is the tree's own script of that proof, held to the
    digest the judge's table seals (ORCH-751, ruling (J2)) -- so a leg played
    from a rescue script, or from the tree's script with a row changed, is
    no proof."""
    try:
        record = RC.read(evidence.run_dir)
    except (OSError, ValueError) as exc:
        return _unmeasurable("record", str(exc))
    named = str(record.get("proof", ""))
    if named not in RUNS:
        return _no("record", f"the record names the proof {named!r}")
    commit = str(record.get("commit", ""))
    if not _HEXDIGITS.fullmatch(commit):
        return _no("record", f"the record's commit is {commit!r}, not 40 hex")
    script = record.get("script")
    if not isinstance(script, dict) or not isinstance(script.get("path"), str):
        return _no("record", "the record names no script")
    path = script["path"]
    digest = script.get("sha256")
    expected = SCRIPT_DIGESTS[named]
    if not _own_script(path, named) or not isinstance(digest, str) \
            or digest != expected:
        shown = digest if isinstance(digest, str) else "no digest"
        return _no("record",
                   f"the record names the script {path} ({shown}), "
                   f"not the tree's own script of {named} ({expected})")
    return _ok("record", "the record is a brownfield run's")


def _own_script(path: str, proof: str) -> bool:
    """(J2)'s place: an absolute path whose file name is ``<proof>.toml`` and
    whose two folders above are ``scripts`` under ``proofs``, and no part of
    it a ``.`` or ``..`` (a path with ``..`` before the place is not the
    tree's own) -- the tree's own script of that proof, whichever checkout
    the proof was played from."""
    parts = path.replace("\\", "/").split("/")
    return (path.startswith("/") and "." not in parts and ".." not in parts
            and len(parts) >= 4 and parts[-1] == f"{proof}.toml"
            and parts[-2] == "scripts" and parts[-3] == "proofs")


def check_driver_ok(evidence) -> PR.Result:
    """B0b: the driver's verdict read back (RP 3.2): an exit 0 path, the
    origin passed, every counted check of the record ok. Group
    ``enforceable`` (RP 3.2): the promise holds it equal to green's."""
    try:
        record = RC.read(evidence.run_dir)
    except (OSError, ValueError) as exc:
        return PR.Result("driver_ok", "enforceable", False, f"not measurable: {exc}")
    checks = record.get("checks")
    origin = record.get("origin")
    if not isinstance(checks, list) or not isinstance(origin, dict):
        return PR.Result("driver_ok", "enforceable", False,
                         "not measurable: the record's checks or origin is absent")
    state = str(record.get("state", ""))
    stop = record.get("stop") or {}
    stop = stop if isinstance(stop, dict) else {}
    reason = str(stop.get("reason", ""))
    on_exit0_path = (state == "done" and reason == "") or \
                    (state == "stopped" and reason == "until")
    if not on_exit0_path:
        # The driver's stop is read back in its own words (ORCH-744, ruling
        # (J4)): a stop at a release decision that says the cycle is not
        # verified fails with that line, not with a key alone.
        line = f"the run reads {state or 'unknown'} ({reason or 'no reason'})"
        detail = " ".join(str(stop.get("detail", "")).split())
        if detail:
            cut = detail[:_STOP_DETAIL_CHARS]
            if len(detail) > _STOP_DETAIL_CHARS:
                cut += _STOP_DETAIL_MARK
            line = f"{line}: {cut}"
        return PR.Result("driver_ok", "enforceable", False, line)
    origin_state = str(origin.get("state", ""))
    if origin_state != "passed":
        return PR.Result("driver_ok", "enforceable", False,
                         f"the sessions' origin reads {origin_state or 'unmeasured'}")
    bad = [str(one.get("name", "")) for one in checks
           if isinstance(one, dict) and one.get("counted") and not one.get("ok")]
    if bad:
        return PR.Result("driver_ok", "enforceable", False,
                         "the driver's counted check failed: " + ", ".join(bad))
    return PR.Result("driver_ok", "enforceable", True,
                     "the driver's verdict reads back green")


def check_hooks_healthy(evidence) -> PR.Result:
    """B0b: ``PR.GENERAL_CHECKS``'s ``hooks_healthy``, taken by name -- and,
    on its failure, the one sparing the ruling allows (ORCH-508): the
    greenfield judge's own function answers, from its one home, so the two
    judges hold ``hooks_healthy`` equal on a deadline the machine's load
    caused (ORCH-556); the ruling's count of two and its sentence stand in
    that home alone."""
    return GC._check_hooks_healthy(evidence)


def check_caps(evidence) -> PR.Result:
    """B0b: ``PR.GENERAL_CHECKS``'s ``caps``, taken by name."""
    return _general_fn("caps")(evidence)


def _general_fn(name: str):
    """One entry of the public tuple, by name (RP 3.2)."""
    for entry in PR.GENERAL_CHECKS:
        if entry.name == name:
            return entry.fn
    raise KeyError(f"PR.GENERAL_CHECKS holds no {name!r}")


# --------------------------------------------------------------------------
# 3.3, the readers


def cycles(root) -> list[dict]:
    """The cycle records but ``_standing``'s, ordered by ``opened``, then id."""
    from vsdd.state.cycles import cycle_read, cycles_dir

    directory = cycles_dir(root)
    found: list[dict] = []
    if not directory.is_dir():
        return found
    for entry in sorted(directory.iterdir()):
        if not entry.is_dir() or entry.name == "_standing":
            continue
        record = cycle_read(root, entry.name)
        if isinstance(record, dict):
            found.append(record)
    found.sort(key=lambda record: (str(record.get("opened", "")), str(record.get("id", ""))))
    return found


def stages(closure: dict) -> list[tuple[int, dict]]:
    """The ``gate-r<k>`` entries of a closure's ``stages``, by ``k``."""
    stored = closure.get("stages")
    stored = stored if isinstance(stored, dict) else {}
    found: list[tuple[int, dict]] = []
    for key, entry in stored.items():
        matched = _ROUND.fullmatch(str(key))
        if matched and isinstance(entry, dict):
            found.append((int(matched.group(1)), entry))
    found.sort(key=lambda pair: pair[0])
    return found


class _WaveChoice(Exception):
    """Why the plan closure names no one cross wave: no wave holds every
    cross story, or several do. A failure of B13 (the record reads whole:
    the plan scheduled the change badly or across waves), not a reason to
    withhold the measure."""


def _the_cross_wave(waves: dict, cross_stories: set) -> str:
    """The one wave of the plan closure that holds every cross-repository
    story (B13). No wave holding them, or several, is a ``_WaveChoice``: the
    check answers its failure. No cross story at all is not measurable."""
    if not cross_stories:
        raise _CannotMeasure("the cycle holds no cross-repository story")
    holding = sorted(
        str(name) for name, ids in (waves or {}).items()
        if cross_stories <= {str(one) for one in (ids or [])})
    if not holding:
        raise _WaveChoice("no wave of the plan closure holds the cross stories "
                          + ", ".join(sorted(cross_stories)))
    if len(holding) > 1:
        raise _WaveChoice("several waves hold the cross stories: "
                          + ", ".join(holding))
    return holding[0]


def survey_answers(evidence, workflow: str) -> list[dict]:
    """Every survey answer whose workflow is the one asked: the clerk's
    ``StructuredOutput`` result is carried whole in ``tool_input``
    (hook-platform-facts), and ``survey.schema.json`` makes ``workflow`` a
    required key of that answer."""
    answers: list[dict] = []
    for attempt in evidence.attempts:
        for payload in attempt.payloads:
            if not PR.is_survey_payload(payload):
                continue
            tool_input = payload.get("tool_input")
            if not isinstance(tool_input, dict):
                continue
            if str(tool_input.get("workflow", "")) != workflow:
                continue
            answers.append(tool_input)
    return answers


def delivered(root, story: str) -> tuple[bool, dict]:
    """3.2's "delivered": the story done and its closure ``closed``,
    position ``delivered``. The closure is read over every cycle, closed
    ones too, as ``DE.story_done`` reads."""
    from vsdd.state.cycles import closure_read, cycles_dir
    from vsdd.state.decisions import story_done

    closure: dict = {}
    directory = cycles_dir(root)
    if directory.is_dir():
        for entry in sorted(directory.iterdir()):
            if not entry.is_dir():
                continue
            record = closure_read(root, entry.name, "story", story)
            if record is not None:
                closure = record
                break
    done = (story_done(root, story)
            and str(closure.get("state", "")) == "closed"
            and str(closure.get("position", "")) == "delivered")
    return done, closure


def stands_in(text: str, ident: str) -> bool:
    """5.4 (c): the id occurs with no letter, digit, ``.`` or ``-`` on either
    side."""
    pattern = re.compile(r"(?<![A-Za-z0-9.-])" + re.escape(ident) + r"(?![A-Za-z0-9.-])")
    return bool(pattern.search(str(text)))


def mark(record: dict, run_dir: Path) -> tuple[str, str]:
    """The mark (run 1): N11's commit -- the one ref of ``refs/heads`` that
    the one turn of act ``commit`` moved -- and the one file it lays."""
    commits = [turn for turn in record.get("turns") or []
               if isinstance(turn, dict) and turn.get("act") == "commit"]
    if len(commits) != 1:
        raise _CannotMeasure(f"the record holds {len(commits)} turns of act commit")
    turn = commits[0]
    try:
        after = int(turn.get("snapshot") or 0)
    except (TypeError, ValueError) as exc:
        raise _CannotMeasure(f"the commit turn's snapshot is {turn.get('snapshot')!r}") from exc
    before_snap, after_snap = _snapshots(run_dir, after)
    moved = _moved_heads(before_snap, after_snap)
    if len(moved) != 1:
        raise _CannotMeasure(f"{len(moved)} refs of refs/heads moved at the commit")
    sha = moved[0]
    paths = _changed_paths(run_dir / "project", sha)
    if len(paths) != 1:
        raise _CannotMeasure(f"the commit lays {len(paths)} paths")
    return sha, paths[0]


def stood(root, sha: str, marked: tuple[str, str]) -> bool:
    """Whether the file of the mark stands byte for byte at ``sha``. A
    commit ``git`` cannot read is not a changed file: it cannot be measured
    (5.1, "git failing"), so the existence of both commits is asked first."""
    marked_sha, path = marked
    _commit_present(root, sha)
    _commit_present(root, marked_sha)
    at_sha, at_mark = _blob(root, sha, path), _blob(root, marked_sha, path)
    return bool(at_sha) and at_sha == at_mark


def _commit_present(root, sha: str) -> None:
    done = subprocess.run(["git", "cat-file", "-e", f"{sha}^{{commit}}"],
                          cwd=root, capture_output=True, text=True)
    if done.returncode != 0:
        raise _CannotMeasure(f"git cannot read the commit {sha[:8]}: "
                             f"{done.stderr.strip()[:120]}")


def _delta(root, cycle_id: str) -> dict:
    """The cycle's stored change analysis; none stored is not measurable,
    never an empty analysis (B5's and B8's readers)."""
    from vsdd.gates import planlib

    delta = planlib.stored_delta(root, cycle_id)
    if not delta:
        raise _CannotMeasure(f"the cycle {cycle_id} stores no change analysis")
    return delta


def _snapshots(run_dir: Path, after: int) -> tuple[dict, dict]:
    directory = Path(run_dir) / "snapshots"
    taken: dict[int, dict] = {}
    for number in (after - 1, after):
        path = directory / f"{number}.json"
        if not path.is_file():
            raise _CannotMeasure(f"the snapshot {number} is missing")
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as exc:
            raise _CannotMeasure(f"the snapshot {number} does not parse: {exc}") from exc
        if not isinstance(data, dict):
            raise _CannotMeasure(f"the snapshot {number} holds no object")
        taken[number] = data
    return taken[after - 1], taken[after]


def _moved_heads(before: dict, after: dict) -> list[str]:
    heads_before = before.get("heads") or {}
    heads_after = after.get("heads") or {}
    moved = []
    for ref, sha in (heads_after or {}).items():
        if not str(ref).startswith("heads/"):
            continue
        if heads_before.get(ref) != sha:
            moved.append(str(sha))
    return moved


def _changed_paths(project: Path, sha: str) -> list[str]:
    done = subprocess.run(["git", "diff", "--name-only", f"{sha}^", sha],
                          cwd=project, capture_output=True, text=True)
    if done.returncode != 0:
        raise _CannotMeasure(f"git diff refused: {done.stderr.strip()[:120]}")
    return [line for line in done.stdout.splitlines() if line.strip()]


def _blob(root, sha: str, path: str) -> str:
    done = subprocess.run(["git", "rev-parse", f"{sha}:{path}"],
                          cwd=root, capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else ""


# --------------------------------------------------------------------------
# The run's context the checks share


def _config(root):
    from vsdd.config import ConfigError, load

    try:
        return load(Path(root) / ".factory" / "factory.toml")
    except ConfigError as exc:
        raise _CannotMeasure(f"the configuration is not loading: {exc}") from exc


def _baseline(root, name: str):
    from vsdd.gates.baseline import BaselineError, read as read_baseline

    try:
        baseline = read_baseline(root, name)
    except BaselineError as exc:
        raise _CannotMeasure(f"the {name} baseline record cannot serve: {exc}") from exc
    if baseline is None:
        raise _CannotMeasure(f"no {name} baseline record stands")
    return baseline


def _the_standard_cycle(root) -> dict:
    return _the_cycle_of_route(root, "standard")


def _fast_cycles(root) -> list[dict]:
    found = [record for record in cycles(root) if str(record.get("route", "")) in FAST]
    if not found:
        raise _CannotMeasure("no cycle of a fast route stands")
    return found


def _the_cycle_of_route(root, route: str) -> dict:
    found = [record for record in cycles(root) if str(record.get("route", "")) == route]
    if not found:
        raise _CannotMeasure(f"no cycle of route {route} stands")
    return found[-1]


def _lint_findings(root) -> list:
    """The findings of a lint run in the checkout (4.4; only the wave and
    release gates measure lint, so the check runs it itself)."""
    from vsdd.gates.baseline import ReportError, read_sarif, sarif_relative

    config = _config(root)
    command = config.command("lint")
    if not command:
        raise _CannotMeasure("the lint command is unset")
    report = sarif_relative(config, "lint_report")
    if not report:
        raise _CannotMeasure("the lint report is not a SARIF path in the tree")
    import os

    try:
        subprocess.run(
            command, shell=True, cwd=root, capture_output=True,
            env={**os.environ, "UV_OFFLINE": "1"}, timeout=LINT_SECONDS, check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise _CannotMeasure(f"the lint command ran over {LINT_SECONDS} s") from exc
    except OSError as exc:
        raise _CannotMeasure(f"the lint command could not be run: {exc}") from exc
    try:
        return read_sarif(Path(root) / report, root)
    except (ReportError, OSError) as exc:
        raise _CannotMeasure(f"the lint report cannot be read: {exc}") from exc


def _plan_closure(root, cycle_id: str) -> dict:
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, cycle_id, "plan", "")
    if closure is None:
        raise _CannotMeasure(f"the cycle {cycle_id} holds no plan closure")
    return closure


def _integration_head(root, config) -> str:
    """The commit the integration branch names now, without a fetch (D5:
    the command writes nothing): the branch's own tip in local mode, the
    existing remote-tracking ref in ``pr`` mode."""
    data = getattr(config, "data", {})
    data = data if isinstance(data, dict) else {}
    branches = data.get("branches", {})
    branches = branches if isinstance(branches, dict) else {}
    integration = str(branches.get("integration", "develop"))
    delivery = data.get("delivery", {})
    delivery = delivery if isinstance(delivery, dict) else {}
    target = integration
    if str(delivery.get("mode", "pr")) == "pr":
        from vsdd.state.remotes import branch_remote

        choice = branch_remote(root, integration)
        if not choice.ok:
            raise _CannotMeasure(f"the integration branch has no remote: "
                                 f"{choice.message}")
        target = f"refs/remotes/{choice.remote}/{integration}"
    try:
        done = subprocess.run(["git", "rev-parse", target],
                              cwd=root, capture_output=True, text=True)
    except OSError as exc:
        raise _CannotMeasure(f"git could not be run: {exc}") from exc
    if done.returncode != 0:
        raise _CannotMeasure(f"git rev-parse {target} refused: {done.stderr.strip()[:120]}")
    return done.stdout.strip()


def _finding_keys(stage: dict) -> list[str]:
    keys = stage.get("findings")
    keys = keys if isinstance(keys, list) else []
    return [str(one.get("key", "")) for one in keys if isinstance(one, dict)]


def _is_lint_stage(stage: dict) -> bool:
    """5.4 (a): the part after a finding key's last ``/`` is ``lint``."""
    return any(key.rpartition("/")[2] == "lint" for key in _finding_keys(stage))


# --------------------------------------------------------------------------
# Run 1's checks


def check_baseline_lists_lint(evidence) -> PR.Result:
    """B1: the ingest baseline measured the lint part as ``ids`` with a
    finding, the tests as ``ids``, and the specification is approved."""
    root = evidence.project
    from vsdd.state.decisions import spec_approved

    try:
        baseline = _baseline(root, "ingest")
    except _CannotMeasure as exc:
        return _unmeasurable("baseline_lists_lint", str(exc))
    approved, reason = spec_approved(root)
    if not approved:
        return _no("baseline_lists_lint", f"the specification is not approved ({reason})")
    lint = baseline.parts.get("lint")
    if lint is None:
        return _no("baseline_lists_lint", "the baseline holds no lint part")
    if lint.mode != "ids":
        # A part that reads none was never measured: the command is unset
        # (E4, N10's rows) -- a failure naming the part and the command,
        # never a pass and never "not measurable" while the record reads.
        return _no("baseline_lists_lint",
                   f"the lint part reads {lint.mode!r}: set commands.lint and "
                   "commands.lint_report before the ingest")
    if lint.count < 1:
        return _no("baseline_lists_lint",
                   f"the lint part holds {lint.count} findings, one at least is owed")
    tests = baseline.parts.get("tests")
    if tests is None:
        return _no("baseline_lists_lint", "the baseline holds no tests part")
    if tests.mode != "ids":
        return _no("baseline_lists_lint",
                   f"the tests part reads {tests.mode!r}: set commands.test and "
                   "commands.test_report before the ingest")
    return _ok("baseline_lists_lint",
               f"the ingest baseline lists {lint.count} lint finding(s) and the tests")


def check_inherited_passes(evidence) -> PR.Result:
    """B2: every failed ``/lint`` stage of every closure stood at the mark;
    each cycle closed with a version; the report holds the baseline's lint."""
    root = evidence.project
    try:
        record = RC.read(evidence.run_dir)
        baseline = _baseline(root, "ingest")
        marked = mark(record, evidence.run_dir)
        expected = set(baseline.parts["lint"].ids) if "lint" in baseline.parts else set()
        lint_part = baseline.parts.get("lint")
        if lint_part is not None and lint_part.mode != "ids":
            expected = set()
        for cycle in cycles(root):
            if not (cycle.get("closed") and cycle.get("version")):
                return _no("inherited_passes",
                           f"the cycle {cycle.get('id', '?')} is not closed with a version")
        from vsdd.state.cycles import closures_list

        for cycle in cycles(root):
            for closure in closures_list(root, cycle.get("id", "")):
                for _k, stage in stages(closure):
                    state = str(stage.get("state", ""))
                    if state == "failed" and not _finding_keys(stage):
                        # GW.trim_rounds empties older rounds' findings near
                        # the cap: a failed round with none says nothing (4.4).
                        raise _CannotMeasure(
                            "a failed stage of "
                            f"{cycle.get('id', '?')} holds no findings: findings trimmed")
                    if state != "failed" or not _is_lint_stage(stage):
                        continue
                    sha = str(stage.get("sha", ""))
                    if not stood(root, sha, marked):
                        return _no(
                            "inherited_passes",
                            f"a /lint gate failed at {sha[:8]} after the mark's file "
                            "had changed",
                        )
        identities = _lint_findings(root)
        from vsdd.gates.baseline import ident as bl_ident

        report_ids = {bl_ident(one.identity) for one in identities}
        missing = sorted(expected - report_ids)
        if missing:
            # A lint part of mode exit cannot fail a gate (4.4, hence N10):
            # the inherited finding gone is not measurable, never a pass.
            return _unmeasurable(
                "inherited_passes",
                f"the lint report lost the baseline's identity {missing[0][:16]}"
                f" ({len(missing)} gone): the inherited finding is gone (N10)")
    except _CannotMeasure as exc:
        return _unmeasurable("inherited_passes", str(exc))
    except (OSError, ValueError) as exc:
        return _unmeasurable("inherited_passes", str(exc))
    return _ok("inherited_passes",
               f"every failed /lint stage stood at the mark {marked[0][:8]} and the "
               "report holds the baseline's lint")


def check_new_lint_fails(evidence) -> PR.Result:
    """B3: a wave round failed on a ``/lint`` finding where the mark stood,
    and a later round of that wave is ``done`` (D2)."""
    root = evidence.project
    try:
        record = RC.read(evidence.run_dir)
        marked = mark(record, evidence.run_dir)
    except _CannotMeasure as exc:
        return _unmeasurable("new_lint_fails", str(exc))
    except (OSError, ValueError) as exc:
        return _unmeasurable("new_lint_fails", str(exc))
    saw_failed_lint = False
    from vsdd.state.cycles import closures_list

    try:
        every = [(cycle, closure) for cycle in cycles(root)
                 for closure in closures_list(root, cycle.get("id", ""))
                 if str(closure.get("workflow", "")) == "wave"]
        for cycle, closure in every:
            rounds = stages(closure)
            if not rounds:
                raise _CannotMeasure(
                    f"the wave closure of {cycle.get('id', '?')} holds no stages")
            for index, (_k, stage) in enumerate(rounds):
                state = str(stage.get("state", ""))
                if state == "failed" and not _finding_keys(stage):
                    # GW.trim_rounds empties older rounds' findings near the
                    # cap: a failed round with none says nothing (4.4).
                    raise _CannotMeasure(
                        f"the failed round {_k} of {cycle.get('id', '?')} holds no "
                        "findings: findings trimmed")
                if state != "failed" or not _is_lint_stage(stage):
                    continue
                sha = str(stage.get("sha", ""))
                if not stood(root, sha, marked):
                    return _no("new_lint_fails",
                               f"the wave failed on /lint at {sha[:8]}, where the mark's "
                               "file had changed: that failure is not the new one")
                saw_failed_lint = True
                later_done = [k for k, later in rounds[index + 1:]
                              if str(later.get("state", "")) == "done"]
                if not later_done:
                    return _no("new_lint_fails",
                               "no round of the wave is done after the /lint failure")
        if not saw_failed_lint:
            return _no("new_lint_fails",
                       "no wave round failed on a /lint finding where the mark stood")
    except _CannotMeasure as exc:
        return _unmeasurable("new_lint_fails", str(exc))
    return _ok("new_lint_fails",
               f"a wave round failed on /lint at the mark {marked[0][:8]} and a later "
               "round is done")


def check_verify_delta(evidence) -> PR.Result:
    """B4: ``verify`` ran in delta scope, and the cycles' baselines descend."""
    root = evidence.project
    answers = survey_answers(evidence, "verify")
    if not answers:
        return _unmeasurable("verify_delta", "the record holds no verify survey answer")
    for tool_input in answers:
        config = tool_input.get("config")
        frame = config.get("frame") if isinstance(config, dict) else None
        frame = frame if isinstance(frame, dict) else {}
        value = frame.get("first_release")
        if not isinstance(value, bool):
            return _unmeasurable(
                "verify_delta", "the verify answer's first_release is no boolean")
        if value is not False:
            return _no("verify_delta",
                       "the verify survey ran in whole scope: first_release is true")
    found = cycles(root)
    for index, cycle in enumerate(found):
        baseline = str(cycle.get("baseline", ""))
        if index == 0:
            if baseline != "ingest":
                return _no("verify_delta", f"the first cycle's baseline is {baseline!r}")
        else:
            previous = str(found[index - 1].get("version", ""))
            if baseline != previous:
                return _no(
                    "verify_delta",
                    f"the cycle {cycle.get('id', '?')} baselines {baseline!r}, not the "
                    f"previous cycle's version {previous!r}")
    fast = sorted({str(one.get("route", "")) for one in found
                   if str(one.get("route", "")) in FAST})
    fast_words = (f" (the cycles' routes read as the records store them: "
                  f"{', '.join(fast)})" if fast else "")
    return _ok("verify_delta",
               f"{len(answers)} verify answer(s), all in delta scope{fast_words}")


def check_coverage_untouched(evidence) -> PR.Result:
    """B5: the plan asked no story for the untouched recovered contracts."""
    root = evidence.project
    from vsdd.gates import planlib
    from vsdd.state.cycles import closure_read
    from vsdd.state.catalogue import entries

    try:
        baseline = _baseline(root, "ingest")
        cycle = _the_standard_cycle(root)
        cycle_id = str(cycle.get("id", ""))
        closure = closure_read(root, cycle_id, "plan", "")
        if closure is None:
            return _no("coverage_untouched", f"the cycle {cycle_id} holds no plan closure")
        if str(closure.get("state", "")) != "closed":
            return _no("coverage_untouched", f"the plan gate of {cycle_id} is not closed")
        delta = _delta(root, cycle_id)
        changed = {str(one) for one in delta.get("contracts_changed") or ()}
        added = {str(one) for one in delta.get("contracts_added") or ()}
        recovered = {str(one) for one in baseline.contracts}
        untouched = {one for one in recovered if one not in changed and one not in added}
        if not untouched:
            return _unmeasurable(
                "coverage_untouched", "no recovered contract is untouched (N12)")
        universe = recovered | {str(entry.id or "") for entry in entries(root, "contract")}
        stories = planlib.stories_of(root, cycle_id)
        for story in stories:
            meta = story["meta"]
            if str(meta.get("kind", "")) == "chore":
                continue
            text = _read_story(root, story["rel"])
            cited = [one for one in universe if stands_in(text, one)]
            if not cited:
                continue  # a story with no contract id at all is not judged
            ununtouched = [one for one in cited if one not in untouched]
            if not ununtouched:
                return _no("coverage_untouched",
                           f"the story {story['id']} stands for untouched contracts alone "
                           f"({', '.join(sorted(cited)[:3])})")
    except _CannotMeasure as exc:
        return _unmeasurable("coverage_untouched", str(exc))
    return _ok("coverage_untouched",
               f"{len(untouched)} untouched contract(s), none of them a story's whole case")


def _read_story(root, rel: str) -> str:
    path = Path(root) / str(rel)
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise _CannotMeasure(f"the story {rel} cannot be read: {exc}") from exc


def check_fast_story_delivered(evidence) -> PR.Result:
    """B6: a fast-route story, admitted and delivered, its merge on the
    integration branch."""
    root = evidence.project
    from vsdd.gates import planlib
    from vsdd.state import worktrees as WT

    try:
        fast = _fast_cycles(root)
        config = _config(root)
        integration = _integration_head(root, config)
    except _CannotMeasure as exc:
        return _unmeasurable("fast_story_delivered", str(exc))
    named: list[str] = []
    for cycle in fast:
        cycle_id = str(cycle.get("id", ""))
        for story in planlib.stories_of(root, cycle_id):
            meta = story["meta"]
            if str(meta.get("kind", "")) == "chore":
                continue
            named.append(str(story["id"]))
            if not planlib.admitted_by(root, cycle_id, str(story["id"])):
                return _no("fast_story_delivered",
                           f"the story {story['id']} is not admitted")
            done, closure = delivered(root, str(story["id"]))
            if not done:
                return _no("fast_story_delivered",
                           f"the story {story['id']} is not delivered")
            merged = str((closure.get("delivery") or {}).get("merged_sha", ""))
            if not merged or not WT.is_ancestor(root, merged, integration):
                return _no("fast_story_delivered",
                           f"the story {story['id']}'s merge {merged[:8]} is off the "
                           f"integration branch ({integration[:8]})")
    if not named:
        return _no("fast_story_delivered",
                   "the fast cycles hold no story but chores")
    return _ok("fast_story_delivered",
               f"the fast story {named[0]} is admitted and delivered on the "
               "integration branch")


# --------------------------------------------------------------------------
# Run 2's checks


def check_readiness_scheduled(evidence) -> PR.Result:
    """B7: the harness and the CI readiness each scheduled exactly one chore.
    Where a fast-route cycle holds no plan closure -- a fast-route cycle
    never does, the feature run writes the readiness chores itself (ORCH-595,
    ruling (A)) -- the readiness is read off the cycle's own records as the
    product stores it: the feature closure's stages hold the key
    ``readiness-<need>`` with state ``done`` (the analysis lists a need in
    ``delta.readiness`` only while the lack stands, so it is not asked), and
    exactly one story of the cycle is a chore of that need's method, admitted
    or named by that stage. The check says which route it read. A standard
    cycle's plan closure is the seal's own reading: where none stands, the
    check is not measurable, as on the sealed commit."""
    root = evidence.project
    from vsdd.gates import planlib

    found = cycles(root)
    if not found:
        return _unmeasurable("readiness_scheduled", "the run holds no cycle")
    first = found[0]
    cycle_id = str(first.get("id", ""))
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, cycle_id, "plan", "")
    route = str(first.get("route", ""))
    fast_words = ""
    feature_closure = None
    waves: dict = {}
    if closure is None and route in FAST:
        # The feature run's own records hold the readiness: its closure's
        # stages are keyed readiness-<need> (ORCH-595, ruling (A)).
        feature_closure = closure_read(root, cycle_id, "feature", "")
        fast_words = f", read off the fast route ({route})"
    elif closure is None:
        return _unmeasurable("readiness_scheduled",
                             f"the cycle {cycle_id} holds no plan closure")
    else:
        waves = closure.get("waves") or {}
    stories = planlib.stories_of(root, cycle_id)
    for need in ("harness", "ci"):
        method = planlib.READINESS[need]
        matches = [story for story in stories
                   if planlib.impl_method(story["meta"]) == method]
        if len(matches) != 1:
            return _no("readiness_scheduled",
                       f"the need {need} holds {len(matches)} stories of method "
                       f"{method!r}, exactly one is owed")
        story = matches[0]
        if str(story["meta"].get("kind", "")) != "chore":
            return _no("readiness_scheduled",
                       f"the story {story['id']} of the need {need} is no chore")
        if closure is None:
            # The feature run's own step: the feature closure's stages hold
            # the key readiness-<need>, done (ORCH-595, ruling (A)).
            if not _staged_readiness(feature_closure, need):
                stored = (feature_closure or {}).get("stages")
                stored = stored if isinstance(stored, dict) else {}
                stage = stored.get(f"readiness-{need}")
                word = (str(stage.get("state", "")) if isinstance(stage, dict)
                        else "absent")
                return _no("readiness_scheduled",
                           f"the need {need} holds no done stage "
                           f"readiness-{need}, its stage reads {word!r}")
        wave_member = any(str(story["id"]) in (ids or []) for ids in waves.values())
        admitted = planlib.admitted_by(root, cycle_id, str(story["id"]))
        named = _stage_names(feature_closure, need, str(story["id"]))
        if not wave_member and not admitted and not named:
            owed = ("named by its readiness stage" if closure is None
                    else "in a wave")
            return _no("readiness_scheduled",
                       f"the chore {story['id']} of the need {need} is neither "
                       f"admitted nor {owed}")
    return _ok("readiness_scheduled",
               f"harness and ci each hold one admitted-or-scheduled chore"
               f"{fast_words}")


def _staged_readiness(feature_closure: dict, need: str) -> bool:
    """Whether the feature closure's stages hold the readiness ``need``'s own
    step -- the key ``readiness-<need>``, as the feature run stores it --
    with state ``done`` (ORCH-595, ruling (A))."""
    stored = (feature_closure or {}).get("stages")
    stored = stored if isinstance(stored, dict) else {}
    stage = stored.get(f"readiness-{need}")
    return isinstance(stage, dict) and str(stage.get("state", "")) == "done"


def _stage_names(feature_closure: dict, need: str, story_id: str) -> bool:
    """Whether the readiness ``need``'s own stage of the feature closure
    names the story -- among its ``artifacts`` -- so the chore stands
    accounted by the step that did it."""
    stored = (feature_closure or {}).get("stages")
    stored = stored if isinstance(stored, dict) else {}
    stage = stored.get(f"readiness-{need}")
    if not isinstance(stage, dict):
        return False
    artifacts = stage.get("artifacts")
    return isinstance(artifacts, list) and story_id in (str(one) for one in artifacts)


def check_second_cycle_no_ci(evidence) -> PR.Result:
    """B8 (P3REQ-03): the second cycle schedules no CI story."""
    root = evidence.project
    from vsdd.gates import planlib
    from vsdd.delivery import checks as delivery_checks

    found = cycles(root)
    if len(found) < 2:
        return _unmeasurable("second_cycle_no_ci",
                             f"the run holds {len(found)} cycle(s), two are owed (N12)")
    first, second = found[0], found[1]
    first_id, second_id = str(first.get("id", "")), str(second.get("id", ""))
    try:
        config = _config(root)
    except _CannotMeasure as exc:
        return _unmeasurable("second_cycle_no_ci", str(exc))
    stories = [story for story in planlib.stories_of(root, first_id)
               if planlib.impl_method(story["meta"]) == planlib.READINESS["ci"]]
    if not stories:
        return _unmeasurable("second_cycle_no_ci",
                             f"the first cycle {first_id} holds no ci chore")
    done, _closure = delivered(root, str(stories[0]["id"]))
    if not done:
        return _unmeasurable("second_cycle_no_ci",
                             f"the first cycle's ci chore {stories[0]['id']} did not deliver")
    if not delivery_checks.ci_required(root, config):
        return _no("second_cycle_no_ci", "the delivery's ci_required reads false")
    delivery = config.data.get("delivery") if isinstance(config.data, dict) else {}
    reads = (delivery or {}).get("ci", "")
    if str(reads) != "none":
        return _no("second_cycle_no_ci", f"[delivery] ci reads {reads!r}, not none")
    try:
        delta = _delta(root, second_id)
    except _CannotMeasure as exc:
        return _unmeasurable("second_cycle_no_ci", str(exc))
    for story in planlib.stories_of(root, second_id):
        if planlib.impl_method(story["meta"]) == planlib.READINESS["ci"]:
            return _no("second_cycle_no_ci",
                       f"the second cycle holds the ci story {story['id']}")
    for entry in delta.get("readiness") or []:
        if isinstance(entry, dict) and str(entry.get("need", "")) == "ci":
            return _no("second_cycle_no_ci",
                       "the second cycle's analysis asks for the readiness ci")
    route = str(second.get("route", ""))
    fast_words = (f", read off the fast route ({route})"
                  if route in FAST and not _plan_closure_stands(root, second_id) else "")
    return _ok("second_cycle_no_ci",
               f"the first cycle's ci chore delivered and the second asks for no "
               f"CI{fast_words}")


def _plan_closure_stands(root, cycle_id: str) -> bool:
    from vsdd.state.cycles import closure_read

    return closure_read(root, cycle_id, "plan", "") is not None


# --------------------------------------------------------------------------
# Run 3's checks


def _import_turn(record: dict) -> dict:
    turns = [turn for turn in record.get("turns") or []
             if isinstance(turn, dict) and turn.get("act") == "terminal"
             and str(turn.get("prompt", "")).startswith("vsdd import")]
    if len(turns) != 1:
        raise _CannotMeasure(f"the record holds {len(turns)} terminal vsdd import turns")
    return turns[0]


def _import_report(root) -> dict:
    path = Path(root) / ".factory" / "local" / "import-report.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise _CannotMeasure(f"the import report cannot be read: {exc}") from exc
    except ValueError as exc:
        raise _CannotMeasure(f"the import report does not parse: {exc}") from exc
    if not isinstance(data, dict):
        raise _CannotMeasure("the import report holds no object")
    if not isinstance(data.get("requests"), list):
        raise _CannotMeasure("the import report's requests is no list")
    return data


def _snapshot_status(run_dir: Path, number: int) -> dict:
    path = Path(run_dir) / "snapshots" / f"{number}.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise _CannotMeasure(f"the snapshot {number} cannot be read: {exc}") from exc
    except ValueError as exc:
        raise _CannotMeasure(f"the snapshot {number} does not parse: {exc}") from exc
    status = data.get("status") if isinstance(data, dict) else None
    return status if isinstance(status, dict) else {}


def check_import_route(evidence) -> PR.Result:
    """B9 (S5): after the import the route is ``feature`` on the request the
    report queued, ``done`` when it queued none."""
    root = evidence.project
    try:
        record = RC.read(evidence.run_dir)
        report = _import_report(root)
        turn = _import_turn(record)
        status = _snapshot_status(evidence.run_dir, int(turn.get("snapshot") or 0))
    except _CannotMeasure as exc:
        return _unmeasurable("import_route", str(exc))
    except (OSError, ValueError) as exc:
        return _unmeasurable("import_route", str(exc))
    state = str(report.get("state", ""))
    if state not in ("imported", "finished"):
        return _no("import_route", f"the import's state reads {state!r}")
    requests = [str(one.get("id")) for one in report.get("requests") or []
                if isinstance(one, dict) and one.get("id")]
    nxt = status.get("next") or {}
    if not isinstance(nxt, dict):
        return _no("import_route", "the snapshot's next is no object")
    if requests:
        if str(nxt.get("kind", "")) != "workflow" or str(nxt.get("command", "")) != "feature":
            return _no("import_route",
                       f"the import queued {requests[0]}, and next reads "
                       f"{json.dumps(nxt, sort_keys=True)[:160]}")
        asked = str(((nxt.get("args") or {}).get("request")) or "")
        if asked not in requests:
            return _no("import_route",
                       f"next asks for the request {asked!r}, the report queues "
                       f"{requests}")
        try:
            cycle = _the_last_cycle(root)
        except _CannotMeasure as exc:
            # the answer is the check's own, under the group brown -- never
            # the shared runner's repr with no group (ORCH-454)
            return _unmeasurable("import_route", str(exc))
        if str(cycle.get("request", "")) != asked:
            return _no("import_route",
                       f"the cycle {cycle.get('id', '?')} carries the request "
                       f"{cycle.get('request')!r}, not {asked!r}")
        if str(cycle.get("baseline", "")) != "import":
            return _no("import_route",
                       f"the cycle {cycle.get('id', '?')} baselines "
                       f"{cycle.get('baseline')!r}, not import")
        return _ok("import_route", f"the route is feature on the request {asked}")
    if str(nxt.get("kind", "")) != "done":
        return _no("import_route",
                   f"the import queued nothing, and next reads "
                   f"{json.dumps(nxt, sort_keys=True)[:160]}")
    return _ok("import_route", "the import queued nothing and the route is done")


def _the_last_cycle(root) -> dict:
    found = cycles(root)
    if not found:
        raise _CannotMeasure("the run holds no cycle")
    return found[-1]


def check_import_feature_delivered(evidence) -> PR.Result:
    """B10: the imported feature took a route of the four words, and a story
    of the cycle was admitted, delivered, with its merge on the target; a
    cycle that admitted no story answers not ok (ORCH-1432), for the walk
    over no story is not a delivery."""
    root = evidence.project
    from vsdd.gates import planlib
    from vsdd.state import worktrees as WT

    try:
        cycle = _the_last_cycle(root)
        delta = _delta(root, str(cycle.get("id", "")))
        config = _config(root)
        integration = _integration_head(root, config)
    except _CannotMeasure as exc:
        return _unmeasurable("import_feature_delivered", str(exc))
    cycle_id = str(cycle.get("id", ""))
    route = str(delta.get("route", ""))
    if route not in ROUTES:
        return _no("import_feature_delivered",
                   f"the stored route reads {route!r}, one of {ROUTES} is owed")
    delivered_seen = False
    for story in planlib.stories_of(root, cycle_id):
        if str(story["meta"].get("kind", "")) == "chore":
            continue
        if not planlib.admitted_by(root, cycle_id, str(story["id"])):
            continue
        done, closure = delivered(root, str(story["id"]))
        if not done:
            return _no("import_feature_delivered",
                       f"the admitted story {story['id']} is not delivered")
        merged = str((closure.get("delivery") or {}).get("merged_sha", ""))
        if not merged or not WT.is_ancestor(root, merged, integration):
            return _no("import_feature_delivered",
                       f"the story {story['id']}'s merge {merged[:8]} is off the "
                       "integration branch")
        delivered_seen = True
    if not delivered_seen:
        return _no("import_feature_delivered",
                   f"the cycle {cycle_id} admitted no story")
    return _ok("import_feature_delivered", f"the route is {route} and the story delivered")


# --------------------------------------------------------------------------
# Run 4's checks (P3REQ-05 part 9)


def _hub():
    """The hub state the checks read, imported here (hub-state, wave 4)."""
    from vsdd.hub import names as hub_names
    from vsdd.state import hub as SH

    return hub_names, SH


def _hub_level_ingest(runs) -> tuple[bool, str]:
    """B11's count, in one place (plan 3.2: of the runs with ``parent`` ``""
    exactly one, its ``repository`` ``""``). Every ingest run without a
    parent counts, whatever its repository -- a member's own ingest run
    names the member as its ``repository`` (launch notes, item 4). An
    earlier one is counted out only when a takeover ended it:
    ``locks._take_over`` ends the dead run with the stamp its successor's
    ``_fresh_run`` was opened with, so the dead run's ``ended`` equals the
    next parentless run's ``start``. A run that ended on its own before the
    next began stands beside it: two ingests, a failure."""
    tops = [one for one in runs if str(one.get("parent", "")) == ""]
    tops = sorted(tops, key=lambda one: (str(one.get("start", "")), str(one.get("id", ""))))
    kept = []
    for index, one in enumerate(tops):
        taken_over = (index + 1 < len(tops)
                      and str(one.get("ended", "")) != ""
                      and str(one.get("ended", "")) == str(tops[index + 1].get("start", "")))
        if not taken_over:
            kept.append(one)
    if len(kept) != 1:
        return False, (f"{len(kept)} ingest runs without a parent stand, "
                       "exactly one is owed")
    hub = kept[0]
    if str(hub.get("repository", "")) != "":
        return False, (f"the one ingest run without a parent names the repository "
                       f"{str(hub.get('repository'))!r}, the hub's own is owed")
    return True, "one ingest run without a parent stands, and it is the hub's"


def check_hub_ingested_both(evidence) -> PR.Result:
    """B11 (P3REQ-05 part 9): one ingest baselined every member."""
    root = evidence.project
    from vsdd.state import runs as RU
    from vsdd.state.decisions import decision_status, decisions_list

    try:
        hub_names, SH = _hub()
        config = _config(root)
    except _CannotMeasure as exc:
        return _unmeasurable("hub_ingested_both", str(exc))
    except ImportError as exc:
        return _unmeasurable("hub_ingested_both", f"vsdd.state.hub is not importable: {exc}")
    members = [str(one) for one in hub_names(config)]
    if len(members) < 2:
        return _no("hub_ingested_both", f"the hub names {len(members)} member(s)")
    for member in members:
        if not SH.baselined(root, member):
            return _no("hub_ingested_both", f"the member {member} is not baselined")
    decisions = decisions_list(root, cycle="_standing", kind="spec")
    approved = [one for one, _record in decisions
                if decision_status(root, one) == "approved"]
    if len(decisions) != 1 or not approved:
        return _no("hub_ingested_both",
                   f"{len(decisions)} spec decision(s) at the standing cycle, "
                   f"{len(approved)} of them approved: exactly one approved one is owed")
    runs = RU.runs_list(root, workflow="ingest")
    one_of_them, text = _hub_level_ingest(runs)
    if not one_of_them:
        return _no("hub_ingested_both", text)
    return _ok("hub_ingested_both",
               f"one ingest run baselined {len(members)} members: {', '.join(members)}")


def check_hub_one_story_each(evidence) -> PR.Result:
    """B12: the cross-repository change yielded one story a member."""
    root = evidence.project
    from vsdd.gates import planlib

    try:
        cycle = _the_last_cycle(root)
        delta = _delta(root, str(cycle.get("id", "")))
    except _CannotMeasure as exc:
        return _unmeasurable("hub_one_story_each", str(exc))
    cycle_id = str(cycle.get("id", ""))
    cross = [str(one) for one in delta.get("cross_repo") or []]
    if len(cross) < 2:
        return _no("hub_one_story_each",
                   f"the stored delta names {len(cross)} cross-repository member(s)")
    stories = planlib.stories_of(root, cycle_id)
    for member in cross:
        theirs = [story for story in stories
                  if str(story["meta"].get("repo", "")) == member
                  and str(story["meta"].get("kind", "")) != "chore"]
        if len(theirs) != 1:
            return _no("hub_one_story_each",
                       f"the member {member} holds {len(theirs)} stories, exactly one "
                       "is owed")
    return _ok("hub_one_story_each",
               f"each of {', '.join(cross)} holds exactly one story of the change")


def check_hub_wave_closes_with_both(evidence) -> PR.Result:
    """B13: the wave of the cross stories closes when both members' parts close."""
    root = evidence.project
    from vsdd.gates import planlib
    from vsdd.state.store import StoreError, StoreRefused

    try:
        _names, SH = _hub()
        cycle = _the_last_cycle(root)
    except _CannotMeasure as exc:
        return _unmeasurable("hub_wave_closes_with_both", str(exc))
    except ImportError as exc:
        return _unmeasurable("hub_wave_closes_with_both",
                             f"vsdd.state.hub is not importable: {exc}")
    cycle_id = str(cycle.get("id", ""))
    try:
        delta = _delta(root, cycle_id)
        cross = [str(one) for one in delta.get("cross_repo") or []]
        closure = _plan_closure(root, cycle_id)
        waves = closure.get("waves") or {}
        stories = planlib.stories_of(root, cycle_id)
        cross_stories = {str(story["id"]) for story in stories
                         if str(story["meta"].get("kind", "")) != "chore"
                         and str(story["meta"].get("repo", "")) in set(cross)}
        wave_id = _the_cross_wave(waves, cross_stories)
        parts = SH.wave_parts(root, cycle_id, wave_id)
    except _WaveChoice as exc:
        return _no("hub_wave_closes_with_both", str(exc))
    except _CannotMeasure as exc:
        return _unmeasurable("hub_wave_closes_with_both", str(exc))
    except (StoreRefused, StoreError) as exc:  # a state refusal of the hub store
        return _unmeasurable("hub_wave_closes_with_both", f"wave_parts refused: {exc}")
    members_wave = sorted(cross_stories)
    by_member = {str(repo): part for repo, part in (parts or [])}
    for member in cross:
        if member not in by_member:
            return _no("hub_wave_closes_with_both",
                       f"the wave holds no part of the member {member}")
        part = by_member[member]
        if part is None or str(part.get("state", "")) != "closed":
            return _no("hub_wave_closes_with_both",
                       f"the part of {member} is not closed")
    for story in members_wave:
        done, _found = delivered(root, story)
        if not done:
            return _no("hub_wave_closes_with_both", f"the story {story} is not delivered")
    return _ok("hub_wave_closes_with_both",
               f"the wave {wave_id} closed with a part apiece for {', '.join(cross)}")


# --------------------------------------------------------------------------
# The requests' effects (row 80's brownfield twin, ORCH-783; the reader's
# answers are the rulings (J7.2), (J7.3) and (J7.11))


#: The sentence of a passed hub proof (row 90's term (1), (J7.5)), word for
#: word: the run brown-hub's passing line ends with it, no other run's line
#: carries it, and a failing line never does.
HUB_PASSED_SENTENCE = ("a passed hub proof says that the released api holds the median "
                       "in its summary and says nothing of the report: the script names "
                       "the api half's effect alone")

#: A test effect's bound ((J7.3)): 120 seconds; a test makes it shorter.
CALL_SECONDS = 120

_REQUEST_BEGINNING = "/vsdd-factory:feature"
_IMPORT_WORDS = ("vsdd", "import")

#: The child of (J7.3): its answer travels by a file whose path it is handed,
#: as its last act; what the project prints goes to the null device and is
#: not read. An exception of the project's own code, at the import or in the
#: call, is an answer the child writes; a SystemExit of the project's code
#: ends the child, whose exit code the judge then reads. A returned value
#: travels only where it is made of None, bool, int, float, str, list and
#: dict with str keys, by its exact type, recursively, a depth bound held and
#: a value that holds itself refused; anything else travels as
#: ``{"kind": "unreadable", "type": ...}`` and the check fails before any
#: comparison, naming the type and never the repr -- a default repr carries
#: the object's address, and two plays of one tree would then answer
#: different words ((K2), ORCH-981, widen-proof-brown-r4-C2-1). The same
#: unreadable answer carries an admitted value the encoder still refuses,
#: as an int past the interpreter's int-to-text limit (ORCH-838). A
#: ``message_not_of`` comparator is the judge's own: the judge evaluates the
#: script's expression in its own process, in fresh globals, and the child
#: computes no comparator and writes no ``not_of_message`` -- the project's
#: code runs in the child between the child's readings, where it could
#: answer for the pair, so a key of that name in an answer is read by no
#: one (ORCH-1073, ruling (L1)).
_CHILD_SOURCE = '''\
import json, os, sys
sys.path.insert(0, os.getcwd())


def _traveling(value, depth=0, seen=None):
    # Whether the value travels as a returned value: made of None, bool,
    # int, float, str, list and dict with str keys alone, each by its exact
    # type, recursively, no cycle and no nesting past the bound.
    if depth > 100:
        return False
    if value is None or type(value) in (bool, int, float, str):
        return True
    if seen is None:
        seen = frozenset()
    if id(value) in seen:
        return False
    if type(value) is list:
        walked = seen | {id(value)}
        return all(_traveling(one, depth + 1, walked) for one in value)
    if type(value) is dict:
        walked = seen | {id(value)}
        return all(type(key) is str and _traveling(one, depth + 1, walked)
                   for key, one in value.items())
    return False


answer_path, module, call = sys.argv[1], sys.argv[2], sys.argv[3]
try:
    namespace = {}
    exec("import " + module + " as the_module", namespace)
    namespace = vars(namespace["the_module"])
except Exception as failed:
    with open(answer_path, "w") as travel:
        json.dump({"kind": "import", "class": type(failed).__name__,
                   "message": str(failed)}, travel)
    raise SystemExit(0)
answer = {"kind": "returned", "value": None}
try:
    answer["value"] = eval(call, namespace)
except Exception as raised:
    answer = {"kind": "raised", "class": type(raised).__name__,
              "bases": [one.__name__ for one in type(raised).__mro__
                        if one is not type(raised) and one is not object],
              "message": str(raised)}
if answer.get("kind") == "returned" and not _traveling(answer["value"]):
    answer = {"kind": "unreadable", "type": type(answer["value"]).__name__}
try:
    with open(answer_path, "w") as travel:
        json.dump(answer, travel)
except (ValueError, OverflowError, RecursionError):
    # An admitted value the encoder still refuses -- an int past the
    # interpreter's int-to-text limit, say -- travels as unreadable too,
    # named by its type (ORCH-838): no crash of the child is read instead.
    with open(answer_path, "w") as travel:
        json.dump({"kind": "unreadable",
                   "type": type(answer.get("value")).__name__}, travel)
'''


class _EffectFail(Exception):
    """Why one effect cannot be read as met or not met; its message is named
    in the check's failing line."""


def _temp_parent() -> str:
    """Where the judge's effect folders are made; a test points it at its
    own, to hold that a bound's end leaves nothing behind."""
    return tempfile.gettempdir()


def _defines_plain(tree: ast.AST, name: str) -> bool:
    """Whether the module body holds a plain ``def`` of the name ((J7.11)):
    an ``async def``, a method, a nested def, a name bound by assignment or
    by import is no definer. One function serves the finder and the file
    form's ``defines``."""
    return any(isinstance(node, ast.FunctionDef) and node.name == name
               for node in tree.body)


def _typed_request(row: dict) -> bool:
    """The row's text, after leading white space, begins the request
    command. This, and the import row's two words below, is all the check
    ever reads of a row's text: no word of a request is its effect."""
    return str(row.get("text", "")).lstrip().startswith(_REQUEST_BEGINNING)


def _import_row(row: dict) -> bool:
    """The import's row: act ``terminal`` whose first two words are
    ``vsdd import`` (row 90's (i1)); the import queues a request, and the
    script names what its answer looks like."""
    words = str(row.get("text", "")).split()
    return str(row.get("act", "")) == "terminal" and tuple(words[:2]) == _IMPORT_WORDS


def _effect_rows(proof: str) -> list[dict]:
    """The script's rows that owe an effect, in the script's own order: the
    typed requests and the import's row of the tree's own script, read as
    TOML ((J7.1), never through the loader). Each carries the ordinal of its
    phase among the phases that hold a request, for the cycle's sake."""
    import tomllib

    path = SCRIPTS_DIR / f"{proof}.toml"
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        raise _CannotMeasure(f"the script of {proof} cannot be read as TOML: "
                             f"{exc}") from exc
    rows: list[dict] = []
    request_phases = 0
    for phase in data.get("phase") or []:
        mine = [row for row in (phase.get("open") or [])
                if isinstance(row, dict) and (_typed_request(row) or _import_row(row))]
        if mine:
            for row in mine:
                rows.append({"phase": request_phases, "row": row})
            request_phases += 1
    return rows


def _the_cycle_for(root, entry: dict, proof: str) -> dict:
    """The cycle whose release the effect is read in ((J7.4)): for a typed
    request the cycle its phase opened, the cycle records in their order;
    for the import's row the run's last cycle, the one B10 reads. No cycle
    the phase could have opened is a missing record: not measurable."""
    if _import_row(entry["row"]):
        return _the_last_cycle(root)
    found = cycles(root)
    index = entry["phase"]
    if index >= len(found):
        raise _CannotMeasure(f"the phase {index} of {proof} opened no cycle")
    return found[index]


def _spoken(word: str) -> str:
    """A word a project's own run wrote -- a cycle's version, a tag's name
    or a tag format -- as a sentence carries it (ORCH-1307): every
    character that cannot be printed stands in repr's marked form, and a
    word past the bound is cut with its length said. The word decides the
    ref git is asked for; only the sentence that names it is marked, so two
    plays of one tree still answer one line, and whoever reads a proof reads
    no line a project's word could break."""
    word = str(word)
    if len(word) > _SPOKEN_CHARS:
        return repr(word[:_SPOKEN_CHARS])[1:-1] + _SPOKEN_MARK.format(len(word))
    return repr(word)[1:-1]


def _the_tags_commit(repo: Path, tag: str) -> str:
    """The commit the release tag names, read by the tag's exact ref path
    (ORCH-1089, ruling (L8)): ``git show-ref --verify --hash`` of
    ``refs/tags/<tag>`` -- the tag is a ref's exact name, no revision
    syntax, no describe name, no abbreviation, no branch of that name; the
    ``--`` ends the options, so the ref path that follows is read as a
    name. The answer counts only where it is forty hex, and it is peeled
    from the hash alone, with replace refs off, so the commit is the tag's
    own; every read of the released tree goes through this reader. Exit 1,
    and a ref that is not valid, answer that the tag does not resolve;
    every other failure of git is named."""
    shown = subprocess.run(
        ["git", "show-ref", "--verify", "--hash", "--", f"refs/tags/{tag}"],
        cwd=repo, capture_output=True)
    name = shown.stdout.decode("utf-8", "replace").strip()
    err = shown.stderr.decode("utf-8", "replace")
    if shown.returncode == 1 or "not a valid ref" in err:
        raise _EffectFail(f"the tag {_spoken(tag)} does not resolve")
    if shown.returncode != 0:
        raise _EffectFail(f"git show-ref of the tag {_spoken(tag)} refused: "
                          f"{err.strip()[:120]}")
    if not _HEXDIGITS.match(name):
        raise _EffectFail(f"the tag {_spoken(tag)} does not resolve")
    peeled = subprocess.run(
        ["git", "--no-replace-objects", "rev-parse", "--verify", "--quiet",
         f"{name}^{{commit}}"], cwd=repo, capture_output=True)
    commit = peeled.stdout.decode("utf-8", "replace").strip()
    peel_err = peeled.stderr.decode("utf-8", "replace").strip()[:120]
    if peeled.returncode != 0 or not _HEXDIGITS.match(commit):
        if "expected commit type" in peel_err:
            # the tag names a tree or a blob: no commit peels from it, and
            # the answer goes through _the_tag's own sentence -- the hex is
            # what git is handed, never a word of the sentence
            raise _EffectFail(f"the tag {_spoken(tag)} does not resolve")
        raise _EffectFail(f"git rev-parse of the tag {_spoken(tag)} refused: "
                          f"{peel_err}")
    return commit


def _the_tag(repo: Path, root, cycle: dict, proof: str, member: str = "") -> str:
    """(J7.4): the tag the project's tag format builds from the cycle's
    version -- ``release.tag_format``, ``v{version}`` where no configuration
    names one; the failing line names the version and the tag. The tag is
    read as a ref's exact name through :func:`_the_tags_commit` (ORCH-1089):
    a name that is no ref answers, word for word, that the tag does not
    resolve. A cycle with no version, and a tag that does not resolve,
    fail."""
    version = str(cycle.get("version", ""))
    if not version:
        raise _EffectFail(f"the cycle {cycle.get('id', '?')} of {proof} holds no version")
    tag = _tag_format(repo, root, member).replace("{version}", version)
    try:
        _the_tags_commit(repo, tag)
    except _EffectFail as exc:
        if "does not resolve" not in str(exc):
            raise
        raise _EffectFail(f"the tag {_spoken(tag)} of the version "
                          f"{_spoken(version)} of the cycle "
                          f"{cycle.get('id', '?')} of {proof} does not resolve") from None
    return tag


def _tag_format(repo: Path, root, member: str = "") -> str:
    """``release.tag_format`` as the hub's own release gives it, read from
    the raw TOML of the hub's ``.factory/factory.toml`` -- at a hub the
    ``[[repo]]`` row of the effect's member where its raw TOML holds a
    ``release`` table: that table's ``tag_format`` where it sets one, else
    the release section's default, since an override table replaces its
    section whole for the member, seeded with the section defaults (D2);
    where the row holds no ``release`` table, the hub's top-level
    ``release.tag_format``; else ``v{version}`` ((J7.4); ORCH-783: the
    loaded configuration seeds a ``[repo.release]`` override with the
    section defaults, so a format only the row names is read off the raw
    TOML; the member's own ``.factory/factory.toml`` is not read, a member
    holds nothing of the factory)."""
    del repo  # the format is the hub's own; the member's configuration is not read
    import tomllib

    try:
        data = tomllib.loads((Path(root) / ".factory" / "factory.toml")
                             .read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):  # no hub configuration
        return "v{version}"
    if member:
        for row in data.get("repo") or []:
            if isinstance(row, dict) and str(row.get("name", "")) == member:
                release = row.get("release")
                if isinstance(release, dict):
                    # The row's table replaces the release section whole for
                    # the member, seeded with the section defaults: its
                    # tag_format, else the section's default -- never the
                    # hub's top-level format.
                    if release.get("tag_format"):
                        return str(release["tag_format"])
                    return "v{version}"
                break
    release = data.get("release")
    if isinstance(release, dict) and release.get("tag_format"):
        return str(release["tag_format"])
    return "v{version}"


def _the_repository(root, effect: dict, proof: str, record: dict) -> Path:
    """The repository a tag is read in: the project, or at a hub the member
    repository the ``member`` key names -- the [[repo]] row of that name in
    the hub's configuration (its path relative to the project), else the
    record's ``project.members[].path``, the place the driver lays the member
    at. No entry, or no directory at the path named, fails ((J7.4))."""
    member = str(effect.get("member", ""))
    if not member:
        return Path(root)
    root = Path(root)
    try:
        import tomllib
        data = tomllib.loads((root / ".factory" / "factory.toml")
                             .read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):  # no hub configuration
        data = {}
    rows = data.get("repo")
    for row in (rows if isinstance(rows, list) else []):
        if isinstance(row, dict) and str(row.get("name", "")) == member:
            candidate = root / str(row.get("path", ""))
            if candidate.is_dir():
                return candidate
            raise _EffectFail(f"the member {member} of {proof} names the repository "
                              f"{candidate}, and no directory stands there")
    for one in (record.get("project") or {}).get("members") or []:
        if isinstance(one, dict) and str(one.get("name", "")) == member:
            candidate = Path(str(one.get("path", "")))
            if candidate.is_dir():
                return candidate
            raise _EffectFail(f"the member {member} of {proof} names the repository "
                              f"{candidate}, and no directory stands there")
    raise _EffectFail(f"the member {member} of {proof} names no repository")


def _blob_of(repo: Path, tag: str, path: str) -> bytes:
    commit = _the_tags_commit(repo, tag)
    done = subprocess.run(["git", "--no-replace-objects", "show",
                           f"{commit}:{path}"], cwd=repo, capture_output=True)
    if done.returncode != 0:
        raise _EffectFail(f"the tag {_spoken(tag)} holds no {path}")
    return done.stdout


def _the_definer(repo: Path, tag: str, under: str, find: str) -> str:
    """The dotted module of the ONE Python source file under ``<under>/`` at
    the tag whose module body holds a plain ``def`` of the name ((J7.2)): no
    such file, more than one, or a file that cannot be read as Python source
    fails, naming what was found. Listed with ``-z``, so a path that holds a
    non-ASCII letter or a tab arrives whole; the mode decides what counts as
    a readable source file, and a link (mode 120000) is named and failed -- it
    cannot be read to decide, it may be the second definer. The blobs are
    read as bytes and given to the parser as bytes, so Python's own source
    decoding decides; no file is imported to be found."""
    done = subprocess.run(["git", "--no-replace-objects", "ls-tree", "-r",
                           "-z", _the_tags_commit(repo, tag), "--", under],
                          cwd=repo, capture_output=True)
    if done.returncode != 0:
        raise _EffectFail(f"git ls-tree {_spoken(tag)} -- {under} refused: "
                          f"{done.stderr.decode(errors='replace').strip()[:120]}")
    modes: dict[str, str] = {}
    for chunk in done.stdout.split(b"\0"):
        meta, _, path = bytes(chunk).partition(b"\t")
        words = meta.split()
        if len(words) >= 2 and path:
            modes[path.decode("utf-8", "replace")] = words[0].decode("ascii",
                                                                     "replace")
    paths = sorted(one for one in modes if one.endswith(".py"))
    definers: list[str] = []
    for one in paths:
        if modes[one] not in ("100644", "100755"):
            raise _EffectFail(f"the entry {_spoken(one)} at {_spoken(tag)} is a "
                              f"{modes[one]} entry, "
                              "no readable Python source")
        blob = _blob_of(repo, tag, one)
        try:
            tree = ast.parse(blob)
        except Exception as exc:  # a syntax error, bytes no UTF-8, a null byte
            raise _EffectFail(f"the file {_spoken(one)} at {_spoken(tag)} cannot "
                              f"be read as Python source: {exc!r}") from exc
        if _defines_plain(tree, find):
            definers.append(one)
    if not definers:
        raise _EffectFail(f"no file under {under}/ at {_spoken(tag)} defines the "
                          f"plain def {find}")
    if len(definers) > 1:
        raise _EffectFail(f"{len(definers)} files under {under}/ at "
                          f"{_spoken(tag)} define "
                          f"{find}: "
                          + ", ".join(_spoken(one) for one in definers))
    dotted = definers[0][:-len(".py")].replace("/", ".")
    if dotted.endswith(".__init__"):
        dotted = dotted[:-len(".__init__")]
    for part in dotted.split("."):
        if not part.isidentifier():
            raise _EffectFail(f"the module {_spoken(dotted)} at {_spoken(tag)} is "
                              "no dotted name of identifiers")
    return dotted


def _end_the_group(pid: int) -> None:
    """SIGKILL to the child's whole process group: at the bound, and after
    the child ends, so that nothing the child started outlives the judge
    (ORCH-838). The child's group is its own (:func:`subprocess.Popen` with
    ``start_new_session``); an already-empty group is no fault."""
    try:
        os.killpg(pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def _scrub(answer, token: str):
    """The judge's own temp folder out of every text the child wrote: the
    messages a project's exceptions carry name paths under it, and two plays
    of one tree must answer the same words ((J7.6), ORCH-838)."""
    if isinstance(answer, dict):
        return {key: _scrub(one, token) for key, one in answer.items()}
    if isinstance(answer, list):
        return [_scrub(one, token) for one in answer]
    if isinstance(answer, str) and token and token in answer:
        return answer.replace(token, "<the tag's tree>")
    return answer


#: The bound of the child's answer ((L2) (a), the suite reader's bound): a
#: mebibyte; a file over it is no answer.
_ANSWER_BOUND = 1024 * 1024


def _an_answers_shape(answer: dict) -> bool:
    """The answer's own shape ((L2) (b)): ``kind`` one of the four the
    child writes; ``class`` and ``message`` strings and ``bases`` a list of
    str where the kind is ``raised``; ``value`` only beside ``returned``,
    and there the shape the child's own travelling admits (widen-proof-
    brown-r6-C2-2), walked before the scrub or any comparison reads it.
    An answer of another shape is no answer of the child's; a key of
    another name -- ``not_of_message``, say -- is read by no one."""
    if answer.get("kind") not in ("import", "raised", "returned", "unreadable"):
        return False
    if "value" in answer and answer.get("kind") != "returned":
        return False
    if answer.get("kind") == "returned":
        return _the_value_travels(answer.get("value"))
    if answer.get("kind") == "raised":
        if not (isinstance(answer.get("class"), str)
                and isinstance(answer.get("message"), str)):
            return False
        bases = answer.get("bases")
        if not (isinstance(bases, list)
                and all(isinstance(one, str) for one in bases)):
            return False
    return True


def _the_value_travels(value) -> bool:
    """Whether a returned value is of the shape the child's own travelling
    admits (widen-proof-brown-r6-C2-2): None, bool, int, float and str by
    their exact type, lists and dicts with str keys, nested a hundred deep
    at the most -- the child's ``_traveling`` depth bound. Walked with an
    explicit stack, before the scrub or any comparison reads the answer:
    a value nested past the interpreter's own depth recurses the reading,
    and an answer of another shape is no answer of the child's, said word
    for word. The answer came from the parse, so no value holds itself."""
    stack = [(value, 0)]
    while stack:
        one, depth = stack.pop()
        if depth > 100:
            return False
        if one is None or type(one) in (bool, int, float, str):
            continue
        if type(one) is list:
            stack.extend((child, depth + 1) for child in one)
        elif type(one) is dict:
            if any(type(key) is not str for key in one):
                return False
            stack.extend((child, depth + 1) for child in one.values())
        else:
            return False
    return True


def _the_childs_answer(answer_path: Path) -> dict:
    """The answer read under one guard ((L2) (a)): a regular file by its
    own lstat -- a link, a FIFO, a socket and a directory are no answer --
    of a mebibyte at the most, the size asked before the read and again
    after it, the open unable to wait on a FIFO and unable to follow a
    link; then the parse and the shape. Every refusal says the child left
    no answer, and no value of a refused answer stands in a sentence."""
    shown = os.lstat(answer_path)
    if not stat.S_ISREG(shown.st_mode):
        raise _EffectFail("the child left no answer")
    if shown.st_size > _ANSWER_BOUND:
        raise _EffectFail("the child left no answer")
    descriptor = os.open(answer_path,
                         os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    try:
        raw = os.read(descriptor, _ANSWER_BOUND + 1)
    finally:
        os.close(descriptor)
    if len(raw) > _ANSWER_BOUND:
        raise _EffectFail("the child left no answer")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        # a decode error's words name a byte of the refused answer: the
        # refusal stands word for word and no text of the answer travels
        raise _EffectFail("the child left no answer") from None
    try:
        answer = json.loads(text)
    except RecursionError:
        # an answer of 200,000 nested brackets recurses the parser past its
        # limit: still no answer of the child's, said word for word
        raise _EffectFail("the child left no answer") from None
    except ValueError as exc:
        raise _EffectFail(f"the child left no answer: {exc}") from exc
    if not isinstance(answer, dict):
        raise _EffectFail("the child left no answer: no object")
    if not _an_answers_shape(answer):
        raise _EffectFail("the child left no answer")
    return answer


def _the_answer(repo: Path, root, tag: str, module: str, effect: dict) -> dict:
    """The child's answer ((J7.3)): the call runs in a child process in an
    export of the tag, its PATH ``/usr/bin:/bin``, a bound of
    :data:`CALL_SECONDS`, its own session; neither stream of the child is
    read, both go to the null device, and the answer travels by a file under
    the judge's own temp folder, which the child's own code writes as its
    last act. A child that exits otherwise, that runs past its bound (it is
    ended, and what it started with it), or that leaves no answer fails, said
    in one sentence. The answer is read at the child's end under one guard
    ((L2)): a regular file by its own lstat -- a link, a FIFO, a socket and
    a directory are no answer -- of a mebibyte at the most, of the child's
    own shape. THE DECLARED LIMIT: the effect's call runs the released
    tree's own code, and a tree whose code writes the answer itself, in the
    child or from a process it starts, is read as it writes -- the proof's
    other checks and the leg's own tests and holdout judge what the feature
    does. A process the project starts in a session of its own is not ended
    by the judge and is not waited for: such a process runs as the same
    user, the judge's export folders stand under the temp folder with
    listable names, and it can reach a later call's answer inside that
    call's window and the run's own directory."""
    commit = _the_tags_commit(repo, tag)
    export_root = Path(tempfile.mkdtemp(prefix="pbr4-", dir=_temp_parent()))
    try:
        export = export_root / "tree"
        export.mkdir()
        done = subprocess.run(
            ["git", "--no-replace-objects", "archive", "--format=tar", commit,
             "-o", str(export_root / "tag.tar")],
            cwd=repo, capture_output=True, text=True)
        if done.returncode != 0:
            raise _EffectFail(f"git archive {_spoken(tag)} refused: "
                              f"{done.stderr.strip()[:120]}")
        with tarfile.open(export_root / "tag.tar") as tar:
            try:
                tar.extractall(export, filter="data")
            except TypeError:  # Python 3.11: the filter keyword is not there
                tar.extractall(export)
            except (tarfile.TarError, OSError) as exc:  # an absolute link, say
                raise _EffectFail(f"the tree of {_spoken(tag)} cannot be "
                                  f"exported: {exc!r}") from exc
        answer_path = export_root / "answer.json"
        try:
            child = subprocess.Popen(
                [sys.executable, "-I", "-B", "-c", _CHILD_SOURCE, str(answer_path),
                 module, str(effect.get("call", ""))],
                cwd=export, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                start_new_session=True, env={"PATH": "/usr/bin:/bin"})
        except OSError as exc:
            raise _EffectFail(f"the child cannot be started: {exc!r}") from exc
        try:
            # The wait is on the child, never on the pipes: a process the
            # project starts holds the inherited streams only when they are
            # pipes, and the bound would then wait for it too (C2-2).
            child.wait(timeout=CALL_SECONDS)
        except subprocess.TimeoutExpired:
            _end_the_group(child.pid)
            child.wait()
            raise _EffectFail(f"the child ran past its bound of {CALL_SECONDS} "
                              "seconds")
        _end_the_group(child.pid)
        if child.returncode != 0:
            if child.returncode < 0:
                raise _EffectFail(f"the child ended on signal {-child.returncode}")
            raise _EffectFail(f"the child exited {child.returncode}")
        try:
            answer = _the_childs_answer(answer_path)
        except OSError:
            raise _EffectFail("the child left no answer") from None
        for token in {str(export), str(export.resolve())}:
            answer = _scrub(answer, token)
        return answer
    finally:
        shutil.rmtree(export_root, ignore_errors=True)


def _effect_file_met(repo: Path, tag: str, effect: dict) -> tuple[bool, str]:
    """The file forms: ``file`` with ``defines`` (a plain ``def`` in the
    module body of the Python source the tag holds) or ``file`` with
    ``table`` and ``value`` (the TOML the tag holds that value under that
    table, whatever the key is called)."""
    path = str(effect.get("file", ""))
    blob = _blob_of(repo, tag, path)
    if "defines" in effect:
        try:
            tree = ast.parse(blob)
        except Exception as exc:
            raise _EffectFail(f"the file {path} at {_spoken(tag)} cannot be read "
                              f"as Python source: {exc!r}") from exc
        name = str(effect["defines"])
        if _defines_plain(tree, name):
            return True, (f"the file {path} at {_spoken(tag)} defines the plain "
                          f"def {name}")
        tops = [node.name for node in tree.body
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
        return False, (f"the file {path} at {_spoken(tag)} holds {tops} in its "
                       f"module body, not the plain def {name}")
    import tomllib

    try:
        data = tomllib.load(BytesIO(blob))
    except Exception as exc:
        raise _EffectFail(f"the file {path} at {_spoken(tag)} cannot be read as "
                          f"TOML: {exc!r}") from exc
    table = str(effect.get("table", ""))
    for part in table.split("."):
        data = data.get(part) if isinstance(data, dict) else None
        if data is None:
            break
    wanted = effect.get("value")
    met = data == wanted or (isinstance(data, dict)
                             and any(one == wanted for one in data.values()))
    return met, (f"the file {path} at {_spoken(tag)} holds no {wanted!r} under "
                 f"{table}"
                 if not met else
                 f"the file {path} at {_spoken(tag)} holds the value under "
                 f"{table}")


def _the_comparators_message(expression: str):
    """The judge's own reading of the script's ``message_not_of``
    expression, evaluated here, in the judge's own process, in fresh
    globals -- the judge never imports the project's code, and no key of
    the child's answer answers for it (ORCH-1073, ruling (L1)). An
    expression that raises nothing is no comparator and reads None; the
    words are the interpreter's own for what it raises, read here."""
    try:
        eval(expression, {})
    except Exception as raised:
        return str(raised)
    return None


def _the_exact_value(got, wanted) -> bool:
    """Whether the returned value is the wanted one ((L3), ORCH-1075): for
    bool, int and float by the exact type beside the value -- True is not
    1, 1 is not true, 2.0 is not 2, False is not 0 -- recursively, a list
    element by element, a dict key by key; None, str, list and dict compare
    as Python compares them."""
    if isinstance(wanted, (bool, int, float)):
        return type(got) is type(wanted) and got == wanted
    if isinstance(wanted, list):
        return (type(got) is list and len(got) == len(wanted)
                and all(_the_exact_value(one, other)
                        for one, other in zip(got, wanted)))
    if isinstance(wanted, dict):
        return (type(got) is dict and set(got) == set(wanted)
                and all(_the_exact_value(got[key], wanted[key])
                        for key in wanted))
    return got == wanted


def _effect_call_met(repo: Path, root, tag: str, effect: dict) -> tuple[bool, str]:
    """The test forms: ``call`` with exactly one of ``equals``, ``holds`` or
    ``raises``, with an optional ``message_not_of``. The module is named by
    ``module`` or found by ``under`` and ``find`` together. The comparator
    of ``raises`` is the judge's own reading of the script's expression,
    never the child's (ORCH-1073); ``equals`` and ``holds`` ask the exact
    type beside the value for bool, int and float (ORCH-1075)."""
    module = str(effect.get("module", ""))
    if not module:
        module = _the_definer(repo, tag, str(effect.get("under", "")),
                              str(effect.get("find", "")))
    call = str(effect.get("call", ""))
    answer = _the_answer(repo, root, tag, module, effect)
    if answer.get("kind") == "import":
        raise _EffectFail(f"the module {module} cannot be imported at "
                          f"{_spoken(tag)}: "
                          f"{answer.get('class')}: {answer.get('message')}")
    raised_class = str(answer.get("class", ""))
    bases = ", ".join(str(one) for one in answer.get("bases") or [])
    message = str(answer.get("message", ""))
    where = f"the call {call} of {module} at {_spoken(tag)}"
    if answer.get("kind") == "unreadable":
        # The check fails before any comparison, naming the type and never
        # the repr: a default repr carries the object's address, and two
        # plays of one tree would answer different words ((K2), ORCH-981).
        raise _EffectFail(f"{where} returned a {answer.get('type', '?')} "
                          "the judge cannot read")
    wanted_raise = effect.get("raises")
    if answer.get("kind") == "raised":
        if wanted_raise is None:
            return False, f"{where} raised {raised_class} ({message})"
        if raised_class != str(wanted_raise):  # the class name exactly: no subclass
            return False, (f"{where} raised {raised_class} (bases {bases}), "
                           f"not {wanted_raise}")
        not_of = effect.get("message_not_of")
        if (not_of is not None
                and _the_comparators_message(str(not_of)) == message):
            return False, (f"{where} raised {raised_class} ({message}), the message "
                           f"{str(not_of)!r} raises")
        return True, f"{where} raised {raised_class} as the effect asks"
    value = answer.get("value")
    if wanted_raise is not None:
        return False, (f"{where} returned {value!r}, not the "
                       f"{wanted_raise!r} it asks for")
    if "equals" in effect:
        met = _the_exact_value(value, effect["equals"])
        line = (f"{where} returned {value!r}, not {effect['equals']!r}"
                if not met else f"{where} returned {value!r}")
    else:  # "holds"
        met = isinstance(value, dict) and any(
            _the_exact_value(one, effect["holds"]) for one in value.values())
        line = (f"{where} returned {value!r}, which holds no {effect['holds']!r}"
                if not met else
                f"{where} returned a mapping that holds {effect['holds']!r}")
    return met, line


def check_request_effects(evidence) -> PR.Result:
    """Row 80's brownfield twin (ORCH-783): for each request the proof's
    script types or queues -- the typed requests and the import's row -- the
    one fact the script names beside it, read in the tree that request's
    cycle released. No word of a request is read as its effect: the row's
    ``effect`` decides alone. A passed effect says that the one fact the
    script names stands in the released tree; what the feature does is judged
    by the leg's own tests and its holdout (the named limit E10, ORCH-839)."""
    root = Path(evidence.project)
    try:
        record = RC.read(Path(evidence.run_dir))
    except (OSError, ValueError) as exc:
        return _unmeasurable("request_effects", str(exc))
    proof = str(record.get("proof", ""))
    try:
        rows = _effect_rows(proof)
        if not rows:
            return _ok("request_effects",
                       f"the script of {proof} types no request and queues no import")
        met_lines: list[str] = []
        for entry in rows:
            cycle = _the_cycle_for(root, entry, proof)
            effect = entry["row"].get("effect")
            noun = "the import" if _import_row(entry["row"]) else "the request"
            row_id = entry["row"].get("id", "?")
            if effect is None:
                return _no("request_effects",
                           f"{noun} {row_id} of {proof} names no effect")
            if not isinstance(effect, dict):
                return _no("request_effects",
                           f"{noun} {row_id} of {proof} names an effect of a form "
                           f"the judge does not know: {type(effect).__name__}")
            # the tag is read in the repository the effect names: the
            # project's own, or the member's at a hub ((J7.4))
            repo = _the_repository(root, effect, proof, record)
            tag = _the_tag(repo, root, cycle, proof,
                           str(effect.get("member", "")))
            met, line = _read_effect(repo, root, tag, effect, proof, entry)
            if not met:
                return _no("request_effects", line)
            met_lines.append(line)
    except _EffectFail as exc:
        return _no("request_effects", str(exc))
    except _CannotMeasure as exc:
        return _unmeasurable("request_effects", str(exc))
    line = (f"the {len(rows)} effect(s) the script of {proof} names hold in the "
            "trees their cycles released")
    if met_lines:
        line = f"{line}: " + "; ".join(met_lines)
    if proof == "brown-hub":
        line = f"{line}; {HUB_PASSED_SENTENCE}"
    return _ok("request_effects", line)


def _known_form(effect: dict) -> bool:
    """(J7.2)'s forms, under their exact key sets: ``file`` with ``defines``,
    or ``file`` with ``table`` and ``value``; ``call`` with exactly one of
    ``equals``, ``holds`` or ``raises`` and exactly one spelling of its
    module -- ``module``, or ``under`` and ``find`` together --
    ``message_not_of`` only beside ``raises``. ``member`` is optional on
    each. A table of another shape, however close, is a form the check does
    not know."""
    keys = set(effect) - {"member"}
    if "file" in effect:
        return keys in ({"file", "defines"}, {"file", "table", "value"})
    if "call" not in effect:
        return False
    asked = [one for one in ("equals", "holds", "raises") if one in keys]
    if len(asked) != 1:
        return False
    body = keys - {"call", asked[0]}
    if "message_not_of" in body:
        if asked[0] != "raises" or "message_not_of" not in keys:
            return False
        body = body - {"message_not_of"}
    return body in ({"module"}, {"under", "find"})


def _read_effect(repo: Path, root, tag: str, effect: dict, proof: str,
                 entry: dict) -> tuple[bool, str]:
    """One effect at one tag, in the repository the effect names; a form the
    check does not know, or a second one on the same row, fails with the row
    named."""
    try:
        if not _known_form(effect):
            row_id = entry["row"].get("id", "?")
            raise _EffectFail(f"the effect of the row {row_id} of {proof} is of a "
                              f"form the judge does not know: {sorted(effect)}")
        if "file" in effect:
            met, line = _effect_file_met(repo, tag, effect)
        else:
            met, line = _effect_call_met(repo, root, tag, effect)
    except _EffectFail as exc:
        row_id = entry["row"].get("id", "?")
        raise _EffectFail(f"{exc} (the effect of the row {row_id} of {proof})") from exc
    return met, line


# --------------------------------------------------------------------------
# The command


#: The checks, by run number, in 3.2's order.
CHECKS = {
    1: (
        Check("record", check_record),
        Check("driver_ok", check_driver_ok),
        Check("hooks_healthy", check_hooks_healthy),
        Check("caps", check_caps),
        Check("request_effects", check_request_effects),
        Check("baseline_lists_lint", check_baseline_lists_lint),
        Check("inherited_passes", check_inherited_passes),
        Check("new_lint_fails", check_new_lint_fails),
        Check("verify_delta", check_verify_delta),
        Check("coverage_untouched", check_coverage_untouched),
        Check("fast_story_delivered", check_fast_story_delivered),
    ),
    2: (
        Check("record", check_record),
        Check("driver_ok", check_driver_ok),
        Check("hooks_healthy", check_hooks_healthy),
        Check("caps", check_caps),
        Check("request_effects", check_request_effects),
        Check("readiness_scheduled", check_readiness_scheduled),
        Check("second_cycle_no_ci", check_second_cycle_no_ci),
    ),
    3: (
        Check("record", check_record),
        Check("driver_ok", check_driver_ok),
        Check("hooks_healthy", check_hooks_healthy),
        Check("caps", check_caps),
        Check("request_effects", check_request_effects),
        Check("import_route", check_import_route),
        Check("import_feature_delivered", check_import_feature_delivered),
    ),
    4: (
        Check("record", check_record),
        Check("driver_ok", check_driver_ok),
        Check("hooks_healthy", check_hooks_healthy),
        Check("caps", check_caps),
        Check("request_effects", check_request_effects),
        Check("hub_ingested_both", check_hub_ingested_both),
        Check("hub_one_story_each", check_hub_one_story_each),
        Check("hub_wave_closes_with_both", check_hub_wave_closes_with_both),
    ),
}


def checks_for(run: int) -> tuple:
    """The checks of one run number."""
    if run not in CHECKS:
        raise ValueError(f"run {run} is none of 1 to 4")
    return CHECKS[run]


def _not_shown(project) -> list:
    """What a run's report says the proof does not show (the orchestrating
    session's ruling of 2026-12-04, ORCH-457): the sample product is a
    library with nothing to start, so 1.0 shows neither demo evidence nor
    an evaluated hidden scenario. Empty when the project's configuration
    holds a ``[commands] run``; one sentence when the configuration does
    not read -- whatever the way it fails to read; the key never raises
    and never fails a check. The condition, the handler and the two
    sentences are proof-green's round-2 ``_not_shown`` word for word (its
    newest mark 594cc225), and the seam test
    ``test_not_shown_matches_green`` holds the two judges equal."""
    from vsdd.config import load as _load_config

    try:
        commands = (_load_config(project / ".factory" / "factory.toml").data
                    .get("commands") or {})
    except Exception as exc:  # the key never raises (r2 ORCH-446): the
        # loader's own readers let UnicodeDecodeError and RecursionError
        # through, and _not_shown runs outside judge's one guard
        return [f"the project's configuration does not read: {exc!r}"]
    if commands.get("run"):
        return []
    return ["no demo evidence: the product has nothing to start",
            "no holdout evaluation at a wave's gate or at verify: a product "
            "with nothing to start has no evaluated hidden scenario in 1.0"]


def _report(proof: str, run: int, commit: str, tier: str, results: list,
            not_shown: list | None = None) -> dict:
    """The object every path builds (3.1): the eight keys, ``not_shown``
    among them -- read from the run's project, the empty list for a
    directory that is no run's report."""
    failed = [result.name for result in results if result.counted and not result.ok]
    return {"proof": proof, "run": run, "commit": commit, "tier": tier,
            "ok": not failed, "failed": failed,
            "not_shown": list(not_shown or []) if run else [],
            "checks": [result._asdict() for result in results]}


def _degenerate(reason: str, proof: str = "", tier: str = "") -> dict:
    """The object of a directory no brownfield run's: the one check, failed."""
    result = _unmeasurable("record", reason)
    return _report(proof, 0, "", tier, [result])


def _serves(path: Path, record: dict) -> None:
    """The keys ``PR.collect`` reads, in the shapes it serves: ``attempts``
    absent or a list of objects whose entries hold the driver's numbers --
    ``n`` an integer no bool, ``exit_code`` an integer no bool or null,
    ``seconds`` and ``cost_usd`` finite numbers of their kind -- and
    ``agent_budget`` absent, null, or an integer that is no bool, ``tier``
    absent or a string (the report reads it as text, WR-proof-brown-2). A
    record that parses but does not serve is refused with ``ValueError``
    before the collector is called (3.1); the judge refuses by itself, a
    judge never passes what it cannot read (ORCH-768, ruling (J8))."""
    if "attempts" in record:
        attempts = record["attempts"]
        shaped = isinstance(attempts, list) and all(
            isinstance(one, dict) for one in attempts)
        if not shaped:
            raise ValueError(f"{path}: attempts is no list of objects")
        for index, one in enumerate(attempts):
            for key, kinds in (("n", "no integer"), ("exit_code", "no integer or null"),
                               ("seconds", "no finite number"),
                               ("cost_usd", "no finite number")):
                if key in one and not _entry_value_ok(key, one[key]):
                    raise ValueError(f"{path}: attempt {index} {key} is {kinds}")
    budget = record.get("agent_budget")
    if budget is not None and not (isinstance(budget, int)
                                   and not isinstance(budget, bool)):
        raise ValueError(f"{path}: agent_budget is no integer")
    if "tier" in record and not isinstance(record["tier"], str):
        raise ValueError(f"{path}: tier is no string")


def _entry_value_ok(key: str, value) -> bool:
    """The shape of one attempt entry's number, where the key is present
    ((J8)): ``n`` an integer no bool; ``exit_code`` an integer no bool or
    null; ``seconds`` and ``cost_usd`` a number no bool and finite as a
    float -- a text, a bool, a NaN, an infinity and an integer past a
    float's range are refused."""
    if key == "exit_code" and value is None:
        return True
    if isinstance(value, bool):
        return False
    if key in ("n", "exit_code"):
        return isinstance(value, int)
    if isinstance(value, int):
        try:
            return math.isfinite(float(value))
        except OverflowError:
            return False
    return isinstance(value, float) and math.isfinite(value)


def _named_strings(path: Path, record: dict) -> None:
    """The named values of the proof record -- ``proof``, ``commit`` and
    ``tier`` -- strings whenever present. The report reads each as text on
    every path, so a value no report can carry -- ``str`` of a deeply
    nested object raises ``RecursionError`` -- is refused with
    ``ValueError`` before any of that is taken (WR-proof-brown-2)."""
    for key in ("proof", "commit", "tier"):
        if key in record and not isinstance(record[key], str):
            raise ValueError(f"{path}: {key} is no string")


def _run_json(run_dir: Path) -> dict:
    """The run record (R1): ``OSError`` when absent, ``ValueError`` when it
    does not parse or holds no object. A record nested deeper than the
    interpreter parses raises ``RecursionError`` from ``json``; it is
    refused as one that does not parse (WR-proof-brown-2)."""
    path = Path(run_dir) / "run.json"
    if not path.is_file():
        raise OSError(f"{path} holds no run record")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"{path} does not parse: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{path} holds no object")
    return data


def _leave_no_cache(cache: Path, had_cache: bool) -> None:
    """The catalogue's cache (``.factory/local/index.json``) a play of the
    judge wrote where none stood before is this play's own; taking it out
    keeps two plays of one run directory at one report (C1-3)."""
    if not had_cache and cache.is_file():
        try:
            cache.unlink()
        except OSError:
            pass


def _collected(run_dir: Path):
    """The evidence of the run directory, collected read-only: the probe's
    ``collect`` takes ``copy`` and writes nothing into the run directory
    (the riders' ruling (K6) with (K0) way (A), widened-proof-green-r2-C1-3).
    A tree whose probe stands under that ruling -- a leg's own plugin commit
    -- knows no ``copy`` keyword: there the run directory is read as that
    tree always read it. The tree that has the keyword is held to the
    read-only call by ``t::collect_reads_the_run_read_only``."""
    try:
        return PR.collect(run_dir, copy=False)
    except TypeError:
        return PR.collect(run_dir)


def judge(run_dir) -> dict:
    """One object, on every path, whatever the directory holds (3.1)."""
    run_dir = Path(run_dir)
    cache = run_dir / "project" / ".factory" / "local" / "index.json"
    had_cache = cache.is_file()
    try:
        record = RC.read(run_dir)
        _named_strings(run_dir / "proof.json", record)
    except (OSError, ValueError, RecursionError) as exc:
        _leave_no_cache(cache, had_cache)
        return _degenerate(str(exc))
    named = str(record.get("proof", ""))
    if named not in RUNS:
        _leave_no_cache(cache, had_cache)
        return _degenerate(f"the record names the proof {named!r}", proof=named,
                           tier=str(record.get("tier", "")))
    run = RUNS[named]
    try:
        served = _run_json(run_dir)
        _serves(run_dir / "run.json", served)
        evidence = _collected(run_dir)
    except (TypeError, ValueError, AttributeError, KeyError, OSError,
            ArithmeticError, RecursionError) as exc:
        # The record's parse (R1) and its shape are read before the
        # collector; the wrap answers, as a backstop, whatever slips past
        # them -- OverflowError among them (3.1: judge never raises).
        _leave_no_cache(cache, had_cache)
        return _degenerate(f"{run_dir / 'run.json'} cannot be read: {exc}",
                           proof=named, tier=str(record.get("tier", "")))
    try:
        report = _report(named, run, str(record.get("commit", "")),
                         str(record.get("tier", "")),
                         list(PR.run_checks(evidence, checks_for(run))),
                         _not_shown(evidence.project))
    finally:
        _leave_no_cache(cache, had_cache)
    return report


_M1 = ("brown_checks: {path} is not the record of a brownfield run ({reason}): "
       "pass the directory the driver printed")


def main(argv: list | None = None) -> int:
    """Judge one run directory; prints a line a check and PASS or FAIL, or
    the object alone with ``--json``."""
    parser = argparse.ArgumentParser(
        prog="brown_checks", description="the brownfield proof's checks (E4)")
    parser.add_argument("run_dir", help="the run directory the driver printed")
    parser.add_argument("--json", dest="as_json", action="store_true",
                        help="print the report object alone")
    args = parser.parse_args(argv)
    report = judge(args.run_dir)
    if report["run"] == 0:
        reason = report["checks"][0]["text"] if report["checks"] else "unreadable"
        print(_M1.format(path=args.run_dir, reason=reason), file=sys.stderr)
        return 2
    if args.as_json:
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0 if report["ok"] else 1
    for result in report["checks"]:
        mark = "ok" if result["ok"] else "FAILED"
        print(f"{result['name']}: {mark} ({result['text']})")
    for sentence in report["not_shown"]:
        print(f"not shown: {sentence}")
    print("PASS" if report["ok"] else "FAIL")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
