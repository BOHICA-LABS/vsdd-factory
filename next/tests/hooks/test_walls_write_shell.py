"""The ``Bash`` half of write-scopes (plan 3.2, check 4): every program of
the reader's list writes into the state directory only to be refused, the
same commands aimed at ``/tmp`` pass, and the forms the reader cannot read
pass without a word (decision ORCH-8, findings F3 and F5)."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.hooks import registry

ROW = next(entry for entry in registry.RULES if entry.id == "write-scopes")


def _wall_rows():
    """Every wall row, as (name, table): the rows the unclassified pass must
    hold for, the pseudo-tables of callers and reveals apart."""
    from vsdd.hooks.policy import tables

    return [
        (name, row)
        for name, row in sorted(tables().walls.items())
        if isinstance(row, dict) and name not in ("callers", "reveals")
    ]

PROGRAM_COMMANDS = (
    "echo x > .factory/demo/a.txt",
    "echo x >> .factory/demo/a.txt",
    "echo x >| .factory/demo/a.txt",
    "echo x &> .factory/demo/a.txt",
    "echo x | tee .factory/demo/a.txt",
    "sed -i s/a/b/ .factory/demo/a.txt",
    "perl -pi -e s/a/b/ .factory/demo/a.txt",
    "cp src/lib.rs .factory/demo/a.txt",
    "mv .factory/demo/a.txt .factory/demo/b.txt",
    "rm .factory/demo/a.txt",
    "touch .factory/demo/a.txt",
    "truncate -s 0 .factory/demo/a.txt",
    "dd if=/dev/zero of=.factory/demo/a.txt count=1",
    "ln -s src/lib.rs .factory/demo/a.txt",
    "git restore -- .factory/demo/a.txt",
    "sh -c 'echo x > .factory/demo/a.txt'",
    "cd .factory && rm x",
    "rm -rf .factory",
)


def _run(root, command, agent_type=None, cwd=None):
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(cwd or root)
    if agent_type:
        payload["agent_type"] = agent_type
        payload["agent_id"] = "shell-test"
    else:
        payload.pop("agent_type", None)
        payload.pop("agent_id", None)
    payload["tool_input"] = {"command": command}
    return helpers.run_hook(payload, "gate", entries=(ROW,), env=base_env(root))


def _blocked(root, command, agent_type=None, cwd=None):
    code, _out, err = _run(root, command, agent_type, cwd)
    assert code == 10, (command, err)
    assert "write-scopes/shell_state_write" in err, (command, err)


def _allowed(root, command, agent_type=None, cwd=None):
    code, _out, err = _run(root, command, agent_type, cwd)
    assert code == 0, (command, err)


def _registry_run(root, command, agent_type=None, cwd=None):
    """One judged bash call through the whole registry (``entries=None``):
    every wall and every rule answers, the write-scopes tags among them."""
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(cwd or root)
    if agent_type:
        payload["agent_type"] = agent_type
        payload["agent_id"] = "shell-test"
    else:
        payload.pop("agent_type", None)
        payload.pop("agent_id", None)
    payload["tool_input"] = {"command": command}
    return helpers.run_hook(payload, "gate", entries=None, env=base_env(root))


@pytest.fixture(scope="module")
def story(tmp_path_factory):
    p = rule_projects.story_project(tmp_path_factory.mktemp("walls-shell"))
    rule_projects.red(p)
    return p


@pytest.mark.parametrize("command", PROGRAM_COMMANDS)
def test_state_writes_block_main(story, command):
    """Each program of check 4, run by the main session with the project
    root as its directory, is refused."""
    _blocked(story.root, command, cwd=story.root)


@pytest.mark.parametrize("command", ("echo x > .factory/demo/a.txt", "rm .factory/demo/a.txt", "rm -rf .factory"))
def test_state_writes_block_agents(story, command):
    """The refusal is for every caller: an implementer included."""
    _blocked(story.root, command, agent_type="vsdd-factory:implementer", cwd=story.root)


@pytest.mark.parametrize("command", (
    "(echo x > .factory/demo/a.txt)",
    "echo $(echo x > .factory/demo/a.txt)",
    "echo `echo x > .factory/demo/a.txt`",
))
def test_inner_writes_block_main(story, command):
    """The writes of what a segment runs inside itself — a subshell, a
    substitution, a backtick span — are read (plan rules-order 3.3, RO-6;
    the finding WR-rules-order-5): the state wall holds for them, the
    main session included."""
    _blocked(story.root, command, cwd=story.root)


@pytest.mark.parametrize("command", ("echo x > /tmp/vsdd-shell-x.txt", "tee /tmp/vsdd-shell-x.txt", "rm /tmp/vsdd-shell-x.txt"))
def test_the_same_commands_pass_on_tmp(story, command):
    """Aimed at the temporary directory, the same programs pass — for the
    main session and an agent alike."""
    _allowed(story.root, command, cwd=story.root)
    _allowed(story.root, command, agent_type="vsdd-factory:implementer", cwd=story.root)


def test_git_restore_without_the_separator(story):
    """``git restore`` of a path that exists is read without ``--``."""
    (story.worktree / "src").mkdir(exist_ok=True)
    (story.worktree / "src" / "lib.rs").write_text("x\n", encoding="utf-8")
    _blocked(story.root, "git restore .factory/demo/a.txt", cwd=story.root)


def test_unread_commands_pass(story):
    """The forms the reader does not read — a ``$`` word, a program that is
    not a writer, an opaque command — pass silently (F5). A subshell's own
    writes are read since decision D2 (``inner_targets``), so a subshell is
    no longer among them."""
    for command in (
        "echo x > $OUT",
        "echo x > $(mktemp)",
        "python3 -c \"open('x', 'w').write('x')\"",
        "python -m pytest -q",
        "uv run pytest -q",
        "echo hello",
        "grep -rn rm src",
        "find . -name '*.rs'",
        "sh build.sh",
    ):
        _allowed(story.root, command, cwd=story.worktree)


def test_passes(story):
    """The judgements the rule does not make for Bash: a target in no class
    and a vsdd call (F3, F5; D4)."""
    for command in (
        "git restore .",
        "vsdd -C . survey story --subject S-9.01 --json",
        "touch scripts/build.sh",
    ):
        _allowed(story.root, command, cwd=story.root)


def test_agent_outside_passes(story):
    """A caller other than main: a shell target outside the project passes
    unwalled (D4), while the main session's is judged (WR-walls-write-5)."""
    _allowed(
        story.root,
        "rm /opt/vsdd-walls-write-probe/x",
        agent_type="vsdd-factory:implementer",
        cwd=story.root,
    )
    code, _out, err = _run(story.root, "rm /opt/vsdd-walls-write-probe/x", cwd=story.root)
    assert code == 10, err
    assert "write-scopes/outside_project" in err, err


