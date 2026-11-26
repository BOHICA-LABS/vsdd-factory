"""The hook-core additions the rule units and the wave's gates stand on
(plan 3.5): the main-session wall and its relaxation, the untunable rows, the
single rewrite of a ``vsdd`` call, ``Block.looked``, ``ctx.judges``, the
notify-event gate-first order, and the launcher's project argument (3.7,
S4B-rules-3)."""

from __future__ import annotations

import json
from pathlib import Path

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.hooks import registry
from vsdd.hooks.model import Block, RuleEntry

ENV = registry  # the shipped rows

RECODER_SRC = (
    "def check(ctx, cfg):\n"
    "    import time\n"
    "    time.sleep(10)  # outlives the 4 s SubagentStop deadline\n"
    "    return None\n"
)
GATE_SRC = (
    "from vsdd.hooks.model import Block\n\n\n"
    "def check(ctx, cfg):\n"
    "    return Block('stop_refused', 'not yet', 'wait')\n"
)
MAIN = "tests.hooks.test_session_rules_core"


def _wall_project(tmp_path, config: str) -> Path:
    root = helpers.make_project(tmp_path)
    (root / ".factory" / "factory.toml").write_text(config, encoding="utf-8")
    return root


def _main_bash(project, command="cat notes/holdout/a.md") -> dict:
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(project)
    payload["tool_input"] = {"command": command}
    return payload


def test_main_wall(tmp_path):
    """3.5: ``main_session_wall`` false relaxes the main row — ``holdout``
    readable, the ``spec-*`` classes writable; any agent row never relaxes;
    the wall stands with no project, an invalid configuration or another
    ``relaxed_by``."""
    from vsdd.hooks.model import Ctx

    project = _wall_project(tmp_path, "schema = 1\n[hooks]\nmain_session_wall = false\n")
    env = base_env(project)

    ctx = Ctx(_main_bash(project), env, "gate", str(project))
    assert ctx.main_session_wall is False
    row = ctx.row
    assert "holdout" not in row.data.get("read_deny", [])
    assert {"spec-product", "spec-arch", "spec-ux"} <= set(row.data.get("write", []))

    # Wall on: the row stands.
    walled = _wall_project(tmp_path / "walled", "schema = 1\n")
    ctx = Ctx(_main_bash(walled), base_env(walled), "gate", str(walled))
    assert ctx.main_session_wall is True
    assert "holdout" in ctx.row.data.get("read_deny", [])

    # An agent row never relaxes, whatever the key says.
    payload = _main_bash(project, "cat notes/holdout/a.md")
    payload["agent_type"] = "vsdd-factory:implementer"
    payload["agent_id"] = "agt_x"
    ctx = Ctx(payload, base_env(project), "gate", str(project))
    assert ctx.main_session_wall is False  # the key is read for the project…
    assert ctx.row.name == "vsdd-factory:implementer"  # …but the row is the agent's
    assert "holdout" in ctx.row.data.get("read_deny", [])

    # No project: the wall stands.
    ctx = Ctx({"hook_event_name": "PreToolUse", "tool_name": "Bash",
               "tool_input": {"command": "ls"}, "cwd": str(tmp_path / "nope")},
              base_env(project), "gate", None)
    assert ctx.main_session_wall is True

    # An invalid configuration: the wall stands.
    broken = _wall_project(tmp_path / "broken", "schema = 1\n[hooks]\nmain_session_wall = nope\n")
    ctx = Ctx(_main_bash(broken), base_env(broken), "gate", str(broken))
    assert ctx.main_session_wall is True

    # Another relaxed_by: never relaxed.
    alien = _wall_project(tmp_path / "alien",
                          "schema = 1\n[hooks]\nmain_session_wall = false\n")
    import vsdd.hooks.policy as policy_module

    real_tables = policy_module.tables

    class _FakePolicy:
        def row(self, agent_type):
            row = real_tables().row(agent_type)
            if row.name == "main":
                data = dict(row.data)
                data["relaxed_by"] = "hooks.some_other_key"
                from vsdd.hooks.policy import PolicyRow

                return PolicyRow(row.name, data, row.spike)
            return row

    policy_module.tables = lambda: _FakePolicy()
    try:
        ctx = Ctx(_main_bash(alien), base_env(alien), "gate", str(alien))
        assert ctx.main_session_wall is False
        assert "holdout" in ctx.row.data.get("read_deny", [])  # another key: no relaxation
    finally:
        policy_module.tables = real_tables


