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
from tests.unit.hub_project import make_hub
from tests.unit.story_ready import run_vsdd
from vsdd.hooks.model import Ctx
from vsdd.project import (
    Worktree, _slot_is_link, containing_worktree, detect, find_project_root)
from vsdd.state import worktrees as WT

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

#: the auto-allow answer the direct forms of the permit cells keep
ALLOWED = "allow: vsdd-factory hook: auto-allow (extended): git"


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


@pytest.mark.parametrize("detached", [False, True], ids=["story-branch", "detached"])
@pytest.mark.parametrize("through_link", [False, True], ids=["plain", "linked"])
def test_c2_a_link_into_the_other_storys_worktree_answers_by_the_callers_own_place(
        tmp_path, through_link, detached):
    """A link inside the story worktree S-1.01 into the OTHER story's real
    worktree S-1.02 answers by the place AS SPELLED, whatever spelling the
    project's root carries (fix-worktree-by-place-r2-C2-1, ruled the plain
    answer in both spellings): ``detect`` names the same worktree for the
    path spelled through the link as for the path spelled resolved — the
    caller's own S-1.01 where S-1.02 stands detached, the branch's story id
    where S-1.02 sits on ``story/S-1.02``, which overrides the id and keeps
    the place (the base's measured plain answer) — and the link's git forms
    answer no permit for the implementer and for the main session, as they
    already did with a plain temp folder, while the direct S-1.02 forms keep
    their allow. Under a linked root the mark answered allow for the link's
    git forms (the resolved place overrode the place as spelled); the break
    ``respelled = _under_root_spelling(path, root)`` ->
    ``respelled = None`` drops the re-spelling and turns the linked cells
    allow again (measured on the base through the shipped launcher, the
    O1/O1d rows of the 442-cell play, 2026-12-06)."""
    base = tmp_path / ("linked" if through_link else "plain")
    base.mkdir(parents=True)
    if through_link:
        real, link = _linked_tmp(base)
        spelled = link
        tmp = real / "tmp"
    else:
        spelled = base
        link = None
        tmp = base / "tmp"
    (tmp / "home").mkdir(parents=True)
    root = _git_project(spelled)
    (root / ".factory" / "factory.toml").write_text(FACTORY_EXTENDED,
                                                    encoding="utf-8")
    _git(root, "worktree", "add", "-q", ".worktrees/S-1.01", "-b",
         "story/S-1.01")
    if detached:
        _git(root, "worktree", "add", "-q", "--detach", ".worktrees/S-1.02")
    else:
        _git(root, "worktree", "add", "-q", ".worktrees/S-1.02", "-b",
             "story/S-1.02")
    story = root / ".worktrees" / "S-1.01"
    (story / "lnk").symlink_to(Path("..", "S-1.02"), target_is_directory=True)

    # detect: the same worktree named for both spellings of the place
    spellings = [root, Path(os.path.realpath(root))]
    for place in dict.fromkeys(spellings):
        found = detect(place / ".worktrees" / "S-1.01" / "lnk" / "README.md")
        assert found is not None and found.worktree is not None, place
        assert found.worktree.kind == "story", found
        if detached:
            assert found.worktree.id == "S-1.01", found
            assert re.fullmatch(r"[0-9a-f]{40}", found.branch or ""), found
        else:
            # the branch's story id overrides the id; the place stays S-1.01's
            assert found.branch == "story/S-1.02", found
            assert found.worktree.id == "S-1.02", found
        if through_link:
            plain_view = detect(
                Path(os.path.realpath(root)) / ".worktrees" / "S-1.01" / "lnk"
                / "README.md")
            assert plain_view.worktree is not None
            assert (found.worktree.kind, found.worktree.id) == (
                plain_view.worktree.kind, plain_view.worktree.id), found
            assert os.path.realpath(found.worktree.path) == os.path.realpath(
                plain_view.worktree.path), found

    # the link's git forms: no permit for the implementer and the main
    # session, in both spellings
    for place in dict.fromkeys(spellings):
        through = place / ".worktrees" / "S-1.01" / "lnk"
        for command in (f"git -C {through} add -A",
                        f"git -C {through} commit -m x",
                        f"cd {through} && git add -A && git commit -m x",
                        f"cd {through} && cat README.md"):
            for caller, name in ((IMP, "imp"), (None, "main")):
                answer = _ask(root, tmp, "Bash", {"command": command},
                              caller, link=link)
                assert answer == "none", (name, command, answer)
    # the direct forms keep their allow, in both spellings
    for place in dict.fromkeys(spellings):
        target = place / ".worktrees" / "S-1.02"
        for caller in (IMP, None):
            assert _ask(root, tmp, "Bash",
                        {"command": f"git -C {target} add -A"}, caller,
                        link=link) == ALLOWED, (caller, place)
            assert _ask(root, tmp, "Bash",
                        {"command": f"git -C {target} commit -m x"}, caller,
                        link=link) == ALLOWED, (caller, place)
        assert _ask(root, tmp, "Bash",
                    {"command": f"git -C {story} commit -m x"}, IMP,
                    link=link) == ALLOWED, place


def _link_world(tmp_path, through_link, detached, link_name=None,
                link_target=None):
    """The c2 world with the link's name and target the caller's words: a
    project git made, a story worktree S-1.01, a neighbour S-1.02 detached
    or on ``story/S-1.02``, and inside S-1.01 a link of the caller's making."""
    base = tmp_path / ("linked" if through_link else "plain")
    base.mkdir(parents=True)
    if through_link:
        real, link = _linked_tmp(base)
        spelled = link
        tmp = real / "tmp"
    else:
        spelled = base
        link = None
        tmp = base / "tmp"
    (tmp / "home").mkdir(parents=True)
    root = _git_project(spelled)
    (root / ".factory" / "factory.toml").write_text(FACTORY_EXTENDED,
                                                    encoding="utf-8")
    _git(root, "worktree", "add", "-q", ".worktrees/S-1.01", "-b",
         "story/S-1.01")
    if detached:
        _git(root, "worktree", "add", "-q", "--detach", ".worktrees/S-1.02")
    else:
        _git(root, "worktree", "add", "-q", ".worktrees/S-1.02", "-b",
             "story/S-1.02")
    story = root / ".worktrees" / "S-1.01"
    if link_name is not None:
        (story / link_name).symlink_to(link_target, target_is_directory=True)
    return SimpleNamespace(root=root, tmp=tmp, link=link, story=story)


@pytest.mark.parametrize("detached", [False, True], ids=["story-branch", "detached"])
@pytest.mark.parametrize("through_link", [False, True], ids=["plain", "linked"])
def test_c1_a_link_through_the_main_checkout_answers_by_the_callers_own_place(
        tmp_path, through_link, detached):
    """A link inside the story worktree S-1.01 to the MAIN CHECKOUT, the
    path going on into the other story's real worktree
    (``<wt1>/m -> ../..``, ``<wt1>/m/.worktrees/S-1.02``), answers by the
    place AS SPELLED — the caller's own S-1.01 — whatever spelling the
    project's root carries (co-final-product-117-C1-1, the class of
    fix-worktree-by-place-r2-C2-1 found a second time): ``detect`` names the
    same worktree for ``<wt1>/m/.worktrees/S-1.02/README.md`` spelled
    through the linked root and spelled with the root's prefix resolved, and
    ``git -C <wt1>/m/.worktrees/S-1.02 add -A`` and ``commit -m x`` answer
    no permit for the implementer and the main session in both spellings, as
    they do with a plain folder, while the direct S-1.02 forms and the
    caller's own worktree keep their allow. On the mark the re-speller
    anchored on the LONGEST ancestor that resolves to the root — the second
    pass through the root's place, ``<wt1>/m`` — and the linked
    through-the-link cells answered S-1.02 and allow where the plain folder
    answered S-1.01 and none; the break
    ``fwbp-r2c2-second-pass-longest-anchor`` restores that upward walk and
    turns the linked cells allow again (measured through the shipped
    launcher, 2026-12-06)."""
    world = _link_world(tmp_path, through_link, detached, "m", Path("..", ".."))
    spellings = [world.root, Path(os.path.realpath(world.root))]
    # detect: the caller's own place for both spellings of the root
    for place in dict.fromkeys(spellings):
        through = place / ".worktrees" / "S-1.01" / "m" / ".worktrees" / "S-1.02"
        found = detect(through / "README.md")
        assert found is not None and found.worktree is not None, place
        assert found.worktree.kind == "story", found
        if detached:
            assert found.worktree.id == "S-1.01", found
            assert re.fullmatch(r"[0-9a-f]{40}", found.branch or ""), found
        else:
            # the branch's story id overrides the id; the place stays S-1.01's
            assert found.branch == "story/S-1.02", found
            assert found.worktree.id == "S-1.02", found
        assert os.path.realpath(found.worktree.path) == os.path.realpath(
            world.story), found
    # the second pass's git forms: no permit for either caller, both spellings
    for place in dict.fromkeys(spellings):
        through = place / ".worktrees" / "S-1.01" / "m" / ".worktrees" / "S-1.02"
        for command in (f"git -C {through} add -A",
                        f"git -C {through} commit -m x"):
            for caller, name in ((IMP, "imp"), (None, "main")):
                answer = _ask(world.root, world.tmp, "Bash",
                              {"command": command}, caller, link=world.link)
                assert answer == "none", (name, command, answer)
    # the direct forms keep their allow, in both spellings
    for place in dict.fromkeys(spellings):
        target = place / ".worktrees" / "S-1.02"
        for caller in (IMP, None):
            assert _ask(world.root, world.tmp, "Bash",
                        {"command": f"git -C {target} add -A"}, caller,
                        link=world.link) == ALLOWED, (caller, place)
            assert _ask(world.root, world.tmp, "Bash",
                        {"command": f"git -C {target} commit -m x"}, caller,
                        link=world.link) == ALLOWED, (caller, place)
        assert _ask(world.root, world.tmp, "Bash",
                    {"command": f"git -C {world.story} commit -m x"}, IMP,
                    link=world.link) == ALLOWED, place