PROBE_CONFIG = Path("/opt/vsdd-walls-write-config-probe")


def _config_shell(root, command, config, cwd=None):
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(cwd or root)
    payload.pop("agent_type", None)
    payload.pop("agent_id", None)
    payload["tool_input"] = {"command": command}
    return helpers.run_hook(
        payload, "gate", entries=(ROW,), env=base_env(root, {"CLAUDE_CONFIG_DIR": str(config)})
    )


def test_main_session_appends_platform_memory(story):
    """The main session's readable Bash append into this project's memory
    folder passes — the platform writes its memory index that way (probe
    round 8, platform item 77; D39 answer 6; finding WR-walls-write-5)."""
    from tests.hooks.test_walls_write_rule import _cc_slug

    slug = _cc_slug(str(story.root))
    command = f"printf 'x\\n' >> {PROBE_CONFIG}/projects/{slug}/memory/MEMORY.md"
    code, _out, err = _config_shell(story.root, command, PROBE_CONFIG)
    assert code == 0, err
    # a second entry of the same memory folder
    command = f"printf 'x\\n' >> {PROBE_CONFIG}/projects/{slug}/memory/other-entry.md"
    code, _out, err = _config_shell(story.root, command, PROBE_CONFIG)
    assert code == 0, err
    # the plans folder: an append, as plan mode writes its file
    command = f"printf 'x\\n' >> {PROBE_CONFIG}/plans/widen.md"
    code, _out, err = _config_shell(story.root, command, PROBE_CONFIG)
    assert code == 0, err