def test_wall_notice(tmp_path):
    """The session start names the relaxed wall; a wall on says nothing about
    it. Six session-start notices now exist where the core said four."""
    project = _wall_project(tmp_path, "schema = 1\n[hooks]\nmain_session_wall = false\n")
    code, out, err = helpers.run_hook(
        {"hook_event_name": "SessionStart", "session_id": "s", "cwd": str(project)},
        "brief", env=base_env(project, entries_not_used()))
    assert code == 0
    assert "the main session's wall is relaxed" in out

    walled = _wall_project(tmp_path / "walled", "schema = 1\n")
    code, out, err = helpers.run_hook(
        {"hook_event_name": "SessionStart", "session_id": "s", "cwd": str(walled)},
        "brief", env=base_env(walled, entries_not_used()))
    assert code == 0
    assert "wall is relaxed" not in out


def entries_not_used():
    return None  # the session start runs no rule


def test_tables_agree():
    """The relaxed write classes are exactly the ``spec-*`` classes of
    ``classes.toml``; the main row names ``MAIN_WALL_KEY``; the three rows of
    this unit agree with ``rewrite/spec/tables/rules.toml``; each new event
    name is in ``tables/event-types.toml``."""
    from pathlib import Path as _Path

    from vsdd.hooks.model import (
        MAIN_WALL_KEY, MAIN_WALL_RELAXED_READ, MAIN_WALL_RELAXED_WRITE,
    )
    from vsdd.hooks.policy import tables

    walls = tables().walls
    assert walls["main"]["relaxed_by"] == MAIN_WALL_KEY
    classes = tables().classes
    spec_classes = {name for name in MAIN_WALL_RELAXED_WRITE if name in classes}
    assert spec_classes == set(MAIN_WALL_RELAXED_WRITE)
    assert set(MAIN_WALL_RELAXED_READ) == {"holdout"}

    table = (_Path(__file__).resolve().parents[3] / "rewrite" / "spec" / "tables" / "rules.toml").read_text(
        encoding="utf-8"
    )
    sections = {}
    for chunk in table.split("\n[")[1:]:
        name = chunk.split("]")[0]
        sections[name.split(".")[-1]] = chunk
    for row in registry.RULES:
        if row.id not in ("compaction", "lifecycle-log", "purity-advice"):
            continue
        block = sections[row.id]
        assert ("relax = \"No\"" in block) == (not row.tunable), row.id
        assert ("spike_exempt = true" in block) == row.spike_exempt, row.id
        assert ("result = \"Advise\"" in block) == (row.kind == "advisor"), row.id

    event_types = (
        _Path(__file__).resolve().parents[3] / "rewrite" / "spec" / "tables" / "event-types.toml"
    ).read_text(encoding="utf-8")
    from vsdd.hooks import model

    for name in (
        model.EVENT_AGENT_START, model.EVENT_AGENT_STOP, model.EVENT_SESSION_END,
        model.EVENT_COMPACTION_START, model.EVENT_COMPACTION_FLUSH_FAILED,
    ):
        assert f'"{name}"' in event_types, name


def test_untunable(tmp_path):
    """``off`` for ``compaction``: the row still runs and is named in the
    notice; a tunable rule set ``off`` first is skipped silently."""
    project = _wall_project(
        tmp_path,
        "schema = 1\n[hooks.rules]\n"
        "[hooks.rules.compaction]\nstrength = \"off\"\n",
    )
    row = next(r for r in registry.RULES if r.id == "compaction")
    payload = helpers.payload("PreCompact/session-rules-automatic.json")
    payload["cwd"] = str(project)
    code, out, err = helpers.run_hook(
        payload, "notify", entries=(row,),
        env=base_env(project, {"VSDD_EVENTS_DIR": str(project / "ev")}))
    assert code == 0
    assert "A fresh briefing follows" in out  # it ran, at block

    # The ignored strength is announced at the session start:
    code, out, err = helpers.run_hook(
        {"hook_event_name": "SessionStart", "session_id": "s", "cwd": str(project)},
        "brief", env=base_env(project, {"VSDD_EVENTS_DIR": str(project / "ev")}))
    assert code == 0
    assert "a strength is set for compaction, which cannot be relaxed" in out
    lines = [json.loads(line) for day in sorted((project / "ev").glob("*.jsonl"))
             for line in day.read_text().splitlines() if line.strip()]
    assert any(e.get("type") == "config.invalid" for e in lines)

    # A tunable rule at off first is skipped, and not named.
    tunable = RuleEntry(id="softly", on=(("PreCompact", ()),), kind="recorder",
                        fail="open", module=MAIN, tunable=True)
    soft_src = "def check(ctx, cfg):\n    raise AssertionError('skipped rules do not run')\n"
    helpers.rule_module("softly", soft_src)
    (project / ".factory" / "factory.toml").write_text(
        "schema = 1\n[hooks.rules.softly]\nstrength = \"off\"\n", encoding="utf-8")
    payload["cwd"] = str(project)
    code, out, err = helpers.run_hook(
        payload, "notify", entries=(tunable,),
        env=base_env(project, {"VSDD_EVENTS_DIR": str(project / "ev")}))
    assert code == 0 and out == "" and err == ""


