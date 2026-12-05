"""The builders' bullet of ORCH-424's ruling, held true against the real
rules: what the hooks answer for each clause the bullet teaches.

The cells were measured on c579b2eb, 2026-12-04, through the real hook
runner in the world ``tests/hooks/test_method_command_spelling_permits.py``
builds (its makers are imported; nothing there is edited), for the
implementer and the test-writer in their own story worktree, at ``core`` and
at ``extended``:

1. the Write of a new file in a folder that does not exist yet, inside the
   caller's own globs (the project's ``[paths]`` name them, as the shipped
   sample project's do): no block — the folder is made by the write;
2. `mkdir -p <worktree>/src/pkg` as the whole Bash call: no permit — played
   from the project's root, from the caller's worktree, and as the
   worktree's own `cd` form with the relative operand, in the world where
   read-walls and secrets judge beside merge-guard;
3. `python -c "print(1)"`, `python3 -I -c ...`, `uv run python -c ...`, and
   `cd <worktree> && python -m pytest -q` where the configured command is
   another: no permit, each, from the same three standpoints;
4. the Write of a file under the temporary directory: no block — write-scopes
   stays silent under the temporary directory — and, since the ruling of
   2026-12-04 (ORCH-468), the auto-allow row `edit` answers `allow` for it
   where write-scopes and gate-guard judge, at `core` and at `extended`, for
   both callers; before the row, through the real launcher, the same Write
   got exit 0 and no decision (the unmeasured leg of platform-proven-7
   item 85, measured through the real launcher);
5. the Read of that file by the same caller: no block — the walls stay
   silent — and, since the ruling (ORCH-468, 2026-12-04), the auto-allow row
   `tmp-read` answers `allow` where read-walls and secrets judge; before it,
   no rule of the plugin answered such a Read. The `cat` of it still gets no
   permit: no rule of the plugin answers a `cat` under the temporary
   directory, so the platform's own permission decides, on the unmeasured
   leg of item 85;
6. the Write of `scratch.py` at the worktree's root: write-scopes refuses it
   (`unclassified`), and its remedy says where a scratch file goes — under
   the temporary directory.

Two positive controls keep the world honest: the bare configured command is
still permitted here, and `cat` of a file of the worktree, from the
worktree, at extended, where read-walls and secrets judge, is `allow` — the
world can permit a read form. A rule that later reads `mkdir` or an
interpreter one-liner, or blocks a builder's write under the temporary
directory, turns one of these red and the bullet is read again.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_auto_allow_rows import ROW, _install_standin
from tests.hooks.test_method_command_spelling_permits import (
    CALLERS,
    SCOPES,
    TEST_COMMAND,
    _configured_test_command,
    _project,
)
from vsdd.hooks import registry

WRITE_ROW = next(e for e in registry.RULES if e.id == "write-scopes")
READ_ROW = next(e for e in registry.RULES if e.id == "read-walls")

#: The [paths] the world's projects grow, in the shape of the shipped sample
#: project's factory.toml: the globs the callers' own writes sit inside.
PATHS = '\n[paths]\nsource = ["tally/**", "tools/**"]\ntests = ["tests/**"]\n'

#: Each caller's own write for cell 1: inside ITS globs, and the folder does
#: not exist yet — `tally/deep/pkg` and `tests/pkg` are made by the Write.
NEW_FOLDER_OF = {
    "vsdd-factory:implementer": ("tally", "deep", "pkg", "module.py"),
    "vsdd-factory:test-writer": ("tests", "pkg", "test_new.py"),
}

ONE_LINERS = (
    ("python-c", "python -c \"print(1)\""),
    ("python3-I-c", "python3 -I -c \"print(1)\""),
    ("uv-run-python-c", "uv run python -c \"print(1)\""),
    ("node-e", "node -e \"console.log(1)\""),
    ("alien-pytest", "cd '{wt}' && python -m pytest -q"),
)

#: The rules the auto-allow read form asks to judge: as in an install,
#: read-walls and secrets judge beside merge-guard. Without them the read
#: form answers nothing anywhere (measured 2026-12-04, mark 9cd031be).
FULL_JUDGING = ("merge-guard", "read-walls", "secrets")

#: The standpoints a Bash cell is played from: the call typed at the
#: project's root, typed at the caller's worktree, and typed with its own
#: `cd` into the worktree (the operand relative — the form the methods
#: teach). A template that already carries its own `cd` keeps it.
STANDPOINTS = ("root", "worktree", "cd")

#: Cell 2's spellings, one per standpoint: the operand absolute from the
#: root and from the worktree, relative under the call's own `cd`.
MKDIR_FORMS = (
    ("from-the-root", "mkdir -p '{wt}/src/pkg'", "root"),
    ("from-the-worktree", "mkdir -p '{wt}/src/pkg'", "worktree"),
    ("own-cd", "mkdir -p src/pkg", "cd"),
)

#: Cell 3's spellings: every one-liner from every standpoint. A template
#: that carries its own `cd` (the alien pytest form) is crossed with the
#: `root` and `worktree` standpoints alone: its own `cd` IS the third
#: standpoint, and crossing it again plays the same call from the same
#: directory twice (fix-builder-sentence-C2-1).
ONE_LINER_FORMS = tuple(
    (f"{label}-from-{standpoint}", template, standpoint)
    for label, template in ONE_LINERS
    for standpoint in (
        ("root", "worktree")
        if template.lstrip().startswith("cd ")
        else STANDPOINTS
    )
)

#: Cell 5's `cat` spellings, one per standpoint (the scratch path absolute
#: throughout: the file stands under the temporary directory).
CAT_FORMS = (
    ("from-the-root", "root"),
    ("from-the-worktree", "worktree"),
    ("own-cd", "cd"),
)


def _standpoint_cwd(standpoint, root, worktree):
    """Where the call is typed: the caller's worktree, else the root (a call
    with its own `cd` is typed from the root)."""
    return worktree if standpoint == "worktree" else root


def _own_cd(command, worktree):
    """The command under its own `cd` into the worktree; a template that
    carries one (the alien pytest form) keeps it as it stands."""
    if command.lstrip().startswith("cd "):
        return command
    return f"cd '{worktree}' && {command}"


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    """Both scopes' projects — their factory.toml grown the [paths] of the
    sample project — and the rule's stand-ins bound for the module."""
    tmp = tmp_path_factory.mktemp("builder-world")
    monkeypatch = pytest.MonkeyPatch()
    _install_standin(monkeypatch, tmp / "standin-plugin")
    built = {}
    for scope in SCOPES:
        root, worktree = _project(tmp, scope)
        factory = root / ".factory" / "factory.toml"
        factory.write_text(factory.read_text(encoding="utf-8") + PATHS,
                           encoding="utf-8")
        # the configured command the "alien" cell of cell 3 is not
        printed = _configured_test_command(root, tmp)
        assert printed == TEST_COMMAND, (printed, TEST_COMMAND)
        built[scope] = (root, worktree, printed)
    try:
        yield tmp, built
    finally:
        monkeypatch.undo()


