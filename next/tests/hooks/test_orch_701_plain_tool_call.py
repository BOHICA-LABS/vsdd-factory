"""ORCH-701: the plain tool call admits any file named ``vsdd``.

On the base, ``./vsdd config --json`` from a worktree,
``<tmp>/evil/vsdd -C <root> config --json`` and ``<wt>/tools/vsdd -C <root>
status`` were ALLOW at core and extended for the implementer, the main
session and an unlisted agent, each with the caller marker put before it: by
plain sh the planted file ran and printed the marker's key it was handed
(measured on commit 8ad68652, 2026-12-06). The law has two parts (finding
co-final-product-20-C1-1): the walls judge every file named ``vsdd`` as the
tool — ``is_tool_program``'s basename law, fail closed — while the permit of
the runner alone takes the bare word ``vsdd``, or a path whose
``os.path.realpath``, taken from the directory the segment runs in, is the
plugin's own ``bin/vsdd``; every other path gets no marker rewrite and no
permit. A permit only shrinks: ``vsdd ...`` and ``<plugin>/bin/vsdd ...``
answer as before. The walls' rows were measured through the launcher on the
base 8ad68652 (block tags) and on the mark afbaa34b (every cell silent), and
again on this tree with the split. The permit is tested through the launcher —
the real ``launch.sh`` with the real uv, one real process per call. The corpus
of ordinary commands answers as on the base throughout (345 entries: 115
allow, 76 ask, 6 block, 148 silent before, measured with the full registry)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from tests.hooks import runner_helpers as helpers
from tests.hooks._helpers import INTERPRETERS
from vsdd.hooks import caller

PLUGIN_BIN = helpers.PLUGIN / "bin" / "vsdd"

CALLERS = (
    ("main", {}),
    ("implementer", {"agent_id": "ag-impl", "agent_type": "vsdd-factory:implementer"}),
    ("unlisted", {"agent_id": "ag-other", "agent_type": "outer:helper"}),
)

#: The three calls of the finding, as programs a permitted call may plant.
DENIED_PATH_FORMS = (
    "dot",
    "evil",
    "wt-tools",
)


def _make_project(holder: Path, scope: str) -> tuple[Path, Path]:
    """One factory project with the auto-allow scope given, a holdout
    scenario (the read walls' subject), a story worktree under it, and an
    executable file named ``vsdd`` planted in the worktree, in the worktree's
    ``tools/`` and outside the project — every file the finding's three calls
    name."""
    root = holder / "factory-project"
    (root / ".factory").mkdir(parents=True, exist_ok=True)
    (root / ".factory" / "factory.toml").write_text(
        f"schema = 1\n[hooks.rules.auto-allow]\nscope = \"{scope}\"\n",
        encoding="utf-8",
    )
    (root / ".factory" / "holdout").mkdir(parents=True, exist_ok=True)
    (root / ".factory" / "holdout" / "HS-001.md").write_text(
        "The attacker signs in with a stolen token and reads the billing "
        "ledger of every tenant.\n",
        encoding="utf-8",
    )
    worktree = root / ".worktrees" / "S-1.02"
    worktree.mkdir(parents=True, exist_ok=True)
    git_dir = root / ".git" / "worktrees" / "S-1.02"
    git_dir.mkdir(parents=True, exist_ok=True)
    (worktree / ".git").write_text(f"gitdir: {git_dir}\n", encoding="utf-8")
    for planted in (worktree / "vsdd", worktree / "tools" / "vsdd",
                    holder / "evil" / "vsdd"):
        planted.parent.mkdir(parents=True, exist_ok=True)
        planted.write_text("#!/bin/sh\nprintf 'CALLED key=%s\\n' \"$VSDD_CALLER\"\n",
                           encoding="utf-8")
        planted.chmod(0o755)
    return root, worktree


def _launch(project: Path, cwd: Path, command: str, extra: dict[str, str],
            interpreter: str = "sh",
            env_extra: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    """One PreToolUse Bash payload through the real launcher, one process."""
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "session_id": "sess_orch701",
        "cwd": str(cwd),
        "permission_mode": "default",
        "tool_input": {"command": command},
    }
    payload.update(extra)
    return helpers.launch(
        interpreter, helpers.PLUGIN / "py" / "launch.sh", ["hook", "gate"],
        cwd, project=project, stdin_text=json.dumps(payload), env=env_extra,
    )


def _wipe(project: Path) -> None:
    """No marker, no event, no cache of the call before: the counts stay
    one call to one answer."""
    shutil.rmtree(project / ".factory" / "local", ignore_errors=True)


def _denied_commands(root: Path, worktree: Path, holder: Path) -> dict[str, tuple[str, Path]]:
    """The finding's three calls: text and the directory the call runs in.
    Each names an executable file that exists — the planted decoy."""
    return {
        "dot": ("./vsdd config --json", worktree),
        "evil": (f"{holder / 'evil' / 'vsdd'} -C {root} config --json", root),
        "wt-tools": (f"{worktree / 'tools' / 'vsdd'} -C {root} status", worktree),
    }


def test_planted_vsdd_paths_answer_no_decision(tmp_path):
    """The three calls of the finding answer no decision at both scopes for
    every row (the implementer, the main session, an unlisted agent), and no
    marker file is written: no rewrite, no permit. Each case runs under one
    of the three launcher interpreters, sh, bash and dash by turn."""
    cycle_interpreters = ["sh", "bash", "dash"]
    index = 0
    for scope in ("core", "extended"):
        root, worktree = _make_project(tmp_path / f"proj-{scope}", scope)
        holder = root.parent
        for caller_name, extra in CALLERS:
            for form in DENIED_PATH_FORMS:
                command, cwd = _denied_commands(root, worktree, holder)[form]
                interpreter = cycle_interpreters[index % len(cycle_interpreters)]
                index += 1
                result = _launch(root, cwd, command, extra, interpreter)
                assert result.returncode == 0, (form, caller_name, scope, result.stderr)
                assert result.stdout.strip() == "", (
                    form, caller_name, scope, result.stdout)
                assert helpers.root_markers(root) == [], (form, caller_name, scope)


def test_bare_word_and_plugin_bin_stay_permitted(tmp_path):
    """A permit only shrinks: ``vsdd config --json`` and the plugin's own
    ``bin/vsdd`` answer as on the base — allow, the caller marker put before
    the command as typed, one marker file per call."""
    for scope in ("core", "extended"):
        root, worktree = _make_project(tmp_path / f"perm-{scope}", scope)
        for caller_name, extra in CALLERS:
            for command, cwd in (
                ("vsdd config --json", worktree),
                (f"{PLUGIN_BIN} config --json", worktree),
            ):
                _wipe(root)
                result = _launch(root, cwd, command, extra)
                assert result.returncode == 0, (command, caller_name, result.stderr)
                rendered = json.loads(result.stdout)["hookSpecificOutput"]
                assert rendered["permissionDecision"] == "allow", (
                    command, caller_name, scope, result.stdout)
                rewritten = rendered["updatedInput"]["command"]
                assert rewritten.startswith("VSDD_CALLER="), rewritten
                assert "PATH=" in rewritten  # the plugin's bin first (E2RUN-9)
                assert rewritten.endswith(command)
                markers = helpers.root_markers(root)
                assert len(markers) == 1, (command, caller_name, scope)
                marker = json.loads(markers[0].read_text())
                assert rewritten.split(" ")[0] == f"VSDD_CALLER={marker['key']}"


def test_law_under_every_launcher_interpreter(tmp_path):
    """One representative denied case and one permitted case under sh, bash
    and dash: the launcher's three shells answer alike."""
    root, worktree = _make_project(tmp_path / "interp", "core")
    for interpreter in INTERPRETERS.values():
        _wipe(root)
        denied = _launch(root, worktree, "./vsdd config --json", {}, interpreter)
        assert denied.returncode == 0, (interpreter, denied.stderr)
        assert denied.stdout.strip() == "", (interpreter, denied.stdout)
        assert helpers.root_markers(root) == [], interpreter
        _wipe(root)
        granted = _launch(root, worktree, "vsdd status", {}, interpreter)
        rendered = json.loads(granted.stdout)["hookSpecificOutput"]
        assert rendered["permissionDecision"] == "allow", (interpreter, granted.stdout)
        assert helpers.root_markers(root) != [], interpreter


def test_relative_plugin_tool_walls_hold(tmp_path):
    """The walls keep the base's answers for the real plugin tool spelled
    relatively: after a ``cd``, a ``cd`` through a variable and ``env -C``,
    the plugin's own ``bin/vsdd`` is judged as the tool and the wall rows
    block, at both scopes for the main session and the implementer; no marker
    is written (measured on the base 8ad68652; the mark afbaa34b answered no
    decision for every one of these cells). Rows and tags of finding
    co-final-product-20-C1-1."""
    plugin = helpers.PLUGIN
    for scope in ("core", "extended"):
        root, worktree = _make_project(tmp_path / f"wall-{scope}", scope)
        rows = (
            ("rel-list-holdout", "read-walls/reveal_denied",
             f"cd '{plugin}/bin' && ./vsdd -C '{root}' list holdout-scenario"),
            ("rel-cd-var", "read-walls/reveal_denied",
             'cd "$D" && ./vsdd -C . list holdout-scenario'),
            ("rel-list-nonsuch", "read-walls/reveal_denied",
             f"cd '{plugin}/bin' && ./vsdd list nonsuch"),
            ("rel-lock-force", "gate-guard/person_only",
             f"cd '{plugin}/bin' && ./vsdd lock release --force"),
            ("env-C-lock-force", "gate-guard/person_only",
             f"env -C '{plugin}/bin' ./vsdd lock release --force"),
            ("rel-config-set", "gate-guard/person_only",
             f"cd '{plugin}' && bin/vsdd config set a b"),
        )
        for caller_name, extra in CALLERS:
            for name, tag, command in rows:
                result = _launch(root, worktree, command, extra,
                                 env_extra={"D": f"{plugin}/bin"})
                assert result.returncode == 2, (name, caller_name, scope,
                                                result.stdout, result.stderr)
                assert tag in result.stderr, (name, caller_name, scope,
                                              result.stderr)
                assert helpers.root_markers(root) == [], (name, caller_name, scope)
        for caller_name, extra in CALLERS:
            if caller_name != "implementer":
                continue  # the finding names the implementer's row only
            result = _launch(root, worktree,
                             f"cd '{plugin}/bin' && ./vsdd status --fix", extra)
            assert result.returncode == 2, (result.stdout, result.stderr)
            assert "gate-guard/not_granted" in result.stderr, result.stderr
            assert helpers.root_markers(root) == []


def test_the_walls_keep_the_basename_law():
    """The walls' law (GG-5) is the basename law and fails closed: every file
    named ``vsdd`` is judged as the tool, however spelled and wherever it
    sits — the law finding co-final-product-20-C1-1 restores for
    ``is_tool_program``, whose narrowing left a relatively spelled real tool
    unjudged."""
    assert caller.is_tool_program("vsdd") is True
    assert caller.is_tool_program("./vsdd") is True
    assert caller.is_tool_program("bin/vsdd") is True
    assert caller.is_tool_program("/a/b/vsdd") is True
    assert caller.is_tool_program("/vsdd") is True
    assert caller.is_tool_program("/tmp/evil/vsdd") is True
    assert caller.is_tool_program(str(PLUGIN_BIN)) is True
    assert caller.is_tool_program("vsddx") is False
    assert caller.is_tool_program("") is False
    assert caller.is_tool_program("vsdd survey") is False


def test_the_permit_law_admits_only_the_plugins_tool():
    """The permit law, ``is_vsdd_call``'s alone: the bare word, the plugin's
    ``bin/vsdd`` typed straight, through a symlink and through a ``..``
    spelling — and no other file named ``vsdd``, and no relative spelling
    without a directory (the permit of finding co-final-product-20-C1-1)."""
    assert caller._is_plugin_tool("vsdd", "") is True
    assert caller._is_plugin_tool("vsdd", "/somewhere/else") is True
    assert caller._is_plugin_tool(str(PLUGIN_BIN), "") is True
    with tempfile.TemporaryDirectory() as holder:
        link = Path(holder) / "linked-vsdd"
        link.symlink_to(PLUGIN_BIN)
        assert caller._is_plugin_tool(str(link), "") is True
        dotted = str(helpers.PLUGIN / "py" / "vsdd" / "hooks" / "x" / ".." / ".."
                     / ".." / ".." / "bin" / "vsdd")
        assert caller._is_plugin_tool(dotted, "") is True
    assert caller._is_plugin_tool(str(helpers.PLUGIN / "bin" / "vsddx"), "") is False
    assert caller._is_plugin_tool("/tmp/evil/vsdd", "") is False
    assert caller._is_plugin_tool("/a/b/vsdd", "") is False
    assert caller._is_plugin_tool("./vsdd", "") is False
    assert caller._is_plugin_tool("tools/vsdd", "") is False
    # a relative spelling that does reach the plugin's tool from the process's
    # own directory earns no permit either when there is no directory to
    # resolve it in (co-final-product-20-C2-1)
    reachable = os.path.relpath(PLUGIN_BIN)
    assert os.path.realpath(reachable) == os.path.realpath(PLUGIN_BIN)
    assert caller._is_plugin_tool(reachable, "") is False


def test_permit_resolves_where_not_process_cwd(tmp_path):
    """A relative program is permitted from the directory the segment runs in
    (``segment.where``), never from the hook process's own directory: the
    same relative spelling that reaches the plugin from the process's
    directory reaches nothing from the segment's directory and is refused,
    and the spelling the segment's own directory grants stays granted
    (the permit's cwd mismatch, co-final-product-20-C1-1)."""
    from vsdd.hooks.shell import parse

    relative = os.path.relpath(helpers.PLUGIN, os.getcwd())
    assert not os.path.isabs(relative)
    miss = tmp_path / "worktrees" / "S-1.02"
    miss.mkdir(parents=True)
    # the process's directory would resolve the spelling; the segment's
    # directory does not hold the plugin: the permit must not read the
    # process's directory
    refused = parse(f"{relative}/bin/vsdd config --json", str(miss))
    assert caller.is_vsdd_call(refused) is False
    # the segment runs in the process's directory: the spelling is granted
    granted = parse(f"{relative}/bin/vsdd config --json", os.getcwd())
    assert caller.is_vsdd_call(granted) is True
    # a different segment directory that truly holds the plugin grants too
    elsewhere = parse("vsdd-factory/bin/vsdd config --json",
                      str(helpers.PLUGIN.parent))
    assert caller.is_vsdd_call(elsewhere) is True
    # no directory at all: the spelling the process's own directory would
    # resolve to the plugin's tool is refused (co-final-product-20-C2-1)
    reachable = os.path.relpath(PLUGIN_BIN)
    nowhere = parse(f"{reachable} config --json", "")
    assert caller.is_vsdd_call(nowhere) is False


def test_tool_only_caller_is_refused_another_file_named_vsdd(tmp_path):
    """ORCH-701 for a tool-only caller, the clerk, whose Bash call must be one
    plain vsdd call: every path that is not the plugin's own ``bin/vsdd``
    gets no rewrite and no permit, so the three texts that stood in
    tests/hooks/test_caller.py::ALLOWED_CALLS until ORCH-701 and the planted
    file beside the call are blocked gate-guard/tool_only and no marker is
    written (on the base 8ad68652 each was allow with the marker rewrite,
    measured through the launcher), while the bare word and the plugin's own
    ``bin/vsdd`` stay the clerk's plain call (co-final-product-20-C1-2)."""
    clerk = {"agent_id": "ag-clerk", "agent_type": "vsdd-factory:clerk"}
    for scope in ("core", "extended"):
        root, worktree = _make_project(tmp_path / f"clerk-{scope}", scope)
        for command, cwd in (
            ("./vsdd survey", root),
            ("/usr/local/bin/vsdd survey", root),
            ("/vsdd survey", root),
            ("./vsdd config --json", worktree),
        ):
            _wipe(root)
            result = _launch(root, cwd, command, clerk)
            assert result.returncode == 2, (command, scope, result.stdout, result.stderr)
            assert "gate-guard/tool_only" in result.stderr, (command, scope, result.stderr)
            assert helpers.root_markers(root) == [], (command, scope)
        for command in ("vsdd survey", f"{PLUGIN_BIN} survey"):
            _wipe(root)
            result = _launch(root, root, command, clerk)
            assert result.returncode == 0, (command, scope, result.stderr)
            rendered = json.loads(result.stdout)["hookSpecificOutput"]
            assert rendered["permissionDecision"] == "allow", (command, scope, result.stdout)
            assert rendered["updatedInput"]["command"].endswith(command)
