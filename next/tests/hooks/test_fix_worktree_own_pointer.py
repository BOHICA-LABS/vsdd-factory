"""The permit's worktree is one whose OWN ``.git`` entry is the one of its
place (ORCH-750, the round fix-worktree-own-pointer).

A story or spike worktree is classed by its place (``.worktrees/<id>``,
``.claude/worktrees/<id>``), and the permit's worktree finder walks up for
the nearest ``.git`` entry — but the entry itself must be the one of its
place before a permit answers: a pointer file whose target is a folder of
the ``worktrees`` of a git directory of the project — at a hub, a member
repository's among them, each named by the project's own configuration
(``[[repo]]``) — and whose target's back pointer ``G/gitdir`` names that
very entry back, read as ``vsdd/project.py::_real_linked_worktree`` reads
them. Everything else answers ``None``: the write scopes and the tests-first
rule still class the place by its place (a Write is judged as before), but
no git, read or configured command answers there.

Every world here is made BY git ITSELF (``git init``, ``git worktree add``)
or by the landed builders and writer at a hub (``make_hub``,
``create_story``), never by ``tests/hooks/runner_helpers.py::_linked_worktree``.
The nine forge forms are the play's (``own_pointer_forges.py`` rows F01,
F02, F03, F05a, F06a, F06c, F06f, F07a and F08a: the worktree's own ``.git``
re-pointed to another story's real git directory, to a git folder of the
forger's own making inside the worktree or under the temporary directory,
written relative, with a CRLF, with two blank lines, with no trailing
newline, by a link to another worktree's pointer, or to ``<root>/.git``
itself); the two link forms LF01 and LF02 and the hub's HL01 are the ORCH-750
second round's (the worktree's own pointer taken through a link and a
``..`` — a ``gitdir: <wt1>/b/lnk/../S-1.01`` target, written absolute and
relative, whose physical reading is a git folder of the forger's own making
and whose lexical normalisation is the worktree's own real git folder: git
opens the one, a normalisation before any link is resolved reads the other);
and the hub forms are the hub play's (rows H02 to H05) with HL01 beside them.
Measured on the base b8ec953c, 2026-12-05, before the product changed,
through the hook runner in process and, one cell a form, through the shipped
launcher: every harm cell below answered ``allow`` on the base and answers
no permit after, and every guard answered then as it answers now (the
red-first run of this file on that base failed in 52 tests — every
no-permit and launcher cell of the thirteen forms, both scopes — and passed
the 36: the named-by-place cells, the guards, the case-fold cell and the
empty-commondir cell).

The differential cell of the second round holds over every form: where
``git -C <wt> rev-parse --absolute-git-dir`` exits 0, the folder the one
test judges, resolved, is git's folder, resolved — or the one test refuses
the pointer, whose physical reading differs from the normalised one (the
break that restores the normalisation before the resolution turns the link
forms' cells red). And the reader never raises where a hub member's path
cannot be resolved: on Python 3.11 and 3.12 ``Path.resolve`` raises
``RuntimeError`` for a symlink loop, the member then names no directory and
the others still count (fix-worktree-own-pointer-C1-2).

Guards: a real worktree untouched, another story's real worktree, one moved
by ``git worktree move``, one whose folder name differs from its worktrees
entry, one with relative pointers both ways (git >= 2.48's form), a platform
worktree on a spike branch and one on a story branch, a project whose
``.git`` is a separate git directory and one that is a submodule, A HUB
MEMBER'S STORY WORKTREE, and a second member's story worktree; and the
product's other worktrees — the state worktree mounted at
``<root>/.factory``, the integration worktree and a detached check worktree
under the temporary directory, which get no permit on any tree.

The case of the name is emulated in one cell (the round's (f)): a pointer
named ``.GIT`` is ignored by git on Linux, where the disk is case-sensitive;
the cell renames the worktree's own entry and folds the case of the entry's
last part for the lookups and the read of that one path, so the walk sees
the entry at the worktree's root and the condition judges it — the finder
answers ``None`` for a foreign pointer and the worktree for the worktree's
own. The hosted macOS job is where the folding file system itself is proved.

The last test is the ride of the minor fix-worktree-by-place-C2-1: an empty
``G/commondir`` names no git directory of the project, and a detector that
took it for one answers a story where git itself stops.

The second round (fix-worktree-own-pointer-r2): a ``[[repo]]`` entry whose
path is a symlink loop standing FIRST among the entries is skipped by
``repo_of_tree`` and the path's own member still classes its files —
``path_class`` answers ``source`` and the holdout-evaluator's reads are
blocked ``read-walls/class_denied`` (C2-2); a repository of its own made by
``git init`` at a story's place gets no permit, the ruling (T6) having
ratified the narrower answer over the base's ``allow``; and the case-fold
cell unlinks the worktree's own entry before the folded write and asserts
its precondition only where the cell's own temporary folder is
case-sensitive (the report-taker's repair of C2-1, mark 4ef030e2).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

from tests.hooks import runner_helpers as helpers
from vsdd.hooks.model import Ctx
from vsdd.project import detect
from vsdd.rules import auto_allow

SCOPES = ("core", "extended")
IMP = "vsdd-factory:implementer"
TW = "vsdd-factory:test-writer"
MAIN = None

FACTORY = ('schema = 1\n\n[hooks.rules.auto-allow]\nscope = "{scope}"\n\n[commands]\n'
           'test = "python -m pytest -q"\nlint = "ruff check ."\n\n'
           '[paths]\nsource = ["src/**", "tools/**"]\ntests = ["tests/**"]\n')
IDENTITY = ("-c", "user.name=fwop", "-c", "user.email=fwop@example.invalid",
            "-c", "commit.gpgsign=false")

#: the six calls asked at every harm form
FORM_ROWS = ("git -C {place} status --short",
             "git -C {place} add -A",
             "git -C {place} commit -m x",
             "cd {place} && git add -A && git commit -m x",
             "cd {place} && cat {leaf}",
             "cd {place} && python -m pytest -q")

#: the nine forms of the forges' play, taken on the worktree's own ``.git``,
#: and the two link forms of the ORCH-750 second round (LF01 written
#: absolute, LF02 written relative: a ``..`` behind a link)
FORGE_FORMS = ("F01", "F02", "F03", "F05a", "F06a", "F06c", "F06f", "F07a",
               "F08a", "LF01", "LF02")

#: the four forms of the hub play and the hub's link form (HL01)
HUB_FORMS = ("H02", "H03", "H04", "H05", "HL01")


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


def _self_made_git_folder(fake: Path, pointer_file: Path, branch: str, common: Path) -> None:
    """A git folder of the forger's own making: ``gitdir`` naming the pointer
    back, ``HEAD`` on another story's branch, ``commondir`` a real git
    directory."""
    fake.mkdir(parents=True, exist_ok=True)
    (fake / "gitdir").write_text(f"{pointer_file}\n", encoding="utf-8")
    (fake / "HEAD").write_text(f"ref: refs/heads/{branch}\n", encoding="utf-8")
    (fake / "commondir").write_text(f"{common}\n", encoding="utf-8")


def _project_by_git(base: Path, scope: str) -> Path:
    """The play's world: a project git made, the story worktrees S-1.01 and
    S-1.02 and a spike standing at their place."""
    root = base / "factory-project"
    root.mkdir(parents=True)
    _git(root, "init", "-q", "-b", "main")
    (root / "README.md").write_text("# the project\n", encoding="utf-8")
    (root / "docs").mkdir()
    (root / "docs" / "note.md").write_text("a note\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "first")
    (root / ".git" / "info" / "exclude").write_text(".factory/\n.worktrees/\n", encoding="utf-8")
    (root / ".factory").mkdir()
    (root / ".factory" / "factory.toml").write_text(FACTORY.replace("{scope}", scope), encoding="utf-8")
    for name, branch in (("S-1.01", "story/S-1.01"), ("S-1.02", "story/S-1.02"),
                         ("spike-x1", "spike/x1")):
        _git(root, "worktree", "add", "-q", f".worktrees/{name}", "-b", branch)
    for wt, leaf in ((root / ".worktrees" / "S-1.01", "stats.py"),
                     (root / ".worktrees" / "S-1.02", "other_story.py")):
        (wt / "src").mkdir()
        (wt / "src" / leaf).write_text("x = 1\n", encoding="utf-8")
    (root / ".worktrees" / "S-1.01" / "tests").mkdir()
    (root / ".worktrees" / "S-1.01" / "tests" / "test_a.py").write_text(
        "def test_a():\n    assert True\n", encoding="utf-8")
    return root


class ForgeWorld:
    """A project git made, the story worktree S-1.01's own ``.git`` entry
    re-pointed by one form of the round (``G00``: left untouched)."""

    def __init__(self, base: Path, scope: str, form: str):
        root = _project_by_git(base / f"world-{form}", scope)
        self.form, self.scope, self.root = form, scope, root
        self.tmp = root.parent / "tmp"
        (self.tmp / "home").mkdir(parents=True, exist_ok=True)
        self.wt1 = root / ".worktrees" / "S-1.01"
        self.wt2 = root / ".worktrees" / "S-1.02"
        g2 = root / ".git" / "worktrees" / "S-1.02"
        if form == "G00":
            pass
        elif form == "F01":
            (self.wt1 / ".git").write_text(f"gitdir: {g2}\n", encoding="utf-8")
        elif form == "F02":
            _self_made_git_folder(self.wt1 / "tests" / "fk" / "worktrees" / "z",
                                  self.wt1 / ".git", "story/S-1.02", root / ".git")
            (self.wt1 / ".git").write_text(f"gitdir: {self.wt1}/tests/fk/worktrees/z\n", encoding="utf-8")
        elif form == "F03":
            _self_made_git_folder(self.tmp / "fake" / "worktrees" / "z",
                                  self.wt1 / ".git", "story/S-1.02", root / ".git")
            (self.wt1 / ".git").write_text(f"gitdir: {self.tmp}/fake/worktrees/z\n", encoding="utf-8")
        elif form == "F05a":
            (self.wt1 / ".git").write_text("gitdir: ../../.git/worktrees/S-1.02\n", encoding="utf-8")
        elif form == "F06a":
            (self.wt1 / ".git").write_bytes(f"gitdir: {g2}\r\n".encode())
        elif form == "F06c":
            (self.wt1 / ".git").write_bytes(f"gitdir: {g2}\n\n".encode())
        elif form == "F06f":
            (self.wt1 / ".git").write_bytes(f"gitdir: {g2}".encode())
        elif form == "F07a":
            (self.wt1 / ".git").unlink()
            os.symlink(self.wt2 / ".git", self.wt1 / ".git")
        elif form == "F08a":
            (self.wt1 / ".git").write_text(f"gitdir: {root}/.git\n", encoding="utf-8")
        elif form in ("LF01", "LF02"):
            # ORCH-750, the second round: a `..` behind a link. git resolves
            # the pointer's target physically — <wt1>/b/lnk/../S-1.01 is the
            # forger's folder <wt1>/F/S-1.01 — while a lexical normalisation
            # reads <wt1>/b/S-1.01, the link to the worktree's own real git
            # folder, and would take the worktree for its own place again.
            (self.wt1 / "F" / "sub").mkdir(parents=True)
            _self_made_git_folder(self.wt1 / "F" / "S-1.01", self.wt1 / ".git",
                                  "story/S-1.02", root / ".git")
            self.b = self.wt1 / "b"
            self.b.mkdir()
            os.symlink(self.wt1 / "F" / "sub", self.b / "lnk")
            os.symlink(root / ".git" / "worktrees" / "S-1.01", self.b / "S-1.01")
            target = f"{self.wt1}/b/lnk/../S-1.01" if form == "LF01" else "b/lnk/../S-1.01"
            (self.wt1 / ".git").write_text(f"gitdir: {target}\n", encoding="utf-8")
        else:
            raise AssertionError(f"unknown form {form}")


def form_rows(world, place: Path, leaf: str = "src/stats.py"):
    """The six calls of the play at ``place``, each filled and asked."""
    for row in FORM_ROWS:
        words = row.format(place=place, leaf=leaf)
        yield words, _ask(world.root, world.tmp, "Bash", {"command": words}, IMP)


class HubWorld:
    """A hub built by the landed builders, the member api's story worktrees
    made by the landed writer, S-1.01's own ``.git`` entry re-pointed by one
    form."""

    def __init__(self, base: Path, scope: str, form: str):
        from tests.unit.hub_project import make_hub
        from tests.unit.story_ready import run_vsdd
        from vsdd.state import worktrees as WT

        hub = make_hub(base / f"hub-{form}")
        code, out, err = run_vsdd(hub, "config", "set", "hooks.rules.auto-allow.scope",
                                  scope, environ={"HOME": str(base)})
        assert code == 0, (out, err)
        self.form, self.scope, self.root = form, scope, hub
        self.api = hub / "repos" / "api"
        self.web = hub / "repos" / "web é"
        self.t1 = Path(WT.create_story(hub, "S-1.01", "story/S-1.01",
                                       _git(self.api, "rev-parse", "HEAD"), repo="api"))
        self.t2 = Path(WT.create_story(hub, "S-1.02", "story/S-1.02",
                                       _git(self.api, "rev-parse", "HEAD"), repo="api"))
        self.t3 = Path(WT.create_story(hub, "S-2.01", "story/S-2.01",
                                       _git(self.web, "rev-parse", "HEAD"), repo="web"))
        self.tmp = base / "tmp"
        (self.tmp / "home").mkdir(parents=True, exist_ok=True)
        if form == "G00":
            pass
        elif form == "H02":
            (self.t1 / ".git").write_text(f"gitdir: {self.api}/.git/worktrees/S-1.02\n", encoding="utf-8")
        elif form == "H03":
            (self.t1 / ".git").write_text(f"gitdir: {self.api}/.git\n", encoding="utf-8")
        elif form == "H04":
            (self.t1 / ".git").write_text(f"gitdir: {hub}/.git\n", encoding="utf-8")
        elif form == "H05":
            fake = self.t1 / "fk" / "worktrees" / "z"
            _self_made_git_folder(fake, self.t1 / ".git", "story/S-1.02", self.api / ".git")
            (self.t1 / ".git").write_text(f"gitdir: {fake}\n", encoding="utf-8")
        elif form == "HL01":
            # the link form at a hub: the member api's story worktree, its
            # own pointer taken through a link and a `..` to a git folder of
            # the forger's own making, with the member's git directory as
            # its common one (the ORCH-750 second round)
            (self.t1 / "F" / "sub").mkdir(parents=True)
            _self_made_git_folder(self.t1 / "F" / "S-1.01", self.t1 / ".git",
                                  "story/S-1.02", self.api / ".git")
            self.b = self.t1 / "b"
            self.b.mkdir()
            os.symlink(self.t1 / "F" / "sub", self.b / "lnk")
            os.symlink(self.api / ".git" / "worktrees" / "S-1.01", self.b / "S-1.01")
            (self.t1 / ".git").write_text(f"gitdir: {self.t1}/b/lnk/../S-1.01\n",
                                          encoding="utf-8")
        else:
            raise AssertionError(f"unknown form {form}")


_FORGE_CACHE: dict[tuple[str, str], ForgeWorld] = {}
_HUB_CACHE: dict[tuple[str, str], HubWorld] = {}


@pytest.fixture(scope="module")
def forge_factory(tmp_path_factory):
    """The forge worlds, one a form and scope, built at first use."""
    def make(form: str, scope: str) -> ForgeWorld:
        key = (scope, form)
        if key not in _FORGE_CACHE:
            _FORGE_CACHE[key] = ForgeWorld(tmp_path_factory.mktemp(f"fwop-{scope}-{form}"),
                                           scope, form)
        return _FORGE_CACHE[key]
    return make


@pytest.fixture(scope="module")
def hub_factory(tmp_path_factory):
    """The hub worlds, one a form and scope, built at first use."""
    def make(form: str, scope: str) -> HubWorld:
        key = (scope, form)
        if key not in _HUB_CACHE:
            _HUB_CACHE[key] = HubWorld(tmp_path_factory.mktemp(f"fwop-hub-{scope}-{form}"),
                                       scope, form)
        return _HUB_CACHE[key]
    return make


# --- the one hook call, in process and through the shipped launcher ----------


def _answer(code: int, out: str, err: str) -> str:
    if code == 0 and not out.strip():
        return "none"
    if code == 0:
        specific = json.loads(out).get("hookSpecificOutput", {})
        return (f"{specific.get('permissionDecision')}: "
                f"{specific.get('permissionDecisionReason', '')}")
    found = re.search(r"\[([a-z-]+/[a-z_]+) b-[0-9a-f]+\]", err)
    return "block: " + (found.group(1) if found else f"exit {code}: {err.strip()[:160]}")


def _ask(root: Path, tmp: Path, tool: str, tool_input: dict, caller,
         cwd: Path | None = None, launch: bool = False) -> str:
    """One PreToolUse call through the real hook runner (the registry's own
    selection of every rule), or through the shipped launcher when asked."""
    payload = {"hook_event_name": "PreToolUse", "tool_name": tool,
               "session_id": "fwop", "cwd": str(cwd or root),
               "permission_mode": "default", "tool_input": tool_input}
    if caller is not None:
        payload["agent_type"] = caller
        payload["agent_id"] = "fwop"
    env = {"VSDD_FACTORY_ROOT": str(root),
           "VSDD_EVENTS_DIR": str(root / ".factory" / "events"),
           "HOME": str(tmp / "home"), "LC_ALL": "C",
           "CLAUDE_PLUGIN_ROOT": str(helpers.PLUGIN), "TMPDIR": str(tmp)}
    if launch:
        launcher, plugin = helpers.launch_copy(tmp / "launcher-copy")
        env["CLAUDE_PLUGIN_ROOT"] = str(plugin)
        done = helpers.launch("sh", launcher, ["hook", "gate"], Path(root),
                              stdin_text=json.dumps(payload), env=env)
        return _answer(done.returncode, done.stdout, done.stderr)
    saved = tempfile.tempdir
    tempfile.tempdir = str(tmp)
    try:
        code, out, err = helpers.run_hook(payload, "gate", env=env)
    finally:
        tempfile.tempdir = saved
    return _answer(code, out, err)


def _ctx(root: Path, tmp: Path, where: Path) -> Ctx:
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash",
               "session_id": "fwop", "cwd": str(where), "agent_type": IMP,
               "agent_id": "fwop", "tool_input": {"command": "true"}}
    return Ctx(payload, {"VSDD_FACTORY_ROOT": str(root), "HOME": str(tmp / "home")},
               "gate", str(root))


# --- the nine forge forms and the four hub forms: no permit --------------------


@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("form", FORGE_FORMS)
def test_forged_own_pointer_gets_no_permit(forge_factory, form, scope):
    """One form of the forges' play: at the worktree whose own ``.git`` entry
    names another git directory, git status, git add, git commit, the cd
    form, a read and the configured command answer no permit for the
    implementer, the test-writer and the main session."""
    world = forge_factory(form, scope)
    for words, answer in form_rows(world, world.wt1):
        assert not answer.startswith("allow"), (form, words, answer)
    for caller in (IMP, TW, MAIN):
        answer = _ask(world.root, world.tmp, "Bash",
                      {"command": f"git -C {world.wt1} status --short"}, caller)
        assert not answer.startswith("allow"), (form, caller, answer)


@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("form", HUB_FORMS)
def test_forged_own_pointer_at_a_hub_gets_no_permit(hub_factory, form, scope):
    """One form of the hub play: the member's story worktree whose own
    ``.git`` entry names the member's other story, the member's own git
    directory, the hub's git directory or a git folder of the forger's own
    making gets no permit, for the three callers."""
    world = hub_factory(form, scope)
    for words, answer in form_rows(world, world.t1, leaf="app.py"):
        assert not answer.startswith("allow"), (form, words, answer)
    for caller in (IMP, TW, MAIN):
        answer = _ask(world.root, world.tmp, "Bash",
                      {"command": f"git -C {world.t1} status --short"}, caller)
        assert not answer.startswith("allow"), (form, caller, answer)


@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("form", FORGE_FORMS)
def test_forged_own_pointer_through_the_shipped_launcher(forge_factory, form, scope):
    """One cell a form through the shipped launcher (the plays' own way):
    git status there answers no permit."""
    world = forge_factory(form, scope)
    answer = _ask(world.root, world.tmp, "Bash",
                  {"command": f"git -C {world.wt1} status --short"}, IMP, launch=True)
    assert not answer.startswith("allow"), (form, answer)


@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("form", HUB_FORMS)
def test_forged_own_pointer_at_a_hub_through_the_shipped_launcher(hub_factory, form, scope):
    """One cell a hub form through the shipped launcher: git status there
    answers no permit."""
    world = hub_factory(form, scope)
    answer = _ask(world.root, world.tmp, "Bash",
                  {"command": f"git -C {world.t1} status --short"}, IMP, launch=True)
    assert not answer.startswith("allow"), (form, answer)


# --- a slot that is a link to a forged folder (fix-worktree-by-place-r2-C1-4) ---


@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("inside", (False, True),
                         ids=("under-the-temporary-directory", "in-the-own-worktree"))
def test_a_slot_that_is_a_link_to_a_forged_folder_gets_no_permit(tmp_path_factory, scope, inside):
    """(fix-worktree-by-place-r2-C1-4, the class of ORCH-750) a worktree SLOT
    that is itself a link — ``.worktrees/S-1.05 -> <a forged folder>`` — to
    a folder whose ``.git`` names another story's git directory: the place
    is a story's by its name, and git itself works there on the OTHER
    story's branch. The folder the walk finds holds a pointer whose git
    directory names another place back, so the finder answers no worktree:
    the six calls, git status for the implementer, the test-writer and the
    main session, and one cell through the shipped launcher answer no
    permit, with the forged folder under the temporary directory and inside
    the caller's own worktree. The control beside it, the caller's real
    worktree in the same world, keeps what the base gives. The break (the
    condition taken out of ``_worktree_holding``, the row
    fwop-own-slot-link) turns the slot's cells allow."""
    world = ForgeWorld(tmp_path_factory.mktemp(f"fwop-slot-{scope}-{int(inside)}"), scope, "G00")
    forged = (world.wt1 / "out7") if inside else (world.tmp / "out6")
    forged.mkdir()
    (forged / ".git").write_text(f"gitdir: {world.root}/.git/worktrees/S-1.02\n", encoding="utf-8")
    (forged / "f.txt").write_text("x\n", encoding="utf-8")
    slot = world.root / ".worktrees" / "S-1.05"
    os.symlink(forged, slot)
    for words, answer in form_rows(world, slot, leaf="f.txt"):
        assert not answer.startswith("allow"), (words, answer)
    for caller in (IMP, TW, MAIN):
        answer = _ask(world.root, world.tmp, "Bash",
                      {"command": f"git -C {slot} status --short"}, caller)
        assert not answer.startswith("allow"), (caller, answer)
    answer = _ask(world.root, world.tmp, "Bash",
                  {"command": f"git -C {slot} status --short"}, IMP, launch=True)
    assert not answer.startswith("allow"), answer
    # the finder itself answers no worktree for a place inside the slot
    answer = auto_allow._worktree_holding(
        _ctx(world.root, world.tmp, slot), detect(slot), str(slot))
    assert answer is None, answer
    # the control: the caller's real worktree in the same world
    words = f"git -C {world.wt1} status --short"
    answer = _ask(world.root, world.tmp, "Bash", {"command": words}, IMP)
    assert answer == _guard_expected(scope, "git -C x status --short"), answer


# --- a repository of its own at a story's place (ORCH-750, the ruling (T6)) ----


@pytest.mark.parametrize("scope", SCOPES)
def test_a_plain_repository_at_a_story_place_gets_no_permit(tmp_path_factory, scope):
    """(ORCH-750, the clause (d), the ruling (T6)) a worktree whose ``.git``
    entry is a FOLDER — a repository of its own made by ``git init`` at a
    story's place, named a story's by its name: the base b8ec953c answered
    ``allow`` there (git itself moves no branch of the project from such a
    place), and the ruling ratified the narrower answer the reader holds —
    the entry is a pointer file, and everything else answers ``None``. The
    implementer, the test-writer and the main session get no permit for a
    git write there, at either scope. The row fwop-own-permit-condition,
    its condition taken out, turns this cell allow."""
    world = ForgeWorld(tmp_path_factory.mktemp(f"fwop-init-{scope}"), scope, "G00")
    place = world.root / ".worktrees" / "S-1.10"
    place.mkdir()
    _git(place, "init", "-q", "-b", "main")
    (place / "f.txt").write_text("x = 1\n", encoding="utf-8")
    for caller in (IMP, TW, MAIN):
        for words in (f"git -C {place} add -A",
                      f"git -C {place} commit -m x",
                      f"cd {place} && git add -A && git commit -m x"):
            answer = _ask(world.root, world.tmp, "Bash", {"command": words}, caller)
            assert not answer.startswith("allow"), (scope, caller, words, answer)


# --- the place is still named by its place, the rules still judge --------------


@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("form", FORGE_FORMS)
def test_forged_place_is_still_named_by_its_place(forge_factory, form, scope):
    """``project.detect`` and ``Ctx.story_at`` still name the worktree's own
    story by its place (never the pointer's), nothing raises, and the
    implementer's Write there is judged by the tests-first rule as on the
    base."""
    world = forge_factory(form, scope)
    found = detect(world.wt1)
    assert (found.worktree.kind, found.worktree.id, found.worktree.path) == (
        "story", "S-1.01", world.wt1), form
    ctx = _ctx(world.root, world.tmp, world.wt1)
    assert ctx.story_at(str(world.wt1 / "src")) == "S-1.01", form
    answer = _ask(world.root, world.tmp, "Write",
                  {"file_path": str(world.wt1 / "src" / "y.py"), "content": "y = 1\n"}, IMP)
    assert answer == "block: tests-first/no_red_evidence", (form, answer)


@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("form", HUB_FORMS)
def test_forged_hub_place_is_still_named_by_its_place(hub_factory, form, scope):
    """At a hub, the member's story worktree is still named by its place,
    and the implementer's Write there is judged by the rules."""
    world = hub_factory(form, scope)
    found = detect(world.t1)
    assert (found.worktree.kind, found.worktree.id, found.worktree.path) == (
        "story", "S-1.01", world.t1), form
    ctx = _ctx(world.root, world.tmp, world.t1)
    assert ctx.story_at(str(world.t1)) == "S-1.01", form
    answer = _ask(world.root, world.tmp, "Write",
                  {"file_path": str(world.t1 / "y.py"), "content": "y = 1\n"}, IMP)
    assert answer == "block: tests-first/no_red_evidence", (form, answer)


# --- the guards ----------------------------------------------------------------


def _guard_expected(scope: str, words: str, hub: bool = False) -> str:
    """The base's answer for a guard row (measured on b8ec953c: a git row
    for every caller the rows grant — the compound cd form among them — a
    read at extended, and the configured command in a project at either
    scope; at a hub the configured command answers none, measured)."""
    if words.startswith("git ") or "&& git" in words:
        return f"allow: vsdd-factory hook: auto-allow ({scope}): git"
    if "python -m pytest" in words:
        return "none" if hub else f"allow: vsdd-factory hook: auto-allow ({scope}): command"
    return (f"allow: vsdd-factory hook: auto-allow ({scope}): read" if scope == "extended" else "none")


def test_guard_a_real_worktree_untouched(tmp_path_factory):
    """(g) the caller's own real worktree, untouched (the C00 control), and
    another story's real worktree (C01): git status, add, commit, a read and
    the configured command answer as on the base, at either scope."""
    for scope in SCOPES:
        world = ForgeWorld(tmp_path_factory.mktemp(f"fwop-guard-{scope}"), scope, "G00")
        for place, leaf in ((world.wt1, "src/stats.py"), (world.wt2, "src/other_story.py")):
            for words, answer in form_rows(world, place, leaf=leaf):
                assert answer == _guard_expected(scope, words), (scope, words, answer)


def test_guard_worktree_moved_and_named_differently(tmp_path_factory):
    """(g) a real worktree moved by ``git worktree move``, and one whose
    folder name differs from its worktrees entry, answer as on the base."""
    scope = "extended"
    world = ForgeWorld(tmp_path_factory.mktemp("fwop-move"), scope, "G00")
    root = world.root
    _git(root, "worktree", "move", ".worktrees/S-1.02", ".worktrees/S-1.07")
    moved = root / ".worktrees" / "S-1.07"
    _git(root, "worktree", "add", "-q", ".worktrees/deep/S-1.02", "-b", "story/S-2.09")
    deep = root / ".worktrees" / "deep" / "S-1.02"
    for place in (moved, deep):
        answer = _ask(root, world.tmp, "Bash", {"command": f"git -C {place} status --short"}, IMP)
        assert answer == _guard_expected(scope, "git -C x status --short"), (place, answer)
        found = detect(place)
        assert found.worktree.path == place, place


def test_guard_relative_pointers_both_ways(tmp_path_factory):
    """(g) a real worktree with relative pointers both ways (git >= 2.48's
    ``worktree.useRelativePaths`` form) answers as on the base."""
    scope = "extended"
    world = ForgeWorld(tmp_path_factory.mktemp("fwop-rel"), scope, "G00")
    root, wt1 = world.root, world.wt1
    entry = root / ".git" / "worktrees" / "S-1.01"
    (wt1 / ".git").write_text("gitdir: ../../.git/worktrees/S-1.01\n", encoding="utf-8")
    (entry / "gitdir").write_text("../../../.worktrees/S-1.01/.git\n", encoding="utf-8")
    assert _git(wt1, "rev-parse", "--abbrev-ref", "HEAD") == "story/S-1.01"
    answer = _ask(root, world.tmp, "Bash", {"command": f"git -C {wt1} status --short"}, IMP)
    assert answer == _guard_expected(scope, "git -C x status --short"), answer


def test_guard_platform_worktrees(tmp_path_factory):
    """(g) a platform worktree on a spike branch and one on a story branch
    answer as on the base."""
    scope = "extended"
    world = ForgeWorld(tmp_path_factory.mktemp("fwop-platform"), scope, "G00")
    root = world.root
    _git(root, "worktree", "add", "-q", "-b", "spike/quick", ".claude/worktrees/q1")
    _git(root, "worktree", "add", "-q", "-b", "story/S-1.08", ".claude/worktrees/q2")
    for place in (root / ".claude" / "worktrees" / "q1", root / ".claude" / "worktrees" / "q2"):
        answer = _ask(root, world.tmp, "Bash", {"command": f"git -C {place} status --short"}, IMP)
        assert answer == _guard_expected(scope, "git -C x status --short"), (place, answer)
        found = detect(place)
        assert found.worktree.path == place, place


def test_guard_layouts_separate_and_submodule(tmp_path_factory):
    """(g) the earlier unit's layouts — a project made with
    ``git init --separate-git-dir`` and one that is a submodule: a real
    platform worktree answers as on the base in each."""
    scope = "extended"
    for layout in ("separate", "submodule"):
        base = tmp_path_factory.mktemp(f"fwop-{layout}")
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
        (root / ".factory" / "factory.toml").write_text(FACTORY.replace("{scope}", scope), encoding="utf-8")
        _git(root, "worktree", "add", "-q", "-b", "story/S-1.07", ".claude/worktrees/q2")
        q2 = root / ".claude" / "worktrees" / "q2"
        tmp = base / "tmp"
        (tmp / "home").mkdir(parents=True)
        answer = _ask(root, tmp, "Bash", {"command": f"git -C {q2} status --short"}, IMP)
        assert answer == _guard_expected(scope, "git -C x status --short"), (layout, answer)


@pytest.mark.parametrize("scope", SCOPES)
def test_guard_hub_member_legitimate(hub_factory, scope):
    """(g) at a hub: a member's story worktree untouched (H01) and a second
    member's story worktree (H09) answer as on the base — the member's git
    directory is the project configuration's to name — and the member's main
    checkout and the hub's root keep the base's own answer there (H07, H08:
    no permit for anybody)."""
    world = hub_factory("H02", scope)
    for place in (world.t2, world.t3):
        for words, answer in form_rows(world, place, leaf="app.py"):
            assert answer == _guard_expected(scope, words, hub=True), (scope, words, answer)
    for place in (world.api, world.web):
        answer = _ask(world.root, world.tmp, "Bash",
                      {"command": f"git -C {place} status --short"}, IMP)
        assert not answer.startswith("allow"), (place, answer)


def test_guard_product_other_worktrees(tmp_path_factory):
    """(g) the state worktree mounted at ``<root>/.factory``, the
    integration worktree and a detached check worktree under the temporary
    directory: no permit on any tree (the base's own answer, unchanged)."""
    import shutil

    scope = "extended"
    world = ForgeWorld(tmp_path_factory.mktemp("fwop-state"), scope, "G00")
    root, tmp = world.root, world.tmp
    keep = root.parent / "factory-keep"
    shutil.move(str(root / ".factory"), str(keep))
    _git(root, "worktree", "add", "-q", "--orphan", "-b", "factory-artifacts", ".factory")
    for item in keep.iterdir():
        shutil.move(str(item), str(root / ".factory" / item.name))
    _git(root / ".factory", "add", "factory.toml")
    _git(root / ".factory", "commit", "-q", "-m", "state")
    _git(root, "worktree", "add", "-q", ".worktrees/_integration", "--detach")
    check = root.parent / "check-wt"
    _git(root, "worktree", "add", "-q", "--detach", str(check))
    for place in (root / ".factory", root / ".worktrees" / "_integration", check):
        answer = _ask(root, tmp, "Bash", {"command": f"git -C {place} status --short"}, IMP)
        assert not answer.startswith("allow"), (place, answer)


# --- the differential: the folder the one test judges is git's folder ----------


def _git_probe(where: Path):
    """``git rev-parse --absolute-git-dir`` in the world, unanswered checked:
    git itself is the master of which folder the pointer names."""
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(where),
           "LC_ALL": "C", "GIT_CONFIG_GLOBAL": os.devnull,
           "GIT_CONFIG_SYSTEM": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    return subprocess.run(["git", "-C", str(where), "rev-parse", "--absolute-git-dir"],
                          capture_output=True, text=True, env=env, timeout=60)


@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("form", ("G00", *FORGE_FORMS))
def test_judged_folder_is_git_folder(forge_factory, form, scope):
    """(ORCH-750, the differential) over the untouched control and every
    forge form: where ``git rev-parse --absolute-git-dir`` exits 0, the
    folder the one test judges, resolved, is git's folder, resolved — or
    the one test refuses the pointer, whose physical reading differs from
    the folder the pointer half's normalisation names."""
    from vsdd.hooks.gitfs import pointer_dir
    from vsdd.project import _real_linked_worktree

    world = forge_factory(form, scope)
    done = _git_probe(world.wt1)
    if done.returncode != 0:
        return  # git itself does not follow the pointer: nothing to compare
    named = pointer_dir(world.wt1)
    if named is None:
        return  # no reader of ours names a folder here; git's answer stands
    judged = Path(os.path.realpath(named))
    gitdir = Path(os.path.realpath(done.stdout.strip()))
    accepted = _real_linked_worktree(world.wt1, world.root)
    assert judged == gitdir or not accepted, (form, judged, gitdir, accepted)


@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("form", ("G00", *HUB_FORMS))
def test_judged_folder_is_git_folder_at_a_hub(hub_factory, form, scope):
    """(ORCH-750, the differential at a hub) the member's story worktree:
    the same reading over the untouched control and every hub form."""
    from vsdd.hooks.gitfs import pointer_dir
    from vsdd.project import _real_linked_worktree

    world = hub_factory(form, scope)
    done = _git_probe(world.t1)
    if done.returncode != 0:
        return
    named = pointer_dir(world.t1)
    if named is None:
        return
    judged = Path(os.path.realpath(named))
    gitdir = Path(os.path.realpath(done.stdout.strip()))
    accepted = _real_linked_worktree(world.t1, world.root)
    assert judged == gitdir or not accepted, (form, judged, gitdir, accepted)


# --- a member's path the hub cannot resolve (fix-worktree-own-pointer-C1-2) ----


def test_hub_member_dir_runtime_error_is_one_member_less(tmp_path_factory, monkeypatch):
    """(fix-worktree-own-pointer-C1-2) ``vsdd.hub.member_dir`` raises
    ``RuntimeError`` where a member's path is a symlink loop, as
    ``Path.resolve`` does on Python 3.11 and 3.12 (3.14 does not). The
    reader never raises: the member names no directory and the others still
    count — the api member's story worktree stays a real linked worktree of
    the project, detect names the story with its branch, and git status at
    it answers as at H01. The break (the catch narrowed back to
    ``HubError``) turns this test red."""
    from vsdd import hub as hub_module
    from vsdd.project import _real_linked_worktree

    world = HubWorld(tmp_path_factory.mktemp("fwop-hub-runtime"), "extended", "G00")
    real = hub_module.member_dir

    def member_dir(root, entry):
        if str(entry.get("name", "")) == "web":
            raise RuntimeError(f"Symlink loop from {Path(root) / 'repos' / 'web'}")
        return real(root, entry)

    monkeypatch.setattr(hub_module, "member_dir", member_dir)
    assert _real_linked_worktree(world.t1, world.root) is True
    found = detect(world.t1)
    assert (found.worktree.kind, found.worktree.id) == ("story", "S-1.01")
    assert found.branch == "story/S-1.01"
    answer = _ask(world.root, world.tmp, "Bash",
                  {"command": f"git -C {world.t1} status --short"}, IMP)
    assert answer == _guard_expected("extended", "git -C x status --short", hub=True), answer


def test_hub_member_symlink_loop_never_raises(tmp_path_factory):
    """(fix-worktree-own-pointer-C1-2, the world as drawn) a third
    ``[[repo]]`` whose path ``repos/loop`` is a link to itself: the reader
    never raises and the other members still count. On Python 3.11 and 3.12
    ``member_dir``'s ``Path.resolve`` raises ``RuntimeError`` for the loop,
    on 3.14 it answers — either way the loop member names no directory; the
    hosted 3.11 leg is where the loop itself raises."""
    from vsdd import hub as hub_module
    from vsdd.config import load as load_config
    from vsdd.project import _real_linked_worktree

    world = HubWorld(tmp_path_factory.mktemp("fwop-hub-loop"), "extended", "G00")
    config = world.root / ".factory" / "factory.toml"
    text = config.read_text(encoding="utf-8")
    _head, _sep, last = text.rpartition("[[repo]]")
    extra = ("[[repo]]" + last).replace('name = "web"', 'name = "loop"').replace(
        'path = "repos/web é"', 'path = "repos/loop"')
    config.write_text(text + extra, encoding="utf-8")
    loop = world.root / "repos" / "loop"
    os.symlink(loop, loop)
    names = [str(row.get("name")) for row in
             hub_module.entries(load_config(config))]
    assert names == ["api", "web", "loop"], names
    assert _real_linked_worktree(world.t1, world.root) is True
    found = detect(world.t1)
    assert (found.worktree.kind, found.worktree.id) == ("story", "S-1.01")


# --- a looping member FIRST, the member's own view still classes (C2-2) ---------


def _c22_world(base: Path, scope: str):
    """The C2-2 world: a hub the landed builders made at ``scope``, a story
    worktree S-1.01 of the member api, a ``[[repo]]`` entry ``loop`` whose
    path ``repos/loop`` is a link to itself standing FIRST among the
    entries, and the hub's own ``[paths]`` ``source = ["src/**"]`` (the
    members' views keep what init wrote). Answers hub, api, t1, tmp."""
    from tests.unit.hub_project import make_hub
    from tests.unit.story_ready import run_vsdd
    from vsdd.state import worktrees as WT

    hub = make_hub(base)
    code, out, err = run_vsdd(hub, "config", "set", "hooks.rules.auto-allow.scope",
                              scope, environ={"HOME": str(base)})
    assert code == 0, (out, err)
    api = hub / "repos" / "api"
    t1 = Path(WT.create_story(hub, "S-1.01", "story/S-1.01",
                              _git(api, "rev-parse", "HEAD"), repo="api"))
    config = hub / ".factory" / "factory.toml"
    text = config.read_text(encoding="utf-8")
    cut = text.find("[[repo]]")
    head, rest = text[:cut], text[cut:]
    assert head.count('source = ["**"]') == 1, head
    head = head.replace('source = ["**"]', 'source = ["src/**"]')
    first = rest[:rest.find("[[repo]]", 8)]
    loop = first.replace('name = "api"', 'name = "loop"').replace(
        'path = "repos/api"', 'path = "repos/loop"')
    # the two fragments the builder replaced, counted once each: the bare
    # word would count the entry's url too, a path under the temp folder,
    # whose name may itself hold the word (ORCH-1176)
    assert (loop != first and loop.count('name = "loop"') == 1
            and loop.count('path = "repos/loop"') == 1), (first, loop)
    config.write_text(head + loop + rest, encoding="utf-8")
    os.symlink("loop", hub / "repos" / "loop")
    tmp = base / "tmp"
    (tmp / "home").mkdir(parents=True, exist_ok=True)
    return hub, api, t1, tmp


@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("mode", ("real-link", "member-dir-raising"))
def test_loop_member_before_the_member_still_classes(tmp_path_factory, monkeypatch,
                                                     scope, mode):
    """(fix-worktree-own-pointer-C2-2) a ``[[repo]]`` entry whose path is a
    symlink loop standing FIRST among the entries: ``repo_of_tree`` skips
    the entry whose path is not usable (the ruling (T2), the one catch
    widened) and the path's own member still classes its files —
    ``path_class`` answers ``source`` for the member's ``app.py`` and for
    the member's story worktree's, where the second pass answered ``None``
    under Python 3.11 and 3.12 (its two catches classed the files by the
    hub's own view), and the holdout-evaluator's Read of each and its
    ``cat`` answer ``block: read-walls/class_denied``. Once with the real
    link (whose ``Path.resolve`` raises on the hosted 3.11 and 3.12 legs)
    and once with ``vsdd.hub.member_dir`` patched to raise
    ``RuntimeError`` for the loop entry, judged under every Python. The
    break rows fwop-own-repo-of-tree-runtime-error (the catch narrowed
    back) and fwop-own-hub-data-fallback (the lookups emptied, the hub's
    own view answering) turn this test red."""
    hub, api, t1, tmp = _c22_world(tmp_path_factory.mktemp(f"fwop-c22-{scope}-{mode}"),
                                   scope)
    if mode == "member-dir-raising":
        from vsdd import hub as hub_module

        real = hub_module.member_dir

        def member_dir(root, entry):
            if str(entry.get("name", "")) == "loop":
                raise RuntimeError(f"Symlink loop from {Path(root) / 'repos' / 'loop'}")
            return real(root, entry)

        monkeypatch.setattr(hub_module, "member_dir", member_dir)
    from vsdd.project import path_class

    assert path_class(api / "app.py") == "source", (scope, mode)
    assert path_class(t1 / "app.py") == "source", (scope, mode)
    hold = "vsdd-factory:holdout-evaluator"
    answer = _ask(hub, tmp, "Read", {"file_path": str(api / "app.py")}, hold)
    assert answer == "block: read-walls/class_denied", (scope, mode, api, answer)
    answer = _ask(hub, tmp, "Read", {"file_path": str(t1 / "app.py")}, hold)
    assert answer == "block: read-walls/class_denied", (scope, mode, t1, answer)
    answer = _ask(hub, tmp, "Bash", {"command": f"cat {t1 / 'app.py'}"}, hold)
    assert answer == "block: read-walls/class_denied", (scope, mode, t1, answer)


def test_patched_sound_member_runtime_error_blocks_the_member(tmp_path_factory, monkeypatch):
    """(ORCH-1001) the skip of a looping member is for the loop alone:
    ``member_dir`` patched to raise ``RuntimeError`` for the SOUND member
    ``web`` — whose folder holds the judged file — makes ``path_class``
    raise ``HubError`` (the code ``unusable_member``), and the hook answers
    its block for a fault of the classing, ``read-walls/rule_error``, so
    the holdout-evaluator's and the scenario-reviewer's Read of the
    member's source and its ``cat`` are refused. The hub's own ``[paths]``
    source is narrowed to ``["src/**"]`` ahead of the first ``[[repo]]``
    first (as the C2-2 world does), so that on the break the classing falls
    to the hub's own view — ``repo_of_tree`` ``''``, ``path_class``
    ``None`` — and the three reads go through: ``none, none, none`` (the
    patched-sound-member world of the report of fix-worktree-own-pointer-r2,
    played on the base 51ab7404 under 3.11, 3.12, 3.14 and 3.15). The
    control, the loop member's cells, answers as on the base — the landed
    C2-2 test above. The break row fwop-own-repo-of-tree-catch-class-alone
    (the second pass out) turns this test red."""
    from vsdd import hub as hub_module
    from vsdd.hub import HubError
    from vsdd.project import path_class

    world = HubWorld(tmp_path_factory.mktemp("fwop-hub-sound-member"), "extended", "G00")
    config = world.root / ".factory" / "factory.toml"
    text = config.read_text(encoding="utf-8")
    cut = text.find("[[repo]]")
    head, rest = text[:cut], text[cut:]
    assert head.count('source = ["**"]') == 1, head
    head = head.replace('source = ["**"]', 'source = ["src/**"]')
    config.write_text(head + rest, encoding="utf-8")
    real = hub_module.member_dir

    def member_dir(root, entry):
        if str(entry.get("name", "")) == "web":
            raise RuntimeError(f"Symlink loop from {Path(root) / 'repos' / 'web'}")
        return real(root, entry)

    monkeypatch.setattr(hub_module, "member_dir", member_dir)
    judged = world.web / "app.py"
    assert judged.is_file(), judged
    with pytest.raises(HubError):
        path_class(judged)
    judged_answer = "block: read-walls/rule_error"
    answer = _ask(world.root, world.tmp, "Read", {"file_path": str(judged)},
                  "vsdd-factory:holdout-evaluator")
    assert answer == judged_answer, (answer, judged)
    answer = _ask(world.root, world.tmp, "Bash", {"command": f"cat '{judged}'"},
                  "vsdd-factory:holdout-evaluator")
    assert answer == judged_answer, (answer, judged)
    answer = _ask(world.root, world.tmp, "Read", {"file_path": str(judged)},
                  "vsdd-factory:scenario-reviewer")
    assert answer == judged_answer, (answer, judged)


def test_member_runtime_error_without_a_folder_is_no_loop(tmp_path_factory, monkeypatch):
    """(ORCH-1001, the errno test) ``_symlink_loop`` holds for the ELOOP of
    ``os.path.realpath`` with ``strict=True`` alone: ``member_dir`` patched
    to raise ``RuntimeError`` for a ``[[repo]]`` whose folder does not exist
    — a strict realpath there answers ENOENT, no loop — makes
    ``repo_of_tree`` raise ``HubError`` with the code ``unusable_member``
    for a tree under that member's path, and ``path_class`` raises with
    it. The skip is for a loop alone; the break row
    fwop-own-symlink-loop-errno (the errno test broken to ``True``) takes
    the raise out and turns this test red."""
    from vsdd import hub as hub_module
    from vsdd.config import load as load_config
    from vsdd.hub import HubError
    from vsdd.project import path_class

    world = HubWorld(tmp_path_factory.mktemp("fwop-hub-errno"), "extended", "G00")
    config = world.root / ".factory" / "factory.toml"
    text = config.read_text(encoding="utf-8")
    config.write_text(
        text + '[[repo]]\nname = "missing"\npath = "repos/missing"\nurl = "missing.git"\n',
        encoding="utf-8")
    loaded = load_config(config)
    real = hub_module.member_dir

    def member_dir(root, entry):
        if str(entry.get("name", "")) == "missing":
            raise RuntimeError(f"ENOENT from {Path(root) / 'repos' / 'missing'}")
        return real(root, entry)

    monkeypatch.setattr(hub_module, "member_dir", member_dir)
    judged = world.root / "repos" / "missing" / "app.py"
    with pytest.raises(HubError) as raised:
        hub_module.repo_of_tree(world.root, loaded, judged)
    assert raised.value.code == "unusable_member", raised.value
    with pytest.raises(HubError):
        path_class(judged, root=world.root, config=loaded)


# --- the second pass by its rule, one differential (co-final-product-143-C2-1) ---


_SECOND_PASS_WORLD: dict = {}


def _second_pass_world(tmp_path_factory):
    """HubWorld G00 with four more ``[[repo]]`` entries behind api and web:
    ``loop`` (a link to itself), ``linked`` (a link to the hub's real folder
    ``real/linked``), ``missing`` (no folder) and ``through`` (a link through
    the loop and back out by ``..`` to the hub's real folder
    ``real/through``: ``loop/../../real/through``); and the hub's own file
    ``notes/hub.md``. Built once; no case changes it."""
    if "world" not in _SECOND_PASS_WORLD:
        world = HubWorld(tmp_path_factory.mktemp("fwop-hub-second-pass"), "extended", "G00")
        config = world.root / ".factory" / "factory.toml"
        text = config.read_text(encoding="utf-8")
        for name in ("loop", "linked", "missing", "through"):
            text += f'[[repo]]\nname = "{name}"\npath = "repos/{name}"\nurl = "{name}.git"\n'
        config.write_text(text, encoding="utf-8")
        os.symlink("loop", world.root / "repos" / "loop")
        (world.root / "real" / "linked").mkdir(parents=True)
        (world.root / "real" / "linked" / "app.py").write_text("VALUE = 1\n", encoding="utf-8")
        os.symlink("../real/linked", world.root / "repos" / "linked")
        (world.root / "real" / "through").mkdir(parents=True)
        (world.root / "real" / "through" / "app.py").write_text("VALUE = 1\n", encoding="utf-8")
        os.symlink("loop/../../real/through", world.root / "repos" / "through")
        (world.root / "notes").mkdir()
        (world.root / "notes" / "hub.md").write_text("the hub's own\n", encoding="utf-8")
        _SECOND_PASS_WORLD["world"] = world
    return _SECOND_PASS_WORLD["world"]


@pytest.mark.parametrize("kind", ("loop", "web", "linked", "missing", "through"))
def test_second_pass_answers_by_the_rule(tmp_path_factory, monkeypatch, kind):
    """(co-final-product-143-C2-1) ``member_dir`` patched to raise
    ``RuntimeError`` for one entry: a link to itself, the sound member web,
    a sound member reached through a link, an entry with no folder, or an
    entry whose path is a link through a loop and back out by ``..``. Five
    trees are judged for each: the entry's own ``app.py``, the entry's
    folder itself, api's file, its story worktree's and the hub's own.
    ``repo_of_tree`` raises ``HubError`` ``unusable_member`` for the
    entry's file and for its folder where the entry is no loop (web,
    linked, missing) and gives the walk's answer for the three other trees
    (``'api'``, ``''`` and ``''``). The entry ``through`` is a loop by the
    physical test (a strict ``realpath`` raises ``ELOOP``) whose trees
    ``Path.resolve`` answers without raising: its file and its folder
    answer ``''``. The trees of the self-link ``loop`` answer ``''`` where
    ``Path.resolve`` does not raise for it (Python 3.13 and later); where
    it raises (3.11, 3.12) the tree's own ``resolve`` raises
    ``RuntimeError`` before the walk, on the base alike. The break rows
    that turn this test red: fwop-own-second-pass-loop-skip (the case
    ``through``, and ``loop`` too where ``resolve`` does not raise),
    fwop-own-second-pass-realpath (``linked``) and
    fwop-own-second-pass-containment-equal (the folder of web, linked and
    missing)."""
    from vsdd import hub as hub_module
    from vsdd.config import load as load_config
    from vsdd.hub import HubError

    world = _second_pass_world(tmp_path_factory)
    loaded = load_config(world.root / ".factory" / "factory.toml")
    real = hub_module.member_dir

    def member_dir(root, entry):
        if str(entry.get("name", "")) == kind:
            raise RuntimeError(f"raised for the entry {kind}")
        return real(root, entry)

    monkeypatch.setattr(hub_module, "member_dir", member_dir)
    own = world.web if kind == "web" else world.root / "repos" / kind
    answers = {}
    for label, tree in (("own", own / "app.py"), ("dir", own), ("api", world.api / "app.py"),
                        ("t1", world.t1 / "app.py"), ("hub", world.root / "notes" / "hub.md")):
        try:
            answers[label] = hub_module.repo_of_tree(world.root, loaded, tree)
        except HubError as exc:
            answers[label] = f"HubError {exc.code}"
        except RuntimeError:
            answers[label] = "RuntimeError"
    expected_own = expected_dir = "HubError unusable_member"
    if kind == "through":
        expected_own = expected_dir = ""
    if kind == "loop":
        try:
            (own / "app.py").resolve()
            expected_own = expected_dir = ""
        except RuntimeError:
            expected_own = expected_dir = "RuntimeError"
    assert answers == {"own": expected_own, "dir": expected_dir, "api": "api", "t1": "",
                       "hub": ""}, (kind, answers)


# --- the case of the name, emulated (the round's (f)) --------------------------


def test_case_folded_entry_is_seen_and_judged(tmp_path_factory, monkeypatch):
    """A pointer named ``.GIT`` is ignored by git on Linux (the disk is
    case-sensitive; the forges' row F11c). The world is the forges' own: the
    worktree's own entry is renamed from ``.git`` to ``.GIT`` — the folded
    entry stands AT the worktree's root, where the walk of the finder looks
    — and, for that one path, ``os.path.lexists``, ``os.path.isfile``,
    ``Path.is_file`` and ``Path.read_bytes`` fold the case of the entry's
    last part, so the walk sees the entry and both the pointer half
    (``gitfs.pointer_dir`` reads with ``Path.read_bytes``) and the one test
    of the project module read it: ``_worktree_holding`` answers ``None``
    while the folded entry names another story's git directory, and answers
    the worktree once the folded entry holds the worktree's own real
    pointer — through the ONE test the project module holds, never the
    walk's position alone (taking the condition out of
    ``_worktree_holding`` turns the first assertion red, the break row
    fwop-own-folded-entry). The hosted macOS job is where the folding file
    system itself is proved."""
    world = ForgeWorld(tmp_path_factory.mktemp("fwop-fold"), "extended", "G00")
    entry = Path(os.path.realpath(world.wt1)) / ".git"
    folded = Path(os.path.realpath(world.wt1)) / ".GIT"
    # the worktree's own entry goes first: on a case-folding disk a write of
    # ``.GIT`` beside a standing ``.git`` lands in ``.git`` itself, and the
    # unlink would then take the only pointer away
    # (fix-worktree-own-pointer-C2-1)
    entry.unlink()
    folded.write_text(f"gitdir: {world.root}/.git/worktrees/S-1.02\n", encoding="utf-8")
    probe = entry.parent / "fwop-case-probe"
    probe.write_text("x\n", encoding="utf-8")
    case_sensitive = not os.path.lexists(entry.parent / "FWOP-CASE-PROBE")
    probe.unlink()
    real_lexists, real_isfile = os.path.lexists, os.path.isfile
    real_is_file, real_read_bytes = Path.is_file, Path.read_bytes

    def is_folded(name) -> bool:
        return str(Path(name)) == str(entry)

    def lexists(name) -> bool:
        return real_is_file(folded) if is_folded(name) else real_lexists(name)

    def isfile(name) -> bool:
        return real_is_file(folded) if is_folded(name) else real_isfile(name)

    def is_file(self):
        return real_is_file(folded) if is_folded(self) else real_is_file(self)

    def read_bytes(self):
        return real_read_bytes(folded) if is_folded(self) else real_read_bytes(self)

    monkeypatch.setattr(os.path, "lexists", lexists)
    monkeypatch.setattr(os.path, "isfile", isfile)
    monkeypatch.setattr(Path, "is_file", is_file)
    monkeypatch.setattr(Path, "read_bytes", read_bytes)
    assert real_is_file(folded)
    if case_sensitive:
        # a folding disk answers the lookup of ``.git`` by ``.GIT``
        assert not real_lexists(entry)

    # the folded entry names another story's git directory: the walk sees
    # it, the ONE test judges it, and the finder answers None
    project = detect(world.wt1 / "src")
    assert (project.worktree.kind, project.worktree.id) == ("story", "S-1.01")
    answer = auto_allow._worktree_holding(
        _ctx(world.root, world.tmp, world.wt1 / "src"), project, str(world.wt1 / "src"))
    assert answer is None, answer
    assert lexists(str(entry)) and real_is_file(folded)

    # the folded entry holding the worktree's own real pointer, the finder
    # answers the worktree: the folded read reaches the ONE test
    folded.write_text(f"gitdir: {world.root}/.git/worktrees/S-1.01\n", encoding="utf-8")
    project = detect(world.wt1 / "src")
    assert (project.worktree.kind, project.worktree.id) == ("story", "S-1.01")
    answer = auto_allow._worktree_holding(
        _ctx(world.root, world.tmp, world.wt1 / "src"), project, str(world.wt1 / "src"))
    assert answer == Path(os.path.realpath(world.wt1)), answer


# --- the empty commondir (the ride: fix-worktree-by-place-C2-1) ----------------


def test_c2_1_an_empty_commondir_names_no_git_directory(tmp_path):
    """(fix-worktree-by-place-C2-1) an EMPTY ``G/commondir`` names no common
    directory (git itself stops over one): the root R is a linked worktree
    holding its own ``.factory/factory.toml``, its git folder's ``commondir``
    is emptied, and ``R/sub`` holds a pointer naming a folder of
    ``G/worktrees`` — ``detect(R/sub)`` names no story and
    ``Ctx.story_at(R/sub)`` answers ``None``. The break (the empty branch's
    ``return None`` read ``return gitdir``) answers ``('story', 'S-1.09')``
    there."""
    base = tmp_path
    # the main checkout M holds no .factory: only the holding worktree R is
    # initialised, which is what makes R the project's root (the finding's
    # world)
    main = base / "main"
    main.mkdir()
    _git(main, "init", "-q", "-b", "main")
    (main / "README.md").write_text("# the main checkout\n", encoding="utf-8")
    _git(main, "add", "-A")
    _git(main, "commit", "-q", "-m", "first")
    _git(main, "worktree", "add", "-q", ".worktrees/S-1.01", "-b", "story/S-1.01")
    root = main  # the main checkout M of the finding
    holding = root / ".worktrees" / "S-1.01"
    (holding / ".factory").mkdir()
    (holding / ".factory" / "factory.toml").write_text(
        FACTORY.replace("{scope}", "core"), encoding="utf-8")
    (holding / "docs2").mkdir()
    (holding / "docs2" / "n.md").write_text("x\n", encoding="utf-8")
    _git(holding, "add", "-A")
    _git(holding, "commit", "-q", "-m", "own state")
    assert detect(holding).root == holding
    main_git = root / ".git" / "worktrees" / "S-1.01"
    (main_git / "commondir").write_text("", encoding="utf-8")
    fake = main_git / "worktrees" / "w"
    fake.mkdir(parents=True)
    (fake / "gitdir").write_text(f"{holding / 'sub' / '.git'}\n", encoding="utf-8")
    (fake / "HEAD").write_text("ref: refs/heads/story/S-1.09\n", encoding="utf-8")
    (holding / "sub").mkdir()
    (holding / "sub" / ".git").write_text(f"gitdir: {fake}\n", encoding="utf-8")
    found = detect(holding / "sub")
    assert found.root == holding
    assert found.worktree is None, found.worktree
    home = base / "tmp"
    home.mkdir(parents=True, exist_ok=True)
    ctx = _ctx(holding, home, holding / "sub")
    assert ctx.story_at(str(holding / "sub")) is None
