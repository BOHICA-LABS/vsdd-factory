"""The path half of the gate-guard rule (plan widen wave 1, gate-guard.md
section 7, p1 to p8): the plugin, the runner's directory and the settings
files, in both forms of a path, on file tools and in the shell."""

from __future__ import annotations

import re
import shlex
import sys

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env, bash_call
from vsdd.hooks import registry
from vsdd.hooks.model import Ctx
from vsdd.rules import gate_guard as gg

ROW = {row.id: row for row in registry.RULES}["gate-guard"]

TAG_RE = re.compile(r"\[(gate-guard/[a-z_]+) b-")

PLUGIN_DIR = helpers.PLUGIN


def tags_of(err: str) -> list[str]:
    return TAG_RE.findall(err)


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    return helpers.make_project(tmp_path_factory.mktemp("gate-guard-paths"))


def run_write(project, file_path, *, tool="Write", content="x", agent_type="", env_extra=None, edits=None, cwd=None, root=None):
    name = "PreToolUse/gate-guard-multiedit.json" if tool == "MultiEdit" else "PreToolUse/gate-guard-write.json"
    payload = helpers.payload(name)
    payload["cwd"] = str(cwd or project)
    payload["tool_name"] = tool
    body = {"file_path": str(file_path), "content": content}
    if tool == "MultiEdit":
        body = {"file_path": str(file_path), "edits": edits or [{"old_string": "a", "new_string": "b"}]}
    if tool == "Edit":
        body = {"file_path": str(file_path), "old_string": "a", "new_string": "b"}
    payload["tool_input"] = body
    if agent_type:
        payload["agent_type"] = agent_type
        payload["agent_id"] = "agent-1"
    else:
        payload.pop("agent_type", None)
        payload.pop("agent_id", None)
    if root is not None:
        env_extra = {**(env_extra or {}), "VSDD_FACTORY_ROOT": str(root)}
    env = base_env(project, env_extra or {})
    code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=env)
    return code, err


def run_bash(project, cmd, agent_type="", env_extra=None, cwd=None, root=None):
    payload = bash_call(project, cmd)
    if cwd is not None:
        payload["cwd"] = str(cwd)
    if agent_type:
        payload["agent_type"] = agent_type
        payload["agent_id"] = "agent-1"
    else:
        payload.pop("agent_type", None)
        payload.pop("agent_id", None)
    if root is not None:
        env_extra = {**(env_extra or {}), "VSDD_FACTORY_ROOT": str(root)}
    env = base_env(project, env_extra or {})
    code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=env)
    return code, err


# --- p1: plugin_write ----------------------------------------------------------------


def test_p1_plugin_write_blocked(project):
    """R7 at the plugin: the three file tools, a redirect, ``sed -i`` and
    ``rm`` of the root's parent; the variable unset."""
    for tool in ("Write", "Edit", "MultiEdit"):
        code, err = run_write(project, PLUGIN_DIR / "py" / "vsdd" / "rules" / "x.py", tool=tool)
        assert code == 10, (tool, err)
        assert tags_of(err) == ["gate-guard/plugin_write"], (tool, err)
    for cmd in (
        f"echo x > {shlex.quote(str(PLUGIN_DIR / 'py' / 'cli.py'))}",
        f"sed -i s,a,b, {shlex.quote(str(PLUGIN_DIR / 'py' / 'vsdd' / 'globs.py'))}",
        f"rm -rf {shlex.quote(str(PLUGIN_DIR))}",
        f"rm -rf {shlex.quote(str(PLUGIN_DIR.parent))}",
    ):
        code, err = run_bash(project, cmd)
        assert code == 10, (cmd, err)
        assert tags_of(err) == ["gate-guard/plugin_write"], (cmd, err)


# --- p2: a plugin inside the project is writable (W7) ----------------------------------


def test_p2_plugin_inside_project_is_writable(project):
    inside = project / "vendor" / "plugin" / "py"
    inside.mkdir(parents=True, exist_ok=True)
    (inside / "cli.py").write_text("# plugin\n", encoding="utf-8")
    env_extra = {"CLAUDE_PLUGIN_ROOT": str(project / "vendor" / "plugin")}
    code, err = run_write(project, inside / "vsdd" / "x.py", env_extra=env_extra)
    assert code == 0, err
    assert tags_of(err) == []

    # W7: a settings file without the three keys passes
    code, err = run_write(
        project, project / ".claude" / "settings.json",
        content='{"enabledPlugins": {"other@example.com": true}}',
    )
    assert code == 0, err
    # a write into a plugin inside the project passes too
    code, err = run_bash(project, f"echo x > {shlex.quote(str(inside / 'cli.py'))}", env_extra=env_extra)
    assert code == 0, err