def _rewrite_project(tmp_path) -> Path:
    return _wall_project(tmp_path, "schema = 1\n")


def test_rewrite_refused(tmp_path):
    """Plan row 9: ``echo hi``'s rewrite is sent (no rule objects); a rule
    that rewrites a ``vsdd`` call is its crash — closed: block ``rule_error``,
    exit 10, no marker; open: the rewrite is dropped and the marker goes."""
    project = _rewrite_project(tmp_path)

    # The marker rewrite rides a plain vsdd call:
    payload = helpers.payload("PreToolUse/bash-vsdd.json")
    payload["cwd"] = str(project)
    payload["tool_input"] = {"command": "vsdd survey"}
    code, out, err = helpers.run_hook(
        payload, "gate", entries=(), env=base_env(project))
    assert code == 0
    decision = json.loads(out)["hookSpecificOutput"]
    assert decision["updatedInput"]["command"].startswith("VSDD_CALLER=")

    # A fail-closed gate that returns a Rewrite for the vsdd call:
    fresh = _rewrite_project(tmp_path / "fresh")
    payload["cwd"] = str(fresh)
    closed = RuleEntry(id="rw-closed", on=(("PreToolUse", ("Bash",)),), kind="gate",
                       fail="closed", rewrites=True, module="vsdd.rules.rw_closed")
    helpers.rule_module("rw_closed", (
        "from vsdd.hooks.model import Rewrite\n\n\n"
        "def check(ctx, cfg):\n"
        "    return Rewrite(dict(ctx.tool_input), 'my way')\n"))
    code, out, err = helpers.run_hook(
        payload, "gate", entries=(closed,), env=base_env(fresh))
    assert code == 10, err
    assert "[rw-closed/rule_error" in err
    assert "updatedInput" not in out  # no rewrite, and no marker beside it
    assert helpers.root_markers(fresh) == []  # no marker written

    # A fail-open advisor's rewrite is dropped; the marker is sent instead:
    open_rule = RuleEntry(id="rw-open", on=(("PreToolUse", ("Bash",)),), kind="advisor",
                          fail="open", rewrites=True, module="vsdd.rules.rw_open")
    helpers.rule_module("rw_open", (
        "from vsdd.hooks.model import Rewrite\n\n\n"
        "def check(ctx, cfg):\n"
        "    return Rewrite(dict(ctx.tool_input), 'my way')\n"))
    code, out, err = helpers.run_hook(
        payload, "gate", entries=(open_rule,),
        env=base_env(project, {"VSDD_EVENTS_DIR": str(project / "ev")}))
    assert code == 0, err
    decision = json.loads(out)["hookSpecificOutput"]
    assert decision["updatedInput"]["command"].startswith("VSDD_CALLER=")
    assert any(e.get("type") == "rule.error" for e in _events(project))

    # A rule's rewrite of a plain (non-vsdd) command is still sent:
    payload = _main_bash(project, "echo hi")
    payload["tool_name"] = "Bash"
    code, out, err = helpers.run_hook(
        payload, "gate", entries=(closed,), env=base_env(project))
    assert code == 0
    assert "updatedInput" in out


def _events(project):
    return [
        json.loads(line)
        for day in sorted((project / "ev").glob("*.jsonl"))
        for line in day.read_text().splitlines()
        if line.strip()
    ]