@pytest.mark.parametrize("detached", [False, True], ids=["story-branch", "detached"])
@pytest.mark.parametrize("shape,link_name,link_target", [
    ("sibling", "lnk", Path("..", "S-1.02")),
    ("main-checkout", "m", Path("..", "..")),
], ids=["sibling", "main-checkout"])
def test_c1_differential_each_link_shape_answers_alike_in_both_spellings(
        tmp_path, shape, link_name, link_target, detached):
    """The class, as the stop rule asks for a class found twice: for EACH
    link shape inside a worktree — a link to the sibling story's real
    worktree and a link to the main checkout the path goes on from —
    ``detect``'s place and the permits are EQUAL for the path spelled
    through the linked root and for the same path with the root's prefix
    spelled resolved, and the place is the caller's own S-1.01 either way: a
    permit never depends on how the root is spelled, and of two answers the
    narrower stands (co-final-product-117-C1-1, the ruling on
    fix-worktree-by-place-r2-C2-1)."""
    world = _link_world(tmp_path, True, detached, link_name, link_target)
    spellings = [world.root, Path(os.path.realpath(world.root))]
    answers = {}
    permits = {}
    for place in dict.fromkeys(spellings):
        through = place / ".worktrees" / "S-1.01" / link_name
        if shape == "main-checkout":
            through = through / ".worktrees" / "S-1.02"
        found = detect(through / "README.md")
        assert found is not None and found.worktree is not None, (shape, place)
        assert found.worktree.kind == "story", (shape, found)
        assert os.path.realpath(found.worktree.path) == os.path.realpath(
            world.story), (shape, found)
        if detached:
            assert found.worktree.id == "S-1.01", (shape, found)
        else:
            assert found.worktree.id == "S-1.02", (shape, found)
        answers[place] = (found.worktree.kind, found.worktree.id,
                          os.path.realpath(found.worktree.path), found.branch)
        permits[place] = [
            _ask(world.root, world.tmp, "Bash",
                 {"command": command}, caller, link=world.link)
            for command in (f"git -C {through} add -A",
                            f"git -C {through} commit -m x")
            for caller in (IMP, None)]
    linked_view, resolved_view = answers.values()
    assert linked_view == resolved_view, (shape, answers)
    linked_permits, resolved_permits = permits.values()
    assert linked_permits == resolved_permits == ["none"] * 4, (shape, permits)
    # the direct forms keep their allow in both spellings, either shape
    for place in dict.fromkeys(spellings):
        target = place / ".worktrees" / "S-1.02"
        for caller in (IMP, None):
            assert _ask(world.root, world.tmp, "Bash",
                        {"command": f"git -C {target} add -A"}, caller,
                        link=world.link) == ALLOWED, (shape, caller, place)


@pytest.mark.parametrize("through_link", [False, True], ids=["plain", "linked"])
def test_c1_the_resolved_question_reaches_a_link_from_the_projects_own_tree(
        tmp_path, through_link):
    """The resolved question's own reach, pinned (ORCH-766,
    co-final-product-117-C1-3): a link from a folder of the project's OWN
    tree into a worktree (``<root>/docs/l -> ../.worktrees/S-1.02``, S-1.02
    detached) lies under the root as spelled, the re-speller answers none
    there, and only the resolved question names the place: ``detect`` names
    S-1.02 for ``<root>/docs/l/README.md`` with a plain folder and under a
    linked root, and ``git -C <root>/docs/l add -A`` and ``commit -m x``
    answer as on the base — allow for the implementer and the main session.
    With the resolved question removed alone (the break
    ``fwbp-r2-resolved-question``) these cells answer none."""
    world = _link_world(tmp_path, through_link, True)
    (world.root / "docs").mkdir()
    (world.root / "docs" / "l").symlink_to(
        Path("..", ".worktrees", "S-1.02"), target_is_directory=True)
    for place in dict.fromkeys([world.root,
                                Path(os.path.realpath(world.root))]):
        through = place / "docs" / "l"
        found = detect(through / "README.md")
        assert found is not None and found.worktree is not None, place
        assert found.worktree.kind == "story", found
        assert found.worktree.id == "S-1.02", found
        assert os.path.realpath(found.worktree.path) == os.path.realpath(
            world.root / ".worktrees" / "S-1.02"), found
        for caller in (IMP, None):
            assert _ask(world.root, world.tmp, "Bash",
                        {"command": f"git -C {through} add -A"}, caller,
                        link=world.link) == ALLOWED, (caller, place)
            assert _ask(world.root, world.tmp, "Bash",
                        {"command": f"git -C {through} commit -m x"}, caller,
                        link=world.link) == ALLOWED, (caller, place)


def test_c1_a_main_checkout_path_pays_no_walk_in_the_respeller(
        tmp_path, monkeypatch):
    """The re-speller's cost bounded where the path as spelled already lies
    under the root as spelled (co-final-product-117-C1-2): detect of a
    main-checkout path twenty folders deep under a plain root asks
    ``os.path.realpath`` at most twice — the resolved question's two, the
    skip answering before any resolving — where the mark, the skip not
    there, walked every ancestor (twenty-five calls measured on the upward
    walk). The break ``fwbp-r2c2-under-root-skip-dropped`` drops the skip
    and the walk's calls stand in the count again."""
    root = _git_project(tmp_path)
    deep = root
    for number in range(20):
        deep = deep / f"level-{number:02}"
    deep.mkdir(parents=True)
    leaf = deep / "leaf.txt"
    leaf.write_text("the deep file\n", encoding="utf-8")
    real_realpath = os.path.realpath
    calls = []

    def counting(p, *args, **kwargs):
        calls.append(os.fspath(p))
        return real_realpath(p, *args, **kwargs)

    monkeypatch.setattr(os.path, "realpath", counting)
    found = detect(leaf)
    assert found is not None, calls
    assert found.worktree is None, found  # a main-checkout path: no worktree
    assert len(calls) <= 2, calls


@pytest.mark.parametrize("through_link", [False, True], ids=["plain", "linked"])
def test_c1_the_resolved_questions_root_half_binds_on_a_linked_spelled_root(
        tmp_path, through_link):
    """The ROOT half of the resolved question pinned (ORCH-766,
    co-final-product-117-C1-3): a project whose root ``find_project_root``
    answers in the LINKED spelling — the pointer the walk meets through the
    ``docs/l`` link carries the linked spelling, a hand-made worktree's, so
    no redirect to the resolved main checkout fires — and a link from the
    project's own tree into its hand-made worktree (``<root>/docs/l ->
    ../.worktrees/S-0.01``): the path as spelled lies under the root as
    spelled, the re-speller answers none, and the resolved question names
    S-0.01 only because BOTH its sides are resolved. With the root half
    broken (``root=os.path.realpath(root)`` -> ``root=root``) the linked
    spelling asks the <real>-spelled resolved path against the <link>-spelled
    root's own ``.worktrees`` and names no worktree."""
    base = tmp_path / ("linked" if through_link else "plain")
    base.mkdir(parents=True)
    if through_link:
        real, link = _linked_tmp(base)
        spelled = link
    else:
        spelled = base
    hand = _hand_made_project(spelled)
    (hand / "docs").mkdir()
    (hand / "docs" / "l").symlink_to(Path("..", ".worktrees", "S-0.01"),
                                     target_is_directory=True)
    for place in dict.fromkeys([hand, Path(os.path.realpath(hand))]):
        through = place / "docs" / "l"
        found = detect(through / "README.md")
        assert found is not None and found.worktree is not None, place
        assert found.worktree.kind == "story", found
        assert found.worktree.id == "S-0.01", found
        assert os.path.realpath(found.worktree.path) == os.path.realpath(
            hand / ".worktrees" / "S-0.01"), found


