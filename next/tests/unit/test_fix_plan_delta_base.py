"""The plan gate's delta base and the no-story pass (ORCH-476).

A feature cycle on a project with a baseline plans in delta scope, and the
delta was read against the state commit that first holds the cycle's record —
in the real order of the commands the cycle's own checkpoint, which commits
the record together with the specification files the cycle's evolve wrote. The
delta read empty, the plan gate passed with no story, the survey's frame called
the stage ``schedule`` done and the plan workflow skipped the outline for
good. Measured in the real leg rehearse-r-brown-ingest-1 (2026-12-04).

The world of the first tests is built by the real commands in the real order
(``vsdd survey feature`` with a request, a contract written as an evolve step
writes it, ``vsdd checkpoint feature``, the decision approved), never by a
hand-committed record before the changes — the very order that hid the defect
(WR-gate-plan-3's unit test commits the record by hand and stays as it is).
"""

from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.design import design_path
from tests.unit import survey_plan_project as spp
from tests.unit import state_fixtures
from tests.unit.gate_plan_project import story_md, write_story
from tests.unit.state_fixtures import spec_file
from tests.unit.story_ready import run_vsdd  # noqa: F401  (the real cli)

REQUEST_TEXT = "Add mode to tally.stats"
NEW_CONTRACT_ID = "BC-1.01.005"
NEW_CONTRACT_REL = ".factory/specs/product/contracts/1.01/BC-1.01.005.md"
SECOND_CONTRACT_ID = "BC-1.01.006"
SECOND_CONTRACT_REL = ".factory/specs/product/contracts/1.01/BC-1.01.006.md"

#: The staged specification set, in the shape the spec gate validates — the
#: sample the measured leg's own contract carries.
SEED_CONTRACT_REL = ".factory/specs/product/contracts/1.01/BC-1.01.001.md"
SEED_CONTRACT = """\
---
id: BC-1.01.001
title: The median of a list of numbers
status: draft
subsystem: SS-01
capability: CAP-001
origin: new
---

## Behavior

`tally.stats.median(values)` returns the median of the given values.

## Preconditions

`values` is any iterable of `int` or `float`, read once.

## Postconditions

A list passed in is unchanged.

## Invariants

Calling `median` has no effect outside its return value.

## Edge cases

One value returns that value.

## Test vectors

`[3, 1, 2]` gives `2`.
"""
SUBSYSTEM_REL = ".factory/specs/architecture/SS-01.md"
SUBSYSTEM_FILE = """\
---
id: SS-01
title: Statistics
status: active
depends_on: ""
repo: ""
---

The statistics subsystem is the `tally` package.
"""
CAPABILITIES_REL = ".factory/specs/product/domain/capabilities.md"
CAPABILITIES_FILE = """\
---
title: Capabilities
---

# Domain: capabilities

## CAP-001: Order statistics

The package answers questions of order over any finite sequence of numbers.
"""


def contract_text(ident: str, title: str) -> str:
    """One new contract of the evolve, the measured leg's shape."""
    return f"""---
id: {ident}
title: {title}
status: draft
subsystem: SS-01
capability: CAP-001
origin: new
---

## Behavior

`tally.stats.{ident.lower()}(values)` returns the answer for the given values.

## Preconditions

`values` is any iterable of `int` or `float`, read once.

## Postconditions

A list passed in is unchanged.

## Invariants

Calling it has no effect outside its return value.

## Edge cases

The empty case raises.

## Test vectors

`[3, 1, 2]` gives one answer.
"""


EVOLVE_STAGES = (
    "delta", "evolve", "evolve-architecture", "evolve-scenarios",
    "evolve-properties", "evolve-clones", "evolve-port", "review",
)


@pytest.fixture(autouse=True)
def plan_review_ok_local(monkeypatch):
    """Module-local twin of survey_plan_project.plan_review_ok
    (WR-survey-build-4): the close is the verdict's; the feature checkpoint
    here stands the feature review verdict in converged, as the measured
    leg's own review run did. "scenarios" keeps the real verdict."""

    import vsdd.state as state_pkg
    from vsdd.state import verdicts as _verdicts

    real = _verdicts.verdict
    converged = {"outcome": "converged", "reason": "clean", "head": "h0",
                 "blocking": [], "advisory": [], "deferred": [],
                 "dismissed": [], "coverage_missing": []}

    def fake(project, subject, workflow="story", **_waivers):
        if workflow in ("plan", "spec", "ingest", "feature") and subject != "scenarios":
            return dict(converged, subject=subject)
        return real(project, subject, workflow=workflow)

    _verdicts.verdict = fake
    yield
    _verdicts.verdict = real
    # ORCH-263: a read of ``vsdd.state.verdict`` while the fake stood
    # materialized the flat name from the module; the fake is lifted here, so
    # the cached flat name goes with it and the next read in this process
    # resolves the real function again.
    state_pkg.__dict__.pop("verdict", None)


