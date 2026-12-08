"""The release workflow's seams, through the real code (widen wave-5
wf-release.md 7, rows s1 and s2).

Both rows are written against the promise of ``release`` (wave-4 ORDER.md
6.1, row 11: ``release_cmd_project.make`` delivers a story, approves
``release`` at the target's head and opens a ``release`` run) and of
``survey-build``'s ``release`` frame (wave-3 survey-build.md 3.1, 3.2). The
commands run through ``bin/vsdd`` as ``survey_plan_project.vsdd`` runs it,
with caller markers from ``survey_plan_project.caller_key`` and HOME outside
the project, as the builders' own harness sets it. s1 reads the survey's
typed answer — the survey opens a run of its own in the builder's cycle,
for the builder's run holds no lock — publishes with the real command,
closes with the real checkpoint, and lays the real answers over ``clean``
through the dump's overlay form; s2 holds the three checkpoint cases of
1.4 row 5: a released cycle closes through the retire of the record's
superseded report; an unpublished release closes nothing and says so with
M8, whatever its records returned (the release frame assesses no unit).
Each skips, naming ``release`` and row 11, until the command and
``("release",)`` of ``dispatch.commands()`` are on the tree; s2 names
``survey-build`` and the frame beside them. Standard library only, plus the
shipped package.
"""

import json
from pathlib import Path

import pytest

SUBPROCESS_TIMEOUT = 600


def _providers():
    """The promise of wave-4 ORDER.md 6.1, row 11, and the promise of wave-3
    survey-build.md 3.1. The names are imported inside, never at module
    level, and each skip names the unit and the promise."""
    from vsdd.cli import dispatch

    if ("release",) not in dispatch.commands():
        pytest.skip("release: the command release is not registered yet (wave-4 ORDER.md 6.1, row 11)")
    try:
        from tests.unit import release_cmd_project
    except ImportError:
        pytest.skip("release: tests/unit/release_cmd_project.py is not on the tree (wave-4 ORDER.md 6.1, row 11)")
    from vsdd.state import surveys

    if "release" not in surveys.FRAMES:
        pytest.skip("survey-build: the release frame is not on the tree (wave-3 survey-build.md 3.1)")
    return release_cmd_project


def _vsdd(root, *args):
    """bin/vsdd through the harness the survey builder's tests use, with a
    caller marker written and sent (wave-3 ORDER.md 6.4) and HOME outside
    the project, as ``survey_build_project.vsdd`` sets it: the state
    directory must not see the home's git configuration (ORCH-240)."""
    from tests.unit import survey_plan_project as spp

    code, out, err = spp.vsdd(root, *args, key=spp.caller_key(root),
                              tmp=Path(root).parent)
    assert code in (0, 1, 2), (args, out, err)
    return code, out, err


def _open_release_run(root):
    """The run ``make`` opened: the release run of the project, by the runs
    store."""
    from vsdd.state import runs

    open_runs = [r for r in runs.runs_list(root) if isinstance(r, dict) and r.get("workflow") == "release"]
    assert open_runs, "make opened no release run"
    return open_runs[-1]["id"], open_runs[-1]["cycle"]


def _release_relays(prompts):
    """The prompts whose last line relays ``vsdd release --run``: the close's
    ``checkpoint release --run`` holds that text too (WR-wf-release-3), so
    the count reads the command line alone and excludes the checkpoint."""
    lines = [p.split("\n")[-1] for p in prompts]
    return [line for line in lines if " release --run " in line and "checkpoint release" not in line]


def _dump_clean(tmp_path, survey_answer, release_answer):
    """The real answers laid over ``clean`` through the dump's overlay form
    (wf-release.md 3.6, WR-wf-release-2): the file is read, the form prints
    the run's object on stdout."""
    import subprocess

    overlay = {"survey": survey_answer, "release": release_answer}
    overlay_file = tmp_path / "overlay.json"
    overlay_file.write_text(json.dumps(overlay), encoding="utf-8")
    scenario = Path(__file__).resolve().parents[1] / "workflows" / "release_scenario.mjs"
    node_proc = subprocess.run(
        ["node", str(scenario), "dump", "clean", str(overlay_file)],
        capture_output=True, text=True, timeout=SUBPROCESS_TIMEOUT,
    )
    assert node_proc.returncode == 0, (node_proc.stdout, node_proc.stderr)
    return json.loads(node_proc.stdout)


