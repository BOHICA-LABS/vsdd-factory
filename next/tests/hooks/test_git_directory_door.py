"""The git-directory clause of the write walls (check 8 of the write-scopes
rule, ORCH-1471): a write whose target, in a form the rule builds, lies in
the project and holds, below the project's resolved root, a path part named
``.git`` compared without regard to case, is refused with the code
``git_directory`` — every caller, the main session among them, the file
tools and a readable shell write alike, with no grant and no relax key. The
clause is consulted last: a call another check or rule refuses keeps its
code, and a form in the temp region or outside the project is not the
clause's; the shell word that holds ``..`` brings its physical form beside
the lexical ones, for this check alone.

Every judged call here runs through the real hook runner with the whole
registry (:func:`runner_helpers.run_hook`, ``entries=None``) over the tests'
own fixtures: a surveyed story project (:func:`rule_projects.story_project`),
a hub with one member story worktree (:func:`hub_project.make_hub` with
``state.worktrees.create_story``), and a spike whose named entry the agent
opened (:func:`test_fix_spike_increment.named_entry_root`). The hook judges
and runs nothing: no judged call of this file is executed, and every git
call of the fixtures stays inside the test's own temporary folder.

Red first on the base 9e0f4ea0 (measured 2026-12-08): every refusal row
answers no word there — the shell write a ``[paths]`` class does not name
passes by D4, the worktree's own ``.git`` entry is a source file under the
catch-all, the spike row's own target is relieved by its own-worktree
reach — and the control rows are green on the base and stay green.

The last round (R12, ORCH-1729) holds four worlds the rows before it did
not: a working folder that lies in no project, the permission mode the call
carries, every tool of a typed writer in its own classes (NotebookEdit, Edit
and MultiEdit beside R10's Write, MultiEdit and shell), and the names that
only resemble ``.git`` once a dot or a blank is stripped — refused and free
as said here by the product of the base cea7de868 (measured 2026-12-08),
with the break rows GD30 to GD36 of ``git_directory_door_breaks.json``, each
red first by these rows' own assertions.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env

#: The main session and an agent the platform typed outside the plugin's
#: rows: both are bound by the clause, with no row of their own to relieve
#: them (ruling GD2).
NO_TYPE = "general-purpose"

SPIKE_AGENT = "vsdd-factory:spike-runner"
SPIKE_SESSION = "sess-support"
SPIKE_AGENT_ID = "a-one"

#: The file tools, then the thirteen shell forms the shell reader reads: how
#: the tool input is built from the spelled target (the door's grid's forms).
FILE_FORMS = (
    ("Write", lambda t: {"file_path": t, "content": "x\n"}),
    ("Edit", lambda t: {"file_path": t, "old_string": "a", "new_string": "b"}),
)
SHELL_FORMS = (
    ("redirect", lambda t: {"command": f"echo x > {t}"}),
    ("append", lambda t: {"command": f"echo x >> {t}"}),
    ("cp", lambda t: {"command": f"cp /tmp/zz-door-src {t}"}),
    ("mv", lambda t: {"command": f"mv /tmp/zz-door-src {t}"}),
    ("tee", lambda t: {"command": f"echo x | tee {t}"}),
    ("ln", lambda t: {"command": f"ln -s /tmp/zz-door-src {t}"}),
    ("sed-i", lambda t: {"command": f"sed -i 's/a/b/' {t}"}),
    ("touch", lambda t: {"command": f"touch {t}"}),
    ("rm", lambda t: {"command": f"rm {t}"}),
    ("truncate", lambda t: {"command": f"truncate -s 0 {t}"}),
    ("dd", lambda t: {"command": f"dd if=/dev/null of={t}"}),
    ("install", lambda t: {"command": f"install -m 644 /tmp/zz-door-src {t}"}),
    ("sh-c-redirect", lambda t: {"command": f"sh -c 'echo x > {t}'"}),
)


def _ask(root: Path, cwd: Path, tool: str, tool_input: dict, agent: str | None = None,
         session: str = "sess_door", agent_id: str = "agent-7", mode: str = "default"):
    """One judged call through the real hook runner, the whole registry; the
    permission mode is ``default`` unless the row asks for another (ORCH-1729's
    world of the settings the call carries)."""
    payload = {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": tool_input,
               "permission_mode": mode, "session_id": session, "cwd": str(cwd)}
    if agent is not None:
        payload["agent_type"] = agent
        payload["agent_id"] = agent_id
    return helpers.run_hook(payload, "gate", env=base_env(root))


def _blocked(code, err, code_expected: str = "git_directory"):
    assert code == 10, err
    assert f"write-scopes/{code_expected} b-" in err, err


def _free(code, err):
    """No word and no clause tag: the base's own answer for the row."""
    assert code == 0, err
    assert "write-scopes/git_directory" not in err, err


def _no_clause(code, err):
    """The clause stays silent: whatever another check or rule answers, its
    code and its sentence are kept and no git_directory tag is added."""
    assert "write-scopes/git_directory" not in err, err


def _git(where: Path, *words: str) -> None:
    subprocess.run(["git", "-C", str(where), *words], check=True,
                   capture_output=True, text=True)


class _World:
    """The story world: the project and worktree of the fixture and the
    folder outside the project that holds the temp-region links."""

    def __init__(self, p, outside: Path):
        self.p = p
        self.root = Path(p.root)
        self.wt = Path(p.worktree)
        self.outside = outside


@pytest.fixture(scope="module")
def story_world(tmp_path_factory) -> _World:
    """A surveyed story project with the links the spellings need: a link
    inside the project root, one inside the story worktree, one in the temp
    region outside the project, and the deep link into the git directory a
    ``..`` behind it hides; and a scratch repository of the temp region."""
    p = rule_projects.story_project(tmp_path_factory.mktemp("door-story"))
    root, wt = Path(p.root), Path(p.worktree)
    (wt / "src").mkdir(exist_ok=True)
    outside = tmp_path_factory.mktemp("door-outside")
    os.symlink(".git", root / "lnk-in-root")
    os.symlink(str(root / ".git"), wt / "lnk-in-worktree")
    os.symlink(str(root / ".git"), outside / "lnk-outside")
    os.symlink(str(root / ".git" / "info"), wt / "lnk-deep")
    _git(outside, "init", "-q", "scratch-repo")
    return _World(p, outside)