@pytest.mark.parametrize("shape,link_name,link_target", [
    ("sibling", "lnk", Path("..", "S-1.02")),
    ("main-checkout", "m", Path("..", "..")),
], ids=["sibling", "main-checkout"])
def test_c2_a_link_beside_the_root_named_as_the_root_and_more_answers_alike(
        tmp_path, shape, link_name, link_target):
    """The under-root skip tells the root's own folder from a neighbour
    whose name BEGINS WITH the root's name (co-final-product-117-C2-1): a
    plain project ``<base>/by-git`` and beside it the link
    ``<base>/by-gitX -> by-git``. A path spelled through ``by-gitX`` is not
    under the root as spelled, so the re-speller must walk — and for each
    link shape inside S-1.01 (to the sibling story's detached worktree; to
    the main checkout, the path going on into S-1.02) ``detect`` names the
    caller's own S-1.01 and the two git forms answer no permit for the
    implementer and the main session, EQUAL to the answers through
    ``by-git`` itself. With the separator dropped from the skip (the break
    ``fwbp-r2c2-skip-separator-dropped``: ``startswith(under_root)`` ->
    ``startswith(abs_root)``) the ``by-gitX`` path is skipped as if it lay
    under the root, the resolved question names S-1.02 and the forms answer
    allow."""
    world = _link_world(tmp_path, False, True, link_name, link_target)
    beside = world.root.parent / (world.root.name + "X")
    beside.symlink_to(world.root.name, target_is_directory=True)
    answers = {}
    permits = {}
    for place in (world.root, beside):
        through = place / ".worktrees" / "S-1.01" / link_name
        if shape == "main-checkout":
            through = through / ".worktrees" / "S-1.02"
        found = detect(through / "README.md")
        assert found is not None and found.worktree is not None, (shape, place)
        assert found.worktree.kind == "story", (shape, found)
        assert found.worktree.id == "S-1.01", (shape, found)
        assert os.path.realpath(found.worktree.path) == os.path.realpath(
            world.story), (shape, found)
        answers[place] = (found.worktree.kind, found.worktree.id,
                          os.path.realpath(found.worktree.path))
        permits[place] = [
            _ask(world.root, world.tmp, "Bash",
                 {"command": command}, caller, link=world.link)
            for command in (f"git -C {through} add -A",
                            f"git -C {through} commit -m x")
            for caller in (IMP, None)]
    own_view, beside_view = answers.values()
    assert own_view == beside_view, (shape, answers)
    own_permits, beside_permits = permits.values()
    assert own_permits == beside_permits == ["none"] * 4, (shape, permits)


def test_c2_the_respelling_stands_under_the_roots_own_spelling(tmp_path):
    """The re-spelling is written under the root's OWN spelling, not under
    the resolved root (co-final-product-117-C2-2; the rider's part of
    fix-worktree-by-place-r2-C2-1): a hand-made project under a linked
    folder, whose root ``find_project_root`` answers in the LINKED spelling
    (its pointers carry it), with two hand-made worktrees and
    ``lnk -> ../S-0.02`` inside S-0.01. ``detect`` names the caller's own
    S-0.01 for ``<root>/.worktrees/S-0.01/lnk/src/lib.rs`` spelled through
    the link AND spelled resolved, and the two answers are equal. With the
    re-spelling joined under the resolved root (the break
    ``fwbp-r2c2-respelled-under-the-resolved-root``: ``str(root)`` ->
    ``real_root``) the resolved spelling's re-spelled place names no
    worktree against the linked-spelled pointers, the resolved question
    answers, and S-0.02 is named."""
    real, link = _linked_tmp(tmp_path)
    hand = _hand_made_project(link)
    for rel, text in (
        (".git/worktrees/S-0.02/HEAD", "ref: refs/heads/story/S-0.02\n"),
        (".git/worktrees/S-0.02/commondir", f"{hand}/.git\n"),
        (".worktrees/S-0.02/.git", f"gitdir: {hand}/.git/worktrees/S-0.02\n"),
        (".worktrees/S-0.02/src/lib.rs", "fn main() {}\n"),
    ):
        place = hand / rel
        place.parent.mkdir(parents=True, exist_ok=True)
        place.write_text(text, encoding="utf-8")
    (hand / ".worktrees" / "S-0.01" / "lnk").symlink_to(
        Path("..", "S-0.02"), target_is_directory=True)
    answers = {}
    for place in (hand, real / "hand-made"):
        found = detect(place / ".worktrees" / "S-0.01" / "lnk" / "src" / "lib.rs")
        assert found is not None and found.worktree is not None, place
        assert found.worktree.kind == "story", found
        assert found.worktree.id == "S-0.01", (place, found)
        assert os.path.realpath(found.worktree.path) == os.path.realpath(
            hand / ".worktrees" / "S-0.01"), (place, found)
        answers[place] = (found.worktree.kind, found.worktree.id,
                          os.path.realpath(found.worktree.path))
    linked_view, resolved_view = answers.values()
    assert linked_view == resolved_view, answers


TW = "vsdd-factory:test-writer"
VF = "vsdd-factory:verifier"
SLOT_BLOCK = "block: write-scopes/story_only"


def _slot_world(tmp_path, through_link):
    """The r2 slot world: a project git made under a plain or a linked temp
    folder, the real neighbour S-1.02, the hook's temporary directory the
    world's own (under the link where there is one), and the shipped extended
    factory row set the report's play used."""
    base = tmp_path / ("linked" if through_link else "plain")
    base.mkdir(parents=True)
    if through_link:
        real, link = _linked_tmp(base)
        spelled = link
        tmp = real / "tmp"
    else:
        spelled = base
        link = None
        tmp = base / "tmp"
    (tmp / "home").mkdir(parents=True)
    root = _git_project(spelled)
    (root / ".factory" / "factory.toml").write_text(FACTORY_EXTENDED,
                                                    encoding="utf-8")
    _git(root, "worktree", "add", "-q", ".worktrees/S-1.02", "-b",
         "story/S-1.02")
    return root, tmp, link


@pytest.mark.parametrize("through_link", [False, True], ids=["plain", "linked"])
def test_r2_a_slot_that_is_a_symbolic_link_names_no_worktree_by_its_spelling(
        tmp_path, through_link):
    """A slot ``<root>/.worktrees/S-1.05`` that is ITSELF a symbolic link to
    a folder under the hook's temporary directory — its ``.git`` file naming
    another story's git folder — names no worktree by its spelling, under a
    plain root and under a linked one alike (co-final-product-117-r2,
    ORCH-1063, the ruling (Y1) with (Y2) standing): ``detect`` names no
    worktree for the place, and the story rows' Edit and Write of a source
    file and of a test file answer ``write-scopes/story_only`` — the base
    4b3f6845's own answer under a linked root, lost by the round's
    re-spelling and ruled back in BOTH spellings (the plain root's no
    decision was the base's own gap: a slot that leads out of the project is
    no story's place by any spelling). Red first on the mark 89a58f8c,
    2026-12-07: all twelve cells answered ``none``, and the verifier's source
    cells and the implementer's test cells ``class_not_granted``, under both
    spellings. The break ``fwbp-r2-slot-islink-guard-dropped`` takes the
    guard out of the question as spelled and the cells answer as on the mark
    again."""
    root, tmp, link = _slot_world(tmp_path, through_link)
    forge = tmp / "forged"
    (forge / "src").mkdir(parents=True)
    (forge / "tests").mkdir()
    (forge / "src" / "new.py").write_text("x = 1\n", encoding="utf-8")
    (forge / "tests" / "test_n.py").write_text("def test_one(): pass\n",
                                               encoding="utf-8")
    (forge / ".git").write_text(
        f"gitdir: {root / '.git' / 'worktrees' / 'S-1.02'}\n", encoding="utf-8")
    (root / ".worktrees" / "S-1.05").symlink_to(forge, target_is_directory=True)
    for place in dict.fromkeys((root, Path(os.path.realpath(root)))):
        found = detect(place / ".worktrees" / "S-1.05" / "src" / "new.py")
        assert found is not None, place  # the project itself is found
        assert found.worktree is None, (place, found)  # the forge: no worktree
        for leaf, callers in (("src/new.py", (IMP, TW, VF)),
                              ("tests/test_n.py", (IMP, TW, VF))):
            target = place / ".worktrees" / "S-1.05" / leaf
            for caller in callers:
                assert _ask(root, tmp, "Edit",
                            {"file_path": str(target), "old_string": "x",
                             "new_string": "y"},
                            caller, link=link) == SLOT_BLOCK, (
                    place, leaf, caller)
                assert _ask(root, tmp, "Write",
                            {"file_path": str(target), "content": "x = 2\n"},
                            caller, link=link) == SLOT_BLOCK, (
                    place, leaf, caller)


