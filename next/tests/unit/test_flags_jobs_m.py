"""The removal condition, `on` and the fixability of F-REMOVE (plan 3.3,
D6, D7, D8; tests m::*). The `PC.remove_when` and `PC.required_empty`
promises of flags-plan stand in as one fixture module until that unit is
on the tree; the tests through the real names skip until then."""

import json

import pytest

from tests.unit import flags_jobs_project as F
from vsdd.flags import tree_checks as TC

# the unit's one fixture module, registered as a plugin, never imported by hand
# (WR-flags-jobs-15)
pytest_plugins = ["tests.unit.flags_jobs_project"]

KEY = "checkout_v2"


def _plan_checks_absent() -> bool:
    try:
        import vsdd.flags.plan_checks  # noqa: F401
    except ImportError:
        return True
    return False


def test_when_examples(tmp_path, pc_standin):
    """m::when_examples — D6 by hand: the day before, the day, after; a
    story's cycle open, then closed by `cycle_close` with a version."""
    for day, expected in (("2026-01-01", "not-on"), ("2099-01-01", "waiting")):
        t = F.tree(tmp_path / f"d{day}", records={
            KEY: {"story": "S-9.01", "remove_when": f"date:{day}"}},
            stories=["S-9.01"])
        rows = {r["key"]: r for r in TC.removal(t.root, t.scope.config, t.scope.tree)}
        assert rows[KEY]["state"] == expected, (day, rows)
    # the day itself: met
    t = F.tree(tmp_path / "day", records={
        KEY: {"story": "S-9.01", "remove_when": "date:2026-01-15"}},
        stories=["S-9.01"])
    rows = {r["key"]: r for r in TC.removal(t.root, t.scope.config, t.scope.tree,
                                            today="2026-01-15")}
    assert rows[KEY]["met"] is True
    # met and on (the enable story released — its cycle closed with a
    # version — and the entry now serves a value that differs from the
    # record's default): due
    _enable(t.root, KEY)
    t.commit({"defs/flags.toml": 'checkout_v2 = "true"\n'})
    rows = {r["key"]: r for r in TC.removal(t.root, t.scope.config, t.scope.tree,
                                            today="2026-01-15")}
    assert rows[KEY]["state"] == "due", rows[KEY]


def test_after_story(tmp_path, pc_standin):
    """m::when_examples, the `after:` form through the gate sweep's row
    (WR-flags-jobs-1): a story id is chosen by the grammar, an open cycle
    answers not met, a cycle closed with a version answers met."""
    t = F.tree(tmp_path, gate="sweep",
               files={"src/after.py": 'value = enabled("after_flag")\n'},
               records={KEY: {"story": "S-9.01"}, F.LEGACY_KEY: {"story": "S-9.01"},
                        "after_flag": {"story": "S-9.01",
                                       "remove_when": "after:S-9.01"}},
               stories=["S-9.01"])
    rows = {r["key"]: r for r in TC.removal(t.root, t.scope.config, t.scope.tree)}
    assert rows["after_flag"]["met"] is False
    # through the row: the sweep passes, the id reads, no cannot-measure
    outcome = TC.measure(t.scope)
    assert outcome.failures == [], outcome.failures
    # the cycle closes with a version: the story is released, the condition
    # met, and the flag — never enabled — is not-on, a traceability finding
    F.close_cycle(t.root, "c-1")
    rows = {r["key"]: r for r in TC.removal(t.root, t.scope.config, t.scope.tree)}
    assert rows["after_flag"]["met"] is True
    assert rows["after_flag"]["state"] == "not-on"
    outcome = TC.measure(t.scope)
    made = [f for f in outcome.findings
            if f["spec_ref"] == "remove-not-on" and "after_flag" in f["observed"]]
    assert made, (outcome.findings, outcome.failures)
    assert outcome.failures == [], outcome.failures