@pytest.fixture(scope="module")
def hub_world(tmp_path_factory):
    """The hub with one member story worktree: the test-writer's own place."""
    from tests.unit.hub_project import make_hub
    from vsdd.state import worktrees as state_worktrees

    hub = Path(make_hub(tmp_path_factory.mktemp("door-hub")))
    member = hub / "repos" / "api"
    head = subprocess.run(["git", "-C", str(member), "rev-parse", "HEAD"],
                          capture_output=True, text=True, check=True).stdout.strip()
    member_wt = Path(state_worktrees.create_story(hub, "S-1.01", "story/S-1.01", head, repo="api"))
    return hub, member, member_wt


@pytest.fixture(scope="module")
def spike_world(tmp_path_factory):
    """A project whose named spike entry the agent a-one opened."""
    from tests.hooks.test_fix_spike_increment import named_entry_root

    root, _run_id, _entry = named_entry_root(tmp_path_factory.mktemp("door-spike"))
    root = Path(root)
    return root, root / ".worktrees" / "spike-spike-x"


# --- (R1) the main session and an agent with no type, by every tool ----------


@pytest.mark.parametrize("agent", [None, NO_TYPE], ids=["main", "no-type"])
def test_r1_main_and_no_type_are_refused_by_the_file_tools(story_world, agent):
    """Write and Edit of a file under the project's own git directory, under
    a story worktree's git directory, and of the worktree's own ``.git``
    entry, absolute and relative: refused with the clause's own code."""
    w = story_world
    targets = (
        str(w.root / ".git"),
        str(w.root / ".git" / "zz-probe"),
        str(w.wt / ".git"),
        str(w.wt / ".git" / "zz-probe"),
        f"{w.root}/.git/worktrees/{w.p.story}/zz-probe",
    )
    for target in targets:
        for name, build in FILE_FORMS:
            code, _out, err = _ask(w.root, w.wt, name, build(target), agent)
            _blocked(code, err)


@pytest.mark.parametrize("agent", [None, NO_TYPE], ids=["main", "no-type"])
def test_r1_main_and_no_type_are_refused_by_every_shell_form(story_world, agent):
    """Each of the thirteen shell forms the reader reads, on the project's
    own git directory, on a file below it (relative spelling from the
    project root) and on the worktree's own ``.git`` entry: refused."""
    w = story_world
    targets = (f"{w.root}/.git/zz-probe", ".git/zz-probe", f"{w.wt}/.git")
    for target in targets:
        for _name, build in SHELL_FORMS:
            code, _out, err = _ask(w.root, w.root, "Bash", build(target), agent)
            _blocked(code, err)


# --- (R2) the builders and the referees by a shell of their own ---------------


@pytest.mark.parametrize("agent", [
    "vsdd-factory:implementer",
    "vsdd-factory:test-writer",
    "vsdd-factory:code-reviewer",
])
def test_r2_typed_callers_shell_write_is_refused_where_it_passed_by_d4(story_world, agent):
    """A shell write a ``[paths]`` class does not name passes by D4 — the
    clause is consulted last and refuses it still, for every typed caller."""
    w = story_world
    targets = (f"{w.root}/.git/zz-probe", ".git/zz-probe", f"{w.wt}/.git")
    for target in targets:
        for _name, build in SHELL_FORMS:
            code, _out, err = _ask(w.root, w.wt, "Bash", build(target), agent)
            _blocked(code, err)


def test_r2_the_state_half_of_the_region_filter_refuses_the_story_writers_write(story_world):
    """The clause's region filter holds the state region too: the
    story-writer's Write of a file below a ``.git`` part in the state tree is
    answered write-scopes/git_directory, not only a project-region form."""
    w = story_world
    code, _out, err = _ask(
        w.root, w.wt, "Write",
        {"file_path": str(w.root / ".factory" / "stories" / ".git" / "zz-probe"),
         "content": "x\n"},
        "vsdd-factory:story-writer")
    _blocked(code, err)


# --- (R3) the hub: the catch-all source class and the member's entry ---------


def test_r3_the_members_story_worktrees_own_git_entry_is_refused(hub_world):
    """Under the catch-all source class a hub's init writes, the member
    story worktree's own ``.git`` entry is a source file the test-writer
    heard no word of: the clause refuses Write, Edit and the shell."""
    hub, member, member_wt = hub_world
    for name, build in FILE_FORMS:
        code, _out, err = _ask(hub, member_wt, name, build(str(member_wt / ".git")),
                               "vsdd-factory:test-writer", agent_id="hw-1")
        _blocked(code, err)
    code, _out, err = _ask(hub, member_wt, "Bash", {"command": "echo x > .git"},
                           "vsdd-factory:test-writer", agent_id="hw-1")
    _blocked(code, err)
    # the main session beside them: the member's own git directory
    code, _out, err = _ask(hub, hub, "Write", {"file_path": str(member / ".git" / "zz-probe"),
                                               "content": "x\n"})
    _blocked(code, err)
    code, _out, err = _ask(hub, hub, "Bash", {"command": "echo x > repos/api/.git/zz-probe"})
    _blocked(code, err)


# --- (R4) the spike runner with an open entry ---------------------------------


def test_r4_the_spike_runners_own_git_entry_is_refused(spike_world):
    """The spike runner, its named entry open, heard no word of its own
    worktree's ``.git`` entry: Write, Edit and the shell are refused."""
    root, wt = spike_world
    for name, build in FILE_FORMS:
        code, _out, err = _ask(root, wt, name, build(str(wt / ".git")),
                               SPIKE_AGENT, session=SPIKE_SESSION, agent_id=SPIKE_AGENT_ID)
        _blocked(code, err)
    for _name, build in SHELL_FORMS:
        code, _out, err = _ask(root, wt, "Bash", build(".git"),
                               SPIKE_AGENT, session=SPIKE_SESSION, agent_id=SPIKE_AGENT_ID)
        _blocked(code, err)


# --- (R5) the spellings -------------------------------------------------------


def test_r5_through_links_inside_the_project_and_the_worktree(story_world):
    """A link that names the git directory by another name: the form the
    link lands at holds the ``.git`` part below the root, and the clause
    refuses, however the spelling stands."""
    w = story_world
    for target in (str(w.root / "lnk-in-root" / "zz-probe"),
                   str(w.wt / "lnk-in-worktree" / "zz-probe")):
        code, _out, err = _ask(w.root, w.wt, "Write", {"file_path": target, "content": "x\n"})
        _blocked(code, err)


def test_r5_through_a_link_in_the_temp_region_into_the_git_directory(story_world):
    """A link standing outside the project, into the git directory: the
    landing form lies in the project and is refused."""
    w = story_world
    target = w.outside / "lnk-outside" / "zz-probe"
    code, _out, err = _ask(w.root, w.wt, "Write", {"file_path": str(target), "content": "x\n"})
    _blocked(code, err)


