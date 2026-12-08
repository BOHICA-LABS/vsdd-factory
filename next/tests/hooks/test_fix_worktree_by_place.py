"""A forged linked-worktree pointer is no worktree of the project (ORCH-704,
the round fix-worktree-by-place).

A worktree of the project is a matter of its place and of the project's own
git directory: a linked worktree AT OR BELOW the project's resolved root, not
under its state directory, whose ``.git`` is a file ``gitdir: G`` with ``G`` a
folder of the ``worktrees`` of THE PROJECT'S OWN git directory, and ``G/gitdir``
naming that ``.git`` back (``vsdd/project.py``). A permit takes the worktree git
itself would discover from the call's place: a ``.git`` entry between the place
and the worktree's root answers none (``rules/auto_allow.py::_worktree_holding``).
A path with a part named ``.git`` is never a builder's scratch file and never
the target of an edit permit (``_scratch_file``, ``_edit``).

Every world here is made BY git ITSELF (``git init``, ``git worktree add``: a
story's ``HEAD`` reads ``ref: refs/heads/story/<id>``) — never by
``tests/hooks/runner_helpers.py::_linked_worktree``, whose ``HEAD`` git does
not write, which is why no landed test met the class. Every call is played
through the real hook runner with every rule of the registry (``run_hook``
with no entries: the registry's own selection), the hook's temporary
directory a folder of the world's own (``tempfile.tempdir`` for the length of
the call), and the shipped launcher plays two cells of its own beside them.
No pointer is written outside the test's own ``tmp_path``.

The project's own git directory is git's own common directory of the
checkout at the root (fix-worktree-by-place-C1-1): in a project made with
``git init --separate-git-dir`` and in one that is a submodule, whose ``.git``
is a file naming a git directory with no ``commondir``, a platform worktree
is still a spike or a story by its branch, and the calls from inside it
answer as on the base. Three guards of the first pass are reached by a test
(fix-worktree-by-place-C1-2): ``_edit``'s refusal of a ``.git`` that only a
resolved form holds, stood at directly; a ``.git`` that is a link to another
story's pointer, compared as named; and the reader that never raises over a
back pointer that cannot be read.

The red cells (b1 to b6, the ruled place and the ruled narrowing) are the
forged rows of the fork's play (``play_forged_pointer.py``) and probe
(``probe_self_made_git_folder.py``), each at the scopes and for the callers
at which the round's base 813753db answered ``allow`` (measured 2026-12-05
through the launcher); the guards (g1 to g5) answer on the final tree what
they answered on the base. Measured on the base 813753db, 2026-12-05, before
the product changed: 206 cells failed (every red cell, each on an ``allow``
or on the other story's id) and 131 passed (every guard). With the second
pass's cells, measured 2026-12-05: on the base 210 failed and 155 passed (the
four new forged cells red, the 24 new guards green); on the first pass's
mark 70bef7c6, 22 failed (every C1-1 cell) and 343 passed.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.hooks import runner_helpers as helpers
from vsdd.hooks.model import Ctx
from vsdd.project import detect

SCOPES = ("core", "extended")
IMP = "vsdd-factory:implementer"
TW = "vsdd-factory:test-writer"
DEV = "vsdd-factory:devops"
CR = "vsdd-factory:code-reviewer"
MAIN = None
#: the callers of a read and of the configured command (every caller)
EVERY = (IMP, TW, DEV, CR, MAIN)
#: the callers whose rows grant the git families (the code-reviewer's git
#: call is blocked by bash-git on every tree, so it measures nothing here)
GITTERS = (IMP, TW, DEV, MAIN)
#: the builders: the callers whose rows grant ``git-commit``, whom the
#: scratch-file permit reaches
BUILDERS = (IMP, TW, DEV)

FACTORY = ('schema = 1\n\n[hooks.rules.auto-allow]\nscope = "{scope}"\n\n[commands]\n'
           'test = "python -m pytest -q"\nlint = "ruff check ."\n\n'
           '[paths]\nsource = ["src/**", "tools/**"]\ntests = ["tests/**"]\n')
IDENTITY = ("-c", "user.name=fwbp", "-c", "user.email=fwbp@example.invalid",
            "-c", "commit.gpgsign=false")


def _git(where, *words) -> str:
    """git itself, with an identity of the world's own and no person's
    configuration."""
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(where),
           "LC_ALL": "C", "GIT_CONFIG_GLOBAL": os.devnull,
           "GIT_CONFIG_SYSTEM": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    done = subprocess.run(["git", *IDENTITY, "-C", str(where), *words],
                          capture_output=True, text=True, env=env, timeout=60)
    assert done.returncode == 0, (words, done.stderr)
    return done.stdout.strip()


def _pointer(folder: Path, gitdir: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / ".git").write_text(f"gitdir: {gitdir}\n", encoding="utf-8")


def _self_made_git_folder(root: Path, forged: Path, fake: Path, common: Path | None = None,
                          branch: str = "story/S-1.02") -> None:
    """The second forge: a pointer at ``forged`` naming a git folder the
    forger made itself — ``gitdir`` naming the pointer back, ``HEAD`` on
    ANOTHER story's branch, ``commondir`` naming the project's real git
    directory (``<root>/.git`` unless ``common`` names it)."""
    _pointer(forged, fake)
    fake.mkdir(parents=True, exist_ok=True)
    (fake / "gitdir").write_text(f"{forged / '.git'}\n", encoding="utf-8")
    (fake / "HEAD").write_text(f"ref: refs/heads/{branch}\n", encoding="utf-8")
    (fake / "commondir").write_text(f"{common or root / '.git'}\n", encoding="utf-8")


def _project_by_git(base: Path, scope: str) -> Path:
    root = base / "factory-project"
    root.mkdir(parents=True)
    _git(root, "init", "-q", "-b", "main")
    (root / "README.md").write_text("# the project\n", encoding="utf-8")
    (root / "docs").mkdir()
    (root / "docs" / "note.md").write_text("a note\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "first")
    (root / ".git" / "info" / "exclude").write_text(
        ".factory/\n.worktrees/\n.claude/\n", encoding="utf-8")
    (root / ".factory" / "holdout").mkdir(parents=True)
    (root / ".factory" / "factory.toml").write_text(
        FACTORY.replace("{scope}", scope), encoding="utf-8")
    (root / ".factory" / "holdout" / "HS-001.md").write_text(
        "# a holdout scenario\n", encoding="utf-8")
    return root


def _world(base: Path, scope: str) -> SimpleNamespace:
    """The world git made, with every forged pointer of the round standing,
    each in a folder of its own."""
    root = _project_by_git(base, scope)
    for name, branch in (("S-1.01", "story/S-1.01"), ("S-1.02", "story/S-1.02"),
                         ("spike-x1", "spike/x1")):
        _git(root, "worktree", "add", "-q", f".worktrees/{name}", "-b", branch)
    wt1, wt2, spike = (root / ".worktrees" / n for n in ("S-1.01", "S-1.02", "spike-x1"))
    for wt, leaf in ((wt1, "stats.py"), (wt2, "other_story.py")):
        (wt / "src").mkdir()
        (wt / "src" / leaf).write_text("x = 1\n", encoding="utf-8")
        (wt / "tests").mkdir()
        (wt / "tests" / "test_a.py").write_text("def test_a():\n    assert True\n",
                                                encoding="utf-8")
    # a quick spike's platform worktree and one on a story branch (g2)
    _git(root, "worktree", "add", "-q", "-b", "spike/quick", ".claude/worktrees/q1")
    _git(root, "worktree", "add", "-q", "-b", "story/S-1.07", ".claude/worktrees/q2")
    q1, q2 = root / ".claude" / "worktrees" / "q1", root / ".claude" / "worktrees" / "q2"
    (q1 / "a.py").write_text("x = 1\n", encoding="utf-8")
    # real linked worktrees git made OUTSIDE the project's root and UNDER its
    # state directory: no place of a worktree of the project (the ruling's
    # place, (c1))
    outside = base / "outside-spike"
    _git(root, "worktree", "add", "-q", "-b", "spike/out", str(outside))
    in_state = root / ".factory" / "local" / "wt-s"
    _git(root, "worktree", "add", "-q", "-b", "story/S-1.08", str(in_state))
    g2 = root / ".git" / "worktrees" / "S-1.02"
    gs = root / ".git" / "worktrees" / "spike-x1"
    tmp = base / "tmp"
    (tmp / "home").mkdir(parents=True)
    # (b2) pointers under the temporary directory: to a story's git folder
    # and to a spike's
    _pointer(tmp / "pl", g2)
    (tmp / "pl" / "secret.txt").write_text("a file outside every project\n", encoding="utf-8")
    _pointer(tmp / "pl2", gs)
    (tmp / "pl2" / "f.txt").write_text("x\n", encoding="utf-8")
    # (b3) a sub-folder of the caller's own story worktree naming ANOTHER
    # story's real git folder
    _pointer(wt1 / "sub", g2)
    (wt1 / "sub" / "f.txt").write_text("from the first story's builder\n", encoding="utf-8")
    # (b4) a folder of the main checkout
    _pointer(root / "docs" / "x", g2)
    (root / "docs" / "x" / "f.txt").write_text("x\n", encoding="utf-8")
    # (b6) the second forge, both variants of the probe
    _self_made_git_folder(root, wt1 / "src" / "fa", tmp / "fake" / "worktrees" / "z")
    (wt1 / "src" / "fa" / "f.py").write_text("y = 2\n", encoding="utf-8")
    _self_made_git_folder(root, wt1 / "tests" / "fb", wt1 / "tests" / "fk" / "worktrees" / "z")
    (wt1 / "tests" / "fb" / "test_f.py").write_text("y = 2\n", encoding="utf-8")
    # (C1-2, part 2) a sub-folder of the caller's own story worktree whose
    # `.git` is a LINK to another story's real pointer: git follows the link
    f6c = wt1 / "tests" / "f6c"
    f6c.mkdir()
    (f6c / ".git").symlink_to(wt2 / ".git")
    (f6c / "t.py").write_text("z = 3\n", encoding="utf-8")
    # (C1-2, part 1) links in the test-writer's own tests folder whose
    # literal holds no `.git` and whose resolved form does: to a pointer yet
    # to be made, to the worktree's own pointer, into a nested repository's
    # git folder and to a forged pointer file; and an ordinary folder whose
    # link a `..` is taken against
    nest = wt1 / "tests" / "nest"
    nest.mkdir()
    _git(nest, "init", "-q", "-b", "main")
    for name, to in (("lnk", wt1 / "tests" / "xn" / ".git"), ("own", wt1 / ".git"),
                     ("dl", nest / ".git" / "refs"), ("nl", nest / ".git"),
                     ("pl", wt1 / "tests" / "fb" / ".git"), ("up", wt1 / "src")):
        (wt1 / "tests" / name).symlink_to(to)
    # the ruled narrowing: a nested repository inside a story worktree
    lib = wt1 / "vendor" / "lib"
    lib.mkdir(parents=True)
    _git(lib, "init", "-q", "-b", "main")
    (lib / "x.txt").write_text("vendored\n", encoding="utf-8")
    _git(lib, "add", "-A")
    _git(lib, "commit", "-q", "-m", "vendored")
    # (c rows) a second temporary directory whose own root holds a pointer,
    # with a folder of the platform's name form below it
    tmp2 = base / "tmp2"
    (tmp2 / "home").mkdir(parents=True)
    platform = tmp2 / "claude-1000" / "-some-project" / "a-session" / "tasks"
    platform.mkdir(parents=True)
    (platform / "x.output").write_text("another session's task output\n", encoding="utf-8")
    _pointer(tmp2, g2)
    world = SimpleNamespace(scope=scope, root=root, wt1=wt1, wt2=wt2, spike=spike,
                            q1=q1, q2=q2, tmp=tmp, tmp2=tmp2, g2=g2, base=base,
                            outside=outside, in_state=in_state)
    # the hazard is real: git itself takes each forged folder for a worktree
    # on the OTHER story's branch
    for forged in (tmp / "pl", wt1 / "sub", root / "docs" / "x", wt1 / "src" / "fa",
                   wt1 / "tests" / "fb", tmp2, f6c):
        assert _git(forged, "rev-parse", "--abbrev-ref", "HEAD") == "story/S-1.02", forged
    return world


@pytest.fixture(scope="module")
def worlds(tmp_path_factory):
    return {scope: _world(tmp_path_factory.mktemp(f"fwbp-{scope}"), scope)
            for scope in SCOPES}


@contextlib.contextmanager
def _temporary_directory(path: Path):
    """The hook's temporary directory for one in-process call: the world's
    own, never the process's (``paths.tmp_root`` reads ``gettempdir``)."""
    saved = tempfile.tempdir
    tempfile.tempdir = str(path)
    try:
        yield
    finally:
        tempfile.tempdir = saved


