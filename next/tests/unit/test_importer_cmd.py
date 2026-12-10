"""The command surface of ``vsdd import`` (plan 7, tests C1 to C6)."""

from __future__ import annotations

import json
import os
import subprocess
import threading
from pathlib import Path

import pytest

from tests.unit.importer_layouts import legacy_project, run_import
from vsdd.state.gitrun import git
from vsdd.state.mount import detect

_OBJECT_KEYS = {
    "ok",
    "state", "root", "tag", "tip", "commit", "report", "dry_run", "counts",
    "converted", "left_out", "nonconforming", "waived", "renamed", "requests",
    "defaults", "worktrees", "uncommitted", "not_imported", "dangling",
    "config", "next",
}
_LISTS = {"converted", "left_out", "nonconforming", "waived", "renamed", "requests",
          "defaults", "worktrees", "not_imported", "dangling"}


# --------------------------------------------------------------------- C1 ---


def test_c1_every_path_of_the_object(tmp_path):
    root = legacy_project(tmp_path)
    code, planned = run_import(root, "--dry-run", "--json")
    assert code == 0 and planned["state"] == "planned", planned
    assert set(planned) == _OBJECT_KEYS
    for key in _LISTS:
        assert isinstance(planned[key], list), key
        assert planned["counts"][key] == len(planned[key])
    assert planned["dry_run"] is True
    assert planned["commit"] == ""
    assert all(row["id"] == "" for row in planned["requests"])

    code, imported = run_import(root, "--json")
    assert code == 0 and imported["state"] == "imported"
    assert imported["dry_run"] is False
    assert imported["commit"] and len(imported["commit"]) == 40
    code, again = run_import(root, "--json")
    assert code == 0 and again["state"] == "already"
    # blocked: the object carries the uncommitted paths
    (root / ".factory" / "changes.txt").write_text("uncommitted\n")
    dirty = legacy_project(tmp_path / "dirty")
    (dirty / ".factory" / "changes.txt").write_text("uncommitted\n")
    code, blocked = run_import(dirty, "--json")
    assert code == 1 and blocked["state"] == "blocked", blocked
    assert blocked["uncommitted"] == ["changes.txt"]


def test_c1_the_lists_are_cut_to_fifty_whole_in_the_file(tmp_path):
    """3.1's cap: the printed object holds fifty of each list and no whole
    copy (WR-importer-6); the report file holds every entry."""
    from vsdd.state.imports.report import LIST_CAP

    root = legacy_project(tmp_path)
    mount_git = root / ".factory"
    for number in range(60):
        (mount_git / f"loose-{number:02d}.txt").write_text(f"loose {number}\n",
                                                          encoding="utf-8")
    git(mount_git, "add", "-A")
    git(mount_git, "commit", "-qm", "vsdd test: sixty loose files")
    code, planned = run_import(root, "--dry-run")
    assert code == 0 and planned["state"] == "planned"
    assert planned["counts"]["not_imported"] > LIST_CAP
    assert len(planned["not_imported"]) == LIST_CAP
    assert "lists" not in planned  # the whole copy rode in the object once
    stored = json.loads(Path(planned["report"]).read_text())
    assert len(stored["not_imported"]) == planned["counts"]["not_imported"]
    assert "lists" not in stored


def test_c1_the_support_reads_the_plain_output_and_the_layouts(tmp_path):
    """3.6 and ORDER.md P6 (WR-importer-3): run_import adds --json unless
    given and reads stdout as one document; LAYOUTS is the promised
    mapping."""
    from tests.unit.importer_layouts import LAYOUTS

    assert isinstance(LAYOUTS, dict)
    assert "STATE.md" in LAYOUTS["skeleton"]
    root = legacy_project(tmp_path)
    code, imported = run_import(root)
    assert code == 0 and imported["state"] == "imported"


def test_c1_an_unflushed_edit_after_the_import_still_answers_already(tmp_path):
    """1.4's `already` row with ordinary work between flushes
    (WR-importer-C1-1): one uncommitted edit to a tracked file of the
    imported state is never mistaken for a half-finished import; the dry
    run and the import answer `already` and the edit is kept."""
    root = legacy_project(tmp_path)
    code, first = run_import(root, "--json")
    assert code == 0 and first["state"] == "imported", first
    tracked = root / ".factory" / "specs" / "product" / "prd.md"
    tracked.write_text(tracked.read_text() + "\na line of ordinary work\n",
                       encoding="utf-8")
    code, planned = run_import(root, "--dry-run", "--json")
    assert code == 0 and planned["state"] == "already", planned
    code, again = run_import(root, "--json")
    assert code == 0 and again["state"] == "already", again
    assert "a line of ordinary work" in tracked.read_text()


def test_c1_1_a_keyed_call_with_no_marker_withholds_every_old_name(tmp_path):
    """A call whose key is set but whose marker cannot be read is fail
    closed (fix-import-titles-C1-1): every old path name is withheld -- no
    ``from`` or ``to``, digests throughout -- and ``next`` says so, where
    the fault once read as a person's run and printed them all."""
    root = legacy_project(tmp_path)
    code, planned = run_import(
        root, "--dry-run", "--json", environ_extra={"VSDD_CALLER": "battnomrk01"}
    )
    assert code == 0 and planned["state"] == "planned", planned
    assert planned["converted"], planned
    for entry in planned["converted"]:
        assert "from" not in entry and "to" not in entry, entry
        assert "from_digest" in entry and "to_digest" in entry, entry
    assert "withheld" in planned["next"], planned["next"]


# --------------------------------------------------------------------- C2 ---


def test_c2_a_dry_run_changes_only_the_report(tmp_path):
    root = legacy_project(tmp_path)
    before_tag = git(root, "rev-parse", "--verify", "--quiet",
                     "refs/tags/factory-pre-1.0", check=False).strip()
    before_branch = git(root, "rev-parse", "refs/heads/factory-artifacts")
    code, planned = run_import(root, "--dry-run", "--json")
    assert code == 0 and planned["state"] == "planned"
    assert git(root, "rev-parse", "--verify", "--quiet",
               "refs/tags/factory-pre-1.0", check=False).strip() == before_tag
    assert git(root, "rev-parse", "refs/heads/factory-artifacts") == before_branch
    from vsdd.state.mount import detect

    assert detect(root) == "legacy"
    # the report is the one new file, and it does not count as uncommitted
    report = Path(planned["report"])
    assert report.is_file()
    code, second = run_import(root, "--dry-run", "--json")
    assert code == 0 and second["state"] == "planned"
    # the lists the dry run stored are the import's, plan for plan (D2,
    # WR-importer-11: C2's list equality)
    code, imported = run_import(root, "--json")
    assert code == 0 and imported["state"] == "imported"
    dry_lists = json.loads(report.read_text())
    import_lists = json.loads(Path(imported["report"]).read_text())
    for key in ("converted", "left_out", "waived", "renamed", "defaults", "not_imported"):
        assert dry_lists[key] == import_lists[key], key


def test_c2_a_deleted_working_file_is_blocked_never_no_pre_1_state(tmp_path):
    """The pre-1.0 judgement reads the state tip's tree, never the mount's
    working files (widen-importer-r6-C1-2): ``rm .factory/STATE.md``, left
    uncommitted, is the blocked answer's row -- plan 1.4, exit 1 with the
    deletion named -- never the no-pre-1.0 refusal at exit 2, which would
    read the deletion as a project of another kind. The break reads the disk
    again: the run then answers exit 2 with the no-pre-1.0 text. And the
    remedy restores what the import reads (widen-importer-r6-C2-2): every
    uncommitted record of the mount is a deletion, so the one whole-mount
    restore is printed and, run as printed, the next dry run answers
    planned -- committing the deletions does not, and the next run refuses
    as 1.0."""
    root = legacy_project(tmp_path)
    (root / ".factory" / "STATE.md").unlink()
    code, blocked = run_import(root, "--dry-run", "--json")
    assert code == 1 and blocked["state"] == "blocked", blocked
    assert blocked["uncommitted"] == ["STATE.md"], blocked
    assert "STATE.md is deleted or moved in .factory" in blocked["next"], \
        blocked["next"]
    assert "restore them (git -C .factory restore --staged --worktree .)" \
        in blocked["next"], blocked["next"]
    remedy = blocked["next"][blocked["next"].find("(") + 1:blocked["next"].find(")")]
    done = _sh(remedy, root)
    assert done.returncode == 0, done.stderr
    code, planned = run_import(root, "--dry-run", "--json")
    assert code == 0 and planned["state"] == "planned", planned


def test_c2_a_waived_path_with_brackets_passes_the_written_config(tmp_path):
    """D8 and WR-importer-C1-4: a waived path holding ``[`` is written into
    ``[caps] waived`` as it stands -- the matcher (``globs.glob_regex``)
    reads brackets literally, so the ``[c]`` spelling never matched its own
    path -- and the file passes ``check_text`` under the written
    factory.toml."""
    from vsdd.config import loads as load_config
    from vsdd.state.artifacts import check_text, registry

    cap = registry().kinds["design-system"].max_bytes
    root = legacy_project(tmp_path)
    design = root / ".factory" / "design-system"
    design.mkdir()
    payload = '{"tokens": "' + ("x" * 200) + '"}'
    (design / "vector[1].json").write_text(payload, encoding="utf-8")
    big = '{"swatch": "' + ("y" * (cap * 2)) + '"}'
    (design / "big[2].json").write_text(big, encoding="utf-8")
    git(root / ".factory", "add", "-A")
    git(root / ".factory", "commit", "-qm", "vsdd test: bracket design files")

    code, result = run_import(root, "--json")
    assert code == 0 and result["state"] == "imported", result
    new_big = ".factory/specs/ux/design-system/big[2].json"
    assert new_big in [entry["path"] for entry in result["waived"]]
    factory_text = (root / ".factory" / "factory.toml").read_text()
    assert '".factory/specs/ux/design-system/big[2].json"' in factory_text
    assert "[[]" not in factory_text  # never the [c] class spelling
    config = load_config(factory_text)
    problems = [
        problem.code
        for problem in check_text(new_big, big, config=config)
        if problem.severity == "error"
    ]
    assert problems == [], (problems, factory_text[factory_text.find("[caps"):])


# --------------------------------------------------------------------- C3 ---


def test_c3_the_real_import_is_person_only(tmp_path):
    root = legacy_project(tmp_path)
    code, _out, err = _raw(root, "import", "--json", caller="vsdd-factory:clerk")
    assert code == 2 and "person" in err
    code, _out, err = _raw(root, "import", "--json", tty=False)
    assert code == 2 and "terminal" in err
    code, planned = run_import(root, "--dry-run", "--json",
                               environ_extra={"VSDD_CALLER": "vsdd-factory:clerk"})
    assert code == 0 and planned["state"] == "planned"  # --dry-run is a dry run
    code, imported = run_import(root, "--json")
    assert code == 0 and imported["state"] == "imported"


def _raw(root, *args, caller=None, tty=True, environ_extra=None):
    import io

    from vsdd.cli import dispatch

    out, err = io.StringIO(), io.StringIO()
    environ = {"HOME": str(root.parent)}
    if caller:
        environ["VSDD_CALLER"] = caller
    if environ_extra:
        environ.update(environ_extra)
    code = dispatch.main(["-C", str(root), *args], stdout=out, stderr=err,
                         stdin_tty=tty, environ=environ)
    return code, out.getvalue(), err.getvalue()


# --------------------------------------------------------------------- C4 ---