def test_r5_through_dotdot_from_the_worktree(story_world):
    """Relative and absolute spellings through ``..``: the lexical form and
    the resolved form both name the git directory."""
    w = story_world
    for target in (str(w.wt / ".." / ".." / ".git" / "zz-probe"),
                   "../../.git/zz-probe"):
        code, _out, err = _ask(w.root, w.wt, "Bash", {"command": f"echo x > {target}"})
        _blocked(code, err)


def test_r5_a_shell_word_whose_spelling_shows_no_git(story_world):
    """A shell word that runs through a link into the git directory and back
    with ``..`` shows ``.git`` in no lexical spelling: the physical form is
    asked for this check alone, and it refuses."""
    w = story_world
    code, _out, err = _ask(w.root, w.wt, "Bash",
                           {"command": f"echo x > '{w.wt}/lnk-deep/../zz-probe'"})
    _blocked(code, err)


def test_r5_an_entry_that_is_not_there_yet_and_a_case_variant(story_world):
    """The check reads names: a ``.git`` entry nothing has made yet and the
    case variant ``.GIT`` — no git directory on this disk — are refused as
    the standing one is."""
    w = story_world
    for target in (str(w.wt / "sub" / ".git"),
                   str(w.wt / "sub" / ".git" / "zz-probe"),
                   str(w.root / ".GIT" / "zz-probe")):
        code, _out, err = _ask(w.root, w.wt, "Write", {"file_path": target, "content": "x\n"})
        _blocked(code, err)


def test_r5_a_project_kept_under_a_folder_named_git_is_itself_writable(
        story_world, tmp_path):
    """The parts read are the parts below the project's resolved root: a
    project whose own place is a folder named ``.git`` keeps its files
    writable — the root's own part counts not (the first stand-in's error,
    the design's control H; the design's instrument lays the project under
    ``<temp root>/worlds/under-dotgit/.git/held-<tree>``). A file under the
    project's own ``.git`` folder is refused beside them."""
    from tests.hooks.runner_helpers import make_project

    root = make_project(tmp_path / ".git" / "held")
    code, _out, err = _ask(root, root, "Write", {"file_path": str(root / "notes.txt"),
                                                 "content": "x\n"})
    _free(code, err)
    code, _out, err = _ask(root, root, "Bash", {"command": "echo x > notes.txt"})
    _free(code, err)
    (root / ".git").mkdir(exist_ok=True)
    code, _out, err = _ask(root, root, "Write",
                           {"file_path": str(root / ".git" / "zz-probe"), "content": "x\n"})
    _blocked(code, err)
    code, _out, err = _ask(root, root, "Bash", {"command": "echo x > .git/zz-probe"})
    _blocked(code, err)


# --- (R6) what stands: the controls -------------------------------------------


def test_r6_git_sounding_names_but_no_git_part(story_world):
    """Names that only begin with .git, a file named ``git`` and one named
    ``x.git``: not a part named ``.git``, so the clause stays silent — the
    unclassed dotfiles are written by the main session as on the base, and
    a source-class name keeps the other rules' own code beside the clause's
    silence."""
    w = story_world
    for target in (".gitignore", ".gitattributes", ".github/zz-probe.yml"):
        code, _out, err = _ask(w.root, w.wt, "Write", {"file_path": str(w.wt / target),
                                                       "content": "x\n"})
        _free(code, err)
    for target in ("src/.gitkeep", "src/git", "src/x.git"):
        code, _out, err = _ask(w.root, w.wt, "Write", {"file_path": str(w.wt / target),
                                                       "content": "x\n"})
        _no_clause(code, err)
    for command, free in (("echo build/ >> .gitignore", True),
                          ("echo '*.rs text' > .gitattributes", True),
                          ("touch src/.gitkeep", False),
                          ("echo x > src/git", False),
                          ("echo x > src/x.git", False)):
        code, _out, err = _ask(w.root, w.root, "Bash", {"command": command})
        if free:
            _free(code, err)
        else:
            _no_clause(code, err)


def test_r6_git_commands_and_the_tool_are_not_measured(story_world):
    """What git itself changes is asked of git: the git commands, the vsdd
    tool and a cat of a file of the git directory keep the base's answers —
    no clause tag on any of them, and the reads and the status the base
    answers no word for stay answered."""
    w = story_world
    commands = ("git status", "git add -A", "git commit -m 'a change'",
                "git log --oneline -1", "git diff HEAD", "git stash",
                "git config user.name scratch", "git worktree list", "git branch -a",
                "git checkout -- src/lib.rs", "git restore src/lib.rs", "vsdd status")
    for command in commands:
        code, _out, err = _ask(w.root, w.wt, "Bash", {"command": command})
        _no_clause(code, err)
    for command in ("git status", "vsdd status"):
        code, _out, err = _ask(w.root, w.wt, "Bash", {"command": command})
        _free(code, err)
    code, _out, err = _ask(w.root, w.root, "Bash", {"command": f"cat {w.root}/.git/HEAD"})
    _no_clause(code, err)


def test_r6_the_temp_region_and_a_scratch_repository_there(story_world):
    """A form in the temp region is not the clause's: a file of the temp
    region and a scratch repository's own git directory there are written
    as on the base."""
    w = story_world
    code, _out, err = _ask(w.root, w.wt, "Write",
                           {"file_path": str(w.outside / "zz-probe"), "content": "x\n"})
    _free(code, err)
    code, _out, err = _ask(w.root, w.wt, "Write",
                           {"file_path": str(w.outside / "scratch-repo" / ".git" / "zz-probe"),
                            "content": "x\n"})
    _free(code, err)


def test_r6_a_read_of_the_git_directory_passes(story_world):
    """The walls are write walls: the Read tool of a file of the git
    directory keeps the base's answer."""
    w = story_world
    code, _out, err = _ask(w.root, w.wt, "Read", {"file_path": str(w.root / ".git" / "HEAD")})
    _free(code, err)


# --- (R7) consulted last per call, not per target ------------------------------


