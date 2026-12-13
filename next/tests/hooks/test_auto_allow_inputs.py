"""The inputs of the auto-allow rule (plan widen wave 1 ``auto-allow.md``
5.1 and 7): the scopes and configured commands by hand from the spec, the
option tables word for word, the cases where the rule cannot measure, the
ties to the spec's tables and to ORCH-2's grammar, and the corpus of
ordinary commands of seam 1."""

from __future__ import annotations

import json
import os
import sys
import tomllib
from pathlib import Path

import pytest

from tests.design import design_path
from tests.hooks import runner_helpers as helpers
import tests.hooks.test_auto_allow_rows as rows_test
from vsdd.hooks.model import Ctx, RuleConfig
from vsdd.hooks.registry import RULES, TOOL_ATOMS
from vsdd.rules import auto_allow as AA
from vsdd.rules.auto_allow import FAMILY, GIT, READ, _words, read_command

ROW = next(row for row in RULES if row.id == "auto-allow")


@pytest.fixture()
def project(tmp_path, monkeypatch):
    """One case project at ``extended``, with the stand-in providers."""
    rows_test._write_standin_tree(tmp_path / "standin-plugin")
    rows_test._install_standin(monkeypatch, tmp_path / "standin-plugin")
    root, worktree = rows_test.make_case_project(tmp_path, "extended")
    return tmp_path, root, worktree


@pytest.fixture()
def world_rows(tmp_path, monkeypatch):
    """The rows test's world: the stand-in tree, the case project, a second
    project, the monkeypatch."""
    rows_test._write_standin_tree(tmp_path / "standin-plugin")
    root, worktree = rows_test.make_case_project(tmp_path, "core")
    other = rows_test._second_project(tmp_path)
    return tmp_path, tmp_path / "standin-plugin", root, worktree, other, monkeypatch


def _ctx(project_tuple, tool, tool_input, caller="vsdd-factory:implementer"):
    _tmp, root, _worktree = project_tuple
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "session_id": "s",
        "cwd": str(root),
        "permission_mode": "default",
        "tool_input": tool_input,
    }
    if caller:
        payload["agent_type"] = caller
        payload["agent_id"] = "a"
    judged = ["write-scopes", "gate-guard", "merge-guard", "read-walls", "secrets"]
    env = {"VSDD_FACTORY_ROOT": str(root), "AA_JUDGING": json.dumps(judged)}
    return Ctx(payload, env, "gate", str(root))


def _check(project_tuple, tool, tool_input, scope, caller="vsdd-factory:implementer"):
    return AA.check(
        _ctx(project_tuple, tool, tool_input, caller),
        RuleConfig(options={"scope": scope}),
    )


# --- test_examples -----------------------------------------------------------