def test_after_epic(tmp_path, pc_standin):
    """m::released and m::when_examples, the epic form (WR-flags-jobs-1):
    the epic's stories are the catalogue's story files in the epic's
    directory; one of two released: not met; both: met; one dropped: met by
    the other; all dropped: not met."""
    # one of two released: not met
    t = F.tree(tmp_path / "half", records={
        "epic_flag": {"story": "S-9.01", "remove_when": "after:E-9"}},
        stories=["S-9.01"])
    _plant_story(t.root, "S-9.02")
    rows = {r["key"]: r for r in TC.removal(t.root, t.scope.config, t.scope.tree)}
    assert rows["epic_flag"]["met"] is False
    # both released: met
    t2 = F.tree(tmp_path / "both", records={
        "epic_flag": {"story": "S-9.01", "remove_when": "after:E-9"}},
        stories=["S-9.01"])
    _plant_story(t2.root, "S-9.02")
    F.deliver(t2.root, "S-9.02")
    F.close_cycle(t2.root, "c-1")
    rows = {r["key"]: r for r in TC.removal(t2.root, t2.scope.config, t2.scope.tree)}
    assert rows["epic_flag"]["met"] is True
    # one dropped: met by the other (S-9.01 released; S-9.02 is dropped)
    t3 = F.tree(tmp_path / "dropped-one", records={
        "epic_flag": {"story": "S-9.01", "remove_when": "after:E-9"}},
        stories=["S-9.01"])
    _plant_story(t3.root, "S-9.02", status="dropped")
    F.close_cycle(t3.root, "c-1")
    rows = {r["key"]: r for r in TC.removal(t3.root, t3.scope.config, t3.scope.tree)}
    assert rows["epic_flag"]["met"] is True
    # all dropped (delivered, then marked dropped): not met
    t4 = F.tree(tmp_path / "dropped-all", records={
        "epic_flag": {"story": "S-9.01", "remove_when": "after:E-9"}},
        stories=["S-9.01"])
    _plant_story(t4.root, "S-9.02", status="dropped")
    _mark_dropped(t4.root, "S-9.01")
    rows = {r["key"]: r for r in TC.removal(t4.root, t4.scope.config, t4.scope.tree)}
    assert rows["epic_flag"]["met"] is False


def test_released(tmp_path):
    """m::released — `story_released` (D6): a story's cycle open, then
    closed by cycle_close with a version; delivered into a cycle then
    dropped and closed: not released."""
    t = F.tree(tmp_path, records={}, stories=["S-9.01"])
    assert TC.story_released(t.root, "S-9.01") is False
    from vsdd.state.cycles import cycle_close, cycle_read

    record = cycle_read(t.root, "c-1")
    assert record is not None
    cycle_close(t.root, "c-1", version="1.2.0")
    assert TC.story_released(t.root, "S-9.01") is True
    # a closure that does not parse, in a cycle that is not dropped: the
    # corruption raises, it never silences the release (WR-flags-jobs-8)
    from vsdd.state.cycles import closure_path
    from vsdd.state.store import StoreCorrupt

    closure = closure_path(t.root, "c-1", "story", "S-9.01")
    body = closure.read_text(encoding="utf-8")
    closure.write_text("{ not a record", encoding="utf-8")
    try:
        with pytest.raises(StoreCorrupt):
            TC.story_released(t.root, "S-9.01")
    finally:
        closure.write_text(body, encoding="utf-8")
    # a dropped cycle closes with no version (D39) and releases nothing:
    # the record holds closed and an empty version
    t2 = F.tree(tmp_path / "dropped", records={}, stories=["S-9.01"])
    from vsdd.state.cycles import cycle_read, cycle_write

    record = cycle_read(t2.root, "c-1")
    record["closed"] = record["opened"]
    record["version"] = ""
    cycle_write(t2.root, record)
    assert TC.story_released(t2.root, "S-9.01") is False


