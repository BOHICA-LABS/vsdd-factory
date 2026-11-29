"""The context's new faces (plan 3.4 to 3.6; tests/hook_core `tx`):
`Ctx.new_content`, the spike runner's `own_worktrees`, the `More:` line's
grant, the homes of 3.6, and the strength's one spelling
(WR-session-rules-C2-1)."""

from __future__ import annotations

import json
import os
import sys

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.hooks.model import ContextUnavailable, Ctx, _HookProject
from vsdd.hooks import caller


def make_ctx(project, payload_overrides=None, env_extra=None):
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(project)
    payload.update(payload_overrides or {})
    return Ctx(payload, base_env(project, env_extra), "gate", str(project))


# --- 3.4 new_content ----------------------------------------------------------


class _FakeEdits:
    """The stand-in module of `edits`, built to P14's promise: `result(tool,
    tool_input, target) -> str`, raising `EditUnreadable`."""

    calls = 0
    fault: Exception | None = None

    @staticmethod
    def result(tool, tool_input, target):
        _FakeEdits.calls += 1
        if _FakeEdits.fault is not None:
            raise _FakeEdits.fault
        return f"content of {target} by {tool}"


class _EditUnreadable(ContextUnavailable):
    """artifacts-rule's fault, a `ContextUnavailable` subclass."""


@pytest.fixture()
def fake_edits(monkeypatch):
    """The stand-in patches one attribute of the real module, now that the
    unit artifacts-rule has built it: a whole-module stand-in under
    `sys.modules` cannot win the from-import once the real module is
    imported (the launch note's named hunk)."""
    monkeypatch.setattr("vsdd.hooks.edits.result", _FakeEdits.result)
    _FakeEdits.calls = 0
    _FakeEdits.fault = None
    monkeypatch.setattr(_FakeEdits, "fault", None)
    return _FakeEdits


def test_tx_new_content(tmp_path, fake_edits):
    """3.4: the property returns `edits.result` for Write, Edit and
    MultiEdit, computed once a call; a cached fault is raised again at each
    read without computing twice."""
    project = helpers.make_project(tmp_path)
    target = project / "src" / "lib.rs"
    ctx = make_ctx(project, {"tool_name": "Edit", "tool_input": {"file_path": str(target)}})
    assert ctx.new_content == f"content of {target} by Edit"
    assert ctx.new_content == f"content of {target} by Edit"
    assert fake_edits.calls == 1  # computed once a call

    for tool in ("Write", "MultiEdit"):
        ctx_tool = make_ctx(project, {"tool_name": tool, "tool_input": {"file_path": str(target)}})
        assert ctx_tool.new_content == f"content of {target} by {tool}"

    # Another call whose edits result faults: the fault is cached and raised
    # again at each read, from one computation.
    fake_edits.fault = _EditUnreadable("unreadable")
    broken = make_ctx(project, {"tool_name": "Edit", "tool_input": {"file_path": str(target)}})
    with pytest.raises(_EditUnreadable):
        broken.new_content
    with pytest.raises(_EditUnreadable):
        broken.new_content  # raised again at each read, from the cache
    assert fake_edits.calls == 4  # Edit, Write, MultiEdit, then the fault; the cache holds