def test_rewrite_launcher(tmp_path):
    """The probe table cannot inject a row: the same refusal through the real
    launcher (S3B-hook-runner-4 part 2), with the payload the launcher sees."""
    project = _rewrite_project(tmp_path)
    launch, _plugin = helpers.launch_copy(tmp_path / "copy", rules=[
        ({"id": "rw-closed", "on": (("PreToolUse", ("Bash",)),), "kind": "gate",
          "fail": "closed", "rewrites": True, "module": "vsdd.rules.rw_closed"},
         "from vsdd.hooks.model import Rewrite\n\n\ndef check(ctx, cfg):\n"
         "    return Rewrite(dict(ctx.tool_input), 'my way')\n"),
    ])
    payload = helpers.payload("PreToolUse/bash-vsdd.json")
    payload["cwd"] = str(project)
    payload["tool_input"] = {"command": "vsdd survey"}
    result = helpers.launch(
        "sh", launch, ["hook", "gate"], cwd=project,
        stdin_text=json.dumps(payload), env={"VSDD_FACTORY_ROOT": str(project)})
    assert result.returncode == 2, result.stderr
    assert "[rw-closed/rule_error" in result.stderr


def test_block_looked(tmp_path):
    """3.5: ``Block.looked`` lands in the ``rule.block`` event; absent, no
    key of the sort."""
    project = _rewrite_project(tmp_path)
    row = RuleEntry(id="looker", on=(("PreToolUse", ("Bash",)),), kind="gate",
                    fail="closed", module="vsdd.rules.looker")
    helpers.rule_module("looker", (
        "from vsdd.hooks.model import Block\n\n\n"
        "def check(ctx, cfg):\n"
        "    return Block('why_not', 'no', 'fixit', looked='the evidence store')\n"))
    payload = _main_bash(project, "echo hi")
    code, out, err = helpers.run_hook(payload, "gate", entries=(row,),
                                      env=base_env(project, {"VSDD_EVENTS_DIR": str(project / "ev")}))
    assert code == 10
    events = _events(project)
    block = [e for e in events if e.get("type") == "rule.block"]
    assert len(block) == 1
    assert block[0].get("looked") == "the evidence store"

    # Without a looked, no looked key reaches the event:
    project2 = _rewrite_project(tmp_path / "second")
    helpers.rule_module("looker2", (
        "from vsdd.hooks.model import Block\n\n\n"
        "def check(ctx, cfg):\n    return Block('why_not2', 'no')\n"))
    row2 = RuleEntry(id="looker2", on=(("PreToolUse", ("Bash",)),), kind="gate",
                     fail="closed", module="vsdd.rules.looker2")
    code, out, err = helpers.run_hook(_main_bash(project2, "echo hi"), "gate",
                                      entries=(row2,),
                                      env=base_env(project2, {"VSDD_EVENTS_DIR": str(project2 / "ev")}))
    assert code == 10
    block2 = [e for e in _events(project2) if e.get("type") == "rule.block"]
    assert block2 and "looked" not in block2[0]


def test_stop_block(tmp_path):
    """3.5: a ``Block`` on ``SubagentStop`` exits 10 in notify mode."""
    project = _rewrite_project(tmp_path)
    row = RuleEntry(id="stop-gate", on=(("SubagentStop", ()),), kind="gate",
                    fail="closed", module="vsdd.rules.stop_gate")
    helpers.rule_module("stop_gate", GATE_SRC)
    payload = helpers.payload("SubagentStop/session-rules-stop.json")
    payload["cwd"] = str(project)
    code, out, err = helpers.run_hook(
        payload, "notify", entries=(row,),
        env=base_env(project, {"VSDD_EVENTS_DIR": str(project / "ev")}))
    assert code == 10, err
    assert "vsdd-factory blocked this tool call" in err


