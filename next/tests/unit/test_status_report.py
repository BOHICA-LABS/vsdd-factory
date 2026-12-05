"""The status object and the briefing (plan widen/wave-2/status.md 3.1,
5.1; topics/briefing.md). tr."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _fresh_repo import repo  # noqa: E402
from vsdd.state import status_checks, status_report  # noqa: E402


def _mounted(tmp_path, name="proj"):
    root = repo(tmp_path, name)
    from _repo import run_init

    run_init(root, "init")
    return root


def _cycle(wave=None, units=None, waves=None):
    return {
        "id": "auth-sso",
        "kind": "feature",
        "title": "Single sign-on",
        "opened": "2026-11-23",
        "units": units or {"spec": "closed", "plan": "closed"},
        "waves": waves or {},
        "wave": wave,
    }


def _obj(**changes):
    obj = {
        "schema": 1,
        "updated": "2026-11-26T16:40:00Z",
        "project": "acme-api",
        "condition": "ready",
        "cycle": None,
        "decisions": [],
        "spikes": [],
        "others": [],
        "requests_queued": 0,
        "driver": {"state": "off", "at": None, "session": ""},
        "running": None,
        "locks": [],
        "stories": [],
        "next": {"kind": "workflow", "command": "/vsdd-factory:wave", "args": {}},
        "notes": [],
        "problems": [],
        "decisions_more": 0,
        "stories_more": 0,
        "problems_more": 0,
    }
    obj.update(changes)
    return obj


def _brief(obj, session="sess_1"):
    return status_report.render(obj, session)


# ------------------------------------------------------------------ examples --

def test_example_no_cycle(tmp_path):
    root = _mounted(tmp_path)
    text = status_report.briefing(root, "sess_1", "startup")
    assert "No cycle is open." in text
    assert text.startswith("vsdd-factory:")


def test_example_position_lines():
    brief = status_checks.brief
    # spec open
    lines = dict((_slot, text) for _slot, text in brief(
        _obj(cycle=_cycle(units={"spec": "open"}), next={"kind": "workflow", "command": "/vsdd-factory:spec", "args": {}}), "s"))
    assert "Specification is open." in lines["position"]
    # plan open
    lines = dict(brief(_obj(cycle=_cycle(units={"spec": "closed", "plan": "open"})), "s"))
    assert "The plan is open." in lines["position"]
    # a wave at 0
    lines = dict(brief(_obj(cycle=_cycle(wave={"id": "W-01", "stories": 5, "delivered": 0, "blocked": 0})), "s"))
    assert "Build: wave W-01, 0 of 5 stories delivered, 0 blocked." in lines["position"]
    # 3 of 5, 1 blocked — the design's own example line
    lines = dict(brief(_obj(
        cycle=_cycle(wave={"id": "W-02", "stories": 5, "delivered": 3, "blocked": 1}),
        running={"run": "r-1", "workflow": "wave", "subject": "W-02",
                 "started": "2026-11-26T14:02:00Z", "session": "s"}), "s"))
    assert (
        "Build: wave W-02, 3 of 5 stories delivered, 1 blocked. "
        "Specification and plan are closed."
    ) in lines["position"]
    # 5 of 5
    lines = dict(brief(_obj(cycle=_cycle(wave={"id": "W-02", "stories": 5, "delivered": 5, "blocked": 0})), "s"))
    assert "5 of 5 stories delivered" in lines["position"]
    # all waves passed
    lines = dict(brief(_obj(cycle=_cycle(waves={"W-01": "passed"}, units={"spec": "closed", "plan": "closed"})), "s"))
    assert "Specification and plan are closed." in lines["position"]
    # 1 request queued rides the position line
    lines = dict(brief(_obj(requests_queued=1, cycle=_cycle()), "s"))
    assert "1 change request waits" in lines["position"]


def test_example_running_and_waiting():
    obj = _obj(
        cycle=_cycle(wave={"id": "W-02", "stories": 5, "delivered": 3, "blocked": 1}),
        running={"run": "r-1", "workflow": "wave", "subject": "W-02",
                 "started": "2026-11-26T14:02:00Z", "session": "sess_1"},
        decisions=[{"id": "finding.S-7.04", "kind": "finding",
                    "question": "Waive or direct: lockout counter race",
                    "packet": ".factory/cycles/auth-sso/decisions/finding.S-7.04.md",
                    "blocked": False}],
    )
    lines = status_checks.brief(obj, "sess_1")
    texts = [text for _slot, text in lines]
    assert "Running: wave W-02, started 14:02 in this session. Do not start it again." in texts
    # an empty subject leaves no stray space or comma (finding WR-status-13)
    bare = status_checks.brief(_obj(
        running={"run": "r-2", "workflow": "spec", "subject": "",
                 "started": "2026-11-26T10:00:00Z", "session": "sess_1"}),
        "sess_1")
    assert "Running: spec, started 10:00 in this session. Do not start it again." in [
        text for _slot, text in bare
    ]
    waiting = [t for _s, t in lines if t.startswith("Waiting on you")]
    assert waiting == ["Waiting on you (1): finding.S-7.04  Waive or direct: lockout counter race"]
    assert (
        "  Read .factory/cycles/auth-sso/decisions/finding.S-7.04.md, "
        "then /vsdd-factory:decide finding.S-7.04 <choice>"
    ) in texts


# -------------------------------------------------------------------- limits --

def _many(count, start=0):
    return [
        {"id": f"finding.S-{index}.04", "kind": "finding", "question": f"q {index}",
         "packet": f".factory/cycles/c/decisions/finding.S-{index}.04.md", "blocked": False}
        for index in range(start, start + count)
    ]


def test_limits_dropping_orders():
    three = _many(3)
    four = _many(4)
    lines = status_checks.brief(_obj(decisions=four, cycle=_cycle(wave={"id": "W-01", "stories": 5, "delivered": 0, "blocked": 0})), "s")
    waiting = [t for _s, t in lines if t.startswith("Waiting on you")][0]
    assert "(4):" in waiting and "…and 1 more" in waiting
    assert len([t for _s, t in lines if t.startswith("  Read ")]) == 3
    del three


def test_limits_chars_and_lines_protections():
    obj = _obj(
        notes=[{"at": "2026-11-26T10:00:00Z", "text": "n" * 900},
               {"at": "2026-11-26T10:01:00Z", "text": "m" * 900}],
        decisions=_many(12),
        cycle=_cycle(wave={"id": "W-01", "stories": 30, "delivered": 0, "blocked": 0}),
    )
    text = _brief(obj, "sess_1")
    body = [line for line in text.splitlines() if line]
    assert len(body) <= status_report.BRIEF_LINES
    assert sum(len(line) + 1 for line in body) <= status_report.BRIEF_CHARS
    # the protected three survive the drop: project, driver (when ours), next
    assert any("vsdd-factory:" in line for line in body)
    assert any(line.startswith("Next:") for line in body)
    lines13 = status_checks.brief(_obj(decisions=_many(13), cycle=_cycle()), "sess_1")
    waiting = [t for _s, t in lines13 if t.startswith("Waiting on you")][0]
    assert "(13):" in waiting


# --------------------------------------------------------------------- driver --

def test_driver_line_follows_the_flag_not_a_lock():
    ours = {"state": "on", "at": None, "session": "sess_1"}
    lines = dict(status_checks.brief(_obj(driver=ours), "sess_1"))
    assert lines["driver"].startswith("Start the command in `next`")
    with_run = dict(status_checks.brief(_obj(
        driver=ours,
        running={"run": "r", "workflow": "wave", "subject": "W", "started": "", "session": "sess_1"}), "sess_1"))
    assert with_run["driver"].startswith("The driver is active.")
    # another session's flag: no line at all
    theirs = dict(status_checks.brief(_obj(driver={**ours, "session": "other"}), "sess_1"))
    assert "driver" not in theirs
    paused = dict(status_checks.brief(_obj(driver={"state": "paused", "at": "finding.X", "session": "sess_1"}), "sess_1"))
    assert "paused at finding.X" in paused["driver"]


def test_briefing_shows_the_newest_two_of_three_notes():
    """Three notes read: the two NEWEST are shown, the oldest is not
    (finding WR-status-13)."""
    obj = _obj(notes=[
        {"at": "2026-11-26T09:00:00Z", "text": "oldest"},
        {"at": "2026-11-26T10:00:00Z", "text": "middle"},
        {"at": "2026-11-26T11:00:00Z", "text": "newest"},
    ])
    text = _brief(obj, "sess_1")
    assert "Note: middle" in text
    assert "Note: newest" in text
    assert "oldest" not in text


# ----------------------------------------------------------------------- push --

def test_push_problem_from_the_newest_run_record(tmp_path):
    root = _mounted(tmp_path)
    from _repo import run_init

    run_init(root, "init")
    from vsdd.state import runs as runs_store
    record = runs_store.run_open(root, workflow="spec", cycle="c", session="s1")
    text = status_report.briefing(root, "sess_1", "startup")
    assert "the last state push" not in text
    runs_store.run_set(root, record["id"], push={"state": "failed", "error": "denied"})
    text = status_report.briefing(root, "sess_1", "startup")
    assert "the last state push failed" in text
    assert "denied" in text


# -------------------------------------------------------------------- corrupt --

def test_corrupt_parts_answer_unreadable(tmp_path):
    root = _mounted(tmp_path)
    (root / ".factory" / "notes.json").write_text("{ nope", encoding="utf-8")
    local = root / ".factory" / "local"
    local.mkdir(parents=True, exist_ok=True)
    (local / "driver.json").write_text("nonsense", encoding="utf-8")
    obj = status_report.status(root)
    codes = {problem["code"] for problem in obj["problems"]}
    assert "unreadable" in codes
    named = [problem for problem in obj["problems"] if problem["code"] == "unreadable"]
    assert any("notes.json" in problem["text"] for problem in named)
    assert any("driver.json" in problem["text"] for problem in named)
    flag_fix = [problem for problem in named if "driver.json" in problem["text"]][0]
    assert flag_fix["fix"] == "vsdd driver off"


def test_unsafe_id_shown_as_text_never_joined(tmp_path):
    root = _mounted(tmp_path)
    (root / ".factory" / "notes.json").write_text(
        json.dumps({"notes": [["../etc/passwd"]]}), encoding="utf-8"
    )
    obj = status_report.status(root)
    assert obj["notes"] == [{"at": "", "text": "['../etc/passwd']"}]


def test_route_raising_names_it_in_next(tmp_path, monkeypatch):
    root = _mounted(tmp_path)
    from _repo import run_init

    run_init(root, "init")
    from vsdd.state import route

    def boom(_root):
        raise RuntimeError("the route exploded")

    monkeypatch.setattr(route, "next_step", boom)
    obj = status_report.status(root)
    assert "the route could not be computed: the route exploded" in (
        obj["next"]["args"]["reason"]
    )


def test_route_without_git_names_the_cause_in_words(tmp_path):
    """STACK-status-1 part 2: on a mounted project that is no git
    repository, the route's subprocess fault reaches the briefing as words
    a person can act on, once, and the raw command text rides only in the
    problem's ``detail``, which ``vsdd status --json`` prints."""
    root = tmp_path / "proj"
    (root / ".factory").mkdir(parents=True)
    (root / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    obj = status_report.status(root)
    reason = obj["next"]["args"]["reason"]
    assert "the route could not be computed" in reason
    assert "not a git repository" in reason, reason
    assert "returned non-zero exit status" not in reason
    problem = next(row for row in obj["problems"] if "route" in row["text"])
    assert "returned non-zero exit status" not in problem["text"]
    assert "returned non-zero exit status" in problem["detail"]
    rendered = status_report.render(obj, "sess_x")
    assert "not a git repository" in rendered
    # the cause is said once, on the protected Next line
    assert rendered.count("not a git repository") == 1
    assert "returned non-zero exit status" not in rendered


def test_route_git_fault_other_than_no_repository_speaks_in_words(tmp_path, monkeypatch):
    """STACK-status-1 part 2, the second condition: a git that fails for
    another reason is named in words too, with the full error in detail."""
    import subprocess

    root = _mounted(tmp_path)
    from vsdd.state import route

    def broken(_root):
        raise subprocess.CalledProcessError(
            1, ["git", "ls-files", "-z"], stderr=b"fatal: bad object HEAD"
        )

    monkeypatch.setattr(route, "next_step", broken)
    obj = status_report.status(root)
    reason = obj["next"]["args"]["reason"]
    assert "a git command failed (exit 1)" in reason, reason
    assert "returned non-zero exit status" not in reason
    problem = next(row for row in obj["problems"] if "route" in row["text"])
    assert "returned non-zero exit status" not in problem["text"]
    assert "exit status 1" in problem["detail"]
    rendered = status_report.render(obj, "sess_x")
    assert "returned non-zero exit status" not in rendered


def test_route_git_missing_entirely_names_the_program(tmp_path, monkeypatch):
    """The git-missing branch: with no git on the path, the Next line says
    so in words a person can act on, and the raw FileNotFoundError rides
    only in the problem's ``detail`` (widen-status-r3-C1-1)."""
    root = _mounted(tmp_path)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    monkeypatch.setenv("PATH", str(bin_dir))
    obj = status_report.status(root)
    reason = obj["next"]["args"]["reason"]
    assert "git is not installed" in reason, reason
    problem = next(row for row in obj["problems"] if "route" in row["text"])
    assert "No such file or directory: 'git'" in problem["detail"], problem
    rendered = status_report.render(obj, "sess_x")
    assert rendered.count("git is not installed") == 1


def test_route_file_not_found_outside_git_passes_through(tmp_path, monkeypatch):
    """A FileNotFoundError over a project path that merely holds the letters
    git keeps its own text; only the missing ``git`` program itself answers
    install advice (widen-status-r3-C1-1)."""
    root = _mounted(tmp_path)
    from vsdd.state import route

    stray = str(
        tmp_path / "github" / "proj" / ".factory" / "cycles" / "C-01" / "closure.json"
    )

    def broken(_root):
        raise FileNotFoundError(2, "No such file or directory", stray)

    monkeypatch.setattr(route, "next_step", broken)
    obj = status_report.status(root)
    reason = obj["next"]["args"]["reason"]
    assert "git is not installed" not in reason, reason
    assert "No such file or directory" in reason, reason
    assert "closure.json" in reason, reason


def test_route_git_timeout_names_the_cause_once(tmp_path, monkeypatch):
    """The timeout branch: the Next line says the cause in words, and the
    raw TimeoutExpired text rides only in ``detail`` (widen-status-r3-C1-1)."""
    import subprocess

    root = _mounted(tmp_path)
    from vsdd.state import route

    def slow(_root):
        raise subprocess.TimeoutExpired(["git", "ls-files", "-z"], 30)

    monkeypatch.setattr(route, "next_step", slow)
    obj = status_report.status(root)
    reason = obj["next"]["args"]["reason"]
    assert "a git command timed out" in reason, reason
    assert "timed out after 30 seconds" not in reason
    problem = next(row for row in obj["problems"] if "route" in row["text"])
    assert "timed out after 30 seconds" in problem["detail"], problem
    rendered = status_report.render(obj, "sess_x")
    assert "a git command timed out" in rendered
    assert rendered.count("timed out after 30 seconds") == 0


def test_object_fitter_runs_stories_then_problems_then_decisions():
    obj = _obj(
        cycle=_cycle(wave={"id": "W-01", "stories": 5, "delivered": 0, "blocked": 0}),
        decisions=_many(12),
    )
    obj["stories"] = [{"id": f"S-{i}", "position": "open"} for i in range(30)]
    status_report._fit(obj)
    assert obj["stories_more"] >= 0 and obj["decisions_more"] >= 0
    assert len(json.dumps(obj, separators=(",", ":"), ensure_ascii=False)) <= 8_192


# ----------------------------------------------------------------------- same --

def test_status_text_begins_with_the_briefing(tmp_path):
    root = _mounted(tmp_path)
    text = status_report.briefing(root, "", "startup")
    from vsdd.cli.dispatch import main

    import io

    out, err = io.StringIO(), io.StringIO()
    code = main(["-C", str(root), "status"], stdout=out, stderr=err, stdin_tty=True,
                environ={"HOME": str(root.parent)})
    assert code == 0, err
    assert out.getvalue().startswith(text)


# ------------------------------------------------------------------ sections --

def _fixture_module(monkeypatch, name="vsdd.state.status_fixture", **attrs):
    """A section module built in the test, made importable for the loops."""
    import types

    module = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(module, key, value)
    monkeypatch.setitem(sys.modules, name, module)
    return name


def test_sections_run_collect_and_problems(tmp_path, monkeypatch):
    """tr::sections: a fixture row patched onto the real SECTIONS: collect
    merges its new keys, problems extends the object's (plan 3.3)."""
    root = _mounted(tmp_path)

    def collect(the_root, _obj):
        return {"wave_view": {"seen": str(the_root.name)}}

    def problems(the_root, _obj):
        del the_root
        return [{"code": "fixture_problem", "text": "found by the row", "fix": ""}]

    name = _fixture_module(monkeypatch, collect=collect, problems=problems)
    monkeypatch.setattr(
        status_report, "SECTIONS", (status_report.Section("fixture", name),)
    )
    obj = status_report.status(root)
    assert obj["wave_view"] == {"seen": "proj"}
    assert any(p["code"] == "fixture_problem" for p in obj["problems"])


def test_sections_collect_answer_an_existing_key_is_a_fault(tmp_path, monkeypatch):
    root = _mounted(tmp_path)
    name = _fixture_module(monkeypatch, collect=lambda *_a: {"project": "mine"})
    monkeypatch.setattr(
        status_report, "SECTIONS", (status_report.Section("fixture", name),)
    )
    obj = status_report.status(root)
    faults = [p for p in obj["problems"] if p["code"] == "section_failed"]
    assert faults and "existing key project" in faults[0]["text"]
    assert obj["project"] != "mine"  # the object's own answer stands


def test_sections_raising_verbs_are_loud_in_every_loop(tmp_path, monkeypatch):
    """A verb that raises gives ``section_failed`` in its own loop — collect,
    problems, brief and report each name their row (finding WR-status-1);
    a module that will not import is named once, by the collect loop, and
    the other loops stay silent about it (one fault, one problem; finding
    WR-status-C1-3)."""
    root = _mounted(tmp_path)

    def boom(*_a):
        raise RuntimeError("the verb exploded")

    name = _fixture_module(monkeypatch, collect=boom, problems=boom, brief=boom, report=boom)
    monkeypatch.setattr(
        status_report,
        "SECTIONS",
        (status_report.Section("core", "vsdd.state.status_checks"), status_report.Section("fixture", name)),
    )
    obj = status_report.status(root)
    faults = [p["text"] for p in obj["problems"] if p["code"] == "section_failed"]
    assert any("collect raised" in text for text in faults)
    assert any("problems raised" in text for text in faults)
    # the briefing's loop names a brief fault after render, and the command's
    # report loop names its own (finding WR-status-1)
    text = status_report.render(obj, "sess_1")
    assert "vsdd-factory:" in text  # the core's own lines survived
    faults = [p["text"] for p in obj["problems"] if p["code"] == "section_failed"]
    assert any("brief raised" in text for text in faults), faults
    from vsdd.state import cmd_status

    cmd_status._section_report(obj)
    faults_now = [p["text"] for p in obj["problems"] if "report raised" in p["text"]]
    assert faults_now
    # a module that will not import: named once, never silence
    missing = "vsdd.state.status_absent_fixture"
    monkeypatch.setattr(status_report, "SECTIONS", (status_report.Section("ghost", missing),))
    obj = status_report.status(root)
    ghost = [p for p in obj["problems"] if p["code"] == "section_failed"]
    assert len(ghost) == 1, ghost
    assert "does not import" in ghost[0]["text"] and "ghost" in ghost[0]["text"]
    cmd_status._section_report(obj)
    status_report.render(obj, "sess_1")
    ghost = [p for p in obj["problems"] if p["code"] == "section_failed"]
    assert len(ghost) == 1, ghost  # the report and brief loops do not add a second


# ------------------------------------------------------------------ decisions --

def test_decisions_packet_paths_and_others_case(tmp_path):
    """tr::decisions: the packet path carries the decision's cycle, the
    question is the packet's third line, the blocked reason is stated
    (finding WR-status-2)."""
    root = _mounted(tmp_path)
    from vsdd.state.decisions import decision_open

    from .state_fixtures import open_cycle

    open_cycle(root, "auth-sso")  # the cycle dir with its cycle.json

    def _packet(ident: str, summary: str) -> str:
        return f"# {ident}\n\n{summary}\n\nMore of the packet follows here.\n"

    summary = "Waive or direct: the lockout counter races the flush"
    decision_open(
        root,
        cycle="auth-sso",
        kind="blocked",
        reason="stuck",
        packet=_packet("blocked.s-9.01", summary),
        subject="s-9.01",
    )
    decision_open(
        root,
        cycle="_standing",
        kind="brief",
        packet=_packet("brief.q-1", "Standing question?"),
        subject="q-1",
    )
    obj = status_report.status(root)
    rows = {row["id"]: row for row in obj["decisions"]}
    # one open cycle: the ids are bare; the packet paths still name the cycle
    standing = rows["brief.q-1"]
    assert standing["packet"] == ".factory/cycles/_standing/decisions/brief.q-1.md"
    assert standing["question"] == "Standing question?"
    blocked = rows["blocked.s-9.01"]
    assert blocked["packet"] == ".factory/cycles/auth-sso/decisions/blocked.s-9.01.md"
    assert "lockout counter" in blocked["question"]
    # a blocked decision's line states its reason (topics/briefing.md)
    assert "blocked: stuck" in blocked["question"]
    assert blocked["blocked"] is True or blocked["kind"] == "blocked"


def test_decisions_listing_keeps_twelve_and_counts_the_rest(tmp_path):
    """The listing keeps 12 open decisions and counts the rest in
    ``decisions_more`` (topics/status-report.md; finding
    widen-origin-report-r4-C1-1), through the real store."""
    root = _mounted(tmp_path)
    from vsdd.state.decisions import decision_open

    from .state_fixtures import open_cycle

    open_cycle(root, "auth-sso")
    for number in range(1, 14):  # 13 open decisions
        decision_open(
            root,
            cycle="auth-sso",
            kind="spec",
            packet=f"# spec.{number}\n\nq {number}\n\nMore.\n",
            subject=f"s-{number}",
        )
    obj = status_report.status(root)
    assert len(obj["decisions"]) == 12
    assert obj["decisions_more"] == 1


def test_stories_listing_keeps_thirty_and_counts_the_rest(tmp_path):
    """The listing keeps 30 stories of the open wave and counts the rest in
    ``stories_more`` (topics/status-report.md; finding
    widen-origin-report-r4-C1-1), through the real store."""
    root = _mounted(tmp_path)
    from vsdd.state.cycles import closure_update

    from .state_fixtures import open_cycle

    open_cycle(root, "auth-sso")
    waves = {"W-01": [f"S-{n:02d}" for n in range(1, 32)]}  # 31 stories
    closure_update(root, "auth-sso", "plan", "",
                   lambda record: record.update({"waves": waves}))
    obj = status_report.status(root)
    assert len(obj["stories"]) == 30
    assert obj["stories_more"] == 1
    assert [row["id"] for row in obj["stories"]][0] == "S-01"


def test_others_line_keeps_identifiers_intact(tmp_path):
    """The others line is built through _others_part from two open cycles,
    and the first character only is upper-cased: a real upper-case story id
    survives a capitalize() regression (finding WR-status-2)."""
    obj = _obj(
        decisions=[{"id": "finding.S-9.01@hotfix-2", "kind": "finding",
                    "question": "q", "packet": "p", "blocked": False}]
    )
    open_cycles = [
        {"id": "auth-sso", "kind": "feature"},
        {"id": "hotfix-2", "kind": "critical-fix"},
    ]
    status_report._others_part(obj, open_cycles)
    assert obj["others"] == [
        "cycle hotfix-2 (critical-fix) is in flight: finding.S-9.01@hotfix-2"
    ]
    lines: list[tuple[str, str]] = []
    status_checks._brief_project(obj, lines)
    others = [text for slot, text in lines if slot == "position"]
    assert others == ["Cycle hotfix-2 (critical-fix) is in flight: finding.S-9.01@hotfix-2"]


# ---------------------------------------------------------------------- next --

def test_next_renders_the_plugin_namespace(tmp_path):
    """tr::next at row 14: the route's bare workflow name renders as the
    plugin's command, /vsdd-factory:plan (finding WR-status-3)."""
    from vsdd.state.route import next_step

    root = _mounted(tmp_path)
    nxt = next_step(root)
    if nxt["kind"] != "workflow":
        from _repo import run_init

        run_init(root, "init")
        nxt = next_step(root)
    lines: list[tuple[str, str]] = []
    status_checks._brief_next({"next": nxt}, lines)
    next_line = dict(lines)["next"]
    assert next_line.startswith("Next: /vsdd-factory:"), next_line
    assert not next_line.startswith("Next: /plan")
    # a command that already carries the prefix is not doubled
    lines = []
    status_checks._brief_next({"next": {"kind": "workflow", "command": "/vsdd-factory:wave", "args": {}}}, lines)
    assert dict(lines)["next"] == "Next: /vsdd-factory:wave"


# --------------------------------------------------------------------- partial --

def test_partial_condition_problem_without_the_command(tmp_path):
    """tr::partial: status() itself carries mount_broken on the partial
    condition — the briefing answers without the command's checks
    (finding WR-status-4)."""
    root = _mounted(tmp_path)
    (root / ".factory" / ".git").unlink()
    obj = status_report.status(root)
    assert obj["condition"] == "partial"
    assert any(p["code"] == "mount_broken" for p in obj["problems"])
    text = status_report.briefing(root, "sess_1", "startup")
    assert "status --fix" in text


# --------------------------------------------------------------------- corrupt --

def test_corrupt_run_record_is_unreadable(tmp_path):
    """tr::corrupt with a run record: a run.json that does not parse is an
    ``unreadable`` naming the path, not a silent gap (finding WR-status-4)."""
    root = _mounted(tmp_path)
    from _repo import run_init

    run_init(root, "init")
    from vsdd.state import runs as runs_store

    runs_store.run_open(root, workflow="spec", cycle="c", session="s1")
    corrupt = runs_store.runs_dir(root) / "r-broken"
    corrupt.mkdir()
    (corrupt / "run.json").write_text("{ nope", encoding="utf-8")
    obj = status_report.status(root)
    named = [p for p in obj["problems"] if p["code"] == "unreadable"]
    assert any("run.json" in p["text"] for p in named), obj["problems"]


def test_corrupt_run_of_a_live_locked_run_is_named_by_both_readers(tmp_path):
    """tr::corrupt with a live, locked run: the corrupt record is named by
    the locks part and by the push part, never silently skipped (finding
    WR-status-4)."""
    root = _mounted(tmp_path)
    from _repo import run_init

    run_init(root, "init")
    from vsdd.state import runs as runs_store
    from vsdd.state.store import now

    record = runs_store.run_open(root, workflow="wave", cycle="c", session="s1")
    path = runs_store.runs_dir(root) / record["id"] / "run.json"
    path.write_text("{ nope", encoding="utf-8")
    stamp = now()
    lock_path = root / ".factory" / "local" / "lock.json"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.write_text(
        json.dumps({"locks": [{
            "scope": "proj:develop", "run": record["id"], "workflow": "wave",
            "subject": "W-01", "session": "s1", "taken": stamp, "seen": stamp,
        }]}),
        encoding="utf-8",
    )
    obj = status_report.status(root)
    named = [p for p in obj["problems"] if p["code"] == "unreadable"]
    assert len(named) == 2, obj["problems"]
    assert all("run.json" in p["text"] for p in named)


# ------------------------------------------------------------------------ push --

def test_push_problem_for_every_loud_state(tmp_path):
    """tr::push with refused: every stored push state that is not quiet is
    a problem; synced and team stay silent (finding WR-status-4)."""
    root = _mounted(tmp_path)
    from _repo import run_init
    from vsdd.state import runs as runs_store

    run_init(root, "init")
    record = runs_store.run_open(root, workflow="spec", cycle="c", session="s1")
    for state in ("refused", "missing", "partial", "rewritten"):
        runs_store.run_set(root, record["id"], push={"state": state, "error": "nope"})
        obj = status_report.status(root)
        assert any(p["code"] == "push_failed" and state in p["text"] for p in obj["problems"]), state
    for state in ("synced", "team", "off", "no_remote"):
        runs_store.run_set(root, record["id"], push={"state": state, "error": ""})
        obj = status_report.status(root)
        assert not any(p["code"] == "push_failed" for p in obj["problems"]), state


# ---------------------------------------------------------------------- limits --

def test_newest_push_orders_by_start_not_by_name(tmp_path):
    """Two runs in the same minute whose ids sort against their starts: the
    newest push is the one with the later ``start``, not the later directory
    name (finding WR-status-C1-4)."""
    root = _mounted(tmp_path)
    from _repo import run_init
    from vsdd.state import runs as runs_store
    from vsdd.state.store import write_record

    run_init(root, "init")
    template = runs_store.run_open(root, workflow="spec", cycle="c", session="s1")

    def stored(run_id: str, start: str, push: dict) -> None:
        record = dict(template)
        record["id"] = run_id
        record["start"] = start
        record["ended"] = start
        record["push"] = push
        path = runs_store.runs_dir(root) / run_id / "run.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        write_record(path, record, cap=12_000, schema="run-record")

    # the newer run's id sorts BEFORE the older run's id in name order
    stored("r-20261128-1000-aaa", "2026-11-28T10:00:50Z",
           {"state": "failed", "error": "the newer run's push"})
    stored("r-20261128-1000-bbb", "2026-11-28T10:00:10Z",
           {"state": "synced", "error": ""})
    obj = status_report.status(root)
    failed = [p for p in obj["problems"] if p["code"] == "push_failed"]
    assert len(failed) == 1, obj["problems"]
    assert "the newer run's push" in failed[0]["text"]


def test_render_never_drops_the_protected_lines():
    """D5 by hand at the seam: with the Next line last and the budget spent,
    the protected line above the fillers survives and they go — 'next' out
    of BRIEF_PROTECTED fails it (finding WR-status-10, B29)."""
    lines = [("position", f"filler {index}") for index in range(30)] + [
        ("next", "Next: /vsdd-factory:wave")
    ]
    text = status_report._render(lines)
    body = text.splitlines()
    assert body[-1] == "Next: /vsdd-factory:wave"
    assert len(body) <= status_report.BRIEF_LINES


def test_fit_worst_case_keeps_protected_lines_and_counters():
    """The D5 worst case: compact, three decisions and a count, running,
    driver on — the compact line, project, driver and Next lines survive,
    and _fit holds the object under its bound with truthful counters
    (finding WR-status-10, B31 and B29)."""
    obj = _obj(
        notes=[{"at": "t", "text": "n" * 500}, {"at": "t", "text": "m" * 500}],
        decisions=_many(12),
        problems=[
            {"code": "p", "text": "t" * 200, "fix": "f"} for _ in range(40)
        ],
        cycle=_cycle(wave={"id": "W-01", "stories": 30, "delivered": 0, "blocked": 0}),
        running={"run": "r", "workflow": "wave", "subject": "W-01",
                 "started": "2026-11-26T10:00:00Z", "session": "sess_1"},
        driver={"state": "on", "at": None, "session": "sess_1"},
    )
    obj["stories"] = [{"id": f"S-{i}", "position": "open"} for i in range(30)]
    obj["problems_more"] = 0
    text = status_report.render(obj, "sess_1", "compact")
    body = [line for line in text.splitlines() if line]
    assert body[0].startswith("Context was compacted.")
    joined = "\n".join(body)
    assert "vsdd-factory:" in joined
    assert any(line.startswith("Next:") for line in body)
    assert any(line.startswith("Running:") for line in body)
    status_report.fit(obj)
    size = len(json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    assert size <= status_report.OBJECT_BYTES
    dropped = obj["stories_more"] + obj["problems_more"] + obj["decisions_more"]
    if dropped:
        assert dropped == 30 - len(obj["stories"]) + 40 - len(obj["problems"]) + 12 - len(obj["decisions"])


# ------------------------------------------------------------------ tn/tf --

def test_note_round_trip_on_a_path_with_space_and_accent(tmp_path):
    """1.4 row 6: a project at ``pro j é`` takes notes and answers."""
    from .state_fixtures import open_cycle
    from vsdd.state import notes as notes_store

    root = _mounted(tmp_path, "pro j é")
    open_cycle(root)
    stored = notes_store.note_add(root, "the staging secret rides in PR 41",
                                  now="2026-11-26T10:00:00Z")
    assert stored["text"] == "the staging secret rides in PR 41"
    obj = status_report.status(root)
    assert obj["project"] == "pro j é"
    assert any("staging secret" in note["text"] for note in obj["notes"])
    text = status_report.briefing(root, "sess_1", "startup")
    assert "staging secret" in text


def test_the_push_line_through_a_real_checkpoint(tmp_path, monkeypatch):
    """tr::push (B37): the checkpoint's own push step stores the failed
    answer, and the briefing's push line follows (finding WR-status-10)."""
    from . import survey_plan_project as spp
    from .state_fixtures import CYCLE
    from .state_fixtures import approve_spec
    from vsdd.state import gate_evidence

    root = spp.make(tmp_path)
    (root / ".factory" / "specs" / "architecture").mkdir(parents=True, exist_ok=True)
    (root / ".factory" / "specs" / "architecture" / "toolchain.toml").write_text(
        '[commands]\ntest = "python -m pytest -q"\n'
        'test_report = "junit:report.xml"\n',
        encoding="utf-8",
    )
    approve_spec(root, CYCLE)
    from tests.unit._repo import set_keys

    set_keys(root, "commands", test="", test_report="")
    text = status_report.briefing(root, "sess_1", "startup")
    assert "the last state push" not in text

    def plan_gate(root_, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": True, "state": "ok", "error": "",
                "metrics": {"estimate": {"stories": 4, "waves": 2, "agents": 30}}}

    monkeypatch.setitem(gate_evidence._REGISTERED, "plan", plan_gate)
    key = spp.caller_key(root)
    _code, out, _err = spp.vsdd(root, "survey", "plan", "--json", key=key, tmp=tmp_path)
    data = json.loads(out)
    run_id = data["run_id"]
    spp.step_record(root, run_id, "schedule", workflow="plan", subject="")
    spp.step_record(root, run_id, "review", workflow="plan", subject="")
    from vsdd.state.cycles import closure_update

    closure_update(root, CYCLE, "plan", "",
                   lambda record: record.update({"waves": {"w1": []}}))

    import vsdd.state.commits as commits

    def failed_push(_root, *, budget=0.0, started=0.0):
        return {"ok": False, "pushed": False, "state": "failed", "remote": "",
                "branch": "", "head": "", "remote_head": "",
                "error": "the remote hung up", "authors": []}

    monkeypatch.setattr(commits, "push", failed_push)
    _code, out, _err = spp.vsdd(root, "checkpoint", "plan", "--run", run_id,
                                 "--json", key=spp.caller_key(root), tmp=tmp_path)
    data = json.loads(out)
    from vsdd.state import runs as runs_store

    record = runs_store.run_read(root, run_id)
    assert isinstance(record.get("push"), dict) and record["push"].get("state"), data
    text = status_report.briefing(root, "sess_1", "startup")
    assert "the last state push failed" in text
    assert "the remote hung up" in text


def test_push_row_survives_a_busy_store_through_a_real_checkpoint(tmp_path, monkeypatch):
    """A busy store while the push answer is stored: the row catches it, the
    release and answer steps still run, and the error names the push record
    (finding WR-status-14)."""
    from . import survey_plan_project as spp
    from .state_fixtures import CYCLE
    from .state_fixtures import approve_spec
    from vsdd.state import gate_evidence
    from vsdd.state.store import StoreBusy

    root = spp.make(tmp_path)
    (root / ".factory" / "specs" / "architecture").mkdir(parents=True, exist_ok=True)
    (root / ".factory" / "specs" / "architecture" / "toolchain.toml").write_text(
        '[commands]\ntest = "python -m pytest -q"\n'
        'test_report = "junit:report.xml"\n',
        encoding="utf-8",
    )
    approve_spec(root, CYCLE)
    from tests.unit._repo import set_keys

    set_keys(root, "commands", test="", test_report="")

    def plan_gate(root_, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": True, "state": "ok", "error": "",
                "metrics": {"estimate": {"stories": 4, "waves": 2, "agents": 30}}}

    monkeypatch.setitem(gate_evidence._REGISTERED, "plan", plan_gate)
    key = spp.caller_key(root)
    _code, out, _err = spp.vsdd(root, "survey", "plan", "--json", key=key, tmp=tmp_path)
    data = json.loads(out)
    run_id = data["run_id"]
    spp.step_record(root, run_id, "schedule", workflow="plan", subject="")
    spp.step_record(root, run_id, "review", workflow="plan", subject="")
    from vsdd.state.cycles import closure_update

    closure_update(root, CYCLE, "plan", "",
                   lambda record: record.update({"waves": {"w1": []}}))

    import vsdd.state.runs as runs_store

    real_run_set = runs_store.run_set

    def busy_run_set(project, run, **kwargs):
        if "push" in kwargs:
            raise StoreBusy("busy", "flush.lock is held")
        return real_run_set(project, run, **kwargs)

    monkeypatch.setattr(runs_store, "run_set", busy_run_set)
    _code, out, _err = spp.vsdd(root, "checkpoint", "plan", "--run", run_id,
                                 "--json", key=spp.caller_key(root), tmp=tmp_path)
    data = json.loads(out)
    # the answer was computed, and its error names the push record
    assert "the push answer was not stored in the run record" in data.get("error", ""), data
    assert "status" in data
    # the release step ran: no lock entry is left behind
    from vsdd.state import locks as locks_store
    from vsdd.state import runs as runs_store

    assert locks_store.lock_entries(root) == []
    record = runs_store.run_read(root, run_id)
    assert record is not None and "push" not in record