def _fire(world, entries, tool, tool_input, caller, scope, cwd=None):
    """One PreToolUse call through the real hook runner, as
    test_method_command_spelling_permits._run stands the environment."""
    _tmp, built = world
    root, worktree, _printed = built[scope]
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "session_id": "mcs-1",
        "cwd": str(cwd or root),
        "permission_mode": "default",
        "agent_type": caller,
        "agent_id": "mcs-1",
        "tool_input": tool_input,
    }
    env = {
        "VSDD_FACTORY_ROOT": str(root),
        "VSDD_EVENTS_DIR": str(root / ".factory" / "events"),
        "HOME": str(Path(root).parent),
        "AA_JUDGING": "[\"merge-guard\"]",
        "AA_JUDGE": "{}",
    }
    code, out, err = helpers.run_hook(payload, "gate", entries=list(entries),
                                      env=env)
    assert code in (0, 10), (out, err)
    decision = None
    if out.strip():
        parsed = json.loads(out)
        specific = parsed.get("hookSpecificOutput", {})
        decision = (specific.get("permissionDecision"),
                    specific.get("permissionDecisionReason", ""))
    return root, worktree, code, decision, err


def _bash(root, command, caller, cwd, judging=("merge-guard",)):
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "session_id": "mcs-1",
        "cwd": str(cwd),
        "permission_mode": "default",
        "agent_type": caller,
        "agent_id": "mcs-1",
        "tool_input": {"command": command},
    }
    env = {
        "VSDD_FACTORY_ROOT": str(root),
        "VSDD_EVENTS_DIR": str(root / ".factory" / "events"),
        "HOME": str(Path(root).parent),
        "AA_JUDGING": json.dumps(list(judging)),
        "AA_JUDGE": "{}",
    }
    code, out, err = helpers.run_hook(payload, "gate", entries=[ROW], env=env)
    assert code == 0, (out, err)
    if not out.strip():
        return None
    parsed = json.loads(out)
    specific = parsed.get("hookSpecificOutput", {})
    return (specific.get("permissionDecision"),
            specific.get("permissionDecisionReason", ""))


