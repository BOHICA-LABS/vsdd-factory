"""The status section ``flags`` (plan widen/wave-3/flags-plan.md 7, s1,
s2): the briefing, the report, the key at the maxima of ``FLAGS_BYTES``,
the key variable named and never printed."""

from __future__ import annotations

import json

from tests.unit import flags_plan_project as fp
from vsdd.state import status_flags as SF


def test_s1_silent_when_off(tmp_path):
    """Silent when off with no fill; the section verb's one key."""
    root = fp.project(tmp_path, flags=False)
    collected = SF.collect(root, {})
    assert collected == {"flags": None}
    assert SF.problems(root, collected) == []
    assert SF.brief(collected, "s") == []


def test_s1_states_and_brief(tmp_path):
    """1.4 row 7: requested; on with overrides and an exempt story; the
    briefing's lines in slot ``problems``, three at most, cut at 160."""
    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    from tests.unit._repo import set_keys

    # requested: the person's enabled stands, no approved proposal yet
    set_keys(root, "flags", enabled=True, require="all")
    collected = SF.collect(root, {})
    assert collected["flags"] is not None
    assert collected["flags"]["state"] == "requested"
    problems = SF.problems(root, collected)
    assert any(one["code"] == "flags_requested" for one in problems)
    fp.approve(root, flags="named")
    from vsdd.flags import fill as FL

    FL.fill(root)
    fp.write_story(root, "S-1.01", fp.flagged_story(
        "S-1.01", criticality="critical", flag_exempt="small"))
    collected = SF.collect(root, {})
    key = collected["flags"]
    assert key["state"] == "on"
    assert key["stories"] and key["stories"][0]["departs"] == "exempt"
    lines = SF.brief(collected, "s")
    assert lines and all(slot == "problems" for slot, _ in lines)
    assert all(len(line) <= 160 for _, line in lines)
    report = SF.report(collected)
    assert any("on" in one for one in report)


def test_s2_key_env_variable_named_never_printed(tmp_path, monkeypatch):
    """A variable of ``key_env`` set and not empty is named, its value
    nowhere; empty and unset are not named."""
    monkeypatch.setenv("MY_FLAG_SECRET", "sekret-value")
    root = fp.project(tmp_path)
    fp.proposal(root, key_env=["MY_FLAG_SECRET", "EMPTY_VAR", "UNSET_VAR"])
    fp.decision_record(root)
    fp.approve(root, flags="named")
    from vsdd.flags import fill as FL

    FL.fill(root)
    monkeypatch.setenv("EMPTY_VAR", "")
    collected = SF.collect(root, {})
    assert collected["flags"]["key_env_set"] == ["MY_FLAG_SECRET"]
    problems = SF.problems(root, collected)
    named = [one for one in problems if one["code"] == "flag_key_in_session"]
    assert len(named) == 1 and "MY_FLAG_SECRET" in named[0]["text"]
    assert "sekret-value" not in json.dumps(collected)
    assert "sekret-value" not in json.dumps(problems)


def test_s2_bytes_budget_at_the_maxima(tmp_path):
    """20 and 21 stories: the 21st is ``stories_more``; the key's compact
    JSON stands under ``FLAGS_BYTES`` with the lists at their maxima."""
    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    key = {"state": "on", "require": "all", "decision": "ADR-010",
           "overrides": [], "key_env_set": [],
           "stories": [{"story": f"S-{n}.01", "departs": "exempt",
                        "flag": "", "reason": "r" * 80}
                       for n in range(1, 22)],
           "fill": None}
    fitted = SF._fit(dict(key, stories=[dict(one) for one in key["stories"]]))
    assert len(fitted["stories"]) < 21
    assert fitted.get("stories_more", 0) == 21 - len(fitted["stories"])
    size = len(json.dumps(fitted, separators=(",", ":"), ensure_ascii=False)
               .encode("utf-8"))
    assert size <= SF.FLAGS_BYTES, size
    # the builder cuts each reason at the section's own 80-character
    # constant ('the no cut' break raises it: finding WR-flags-plan-13)
    assert SF._REASON_CHARS == 80


def test_s2_fill_refused_is_a_problem(tmp_path):
    """A refused fill in the memory is the problem ``flags_fill_refused``,
    M5's remedy when the error is M5's."""
    root = fp.project(tmp_path)
    mem_path = root / ".factory" / "local" / "flags.json"
    mem_path.parent.mkdir(parents=True, exist_ok=True)
    mem_path.write_text(json.dumps({
        "schema": 1, "head": "", "patterns": "", "disagree": [],
        "refused": {"at": "2026-12-01T00:00:00Z",
                    "error": "[flags.approved] is not a table of its own"},
    }), encoding="utf-8")
    problems = SF.problems(root, {})
    rows = [one for one in problems if one["code"] == "flags_fill_refused"]
    assert rows and "remove the approved lines" in rows[0]["fix"]