def test_main_session_memory_from_an_alias_worktree(story):
    """The memory folder is matched by every spelling of the session
    directories: from a worktree reached through an alias of the project
    tree, the append and the Write into this project's memory folder still
    pass — Claude Code derives the slug from the directory it itself runs
    in, whose spelling does not follow the call's
    (WR-walls-write-C1-3; probe round 8; break: dropping the resolved
    spellings from _session_slugs)."""
    from tests.hooks.test_walls_write_rule import _cc_slug

    import os

    alias_tree = story.root.parent / "factory-alias-tree"
    alias_tree.symlink_to(story.root.parent, target_is_directory=True)
    alias_wt = alias_tree / story.root.name / ".worktrees" / "S-9.01"
    # the slug of the session's own directory, spelled without the alias
    slug = _cc_slug(str(story.root))
    command = f"printf 'x\\n' >> {PROBE_CONFIG}/projects/{slug}/memory/MEMORY.md"
    code, _out, err = _config_shell(story.root, command, PROBE_CONFIG, cwd=alias_wt)
    assert code == 0, err
    # the slug of the worktree's resolved spelling — the directory Claude
    # Code itself would run in, reached only through realpath of the call's
    # aliased directory
    slug_resolved = _cc_slug(os.path.realpath(alias_wt))
    command = f"printf 'x\\n' >> {PROBE_CONFIG}/projects/{slug_resolved}/memory/MEMORY.md"
    code, _out, err = _config_shell(story.root, command, PROBE_CONFIG, cwd=alias_wt)
    assert code == 0, err
    # the same folder by the Write tool, from the aliased worktree
    payload = helpers.payload("PreToolUse/walls-write-write.json")
    payload.pop("agent_type", None)
    payload.pop("agent_id", None)
    payload["cwd"] = str(alias_wt)
    payload["tool_input"] = {
        "file_path": f"{PROBE_CONFIG}/projects/{slug}/memory/MEMORY.md",
        "content": "x\n",
    }
    code, _out, err = helpers.run_hook(
        payload, "gate", entries=(ROW,),
        env=base_env(story.root, {"CLAUDE_CONFIG_DIR": str(PROBE_CONFIG)}),
    )
    assert code == 0, err


def test_main_session_memory_via_transcript_folder(story):
    """The memory folder of the session's transcript directory — the project
    folder the platform itself derives (<config>/projects/<slug>/, platform
    item 55) — passes from a worktree spelled through an alias, where no
    derived slug holds the typed root's spelling: the core hands the rule
    the resolved root from a worktree, so the computed candidates cannot
    carry it (WR-walls-write-C1-3; break: dropping the transcript_path
    leg)."""
    alias_tree = story.root.parent / "factory-transcript-alias"
    alias_tree.symlink_to(story.root.parent, target_is_directory=True)
    typed_root = alias_tree / story.root.name
    typed_wt = typed_root / ".worktrees" / "S-9.01"
    # the slug of the typed root, spelled through the alias
    from tests.hooks.test_walls_write_rule import _cc_slug

    slug = _cc_slug(str(typed_root))
    transcript = f"{PROBE_CONFIG}/projects/{slug}/session.jsonl"
    env = base_env(typed_root, {"CLAUDE_CONFIG_DIR": str(PROBE_CONFIG)})
    # main's Bash append into the memory folder of the transcript directory
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(typed_wt)
    payload["transcript_path"] = transcript
    payload.pop("agent_type", None)
    payload.pop("agent_id", None)
    payload["tool_input"] = {
        "command": f"printf 'x\\n' >> {PROBE_CONFIG}/projects/{slug}/memory/MEMORY.md"
    }
    code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=env)
    assert code == 0, err
    # the same folder by the Write tool
    payload = helpers.payload("PreToolUse/walls-write-write.json")
    payload["cwd"] = str(typed_wt)
    payload["transcript_path"] = transcript
    payload.pop("agent_type", None)
    payload.pop("agent_id", None)
    payload["tool_input"] = {
        "file_path": f"{PROBE_CONFIG}/projects/{slug}/memory/MEMORY.md",
        "content": "x\n",
    }
    code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=env)
    assert code == 0, err
    # another slug's memory folder is still refused
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(typed_wt)
    payload["transcript_path"] = transcript
    payload.pop("agent_type", None)
    payload.pop("agent_id", None)
    payload["tool_input"] = {
        "command": f"printf 'x\\n' >> {PROBE_CONFIG}/projects/another-project/memory/MEMORY.md"
    }
    code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=env)
    assert code == 10, err
    assert "write-scopes/outside_project" in err, err


def test_main_session_append_beside_the_memory_folder_blocks(story):
    """An append beside the memory folder is still blocked: a file directly
    under projects/<slug>/, and the configuration outside it."""
    from tests.hooks.test_walls_write_rule import _cc_slug

    slug = _cc_slug(str(story.root))
    for command in (
        f"printf 'x\\n' >> {PROBE_CONFIG}/projects/{slug}/notes.md",
        f"echo x > {PROBE_CONFIG}/settings.json",
        f"echo x > {PROBE_CONFIG}/projects/{slug}/memory.md",
    ):
        code, _out, err = _config_shell(story.root, command, PROBE_CONFIG)
        assert code == 10, (command, err)
        assert "write-scopes/outside_project" in err, (command, err)


def test_main_session_writes_a_dev_device(story):
    """A shell write to a /dev device passes for the main session: the
    target lands in the platform, not in a wall (F5)."""
    for command in (
        "echo x > /dev/null",
        "cargo build 2> /dev/null",
        "echo x > /dev/stderr",
    ):
        _allowed(story.root, command, cwd=story.root)