# ------------------------------------------------------------ the world ----


def _write_uncommitted(root: Path, rel: str, text: str) -> None:
    """One file written as an evolve step writes it: on disk, not committed —
    the cycle's checkpoint commits it together with the cycle record."""
    path = Path(root) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _seed_specification(root: Path) -> None:
    """The committed specification set the cycle opens on."""
    spec_file(root, SEED_CONTRACT_REL, SEED_CONTRACT)
    spec_file(root, SUBSYSTEM_REL, SUBSYSTEM_FILE)
    spec_file(root, CAPABILITIES_REL, CAPABILITIES_FILE)


def _survey_feature(root, tmp_path, *, amend: bool = False):
    """One real ``vsdd survey feature``, the caller's fresh marker per call."""
    args = ["survey", "feature", "--json", "--request-uri", spp.encode(REQUEST_TEXT)]
    if amend:
        args.append("--amend")
    code, out, _err = spp.vsdd(root, *args, key=spp.caller_key(root), tmp=tmp_path)
    return code, json.loads(out)


def _checkpoint(root, tmp_path, run_id: str):
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_id,
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    return code, json.loads(out)


def _gate_plan(root, tmp_path):
    code, out, _err = run_vsdd(root, "gate", "plan", "--json",
                               environ={"HOME": str(tmp_path),
                                        "VSDD_CALLER": spp.caller_key(root)})
    return code, json.loads(out)


def _survey_plan(root, tmp_path):
    code, out, _err = run_vsdd(root, "survey", "plan", "--json",
                               environ={"HOME": str(tmp_path),
                                        "VSDD_CALLER": spp.caller_key(root)})
    return code, json.loads(out)


def _approve_spec(root, cycle: str) -> None:
    """The cycle's ``spec`` decision, opened by the feature checkpoint and
    settled approved through the real store; opened here when the checkpoint
    left none."""
    from vsdd.state.decisions import decision_status, decisions_list, settle_decision

    rows = [qualified for qualified, _record in
            decisions_list(root, cycle=cycle, kind="spec")]
    if rows:
        if decision_status(root, rows[-1]) == "open":
            settle_decision(root, rows[-1], "approve", [], "", spp.SESSION_ID)
        return
    spp.approve_spec(root, cycle)


def _state_log(root: Path, *args: str) -> str:
    from tests.unit.state_fixtures import git_out

    return git_out(Path(root) / ".factory", *args).strip()


def open_feature_on_baseline(tmp_path):
    """A project with a released baseline whose feature cycle is open: the
    survey ran, its flush landed, the record is written and uncommitted."""
    from tests.unit._repo import set_keys

    root = spp.make(Path(tmp_path) / "world", brief=False, with_cycle=False)
    _seed_specification(root)
    spp.release_baseline(root)
    # the sample's toolchain: without a test command the readiness read
    # answers a harness lack and P-READY speaks beside the deltas under test
    set_keys(root, "commands", test="true", test_report="junit:build/junit.xml")
    code, data = _survey_feature(root, tmp_path)
    assert code == 0, data
    cycle = str(data["cycle"])
    run_id = str(data["run_id"])
    from vsdd.state.cycles import cycle_read

    record = cycle_read(root, cycle) or {}
    assert record.get("baseline") == "v1.2.0", record
    return root, cycle, run_id


def real_order_world(tmp_path, *, contract: bool = True):
    """The measured order, by the real commands: a project with a released
    baseline, one ``vsdd survey feature`` (whose flush lands before the cycle
    record), one new contract written uncommitted, ``vsdd checkpoint feature``
    (one state commit holds the record and the contract), the spec decision
    approved. Returns the project and the cycle's id."""
    root, cycle, run_id = open_feature_on_baseline(tmp_path)
    if contract:
        _write_uncommitted(root, NEW_CONTRACT_REL,
                           contract_text(NEW_CONTRACT_ID, "The mode of a list"))
    for name in EVOLVE_STAGES:
        spp.step_record(root, run_id, name, workflow="feature", subject="")
    code, closed = _checkpoint(root, tmp_path, run_id)
    assert code == 0, closed
    _approve_spec(root, cycle)
    return root, cycle