def test_due_examples(tmp_path, pc_standin):
    """m::due_examples — the states a row answers: not-on; waiting; a
    permanent flag: not listed; `lifetime: unknown`; a planned record: no
    row at all (WR-flags-jobs-10)."""
    records = {
        "due_flag": {"story": "S-9.01", "remove_when": "date:2026-01-01",
                     "default": "false"},
        "held_flag": {"story": "S-9.01", "remove_when": "date:2099-01-01"},
        "perm_flag": {"story": "S-9.01", "lifetime": "permanent"},
        "unknown_flag": {"story": "S-9.01", "lifetime": "unknown"},
        "waiting_flag": {"story": "S-9.01", "remove_when": "date:2099-01-01"},
    }
    t = F.tree(tmp_path, records=records, stories=["S-9.01"])
    # a permanent record of a type the removal never rows: the lifetime is
    # judged first, so it is not listed as lifetime-unknown (WR-flags-jobs-10)
    F.write_record(t.root, "perm_string_flag", story="S-9.01", type="string",
                   lifetime="permanent")
    rows = {r["key"]: r for r in TC.removal(t.root, t.scope.config, t.scope.tree,
                                            today="2026-06-01")}
    assert rows["due_flag"]["state"] == "not-on"  # met, and no enable story
    assert rows["due_flag"]["met"] is True and rows["due_flag"]["on"] is False
    assert rows["held_flag"]["state"] == "waiting"
    assert "perm_flag" not in rows, rows
    assert "perm_string_flag" not in rows, rows
    assert rows["unknown_flag"]["state"] == "unknown"
    # a planned record (its owner story undelivered) takes no row at all
    F.write_record(t.root, "planned_flag", story="S-8.99")
    t.commit({"src/another.py": "x = 1\n"})
    rows = {r["key"]: r for r in TC.removal(t.root, t.scope.config, t.scope.tree,
                                            today="2026-06-01")}
    assert "planned_flag" not in rows, rows


def test_held_until(tmp_path, pc_standin):
    """m::ready, the `until` of a rejected removal (WR-flags-jobs-13): an
    `until` of tomorrow holds; one of yesterday does not; a compact
    `20261201` and a non-day are 5.1's fourth row, naming the key and the
    text — through the reader as a `FlagsUnmeasured`."""
    t = F.tree(tmp_path, records={
        "due_flag": {"story": "S-9.01", "remove_when": "date:2026-01-01"}},
        stories=["S-9.01"])
    _enable(t.root, "due_flag")
    _reject_removal(t.root, "due_flag", "2099-01-01")
    rows = {r["key"]: r for r in TC.removal(t.root, t.scope.config, t.scope.tree,
                                            today="2026-06-01")}
    assert rows["due_flag"]["state"] == "held", rows["due_flag"]
    # yesterday's `until` does not hold
    t2 = F.tree(tmp_path / "past", records={
        "due_flag": {"story": "S-9.01", "remove_when": "date:2026-01-01"}},
        stories=["S-9.01"])
    _enable(t2.root, "due_flag")
    _reject_removal(t2.root, "due_flag", "2026-01-02")
    rows = {r["key"]: r for r in TC.removal(t2.root, t2.scope.config, t2.scope.tree,
                                            today="2026-06-01")}
    assert rows["due_flag"]["state"] == "due", rows["due_flag"]
    # a compact day, and a day that is no day: the fourth row of 5.1
    from vsdd.flags.story_checks import FlagsUnmeasured

    for index, bad in enumerate(("20261201", "2026-13-40")):
        t3 = F.tree(tmp_path / f"bad{index}", records={
            "due_flag": {"story": "S-9.01", "remove_when": "date:2026-01-01"}},
            stories=["S-9.01"])
        _enable(t3.root, "due_flag")
        _reject_removal(t3.root, "due_flag", bad)
        with pytest.raises(FlagsUnmeasured) as excinfo:
            TC.removal(t3.root, t3.scope.config, t3.scope.tree, today="2026-06-01")
        assert "due_flag" in str(excinfo.value) and bad in str(excinfo.value)