def test_c4_the_messages_carry_their_remedies(tmp_path):
    from vsdd.state.store import locked

    root = legacy_project(tmp_path, worktrees=("story one",))
    # M1: the old state's dirt, its remedy run as written. The blocked run
    # itself writes nothing into the old mount -- the check is proved
    # before the lock (WR-importer-10) -- so the remedy's own add -A
    # commits the dirt alone, never a local/ lock file of the run it
    # unblocks.
    (root / ".factory" / "dirty.md").write_text("work\n")
    code, blocked = run_import(root, "--json")
    assert code == 1 and blocked["state"] == "blocked"
    assert blocked["next"].startswith(
        "the old state has 1 uncommitted file(s): dirty.md; "
        "commit them in .factory and run again"
    ), blocked["next"]
    assert not (root / ".factory" / "local").exists(), "the blocked run wrote the lock"
    git(root / ".factory", "add", "-A")
    git(root / ".factory", "commit", "-qm", "vsdd test: dirt")
    tree = git(root, "ls-tree", "-r", "--name-only", "refs/heads/factory-artifacts")
    assert "dirty.md" in tree.splitlines(), tree
    assert not any(
        path.startswith("local/") for path in tree.splitlines()
    ), tree  # WR-importer-10: no lock file of the blocked run in the archive
    code, planned = run_import(root, "--dry-run", "--json")
    assert code == 0 and planned["state"] == "planned", planned

    # M2: the story worktree's dirt, its remedy naming the worktree's path
    # under the root, relative as the person sees it; the remedy commits
    # there, and the last run of this test sees it through
    (root / ".worktrees" / "story one" / "late.md").write_text("work\n")
    code, blocked = run_import(root, "--json")
    assert code == 1 and blocked["state"] == "blocked"
    assert (
        "the story worktree .worktrees/story one has uncommitted work; "
        "commit it there and run again"
    ) in blocked["next"], blocked["next"]
    git(root / ".worktrees" / "story one", "add", "-A")
    git(root / ".worktrees" / "story one", "commit", "-qm", "vsdd test: story work")

    # M4: the tag names another commit
    tip = git(root, "rev-parse", "refs/heads/factory-artifacts")
    git(root, "update-ref", "refs/tags/factory-pre-1.0", tip, "")
    other = git(root, "commit-tree", git(root, "rev-parse", "HEAD^{tree}"),
                "--no-gpg-sign", "-m", "other")
    git(root, "update-ref", "refs/tags/factory-pre-1.0", other, tip)
    _code, _out, err = _raw(root, "import", "--json")
    assert "git tag -d factory-pre-1.0" in err
    git(root, "update-ref", "-d", "refs/tags/factory-pre-1.0")

    # M5: the lock held by another thread; the import waits and refuses
    import threading

    released = threading.Event()
    release = threading.Event()

    def hold():
        with locked(root, "flush.lock"):
            released.set()
            release.wait(60.0)  # the M5 leg's hold, freed by the test

    worker = threading.Thread(target=hold)
    worker.start()
    assert released.wait(60.0), "the holder never took the lock"
    code, _out, err = _raw(root, "import", "--json")
    assert "state is busy; run again" in err
    release.set()
    worker.join(10.0)
    # M5's remedy: the import runs
    code, imported = run_import(root, "--json")
    assert code == 0 and imported["state"] == "imported"


def test_c4_unmounted_says_run_worktree_add(tmp_path):
    """M3: a state branch nobody mounted is named for what it is
    (WR-importer-10), not as no pre-1.0 state at all."""
    root = legacy_project(tmp_path)
    import shutil

    shutil.rmtree(root / ".factory")
    git(root, "worktree", "prune")
    code, data = run_import(root, "--dry-run")
    assert code == 2, data
    assert data["error"] == _M3_TEXT, data


def test_c4_unmounted_without_a_prune_says_prune_then_add(tmp_path):
    """Row (iii) of the closed table (WR-importer-C1-3, the ruling of round
    5): the mount's directory a person deleted leaves its registration
    prunable at the path; the refusal prints the prune and the add, and the
    printed command runs as printed and mounts the state."""
    import shutil

    root = legacy_project(tmp_path)
    shutil.rmtree(root / ".factory")  # no prune: the registration stays
    code, data = run_import(root, "--dry-run")
    assert code == 2, data
    assert data["error"] == _M3_PRUNED_TEXT, data
    done = _sh(_printed_remedy(data["error"]), root)
    assert done.returncode == 0, done.stderr
    _planned_again(root)


# -------------------------------------------- the table of the refusals ---

#: One row per refusal of the command (WR-importer-C1-3): the state that
#: raises it, the message it prints, what the run may write, and the remedy
#: text it prints -- run through sh as a person types it, where a remedy is
#: a command at all. A remedy that needs a choice only a person can make is
#: marked with the reason, and the test asserts the text and stops there.
#: The mounting remedy the refusal prints (widen-importer-r5-C1-1, the
#: ruling of round 6): plan 3.5's add, word for word. That a person's
#: moved-aside mount may still point at the registration name .factory is a
#: declared limit -- the run cannot see a directory moved elsewhere by hand;
#: a worktree moved aside and pruned keeps its pointer, the next add at
#: .factory takes the name, and `git worktree move` or `git worktree repair`
#: is git's own way out.
_M3_REMEDY = "git worktree add .factory factory-artifacts"
_M3_TEXT = (f"the old state is not mounted; the worktree add runs in your "
            f"own terminal: run {_M3_REMEDY}")


def _m3_move_aside(target: str) -> str:
    """The move-aside refusal, worded as the applier prints it: the target
    varies with what the refusal saw free at the path, quoted for the
    shell (WR-importer-C1-3)."""
    return (
        "the old state's mount .factory is not a worktree: move it aside "
        f"(mv .factory '{target}'), then, in your own terminal: "
        f"run git worktree prune && {_M3_REMEDY}"
    )


_M3_PLAIN_TEXT = _m3_move_aside(".factory.aside")

_BIN_DIR = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "bin"


def _planned_again(root):
    code, planned = run_import(root, "--dry-run", "--json")
    assert code == 0 and planned["state"] == "planned", planned


def _finishes_again(root):
    code, finished = run_import(root, "--json")
    assert code == 0 and finished["state"] == "finished", finished


def _imports_with_no_local(root):
    code, imported = run_import(root, "--json")
    assert code == 0 and imported["state"] == "imported", imported
    tree = git(root, "ls-tree", "-r", "--name-only", "refs/heads/factory-artifacts")
    assert not any(
        path.startswith("local/") for path in tree.splitlines()
    ), tree  # no run's lock file rides into the archived state (WR-importer-10)


def _init_answers_ready(root):
    code, out, err = _raw(root, "init")
    assert code == 0, err
    assert "ready" in out, out


def _planned_after_release(root):
    held = _BUSY_HOLDERS.pop(id(root), None)
    if held is not None:
        held[1].set()  # the hold ends on the event, at any load
        held[0].join(10.0)
    _planned_again(root)


def _finish_after_the_stranger_steps_aside(root):
    import shutil as shutil_mod

    shutil_mod.rmtree(root / ".git" / "vsdd-import")
    _finishes_again(root)


def _prep_plain_root(tmp_path):
    root = tmp_path / "plain"
    root.mkdir()
    return root, []


def _prep_plain_project(tmp_path):
    return legacy_project(tmp_path), []


def _prep_no_identity(tmp_path):
    root = legacy_project(tmp_path)
    git(root, "config", "--local", "--unset", "user.email", check=False)
    return root, []


def _prep_no_state_branch(tmp_path):
    root = legacy_project(tmp_path)
    git(root, "update-ref", "-d", "refs/heads/factory-artifacts")
    _pruned_mount_away(root)
    return root, []


def _prep_unmounted(tmp_path):
    root = _pruned_mount_away(legacy_project(tmp_path))
    return root, []


def _prep_unmounted_remote_only(tmp_path):
    """A fresh clone of a legacy project whose old state was pushed: the
    state branch exists on the remote only, no local branch, no .factory
    (widen-importer-r4-C2-1)."""
    import subprocess

    origin = legacy_project(tmp_path / "origin-project")
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)],
                   check=True, capture_output=True)
    git(clone, "config", "user.email", "factory@example.test")
    git(clone, "config", "user.name", "Factory Test")
    return clone, []


def _prep_unmounted_tagged(tmp_path):
    root = legacy_project(tmp_path)
    tip = git(root, "rev-parse", "refs/heads/factory-artifacts")
    git(root, "update-ref", "refs/tags/factory-pre-1.0", tip, "")
    _pruned_mount_away(root)

    def unmoved(state_root):
        return (
            not state_root.joinpath(".factory").exists()
            and git(state_root, "rev-parse", "--verify", "--quiet",
                    "refs/tags/factory-pre-1.0", check=False).strip() == tip
            and git(state_root, "rev-parse", "refs/heads/factory-artifacts") == tip
        )

    return root, [unmoved]


def _prep_partial_mount(tmp_path):
    root = legacy_project(tmp_path)
    import shutil as shutil_mod

    shutil_mod.rmtree(root / ".factory")
    (root / ".factory").mkdir()
    (root / ".factory" / "half.md").write_text("half a state\n", encoding="utf-8")
    return root, []


def _prep_one_point_oh(tmp_path):
    root = legacy_project(tmp_path)
    (root / ".factory" / "factory.toml").write_text("schema = 1\n")
    git(root / ".factory", "add", "-A")
    git(root / ".factory", "commit", "-qm", "vsdd: factory.toml")
    return root, []


def _prep_one_point_oh_dirty(tmp_path):
    """A 1.0 project -- here the init --fresh shape, the state branch parked
    where init --fresh leaves it -- with ordinary uncommitted work between
    flushes; no commit may be made by the refused run."""
    root = legacy_project(tmp_path)
    (root / ".factory" / "factory.toml").write_text("schema = 1\n")
    git(root / ".factory", "add", "-A")
    git(root / ".factory", "commit", "-qm", "vsdd: factory.toml")
    (root / ".factory" / "notes.md").write_text("thinking\n")
    tip = git(root, "rev-parse", "refs/heads/factory-artifacts")

    def unmoved(state_root):
        return git(state_root, "rev-parse", "refs/heads/factory-artifacts") == tip

    return root, [unmoved]


def _prep_no_state_md_at_tip(tmp_path):
    """The 1.0 refusal's second clause (widen-importer-r6-C2-1): the
    deletion of STATE.md is committed, so the tip's tree holds no STATE.md
    while the mount sits clean -- the shape the probe reads as no pre-1.0
    state; no commit may be made by the refused run."""
    root = legacy_project(tmp_path)
    git(root / ".factory", "rm", "-q", "STATE.md")
    git(root / ".factory", "commit", "-qm", "vsdd test: drop STATE.md")
    tip = git(root, "rev-parse", "refs/heads/factory-artifacts")

    def unmoved(state_root):
        return git(state_root, "rev-parse", "refs/heads/factory-artifacts") == tip

    return root, [unmoved]


def _prep_dirt(tmp_path):
    root = legacy_project(tmp_path)
    (root / ".factory" / "dirty.md").write_text("work\n")
    return root, []


def _prep_tag_elsewhere(tmp_path):
    root = legacy_project(tmp_path)
    tip = git(root, "rev-parse", "refs/heads/factory-artifacts")
    other = git(root, "commit-tree", git(root, "rev-parse", "HEAD^{tree}"),
                "--no-gpg-sign", "-m", "other")
    git(root, "update-ref", "refs/tags/factory-pre-1.0", other, "")

    def unmoved(state_root):
        return (
            git(state_root, "rev-parse", "refs/heads/factory-artifacts") == tip
            and git(state_root, "rev-parse", "--verify", "--quiet",
                    "refs/tags/factory-pre-1.0", check=False).strip() == other
        )

    return root, [unmoved]


def _prep_busy(tmp_path):
    from vsdd.state.store import locked

    root = legacy_project(tmp_path)
    tip = git(root, "rev-parse", "refs/heads/factory-artifacts")
    released = threading.Event()
    release = threading.Event()

    def hold():
        with locked(root, "flush.lock"):
            released.set()
            release.wait(60.0)  # the state-busy row's hold

    worker = threading.Thread(target=hold)
    worker.start()
    assert released.wait(60.0), "the holder never took the lock"
    _BUSY_HOLDERS[id(root)] = (worker, release)

    def unmoved(state_root):
        return git(state_root, "rev-parse", "refs/heads/factory-artifacts") == tip

    return root, [unmoved]