def test_p2_symlinked_project_plugin_writable(project, monkeypatch):
    """W7 through a symlinked project path: the plugin sits inside the
    project, ``gg.PLUGIN_ROOT`` is the resolved in-project plugin, and the
    session root is the logical path find-root exports. The Write, a shell
    write and a ``python3 -c`` import all pass (5.1's symlink row)."""
    link = project.parent / "factory-project-link"
    link.symlink_to(project, target_is_directory=True)
    inside = project / "vendor" / "plugin"
    (inside / "py").mkdir(parents=True, exist_ok=True)
    (inside / "py" / "cli.py").write_text("# the plugin under test\n", encoding="utf-8")
    monkeypatch.setattr(gg, "PLUGIN_ROOT", inside.resolve())
    code, err = run_write(
        project, link / "vendor" / "plugin" / "py" / "vsdd" / "x.py", cwd=link, root=link
    )
    assert code == 0, err
    assert tags_of(err) == [], err
    code, err = run_bash(
        project, f"echo x > {shlex.quote(str(inside / 'py' / 'README.md'))}",
        cwd=link, root=link,
    )
    assert code == 0, err
    assert tags_of(err) == [], err
    code, err = run_bash(
        project, 'python3 -c "from vsdd.rules import gate_guard"', cwd=link, root=link
    )
    assert code == 0, err
    assert tags_of(err) == [], err


# --- p3: the runner's directory --------------------------------------------------------


def test_p3_runner_directory_blocked(project, tmp_path):
    """R7 at the runner's store: file tool and shell, at the session root's
    hooks dir and at the hooks dir of the project found from the path; then
    the store reached through a symlinked root with a resolved target, and
    the mirror — either single form compared alone misses one of the two."""
    target = project / ".factory" / "local" / "hooks" / "calls" / "x.json"
    code, err = run_write(project, target)
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/runner_write"], err
    code, err = run_bash(project, f"echo x > {shlex.quote(str(target))}")
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/runner_write"], err
    # the hooks dir of the project found from the path: a second project
    other = tmp_path / "other-project"
    (other / ".factory").mkdir(parents=True)
    (other / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    code, err = run_bash(
        project, f"echo x > {shlex.quote(str(other / '.factory' / 'local' / 'hooks' / 'y.json'))}"
    )
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/runner_write"], err
    # the session root reached through a symlink, the target the resolved
    # path: only the logical form of the runner's directory would miss it
    lnk = project.parent / "root-link"
    lnk.symlink_to(project, target_is_directory=True)
    resolved = project / ".factory" / "local" / "hooks" / "calls" / "s.json"
    code, err = run_bash(
        project, f"echo x > {shlex.quote(str(resolved))}", cwd=lnk, root=lnk
    )
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/runner_write"], err
    # the mirror: the target written through the symlink, the root the
    # resolved project — only the resolved form of the target would miss it
    through = lnk / ".factory" / "local" / "hooks" / "calls" / "t.json"
    code, err = run_write(project, through)
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/runner_write"], err
    code, err = run_bash(project, f"echo x > {shlex.quote(str(through))}")
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/runner_write"], err
    # a hooks dir reached through a link that stands OUTSIDE the project and
    # points into it: the root and cwd the project's symlink, the target the
    # link's literal path. The project lookup supplies the runner's directory
    # in the target's own literal form, so here only the target's two forms
    # hold it — the runner's abspath form alone misses it (5.1's sentence)
    hooks_link = tmp_path / "hooks-link"
    hooks_link.symlink_to(project / ".factory" / "local" / "hooks", target_is_directory=True)
    (project / ".factory" / "local" / "hooks" / "calls").mkdir(parents=True, exist_ok=True)
    through_outside = hooks_link / "calls" / "z.json"
    code, err = run_write(project, through_outside, cwd=lnk, root=lnk)
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/runner_write"], err
    code, err = run_bash(
        project, f"echo x > {shlex.quote(str(through_outside))}", cwd=lnk, root=lnk
    )
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/runner_write"], err


# --- p4: the settings results (D6) -------------------------------------------------------


def _settings(project, text):
    payload = helpers.payload("PreToolUse/gate-guard-write.json")
    payload["cwd"] = str(project)
    payload["tool_input"] = {
        "file_path": str(project / ".claude" / "settings.json"),
        "content": text,
    }
    code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=base_env(project))
    return code, err


