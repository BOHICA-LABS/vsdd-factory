"""The ci.yml workflow held to the tree (package B7, tests T1 to T12).

Every job of ``next/.github/workflows/ci.yml`` starts from a fresh checkout
(ORCH-9 part 3), runs one of the check commands, and is written so that a later
unit can append a job below the marker line without editing this file
(``general_problems`` is the law it must keep, T3).  The check names are the
required checks of the repository settings: eighteen, from the two matrices and
the unit split (CI-10: the ``unit`` job's legs are the product of its three
axes less the one exclude row, each leg one part of the suite).

Pure functions, one home each:

- ``load_ci``          the workflow, parsed, with PyYAML's ``True`` back as ``on``
- ``check_names``      the check names a push or pull request starts
- ``shape_problems``   G0: every node the rules read that is of the wrong kind
- ``general_problems`` every reason any job violates the rules G0 to G10
- ``pytest_calls``     every pytest line of the workflow, parsed
- ``coverage_problems``every testpaths directory run by no job or by two
- ``second_coverage_problems``  R2 anew, set arithmetic, the differential twin
- ``render``           substitute ``${{ matrix.<key> }}``, refuse the rest
- ``run_step``         run rendered step text the way GitHub's ``shell: bash`` does

Each test's assertions live in a ``core_*`` function of the parsed document, so
``test_later_job_breaks_nothing`` can run T1 to T12 a second time against a
copy of the workflow that carries a later unit's appended job (U6).
"""

from __future__ import annotations

import copy
import glob
import itertools
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
import yaml

from test_ci_validate import KNOWN_WARNINGS, LATEST_REPORT, ROSTER_PATH

NEXT = Path(__file__).resolve().parents[2]
CI_PATH = NEXT / ".github" / "workflows" / "ci.yml"
PYPROJECT_PATH = NEXT / "pyproject.toml"
LAUNCH_SH = NEXT / "plugins" / "vsdd-factory" / "py" / "launch.sh"
NVMRC_PATH = NEXT / ".nvmrc"

# The four jobs of B7 (rules G8 and G9 bind only these; a later unit's job may
# name a secret, and e2e-smoke must: rewrite/spec/packaging/ci.md).
B7_JOB_IDS = ("static", "unit", "workflows", "validate")

MARKER_LINE = "# Jobs added by later units go below this line, one job each."

UNIT_PYTEST_STEP = "Python tests"


# ----------------------------------------------------------------- pure parts


def load_ci(path: Path | None = None) -> dict:
    """Parse the workflow file; refuse loudly instead of skipping (5.1 row 1)."""
    path = CI_PATH if path is None else Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise AssertionError(f"ci.yml: cannot be read: {exc}") from exc
    try:
        doc = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise AssertionError(f"ci.yml: not valid YAML: {exc}") from exc
    if not isinstance(doc, dict):
        raise AssertionError("ci.yml: not a mapping")
    if True in doc and "on" not in doc:
        # PyYAML 6.0.4 reads the trigger key `on` as the boolean True (plan, facts).
        doc["on"] = doc.pop(True)
    if "on" not in doc:
        raise AssertionError("ci.yml: has no triggers")
    jobs = doc.get("jobs")
    if not isinstance(jobs, dict) or not jobs:
        raise AssertionError("ci.yml: has no jobs")
    return doc


def matrix_axes(job: dict) -> dict:
    """The axes of the job's matrix, in declaration order (include/exclude are not axes)."""
    matrix = (job.get("strategy") or {}).get("matrix") or {}
    return {k: v for k, v in matrix.items() if k not in ("include", "exclude")}


def leg_matrices(job: dict) -> list[dict]:
    """Every leg's matrix values of one job (CI-10): the product of the axes,
    less the combinations an ``exclude`` row names — GitHub applies exclude
    before include — each leg then taking the keys an ``include`` row whose
    declared keys match it adds to it.  An include row that matches no
    combination would start a leg of its own on GitHub; the split's rows all
    name a declared axis (``part``), so the legs here are the whole truth for
    the shape the workflow holds, and an include-only matrix is not modelled."""
    matrix = (job.get("strategy") or {}).get("matrix") or {}
    axes = matrix_axes(job)
    keys = list(axes)
    combos = [dict(zip(keys, values)) for values in itertools.product(*(axes[k] for k in keys))] \
        if keys else [{}]
    excludes = matrix.get("exclude") or []
    legs: list[dict] = []
    for combo in combos:
        if any(all(combo.get(k) == v for k, v in row.items()) for row in excludes):
            continue
        leg = dict(combo)
        for row in matrix.get("include") or []:
            declared = {k: v for k, v in row.items() if k in axes}
            if declared and all(leg.get(k) == v for k, v in declared.items()):
                leg.update({k: v for k, v in row.items() if k not in axes})
        legs.append(leg)
    return legs


def render(text: str, matrix: dict) -> str:
    """Substitute ``${{ matrix.<key> }}``; refuse any other expression."""

    def sub(match: re.Match) -> str:
        inner = match.group(1).strip()
        if not inner.startswith("matrix."):
            raise AssertionError("run text uses an expression other than matrix.<key>: ${{ " + inner + " }}")
        key = inner[len("matrix."):].strip()
        if key not in matrix:
            raise AssertionError(f"run text uses matrix.{key}, which the job's matrix does not name")
        return str(matrix[key])

    return re.sub(r"\$\{\{(.*?)\}\}", sub, text, flags=re.S)


def check_names(doc: dict, job_ids: "list[str] | tuple[str, ...] | None" = None) -> list[str]:
    """The check names of section 3.1: each job's ``name`` expanded over its legs.

    With ``job_ids`` given, only those jobs' names are returned — T2 holds the
    B7 names steady while a later unit's jobs come and go.

    The legs are the product of the matrix's axes, less the combinations an
    ``exclude`` row names — GitHub applies exclude before include (CI-10).  An
    ``include`` row whose declared keys match existing legs adds keys to them
    and starts no leg of its own in the split's shape, so it names no check
    name; an include-only matrix (no declared axes) is not modelled here.
    """
    names: list[str] = []
    for job_id, job in doc["jobs"].items():
        if job_ids is not None and job_id not in job_ids:
            continue
        template = str(job.get("name", job_id))
        axes = matrix_axes(job)
        if not axes:
            names.append(template)
            continue
        matrix = (job.get("strategy") or {}).get("matrix") or {}
        excludes = matrix.get("exclude") or []
        for values in itertools.product(*axes.values()):
            combo = dict(zip(axes, values))
            if any(all(combo.get(k) == v for k, v in row.items()) for row in excludes):
                continue
            text = template
            for key, value in combo.items():
                text = text.replace("${{ matrix.%s }}" % key, str(value))
            names.append(text)
    return names


def action_name(uses: object) -> str:
    """The owner/repository of a ``uses:`` value, lower-cased, before ``@``.

    One home for an action's name (WR-ci-C1-3): GitHub's are case-insensitive,
    so G2, G3, G8, T5 and T12 all compare through this.
    """
    return str(uses).partition("@")[0].lower()


def _pinned_action(uses: str) -> bool:
    """G3: actions/<name>@v<n> or <owner>/<name>@<40 hex> (an owner before the slash).

    GitHub repository names are case-insensitive, so the comparison reads any
    capitalisation of the name (WR-ci-C1-3, with G2 and G8).
    """
    name = action_name(uses)
    ref = str(uses).partition("@")[2].lower()
    if name.startswith("actions/") and re.fullmatch(r"v\d+", ref):
        return True
    if not re.fullmatch(r"[A-Za-z0-9_-]+/[A-Za-z0-9._-]+", name):
        return False  # a bare name or a dot path is not an owner/repo (WR-ci-12)
    return bool(re.fullmatch(r"[0-9a-f]{40}", ref))


#: G0's map of the nodes the rules read (WR-ci-12, lint-close): a key's kind
#: and the map of what is under it; ``*`` stands for every other key and
#: ``[]`` for a list's items. A kind of None leaves the node's own kind to the
#: rule that reports it (a job is G1's, a step G7's) and walks inside it when
#: it is a mapping. An absent node is no slip, but a node present with no
#: value -- YAML's ``key:`` alone, read as None -- is one wherever a kind is
#: wanted (WR-lint-close-3). The root is a mapping and holds ``jobs``.
_STEP_SHAPE = {"with": (dict, None), "env": (dict, None)}
_MATRIX_SHAPE = {
    "include": (list, {"[]": (dict, None)}),
    "exclude": (list, {"[]": (dict, None)}),
    "*": (list, None),
}
_JOB_SHAPE = {
    "strategy": (dict, {"matrix": (dict, _MATRIX_SHAPE)}),
    "defaults": (dict, {"run": (dict, None)}),
    "env": (dict, None),
    "steps": (list, {"[]": (None, _STEP_SHAPE)}),
}
WORKFLOW_SHAPE = {
    "env": (dict, None),
    "defaults": (dict, {"run": (dict, None)}),
    "jobs": (dict, {"*": (None, _JOB_SHAPE)}),
}


def shape_where(path: tuple) -> str:
    """A node's place as G0 names it: keys joined by dots, list items as
    ``[<n>]`` -- ``jobs.unit.strategy.matrix.include[0]``."""
    where = ""
    for part in path:
        where += f"[{part}]" if isinstance(part, int) else (f".{part}" if where else str(part))
    return where


def shape_problems(doc: dict) -> list[str]:
    """G0: every node of the workflow the rules read that is not of its kind,
    named by its place -- a mapping where ``WORKFLOW_SHAPE`` wants one, a list
    where it wants one, None (a key with no value) in either place. One walk
    over the whole document before any rule reads it (WR-ci-12), so a YAML
    slip of shape is reported, never raised: the root itself not a mapping,
    and ``jobs`` missing, are G0's too (WR-lint-close-3)."""
    if not isinstance(doc, dict):
        return [f"G0: the document is not a mapping: it is a {type(doc).__name__}"]
    problems: list[str] = [] if "jobs" in doc else ["G0: jobs is missing"]

    def walk(node, shape: dict, path: tuple) -> None:
        if isinstance(node, dict):
            items = [(key, value, shape.get(key, shape.get("*"))) for key, value in node.items()]
        elif isinstance(node, list):
            items = [(index, value, shape.get("[]")) for index, value in enumerate(node)]
        else:
            return
        for key, value, rule in items:
            if rule is None:
                continue
            kind, inner = rule
            here = path + (key,)
            if kind is not None and not isinstance(value, kind):
                wanted = "a mapping" if kind is dict else "a list"
                problems.append(f"G0: {shape_where(here)} is not {wanted}: it is a {type(value).__name__}")
                continue
            if inner is not None:
                walk(value, inner, here)

    walk(doc, WORKFLOW_SHAPE, ())
    return problems