@pytest.mark.parametrize("through_link", [False, True], ids=["plain", "linked"])
def test_r2_a_slot_to_a_real_worktree_answers_as_spelled_directly(
        tmp_path, through_link):
    """A slot that is a symbolic link to another story's REAL worktree
    (``S-1.06 -> S-1.02``) answers what that worktree answers spelled
    directly for the same calls — the place named is S-1.02's with its
    branch, the implementer's edit is judged by ``tests-first``, the git
    forms keep their auto-allow — but the test-writer's edit keeps the slot's
    no decision where the direct form is auto-allowed (the report's V2 of
    ``slot117.py``, the ruling (Y3); measured equal on the base 4b3f6845 and
    on the mark 89a58f8c, plain and linked, 2026-12-07)."""
    root, tmp, link = _slot_world(tmp_path, through_link)
    slot = root / ".worktrees" / "S-1.06"
    slot.symlink_to("S-1.02", target_is_directory=True)
    for place in dict.fromkeys((root, Path(os.path.realpath(root)))):
        through = detect(place / ".worktrees" / "S-1.06" / "src" / "lib.rs")
        direct = detect(place / ".worktrees" / "S-1.02" / "src" / "lib.rs")
        for found in (through, direct):
            assert found is not None and found.worktree is not None, place
            assert found.worktree.kind == "story", (place, found)
            assert found.worktree.id == "S-1.02", (place, found)
        assert through.branch == "story/S-1.02", (place, through)
        target = place / ".worktrees" / "S-1.06" / "src" / "other.py"
        assert _ask(root, tmp, "Edit",
                    {"file_path": str(target), "old_string": "x",
                     "new_string": "y"},
                    IMP, link=link) == "block: tests-first/no_red_evidence", (
            place,)
        assert _ask(root, tmp, "Edit",
                    {"file_path": str(target), "old_string": "x",
                     "new_string": "y"},
                    TW, link=link) == "none", (place,)
        assert _ask(root, tmp, "Bash", {"command": f"git -C {slot} add -A"},
                    IMP, link=link) == ALLOWED, (place,)
        assert _ask(root, tmp, "Bash", {"command": f"git -C {slot} commit -m x"},
                    IMP, link=link) == ALLOWED, (place,)


@pytest.mark.parametrize("through_link", [False, True], ids=["plain", "linked"])
def test_r2_a_slot_to_the_main_checkout_answers_story_only(tmp_path, through_link):
    """A slot that is a symbolic link to the main checkout
    (``S-1.07 -> ..``) answers ``write-scopes/story_only`` for the story
    rows' Edit and Write of the checkout's files, as the checkout spelled
    directly answers and as the base 4b3f6845 and the mark 89a58f8c answer
    alike in both spellings (the report's V3 of ``slot117.py``, the ruling
    (Y3); measured, 2026-12-07)."""
    root, tmp, link = _slot_world(tmp_path, through_link)
    (root / "README.md").write_text("# the project\n", encoding="utf-8")
    (root / ".worktrees" / "S-1.07").symlink_to("..", target_is_directory=True)
    for place in dict.fromkeys((root, Path(os.path.realpath(root)))):
        for name in ("README.md", "src/new.py"):
            target = place / ".worktrees" / "S-1.07" / name
            for caller in (IMP, TW, VF):
                assert _ask(root, tmp, "Edit",
                            {"file_path": str(target), "old_string": "x",
                             "new_string": "y"},
                            caller, link=link) == SLOT_BLOCK, (
                    place, name, caller)
                assert _ask(root, tmp, "Write",
                            {"file_path": str(target), "content": "x = 2\n"},
                            caller, link=link) == SLOT_BLOCK, (
                    place, name, caller)


@pytest.mark.parametrize("through_link", [False, True], ids=["plain", "linked"])
def test_r2_when_the_worktrees_directory_is_a_link_names_none_by_its_spelling(
        tmp_path, through_link):
    """The SECOND case of the forged-slot class closed: where the project's
    ``.worktrees`` ITSELF is a symbolic link to a folder under the hook's
    temporary directory, its real folder ``S-1.05`` (its ``.git`` file
    naming S-1.02's git folder) was named a story worktree by its spelling
    where the base 4b3f6845 refused (the report's row M13, eight cells a
    scope losing the ``write-scopes/story_only`` refusal under a linked
    root; co-final-product-117-r2-C1-1). The helper's one measured rule
    takes the holder by its spelling only where its resolved place IS the
    spelled one: a real folder under a linked ``.worktrees`` sits elsewhere
    resolved, the resolved question answers alone, and the eight cells
    answer ``write-scopes/story_only`` under a plain root too (the ruling
    (Y2) standing). Consequence ruled with it (M13r): the real worktree
    S-1.02 under the linked ``.worktrees`` names no worktree and no branch
    either — its resolved place lies outside the root — and its story rows
    are refused as project code. Red first on the mark 89a58f8c,
    2026-12-07: the eight cells and the M13r rows answered ``none``, the
    project was found and S-1.05 named a story worktree by its spelling.
    The break ``fwbp-r2-holder-realpath-rule-reverted`` asks
    ``os.path.islink`` of the slot again and the cells answer as on the
    mark."""
    root, tmp, link = _slot_world(tmp_path, through_link)
    inner = tmp / "wts"
    (root / ".worktrees").rename(inner)
    (root / ".worktrees").symlink_to(inner, target_is_directory=True)
    (inner / "S-1.05" / "src").mkdir(parents=True)
    (inner / "S-1.05" / "tests").mkdir()
    (inner / "S-1.05" / "src" / "new.py").write_text("x = 1\n",
                                                     encoding="utf-8")
    (inner / "S-1.05" / "tests" / "test_n.py").write_text(
        "def test_one(): pass\n", encoding="utf-8")
    (inner / "S-1.05" / ".git").write_text(
        f"gitdir: {root / '.git' / 'worktrees' / 'S-1.02'}\n",
        encoding="utf-8")
    for place in dict.fromkeys((root, Path(os.path.realpath(root)))):
        found = detect(place / ".worktrees" / "S-1.05" / "src" / "new.py")
        assert found is not None, place  # the project itself is found
        assert found.worktree is None, (place, found)  # not by the spelling
        for leaf, callers in (("src/new.py", (IMP, TW)),
                              ("tests/test_n.py", (TW, VF))):
            target = place / ".worktrees" / "S-1.05" / leaf
            for caller in callers:
                assert _ask(root, tmp, "Edit",
                            {"file_path": str(target), "old_string": "x",
                             "new_string": "y"},
                            caller, link=link) == SLOT_BLOCK, (
                    place, leaf, caller)
                assert _ask(root, tmp, "Write",
                            {"file_path": str(target), "content": "x = 2\n"},
                            caller, link=link) == SLOT_BLOCK, (
                    place, leaf, caller)
        # M13r: the real worktree under the linked .worktrees names none
        through = place / ".worktrees" / "S-1.02" / "src" / "lib.rs"
        real = detect(through)
        assert real is not None and real.worktree is None, (place, real)
        assert real.branch is None, (place, real)
        for caller in (IMP, TW):
            assert _ask(root, tmp, "Edit",
                        {"file_path": str(through), "old_string": "x",
                         "new_string": "y"},
                        caller, link=link) == SLOT_BLOCK, (place, caller)
            assert _ask(root, tmp, "Write",
                        {"file_path": str(through), "content": "x = 2\n"},
                        caller, link=link) == SLOT_BLOCK, (place, caller)


@pytest.mark.parametrize("through_link", [False, True], ids=["plain", "linked"])
def test_r2_the_integration_member_a_link_out_names_no_worktree(
        tmp_path, through_link):
    """The helper's rule measures the HOLDER that
    :func:`vsdd.project.containing_worktree` names, which for
    ``_integration/<repo>`` is the member folder itself: a member ``api``
    that is a symbolic link out of the project names no worktree (the
    guard that asked ``islink`` of the slot alone never reached it; the
    check co-final-product-117-r2-C1-1, case 3), while a real member
    folder keeps its spelling. Red first on the mark 89a58f8c, 2026-12-07:
    the linked member was named an integration worktree with its repo."""
    root, tmp, link = _slot_world(tmp_path, through_link)
    member = tmp / "member"
    (member / "src").mkdir(parents=True)
    (member / "src" / "lib.rs").write_text("fn main() {}\n", encoding="utf-8")
    integration = root / ".worktrees" / "_integration"
    integration.mkdir()
    (integration / "api").symlink_to(member, target_is_directory=True)
    for place in dict.fromkeys((root, Path(os.path.realpath(root)))):
        found = detect(place / ".worktrees" / "_integration" / "api" / "src"
                       / "lib.rs")
        assert found is not None, place  # the project itself is found
        assert found.worktree is None, (place, found)  # the link: none
    (integration / "other" / "src").mkdir(parents=True)
    (integration / "other" / "src" / "lib.rs").write_text("fn main() {}\n",
                                                          encoding="utf-8")
    real = detect(root / ".worktrees" / "_integration" / "other" / "src"
                  / "lib.rs")
    assert real is not None and real.worktree is not None, real
    assert real.worktree.kind == "integration", real
    assert real.worktree.path.name == "other", real
    holder = containing_worktree(
        root / ".worktrees" / "_integration" / "other" / "src" / "lib.rs",
        root=root)
    assert holder is not None and holder.repo == "other", holder


