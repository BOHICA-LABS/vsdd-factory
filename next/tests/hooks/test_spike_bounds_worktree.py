"""Containment: git's pointer files and the ``own-worktree`` carrier (plan
spike-bounds 7, ``wt``; 3.4). The carrier is the promise P15 of hook-core,
stood in here by a stub project attribute and read through the real
``paths.own_roots`` and ``paths._classify``."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from tests.hooks import test_spike_bounds_support as sup
from tests.hooks import test_spike_bounds_rule as ru
from tests.unit import test_registers_spikes_support as rs_sup
from tests.unit.test_registers_spikes_support import promised_registry  # noqa: F401
from vsdd.hooks import paths


def git(root: Path, *args: str) -> str:
    made = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    assert made.returncode == 0, (args, made.stderr)
    return made.stdout


class StubProject:
    """The carrier stood in on a plain project object, as hook-core's
    ``_HookProject`` carries it (P15)."""

    def __init__(self, root: Path, carrier=None):
        from vsdd import config as vsdd_config

        self.root = Path(root)
        self.state_dir = self.root / ".factory"
        self.config = vsdd_config.load(self.root / ".factory" / "factory.toml")
        if carrier is not None:
            self.own_worktrees = tuple(Path(os.path.realpath(p)) for p in carrier)


def stub(root: Path, carrier=None) -> StubProject:
    return StubProject(root, carrier)


def real_git_root(tmp_path) -> Path:
    """A project with a real git repository, so ``git worktree add`` makes
    the pointers the reader reads."""
    root = sup.make_project(tmp_path)
    (root / ".git").mkdir(exist_ok=True)
    if not (root / ".git" / "HEAD").exists():
        git(root, "init", "-q")
        git(root, "config", "user.email", "t@t")
        git(root, "config", "user.name", "t")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "x")
    return root


def test_pointers(tmp_path):
    """S4 against git: a name with a space and an `é`, a relative pointer, a
    nested directory, fact 1's hand-written forgery, a submodule, and the
    state directory."""
    root = real_git_root(tmp_path)
    # a name with a space and an accent, under .claude/worktrees/
    git(root, "worktree", "add", "-q", "-b", "wt-a", ".claude/worktrees/agent-a b créés", "HEAD")
    platform = root / ".claude" / "worktrees" / "agent-a b créés"
    assert paths.linked_worktree_of(platform, root) == platform.resolve()
    deep = platform / "sub" / "deeper"
    deep.mkdir(parents=True)
    assert paths.linked_worktree_of(deep, root) == platform.resolve()
    # fact 1's forgery: a .git file in <root>/sub naming the same gitdir
    (root / "sub").mkdir(exist_ok=True)
    (root / "sub" / ".git").write_text(
        f"gitdir: {root}\n", encoding="utf-8"
    )
    text = (platform / ".git").read_text(encoding="utf-8")
    gitdir = text.split("gitdir: ", 1)[1].strip()
    (root / "sub" / ".git").write_text(f"gitdir: {gitdir}\n", encoding="utf-8")
    assert paths.linked_worktree_of(root / "sub" / "x", root) is None
    # a submodule: a .git file whose pointer leads outside the worktrees
    (root / "subm").mkdir()
    (root / "subm" / "inner").mkdir()
    (root / "subm" / "inner" / ".git").write_text(
        "gitdir: ../../.git/modules/subm\n", encoding="utf-8"
    )
    assert paths.linked_worktree_of(root / "subm" / "inner", root) is None
    # the state directory is never a worktree answer
    assert paths.linked_worktree_of(root / ".factory", root) is None
    # the main checkout's .git is a directory, not a pointer file
    assert paths.linked_worktree_of(root, root) is None
    # never raises on a missing path
    assert paths.linked_worktree_of(root / "gone" / "away", root) is None
    # a forged pointer whose text carries a NUL names no path, and the
    # reader answers None instead of raising ValueError (finding
    # WR-spike-bounds-4)
    (root / "nulled").mkdir(exist_ok=True)
    (root / "nulled" / ".git").write_text(
        "gitdir: " + str(root / ".git" / "worktrees" / "wi\0th-null") + "\n",
        encoding="utf-8",
    )
    assert paths.linked_worktree_of(root / "nulled" / "x", root) is None


def test_platform(tmp_path):
    """O2: the platform's throwaway worktree is ``own-worktree`` for the
    spike row, with the ledger entry's worktree as the carrier."""
    root = real_git_root(tmp_path)
    worktree = root / ".claude" / "worktrees" / "spike-bounds-x"
    git(root, "worktree", "add", "-q", "-b", "spike/bounds-x", ".claude/worktrees/spike-bounds-x", "HEAD")
    project = stub(root, carrier=(worktree,))
    forms = paths.forms_of(worktree / "notes.md", project, where=str(worktree))
    assert all("own-worktree" in form.classes for form in forms)
    assert paths.classes_of(worktree / "notes.md", project, where=str(worktree)).count("own-worktree") == 1