def _reject_removal(root, key: str, until: str, cycle: str = "c-1") -> None:
    """One rejected ``merge.flag-<key>`` decision whose record carries the
    ``until`` day (the record's third clause): rejected through the
    settle's own door with the ``until`` value the row asks. A day the
    row cannot take — 5.1's fourth row's malformed or spent days —
    settles with a day the row takes, and the scenario's day then rides
    the record through the store's own writer, the shape of a record
    which predates the row."""
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.store import StoreRefused, read_record, write_record

    decision_open(root, cycle=cycle, kind="merge", subject=f"flag-{key}",
                  packet=f"# The removal of {key}")
    ident = f"merge.flag-{key}@{cycle}"
    try:
        settle_decision(root, ident, "reject", {"until": until}, "not yet",
                        F.story_ready.SESSION)
        return
    except StoreRefused as exc:
        if getattr(exc, "code", "") != "until_needed":
            raise
    settle_decision(root, ident, "reject", {"until": "2099-01-01"}, "not yet",
                    F.story_ready.SESSION)
    path = root / ".factory" / "cycles" / cycle / "decisions" / f"merge.flag-{key}.json"
    record = read_record(path, "decision-record")
    record["values"] = {"until": until}
    write_record(path, record, cap=4_000, schema="decision-record")


def test_on_examples(tmp_path, pc_standin, monkeypatch):
    """m::on_examples — D7 through the `on` reader, all four cases (WR-2):
    the enable story's cycle open: not on, not measured; closed, no
    captured value: on by the story alone, not measured; the captured value
    still the default: not on, measured; another value: on, measured. A
    configuration that does not load is `FlagsUnmeasured` (WR-flags-jobs-10);
    the root-tree fallback is taken only for the integration path's own
    documented class (WR-flags-jobs-8)."""
    from vsdd.config import load
    from vsdd.flags import story_checks as SCK

    t = F.tree(tmp_path, records={KEY: {"story": "S-9.01", "default": "false"}},
               stories=["S-9.01"])
    _enable(t.root, KEY, close=False)
    assert TC.on(t.root, KEY) == (False, False)  # delivery alone is not on
    F.close_cycle(t.root, "c-1")
    # no captured value: on by the story alone (`entries=[]` carries none)
    assert TC.on(t.root, KEY, entries=[]) == (True, False)
    # the root tree's own entry, serving the default: not on, measured
    parsed = SCK.entries(t.root, load(t.root / ".factory" / "factory.toml"))
    assert TC.on(t.root, KEY, entries=parsed.by_key.get(KEY, [])) == (False, True)
    t.commit({"defs/flags.toml": 'checkout_v2 = "true"\n'})
    parsed = SCK.entries(t.root, load(t.root / ".factory" / "factory.toml"))
    assert TC.on(t.root, KEY, entries=parsed.by_key.get(KEY, [])) == (True, True)
    # a configuration that does not load: `FlagsUnmeasured` at this
    # boundary, never the raw `ConfigError` (WR-flags-jobs-10)
    path = t.root / ".factory" / "factory.toml"
    good = path.read_text(encoding="utf-8")
    path.write_text("not [= a configuration\n", encoding="utf-8")
    try:
        with pytest.raises(SCK.FlagsUnmeasured):
            TC.on(t.root, KEY)
    finally:
        path.write_text(good, encoding="utf-8")
    # the fallback to the root tree is taken only for the documented class
    # of the integration path's own reader (WR-flags-jobs-8)
    import vsdd.state.worktrees as worktrees

    def unreachable(project):
        raise OSError("the worktree is unreachable")

    monkeypatch.setattr(worktrees, "integration_path", unreachable)
    assert TC.on(t.root, KEY, entries=parsed.by_key.get(KEY, [])) == (True, True)