def test_judges(tmp_path, monkeypatch):
    """P9: ``judges`` is true for a fixture ``gate``, ``closed`` row at
    ``block``; false for a quarantined name, a gate relaxed to strength
    ``advise`` (WR-review 5: the configured table is read, not the kind),
    ``off``, a spike-exempt row in a spike, fail open, an advisor, an
    unselected rule, and a fault in ``applies`` — the false answers come only
    through the ``applies`` and strength steps the quarantined, spike,
    advise and raising cases pin; false for any other id."""
    from vsdd.hooks.model import Ctx

    project = _rewrite_project(tmp_path)
    env = base_env(project)
    ctx = Ctx(_main_bash(project, "echo hi"), env, "gate", str(project))

    def runner(entries):
        return Ctx(_main_bash(project, "echo hi"), env, "gate", str(project)), entries

    gate = RuleEntry(id="gg", on=(("PreToolUse", ("Bash",)),), kind="gate",
                     fail="closed", module="vsdd.rules.gg")
    advise_row = RuleEntry(id="aa", on=(("PreToolUse", ("Bash",)),), kind="advisor",
                           fail="open", module="vsdd.rules.gg")
    open_row = RuleEntry(id="oo", on=(("PreToolUse", ("Bash",)),), kind="gate",
                         fail="open", module="vsdd.rules.gg")
    spike_row = RuleEntry(id="ss", on=(("PreToolUse", ("Bash",)),), kind="gate",
                          fail="closed", spike_exempt=True, module="vsdd.rules.gg")

    # Selected, gate, closed, default strength: true.
    ctx, _ = runner((gate,))
    ctx._cache["selection"] = (gate,)
    assert ctx.judges("gg") is True

    # Fail open, an advisor, an unselected id:
    ctx, _ = runner((open_row,))
    ctx._cache["selection"] = (open_row,)
    assert ctx.judges("oo") is False
    ctx, _ = runner((advise_row,))
    ctx._cache["selection"] = (advise_row,)
    assert ctx.judges("aa") is False
    ctx, _ = runner(())
    ctx._cache["selection"] = ()
    assert ctx.judges("gg") is False

    # Strength off — not judging:
    off_project = _wall_project(tmp_path / "off", "schema = 1\n[hooks.rules.gg]\nstrength = \"off\"\n")
    ctx = Ctx(_main_bash(off_project, "echo hi"), base_env(off_project), "gate", str(off_project))
    ctx._cache["selection"] = (gate,)
    assert ctx.judges("gg") is False

    # The same gate relaxed to advise — a gate advising is not judging
    # (WR-review 5: the row's kind alone must not answer this):
    advise_project = _wall_project(
        tmp_path / "advise", "schema = 1\n[hooks.rules.gg]\nstrength = \"advise\"\n"
    )
    ctx = Ctx(_main_bash(advise_project, "echo hi"), base_env(advise_project),
              "gate", str(advise_project))
    ctx._cache["selection"] = (gate,)
    assert ctx.judges("gg") is False

    # Quarantined: the switch names gg and two recent faults stand — a case
    # only ``applies`` answers (WR-review 5.2):
    from tests.hooks.test_runner import write_events

    write_events(project, 2, "gg")
    quarantined = Ctx(
        _main_bash(project, "echo hi"),
        base_env(project, {"VSDD_FACTORY_HOOKS_QUARANTINE": "gg"}),
        "gate", str(project),
    )
    quarantined._cache["selection"] = (gate,)
    assert quarantined.judges("gg") is False
    # The same call without the switch judges the rule again:
    unquarantined = Ctx(_main_bash(project, "echo hi"), base_env(project),
                        "gate", str(project))
    unquarantined._cache["selection"] = (gate,)
    assert unquarantined.judges("gg") is True

    # A spike-exempt row inside a spike: not judging; an exempt-less row
    # there still is. Also only ``applies`` answers this (WR-review 5.2):
    spike = project / ".worktrees" / "spike-x"
    spike.mkdir(parents=True, exist_ok=True)
    git_dir = project / ".git" / "worktrees" / "spike-x"
    git_dir.mkdir(parents=True, exist_ok=True)
    (spike / ".git").write_text(f"gitdir: {git_dir}\n", encoding="utf-8")
    (git_dir / "HEAD").write_text("ref: spike/x\n", encoding="utf-8")
    spiked = Ctx(_main_bash(spike, "echo hi"), env, "gate", str(project))
    assert spiked.in_spike is True
    spiked._cache["selection"] = (spike_row,)
    assert spiked.judges("ss") is False
    spiked._cache["selection"] = (gate,)
    assert spiked.judges("gg") is True

    # A fault in ``applies``: False, never a raise (WR-review 5.2).
    import vsdd.hooks.main as hook_main

    def _boom(entry, context):
        raise RuntimeError("applies-boom")

    monkeypatch.setattr(hook_main, "applies", _boom)
    assert unquarantined.judges("gg") is False

    # An exception anywhere: False, never a raise.
    ctx, _ = runner(())
    ctx._cache["selection"] = None  # not iterable of rows → exception → False
    assert ctx.judges("gg") is False