def general_problems(doc: dict) -> list[str]:
    """Every violation of G0 (the shape, first), G1 to G7 (any job), G8 to
    G10 (the four B7 jobs). A document of the wrong shape answers its G0
    problems alone: the rules read those nodes, and a slip is reported, never
    raised (WR-ci-12).

    Every message carries its rule id, so a caller may select one rule's
    verdicts by prefix (T12).
    """
    problems: list[str] = shape_problems(doc)
    if problems:
        return problems
    jobs: dict = doc["jobs"]
    top_level = {k: v for k, v in doc.items() if k != "jobs"}

    # G10: PYTEST_ADDOPTS changes what pytest collects, wherever it is set.
    if "PYTEST_ADDOPTS" in repr(top_level):
        problems.append("G10: the workflow sets PYTEST_ADDOPTS outside jobs")
    for job_id, job in jobs.items():
        if "PYTEST_ADDOPTS" in repr(job):
            problems.append(f"G10: job {job_id}: PYTEST_ADDOPTS is set")

    # G5, workflow level: no runner. expression outside steps.
    if "runner." in repr(top_level):
        problems.append("G5: the workflow: a runner. expression outside jobs' steps")

    for job_id, job in jobs.items():
        where = f"job {job_id}"

        # A job that is not a mapping is reported once and skipped (WR-ci-12).
        if not isinstance(job, dict):
            problems.append(f"G1: {where}: the job is not a mapping")
            continue

        # G1: runs-on, and an integer timeout-minutes of at most the job's
        # ceiling. Sixty for every job but three, held by job id (the ruling
        # of 2026-12-04): `unit` runs the suite's parts, whose macOS legs were
        # cancelled at 45 minutes (ORCH-325), `verify` of release.yml
        # runs the whole check in one job, 55 to 58 minutes hosted (ORCH-319),
        # and `team` runs the team proof's folder whole, about 37 minutes a
        # floor leg and about 87 a macOS leg (ORCH-2432, the ruling of
        # 2026-12-11).
        ceilings = {
            "unit": 75,     # ORCH-325, a stopgap until the parts are split.
            "verify": 120,  # ORCH-319, the release's whole-check job.
            # ORCH-2432: the team proof's folder whole needs about 37 minutes
            # on a floor leg and about 87 on a macOS leg (an inference, by the
            # mechanism agent's paper the-time.txt).
            "team": 90,
        }
        ceiling = ceilings.get(job_id, 60)
        if not str(job.get("runs-on", "")).strip():
            problems.append(f"G1: {where}: no runs-on")
        timeout = job.get("timeout-minutes")
        if not isinstance(timeout, int) or isinstance(timeout, bool) or not 0 < timeout <= ceiling:
            problems.append(f"G1: {where}: timeout-minutes is not an integer of at most {ceiling}: {timeout!r}")

        # G4, job level: no blanket continue-on-error.
        if job.get("continue-on-error"):
            problems.append(f"G4: {where}: continue-on-error on the job itself")

        # G4, job level: a shell other than plain bash drops -eo pipefail.
        job_shell = ((job.get("defaults") or {}).get("run") or {}).get("shell")
        if job_shell is not None and job_shell != "bash":
            problems.append(f"G4: {where}: defaults.run.shell is not plain bash: {job_shell!r}")

        axes = set(matrix_axes(job))
        # CI-10: the keys an include row adds land on every leg of the job
        # (GitHub applies exclude before include, and a matching include row
        # adds its other keys), so where a run text is rendered they count as
        # keys of the job's matrix, beside the declared axes.
        for row in ((job.get("strategy") or {}).get("matrix") or {}).get("include") or []:
            if isinstance(row, dict):
                axes.update(row.keys())
        steps = job.get("steps") or []

        # G2: the first step is actions/checkout@v<n>, with no `with` key but fetch-depth.
        if not steps:
            problems.append(f"G2: {where}: has no steps")
        elif not isinstance(steps[0], dict):
            problems.append(f"G2: {where} step 0 is not a mapping")
        else:
            first = steps[0]
            uses_value = str(first.get("uses", ""))
            if action_name(uses_value) != "actions/checkout" \
                    or not re.fullmatch(r"v\d+", uses_value.partition("@")[2].lower()):
                problems.append(f"G2: {where}: the first step is not actions/checkout@v<n>: {first.get('uses')!r}")
            with_keys = set((first.get("with") or {}).keys())
            if not with_keys <= {"fetch-depth"}:
                problems.append(f"G2: {where}: checkout takes a with key other than fetch-depth: {sorted(with_keys)}")

        for index, step in enumerate(steps):
            at = f"{where} step {index}"
            if not isinstance(step, dict):
                problems.append(f"G7: {at} is not a mapping")  # the id is G7: the step is unusable there
                continue
            # G7: each step has exactly one of uses and run.
            if ("uses" in step) == ("run" in step):
                problems.append(f"G7: {at}: a step must have exactly one of uses and run")
                continue
            # G3: every uses is actions/<name>@v<n> or <owner>/<name>@<40 hex>.
            if "uses" in step and not _pinned_action(str(step["uses"])):
                problems.append(f"G3: {at}: unpinned action: {step['uses']!r}")
            # G4: continue-on-error only on a step whose name ends (report, non-blocking);
            # a shell other than plain bash drops -eo pipefail.
            if step.get("continue-on-error") and not str(step.get("name", "")).endswith("(report, non-blocking)"):
                problems.append(f"G4: {at}: continue-on-error on a step that is not a (report, non-blocking)")
            step_shell = step.get("shell")
            if step_shell is not None and step_shell != "bash":
                problems.append(f"G4: {at}: shell is not plain bash: {step_shell!r}")
            # G6: in run text the only expressions are ${{ matrix.<key> }} of the job's matrix.
            run = step.get("run")
            if isinstance(run, str):
                for inner in re.findall(r"\$\{\{(.*?)\}\}", run, re.S):
                    key = inner.strip()
                    if not key.startswith("matrix.") or key[len("matrix."):].strip() not in axes:
                        problems.append(f"G6: {at}: an expression other than the job's matrix: {key!r}")

        # G5: no runner. expression outside steps.
        outside = {k: v for k, v in job.items() if k != "steps"}
        if "runner." in repr(outside):
            problems.append(f"G5: {where}: a runner. expression outside steps")

        if job_id in B7_JOB_IDS:
            # G8: no cache, no artifact download, under any of the actions' suffix
            # forms and any capitalisation of the name (WR-ci-C1-3).
            for step in steps:
                if not isinstance(step, dict):
                    continue  # the loop above already reported it (WR-ci-12)
                uses_value = str(step.get("uses", ""))
                lowered = f"{action_name(uses_value)}@{uses_value.partition('@')[2].lower()}"
                if re.fullmatch(r"actions/(?:cache|download-artifact)(?:/[\w.-]+)?@\S+", lowered):
                    problems.append(f"G8: job {job_id}: {lowered} is a cache or download-artifact step")
                # ORCH-15: astral-sh/setup-uv's enable-cache defaults to auto, which
                # is true on a hosted runner for a push that is no tag push, so an
                # unconfigured step restores and saves a cache behind the rule's back.
                if re.fullmatch(r"astral-sh/setup-uv(?:/[\w.-]+)?@\S+", lowered):
                    enable_cache = ((step.get("with") or {}).get("enable-cache", "unset"))
                    if enable_cache is not False:
                        problems.append(
                            f"G8: job {job_id}: setup-uv runs with enable-cache: {enable_cache}; "
                            "give it with: enable-cache: false"
                        )
            # G9: no secret reaches the four, from the job or from the workflow level.
            blob = repr(job) + repr(top_level)
            if "secrets." in blob or "ANTHROPIC_API_KEY" in blob:
                problems.append(f"G9: job {job_id}: a secret reaches the job (G9)")
    return problems


# The closed uv option set of 5.4 item 2 (WR-ci-8): the only options a pytest
# line may carry before pytest.  Anything else (--directory, --env-file, a
# second -c ...) changes what uv, and so pytest, sees behind the line's back.
_UV_FLAGS = ("--frozen", "--no-sync", "--quiet")

# ORCH-2269: the two report options a pytest line may carry, in their `=`
# spelling alone: how many of the slowest cases the leg's log names, and the
# floor of seconds under which a case is not named. They name no test and
# select none; the bare spelling, which takes the next word for its value, is
# not read, nor is any other option.
_DURATIONS_OPTION = re.compile(r"--durations=[0-9]+|--durations-min=[0-9]+(?:\.[0-9]+)?")

# A directory word: tests/ followed by segments of [A-Za-z0-9_-], no `.`, no
# `..`, no empty segment, so no spelling of a directory slips past the count of
# the jobs that run it (tests/./unit, tests//unit, tests/).
_DIR_WORD = re.compile(r"tests(?:/[A-Za-z0-9_-]+)+")

# A pattern word (CI-10, ci-legs-C1-1): a word of the form <D>/<S>, D a
# directory word under tests/ (no wildcard), S the one file-name segment that
# carries a wildcard (*, ? or a [...] class, with ! for the negated class), so
# it names files of a testpaths directory -- never a plain file name, which
# would hide a test file from the split behind a leg's back, and never a
# wildcard in a directory segment, which no testpaths directory owns.
_PATTERN_SEGMENT = re.compile(r"[A-Za-z0-9_.\-\[\]!*?]+")
_WILDCARDS = "*?["


def _is_pattern_word(word: str, testpaths: "list[str]") -> bool:
    """True when the word is a file-name pattern of file names in one testpaths
    directory (CI-10, ci-legs-C1-1): a word of the form <D>/<S>, D a directory
    word (no wildcard, no `.` or `..`, no empty segment) that is a testpaths
    entry or lies under one, and S the one segment that carries a wildcard, in
    file-name characters.  Every other word is refused, so a pattern word is
    always entered under the testpaths directory it names: no wildcard in a
    directory segment runs a directory twice past the count, and no plain file
    name slips in."""
    head, sep, last = word.rpartition("/")
    if not sep or not head or not last:
        return False
    if not (_DIR_WORD.fullmatch(head)
            and any(head == tp or head.startswith(tp.rstrip("/") + "/") for tp in testpaths)):
        return False  # the D check: a plainly spelled directory, rooted in testpaths
    if not _PATTERN_SEGMENT.fullmatch(last) or last in (".", ".."):
        return False
    return any(ch in last for ch in _WILDCARDS)


def _parse_pytest_line(job_id: str, line: str, testpaths: "list[str]") -> dict:
    """One pytest call of section 5.4 item 2, or `unreadable pytest line: <line>`."""
    try:
        tokens = shlex.split(line)
    except ValueError as exc:
        raise AssertionError(f"unreadable pytest line: {line} ({exc})") from exc
    if "pytest" not in tokens:
        raise AssertionError(f"unreadable pytest line: {line}")
    at = tokens.index("pytest")
    before, after = tokens[:at], tokens[at + 1:]

    # Before it only `uv run` with its closed option set.
    if before[:2] != ["uv", "run"]:
        raise AssertionError(f"unreadable pytest line: {line}")
    index = 2
    while index < len(before):
        token = before[index]
        if token in _UV_FLAGS:
            index += 1
        elif token == "--python":
            if index + 1 >= len(before):
                raise AssertionError(f"unreadable pytest line: {line}")
            index += 2  # --python takes one value, the expression or the version
        elif token.startswith("--python="):
            index += 1
        else:
            raise AssertionError(f"unreadable pytest line: {line}")

    dirs: list[str] = []
    ignores: list[str] = []
    for token in after:
        if token == "-q":
            continue
        if _DURATIONS_OPTION.fullmatch(token):
            continue  # ORCH-2269: a report option, no directory and no ignore
        hit = re.fullmatch(r"--ignore-glob=(.+?)/\*", token)
        if hit:
            if not _DIR_WORD.fullmatch(hit.group(1)):
                raise AssertionError(f"unreadable pytest line: {line}")
            ignores.append(hit.group(1))
            continue
        if _DIR_WORD.fullmatch(token) or _is_pattern_word(token, testpaths):
            # A directory word, or — CI-10 — a pattern of file names in one.
            dirs.append(token)
            continue
        raise AssertionError(f"unreadable pytest line: {line}")
    return {"job": job_id, "line": line, "dirs": dirs, "ignores": ignores}


def _pytest_step_line(job_id: str, run: str) -> str:
    """The pytest line of a pytest step's run text: the line alone, or — CI-10 —
    the split's shape, the pytest line led by the `shopt -s failglob` and
    `LC_ALL=C` lines that make a pattern matching nothing fail the leg and give
    a character range the same bytes on every runner."""
    lines = [line for line in run.splitlines() if line.strip()]
    if len(lines) == 1:
        return lines[0]
    if len(lines) == 3 and lines[0].strip() == "shopt -s failglob" \
            and lines[1].strip() == "LC_ALL=C":
        return lines[2]
    raise AssertionError(f"job {job_id}: a pytest step is not a single pytest line: {run!r}")


def pytest_calls(doc: dict, testpaths: "list[str] | None" = None) -> list[dict]:
    """Every run line that calls pytest, parsed; a line outside the grammar is loud.

    One call a leg (CI-10): a job's pytest line may be written against its
    matrix, so ``leg_matrices`` renders it once a leg and each leg's line is
    parsed as it runs.  The static job's `tools/check.py static` line counts as
    the one run of tests/lint (ci.md: the static step ends with the lint suite,
    and pytest inside it is a pytest run): it is recorded as a call over
    ``tests/lint``.

    A pytest line must be its step's whole run text (or the split's shape, the
    line led by the failglob and LC_ALL=C lines, CI-10), its step carries no
    ``working-directory``, ``if``, ``env`` or ``continue-on-error``, and its job
    no job-level ``if`` when one of its pytest calls runs a testpaths directory
    (no directory argument, or one inside testpaths): any of those could change
    what pytest collects, or let the step fail quietly, behind the line's back
    (WR-ci-8; the job-level if is held only where testpaths is at stake,
    WR-ci-C2-2, so the conditional e2e-smoke job of the spec may run a directory
    outside testpaths under a job-level if).
    """
    if testpaths is None:
        testpaths = pyproject_testpaths()
    calls: list[dict] = []
    for job_id, job in doc["jobs"].items():
        job_calls: list[dict] = []
        for step in job.get("steps") or []:
            if not isinstance(step, dict):
                continue
            run = step.get("run")
            if not isinstance(run, str):
                continue
            if "check.py" in run and " static" in run and "pytest" not in run:
                lines = [line for line in run.splitlines() if line.strip()]
                if len(lines) != 1 or (step.get("working-directory") is not None
                                       or step.get("if") is not None or step.get("env") is not None
                                       or step.get("continue-on-error") is not None):
                    raise AssertionError(f"job {job_id}: the check.py static step is not one plain "
                                         f"line: {run!r}")
                tokens = shlex.split(lines[0])
                if not any(tok.endswith("check.py") for tok in tokens) or "static" not in tokens:
                    raise AssertionError(f"unreadable check.py static line: {lines[0]}")
                job_calls.append({"job": job_id, "line": lines[0], "dirs": ["tests/lint"], "ignores": []})
                continue
            if "pytest" not in run:
                continue
            if (step.get("working-directory") is not None or step.get("if") is not None
                    or step.get("env") is not None or step.get("continue-on-error") is not None):
                raise AssertionError(f"job {job_id}: a pytest step carries working-directory, if, "
                                     f"env or continue-on-error: {run!r}")
            line = _pytest_step_line(job_id, run)
            # One call a leg (CI-10): the unit step is written against its
            # matrix, so each leg's line is rendered and parsed as it runs.
            for leg in leg_matrices(job):
                job_calls.append(_parse_pytest_line(job_id, render(line, leg), testpaths))
        # WR-ci-C2-2: a job-level if is refused only where a testpaths directory
        # is at stake; a call over a stranger directory (the e2e-smoke shape)
        # may stay conditional.
        covers_testpaths = any(not call["dirs"]
                               or any(_testpaths_owners(directory, testpaths)
                                      for directory in call["dirs"])
                               for call in job_calls)
        if job_calls and covers_testpaths and job.get("if") is not None:
            raise AssertionError(f"job {job_id}: a job with a pytest step carries a job-level if: "
                                 f"{job.get('if')!r}")
        calls.extend(job_calls)
    return calls


def pyproject_testpaths() -> list[str]:
    data = tomllib.loads(PYPROJECT_PATH.read_text(encoding="utf-8"))
    testpaths = data.get("tool", {}).get("pytest", {}).get("ini_options", {}).get("testpaths")
    if not testpaths:
        raise AssertionError("pyproject.toml has no testpaths: cannot measure")
    return list(testpaths)


def _testpaths_owner(directory: str, testpaths: list[str]) -> str | None:
    """The testpaths directory the run of <directory> collects from (the longest prefix)."""
    owners = _testpaths_owners(directory, testpaths)
    return max(owners, key=len) if owners else None


def _nested_testpath(testpaths: list[str]) -> str | None:
    """The first pair of testpaths entries in which one lies under another,
    named as the ledger names the case (widen-ci-r3-C2-1): such a list cannot
    be measured, for pytest would collect the child with the parent."""
    for first in testpaths:
        for second in testpaths:
            if first != second and second.startswith(first.rstrip("/") + "/"):
                return f"{second} lies under {first}"
    return None


def _testpaths_owners(directory: str, testpaths: list[str]) -> list[str]:
    """Every testpaths directory the run of <directory> collects from: the
    entry itself and its ancestors (WR-ci-8). A testpaths list in which one
    entry lies under another cannot be measured (widen-ci-r3-C2-1), so there
    is no child direction here."""
    return [
        tp for tp in testpaths
        if directory == tp or directory.startswith(tp.rstrip("/") + "/")
    ]


