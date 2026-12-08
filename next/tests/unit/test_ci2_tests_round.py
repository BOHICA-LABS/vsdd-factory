"""The arrangements of the light round ``ci2-tests`` (ORCH-144, ORCH-146,
ORCH-147, ORCH-151): the repair of the hosted run 46950733850 of the landed
trunk, four tests red on the hosted runners that pass on the machine the
widening is built on.

Each repair is held here without the runner's condition it answers: the
recorded wordings of git stand in for the runner's git 2.56.1, one patched
clock stands in for the fast leg's one-second window, and the latency
arrangement is read from the environment it builds and measured on one
launch. The breaks table beside this file (``ci2_tests_breaks.json``) puts
each old arrangement back to be measured against these tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
NEXT = HERE.parents[1]  # the repository's next/


def test_git_refusal_check_holds_the_recorded_wordings():
    """ORCH-144: the check of git's answer to a malformed ``.git`` pointer
    holds the refusal and not one version's sentence. Both recorded
    wordings pass it — git 2.43.0 and 2.50.1, and git 2.56.1 of the hosted
    images (its words read from the logs of the hosted run 46950733850) —
    and an exit 0 is no refusal. In every fed text the paths are stand-ins
    for the worktree path of this test's own tmp_path; only the words are
    the recorded answers, and no log holds the path any fed text carries."""
    from tests.hooks.test_gitfs import assert_fatal_refusal

    # git 2.43.0 (the scratch Linux container) and 2.50.1 (Apple Git-155);
    # the path a stand-in, the words the recorded answer:
    assert_fatal_refusal(128, "fatal: not a git repository: ../m/.git/wo\n")
    # git 2.56.1, both hosted images (hosted run 46950733850, its logs): the
    # path a stand-in for this test's own worktree, the words the log's
    assert_fatal_refusal(
        128,
        "fatal: gitfile does not point to a valid repository: "
        "/home/runner/work/vsdd-factory/vsdd-factory/wt/.git",
    )
    # a command that answered is no refusal: exit 0 with no stderr at all,
    # and exit 0 that still carries a recorded 'fatal:' line — which only
    # the exit-status half of the check refuses
    with pytest.raises(AssertionError):
        assert_fatal_refusal(0, "")
    with pytest.raises(AssertionError):
        assert_fatal_refusal(
            0,
            "fatal: gitfile does not point to a valid repository: "
            "/home/runner/work/vsdd-factory/vsdd-factory/wt/.git",
        )
    # exit 128 whose stderr does not begin 'fatal:' — here none at all —
    # which only the wording half refuses
    with pytest.raises(AssertionError):
        assert_fatal_refusal(128, "")


def _one_second_clock(monkeypatch) -> None:
    """The fast leg's one-second window: the store's clock answers the one
    second 2030-01-01T00:00:00Z, set at the clock's one source, the store's
    ``datetime`` global, which ``store.now`` reads at every call. Every
    copy of that clock answers the second while the patch stands and reads
    the wall clock once it is undone. Set by the NAME ``store.now``, as
    this file did before, the constant stayed for good in every module
    first imported under the patch (co-final-product-280-C2-2)."""
    import vsdd.state.store as store_module
    from datetime import datetime, timezone

    class OneSecond(datetime):
        """The store's clock, standing at one second."""

        @classmethod
        def now(cls, tz=None):
            second = datetime(2030, 1, 1, tzinfo=timezone.utc)
            if tz is None:
                return second.replace(tzinfo=None)
            return second.astimezone(tz)

    monkeypatch.setattr(store_module, "datetime", OneSecond)


def test_flush_first_when_both_approvals_share_one_second(tmp_path, monkeypatch):
    """ORCH-146: with both approvals under one stamp the record's ``opened``
    and ``settled`` stamps no longer lift the uncommitted record off its
    commit, so the repair's own digest — a value no leg writes — is what
    makes 'flush first' reachable on a fast machine. The settle test runs
    whole under a clock that answers one second only: on the base, where
    the zeros are written again, its second half does not raise and this
    test fails; with the repair it raises."""
    _one_second_clock(monkeypatch)
    from tests.unit import test_survey_plan_settle

    test_survey_plan_settle.test_t16_stale_spec_reopened_once_with_the_files(
        tmp_path)