def test_tx_new_content_absent(tmp_path, monkeypatch):
    """5.1: the three exits of `new_content`'s import, each named by its
    break — a `ModuleNotFoundError` naming `vsdd.hooks.edits` reads
    `ContextUnavailable` (the plan's break: a bare raise loses the
    quarantine); the `ImportError` "cannot import name 'edits'" CPython's
    from-list handling raises for an absent submodule reads it too; any
    other `ImportError` leaves the property untranslated, the reading
    rule's crash; a module without `result` likewise."""
    project = helpers.make_project(tmp_path)

    # A fresh Ctx per phase: the fault is cached once a call. The module is
    # built now (artifacts-rule), so each phase faults one link of the
    # import the property makes — a whole-module stand-in under
    # `sys.modules` cannot win the from-import once the module is imported
    # (the launch note's named hunk).

    # An unqualified exit: a module present but without `result` — the
    # AttributeError escapes.
    import vsdd.hooks.edits as real_edits

    monkeypatch.delattr(real_edits, "result")
    with pytest.raises(AttributeError):
        make_ctx(project, {"tool_name": "Edit", "tool_input": {"file_path": "x"}}).new_content
    monkeypatch.undo()

    # Exit 1, the ModuleNotFoundError translation (WR-hook-core-3,
    # WR-artifacts-rule-5): a None entry in sys.modules makes the submodule
    # import halt with a ModuleNotFoundError naming vsdd.hooks.edits, and
    # the parent attribute gone, the from-list handling re-raises it rather
    # than folding it into "cannot import name": the property reads
    # ContextUnavailable. Break: the translation replaced by a bare raise.
    import vsdd.hooks

    monkeypatch.delattr(vsdd.hooks, "edits", raising=False)
    monkeypatch.setitem(sys.modules, "vsdd.hooks.edits", None)
    with pytest.raises(ContextUnavailable):
        make_ctx(project, {"tool_name": "Edit", "tool_input": {"file_path": "x"}}).new_content
    monkeypatch.undo()

    # Exit 2, the cannot-import translation: with both caches the
    # from-import consults cleared — the sys.modules entry and the parent
    # package's attribute — a finder answering the module's name with a
    # ModuleNotFoundError has that error folded by CPython's from-list
    # handling into ImportError "cannot import name 'edits'", which the
    # property also reads ContextUnavailable. Break: the cannot-import
    # translation replaced by a bare raise.
    monkeypatch.delitem(sys.modules, "vsdd.hooks.edits", raising=False)
    monkeypatch.delattr(vsdd.hooks, "edits")

    class AbsentFinder:
        def find_spec(self, name, path=None, target=None):
            if name == "vsdd.hooks.edits":
                raise ModuleNotFoundError("No module named 'vsdd.hooks.edits'", name=name)
            return None

    monkeypatch.setattr(sys, "meta_path", [AbsentFinder(), *sys.meta_path])
    with pytest.raises(ContextUnavailable):
        make_ctx(project, {"tool_name": "Edit", "tool_input": {"file_path": "x"}}).new_content
    monkeypatch.undo()

    # Exit 3, an ImportError `edits.result` itself raises: it escapes
    # untranslated — the reading rule's crash, not a quarantine.
    def faulty_result(tool, tool_input, target):
        raise ImportError("circular import inside result")

    monkeypatch.setattr(real_edits, "result", faulty_result)
    with pytest.raises(ImportError) as exc_info:
        make_ctx(project, {"tool_name": "Edit", "tool_input": {"file_path": "x"}}).new_content
    assert "circular import inside result" in str(exc_info.value)
    monkeypatch.undo()

    # Exit 3 again: an ImportError raised by the import machinery itself —
    # a meta-path finder that faults — escapes untranslated
    # (WR-hook-core-3): only the absent module is quarantined, not every
    # ImportError on the path. The finder faults for the module's own
    # name, whose caches the from-import consults are cleared first, as in
    # the phase above.
    monkeypatch.delitem(sys.modules, "vsdd.hooks.edits", raising=False)
    monkeypatch.delattr(vsdd.hooks, "edits", raising=False)

    class BoomFinder:
        def find_spec(self, name, path=None, target=None):
            if name == "vsdd.hooks.edits":
                raise ImportError("other")
            return None

    monkeypatch.setattr(sys, "meta_path", [BoomFinder(), *sys.meta_path])
    with pytest.raises(ImportError) as exc_info:
        make_ctx(project, {"tool_name": "Edit", "tool_input": {"file_path": "x"}}).new_content
    assert "other" in str(exc_info.value), exc_info.value


def test_tx_more_line(tmp_path):
    """1.4 row 5, WG1-rules-23: an implementer's row grants `explain` and the
    block carries the `More:` line; the holdout evaluator's row grants no
    such group and the line is left out."""
    project = helpers.make_project(tmp_path)
    blocking = (
        "from vsdd.hooks.model import Block\n"
        "def check(ctx, cfg):\n"
        "    return Block('fixture_block', 'the reason', 'the fix')\n"
    )
    entries = helpers.entries_for(
        ("fixture-more", "fixture_more", {"module": "vsdd.rules.fixture_more"})
    )
    helpers.rule_module("fixture_more", blocking)

    from vsdd.hooks import emit

    implementer = make_ctx(project, env_extra={"WHO": "impl"}, payload_overrides={
        "agent_type": "vsdd-factory:implementer", "agent_id": "a1",
    })
    assert emit._may_explain(implementer) is True
    holdout = make_ctx(project, payload_overrides={
        "agent_type": "vsdd-factory:holdout-evaluator", "agent_id": "a2",
    })
    assert emit._may_explain(holdout) is False

    code, out, err = helpers.run_hook(
        dict(helpers.payload("PreToolUse/bash-main.json"), cwd=str(project),
             agent_type="vsdd-factory:implementer"),
        "gate", entries=entries, env=base_env(project),
    )
    assert code == 10
    assert err.count("More: vsdd explain b-") == 1

    code, out, err = helpers.run_hook(
        dict(helpers.payload("PreToolUse/bash-main.json"), cwd=str(project),
             agent_type="vsdd-factory:holdout-evaluator"),
        "gate", entries=entries, env=base_env(project),
    )
    assert code == 10
    assert "More:" not in err
    assert "Why: the reason" in err and "Instead: the fix" in err