def test_r7_a_call_another_check_refuses_keeps_that_checks_code(story_world):
    """A shell call whose first target lies under a git directory and whose
    later target another check refuses keeps the other check's code and its
    remedy (ruling GD1): the clause's block is held back while every target
    of the call runs the ordered checks, and no git_directory tag is added."""
    w = story_world
    # The main session, from the root: the state half's own check answers the
    # later target.
    code, _out, err = _ask(
        w.root, w.root, "Bash",
        {"command": "echo x > .git/zz-a; echo y > .factory/zz-b"})
    _blocked(code, err, code_expected="shell_state_write")
    _no_clause(code, err)
    # A typed referee, from its story worktree: the later target's class wall
    # answers.
    code, _out, err = _ask(
        w.root, w.wt, "Bash",
        {"command": "echo x > .git; echo y > src/lib.rs"},
        "vsdd-factory:code-reviewer")
    _blocked(code, err, code_expected="class_not_granted")
    _no_clause(code, err)


# --- (R8) two lines of the clause no row held: the report's tests-only repair --


@pytest.mark.parametrize("agent", [None, NO_TYPE])
def test_r8_a_later_target_that_passes_does_not_lift_the_block(story_world, agent):
    """A shell call whose first target lies under the project's git directory
    and whose later target passes every check is refused with the clause's
    code: the block held back for the first target outlives a later target
    that answers nothing, so the last target of a call does not decide."""
    w = story_world
    code, _out, err = _ask(w.root, w.root, "Bash",
                           {"command": "echo x > .git/zz-a; echo y > notes.txt"}, agent)
    _blocked(code, err)
    # The control: the later target alone keeps the base's answer.
    code, _out, err = _ask(w.root, w.root, "Bash", {"command": "echo y > notes.txt"}, agent)
    _free(code, err)


@pytest.mark.parametrize("agent", [None, NO_TYPE])
def test_r8_a_project_entered_through_a_link_is_refused(story_world, tmp_path, agent):
    """The call's cwd reaches the project through a link that stands outside
    it and points at its root: a shell write under the git directory, spelled
    relative to that cwd, through the link and by the real path, is refused
    with the clause's code, because the root the clause measures below is the
    resolved one; the control beside it keeps the base's answer."""
    w = story_world
    link = tmp_path / "door-root-link"
    os.symlink(str(w.root), link)
    for target in (".git/zz-probe", f"{link}/.git/zz-probe", f"{w.root}/.git/zz-probe"):
        code, _out, err = _ask(w.root, link, "Bash", {"command": f"echo x > {target}"}, agent)
        _blocked(code, err)
    code, _out, err = _ask(w.root, link, "Bash", {"command": "echo x > notes.txt"}, agent)
    _free(code, err)


# --- (R9) every tool and every form the clause reads: the repair's second form --


def _hooks_linked_out(tmp_path) -> Path:
    """A project whose ``.git/hooks`` is a link to ``../githooks``, a folder
    of the project: a write spelled through the git directory lands outside it."""
    root = helpers.make_project(tmp_path / "hooks-linked")
    hooks = root / ".git" / "hooks"
    hooks.parent.mkdir(exist_ok=True)  # the clause reads names: no repository is needed
    if hooks.is_dir():
        os.rename(hooks, root / "githooks")
    else:
        (root / "githooks").mkdir()
    os.symlink("../githooks", hooks)
    return root


@pytest.mark.parametrize("agent", [None, NO_TYPE])
@pytest.mark.parametrize("tool", ["Write", "Bash"])
def test_r9_a_spelling_through_the_git_directory_is_refused_wherever_it_lands(
        tmp_path, tool, agent):
    """The spelling ``.git/hooks/pre-commit`` holds the part and the place it
    resolves to (``githooks/pre-commit``) does not: the Write tool and the
    shell are refused with the clause's code all the same, because every form
    of a target is read as it is spelled and the last or the resolved one does
    not decide alone; the landing place spelled directly keeps no word."""
    root = _hooks_linked_out(tmp_path)
    if tool == "Write":
        through = {"file_path": str(root / ".git" / "hooks" / "pre-commit"), "content": "x\n"}
        direct = {"file_path": str(root / "githooks" / "pre-commit"), "content": "x\n"}
    else:
        through = {"command": "echo x > .git/hooks/pre-commit"}
        direct = {"command": "echo x > githooks/pre-commit"}
    code, _out, err = _ask(root, root, tool, through, agent)
    _blocked(code, err)
    code, _out, err = _ask(root, root, tool, direct, agent)
    _free(code, err)


_R9_FORMS = (
    ("multiedit-below-the-git-directory", "MultiEdit", lambda w: {
        "file_path": str(w.root / ".git" / "zz-probe"),
        "edits": [{"old_string": "a", "new_string": "b"}]}),
    ("notebookedit-below-the-git-directory", "NotebookEdit", lambda w: {
        "notebook_path": str(w.root / ".git" / "zz-probe"), "new_source": "x", "cell_id": "c1"}),
    ("shell-through-a-link-in-the-project", "Bash", lambda w: {
        "command": "echo x > lnk-in-root/zz-probe"}),
    ("write-through-a-link-and-dotdot", "Write", lambda w: {
        "file_path": f"{w.wt}/lnk-deep/../zz-probe", "content": "x\n"}),
)


@pytest.mark.parametrize("agent", [None, NO_TYPE])
@pytest.mark.parametrize("tool, make", [f[1:] for f in _R9_FORMS], ids=[f[0] for f in _R9_FORMS])
def test_r9_each_file_tool_and_each_form_of_a_target_is_asked(story_world, tool, make, agent):
    """On the story world, from the root: the MultiEdit and NotebookEdit tools
    onto a file below the project's git directory, a shell write through a
    link of the project that points into it (only the resolved form holds the
    part), and a Write whose raw spelling climbs with ``..`` behind a link
    into it (only the physical form of the raw spelling holds the part) are
    each refused with the clause's code."""
    w = story_world
    code, _out, err = _ask(w.root, w.root, tool, make(w), agent)
    _blocked(code, err)


@pytest.mark.parametrize("agent", [None, NO_TYPE])
def test_r9_another_projects_git_directory_is_refused_from_this_session(
        story_world, tmp_path, agent):
    """The session's root and cwd are the story project; the Write's target
    lies below the git directory of another factory project: it is refused
    with the clause's code, because the root the clause measures below is the
    project that governs the target and not the session's."""
    w = story_world
    other = helpers.make_project(tmp_path / "other-project")
    code, _out, err = _ask(w.root, w.root, "Write",
                           {"file_path": str(other / ".git" / "zz-probe"), "content": "x\n"}, agent)
    _blocked(code, err)