def test_on_entries_fault(tmp_path, pc_standin, monkeypatch):
    """m::on_entries_fault — the wrapping of the entries step itself (the
    landed row on-raw-config-error, WR-flags-jobs-10): a configuration that
    loads at the first read — `_hub_requires_repo` passes — and an entries
    step that fails, for each of `_reader_classes`'s classes (ConfigError,
    OSError, StoreCorrupt), leaves `on` as `FlagsUnmeasured` naming the
    entries, never the raw class out."""
    from vsdd.config import ConfigError
    from vsdd.flags import story_checks as SCK
    from vsdd.state.store import StoreCorrupt

    t = F.tree(tmp_path, records={KEY: {"story": "S-9.01", "default": "false"}},
               stories=["S-9.01"])
    _enable(t.root, KEY, close=False)
    F.close_cycle(t.root, "c-1")
    # the reader goes through the entries step when the record stands and
    # the enable story is released: a fault raised there is translated at
    # this boundary, never let out raw
    seen: list[bool] = []
    original = SCK.entries

    def noting(tree, config, repo=""):
        seen.append(True)
        return original(tree, config, repo)

    monkeypatch.setattr(SCK, "entries", noting)
    try:
        TC.on(t.root, KEY)
    finally:
        monkeypatch.undo()
    assert seen, "on() never reached the entries step"
    for klass in (ConfigError, OSError, StoreCorrupt):
        def boom(tree, config, repo="", _klass=klass):
            raise _klass(f"the definitions cannot be read ({_klass.__name__})")
        monkeypatch.setattr(SCK, "entries", boom)
        try:
            with pytest.raises(SCK.FlagsUnmeasured) as excinfo:
                TC.on(t.root, KEY)
        finally:
            monkeypatch.undo()
        assert str(excinfo.value).startswith(
            f"the entries of {KEY} cannot be read"), str(excinfo.value)


def test_findings(tmp_path, pc_standin, monkeypatch):
    """m::findings — F-REMOVE's row: with the lifecycle module
    unimportable nothing is fixable and `unmeasured` says so; with the
    module on the tree the D8 line is gone and the due flag's key is
    fixable exactly when `cleanup_ready` says so; the real `story new-fix
    --maintain` over real sweep data writes the bypass's story, none for
    the due flag (D8; ORCH-268)."""
    import sys

    t = F.tree(tmp_path, gate="sweep", records={
        "due_flag": {"story": "S-9.01", "remove_when": "date:2026-01-01"}},
        stories=["S-9.01"], files={
            "lib/bypass_due.py": 'OVERRIDES["fixme_bypass_key"] = True\n'})
    _enable(t.root, "due_flag")

    # the world the leg names: the lifecycle module made unimportable, the
    # from-import in TC._fixable raising ImportError
    monkeypatch.setitem(sys.modules, "vsdd.flags.lifecycle", None)
    outcome = TC.measure(t.scope)
    due = [f for f in outcome.findings if f["spec_ref"] == "remove-due"]
    assert due, outcome.findings
    assert due[0]["severity"] == "medium"
    ev = outcome.evidence
    assert any("removal stories not built yet" in one for one in ev["unmeasured"])
    assert outcome.fixable is not None
    assert due[0]["key"] not in outcome.fixable
    # the bypass is fixable
    bypass = [f for f in outcome.findings if f["spec_ref"].startswith("F-INTERFACE")]
    assert bypass and bypass[0]["key"] in outcome.fixable

    # the tree as it stands: the module imports, the line is not written,
    # and the due key is fixable exactly when cleanup_ready says so
    monkeypatch.undo()
    outcome = TC.measure(t.scope)
    due = [f for f in outcome.findings if f["spec_ref"] == "remove-due"]
    assert due, outcome.findings
    ev = outcome.evidence
    assert not any("removal stories not built yet" in one
                   for one in ev["unmeasured"]), ev["unmeasured"]
    assert outcome.fixable is not None
    from vsdd.flags.lifecycle import cleanup_ready

    ready = cleanup_ready(t.root, due[0]["key"])
    assert (due[0]["key"] in outcome.fixable) is bool(ready)
    _real_newfix_writes_the_bypass(t, outcome, monkeypatch)