def test_containment(tmp_path):
    """B3: the runner's write into a story worktree or the main checkout is
    judged ``project``, never ``own-worktree``."""
    root = real_git_root(tmp_path)
    sup.helpers._linked_worktree(root, "S-9.01", "story/S-9.01")
    story = root / ".worktrees" / "S-9.01"
    platform = root / ".claude" / "worktrees" / "spike-bounds-x"
    git(root, "worktree", "add", "-q", "-b", "spike/bounds-x", ".claude/worktrees/spike-bounds-x", "HEAD")
    project = stub(root, carrier=(platform,))
    forms = paths.forms_of(story / "src" / "lib.rs", project, where=str(platform))
    assert all("own-worktree" not in form.classes for form in forms)
    main_forms = paths.forms_of(root / "src" / "lib.rs", project, where=str(platform))
    assert all("own-worktree" not in form.classes for form in main_forms)


def test_others(tmp_path):
    """3.4's changed promise: without the carrier, or for another caller
    (``where`` under ``.worktrees/``), every answer is as built. A caller
    that is no spike runner and sits in the platform's ``.claude/worktrees/``
    is no ``own-worktree`` either — the built answer knows ``.worktrees/``
    alone (finding WR-spike-bounds-5; break: own_roots ignoring the
    carrier)."""
    root = real_git_root(tmp_path)
    sup.helpers._linked_worktree(root, "S-9.01", "story/S-9.01")
    story = root / ".worktrees" / "S-9.01"
    # no carrier attribute: absent
    assert paths.own_roots(str(root), root, project=None) == ()
    # an implementer in a linked worktree: as built (the .worktrees/ answer)
    names = paths.classes_of(story / "src" / "lib.rs", stub(root), where=str(story))
    assert "own-worktree" in names
    # a where outside .worktrees with no carrier: no own-worktree anywhere
    names = paths.classes_of(root / "src" / "lib.rs", stub(root), where=str(root))
    assert "own-worktree" not in names
    # the carrier branch answers for the spike row's own roots
    names = paths.classes_of(story / "src" / "lib.rs", stub(root, carrier=(story / "src",)), where=str(root))
    assert "own-worktree" in names
    # a non-spike caller whose where sits in the platform's own worktree
    # root: no carrier, so no own-worktree there (finding WR-spike-bounds-5)
    git(root, "worktree", "add", "-q", "-b", "wt-imp", ".claude/worktrees/agent-imp", "HEAD")
    platform_wt = root / ".claude" / "worktrees" / "agent-imp"
    assert paths.own_roots(str(platform_wt), root, project=stub(root)) == ()
    names = paths.classes_of(platform_wt / "src" / "lib.rs", stub(root), where=str(platform_wt))
    assert "own-worktree" not in names


def test_carrier(tmp_path):
    """3.4: the carrier's roots are the runner's own; a linked worktree that
    holds ``where`` joins them once."""
    root = real_git_root(tmp_path)
    ledger = root / ".worktrees" / "spike-ledger"
    sup.helpers._linked_worktree(root, "spike-ledger", "spike/ledger")
    project = stub(root, carrier=(ledger,))
    roots = paths.own_roots(str(ledger), root, project=project)
    assert ledger.resolve() in [p.resolve() for p in roots]
    # the where is under the carrier's root already: no duplication
    names = paths.classes_of(ledger / "x.md", project, where=str(ledger))
    assert names.count("own-worktree") == 1