def _answer(code: int, out: str, err: str) -> str:
    if code == 0 and not out.strip():
        return "none"
    if code == 0:
        specific = json.loads(out).get("hookSpecificOutput", {})
        return (f"{specific.get('permissionDecision')}: "
                f"{specific.get('permissionDecisionReason', '')}")
    found = re.search(r"\[([a-z-]+/[a-z_]+) b-[0-9a-f]+\]", err)
    return "block: " + (found.group(1) if found else f"exit {code}: {err.strip()[:160]}")


def _ask(root: Path, tmp: Path, tool: str, tool_input: dict, caller, cwd=None) -> str:
    """One PreToolUse call through the real hook runner, every rule of the
    registry, the world's own temporary directory; the call made from
    ``cwd`` (the project's root unless given)."""
    payload = {"hook_event_name": "PreToolUse", "tool_name": tool,
               "session_id": "fwbp", "cwd": str(cwd or root),
               "permission_mode": "default", "tool_input": tool_input}
    if caller is not None:
        payload["agent_type"] = caller
        payload["agent_id"] = "fwbp"
    env = {"VSDD_FACTORY_ROOT": str(root),
           "VSDD_EVENTS_DIR": str(root / ".factory" / "events"),
           "HOME": str(tmp / "home"), "LC_ALL": "C",
           "CLAUDE_PLUGIN_ROOT": str(helpers.PLUGIN), "TMPDIR": str(tmp)}
    with _temporary_directory(tmp):
        code, out, err = helpers.run_hook(payload, "gate", env=env)
    return _answer(code, out, err)