def test_main_session_dev_device_judged_lexically(story, monkeypatch):
    """The device allowance is decided on the reader's target normalised
    lexically, never on a resolved form: on Linux ``/dev/stderr`` resolves
    through ``/proc/self/fd`` to a pipe outside ``/dev``, and main's write
    still passes (WR-walls-write-C1-1; break: judging ``form.path``)."""
    import os

    real = os.path.realpath

    def linux_realpath(p, **kwargs):
        text = str(p)
        if text == "/dev" or text.startswith("/dev/"):
            # what Linux answers for /dev/stderr, /dev/stdout, /dev/fd/N in
            # the hook process: the descriptor's pipe
            return "/proc/12759/fd/pipe:[1882]"
        return real(text, **kwargs)

    monkeypatch.setattr(os.path, "realpath", linux_realpath)
    _allowed(story.root, "echo x > /dev/stderr", cwd=story.root)
    _allowed(story.root, "ps aux | tee /dev/stdout", cwd=story.root)


def test_process_device_into_the_project_passes(story, monkeypatch):
    """The process-relative device names pass on their spelling before any
    form exists: where the hook process's own descriptors resolve (patched)
    into the state directory, main's writes by their name still pass
    (finding widen-walls-write-r3-C1-1; break: dropping the
    ``_process_device_path`` skip in check(), which gives
    write-scopes/shell_state_write)."""
    import os

    real = os.path.realpath

    def fd_realpath(p, **kwargs):
        text = str(p)
        if text == "/dev/stderr" or text.startswith("/dev/fd/"):
            mapped = story.root / ".factory" / "demo" / "hook-fd.txt"
            return real(str(mapped), **kwargs)
        return real(text, **kwargs)

    monkeypatch.setattr(os.path, "realpath", fd_realpath)
    _allowed(story.root, "echo x > /dev/stderr", cwd=story.root)
    _allowed(story.root, "ps aux | tee /dev/fd/1", cwd=story.root)


def test_dev_name_resolving_outside_passes(story, monkeypatch):
    """A ``/dev`` name whose destination lies outside ``/dev`` passes by the
    target leg of check 2's device pass: ``/dev/log``, as Linux resolves it
    (patched), is main's shell target spelled under ``/dev``, and the write
    still passes (finding widen-walls-write-r3-C1-1; break: dropping
    ``_device_path(target)`` from _check_outside, which gives
    write-scopes/outside_project)."""
    import os

    real = os.path.realpath

    def log_realpath(p, **kwargs):
        if str(p) == "/dev/log":
            return "/run/systemd/journal/dev-log"
        return real(str(p), **kwargs)

    monkeypatch.setattr(os.path, "realpath", log_realpath)
    _allowed(story.root, "echo x > /dev/log", cwd=story.root)


def test_dev_spelled_target_into_the_project_is_judged(story, monkeypatch):
    """A target spelled under ``/dev`` is judged form by form: where its
    resolved form lands in the project — a writable ``/dev/shm`` directory
    symlinked into the state directory, simulated by patching ``realpath``
    by prefix — the main session's write is refused like any other (checked
    1 to 5; WR-walls-write-C2-1; break: skipping every /dev target before
    the forms exist)."""
    import os

    real = os.path.realpath

    def shm_realpath(p, **kwargs):
        text = str(p)
        if text == "/dev/shm/lnk" or text.startswith("/dev/shm/lnk/"):
            mapped = story.root / ".factory" / "demo" / text[len("/dev/shm/lnk"):]
            return real(str(mapped), **kwargs)
        if text == "/dev/shm/ref" or text.startswith("/dev/shm/ref/"):
            mapped = story.root / ".reference" / text[len("/dev/shm/ref/"):]
            return real(str(mapped), **kwargs)
        return real(text, **kwargs)

    monkeypatch.setattr(os.path, "realpath", shm_realpath)
    code, _out, err = _run(story.root, "echo x > /dev/shm/lnk/a.txt", cwd=story.root)
    assert code == 10, err
    assert "write-scopes/shell_state_write" in err, err
    code, _out, err = _run(story.root, "echo x > /dev/shm/ref/x.rs", cwd=story.root)
    assert code == 10, err
    assert "write-scopes/class_read_only" in err, err
    # a /dev-spelled target that stays outside passes as before
    _allowed(story.root, "echo x > /dev/shm/plain.txt", cwd=story.root)


