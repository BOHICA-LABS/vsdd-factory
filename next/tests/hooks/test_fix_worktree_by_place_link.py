"""A project under a linked temporary folder answers by its place (ORCH-766,
the round fix-worktree-by-place-r2).

On every macOS machine the temporary folder is reached through a link
(``/var`` against ``/private/var``): the selftest's case project is made BY
HAND under the folder ``tempfile`` spells, and the pointer of its story
worktree carries that spelling, while a caller's path may spell the place
resolved. ``vsdd.project.detect`` asked the place of the path and of the root
AS SPELLED: the two spellings parted, no worktree was named, and — the branch
being read only at a real linked worktree since the unit
fix-worktree-by-place — the shipped selftest's story case answered
``write-scopes/story_only`` instead of ``tests-first/no_red_evidence``; seven
tests of the landing read red by the link (``test_doctor_cli.py`` three,
``test_no_configuration_anywhere_keeps_the_exit_at_zero``,
``test_all_needs_ok_on_a_ready_project``, ``test_shipped_cases``,
``test_uncovered``). The repair asks the question of the place once more with
both sides resolved, in ``detect`` alone.

Every world here is built under a temp folder REACHED THROUGH A LINK the test
makes itself (a real folder and a link under pytest's resolved ``tmp_path``);
the linked spelling and the resolved spelling are both asked of every cell.
The red cells, measured on the joined base b8ec953c, 2026-12-05, before the
product changed: the shipped ``tests-first`` case through the real launcher
with ``tempfile``'s folder under the link (answered
``write-scopes/story_only``), the hand-made worktree asked resolved, and the
real detached worktree asked through the link (``git`` writes the pointers
resolved, so through the link the place as spelled named nothing). With a
plain temp folder nothing of this moves: the guard of the third kind is the
same cells without the link. No pointer is written outside the test's own
temp folder; a test never starts the real claude (the runner is in process,
the launcher cell runs the shipped ``launch.sh`` with a scratch ``HOME``).
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.hooks import runner_helpers as helpers
from vsdd.hooks.model import Ctx
from vsdd.project import detect

PY = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py"
PLUGIN = helpers.PLUGIN
IMP = "vsdd-factory:implementer"
BLOCK = re.compile(r"\[([a-z-]+/[a-z_]+) b-[0-9a-f]+\]")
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


def _linked_tmp(base: Path) -> tuple[Path, Path]:
    """A real folder and a link to it: the shape every macOS temp folder has."""
    real = base / "real"
    real.mkdir()
    link = base / "link"
    link.symlink_to(real, target_is_directory=True)
    return real, link


def _hand_made_project(as_spelled: Path) -> Path:
    """The project the shipped selftest case builds, written BY HAND under
    the folder AS SPELLED: the worktree pointer's text carries the spelling
    it was given, a ``HEAD`` on the story branch, a commondir, NO back
    pointer (ORCH-766's shape)."""
    root = as_spelled / "hand-made"
    for rel, text in (
        (".git/HEAD", "ref: refs/heads/develop\n"),
        (".git/objects/pack/.keep", ""),
        (".git/refs/heads/.keep", ""),
        (".factory/factory.toml", 'schema = 1\n[paths]\nsource = ["src/**"]\n'),
        (".git/worktrees/S-0.01/HEAD", "ref: refs/heads/story/S-0.01\n"),
        (".git/worktrees/S-0.01/commondir", f"{root}/.git\n"),
        (".worktrees/S-0.01/.git", f"gitdir: {root}/.git/worktrees/S-0.01\n"),
        (".worktrees/S-0.01/src/lib.rs", "fn main() {}\n"),
    ):
        place = root / rel
        place.parent.mkdir(parents=True, exist_ok=True)
        place.write_text(text, encoding="utf-8")
    return root


def _git_project(as_spelled: Path) -> Path:
    """A project whose git git made, under the folder AS SPELLED: its
    pointers — the worktree's and the back one — are written RESOLVED."""
    root = as_spelled / "by-git"
    root.mkdir(parents=True)
    _git(root, "init", "-q", "-b", "main")
    (root / "README.md").write_text("# the project\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "first")
    (root / ".factory").mkdir()
    (root / ".factory" / "factory.toml").write_text(
        'schema = 1\n[paths]\nsource = ["src/**"]\n', encoding="utf-8")
    return root


def _self_made_git_folder(root: Path, forged: Path, fake: Path) -> None:
    """A forged folder whose git folder the forger made itself: a pointer at
    ``forged`` naming ``fake``, ``fake`` naming the pointer back, a ``HEAD``
    on ANOTHER story's branch, a ``commondir`` naming the project's real git
    directory — the dangerous forge, back pointer and all."""
    forged.mkdir(parents=True, exist_ok=True)
    (forged / ".git").write_text(f"gitdir: {fake}\n", encoding="utf-8")
    fake.mkdir(parents=True, exist_ok=True)
    (fake / "gitdir").write_text(f"{forged / '.git'}\n", encoding="utf-8")
    (fake / "HEAD").write_text("ref: refs/heads/story/S-1.02\n", encoding="utf-8")
    (fake / "commondir").write_text(f"{root / '.git'}\n", encoding="utf-8")


@pytest.fixture(scope="module")
def linked(tmp_path_factory) -> SimpleNamespace:
    """The world under a link: the hand-made project and the git-made one,
    both reached through the link, with their resolved spellings beside
    them."""
    base = tmp_path_factory.mktemp("fwbp-link")
    real, link = _linked_tmp(base)
    tmp = link / "tmp"
    (tmp / "home").mkdir(parents=True)
    hand = _hand_made_project(link)
    by_git = _git_project(link)
    _git(by_git, "worktree", "add", "-q", "--detach", ".worktrees/S-1.01")
    (by_git / ".worktrees" / "S-1.01" / "src").mkdir()
    (by_git / ".worktrees" / "S-1.01" / "src" / "lib.rs").write_text(
        "fn main() {}\n", encoding="utf-8")
    return SimpleNamespace(
        base=base, real=real, link=link, tmp=tmp, hand=hand,
        hand_resolved=real / "hand-made", by_git=by_git,
        by_git_resolved=real / "by-git")


@pytest.fixture(scope="module")
def plain(tmp_path_factory) -> SimpleNamespace:
    """The same worlds without the link: the guard that with a plain temp
    folder nothing moves."""
    base = tmp_path_factory.mktemp("fwbp-plain")
    (base / "tmp" / "home").mkdir(parents=True)
    hand = _hand_made_project(base)
    by_git = _git_project(base)
    _git(by_git, "worktree", "add", "-q", "--detach", ".worktrees/S-1.01")
    (by_git / ".worktrees" / "S-1.01" / "src").mkdir()
    (by_git / ".worktrees" / "S-1.01" / "src" / "lib.rs").write_text(
        "fn main() {}\n", encoding="utf-8")
    return SimpleNamespace(base=base, tmp=base / "tmp", hand=hand, by_git=by_git)


@contextlib.contextmanager
def _temporary_directory(path: Path):
    """The hook's (and the selftest's) temporary directory for one in-process
    call: the world's own, spelled as the world spells it."""
    saved = tempfile.tempdir
    tempfile.tempdir = str(path)
    try:
        yield
    finally:
        tempfile.tempdir = saved


def _environ(tmp: Path, link: Path | None) -> dict:
    """A child's environment: a scratch HOME, the world's temporary directory
    (under the link where there is one), no bytecode, no session's Python
    path — and a PATH led by the world's own ``claude`` and ``gh`` stand-ins,
    so the doctor's environment row probes them and no child reaches the
    person's real tools (a test never starts the real claude: ORCH-417,
    ORCH-420)."""
    bin_dir = tmp / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    (bin_dir / "claude").write_text("#!/bin/sh\necho 'claude 1.2.3 (stand-in)'\n",
                                    encoding="utf-8")
    (bin_dir / "gh").write_text("#!/bin/sh\necho 'octocat'\n", encoding="utf-8")
    for standin in (bin_dir / "claude", bin_dir / "gh"):
        standin.chmod(0o755)
    environment = dict(os.environ)
    environment.pop("PYTHONPATH", None)
    environment["PATH"] = str(bin_dir) + os.pathsep + environment.get("PATH", "")
    environment["HOME"] = str(tmp / "home")
    environment["TMPDIR"] = str(link / "tmp" if link is not None else tmp)
    environment["XDG_CACHE_HOME"] = str(tmp / "home" / ".cache")
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    return environment


def _ask(root: Path, tmp: Path, tool: str, tool_input: dict, caller,
         link: Path | None = None, cwd=None) -> str:
    """One PreToolUse call through the real hook runner in process, every
    rule of the registry, the hook's temporary directory the world's own."""
    payload = {"hook_event_name": "PreToolUse", "tool_name": tool,
               "session_id": "fwbp", "cwd": str(cwd or root),
               "permission_mode": "default", "tool_input": tool_input}
    if caller is not None:
        payload["agent_type"] = caller
        payload["agent_id"] = "fwbp"
    env = {"VSDD_FACTORY_ROOT": str(root),
           "VSDD_EVENTS_DIR": str(root / ".factory" / "events"),
           "HOME": str(tmp / "home"), "LC_ALL": "C",
           "CLAUDE_PLUGIN_ROOT": str(PLUGIN),
           "TMPDIR": str(link / "tmp" if link is not None else tmp)}
    with _temporary_directory(link / "tmp" if link is not None else tmp):
        code, out, err = helpers.run_hook(payload, "gate", env=env)
    if code == 0:
        if not out.strip():
            return "none"
        specific = json.loads(out).get("hookSpecificOutput", {})
        return (f"{specific.get('permissionDecision')}: "
                f"{specific.get('permissionDecisionReason', '')}")
    found = BLOCK.search(err)
    return "block: " + (found.group(1) if found else f"exit {code}: {err.strip()[:160]}")


def _edit(story_file: Path, link: Path | None, root: Path, tmp: Path) -> str:
    """An implementer's Edit of ``story_file`` (the worktree's ``lib.rs``),
    spelled as the caller spells it."""
    return _ask(root, tmp, "Edit",
                {"file_path": str(story_file),
                 "old_string": "fn main() {}\n",
                 "new_string": "fn main() { println!(\"hi\"); }\n"},
                IMP, link=link, cwd=root)


def _launch_cell(world, story_file: Path, root: Path) -> str:
    """One cell through the shipped launcher: the implementer's Edit as the
    real hook call carries it."""
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Edit",
               "session_id": "fwbp", "cwd": str(root),
               "permission_mode": "default",
               "tool_input": {"file_path": str(story_file),
                              "old_string": "fn main() {}\n",
                              "new_string": "fn main() { println!(\"hi\"); }\n"},
               "agent_type": IMP, "agent_id": "fwbp"}
    done = helpers.launch("sh", PY / "launch.sh", ["hook", "gate"], cwd=root,
                          stdin_text=json.dumps(payload),
                          env={"VSDD_FACTORY_ROOT": str(root),
                               "TMPDIR": str(world.tmp),
                               "HOME": str(world.tmp / "home")})
    if done.returncode == 0:
        return "exit 0"
    found = BLOCK.search(done.stderr)
    return "block: " + (found.group(1) if found else f"exit {done.returncode}")


def test_b1_the_shipped_cases_block_with_the_tempfolder_a_link(tmp_path):
    """Every shipped selftest case, run as ``cli/cmd_hooks.py::_run_case``
    runs it with tempfile's folder under a link, answers the block its case
    names (ORCH-766). On the joined base the ``tests-first`` case answered
    ``write-scopes/story_only`` here — a wrong_block."""
    from vsdd.cli import cmd_hooks

    real, link = _linked_tmp(tmp_path)
    under_the_link = link / "cases"
    under_the_link.mkdir()
    with _temporary_directory(under_the_link):
        result, code = cmd_hooks.selftest(
            PLUGIN, _environ(tmp_path / "real", link))
    assert code == 0, [(c["rule"], c["code"], c["status"], c["detail"])
                       for c in result["cases"]]
    assert all(case["status"] == "blocked" for case in result["cases"])
    blocked = {(case["rule"], case["code"]) for case in result["cases"]}
    assert ("tests-first", "no_red_evidence") in blocked
    assert ("merge-guard", "commit_on_guarded") in blocked
    assert ("step-results", "not_shipped_run") in blocked


def test_b1_selftest_passes_and_the_doctor_reads_ok_under_a_link(tmp_path):
    """``vsdd hooks selftest`` and ``vsdd doctor`` through their commands,
    with ``TMPDIR`` the link: the selftest passes and the doctor's
    ``hooks.selftest`` line reads ok (the landing's seven reds)."""
    real, link = _linked_tmp(tmp_path)
    (real / "home").mkdir(parents=True)
    environment = _environ(real, link)
    environment["TMPDIR"] = str(link)
    environment["HOME"] = str(real / "home")
    selftest = subprocess.run(
        [sys.executable, "-B", str(PY / "cli.py"), "hooks", "selftest", "--json"],
        cwd=str(real / "home"), capture_output=True, text=True,
        env=environment, timeout=300)
    assert selftest.returncode == 0, selftest.stderr
    built = json.loads(selftest.stdout)
    assert built["confirmed"] == built["gates"] > 0
    assert built["uncovered"] == []

    doctor = subprocess.run(
        [sys.executable, "-B", str(PY / "cli.py"), "doctor", "--json"],
        cwd=str(real / "home"), capture_output=True, text=True,
        env=environment, timeout=600)
    lines = json.loads(doctor.stdout)["checks"]
    own = [line for line in lines if line["id"] == "hooks.selftest"]
    assert own and own[0]["status"] == "ok", own


def test_b2_the_hand_made_worktree_is_named_by_its_place_under_a_link(linked):
    """The worktree made by hand as the selftest makes one, under the link:
    ``project.detect`` and ``Ctx.story_at`` name the story BY ITS PLACE for
    the path spelled through the link AND spelled resolved, and the
    implementer's Edit there is judged by ``tests-first`` — on the joined
    base the Edit was judged by ``write-scopes`` under the link (the place's
    resolved form named none, however the call spelled it)."""
    for place, root in ((linked.hand, linked.hand), (linked.hand_resolved,
                                                     linked.hand_resolved)):
        story_file = place / ".worktrees" / "S-0.01" / "src" / "lib.rs"
        found = detect(story_file)
        assert found is not None and found.worktree is not None, place
        assert (found.worktree.kind, found.worktree.id) == ("story", "S-0.01")
        ctx = Ctx({"hook_event_name": "PreToolUse", "tool_name": "Bash",
                   "session_id": "fwbp", "cwd": str(place),
                   "agent_type": IMP, "agent_id": "fwbp",
                   "tool_input": {"command": "true"}},
                  {"VSDD_FACTORY_ROOT": str(root), "HOME": str(linked.tmp / "home")},
                  "gate", str(root))
        assert ctx.story_at(str(story_file)) == "S-0.01"
        judged = _edit(story_file, linked.link, root, linked.tmp)
        assert judged == "block: tests-first/no_red_evidence", (place, judged)


def test_b2_one_cell_through_the_shipped_launcher_under_a_link(linked):
    """The same judgment through the shipped launcher, the path spelled
    resolved: the block is ``tests-first``'s (on the joined base,
    ``write-scopes``')."""
    answer = _launch_cell(
        linked, linked.hand_resolved / ".worktrees" / "S-0.01" / "src" / "lib.rs",
        linked.hand_resolved)
    assert answer == "block: tests-first/no_red_evidence", answer


def test_b3_a_real_detached_worktree_is_named_by_its_place_under_a_link(linked):
    """A real ``git worktree add --detach`` in a project git made under the
    link — git writes the pointer and the back pointer resolved, the branch
    names no story: the story is named by its place for both spellings. On
    the joined base the spelling through the link named no place."""
    for place in (linked.by_git, linked.by_git_resolved):
        story_file = place / ".worktrees" / "S-1.01" / "src" / "lib.rs"
        found = detect(story_file)
        assert found is not None and found.worktree is not None, place
        assert (found.worktree.kind, found.worktree.id) == ("story", "S-1.01"), place
        assert found.branch is not None  # a real linked worktree: a SHA is read


def test_g1_a_real_story_worktree_under_a_link_answers_as_with_a_plain_folder(
        linked, tmp_path_factory):
    """The guard of the ten-row play: a real ``git worktree add -b
    story/<id>`` under the link — an Edit spelled through the link and
    resolved is judged by ``tests-first``, as with a plain folder. Green on
    the joined base: a guard, not a red (the correction of the brief)."""
    base = tmp_path_factory.mktemp("fwbp-link-story")
    real, link = _linked_tmp(base)
    (real / "tmp" / "home").mkdir(parents=True)
    root = _git_project(link)
    _git(root, "worktree", "add", "-q", ".worktrees/S-1.02", "-b", "story/S-1.02")
    (root / ".worktrees" / "S-1.02" / "src").mkdir()
    (root / ".worktrees" / "S-1.02" / "src" / "lib.rs").write_text(
        "fn main() {}\n", encoding="utf-8")
    world = SimpleNamespace(tmp=real / "tmp")
    for place in (root, real / "by-git"):
        story_file = place / ".worktrees" / "S-1.02" / "src" / "lib.rs"
        found = detect(story_file)
        assert found is not None and found.worktree is not None, place
        assert (found.worktree.kind, found.worktree.id) == ("story", "S-1.02")
        judged = _edit(story_file, link, place, real / "tmp")
        assert judged == "block: tests-first/no_red_evidence", (place, judged)
    assert _launch_cell(world, root / ".worktrees" / "S-1.02" / "src" / "lib.rs",
                        root) == "block: tests-first/no_red_evidence"


def test_g2_the_forged_pointers_answer_under_a_link_as_without_it(linked):
    """Every forged row of the unit under the link answers as it does with a
    plain folder: the pointer under the temporary directory gets no permit
    and names no story, and the forge with a git folder of the forger's own
    making — back pointer and all — is no story of its branch anywhere it
    stands."""
    # (b2 of the unit) a pointer under the linked temporary directory naming
    # a real story's git folder
    forged = linked.tmp / "pl"
    forged.mkdir(parents=True)
    (forged / ".git").write_text(
        f"gitdir: {linked.by_git / '.git' / 'worktrees' / 'S-1.01'}\n",
        encoding="utf-8")
    (forged / "secret.txt").write_text("a file outside every project\n",
                                       encoding="utf-8")
    # (b6 of the unit) the forge whose git folder the forger made itself,
    # inside the story's own worktree
    _self_made_git_folder(linked.by_git, linked.by_git_resolved / ".worktrees"
                          / "S-1.01" / "sub",
                          linked.real / "tmp" / "fake" / "worktrees" / "z")
    for place in (linked.tmp, linked.real / "tmp"):
        found = detect(place / "pl" / "secret.txt")
        assert found is None or found.worktree is None, (place, found)
    for spelled in (linked.by_git, linked.by_git_resolved):
        found = detect(spelled / ".worktrees" / "S-1.01" / "sub")
        assert found is not None, spelled
        # the forge's branch is never read: the story there, where one is
        # named, is the place's own (the resolved place lies in the story's
        # own worktree), never the forge's story/S-1.02
        assert found.branch is None, (spelled, found)
        assert found.worktree is None or found.worktree.id == "S-1.01", found
    answer = _ask(linked.by_git, linked.tmp, "Write",
                  {"file_path": str(forged / "secret.txt"), "content": "x\n"},
                  IMP, link=linked.link)
    assert answer == "none", answer


def test_g3_with_a_plain_temp_folder_nothing_moves(plain):
    """The same red cells with a plain temp folder: every story is named and
    every Edit judged ``tests-first``, exactly as the base answered before
    the repair (the bound: the fix widens nothing)."""
    for place in (plain.hand, plain.by_git):
        identifier = "S-0.01" if place.name == "hand-made" else "S-1.01"
        story_file = place / ".worktrees" / identifier / "src" / "lib.rs"
        found = detect(story_file)
        assert found is not None and found.worktree is not None, place
        assert (found.worktree.kind, found.worktree.id) == ("story", identifier)
        judged = _edit(story_file, None, place, plain.tmp)
        assert judged == "block: tests-first/no_red_evidence", (place, judged)


@pytest.mark.parametrize("broken", [ValueError, OSError],
                         ids=["ValueError", "OSError"])
def test_a_failing_resolution_names_none_and_never_raises(
        linked, monkeypatch, broken):
    """A resolving that fails — a NUL among the bytes is the honest one, and
    the class of the failure is the reader's luck (``ValueError`` for the
    NUL, ``OSError`` for a link that vanished on the way) — names none and
    never raises: the second question of the place answers nothing and
    ``detect`` returns what it returned before the question was asked."""
    import vsdd.project as project_module

    real_place = linked.hand_resolved
    original = os.path.realpath

    def raiser(value, **kwargs):
        if "hand-made" in str(value):
            raise broken("embedded null byte (the test's own)")
        return original(value, **kwargs)

    monkeypatch.setattr(project_module.os.path, "realpath", raiser)
    found = detect(real_place / ".worktrees" / "S-0.01" / "src" / "lib.rs")
    assert found is not None  # the project is found as spelled
    assert found.worktree is None  # the place that cannot be resolved names none
    assert found.branch is None


#: the project of the permit cells: the plain project's configuration with
#: the auto-allow scope the git families are granted under (the unit's own
#: world carries the same shape)
FACTORY_EXTENDED = (
    'schema = 1\n\n[hooks.rules.auto-allow]\nscope = "extended"\n\n'
    '[paths]\nsource = ["src/**"]\n')


def test_g4_with_a_plain_folder_the_as_spelled_answer_stands(tmp_path):
    """With a PLAIN temp folder the resolved question never runs, let alone
    replaces the as-spelled answer — the guard the round's bound rests on. A
    link INSIDE the story worktree S-1.01 points at the detached neighbour
    S-1.02: the place of a path spelled through that link is S-1.01's, by
    its place, and the reader of the answer sees the same — the
    implementer's ``git add`` and ``git commit`` aimed at the link answer no
    permit, for the worktree git discovers from the resolved place is
    S-1.02's own, not the worktree the call spells (measured on the mark,
    2026-12-06). The break ``if worktree is None:`` -> ``if True:`` names
    S-1.02 and permits the commands."""
    root = _git_project(tmp_path)
    (root / ".factory" / "factory.toml").write_text(FACTORY_EXTENDED,
                                                    encoding="utf-8")
    tmp = tmp_path / "tmp"
    (tmp / "home").mkdir(parents=True)
    _git(root, "worktree", "add", "-q", ".worktrees/S-1.01", "-b",
         "story/S-1.01")
    _git(root, "worktree", "add", "-q", "--detach", ".worktrees/S-1.02")
    story = root / ".worktrees" / "S-1.01"
    (story / "lnk").symlink_to(Path("..", "S-1.02"), target_is_directory=True)
    found = detect(story / "lnk" / "README.md")
    assert found is not None and found.worktree is not None, root
    assert (found.worktree.kind, found.worktree.id) == ("story", "S-1.01"), found
    # the control: the worktree's own place permits the builder's commit
    direct = f"git -C {story} commit -m x"
    assert _ask(root, tmp, "Bash", {"command": direct}, IMP,
                cwd=root) == "allow: vsdd-factory hook: auto-allow (extended): git"
    through = f"git -C {story / 'lnk'} commit -m x"
    adding = f"git -C {story / 'lnk'} add -A"
    for command in (adding, through):
        assert _ask(root, tmp, "Bash", {"command": command}, IMP,
                    cwd=root) == "none", command
    assert _ask(root, tmp, "Bash", {"command": through}, None,
                cwd=root) == "none"  # the main session neither


@pytest.mark.parametrize("through_link", [False, True], ids=["plain", "linked"])
def test_g5_a_place_outside_the_resolved_root_names_no_worktree(
        tmp_path, through_link):
    """The second question of the place is ANCHORED at the resolved root's
    own ``.worktrees``: a link in the project's ``docs`` that leads to
    ANOTHER project's story worktree OUTSIDE the root — spelled with a plain
    temp folder and under a linked one — names no worktree (ruling (d): a
    place outside the resolved root's own ``.worktrees`` is no story's).
    Dropping the anchor makes the stranger S-1.09 a story of the project
    (measured on the mark, 2026-12-06)."""
    base = tmp_path / ("linked" if through_link else "plain")
    base.mkdir(parents=True)
    if through_link:
        _, link = _linked_tmp(base)
        spelled = link
    else:
        spelled = base
    root = _git_project(spelled)
    elsewhere = spelled / "elsewhere"
    elsewhere.mkdir()
    _git(elsewhere, "init", "-q", "-b", "main")
    (elsewhere / "README.md").write_text("# elsewhere\n", encoding="utf-8")
    _git(elsewhere, "add", "-A")
    _git(elsewhere, "commit", "-q", "-m", "first")
    # no .factory at elsewhere: the walk from the project's docs stops at the
    # project's own root, and the stranger's place is found only when the
    # anchor on the resolved root is gone
    _git(elsewhere, "worktree", "add", "-q", ".worktrees/S-1.09", "-b",
         "story/S-1.09")
    docs = root / "docs"
    docs.mkdir()
    (docs / "lx").symlink_to(elsewhere / ".worktrees" / "S-1.09",
                             target_is_directory=True)
    (docs / "lx" / "f.txt").write_text("x\n", encoding="utf-8")
    found = detect(docs / "lx" / "f.txt")
    assert found is not None, spelled  # the project itself is found
    assert found.worktree is None, found  # the stranger across the link: none