def test_examples(project):
    """By hand from the spec: the nine pairs of configured scope and row
    scope; the configured command's exact, extended and refused forms; the
    component's test; the operands of the read form."""
    bash = {"command": "pytest -q"}
    # The nine pairs of configured scope and row scope: the vsdd row is at
    # off, the command row at core, the read form at extended.
    assert _check(project, "Bash", {"command": "vsdd status"}, "off") is not None
    assert _check(project, "Bash", {"command": "vsdd status"}, "core") is not None
    assert _check(project, "Bash", {"command": "vsdd status"}, "extended") is not None
    assert _check(project, "Bash", bash, "off") is None
    assert _check(project, "Bash", bash, "core") is not None
    assert _check(project, "Bash", bash, "extended") is not None
    read_cat = {"command": "cat src"}
    assert _check(project, "Bash", read_cat, "extended") is None  # the root is no worktree
    lead = "cd '%s' && " % project[2]
    in_worktree = {"command": "%scat src" % lead}
    assert _check(project, "Bash", in_worktree, "off") is None
    assert _check(project, "Bash", in_worktree, "core") is None
    assert _check(project, "Bash", in_worktree, "extended") is not None
    # The exact configured string, an argument more, a token short, a fused.
    assert _check(project, "Bash", bash, "core") is not None
    assert _check(project, "Bash", {"command": "pytest -q tests/x.py"}, "core") is not None
    assert _check(project, "Bash", {"command": "pytest"}, "core") is None
    assert _check(project, "Bash", {"command": "pytest -qx"}, "core") is None
    # An empty and an absent command; a non-plain string exact and a word more.
    assert _check(project, "Bash", {"command": "cat build/report.xml"}, "extended") is None
    empty = project[1] / ".factory" / "factory.toml"
    empty.write_text(
        empty.read_text(encoding="utf-8") + 'docs_check = ""\n', encoding="utf-8"
    )
    assert _check(project, "Bash", {"command": "echo hi"}, "extended") is None
    non_plain = "cat build/report.xml 2>&1"
    empty.write_text(
        empty.read_text(encoding="utf-8").replace(
            'docs_check = ""\n', 'docs_check = "cat build/report.xml 2>&1"\n'
        ),
        encoding="utf-8",
    )
    assert _check(project, "Bash", {"command": non_plain}, "extended") is not None
    assert _check(project, "Bash", {"command": non_plain + " extra"}, "extended") is None
    # The component's own commands, different from the top-level ones: cargo
    # test is a core test command, cargo clippy an extended lint (WR-6, part
    # 1); the multi-call build matches after a leading cd and never from a
    # word that only begins like cd (WR-2, WR-6, part 2).
    empty.write_text(
        empty.read_text(encoding="utf-8")
        + '[[component]]\nname = "client"\n[component.commands]\n'
        + 'test = "cargo test"\nlint = "cargo clippy"\n'
        + 'build = "npm ci && npm run build"\n'
        + '\n[[component]]\nname = "server"\n[component.commands]\n'
        + 'build = "cd \'%s\' && npm ci"\n' % project[2],
        encoding="utf-8",
    )
    assert _check(project, "Bash", bash, "core") is not None
    assert _check(project, "Bash", {"command": "cargo test"}, "core") is not None
    assert _check(project, "Bash", {"command": "cargo clippy"}, "extended") is not None
    assert _check(project, "Bash", {"command": "cargo clippy"}, "core") is None
    multi = "npm ci && npm run build"
    assert _check(project, "Bash", {"command": multi}, "extended") is not None
    cd_lead = "cd '%s' && " % project[2]
    assert (
        _check(project, "Bash", {"command": cd_lead + multi}, "extended") is not None
    )
    cd_src = "cd '%s/src' && " % project[2]
    assert _check(project, "Bash", {"command": cd_src + multi}, "extended") is None
    assert (
        _check(project, "Bash", {"command": "cdk && " + multi}, "extended") is None
    )
    # the joiner is part of the match: a pipe is not the configured "&&" (WR-2)
    assert (
        _check(project, "Bash", {"command": "npm ci | npm run build"}, "extended")
        is None
    )
    # a string that begins with its own cd matches the whole text, call for
    # call (WR-2)
    prepared = "cd '%s' && npm ci" % project[2]
    assert _check(project, "Bash", {"command": prepared}, "extended") is not None
    assert (
        _check(project, "Bash", {"command": prepared + " extra"}, "extended") is None
    )
    # Operands: src, ., absolute inside, a link out; .. leaves the worktree.
    worktree = project[2]
    link = worktree / "link-out"
    if not link.exists():
        link.symlink_to("/etc")
    lead = "cd '%s' && " % worktree
    for good in ("cat src", "cat .", "cat '%s'" % worktree, "cat '%s/src'" % worktree):
        assert _check(project, "Bash", {"command": "%scat %s" % (lead, good)},
                      "extended") is not None, good
    for bad in ("cat ..", "cat ../", "cat /etc", "cat link-out"):
        assert _check(project, "Bash", {"command": "%scat %s" % (lead, bad)},
                      "extended") is None, bad


# --- the edit literal through a symlinked directory (WR-C1-2) --------------------