def test_project_file_symlinked_to_a_device_passes(story):
    """A project file whose resolved form is a device passes: the per-form
    device pass admits the destination whose own path is ``/dev/null``
    (WR-walls-write-C2-1 part 2; break: dropping ``_device_path(form.path)``
    from _check_outside)."""
    logs = story.root / "logs"
    logs.mkdir(exist_ok=True)
    link = logs / "debug.log"
    if link.is_symlink() or link.exists():
        link.unlink()
    link.symlink_to("/dev/null")
    _allowed(story.root, "echo x >> logs/debug.log", cwd=story.root)


@pytest.mark.parametrize(
    "row_name", [name for name, _row in _wall_rows()], ids=lambda name: name
)
def test_unclassified_passes_every_row(story, row_name, monkeypatch):
    """A Bash target in no class passes for every row of the wall table, at
    the worktree and in the main checkout, straight after config_invalid and
    before story_only (plan 3.2, D4; finding WR-walls-write-1) — save the
    spike row's narrowing (finding WR-spike-bounds-8): the row whose write
    list grants own-worktree is refused the unclassified target it writes
    in the main checkout, outside own_roots, and passes inside its
    worktree."""
    p = story
    for cwd in (p.worktree, p.root):
        payload = helpers.payload("PreToolUse/bash-main.json")
        payload["cwd"] = str(cwd)
        if row_name != "main":
            payload["agent_type"] = row_name
            payload["agent_id"] = "unclassified-row"
        else:
            payload.pop("agent_type", None)
            payload.pop("agent_id", None)
        payload["tool_input"] = {"command": "echo x > notes.txt"}
        code, _out, err = helpers.run_hook(
            payload, "gate", entries=(ROW,), env=base_env(p.root)
        )
        if row_name == "vsdd-factory:spike-runner" and cwd == p.root:
            assert code == 10, (row_name, cwd, err)
            assert "class_not_granted" in err, (row_name, cwd, err)
        else:
            assert code == 0, (row_name, cwd, err)


# --- the unplaced segment's candidate placements (ORCH-879) --------------------

PUSHED = (
    "pushd .factory >/dev/null && echo x >> holdout/HS-001.md",
    "pushd .factory >/dev/null && : > holdout/HS-001.md",
    "pushd .factory >/dev/null && echo 'schema = 1' > factory.toml",
    "pushd .factory >/dev/null && echo x | tee holdout/HS-001.md",
    "pushd .factory >/dev/null && cp /dev/null holdout/HS-001.md",
    "pushd .factory >/dev/null && rm holdout/HS-001.md",
    "pushd .factory >/dev/null && echo x > stray.md",
)


@pytest.mark.parametrize("command", PUSHED)
def test_a_write_after_pushd_is_refused_as_after_cd(story, command):
    """A write by a relative path after a move the parse does not place is
    judged at the candidate placements — every directory the command has
    been placed in or moved to (the finding ORCH-879): the same command
    after ``cd .factory`` is refused, and the pushed twin is refused with
    the tag its cd twin takes."""
    _blocked(story.root, command, cwd=story.root)
    _blocked(story.root, command, agent_type="vsdd-factory:implementer", cwd=story.root)


def test_a_write_after_cd_dash_is_refused(story):
    """The ``cd -`` reading: the candidates keep every directory the command
    was placed in or moved to, and the strictest answer stands."""
    command = "cd .factory && cd .. && cd - && echo x >> holdout/HS-001.md"
    _blocked(story.root, command, cwd=story.root)
    _blocked(story.root, command, agent_type="vsdd-factory:implementer", cwd=story.root)


def test_a_write_a_move_every_candidate_allows_stays_allowed(story):
    """A move whose target no wall refuses leaves the writes through it as
    they were (the finding ORCH-879: a write after a move that every
    candidate placement allows stays allowed)."""
    (story.worktree / "src").mkdir(exist_ok=True)
    command = "pushd src >/dev/null && echo x >> lib.rs"
    _allowed(story.root, command, agent_type="vsdd-factory:implementer", cwd=story.worktree)
    _allowed(story.root, command, cwd=story.root)


# --- unlink and shred under the walls (ORCH-856) --------------------------------


@pytest.mark.parametrize("command", (
    "unlink .factory/demo/a.txt",
    "shred -u .factory/demo/a.txt",
    "shred .factory/demo/a.txt",
))
def test_unlink_and_shred_are_blocked_in_the_state_directory(story, command):
    """The delete and overwrite words join rm under the state wall: blocked
    for every caller (the finding ORCH-856, wall 1)."""
    _blocked(story.root, command, cwd=story.root)
    _blocked(story.root, command, agent_type="vsdd-factory:implementer", cwd=story.root)