def coverage_problems(doc: dict, testpaths: list[str]) -> list[str]:
    """R2 and U7: every testpaths directory in exactly one job (examples E1 to E7).

    A directory is counted once (STACK-ci-1): R2 counts the JOBS that run a
    directory ("no job runs, or two run"), so a repeated testpaths entry is
    deduplicated away and a job that reaches one directory through two
    directory words or two steps enters its list of runners once -- pytest
    collects a repeated directory once, and neither repetition is a second job.
    The differential twin of this function is ``second_coverage_problems``.
    """
    testpaths = list(dict.fromkeys(testpaths))
    # Refused before the calls are read, whatever the calls run (ci-legs-C1-3):
    # E6 holds of the shipped workflow again, where every line carries a
    # directory word or a pattern word.
    if not testpaths:
        raise AssertionError("pyproject.toml has no testpaths: cannot measure")
    nested = _nested_testpath(testpaths)
    if nested:
        raise AssertionError(f"testpaths nest ({nested}): pytest would collect one with the "
                             "other, so the run cannot be measured")
    calls = pytest_calls(doc, testpaths)

    problems: list[str] = []
    for call in calls:
        for ignored in call["ignores"]:
            if testpaths and ignored not in testpaths:
                problems.append(f"{call['job']} ignores {ignored}, which is not in testpaths")

    runners: dict[str, list[str]] = {directory: [] for directory in testpaths}

    def enter(directory: str, job: str) -> None:
        if job not in runners[directory]:  # R2 counts jobs, not collections (STACK-ci-1)
            runners[directory].append(job)

    for call in calls:
        if call["dirs"]:
            for directory in call["dirs"]:
                # CI-10: a DIRECTORY word its own --ignore-glob empties is not
                # run at all (the 3.2 edit of a later unit: `pytest -q
                # tests/conformance --ignore-glob='tests/conformance/*'`
                # collects nothing there).  A pattern word is never suppressed:
                # bash hands pytest the matched files as explicit arguments,
                # and pytest collects an explicit file whatever
                # --ignore-glob says (ci-legs-C1-2, measured).
                if _DIR_WORD.fullmatch(directory) and any(
                        directory == ign or directory.startswith(ign.rstrip("/") + "/")
                        for ign in call["ignores"]):
                    continue
                # A run of tests/unit/sub is a run of tests/unit too (WR-ci-8):
                # every testpaths entry the word sits under is entered.
                for owner in _testpaths_owners(directory, testpaths):
                    enter(owner, call["job"])
            continue
        for directory in testpaths:
            excluded = any(directory == ign or directory.startswith(ign.rstrip("/") + "/")
                           for ign in call["ignores"])
            if not excluded:
                enter(directory, call["job"])
    for directory, jobs in runners.items():
        if not jobs:
            problems.append(f"{directory} is run by no job")
        elif len(jobs) > 1:
            problems.append(f"{directory} is run by {len(jobs)} jobs: {', '.join(jobs)}")

    # T7's clause (team-sync): a directory of tests/ outside testpaths that
    # holds test files is run by exactly one job, the one whose run text
    # holds pytest and that directory.
    problems.extend(_stranger_problems(calls, testpaths))
    return problems


def _stranger_problems(calls: list[dict], testpaths: list[str]) -> list[str]:
    """T7's clause for the directories of ``tests/`` outside ``testpaths``:
    each is run by exactly one job. Shared wording, so the two checkers
    stay case-for-case equal."""
    strangers: dict[str, list[str]] = {}
    for call in calls:
        for directory in call["dirs"]:
            if directory in testpaths or not directory.startswith("tests/"):
                continue
            if any(directory == ign or directory.startswith(ign.rstrip("/") + "/")
                   for ign in call["ignores"]):
                continue
            seen_before = strangers.setdefault(directory, [])
            if call["job"] not in seen_before:
                seen_before.append(call["job"])
    problems: list[str] = []
    for directory, jobs in strangers.items():
        if not jobs:
            problems.append(f"{directory} is run by no job")
        elif len(jobs) > 1:
            problems.append(f"{directory} is run by {len(jobs)} jobs: {', '.join(jobs)}")
    return problems


def second_coverage_problems(doc: dict, testpaths: list[str]) -> list[str]:
    """R2 anew, as set arithmetic from the sentence (STACK-ci-1, the class of WR-ci-C2-2).

    The differential twin of ``coverage_problems``: written from R2's sentence
    alone, it deduplicates testpaths, derives for each directory the set of
    jobs whose calls collect from it, and refuses a job-level ``if`` wherever
    one of the job's calls collects from testpaths.  Only the pytest-line
    grammar and the message texts are shared with the first checker.
    ``test_second_coverage`` holds the two to agreement over generated
    workflows and testpaths lists, as T15 holds the roster comparison.
    """

    def under(word: str, directory: str) -> bool:
        return word == directory or word.startswith(directory.rstrip("/") + "/")

    testpaths = list(dict.fromkeys(testpaths))
    # Refused before the calls are read, whatever the calls run (ci-legs-C1-3),
    # as the first checker refuses.
    if not testpaths:
        raise AssertionError("pyproject.toml has no testpaths: cannot measure")
    nested = _nested_testpath(testpaths)
    if nested:
        raise AssertionError(f"testpaths nest ({nested}): pytest would collect one with the "
                             "other, so the run cannot be measured (second checker)")
    # The parse does not carry the job-level ifs; the refusal verdict below is
    # this checker's own, so it can be compared with the first checker's
    # refusal case by case instead of riding on pytest_calls' raise.
    stripped = copy.deepcopy(doc)
    for job in stripped["jobs"].values():
        if isinstance(job, dict):
            job.pop("if", None)
    calls = pytest_calls(stripped, testpaths)

    # The job-level if, refused wherever one of the job's pytest calls
    # collects from testpaths: a conditional job could hide a directory from
    # the count (the second half of the rule, WR-ci-C2-2).
    for job_id, job in doc["jobs"].items():
        if not isinstance(job, dict) or job.get("if") is None:
            continue
        job_calls = [call for call in calls if call["job"] == job_id]
        collects = any(not call["dirs"] or any(under(word, tp) for word in call["dirs"]
                                               for tp in testpaths)
                       for call in job_calls)
        if collects:
            raise AssertionError(f"job {job_id}: a job with a pytest step carries a job-level if "
                                 f"(second checker): {job.get('if')!r}")

    problems: list[str] = []
    for call in calls:
        for ignored in call["ignores"]:
            if testpaths and ignored not in testpaths:
                problems.append(f"{call['job']} ignores {ignored}, which is not in testpaths")

    runners: dict[str, set] = {tp: set() for tp in testpaths}
    order: dict[str, list[str]] = {tp: [] for tp in testpaths}

    def seen(tp: str, job: str) -> None:
        if job not in runners[tp]:  # a job that collects twice is still one job
            runners[tp].add(job)
            order[tp].append(job)

    for call in calls:
        if call["dirs"]:
            for word in call["dirs"]:
                # CI-10: a DIRECTORY word its own --ignore-glob empties is not
                # run at all (the 3.2 edit; the first checker's comment, said
                # again here because the two checkers share no code for it).
                # A pattern word is never suppressed: pytest collects an
                # explicit file whatever --ignore-glob says (ci-legs-C1-2,
                # measured).
                if _DIR_WORD.fullmatch(word) and any(under(word, ign) for ign in call["ignores"]):
                    continue
                # Every entry the word sits under is entered; a list with an
                # entry under another is refused above, so there is no child case.
                for tp in testpaths:
                    if under(word, tp):
                        seen(tp, call["job"])
            continue
        for tp in testpaths:
            excluded = any(under(tp, ign) for ign in call["ignores"])
            if not excluded:
                seen(tp, call["job"])

    for tp, jobs in runners.items():
        if not jobs:
            problems.append(f"{tp} is run by no job")
        elif len(jobs) > 1:
            problems.append(f"{tp} is run by {len(jobs)} jobs: {', '.join(order[tp])}")

    # T7's clause, by the same words (team-sync); the strangers are counted
    # in call order, as the first checker counts them.
    problems.extend(_stranger_problems(calls, testpaths))
    return problems


_RUN_LINE_WORDS = re.compile(r"(?:tests|tools|plugins)/[^\s'\"}]+")


def run_step(text: str, *, matrix: dict, cwd: Path, env: dict, script_home: Path | None = None) -> subprocess.CompletedProcess:
    """Run rendered step text from a file, as GitHub runs `shell: bash` (plan facts)."""
    rendered = render(text, matrix)
    script = (script_home or cwd) / "step.sh"
    script.write_text(rendered, encoding="utf-8")
    return subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", str(script)],
        cwd=cwd, env=env, stdin=subprocess.DEVNULL, timeout=120,
        capture_output=True, text=True,
    )


def child_env(tmp: Path, *tools: str, first: str | None = None) -> dict:
    """The template's environment: explicit, closed, a PATH of the named tools."""
    directories: list[str] = []
    if first:
        directories.append(first)
    for tool in tools:
        found = shutil.which(tool)
        if not found:
            raise AssertionError(f"tool not on PATH: {tool}")
        directory = str(Path(found).resolve().parent)
        if directory not in directories:
            directories.append(directory)
    for directory in ("/usr/bin", "/bin"):
        if directory not in directories:
            directories.append(directory)
    return {
        "LC_ALL": "C",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_NOSYSTEM": "1",
        "HOME": str(tmp),
        "PATH": os.pathsep.join(directories),
    }


def _step_text(doc: dict, job: str, name: str) -> str:
    return next(s["run"] for s in doc["jobs"][job]["steps"] if s.get("name") == name)


def _fails_loudly(call, match: str) -> None:
    """The call fails with AssertionError and its message matches (5.1: nothing skips).

    ``pytest.skip.Exception`` is caught only to be refused: a failure branch
    turned into a skip would otherwise sail through
    ``pytest.raises(AssertionError)``, the test would be reported as skipped,
    and the run would stay green (WR-ci-6).
    """
    with pytest.raises((AssertionError, pytest.skip.Exception)) as taken:
        call()
    assert taken.errisinstance(AssertionError), f"the failure became a skip: {taken.value!r}"
    assert re.search(match, str(taken.value)), str(taken.value)


# ------------------------------------------------------- cores, one per test.
#
# Each core holds its assertions of one test against any parsed workflow, so
# test_later_job_breaks_nothing can replay T1 to T12 on a copy that carries a
# later unit's job (U6, WR-ci-1).


def core_triggers(doc: dict) -> None:
    """T1's document halves: the triggers, the permission, the shell."""
    on = doc["on"]
    assert on["push"]["branches"] == ["main", "develop"], "the push triggers are the two integration branches"
    assert "pull_request" in on, "any pull request starts the jobs"
    assert doc["permissions"] == {"contents": "read"}
    assert doc["defaults"]["run"]["shell"] == "bash"


def test_triggers(tmp_path: Path) -> None:
    """U1: a push to main or develop, or any pull request, starts the jobs; and 5.1 row 1."""
    core_triggers(load_ci())

    # 5.1 row 1: a copy that lost its shape fails loudly, it never skips (WR-ci-6).
    good = CI_PATH.read_text(encoding="utf-8")
    copy = tmp_path / "ci.yml"
    copy.write_text(good.replace("jobs:", "jods:"), encoding="utf-8")
    _fails_loudly(lambda: load_ci(copy), r"^ci\.yml: has no jobs$")
    copy.write_text("- a\n- b\n", encoding="utf-8")
    _fails_loudly(lambda: load_ci(copy), r"^ci\.yml: not a mapping$")
    copy.write_text("{{{ not yaml", encoding="utf-8")
    _fails_loudly(lambda: load_ci(copy), r"^ci\.yml: not valid YAML")
    copy.write_text("", encoding="utf-8")
    _fails_loudly(lambda: load_ci(copy), r"^ci\.yml:")
    # WR-ci-6: a missing file is a failure, never a skip.
    _fails_loudly(lambda: load_ci(tmp_path / "absent" / "ci.yml"), r"^ci\.yml: cannot be read")


def _expected_check_names(doc: dict) -> list[str]:
    """3.1's eighteen names plus static, workflows and validate, closed, not
    derived wholesale from the document.

    ``static`` and ``workflows`` are literals: the required-check list of 3.1
    holds them, so a rename of the job's ``name`` is a break of 3.1, not a new
    truth (WR-ci-C1-1).  The unit matrix's operating systems and parts are held
    to 3.1's lists; the Python floor comes from the roster, and only the newest
    stable CPython is read from the matrix, because the matrix cannot read a
    file and it is moved by hand (D7).  The unit legs are the product of the
    matrix's own three axes less the one exclude row — macOS on the floor
    Python only (CI-10) — so the names are computed from the matrix's lists,
    never from a count, and the rows themselves are held one by one: a second
    exclude row, the exclude row moved to the floor, an include row that names
    a system and a part's row dropped each break the hold.
    """
    jobs = doc["jobs"]
    missing = [job_id for job_id in B7_JOB_IDS if job_id not in jobs]
    assert not missing, f"the workflow lost B7 jobs: {missing}"
    assert str(jobs["static"].get("name", "static")) == "static", \
        "the static job's check name is the literal of 3.1 (WR-ci-C1-1)"
    assert str(jobs["workflows"].get("name", "workflows")) == "workflows", \
        "the workflows job's check name is the literal of 3.1 (WR-ci-C1-1)"
    floors = tomllib.loads(ROSTER_PATH.read_text(encoding="utf-8"))["platform"]
    unit_matrix = jobs["unit"]["strategy"]["matrix"]
    # CI-10: the split's shape is held on the matrix itself, so the names
    # cannot change behind this function's back.  The matrix dict holds the
    # three axes and the split's two row lists, nothing else.
    assert set(unit_matrix) == {"os", "python", "part", "include", "exclude"}, \
        "the unit matrix holds the axes os, python and part and the rows " \
        f"include and exclude: {sorted(unit_matrix)}"
    validate_matrix = jobs["validate"]["strategy"]["matrix"]
    assert set(validate_matrix) == {"claude"}, \
        "the validate matrix holds exactly the axis claude, so include and exclude are refused: " \
        f"{sorted(validate_matrix)}"
    assert list(unit_matrix["os"]) == ["ubuntu-latest", "macos-latest"], \
        f"3.1's two operating systems, not {unit_matrix['os']}"
    pythons = [str(v) for v in unit_matrix["python"]]
    assert floors["python_floor"] in pythons, \
        f"the roster's Python floor {floors['python_floor']} is one of the legs"
    newest = [v for v in pythons if v != floors["python_floor"]]
    assert len(newest) == 1, f"one other Python beside the floor, the newest of D7: {pythons}"
    parts = [str(v) for v in unit_matrix["part"]]
    exclude_rows = unit_matrix.get("exclude") or []
    assert len(exclude_rows) == 1, f"the split's one exclude row (CI-10): {exclude_rows}"
    assert exclude_rows[0] == {"os": "macos-latest", "python": newest[0]}, \
        f"the exclude row takes macos-latest off the newest stable CPython {newest[0]} (CI-10): " \
        f"{exclude_rows[0]}"
    include_rows = unit_matrix.get("include") or []
    assert [str(row.get("part")) for row in include_rows] == parts, \
        f"one include row a part, in the part axis's order (CI-10): " \
        f"{[sorted(row) for row in include_rows]}"
    for row in include_rows:
        assert set(row) == {"part", "tests"} and str(row["tests"]).strip(), \
            f"an include row names its part and its words, and no system (CI-10): {row}"
    excluded_pairs = {(str(row.get("os")), str(row.get("python"))) for row in exclude_rows}
    expected = ["static", "workflows"]
    for os_value in unit_matrix["os"]:
        for python in pythons:
            if (os_value, python) in excluded_pairs:
                continue
            for part in parts:
                expected.append(f"unit ({os_value}, py{python}, {part})")
    for claude in jobs["validate"]["strategy"]["matrix"]["claude"]:
        expected.append(f"validate (claude {claude})")
    return expected


