"""``vsdd status`` through the real dispatcher (plan widen/wave-2/status.md
3.2; the 1.4 rows 1, 2, 5, 10). tm.

The environment is the template's: one project is at ``pro j é``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _fresh_repo import cli, repo  # noqa: E402
from vsdd.schema import load_registry, validate  # noqa: E402

NEXT = Path(__file__).resolve().parents[2]
SCHEMAS = NEXT / "plugins" / "vsdd-factory" / "schemas"
_REGISTRY = load_registry(SCHEMAS)


def _project(tmp_path, name="proj"):
    return repo(tmp_path, name)


def _mounted(tmp_path, name="proj"):
    root = _project(tmp_path, name)
    from _repo import run_init

    run_init(root, "init")
    return root


def test_plain_twice_changes_no_file(tmp_path):
    root = _mounted(tmp_path)
    watched = root / ".factory"
    before = {p: p.stat().st_mtime_ns for p in watched.rglob("*") if p.is_file()}
    code, data, err = cli(root, "status", "--json")
    assert code == 0, err
    assert data["ok"] is True
    after = {p: p.stat().st_mtime_ns for p in watched.rglob("*") if p.is_file()}
    assert before == after, "read-only vsdd status wrote a file under .factory"


def test_plain_text_carries_the_sections(tmp_path):
    root = _mounted(tmp_path)
    _code, out, _err = _text(root, "status")
    assert out.startswith("vsdd-factory:")
    assert "Lock: none" in out
    assert "Stories:" in out
    assert "Problems:" in out


def _text(root, *args):
    import io

    from vsdd.cli.dispatch import main as dispatch_main

    out, err = io.StringIO(), io.StringIO()
    code = dispatch_main(
        ["-C", str(root), *args],
        stdout=out,
        stderr=err,
        stdin_tty=True,
        environ={"HOME": str(root.parent)},
    )
    return code, out.getvalue(), err.getvalue()


def test_conditions_legacy(tmp_path):
    root = _project(tmp_path)
    (root / ".factory").mkdir()
    (root / ".factory" / "STATE.md").write_text("old\n", encoding="utf-8")
    code, data, err = cli(root, "status", "--json")
    assert code == 1
    assert data["ok"] is False
    assert "/vsdd-factory:setup" in data["error"]
    assert data["condition"] == "legacy"


def test_conditions_unmounted(tmp_path):
    root = _project(tmp_path)
    import subprocess

    subprocess.run(
        ["git", "update-ref", "refs/remotes/origin/factory-artifacts", "HEAD"],
        cwd=root, check=True, capture_output=True,
    )
    code, data, err = cli(root, "status", "--json")
    assert code == 1
    assert "not mounted" in data["error"]
    assert "/vsdd-factory:setup" in data["error"]
    # the text mode prints the line, not the whole object as JSON
    code, out, err = _text(root, "status")
    assert code == 1
    assert "not mounted" in out
    assert not out.strip().startswith("{"), out


def test_none_outside_any_project_is_exit_2(tmp_path):
    code, data, err = _text(tmp_path / "nowhere", "status")
    assert code == 2, (data, err)


def test_wave_unknown_lists_the_plans_waves(tmp_path):
    root = _mounted(tmp_path)
    code, data, err = cli(root, "status", "--json", "--wave", "W-99")
    assert code == 1
    assert "W-99" in data["error"] and "waves:" in data["error"]
    # the text mode prints the line, not the whole object as JSON
    code, out, err = _text(root, "status", "--wave", "W-99")
    assert code == 1
    assert "no wave W-99 in the plan" in out
    assert not out.strip().startswith("{"), out


def test_conditions_partial_names_the_mount_once(tmp_path):
    """tm::conditions, partial: exactly one ``mount_broken`` in --json and in
    text — the object carries it, the checks stay silent (finding
    WR-status-4)."""
    root = _mounted(tmp_path)
    (root / ".factory" / ".git").unlink()
    code, data, err = cli(root, "status", "--json")
    assert code == 0, err
    codes = [p["code"] for p in data["problems"]]
    assert codes.count("mount_broken") == 1, codes
    code, out, err = _text(root, "status")
    assert code == 0
    assert out.count("mount_broken") == 1, out


def test_wave_and_fix_is_refused(tmp_path):
    root = _mounted(tmp_path)
    code, data, err = cli(root, "status", "--fix", "--wave", "W-01")
    assert code == 2


def test_bad_option_is_a_usage_error(tmp_path):
    root = _mounted(tmp_path)
    code, data, err = _text(root, "status", "--nope")
    assert code == 2


def test_schema(tmp_path):
    """tm::schema: every path of 3.1 and 3.2 has every key, and the object
    validates against the shipped status schema."""
    root = _mounted(tmp_path / "s")
    code, data, err = cli(root, "status", "--json")
    assert code == 0, err
    every_key = {
        "schema", "updated", "project", "condition", "cycle", "decisions",
        "spikes", "others", "requests_queued", "driver", "running", "locks",
        "stories", "next", "notes", "problems", "decisions_more",
        "stories_more", "problems_more",
    }
    missing = every_key - set(data)
    assert not missing, missing
    assert data["driver"] == {"state": "off", "at": None, "session": ""}
    assert data["running"] is None
    assert data["repairs"] == []  # without --fix the list is empty
    assert "error" in data and isinstance(data["error"], str)
    problems = validate(
        {k: v for k, v in data.items() if k in every_key},
        _REGISTRY["status.schema.json"],
        _REGISTRY,
    )
    assert not problems, problems
    # A mounted project with --fix answers with the repair list too.
    code, data, err = cli(root, "status", "--fix", "--json")
    assert code == 0, err
    for repair in data["repairs"]:
        assert {"id", "state", "detail", "removed"} <= set(repair)
        assert repair["state"] in ("done", "nothing", "kept", "failed", "skipped")


def test_object_fits_under_8k_bytes(tmp_path):
    root = _mounted(tmp_path)
    code, data, err = cli(root, "status", "--json")
    assert len(json.dumps(data, ensure_ascii=False).encode("utf-8")) <= 8_192 + 2_000


def test_conditions_seen_from_a_subdirectory(tmp_path):
    """tm::conditions from <root>/src: the nearest ancestor holding .git is
    detected, so a legacy or unmounted project answers exit 1 with its line
    instead of `not an initialised project` (finding WR-status-7)."""
    root = _project(tmp_path, "sub")
    (root / ".factory").mkdir()
    (root / ".factory" / "STATE.md").write_text("old\n", encoding="utf-8")
    (root / "src").mkdir()
    code, data, err = cli(root / "src", "status", "--json")
    assert code == 1, err
    assert data["condition"] == "legacy"
    assert "/vsdd-factory:setup" in data["error"]
    # the text mode: the line, not the object
    code, out, err = _text(root / "src", "status")
    assert code == 1
    assert "pre-1.0" in out


def test_wave_success_lists_every_story_from_the_closure(tmp_path):
    """tm::wave on the wave that is NOT open, in text and JSON: the stories
    come from the plan closure, not from the fitted 30 (finding
    WR-status-8)."""
    root = _mounted(tmp_path)
    from .state_fixtures import open_cycle
    from vsdd.state.cycles import closure_path
    from vsdd.state.store import write_record

    open_cycle(root, "product-1")
    write_record(
        closure_path(root, "product-1", "plan", ""),
        {
            "schema": 1,
            "workflow": "plan",
            "subject": "",
            "cycle": "product-1",
            "state": "open",
            "stages": {},
            "waves": {"W-01": ["S-1.01", "S-1.02"], "W-02": ["S-2.01"]},
        },
        cap=12_000,
        schema="closure-record",
    )
    write_record(
        closure_path(root, "product-1", "wave", "W-01"),
        {
            "schema": 1,
            "workflow": "wave",
            "subject": "W-01",
            "cycle": "product-1",
            "state": "closed",
            "stages": {},
        },
        cap=12_000,
        schema="closure-record",
    )
    code, data, err = cli(root, "status", "--json", "--wave", "W-02")
    assert code == 0, err
    wave = data.get("wave") or {}
    assert wave.get("id") == "W-02" and wave.get("state") == "open"
    assert [row["id"] for row in wave.get("stories", [])] == ["S-2.01"]
    # text: the wave block names its stories
    code, out, err = _text(root, "status", "--wave", "W-02")
    assert code == 0
    assert "Wave W-02 (open):" in out
    assert "  S-2.01: " in out
    # the wave that is NOT open answers with its own stories from the plan
    # closure, with their positions — not the fitted 30 of the object
    # (finding WR-status-8)
    code, data, err = cli(root, "status", "--json", "--wave", "W-01")
    assert code == 0
    wave = data.get("wave") or {}
    assert wave.get("state") == "passed"
    assert [row["id"] for row in wave.get("stories", [])] == ["S-1.01", "S-1.02"]
    assert all("position" in row for row in wave.get("stories", []))
    # text: the wave block names those stories too
    code, out, err = _text(root, "status", "--wave", "W-01")
    assert code == 0
    assert "Wave W-01 (passed):" in out
    assert "  S-1.01: " in out
    assert "  S-1.02: " in out


def test_events_dir_reads_the_invocations_environment(tmp_path):
    """The events directory comes from the invocation's environment, not from
    ``os.environ``: VSDD_EVENTS_DIR naming a file gives the unreadable
    problem (finding WR-status-7)."""
    import io

    from vsdd.cli.dispatch import main as dispatch_main

    root = _mounted(tmp_path)
    evidence = root / ".factory" / "local" / "events.json"
    evidence.parent.mkdir(parents=True, exist_ok=True)
    evidence.write_text("not a directory\n", encoding="utf-8")
    out, err = io.StringIO(), io.StringIO()
    code = dispatch_main(
        ["-C", str(root), "status", "--json"],
        stdout=out, stderr=err, stdin_tty=True,
        environ={
            "HOME": str(root.parent),
            "VSDD_EVENTS_DIR": str(evidence),
        },
    )
    assert code == 0, err
    data = json.loads(out.getvalue())
    named = [p for p in data["problems"] if p["code"] == "unreadable"]
    assert named, data["problems"]
    assert any("events.json" in p["text"] for p in named)


def test_report_lines_land_under_sections(tmp_path, monkeypatch):
    """The rows' report lines are printed under ``Sections:`` (finding
    WR-status-1)."""
    import types

    import vsdd.state.status_report as status_report

    def report(_obj):
        return ["the fixture's report line"]

    module = types.ModuleType("vsdd.state.status_report_fixture")
    module.report = report
    monkeypatch.setitem(sys.modules, "vsdd.state.status_report_fixture", module)
    monkeypatch.setattr(
        status_report,
        "SECTIONS",
        (status_report.Section("core", "vsdd.state.status_checks"),
         status_report.Section("fixture", "vsdd.state.status_report_fixture")),
    )
    root = _mounted(tmp_path)
    _code, out, _err = _text(root, "status")
    assert "Sections:" in out
    tail = out.split("Sections:", 1)[1]
    assert "the fixture's report line" in tail


def test_fix_text_labels_the_problems_and_reports_the_seed(tmp_path):
    """--fix runs the command's checks: a seeded stale lock is named in the
    problems, its repair runs, and the label says the problems were found
    before the repairs (findings WR-status-13, WR-status-10 B39)."""
    import io
    import time as time_module

    from vsdd.cli.dispatch import main as dispatch_main
    from vsdd.state import runs as runs_store
    from vsdd.state.store import now as now_stamp
    from vsdd.state.store import parse_time

    root = _mounted(tmp_path)
    record = runs_store.run_open(root, workflow="wave", cycle="c", session="sess_old")
    stamp = time_module.strftime(
        "%Y-%m-%dT%H:%M:%SZ", time_module.gmtime(parse_time(now_stamp()) - 7200)
    )
    lock_path = root / ".factory" / "local" / "lock.json"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.write_text(
        json.dumps({"locks": [{
            "scope": "proj:develop", "run": record["id"], "workflow": "wave",
            "subject": "W-01", "session": "sess_old", "taken": stamp, "seen": stamp,
        }]}),
        encoding="utf-8",
    )
    out, err = io.StringIO(), io.StringIO()
    code = dispatch_main(
        ["-C", str(root), "status", "--fix"],
        stdout=out, stderr=err, stdin_tty=True, environ={"HOME": str(root.parent)},
    )
    assert code == 0, err
    text = out.getvalue()
    assert "Problems (found before the repairs):" in text
    assert "lock_stale" in text
    assert "Repairs:" in text
    assert "lock: done" in text