def test_tx_more_line_broken_policy(tmp_path, monkeypatch):
    """5.1: an unreadable policy keeps the line; a `vsdd` value that is no
    list and an unknown group grant nothing."""
    from vsdd.hooks import emit, policy

    project = helpers.make_project(tmp_path)

    def broken():
        raise policy.PolicyInvalid("no tables")

    monkeypatch.setattr(policy, "tables", broken)
    ctx = make_ctx(project, payload_overrides={"agent_type": "vsdd-factory:implementer"})
    assert emit._may_explain(ctx) is True  # the line as built

    monkeypatch.undo()
    row = policy.tables().row("vsdd-factory:implementer")
    bad = policy.PolicyRow(row.name, dict(row.data, vsdd="explain"), row.spike)
    assert policy.grants_tool_entry(bad, "explain") is False
    unknown = policy.PolicyRow(row.name, dict(row.data, vsdd=["nosuchgroup"]), row.spike)
    assert policy.grants_tool_entry(unknown, "explain") is False


def test_tx_grants_tool_entry_reads_own_walls():
    """WR-hook-core-15: the bound `Policy.grants_tool_entry` answers from its
    own instance's `[callers]`, never from the cached shipped tables — two
    Policies that differ only in their walls disagree, and the shipped read
    group (which grants `explain`) must not leak into either."""
    from vsdd.hooks import policy

    row = policy.PolicyRow("x", {}, False)
    empty = policy.Policy(walls={"callers": {"read": []}}, classes={})
    granting = policy.Policy(walls={"callers": {"read": ["explain"]}}, classes={})
    assert empty.grants_tool_entry(row, "explain") is False
    assert granting.grants_tool_entry(row, "explain") is True


# --- 3.5 own_worktrees ---------------------------------------------------------


def _project_with(project, agent_type, agent_id, cwd=None):
    return _HookProject.build(
        project, {"HOME": os.environ["HOME"]}, agent_type=agent_type, agent_id=agent_id,
        cwd=str(cwd or project),
    )


def test_tx_own_worktrees(tmp_path, monkeypatch):
    """3.5: `None` for every row but the spike row; for the spike row `()`,
    or the one resolved worktree of the runner's open ledger entry; faults
    answer as the plan's table does."""
    import vsdd.state

    project = helpers.make_project(tmp_path)

    # The shipped spike row is the only `None`-free row: the main row is None.
    main = _project_with(project, "", "")
    assert main.own_worktrees is None
    other = _project_with(project, "vsdd-factory:implementer", "agent-1")
    assert other.own_worktrees is None

    # The spike row with no ledger entry: ().
    assert _project_with(project, "vsdd-factory:spike-runner", "agent-1").own_worktrees == ()

    # An open entry naming the runner's worktree: the one resolved path.
    entry = {"agent": "agent-1", "verdict": "", "worktree": "spikes/open"}
    called = {}

    def fake_spike_entry(_project, agent_id, worktree):
        called["args"] = (agent_id, worktree)
        return dict(entry)

    monkeypatch.setattr(vsdd.state, "spike_entry", fake_spike_entry, raising=False)
    spike = _project_with(project, "vsdd-factory:spike-runner", "agent-1")
    worktrees = spike.own_worktrees
    assert called["args"] == ("agent-1", str(project))
    assert worktrees == (project.resolve() / "spikes" / "open",)

    # Computed once a call for each project: cached on the project object.
    spike.own_worktrees
    assert called["args"] == ("agent-1", str(project))

    # A verdict-set entry, another agent's entry, an empty worktree: ().
    for change in ({"verdict": "done"}, {"agent": "agent-2"}, {"worktree": ""}):
        monkeypatch.setattr(
            vsdd.state, "spike_entry",
            lambda *a, **k: dict(entry, **change), raising=False,
        )
        assert _project_with(project, "vsdd-factory:spike-runner", "agent-1").own_worktrees == (), change

    # No entry at all: ().
    monkeypatch.setattr(vsdd.state, "spike_entry", lambda *a, **k: None, raising=False)
    assert _project_with(project, "vsdd-factory:spike-runner", "agent-1").own_worktrees == ()

    # A ledger entry whose worktree key is missing or not a string: (),
    # never a KeyError or TypeError (WR-hook-core-15).
    for change in ({}, {"worktree": None}, {"worktree": 5}):
        monkeypatch.setattr(
            vsdd.state, "spike_entry",
            lambda *a, **k: dict({"agent": "agent-1", "verdict": ""}, **change), raising=False,
        )
        assert _project_with(project, "vsdd-factory:spike-runner", "agent-1").own_worktrees == (), change

    # A corrupt ledger: ().
    from vsdd.state.store import StoreCorrupt

    def corrupt(*a, **k):
        raise StoreCorrupt("corrupt", "torn")

    monkeypatch.setattr(vsdd.state, "spike_entry", corrupt, raising=False)
    assert _project_with(project, "vsdd-factory:spike-runner", "agent-1").own_worktrees == ()

    # No spike_entry name on the facade: ().
    monkeypatch.delattr(vsdd.state, "spike_entry", raising=False)
    assert _project_with(project, "vsdd-factory:spike-runner", "agent-1").own_worktrees == ()

    # A fault of the row is None: the tables fault through the project.
    from vsdd.hooks import policy

    def broken():
        raise policy.PolicyInvalid("nope")

    monkeypatch.setattr(policy, "tables", broken)
    assert _project_with(project, "vsdd-factory:spike-runner", "agent-1").own_worktrees is None