@pytest.mark.parametrize("broken", [ValueError, OSError],
                         ids=["ValueError", "OSError"])
@pytest.mark.parametrize("through_link", [False, True], ids=["plain", "linked"])
def test_r2_a_failing_holder_resolution_names_none_and_never_raises(
        tmp_path, monkeypatch, through_link, broken):
    """The never-raises contract carried to the measured rule (the check
    co-final-product-117-r2-C1-2): the helper resolves the holder and the
    root, and a resolving that fails — a NUL among the bytes
    (``ValueError``), a link that vanished on the way (``OSError``) — names
    none and never raises: ``detect`` returns the project with no worktree
    and no branch, what it returned before the question was asked. With the
    helper's fault let out (the break
    ``fwbp-r2-holder-resolution-raised``) the test errors; with the failure
    read ``False`` the spelling is trusted and S-1.05 is named a story
    worktree."""
    import vsdd.project as project_module

    root, tmp, link = _slot_world(tmp_path, through_link)
    forge = tmp / "forged"
    (forge / "src").mkdir(parents=True)
    (forge / "src" / "new.py").write_text("x = 1\n", encoding="utf-8")
    (root / ".worktrees" / "S-1.05").symlink_to(forge, target_is_directory=True)
    original = os.path.realpath

    def raiser(value, **kwargs):
        if "S-1.05" in str(value):
            raise broken("embedded null byte (the test's own)")
        return original(value, **kwargs)

    monkeypatch.setattr(project_module.os.path, "realpath", raiser)
    found = detect(root / ".worktrees" / "S-1.05" / "src" / "new.py")
    assert found is not None  # the project is found as spelled
    assert found.worktree is None  # the place that cannot be resolved: none
    assert found.branch is None


def test_r2_the_slot_helper_names_no_slot_outside_the_worktrees(tmp_path):
    """The helper asked by a direct call with a worktree whose holder lies
    outside the root's own ``.worktrees`` (the check
    co-final-product-117-r2-C1-2; re-pointed by
    co-final-product-117-r2-C2-1: the helper takes the holder from the very
    :class:`vsdd.project.Worktree` :func:`vsdd.project.containing_worktree`
    returned and derives no part of it a second time, so the no-slot branch
    the old assertion pinned — a path under no slot answering ``False`` —
    is gone with the second derivation). A holder outside the root's own
    ``.worktrees`` answers ``True`` and never raises: the spelling names no
    slot the root owns, and the resolved question answers alone. Reached by
    no input ``detect`` can give the helper, for it is asked only where
    :func:`vsdd.project.containing_worktree` has named a worktree, which is
    why the hand is pinned here and not through ``detect``. A worktree
    spelled under the root's own ``.worktrees`` whose resolved place IS the
    spelled one keeps its ``False``."""
    root, tmp, link = _slot_world(tmp_path, False)
    (root / "docs").mkdir(exist_ok=True)
    outsider = Worktree("story", "x", root / "docs" / "x")
    assert _slot_is_link(outsider, root) is True
    insider = Worktree("story", "y", root / ".worktrees" / "S-1.02")
    assert _slot_is_link(insider, root) is False


@pytest.mark.parametrize("spelling", ["absolute", "relative"],
                         ids=["absolute", "relative"])
@pytest.mark.parametrize("through_link", [False, True], ids=["plain", "linked"])
def test_orch_1064_a_link_to_the_hubs_root_inside_a_story_worktree_gets_no_permit(
        tmp_path, through_link, spelling):
    """At a hub, a link INSIDE a member's story worktree to the hub's root,
    the path going on into another story's worktree, gets no permit
    (ORCH-1064; the ruling on fix-worktree-by-place-r2-C2-1 closed at a hub
    as in a single project): the root of a path that lies under a known
    root as spelled is that root, not the link below it that leads back to
    it, so the walk answers the hub, the place as spelled under it is the
    caller's own S-1.01, and the git forms through the link answer
    ``none`` for the implementer and the main session, under a plain temp
    folder and a linked one alike. The link's target is parametrized over
    the two spellings a person writes, absolute (``hub``) and relative
    (``../..``, what ``ln -s ../.. hubl`` makes): the rule answers the
    nearest same-place ancestor for both spellings alike, the target's text
    is not read, and the row ``fwbp-orch1064-known-root-as-spelled`` (the
    comparison of places dropped, the walk's stop answered always) turns
    all four cells red (co-final-product-257-C1-1). The controls keep their
    allow: the member's story worktree itself (K0), the member's other
    story spelled directly (K1c), another member's story spelled directly
    (K3c) and the member's story worktree spelled through a second link to
    the hub (K6). Red first on the base 841177c3, 2026-12-08: the K2b forms
    answered ``allow: vsdd-factory hook: auto-allow (extended): git`` with
    the root the walk had taken, the link ``<t1>/hubl``."""
    base = tmp_path / ("linked" if through_link else "plain")
    base.mkdir(parents=True)
    if through_link:
        real, link = _linked_tmp(base)
        spelled_base = link
        tmp = real / "tmp"
    else:
        spelled_base = base
        link = None
        tmp = base / "tmp"
    (tmp / "home").mkdir(parents=True)
    hub = make_hub(spelled_base)
    code, out, err = run_vsdd(hub, "config", "set",
                              "hooks.rules.auto-allow.scope", "extended",
                              environ={"HOME": str(base)})
    assert code == 0, (out, err)
    api = hub / "repos" / "api"
    web = hub / "repos" / "web é"
    t1 = Path(WT.create_story(hub, "S-1.01", "story/S-1.01",
                              _git(api, "rev-parse", "HEAD"), repo="api"))
    t2 = Path(WT.create_story(hub, "S-1.02", "story/S-1.02",
                              _git(api, "rev-parse", "HEAD"), repo="api"))
    t3 = Path(WT.create_story(hub, "S-2.01", "story/S-2.01",
                              _git(web, "rev-parse", "HEAD"), repo="web"))
    if spelling == "relative":
        # what `ln -s ../.. hubl` makes: the target spelled from the link's
        # own directory, <hub>/.worktrees/S-1.01/../../ = <hub>
        (t1 / "hubl").symlink_to(Path("..", ".."), target_is_directory=True)
    else:
        (t1 / "hubl").symlink_to(hub, target_is_directory=True)
    second = hub.parent / "hub-second"
    second.symlink_to(hub, target_is_directory=True)
    through = t1 / "hubl" / ".worktrees" / "S-1.02"
    # detect: the caller's own place, under the hub the walk answers
    found = detect(through / "app.py")
    assert found is not None and found.worktree is not None, found
    assert found.worktree.kind == "story", found
    assert os.path.realpath(found.worktree.path) == os.path.realpath(t1), found
    # the K2b forms: no permit for the implementer and the main session
    for caller in (IMP, None):
        for command in (f"git -C {through} add -A",
                        f"git -C {through} commit -m x",
                        f"cd {through} && git add -A && git commit -m x"):
            assert _ask(hub, tmp, "Bash", {"command": command}, caller,
                        link=link) == "none", (caller, command)
    # the controls keep their allow, K0, K1c, K3c and K6
    for place in (t1, t2, t3, second / ".worktrees" / "S-1.01"):
        for caller in (IMP, None):
            assert _ask(hub, tmp, "Bash",
                        {"command": f"git -C {place} add -A"}, caller,
                        link=link) == ALLOWED, (caller, place)


@pytest.mark.parametrize("middle", ["absolute", "relative"],
                         ids=["absolute", "relative"])