#: The judging the ruling's write cell asks (ORCH-468): as in an install,
#: write-scopes and gate-guard judge beside merge-guard.
EDIT_JUDGING = ("merge-guard", "write-scopes", "gate-guard")

#: The judging the ruling's read cell asks: read-walls and secrets beside
#: merge-guard.
READ_JUDGING = ("merge-guard", "read-walls", "secrets")


def _row(world, tool, tool_input, caller, scope, judging, entries):
    """One PreToolUse call through the real hook runner, the auto-allow row
    fired beside the entries named, with the given judging: the decision as
    ``(decision, reason)`` or ``None`` (ORCH-468)."""
    _tmp, built = world
    root, _worktree, _printed = built[scope]
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "session_id": "mcs-1",
        "cwd": str(root),
        "permission_mode": "default",
        "agent_type": caller,
        "agent_id": "mcs-1",
        "tool_input": tool_input,
    }
    env = {
        "VSDD_FACTORY_ROOT": str(root),
        "VSDD_EVENTS_DIR": str(root / ".factory" / "events"),
        "HOME": str(Path(root).parent),
        "AA_JUDGING": json.dumps(list(judging)),
        "AA_JUDGE": "{}",
    }
    code, out, err = helpers.run_hook(payload, "gate", entries=list(entries),
                                      env=env)
    assert code in (0, 10), (out, err)
    decision = None
    if out.strip():
        parsed = json.loads(out)
        specific = parsed.get("hookSpecificOutput", {})
        decision = (specific.get("permissionDecision"),
                    specific.get("permissionDecisionReason", ""))
    return decision


def _permit(world, scope, caller, command):
    """The positive control's answer: the rule permits."""
    _tmp, built = world
    root, _worktree, _printed = built[scope]
    decision = _bash(root, command, caller, root)
    assert decision is not None and decision[0] == "allow", (command, decision)
    assert "auto-allow" in decision[1], decision


def _no_block(world, tool, tool_input, caller, scope):
    """The cell's answer: the write-side row stays silent — no block."""
    root, _worktree, code, _decision, err = _fire(
        world, [WRITE_ROW], tool, tool_input, caller, scope)
    assert code == 0, err
    return root


# --- cell 1: a folder is made by writing a file into it ----------------------


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_a_write_into_a_new_folder_is_not_blocked(world, scope, caller):
    """The Write of a new file in a folder that does not exist yet, inside
    the caller's own globs: no block — the folder is made by the write."""
    relative = NEW_FOLDER_OF[caller]
    _tmp, built = world
    root, worktree, _printed = built[scope]
    target = worktree.joinpath(*relative)
    assert not target.parent.exists(), target
    _no_block(world, "Write", {"file_path": str(target), "content": "x = 1\n"},
              caller, scope)


# --- cell 2: mkdir as the whole Bash call -------------------------------------


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("standpoint, template, where", MKDIR_FORMS)
def test_mkdir_gets_no_permit(world, scope, caller, standpoint, template, where):
    """`mkdir -p <worktree>/src/pkg` as the whole Bash call: no permit —
    a folder is made by writing a file into it. Played in the world where
    read-walls and secrets judge, from the root, from the worktree and as
    the worktree's own `cd` form: a rule that later reads `mkdir` answers
    `allow` here and turns this red."""
    _tmp, built = world
    root, worktree, _printed = built[scope]
    command = template.replace("{wt}", str(worktree))
    if where == "cd":
        command = _own_cd(command, worktree)
    decision = _bash(root, command, caller,
                     _standpoint_cwd(where, root, worktree), FULL_JUDGING)
    assert decision is None, (standpoint, command, decision)


# --- cell 3: the interpreter one-liners ---------------------------------------


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("standpoint, template, where", ONE_LINER_FORMS)
def test_an_interpreter_one_liner_gets_no_permit(world, scope, caller, standpoint,
                                                 template, where):
    """A quick check is a test run by the configured command, never an
    interpreter one-liner: each form here gets no permit, from the root,
    from the worktree and as the worktree's own `cd` form, in the world
    where read-walls and secrets judge — a rule that later reads an
    interpreter one-liner answers `allow` here and turns this red."""
    _tmp, built = world
    root, worktree, _printed = built[scope]
    command = template.replace("{wt}", str(worktree))
    if where == "cd":
        command = _own_cd(command, worktree)
    decision = _bash(root, command, caller,
                     _standpoint_cwd(where, root, worktree), FULL_JUDGING)
    assert decision is None, ("one-liner", standpoint, command, decision)