def test_the_one_second_clock_leaves_no_copy_behind(tmp_path, monkeypatch):
    """co-final-product-280-C2-2: a module first imported while the
    one-second clock stands keeps the store's ``now`` itself: inside the
    window its copy answers the one second, and after the undo it reads
    the wall clock, so no later test of the process meets a stopped
    clock."""
    import importlib.util
    import vsdd.state.store as store_module
    from datetime import datetime, timedelta, timezone

    _one_second_clock(monkeypatch)
    helper = tmp_path / "one_second_clock_copy.py"
    helper.write_text("from vsdd.state.store import now as copied_now\n",
                      encoding="utf-8")
    spec = importlib.util.spec_from_file_location(
        f"one_second_clock_copy_{tmp_path.name}", helper)
    clock_copy = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(clock_copy)
    assert clock_copy.copied_now() == "2030-01-01T00:00:00Z"
    assert store_module.now() == "2030-01-01T00:00:00Z"
    monkeypatch.undo()
    assert clock_copy.copied_now is store_module.now, clock_copy.copied_now
    seen = datetime.strptime(clock_copy.copied_now(),
                             "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    assert abs(datetime.now(timezone.utc) - seen) <= timedelta(seconds=2), seen


def test_a_spec_tie_inside_one_second_reads_the_approved_one(tmp_path):
    """ORCH-147, the two legs held apart by the decision ids at the sync of
    fix-route-waits (ORCH-194). The story's decision is opened with a
    subject, as the stack's round opened it, and under T-ORDER (ORCH-187)
    a stamp moves nothing: a decision with a subject stores no place and is
    never the latest beside the cycle's placed ``spec`` decision, so the
    later stamp no longer moves the route. Both legs land on drive's row 2,
    the open wave's waiting-on-decisions row of ``_wave_rows``, human with
    the story's open decision named by its qualified id — 'spec.S-9.01@c-1',
    with the bare id the store returned nowhere in the answer. The old tie
    of one second is pinned by the place in
    :func:`test_a_tie_of_one_stamp_is_pinned_by_the_place`."""
    from datetime import datetime, timedelta

    from tests.unit import story_progress, story_ready
    from tests.unit import test_skills_control_support as KS
    from vsdd.state.decisions import decision_open, decisions_list

    def leg(name, shift_seconds):
        root = story_ready.make_project(tmp_path / name)
        KS.as_main(root, "vsdd driver on")
        cycle_opened, = [
            record["opened"]
            for _qualified, record in decisions_list(root, kind="spec")
            if record["id"] == "spec"
        ]
        stamp = (
            datetime.strptime(cycle_opened, "%Y-%m-%dT%H:%M:%SZ")
            + timedelta(seconds=shift_seconds)
        ).strftime("%Y-%m-%dT%H:%M:%SZ")
        opened = decision_open(
            root, cycle=story_progress.CYCLE, kind="spec",
            subject=story_progress.STORY,
            packet=f"# The spec of {story_progress.STORY}", now=stamp,
        )
        _code, _err, sh_code, _out, _verdict = KS.as_main(
            root, f"vsdd driver pause {opened['id']}")
        assert sh_code == 0
        _code, _err, sh_code, out, _verdict = KS.as_main(
            root, "vsdd status --json")
        assert sh_code == 0
        nxt = json.loads(out).get("next", {})
        ids = list(nxt.get("args", {}).get("decisions", []))
        return KS.row_of(nxt), ids, opened["id"]

    # the old arrangement, red on a fast leg: one stamp for both decisions.
    # Row 2 answers, the story's open decision by its qualified id
    row, ids, opened_id = leg("tied", 0)
    assert row == 2, ids
    assert f"{opened_id}@{story_progress.CYCLE}" in ids, ids
    assert opened_id not in ids, ids
    # the repaired arrangement: the story's decision one second later — a
    # stamp moves nothing now (T-ORDER, ORCH-187), and the same row answers
    # the same answer, the qualified id and not the bare one
    row, ids, opened_id = leg("later", 1)
    assert row == 2, ids
    assert f"{opened_id}@{story_progress.CYCLE}" in ids, ids
    assert opened_id not in ids, ids


def test_a_tie_of_one_stamp_is_pinned_by_the_place(tmp_path):
    """The old tie of one second, pinned by the place (T-ORDER, ORCH-187;
    widen-team-records-r2-C1-2): two ``spec`` decisions with no subject —
    the form the product opens, each storing its place — opened under one
    stamp in both orders. The later opener is the latest each time, its
    place the greater, the shared stamp read by nothing (measured here:
    spec@c-z opened, then spec@c-a, and the reverse)."""
    from tests.unit import story_ready
    from tests.unit.state_fixtures import open_cycle
    from vsdd.state.decisions import decision_open, latest_decision

    stamp = "2026-12-01T10:00:00Z"
    for first, second in (("c-z", "c-a"), ("c-a", "c-z")):
        root = story_ready.make_project(tmp_path / f"tie-{first}-{second}")
        open_cycle(root, "c-z")
        open_cycle(root, "c-a")
        decision_open(root, cycle=first, kind="spec",
                      packet=f"# spec of {first}", now=stamp)
        decision_open(root, cycle=second, kind="spec",
                      packet=f"# spec of {second}", now=stamp)
        assert latest_decision(root, "spec")[0] == f"spec@{second}"


def test_latency_launches_leave_the_bytecode_cache_written(tmp_path):
    """ORCH-151: the environment the latency test hands its launches carries
    the bytecode switch empty — a child reads an empty value as unset — so
    the launcher's own cache under the project's cache folder is written,
    and after one launch it holds files while no ``__pycache__`` stands
    beside a source. The launch's own verdict is not what the test holds:
    under this machine's load a rule's 4 s runner deadline can pass, the
    gate blocks with exit 2, and the cache is written either way."""
    from tests.hooks import runner_helpers as helpers
    from tests.hooks import test_latency
    from tests.hooks._helpers import LAUNCH_SH
    from tests.hooks.test_runner import bash_call

    environment = test_latency.launch_environment(tmp_path)
    assert environment["PYTHONDONTWRITEBYTECODE"] == ""

    project = helpers.make_project(tmp_path / "warm")
    payload = json.dumps(bash_call(project, "echo hi"))
    warmed = helpers.launch(
        "sh", LAUNCH_SH, ["hook", "gate"], project,
        stdin_text=payload, env=environment,
    )
    assert warmed.returncode in (0, 2), warmed.stderr

    cache = project / ".factory" / "local" / "cache"
    # the bytecode of the runner itself, and not any file: measured on this
    # tree (2026-12-04), vsdd/hooks/main.*.pyc is written by the import in
    # hook.py alone -- 73 cache files stand after a launch that answers
    # before `runner.main` -- while the rules package compiles only where
    # the launch reached the runner (116 files, then)
    assert any((cache / "vsdd-factory" / "pycache").rglob("vsdd/rules/__init__.*.pyc")), \
        "the launcher's cache holds no bytecode of the runner"
    assert not list(project.rglob("__pycache__")), "bytecode beside a source"
    assert not list((NEXT / "plugins").rglob("__pycache__"))
    # the tree the latency test walks is the shipped one, its two facts held
    # here where every unit's run reaches (ORCH-151):
    walked = test_latency.SHIPPED_PLUGIN_TREE
    assert walked.is_dir(), "the walked plugin tree does not exist"
    assert walked in LAUNCH_SH.parents, (
        "the launcher is not under the walked plugin tree")


def test_breaks_table_rows_stand_once():
    """Every break of the round's table names text that stands exactly once
    in its file, so the measured break is the arrangement it says it is; the
    table itself is walked by name, and no count of it is asserted."""
    table = json.loads((HERE / "ci2_tests_breaks.json").read_text(encoding="utf-8"))
    assert isinstance(table, list) and table  # the round's breaks, however many
    for entry in table:
        _, relative = entry["file"].split("/", 1)  # repository-relative -> next/
        text = (NEXT / relative).read_text(encoding="utf-8")
        assert text.count(entry["old"]) == 1, entry["id"]
        assert entry["new"] != entry["old"], entry["id"]
        assert entry["tests"], entry["id"]
        assert entry["why"].strip(), entry["id"]