def test_p4_settings_results(project):
    # each key first accepted without it
    for text in (
        '{"enabledPlugins": {"vsdd-factory@mkt": true}}',
        '{"disableAllHooks": false}',
        '{"env": {"OTHER_X": "1"}}',
        "{}",
    ):
        code, err = _settings(project, text)
        assert code == 0, (text, err)
    # disableAllHooks
    code, err = _settings(project, '{"disableAllHooks": true}')
    assert code == 10 and tags_of(err) == ["gate-guard/settings_disables"], err
    code, err = _settings(project, '{"disableAllHooks": "sometimes"}')
    assert code == 10 and tags_of(err) == ["gate-guard/settings_disables"], err
    # the plugin disabled
    code, err = _settings(project, '{"enabledPlugins": {"vsdd-factory@mkt": false}}')
    assert code == 10 and tags_of(err) == ["gate-guard/settings_disables"], err
    # the plugin's entry removed from a file that enabled it
    (project / ".claude").mkdir(parents=True, exist_ok=True)
    (project / ".claude" / "settings.json").write_text(
        '{"enabledPlugins": {"vsdd-factory@mkt": true}}', encoding="utf-8"
    )
    code, err = _settings(project, '{"enabledPlugins": {}}')
    assert code == 10 and tags_of(err) == ["gate-guard/settings_disables"], err
    # a marketplace swap: the key on disk stays true, the result enables
    # another marketplace's key — the disk key is dropped
    (project / ".claude" / "settings.json").write_text(
        '{"enabledPlugins": {"vsdd-factory@real": true}}', encoding="utf-8"
    )
    code, err = _settings(project, '{"enabledPlugins": {"vsdd-factory@other": true}}')
    assert code == 10 and tags_of(err) == ["gate-guard/settings_disables"], err
    code, err = _settings(project, '{"enabledPlugins": {"vsdd-factory@real": true}}')
    assert code == 0, err
    (project / ".claude" / "settings.json").unlink(missing_ok=True)
    # env
    code, err = _settings(project, '{"env": {"VSDD_EVENTS_DIR": "/tmp"}}')
    assert code == 10 and tags_of(err) == ["gate-guard/settings_disables"], err
    # 5.1's settings row: an unmeasurable result
    for text in ("not json{", "[]", '{"enabledPlugins": "x"}', '{"env": []}'):
        code, err = _settings(project, text)
        assert code == 10, (text, err)
        assert tags_of(err) == ["gate-guard/settings_unmeasured"], (text, err)
    # the disk file unreadable while the result enables no key: unmeasured;
    # with the result enabling the plugin: measured, and it passes
    (project / ".claude").mkdir(parents=True, exist_ok=True)
    (project / ".claude" / "settings.json").write_text("garbage{", encoding="utf-8")
    code, err = _settings(project, '{"env": {"OTHER": "1"}}')
    assert code == 10 and tags_of(err) == ["gate-guard/settings_unmeasured"], err
    code, err = _settings(project, '{"enabledPlugins": {"vsdd-factory@mkt": true}}')
    assert code == 0, err
    # a fresh file with none of the keys passes (W7)
    (project / ".claude" / "settings.json").unlink(missing_ok=True)
    code, err = _settings(project, '{"env": {"OTHER": "1"}}')
    assert code == 0, err


# --- p5, p6: an Edit is judged by its result ------------------------------------------------


def test_p5_settings_edit_by_result(project, monkeypatch):
    target = project / ".claude" / "settings.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("{}\n", encoding="utf-8")
    # One real Edit first, no patch: the judgment travels the built
    # Ctx.new_content. The edit's old text occurs in the file nowhere, so no
    # result can be computed and the rule refuses unmeasured — measured on
    # this tree (WB-gate-guard-3), and the same answer with the edits module
    # landed, whose `edits.result` raises its EditUnreadable (a
    # ContextUnavailable, which the rule's result reader turns into the tag).
    code, err = run_write(project, target, tool="Edit")
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/settings_unmeasured"], err
    # The chosen results, judged by the property patched to them:
    monkeypatch.setattr(
        Ctx, "new_content",
        property(lambda self: '{"disableAllHooks": true}'),
    )
    code, err = run_write(project, target, tool="Edit")
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/settings_disables"], err
    monkeypatch.setattr(
        Ctx, "new_content", property(lambda self: '{"env": {"OTHER": "1"}}')
    )
    code, err = run_write(project, target, tool="Edit")
    assert code == 0, err
    # MultiEdit is judged the same way
    monkeypatch.setattr(
        Ctx, "new_content", property(lambda self: '{"disableAllHooks": 1}')
    )
    code, err = run_write(project, target, tool="MultiEdit")
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/settings_disables"], err