def _prep_stranger(tmp_path):
    root = legacy_project(tmp_path)
    stranger = root / ".git" / "vsdd-import"
    stranger.mkdir(parents=True, exist_ok=True)
    (stranger / "owner.json").write_text('{"owner": "someone else"}')
    return root, []


_BUSY_HOLDERS = {}


def _pruned_mount_away(root):
    """The mount a kill leaves gone, forgotten by the repository too."""
    import shutil as shutil_mod

    shutil_mod.rmtree(root / ".factory")
    git(root, "worktree", "prune")
    return root


REFUSALS = (
    {
        "name": "no-repository-root",
        "prepare": _prep_plain_root,
        "message": "not a repository root",
        "guards": (lambda root: not (root / ".factory").exists(),),
        "remedy": "",
        "reason": "choosing the repository's own root is the person's; the message names the place",
        "after": None,
        "words": ("--dry-run",),
        "environ": None,
        "tty": True,
    },
    {
        "name": "no-git-identity",
        "prepare": _prep_no_identity,
        "message": "git has no committer identity",
        "guards": (lambda root: not (root / ".factory" / "local").exists(),),
        "remedy": "git config user.name Factory Test"
                  " && git config user.email factory@example.test",
        "reason": "",
        "after": _planned_again,
        "words": ("--dry-run",),
        "environ": {"GIT_CONFIG_GLOBAL": "/dev/null"},
        "tty": True,
    },
    {
        "name": "no-state-branch",
        "prepare": _prep_no_state_branch,
        "message": "no pre-1.0 state here (no factory-artifacts branch)",
        "guards": (lambda root: not (root / ".factory").exists(),),
        "remedy": "vsdd init --fresh",
        "reason": "",
        "after": _init_answers_ready,
        "words": ("--dry-run",),
        "environ": None,
        "tty": True,
    },
    {
        "name": "unmounted-legacy",
        "prepare": _prep_unmounted,
        "message": _M3_TEXT,
        "guards": (lambda root: not (root / ".factory").exists(),),
        "remedy": _M3_REMEDY,
        "reason": "",
        "after": _planned_again,
        "words": ("--dry-run",),
        "environ": None,
        "tty": True,
    },
    {
        # a fresh clone whose old state was pushed: the branch stands on the
        # remote only, and init names the import there
        # (widen-importer-r4-C2-1)
        "name": "unmounted-remote-only",
        "prepare": _prep_unmounted_remote_only,
        "message": _M3_TEXT,
        "guards": (
            lambda root: (
                not (root / ".factory").exists()
                and bool(git(root, "rev-parse", "--verify", "--quiet",
                             "refs/remotes/origin/factory-artifacts", check=False).strip())
            ),
        ),
        "remedy": _M3_REMEDY,
        "reason": "",
        "after": _planned_again,
        "words": ("--dry-run",),
        "environ": None,
        "tty": True,
    },
    {
        # the state a kill after the tag leaves, its mount gone
        # (WR-importer-C1-3): the run refuses before the lock, the branch
        # stands unmoved under its tag, and M3's remedy, run as printed,
        # lets the next import answer finished
        "name": "unmounted-tagged",
        "prepare": _prep_unmounted_tagged,
        "message": _M3_TEXT,
        "guards": (),  # the branch guard rides in the prepare's own
        "remedy": _M3_REMEDY,
        "reason": "",
        "after": _finishes_again,
        "words": ("--dry-run",),
        "environ": None,
        "tty": True,
    },
    {
        # the plain directory gets its own message and a remedy that can be
        # run as printed (WR-importer-C1-3): the worktree add alone fails
        # with "fatal: '.factory' already exists", so the message first
        # moves the stray aside, and the next dry run answers planned
        "name": "partial-mount",
        "prepare": _prep_partial_mount,
        "message": _M3_PLAIN_TEXT,
        "guards": (
            lambda root: (
                (root / ".factory" / "half.md").read_text() == "half a state\n"
                and not (root / ".factory" / "local").exists()
            ),
        ),
        "remedy": "mv .factory '.factory.aside' && git worktree prune"
                  " && " + _M3_REMEDY,
        "reason": "",
        "after": _planned_again,
        "words": ("--dry-run",),
        "environ": None,
        "tty": True,
    },
    {
        "name": "1.0-no-tag",
        "prepare": _prep_one_point_oh,
        "message": "no pre-1.0 state here to import",
        "guards": (lambda root: not (root / ".factory" / "local").exists(),),
        "remedy": "",
        "reason": "the refusal is final: a 1.0 project runs as it is, the message says so",
        "after": None,
        "words": ("--dry-run",),
        "environ": None,
        "tty": True,
    },
    {
        # the 1.0 refusal precedes the blocked check (widen-importer-r3-C1-1):
        # an init --fresh project, or the 1.0 prep, with an untracked file in
        # .factory is refused as 1.0, exit 2, with no commit made and nothing
        # under .factory/local -- never blocked toward M1, whose remedy would
        # commit on the 1.0 state branch outside a flush and then be refused
        # as 1.0 at the next run anyway
        "name": "1.0-no-tag-dirty",
        "prepare": _prep_one_point_oh_dirty,
        "message": "no pre-1.0 state here to import",
        "guards": (
            lambda root: (
                not (root / ".factory" / "local").exists()
                and (root / ".factory" / "notes.md").read_text() == "thinking\n"
            ),
        ),
        "remedy": "",
        "reason": "the refusal is final: a 1.0 project runs as it is, the message says so",
        "after": None,
        "words": ("--dry-run",),
        "environ": None,
        "tty": True,
    },
    {
        # the second clause of the same refusal (widen-importer-r6-C2-1):
        # the tip's tree holds no STATE.md, the deletion committed -- the
        # break drops `or "STATE.md" not in names` from _check_legacy_mount
        # and this run then answers exit 0 planned, an import of a tree the
        # probe calls no pre-1.0 state
        "name": "no-state-md-at-tip",
        "prepare": _prep_no_state_md_at_tip,
        "message": "no pre-1.0 state here to import",
        "guards": (lambda root: not (root / ".factory" / "local").exists(),),
        "remedy": "",
        "reason": "the refusal is final: a 1.0 project runs as it is, the message says so",
        "after": None,
        "words": ("--dry-run",),
        "environ": None,
        "tty": True,
    },
    {
        "name": "blocked-uncommitted",
        "prepare": _prep_dirt,
        "message": "the old state has 1 uncommitted file(s): dirty.md; "
                   "commit them in .factory and run again",
        "guards": (lambda root: not (root / ".factory" / "local").exists(),),
        "remedy": "git -C .factory add -A && git -C .factory commit -qm 'the dirt'",
        "reason": "",
        "after": _imports_with_no_local,
        "words": (),
        "environ": None,
        "tty": True,
    },
    {
        "name": "tag-elsewhere",
        "prepare": _prep_tag_elsewhere,
        "message": "not the old state's tip",
        "guards": (),  # the branch guard is the prepare's, over the tip it captured
        "remedy": "git tag -d factory-pre-1.0",
        "reason": "",
        "after": _imports_with_no_local,
        "words": (),
        "environ": None,
        "tty": True,
    },
    {
        "name": "state-busy",
        "prepare": _prep_busy,
        "message": "state is busy; run again",
        "guards": (),  # the branch guard is the prepare's
        "remedy": "",
        "reason": "the remedy is the holder releasing the lock: no command runs it",
        "after": _planned_after_release,
        "words": ("--dry-run",),
        "environ": None,
        "tty": True,
    },
    {
        "name": "stranger-work-directory",
        "prepare": _prep_stranger,
        "message": "is not the import's work directory; move it aside",
        "guards": (
            lambda root: (
                json.loads(
                    (root / ".git" / "vsdd-import" / "owner.json").read_text()
                )["owner"] == "someone else"
            ),
        ),
        "remedy": "",
        "reason": "moving .git/vsdd-import aside is the person's: its contents are theirs to judge",
        "after": _finish_after_the_stranger_steps_aside,
        "words": (),
        "environ": None,
        "tty": True,
    },
    {
        "name": "no-terminal",
        "prepare": _prep_plain_project,
        "message": "terminal",
        "guards": (lambda root: not (root / ".factory" / "local").exists(),),
        "remedy": "",
        "reason": "typing the import in a terminal is the person's own act (C3 holds that leg)",
        "after": None,
        "words": (),
        "environ": None,
        "tty": False,
    },
)


@pytest.mark.parametrize("row", REFUSALS, ids=lambda row: row["name"])
def test_c4_the_refusal_table_holds_and_its_remedies_run(tmp_path, monkeypatch, row):
    """One table of the command's refusals (WR-importer-C1-3): each row
    brings a scratch project to the state, runs the import and sees the
    refusal with nothing written beyond what the row says, runs the remedy
    text itself through sh as a person would type it, and sees the next
    import go on. A remedy that needs a choice only a person can make is
    marked in the table with the reason, and the test asserts the text and
    stops there."""
    for key, value in (row["environ"] or {}).items():
        monkeypatch.setenv(key, value)  # git itself reads the process env
    root, extra_guards = row["prepare"](tmp_path)
    code, data = run_import(root, *row["words"], "--json",
                            environ_extra=row["environ"], tty=row["tty"])
    if row["name"] == "blocked-uncommitted":
        assert code == 1 and data["state"] == "blocked", (data, row["name"])
        assert row["message"] in data["next"], (data, row["name"])
    else:
        assert code == 2, (data, row["name"])
        assert row["message"] in (data.get("error") or ""), (data, row["name"])
    for guard in (*row["guards"], *extra_guards):
        assert guard(root), row["name"]
    if row["remedy"]:
        done = _sh(row["remedy"], root)
        assert done.returncode == 0, (done.stderr, row["name"])
    if row["after"] is not None:
        row["after"](root)


def _sh(remedy, root):
    """A remedy as a person types it: through sh, in the project's root,
    with the plugin's ``vsdd`` on the path and the terminal a person sits
    at -- the person-only commands take a real standard input."""
    import pty

    env = dict(os.environ)
    env["PATH"] = str(_BIN_DIR) + os.pathsep + env.get("PATH", "")
    env["HOME"] = str(root.parent)
    env.pop("GIT_CONFIG_GLOBAL", None)
    master, slave = pty.openpty()
    try:
        return subprocess.run(["sh", "-c", remedy], cwd=root, env=env,
                              stdin=slave, capture_output=True, text=True)
    finally:
        os.close(master)
        os.close(slave)


# ------------------------------------------ the shapes of what stands at the mount --


def _make_no_mount(root):
    pass  # the mount was removed and pruned: nothing stands at the path


def _make_empty_directory(root):
    (root / ".factory").mkdir()


def _make_directory_with_files(root):
    (root / ".factory").mkdir()
    (root / ".factory" / "half.md").write_text("half a state\n", encoding="utf-8")


def _make_regular_file(root):
    (root / ".factory").write_text("not a directory\n", encoding="utf-8")


def _make_dangling_link(root):
    os.symlink("/nonexistent/where", root / ".factory")


def _make_link_to_directory(root):
    (root / "elsewhere").mkdir()
    (root / "elsewhere" / "mark.txt").write_text("elsewhere\n", encoding="utf-8")
    os.symlink(root / "elsewhere", root / ".factory")


def _aside_file(root):
    (root / ".factory.aside").write_text("earlier aside\n", encoding="utf-8")


def _aside_directory(root):
    (root / ".factory.aside").mkdir()
    (root / ".factory.aside" / "earlier.md").write_text("earlier\n", encoding="utf-8")


def _aside_keeps_its_own(root, aside):
    if aside is _aside_file:
        return (
            (root / ".factory.aside").is_file()
            and (root / ".factory.aside").read_text(encoding="utf-8") == "earlier aside\n"
        )
    return (root / ".factory.aside" / "earlier.md").read_text(encoding="utf-8") == "earlier\n"