def test_s1_fill_announce_at_23_and_25_hours(tmp_path):
    """D14: the fill's announcement shows for a day — at 23 hours it is
    the key's ``fill``, at 25 hours the key is null while flags are off
    (finding WR-flags-plan-13)."""
    root = fp.project(tmp_path, flags=False)
    mem_path = root / ".factory" / "local" / "flags.json"
    mem_path.parent.mkdir(parents=True, exist_ok=True)
    import datetime as dt

    def stamp(at):
        mem_path.write_text(json.dumps({
            "schema": 1, "head": "", "patterns": "", "disagree": [],
            "announce": {"at": at, "approved": ["decision"],
                         "recorded": ["wizard"], "recorded_more": 0},
        }), encoding="utf-8")

    now = dt.datetime.now(dt.timezone.utc)
    stamp((now - dt.timedelta(hours=23)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    collected = SF.collect(root, {})
    assert collected["flags"]["fill"] is not None
    assert SF.brief(collected, "s")
    stamp((now - dt.timedelta(hours=25)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    assert SF.collect(root, {}) == {"flags": None}


def test_s1_session_briefing_carries_the_flags_line(tmp_path):
    """1.4 row 7 through the session-briefing row: a flags-on project's
    briefing names the flag state in the problems slot."""
    from tests.hooks import runner_helpers as helpers
    from tests.hooks.runner_helpers import payload, run_hook

    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    from vsdd.flags import fill as FL

    FL.fill(root)
    code, out, err = run_hook(
        payload("SessionStart/startup.json"), "brief",
        env={"VSDD_FACTORY_ROOT": str(root),
             "VSDD_EVENTS_DIR": str(root / ".factory" / "local" / "events"),
             "HOME": helpers.HOME if hasattr(helpers, "HOME") else str(tmp_path)},
    )
    assert code == 0, err
    rendered = json.loads(out)
    text = json.dumps(rendered)
    assert "Flags" in text, text[:2000]


def test_s2_invalid_configuration_and_corrupt_memory(tmp_path):
    """5.1's status row: an invalid factory.toml is no flags key and no
    problems; a corrupt memory carries no fill (finding WR-flags-plan-13)."""
    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    from vsdd.flags import fill as FL

    FL.fill(root)
    ft = root / ".factory" / "factory.toml"
    good = ft.read_text(encoding="utf-8")
    ft.write_text(good + "\n[flags]\nrequire = \"sometimes\"\n", encoding="utf-8")
    collected = SF.collect(root, {})
    assert collected["flags"] is None
    assert SF.problems(root, collected) == []
    # a corrupt memory is no fill
    ft.write_text(good, encoding="utf-8")
    mem_path = root / ".factory" / "local" / "flags.json"
    mem_path.write_text("{not json", encoding="utf-8")
    collected = SF.collect(root, {})
    key = collected["flags"]
    assert key is not None and key["fill"] is None


def test_s2_unreadable_story_left_out(tmp_path):
    """5.1's status row: a story file that does not parse is left out of
    the departures, never a broken key (finding WR-flags-plan-13)."""
    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    from tests.unit._repo import set_keys

    # flags.require all: the critical feature story departs as exempt
    set_keys(root, "flags", require="all")
    from vsdd.flags import fill as FL

    FL.fill(root)
    fp.write_story(root, "S-7.01", fp.flagged_story(
        "S-7.01", criticality="critical", flag_exempt="small"))
    collected = SF.collect(root, {})
    ids = [one["story"] for one in collected["flags"]["stories"]]
    assert "S-7.01" in ids
    from tests.unit.state_fixtures import spec_file

    spec_file(root, ".factory/stories/E-7/S-7.01.md", "---\nno close here\n")
    collected = SF.collect(root, {})
    ids = [one["story"] for one in (collected["flags"] or {}).get("stories", [])]
    assert "S-7.01" not in ids


def test_s2_departures_fault_is_the_unreadable_problem(tmp_path, monkeypatch):
    """A store fault reading the departures is the status's unreadable
    problem (finding WR-flags-plan-19): ``departures`` lets the fault rise
    and ``problems`` names it in ``status_report``'s ``_unreadable`` form;
    it is never a quiet ``[]``."""
    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    from tests.unit._repo import set_keys

    set_keys(root, "flags", enabled=True)
    from vsdd.flags import fill as FL

    FL.fill(root)
    from vsdd.flags import plan_checks as PC
    from vsdd.state.store import StoreError

    def faulty(*a, **k):
        raise StoreError("the cycle record is unreadable")

    monkeypatch.setattr(PC, "_load", faulty)
    collected = SF.collect(root, {})
    assert collected["flags"] is not None
    assert collected["flags"]["stories"] == []
    problems = SF.problems(root, collected)
    assert any(one["code"] == "unreadable"
               and "the cycle record is unreadable" in one["text"]
               for one in problems), problems