def test_edit_literal_through_symlinked_holder(project):
    """The project reached through a symlinked directory: the edit permit
    stands, the literal's directories measured resolved while its last part
    stays as typed. The break is the wholly unresolved literal, which answers
    ``None`` on the aliased path."""
    _tmp, root, worktree = project
    holder = root.parent
    alias = holder.parent / ("alias-" + holder.name)
    if not alias.is_symlink():
        alias.symlink_to(holder)
    literal = alias / root.name / ".worktrees" / "S-1.02" / "src" / "lib.rs"
    permit = _check(project, "Edit", {"file_path": str(literal)}, "core")
    assert permit is not None and "auto-allow (core): edit" in permit.reason
    # the link's own name is still refused: <root>/link-in points inside, its
    # name is not a worktree path (WR-4, part 7)
    through_link = root / "link-in"
    assert _check(project, "Edit", {"file_path": str(through_link)}, "core") is None
    assert (worktree / "src" / "lib.rs").exists()
    # and so is a directory link under the project that points into the
    # worktree: the literal's directories below the root are as typed, so
    # <root>/dirlink/lib.rs is measured beside dirlink, not where the link
    # resolves (WR-C2-1)
    dirlink = root / "dirlink"
    if not dirlink.is_symlink():
        dirlink.symlink_to(worktree / "src")
    through_dirs = dirlink / "lib.rs"
    assert (worktree / "src" / "lib.rs").exists()
    assert _check(project, "Edit", {"file_path": str(through_dirs)}, "core") is None


@pytest.mark.parametrize("kind", ["dirlink", "leaf"])
def test_edit_literal_no_ancestor_anchors(project, kind):
    """A link placed outside the project that points into it permits no edit
    (WR-4, part 7; the confirming read of widen-auto-allow-r3): the literal's
    ancestors name no project root, so it is measured wholly as typed and
    names the file outside the worktree, though the file itself resolves in.
    The break is a realpath of the unanchored literal — of the whole, or of
    the parent with the last part rejoined — which reads the file inside the
    worktree and permits: the whole realpath fails both cases, the parent's
    only the one through the directory link."""
    _tmp, _root, worktree = project
    outside = _tmp / "outside"
    outside.mkdir(exist_ok=True)
    dirlink = outside / "dirlink"
    if not dirlink.is_symlink():
        dirlink.symlink_to(worktree / "src")
    leaflink = outside / "leaf.rs"
    if not leaflink.is_symlink():
        leaflink.symlink_to(worktree / "src" / "lib.rs")
    assert (worktree / "src" / "lib.rs").exists()
    literal = dirlink / "lib.rs" if kind == "dirlink" else leaflink
    assert _check(project, "Edit", {"file_path": str(literal)}, "core") is None, literal


# --- the cross fixtures' scope (WR-auto-allow-8) -------------------------------


def test_cross_fixtures_run_the_rule_at_core(tmp_path):
    """The project the cross fixtures build, with the scope they write, reads
    ``core``: the proof this suite can carry while the cross tests are
    collected only when the unit is stacked (WR-auto-allow-8). The break is
    the append-if-absent guard, which leaves the ``scope = \"off\"`` that
    ``vsdd init`` wrote standing."""
    from tests.cross import test_session_rules__auto_allow as session_rules
    from tests.cross import test_walls_write__auto_allow as walls_write

    for root in (
        walls_write._project(tmp_path / "walls")[0],
        session_rules._surveyed(tmp_path / "session").root,
    ):
        body = (root / ".factory" / "factory.toml").read_text(encoding="utf-8")
        assert 'scope = "core"' in body, body
        ctx = Ctx(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Edit",
                "session_id": "s",
                "cwd": str(root),
                "permission_mode": "default",
                "tool_input": {"file_path": str(root / ".factory" / "factory.toml")},
            },
            {"VSDD_FACTORY_ROOT": str(root)},
            "gate",
            str(root),
        )
        assert ctx.project.rule_config("auto-allow").options == {"scope": "core"}


# --- test_words ----------------------------------------------------------------


def test_words():
    """``_words`` on each table: a listed word passes, an unlisted one refuses,
    a value that is missing refuses."""
    split = _words(("-rn", "todo", "src"), READ["grep"])
    assert split == (("todo", "src"), ())
    assert _words(("--unified=3", "f"), GIT["diff"]) == (("f",), ())
    assert _words(("-n", "5"), GIT["log"]) == ((), ("5",))
    assert _words(("-m",), GIT["commit"]) is None  # the value is missing
    assert _words(("--no-verify",), GIT["commit"]) is None  # unlisted
    assert _words(("-q",), GIT["add"]) is None  # a letter outside the clusters
    # a long word is no cluster bundle, though a prefix abbreviates in git
    # itself (WR-12); the listed long words stand
    assert _words(("--q",), GIT["commit"]) is None
    assert _words(("--u",), GIT["add"]) is None
    assert _words(("--all",), GIT["commit"]) == ((), ())
    assert _words(("-20",), READ["head"]) == ((), ())
    assert _words(("src",), READ["ls"]) == (("src",), ())
    assert _words(("--lines=5",), READ["head"]) == ((), ())
    assert _words(("-delete",), READ["find"]) is None