@pytest.mark.parametrize("through_link", [False, True], ids=["plain", "linked"])
def test_orch_1766_the_redirect_answers_only_the_place_the_stop_leads_to(
        tmp_path, through_link, middle):
    """The finder answers a link's place by the nearest-ancestor rule of the
    third pass (the ruling (X1) on co-final-product-257-r2-C1-1, which
    replaces ORCH-1766's text-reading redirect, the ruling (V1)): the root
    of a path below a link is the nearest ancestor of the link, as spelled,
    that is the same place as the link leads to — a link that really leads
    to an ancestor of itself answers that ancestor — and where no ancestor
    is the place, the link leads elsewhere, and the walk's stop stands, a
    folder that holds the ``factory.toml`` the walk found. The three worlds
    the report measured, through the finder and through the command
    (``vsdd status --json`` started below the link, exit 0 as on the base):
    ``<p>/d/L3 -> e3/..`` with ``e3 -> <o>/sub`` (the link really is the
    other project, no ancestor of the link is it, the walk's stop stands),
    ``<S>/L -> e/../..`` with ``e -> <o>/sub/deep`` (really ``<o>``, the
    stop stands) and ``<S>/L2 -> e2/..`` with ``e2 -> <p>/docs`` (really
    ``<p>`` itself, an ancestor of the link: the answer moves from the link
    to ``<p>``, the same place in another spelling). The class, not the
    list: the middle link's target spelled absolute and spelled relative; a
    ``..`` behind a link into another initialised project (``L3``, ``L``),
    into the project's own tree (``L2``) and to a folder that is no project
    (``Lg -> g/..`` with ``g -> <p>/scratch``: really ``<p>``, the answer
    ``<p>``); a link whose target is itself a link to the root (``b2 ->
    back`` with ``back -> <p>``, the two-link world: the link really leads
    to an ancestor of itself and the answer is that ancestor, ``<p>``);
    a target whose text carries a ``.`` part or a trailing separator where
    the text IS the place (``sldot -> <p>/.``, ``sltrail -> <p>/``: the
    nearest same-place ancestor is ``<p>``, the answer ``<p>`` holds the
    ``factory.toml``); and the D5 world, a target whose text names a
    folder that is not there (``<p>/d/Lx -> e6/../Lx/new`` with
    ``e6 -> <w>/sub`` and ``<w>/Lx/new`` initialised: the place is
    ``<w>/Lx/new``, every comparison of an ancestor against it answers no
    and none of them raises there, and the walk's stop stands, holding the
    ``factory.toml`` — the except branch the rule reads as no is held by
    ``test_r3_a_failed_comparison_of_places_reads_no``, where the error is
    made to happen). The
    assertions that moved with the rule, each said by name: the L2, Lg and
    b2 answers, from the link on ``since`` 62cb38b5 to ``<p>`` — the
    two-link world's with (X1)(2). The K2b cells of the hub test above stay
    ``none``, the controls keep their allow. Red first on ``since``
    bc9d73a66, 2026-12-08: the finder answered ``<p>/d``, ``<p>/.worktrees``
    and the story worktree's own folder in the first four worlds, and the
    command below the three links answered exit 2 ``this is not an
    initialised vsdd-factory project`` in the three places."""
    base = tmp_path / ("linked" if through_link else "plain")
    base.mkdir(parents=True)
    if through_link:
        _, link = _linked_tmp(base)
        spelled = link
    else:
        link = None
        spelled = base
    tmp = spelled / "tmp"
    (tmp / "home").mkdir(parents=True)
    p = _git_project(spelled / "p")
    o = _git_project(spelled / "o")
    (o / "sub" / "deep").mkdir(parents=True)
    (o / "sub" / "deep" / "f.txt").write_text("x\n", encoding="utf-8")
    (o / ".factory" / "holdout").mkdir(parents=True)
    (o / ".factory" / "holdout" / "HS-001.md").write_text("h\n",
                                                          encoding="utf-8")
    (p / "docs").mkdir()
    (p / "docs" / "README.md").write_text("docs\n", encoding="utf-8")
    (p / "scratch").mkdir()
    (p / "scratch" / "note.txt").write_text("s\n", encoding="utf-8")
    # the D5 world's other project <W>: its <W>/y/sub holds the middle link's
    # target and its <W>/y/Lx/new is an initialised project one level down
    w = _git_project(spelled / "w")
    (w / "sub").mkdir()
    (w / "Lx" / "new" / ".factory").mkdir(parents=True)
    (w / "Lx" / "new" / ".factory" / "factory.toml").write_text(
        'schema = 1\n[paths]\nsource = ["src/**"]\n', encoding="utf-8")
    s = p / ".worktrees" / "S-1.01"
    s.mkdir(parents=True)
    (p / "d").mkdir()
    if middle == "absolute":
        (p / "d" / "e3").symlink_to(o / "sub", target_is_directory=True)
        (p / "d" / "e6").symlink_to(w / "sub", target_is_directory=True)
        (s / "e").symlink_to(o / "sub" / "deep", target_is_directory=True)
        (s / "e2").symlink_to(p / "docs", target_is_directory=True)
        (s / "g").symlink_to(p / "scratch", target_is_directory=True)
    else:
        # the same targets spelled relatively: from p/d, o/sub is three
        # segments up (p/d -> p -> spelled); from S-1.01 it is four
        (p / "d" / "e3").symlink_to(Path("..", "..", "..", "o", "by-git",
                                        "sub"), target_is_directory=True)
        (p / "d" / "e6").symlink_to(Path("..", "..", "..", "w", "by-git",
                                        "sub"), target_is_directory=True)
        (s / "e").symlink_to(
            Path("..", "..", "..", "..", "o", "by-git", "sub", "deep"),
            target_is_directory=True)
        (s / "e2").symlink_to(Path("..", "..", "docs"),
                              target_is_directory=True)
        (s / "g").symlink_to(Path("..", "..", "scratch"),
                             target_is_directory=True)
    (p / "d" / "L3").symlink_to(Path("e3", ".."), target_is_directory=True)
    # the D5 link: its text e6/../Lx/new made normal names <p>/d/Lx/new,
    # a folder that is not there (<p>/d/Lx/new is <W>/y/Lx/new/new), while
    # the link really leads to the initialised <W>/y/Lx/new
    (p / "d" / "Lx").symlink_to(Path("e6", "..", "Lx", "new"),
                                target_is_directory=True)
    (s / "L").symlink_to(Path("e", "..", ".."), target_is_directory=True)
    (s / "L2").symlink_to(Path("e2", ".."), target_is_directory=True)
    (s / "Lg").symlink_to(Path("g", ".."), target_is_directory=True)
    (s / "back").symlink_to(p, target_is_directory=True)
    (s / "b2").symlink_to(Path("back"), target_is_directory=True)
    os.symlink(str(p) + "/.", s / "sldot")
    os.symlink(str(p) + "/", s / "sltrail")
    # through the finder: a link that really leads to an ancestor of itself
    # answers that ancestor; a link that leads elsewhere keeps the walk's
    # stop, which holds the factory.toml. The L2, Lg and b2 answers moved
    # with the rule, from the link on `since` to the project's folder.
    for asked, stop in (
            ((p, "d", "L3"), p / "d" / "L3"),
            ((p, "d", "L3", "sub", "deep", "f.txt"), p / "d" / "L3"),
            ((s, "L", "sub", "deep", "f.txt"), s / "L"),
            ((s, "L2", "README.md"), p),
            ((s, "Lg", "note.txt"), p),
            ((s, "b2", "README.md"), p)):
        found = find_project_root(Path(*asked))
        assert found == stop, (asked, found)
    for dotted in (s / "sldot", s / "sltrail"):
        assert find_project_root(dotted / "README.md") == p, dotted
    # the D5 world: every comparison of an ancestor against the place
    # answers no, and none of them raises there — the walk's stop stands,
    # and the answer holds the factory.toml; the except branch the rule
    # reads as no is held by the comparison-error test below, where the
    # error is made to happen, and the re-made row
    # fwbp-orch1766-samefile-error-reads-yes (same = True on an error)
    # turns that test red
    lx = find_project_root(p / "d" / "Lx" / "new" / "future.txt")
    assert lx == p / "d" / "Lx", lx
    assert (lx / ".factory" / "factory.toml").is_file(), lx
    # through the command, below the three links of the finding: exit 0
    for place in (p / "d" / "L3" / "sub", s / "L" / "sub", s / "L2" / "docs"):
        code, out, err = run_vsdd(place, "status", "--json",
                                  environ={"HOME": str(tmp / "home")})
        assert code == 0, (place, code, err)
        payload = json.loads(out)
        assert payload.get("ok") is True, (place, payload)


@pytest.mark.parametrize("middle", ["absolute", "relative"],
                         ids=["absolute", "relative"])