def _real_newfix_writes_the_bypass(t, outcome, monkeypatch) -> None:
    """The real `story new-fix --maintain` over the real sweep step record:
    the bypass's story written, none for the due flag."""
    import os

    from tests.unit import delivery_governed_fixtures as gf
    from tests.unit import test_delivery_governed_cmd as dgcmd
    from tests.unit.test_delivery_governed_cmd import _launch

    # the launcher must find uv: its stand-in PATH names the mac's
    # /opt/homebrew and no ~/.local/bin (where this machine's uv lives)
    monkeypatch.setitem(dgcmd.ENV, "PATH", os.environ["PATH"])
    gf.set_cycle_kind(t.root, "maintenance")
    run = gf.make_run(t.root, workflow="maintain", cycle="")
    gf.store_sweep_step(t.root, run, "sweep-flags", "flags",
                        list(outcome.findings), list(outcome.fixable))
    done, _env = _launch(t.root, "story", "new-fix", "--maintain",
                         "--run", run, "--json")
    assert done.returncode == 0, done.stderr
    out = json.loads(done.stdout.strip().splitlines()[-1])
    assert out["ok"] is True, out
    # the fix stories of the maintenance cycle: the bypass's is there, the
    # due flag's is not (its key is in no fixable)
    fix_stories = (t.root / ".factory" / "stories" / "E-0").rglob("S-*.md")
    bodies = "\n".join(
        p.read_text(encoding="utf-8") for p in fix_stories)
    assert "fixme_bypass_key" in bodies, (out, bodies[:200])
    assert "due_flag" not in bodies, "the due flag got a story while D8 says none"


def test_not_fixable_meanwhile(tmp_path, pc_standin, monkeypatch):
    """m::not_fixable_meanwhile — with `cleanup_ready` true, the due flag's
    key is fixable (H7: the module is on the tree; the test patches the
    function, not a stand-in module)."""
    from vsdd.flags import lifecycle

    monkeypatch.setattr(lifecycle, "cleanup_ready", lambda project, key: True)
    t = F.tree(tmp_path, gate="sweep", records={
        "due_flag": {"story": "S-9.01", "remove_when": "date:2026-01-01"}},
        stories=["S-9.01"])
    _enable(t.root, "due_flag")
    outcome = TC.measure(t.scope)
    due = [f for f in outcome.findings if f["spec_ref"] == "remove-due"]
    assert due and due[0]["key"] in outcome.fixable
    # the D8 line is noted only while the module is absent: with it stood
    # in, the sweep says nothing of removal stories (WR-flags-jobs-3)
    assert not any("removal stories not built yet" in one
                   for one in outcome.evidence["unmeasured"]), \
        outcome.evidence["unmeasured"]


def _stand_cleanup_ready(monkeypatch, function) -> None:
    """`cleanup_ready` stood in for a test: the function patched on the real
    module where the module imports, a module stood into `sys.modules` only
    where it does not (WR-flags-jobs-C2-1)."""
    import sys
    import types

    try:
        from vsdd.flags import lifecycle
    except ImportError:
        module = types.ModuleType("vsdd.flags.lifecycle")
        module.cleanup_ready = function
        monkeypatch.setitem(sys.modules, "vsdd.flags.lifecycle", module)
    else:
        monkeypatch.setattr(lifecycle, "cleanup_ready", function)


def test_cleanup_ready_fault(tmp_path, pc_standin, monkeypatch):
    """m::cleanup_ready_fault (WR-flags-jobs-3, WR-flags-jobs-C2-1) — a
    `cleanup_ready` that cannot read the tree is F-REMOVE's own
    cannot-measure, under the form's per-form handler: one line naming
    F-REMOVE and the row, one `F-REMOVE:unmeasured` finding, every other
    row's lines and findings kept, `fixable` a list without the faulted key
    and the evidence's rows filled — never the whole sweep measurement
    dropped through `_fault_measured`."""
    def boomed(project, key):
        raise OSError("the cycles are unreadable")

    _stand_cleanup_ready(monkeypatch, boomed)
    t = F.tree(tmp_path, gate="sweep", records={
        "due_flag": {"story": "S-9.01", "remove_when": "date:2026-01-01"}},
        stories=["S-9.01"])
    _enable(t.root, "due_flag")
    outcome = TC.measure(t.scope)
    line = next((f for f in outcome.failures
                 if f.startswith("flags: F-REMOVE: cannot measure:")), "")
    assert line, outcome.failures
    assert "the removal readiness of due_flag" in line, line
    made = [f for f in outcome.findings
            if f["spec_ref"] == "F-REMOVE:unmeasured"]
    assert len(made) == 1, [(f.get("spec_ref"), f.get("key"))
                            for f in outcome.findings]
    # F-REMOVE's own findings give way to the cannot-measure; every other
    # row's finding stands (the bypass outside the interface)
    assert not [f for f in outcome.findings
                if f["spec_ref"] == "remove-due"], outcome.findings
    assert [f for f in outcome.findings if f["spec_ref"].startswith("F-INTERFACE")], \
        [f.get("spec_ref") for f in outcome.findings]
    # fixable stays a list, without the faulted key, and the rows are filled
    assert isinstance(outcome.fixable, list), outcome.fixable
    assert "due_flag" not in outcome.fixable, outcome.fixable
    assert outcome.evidence["rows"] == [name for name, gates, _f in TC.FORMS
                                        if "sweep" in gates]


