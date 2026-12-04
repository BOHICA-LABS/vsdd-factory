"""``vsdd story deliver`` through the dispatcher and the launcher (plan
delivery.md section 7): every field printed, the pending hop, the exits, and
one loud job crash.
"""

from __future__ import annotations

import io
import json
import subprocess
from pathlib import Path

import pytest

from tests.tool_path import with_uv
from tests.unit import delivery_fixtures as fx
from tests.unit import story_ready

STORY = fx.STORY
LAUNCH = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py" / "launch.sh"


def _main(root, argv, *, environ=None):
    from vsdd.cli import dispatch

    out, err = io.StringIO(), io.StringIO()
    call_env = dict(environ) if environ is not None else {"HOME": str(Path(root).parent)}
    # A run command carries a fresh marker per call (the fence's form F2).
    call_env.setdefault("VSDD_CALLER", story_ready.write_caller(root))
    code = dispatch.main(
        argv,
        stdout=out,
        stderr=err,
        stdin_tty=True,
        cwd=str(root),
        environ=call_env,
    )
    return code, out.getvalue(), err.getvalue()


def _deliver_argv(root, run, extra=()):
    return ["-C", str(root), "story", "deliver", "--story", STORY, "--run", run, "--json",
            *extra]


def _work_command(root, story=STORY, run=""):
    from vsdd.delivery import deliver

    return deliver.work(fx.job_context(root, story, run))


def _event_lines(root) -> list[str]:
    directory = Path(root) / ".factory" / "local" / "events"
    found: list[str] = []
    if not directory.is_dir():
        return found
    for day in sorted(directory.glob("*.jsonl")):
        found.extend(one for one in day.read_text(encoding="utf-8").splitlines() if one)
    return found


def test_cli_merges_and_prints_every_field(tmp_path):
    ns = fx.deliverable(tmp_path)
    key = story_ready.write_caller(ns.root)
    code, out, err = _main(
        ns.root,
        _deliver_argv(ns.root, ns.run),
        environ={"HOME": str(tmp_path), "VSDD_CALLER": key},
    )
    assert code == 0, err
    payload = json.loads(out)
    for field in ("ok", "error", "state", "pr", "merged_sha", "detail", "reviewed_sha",
                  "changed_files", "diff_patch", "needs_person"):
        assert field in payload, field
    assert payload["ok"] is True and payload["state"] == "merged"
    assert payload["merged_sha"] == fx.target_head(ns.root)
    assert payload["pr"] == "" and payload["needs_person"] == ""
    # the closure, the event and the flush are there
    assert fx.closure_of(ns.root, STORY)["delivery"]["state"] == "merged"
    events = [json.loads(one) for one in _event_lines(ns.root)]
    merged = [one for one in events if one.get("type") == "pr.merged"]
    assert merged, "the pr.merged event is missing"
    assert merged[-1]["story"] == STORY
    assert merged[-1]["url"] == ""
    assert merged[-1]["head"] == payload["merged_sha"]
    # the flush: the state branch carries the delivery's commit reason
    subjects = subprocess.run(
        ["git", "log", "--format=%s", "--all"],
        cwd=ns.root, capture_output=True, text=True, check=True,
    ).stdout.splitlines()
    assert any("story deliver" in one for one in subjects), subjects
    _ = key


def test_cli_pending_then_result(tmp_path):
    ns = fx.deliverable(tmp_path)
    # --wait 0: the job starts, the call answers pending with the retry line
    code, out, err = _main(ns.root, _deliver_argv(ns.root, ns.run, ("--wait", "0")))
    assert code == 0, err
    payload = json.loads(out)
    import shlex

    retry = "vsdd " + shlex.join(
        ("-C", str(ns.root), "story", "deliver", "--story", STORY, "--run", ns.run,
         "--json", "--wait", "0")
    )
    assert payload == {"ok": True, "state": "pending", "retry": retry}
    # the clerk re-runs the command and collects the result
    code, out, err = _main(ns.root, _deliver_argv(ns.root, ns.run))
    assert code == 0, err
    payload = json.loads(out)
    assert payload["state"] == "merged"


def test_cli_refused_exits_1(tmp_path):
    ns = fx.deliverable(tmp_path)
    fx.set_verdict_outcome(ns.root, STORY, "failed", "no_result")
    code, out, err = _main(ns.root, _deliver_argv(ns.root, ns.run))
    assert code == 1
    payload = json.loads(out)
    assert payload["ok"] is False and payload["state"] == "refused"


def test_cli_usage_exits_2_with_whole_object(tmp_path):
    ns = fx.deliverable(tmp_path)
    # the run is missing: a usage error, and the whole empty object printed
    code, out, err = _main(ns.root, ["-C", str(ns.root), "story", "deliver", "--json"])
    assert code == 2
    payload = json.loads(out)
    assert payload["ok"] is False and payload["state"] == ""
    assert payload["changed_files"] == []
    assert "story deliver" in err