@pytest.mark.parametrize("through_link", [False, True], ids=["plain", "linked"])
def test_r2c1_a_hub_link_dotted_behind_another_link_gets_no_permit(
        tmp_path, through_link, middle):
    """At a hub, a link inside a member's story worktree that REALLY leads
    to the hub's root while its target's text holds a ``..`` behind another
    link answers the hub and gets no permit (co-final-product-257-r2-C1-1,
    re-ruled by the third pass's ruling (X1), which reads no target's text):
    ``<t1>/e7 -> <hub>/docs`` and ``<t1>/hd -> e7/..`` — the link really is
    the hub — so the nearest ancestor of the link, as spelled, that is the
    same place as the link leads to is the hub: the finder answers
    ``<hub>``, and ``git -C <t1>/hd/.worktrees/S-1.02 add -A`` (the other
    story's worktree, spelled through the link) answers ``none`` for the
    implementer and the main session, the K2b answer the ORCH-1064 test
    above holds for the plainly spelled link. The base 841177c3, whose
    finder had no link rule, and ``since`` 62cb38b5, the second pass's mark
    with the text-reading redirect, answered the link and ``allow`` here —
    the half-open state the third pass closes; this test is red on
    ``since``. The controls keep their allow: the caller's own story
    worktree and the other member's spelled directly."""
    base = tmp_path / ("linked" if through_link else "plain")
    base.mkdir(parents=True)
    if through_link:
        real, link = _linked_tmp(base)
        spelled_base = link
        tmp = real / "tmp"
    else:
        spelled_base = base
        link = None
        tmp = base / "tmp"
    (tmp / "home").mkdir(parents=True)
    hub = make_hub(spelled_base)
    code, out, err = run_vsdd(hub, "config", "set",
                              "hooks.rules.auto-allow.scope", "extended",
                              environ={"HOME": str(base)})
    assert code == 0, (out, err)
    api = hub / "repos" / "api"
    t1 = Path(WT.create_story(hub, "S-1.01", "story/S-1.01",
                              _git(api, "rev-parse", "HEAD"), repo="api"))
    t2 = Path(WT.create_story(hub, "S-1.02", "story/S-1.02",
                              _git(api, "rev-parse", "HEAD"), repo="api"))
    (hub / "docs").mkdir(exist_ok=True)
    if middle == "absolute":
        (t1 / "e7").symlink_to(hub / "docs", target_is_directory=True)
    else:
        # the target spelled from the link's own directory: <t1> = <hub>/
        # .worktrees/S-1.01, so ../.. = <hub>
        (t1 / "e7").symlink_to(Path("..", "..", "docs"),
                               target_is_directory=True)
    (t1 / "hd").symlink_to(Path("e7", ".."), target_is_directory=True)
    through = t1 / "hd" / ".worktrees" / "S-1.02"
    # the finder: the nearest ancestor of the link that is the place the
    # link leads to is the hub, which holds the factory.toml
    found = find_project_root(through / "app.py")
    assert found == hub, found
    assert (found / ".factory" / "factory.toml").is_file(), found
    # the forms through the link answer none, for the implementer and the
    # main session alike
    for caller in (IMP, None):
        for command in (f"git -C {through} add -A",
                        f"git -C {through} commit -m x"):
            assert _ask(hub, tmp, "Bash", {"command": command}, caller,
                        link=link) == "none", (caller, command)
    # the controls keep their allow: the caller's own story worktree and
    # the other member's spelled directly
    for place in (t1, t2):
        assert _ask(hub, tmp, "Bash",
                    {"command": f"git -C {place} add -A"}, IMP,
                    link=link) == ALLOWED, place


@pytest.mark.parametrize("middle", ["absolute", "relative"],
                         ids=["absolute", "relative"])
@pytest.mark.parametrize("through_link", [False, True], ids=["plain", "linked"])
def test_r3_hub_links_of_every_spelling_answer_the_hub(
        tmp_path, through_link, middle):
    """Every spelling of a link to the hub's root inside a member's story
    worktree answers the hub, and the git forms through it answer ``none``
    (the ruling (X1) on co-final-product-257-r2-C1-1; red first on ``since``
    62cb38b5 for the chains, which kept the base's allow): the plain
    absolute link (``hubl``) and the relative one (``hubr``, what
    ``ln -s ../..`` makes) the ORCH-1064 test holds, a trailing separator
    (``htrail``) and a ``.`` part (``hdot``), a ``..`` behind another link
    whose text made normal IS the hub (``hz``: ``e9 -> <t1>/sub``,
    ``hz -> e9/../../..``), a chain of two links (``c1 -> c2 -> <hub>``) and
    a chain of three (``k1 -> k2 -> k3 -> <hub>``) — the chains answer
    ``none`` where ``since`` kept the base's allow, the sentence the ruling
    takes back. The links that do not lead to the hub keep the walk's
    answer ``since`` gave — a dangling link, a link that is its own loop and
    a link into the other story's worktree, each climbed past to the hub,
    which is no link, and a link to another initialised project, which
    keeps its own spelling. The controls keep their allow: the caller's own
    story worktree and the other story's, spelled directly."""
    base = tmp_path / ("linked" if through_link else "plain")
    base.mkdir(parents=True)
    if through_link:
        real, link = _linked_tmp(base)
        spelled_base = link
        tmp = real / "tmp"
    else:
        spelled_base = base
        link = None
        tmp = base / "tmp"
    (tmp / "home").mkdir(parents=True)
    hub = make_hub(spelled_base)
    code, out, err = run_vsdd(hub, "config", "set",
                              "hooks.rules.auto-allow.scope", "extended",
                              environ={"HOME": str(base)})
    assert code == 0, (out, err)
    other = _git_project(spelled_base / "other-project")
    api = hub / "repos" / "api"
    t1 = Path(WT.create_story(hub, "S-1.01", "story/S-1.01",
                              _git(api, "rev-parse", "HEAD"), repo="api"))
    t2 = Path(WT.create_story(hub, "S-1.02", "story/S-1.02",
                              _git(api, "rev-parse", "HEAD"), repo="api"))
    (hub / "docs").mkdir(exist_ok=True)
    (t1 / "sub9").mkdir()
    (t1 / "hubl").symlink_to(hub, target_is_directory=True)
    (t1 / "hubr").symlink_to(Path("..", ".."), target_is_directory=True)
    (t1 / "htrail").symlink_to(str(hub) + "/", target_is_directory=True)
    (t1 / "hdot").symlink_to(str(hub) + "/.", target_is_directory=True)
    (t1 / "other").symlink_to(other, target_is_directory=True)
    (t1 / "dang").symlink_to(t1 / "nowhere-here", target_is_directory=True)
    os.symlink("loop", t1 / "loop")
    (t1 / "osw").symlink_to(t2, target_is_directory=True)
    if middle == "absolute":
        (t1 / "e9").symlink_to(t1 / "sub9", target_is_directory=True)
        (t1 / "c2").symlink_to(hub, target_is_directory=True)
        (t1 / "k3").symlink_to(hub, target_is_directory=True)
    else:
        # the same targets spelled from the link's own directory: <t1> is
        # <hub>/.worktrees/S-1.01, so ../.. is the hub
        (t1 / "e9").symlink_to(Path("sub9"), target_is_directory=True)
        (t1 / "c2").symlink_to(Path("..", ".."), target_is_directory=True)
        (t1 / "k3").symlink_to(Path("..", ".."), target_is_directory=True)
    (t1 / "hz").symlink_to(Path("e9", "..", "..", ".."),
                           target_is_directory=True)
    (t1 / "c1").symlink_to(Path("c2"), target_is_directory=True)
    (t1 / "k2").symlink_to(Path("k3"), target_is_directory=True)
    (t1 / "k1").symlink_to(Path("k2"), target_is_directory=True)
    # every spelling of a link to the hub answers the hub, and the forms
    # through it answer none, for the implementer and the main session
    for name in ("hubl", "hubr", "htrail", "hdot", "hz", "c1", "k1"):
        found = find_project_root(t1 / name / ".worktrees" / "S-1.02" / "app.py")
        assert found == hub, (name, found)
        assert (found / ".factory" / "factory.toml").is_file(), name
        through = t1 / name / ".worktrees" / "S-1.02"
        for caller in (IMP, None):
            for command in (f"git -C {through} add -A",
                            f"git -C {through} commit -m x"):
                assert _ask(hub, tmp, "Bash", {"command": command}, caller,
                            link=link) == "none", (name, caller, command)
    # the walk's answer as on `since` where the link does not lead to the
    # hub: the hub itself, climbed past the link, or the other project in
    # its own spelling
    for name, answer in (("dang", hub), ("loop", hub), ("osw", hub),
                         ("other", t1 / "other")):
        assert find_project_root(
            t1 / name / ".worktrees" / "S-1.02" / "app.py") == answer, name
    # the controls keep their allow: the caller's own story worktree and
    # the other story's, spelled directly
    for place in (t1, t2):
        for caller in (IMP, None):
            assert _ask(hub, tmp, "Bash",
                        {"command": f"git -C {place} add -A"}, caller,
                        link=link) == ALLOWED, (place, caller)