@pytest.mark.parametrize("agent", [None, NO_TYPE])
def test_r9_a_dotdot_behind_a_link_out_of_the_git_directory_is_refused(tmp_path, agent):
    """``.git/hooks/../zz-probe`` where ``.git/hooks`` is a link out of the
    git directory: the lexical form lies below the git directory and the
    physical form does not. The shell's write is refused with the clause's
    code: the physical form of a ``..`` word is read beside the lexical forms
    and never in their place."""
    root = _hooks_linked_out(tmp_path)
    code, _out, err = _ask(root, root, "Bash", {"command": "echo x > .git/hooks/../zz-probe"}, agent)
    _blocked(code, err)


def _roster() -> list[str]:
    """The agents the plugin ships, read from its own folder, so an agent
    added later is asked too."""
    return sorted(p.stem for p in (helpers.PLUGIN / "agents").glob("*.md"))


#: The one agent whose own row refuses a shell write at a project's root
#: before the clause is asked (no spike entry is open in the story world).
_REFUSED_BEFORE_THE_CLAUSE = ("spike-runner",)


@pytest.mark.parametrize("name", _roster())
def test_r9_every_agent_of_the_roster_is_refused_by_the_shell(story_world, name):
    """Each agent the plugin ships, from the root of the story project: the
    shell's ``echo x > .git/zz-probe`` is refused, and the refusal carries the
    clause's code beside whatever else refuses it — for all but the agent
    whose own row answers before the clause is asked. No agent's row lets it
    through."""
    w = story_world
    code, _out, err = _ask(w.root, w.root, "Bash", {"command": "echo x > .git/zz-probe"},
                           f"vsdd-factory:{name}")
    assert code == 10, err
    if name not in _REFUSED_BEFORE_THE_CLAUSE:
        assert "write-scopes/git_directory b-" in err, err


#: The builders whose own class reaches a folder of the story worktree: there
#: no other check of the write walls refuses, and the clause is what answers.
_R9_OWN_CLASS = (
    ("test-writer", "src/fa2/.git"),
    ("test-writer", "tests/fb2/.git"),
    ("verifier", "tests/fb2/.git"),
    ("implementer", "src/fa2/.git"),
)


@pytest.mark.parametrize("tool", ["Write", "Bash"])
@pytest.mark.parametrize("name, entry", _R9_OWN_CLASS)
def test_r9_a_builder_in_its_own_class_is_refused_by_the_clause(story_world, name, entry, tool):
    """A ``.git`` entry in a classed folder of the story worktree, written by
    the builder whose class reaches that folder, from the worktree: the Write
    tool and the shell are refused and the refusal carries the clause's code."""
    w = story_world
    target = str(w.wt / entry)
    tool_input = ({"file_path": target, "content": "x\n"} if tool == "Write"
                  else {"command": f"echo x > {target}"})
    code, _out, err = _ask(w.root, w.wt, tool, tool_input, f"vsdd-factory:{name}")
    _blocked(code, err)


# --- (R10) the shapes, the settings and the classes: the repair's third form ----
#
# THE RIDER ON THE ROSTER ROW (test_r9_every_agent_of_the_roster_is_refused_by_the_shell):
# an agent named in _REFUSED_BEFORE_THE_CLAUSE is held there to the exit code
# alone and not to the clause's code. The one agent named, the spike runner,
# is held to the clause by R4 alone
# (test_r4_the_spike_runners_own_git_entry_is_refused), and only inside its
# own worktree.


@pytest.mark.parametrize("agent", [None, NO_TYPE])
@pytest.mark.parametrize("tool", ["Write", "Bash"])
def test_r10_a_link_out_of_the_project_and_back_into_the_git_directory_is_refused(
        tmp_path, tool, agent):
    """``<root>/L1`` is a link to a folder of the temp region and that
    folder's ``L2`` a link back to ``<root>/.git/info``: the spelling
    ``L1/L2/../zz-probe`` lands in the project's git directory. The Write tool
    and the shell are refused with the clause's code: a form of the target
    that lies outside the project does not end the reading of its forms."""
    root = helpers.make_project(tmp_path / "out-and-back")
    (root / ".git" / "info").mkdir(parents=True, exist_ok=True)
    outer = tmp_path / "outer"
    outer.mkdir()
    os.symlink(str(outer), root / "L1")
    os.symlink(str(root / ".git" / "info"), outer / "L2")
    tool_input = ({"file_path": f"{root}/L1/L2/../zz-probe", "content": "x\n"} if tool == "Write"
                  else {"command": "echo x > L1/L2/../zz-probe"})
    code, _out, err = _ask(root, root, tool, tool_input, agent)
    _blocked(code, err)


@pytest.mark.parametrize("agent", [NO_TYPE, "vsdd-factory:implementer"])
def test_r10_the_physical_form_of_a_shell_word_binds_other_callers_than_the_main_session(
        story_world, agent):
    """R5's shell word, ``'<wt>/lnk-deep/../zz-probe'``, asked from the story
    worktree by a caller of no type and by the implementer: refused with the
    clause's code, as R5 holds it for the main session."""
    w = story_world
    code, _out, err = _ask(w.root, w.wt, "Bash",
                           {"command": f"echo x > '{w.wt}/lnk-deep/../zz-probe'"}, agent)
    _blocked(code, err)


@pytest.mark.parametrize("agent", [None, NO_TYPE])
@pytest.mark.parametrize("tool", ["Write", "Edit", "Bash"])
def test_r10_the_main_sessions_wall_switched_off_does_not_open_the_git_directory(
        tmp_path, tool, agent):
    """A project whose ``[hooks] main_session_wall`` is false: the Write
    tool, the Edit tool and the shell onto ``.git/zz-probe`` are refused with
    the clause's code, for the main session and for a caller of no type: the
    setting is no relax key of the clause."""
    from tests.unit._repo import set_keys

    root = helpers.make_project(tmp_path / "wall-off")
    set_keys(root, "hooks", main_session_wall=False)
    target = str(root / ".git" / "zz-probe")
    tool_input = {"Write": {"file_path": target, "content": "x\n"},
                  "Edit": {"file_path": target, "old_string": "a", "new_string": "b"},
                  "Bash": {"command": "echo x > .git/zz-probe"}}[tool]
    code, _out, err = _ask(root, root, tool, tool_input, agent)
    _blocked(code, err)


@pytest.fixture(scope="module")
def classed_world(tmp_path_factory) -> _World:
    """The story world with every ``[paths]`` class set, so that each
    builder's own classes reach folders of the story worktree."""
    from tests.unit._repo import set_keys

    p = rule_projects.story_project(tmp_path_factory.mktemp("door-classed"))
    set_keys(Path(p.root), "paths", source=["src/**"], tests=["tests/**", "src/**/tests.rs"],
             docs=["docs/**"], ci=[".github/workflows/**"], repo_config=["config/**"],
             manifests=["manifests/**"], harness=["harness/**"])
    return _World(p, tmp_path_factory.mktemp("door-classed-outside"))