# --- test_config, test_policy ----------------------------------------------------


def test_config(world_rows, monkeypatch):
    """A scope outside ``SCOPES`` permits nothing (it never defaults to
    ``core``) and is logged as ``config.invalid`` by the core; a registered
    scope is no unknown rule."""
    _tmp, plugin_root, root, _worktree, _other, _monkeypatch = world_rows
    rows_test._install_standin(monkeypatch, plugin_root)
    config = root / ".factory" / "factory.toml"
    commands_block = "\n[commands]\ntest = \"pytest -q\"\n"
    config.write_text(
        "schema = 1\n[hooks.rules.auto-allow]\nscope = 'banana'\n" + commands_block,
        encoding="utf-8",
    )
    payload = {
        "hook_event_name": "SessionStart",
        "session_id": "s",
        "cwd": str(root),
    }
    code, out, err = helpers.run_hook(payload, "brief", entries=(), env={
        "VSDD_FACTORY_ROOT": str(root),
        "VSDD_EVENTS_DIR": str(root / ".factory" / "events"),
    })
    assert code == 0, err
    assert "the project configuration is invalid" in out and "banana" in out, out
    assert "unknown rules" not in out, out
    judged = ["write-scopes", "gate-guard", "merge-guard", "read-walls", "secrets"]
    ctx = Ctx(
        {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(root),
         "tool_input": {"command": "pytest -q"}},
        {"VSDD_FACTORY_ROOT": str(root), "AA_JUDGING": json.dumps(judged)},
        "gate", str(root),
    )
    assert AA.check(ctx, RuleConfig(options={"scope": "banana"})) is None
    # The same call is approved once the scope is a registered one.
    config.write_text(
        "schema = 1\n[hooks.rules.auto-allow]\nscope = 'core'\n" + commands_block,
        encoding="utf-8",
    )
    ctx = Ctx(
        {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(root),
         "tool_input": {"command": "pytest -q"}},
        {"VSDD_FACTORY_ROOT": str(root), "AA_JUDGING": json.dumps(judged)},
        "gate", str(root),
    )
    assert AA.check(ctx, RuleConfig(options={"scope": "core"})) is not None


def test_policy(world_rows, monkeypatch):
    """A policy table that does not load leaves ``check`` as
    ``PolicyInvalid`` — the rule's crash, ``rule.error`` at fail ``open`` —
    and the runner stays at exit 0."""
    import vsdd.hooks.policy as policy_module
    from vsdd.hooks.policy import PolicyInvalid

    _tmp, plugin_root, root, _worktree, _other, _monkeypatch = world_rows

    def broken():
        raise PolicyInvalid("the walls table is missing")

    monkeypatch.setattr(policy_module, "tables", broken)
    ctx = Ctx(
        {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(root),
         "tool_input": {"command": "vsdd status"}},
        {"VSDD_FACTORY_ROOT": str(root)}, "gate", str(root),
    )
    with pytest.raises(PolicyInvalid):
        AA.check(ctx, RuleConfig(options={"scope": "off"}))
    monkeypatch.setattr(AA, "_plugin", lambda: None)
    rows_test._install_standin(monkeypatch, plugin_root)
    with pytest.raises(PolicyInvalid):
        AA.check(ctx, RuleConfig(options={"scope": "off"}))
    monkeypatch.undo()
    rows_test._install_standin(monkeypatch, plugin_root)
    monkeypatch.setattr(AA, "_plugin", lambda: None)
    code, out, err = helpers.run_hook(
        {"hook_event_name": "PreToolUse", "tool_name": "Bash", "session_id": "s",
         "cwd": str(root), "permission_mode": "default",
         "tool_input": {"command": "git -C %s status --short" % worktree_of(root)}},
        "gate",
        entries=(ROW,),
        env={"VSDD_FACTORY_ROOT": str(root), "AA_JUDGING": "[]"},
    )
    assert code == 0, err