def test_cli_again_after_merge_is_merged(tmp_path):
    ns = fx.deliverable(tmp_path)
    first, _, _ = _main(ns.root, _deliver_argv(ns.root, ns.run))
    assert first == 0
    # the worktree is gone; the closure answers again from the record
    code, out, err = _main(ns.root, _deliver_argv(ns.root, ns.run))
    assert code == 0, err
    payload = json.loads(out)
    assert payload["state"] == "merged"
    assert payload["merged_sha"] == fx.target_head(ns.root)


def test_result_of_ended_run_is_not_served(tmp_path):
    """A result made for another run is not served (D1): run A's uncollected
    result is dropped by the command, which attaches again and prints run
    B's own answer — here B's row-2 refusal, though A's stored result is a
    merge (S4R-delivery-6)."""
    ns = fx.deliverable(tmp_path)
    key = story_ready.write_caller(ns.root)
    environ = {"HOME": str(tmp_path), "VSDD_CALLER": key}
    # run A: --wait 0 starts the job, the call answers pending, and the
    # worker's result sits uncollected
    code, out, err = _main(ns.root, _deliver_argv(ns.root, ns.run, ("--wait", "0")),
                           environ=environ)
    assert code == 0, err
    assert json.loads(out)["state"] == "pending"
    from vsdd.gates.jobs import job_key, store_of

    result_path = store_of(ns.root) / f"{job_key('story deliver', STORY, '')}.result.json"
    deadline = _seconds_from_now(60)
    while not result_path.is_file() and _monotonic() < deadline:
        _sleep(0.2)
    assert result_path.is_file(), "run A's job never finished"
    payload = json.loads(result_path.read_text(encoding="utf-8"))
    assert payload["state"] == "merged" and payload["run"] == ns.run

    # a second, live run asks: A's result is served to the command, which
    # drops it for its run and attaches again — B's own answer is printed.
    from vsdd.state.runs import run_open

    stranger = run_open(ns.root, workflow="story", cycle=fx.CYCLE, session="sess", subject=STORY)
    code, out, _err = _main(ns.root, _deliver_argv(ns.root, stranger["id"]), environ=environ)
    assert code == 1
    payload = json.loads(out)
    assert "run" not in payload  # the private run key is removed before printing
    assert payload["state"] == "refused"
    assert payload["error"] == f"run {stranger['id']}: story_not_in_run"


def _monotonic():
    import time

    return time.monotonic()


def _seconds_from_now(seconds: float) -> float:
    return _monotonic() + seconds


def _sleep(seconds: float) -> None:
    import time

    time.sleep(seconds)


def test_job_crash_is_loud(tmp_path):
    """A work function that raises: ok false, state '', an error naming the
    log, exit 1, and no branch moved (the loud-failure test)."""
    ns = fx.deliverable(tmp_path)
    old = fx.target_head(ns.root)
    # a closure that does not parse: a defect the worker reports through the
    # job layer's "" row, loudly
    closure = ns.root / ".factory" / "cycles" / fx.CYCLE / "units" / f"story.{STORY}.json"
    closure.write_text("{ not json\n", encoding="utf-8")

    code, out, err = _main(ns.root, _deliver_argv(ns.root, ns.run))
    assert code == 1
    payload = json.loads(out)
    assert payload["ok"] is False
    assert payload["state"] == ""
    assert "error" in payload and ".factory/local/jobs/" in payload["error"]
    assert "log" in payload["error"]
    assert fx.target_head(ns.root) == old  # no branch moved
    _ = err


def test_every_outcome_is_recorded_in_closure(tmp_path):
    from vsdd.state.runs import run_open

    ns = fx.deliverable(tmp_path)
    # refused
    (ns.tree / "note.txt").write_text("half-done\n", encoding="utf-8")
    out = _work_command(ns.root, STORY, ns.run)
    assert out["state"] == "refused"
    delivery = fx.closure_of(ns.root, STORY)["delivery"]
    assert delivery["state"] == "refused"
    assert delivery["run"] == ns.run and delivery["at"].endswith("Z")
    assert "note.txt" in delivery["detail"]

    # refused again, on a second live run: the closure's run is the latest
    # run's, not the first call's (the admission of one run alone does not
    # decide it — S4R-delivery-13c)
    later = run_open(ns.root, workflow="story", cycle=fx.CYCLE, session="sess2",
                     stories=[STORY])
    out = _work_command(ns.root, STORY, later["id"])
    assert out["state"] == "refused"
    delivery = fx.closure_of(ns.root, STORY)["delivery"]
    assert delivery["state"] == "refused"
    assert delivery["run"] == later["id"]

    # merged, still on the second run
    (ns.tree / "note.txt").unlink()
    out = _work_command(ns.root, STORY, later["id"])
    assert out["state"] == "merged"
    delivery = fx.closure_of(ns.root, STORY)["delivery"]
    assert delivery["state"] == "merged"
    assert delivery["merged_sha"] == fx.target_head(ns.root)
    assert delivery["run"] == later["id"]
    assert delivery["pr"] == ""
    assert delivery["head"] == ns.head
    assert delivery["patch_id"]