def _printed_remedy(error: str) -> str:
    """The command the printed refusal gives, joined as a person types it:
    the message's own words, never a retelling."""
    move, separator, rest = error.partition(
        ", then, in your own terminal: run ")
    if not separator:
        return error.partition(": run ")[2]
    command = move.rpartition("(")[2]
    return command[:-1] + " && " + rest


# The registration-shaped rows (WR-importer-C1-3, the fifth check): the
# foreign worktree at the mount path and the state branch mounted elsewhere
# take the one general refusal -- the two reads cannot see submodules, whose
# worktree move exits 128, so no command is printed for them at all.


def _registered_branch_of(root, path=".factory"):
    """The branch the path is registered to, from git's own listing."""
    text = git(root, "worktree", "list", "--porcelain")
    current = None
    for line in text.splitlines():
        if line.startswith("worktree "):
            current = line[len("worktree "):]
        elif line.startswith("branch ") and current == str(root / path):
            return line[len("branch "):]
    return ""


def _make_foreign_other(root):
    """Part (a) of the check: a registered worktree of another branch takes
    the mount path; its work stays put and its registration with it. The
    runner has pruned the state mount, so the path is free."""
    git(root, "branch", "other", "develop")
    git(root, "worktree", "add", "-q", str(root / ".factory"), "other")


def _make_foreign_side(root):
    """Part (b) of the check: a new branch at the state's own commit takes
    the mount path."""
    git(root, "worktree", "add", "-q", "-b", "side", str(root / ".factory"),
        "factory-artifacts")


def _make_mounted_elsewhere(root):
    """Part (d) of the check: the state branch registered at another live
    path, nothing at .factory."""
    away = root.parent / "elsewhere-mounted"
    git(root, "worktree", "add", "-q", str(root / ".factory"), "factory-artifacts")
    git(root, "worktree", "move", str(root / ".factory"), str(away))


def _make_unreadable(root):
    """Part (e) of the check: a directory at the path the run may not
    read."""
    (root / ".factory").mkdir()
    (root / ".factory" / "junk.txt").write_text("stray\n", encoding="utf-8")
    os.chmod(root / ".factory", 0)


def _make_stale_pointer(root):
    """Part (c) of the check: the registration pruned by hand, the mount
    and its pointer left in place -- a probe of the pointer alone reads a
    dead mount as the state's."""
    import shutil as shutil_mod

    git(root, "worktree", "add", "-q", str(root / ".factory"), "factory-artifacts")
    registrations = root / ".git" / "worktrees"
    names = sorted(entry.name for entry in registrations.iterdir())
    shutil_mod.rmtree(registrations / names[0])


_MOUNT_SHAPES = (
    # One row per shape of what stands at the mount of a legacy project
    # (WR-importer-C1-3): the refusal is chosen by whether anything stands
    # at the path, so a regular file and a dangling link ride with the
    # directories into the move-aside message -- the shapes the older,
    # is_dir-chosen wording left with a remedy that exits 128 -- and each
    # move-aside shape once more with a .factory.aside already there, a
    # file in one row and a directory in another, its target .factory.aside-2.
    {
        "name": "nothing",
        "make": _make_no_mount,
        "stands": lambda root: not os.path.lexists(root / ".factory"),
        "moved": lambda root, target: True,
    },
    {
        "name": "empty-directory",
        "make": _make_empty_directory,
        "stands": lambda root: (
            (root / ".factory").is_dir() and not any((root / ".factory").iterdir())
        ),
        "moved": lambda root, target: (
            (root / target).is_dir() and not any((root / target).iterdir())
        ),
    },
    {
        "name": "empty-directory-aside-file",
        "make": _make_empty_directory,
        "aside": _aside_file,
        "stands": lambda root: (
            (root / ".factory").is_dir() and not any((root / ".factory").iterdir())
        ),
        "moved": lambda root, target: (
            (root / target).is_dir() and not any((root / target).iterdir())
        ),
    },
    {
        "name": "directory-with-files",
        "make": _make_directory_with_files,
        "stands": lambda root: (
            (root / ".factory" / "half.md").read_text(encoding="utf-8") == "half a state\n"
            and not (root / ".factory" / "local").exists()
        ),
        "moved": lambda root, target: (
            (root / target / "half.md").read_text(encoding="utf-8") == "half a state\n"
        ),
    },
    {
        "name": "directory-with-files-aside-directory",
        "make": _make_directory_with_files,
        "aside": _aside_directory,
        "stands": lambda root: (
            (root / ".factory" / "half.md").read_text(encoding="utf-8") == "half a state\n"
            and not (root / ".factory" / "local").exists()
        ),
        "moved": lambda root, target: (
            (root / target / "half.md").read_text(encoding="utf-8") == "half a state\n"
        ),
    },
    {
        "name": "regular-file",
        "make": _make_regular_file,
        "stands": lambda root: (
            (root / ".factory").is_file()
            and (root / ".factory").read_text(encoding="utf-8") == "not a directory\n"
        ),
        "moved": lambda root, target: (
            (root / target).is_file()
            and (root / target).read_text(encoding="utf-8") == "not a directory\n"
        ),
    },
    {
        "name": "regular-file-aside-directory",
        "make": _make_regular_file,
        "aside": _aside_directory,
        "stands": lambda root: (
            (root / ".factory").is_file()
            and (root / ".factory").read_text(encoding="utf-8") == "not a directory\n"
        ),
        "moved": lambda root, target: (
            (root / target).is_file()
            and (root / target).read_text(encoding="utf-8") == "not a directory\n"
        ),
    },
    {
        "name": "dangling-link",
        "make": _make_dangling_link,
        "stands": lambda root: (
            os.path.islink(root / ".factory") and not os.path.exists(root / ".factory")
        ),
        "moved": lambda root, target: (
            os.path.islink(root / target) and not os.path.exists(root / target)
        ),
    },
    {
        "name": "dangling-link-aside-file",
        "make": _make_dangling_link,
        "aside": _aside_file,
        "stands": lambda root: (
            os.path.islink(root / ".factory") and not os.path.exists(root / ".factory")
        ),
        "moved": lambda root, target: (
            os.path.islink(root / target) and not os.path.exists(root / target)
        ),
    },
    {
        "name": "link-to-directory",
        "make": _make_link_to_directory,
        "stands": lambda root: os.path.islink(root / ".factory"),
        "moved": lambda root, target: (
            os.path.islink(root / target)
            and (root / target / "mark.txt").is_file()
        ),
    },
    {
        "name": "link-to-directory-aside-directory",
        "make": _make_link_to_directory,
        "aside": _aside_directory,
        "stands": lambda root: os.path.islink(root / ".factory"),
        "moved": lambda root, target: (
            os.path.islink(root / target)
            and (root / target / "mark.txt").is_file()
        ),
    },
    # Parts (a) to (e) of the check (WR-importer-C1-3): the mount judged by
    # the registration git records, not by a file under .factory, so a
    # foreign branch's worktree is no state mount. Its refusal moves the
    # worktree aside with its registration -- its work kept, still listed --
    # and mounts the state branch in its place; the branch registered
    # elsewhere is moved back; a directory the run may not read moves aside
    # like any stray.
    {
        "name": "foreign-worktree-other",
        "make": _make_foreign_other,
        "error": lambda root: _general_at(
            "a directory with a .git entry stands at .factory"
        ),
        "stands": lambda root: (
            (root / ".factory" / "README.md").is_file()
            and _registered_branch_of(root) == "refs/heads/other"
            and not (root / ".factory" / "local").exists()
        ),
        "moved": lambda root, target: (
            _registered_branch_of(root) == "refs/heads/other"
            and (root / ".factory" / "README.md").is_file()
        ),
        "listed": lambda root: (
            "branch refs/heads/other" in git(root, "worktree", "list", "--porcelain")
        ),
    },
    {
        "name": "foreign-worktree-side",
        "make": _make_foreign_side,
        "error": lambda root: _general_at(
            "a directory with a .git entry stands at .factory"
        ),
        "stands": lambda root: (
            (root / ".factory" / "STATE.md").is_file()
            and _registered_branch_of(root) == "refs/heads/side"
            and not (root / ".factory" / "local").exists()
        ),
        "moved": lambda root, target: (
            _registered_branch_of(root) == "refs/heads/side"
            and (root / ".factory" / "STATE.md").is_file()
        ),
        "listed": lambda root: (
            "branch refs/heads/side" in git(root, "worktree", "list", "--porcelain")
        ),
    },
    {
        "name": "mounted-elsewhere",
        "make": _make_mounted_elsewhere,
        "error": lambda root: (
            f"{_GEN_PREFIX}nothing stands at .factory; "
            f"git lists the state branch at {root.parent / 'elsewhere-mounted'}"
            f"{_GEN_MIDDLE}"
        ),
        "stands": lambda root: (
            not os.path.lexists(root / ".factory")
            and not (root / ".git" / "vsdd-import").exists()
        ),
        "moved": lambda root, target: (
            _registered_branch_of(
                root, str(root.parent / "elsewhere-mounted")
            ) == "refs/heads/factory-artifacts"
        ),
        "listed": lambda root: (
            "branch refs/heads/factory-artifacts"
            in git(root, "worktree", "list", "--porcelain")
        ),
    },
    {
        # the ruling of round 5: what the run cannot read it does not guess
        # at -- the unreadable directory takes the general refusal, whole,
        # and nothing of it is moved by a printed command
        "name": "unreadable-directory",
        "make": _make_unreadable,
        "error": lambda root: _general_at("what stands at .factory cannot be read"),
        "stands": lambda root: (
            # os.path.exists, not pathlib's: a path below a directory
            # without search permission answers False here on every
            # supported Python, where pathlib's exists() raises
            # PermissionError from 3.11 to 3.13 (ORCH-102)
            (os.stat(root / ".factory").st_mode & 0o222) == 0
            and not os.path.exists(root / ".factory" / "local")
        ),
        "moved": lambda root, target: os.path.isdir(root / ".factory"),
        "cleanup": lambda root: os.chmod(root / ".factory", 0o755),
    },
    {
        # the ruling of round 5: a directory whose .git entry names a
        # registration git's list does not hold is never moved by a printed
        # command -- the general refusal
        "name": "stale-pointer",
        "make": _make_stale_pointer,
        "error": lambda root: _general_at(
            "a directory with a .git entry stands at .factory"
        ),
        "stands": lambda root: (
            (root / ".factory" / "STATE.md").is_file()
            and not any((root / ".git" / "worktrees").iterdir())
            and not (root / ".factory" / "local").exists()
        ),
        "moved": lambda root, target: (
            (root / ".factory" / "STATE.md").is_file()
        ),
    },
)


@pytest.mark.parametrize("row", _MOUNT_SHAPES, ids=lambda row: row["name"])
def test_c4_every_mount_shape_refuses_and_its_printed_remedy_runs(tmp_path, row):
    """The mount refusal is chosen by what git records and by whether
    anything at all stands at .factory, not by whether a directory does
    (WR-importer-C1-3): the run refuses with exit 2 and writes nothing; the
    remedy text, taken from the printed message and run through sh exactly
    as printed, exits 0; what stood at .factory sits at the target the
    message named with its content, an earlier .factory.aside keeps its
    own, another branch's worktree stays registered with its files, and the
    next dry run answers planned."""
    root = _pruned_mount_away(legacy_project(tmp_path))
    row["make"](root)
    aside = row.get("aside")
    if aside is not None:
        aside(root)
    target = ".factory.aside-2" if aside is not None else ".factory.aside"
    expected = row["error"](root) if row.get("error") else (
        _M3_TEXT if row["name"] == "nothing" else _m3_move_aside(target)
    )
    code, refused = run_import(root, "--dry-run", "--json")
    assert code == 2, refused
    assert refused["error"] == expected, refused
    assert row["stands"](root), row["name"]  # the refusal wrote nothing
    remedy = _printed_remedy(refused["error"])
    if remedy:
        done = _sh(remedy, root)
        assert done.returncode == 0, (done.stderr, row["name"])
    if row["name"] != "nothing":
        assert row["moved"](root, target), row["name"]
    if aside is not None:
        assert _aside_keeps_its_own(root, aside), row["name"]
    if row.get("listed"):
        assert row["listed"](root), row["name"]
    if row.get("cleanup"):
        row["cleanup"](root)
    if remedy:
        _planned_again(root)