# ------------------------------------------------------------- the tests ----


def test_the_real_order_plans_after_all(tmp_path):
    """The measured order, after the repair: the plan gate reads the cycle's
    delta against the commit the cycle opened on, names the new contract
    (P-COVER) and fails; the survey's frame does not call ``schedule`` done,
    so the plan workflow's outline runs. Before the repair the gate passed
    with zero stories and the survey answered ``done: [schedule, ...]``."""
    root, cycle = real_order_world(tmp_path)
    code, answer = _gate_plan(root, tmp_path)
    assert code == 1, answer
    assert answer["passed"] is False, answer
    keys = [one["key"] for one in answer["findings"]]
    assert any(one.startswith("P-COVER:") for one in keys), answer
    covered = [one["title"] for one in answer["findings"]
               if one["key"].startswith("P-COVER:")]
    assert any(NEW_CONTRACT_ID in one for one in covered), covered
    metrics = answer["metrics"]
    assert metrics["stories"] == 0, metrics
    code, survey = _survey_plan(root, tmp_path)
    assert code == 0, survey
    assert "schedule" not in (survey.get("done") or []), survey


def test_the_three_commits_of_the_real_order(tmp_path):
    """The order the measure stands on, said by the commits: the survey's
    flush (the request, the baseline record) lands before the cycle record is
    written; the state commit that first holds ``cycles/<cycle>/cycle.json``
    is the feature checkpoint, which commits the record together with the new
    contract; the commit the cycle opened on is that checkpoint's first
    parent."""
    root, cycle = real_order_world(tmp_path)
    adding = _state_log(root, "log", "--diff-filter=A", "--format=%H %s", "-1",
                        "--", f"cycles/{cycle}/cycle.json")
    added_hash, adding_subject = adding.split(" ", 1)
    assert "checkpoint feature" in adding_subject, adding
    every = _state_log(root, "log", "--format=%H %s").splitlines()
    position = every.index(adding)
    earlier = every[position + 1:]
    # a flush of the survey's own precedes the adding commit: the request
    # (and the baseline record) are committed before the record is written
    assert any("survey feature" in one for one in earlier), every
    # the commit the cycle opened on is the adding commit's first parent
    parent = _state_log(root, "log", "--format=%P", "-n", "1", added_hash)
    assert parent.split()[0], added_hash


def test_the_spec_gate_delta_scope_names_the_cycles_own_files(tmp_path):
    """D3's delta reads the same function: in the measured order the spec
    gate's delta scope is the cycle's own files — the new contract — and no
    longer the whole set by the fallback the empty read used to take."""
    root, cycle = real_order_world(tmp_path)
    from vsdd.config import load
    from vsdd.gates import gate_spec

    config = load(Path(root) / ".factory" / "factory.toml")
    files, name = gate_spec.files_of(Path(root), config, full=False, cycle=cycle)
    assert name == "delta", (name, files)
    assert NEW_CONTRACT_REL in files, files
    assert SEED_CONTRACT_REL not in files, files


def test_the_record_committed_alone_between_the_flush_and_the_contract(tmp_path):
    """A flush between the opening and the first contract: the record is
    committed alone, and the delta against the record commit's first parent
    still names the contract written after it."""
    root, cycle, run_id = open_feature_on_baseline(tmp_path)
    for name in EVOLVE_STAGES:
        spp.step_record(root, run_id, name, workflow="feature", subject="")
    from tests.unit.state_fixtures import git as state_git

    state_git(root / ".factory", "add", "--", f"cycles/{cycle}/cycle.json")
    state_git(root / ".factory", "-c", "user.name=Factory Test",
              "-c", "user.email=factory@example.test", "commit", "-qm",
              "factory: the record alone")
    _write_uncommitted(root, NEW_CONTRACT_REL,
                       contract_text(NEW_CONTRACT_ID, "The mode of a list"))
    code, closed = _checkpoint(root, tmp_path, run_id)
    assert code == 0, closed
    from vsdd.gates.gate_plan import gate_spec_changed_files

    changed = gate_spec_changed_files(Path(root), cycle)
    assert NEW_CONTRACT_REL in changed, changed