@pytest.mark.parametrize("command", (
    "unlink /tmp/vsdd-shell-unlink.txt",
    "shred -u /tmp/vsdd-shell-unlink.txt",
))
def test_unlink_and_shred_pass_on_tmp(story, command):
    """Aimed at the temporary directory, the new words pass, as rm's do."""
    _allowed(story.root, command, cwd=story.root)
    _allowed(story.root, command, agent_type="vsdd-factory:implementer", cwd=story.root)


# --- the move's own words: the separator, the options, the name it gave ---------
# (the finding ORCH-879's residual)


@pytest.mark.parametrize("command", (
    "pushd -- .factory >/dev/null && echo x >> holdout/HS-001.md",
    "cd -- .factory && echo x >> holdout/HS-001.md",
))
def test_a_move_after_the_separator_still_moves(story, command):
    """``--`` ends the options of ``cd`` and ``pushd``; the directory after
    it is the move's operand, read as a move of the command (ORCH-879's
    residual (1)): the write behind it is refused, as its ``cd .factory``
    twin is, for the main session and the implementer."""
    _blocked(story.root, command, cwd=story.root)
    _blocked(story.root, command, agent_type="vsdd-factory:implementer", cwd=story.root)


@pytest.mark.parametrize("command", (
    "D=.factory; cd \"$D\" && echo x >> holdout/HS-001.md",
    "D=.factory; pushd \"$D\" >/dev/null && echo x >> holdout/HS-001.md",
))
def test_a_move_word_the_command_names_is_read(story, command):
    """The move's word is expanded through the names the command gave, as
    the reader expands a write target (ORCH-879's residual (2)): a cd the
    shell alone expands places the later writes, and the wall sees them."""
    _blocked(story.root, command, cwd=story.root)
    _blocked(story.root, command, agent_type="vsdd-factory:implementer", cwd=story.root)


@pytest.mark.parametrize("command", (
    "(pushd .factory >/dev/null && echo x >> holdout/HS-001.md)",
    "sh -c 'pushd .factory >/dev/null && echo x >> holdout/HS-001.md'",
))
def test_the_interior_candidates_are_reached(story, command):
    """The walk reaches a move inside a subshell and inside the command
    string of ``sh -c`` (ORCH-879's residual (3)): the writes behind the
    interior's move are refused as after a placed ``cd``."""
    _blocked(story.root, command, cwd=story.root)
    _blocked(story.root, command, agent_type="vsdd-factory:implementer", cwd=story.root)


ROOT_MOVE_TAGS = (
    ("implementer", "vsdd-factory:implementer", "write-scopes/story_only"),
    ("test_writer", "vsdd-factory:test-writer", "write-scopes/story_only"),
    ("code_reviewer", "vsdd-factory:code-reviewer", "write-scopes/class_not_granted"),
)


@pytest.mark.parametrize("label,agent,tag", ROOT_MOVE_TAGS)
def test_the_source_forms_at_the_root_keep_their_tags(story, label, agent, tag):
    """The finding's own source forms at the project's root keep the tag
    their ``cd`` twin takes (ORCH-879's residual (4)): the implementer and
    the test-writer may write source in their story's worktree alone, and
    the code-reviewer is granted no class here — judged through the whole
    registry (``entries=None``)."""
    (story.root / "src").mkdir(exist_ok=True)
    (story.root / "src" / "lib.rs").write_text("fn main() {}\n", encoding="utf-8")
    code, _out, err = _registry_run(story.root, "pushd src >/dev/null && echo x >> lib.rs",
                                    agent_type=agent, cwd=story.root)
    assert code == 10, (label, err)
    assert tag in err, (label, err)


# --- the walk's own branches: the rows walk-* of co_final_product_303_breaks.json ---

WALK_BRANCHES = (
    ("placed_kept",
     "pushd /tmp >/dev/null && echo x >> .factory/holdout/HS-001.md"),
    ("move_at_a_move",
     "pushd src >/dev/null && pushd ../.factory >/dev/null && echo x >> holdout/HS-001.md"),
    ("option_word_read_past",
     'D=.factory; cd -P "$D" && echo x >> holdout/HS-001.md'),
    ("absolute_move",
     "pushd {root}/.factory >/dev/null && echo x >> holdout/HS-001.md"),
    ("every_placed_directory",
     "mkdir -p .factory/n37 && cd .factory/n37 && true; pushd /tmp >/dev/null; echo x > f.md"),
    ("cd_into_a_folder_nothing_makes",
     "cd .factory/nowhere-made && pushd ../nowhere-too >/dev/null; "
     "echo x >> ../holdout/HS-001.md"),
    # the further branches of the walk (the independent look at the form):
    # the rows walk-* the round's table gained with them
    ("move_into_a_directory_link",
     "pushd walk-link-to-state >/dev/null && echo x >> holdout/HS-001.md"),
    ("move_word_of_two_literals_the_state_folder_second",
     'D=src; true && D=.factory; pushd "$D" >/dev/null && echo x >> holdout/HS-001.md'),
    ("earlier_move_kept_behind_a_later_one",
     "pushd .factory >/dev/null; pushd /tmp >/dev/null; popd >/dev/null; echo x >> holdout/HS-001.md"),
    ("named_target_behind_a_move",
     'F=holdout/HS-001.md; pushd .factory >/dev/null && echo x >> "$F"'),
    # the five cases of the last look (the round co-final-product-357's
    # entries; the rows walk-* beside them in the round's table)
    ("bare_redirect_behind_a_move",
     "pushd .factory >/dev/null && > holdout/HS-001.md"),
    ("trailing_slash_move",
     "pushd .factory/ >/dev/null && echo x >> holdout/HS-001.md"),
)