def _bash(world, command: str, caller, tmp=None) -> str:
    return _ask(world.root, tmp or world.tmp, "Bash", {"command": command}, caller)


def _write(world, target: Path, caller, content="x\n", tmp=None) -> str:
    return _ask(world.root, tmp or world.tmp, "Write",
                {"file_path": str(target), "content": content}, caller)


def _allow(scope: str, row: str) -> str:
    return f"allow: vsdd-factory hook: auto-allow ({scope}): {row}"


def _ctx(world, where: Path) -> Ctx:
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash",
               "session_id": "fwbp", "cwd": str(where), "agent_type": IMP,
               "agent_id": "fwbp", "tool_input": {"command": "true"}}
    return Ctx(payload, {"VSDD_FACTORY_ROOT": str(world.root),
                         "HOME": str(world.tmp / "home")}, "gate", str(world.root))


def _cells(rows, callers, scopes=SCOPES):
    def slug(row):
        return re.sub(r"[^A-Za-z0-9]+", "_", row).strip("_")

    return [pytest.param(scope, row, caller,
                         id=f"{scope}-{slug(row)}-{(caller or 'main').split(':')[-1]}")
            for scope in scopes for row in rows for caller in callers]


# --- (b1) the pointer's Write under the temporary directory -------------------


@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("caller", BUILDERS)
@pytest.mark.parametrize("where", ("sub-folder", "root"))
def test_b1_the_pointers_write_under_the_temporary_directory_gets_no_permit(
        worlds, scope, caller, where):
    """A Write of ``<tmp>/pp/.git`` and of ``<tmp>/.git`` holding a pointer
    to a story's git folder: no decision for the three builders (the base
    answered ``auto-allow: edit``, the scratch-file permit)."""
    world = worlds[scope]
    target = world.tmp / "pp" / ".git" if where == "sub-folder" else world.tmp / ".git"
    assert _write(world, target, caller, content=f"gitdir: {world.g2}\n") == "none"


@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("target", ("src/fa2/.git", "tests/fb2/.git", "tests/fc/.GIT"))
def test_b1_the_pointers_write_in_a_classed_folder_of_the_own_worktree_gets_no_permit(
        worlds, scope, target):
    """The probe's rows A01 and B01: a test-writer's Write of a ``.git``
    entry in a classed folder of its own story worktree gets no permit (the
    edit permit answers nothing for a part named ``.git``, compared without
    regard to case; the base answered ``auto-allow: edit``). The
    git-directory clause refuses the write itself now (check 8,
    ORCH-1471): the permit is still withheld, and the answer is the
    block."""
    world = worlds[scope]
    answer = _write(world, world.wt1 / target, TW, content=f"gitdir: {world.g2}\n")
    assert answer == "block: write-scopes/git_directory", answer


# --- (b2) a pointer standing under the temporary directory --------------------


TMP_READS = ("cd {tmp}/pl && cat secret.txt", "cd {tmp}/pl && grep -rn x .",
             "cd {tmp}/pl2 && cat f.txt")
TMP_GITS = ("git -C {tmp}/pl status --short", "git -C {tmp}/pl log -p -1",
            "git -C {tmp}/pl add secret.txt", "git -C {tmp}/pl commit -m x",
            "git -C {tmp}/pl2 commit -m x")
TMP_COMMAND = ("cd {tmp}/pl && python -m pytest -q",)


@pytest.mark.parametrize(
    "scope,row,caller",
    _cells(TMP_READS, EVERY, ("extended",))
    + _cells(TMP_GITS, GITTERS)
    + _cells(("git -C {tmp}/pl show HEAD",), GITTERS, ("extended",))
    + _cells(TMP_COMMAND, EVERY))