def test_flush_failure_leaves_merged(tmp_path, monkeypatch):
    ns = fx.deliverable(tmp_path)
    from vsdd.state import commits

    def failed(root, reason, *, run=""):
        return {"ok": False, "state": "failed", "error": "the index is locked"}

    monkeypatch.setattr(commits, "flush", failed)
    out = _work_command(ns.root, STORY, ns.run)
    assert out["state"] == "merged"
    assert fx.closure_of(ns.root, STORY)["delivery"]["state"] == "merged"
    _ = tmp_path


def test_launch_sh_cli_merges(tmp_path):
    """Once through the real launcher: exit 0, one JSON line, merged."""
    ns = fx.deliverable(tmp_path)
    done = subprocess.run(
        ["sh", str(LAUNCH), "cli", "-C", str(ns.root), "story", "deliver",
         "--story", STORY, "--run", ns.run, "--json"],
        cwd=ns.root,
        capture_output=True,
        text=True,
        env={"HOME": str(tmp_path), "PATH": with_uv("/usr/bin:/bin:/usr/local:/usr/local/bin:/opt/homebrew/bin"),
             "VSDD_CALLER": story_ready.write_caller(ns.root)},
    )
    assert done.returncode == 0, done.stderr
    payload = json.loads(done.stdout.strip().splitlines()[-1])
    assert payload["state"] == "merged"
    assert fx.closure_of(ns.root, STORY)["delivery"]["state"] == "merged"
    _ = Path


# --------------------------------------------- the result's shape is work()'s ---


def test_off_schema_row_makes_work_raise(tmp_path, monkeypatch):
    """3.5: work() checks the object it returns against ``delivery-data`` and
    raises for a defect (S4R-delivery-12) — the job layer answers the ``''``
    row, so a broken row can never reach a caller as a real result."""
    ns = fx.deliverable(tmp_path)
    from vsdd.delivery import deliver

    def off_schema(ctx, story, *, retrying):
        return {
            "ok": True, "state": "merged",
            "merged_sha": fx.target_head(ns.root), "reviewed_sha": ns.head,
            "changed_files": "src/module.py",  # off-schema: a string, not a list
        }

    monkeypatch.setattr(deliver, "_guarded", off_schema)
    with pytest.raises(Exception) as excinfo:
        _work_command(ns.root, STORY, ns.run)
    assert "delivery-data" in str(excinfo.value)


def test_a_defective_result_is_never_exit_2(tmp_path):
    """The command never trades a stored result for a usage exit (3.1,
    S4R-delivery-12): even a stored result that breaks ``delivery-data``
    prints with exit 0 or 1, never 2 — the schema check lives in work(),
    whose defects become the job layer's ``''`` row."""
    ns = fx.deliverable(tmp_path)
    key = story_ready.write_caller(ns.root)
    environ = {"HOME": str(tmp_path), "VSDD_CALLER": key}
    # start the job without waiting: the worker's result sits uncollected
    code, out, err = _main(ns.root, _deliver_argv(ns.root, ns.run, ("--wait", "0")),
                           environ=environ)
    assert code == 0, err
    from vsdd.gates.jobs import job_key, store_of

    result_path = store_of(ns.root) / f"{job_key('story deliver', STORY, '')}.result.json"
    record_path = store_of(ns.root) / f"{job_key('story deliver', STORY, '')}.json"
    deadline = _seconds_from_now(60)
    while _monotonic() < deadline:
        record = json.loads(record_path.read_text(encoding="utf-8")) if record_path.is_file() else {}
        if result_path.is_file() and record.get("state") == "done":
            break
        _sleep(0.2)
    assert result_path.is_file(), "the job never finished"

    # a row that came back off-schema: a real result, printed as it stands
    stored = json.loads(result_path.read_text(encoding="utf-8"))
    stored["changed_files"] = "off-schema"
    result_path.write_text(json.dumps(stored), encoding="utf-8")

    code, out, err = _main(ns.root, _deliver_argv(ns.root, ns.run), environ=environ)
    assert code != 2
    assert code == 0
    payload = json.loads(out)
    assert payload["changed_files"] == "off-schema"  # served, not re-checked
    assert payload["state"] == "merged"
    _ = err