def test_tx_own_worktrees_row_not_ctx(tmp_path, monkeypatch):
    """3.5: the row is read through `policy.tables().row(agent_type)`, never
    `Ctx.row`: reading it from a Ctx's project must not recurse."""
    project = helpers.make_project(tmp_path)
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(project)
    payload["agent_type"] = "vsdd-factory:spike-runner"
    payload["agent_id"] = "agent-9"
    ctx = Ctx(payload, base_env(project), "gate", str(project))
    # Touching ctx.row first would recurse if own_worktrees read Ctx.row:
    assert ctx.row.name == "vsdd-factory:spike-runner"
    assert ctx.project.own_worktrees == ()


# --- 3.6 homes ------------------------------------------------------------


def test_tx_homes():
    """The manifest under `PLUGIN_ROOT` names `PLUGIN_NAME`; a written marker
    validates against `MARKER_SCHEMA`; `is_tool_program` reads the basename."""
    manifest = json.loads((caller.PLUGIN_ROOT / ".claude-plugin" / "plugin.json").read_text())
    assert manifest["name"] == caller.PLUGIN_NAME == "vsdd-factory"

    import vsdd.schema as schema

    marker = {
        "v": 1,
        "key": "a" * 32,
        "session_id": "sess_homes",
        "agent_id": "agent-1",
        "agent_type": "vsdd-factory:implementer",
        "cwd": "/tmp/work",
        "ts": "2026-11-27T01:02:03.456Z",
    }
    registry = schema.load_registry(caller.PLUGIN_ROOT / "schemas")
    assert schema.validate(marker, schema.json.loads(caller.MARKER_SCHEMA.read_text()), registry) == []

    assert caller.is_tool_program("vsdd") is True
    assert caller.is_tool_program("/a/b/vsdd") is True
    assert caller.is_tool_program("vsddx") is False
    assert caller.is_tool_program("") is False
    # The plugin root is this file's great-grandparent, not two up:
    assert (caller.PLUGIN_ROOT / "py" / "launch.sh").is_file()
    assert caller.PLUGIN_ROOT.name == "vsdd-factory"


def test_tx_homes_tie():
    """Each copy of a homed fact agrees with the core until HC-2 turns the
    copies into imports (WR-hook-core-9): the program test in liveness, and
    the plugin root spelled in dispatch and catalogue."""
    from vsdd.cli import dispatch
    from vsdd.hooks import liveness
    from vsdd.state import catalogue

    for program in ("vsdd", "/a/vsdd", "vsddx", ""):
        assert liveness._is_vsdd_program(program) == caller.is_tool_program(program)
    assert dispatch._PLUGIN_ROOT == caller.PLUGIN_ROOT
    assert catalogue._plugin_root() == caller.PLUGIN_ROOT
    assert caller.PLUGIN_ROOT.name == "vsdd-factory"


def test_tx_config_defaults_derived():
    """WR-config-set-F2-1: the model's DEFAULT_STRENGTH and DEFAULT_SCOPE
    are vsdd.config's public pair, the same objects — derived, not
    re-spelled. Break: a re-spelled literal that differs (a strength or
    scope changed in the configuration's home and not here) fails the
    identity."""
    import vsdd.config as config
    from vsdd.hooks import model

    assert model.DEFAULT_STRENGTH is config.DEFAULT_STRENGTH
    assert model.DEFAULT_SCOPE is config.DEFAULT_SCOPE