def test_module_without_cleanup_ready(tmp_path, pc_standin, monkeypatch):
    """m::module_without_cleanup_ready (WR-flags-jobs-3, last part) — a
    lifecycle module that ships no `cleanup_ready` at all is 'not built
    yet': D8's line is noted, the due key is not fixable, and no
    AttributeError leaves `measure`."""
    import sys
    import types

    module = types.ModuleType("vsdd.flags.lifecycle")
    # the settle checks' row reads this stand-in while the tree builds: it
    # carries the real row's function; the `cleanup_ready` it ships none of
    # is the test's subject
    from vsdd.flags.lifecycle import settle_check as _settle_check

    module.settle_check = _settle_check
    monkeypatch.setitem(sys.modules, "vsdd.flags.lifecycle", module)
    t = F.tree(tmp_path, gate="sweep", records={
        "due_flag": {"story": "S-9.01", "remove_when": "date:2026-01-01"}},
        stories=["S-9.01"])
    _enable(t.root, "due_flag")
    outcome = TC.measure(t.scope)
    assert any("removal stories not built yet" in one
               for one in outcome.evidence["unmeasured"]), outcome.evidence
    due = [f for f in outcome.findings if f["spec_ref"] == "remove-due"]
    assert due, outcome.findings
    assert due[0]["key"] not in (outcome.fixable or [])


def test_readiness_asked_once(tmp_path, pc_standin, monkeypatch):
    """m::readiness_asked_once (widen-flags-jobs-r2-C1-1) — the readiness of
    a due key is asked once a measurement: a reader that answers True on its
    first call and faults on a second leaves the key in `fixable`, with no
    `flags: cannot measure` line and no drop of the other rows' findings."""
    seen: dict[str, int] = {}

    def once_true_then_boom(project, key):
        count = seen.get(key, 0) + 1
        seen[key] = count
        if count > 1:
            raise OSError(f"the second ask of {key} must not happen")
        return True

    _stand_cleanup_ready(monkeypatch, once_true_then_boom)
    t = F.tree(tmp_path, gate="sweep", records={
        "due_flag": {"story": "S-9.01", "remove_when": "date:2026-01-01"}},
        stories=["S-9.01"])
    _enable(t.root, "due_flag")
    outcome = TC.measure(t.scope)
    assert seen == {"due_flag": 1}, seen
    assert not [f for f in outcome.failures
                if f.startswith("flags: cannot measure:")], outcome.failures
    due = [f for f in outcome.findings if f["spec_ref"] == "remove-due"]
    assert due, outcome.findings
    assert due[0]["key"] in outcome.fixable, outcome.fixable


def test_ready(tmp_path, pc_standin):
    """m::ready — an open removing story holds the due flag: a story naming
    the flag with `flag_change: remove`, still not delivered."""
    t = F.tree(tmp_path, records={
        "due_flag": {"story": "S-9.01", "remove_when": "date:2026-01-01"}},
        stories=["S-9.01"])
    _enable(t.root, "due_flag")
    _plant_story(t.root, "S-9.03", flag="due_flag", change="remove")
    rows = {r["key"]: r for r in TC.removal(t.root, t.scope.config, t.scope.tree,
                                            today="2026-06-01")}
    assert rows["due_flag"]["state"] == "removing", rows["due_flag"]