# --- cell 4: a write under the temporary directory ----------------------------


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_a_write_under_the_temporary_directory_is_not_blocked(world, scope,
                                                              caller):
    """The Write of a file under the temporary directory: no block —
    write-scopes stays silent under the temporary directory — and the
    auto-allow row `edit` answers `allow`, where write-scopes and gate-guard
    judge, at `core` and at `extended`, for both callers (ORCH-468, ruled
    2026-12-04; before the row, through the real launcher, the same Write
    got exit 0 and no decision — the unmeasured leg of platform-proven-7
    item 85)."""
    _tmp = world[0]
    scratch = _tmp / "scratch-area" / "note.md"
    scratch.parent.mkdir(parents=True, exist_ok=True)
    tool_input = {"file_path": str(scratch), "content": "hi\n"}
    _no_block(world, "Write", dict(tool_input), caller, scope)
    decision = _row(world, "Write", dict(tool_input), caller, scope,
                    EDIT_JUDGING, entries=[WRITE_ROW, ROW])
    assert decision is not None and decision[0] == "allow", decision
    assert f"auto-allow ({scope}): edit" in decision[1], decision


# --- cell 5: reading the scratch file back ------------------------------------


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_the_read_back_of_a_scratch_file_is_not_blocked(world, scope, caller):
    """The Read of a file under the temporary directory by the same caller:
    the walls stay silent — no block, and no refusal (measured 2026-12-04) —
    and the auto-allow row `tmp-read` answers `allow`, where read-walls and
    secrets judge (ORCH-468, ruled 2026-12-04; before it no rule of the
    plugin answered such a Read, on the unmeasured leg of item 85)."""
    scratch = world[0] / "scratch-area" / "note.md"
    _root, _worktree, code, _decision, err = _fire(
        world, [READ_ROW], "Read", {"file_path": str(scratch)}, caller, scope)
    assert code == 0, err
    decision = _row(world, "Read", {"file_path": str(scratch)}, caller, scope,
                    READ_JUDGING, entries=[READ_ROW, ROW])
    assert decision is not None and decision[0] == "allow", decision
    assert f"auto-allow ({scope}): tmp-read" in decision[1], decision


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("standpoint, where", CAT_FORMS)
def test_cat_of_a_scratch_file_gets_no_permit(world, scope, caller, standpoint,
                                              where):
    """`cat` of the scratch file: no permit — the ordinary prompt decides.
    Cause, as for the Read: no rule of the plugin answers a `cat` under the
    temporary directory, whichever standpoint the call is typed from; the
    platform's own permission decides (item 85's unmeasured leg)."""
    scratch = world[0] / "scratch-area" / "note.md"
    _tmp, built = world
    root, worktree, _printed = built[scope]
    command = f"cat '{scratch}'"
    if where == "cd":
        command = _own_cd(command, worktree)
    decision = _bash(root, command, caller,
                     _standpoint_cwd(where, root, worktree), FULL_JUDGING)
    assert decision is None, ("cat", standpoint, command, decision)


# --- cell 6: a scratch file at the worktree's root -----------------------------


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_a_scratch_file_at_the_worktree_root_is_refused(world, scope, caller):
    """The Write of `scratch.py` at the worktree's root: write-scopes
    refuses it, and its remedy says where a scratch file goes."""
    _tmp, built = world
    root, worktree, _printed = built[scope]
    _root, _worktree, code, _decision, err = _fire(
        world, [WRITE_ROW],
        "Write", {"file_path": str(worktree / "scratch.py"), "content": "1\n"},
        caller, scope)
    assert code == 10, (code, err)
    assert "write-scopes/" in err, err
    assert "scratch files go under" in err, err


# --- the positive controls -----------------------------------------------------


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_the_bare_configured_command_is_still_permitted(world, scope, caller):
    """The world answers: the configured command, bare, is permitted."""
    _tmp, built = world
    root, worktree, printed = built[scope]
    _permit(world, scope, caller, f"cd '{worktree}' && {printed}")


@pytest.mark.parametrize("caller", CALLERS)
def test_a_read_form_of_the_worktree_is_permitted(world, caller):
    """The world can permit a read form: `cat` of a file of the caller's
    worktree, typed from the worktree, at extended, where read-walls and
    secrets judge, is `allow` (measured 2026-12-04, mark 9cd031be)."""
    _tmp, built = world
    root, worktree, _printed = built["extended"]
    decision = _bash(root, f"cat '{worktree}/src/stats.py'", caller, worktree,
                     FULL_JUDGING)
    assert decision is not None and decision[0] == "allow", decision
    assert "auto-allow" in decision[1], decision