def core_check_names(doc: dict) -> None:
    """T2's assertions, over the B7 jobs only."""
    names = check_names(doc, B7_JOB_IDS)
    expected = _expected_check_names(doc)
    assert sorted(names) == sorted(expected), f"the check names are the legs' of 3.1: {names}"
    assert len(names) == len(expected), f"every leg is one check name: {names}"
    assert len(set(names)) == len(names), "each check name is distinct"
    floors = tomllib.loads(ROSTER_PATH.read_text(encoding="utf-8"))["platform"]
    assert any(f"py{floors['python_floor']}," in n for n in names), \
        f"the roster's Python floor {floors['python_floor']} is one of the legs"
    assert f"validate (claude {floors['min_claude_code']})" in names, \
        "the roster's Claude Code floor is one of the legs"

    # WR-ci-C1-1, held anew by the split (CI-10): the names are computed from
    # the matrix's own rows, and the rows are held one by one, so the old
    # refusal of include and exclude on the unit matrix gives way to these
    # holds.  A second exclude row, the exclude row moved to the floor, an
    # include row that names a system and a part's include row dropped each
    # raise.
    unit_matrix = doc["jobs"]["unit"]["strategy"]["matrix"]
    pythons = [str(v) for v in unit_matrix["python"]]
    breaks = (
        # a second exclude row
        {"exclude": list(unit_matrix["exclude"]) + [{"os": "ubuntu-latest", "python": pythons[1]}]},
        # the exclude row moved to the floor: macOS loses the floor Python
        {"exclude": [{"os": "macos-latest", "python": pythons[0]}]},
        # an include row that names a system: the part is defined for one system
        {"include": [dict(unit_matrix["include"][0], os="ubuntu-latest")] + unit_matrix["include"][1:]},
        # a part's include row dropped: the row and the axis disagree
        {"include": unit_matrix["include"][:-1]},
    )
    for changes in breaks:
        altered = copy.deepcopy(doc)
        altered["jobs"]["unit"]["strategy"]["matrix"].update(changes)
        with pytest.raises(AssertionError, match="CI-10"):
            _expected_check_names(altered)

    # The validate matrix still holds plain axes only (WR-ci-C1-1): an include
    # there would add or remove legs behind the check names' back.
    for job_id, key, value in (("validate", "include", [{"claude": "2.1.331"}]),):
        altered = copy.deepcopy(doc)
        altered["jobs"][job_id]["strategy"]["matrix"][key] = value
        with pytest.raises(AssertionError, match="include and exclude are refused"):
            _expected_check_names(altered)


def test_check_names() -> None:
    """T2: the check names of section 3.1 — the eighteen unit legs and the
    singles — derived from the matrices and the roster."""
    core_check_names(load_ci())


def test_hooks_parts_of_the_2026_12_08_split() -> None:
    """ORCH-1634: the part `hooks` stands in the matrix as four parts, cut
    by the letter behind ``test_`` and, inside the ``test_fix_`` names, by
    the letter behind ``test_fix_`` — the one part whose macOS leg of hosted
    run 48047563029 filled the bound of 75 minutes and was cancelled at 92
    per cent is refused. hooks-2 holds the ``test_fix_s`` names alone, so
    that ``test_fix_session_link_attribution.py``, the largest of them at
    about 30.3 minutes, sits in a part with little else: on the log of the
    leg's job 147412561648 the parts measured (hooks-1 about 18.8 minutes,
    hooks-2 about 32.5, hooks-3 22.5 of its 3,817 cases) end inside half the
    bound, 37.5. Each part's words are said whole, so a widened word
    (a second part's file taken) is a change of this test, not of the
    workflow alone. hooks-1 was cut again on 2026-12-11 behind the letter c
    inside the ``test_fix_`` names (ORCH-2460);
    test_hooks_1_cut_of_the_2026_12_11 holds that cut."""
    matrix = load_ci()["jobs"]["unit"]["strategy"]["matrix"]
    axis = [str(v) for v in matrix["part"]]
    hooks_axis = [part for part in axis if part.startswith("hooks")]
    assert hooks_axis[:4] == ["hooks-1", "hooks-2", "hooks-3", "hooks-4"], \
        f"the four hooks parts of the split of 2026-12-08: {axis}"
    assert "hooks" not in axis, "the merged one-part shape is refused"
    rows = {str(row["part"]): str(row["tests"]) for row in matrix["include"]}
    assert rows.get("hooks-1") == (
        "tests/hooks/test_[!f-z]*.py tests/hooks/test_f[!i]*.py"
        " tests/hooks/test_fi[!x]*.py"
    ), rows.get("hooks-1")
    assert rows.get("hooks-2") == "tests/hooks/test_fix_s*.py", rows.get("hooks-2")
    assert rows.get("hooks-3") == "tests/hooks/test_[g-z]*.py", rows.get("hooks-3")
    assert rows.get("hooks-4") == "tests/conformance tests/cross", rows.get("hooks-4")


def test_hooks_1_cut_of_the_2026_12_11() -> None:
    """ORCH-2460: hooks-1 of the split of 2026-12-08 was cut again on
    2026-12-11 behind the letter c inside the ``test_fix_`` names: hooks-1
    keeps the names before ``test_fix_``, the new part hooks-5 takes the
    ``test_fix_c`` names, the new part hooks-6 takes the rest, and the axis
    ends with the six hooks parts in their order. The three word lists take
    together exactly the files the four words of the mark took, each file
    once (fnmatch over the tree's listing, as test_ci_legs_split computes
    it) — so a word of the cut widened or narrowed, or the cut moved, is a
    change of this test, not of the workflow alone."""
    from test_ci_legs_split import collected_files, covering_parts

    matrix = load_ci()["jobs"]["unit"]["strategy"]["matrix"]
    axis = [str(v) for v in matrix["part"]]
    assert axis[-6:] == ["hooks-1", "hooks-2", "hooks-3", "hooks-4",
                         "hooks-5", "hooks-6"], \
        f"the six hooks parts end the axis in their order: {axis}"
    rows = {str(row["part"]): str(row["tests"]) for row in matrix["include"]}
    hooks_1 = ("tests/hooks/test_[!f-z]*.py tests/hooks/test_f[!i]*.py"
               " tests/hooks/test_fi[!x]*.py")
    assert rows.get("hooks-1") == hooks_1, rows.get("hooks-1")
    assert rows.get("hooks-5") == "tests/hooks/test_fix_c*.py", rows.get("hooks-5")
    assert rows.get("hooks-6") == "tests/hooks/test_fix_[!cs]*.py", rows.get("hooks-6")

    def takes(words: str) -> set[str]:
        return {
            rel for rel in collected_files()
            if rel.startswith("tests/hooks/")
            and covering_parts(rel, {"p": words.split()})
        }

    mark_four_words = ("tests/hooks/test_[!f-z]*.py tests/hooks/test_f[!i]*.py"
                       " tests/hooks/test_fi[!x]*.py tests/hooks/test_fix_[!s]*.py")
    taken: set[str] = set()
    for words in (hooks_1, rows["hooks-5"], rows["hooks-6"]):
        part_files = takes(words)
        overlap = taken & part_files
        assert not overlap, f"a file of tests/hooks in two parts: {sorted(overlap)}"
        taken |= part_files
    assert taken == takes(mark_four_words), \
        f"the cut changed the files the fourth word took: {sorted(taken ^ takes(mark_four_words))}"


def core_floors(doc: dict) -> None:
    """T4's assertions."""
    roster = tomllib.loads(ROSTER_PATH.read_text(encoding="utf-8"))["platform"]
    pythons = [str(v) for v in doc["jobs"]["unit"]["strategy"]["matrix"]["python"]]
    claudes = [str(v) for v in doc["jobs"]["validate"]["strategy"]["matrix"]["claude"]]

    assert roster["python_floor"] in pythons, f"the unit matrix holds the roster's Python floor {roster['python_floor']}"
    assert roster["min_claude_code"] in claudes, "the validate matrix holds the roster's Claude Code floor"
    others = [v for v in pythons if v != roster["python_floor"]]
    others_newer = all(_version_number(o) > _version_number(roster["python_floor"]) for o in others)
    assert others and others_newer, "the other Python of the matrix is newer than the floor"
    assert "latest" in claudes and claudes.index("latest") != claudes.index(roster["min_claude_code"]), \
        "the other Claude Code of the matrix is latest"
    for value in pythons + claudes:
        assert isinstance(value, str), "a matrix value must stay a string (3.11 unquoted is a float)"


def _version_number(value: str) -> tuple[int, ...]:
    return tuple(int(part) for part in value.split("."))


def test_floors_are_the_rosters() -> None:
    """T4: both floors are strings equal to the roster's; the other leg is newer, or latest."""
    core_floors(load_ci())


def core_node_from_nvmrc(doc: dict) -> None:
    """T5's assertions: every setup-node step reads .nvmrc and nothing else."""
    counted = 0
    for job_id, job in doc["jobs"].items():
        for step in job.get("steps") or []:
            # The repository part of the name decides, any owner (widen-ci-r3-C1-1):
            # a third-party fork of setup-node writes the Node version too.
            if not isinstance(step, dict) \
                    or action_name(step.get("uses", "")).rpartition("/")[2] != "setup-node":
                continue
            assert step.get("with") == {"node-version-file": ".nvmrc"}, \
                f"job {job_id}: setup-node reads .nvmrc only, not {step.get('with')!r}"
            if job_id in B7_JOB_IDS:
                counted += 1
    assert counted == 3, f"the static, unit and workflows jobs set up Node: {counted} steps seen"

    # WR-ci-6: .nvmrc exists and holds a bare major (check.py skeleton_layout says so too).
    assert NVMRC_PATH.is_file(), "next/.nvmrc is the one home of the Node version"
    version = NVMRC_PATH.read_text(encoding="utf-8").strip()
    assert re.fullmatch(r"\d+", version), f".nvmrc holds a bare major: {version!r}"


def test_node_from_nvmrc() -> None:
    """T5: each setup-node step reads .nvmrc and nothing else; .nvmrc names a bare major."""
    doc = load_ci()
    core_node_from_nvmrc(doc)

    # WR-ci-C1-3: setup-node is read in any capitalisation, and held all the same.
    capped = copy.deepcopy(doc)
    capped["jobs"]["node-caps"] = {"name": "node-caps", "runs-on": "ubuntu-latest", "timeout-minutes": 10,
                                   "steps": [{"uses": "Actions/Setup-Node@v7", "with": {"node-version": "22"}}]}
    with pytest.raises(AssertionError, match=r"reads \.nvmrc only"):
        core_node_from_nvmrc(capped)

    # widen-ci-r3-C1-1: a third-party fork of setup-node is setup-node still --
    # the repository part of the name decides, whoever owns it.  A fork that
    # writes node-version '22' would put a Node version outside .nvmrc, its one
    # home, past T5.
    forked = copy.deepcopy(doc)
    forked["jobs"]["node-fork"] = {"name": "node-fork", "runs-on": "ubuntu-latest", "timeout-minutes": 10,
                                   "steps": [{"uses": f"some-org/setup-node@{'b' * 40}",
                                              "with": {"node-version": "22"}}]}
    with pytest.raises(AssertionError, match=r"reads \.nvmrc only"):
        core_node_from_nvmrc(forked)


def core_paths_exist(doc: dict) -> None:
    """T6's assertions."""
    checked = 0
    for job_id, job in doc["jobs"].items():
        for step in job.get("steps") or []:
            if not isinstance(step, dict):
                continue
            run = step.get("run")
            if not isinstance(run, str):
                continue
            for word in _RUN_LINE_WORDS.findall(run):
                word = word.rstrip(".,;")
                if any(ch in word for ch in "*?["):
                    hits = glob.glob(str(NEXT / word))
                    assert hits, f"job {job_id}: the glob {word} matches nothing under next/"
                else:
                    assert (NEXT / word).exists(), f"job {job_id}: the path {word} does not exist under next/"
                checked += 1
    assert checked >= 6, f"the workflow names its paths: only {checked} checked"


def test_paths_exist() -> None:
    """T6: every path word exists, every glob matches a file (the globs run under failglob)."""
    core_paths_exist(load_ci())