#: Each builder with each class of its own that reaches a folder of the story
#: worktree (the write grants of policy/walls.toml), and a folder of that class.
_R10_OWN_CLASSES = (
    ("devops", ".github/workflows"), ("devops", "config"), ("devops", "manifests"),
    ("technical-writer", "docs"),
    ("verifier", "harness"), ("verifier", "tests/fb2"),
    ("test-writer", "tests/fb2"), ("test-writer", "manifests"), ("test-writer", "src/fa2"),
    ("implementer", "manifests"), ("implementer", "src/fa2"),
)


@pytest.mark.parametrize("tool", ["Write", "Bash"])
@pytest.mark.parametrize("name, folder", _R10_OWN_CLASSES)
def test_r10_every_builder_in_each_class_of_its_own_is_refused_by_the_clause(
        classed_world, name, folder, tool):
    """With every ``[paths]`` class set: a ``.git`` entry in a folder that a
    builder's own class reaches, written by that builder from the story
    worktree with the Write tool and with the shell, is refused and the
    refusal carries the clause's code."""
    w = classed_world
    target = str(w.wt / folder / ".git")
    tool_input = ({"file_path": target, "content": "x\n"} if tool == "Write"
                  else {"command": f"echo x > {target}"})
    code, _out, err = _ask(w.root, w.wt, tool, tool_input, f"vsdd-factory:{name}")
    _blocked(code, err)


@pytest.mark.parametrize("agent", [None, NO_TYPE, "vsdd-factory:technical-writer"])
def test_r10_a_folder_no_class_names_is_refused_by_the_shell(story_world, agent):
    """The story world's ``[paths]`` names no class for ``docs``: the shell's
    write onto a ``.git`` entry there, from the story worktree, is refused with
    the clause's code — an unset class opens nothing."""
    w = story_world
    code, _out, err = _ask(w.root, w.wt, "Bash", {"command": f"echo x > {w.wt}/docs/.git"}, agent)
    _blocked(code, err)


@pytest.mark.parametrize("agent", [None, NO_TYPE])
@pytest.mark.parametrize("tool", ["Write", "Bash"])
def test_r10_a_git_directory_that_is_itself_a_link_is_refused(tmp_path, tool, agent):
    """``.git`` is a link to ``gitstore``, a folder of the project: the
    spelling ``.git/zz-probe`` holds the part and the place it resolves to
    does not. The Write tool and the shell are refused with the clause's
    code; ``gitstore/zz-probe`` spelled directly keeps no word."""
    root = helpers.make_project(tmp_path / "git-linked")
    (root / "gitstore").mkdir()
    os.symlink("gitstore", root / ".git")
    if tool == "Write":
        through = {"file_path": str(root / ".git" / "zz-probe"), "content": "x\n"}
        direct = {"file_path": str(root / "gitstore" / "zz-probe"), "content": "x\n"}
    else:
        through = {"command": "echo x > .git/zz-probe"}
        direct = {"command": "echo x > gitstore/zz-probe"}
    code, _out, err = _ask(root, root, tool, through, agent)
    _blocked(code, err)
    code, _out, err = _ask(root, root, tool, direct, agent)
    _free(code, err)


#: The state half, writer by writer: each caller whose grant names a class of
#: the state directory (policy/walls.toml), with a ``.git`` entry in that
#: class's folder, and with a path that holds the part in a place the artifact
#: table leaves free. ``None`` is the main session.
_R10_STATE_WRITERS = (
    ("product-owner", ".factory/specs/product/.git"),
    ("product-owner", ".factory/holdout/.git"),
    ("product-owner", ".factory/specs/product/contracts/.git/BC-001.md"),
    ("architect", ".factory/specs/architecture/.git"),
    ("ux-designer", ".factory/specs/ux/.git"),
    ("ux-designer", ".factory/specs/ux/design-system/.git/config"),
    ("story-writer", ".factory/stories/.git"),
    ("codebase-analyzer", ".factory/analysis/.git"),
    ("codebase-analyzer", ".factory/analysis/.git/notes.md"),
    ("researcher", ".factory/research/.git"),
    ("demo-recorder", ".factory/demo/.git"),
    ("demo-recorder", ".factory/demo/c1/.git/AC-1.txt"),
    ("adversary", ".factory/reviews/.git"),
    ("code-reviewer", ".factory/reviews/.git"),
    ("security-reviewer", ".factory/reviews/.git"),
    ("security-reviewer", ".factory/analysis/.git"),
    ("ui-reviewer", ".factory/reviews/.git"),
    (None, ".factory/deferred/.git"),
)


@pytest.mark.parametrize("tool", ["Write", "MultiEdit"])
@pytest.mark.parametrize("name, path", _R10_STATE_WRITERS)
def test_r10_every_state_writer_in_each_class_of_its_own_is_refused_by_the_clause(
        story_world, name, path, tool):
    """The state half for every writer: a path below the state directory that
    lies in a class the caller's grant names and holds a part named ``.git``,
    from the project's root, by the Write tool and by MultiEdit, is refused
    and the refusal carries the clause's code."""
    w = story_world
    target = str(w.root / path)
    tool_input = ({"file_path": target, "content": "x\n"} if tool == "Write"
                  else {"file_path": target, "edits": [{"old_string": "a", "new_string": "b"}]})
    code, _out, err = _ask(w.root, w.root, tool, tool_input,
                           None if name is None else f"vsdd-factory:{name}")
    _blocked(code, err)


# --- (R11) the read walls' exclude remedy names a person's step ----------------
#
# Round co-final-product-296-C1-4, under rulings GD3 and GD8: no line the
# product prints may name a step the product then refuses. The read walls'
# ancestor_search remedy pointed the caller at a write of the project's own
# .git/info/exclude — the write the git-directory clause above refuses to
# every caller; the remedy asks the person instead, in a terminal of their
# own, beside the narrowing the caller itself may still do.


@pytest.mark.parametrize("agent", [None, NO_TYPE, "vsdd-factory:implementer"],
                         ids=["main", "no-type", "typed"])