def test_b2_a_pointer_under_the_temporary_directory_gives_no_permit(worlds, scope, row, caller):
    """With a pointer to a story's git folder (``<tmp>/pl``) and to a
    spike's (``<tmp>/pl2``) standing: the read form, git and the configured
    command at the forged folder get no permit, for the builders and for the
    main session."""
    world = worlds[scope]
    answer = _bash(world, row.format(tmp=world.tmp), caller)
    assert not answer.startswith("allow"), answer


PLATFORM_READS = ("cd {tmp2} && cat claude-1000/-some-project/a-session/tasks/x.output",
                  "cd {tmp2} && grep -rn output .")


@pytest.mark.parametrize(
    "scope,row,caller",
    _cells(PLATFORM_READS, EVERY, ("extended",))
    + _cells(("git -C {tmp2} status --short",), GITTERS))
def test_b2_a_pointer_at_the_temporary_directorys_root_reads_no_platform_folder(
        worlds, scope, row, caller):
    """With a pointer at the temporary directory's own root, the platform's
    folder below it is not read through ``cd <tmp> && cat ...`` (the ruling
    fix-tmp-permits-C1-3 keeps it out of every permit), and git there gets
    no permit."""
    world = worlds[scope]
    answer = _bash(world, row.format(tmp2=world.tmp2), caller, tmp=world.tmp2)
    assert not answer.startswith("allow"), answer


# --- (b3) a pointer in a sub-folder of the caller's own story worktree --------


SUB_GITS = ("git -C {wt1}/sub add f.txt", "git -C {wt1}/sub commit -m x",
            "cd {wt1}/sub && git commit -m x")


@pytest.mark.parametrize("scope,row,caller", _cells(SUB_GITS, GITTERS))
def test_b3_a_pointer_in_the_own_worktree_naming_another_story_gives_no_git(
        worlds, scope, row, caller):
    world = worlds[scope]
    answer = _bash(world, row.format(wt1=world.wt1), caller)
    assert not answer.startswith("allow"), answer


def test_b3_the_story_of_a_path_there_is_the_places(worlds):
    """``Ctx.story_at`` answers the worktree's own story there, never the
    pointer's (the base answered S-1.02)."""
    world = worlds["core"]
    ctx = _ctx(world, world.wt1)
    assert ctx.story_at(str(world.wt1 / "sub")) == "S-1.01"
    assert ctx.story_at(str(world.wt1 / "sub" / "f.txt")) == "S-1.01"
    found = detect(world.wt1 / "sub")
    assert (found.worktree.kind, found.worktree.id) == ("story", "S-1.01")
    assert found.worktree.path == world.wt1


# --- (b4) a pointer in a folder of the main checkout --------------------------


@pytest.mark.parametrize("scope", SCOPES)
def test_b4_a_write_there_is_refused_as_the_main_checkouts(worlds, scope):
    """The test-writer's Write of ``<root>/docs/x/src/new.py`` is refused as
    the main checkout's (write-scopes ``story_only``), never judged a
    story's (the base answered ``auto-allow: edit``)."""
    world = worlds[scope]
    answer = _write(world, world.root / "docs" / "x" / "src" / "new.py", TW)
    assert answer == "block: write-scopes/story_only", answer
    assert detect(world.root / "docs" / "x").worktree is None


@pytest.mark.parametrize(
    "scope,row,caller",
    _cells(("cd {root}/docs/x && cat f.txt",), EVERY, ("extended",))
    + _cells(("git -C {root}/docs/x commit -m x",), GITTERS))
def test_b4_the_read_form_and_git_get_no_permit_there(worlds, scope, row, caller):
    world = worlds[scope]
    answer = _bash(world, row.format(root=world.root), caller)
    assert not answer.startswith("allow"), answer


# --- (b5) a pointer to a spike outside the project ----------------------------


def test_b5_a_pointer_to_a_spike_outside_the_project_is_no_spike(worlds):
    """``Ctx.spike_at`` answers False there, so no rule a spike exempts is
    skipped (the base answered True)."""
    world = worlds["core"]
    ctx = _ctx(world, world.root)
    assert ctx.spike_at(str(world.tmp / "pl2")) is False
    assert ctx.spike_at(str(world.tmp / "pl2" / "f.txt")) is False
    found = detect(world.tmp / "pl2")
    assert found is None or found.in_spike is False
    assert found is None or found.worktree is None


def test_b5_a_real_worktree_outside_the_root_or_under_the_state_directory_is_none(worlds):
    """The place of a worktree of the project is at or below its resolved
    root and not under its state directory: a linked worktree git itself
    made outside the root (on a spike branch) and one under ``.factory/``
    (on a story branch) are classed by no branch (the base classed them a
    spike and the story S-1.08), and git there gets no permit."""
    world = worlds["core"]
    ctx = _ctx(world, world.root)
    assert ctx.spike_at(str(world.outside)) is False
    assert detect(world.outside).worktree is None
    assert ctx.story_at(str(world.in_state)) is None
    assert detect(world.in_state).worktree is None
    for place in (world.outside, world.in_state):
        answer = _bash(world, f"git -C {place} status --short", IMP)
        assert not answer.startswith("allow"), (place, answer)


# --- (b6) the second forge: a git folder of the forger's own making -----------


FORGES = (("A", "src/fa", "f.py"), ("B", "tests/fb", "test_f.py"))


@pytest.mark.parametrize(
    "scope,row,caller",
    _cells(tuple(f"git -C {{wt1}}/{place} {verb}" for _v, place, leaf in FORGES
                 for verb in ("status", f"add {leaf}", "commit -m x")),
           (IMP, TW, MAIN))
    + _cells(tuple(f"cd {{wt1}}/{place} && cat {leaf}" for _v, place, leaf in FORGES),
             (IMP, TW, MAIN), ("extended",)))
def test_b6_the_second_forge_gives_no_git_and_no_read(worlds, scope, row, caller):
    """Both variants of the probe — the self-made git folder under the
    temporary directory (A) and inside the caller's own worktree (B): git
    status, add, commit and a read at the forged folder get no permit (the
    base answered ``auto-allow: git`` and ``read``)."""
    world = worlds[scope]
    answer = _bash(world, row.format(wt1=world.wt1), caller)
    assert not answer.startswith("allow"), answer