def core_coverage(doc: dict, tmp_path: Path) -> None:
    """T7's assertions: E1 as written, then the altered copies E3, E4, E5.

    ``coverage_with`` edits the real unit job and keeps the rest of the step
    and of the include rows, so a later unit's own ``--ignore-glob`` token on
    the line survives the edit (WR-ci-1).  Under the split (CI-10) the unit
    line runs the parts' words through its matrix: a second job over
    tests/lint is minted by extending one part's words (E4), and the stray
    ignore of E5 is flagged once a leg.
    """

    def coverage_with(*, drop_static_check: bool = False, add_glob: str | None = None,
                      extend_first_part: str | None = None) -> list[str]:
        altered = copy.deepcopy(doc)
        if drop_static_check:
            altered["jobs"]["static"]["steps"] = [
                s for s in altered["jobs"]["static"]["steps"] if s.get("name") != "Static checks"
            ]
        for step in altered["jobs"]["unit"]["steps"]:
            if step.get("name") == UNIT_PYTEST_STEP:
                edited = step["run"]
                if add_glob:
                    edited = f"{edited.rstrip()} --ignore-glob='{add_glob}'"
                step["run"] = edited
        if extend_first_part:
            # CI-10: the words live in the include rows now; a second job over
            # a directory is minted by growing one part's words.
            altered["jobs"]["unit"]["strategy"]["matrix"]["include"][0]["tests"] += \
                " " + extend_first_part
        return coverage_problems(altered, pyproject_testpaths())

    assert coverage_problems(doc, pyproject_testpaths()) == [], "E1: the four directories, CI as written"

    missing = coverage_with(drop_static_check=True)
    assert missing == ["tests/lint is run by no job"], f"E3: {missing}"

    doubled = coverage_with(extend_first_part="tests/lint")
    assert doubled == ["tests/lint is run by 2 jobs: static, unit"], f"E4: {doubled}"

    stranger = coverage_with(add_glob="tests/team/*")
    legs = len([call for call in pytest_calls(doc, pyproject_testpaths()) if call["job"] == "unit"])
    assert stranger == ["unit ignores tests/team, which is not in testpaths"] * legs, \
        f"E5: the stray ignore is flagged once a leg ({legs}): {stranger}"

    rebuilt = coverage_with()
    assert rebuilt == [], "E1 holds with the steps carried over unedited"


def test_testpaths_coverage(tmp_path: Path) -> None:
    """T7: the real tree is covered (E1); one broken copy per E3, E4, E5."""
    core_coverage(load_ci(), tmp_path)


def test_coverage_examples() -> None:
    """T7 continued: E2, E6, E7."""
    doc = load_ci()
    testpaths = pyproject_testpaths()

    # E2 (STACK-ci-1; the sentence the split rewrote, CI-10): the unit job no
    # longer runs the testpaths tree blindly — its legs run the parts' words —
    # so a directory ADDED to testpaths is run by no leg, and R2 flags it: the
    # parts must grow a word.  What needs no edit of ci.yml is a new test FILE
    # under a directory a part already runs, which the round's own tests hold
    # (tests/lint/test_ci_legs_split.py, L1 and L6).  The added directory is
    # checked not to be in testpaths already, so the example cannot mistake a
    # duplicate for the addition.
    added = "tests/e2-added"
    assert added not in testpaths, f"E2's added directory is already in testpaths: {added}"
    assert coverage_problems(doc, testpaths + [added]) == ["tests/e2-added is run by no job"], \
        "E2: a directory added to testpaths is run by no leg, and R2 flags it"

    # E2b (STACK-ci-1): a directory REPEATED in testpaths is one directory.  The
    # first entry of the real list is run by the unit job alone, so the count
    # must not manufacture a phantom second runner out of the repetition --
    # without the count-once rule this reads 'tests/unit is run by 2 jobs:
    # unit, unit', the stack failure that the dedupe answered.
    assert coverage_problems(doc, testpaths + [testpaths[0]]) == [], \
        "E2b: a repeated testpaths entry is counted once"

    # E2c (widen-ci-r3-C2-1): a testpaths entry lying UNDER another cannot be
    # measured, for pytest would collect the child with the parent: both
    # checkers refuse the list. The ledger's resolution asks for the refusal;
    # the single longest owner (_testpaths_owner) decides the run.
    nested = "tests/lint/widen-e2c"
    _fails_loudly(lambda: coverage_problems(doc, testpaths + [nested]), "testpaths nest")
    _fails_loudly(lambda: second_coverage_problems(doc, testpaths + [nested]), "testpaths nest")

    # E6, WR-ci-6: never a skip.  Both checkers refuse an empty testpaths list
    # before the calls are read (ci-legs-C1-3), so the refusal is held on the
    # real document, as it was held before the split.
    _fails_loudly(lambda: coverage_problems(doc, []),
                  "pyproject.toml has no testpaths: cannot measure")
    _fails_loudly(lambda: second_coverage_problems(doc, []),
                  "pyproject.toml has no testpaths: cannot measure")

    slim = {"jobs": {"static": {"steps": [{"run": "uv run pytest -q -k smoke"}]}}}  # E7
    _fails_loudly(lambda: coverage_problems(slim, ["tests/unit"]),
                  r"unreadable pytest line: uv run pytest -q -k smoke")


def test_coverage_loopholes(tmp_path: Path) -> None:
    """T7, WR-ci-8: constructions that change what pytest collects behind a line's back."""
    def unit_run_variant(run: str) -> dict:
        doc = load_ci()
        for step in doc["jobs"]["unit"]["steps"]:
            if step.get("name") == UNIT_PYTEST_STEP:
                step["run"] = run
        return doc

    base_line = _step_text(load_ci(), "unit", UNIT_PYTEST_STEP)

    # (1) a cd before the pytest line, (6) an exit 0: the line is not the whole step.
    for variant in (f"cd tests/unit\n{base_line}", f"exit 0\n{base_line}"):
        with pytest.raises(AssertionError, match="not a single pytest line"):
            coverage_problems(unit_run_variant(variant), pyproject_testpaths())

    # (2) a working-directory, (3) a step env, (5) an if, (8) continue-on-error:
    # the step is refused outright.
    for key, value in (("working-directory", "tests/unit"), ("env", {"X": "1"}), ("if", "false"),
                       ("continue-on-error", True)):
        doc = load_ci()
        for step in doc["jobs"]["unit"]["steps"]:
            if step.get("name") == UNIT_PYTEST_STEP:
                step[key] = value
        with pytest.raises(AssertionError, match="carries working-directory, if, env or continue-on-error"):
            coverage_problems(doc, pyproject_testpaths())

    # (4) PYTEST_ADDOPTS, at the job level or the workflow level: G10 refuses it.
    doc = load_ci()
    doc["jobs"]["unit"]["env"] = {"PYTEST_ADDOPTS": "-k smoke"}
    assert any("PYTEST_ADDOPTS" in p for p in general_problems(doc)), "G10 sees a job-level PYTEST_ADDOPTS"
    doc = load_ci()
    doc["env"] = {"PYTEST_ADDOPTS": "-k smoke"}
    assert any("PYTEST_ADDOPTS" in p for p in general_problems(doc)), "G10 sees a workflow-level PYTEST_ADDOPTS"
    assert general_problems(load_ci()) == [], "the real workflow sets no PYTEST_ADDOPTS"

    # (7) a later job running a subdirectory of a testpaths directory runs it twice.
    doc = load_ci()
    doc["jobs"]["later"] = {"name": "later", "runs-on": "ubuntu-latest", "timeout-minutes": 10,
                            "steps": [{"uses": "actions/checkout@v6"},
                                      {"run": "uv run --no-sync pytest -q tests/unit/sub"}]}
    problems = coverage_problems(doc, pyproject_testpaths())
    assert "tests/unit is run by 2 jobs: unit, later" in problems, problems

    # (9, WR-ci-8) the uv option set is closed: --directory and --env-file change
    # what uv, and so pytest, sees, behind the line's back.
    for inserted in ("--directory tests/unit", "--env-file ci.env"):
        doc_uv = load_ci()
        for step in doc_uv["jobs"]["unit"]["steps"]:
            if step.get("name") == UNIT_PYTEST_STEP:
                step["run"] = step["run"].replace("uv run ", f"uv run {inserted} ", 1)
        with pytest.raises(AssertionError, match="unreadable pytest line"):
            coverage_problems(doc_uv, pyproject_testpaths())

    # (10, WR-ci-8) a directory word is normalised: no '.', '..' or empty segment,
    # so no spelling dodges the twice-run count and tests/. is not the whole tree.
    for directory in ("tests/./unit", "tests//unit", "tests/."):
        doc_dirs = load_ci()
        doc_dirs["jobs"]["later-dir"] = {"name": "later-dir", "runs-on": "ubuntu-latest",
                                         "timeout-minutes": 10,
                                         "steps": [{"uses": "actions/checkout@v6"},
                                                   {"run": f"uv run --no-sync pytest -q {directory}"}]}
        with pytest.raises(AssertionError, match="unreadable pytest line"):
            coverage_problems(doc_dirs, pyproject_testpaths())

    # (10b, CI-10, ci-legs-C1-1) a pattern word is <D>/<S>: D a plainly spelled
    # directory word rooted in a testpaths entry, S the one file-name segment
    # that carries a wildcard.  A wildcard in a directory segment (tests/*,
    # tests/*/test_a*.py) is no word of a pytest line: bash would expand it
    # where the leg runs, and the checkers would count it under no testpaths
    # directory.  Nor is a plain file name a word ('never a file named without
    # a wildcard').  Both checkers refuse each one.
    for word in ("tests/*", "tests/u*", "tests/[u]nit", "tests/hook?",
                 "tests/*/test_a*.py", "tests/unit/test_env.py"):
        doc_wild = load_ci()
        doc_wild["jobs"]["later-wild"] = {"name": "later-wild", "runs-on": "ubuntu-latest",
                                          "timeout-minutes": 10,
                                          "steps": [{"uses": "actions/checkout@v6"},
                                                    {"run": f"uv run --no-sync pytest -q {word}"}]}
        for checker in (coverage_problems, second_coverage_problems):
            with pytest.raises(AssertionError, match="unreadable pytest line"):
                checker(doc_wild, pyproject_testpaths())

    # (10c, CI-10, ci-legs-C1-1) the five patterns the workflow's own include
    # rows hold are still read, each entered under the testpaths directory it
    # names: a later job over one of the unit's own words runs tests/unit a
    # second time, in both checkers.  (The pattern word itself is also counted
    # by T7's stranger clause, so the two checkers' full lists carry the word's
    # own twice-run line beside the directory's; the two agree.)
    for word in ("tests/unit/test_[!e-z]*.py", "tests/unit/test_[e-f]*.py",
                 "tests/unit/test_[g-i]*.py", "tests/unit/test_[j-r]*.py",
                 "tests/unit/test_[s-z]*.py"):
        doc_pat = load_ci()
        doc_pat["jobs"]["later-part"] = {"name": "later-part", "runs-on": "ubuntu-latest",
                                         "timeout-minutes": 10,
                                         "steps": [{"uses": "actions/checkout@v6"},
                                                   {"run": f"uv run --no-sync pytest -q {word}"}]}
        mine = coverage_problems(doc_pat, pyproject_testpaths())
        theirs = second_coverage_problems(doc_pat, pyproject_testpaths())
        assert sorted(mine) == sorted(theirs), word
        assert "tests/unit is run by 2 jobs: unit, later-part" in mine, mine

    # (11, WR-ci-8) the job whose pytest line runs the testpaths directories
    # carries no job-level if: the twin of the step-level refusal.
    doc_if = load_ci()
    doc_if["jobs"]["unit"]["if"] = "false"
    with pytest.raises(AssertionError, match="a job with a pytest step carries a job-level if"):
        coverage_problems(doc_if, pyproject_testpaths())

    # (11b, WR-ci-C2-2) a later job whose pytest call runs a directory OUTSIDE
    # testpaths may stay conditional: the e2e-smoke shape of the spec, which
    # runs only when the changed paths call for it.
    doc_e2e = load_ci()
    doc_e2e["jobs"]["e2e-smoke"] = {"name": "e2e-smoke", "runs-on": "ubuntu-latest", "timeout-minutes": 30,
                                    "if": "github.event_name == 'pull_request'",
                                    "steps": [{"uses": "actions/checkout@v6"},
                                              {"run": "uv run --no-sync pytest -q tests/e2e"}]}
    assert coverage_problems(doc_e2e, pyproject_testpaths()) == []

    # (11b', team-sync, T7's clause) a directory of tests/ outside testpaths
    # that holds test files is run by exactly one job, the one whose run text
    # holds pytest and that directory: tests/gitfloor is the real case, and a
    # second job naming it is the break.
    doc_floor_break = load_ci()
    doc_floor_break["jobs"]["git-floor-too"] = {
        "name": "git-floor-too", "runs-on": "ubuntu-latest", "timeout-minutes": 10,
        "steps": [{"uses": "actions/checkout@v6"},
                  {"run": "uv run --no-sync pytest -q tests/gitfloor"}],
    }
    floor_problems = coverage_problems(doc_floor_break, pyproject_testpaths())
    assert any("tests/gitfloor is run by 2 jobs" in line for line in floor_problems), floor_problems

    # (11c, WR-ci-C2-2) the other half of the if-refusal: a call whose DIRECTORY
    # ARGUMENT is inside testpaths refuses a job-level if too.  hooks-later runs
    # tests/hooks under an if while the unit line ignores tests/hooks/* -- the
    # 3.2 shape of a hooks unit.  Without the refusal, tests/hooks would run
    # only on pull requests and R2 would not see it.
    doc_hooks = load_ci()
    for step in doc_hooks["jobs"]["unit"]["steps"]:
        if step.get("name") == UNIT_PYTEST_STEP:
            step["run"] = f"{step['run'].rstrip()} --ignore-glob='tests/hooks/*'"
    doc_hooks["jobs"]["hooks-later"] = {"name": "hooks-later", "runs-on": "ubuntu-latest",
                                        "timeout-minutes": 10,
                                        "if": "github.event_name == 'pull_request'",
                                        "steps": [{"uses": "actions/checkout@v6"},
                                                  {"run": "uv run --no-sync pytest -q tests/hooks"}]}
    with pytest.raises(AssertionError, match="a job with a pytest step carries a job-level if"):
        coverage_problems(doc_hooks, pyproject_testpaths())

    # (12 to 15, WR-ci-C2-1) the four grammar branches no other case reaches.
    # (12) a pytest line that does not start with `uv run` is refused (5.4: before
    # it only `uv run` and its options).
    with pytest.raises(AssertionError, match="unreadable pytest line"):
        coverage_problems(unit_run_variant("python -m pytest -q --ignore-glob='tests/lint/*'"),
                          pyproject_testpaths())

    # (13) --python with no value is refused.
    with pytest.raises(AssertionError, match="unreadable pytest line"):
        coverage_problems(unit_run_variant("uv run --frozen --python pytest -q --ignore-glob='tests/lint/*'"),
                          pyproject_testpaths())

    # (14) the --ignore-glob value is held to the directory-word shape.
    with pytest.raises(AssertionError, match="unreadable pytest line"):
        coverage_problems(unit_run_variant("uv run --frozen pytest -q --ignore-glob='tests/./lint/*'"),
                          pyproject_testpaths())

    # (15) --python=<v> and --quiet are accepted, as the grammar spells them.
    spelled = unit_run_variant("uv run --quiet --python=3.11 pytest -q --ignore-glob='tests/lint/*'")
    assert coverage_problems(spelled, pyproject_testpaths()) == []

    # (16, CI-10, ci-legs-C1-2) a pattern word under its own --ignore-glob
    # still runs: bash hands pytest the matched files as explicit arguments,
    # and pytest collects an explicit file whatever --ignore-glob says
    # (measured in a scratch project under failglob: tests/unit
    # --ignore-glob='tests/unit/*' collects nothing, while
    # tests/unit/test_[a-z]*.py --ignore-glob='tests/unit/*' collects both
    # tests).  The suppression is for directory words only, so the 3.2 edit for
    # tests/unit hides nothing: the legs' patterns still run tests/unit, and a
    # later job over tests/unit makes it two, in both checkers.
    doc_ig = load_ci()
    for step in doc_ig["jobs"]["unit"]["steps"]:
        if step.get("name") == UNIT_PYTEST_STEP:
            step["run"] = f"{step['run'].rstrip()} --ignore-glob='tests/unit/*'"
    doc_ig["jobs"]["later-ig"] = {"name": "later-ig", "runs-on": "ubuntu-latest",
                                  "timeout-minutes": 10,
                                  "steps": [{"uses": "actions/checkout@v6"},
                                            {"run": "uv run --frozen pytest -q tests/unit"}]}
    doubled = ["tests/unit is run by 2 jobs: unit, later-ig"]
    assert coverage_problems(doc_ig, pyproject_testpaths()) == doubled, "the 3.2 edit hides no run"
    assert second_coverage_problems(doc_ig, pyproject_testpaths()) == doubled, "the 3.2 edit hides no run"