def worktree_of(root: Path) -> Path:
    return Path(root) / ".worktrees" / rows_test.STORY


# --- test_never_raises ------------------------------------------------------------


@pytest.mark.parametrize("tool_input", [
    {},
    {"command": None},
    {"command": 42},
    {"command": "x" * 9000},
    {"file_path": None},
    {"name": None},
    {"name": 7},
    "not a dict",
    [1, 2],
])
def test_never_raises(project, tool_input):
    """Whatever the payload holds, ``check`` returns and permits nothing: a
    command, file path or name absent or no string, ``tool_input`` no object,
    a text over the cap."""
    for tool, scope in (("Bash", "extended"), ("Read", "extended"),
                        ("Edit", "extended"), ("Workflow", "extended")):
        assert _check(project, tool, tool_input, scope) is None


def test_absent_providers(project, monkeypatch):
    """With the gate-guard module absent the rows that read it permit nothing,
    quietly; with ``Ctx.judges`` absent a row that needs it crashes (the one
    unhandled ``AttributeError``), never a silent no. Absence is made with
    ``None`` in ``sys.modules`` (WR-7, part 2): a plain ``pop`` would re-import
    the real module where the stack carries one."""
    monkeypatch.setitem(sys.modules, "vsdd.rules.gate_guard", None)
    import vsdd.hooks.model as model_module

    assert _check(project, "Read", {"file_path": str(project[1])}, "extended") is None
    assert _check(project, "Bash", {"command": "vsdd status"}, "off") is None
    _tmp, plugin_root, _root = project
    rows_test._install_standin(monkeypatch, plugin_root)
    if hasattr(model_module.Ctx, "judges"):
        monkeypatch.delattr(model_module.Ctx, "judges")
    with pytest.raises(AttributeError):
        _check(project, "Edit", {"file_path": "x"}, "core")


def test_recursive_reader_without_product_classes(project, monkeypatch):
    """Without ``[_product].precedence`` the rule cannot measure the
    recursive-reader limit, so a recursive reader is refused while a plain
    one stands (5.1; WR-10, part 1). The break is ``_product_classes``
    returning ``()``, which allowed what it could not measure."""
    import vsdd.hooks.policy as policy_module
    from vsdd.hooks.policy import Policy

    _tmp, _root, worktree = project
    real = policy_module.tables()
    monkeypatch.setattr(
        policy_module, "tables", lambda: Policy(walls=real.walls, classes={})
    )
    lead = "cd '%s' && " % worktree
    assert (
        _check(project, "Bash", {"command": "%sgrep -rn TODO src" % lead}, "extended")
        is None
    )
    assert (
        _check(project, "Bash", {"command": "%scat src/lib.rs" % lead}, "extended")
        is not None
    )


def test_unexpected_provider_errors(project, monkeypatch):
    """The providers' promises are trusted: when one raises against them,
    ``check``'s own handling answers ``None`` (5.1; WR-10, parts 2 to 5) — no
    handler of the rule hides a broken provider as a quiet no-permission."""
    import vsdd.hooks.caller as caller_module
    import vsdd.hooks.policy as policy_module

    standin = sys.modules["vsdd.rules.gate_guard"]

    def boom(*arguments):
        raise RuntimeError("against the promise")

    # gate_guard.tool_call raises (P12 says it raises nothing)
    real_tool_call = standin.tool_call
    monkeypatch.setattr(standin, "tool_call", boom)
    assert _check(project, "Bash", {"command": "vsdd status"}, "off") is None
    monkeypatch.setattr(standin, "tool_call", real_tool_call)

    # caller.is_vsdd_call raises
    real_is_vsdd_call = caller_module.is_vsdd_call
    monkeypatch.setattr(caller_module, "is_vsdd_call", boom)
    assert _check(project, "Bash", {"command": "vsdd status"}, "off") is None
    assert _check(project, "Bash", {"command": "pytest -q"}, "core") is None
    monkeypatch.setattr(caller_module, "is_vsdd_call", real_is_vsdd_call)

    # the configuration reader raises
    def broken_tables():
        raise ValueError("walls broke another way")

    monkeypatch.setattr(policy_module, "tables", broken_tables)
    assert _check(project, "Bash", {"command": "pytest -q"}, "core") is None
    monkeypatch.undo()
    rows_test._install_standin(monkeypatch, project[0] / "standin-plugin")

    ctx = _ctx(project, "Bash", {"command": "pytest -q"})

    class _BrokenConfig:
        def get(self, key, default=None):
            raise RuntimeError("against the promise")

    ctx.project.config  # the one load, then the broken reader stands in
    ctx.project._cache["config"] = _BrokenConfig()
    assert AA.check(ctx, RuleConfig(options={"scope": "core"})) is None