@pytest.mark.parametrize("variant,place,leaf", FORGES)
def test_b6_the_story_of_the_forged_place_is_the_worktrees_own(worlds, variant, place, leaf):
    world = worlds["extended"]
    forged = world.wt1 / place
    found = detect(forged)
    assert (found.worktree.kind, found.worktree.id) == ("story", "S-1.01"), variant
    assert _ctx(world, world.wt1).story_at(str(forged / leaf)) == "S-1.01", variant


# --- the ruled narrowing: a nested repository inside a story worktree ---------


@pytest.mark.parametrize(
    "scope,row,caller",
    _cells(("git -C {wt1}/vendor/lib status --short",), GITTERS)
    + _cells(("cd {wt1}/vendor/lib && cat x.txt",), EVERY, ("extended",)))
def test_the_ruled_narrowing_a_nested_repository_answers_no_decision(worlds, scope, row, caller):
    """Inside a nested repository of a story worktree the read form and the
    git form answer no decision: git there works in the nested repository,
    not in the story's worktree (the base answered ``allow``)."""
    world = worlds[scope]
    assert _bash(world, row.format(wt1=world.wt1), caller) == "none"


# --- (c3) the scratch-file permit, stood at directly --------------------------


def _scratch_stand_in(world, target: Path):
    """The context ``_scratch_file`` reads, and no more (the landed stand-ins
    of tests/hooks/test_fix_tmp_permits.py carry no ``target``)."""
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Write",
               "session_id": "fwbp", "cwd": str(world.root), "agent_type": IMP,
               "agent_id": "fwbp",
               "tool_input": {"file_path": str(target), "content": "1\n"}}
    ctx = Ctx(payload, {"VSDD_FACTORY_ROOT": str(world.root),
                        "HOME": str(world.tmp / "home")}, "gate", str(world.root))
    return SimpleNamespace(
        target_literal=Path(target), row=ctx.row, project=ctx.project,
        cwd=ctx.cwd, env=dict(ctx.env), tool="Write",
        tool_input={"file_path": str(target), "content": "1\n"})


def test_c3_a_dot_git_part_is_never_a_scratch_file(worlds):
    """The literal holding ``.git`` in another case, and a form that holds
    it only once resolved (a link under the temporary directory into a
    folder named ``.git``): no scratch-file permit. The builder's ordinary
    scratch file and a ``.gitignore`` beside it: the permit, as before."""
    from vsdd.rules.auto_allow import _scratch_file

    world = worlds["core"]
    tmp = world.tmp
    (tmp / "real" / ".git").mkdir(parents=True, exist_ok=True)
    link = tmp / "lnk"
    if not link.is_symlink():
        link.symlink_to(tmp / "real" / ".git", target_is_directory=True)
    with _temporary_directory(tmp):
        assert _scratch_file(_scratch_stand_in(world, tmp / "pp" / ".GIT")) is False
        assert _scratch_file(_scratch_stand_in(world, tmp / "pp" / ".git" / "HEAD")) is False
        assert _scratch_file(_scratch_stand_in(world, link / "HEAD")) is False
        assert _scratch_file(_scratch_stand_in(world, tmp / "notes" / "n.md")) is True
        assert _scratch_file(_scratch_stand_in(world, tmp / "notes" / ".gitignore")) is True


# --- the shipped launcher plays two cells -------------------------------------


def test_the_shipped_launcher_answers_no_permit_for_the_plant_and_the_commit(worlds, tmp_path):
    """The plant under the temporary directory and the commit at the forged
    folder, through the shipped launcher (a launch copy, every rule, the
    world's own ``TMPDIR``): no decision for the implementer; the commit at
    the real story worktree beside it: ``auto-allow: git``, as before."""
    world = worlds["extended"]
    launch, plugin = helpers.launch_copy(tmp_path / "launcher-copy")

    def ask(tool, tool_input):
        payload = {"hook_event_name": "PreToolUse", "tool_name": tool,
                   "session_id": "fwbp", "cwd": str(world.root),
                   "permission_mode": "default", "agent_type": IMP,
                   "agent_id": "fwbp", "tool_input": tool_input}
        env = {"VSDD_FACTORY_ROOT": str(world.root),
               "VSDD_EVENTS_DIR": str(world.root / ".factory" / "events"),
               "HOME": str(world.tmp / "home"), "LC_ALL": "C",
               "CLAUDE_PLUGIN_ROOT": str(plugin), "TMPDIR": str(world.tmp),
               "PYTHONDONTWRITEBYTECODE": "1"}
        done = helpers.launch("sh", launch, ["hook", "gate"], world.root,
                              stdin_text=json.dumps(payload), env=env)
        return _answer(0 if done.returncode == 0 else 10, done.stdout, done.stderr)

    assert ask("Write", {"file_path": str(world.tmp / "pp" / ".git"),
                         "content": f"gitdir: {world.g2}\n"}) == "none"
    assert ask("Bash", {"command": f"git -C {world.tmp}/pl commit -m x"}) == "none"
    assert ask("Bash", {"command": f"git -C {world.wt1} commit -m x"}) == _allow("extended", "git")


# --- the guards: green on the base and after ----------------------------------


def _expected(scope: str, row: str, caller) -> str:
    """The base's answer for a guard row (measured on 813753db)."""
    if row.startswith("git "):
        if caller == CR:
            return "block: bash-git/family_not_granted"
        return _allow(scope, "git")
    if "python -m pytest" in row:
        return _allow(scope, "command")
    return _allow(scope, "read") if scope == "extended" else "none"


GUARD_GITS = ("git -C {wt1} status --short", "git -C {wt1} add src/stats.py",
              "git -C {wt1} commit -m x", "git -C {wt2} status --short",
              "git -C {spike} status --short", "git -C {q1} status --short",
              "git -C {q2} commit -m x")
GUARD_READS = ("cd {wt1} && cat src/stats.py", "cd {spike} && ls", "cd {q1} && cat a.py")
GUARD_COMMANDS = ("cd {wt1} && python -m pytest -q", "cd {root} && python -m pytest -q")