def test_the_record_not_committed_yet(tmp_path):
    """While the record is not committed the base is the state HEAD: the
    untracked contract is in the delta, and the gate names it, as before the
    repair."""
    root, cycle, _run_id = open_feature_on_baseline(tmp_path)
    _write_uncommitted(root, NEW_CONTRACT_REL,
                       contract_text(NEW_CONTRACT_ID, "The mode of a list"))
    porcelain = _state_log(root, "status", "--porcelain")
    assert f"?? cycles/{cycle}/" in porcelain, porcelain
    from vsdd.gates.gate_plan import gate_spec_changed_files

    changed = gate_spec_changed_files(Path(root), cycle)
    assert NEW_CONTRACT_REL in changed, changed


def test_an_amendment_leaves_the_base_where_the_cycle_opened(tmp_path):
    """A resurvey of the open cycle — the amendment run — does not move the
    base: the record's adding commit is still the first checkpoint's, and the
    amendment's own contract joins the delta beside the first one."""
    root, cycle = real_order_world(tmp_path)
    adding_before = _state_log(root, "log", "--diff-filter=A", "--format=%H", "-1",
                               "--", f"cycles/{cycle}/cycle.json")
    _code, data = _survey_feature(root, tmp_path)
    assert str(data["cycle"]) == cycle, data
    run_id = str(data["run_id"])
    _write_uncommitted(root, SECOND_CONTRACT_REL,
                       contract_text(SECOND_CONTRACT_ID, "The range of a list"))
    for name in EVOLVE_STAGES:
        spp.step_record(root, run_id, name, workflow="feature", subject="")
    _code, closed = _checkpoint(root, tmp_path, run_id)
    assert _code == 0, closed
    adding_after = _state_log(root, "log", "--diff-filter=A", "--format=%H", "-1",
                              "--", f"cycles/{cycle}/cycle.json")
    assert adding_after == adding_before, (adding_before, adding_after)
    from vsdd.gates.gate_plan import gate_spec_changed_files

    changed = gate_spec_changed_files(Path(root), cycle)
    assert NEW_CONTRACT_REL in changed and SECOND_CONTRACT_REL in changed, changed


def test_a_contract_changed_checkpointed_and_changed_again(tmp_path):
    """The delta is read against one base that does not move: a contract the
    cycle changed, checkpointed and changed again stays in the delta — a
    commit that holds the record does not empty it."""
    root, cycle = real_order_world(tmp_path)
    rel = Path(root) / NEW_CONTRACT_REL
    text = rel.read_text(encoding="utf-8").replace("returns the answer",
                                                   "returns the mode")
    spec_file(root, NEW_CONTRACT_REL, text)
    from vsdd.gates.gate_plan import gate_spec_changed_files

    changed = gate_spec_changed_files(Path(root), cycle)
    assert NEW_CONTRACT_REL in changed, changed
    code, answer = _gate_plan(root, tmp_path)
    keys = [one["key"] for one in answer["findings"]]
    assert any(one.startswith("P-COVER:") for one in keys), answer


def test_a_first_cycle_whose_record_is_in_the_first_state_commit(tmp_path):
    """A record added in the state branch's first commit has no parent to
    read against: the base is the empty tree and the whole set is the delta —
    every tracked file is added, the record with it."""
    root = state_fixtures.make_project(Path(tmp_path) / "root")
    state = root / ".factory"
    branch = _state_branch(root)
    # one commit that holds everything the project has, record included: the
    # state branch's first commit
    state_fixtures.git(state, "checkout", "-q", "--orphan", "state-one")
    state_fixtures.git(state, "add", "-A")
    state_fixtures.git(state, "-c", "user.name=Factory Test",
                       "-c", "user.email=factory@example.test", "commit", "-qm",
                       "factory: the one commit holds the record")
    state_fixtures.git(state, "branch", "-D", branch)
    state_fixtures.git(state, "branch", "-m", branch)
    parents = _state_log(root, "log", "--format=%P", "-n", "1", "HEAD")
    assert parents == "", parents  # the state branch's first commit
    _write_uncommitted(root, NEW_CONTRACT_REL,
                       contract_text(NEW_CONTRACT_ID, "The mode of a list"))
    from vsdd.gates.gate_spec import changed_files

    changed = changed_files(Path(root), state_fixtures.CYCLE)
    assert NEW_CONTRACT_REL in changed, changed
    assert f".factory/cycles/{state_fixtures.CYCLE}/cycle.json" in changed, changed