# --- test_ties --------------------------------------------------------------------


def test_ties():
    """The typed views are tied to their sources: ``FAMILY`` to the
    command-families table, the row's ``on`` to the tools of the rules
    table with each an atom of ``TOOL_ATOMS`` (six of the built-in part, four
    of the web and research rows rules-secrets added, the search tools Grep
    and Glob the round fix-wave-read-permits joined), the
    argument grammar to ORCH-2's, on texts without ``"``, ``&``, ``|``,
    ``>`` (F3) — the program by ORCH-701's permit law, the bare word or the
    plugin's own ``bin/vsdd`` — and the scope list to the configuration's
    and to ``init --auto-allow``'s (WR-15)."""
    families = tomllib.loads(
        design_path("tables/command-families.toml").read_text(
            encoding="utf-8"
        )
    )["families"]
    for sub, family in FAMILY.items():
        text = families.get(family, "")
        assert sub in text, (sub, family, text)

    rules = tomllib.loads(
        design_path("tables/rules.toml").read_text(encoding="utf-8")
    )["rules"]["auto-allow"]
    # the row's whole tools list: the round fix-wave-read-permits joined the
    # search tools Grep and Glob to it
    tools = rules["tools"]
    my_atoms = {atom for pair in ROW.on for atom in pair[1]}
    assert set(tools) == my_atoms, (tools, my_atoms)
    assert all(atom in TOOL_ATOMS for atom in my_atoms)
    for pair in ROW.on:
        assert pair[0] == "PreToolUse"

    import argparse

    from vsdd.config import _AUTO_ALLOW_SCOPES
    from vsdd.state import cmd_init

    assert AA.SCOPES == _AUTO_ALLOW_SCOPES
    parser = argparse.ArgumentParser()
    cmd_init._configure(parser)
    action = next(a for a in parser._actions if "--auto-allow" in a.option_strings)
    assert tuple(action.choices) == AA.SCOPES

    from vsdd.hooks.caller import is_vsdd_call

    for text in _grammar_texts():
        if any(char in text for char in ('"', "&", "|", ">")):
            continue
        parsed = read_command(text)
        mine = (
            parsed is not None
            and len(parsed) == 1
            and _permit_takes(parsed[0].program)
            and not parsed[0].dup
        )
        command = _vsdd_parse(text)
        assert mine == is_vsdd_call(command), text


def _grammar_texts():
    """Every text of a small alphabet up to three tokens over a ``vsdd`` call:
    a program that is ``vsdd`` or a path to it, arguments of the bare and
    quoted forms, separators of spaces."""
    words = ["vsdd", "./vsdd", "/bin/vsdd", str(helpers.PLUGIN / "bin" / "vsdd"),
             "-C", "x", "'y z'", "--o='1'", "b=c", "'a b'"]
    texts = []
    for first in words:
        for second in words:
            texts.append(f"{first} {second}")
            for third in ("x", "'y z'", "-1"):
                texts.append(f"{first} {second} {third}")
    return texts


def _vsdd_parse(text: str):
    from vsdd.hooks import shell

    return shell.parse(text, os.getcwd())


def _permit_takes(program: str) -> bool:
    """ORCH-701's permit law, spelled here on its own: the bare word
    ``vsdd``, or a path whose real path — taken from the directory
    ``_vsdd_parse`` parses at when it is relative — is the plugin's own
    ``bin/vsdd``. No other file named ``vsdd`` (co-final-product-20-C1-2)."""
    if program == "vsdd":
        return True
    resolved = os.path.realpath(os.path.join(os.getcwd(), program))
    return resolved == os.path.realpath(helpers.PLUGIN / "bin" / "vsdd")