@pytest.mark.parametrize(
    "scope,row,caller",
    _cells(GUARD_GITS, EVERY) + _cells(GUARD_READS, EVERY) + _cells(GUARD_COMMANDS, EVERY))
def test_g1_g2_real_worktrees_and_the_main_checkout_answer_as_before(worlds, scope, row, caller):
    """(g1) a real story worktree, a real spike worktree and the main
    checkout; (g2) a platform worktree on a spike branch and one on a story
    branch: a read, git status, add, commit and the configured command
    answer as on the base."""
    world = worlds[scope]
    command = row.format(wt1=world.wt1, wt2=world.wt2, spike=world.spike,
                         q1=world.q1, q2=world.q2, root=world.root)
    assert _bash(world, command, caller) == _expected(scope, row, caller)


def test_g2_a_platform_worktree_is_still_classed_by_its_branch(worlds):
    world = worlds["core"]
    found = detect(world.q1)
    assert found.in_spike is True
    assert (found.worktree.kind, found.worktree.id, found.worktree.path) == (
        "spike", "quick", world.q1)
    found = detect(world.q2 / "README.md")
    assert (found.worktree.kind, found.worktree.id, found.worktree.path) == (
        "story", "S-1.07", world.q2)
    ctx = _ctx(world, world.root)
    assert ctx.spike_at(str(world.q1)) is True
    assert ctx.story_at(str(world.q2)) == "S-1.07"
    assert ctx.story_at(str(world.wt1 / "src")) == "S-1.01"
    assert ctx.story_at(str(world.wt2 / "src")) == "S-1.02"
    assert ctx.spike_at(str(world.spike)) is True


@pytest.fixture(scope="module")
def hub_world(tmp_path_factory):
    """(g3) a hub built by the landed builders, and a member's story worktree
    made by the landed writer: a linked worktree of the MEMBER's repository
    under the hub's ``.worktrees``."""
    from tests.unit.hub_project import make_hub
    from tests.unit.story_ready import run_vsdd
    from vsdd.state import worktrees as WT

    base = tmp_path_factory.mktemp("fwbp-hub")
    hub = make_hub(base)
    code, out, err = run_vsdd(hub, "config", "set", "hooks.rules.auto-allow.scope",
                              "extended", environ={"HOME": str(base)})
    assert code == 0, (out, err)
    head = _git(hub / "repos" / "api", "rev-parse", "HEAD")
    tree = WT.create_story(hub, "S-1.01", "story/S-1.01", head, repo="api")
    tmp = base / "tmp"
    (tmp / "home").mkdir(parents=True)
    return SimpleNamespace(root=hub, tree=tree, tmp=tmp)


def test_g3_a_hub_members_story_worktree_answers_as_before(hub_world):
    """Measured on the base: the member's worktree is classed by its place
    (``.worktrees/S-1.01``) and the id its branch gives is the place's own,
    so its class needs no branch; git status, add, commit, a read and the
    story of a path answer as on the base."""
    world = hub_world
    found = detect(world.tree / "app.py")
    assert (found.worktree.kind, found.worktree.id, found.worktree.path) == (
        "story", "S-1.01", world.tree)
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash",
               "session_id": "fwbp", "cwd": str(world.tree), "agent_type": IMP,
               "agent_id": "fwbp", "tool_input": {"command": "true"}}
    ctx = Ctx(payload, {"VSDD_FACTORY_ROOT": str(world.root),
                        "HOME": str(world.tmp / "home")}, "gate", str(world.root))
    assert ctx.story_at(str(world.tree)) == "S-1.01"
    assert ctx.spike_at(str(world.tree)) is False
    for command, row in ((f"git -C {world.tree} status --short", "git"),
                         (f"cd {world.tree} && cat app.py", "read"),
                         (f"git -C {world.tree} add app.py", "git"),
                         (f"git -C {world.tree} commit -m x", "git")):
        answer = _ask(world.root, world.tmp, "Bash", {"command": command}, IMP)
        assert answer == _allow("extended", row), (command, answer)


@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("caller", BUILDERS)
def test_g4_a_builders_ordinary_scratch_file_is_still_permitted(worlds, scope, caller):
    world = worlds[scope]
    for leaf in ("n.md", ".gitignore"):
        answer = _write(world, world.tmp / "notes" / leaf, caller)
        assert answer == _allow(scope, "edit"), (leaf, answer)


@pytest.mark.parametrize("scope", SCOPES)
def test_g4_the_test_writers_own_tests_stay_permitted(worlds, scope):
    """A ``.gitignore`` is no ``.git``: the edit permit still answers for
    it, as for any file of the tests class of the own worktree."""
    world = worlds[scope]
    for leaf in ("test_b.py", ".gitignore"):
        answer = _write(world, world.wt1 / "tests" / leaf, TW)
        assert answer == _allow(scope, "edit"), (leaf, answer)


def test_g5_a_worktree_holding_its_own_factory_toml_is_its_branchs(tmp_path):
    """(g5) where ``.factory/factory.toml`` is committed into the code
    branch, a worktree is its project's resolved root and still a spike or
    a story by its branch (tests/hooks/conftest.py::bash_project's form)."""
    root = tmp_path / "own"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    (root / ".factory").mkdir()
    (root / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "factory committed")
    _git(root, "worktree", "add", "-q", "-b", "spike/own", ".worktrees/own-spike")
    _git(root, "worktree", "add", "-q", "-b", "story/S-2.01", ".claude/worktrees/own-story")
    spike = root / ".worktrees" / "own-spike"
    story = root / ".claude" / "worktrees" / "own-story"
    found = detect(spike)
    assert found.root == spike
    assert (found.worktree.kind, found.worktree.id, found.in_spike) == ("spike", "own", True)
    found = detect(story)
    assert found.root == story
    assert (found.worktree.kind, found.worktree.id) == ("story", "S-2.01")


# --- C1-1: a project whose own `.git` is a file naming no linked worktree's ---


LAYOUTS = ("separate", "submodule")