# ------------------------------------------------- the guards of the reads --
#
# Part (5) of the fifth check (WR-importer-C1-3): each guard of the reads
# takes the one general refusal, whole -- an unknown field of a worktree
# record, a record of another form, and git failing to answer for the
# records or the tracking refs.

def _general_refusal_text(root: Path, at_phrase: str) -> str:
    """The whole general refusal, as the applier builds it from the facts."""
    from vsdd.state.imports.apply import _GIT_SILENT, _general_refusal

    return _general_refusal(at_phrase, _GIT_SILENT)


def _stub_records(monkeypatch, records_text: str) -> None:
    """Stub the git reads of _mount_refusal: the worktree list answers with
    the given record text, everything else with the empty string."""
    from vsdd.state.imports import apply as apply_mod

    def fake(root, *args, **kwargs):
        if args[0] == "worktree" and args[1] == "list":
            return records_text
        return ""

    monkeypatch.setattr(apply_mod, "run_git", fake)


def test_c5_an_unknown_field_takes_the_general_refusal(tmp_path, monkeypatch):
    from vsdd.state.imports import apply as apply_mod

    root = _pruned_mount_away(legacy_project(tmp_path))
    sha = git(root, "rev-parse", "HEAD")
    _stub_records(monkeypatch, f"worktree {root}\0HEAD {sha}\0"
                               f"branch refs/heads/develop\0elapsed 2\0")
    expected = _general_refusal_text(root, "nothing stands at .factory")
    assert apply_mod._mount_refusal(root) == expected


def test_c5_a_record_of_another_form_takes_the_general_refusal(tmp_path, monkeypatch):
    from vsdd.state.imports import apply as apply_mod

    root = _pruned_mount_away(legacy_project(tmp_path))
    sha = git(root, "rev-parse", "HEAD")
    _stub_records(monkeypatch, f"HEAD {sha}\0branch refs/heads/develop\0")
    expected = _general_refusal_text(root, "nothing stands at .factory")
    assert apply_mod._mount_refusal(root) == expected


def test_c5_git_failing_on_the_tracking_refs_takes_the_general_refusal(
    tmp_path, monkeypatch
):
    from vsdd.state.gitrun import GitError
    from vsdd.state.imports import apply as apply_mod

    root = _pruned_mount_away(legacy_project(tmp_path))
    real = apply_mod.run_git

    def fake(the_root, *args, **kwargs):
        if args[0] == "for-each-ref":
            raise GitError("for-each-ref exploded", 128, "boom")
        return real(the_root, *args, **kwargs)

    monkeypatch.setattr(apply_mod, "run_git", fake)
    expected = _general_refusal_text(root, "nothing stands at .factory")
    assert apply_mod._mount_refusal(root) == expected


def test_c5_git_failing_on_the_worktree_list_takes_the_general_refusal(
    tmp_path, monkeypatch
):
    from vsdd.state.gitrun import GitError
    from vsdd.state.imports import apply as apply_mod

    root = _pruned_mount_away(legacy_project(tmp_path))
    real = apply_mod.run_git

    def fake(the_root, *args, **kwargs):
        if args[0] == "worktree" and args[1] == "list":
            raise GitError("worktree list exploded", 128, "boom")
        return real(the_root, *args, **kwargs)

    monkeypatch.setattr(apply_mod, "run_git", fake)
    expected = _general_refusal_text(root, "nothing stands at .factory")
    assert apply_mod._mount_refusal(root) == expected


def test_c5_the_no_state_reader_failing_on_the_remotes_takes_the_general_refusal(
    tmp_path, monkeypatch
):
    """Part (5), the second reader of the remotes' answer
    (WR-importer-C1-3): when the configured-remote read of
    _no_state_branch_refusal fails, the run cannot know the branch is
    absent -- the general refusal, whole, with "git's own lists do not
    answer", never the no-state refusal with init --fresh."""
    from vsdd.state.gitrun import GitError
    from vsdd.state.imports import apply as apply_mod
    from vsdd.state.imports.apply import ImportRefused

    root = _pruned_mount_away(legacy_project(tmp_path))

    def boom(the_root):
        raise GitError("state_remotes exploded", 128, "boom")

    monkeypatch.setattr(apply_mod, "state_remotes", boom)
    expected = _general_refusal_text(root, "nothing stands at .factory")
    with pytest.raises(ImportRefused) as exc:
        apply_mod._no_state_branch_refusal(root)
    assert str(exc.value) == expected, str(exc.value)
    assert "git's own lists do not answer" in str(exc.value)


def test_c5_the_no_state_reader_failing_on_the_tracking_refs_takes_the_general_refusal(
    tmp_path, monkeypatch
):
    """Part (5), the second reader's for-each-ref leg (WR-importer-C1-3):
    the tracking-ref read failing is git's lists not answering -- the
    general refusal, whole, never the no-state refusal."""
    from vsdd.state.gitrun import GitError
    from vsdd.state.imports import apply as apply_mod
    from vsdd.state.imports.apply import ImportRefused

    root = _pruned_mount_away(legacy_project(tmp_path))
    real = apply_mod.run_git

    def fake(the_root, *args, **kwargs):
        if args[0] == "for-each-ref":
            raise GitError("for-each-ref exploded", 128, "boom")
        return real(the_root, *args, **kwargs)

    monkeypatch.setattr(apply_mod, "run_git", fake)
    expected = _general_refusal_text(root, "nothing stands at .factory")
    with pytest.raises(ImportRefused) as exc:
        apply_mod._no_state_branch_refusal(root)
    assert str(exc.value) == expected, str(exc.value)
    assert "git's own lists do not answer" in str(exc.value)


# ------------------------------------ the generated table of the mount refusal ---
#
# WR-importer-C1-3, the ruling of round 5: the refusal prints a command only
# for a row of one closed table in apply.py, and every other combination of
# facts gets the one general refusal. The test below is that table's
# differentials: the rows are the product of what stands at .factory, where
# the state branch is, and what else git lists -- three lists, built, not
# typed case by case -- minus the combinations that cannot be made, named
# with the reason (widen-importer-r5-C2-1, the ruling of round 6).


def _snap_tree(base):
    """Every regular file and symlink under ``base`` as {path: bytes}; None
    when ``base`` is no directory or cannot be read."""
    base = Path(base)
    if not os.path.isdir(base):
        return None
    out = {}
    for path in sorted(base.rglob("*")):
        rel = str(path.relative_to(base))
        if path.is_symlink():
            out[rel + "@"] = os.readlink(path).encode("utf-8")
        elif path.is_file():
            out[rel] = path.read_bytes()
    return out


def _records(root):
    """``git worktree list --porcelain`` as a list of dicts, stringly."""
    out = []
    current = None
    for line in git(root, "worktree", "list", "--porcelain").splitlines():
        if line.startswith("worktree "):
            current = {"worktree": line[len("worktree "):]}
            out.append(current)
        elif current is not None and line.strip():
            key, _, value = line.partition(" ")
            current[key] = value
    return out


def _head_map(root):
    """{path: (sha, 'branch' or '')} of the worktrees with a live directory."""
    return {
        r["worktree"]: (r.get("HEAD", ""), r.get("branch", ""))
        for r in _records(root)
        if os.path.lexists(r["worktree"])
    }


def _tip_of(root):
    return git(root, "rev-parse", "--verify", "--quiet",
               "refs/heads/factory-artifacts", check=False).strip()


# -- the two lists ------------------------------------------------------------

def _shape_nothing(root, ctx):
    pass


def _shape_empty_directory(root, ctx):
    (root / ".factory").mkdir()


def _shape_directory_with_files(root, ctx):
    (root / ".factory").mkdir()
    (root / ".factory" / "half.md").write_text("half a state\n", encoding="utf-8")


def _shape_regular_file(root, ctx):
    (root / ".factory").write_text("not a directory\n", encoding="utf-8")


def _shape_dangling_link(root, ctx):
    os.symlink("/nonexistent/where", root / ".factory")


def _shape_unreadable_directory(root, ctx):
    (root / ".factory").mkdir()
    (root / ".factory" / "junk.txt").write_text("stray\n", encoding="utf-8")
    os.chmod(root / ".factory", 0)
    ctx["cleanup"] = lambda: os.chmod(root / ".factory", 0o755)


def _shape_stale_pointer(root, ctx):
    """A directory whose .git pointer names a registration that was pruned
    by hand: the facts the probe alone lies about (WR-importer-C1-3)."""
    git(root, "worktree", "add", "-q", "--detach", str(root / ".factory"), ctx["tip"])
    registrations = root / ".git" / "worktrees"
    names = sorted(entry.name for entry in registrations.iterdir())
    import shutil as shutil_mod

    shutil_mod.rmtree(registrations / names[0])


def _shape_foreign_worktree(root, ctx):
    git(root, "branch", "-q", "other", "develop")
    git(root, "worktree", "add", "-q", str(root / ".factory"), "other")


def _shape_foreign_locked(root, ctx):
    _shape_foreign_worktree(root, ctx)
    git(root, "worktree", "lock", str(root / ".factory"))


def _shape_relative_paths(root, ctx):
    git(root, "branch", "-q", "rel", "develop")
    git(root, "-c", "worktree.useRelativePaths=true", "worktree", "add", "-q",
        str(root / ".factory"), "rel")


def _shape_detached_with_commit(root, ctx):
    git(root, "worktree", "add", "-q", "--detach", str(root / ".factory"), "develop")
    (root / ".factory" / "own.md").write_text("a commit of its own\n", encoding="utf-8")
    git(root / ".factory", "add", "-A")
    git(root / ".factory", "commit", "-qm", "vsdd test: detached work")


def _shape_another_repository(root, ctx):
    import subprocess as sp

    other = root.parent / "second-repository"
    sp.run(["git", "init", "-q", "-b", "main", str(other)], check=True, capture_output=True)
    sp.run(["git", "config", "user.email", "factory@example.test"], cwd=other, check=True,
           capture_output=True)
    sp.run(["git", "config", "user.name", "Factory Test"], cwd=other, check=True,
           capture_output=True)
    (other / "seed.md").write_text("another repo\n", encoding="utf-8")
    sp.run(["git", "add", "-A"], cwd=other, check=True, capture_output=True)
    sp.run(["git", "commit", "-qm", "seed"], cwd=other, check=True, capture_output=True)
    sp.run(["git", "worktree", "add", "-q", "--detach", str(root / ".factory"), "main"],
           cwd=other, check=True, capture_output=True)


def _shape_nested_worktree(root, ctx):
    """A worktree registered under the mount path (the fifth check, part 1):
    the stray's move-aside carries it from its registration and the remedy's
    prune forgets it, its detached commit unreachable."""
    (root / ".factory").mkdir()
    git(root, "worktree", "add", "-q", "--detach",
        str(root / ".factory" / "inner"), ctx["tip"])
    (root / ".factory" / "inner" / "note.md").write_text("nested\n", encoding="utf-8")


def _shape_link_to_pointer_dir(root, ctx):
    """A link at the mount path whose target holds a .git entry (the fifth
    check, part 3): the run reads through the link or not at all -- the
    target's pointer names a registration git's list does not hold, a stale
    pointer like a moved-aside mount's -- and a stray carrying a .git entry
    is never moved aside by a printed command: the general refusal."""
    holder = root / "pointer-holder"
    holder.mkdir()
    (holder / ".git").write_text(
        f"gitdir: {root / '.git' / 'worktrees' / '-factory-gone'}\n",
        encoding="utf-8",
    )
    os.symlink(holder, root / ".factory")


