"""Fix stories (plan gate-wave.md 3.4, D8, 5.1 m, 5.2): one story per fix
group, valid and admitted once, found again by its source, a refusal a line;
the command serves them with its own run (D1)."""

import sys
import time

import pytest

from tests.unit import gate_project, wave_project
from tests.unit.gate_project import STORY
from vsdd.gates import fixstories, gate_wave
from vsdd.state.artifacts import check_text, load_artifact

FAILING_TEST = '''import unittest


class TestBroken(unittest.TestCase):
    def test_breaks(self):
        self.fail("the wave must see this")
'''

GOOD = gate_project.BLADE_FIXED

SOURCE_KEY = "integration:tally/x.py:W-01/suite"


def _head(root) -> str:
    import subprocess

    done = subprocess.run(["git", "rev-parse", "develop"], cwd=root,
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def _failed_ns(tmp_path, *, name="proj"):
    """A project whose gate failed on two checks (build and suite); the
    story is criticality high, so the fix story carries it."""
    ns = wave_project.make(tmp_path, [STORY], name=name)
    story_file = next((ns.root / ".factory" / "stories").glob(f"*/{STORY}.md"))
    story_file.write_text(story_file.read_text().replace(
        "criticality: medium", "criticality: high"))
    wave_project.deliver(ns, STORY, {"tally/blade.py": GOOD, "tests/test_broken.py": FAILING_TEST})
    wave_project.set_keys(ns.root, "commands", build="false", lint="true",
                          test=f"{sys.executable} tools/junit_runner.py",
                          test_report="junit:build/junit.xml")
    return ns


def _measure(ns, tmp_path, *, run=None):
    """``gate wave`` through ``measure``: the worker measures in its own
    process; the command admits the fix units with the calling run (D1)."""
    import types

    schedule = types.ModuleType("vsdd.gates.schedule")
    schedule.wave_scenarios = lambda *a, **k: []
    schedule.move_stories = lambda *a, **k: "W-02"
    saved = sys.modules.get("vsdd.gates.schedule")
    sys.modules["vsdd.gates.schedule"] = schedule
    try:
        return gate_wave.measure(ns.root, ns.wave, run or ns.run)
    finally:
        if saved is not None:
            sys.modules["vsdd.gates.schedule"] = saved
        else:
            sys.modules.pop("vsdd.gates.schedule", None)


def test_failed_gate_units(tmp_path):
    ns = _failed_ns(tmp_path)
    output = _measure(ns, tmp_path)
    assert output["ok"] is True and output["passed"] is False
    units = output["fix_units"]
    assert len(units) == 1  # one fix group: both failing checks share it
    assert units[0]["kind"] == "fix" and units[0]["fixes"]
    assert any("commands.test failed" in one or "failed: " in one
               for one in output["failures"])


def test_group_one_story(tmp_path):
    """A failed build and suite give one story (D8: one per fix group); its
    acceptance criteria name each failing check's command."""
    ns = _failed_ns(tmp_path)
    output = _measure(ns, tmp_path)
    units = output["fix_units"]
    assert len(units) == 1
    keys = units[0]["fixes"]
    assert any("/build" in key for key in keys) and any("/suite" in key for key in keys)
    files = sorted((ns.root / ".factory" / "stories" / "E-0").glob("*.md"))
    assert len(files) == 1
    text = files[0].read_text()
    assert "`commands.build` passes on the integration head" in text
    assert "`commands.test` passes on the integration head" in text
    assert "### AC-3" in text  # a last one for a regression test


def test_story_valid(tmp_path):
    ns = _failed_ns(tmp_path)
    output = _measure(ns, tmp_path)
    assert output["fix_units"], output["failures"]
    from vsdd.config import load

    config = load(ns.root / ".factory" / "factory.toml")
    files = sorted((ns.root / ".factory" / "stories" / "E-0").glob("*.md"))
    for path in files:
        text = path.read_text()
        problems = check_text(
            path.relative_to(ns.root), text, config=config, references=ns.root)
        assert not [one for one in problems if one.severity == "error"], \
            [str(one.detail) for one in problems]
        unit = load_artifact(ns.root, path.stem)
        meta = unit.frontmatter
        assert str(meta.get("status")) == "draft"
        assert str(meta.get("kind")) == "fix"
        assert str(meta.get("priority")) == "P0"
        assert str(meta.get("criticality")) in ("critical", "high")
        assert str(meta.get("source", "")).startswith(("integration:", "build:", "suite:"))
        assert meta.get("contracts") == []
        assert 'title: "' in text
        assert text.count("### AC-") == 3  # build, suite and a regression test
        assert "passes on the integration head" in text


def test_reuse_by_source(tmp_path):
    ns = _failed_ns(tmp_path)
    groups = {"suite": [{"key": SOURCE_KEY}]}
    units1, lines1 = fixstories.fix_units(ns.root, cycle=ns.cycle, run=ns.run,
                                          origin=ns.wave, groups=groups, criticality="high")
    assert not lines1 and len(units1) == 1
    units2, lines2 = fixstories.fix_units(ns.root, cycle=ns.cycle, run=ns.run,
                                          origin=ns.wave, groups=groups, criticality="high")
    assert not lines2
    assert [one["id"] for one in units2] == [one["id"] for one in units1]
    files = sorted((ns.root / ".factory" / "stories" / "E-0").glob("*.md"))
    assert len(files) == 1  # not written twice


def test_other_cycle_source_new(tmp_path):
    """3.4: an undelivered story OF THE CYCLE with the source is served
    again; an earlier cycle's draft with the same source is never reused,
    because wave ids repeat per cycle."""
    ns = _failed_ns(tmp_path)
    old = ns.root / ".factory" / "stories" / "E-0" / "S-0.07.md"
    old.parent.mkdir(parents=True, exist_ok=True)
    old.write_text(
        "---\n"
        "id: S-0.07\n"
        'title: "Fix from the earlier cycle"\n'
        "status: draft\n"
        "cycle: c-0\n"
        "kind: fix\n"
        "priority: P0\n"
        "criticality: high\n"
        "contracts: []\n"
        f'source: "{SOURCE_KEY}"\n'
        "---\n",
        encoding="utf-8",
    )
    groups = {"suite": [{"key": SOURCE_KEY}]}
    units, lines = fixstories.fix_units(ns.root, cycle=ns.cycle, run=ns.run,
                                        origin=ns.wave, groups=groups, criticality="high")
    assert not lines
    assert len(units) == 1
    assert units[0]["id"] != "S-0.07"  # the earlier cycle's draft is not it
    files = sorted((ns.root / ".factory" / "stories" / "E-0").glob("*.md"))
    assert len(files) == 2  # the earlier cycle's draft and the new story


def test_delivered_source_new(tmp_path):
    ns = _failed_ns(tmp_path)
    groups = {"suite": [{"key": SOURCE_KEY}]}
    units1, _lines = fixstories.fix_units(ns.root, cycle=ns.cycle, run=ns.run,
                                          origin=ns.wave, groups=groups, criticality="high")
    wave_project.deliver(ns, units1[0]["id"], {"tally/fix.py": "x = 1\n"}, message="the fix")
    units2, lines2 = fixstories.fix_units(ns.root, cycle=ns.cycle, run=ns.run,
                                          origin=ns.wave, groups=groups, criticality="high")
    assert not lines2
    assert units2[0]["id"] != units1[0]["id"]  # the delivered source mints anew


def test_admit_refused_is_a_line(tmp_path):
    ns = _failed_ns(tmp_path)
    groups = {
        "suite": [{"key": "integration:a.py:W-01/suite"}],
        "build": [{"key": "integration:b.py:W-01/build"}],
    }
    units, lines = fixstories.fix_units(ns.root, cycle=ns.cycle, run="r-not-a-run",
                                        origin=ns.wave, groups=groups, criticality="high")
    assert units == []
    assert len(lines) == 2
    assert all("cannot be served" in one for one in lines)


def test_no_overwrite(tmp_path, monkeypatch):
    ns = _failed_ns(tmp_path)
    from vsdd.state import artifacts

    real = artifacts.next_id

    def occupied(tree, kind, group=""):
        ident = real(tree, kind, group)
        _kind, rel = artifacts.path_for(ident)
        path = ns.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("---\nid: x\n---\n")  # the minted path exists
        return ident

    monkeypatch.setattr(artifacts, "next_id", occupied)
    groups = {"suite": [{"key": "integration:a.py:W-01/suite"}]}
    units, lines = fixstories.fix_units(ns.root, cycle=ns.cycle, run=ns.run,
                                        origin=ns.wave, groups=groups, criticality="high")
    assert units == []
    assert lines and "exists already" in lines[0]


def test_kill_before_admit(tmp_path, monkeypatch):
    """A draft with the source, never admitted, is found by source and
    admitted by the next call (5.2)."""
    ns = _failed_ns(tmp_path)
    from vsdd.state import admission

    calls = {"n": 0}
    real_admit = admission.admit

    def flaky(root, *, cycle, story, run, admitted_by):
        calls["n"] += 1
        if calls["n"] == 1:
            raise KeyboardInterrupt  # the worker dies after the file, before admit
        return real_admit(root, cycle=cycle, story=story, run=run, admitted_by=admitted_by)

    monkeypatch.setattr(admission, "admit", flaky)
    groups = {"suite": [{"key": "integration:a.py:W-01/suite"}]}
    with pytest.raises(KeyboardInterrupt):
        fixstories.fix_units(ns.root, cycle=ns.cycle, run=ns.run,
                             origin=ns.wave, groups=groups, criticality="high")
    monkeypatch.setattr(admission, "admit", real_admit)
    units, lines = fixstories.fix_units(ns.root, cycle=ns.cycle, run=ns.run,
                                        origin=ns.wave, groups=groups, criticality="high")
    assert not lines
    assert len(units) == 1  # found by source, admitted once
    files = sorted((ns.root / ".factory" / "stories" / "E-0").glob("*.md"))
    assert len(files) == 1


def test_mint_under_lock_distinct_ids(tmp_path):
    """5.2: the id and the file are minted and written under one lock —
    concurrent calls mint different ids and every file is complete."""
    import threading

    ns = _failed_ns(tmp_path)
    answers: list = []
    barrier = threading.Barrier(2, timeout=30)

    def worker(number):
        barrier.wait()
        units, lines = fixstories.fix_units(
            ns.root, cycle=ns.cycle, run=ns.run, origin=ns.wave,
            groups={f"group-{number}": [{"key": f"integration:{number}.py:W-01/{number}"}]},
            criticality="high")
        answers.append((units, lines))

    threads = [threading.Thread(target=worker, args=(number,)) for number in range(2)]
    for one in threads:
        one.start()
    for one in threads:
        one.join(60)
    assert not answers or all(not lines for _units, lines in answers), answers
    ids = sorted(unit["id"] for units, _lines in answers for unit in units)
    assert len(ids) == 2 and len(set(ids)) == 2, ids
    from vsdd.config import load

    config = load(ns.root / ".factory" / "factory.toml")
    for ident in ids:
        path = next((ns.root / ".factory" / "stories").glob(f"*/{ident}.md"))
        unit = load_artifact(ns.root, ident)  # each minted story loads
        assert str(unit.frontmatter.get("kind")) == "fix"
        problems = check_text(
            path.relative_to(ns.root), path.read_text(), config=config, references=ns.root)
        assert not [one for one in problems if one.severity == "error"], \
            [one.detail for one in problems]


def test_served_to_another_run(tmp_path):
    """D1, PL4-16: a result made for run A is not served to run B — the
    second measure attaches again, and the round carries run B."""
    ns = _failed_ns(tmp_path)
    import types

    schedule = types.ModuleType("vsdd.gates.schedule")
    schedule.wave_scenarios = lambda *a, **k: []
    schedule.move_stories = lambda *a, **k: "W-02"
    saved = sys.modules.get("vsdd.gates.schedule")
    sys.modules["vsdd.gates.schedule"] = schedule
    try:
        first = gate_wave.measure(ns.root, ns.wave, ns.run)
        assert first["passed"] is False, first.get("failures")
        assert first["metrics"]["round"] == 1
        from vsdd.state.runs import run_open

        second_run = run_open(ns.root, workflow="wave", cycle=ns.cycle, session="the tester")
        second = gate_wave.measure(ns.root, ns.wave, second_run["id"])
        deadline = time.monotonic() + 120
        while second.get("state") == "pending" and time.monotonic() < deadline:
            time.sleep(2)
            second = gate_wave.measure(ns.root, ns.wave, second_run["id"])
        assert second["passed"] is False, second.get("failures")
        assert second["metrics"]["round"] == 1  # run B's own first round
    finally:
        if saved is not None:
            sys.modules["vsdd.gates.schedule"] = saved
        else:
            sys.modules.pop("vsdd.gates.schedule", None)
    from vsdd.state.cycles import closure_read

    closure = closure_read(ns.root, ns.cycle, "wave", ns.wave)
    runs = sorted(entry.get("run") for entry in closure["stages"].values())
    assert runs == sorted([ns.run, second_run["id"]]), runs
    rounds = sorted(entry.get("round") for entry in closure["stages"].values())
    assert rounds == [1, 1]


def test_served_done_but_uncollected(tmp_path):
    """WR-gate-wave-6: the own-run rule at the case it guards. Run A's
    result sits done but uncollected when run B measures: B's first attach
    is served A's result, the second attach starts B's own job, and the
    round carries run B — not run A's result."""
    import json as _json

    from vsdd.gates.jobs import job_key
    from vsdd.state.runs import run_open

    ns = _failed_ns(tmp_path)
    import types

    schedule = types.ModuleType("vsdd.gates.schedule")
    schedule.wave_scenarios = lambda *a, **k: []
    schedule.move_stories = lambda *a, **k: "W-02"
    saved = sys.modules.get("vsdd.gates.schedule")
    sys.modules["vsdd.gates.schedule"] = schedule
    try:
        first = gate_wave.measure(ns.root, ns.wave, ns.run, wait=0)
        assert first.get("state") == "pending", first
        key = job_key(gate_wave.COMMAND_WORDS, ns.wave, _head(ns.root))
        record_path = ns.root / ".factory" / "local" / "jobs" / f"{key}.json"
        deadline = time.monotonic() + 180
        record: dict = {}
        while time.monotonic() < deadline:
            try:
                record = _json.loads(record_path.read_text())
            except (OSError, ValueError):
                record = {}
            if record.get("state") == "done":
                break
            time.sleep(2)
        assert record.get("state") == "done", record
        assert not record.get("collected"), record  # done, never collected
        second_run = run_open(ns.root, workflow="wave", cycle=ns.cycle, session="the tester")
        second = gate_wave.measure(ns.root, ns.wave, second_run["id"])
        assert second.get("passed") is False, second.get("failures")
        assert second["metrics"]["round"] == 1  # run B's own first round
    finally:
        if saved is not None:
            sys.modules["vsdd.gates.schedule"] = saved
        else:
            sys.modules.pop("vsdd.gates.schedule", None)
    from vsdd.state.cycles import closure_read

    closure = closure_read(ns.root, ns.cycle, "wave", ns.wave)
    runs = sorted(entry.get("run") for entry in closure["stages"].values())
    assert runs == sorted([ns.run, second_run["id"]]), runs
    rounds = sorted(entry.get("round") for entry in closure["stages"].values())
    assert rounds == [1, 1]


def test_write_refused_is_a_line(tmp_path, monkeypatch):
    """WR-gate-wave-C1-1: 3.4's four error classes, from the lookup, the
    write and the admission, are lines — never a crash out of ``fix_units``
    — and the groups a refusal does not touch are still served."""
    from vsdd.state import artifacts
    from vsdd.state.store import StoreBusy

    ns = _failed_ns(tmp_path)
    groups = {
        "suite": [{"key": "integration:a.py:W-01/suite"}],
        "build": [{"key": "integration:b.py:W-01/build"}],
    }
    # a full group: next_id refuses for the first call only, so the other
    # group is served while this one is a line
    real_next_id = artifacts.next_id
    calls = {"n": 0}

    def full_group(tree, kind, group=""):
        calls["n"] += 1
        if calls["n"] == 1:
            raise artifacts.ArtifactError("the group is full")
        return real_next_id(tree, kind, group)

    monkeypatch.setattr(artifacts, "next_id", full_group)
    units, lines = fixstories.fix_units(ns.root, cycle=ns.cycle, run=ns.run,
                                        origin=ns.wave, groups=groups,
                                        criticality="high")
    assert len(lines) == 1 and calls["n"] == 2  # the first call refused
    assert "the fix story for build cannot be served" in lines[0]
    assert "the group is full" in lines[0]
    assert len(units) == 1 and units[0]["id"]
    monkeypatch.undo()
    # a busy store lock during the write is a line too: a fresh group, so
    # the earlier phase's story (served again by source) stays out of it
    def busy(root, *args, **kwargs):
        raise StoreBusy("busy", "the lock is held elsewhere")

    monkeypatch.setattr(fixstories, "locked", busy)
    fresh = {"hooks": [{"key": "integration:h.py:W-01/hooks"}]}
    units, lines = fixstories.fix_units(ns.root, cycle=ns.cycle, run=ns.run,
                                        origin=ns.wave, groups=fresh,
                                        criticality="high")
    assert units == []
    assert len(lines) == 1
    assert "cannot be served" in lines[0]
    assert "the lock is held elsewhere" in lines[0]


def test_long_path_group_carried(tmp_path):
    """WR-gate-wave-C1-5: a finding key over 200 characters is cut, so the
    check name cannot be read from the key's tail. The worker carries the
    check out of the measurement, and the fix group is served anyway."""
    deep = "d" * 180
    failing = f"tests/{deep}/test_broken.py"
    ns = wave_project.make(tmp_path, [STORY], name="deep")
    wave_project.deliver(ns, STORY, {"tally/blade.py": GOOD, failing: FAILING_TEST,
                                     f"tests/{deep}/__init__.py": ""})
    wave_project.set_keys(ns.root, "commands", build="true", lint="true",
                          test=f"{sys.executable} tools/junit_runner.py",
                          test_report="junit:build/junit.xml")
    output = _measure(ns, tmp_path)
    assert output["ok"] is True and output["passed"] is False, output.get("failures")
    assert output["findings"], output["failures"]
    key = output["findings"][0]["key"]
    assert "~" in key and len(key) == 200, key  # the key really is cut
    units = output["fix_units"]
    assert len(units) == 1, output["fix_units"]  # the group was found anyway
    assert key in units[0]["fixes"]