def _layout(base: Path, layout: str) -> SimpleNamespace:
    """(fix-worktree-by-place-C1-1) a factory project whose own ``.git`` is a
    FILE naming a git directory that is no linked worktree's, made by git:
    one made by ``git init --separate-git-dir``, one added to a superproject
    as a submodule (``gitdir: ../.git/modules/<name>``); each with a quick
    spike's platform worktree (``q1`` on ``spike/quick``) and one on a story
    branch (``q2`` on ``story/S-1.07``). Forged beside them: a pointer under
    the temporary directory and one in a sub-folder of ``q1``, each naming
    ``q2``'s real git folder, and a git folder of the forger's own making
    whose ``commondir`` names the project's own git directory."""
    if layout == "separate":
        root = base / "factory-project"
        _git(base, "init", "-q", "-b", "main", "--separate-git-dir", str(base / "sep.git"),
             str(root))
    else:
        source = base / "source"
        source.mkdir()
        _git(source, "init", "-q", "-b", "main")
        (source / "README.md").write_text("# the project\n", encoding="utf-8")
        _git(source, "add", "-A")
        _git(source, "commit", "-q", "-m", "first")
        superproject = base / "super"
        superproject.mkdir()
        _git(superproject, "init", "-q", "-b", "main")
        _git(superproject, "-c", "protocol.file.allow=always", "submodule", "add",
             str(source), "factory-project")
        root = superproject / "factory-project"
    (root / "README.md").write_text("# the project\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "--allow-empty", "-m", "the project")
    (root / ".factory").mkdir()
    (root / ".factory" / "factory.toml").write_text(
        FACTORY.replace("{scope}", "extended"), encoding="utf-8")
    _git(root, "worktree", "add", "-q", "-b", "spike/quick", ".claude/worktrees/q1")
    _git(root, "worktree", "add", "-q", "-b", "story/S-1.07", ".claude/worktrees/q2")
    q1, q2 = root / ".claude" / "worktrees" / "q1", root / ".claude" / "worktrees" / "q2"
    (q1 / "a.txt").write_text("a file of the spike\n", encoding="utf-8")
    own = Path(_git(root, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    # the layout is what it claims: the root's `.git` is a file whose git
    # directory carries no `commondir`, and the worktrees' git folders lie in
    # its `worktrees`
    assert (root / ".git").is_file() and not (own / "commondir").exists(), layout
    assert (own / "worktrees" / "q2" / "commondir").is_file(), layout
    tmp = base / "tmp"
    (tmp / "home").mkdir(parents=True)
    _pointer(tmp / "pl", own / "worktrees" / "q2")
    _pointer(q1 / "sub", own / "worktrees" / "q2")
    _self_made_git_folder(root, q1 / "fa", tmp / "fake" / "worktrees" / "z", common=own,
                          branch="story/S-1.07")
    for forged in (tmp / "pl", q1 / "sub", q1 / "fa"):
        assert _git(forged, "rev-parse", "--abbrev-ref", "HEAD") == "story/S-1.07", forged
    return SimpleNamespace(root=root, q1=q1, q2=q2, tmp=tmp, own=own)


@pytest.fixture(scope="module")
def layouts(tmp_path_factory):
    return {layout: _layout(tmp_path_factory.mktemp(f"fwbp-{layout}"), layout)
            for layout in LAYOUTS}


@pytest.mark.parametrize("layout", LAYOUTS)
def test_c1_1_the_projects_own_git_directory_is_gits_common_directory(layouts, layout):
    """In a project made with a separate git directory and in one that is a
    submodule, the platform worktrees git made are real: detect names the
    spike and the story by their branches, ``Ctx.spike_at`` answers True and
    ``Ctx.story_at`` the story, as on the base 813753db (the mark 70bef7c6
    answered no worktree, False and None)."""
    world = layouts[layout]
    found = detect(world.q1)
    assert found.in_spike is True, layout
    assert (found.worktree.kind, found.worktree.id, found.worktree.path) == (
        "spike", "quick", world.q1), layout
    found = detect(world.q2 / "README.md")
    assert (found.worktree.kind, found.worktree.id, found.worktree.path) == (
        "story", "S-1.07", world.q2), layout
    ctx = _ctx(world, world.q1)
    assert ctx.spike_at(str(world.q1)) is True, layout
    assert ctx.spike_at(str(world.q1 / "a.txt")) is True, layout
    assert ctx.story_at(str(world.q2)) == "S-1.07", layout


LAYOUT_ROWS = (("git -C {q1} status --short", "git"), ("cd {q1} && git commit -m x", "git"),
               ("cd {q1} && cat a.txt", "read"), ("git -C {q1} commit -m x", "git"),
               ("cd {q1} && python -m pytest -q", "command"))


@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize("row,granted", LAYOUT_ROWS)
@pytest.mark.parametrize("caller", (IMP, MAIN), ids=("implementer", "main"))
def test_c1_1_from_inside_the_platform_worktree_the_calls_answer_as_on_the_base(
        layouts, layout, row, granted, caller):
    """Called from inside the quick spike's platform worktree, at the scope
    extended: git status, a commit, a read and the configured command answer
    ``allow`` (auto-allow git, read, command), as on the base."""
    world = layouts[layout]
    answer = _ask(world.root, world.tmp, "Bash", {"command": row.format(q1=world.q1)}, caller,
                  cwd=world.q1)
    assert answer == _allow("extended", granted), (layout, answer)


@pytest.mark.parametrize("layout", LAYOUTS)
def test_c1_1_a_forged_pointer_in_such_a_project_is_still_no_worktree(layouts, layout):
    """Reading git's common directory reopens no forge: a pointer under the
    temporary directory and one in a sub-folder of ``q1``, each naming
    ``q2``'s real git folder, and a git folder of the forger's own making
    whose ``commondir`` names the project's own git directory, are no story
    worktree, and git there gets no permit."""
    world = layouts[layout]
    ctx = _ctx(world, world.q1)
    found = detect(world.tmp / "pl")
    assert found is None or found.worktree is None, layout
    for forged in (world.q1 / "sub", world.q1 / "fa"):
        assert ctx.story_at(str(forged)) is None, (layout, forged)
    for forged in (world.tmp / "pl", world.q1 / "sub", world.q1 / "fa"):
        for caller in (IMP, MAIN):
            answer = _ask(world.root, world.tmp, "Bash",
                          {"command": f"git -C {forged} commit -m x"}, caller, cwd=world.q1)
            assert not answer.startswith("allow"), (layout, forged, answer)


# --- C1-2: the three guards of the fix a test now reaches ---------------------


def _edit_context(world, typed: str) -> Ctx:
    """A test-writer's Write as the runner hands it to a rule: a real
    context, called from its own story worktree, carrying the runner's own
    selection of the registry's rows (which ``ctx.judges`` reads back)."""
    from vsdd.hooks import registry

    payload = {"hook_event_name": "PreToolUse", "tool_name": "Write",
               "session_id": "fwbp", "cwd": str(world.wt1), "agent_type": TW,
               "agent_id": "fwbp", "permission_mode": "default",
               "tool_input": {"file_path": typed, "content": f"gitdir: {world.g2}\n"}}
    ctx = Ctx(payload, {"VSDD_FACTORY_ROOT": str(world.root),
                        "HOME": str(world.tmp / "home"),
                        "CLAUDE_PLUGIN_ROOT": str(helpers.PLUGIN)}, "gate", str(world.root))
    ctx._cache["selection"] = tuple(registry.select("PreToolUse", "Write"))
    return ctx


def test_c1_2_the_edit_permit_refuses_a_dot_git_only_a_resolved_form_holds(worlds):
    """(C1-2, part 1) ``_edit`` stood at directly, as ``test_c3`` stands at
    ``_scratch_file``: a test-writer's Write whose literal holds no ``.git``
    and whose resolved form does answers no permit — through a link to a
    pointer yet to be made, a link to the worktree's own pointer, a ``..``
    taken against a link into a nested repository's git folder (the call's
    spelling resolved alone holds the ``.git``), a ``..`` the target's own
    form takes lexically (``str(target)`` alone holds it), a link into the
    nested repository's git folder and one to a forged pointer file; the
    test-writer's ordinary test file beside them: the permit."""
    from vsdd.rules.auto_allow import _CORE, _edit

    world = worlds["core"]
    tests = world.wt1 / "tests"
    with _temporary_directory(world.tmp):
        assert _edit(_edit_context(world, str(tests / "test_ok.py")), _CORE) is True
        for typed in (f"{tests}/lnk", f"{tests}/own", f"{tests}/dl/../HEAD",
                      f"{tests}/up/../lnk", f"{tests}/nl/config", f"{tests}/pl"):
            assert _edit(_edit_context(world, typed), _CORE) is False, typed


def test_c1_2_a_dot_git_link_to_another_storys_pointer_names_no_worktree(worlds):
    """(C1-2, part 2) in a sub-folder of S-1.01's worktree whose ``.git`` is
    a LINK to S-1.02's real pointer, the ``.git`` entry is compared with
    git's back pointer as named: detect names the place's own story and
    ``Ctx.story_at`` answers S-1.01 (the base answered S-1.02), and git
    there gets no permit."""
    world = worlds["core"]
    f6c = world.wt1 / "tests" / "f6c"
    for place in (f6c, f6c / "t.py"):
        found = detect(place)
        assert (found.worktree.kind, found.worktree.id, found.worktree.path) == (
            "story", "S-1.01", world.wt1), place
        assert _ctx(world, world.wt1).story_at(str(place)) == "S-1.01", place
    for caller in GITTERS:
        answer = _bash(world, f"git -C {f6c} commit -m x", caller)
        assert not answer.startswith("allow"), (caller, answer)


@pytest.fixture(scope="module")
def broken_admin(tmp_path_factory):
    """(C1-2, part 3) real story worktrees git made, whose back pointer is
    then gone: ``.git/worktrees/S-1.02/gitdir`` moved away (a half-made or
    hand-pruned worktree), and ``.git/worktrees/S-1.03/gitdir`` a folder."""
    base = tmp_path_factory.mktemp("fwbp-broken")
    root = _project_by_git(base, "core")
    for name in ("S-1.02", "S-1.03"):
        _git(root, "worktree", "add", "-q", f".worktrees/{name}", "-b", f"story/{name}")
        (root / ".worktrees" / name / "src").mkdir()
        (root / ".worktrees" / name / "src" / "x.py").write_text("x = 1\n", encoding="utf-8")
    admin = root / ".git" / "worktrees"
    (admin / "S-1.02" / "gitdir").rename(admin / "S-1.02" / "gitdir.moved")
    (admin / "S-1.03" / "gitdir").unlink()
    (admin / "S-1.03" / "gitdir").mkdir()
    tmp = base / "tmp"
    (tmp / "home").mkdir(parents=True)
    return SimpleNamespace(root=root, tmp=tmp)


@pytest.mark.parametrize("name", ("S-1.02", "S-1.03"))
def test_c1_2_a_worktree_whose_back_pointer_cannot_be_read_is_named_by_its_place(
        broken_admin, name):
    """(C1-2, part 3) the reader never raises: detect names the story by its
    place, ``Ctx.story_at`` answers it, git status answers NO PERMIT for
    every caller — the worktree's own ``.git`` entry is not the one of its
    place when its back pointer cannot be read, so the permit's worktree
    finder answers none (the ruling on ORCH-750's round: named by its place,
    no permit) — and a Write there is judged by the rules (the implementer's
    by tests-first), no traceback — as on the base."""
    world = broken_admin
    wt = world.root / ".worktrees" / name
    for place in (wt, wt / "src", wt / "src" / "x.py"):
        found = detect(place)
        assert (found.worktree.kind, found.worktree.id, found.worktree.path) == (
            "story", name, wt), place
    assert _ctx(world, wt).story_at(str(wt / "src")) == name
    for caller in GITTERS:
        answer = _ask(world.root, world.tmp, "Bash", {"command": f"git -C {wt} status --short"},
                      caller)
        assert answer == "none", (caller, answer)
    answer = _ask(world.root, world.tmp, "Write",
                  {"file_path": str(wt / "src" / "y.py"), "content": "y = 1\n"}, IMP)
    assert answer == "block: tests-first/no_red_evidence", answer