def test_s1_real_survey_release_and_close(tmp_path):
    """s1: the real survey answers 3.3's keys typed, with ``released`` empty
    while the release is not published; after the real ``vsdd release``, the
    rows module reads its version and tag and the real checkpoint closes the
    cycle; not released, neither; the real answers laid over ``clean`` read
    ``done`` with M5."""
    rcp = _providers()
    from vsdd.state.runs import runs_list
    from vsdd.state.surveys.row_release import published

    root = rcp.make(tmp_path, mode="local", kind="feature", route="standard").root
    run_id, cycle = _open_release_run(root)

    # The real survey: 3.3's keys, typed; released empty before the publish.
    code, out, err = _vsdd(root, "survey", "release", "--json")
    assert code == 0, (out, err)
    answer = json.loads(out)
    assert answer["ok"] is True
    assert isinstance(answer["run_id"], str) and answer["run_id"]
    assert answer["workflow"] == "release"
    assert isinstance(answer["cycle"], str) and answer["cycle"]
    assert isinstance(answer["done"], list)
    assert isinstance(answer["preconditions"], list)
    assert isinstance(answer["config"], dict) and isinstance(answer["limits"], dict)
    frame = answer["config"]["frame"]
    # ORCH-1245: the frame's day is the settled day of release@<cycle>, read
    # through the gate's one home of the day — here the stamp the fixture
    # settled the approval with, moments before the survey.
    from vsdd.state.decisions import decision_read

    settled = str(decision_read(root, f"release@{cycle}").get("settled", "") or "")
    assert settled, "the fixture's release decision settled with no stamp"
    assert frame["released"] == {"version": "", "tag": "", "day": settled[:10]}
    assert isinstance(frame["retro"], dict)
    # The survey opens a run of its own in the builder's cycle (the
    # builder's run holds no lock, and re-entry is the lock holder's:
    # ORCH-240, topics/run-lock.md); the script relays the survey answer's
    # run id (RUN.id = s.run_id), so the real command is asked on that id.
    assert answer["cycle"] == cycle, (answer["cycle"], cycle)
    assert answer["run_id"] != run_id, (answer["run_id"], run_id)
    assert answer["run_id"] in {r["id"] for r in runs_list(root, live=True, workflow="release")}

    # The real command publishes, on the survey's run id; the rows module
    # reads its words.
    code2, out2, err2 = _vsdd(root, "release", "--run", answer["run_id"], "--wait", "120", "--json")
    assert code2 == 0, (out2, err2)
    released = json.loads(out2)
    assert set(released) >= {"ok", "error", "state", "version", "tag"}
    assert released["state"] == "published"
    assert isinstance(released["version"], str) and released["version"]
    assert isinstance(released["tag"], str) and released["tag"]
    assert published(root, cycle) == (released["version"], released["tag"])

    # The real checkpoint closes the published cycle.
    code3, out3, err3 = _vsdd(root, "checkpoint", "release", "--run", answer["run_id"], "--json")
    assert code3 == 0, (out3, err3)
    assert json.loads(out3)["status"] == "done"

    # Not released: the words are empty and the checkpoint does not close —
    # a held close is loud: exit 1, ok false, partial, the M8 line (ORCH-240).
    root2 = rcp.make(tmp_path / "unpublished", mode="local", kind="feature",
                     route="standard").root
    run_id2, cycle2 = _open_release_run(root2)
    assert published(root2, cycle2) == ("", "")
    code4, out4, err4 = _vsdd(root2, "checkpoint", "release", "--run", run_id2, "--json")
    assert code4 == 1, (out4, err4)
    closed = json.loads(out4)
    assert closed["ok"] is False and closed["status"] == "partial", closed
    assert "is not released" in closed["error"], closed
    assert published(root2, cycle2) == ("", "")

    # The real answers, laid over clean, read done with M5.
    dumped = _dump_clean(tmp_path, answer, released)
    assert dumped["error"] is None, dumped["error"]
    assert dumped["result"]["status"] == "done"
    assert dumped["result"]["summary"] == (
        f"Release {released['version']} is published (tag {released['tag']}). "
        "The retrospective is written."
    )
    assert len(_release_relays(dumped["prompts"])) == 1, dumped["prompts"]