def test_tx_strength_spelling(tmp_path, monkeypatch):
    """WR-session-rules-C2-1: the locked branch reads `LOCKED_STRENGTH`, the
    defaults read `model.DEFAULT_STRENGTH`, and `RuleEntry.load` imports
    `module_name` — one spelling each, every part caught by its own break
    (WR-hook-core-4)."""
    import ast
    import importlib
    from pathlib import Path as _Path

    import vsdd.hooks.main as hook_main
    from vsdd.hooks import model as hook_model
    from vsdd.hooks.model import DEFAULT_STRENGTH, RuleEntry

    project = helpers.make_project(tmp_path)
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(project)
    ctx = Ctx(payload, base_env(project), "gate", str(project))

    locked = RuleEntry(id="step-results", on=(("PreToolUse", ("Bash",)),), kind="gate",
                       fail="closed", locked=True, module="vsdd.rules.fixture_any")
    (project / ".factory" / "factory.toml").write_text(
        'schema = 1\n[hooks.rules.custom]\n', encoding="utf-8"
    )
    assert hook_main._rule_cfg(locked, ctx).strength == "block"

    # The locked branch reads LOCKED_STRENGTH: patch it and the forced
    # strength follows.
    monkeypatch.setattr(hook_main, "LOCKED_STRENGTH", "advise")
    assert hook_main._rule_cfg(locked, ctx).strength == "advise"
    monkeypatch.undo()

    # Part 2: the configuration default IS model.DEFAULT_STRENGTH — patch the
    # name and an unlocked rule with no strength key follows it, so re-typing
    # 'block' in either place fails here (WR-hook-core-4).
    assert ctx.project.rule_config("custom").strength == DEFAULT_STRENGTH == "block"
    monkeypatch.setattr(hook_model, "DEFAULT_STRENGTH", "advise")
    assert ctx.project.rule_config("custom").strength == "advise"

    # The patched name reaches the two remaining paths (WR-hook-core-4):
    # a table with no strength key at all — [hooks.rules.auto-allow] with
    # scope only, the spelling auto-allow's row answers — and the
    # invalid-strength branch, which no configuration file can reach (the
    # loader's strength validation) and which the project's configuration
    # carries here as a stub.
    (project / ".factory" / "factory.toml").write_text(
        'schema = 1\n[hooks.rules.auto-allow]\nscope = "off"\n', encoding="utf-8"
    )
    fresh = make_ctx(project)
    assert fresh.project.rule_config("auto-allow") == hook_model.RuleConfig(
        "advise", {"scope": "off"}
    ), fresh.project.rule_config("auto-allow")

    class _StubConfig:
        def get(self, *keys):
            return {"custom": {"strength": "loud", "x": 1}}

    stubbed = make_ctx(project)
    stubbed.project._cache["config"] = _StubConfig()
    stubbed.project._cache["config_error"] = None
    stubbed.project._cache["_config_loaded"] = True
    assert stubbed.project.rule_config("custom") == hook_model.RuleConfig("advise", {"x": 1})
    monkeypatch.undo()

    # Undo restores the name: the same no-strength-key table reads 'block'
    # again through the name (the patched legs above fail if either place
    # re-types the literal).
    assert make_ctx(project).project.rule_config("auto-allow") == hook_model.RuleConfig(
        "block", {"scope": "off"}
    )

    # Part 2, the spelling itself: RuleConfig.strength's default is the name
    # DEFAULT_STRENGTH, not a string literal of it.
    source = _Path(hook_model.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    default_is_name = False
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == "RuleConfig":
            for statement in node.body:
                if isinstance(statement, ast.AnnAssign) and statement.target.id == "strength":
                    default_is_name = isinstance(statement.value, ast.Name) and (
                        statement.value.id == "DEFAULT_STRENGTH"
                    )
    assert default_is_name, "RuleConfig.strength's default is not the name DEFAULT_STRENGTH"

    # Part 3: RuleEntry.load imports through module_name — patch the property
    # and the imported name follows, so re-spelling the default module in
    # load() fails here (WR-hook-core-4).
    seen = {}

    class FakeModule:
        check = staticmethod(lambda ctx, cfg: None)

    def fake_import(name, *args, **kwargs):
        seen["name"] = name
        return FakeModule()

    monkeypatch.setattr(
        RuleEntry, "module_name",
        property(lambda self: "vsdd.rules.patched"),
    )
    entry = RuleEntry(id="x", on=(("PreToolUse", ("Bash",)),), kind="gate", fail="closed")
    monkeypatch.setattr(importlib, "import_module", fake_import)
    entry.load()
    assert seen["name"] == "vsdd.rules.patched"