def _shape_foreign_with_submodule(root, ctx):
    """A worktree of another branch at the mount path, holding a submodule
    (the fifth check, part 4): a fact neither read -- the stat of .factory
    nor git's record list -- can see, and `git worktree move` exits 128
    on it."""
    import subprocess as sp

    source = ctx["tmp_path"] / "mod-source"
    sp.run(["git", "init", "-q", "-b", "main", str(source)], check=True,
           capture_output=True)
    sp.run(["git", "config", "user.email", "factory@example.test"], cwd=source,
           check=True, capture_output=True)
    sp.run(["git", "config", "user.name", "Factory Test"], cwd=source,
           check=True, capture_output=True)
    (source / "lib.txt").write_text("a module\n", encoding="utf-8")
    sp.run(["git", "add", "-A"], cwd=source, check=True, capture_output=True)
    sp.run(["git", "commit", "-qm", "seed"], cwd=source, check=True, capture_output=True)
    mod_sha = sp.run(["git", "-C", str(source), "rev-parse", "HEAD"], check=True,
                     capture_output=True, text=True).stdout.strip()
    gitmodules = f'[submodule "mod"]\n\tpath = mod\n\turl = {source}\n'
    blob = sp.run(["git", "hash-object", "-w", "--stdin"], cwd=root, input=gitmodules,
                  check=True, capture_output=True, text=True).stdout.strip()
    env = {"GIT_INDEX_FILE": str(ctx["tmp_path"] / "withsub-index")}
    tree = ""
    for command in (
        ["read-tree", "develop"],
        ["update-index", "--add", "--cacheinfo", f"100644,{blob},.gitmodules"],
        ["update-index", "--add", "--cacheinfo", f"160000,{mod_sha},mod"],
        ["write-tree"],
    ):
        done = sp.run(["git", *command], cwd=root, env={**os.environ, **env},
                      check=True, capture_output=True, text=True)
        tree = done.stdout.strip() or tree
    commit = sp.run(["git", "commit-tree", tree, "-p", "develop", "-m", "withsub"],
                    cwd=root, check=True, capture_output=True, text=True).stdout.strip()
    git(root, "update-ref", "refs/heads/withsub", commit)
    git(root, "worktree", "add", "-q", str(root / ".factory"), "withsub")
    sp.run(["git", "-C", str(root / ".factory"), "submodule", "update", "--init", "mod"],
           cwd=root, check=False, capture_output=True)


def _place_local(root, ctx):
    pass


def _place_prunable_at_factory(root, ctx):
    git(root, "worktree", "add", "-q", str(root / ".factory"), "factory-artifacts")
    import shutil as shutil_mod

    shutil_mod.rmtree(root / ".factory")


def _elsewhere(tmp_path):
    away = tmp_path / "elsewhere-mounted"
    return away


def _place_live_elsewhere(root, ctx):
    away = _elsewhere(ctx["tmp_path"])
    git(root, "worktree", "add", "-q", str(away), "factory-artifacts")


def _place_live_elsewhere_locked(root, ctx):
    _place_live_elsewhere(root, ctx)
    git(root, "worktree", "lock", str(_elsewhere(ctx["tmp_path"])))


def _place_gone_elsewhere(root, ctx):
    _place_live_elsewhere(root, ctx)
    import shutil as shutil_mod

    shutil_mod.rmtree(_elsewhere(ctx["tmp_path"]))


def _place_main_worktree(root, ctx):
    git(root, "checkout", "-q", "factory-artifacts")


def _place_one_remote(root, ctx):
    # a configured remote plus its tracking ref, the way a push leaves them
    git(root, "remote", "add", "origin", str(root.parent / "origin.git"))
    git(root, "update-ref", "refs/remotes/origin/factory-artifacts", ctx["tip"])
    git(root, "update-ref", "-d", "refs/heads/factory-artifacts")


def _place_two_remotes(root, ctx):
    _place_one_remote(root, ctx)
    git(root, "update-ref", "refs/remotes/fork/factory-artifacts", ctx["tip"])


def _place_one_remote_slash(root, ctx):
    # a configured remote whose name holds a slash, the way a push to a
    # remote named up/stream leaves them (widen-importer-r4-C2-1): the read
    # is by the configured remotes, never by a glob over ref names
    git(root, "remote", "add", "up/stream", str(root.parent / "origin.git"))
    git(root, "update-ref", "refs/remotes/up/stream/factory-artifacts", ctx["tip"])
    git(root, "update-ref", "-d", "refs/heads/factory-artifacts")


def _place_tracking_ref_no_remote(root, ctx):
    # a tracking ref with no configured remote behind it
    # (widen-importer-r4-C2-1, part 2): the branch's whereabouts the run
    # cannot mount from, so the general refusal
    git(root, "update-ref", "refs/remotes/origin/factory-artifacts", ctx["tip"])
    git(root, "update-ref", "-d", "refs/heads/factory-artifacts")


def _place_second_prunable(root, ctx):
    """A second prunable detached worktree, its directory live (the fifth
    check, part 2): a prune forgets it beside the named records, and the
    commit inside is left on no ref and no worktree HEAD."""
    away = ctx["tmp_path"] / "also-live"
    git(root, "worktree", "add", "-q", "--detach", str(away), ctx["tip"])
    (away / "own.md").write_text("a commit of its own\n", encoding="utf-8")
    git(away, "add", "-A")
    git(away, "commit", "-qm", "vsdd test: second prunable")
    (away / ".git").unlink()  # the pointer gone: prunable, directory live


def _place_moved_aside_pruned(root, ctx):
    """An old mount a person moved by hand and then pruned
    (widen-importer-r5-C1-1, the declared limit of the import): the moved
    directory keeps a pointer that names its old registration, the next add
    at .factory takes that name, and the two directories are then one
    worktree to git -- neither read of the refusal can see a directory
    elsewhere, and `git worktree move` or `git worktree repair` is git's own
    way out of the limit. The equality asserted below is that limit's
    measured form: the moved directory's gitdir answers the new mount's
    registration, which is what "one worktree to git" comes to."""
    backup = ctx["tmp_path"] / "backup-factory"
    git(root, "worktree", "add", "-q", str(root / ".factory"), "factory-artifacts")
    os.rename(root / ".factory", backup)
    git(root, "worktree", "prune")
    ctx["backup"] = backup


# The third list of the generated table (widen-importer-r5-C2-1, the ruling
# of round 6): "what else git lists" beside the main worktree. The first
# entry is nothing else; every other entry is a maker that composes with a
# place of the second list -- place, then else, then shape -- so the rows the
# closed table pins are crossed with the entries the ruling names: the first
# four entries for every pinned row, and the second-prunable entries for the
# rows that keep the pruning rows honest. The list itself stands below, by
# _place_local_second_prunable_branch, once every maker is named.


def _story_worktree(root, name):
    """A live story worktree under .worktrees/ with a commit of its own, the
    ordinary shape of a project with a story in flight."""
    story = root / ".worktrees" / name
    story.parent.mkdir(parents=True, exist_ok=True)
    git(root, "worktree", "add", "-q", "-b", f"story/{name}", str(story), "develop")
    (story / "started.md").write_text("# begun\n", encoding="utf-8")
    git(story, "add", "-A")
    git(story, "commit", "-qm", "begin")


def _else_story(root, ctx):
    _story_worktree(root, "S-1.01")


def _place_local_detached_live_elsewhere(root, ctx):
    away = ctx["tmp_path"] / "detached-live"
    git(root, "worktree", "add", "-q", "--detach", str(away), ctx["tip"])
    (away / "own.md").write_text("a commit of its own\n", encoding="utf-8")
    git(away, "add", "-A")
    git(away, "commit", "-qm", "vsdd test: detached elsewhere")


def _place_local_locked_gone_other(root, ctx):
    away = ctx["tmp_path"] / "locked-gone"
    git(root, "worktree", "add", "-q", "-b", "keeper", str(away), "develop")
    git(root, "worktree", "lock", str(away))
    import shutil as shutil_mod

    shutil_mod.rmtree(away)


def _place_local_second_prunable_branch(root, ctx):
    away = ctx["tmp_path"] / "gone-on-branch"
    git(root, "worktree", "add", "-q", "-b", "wishbone", str(away), "develop")
    (away / "kept.md").write_text("kept by the branch\n", encoding="utf-8")
    git(away, "add", "-A")
    git(away, "commit", "-qm", "vsdd test: prunable on a branch")
    import shutil as shutil_mod

    shutil_mod.rmtree(away)


# The third list itself, every maker now named. The entry that composes the
# pruning row's own record with a second prunable one -- the same prune
# would forget the second, its detached commit left on no ref
# (widen-importer-r5-C2-1) -- is built by _crossed_places below, named
# prunable-at-factory-plus-second-prunable-detached.
_ELSE = (
    ("none", None),
    ("story", _else_story),
    ("detached-live-elsewhere", _place_local_detached_live_elsewhere),
    ("locked-gone-other", _place_local_locked_gone_other),
    ("second-prunable-branch", _place_local_second_prunable_branch),
    ("second-prunable-detached", _place_second_prunable),
)


def _place_two_configured_remotes(root, ctx):
    """Origin and fork both configured, both holding the branch, no local
    branch (widen-importer-r4-C2-1 part a)."""
    _place_one_remote(root, ctx)
    git(root, "remote", "add", "fork", str(root.parent / "origin.git"))
    git(root, "update-ref", "refs/remotes/fork/factory-artifacts", ctx["tip"])


def _place_masquerade_only(root, ctx):
    """A configured remote whose only ref naming the state branch is a
    deeper one, and no state branch at all (widen-importer-r4-C2-1 part b):
    the deeper ref is the remote's, never an orphan."""
    git(root, "remote", "add", "origin", str(root.parent / "origin.git"))
    git(root, "update-ref", "refs/remotes/origin/x/factory-artifacts", ctx["tip"])
    git(root, "update-ref", "-d", "refs/heads/factory-artifacts")


def _place_remote_plus_masquerade(root, ctx):
    """The branch held by a configured remote beside the remote's own deeper
    ref: the mount row stands (widen-importer-r4-C2-1 part b)."""
    _place_one_remote(root, ctx)
    git(root, "update-ref", "refs/remotes/origin/x/factory-artifacts", ctx["tip"])


_AT_SHAPES = (
    ("nothing", _shape_nothing),
    ("empty-directory", _shape_empty_directory),
    ("directory-with-files", _shape_directory_with_files),
    ("regular-file", _shape_regular_file),
    ("dangling-link", _shape_dangling_link),
    ("unreadable-directory", _shape_unreadable_directory),
    ("stale-pointer", _shape_stale_pointer),
    ("worktree-of-another-branch", _shape_foreign_worktree),
    ("the-same-locked", _shape_foreign_locked),
    ("relative-paths", _shape_relative_paths),
    ("detached-with-commit", _shape_detached_with_commit),
    ("another-repository", _shape_another_repository),
    ("dir-holding-nested-worktree", _shape_nested_worktree),
    ("link-to-stale-pointer-dir", _shape_link_to_pointer_dir),
    ("foreign-with-submodule", _shape_foreign_with_submodule),
)

# The second list of the table: where the state branch is. The third list
# rides on the four of these places that the pinned rows name
# (widen-importer-r5-C2-1).
_BASE_PLACES = (
    ("local", _place_local),
    ("prunable-at-factory", _place_prunable_at_factory),
    ("live-elsewhere", _place_live_elsewhere),
    ("live-elsewhere-locked", _place_live_elsewhere_locked),
    ("gone-elsewhere", _place_gone_elsewhere),
    ("main-worktree", _place_main_worktree),
    ("one-remote", _place_one_remote),
    ("remote-and-unconfigured-ref", _place_two_remotes),
    ("one-remote-slash", _place_one_remote_slash),
    ("tracking-ref-no-remote", _place_tracking_ref_no_remote),
    ("moved-aside-pruned", _place_moved_aside_pruned),
    # widen-importer-r4-C2-1: two configured remotes; the masquerade rows
    ("two-configured-remotes", _place_two_configured_remotes),
    ("masquerade-only", _place_masquerade_only),
    ("remote-plus-masquerade", _place_remote_plus_masquerade),
)

