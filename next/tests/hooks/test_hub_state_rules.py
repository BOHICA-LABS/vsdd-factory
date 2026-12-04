"""The rules and the hook core at a hub (plan widen/wave-4/hub-state.md 3.9,
the ``h`` rows of section 7, row 13 of 1.4): the member's ``[paths]`` class
its tree, ``merge-guard`` guards the union of the guarded names, the
entries' ``commands`` join ``auto-allow``'s configured ones, and the
fingerprint digests ``[repo]`` — each with its blocked twin."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

from tests.hooks.runner_helpers import run_hook
from tests.hooks.test_runner import base_env
from tests.unit.hub_project import make_hub
from vsdd.hooks.registry import RULES

IMPLEMENTER = "vsdd-factory:implementer"

API = "repos/api"


def _git(root, *args: str) -> str:
    import subprocess

    done = subprocess.run(
        ["git", "-c", "user.email=factory@example.test",
         "-c", "user.name=Factory Test", *args],
        cwd=root, capture_output=True, text=True, check=True,
    )
    return done.stdout


def _entry_docs_override(hub: Path, name: str, docs: str, release: str = "",
                         commands: str = "") -> None:
    """One entry's own ``paths.docs`` (and optionally ``release`` and
    ``commands``) written into its ``[[repo]]`` block — the person's edit
    the view reads whole (D2)."""
    text = (hub / ".factory" / "factory.toml").read_text(encoding="utf-8")
    head, _, tail = text.partition("[[repo]]")
    # the api block is the first entry; the tail carries the entries alone
    old_docs = 'docs = ["README.md", "CLAUDE.md"]'
    assert old_docs in tail
    tail = tail.replace(old_docs, f'docs = ["{docs}"]', 1)
    if release:
        old_release = 'release = "main"'
        assert old_release in tail
        tail = tail.replace(old_release, f'release = "{release}"', 1)
    if commands:
        anchor = "branches = {integration = \"main\", protected = [\"main\"], release = \"main\"}"
        assert anchor in tail
        tail = tail.replace(anchor, anchor + f"\ncommands = {{lint = \"{commands}\"}}", 1)
    (hub / ".factory" / "factory.toml").write_text(head + "[[repo]]" + tail,
                                                   encoding="utf-8")


def test_h_classes(tmp_path):
    """Row 13: an edit in a member's story worktree is classed by the
    member's ``[paths]``, not the top level's."""
    hub = make_hub(tmp_path)
    _entry_docs_override(hub, "api", "*.md")
    from vsdd.config import load
    from vsdd.project import path_class
    from vsdd.state import worktrees as WT

    head = _git(hub / API, "rev-parse", "HEAD").strip()
    tree = WT.create_story(hub, "S-1.01", "story/S-1.01", head, repo="api")
    (tree / "foo.md").write_text("note\n", encoding="utf-8")
    config = load(hub / ".factory" / "factory.toml")
    # the hook passes the project's configuration and the worktree as root
    assert path_class(tree / "foo.md", root=tree, config=config) == "docs"
    # the top level's own classes stand for the hub's own tree
    (hub / "notes").mkdir(exist_ok=True)
    (hub / "notes" / "hub.md").write_text("hub\n", encoding="utf-8")
    assert path_class(hub / "notes" / "hub.md", root=hub,
                      config=config) == "source"

    # The runner leg: an Edit of the member's docs file through the hook
    # runner is blocked by the class the member's own [paths] gives it (the
    # implementer's grants are source and manifests, never docs), and the
    # twin — an Edit of the member's source beside it — passes. The break
    # these hold: the member view dropped in path_class, foo.md falls to
    # the top level's source and the blocked leg passes with it.
    from vsdd.hooks.registry import RULES as _RULES

    scopes = next(row for row in _RULES if row.id == "write-scopes")

    def _edit(target: Path) -> tuple[int, str, str]:
        payload = {
            "hook_event_name": "PreToolUse",
            "tool_name": "Edit",
            "session_id": "hub-rules",
            "agent_type": IMPLEMENTER,
            "cwd": str(tree),
            "tool_input": {"file_path": str(target),
                            "old_string": "note", "new_string": "jote"},
        }
        return run_hook(payload, "gate", entries=(scopes,),
                        env=base_env(hub))

    (tree / "app.py").write_text("VALUE = 'api'\n", encoding="utf-8")
    code, out, err = _edit(tree / "foo.md")
    assert code == 10, (out, err)
    assert "blocked" in err, (out, err)
    assert "docs" in err, (out, err)
    code, out, err = _edit(tree / "app.py")
    assert code == 0, (out, err)
    assert "blocked" not in err, (out, err)


def test_h_guard(tmp_path):
    """Row 13: ``merge-guard`` guards the union of the top level's and
    every entry's guarded names (D6: a superset, never a miss)."""
    hub = make_hub(tmp_path)
    _entry_docs_override(hub, "api", "README.md", release="longterm")
    from tests.unit.story_ready import run_vsdd

    code, out, err = run_vsdd(hub, "config", "set", "branches.integration",
                              "trunk", environ={"HOME": str(tmp_path)})
    assert code == 0, (out, err)
    from vsdd.config import load
    from vsdd.rules.merge_guard import _branch_names

    project = SimpleNamespace(config=load(hub / ".factory" / "factory.toml"))
    names = _branch_names(project)
    assert names == ("trunk", "develop", "main", "longterm"), names

    # the rule through the hook runner: a commit on a guarded name is
    # blocked — at the hub root (the integration branch) and in the member
    # (its main, guarded through the entries' union, D6) — and the ordinary
    # read passes (the blocked twin: the guard dropped, both run)
    guard = next(row for row in RULES if row.id == "merge-guard")
    for cwd in (hub, hub / "repos/api"):
        code, _out, err = _bash(hub, cwd, "git commit --allow-empty -m x",
                                entries=(guard,))
        assert code == 10, (cwd, err)
        assert "vsdd-factory blocked" in err, err
        code, out, err = _bash(hub, cwd, "git status --short",
                               entries=(guard,))
        assert code == 0, (cwd, err)
        assert "blocked" not in err, (out, err)