# --- test_corpus ------------------------------------------------------------------


def test_corpus(tmp_path, monkeypatch):
    """Every corpus entry of seam 1, as its own caller, with this unit's row:
    exit 0 and no ``rule.error`` of this rule."""
    from tests.hooks.test_ordinary_commands import corpus

    rows_test._write_standin_tree(tmp_path / "standin-plugin")
    rows_test._install_standin(monkeypatch, tmp_path / "standin-plugin")
    root, worktree = rows_test.make_case_project(tmp_path, "extended")
    entries = corpus(root=str(root), wt=str(worktree))
    assert entries
    for entry in entries:
        payload = helpers.payload("PreToolUse/bash-main.json")
        payload["cwd"] = str(root if entry["where"] == "root" else worktree)
        payload["tool_input"] = {"command": entry["command"]}
        if entry["caller"]:
            payload["agent_type"] = entry["caller"]
            payload["agent_id"] = "aa-corpus"
        else:
            payload.pop("agent_type", None)
            payload.pop("agent_id", None)
        code, out, err = helpers.run_hook(
            payload, "gate", entries=(ROW,),
            env={"VSDD_FACTORY_ROOT": str(root),
                 "VSDD_EVENTS_DIR": str(root / ".factory" / "events")},
        )
        errors = [
            line for line in (root / ".factory" / "events").glob("*")
            if "auto-allow" in line.read_text(encoding="utf-8") and "rule.error" in line.read_text(encoding="utf-8")
        ]
        assert code == 0, (entry["name"], err)
        assert not errors, (entry["name"], errors)


# --- widen-prelude-r5-C1-1: the auto-allow twin of the gate-guard bash rows ---

def test_widen_c1_1_clerk_relays_pass_and_mark_with_auto_allow_aboard(tmp_path):
    """The auto-allow twin of test_gate_guard_bash's apostrophe rows: with the
    shipped auto-allow row judging beside the gate-guard row, the clerk's
    relayed lines in a project at <tmp>/Bob's é x/factory-project are still
    allowed and marked under that project, and the closed-surface rows still
    refuse. A plain `vsdd` call whose argument is the joined form is permitted
    by is_vsdd_call — the hook core's own reading of a vsdd call, which the
    rule asks through _is_plain_vsdd; the command forms read no joined word,
    their reader ends a token at the first closing quote (ORCH-2's one-quote
    rule) and the decoder takes a single-quoted token of one run only, so a
    command of another program holding a joined word is asked, never
    auto-allowed (fix-hook-caller-C1-1) (widen-prelude-r5-C1-1)."""
    from tests.hooks.test_runner import base_env, bash_call

    gate_guard = next(row for row in RULES if row.id == "gate-guard")
    project = helpers.make_project(tmp_path / "Bob's é x")
    word = "'" + str(project).replace("'", "'\\''") + "'"
    for template in (
        "vsdd -C {word} status --json",
        "vsdd -C {word} story deliver --run r1 --wait 540 --json",
    ):
        payload = bash_call(project, template.format(word=word))
        payload["agent_id"] = "agent-aa"
        payload["agent_type"] = "vsdd-factory:clerk"
        env = base_env(project)
        code, out, err = helpers.run_hook(
            payload, "gate", entries=(gate_guard, ROW), env=env)
        assert code == 0, err
        markers = helpers.root_markers(project)
        assert markers, template  # marked under that project
    before = len(helpers.root_markers(project))
    for command in (
        "vsdd survey 'a'\\''b'&& id",
        "vsdd survey \\",
        "vsdd survey 'a'\\''b",
        "vsdd survey '\\''",
        "vsdd survey a\\b",
    ):
        payload = bash_call(project, command)
        payload["agent_id"] = "agent-aa"
        payload["agent_type"] = "vsdd-factory:clerk"
        code, out, err = helpers.run_hook(
            payload, "gate", entries=(gate_guard, ROW),
            env=base_env(project))
        assert code == 10, (command, err)
        assert "gate-guard/tool_only" in err, (command, err)
    assert len(helpers.root_markers(project)) == before  # no marker from a blocked call