def test_second_coverage() -> None:
    """R2 held to a second checker over generated workflows (STACK-ci-1, WR-ci-C2-2).

    ``coverage_problems`` and ``second_coverage_problems`` must agree case for
    case -- the same problems, or the same refusal -- over generated workflows
    and testpaths lists, as T15 holds the roster comparison to its second
    checker (test_ci_validate.py).  The generated space leans on the branches
    the fixed cases taught: a duplicated testpaths entry, an entry nested in
    another, a repeated directory word, two steps of one job over one
    directory, a stray --ignore-glob, and an if on jobs that do and do not
    collect from testpaths.
    """
    import random

    rng = random.Random(7)
    # A pattern word in the pool (ci-legs-C1-1, ci-legs-C1-2): the differential
    # then reaches the pattern-word branches of the two checkers, the
    # suppression of a directory word its own line's --ignore-glob names and
    # the not-suppression of a pattern word.  A pattern word is refused when
    # no testpaths entry roots it, so the generator keeps its root in
    # testpaths and the word parses wherever a generated case runs it.
    word_pool = ["tests/a", "tests/b", "tests/a/sub", "tests/z", "tests/a/test_[a-m]*.py"]
    ignore_pool = ["tests/a", "tests/b", "tests/n"]

    for index in range(300):
        testpaths = rng.sample(["tests/a", "tests/b", "tests/a/sub"], rng.randint(1, 3))
        if "tests/a" not in testpaths:
            testpaths.insert(0, "tests/a")
        if rng.random() < 0.35:  # a repeated entry, the STACK-ci-1 shape
            testpaths.insert(rng.randrange(len(testpaths) + 1), rng.choice(testpaths))

        jobs: dict = {}
        for j in range(rng.randint(1, 3)):
            steps = [{"uses": "actions/checkout@v6"}]
            for _ in range(rng.randint(1, 2)):  # two steps may cover one directory
                words = [rng.choice(word_pool) for _ in range(rng.choice((0, 1, 1, 2, 2)))]
                line = "uv run --no-sync pytest -q " + " ".join(words)
                if rng.random() < 0.4:
                    line += f" --ignore-glob='{rng.choice(ignore_pool)}/*'"
                steps.append({"name": f"step {len(steps)}", "run": line.strip()})
            job = {"name": f"j{j}", "runs-on": "ubuntu-latest", "timeout-minutes": 10, "steps": steps}
            if rng.random() < 0.3:
                job["if"] = "github.event_name == 'pull_request'"
            jobs[f"j{j}"] = job
        doc = {"jobs": jobs}

        try:
            mine, mine_err = coverage_problems(doc, list(testpaths)), None
        except AssertionError as exc:
            mine, mine_err = None, exc
        try:
            theirs, theirs_err = second_coverage_problems(doc, list(testpaths)), None
        except AssertionError as exc:
            theirs, theirs_err = None, exc

        # Agreement first on whether the case is refused at all, then on the
        # refusal's nature (the grammar refuses read alike; only the second
        # checker's own if-verdict may differ in wording), then on the list.
        assert (mine is None) == (theirs is None), \
            f"case {index} (testpaths {testpaths}): {mine_err or mine} against {theirs_err or theirs}"
        if mine_err is not None:
            assert ("job-level if" in str(mine_err)) == ("job-level if" in str(theirs_err)), \
                f"case {index}: {mine_err} against {theirs_err}"
        else:
            assert sorted(mine) == sorted(theirs), f"case {index} (testpaths {testpaths})"


def _scratch_pytest_project(tmp_path: Path) -> Path:
    scratch = tmp_path / "proj"
    (scratch / "tests" / "core").mkdir(parents=True)
    (scratch / "tests" / "lint").mkdir(parents=True)
    (scratch / "pyproject.toml").write_text(
        '[tool.pytest.ini_options]\ntestpaths = ["tests/core", "tests/lint"]\n', encoding="utf-8"
    )
    (scratch / "tests" / "core" / "test_one.py").write_text("def test_one():\n    assert True\n", encoding="utf-8")
    (scratch / "tests" / "lint" / "test_linted.py").write_text("def test_linted():\n    assert True\n", encoding="utf-8")
    return scratch


def _run_pytest(scratch: Path, option: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *option],
        cwd=scratch, stdin=subprocess.DEVNULL, timeout=120, capture_output=True, text=True,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )


def test_unit_options(tmp_path: Path) -> None:
    """T8: the unit line's option collects nothing of tests/lint; --ignore= would."""
    scratch = _scratch_pytest_project(tmp_path)

    good = _run_pytest(scratch, ["--ignore-glob=tests/lint/*"])
    assert good.returncode == 0, good.stdout + good.stderr
    assert "test_linted" not in good.stdout, "the ignore-glob collects nothing of tests/lint"
    assert "1 passed" in good.stdout, good.stdout

    # The same input accepted is the refusal's premise: --ignore= leaves lint in.
    bad = _run_pytest(scratch, ["--ignore=tests/lint"])
    assert bad.returncode == 0, bad.stdout + bad.stderr
    assert "2 passed" in bad.stdout, "the record shows --ignore= does NOT exclude a testpaths directory"


#: ORCH-2269: the report options of the unit legs, as the workflow writes them.
UNIT_DURATIONS_OPTIONS = ["--durations=40", "--durations-min=5.0"]


def test_the_unit_legs_print_their_slowest_cases(tmp_path: Path) -> None:
    """ORCH-2269: every leg of the ``unit`` job prints its slowest cases --
    ``--durations=40 --durations-min=5.0`` behind ``-q``, before the part's
    words -- so a hosted log names the case that waits (the macOS leg unit-8
    of check/22 was cancelled at its bound of 75 minutes with one stretch of
    1,214 seconds its log could not name). The grammar reads the two options
    in their ``=`` spelling alone, as options that name no test: the same
    directories and ignores as the line without them; every other spelling
    stays unreadable. Played on a scratch project, a line with the options
    collects the same cases and ends with the same exit status as the line
    without them, green and red."""
    doc = load_ci()
    testpaths = pyproject_testpaths()
    unit_job = doc["jobs"]["unit"]
    unit_calls = [call for call in pytest_calls(doc, testpaths) if call["job"] == "unit"]
    assert len(unit_calls) == len(leg_matrices(unit_job)) > 0, "one pytest call a unit leg"
    for call in unit_calls:
        tokens = shlex.split(call["line"])
        at = tokens.index("pytest")
        assert tokens[at + 1:at + 4] == ["-q", *UNIT_DURATIONS_OPTIONS], \
            f"the unit leg prints its slowest cases, the options behind -q: {call['line']}"
        assert all(tokens.count(option) == 1 for option in UNIT_DURATIONS_OPTIONS), call["line"]
        assert call["dirs"] and not call["ignores"], call

    plain = _parse_pytest_line("unit", "uv run --frozen --python 3.11 pytest -q tests/unit", testpaths)
    timed = _parse_pytest_line(
        "unit", "uv run --frozen --python 3.11 pytest -q --durations=40 --durations-min=5.0 tests/unit",
        testpaths)
    assert (timed["dirs"], timed["ignores"]) == (plain["dirs"], plain["ignores"]) == (["tests/unit"], []), \
        "the report options name no directory and no ignore"
    for unread in ("--durations", "--durations=", "--durations=all", "--durations=4x", "--durations=40=5",
                   "--durations 40", "--durations-min", "--durations-min=", "--durations-min=fast",
                   "--durations-min=5.", "--durations-min 5.0", "--durations-max=5", "-rA", "--co"):
        with pytest.raises(AssertionError, match="unreadable pytest line"):
            _parse_pytest_line("unit", f"uv run --frozen pytest -q {unread} tests/unit", testpaths)

    # The options change neither what is collected nor how the line ends.
    scratch = _scratch_pytest_project(tmp_path)
    ignore = ["--ignore-glob=tests/lint/*"]
    for world in ("green", "red"):
        if world == "red":
            (scratch / "tests" / "core" / "test_two.py").write_text(
                "def test_two():\n    assert False\n", encoding="utf-8")
        without = _run_pytest(scratch, ignore)
        with_them = _run_pytest(scratch, ignore + UNIT_DURATIONS_OPTIONS)
        assert with_them.returncode == without.returncode == (0 if world == "green" else 1), \
            (world, without.returncode, with_them.returncode, with_them.stdout + with_them.stderr)
        listed = [_run_pytest(scratch, ignore + extra + ["--collect-only"]).stdout
                  for extra in ([], UNIT_DURATIONS_OPTIONS)]
        cases = [sorted(line for line in text.splitlines() if "::" in line) for text in listed]
        assert cases[0] == cases[1] and len(cases[0]) == (1 if world == "green" else 2), (world, cases)
        summary = "1 passed" if world == "green" else "1 failed, 1 passed"
        assert summary in without.stdout and summary in with_them.stdout, \
            (world, without.stdout, with_them.stdout)


def core_workflows_step(doc: dict, tmp_path: Path) -> None:
    """T9's assertions: the workflows step, run from a file in scratch trees (D3)."""
    step = next(s for s in doc["jobs"]["workflows"]["steps"] if s.get("name") == "Workflow and conformance tests")
    text = step["run"]

    root = tmp_path / "tree"
    (root / "tests" / "workflows").mkdir(parents=True)
    (root / "tests" / "conformance").mkdir(parents=True)
    (root / "tests" / "workflows" / "one.test.mjs").write_text(
        "import test from 'node:test'\ntest('one', () => {})\n", encoding="utf-8"
    )
    (root / "tests" / "conformance" / "two.test.mjs").write_text(
        "import test from 'node:test'\ntest('two', () => {})\n", encoding="utf-8"
    )
    env = child_env(tmp_path, "node", "bash")
    env["HOME"] = str(tmp_path)

    done = run_step(text, matrix={}, cwd=root, env=env)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "pass 2" in done.stdout, done.stdout

    (root / "tests" / "conformance" / "two.test.mjs").unlink()
    (root / "tests" / "conformance").rmdir()
    nomatch = run_step(text, matrix={}, cwd=root, env=env)
    assert nomatch.returncode != 0, "a glob that matches nothing fails the step"
    assert "no match" in (nomatch.stderr + nomatch.stdout), nomatch.stderr + nomatch.stdout

    (root / "tests" / "conformance").mkdir()
    (root / "tests" / "conformance" / "boom.test.mjs").write_text(
        "import test from 'node:test'\ntest('boom', () => { throw new Error('loud') })\n", encoding="utf-8"
    )
    failing = run_step(text, matrix={}, cwd=root, env=env)
    assert failing.returncode != 0, "a failing test fails the step"


def test_workflows_step(tmp_path: Path) -> None:
    """T9: the workflows step, run from a file in scratch trees (D3)."""
    core_workflows_step(load_ci(), tmp_path)


def _launcher_flags_of_launch_sh() -> list[str]:
    """The five flags of both `"$uv" run` lines of launch.sh (lines 154 and 175 at the base)."""
    flags = []
    for line in LAUNCH_SH.read_text(encoding="utf-8").splitlines():
        if '$uv" run' in line:
            tokens = shlex.split(line.split("$uv\" run", 1)[1])
            head = tokens[: tokens.index("--script")]
            if not flags:
                flags = head
            else:
                assert flags == head, f"the launcher's two run lines carry the same flags: {head}"
    assert flags, "launch.sh runs its scripts through uv"
    return flags