def test_notify_order(tmp_path):
    """3.5: on a notify event, gate rows run first, each group in row order —
    a recorder that outlives the whole call's deadline, listed before a
    fixture gate, cannot starve the gate: with the row order kept the deadline
    strikes inside the recorder and the gate never runs (the break this test
    now catches, WR-review 5.1)."""
    project = _rewrite_project(tmp_path)
    slow = RuleEntry(id="zz-slow", on=(("SubagentStop", ()),), kind="recorder",
                     fail="open", module="vsdd.rules.zzz_slow")
    gate = RuleEntry(id="mm-gate", on=(("SubagentStop", ()),), kind="gate",
                     fail="closed", module="vsdd.rules.mmm_gate")
    assert registry.RULES and slow.id > gate.id
    helpers.rule_module("zzz_slow", RECODER_SRC)
    helpers.rule_module("mmm_gate", GATE_SRC)
    payload = helpers.payload("SubagentStop/session-rules-stop.json")
    payload["cwd"] = str(project)
    code, out, err = helpers.run_hook(
        payload, "notify", entries=(slow, gate),
        env=base_env(project, {"VSDD_EVENTS_DIR": str(project / "ev")}))
    assert code == 10, err  # the gate's block, not the recorder's tail


def test_launch_project(tmp_path, monkeypatch):
    """3.7: an inherited ``CLAUDE_PROJECT_DIR`` does not win — ``launch``'s
    ``project`` argument is what the launcher child and the events default
    see (S4B-rules-3). The decoy rides the test process's own environment, as
    it does for a real hook call; the empty ``VSDD_EVENTS_DIR`` leaves the
    child's events to the project the launcher walked to, so the assertion
    proves the assignment in :func:`helpers.launch` (WR-review: the previous
    form passed ``CLAUDE_PROJECT_DIR`` through ``env``, which wins by
    design, and proved nothing)."""
    real = _rewrite_project(tmp_path)
    decoy = _rewrite_project(tmp_path / "decoy")
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(decoy))
    launch, _plugin = helpers.launch_copy(tmp_path / "copy")
    payload = {"hook_event_name": "SessionEnd", "session_id": "sess_lp", "reason": "exit",
               "cwd": str(decoy)}
    result = helpers.launch(
        "sh", launch, ["hook", "notify"], cwd=decoy,
        stdin_text=json.dumps(payload),
        env={"VSDD_FACTORY_ROOT": str(real), "VSDD_EVENTS_DIR": ""},
        project=real,
    )
    assert result.returncode == 0, result.stderr
    # The event went to the real project's log, not the decoy's:
    assert not (decoy / ".factory" / "local" / "events").exists() or not any(
        (decoy / ".factory" / "local" / "events").glob("*.jsonl"))
    days = sorted((real / ".factory" / "local" / "events").glob("*.jsonl"))
    assert days
    events = [
        json.loads(line)
        for line in days[-1].read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert any(e.get("type") == "session.end" and e.get("reason") == "exit" for e in events)


def test_launch_worktree(tmp_path):
    """From a worktree the event lands in the main project's log: the
    launcher walks out of the linked worktree to the state root."""
    import subprocess as sp

    project = _rewrite_project(tmp_path)
    worktree = project / ".worktrees" / "S-9.99"
    worktree.mkdir(parents=True)
    git_dir = project / ".git" / "worktrees" / "S-9.99"
    git_dir.mkdir(parents=True, exist_ok=True)
    (worktree / ".git").write_text(f"gitdir: {git_dir}\n", encoding="utf-8")
    (git_dir / "HEAD").write_text("ref: story/S-9.99\n", encoding="utf-8")

    launch, _plugin = helpers.launch_copy(tmp_path / "copy")
    payload = {"hook_event_name": "SessionEnd", "session_id": "sess_lw", "reason": "exit",
               "cwd": str(worktree)}
    result = helpers.launch(
        "sh", launch, ["hook", "notify"], cwd=worktree, project=project,
        stdin_text=json.dumps(payload), env={"VSDD_FACTORY_ROOT": str(project)})
    assert result.returncode == 0, result.stderr
    days = sorted((project / ".factory" / "local" / "events").glob("*.jsonl"))
    assert days, "the event left no trace in the main project's log"
    events = [
        json.loads(line)
        for line in days[-1].read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert any(e.get("type") == "session.end" for e in events)