def test_unreadable(tmp_path, pc_standin):
    """m::unreadable — `remove_when` outside D6's forms, or naming no story
    or epic: the cannot-measure naming the key and the text (5.1, row 4)."""
    t = F.tree(tmp_path, gate="sweep", records={
        "due_flag": {"story": "S-9.01", "remove_when": "some-day"}},
        stories=["S-9.01"])
    outcome = TC.measure(t.scope)
    line = next((f for f in outcome.failures if "some-day" in f), "")
    assert line, outcome.failures
    assert "due_flag" in line and "cannot measure" in line
    # an unknown id form: the same row
    t2 = F.tree(tmp_path / "unknown", gate="sweep", records={
        "due_flag": {"story": "S-9.01", "remove_when": "after:X-1"}})
    outcome = TC.measure(t2.scope)
    line = next((f for f in outcome.failures if "X-1" in f), "")
    assert line and "due_flag" in line, outcome.failures


# --------------------------------------------------------------------------
# Planted stories and enables


def _enable(root, key: str, story: str = "S-9.02", cycle: str = "c-1",
            close: bool = True) -> None:
    """A delivered story that names the key with `flag_change: enable`, its
    cycle closed with a version by default: the fact D7's `on` reads. The
    story file goes to the epic the id names."""
    from . import flags_project
    from .flags_project import TEXT_STORY

    epic = f"E-{story[2:].split('.', 1)[0]}" if story.startswith("S-") else "E-1"
    rel = f".factory/stories/{epic}/{story}.md"
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        TEXT_STORY.format(sid=story, flag=f'"{key}"', flag_change="enable")
        .replace("cycle: c1", f"cycle: {cycle}"),
        encoding="utf-8")
    flags_project.deliver(root, story, cycle=cycle)
    if close:
        F.close_cycle(root, cycle)


def _plant_story(root, story: str, *, flag: str = "epic_flag",
                 change: str = "enable", cycle: str = "c-1",
                 status: str = "") -> None:
    """One story file in the epic the id names, with any frontmatter. The
    template's own `status: draft` line is replaced, never duplicated."""
    from pathlib import Path

    from .flags_project import TEXT_STORY

    epic = f"E-{story[2:].split('.', 1)[0]}" if story.startswith("S-") else "E-1"
    text = TEXT_STORY.format(sid=story, flag=f'"{flag}"', flag_change=change)
    text = text.replace("cycle: c1", f"cycle: {cycle}")
    if status:
        text = text.replace("status: draft", f"status: {status}", 1)
    rel = f".factory/stories/{epic}/{story}.md"
    path = Path(root) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _mark_dropped(root, story: str) -> None:
    """A delivered story's file marked `status: dropped` (the template's own
    status line replaced)."""
    from pathlib import Path

    epic = f"E-{story[2:].split('.', 1)[0]}"
    path = Path(root) / ".factory" / "stories" / epic / f"{story}.md"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("status: draft", "status: dropped", 1),
                    encoding="utf-8")


# --------------------------------------------------------------------------
# Through the real names (skipping until flags-plan is on the tree)


@pytest.mark.skipif(_plan_checks_absent(),
                    reason="flags-plan: PC.remove_when, promised at "
                           "wave-4 ORDER.md 6.4")
def test_remove_when_real():
    """Through the real `PC.remove_when`: the same two readings the
    stand-in holds."""
    from vsdd.flags import plan_checks as PC

    assert PC.remove_when("date:2026-01-01") == ("date", "2026-01-01")
    assert PC.remove_when("after:S-9.01") == ("after", "S-9.01")


@pytest.mark.skipif(_plan_checks_absent(),
                    reason="flags-plan: PC.required_empty, promised at "
                           "wave-4 ORDER.md 6.4")
def test_required_empty_real(tmp_path):
    """Through the real `PC.required_empty` over a real configuration: the
    keys go in as one list, the empty keys come out in order
    (WR-flags-jobs-C1-1)."""
    from vsdd.config import load
    from vsdd.flags import plan_checks as PC

    t = F.tree(tmp_path, extra_flags={"runbook": ""})
    config = load(t.root / ".factory" / "factory.toml")
    assert PC.required_empty(config, ["runbook", "read_patterns"]) == ["runbook"]
    assert PC.required_empty(config, ["read_patterns"]) == []
    assert PC.required_empty(config, ["runbook", "definitions"]) == ["runbook"]