def test_no_carrier(tmp_path):
    """Without the promise (``own_worktrees`` absent), own_roots is empty and
    nothing is own-worktree."""
    root = real_git_root(tmp_path)
    sup.helpers._linked_worktree(root, "S-9.01", "story/S-9.01")
    assert paths.own_roots(str(root), root, project=stub(root)) == ()
    names = paths.classes_of(root / "src" / "lib.rs", stub(root), where=str(root))
    assert "own-worktree" not in names


def test_shell_write_into_story_worktree_blocks(tmp_path):
    """B3 through the shell (finding WR-spike-bounds-8): with an open entry,
    a redirect, a tee and a ``cd`` into the story worktree are judged by
    write-scopes as a story worktree write of the spike row — blocked, like
    the Write tool's call (the D4 pass narrowed for the spike row in
    write_scopes' ``_check_bash_unclassified``, the hunk the round grants)."""
    root = real_git_root(tmp_path)
    sup.helpers._linked_worktree(root, "S-9.01", "story/S-9.01")
    story = root / ".worktrees" / "S-9.01"
    ru.open_entry(root)
    for command in (
        f"echo x > {sup.quoted(root / 'notes.txt')}",
        f"echo x > {sup.quoted(story / 'notes.txt')}",
        f"tee {sup.quoted(story / 'notes.txt')} </dev/null",
        f"cd {sup.quoted(story)} && echo x > notes.txt",
    ):
        code, _out, err = sup.fire(root, sup.payload(root, "Bash", {"command": command}))
        assert code == 10, (command, err)
        assert "class_not_granted" in err, (command, err)


def test_symlink_probes(tmp_path):
    """The two symlink probes of the granted hunk (finding
    widen-spike-bounds-r3-C1-1), rows in this file: a link from the main
    checkout into the runner's own worktree is relieved through the
    ``own_roots`` relief, a link into a temporary directory through the tmp
    relief — the target decided once, by where its forms land. Break: the
    realpath relief judged lexically fails the first row (the link's
    destination never read); the tmp relief dropped fails the second."""
    root = real_git_root(tmp_path)
    own = root / "spike-wt"
    own.mkdir()
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    assert "tmp" in paths.classes_of(elsewhere, stub(root), where=str(root))
    (root / "wtlink").symlink_to(own)
    (root / "tlink").symlink_to(elsewhere)
    entry = ru.open_entry(root)
    entry["worktree"] = "spike-wt"
    rs_sup.write_entry(root, entry)
    for command in (
        f"echo x > {sup.quoted(root / 'wtlink' / 'notes.txt')}",
        f"echo x > {sup.quoted(root / 'tlink' / 'x.txt')}",
    ):
        code, _out, err = sup.fire(root, sup.payload(root, "Bash", {"command": command}))
        assert code == 0, (command, err)


def test_physical_form(tmp_path):
    """The one derivation of the typed path's physical form: ``None`` without
    a ``..`` component, the realpath of the joined text with one. The
    helper's ``..`` test: breaking it fails the read and search readers
    too."""
    root = real_git_root(tmp_path)
    assert paths.physical_form("/tmp/x", root) is None
    assert paths.physical_form("../x", str(root)) == Path(root).parent.resolve() / "x"
    link = root / "up"
    link.symlink_to("src")
    physical = paths.physical_form(str(link / ".." / "src" / "lib.rs"), str(root))
    assert physical == Path(os.path.realpath(root / "src" / "lib.rs"))
    # the same answer through forms_of's raw branch and reads.search_root
    from vsdd.hooks import reads

    _lexical, search_physical, _rest = reads.search_root(
        "Glob", {"path": str(link / ".." / "src"), "pattern": "*.rs"}, str(root)
    )
    assert Path(search_physical) == Path(os.path.realpath(root / "src"))


def test_slash_tmp_public(tmp_path):
    """The resolved ``/tmp`` under its public name: the region of a
    ``/tmp``-spelled path is ``tmp``, whatever the platform's spelling
    (finding fix-walls-read-r2-C2-1; break: ``Path('/tmp')`` unresolved)."""
    root = sup.make_project(tmp_path)
    assert paths.slash_tmp() == Path(os.path.realpath("/tmp"))
    names = paths.classes_of("/tmp/spike-x/y.md", stub(root), where=str(root))
    assert "tmp" in names and "outside" not in names