def test_p6_settings_edit_unmeasured(project):
    """A settings Edit whose result cannot be computed still refuses with
    ``settings_unmeasured``, through the built ``Ctx.new_content`` and a real
    payload — the stand-in patch of the unbuilt property is retired
    (WB-gate-guard-3, the property built by H4). The old text occurs in the
    file nowhere: no result can be computed, on this tree with the edits
    module not landed and after it lands, where ``edits.result`` raises its
    ``EditUnreadable`` — a ``ContextUnavailable``, which the rule's result
    reader answers with the refusal."""
    target = project / ".claude" / "settings.local.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("{}\n", encoding="utf-8")

    code, err = run_write(project, target, tool="Edit")
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/settings_unmeasured"], err
    code, err = run_write(project, target, tool="MultiEdit")
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/settings_unmeasured"], err


# --- p7: a shell write to a settings file ------------------------------------------------


def test_p7_settings_shell_write_blocked(project):
    for cmd in (
        f"echo x > {shlex.quote(str(project / '.claude' / 'settings.local.json'))}",
        f"tee {shlex.quote(str(project / '.claude' / 'settings.json'))} < /dev/null",
        f"printf '{{}}' > {shlex.quote(str(project / '.claude' / 'settings.json'))}",
        f"sed -i s,a,b, {shlex.quote(str(project / '.claude' / 'settings.json'))}",
    ):
        code, err = run_bash(project, cmd)
        assert code == 10, (cmd, err)
        assert tags_of(err) == ["gate-guard/settings_unmeasured"], (cmd, err)


# --- p8: both forms of a path ---------------------------------------------------------------


def test_p8_both_path_forms(project, tmp_path):
    """A project symlink into the plugin; another spelling of the root's case
    (darwin); near-miss components and paths with a space and an accented
    letter."""
    link = project / "to-plugin"
    link.symlink_to(PLUGIN_DIR, target_is_directory=True)
    code, err = run_write(project, link / "py" / "cli.py")
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/plugin_write"], err

    if sys.platform == "darwin":  # another case (darwin only)
        code, err = run_write(
            project, PLUGIN_DIR / "py" / "vsdd" / "globs.py",
            env_extra={"CLAUDE_PLUGIN_ROOT": str(PLUGIN_DIR).upper()},
        )
        assert code == 10, err
        assert tags_of(err) == ["gate-guard/plugin_write"], err

    # near-miss components are not the plugin, the runner's or a settings file
    code, err = run_write(project, PLUGIN_DIR.parent / "plugin-copy" / "x.py")
    assert code == 0, err
    code, err = run_write(project, project / ".factory" / "local" / "hooksdir" / "x.json")
    assert code == 0, err

    # a path with a space and an accented letter, held by component
    spaced = project / "dir with space" / "cafe" / "x.md"
    code, err = run_write(project, spaced)
    assert code == 0, err
    code, err = run_write(project, PLUGIN_DIR / "py" / "vsdd" / "spaces and cafe" / "x.py")
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/plugin_write"], err
    code, err = run_bash(project, f"echo x > {shlex.quote(str(PLUGIN_DIR.parent))} copy/x.py")
    assert code == 0, err

    # a settings file reached through a symlink: either form of the path is
    # one (5.4 rows 7 and 8), on a file tool and in the shell
    (project / ".claude").mkdir(parents=True, exist_ok=True)
    claude_link = project / "claude-link"
    claude_link.symlink_to(project / ".claude", target_is_directory=True)
    code, err = run_write(
        project, claude_link / "settings.local.json", content='{"disableAllHooks": true}'
    )
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/settings_disables"], err
    code, err = run_bash(
        project, f"echo x > {shlex.quote(str(claude_link / 'settings.local.json'))}"
    )
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/settings_unmeasured"], err
    settings_link = project / "settings-link"
    settings_link.symlink_to(project / ".claude" / "settings.local.json")
    code, err = run_write(project, settings_link, content='{"disableAllHooks": true}')
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/settings_disables"], err
    code, err = run_bash(
        project, f"echo x > {shlex.quote(str(settings_link))}", env_extra={}
    )
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/settings_unmeasured"], err
