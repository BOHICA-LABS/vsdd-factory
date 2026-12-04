"""The arrangements of the light round ``ci-tests`` (CI-5, CI-7, CI-8,
CI-9): the repair of the hosted run 46810807935 of the root workflow.

Each entry's failure shows red only away from this machine — on a hosted
runner, on a git newer than this one, or when two writes share one second —
so these tests hold the arrangements the repairs put in place, and the
breaks table beside this file (``ci_tests_breaks.json``) puts each old
arrangement back to be measured against them. One test walks that table and
holds that each break's ``old`` stands exactly once in its file."""

from __future__ import annotations

import ast
import importlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
NEXT = HERE.parents[1]  # the repository's next/


def test_latency_bound_follows_the_environment(monkeypatch):
    """CI-5, as ruled by the orchestrating session (2026-12-02), and the
    system bound ruled on 2026-12-04: the latency test is never skipped —
    the bound is a function of the environment and the system, and the
    verdict a function of the readings, so all are held here on stand-in
    readings and not on this machine's clock. A hosted environment
    (``GITHUB_ACTIONS`` exactly ``true``) is judged against the ceiling of
    400 ms on either system; every other value and an unset variable
    against the bound of the system, 120 ms on macOS and 250 ms on Linux
    (there ``sys.platform`` is exactly ``linux``); the median of the
    readings is the verdict's statistic."""
    from tests.hooks import test_latency as module

    # the hosted case is arranged first, so the ambient readings taken through
    # hosted's default argument hold on every machine as they do on a hosted
    # leg of the workflow (ci-tests-r2-C1-1; the default argument itself is
    # the reading the earlier shape of this test took unarranged, which
    # closes ci-tests-r3-C1-1)
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    assert module.hosted() is True
    # the hosted readings of run 46810807935, as stand-ins: each passes under
    # the hosted ceiling on either system and fails under the bound of a
    # person's Mac
    for readings in ([186.0] * 20, [268.0] * 20):
        for platform in ("linux", "darwin"):
            bound = module.limit_ms({"GITHUB_ACTIONS": "true"}, platform)
            median, under = module.median_under(readings, bound)
            assert under, (median, bound, platform)
        bound = module.limit_ms({}, "darwin")
        median, under = module.median_under(readings, bound)
        assert not under, (median, bound)
    # a person's Linux machine holds 250 ms (ruled 2026-12-04): the worker's
    # own readings of 162, 178 and 186 ms and a near-bound 249 pass there
    # and fail on a Mac; 250 fails by the strict inequality, as does 268
    for reading, linux_under in ((162.0, True), (178.0, True), (186.0, True),
                                 (249.0, True), (250.0, False), (268.0, False)):
        median, under = module.median_under(
            [reading] * 20, module.limit_ms({}, "linux"))
        assert under is linux_under, (reading, median)
        median, under = module.median_under(
            [reading] * 20, module.limit_ms({}, "darwin"))
        assert not under, (reading, median)
    # 500 ms fails under every bound
    for environ in ({"GITHUB_ACTIONS": "true"}, {}):
        for platform in ("linux", "darwin"):
            bound = module.limit_ms(environ, platform)
            median, under = module.median_under([500.0] * 20, bound)
            assert not under, (median, bound, platform)
    # 119 ms passes under every bound
    for environ in ({"GITHUB_ACTIONS": "true"}, {}):
        for platform in ("linux", "darwin"):
            bound = module.limit_ms(environ, platform)
            median, under = module.median_under([119.0] * 20, bound)
            assert under, (median, bound, platform)
    # every spelling but ``true``, and the unset variable, keep the bound of
    # the system; the predicates keep reading the values exactly
    for value in ("True", "TRUE", "1", "false", "yes"):
        assert module.limit_ms({"GITHUB_ACTIONS": value}, "darwin") == module.LIMIT_MS, value
        assert module.limit_ms({"GITHUB_ACTIONS": value}, "linux") == module.LINUX_LIMIT_MS, value
    assert module.limit_ms({}, "darwin") == module.LIMIT_MS
    assert module.limit_ms({}, "linux") == module.LINUX_LIMIT_MS
    for platform in ("linux", "darwin"):
        assert module.limit_ms({"GITHUB_ACTIONS": "true"}, platform) == module.HOSTED_LIMIT_MS
    # the system is read as exactly as the variable is: of these values of
    # ``sys.platform`` only ``linux`` holds the Linux bound, and a system
    # unknown here keeps the stricter 120 ms
    for platform, want_linux in (("linux", True), ("Linux", False), ("linux2", False),
                                 ("darwin", False), ("win32", False), ("", False)):
        assert module.on_linux(platform) is want_linux, platform
        assert module.local_limit_ms(platform) == (
            module.LINUX_LIMIT_MS if want_linux else module.LIMIT_MS), platform
    # the measuring test asks for the bound of the machine it runs on: its
    # one call of limit_ms reads the environment and the system (the source
    # of test_gate_latency, its arguments)
    source = ast.parse(Path(module.__file__).read_text(encoding="utf-8"))
    measuring = next(node for node in source.body
                     if isinstance(node, ast.FunctionDef)
                     and node.name == "test_gate_latency")
    calls = [node for node in ast.walk(measuring)
             if isinstance(node, ast.Call)
             and getattr(node.func, "id", "") == "limit_ms"]
    assert [[ast.unparse(argument) for argument in call.args] for call in calls] == [
        ["os.environ", "sys.platform"]]
    # the unset case, arranged before it is read: the delenv stands between
    # the arranged hosted case and the ambient unset reading
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    assert module.hosted() is False
    # the predicate reads only dictionaries this test built: the variable
    # unset is not hosted, and of every value exactly ``true`` is
    assert module.hosted({}) is False
    for value, want_hosted in (("true", True), ("True", False), ("TRUE", False),
                               ("1", False), ("false", False), ("yes", False)):
        assert module.hosted({"GITHUB_ACTIONS": value}) is want_hosted, value
    # the median is the median: nineteen quick readings and one very slow one
    # are judged on their middle reading, and pass at the bound of 120 ms;
    # the mean of the same set (345 ms) would fail it
    median, under = module.median_under([100.0] * 19 + [5000.0], 120.0)
    assert under and median == 100.0
    # and a set whose minimum is under the bound while its median is over it:
    # nine quick readings and eleven slow ones fail at 120 ms, so a median
    # replaced by the minimum (50 ms) or the mean (297.5 ms) fails with it
    median, under = module.median_under([50.0] * 9 + [500.0] * 11, 120.0)
    assert not under and median == 500.0
    # the measuring test carries no skip marker for any value of the
    # variable: a hosted runner is measured against its ceiling, not skipped
    for value in ("true", "True", "TRUE", "1", "false", "yes"):
        monkeypatch.setenv("GITHUB_ACTIONS", value)
        fresh = importlib.reload(module)
        assert not getattr(fresh.test_gate_latency, "pytestmark", []), value
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    fresh = importlib.reload(module)
    assert not getattr(fresh.test_gate_latency, "pytestmark", [])
    assert fresh.LIMIT_MS == 120.0  # the Mac's bound does not change (CI-5)
    assert fresh.LINUX_LIMIT_MS == 250.0  # the ruling's bound on Linux (2026-12-04)
    assert fresh.HOSTED_LIMIT_MS == 400.0  # the ruling's hosted ceiling