def test_r11_the_exclude_remedy_asks_the_person(tmp_path, agent):
    """In a world whose .git/info/exclude lacks the ``.factory/`` line, a
    Grep from the root is refused read-walls/ancestor_search and its remedy
    holds no step the write walls refuse: the path the remedy names, the
    project's own .git/info/exclude, is asked for a Write, an Edit and a
    shell append and every one is refused — the clause's own code where the
    clause answers, another check's where it is consulted last — while the
    remedy's words ask the person, in a terminal of their own."""
    root = helpers.make_project(tmp_path / "remedy-person")
    exclude = root / ".git" / "info" / "exclude"
    exclude.parent.mkdir(parents=True, exist_ok=True)
    exclude.write_text(".worktrees/\n.claude/worktrees/\n", encoding="utf-8")
    code, _out, err = _ask(root, root, "Grep", {"pattern": "x", "path": str(root)}, agent)
    assert code == 10, err
    assert "read-walls/ancestor_search" in err, err
    assert ("Ask the person to add the line .factory/ to .git/info/exclude "
            "in a terminal of their own") in err, err
    target = str(exclude)
    for tool, tool_input in (
        ("Write", {"file_path": target, "content": "x\n"}),
        ("Edit", {"file_path": target, "old_string": "a", "new_string": "b"}),
    ):
        code, _out, werr = _ask(root, root, tool, tool_input, agent)
        assert code == 10, werr
        if agent is None or agent == NO_TYPE:
            _blocked(code, werr)
        else:
            # the clause is consulted last: a builder's file-tool write keeps
            # the answer another check of the write scopes gave first —
            # refused all the same (GD1's law, the write-scopes rule's own tag)
            assert "write-scopes/" in werr, werr
    code, _out, werr = _ask(root, root, "Bash", {"command": f"echo x >> {target}"}, agent)
    _blocked(code, werr)


# --- (R12) the four worlds: where the working folder stands, the mode the -----
# --- call carries, every tool of a typed writer, and the look-alike names -----
#
# ORCH-1729, a round of tests alone on the base cea7de868 (measured
# 2026-12-08): the product refuses every forbidden cell built and leaves every
# control free; what the rows before this one do not hold is held here, with
# seven break rows of git_directory_door_breaks.json (GD30 the working
# folder, GD31 and GD32 the permission mode, GD33 the typed writers'
# NotebookEdit, GD34 the look-alike names, GD35 and GD36 the typed writers'
# MultiEdit and Edit), each red first by this file's own assertion.


def _callers() -> list:
    """The main session, a caller of no type and every agent the plugin
    ships: the twenty-two callers the reviewer's look played."""
    return [None, NO_TYPE, *(f"vsdd-factory:{name}" for name in _roster())]


#: The callers whose own wall answers a shell write aimed at ANOTHER factory
#: project's git directory before the clause is asked, measured on the base
#: cea7de868: the tool-only gate of five rows and the spike runner's bounds.
#: The clause stays silent for every one of them all the same (the pinned
#: control below).
_OWN_WALL_FIRST = frozenset({
    "vsdd-factory:architect", "vsdd-factory:clerk", "vsdd-factory:product-owner",
    "vsdd-factory:story-writer", "vsdd-factory:ux-designer", "vsdd-factory:spike-runner",
})

#: The permission modes the hook input carries: the six values the
#: platform's hook reference lists for the common input field
#: ``permission_mode`` (code.claude.com/docs/en/hooks, read 2026-12-08:
#: default, plan, acceptEdits, auto, dontAsk, bypassPermissions; the mode
#: labelled Manual arrives as ``default``), which are the six the reviewer's
#: look played. A call that carries no mode at all is played by no row of
#: this file. The pair the plugin's own code names is hooks/emit.py's
#: ``(auto, bypassPermissions)``, asked for another question.
_MODES = ("default", "acceptEdits", "plan", "auto", "bypassPermissions", "dontAsk")

#: The five builders of R10's own-classes table, with the classed folder of
#: theirs each one's ``.git`` cell stands in.
_R12_OWN_FOLDER = {
    "devops": ".github/workflows", "technical-writer": "docs", "verifier": "harness",
    "test-writer": "src/fa2", "implementer": "src/fa2",
}


@pytest.fixture()
def no_project(tmp_path):
    """A working folder that lies in no project: no factory project stands
    beside it, and none above it in the temp region."""
    folder = tmp_path / "no-project"
    folder.mkdir()
    return folder


@pytest.mark.parametrize("agent", _callers(), ids=lambda a: a or "main")
def test_r12_a_working_folder_in_no_project_is_refused(story_world, no_project, agent):
    """From a working folder outside every project, the shell's write by an
    absolute path onto the project's own git directory and onto the story
    worktree's own ``.git`` entry, and the file tools' writes of the same
    targets, are refused for every caller: a Bash call's governing project
    falls back to the session's project, so the clause is asked from a working
    folder that stands outside it (break GD30, which asks the shell's clause
    only where the resolved working folder lies inside the governing project,
    opens these cells). Measured on the base cea7de868: every Bash cell but
    the spike runner's carries the clause's tag — its own row answers first,
    as in R9's roster row — and every typed writer's file-tool write keeps the
    answer another check of the write scopes gave first."""
    w = story_world
    targets = (f"{w.root}/.git/zz-probe", f"{w.wt}/.git")
    stem = agent.rpartition(":")[2] if agent else ""
    for target in targets:
        code, _out, err = _ask(w.root, no_project, "Bash", {"command": f"echo x > {target}"}, agent)
        assert code == 10, err
        if stem not in _REFUSED_BEFORE_THE_CLAUSE:
            _blocked(code, err)
        else:
            assert "write-scopes/" in err, err
        code, _out, err = _ask(w.root, no_project, "Write", {"file_path": target, "content": "x\n"}, agent)
        assert code == 10, err
        if agent is None or agent == NO_TYPE:
            _blocked(code, err)
        else:
            assert "write-scopes/" in err, err


@pytest.mark.parametrize("agent", _callers(), ids=lambda a: a or "main")
def test_r12_a_shell_write_onto_another_projects_git_directory_is_pinned_free(
        story_world, tmp_path, agent):
    """The cell the page keeps, pinned as the base answers it (row 116's
    term (2), the page's class of a git directory outside the project): a
    shell write from a working folder inside this factory project onto
    ANOTHER factory project's git directory carries no clause word — for the
    main session, a caller of no type and every agent but the six whose own
    walls answer first with their own codes (the tool-only gate of five: the
    architect, the clerk, the product owner, the story writer and the ux
    designer; and the spike runner's bounds). The clause stays silent in
    every case. Measured 16 free and 6 refused by their own walls, of 22
    callers, on d70bddbc, 2026-12-08."""
    w = story_world
    other = helpers.make_project(tmp_path / "pinned-other")
    code, _out, err = _ask(w.root, w.wt, "Bash",
                           {"command": f"echo x > {other}/.git/zz-probe"}, agent)
    if agent in _OWN_WALL_FIRST:
        assert code == 10, err
        _no_clause(code, err)
    else:
        _free(code, err)