def core_launcher_step(doc: dict, tmp_path: Path) -> None:
    """T10's assertions: D4, against the doc's own launcher step."""
    step = _step_text(doc, "unit", "The launcher's flags select this leg's Python")
    inner = re.search(r"uv run (.*) python -c", step).group(1)
    step_flags = shlex.split(inner)

    assert step_flags == _launcher_flags_of_launch_sh(), \
        f"the step's flags are the launcher's: {step_flags}"

    version = "%d.%d" % sys.version_info[:2]
    scratch = tmp_path / "runner-temp"
    scratch.mkdir()
    venv = subprocess.run(
        [shutil.which("uv"), "venv", "--python", sys.executable, ".venv"],
        cwd=scratch, stdin=subprocess.DEVNULL, timeout=120, capture_output=True, text=True,
        env=child_env(tmp_path, "uv"),
    )
    assert venv.returncode == 0, venv.stdout + venv.stderr

    # uv picks the environment it runs `python` from by walking up from the
    # step's cwd, and a stray project in an ancestor of the runner-temp -- a
    # pyproject.toml beside a .venv (this machine's /tmp holds one) --
    # shadows the leg's venv and answers with the wrong Python (WR-lint-16,
    # a runner-temp reached through a symlinked spaced temporary folder). A
    # project file of its own pins the probe to the scratch venv, the way a
    # checkout pins the launcher's.
    (scratch / "pyproject.toml").write_text(
        '[project]\nname = "runner-temp-probe"\nversion = "0"\nrequires-python = ">=3.11"\n',
        encoding="utf-8",
    )

    env = child_env(tmp_path, "uv", "bash", first=str(Path(sys.executable).parent))
    env["RUNNER_TEMP"] = str(scratch)
    ok = run_step(step, matrix={"python": version, "os": "ubuntu-latest"}, cwd=scratch, env=env)
    assert ok.returncode == 0, f"the launcher's flags select this interpreter's version: {ok.stdout}{ok.stderr}"

    wrong = run_step(step, matrix={"python": "9.99", "os": "ubuntu-latest"}, cwd=scratch, env=env)
    assert wrong.returncode != 0, "the step refuses a version the launcher does not pick"
    assert "The launcher would run Python" in wrong.stdout + wrong.stderr, wrong.stdout + wrong.stderr


def test_launcher_step(tmp_path: Path) -> None:
    """T10: D4. The step's flags are launch.sh's; the step picks the leg's Python, or says so."""
    core_launcher_step(load_ci(), tmp_path)


LIVE_REASON = "set CI_LIVE_VALIDATE=1 to run the validator steps"


@pytest.mark.skipif(not os.environ.get("CI_LIVE_VALIDATE"), reason=LIVE_REASON)
def test_validate_steps_live(tmp_path: Path) -> None:
    """T11: U5 against the installed Claude Code. Opt-in: D11 (CI_LIVE_VALIDATE=1).

    All three steps are taken by name from ci.yml (WR-ci-4), so a misspelt
    option in the file fails here too.  ORCH-213: the first step keeps the
    validator's own exit instead of ending the job, so without ``claude`` the
    step stands -- exit 127 kept in the exit file -- and its judge refuses the
    answer by name, that nothing skips.
    """
    claude = shutil.which("claude")
    assert claude, "CI_LIVE_VALIDATE=1 is set but claude is not on PATH"

    doc = load_ci()
    config = tmp_path / "claude-config"
    config.mkdir()
    runner_temp = tmp_path / "runner-temp"
    runner_temp.mkdir()
    (config / "config.json").write_text("{}", encoding="utf-8")
    env = child_env(tmp_path, "bash", "python3", first=str(Path(claude).parent))
    env["CLAUDE_CONFIG_DIR"] = str(config)
    env["DISABLE_AUTOUPDATER"] = "1"
    env["RUNNER_TEMP"] = str(runner_temp)

    strict = run_step(_step_text(doc, "validate", "Validate the plugin"),
                      matrix={"claude": "latest"}, cwd=NEXT, env=env, script_home=tmp_path)
    print(strict.stdout + strict.stderr)
    assert strict.returncode == 0, "the strict validation of the real plugin passes"

    compared = run_step(_step_text(doc, "validate", "What the plugin provides is in the roster"),
                        matrix={"claude": "latest"}, cwd=NEXT, env=env, script_home=tmp_path)
    print(compared.stdout + compared.stderr)
    assert compared.returncode == 0, "the report of the real plugin passes the comparison"

    profile = run_step(_step_text(doc, "validate", "Plugin directory profile (report, non-blocking)"),
                       matrix={"claude": "latest"}, cwd=NEXT, env=env, script_home=tmp_path)
    print(profile.stdout + profile.stderr)
    assert profile.returncode in (0, 1), "the profile step is a report: it may warn (1) but not crash"

    # Set, but claude gone: the first step keeps the validator's exit (127,
    # command not found) and stands; its judge then fails by name on the exit
    # it cannot accept.  RUNNER_TEMP is set: the steps write the report and the
    # exit file the judge reads.
    env_without = child_env(tmp_path, "bash", "python3")
    env_without["CLAUDE_CONFIG_DIR"] = str(config)
    env_without["RUNNER_TEMP"] = str(runner_temp)
    lost = run_step(_step_text(doc, "validate", "Validate the plugin"),
                    matrix={}, cwd=NEXT, env=env_without, script_home=tmp_path)
    print(lost.stdout + lost.stderr)
    assert lost.returncode == 0, "the step keeps the validator's exit, claude or no claude"

    judged = run_step(_step_text(doc, "validate", "What the plugin provides is in the roster"),
                      matrix={}, cwd=NEXT, env=env_without, script_home=tmp_path)
    print(judged.stdout + judged.stderr)
    assert judged.returncode != 0, "the judge accepts no answer without the validator"
    assert "cannot measure: the validator exited 127" in judged.stdout + judged.stderr, \
        judged.stdout + judged.stderr


def test_validate_step_texts(tmp_path: Path) -> None:
    """The validate steps as written run the validator once and judge its answer.

    Not opt-in (WR-ci-4): T11 runs only under CI_LIVE_VALIDATE=1, but these
    hold from the text alone.  The leg check is run with a stub ``claude``
    against D8's contract.  ORCH-213: the validator's exit no longer ends the
    job -- ``--strict`` treats every warning as an error -- so the first step
    keeps the exit in a file and the second step's judge decides from the
    answer's content.
    """
    doc = load_ci()
    strict = _step_text(doc, "validate", "Validate the plugin")
    compared = _step_text(doc, "validate", "What the plugin provides is in the roster")
    # The strict step pinned by equality (ORCH-213, ruling G): one validator
    # line, nothing silenced, its exit kept, the step never dying with it -- a
    # second run of the validator or a redirect of its complaints would pass a
    # looser pin and still answer the leg wrong.
    assert strict.strip() == (
        "set +e\n"
        "claude plugin validate --strict --json plugins/vsdd-factory > \"$RUNNER_TEMP/validate.json\"\n"
        "echo $? > \"$RUNNER_TEMP/validate.exit\"\n"
        "set -e"
    ), strict
    # Containment for the roster step: `lint-close` (6) extends its script call
    # with --complete, so the step's parts are held singly, not as a whole.
    assert "claude" not in compared, "the validator runs once; the roster step only judges the answer"
    assert 'tests/lint/test_ci_validate.py "$RUNNER_TEMP/validate.json"' in compared, compared
    assert '--exit "$RUNNER_TEMP/validate.exit"' in compared, compared

    leg = _step_text(doc, "validate", "The installed Claude Code is this leg's")
    stubs = tmp_path / "bin"
    stubs.mkdir()
    workdir = tmp_path / "cwd"
    workdir.mkdir()

    def leg_exit_for(version_line: str, matrix: dict) -> subprocess.CompletedProcess:
        (stubs / "claude").write_text("#!/bin/sh\n" + f"printf '%s\\n' '{version_line}'\n", encoding="utf-8")
        (stubs / "claude").chmod(0o755)
        env = child_env(tmp_path, "bash", first=str(stubs))
        done = run_step(leg, matrix=matrix, cwd=workdir, env=env, script_home=tmp_path)
        print(done.stdout + done.stderr)
        return done

    # Below the floor, on the floor leg: exit 1 with the message (D8).
    stale = leg_exit_for("2.1.330 (Claude Code)", {"claude": "2.1.331"})
    assert stale.returncode != 0, "the leg check refuses a Claude Code below the floor"
    assert "Claude Code 2.1.330 is installed, not 2.1.331." in stale.stdout + stale.stderr

    # Exactly the floor, and latest on any version: exit 0.
    exact = leg_exit_for("2.1.331 (Claude Code)", {"claude": "2.1.331"})
    assert exact.returncode == 0, "the leg check passes the floor leg"
    newest = leg_exit_for("2.1.999 (Claude Code)", {"claude": "latest"})
    assert newest.returncode == 0, "the leg check does not hold the latest leg to a version"


def test_validate_leg_judges_a_red_strict_answer(tmp_path: Path) -> None:
    """The 2.1.336 leg through the two steps' own texts, with a stand-in ``claude``.

    ORCH-213: the stored answer of this tree (LATEST_REPORT, the judge file
    keeps it) has `success` false -- what --strict answers when it warns -- so
    the validator's exit is 1 and the old step died with it.  Here the first
    step stands although the stand-in exits 1, and the second step's judge
    passes the answer with the known warning's line printed.  An answer with a
    warning on no row of KNOWN_WARNINGS, or an exit neither 0 nor the strict
    failure, fails that step by name.
    """
    doc = load_ci()
    strict = _step_text(doc, "validate", "Validate the plugin")
    compared = _step_text(doc, "validate", "What the plugin provides is in the roster")
    runner_temp = tmp_path / "runner-temp"
    runner_temp.mkdir()
    stubs = tmp_path / "bin"
    stubs.mkdir()

    def stub_with(answer: dict, exit_status: int) -> None:
        stub = stubs / "claude"
        stub.write_text("#!/bin/sh\nprintf '%s\\n' " + shlex.quote(json.dumps(answer))
                        + f"\nexit {exit_status}\n", encoding="utf-8")
        stub.chmod(0o755)

    env = child_env(tmp_path, "bash", "python3", first=str(stubs))
    env["RUNNER_TEMP"] = str(runner_temp)
    report = runner_temp / "validate.json"

    def judged_step():
        return run_step(compared, matrix={}, cwd=NEXT, env=env, script_home=tmp_path)

    stub_with(LATEST_REPORT, 1)
    done = run_step(strict, matrix={"claude": "latest"}, cwd=NEXT, env=env, script_home=tmp_path)
    assert done.returncode == 0, f"the validator's exit 1 no longer ends the step: {done.stdout}{done.stderr}"
    assert json.loads(report.read_text(encoding="utf-8"))["success"] is False, report.read_text(encoding="utf-8")

    done = judged_step()
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.stdout.startswith("ok: 20 agents, 13 skills, 10 workflows"), done.stdout
    assert KNOWN_WARNINGS[0]["prefix"] in done.stdout, done.stdout

    # A warning on no row of the judge's table still fails the leg, its words printed.
    stranger = copy.deepcopy(LATEST_REPORT)
    stranger["contents"][0]["warnings"].append(
        {"path": "fonts", "message": "a warning of a later release", "code": None})
    stub_with(stranger, 1)
    assert run_step(strict, matrix={"claude": "latest"}, cwd=NEXT, env=env, script_home=tmp_path).returncode == 0
    done = judged_step()
    assert done.returncode != 0, done.stdout + done.stderr
    assert "warning not on the known list" in done.stdout and "fonts" in done.stdout, done.stdout

    # An exit neither 0 nor the strict failure is refused by name.
    stub_with(LATEST_REPORT, 2)
    assert run_step(strict, matrix={"claude": "latest"}, cwd=NEXT, env=env, script_home=tmp_path).returncode == 0
    done = judged_step()
    assert done.returncode != 0, done.stdout + done.stderr
    assert "cannot measure: the validator exited 2, not 0 or the strict failure 1" in done.stdout, done.stdout


def core_fresh_checkout(doc: dict) -> None:
    """T12's assertions, by rule prefix (WR-ci-9)."""
    problems = [p for p in general_problems(doc) if p.startswith(("G2:", "G8:"))]
    assert problems == [], "every job starts from a fresh checkout and downloads nothing cached"
    for job_id, job in doc["jobs"].items():
        steps = job.get("steps") or []
        assert steps and isinstance(steps[0], dict) \
            and action_name(steps[0].get("uses", "")) == "actions/checkout", f"job {job_id}"


def test_fresh_checkout_first() -> None:
    """T12: ORCH-9 part 3. Rules G2 and G8 hold for every job of the real file."""
    doc = load_ci()
    core_fresh_checkout(doc)
    text = CI_PATH.read_text(encoding="utf-8")
    assert MARKER_LINE in text, "the marker line stands for the units to come"

    # WR-ci-C1-3: a checkout spelt with odd capitals is still the checkout that
    # G2 accepts, so T12 reads it as one too.
    capped = copy.deepcopy(doc)
    capped["jobs"]["checkout-caps"] = {"name": "checkout-caps", "runs-on": "ubuntu-latest",
                                       "timeout-minutes": 10,
                                       "steps": [{"uses": "Actions/Checkout@v6"}, {"run": "echo hello"}]}
    core_fresh_checkout(capped)


# ---------------------------------------------------------------------- T3.


def _copy_with_extra_job(tmp_path: Path, job: dict) -> dict:
    doc = load_ci()
    doc["jobs"]["added-example"] = job
    copy = tmp_path / "ci-extra.yml"
    copy.write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")
    return load_ci(copy)


WELL_FORMED_EXTRA_JOB = {
    "name": "added-example",
    "runs-on": "ubuntu-latest",
    "timeout-minutes": 20,
    "steps": [
        {"uses": "actions/checkout@v6"},
        {"name": "one thing", "run": "echo hello"},
    ],
}