# The crossings of the second and third lists: each named place composes
# with each entry of _ELSE but the first -- place, then else, then shape --
# and the composed place is named <place>-plus-<entry>. The mounted rows
# (i) and (ii) take the first four entries for every place that names them;
# the pruning row (iii) likewise, and its own record beside a second
# prunable one (the same prune would forget the second, its detached commit
# left on no ref); a second prunable record crosses the local row too, for
# M3 prunes and moves nothing (widen-importer-r5-C2-1).
_ELSE_ON = ("local", "one-remote", "one-remote-slash", "prunable-at-factory")
# The entries of _ELSE the pinned rows cross every place with, 'none' among
# them (widen-importer-r6-C2-3: the tuple is named for what it holds).
_PINNED_ELSE = ("none", "story", "detached-live-elsewhere", "locked-gone-other")
_SECOND_PRUNABLE_ON = ("local", "prunable-at-factory")


def _crossed_places():
    base = dict(_BASE_PLACES)
    els = dict(_ELSE)
    crossed = []
    for place in _ELSE_ON:
        for else_name in (name for name, _ in _ELSE if name != "none"):
            if else_name.startswith("second-prunable-") \
                    and place not in _SECOND_PRUNABLE_ON:
                continue

            def made(root, ctx, _place=base[place], _else=els[else_name]):
                _place(root, ctx)
                _else(root, ctx)

            crossed.append((f"{place}-plus-{else_name}", made))
    return tuple(crossed)


_BRANCH_PLACES = _BASE_PLACES + _crossed_places()

#: The pairs of the lists that cannot be made, with the reason: a second
#: registration at the path needs a forced ``worktree add`` while a record
#: names it, and the stale pointer is the very file git's prunable check
#: looks for (WR-importer-C1-3). Every place that holds the prunable
#: registration at .factory -- the plain place and each place it composes
#: with -- carries the six shapes of a second registration at the path.
_IMPOSSIBLE = {
    pair: "git refuses a second worktree add at a path a record still names"
    for pair in [
        (shape, place)
        for place, _ in _BRANCH_PLACES
        if place == "prunable-at-factory"
        or place.startswith("prunable-at-factory-plus-")
        for shape in (
            "stale-pointer",
            "worktree-of-another-branch",
            "the-same-locked",
            "relative-paths",
            "detached-with-commit",
            "foreign-with-submodule",
        )
    ]
}

# -- what the closed table pins -----------------------------------------------

_M3_PRUNED_TEXT = (
    "the old state's mount .factory is a registration whose directory is "
    "gone; the prune and the add run in your own terminal: "
    f"run git worktree prune && {_M3_REMEDY}"
)
_NO_STATE_TEXT = (
    "there is no pre-1.0 state here (no factory-artifacts branch); "
    "vsdd init --fresh starts a project without an import"
)
_GEN_PREFIX = "the old state is not mounted at .factory ("
_GEN_MIDDLE = (
    "): the import needs the branch factory-artifacts checked out in a worktree "
    "at .factory and nothing else there -- git worktree list shows what git "
    "holds; set that up and run again"
)
# The pinned rows assert their exact command text, and a pinned row is a
# product of the three lists (widen-importer-r5-C2-1, the ruling of round 6):
# the mounted rows -- nothing at the path, the branch local or held by
# exactly one configured remote -- take _M3_TEXT; the pruning row -- the one
# prunable record at the path, holding the branch -- takes _M3_PRUNED_TEXT;
# and the stray row -- a stray of the four shapes with the branch local --
# takes the move-aside text; each crossed with the first four entries of the
# third list ("what else git lists"): nothing else, a live story worktree, a
# live detached worktree elsewhere, a locked record whose directory is gone.
# A second prunable record denies every pruning row, so the pruning row
# crossed with one keeps the general refusal and is pinned nowhere; the
# local row crossed with one stays _M3_TEXT, for M3 prunes nothing.
_PINNED_COMMAND = {}


def _crossed_name(place, else_name):
    """The name of the place <place> composed with the else entry, the plain
    place when the entry is the list's first."""
    return place if else_name == "none" else f"{place}-plus-{else_name}"


for _place, _pin in (
    ("local", _M3_TEXT),
    ("one-remote", _M3_TEXT),
    ("one-remote-slash", _M3_TEXT),
    ("prunable-at-factory", _M3_PRUNED_TEXT),
):
    for _else in _PINNED_ELSE:
        _PINNED_COMMAND[("nothing", _crossed_name(_place, _else))] = _pin
for _shape in ("empty-directory", "directory-with-files", "regular-file",
               "dangling-link"):
    for _else in _PINNED_ELSE:
        _PINNED_COMMAND[(_shape, _crossed_name("local", _else))] = \
            _m3_move_aside(".factory.aside")
for _else in ("second-prunable-branch", "second-prunable-detached"):
    _PINNED_COMMAND[("nothing", _crossed_name("local", _else))] = _M3_TEXT
_PINNED_COMMAND[("nothing", "moved-aside-pruned")] = _M3_TEXT
_PINNED_COMMAND[("nothing", "remote-plus-masquerade")] = _M3_TEXT
_PINNED_COMMAND[("nothing", "masquerade-only")] = _NO_STATE_TEXT


def _general_at(at_phrase):
    """The general refusal for a project whose branch stands in no record:
    the whole sentence, as the applier builds it from the two phrases."""
    return f"{_GEN_PREFIX}{at_phrase}; git lists no worktree on the state branch{_GEN_MIDDLE}"

_AT_PHRASE = {
    "nothing": "nothing stands at .factory",
    "empty-directory": "a directory without a .git entry stands at .factory",
    "directory-with-files": "a directory without a .git entry stands at .factory",
    "regular-file": "a file or a link stands at .factory",
    "dangling-link": "a file or a link stands at .factory",
    "unreadable-directory": "what stands at .factory cannot be read",
    "stale-pointer": "a directory with a .git entry stands at .factory",
    "worktree-of-another-branch": "a directory with a .git entry stands at .factory",
    "the-same-locked": "a directory with a .git entry stands at .factory",
    "relative-paths": "a directory with a .git entry stands at .factory",
    "detached-with-commit": "a directory with a .git entry stands at .factory",
    "another-repository": "a directory with a .git entry stands at .factory",
    "dir-holding-nested-worktree": "a directory without a .git entry stands at .factory",
    "link-to-stale-pointer-dir": "a file or a link stands at .factory",
    "foreign-with-submodule": "a directory with a .git entry stands at .factory",
}


def _base_place_of(name):
    """The place of the second list that a name of the table composes: an
    entry of the third list adds no holder of the state branch and no
    remote, so a crossed row's where-phrase is its base place's
    (widen-importer-r5-C2-1). A plain place is its own base -- one name of
    the second list itself carries the ``-plus-`` the crossing spells."""
    if name in dict(_BASE_PLACES):
        return name
    return name.partition("-plus-")[0]


def _general_text(shape_name, place_name, root, ctx):
    """The general refusal, whole, as the row's own facts spell it."""
    base = _base_place_of(place_name)
    if base == "masquerade-only":
        # no state branch at all: the no-state refusal, not a mounted-form
        return _NO_STATE_TEXT
    if base in ("live-elsewhere", "live-elsewhere-locked"):
        where = f"git lists the state branch at {_elsewhere(ctx['tmp_path'])}"
    elif base == "prunable-at-factory":
        # the stray of one shape carries its own .git pointer, which keeps
        # the record alive in git's eyes; the submodule shape's own worktree
        # add prunes the prunable record outright; every other stray leaves
        # it prunable at a gone path
        if shape_name in ("another-repository", "link-to-stale-pointer-dir"):
            where = f"git lists the state branch at {root / '.factory'}"
        elif shape_name == "foreign-with-submodule":
            where = "git lists no worktree on the state branch"
        else:
            where = f"git lists the state branch at a gone path ({root / '.factory'})"
    elif base == "gone-elsewhere":
        where = f"git lists the state branch at a gone path ({_elsewhere(ctx['tmp_path'])})"
    elif base == "main-worktree":
        where = "git lists the state branch in the main worktree"
    elif base in ("one-remote", "remote-plus-masquerade"):
        where = "the state branch is on the remote origin"
    elif base == "one-remote-slash":
        where = "the state branch is on the remote up/stream"
    elif base == "tracking-ref-no-remote":
        where = "a tracking ref names the state branch with no configured remote"
    elif base == "remote-and-unconfigured-ref":
        # one configured remote (origin) and one bare tracking ref (fork):
        # the phrase names the configured remote, as the applier reads it
        where = "the state branch is on the remote origin"
    elif base == "two-configured-remotes":
        where = "the state branch is on the remotes fork, origin"
    else:
        where = "git lists no worktree on the state branch"
    return f"{_GEN_PREFIX}{_AT_PHRASE[shape_name]}; {where}{_GEN_MIDDLE}"


def _remedy_target(error: str):
    """The move-aside target a printed remedy names, when it names one."""
    import re as re_mod

    found = re_mod.search(r"'(\.factory\.aside[^']*)'", error)
    return found.group(1) if found else None


def _combination_ids():
    return [
        f"{shape}-{place}"
        for shape, _ in _AT_SHAPES
        for place, _ in _BRANCH_PLACES
        if (shape, place) not in _IMPOSSIBLE
    ]