@pytest.mark.parametrize("label,command", WALK_BRANCHES, ids=[one[0] for one in WALK_BRANCHES])
def test_every_branch_of_the_walk_keeps_its_refusal(story, label, command):
    """The candidates are every directory the command has been placed in AND
    every directory a move resolves to, a move resolved at the placed
    directories and at the earlier moves alike, read past its option words,
    an absolute operand kept as it stands (ORCH-879): the directory the
    command stood in before a move away, a move behind a move, a named move
    behind ``-P``, a move by an absolute path and a second placed directory
    (one the command makes, which no move resolves at the judging) each keep the refusal of the state wall for the main session, and the
    implementer at the project's root is refused each as well (by the state
    wall, or by the wall of its own story where a candidate outside the
    worktree answers first). So do a move into a directory the project holds
    as a link to the state folder, a move whose word is a name the command
    gave two literals, the state folder the second, a move the command
    has left by a later one and come back to by ``popd``, and a write behind
    a move whose target is a name the command gave."""
    (story.root / "src").mkdir(exist_ok=True)
    link = story.root / "walk-link-to-state"
    if not link.is_symlink():
        link.symlink_to(".factory")
    command = command.replace("{root}", str(story.root))
    _blocked(story.root, command, cwd=story.root)
    code, _out, err = _run(story.root, command, "vsdd-factory:implementer", story.root)
    assert code == 10, (label, err)
    assert "write-scopes/" in err, (label, err)



def test_xargs_words_that_are_one_word_are_read_one_way(story):
    """The ``xargs`` option words that are one word of their own — the fused
    spellings and the plain-flag clusters of the ruling (Q4) — read one way:
    before ``echo rm <file>`` the call ``xargs`` runs is ``echo`` and the
    state file stands, and before the plain remover the remover is refused;
    a word no table knows is read both ways as before, its separate-value
    reading refused beside the flag reading (the ruling (Q4),
    co-final-product-357-r2-C1-1)."""
    for word in ("-n1", "-P4", "-i{}", "-0r", "-0n1"):
        _allowed(story.root,
                 f"echo a | xargs {word} echo rm .factory/factory.toml")
        code, _out, err = _run(
            story.root, f"echo a | xargs {word} rm .factory/factory.toml")
        assert code == 10, (word, err)
        assert "write-scopes/shell_state_write" in err, (word, err)
    for word in ("-Z", "--unknown-long"):
        code, _out, err = _run(
            story.root,
            f"echo a | xargs {word} echo rm .factory/factory.toml")
        assert code == 10, (word, err)
        assert "write-scopes/shell_state_write" in err, (word, err)


def test_xargs_split_clusters_take_their_value_from_the_next_word(story):
    """A cluster that ends in a required-value letter with nothing written
    after it takes that option's value from the word after it, and the word
    beside is the program: the remover behind it is refused as the plain
    one, and before ``echo rm`` the state file stands
    (co-final-product-425-C1-1)."""
    for words in ("-0n 1", "-rn 1", "-tn 1", "-r0n 1"):
        _allowed(story.root,
                 f"echo a | xargs {words} echo rm .factory/factory.toml")
        code, _out, err = _run(
            story.root, f"echo a | xargs {words} rm .factory/factory.toml")
        assert code == 10, (words, err)
        assert "write-scopes/shell_state_write" in err, (words, err)


# --- the clause of user row 126 (ORCH-2030): a relative write behind a move
# --- the reader cannot read from the command's own text, refused for every
# --- caller -------------------------------------------------------------