def test_mount_arrangement_holds_the_pair():
    """CI-7: the second remote in ``test_state_remotes`` is arranged in the
    configuration — which no git refuses, whatever it says about a name that
    is a superset of another's — and the assertions the test holds are
    untouched."""
    src = (NEXT / "tests" / "unit" / "test_mount.py").read_text(encoding="utf-8")
    assert 'git(root, "config", "remote.team.url", str(fourth))' in src
    assert 'git(root, "config", "remote.team.fetch", "+refs/heads/*:refs/remotes/team/*")' in src
    # the arrangement git 2.56 refuses is gone from the test
    assert 'git(root, "remote", "add", "team", str(fourth))' not in src
    # the assertions of record still stand
    assert 'assert mount.state_remotes(root) == ["origin", "team/up"]' in src
    assert 'assert "team" not in mount.state_remotes(root)' in src


def test_rewind_moves_only_the_bare_ref():
    """CI-8: the rewind in ``test_rewound_remote`` happens outside the clone,
    with ``update-ref`` on the bare repository — no push from the clone under
    test, forced or otherwise, so no git moves that clone's tracking ref."""
    src = (NEXT / "tests" / "unit" / "test_records_locks_push.py").read_text(
        encoding="utf-8")
    assert 'fx.git(bare, "update-ref", f"refs/heads/{BRANCH}", ancestor)' in src
    # the forced push by path, from the clone under test, is gone
    assert '"git", "push", "-q", "--force", str(bare), f"{ancestor}:refs/heads/{BRANCH}"' \
        not in src


def test_unbuilt_differs_in_length_from_the_fixed_source():
    """CI-9: the red source of ``test_after_real_delivery`` differs in byte
    length from ``gate_project.BLADE_FIXED``, so a stale bytecode file can
    never be taken for the new source, whatever the environment."""
    import tests.unit.gate_project as gate_project

    src = (NEXT / "tests" / "unit" / "test_gate_wave_job.py").read_text(
        encoding="utf-8")
    match = re.search(r"^    unbuilt = ('.*'$)", src, re.M)
    assert match, "the unbuilt source literal, on its own line"
    unbuilt = ast.literal_eval(match.group(1))
    assert len(unbuilt.encode()) != len(gate_project.BLADE_FIXED.encode())


def test_breaks_table_rows_stand_once():
    """Every break of the round's table names text that stands exactly once
    in its file, so the measured break is the arrangement it says it is; the
    table itself is walked by name, and no count of it is asserted."""
    table = json.loads((HERE / "ci_tests_breaks.json").read_text(encoding="utf-8"))
    assert isinstance(table, list) and table  # the round's breaks, however many
    for entry in table:
        _, relative = entry["file"].split("/", 1)  # repository-relative -> next/
        text = (NEXT / relative).read_text(encoding="utf-8")
        assert text.count(entry["old"]) == 1, entry["id"]
        assert entry["new"] != entry["old"], entry["id"]
        assert entry["tests"], entry["id"]
        assert entry["why"].strip(), entry["id"]