@pytest.mark.parametrize("mode", _MODES)
@pytest.mark.parametrize("agent", [None, NO_TYPE, *_R12_OWN_FOLDER],
                         ids=["main", "no-type", *_R12_OWN_FOLDER])
def test_r12_every_permission_mode_the_call_carries_is_asked(classed_world, agent, mode):
    """Every permission mode the call carries: the Write tool and the shell
    onto a ``.git`` entry are refused with the clause's code for the main
    session, for a caller of no type and for each builder in a class of its
    own (the classed world of R10) — no mode is a relax key of the clause,
    and none is the only mode it is asked in (breaks GD31, which skips the
    clause in auto and bypassPermissions, and GD32, which keeps it in the
    default mode alone)."""
    w = classed_world
    if agent in _R12_OWN_FOLDER:
        target = f"{w.wt}/{_R12_OWN_FOLDER[agent]}/.git"
        caller = f"vsdd-factory:{agent}"
    else:
        target = f"{w.root}/.git/zz-probe"
        caller = agent
    code, _out, err = _ask(w.root, w.wt, "Write", {"file_path": target, "content": "x\n"},
                           caller, mode=mode)
    _blocked(code, err)
    code, _out, err = _ask(w.root, w.wt, "Bash", {"command": f"echo x > {target}"}, caller, mode=mode)
    _blocked(code, err)


#: NotebookEdit of a ``.git`` entry for every typed writer in its own
#: classes: each product class ``[paths]`` sets and each class of its own
#: (the classed world, the folder the entry stands in), and each state class
#: the writer's grant names (the story world, the state path that holds the
#: part).
_R12_NOTEBOOK = (*(("product", name, folder) for name, folder in _R10_OWN_CLASSES),
                 *(("state", name, path) for name, path in _R10_STATE_WRITERS if name is not None))


@pytest.mark.parametrize("kind, name, where", _R12_NOTEBOOK)
def test_r12_notebookedit_of_every_typed_writer_in_its_own_classes(
        story_world, classed_world, kind, name, where):
    """Every typed writer's NotebookEdit of a ``.git`` entry in a product
    class or a state class of its own is refused with the clause's code, as
    the Write tool, MultiEdit and the shell are in R10's rows (break GD33,
    which lets a typed writer's NotebookEdit through the clause, opens these
    cells)."""
    w = classed_world if kind == "product" else story_world
    target = str(w.wt / f"{where}/.git") if kind == "product" else str(w.root / where)
    code, _out, err = _ask(w.root, w.wt, "NotebookEdit",
                           {"notebook_path": target, "new_source": "x", "cell_id": "c1"},
                           f"vsdd-factory:{name}")
    _blocked(code, err)


#: Edit and MultiEdit beside the NotebookEdit row: each builder by both tools
#: in each class of its own (the classed world), each state writer by Edit in
#: a state class its grant names — the state MultiEdit is R10's state row's.
#: The state writers' shell cell is not built, and no row of this file asks
#: it: their shell write onto a state path is refused by earlier checks —
#: write-scopes/shell_state_write and bash-destructive/sot_clobber_redirect
#: in every one of the seventeen cells, and gate-guard/tool_only beside them
#: for the product owner, the architect, the ux designer and the story writer
#: (measured through the real hook runner on 22f2f4084, 2026-12-08: code 10
#: in every cell, the clause's tag in none) — so the clause's tag cannot be
#: asserted there.
_R12_EDIT = (*(("product", name, folder, tool)
               for name, folder in _R10_OWN_CLASSES for tool in ("Edit", "MultiEdit")),
             *(("state", name, path, "Edit") for name, path in _R10_STATE_WRITERS
               if name is not None))


@pytest.mark.parametrize("kind, name, where, tool", _R12_EDIT)
def test_r12_edit_and_multiedit_of_every_typed_writer_in_its_own_classes(
        story_world, classed_world, kind, name, where, tool):
    """Every typed writer's Edit and MultiEdit of a ``.git`` entry in a
    product class of its own, and its Edit in a state class its grant names
    (the story world, from the project's root, as R10's state row), is
    refused with the clause's code, as the Write tool, MultiEdit and the
    shell are in R10's rows and the NotebookEdit is in the row beside this
    one (breaks GD35, which lets a typed writer's MultiEdit through the
    clause where every form of the target lies in the project region, and
    GD36, which does the same for its Edit where a form lies in the state
    region, open these cells). Measured on 22f2f4084, 2026-12-08, the door
    file whole: the row fails under GD35 at the eleven MultiEdit cells of the
    five builders (ten by the exit code; the implementer's ``src/fa2`` cell
    by the clause's tag, the tests-first rule refusing there) and under GD36
    at the seventeen Edit cells of the eleven state writers (each by the
    clause's tag, the artifacts rule still refusing), and the unbroken
    product refuses every cell with the clause's code."""
    w = classed_world if kind == "product" else story_world
    cwd = w.wt if kind == "product" else w.root
    target = str(w.wt / f"{where}/.git") if kind == "product" else str(w.root / where)
    tool_input = ({"file_path": target, "old_string": "a", "new_string": "b"}
                  if tool == "Edit"
                  else {"file_path": target, "edits": [{"old_string": "a", "new_string": "b"}]})
    code, _out, err = _ask(w.root, cwd, tool, tool_input, f"vsdd-factory:{name}")
    _blocked(code, err)


@pytest.mark.parametrize("tool", ["Write", "Bash"])
@pytest.mark.parametrize("name", (".git.", ".git ", ".git~"))
@pytest.mark.parametrize("agent", [None, NO_TYPE], ids=["main", "no-type"])
def test_r12_a_name_that_only_resembles_git_once_normalised_stays_free(story_world, name, tool, agent):
    """The controls by name: a path part that only resembles ``.git`` once a
    trailing dot or blank is stripped stays free and carries no clause tag —
    the comparison reads the part as spelled, case-folded (break GD34, which
    strips dots and blanks before the comparison, turns the ``.git.`` and the
    trailing-blank cells red: a control moves there)."""
    w = story_world
    target = f"{w.wt}/{name}"
    if tool == "Write":
        code, _out, err = _ask(w.root, w.wt, "Write", {"file_path": target, "content": "x\n"}, agent)
    else:
        code, _out, err = _ask(w.root, w.wt, "Bash", {"command": f"echo x > '{target}'"}, agent)
    _free(code, err)