def test_changed_files_reads_no_stdin_on_the_empty_tree_leg(tmp_path):
    """The empty-tree leg feeds git nothing (fix-plan-delta-base-C1-1): the
    ``hash-object -t tree --stdin`` call passes ``input=""``, so a caller
    whose own standard input is a pipe holding text is neither read nor
    spent. The call runs in a child ``python -B`` because pytest's fd capture
    puts /dev/null on fd 0 and hides the defect: with the child's stdin left
    open the leg raises ``git hash-object -t tree --stdin exited 128: error:
    too-short tree object``."""
    root = state_fixtures.make_project(Path(tmp_path) / "root")
    state = root / ".factory"
    branch = _state_branch(root)
    # the same first-commit world as the sibling test above
    state_fixtures.git(state, "checkout", "-q", "--orphan", "state-one")
    state_fixtures.git(state, "add", "-A")
    state_fixtures.git(state, "-c", "user.name=Factory Test",
                       "-c", "user.email=factory@example.test", "commit", "-qm",
                       "factory: the one commit holds the record")
    state_fixtures.git(state, "branch", "-D", branch)
    state_fixtures.git(state, "branch", "-m", branch)
    _write_uncommitted(root, NEW_CONTRACT_REL,
                       contract_text(NEW_CONTRACT_ID, "The mode of a list"))
    plugin_py = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py"
    child = "\n".join([
        "import json, sys",
        "from pathlib import Path",
        "sys.path.insert(0, sys.argv[3])",
        "from vsdd.gates.gate_spec import changed_files",
        "print(json.dumps(sorted(changed_files(Path(sys.argv[1]), sys.argv[2]))))",
    ])
    proc = subprocess.run(  # noqa: S603 - the suite's own interpreter child
        [sys.executable, "-B", "-c", child, str(root), state_fixtures.CYCLE,
         str(plugin_py)],
        input=b"some text\n", capture_output=True, timeout=120,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")
    changed = set(json.loads(proc.stdout.decode("utf-8")))
    assert f".factory/cycles/{state_fixtures.CYCLE}/cycle.json" in changed, changed
    assert NEW_CONTRACT_REL in changed, changed


def _state_branch(root: Path) -> str:
    return _state_log(root, "symbolic-ref", "--short", "HEAD")


def test_changed_files_diffs_against_the_opening_commit(tmp_path):
    """The base of the read, said once: the set is exactly the diff against
    the first parent of the record's adding commit, plus the untracked."""
    root, cycle = real_order_world(tmp_path)
    from tests.unit.state_fixtures import git_out
    from vsdd.gates.gate_spec import changed_files

    added = _state_log(root, "log", "--diff-filter=A", "--format=%H", "-1",
                       "--", f"cycles/{cycle}/cycle.json")
    parent = _state_log(root, "log", "--format=%P", "-n", "1", added).split()[0]
    raw = git_out(root / ".factory", "diff", "--name-only", "-z", parent, "--", ".")
    expected = {f".factory/{one.lstrip('./')}" for one in raw.split("\0") if one}
    others = git_out(root / ".factory", "ls-files", "--others",
                     "--exclude-standard", "-z")
    expected |= {f".factory/{one.lstrip('./')}" for one in others.split("\0") if one}
    assert changed_files(Path(root), cycle) == expected


def test_a_delta_cycle_with_no_changed_contract_and_no_story_does_not_pass(tmp_path):
    """The second door, shut: a delta-scope cycle that changes no contract and
    holds no story does not pass the plan gate — the new finding of the gate's
    own names it, and the survey's frame does not call ``schedule`` done."""
    root, cycle = real_order_world(tmp_path, contract=False)
    code, answer = _gate_plan(root, tmp_path)
    assert code == 1, answer
    assert answer["passed"] is False, answer
    keys = [one["key"] for one in answer["findings"]]
    assert any(one.startswith("P-STORY:no_story") for one in keys), answer
    owned = [one["owner"] for one in answer["findings"]
             if one["key"].startswith("P-STORY:no_story")]
    from vsdd.gates import planlib

    assert owned == [planlib.owner_of("stories")], owned
    _code, survey = _survey_plan(root, tmp_path)
    assert "schedule" not in (survey.get("done") or []), survey


def test_a_fast_route_cycle_with_no_story_passes(tmp_path):
    """A route that plans no story is no finding: a fast-route cycle's story
    is admitted by ``--story`` and the gate stays green with zero stories."""
    root, cycle = real_order_world(tmp_path, contract=False)
    from vsdd.state.cycles import cycle_read, cycle_write

    record = cycle_read(root, cycle)
    record["route"] = "bugfix"
    cycle_write(root, record)
    code, answer = _gate_plan(root, tmp_path)
    assert code == 0, answer
    assert answer["passed"] is True, answer
    keys = [one["key"] for one in answer["findings"]]
    assert not any(one.startswith("P-STORY:") for one in keys), answer
    assert answer["metrics"]["stories"] == 0, answer


def test_stories_written_and_passing_nothing_scheduled_reads_schedule_done(tmp_path):
    """The frame's reading holds: with the stories written and the gate
    passing and nothing scheduled yet, the survey answers ``schedule`` done —
    a resumed run whose stories are written is not sent through the outline a
    second time."""
    root, cycle = real_order_world(tmp_path)
    write_story(root, "S-1.01", story_md("S-1.01", cycle=cycle,
                                         contracts=[NEW_CONTRACT_ID]))
    _approve_spec(root, cycle)
    code, answer = _gate_plan(root, tmp_path)
    assert code == 0, answer
    assert answer["passed"] is True, answer
    assert answer["metrics"]["stories"] == 1, answer
    assert answer["metrics"]["scheduled"] is False, answer
    _code, survey = _survey_plan(root, tmp_path)
    done = survey.get("done") or []
    assert "schedule" in done, survey


def test_the_pages_state_the_delta_base_and_the_no_story_check(tmp_path):
    """The two pages say what the code does: the spec gate's base is the
    commit the cycle opened on, and the plan gate's new check holds the
    no-story pass."""
    spec_page = design_path("commands/gate-spec.md").read_text(encoding="utf-8")
    assert "the first parent of the commit that added" in spec_page, spec_page
    assert "empty tree" in spec_page, spec_page
    plan_page = design_path("commands/gate-plan.md").read_text(encoding="utf-8")
    assert "the cycle has no story: outline it" in plan_page, plan_page
    assert "the commit the cycle opened on" in plan_page, plan_page


def test_the_module_builds_no_road_above_the_tree_to_the_pages():
    """ORCH-497: the pages test reads the design through the one reader,
    ``design_path`` — never by a climb above the tree's root nor by a path
    built from ``rewrite/spec``: such a road dies in the promoted layouts
    (X3 and X8, where next/ is the root and rewrite/ is removed; see
    release-tools' proof, tests/unit/test_release_tools_x3.py). Held by
    the ast — this function's own body aside — so the break row that puts
    the old road back fails at once, staged too, where the old road still
    finds the page beside the tree.
    """
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))

    def fn(name):
        return next(
            node
            for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name == name
        )

    skipped = {
        id(node)
        for node in ast.walk(
            fn("test_the_module_builds_no_road_above_the_tree_to_the_pages")
        )
    }
    strangers, climbs = [], []
    for node in ast.walk(tree):
        if id(node) in skipped:
            continue
        if (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and (node.value == "rewrite" or node.value.startswith("rewrite/"))
        ):
            strangers.append(node.value)
        if (
            isinstance(node, ast.Subscript)
            and isinstance(node.value, ast.Attribute)
            and node.value.attr == "parents"
            and isinstance(node.slice, ast.Constant)
            and isinstance(node.slice.value, int)
            and node.slice.value >= 3
        ):
            climbs.append(ast.dump(node))
    assert not strangers, strangers
    assert not climbs, climbs
    roads = {
        call.args[0].value
        for call in ast.walk(
            fn("test_the_pages_state_the_delta_base_and_the_no_story_check")
        )
        if isinstance(call, ast.Call)
        and isinstance(call.func, ast.Name)
        and call.func.id == "design_path"
        and call.args
        and isinstance(call.args[0], ast.Constant)
        and isinstance(call.args[0].value, str)
    }
    assert {"commands/gate-spec.md", "commands/gate-plan.md"} <= roads, roads