def test_s2_retired_reports_and_the_close(tmp_path):
    """s2, the three cases of 1.4 row 5 and WREL-1 through the real
    checkpoint: a done retro record's superseded report is retired and the
    cycle closes; a blocked retro record beside a published release closes
    ``done``; with no published release the release frame assesses no unit,
    so the cycle closes nothing and says so with M8 (ORCH-242: the tool
    stands)."""
    rcp = _providers()
    from tests.unit import survey_plan_project as spp

    # (a) A done retro record whose data.superseded names an earlier report of
    # the research class: the release publishes, the checkpoint retires the
    # report - it deletes the file through registers.retire and never
    # rewrites the record (survey-build.md D8) - and closes the cycle done.
    # The report carries the frontmatter of its kind: without it the
    # checkpoint's flush rejects the file (ORCH-240).
    root = rcp.make(tmp_path, mode="local", kind="feature", route="standard").root
    run_id, _cycle = _open_release_run(root)
    report = root / ".factory" / "research" / "2026-11-30-the-earlier-report.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(
        '---\ntitle: "The earlier report"\nkind: "retrospective"\n'
        'question: "What did the earlier cycle teach?"\n---\nThe earlier report.\n',
        encoding="utf-8")
    spp.step_record(root, run_id, "retro", workflow="release", status="done",
                    data={"superseded": [".factory/research/2026-11-30-the-earlier-report.md"]})
    code, out, err = _vsdd(root, "release", "--run", run_id, "--wait", "120", "--json")
    assert code == 0, (out, err)
    code2, out2, err2 = _vsdd(root, "checkpoint", "release", "--run", run_id, "--json")
    assert code2 == 0, (out2, err2)
    assert json.loads(out2)["status"] == "done"
    assert not report.exists(), "the superseded report was not retired"

    # (b) A blocked retro record beside a published release: the cycle still
    # closes done (WREL-1, the row release_published freeing the close rule).
    root_b = rcp.make(tmp_path / "blocked", mode="local", kind="feature",
                      route="standard").root
    run_id_b, _cycle_b = _open_release_run(root_b)
    spp.step_record(root_b, run_id_b, "retro", workflow="release", status="blocked",
                    data={}, summary="no research directory")
    code_b, out_b, err_b = _vsdd(root_b, "release", "--run", run_id_b, "--wait", "120", "--json")
    assert code_b == 0, (out_b, err_b)
    code_b2, out_b2, err_b2 = _vsdd(root_b, "checkpoint", "release", "--run", run_id_b, "--json")
    assert code_b2 == 0, (out_b2, err_b2)
    assert json.loads(out_b2)["status"] == "done"

    # (c) The same blocked record with no published release: the release
    # frame assesses no unit, so the cycle closes nothing and says so with
    # M8, whatever its retrospective returned (ORCH-242).
    root_c = rcp.make(tmp_path / "unpublished", mode="local", kind="feature",
                      route="standard").root
    run_id_c, _cycle_c = _open_release_run(root_c)
    spp.step_record(root_c, run_id_c, "retro", workflow="release", status="blocked",
                    data={}, summary="no research directory")
    code_c, out_c, err_c = _vsdd(root_c, "checkpoint", "release", "--run", run_id_c, "--json")
    assert code_c == 1, (out_c, err_c)
    closed_c = json.loads(out_c)
    assert closed_c["ok"] is False and closed_c["status"] == "partial", closed_c
    assert "is not released" in closed_c["error"] and closed_c["decisions"] == [], closed_c