def _bash(root, cwd, command: str, *, entries, agent_type=IMPLEMENTER):
    """One gate call of one real rule row over one Bash payload."""
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "session_id": "hub-rules",
        "agent_type": agent_type,
        "cwd": str(cwd),
        "tool_input": {"command": command},
    }
    return run_hook(payload, "gate", entries=entries, env=base_env(root))


def test_h_command(tmp_path):
    """Row 13: the entries' ``commands`` join ``auto-allow``'s configured
    ones; the grant names the command as the configuration carries it."""
    hub = make_hub(tmp_path)
    from tests.unit.story_ready import run_vsdd

    code, out, err = run_vsdd(hub, "config", "set", "commands.test", "true",
                              environ={"HOME": str(tmp_path)})
    assert code == 0, (out, err)
    _entry_docs_override(hub, "api", "README.md",
                         commands="make lint --quiet")
    from vsdd.config import load
    from vsdd.rules.auto_allow import _configured_commands

    project = SimpleNamespace(config=load(hub / ".factory" / "factory.toml"))
    found = [(key, str(value)) for key, value in _configured_commands(project)]
    # the union: the top level's commands stand beside the entries' own
    assert ("test", "true") in found
    assert ("lint", "make lint --quiet") in found

    # the grant through the hook runner: the entry's own command is approved
    # by name (the decision names auto-allow); the twin: with the rule's
    # scope off, the same call meets no grant
    from tests.unit.story_ready import run_vsdd

    code, out, err = run_vsdd(
        hub, "config", "set", "hooks.rules.auto-allow.scope", "extended",
        environ={"HOME": str(tmp_path)})
    assert code == 0, (out, err)
    auto = next(row for row in RULES if row.id == "auto-allow")
    code, out, _err = _bash(hub, hub, "make lint --quiet", entries=(auto,))
    assert code == 0, out
    decision = _decision(out)
    assert decision is not None and decision[0] == "allow", (out, err)
    assert "auto-allow" in decision[1], out
    code, out, err = run_vsdd(
        hub, "config", "set", "hooks.rules.auto-allow.scope", "off",
        environ={"HOME": str(tmp_path)})
    assert code == 0, (out, err)
    code, out, _err = _bash(hub, hub, "make lint --quiet", entries=(auto,))
    assert code == 0 and out.strip() == "", (out, err)


def _decision(out: str):
    """The permissionDecision of the runner's answer, as (verdict, by)."""
    for line in out.splitlines():
        try:
            row = json.loads(line)
        except Exception:
            continue
        decision = row.get("hookSpecificOutput", {}) or {}
        verdict = decision.get("permissionDecision")
        if verdict:
            return verdict, str(decision.get("permissionDecisionReason", ""))
    return None


def test_h_fingerprint(tmp_path):
    """The fingerprint digests ``[repo]`` (3.9, the hook core's tuples): a
    member's entry changed, the fingerprint's repo digest changes with it."""
    hub = make_hub(tmp_path)
    from vsdd.hooks.fingerprint import SECTIONS, digests

    assert "repo" in SECTIONS
    before = digests(
        (hub / ".factory" / "factory.toml").read_text(encoding="utf-8")
    )
    _entry_docs_override(hub, "api", "*.md")
    after = digests(
        (hub / ".factory" / "factory.toml").read_text(encoding="utf-8")
    )
    assert before["repo"] != after["repo"]