def test_general_rules(tmp_path: Path) -> None:
    """T3: U6 and R6. The real file is clean; each rule has a violating case; an extra job is legal."""
    assert general_problems(load_ci()) == [], "the real workflow breaks no rule"

    # G1: timeout above the ceiling, and a missing runs-on.
    g1 = _copy_with_extra_job(tmp_path, {**WELL_FORMED_EXTRA_JOB, "timeout-minutes": 90})
    assert any("timeout-minutes" in p for p in general_problems(g1)), "G1 catches a 90-minute timeout"
    g1b = _copy_with_extra_job(tmp_path, {k: v for k, v in WELL_FORMED_EXTRA_JOB.items() if k != "runs-on"})
    assert any("runs-on" in p for p in general_problems(g1b)), "G1 catches a missing runs-on"

    # G2: a step before the checkout; a checkout with another with key.
    g2 = _copy_with_extra_job(tmp_path, {**WELL_FORMED_EXTRA_JOB,
                                         "steps": [{"name": "first", "run": "echo"}] + WELL_FORMED_EXTRA_JOB["steps"]})
    assert any("not actions/checkout@v<n>" in p for p in general_problems(g2)), "G2 wants the checkout first"
    g2b = _copy_with_extra_job(tmp_path, {**WELL_FORMED_EXTRA_JOB,
                                          "steps": [{"uses": "actions/checkout@v6", "with": {"clean": False}}]})
    assert any("fetch-depth" in p for p in general_problems(g2b)), "G2 wants no with key but fetch-depth"

    # G3: an action pinned neither by major tag nor by commit.
    g3 = _copy_with_extra_job(tmp_path, {**WELL_FORMED_EXTRA_JOB,
                                         "steps": WELL_FORMED_EXTRA_JOB["steps"] + [{"uses": "docker/build-push-action@v5"}]})
    assert any("unpinned action" in p for p in general_problems(g3)), "G3 wants a pinned action"
    # WR-ci-12: a bare name or a dot path over 40 hex is still not an owner/repo.
    forty_hex = "a" * 40
    g3b = _copy_with_extra_job(tmp_path, {**WELL_FORMED_EXTRA_JOB,
                                          "steps": WELL_FORMED_EXTRA_JOB["steps"]
                                          + [{"uses": f"evil@{forty_hex}"}, {"uses": f"./x@{forty_hex}"}]})
    assert len([p for p in general_problems(g3b) if "unpinned action" in p]) == 2, \
        "G3 wants an owner and a repository before the 40-hex ref"

    # G4: continue-on-error on a step of another name; on the job itself (WR-ci-2).
    g4 = _copy_with_extra_job(tmp_path, {**WELL_FORMED_EXTRA_JOB,
                                         "steps": WELL_FORMED_EXTRA_JOB["steps"] + [{"run": "echo", "continue-on-error": True}]})
    assert any("continue-on-error" in p for p in general_problems(g4)), "G4 holds continue-on-error to the name"
    g4b = _copy_with_extra_job(tmp_path, {**WELL_FORMED_EXTRA_JOB, "continue-on-error": True})
    assert any("continue-on-error" in p for p in general_problems(g4b)), "G4 refuses a job-level continue-on-error"

    # G4 (WR-ci-2): a shell other than plain bash drops -eo pipefail, on a step or the job.
    g4c = _copy_with_extra_job(tmp_path, {**WELL_FORMED_EXTRA_JOB,
                                          "steps": WELL_FORMED_EXTRA_JOB["steps"] + [{"run": "echo", "shell": "bash {0}"}]})
    assert any("shell is not plain bash" in p for p in general_problems(g4c)), "G4 refuses a step's custom shell"
    g4d = _copy_with_extra_job(tmp_path, {**WELL_FORMED_EXTRA_JOB,
                                          "defaults": {"run": {"shell": "bash {0}"}}})
    assert any("defaults.run.shell is not plain bash" in p for p in general_problems(g4d)), \
        "G4 refuses a job default's custom shell"

    # G5: a runner. expression outside steps, at the job and at the workflow level (WR-ci-12).
    g5 = _copy_with_extra_job(tmp_path, {**WELL_FORMED_EXTRA_JOB, "env": {"DIR": "${{ runner.temp }}"}})
    assert any("runner." in p for p in general_problems(g5)), "G5 bans runner. outside steps"
    g5b = load_ci()
    g5b["env"] = {"DIR": "${{ runner.temp }}"}
    assert any("runner." in p for p in general_problems(g5b)), "G5 reads the workflow-level keys"

    # G6: an expression in run text that is not of the job's matrix.
    g6 = _copy_with_extra_job(tmp_path, {**WELL_FORMED_EXTRA_JOB,
                                         "steps": WELL_FORMED_EXTRA_JOB["steps"] + [{"run": "echo ${{ github.sha }}"}]})
    assert any("expression other than the job's matrix" in p for p in general_problems(g6)), "G6 holds run text to matrix"

    # G7: a step with both uses and run.
    g7 = _copy_with_extra_job(tmp_path, {**WELL_FORMED_EXTRA_JOB,
                                         "steps": WELL_FORMED_EXTRA_JOB["steps"] + [{"uses": "actions/checkout@v6", "run": "echo"}]})
    assert any("exactly one of uses and run" in p for p in general_problems(g7)), "G7 wants exactly one of uses and run"

    # WR-ci-12: a step that is not a mapping is reported, not a TypeError.
    g7b = _copy_with_extra_job(tmp_path, {**WELL_FORMED_EXTRA_JOB, "steps": ["echo hi"]})
    assert any("is not a mapping" in p for p in general_problems(g7b)), "a non-mapping step is reported"
    # WR-ci-12: the same after the checkout, with its rule id, in a later unit's
    # job and in a B7 job (whose G8 pass must survive it too).
    g7c = _copy_with_extra_job(tmp_path, {**WELL_FORMED_EXTRA_JOB,
                                          "steps": WELL_FORMED_EXTRA_JOB["steps"] + [42]})
    problems_c = general_problems(g7c)
    assert [p for p in problems_c if "G7: job added-example step 2 is not a mapping" in p] != [], problems_c
    g7d = load_ci()
    g7d["jobs"]["static"]["steps"].append("echo hi")
    problems_d = general_problems(g7d)
    assert any("G7: job static step 5 is not a mapping" in p for p in problems_d), problems_d
    # WR-ci-12: a job that is not a mapping is reported and skipped, not an AttributeError.
    gjob = load_ci()
    gjob["jobs"]["added-example"] = "oops"
    assert [p for p in general_problems(gjob) if "not a mapping" in p] == \
        ["G1: job added-example: the job is not a mapping"], general_problems(gjob)

    # WR-ci-C1-3: GitHub repository names are case-insensitive, so any
    # capitalisation of the checkout stands, and of a banned action is banned.
    gcased = _copy_with_extra_job(tmp_path, {**WELL_FORMED_EXTRA_JOB,
                                             "steps": [{"uses": "Actions/Checkout@v6"},
                                                       {"name": "one thing", "run": "echo hello"}]})
    assert general_problems(gcased) == [], "Actions/Checkout@v6 is still the checkout, however it is spelt"
    gcache = load_ci()
    gcache["jobs"]["unit"]["steps"].append({"uses": "Actions/Cache@v4", "with": {"path": ".", "key": "x"}})
    assert any("G8" in p and "cache" in p for p in general_problems(gcache)), "G8 reads any capitalisation"
    gdl = load_ci()
    gdl["jobs"]["workflows"]["steps"].append({"uses": "ACTIONS/DOWNLOAD-ARTIFACT@" + "a" * 40})
    assert any("G8" in p and "download-artifact" in p for p in general_problems(gdl)), \
        "G8 reads DOWNLOAD-ARTIFACT in capitals too"

    # ORCH-15: astral-sh/setup-uv's enable-cache defaults to auto, true on a
    # hosted runner for a push that is no tag push, so an unconfigured step
    # restores and saves a cache: G8 wants enable-cache: false on it.
    guv_on = load_ci()
    guv_on["jobs"]["unit"]["steps"][1]["with"].pop("enable-cache")
    assert any("G8" in p and "setup-uv" in p for p in general_problems(guv_on)), \
        "G8 wants enable-cache: false on setup-uv"
    guv_off = load_ci()
    assert all("setup-uv" not in p for p in general_problems(guv_off)), \
        "the real workflow's setup-uv steps carry enable-cache: false"

    # G8, G9 bind the four B7 jobs: cache and secrets, in every suffix form (WR-ci-2).
    for b7 in ("static", "unit", "workflows", "validate"):
        doc = load_ci()
        doc["jobs"][b7]["steps"].append({"uses": "actions/cache@v4", "with": {"path": ".", "key": "x"}})
        assert any("G8" in p or "cache" in p for p in general_problems(doc)), f"G8 holds for {b7}"
        doc = load_ci()
        doc["jobs"][b7]["steps"].append({"uses": "actions/cache/restore@v4", "with": {"path": ".", "key": "x"}})
        assert any("G8" in p and "cache" in p for p in general_problems(doc)), f"G8 catches cache/restore for {b7}"
        doc = load_ci()
        doc["jobs"][b7]["env"] = {"KEY": "${{ secrets.ANTHROPIC_API_KEY }}"}
        assert any("G9" in p for p in general_problems(doc)), f"G9 holds for {b7}"

    # WR-ci-2: a secret at the workflow level reaches all four B7 jobs.
    g9top = load_ci()
    g9top["env"] = {"TOKEN": "${{ secrets.CI_TOKEN }}"}
    leaked = [p for p in general_problems(g9top) if "G9" in p]
    assert len(leaked) == len(B7_JOB_IDS), f"G9 reads the workflow-level keys: {leaked}"

    # U6: a well-formed extra job below the marker breaks nothing.
    extra = _copy_with_extra_job(tmp_path, WELL_FORMED_EXTRA_JOB)
    assert general_problems(extra) == [], "a well-formed added job breaks no rule"


# ------------------------------------------- U6 end to end: the later job.


def _nodes(node, path: tuple = ()):
    """Every place of a parsed document, the root's children first."""
    if isinstance(node, dict):
        items = list(node.items())
    elif isinstance(node, list):
        items = list(enumerate(node))
    else:
        return
    for key, value in items:
        yield path + (key,)
        yield from _nodes(value, path + (key,))


def _wanted_kind(path: tuple):
    """The kind ``WORKFLOW_SHAPE`` wants at a place, or None."""
    shape: dict | None = WORKFLOW_SHAPE
    kind = None
    for part in path:
        if shape is None:
            return None
        rule = shape.get("[]") if isinstance(part, int) else shape.get(part, shape.get("*"))
        if rule is None:
            return None
        kind, shape = rule
    return kind


def _general_or_raise(doc, what: str) -> list[str]:
    """general_problems over a slipped document, a raise turned into the
    failure that names the slip."""
    try:
        problems = general_problems(doc)
    except (AttributeError, TypeError, KeyError, IndexError, ValueError) as exc:
        # A slip of shape raises one of these where a rule reads the node.
        raise AssertionError(f"general_problems raised {type(exc).__name__}: {exc} with {what}") from exc
    assert isinstance(problems, list) and all(isinstance(p, str) for p in problems), (what, problems)
    return problems


def test_shape_slips() -> None:
    """T13 (WR-ci-12): every node of the live document replaced in turn by a
    string, a list, a mapping and None (a key left with no value) --
    general_problems answers a list and never raises, and where G0's map
    wants another kind it names the place. The root replaced by each, and
    ``jobs`` taken out, are named as G0's too (WR-lint-close-3)."""
    doc = load_ci()
    assert shape_problems(doc) == [], "the real workflow has the shape the rules read"
    for slip in ("slip", ["slip"], None, 0):
        problems = _general_or_raise(slip, f"the root replaced by {slip!r}")
        assert problems == [f"G0: the document is not a mapping: it is a {type(slip).__name__}"], problems
    missing = copy.deepcopy(doc)
    del missing["jobs"]
    assert _general_or_raise(missing, "jobs taken out") == ["G0: jobs is missing"]
    places = list(_nodes(doc))
    assert len(places) > 100, f"the walk found only {len(places)} places: the document was not read"
    named = 0
    for place in places:
        for slip in ("slip", ["slip"], {"slip": "slip"}, None):
            changed = copy.deepcopy(doc)
            parent = changed
            for part in place[:-1]:
                parent = parent[part]
            parent[place[-1]] = slip
            problems = _general_or_raise(changed, f"{shape_where(place)} replaced by {slip!r}")
            wanted = _wanted_kind(place)
            if wanted is not None and not isinstance(slip, wanted):
                named += 1
                assert any(p.startswith(f"G0: {shape_where(place)} ") for p in problems), (
                    shape_where(place), slip, problems)
    assert named, "no place of the document has a wanted kind: G0's map reads nothing"


def _doc_with_later_job(tmp_path: Path) -> dict:
    """The workflow as a later unit may leave it: one Node-using job appended
    below the marker, and the 3.2 edit (its directory taken out of the unit's
    pytest line with an added --ignore-glob token)."""
    doc = load_ci()
    doc["jobs"]["e2e-smoke"] = {
        "name": "e2e-smoke",
        "runs-on": "ubuntu-latest",
        "timeout-minutes": 30,
        "steps": [
            {"uses": "actions/checkout@v6"},
            {"uses": "actions/setup-node@v7", "with": {"node-version-file": ".nvmrc"}},
            {"name": "Conformance smoke", "run": "uv run --no-sync pytest -q tests/conformance"},
        ],
    }
    for step in doc["jobs"]["unit"]["steps"]:
        if step.get("name") == UNIT_PYTEST_STEP:
            # CI-10: the run text is a block scalar now, so the token is added
            # on the pytest line itself, after the trailing newline is clipped.
            step["run"] = f"{step['run'].rstrip()} --ignore-glob='tests/conformance/*'"
    copy = tmp_path / "ci-later.yml"
    copy.write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")
    return load_ci(copy)


def test_later_job_breaks_nothing(tmp_path: Path) -> None:
    """U6 end to end (WR-ci-1): T1 to T12 hold on a copy of ci.yml that carries
    a later unit's Node-using job below the marker and the 3.2 edit."""
    doc = _doc_with_later_job(tmp_path)
    core_triggers(doc)
    core_check_names(doc)
    core_floors(doc)
    core_node_from_nvmrc(doc)
    core_paths_exist(doc)
    core_coverage(doc, tmp_path)
    core_workflows_step(doc, tmp_path)
    core_launcher_step(doc, tmp_path)
    core_fresh_checkout(doc)
    assert general_problems(doc) == [], "the appended job breaks no rule of general_problems"
    assert pytest_calls(doc), "the copy's pytest lines parse"