@pytest.mark.parametrize(
    "shape_name,place_name",
    [
        (shape, place)
        for shape, _ in _AT_SHAPES
        for place, _ in _BRANCH_PLACES
        if (shape, place) not in _IMPOSSIBLE
    ],
    ids=_combination_ids(),
)
def test_c4_generated_combinations_hold_the_property(tmp_path, shape_name, place_name):
    """Every combination of what stands at .factory and where the state
    branch is; the third list, what else git lists, crossed with the four
    places the pinned rows name (_ELSE_ON), its second-prunable entries
    with the two of _SECOND_PRUNABLE_ON (WR-importer-C1-3, the ruling of
    round 5; the third list of widen-importer-r5-C2-1): exit 2 and nothing
    written; then either the general refusal, whole, or a printed command
    that runs
    as printed through sh and holds the property -- every live worktree
    still listed with its HEAD, the state ref where it was, the files at the
    named target or where they were, the target's gitdir not the new mount's
    -- and the next dry run answers planned. The pinned rows assert a
    command, with its exact text."""
    makers = dict(_AT_SHAPES)
    places = dict(_BRANCH_PLACES)
    root = _pruned_mount_away(legacy_project(tmp_path))
    ctx = {"tmp_path": tmp_path, "tip": _tip_of(root), "cleanup": None, "backup": None}
    places[place_name](root, ctx)
    makers[shape_name](root, ctx)
    before_heads = _head_map(root)
    before_snap = _snap_tree(root / ".factory")
    before_others = {
        path: _snap_tree(path)
        for path in before_heads
        if Path(path) not in (root, root / ".factory") and os.path.lexists(path)
    }
    if ctx["backup"] is not None:
        before_others[str(ctx["backup"])] = _snap_tree(ctx["backup"])
    before_tip = _tip_of(root)
    code, refused = run_import(root, "--dry-run", "--json")
    assert code == 2, refused
    error = refused["error"]
    assert not (root / ".git" / "vsdd-import").exists(), error  # nothing written
    assert _tip_of(root) == before_tip, error
    try:
        pinned = _PINNED_COMMAND.get((shape_name, place_name))
        general = _general_text(shape_name, place_name, root, ctx)
        if pinned is not None:
            assert error == pinned, (error, shape_name, place_name)
        elif error != general:
            assert error.startswith(_GEN_PREFIX) or ", then run " in error \
                or ": run " in error, (error, shape_name, place_name)
        remedy = _printed_remedy(error)
        if not remedy:
            assert error == general, (error, shape_name, place_name)
            assert _tip_of(root) == before_tip
            if place_name == "masquerade-only" and shape_name == "nothing":
                # the run's no-state answer is init's own: nothing to import,
                # nothing standing at the path
                _init_answers_ready(root)
            return
        done = _sh(remedy, root)
        assert done.returncode == 0, (done.stderr, shape_name, place_name)
        # every worktree listed before with a live directory is still listed,
        # at a live directory, with the HEAD it had
        after_heads = _head_map(root)
        free = dict(after_heads)
        for path, (sha, _branch) in before_heads.items():
            match = free.pop(path, None) or next(
                ((s, b) for p, (s, b) in free.items()
                 if (s, b) == (sha, _branch) and os.path.lexists(p)),
                None,
            )
            assert match is not None, (path, sha, after_heads, shape_name, place_name)
        # the state ref, where it existed, names the commit it named
        if before_tip:
            assert _tip_of(root) == before_tip, (shape_name, place_name)
        # the files of .factory stand at the named target or where they were
        if before_snap:
            target = _remedy_target(error)
            spots = [root / ".factory"]
            if target:
                spots.insert(0, root / target)
            for rel, content in before_snap.items():
                if rel.endswith("@"):
                    assert any((spot / rel[:-1]).exists() for spot in spots), \
                        (rel, spots, shape_name, place_name)
                elif rel == ".git":
                    # git's own move rewrites the pointer it carries
                    assert any((spot / rel).is_file() for spot in spots), \
                        (rel, spots, shape_name, place_name)
                else:
                    assert any(
                        (spot / rel).is_file() and (spot / rel).read_bytes() == content
                        for spot in spots
                    ), (rel, spots, shape_name, place_name)
        # the target's gitdir is not the new mount's registration
        target = _remedy_target(error)
        if target and (root / target).is_dir() and (root / ".factory").is_dir():
            probe = git(root / ".factory", "rev-parse", "--absolute-git-dir").strip()
            done_rc = subprocess.run(
                ["git", "-C", str(root / target), "rev-parse", "--absolute-git-dir"],
                capture_output=True, text=True,
            )
            assert done_rc.returncode != 0 or done_rc.stdout.strip() != probe, \
                (done_rc.stdout, shape_name, place_name)
        # every other worktree's files stand where they were, content and all
        for base, snap in before_others.items():
            for rel, content in snap.items():
                name = rel[:-1] if rel.endswith("@") else rel
                spot = Path(base) / name
                assert spot.exists(), (base, rel, shape_name, place_name)
                if not rel.endswith("@"):
                    assert spot.read_bytes() == content, \
                        (base, rel, shape_name, place_name)
        # a mount a person moved aside by hand and pruned keeps the pointer
        # it had: the next add at .factory takes the registration's name,
        # and the two directories are then one worktree to git -- the
        # declared limit of widen-importer-r5-C1-1, which no registration
        # name closes (`git worktree move` or repair is git's own way). The
        # moved directory's own files stand where they were, before_others.
        if ctx["backup"] is not None:
            new_mount = subprocess.run(
                ["git", "-C", str(root / ".factory"), "rev-parse",
                 "--absolute-git-dir"],
                capture_output=True, text=True,
            )
            aside = subprocess.run(
                ["git", "-C", str(ctx["backup"]), "rev-parse", "--absolute-git-dir"],
                capture_output=True, text=True,
            )
            assert aside.returncode == 0 and new_mount.returncode == 0, \
                (aside.stdout, aside.stderr, new_mount.stderr, shape_name, place_name)
            assert aside.stdout.strip() == new_mount.stdout.strip(), \
                (aside.stdout, new_mount.stdout, shape_name, place_name)
        _planned_again(root)
    finally:
        if ctx["cleanup"]:
            ctx["cleanup"]()


# --------------------------------------------------------------------- C5 ---


def test_c5_the_refusals(tmp_path, monkeypatch):
    from vsdd.state.imports.apply import ImportRefused, run

    root = legacy_project(tmp_path)
    # a linked worktree is refused
    linked = tmp_path / "linked"
    git(root, "worktree", "add", "-b", "side", str(linked), "develop")
    with pytest.raises(ImportRefused):
        run(linked, dry_run=True, auto_allow="off")
    # 1.0 with no tag: nothing pre-1.0 about it
    fresh = legacy_project(tmp_path / "fresh")
    (fresh / ".factory" / "factory.toml").write_text("schema = 1\n")
    git(fresh / ".factory", "add", "-A")
    git(fresh / ".factory", "commit", "-qm", "vsdd: factory.toml")
    with pytest.raises(ImportRefused):
        run(fresh, dry_run=True, auto_allow="off")
    # no git identity
    bare = legacy_project(tmp_path / "bare")
    git(bare, "config", "--local", "--unset", "user.email", check=False)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    with pytest.raises(ImportRefused) as exc:
        run(bare, dry_run=True, auto_allow="off")
    assert "identity" in str(exc.value)


def test_c5_the_refusals_write_nothing_and_their_remedies_work(tmp_path):
    """C5 (WR-importer-10, WR-importer-C1-3): each refusal of no pre-1.0
    state -- no state branch, no mount, a partial mount, a 1.0 project --
    is raised before the lock is taken, so the run leaves no
    ``.factory/local/flush.lock`` behind, and the refusal's own remedy then
    works as written."""
    from vsdd.state.gitrun import git
    import shutil as shutil_mod

    # none: no state branch at all; the remedy is vsdd init --fresh
    none_root = legacy_project(tmp_path / "none-root")
    git(none_root, "update-ref", "-d", "refs/heads/factory-artifacts")
    shutil_mod.rmtree(none_root / ".factory")
    git(none_root, "worktree", "prune")  # the setup forgets the removed mount
    code, refused = run_import(none_root, "--dry-run")
    assert code == 2 and "init --fresh" in refused["error"], refused
    assert not (none_root / ".factory").exists(), "the refused run wrote the lock"
    code, _text, err = _raw(none_root, "init", "--fresh")
    assert code == 0, err

    # unmounted: the state branch stands, the mount does not; M3's remedy
    # is the worktree add, which a leftover lock file would break
    unmounted = legacy_project(tmp_path / "unmounted")
    shutil_mod.rmtree(unmounted / ".factory")
    git(unmounted, "worktree", "prune")  # the setup forgets the removed mount
    code, refused = run_import(unmounted, "--dry-run")
    assert code == 2 and refused["error"] == _M3_TEXT, refused
    assert not (unmounted / ".factory").exists(), "the refused run wrote the lock"
    git(unmounted, "worktree", "add", ".factory", "factory-artifacts")
    code, planned = run_import(unmounted, "--dry-run", "--json")
    assert code == 0 and planned["state"] == "planned", planned

    # partial: a mount that is no worktree; nothing of it changes
    partial = legacy_project(tmp_path / "partial")
    shutil_mod.rmtree(partial / ".factory")
    (partial / ".factory").mkdir()
    (partial / ".factory" / "half.md").write_text("half a state\n", encoding="utf-8")
    code, refused = run_import(partial, "--dry-run")
    assert code == 2 and refused["error"] == _M3_PLAIN_TEXT, refused
    assert (partial / ".factory" / "half.md").read_text() == "half a state\n"
    assert not (partial / ".factory" / "local").exists()

    # 1.0 with no tag: the remedy is vsdd init --fresh, which a stray
    # lock file of the refused run would refuse
    fresh = legacy_project(tmp_path / "fresh")
    (fresh / ".factory" / "factory.toml").write_text("schema = 1\n")
    git(fresh / ".factory", "add", "-A")
    git(fresh / ".factory", "commit", "-qm", "vsdd: factory.toml")
    code, refused = run_import(fresh, "--dry-run")
    assert code == 2 and "no pre-1.0 state" in refused["error"], refused
    names = {part.name for part in (fresh / ".factory").iterdir()}
    assert "local" not in names, "the refused run wrote the lock"
    code, _text, err = _raw(fresh, "init", "--fresh")
    assert code == 0, err


def test_c5_a_clone_with_the_state_only_on_the_remote_plans_after_the_remedy(tmp_path):
    """C5's leg of widen-importer-r4-C2-1: in a fresh clone of a legacy
    project whose old state was pushed, `vsdd init --json` names the import,
    the dry run then refuses with M3 and writes nothing, and the remedy run
    as printed exits 0, makes the branch track the remote's, and the next
    dry run answers planned."""
    root = _prep_unmounted_remote_only(tmp_path)[0]
    # init names the import on the clone (its own surface, cmd_init's rows)
    code, out, err = _raw(root, "init", "--json")
    assert code == 1, out + err
    assert "vsdd import" in out, out
    before_tip = git(root, "rev-parse", "refs/remotes/origin/factory-artifacts").strip()
    code, refused = run_import(root, "--dry-run")
    assert code == 2 and refused["error"] == _M3_TEXT, refused
    assert not (root / ".factory").exists(), "the refused run wrote the lock"
    done = _sh(_printed_remedy(refused["error"]), root)
    assert done.returncode == 0, done.stderr
    assert git(root, "rev-parse", "refs/heads/factory-artifacts").strip() == before_tip
    assert git(root, "config", "branch.factory-artifacts.remote").strip() == "origin"
    _planned_again(root)


def test_c5_old_multi_repository_state_is_listed_and_untouched(tmp_path):
    """1.3: ``.factory-project/`` is no import's to touch; the report lists
    it (WR-importer-12), and nothing under it changed."""
    root = legacy_project(tmp_path)
    (root / ".factory-project").mkdir()
    (root / ".factory-project" / "notes.txt").write_text("old world\n", encoding="utf-8")
    before = (root / ".factory-project" / "notes.txt").read_text()
    code, result = run_import(root, "--json")
    assert code == 0 and result["state"] == "imported"
    assert ".factory-project/" in result["not_imported"]
    assert (root / ".factory-project" / "notes.txt").read_text() == before
    tree = git(root, "ls-tree", "-r", "--name-only", "factory-artifacts")
    assert not any(name.startswith(".factory-project") for name in tree.splitlines())


def test_c5_dry_run_lists_the_multi_repository_state(tmp_path):
    root = legacy_project(tmp_path)
    (root / ".factory-project").mkdir()
    (root / ".factory-project" / "notes.txt").write_text("old world\n", encoding="utf-8")
    code, planned = run_import(root, "--dry-run", "--json")
    assert code == 0 and planned["state"] == "planned"
    assert ".factory-project/" in planned["not_imported"]


# --------------------------------------------------------------------- C6 ---


def test_c6_after_the_import_the_project_answers_like_a_1_0(tmp_path):
    root = legacy_project(tmp_path)
    code, _data = run_import(root, "--json")
    assert code == 0
    assert detect(root) == "ready"
    # validate --changed exits 0 on the imported tree
    from vsdd.state.cmd_validate import COMMANDS as _V  # the module wires validate
    _ = _V
    code, out, _err = _raw(root, "validate", "--changed", "--json")
    assert code == 0, out + _err
    # a queued request's route: refs names the old story id through aliases
    code, refs_text, _err = _raw(root, "refs", "S-AUTH-9", "--json")
    assert code == 0, _err
    refs = json.loads(refs_text)
    assert refs.get("ok", True)
    # the imported project answers init as ready, and the stories are listed
    code, init_text, _err = _raw(root, "init", "--json")
    assert code == 0, init_text + _err
    assert "ready" in init_text
    code, list_text, _err = _raw(root, "list", "story", "--json")
    assert code == 0, list_text + _err
    assert "S-2.01" in list_text and "S-3.01" in list_text