def test_r3_the_nearest_same_place_ancestor_is_answered(tmp_path):
    """The nearest ancestor of the link that is the place is answered, not
    the farthest, and the link itself when the asked path is the stop (the
    ruling (X1)): in a single project, ``<p>/alias -> <p>`` and
    ``<p>/alias/docs2/leaf -> <p>`` — the asked path below the leaf stops
    the walk at the leaf (the ``factory.toml`` shows through it), and the
    nearest ancestor of the leaf that is the same place as the leaf leads
    to is ``<p>/alias``, not the project ``<p>`` farther up: red first on
    ``since`` 62cb38b5, which answered ``<p>`` by the target's text. The
    asked-at-the-link assertion (the walk's own answer stands where the
    asked path is the stop) turns red under the break that drops the
    redirect's condition, and the below-the-link assertion turns red under
    the break that takes the farthest ancestor for the nearest."""
    p = _git_project(tmp_path / "p")
    (p / "alias").symlink_to(p, target_is_directory=True)
    (p / "alias" / "docs2").mkdir()
    (p / "alias" / "docs2" / "leaf").symlink_to(p, target_is_directory=True)
    # below the link: the nearest same-place ancestor, not the farthest
    found = find_project_root(p / "alias" / "docs2" / "leaf" / "README.md")
    assert found == p / "alias", found
    assert (found / ".factory" / "factory.toml").is_file(), found
    # asked at the link itself: the walk's own answer stands
    assert find_project_root(p / "alias" / "docs2" / "leaf") == \
        p / "alias" / "docs2" / "leaf"


@pytest.mark.parametrize("broken", [OSError, ValueError],
                         ids=["oserror", "valueerror"])
def test_r3_a_failed_comparison_of_places_reads_no(
        tmp_path, broken, monkeypatch):
    """A comparison of places that fails is read as no, and the walk's stop
    stands (the ruling (X1)'s ``(an OSError or a ValueError read as no)``;
    the re-made row fwbp-orch1766-samefile-error-reads-yes, which reads the
    error as yes, turns this red): at ``<p>/d/hd -> e/..`` with
    ``e -> <p>/docs`` — the link really is the project — the walk stops at
    the link, every comparison of an ancestor against the place is made to
    fail, no ancestor is read as the place, and the finder answers the
    link, which holds the ``factory.toml``."""
    p = _git_project(tmp_path / "p")
    (p / "docs").mkdir()
    (p / "d").mkdir()
    (p / "d" / "e").symlink_to(p / "docs", target_is_directory=True)
    (p / "d" / "hd").symlink_to(Path("e", ".."), target_is_directory=True)

    def raising(a, b, *args, **kwargs):
        raise broken("the comparison of places is not to be had")

    monkeypatch.setattr(os.path, "samefile", raising)
    asked = p / "d" / "hd" / "README.md"
    found = find_project_root(asked)
    assert found == p / "d" / "hd", found
    assert (found / ".factory" / "factory.toml").is_file(), found


@pytest.mark.parametrize("world", ["above", "root"], ids=["above-hub", "through-root"])
@pytest.mark.parametrize("through_link", [False, True], ids=["plain", "linked"])
def test_r3_2_a_link_above_the_hubs_root_answers_the_hub(
        tmp_path, through_link, world):
    """A link whose target lies ABOVE the hub's root, spelled through to the
    hub, roots the walk at the hub (co-final-product-257-r3-C1-1, the
    ruling's way (a): the nearest-same-place-ancestor search runs for every
    walk's stop the asked path lies below, link or not — the stop need not
    itself be a symbolic link): ``<t1>/up -> <hub>/..`` with the path below
    ``<t1>/up/hub`` — the second pass's guard answered the stop's own
    spelling ``<t1>/up/hub``, no link, and the git forms through it answer
    ``allow`` as on the base — and ``<t1>/slash -> /`` with the path below
    ``<t1>/slash<hub>``. The finder answers the hub, the spelling the asked
    path is under, which holds the ``factory.toml``, and the two forms
    answer ``none`` for the implementer and the main session — the 16 cells
    the confirm round measured on the base, on ``since`` and on the mark.
    Red first on the mark eecd93d4, 2026-12-09; the row
    ``fwbp-r3-islink-guard-restored`` (the guard of the second pass
    restored) turns it red by these same assertions. The controls keep
    their allow: the caller's own story worktree and the other story's,
    spelled directly."""
    base = tmp_path / ("linked" if through_link else "plain")
    base.mkdir(parents=True)
    if through_link:
        real, link = _linked_tmp(base)
        spelled_base = link
        tmp = real / "tmp"
    else:
        spelled_base = base
        link = None
        tmp = base / "tmp"
    (tmp / "home").mkdir(parents=True)
    hub = make_hub(spelled_base)
    code, out, err = run_vsdd(hub, "config", "set",
                              "hooks.rules.auto-allow.scope", "extended",
                              environ={"HOME": str(base)})
    assert code == 0, (out, err)
    api = hub / "repos" / "api"
    t1 = Path(WT.create_story(hub, "S-1.01", "story/S-1.01",
                              _git(api, "rev-parse", "HEAD"), repo="api"))
    t2 = Path(WT.create_story(hub, "S-1.02", "story/S-1.02",
                              _git(api, "rev-parse", "HEAD"), repo="api"))
    if world == "above":
        (t1 / "up").symlink_to(Path(os.path.join(str(hub), "..")),
                               target_is_directory=True)
        asked = t1 / "up" / hub.name / ".worktrees" / "S-1.02" / "app.py"
    else:
        (t1 / "slash").symlink_to("/", target_is_directory=True)
        asked = (t1 / "slash" / Path(os.path.relpath(hub, "/"))
                 / ".worktrees" / "S-1.02" / "app.py")
    through = asked.parent
    found = find_project_root(asked)
    assert found == hub, (world, found)
    assert (found / ".factory" / "factory.toml").is_file(), found
    for caller in (IMP, None):
        for command in (f"git -C {through} add -A",
                        f"git -C {through} commit -m x"):
            assert _ask(hub, tmp, "Bash", {"command": command}, caller,
                        link=link) == "none", (world, caller, command)
    for place in (t1, t2):
        for caller in (IMP, None):
            assert _ask(hub, tmp, "Bash",
                        {"command": f"git -C {place} add -A"}, caller,
                        link=link) == ALLOWED, (world, place, caller)


@pytest.mark.parametrize("world", ["inside", "outside"],
                         ids=["inside", "outside"])
@pytest.mark.parametrize("through_link", [False, True], ids=["plain", "linked"])
def test_r3_2_pointer_worlds_keep_their_spelling(tmp_path, through_link, world):
    """A story worktree whose pointer spells the main checkout through a
    link keeps the pointer's spelling (co-final-product-257-r3-C1-2, the
    below-the-stop half of the rule's condition; the docstring's W9 clause
    and its twin inside the project): a project ``q`` with a link
    ``alias -> q`` INSIDE it (``<q>/alias``), and a second project, the
    world named ``outside``, with a link ``out-link`` to its own root that
    stands INSIDE that project too (``<outside>/out-link``): W9 itself, a
    link that lies outside the project's tree, is held by no test (the
    rider of co-final-product-257-r3-C1-2); each world holds a story
    worktree S-3.01 whose pointer text spells the git directory through
    the link. The finder answers the
    link's own spelling at the link and keeps it for a path asked under the
    project's real spelling, where the walk's stop is the pointer's
    through-link spelling and does not lie under the asked path as spelled;
    ``vsdd status --json`` at the link names that folder. A path asked
    through the link itself answers the project's plain spelling, the
    nearest same-place ancestor. Plain and linked temp folders alike. Red
    under the row ``fwbp-r3-below-the-stop-dropped`` (the below-the-stop
    half dropped): it answers the project's plainly spelled root there,
    against the base's and the mark's answer."""
    base = tmp_path / ("linked" if through_link else "plain")
    base.mkdir(parents=True)
    if through_link:
        _, link_mount = _linked_tmp(base)
        spelled = link_mount
    else:
        spelled = base
    (spelled / "tmp" / "home").mkdir(parents=True, exist_ok=True)
    q = _git_project(spelled / ("q" if world == "inside" else "outside"))
    link = q / ("alias" if world == "inside" else "out-link")
    link.symlink_to(q, target_is_directory=True)
    (link / ".worktrees").mkdir(parents=True, exist_ok=True)
    _git(q, "worktree", "add", "-q", "--detach",
         str(link / ".worktrees" / "S-3.01"))
    (link / ".worktrees" / "S-3.01" / ".git").write_text(
        f"gitdir: {link / '.git' / 'worktrees' / 'S-3.01'}\n",
        encoding="utf-8")
    (link / ".worktrees" / "S-3.01" / "app.py").write_text("x = 1\n",
                                                           encoding="utf-8")
    at_link = find_project_root(link)
    assert at_link == link, (world, at_link)
    code, out, err = run_vsdd(link, "status", "--json",
                              environ={"HOME": str(spelled / "tmp" / "home")})
    assert code == 0, (world, code, err)
    payload = json.loads(out)
    assert payload.get("ok") is True, (world, payload)
    assert payload.get("project") == link.name, (world, payload)
    through = find_project_root(
        link / ".worktrees" / "S-3.01" / "app.py")
    assert through == q, (world, through)
    real_spelled = find_project_root(
        q / ".worktrees" / "S-3.01" / "app.py")
    assert real_spelled == link, (world, real_spelled)