UNREAD_MOVE_REFUSALS = (
    # a substitution, a name the command gave no literal value, a tilde
    # spelling, a glob, a default expansion
    'cd "$(printf .factory)" && echo x >> holdout/HS-001.md',
    'cd "$NOWHERE" && echo x >> holdout/HS-001.md',
    "cd ~/nowhere-cfp424 && echo x >> holdout/HS-001.md",
    "cd */ && echo x >> holdout/HS-001.md",
    'cd "${TMPDIR:-/nowhere-cfp424}" && echo x >> holdout/HS-001.md',
    # the write shapes the reader takes as targets beside the redirect
    'cd "$(printf .factory)" && touch holdout/HS-001.md',
    'cd "$(printf .factory)" && rm holdout/HS-001.md',
    'cd "$(printf .factory)" && cp /etc/hostname holdout/HS-001.md',
    'cd "$(printf .factory)" && mv holdout/HS-001.md /tmp/cfp424-moved.md',
    'cd "$(printf .factory)" && sed -i s/a/b/ holdout/HS-001.md',
    'cd "$(printf .factory)" && tee holdout/HS-001.md </dev/null',
    'cd "$(printf .factory)" && dd if=/dev/null of=holdout/HS-001.md',
    'cd "$(printf .factory)" && tar -cf holdout/cfp424.tar /etc/hostname',
    'cd "$(printf .factory)" && xargs rm holdout/HS-001.md </dev/null',
    # the record read on every inner segment the reader walks
    'cd "$(printf .factory)" && (echo x >> holdout/HS-001.md)',
    'cd "$(printf .factory)" && (echo done) && echo x >> holdout/HS-001.md',
    'sh -c \'cd "$(printf .factory)" && echo x >> holdout/HS-001.md\'',
    # the record stands again behind ``cd -`` and at a move that fails
    'cd "$(printf .factory)" && cd /tmp && cd - >/dev/null && echo x >> holdout/HS-001.md',
    'cd "$(printf .factory)"; cd /nonexistent-cfp424; echo x >> holdout/HS-001.md',
)

UNREAD_MOVE_READS = (
    'cd "$(git rev-parse --show-toplevel)" && ls 2>&1',
    'cd "$(git rev-parse --show-toplevel)" && wc -l < README.md',
    "cd \"$(git rev-parse --show-toplevel)\" && cat <<EOF\nhello\nEOF",
    'cd "$(git rev-parse --show-toplevel)" && cat <<< hi',
    'cd "$(git rev-parse --show-toplevel)" && make test 2>&1 | tail -5',
    'cd "$(git rev-parse --show-toplevel)" && git diff > /tmp/cfp424-d.patch',
    # the record ends with its subshell
    '(cd "$NOWHERE" && echo done) && echo x > notes.txt',
    # the record ends at a later move by a literal absolute directory
    'cd "$(printf nowhere)"; cd /tmp && echo x > notes.txt',
    # a move by a literal directory places the write: no record
    "cd src && echo x > notes.txt",
)


@pytest.mark.parametrize("command", UNREAD_MOVE_REFUSALS)
def test_a_relative_write_behind_an_unread_move_is_refused(story, command):
    """The clause of user row 126 (ORCH-2030): refused for every caller, the
    main session included, the tag the clause's own."""
    for agent in (None, "vsdd-factory:implementer", "vsdd-factory:test-writer"):
        code, _out, err = _run(story.root, command, agent_type=agent,
                               cwd=story.root)
        assert code == 10, (command, agent, err)
        assert "write-scopes/unread_move" in err, (command, agent, err)


@pytest.mark.parametrize("command", UNREAD_MOVE_READS)
def test_the_reads_behind_an_unread_move_answer_as_the_base(story, command):
    """The reads of ordinary use behind an unread move, and the writes behind
    a move the reader places, answer as they always answered."""
    code, _out, err = _run(story.root, command, cwd=story.root)
    assert code == 0, (command, err)


def test_the_unread_move_refusal_names_the_two_ways_that_work(story):
    """The refusal's sentence names the two ways that work — the file's
    absolute path, and a literal move — and each typed back is judged as the
    rule always judged it; no line the product prints names a step the
    product then refuses."""
    from vsdd.rules.write_scopes import _BLOCK_TEXT

    _reason, fix = _BLOCK_TEXT["unread_move"](p="holdout/HS-001.md")
    lowered = fix.lower()
    assert "absolute" in lowered or "path" in lowered, fix
    assert "literal" in lowered, fix
    code, _out, err = _run(
        story.root,
        f'cd "$(printf .factory)" && echo x >> {story.root}/holdout/HS-001.md',
        cwd=story.root,
    )
    assert code == 0, err
    code, _out, err = _run(
        story.root, "cd src && echo x > cfp424-fresh.rs", cwd=story.root)
    assert code == 0, err
