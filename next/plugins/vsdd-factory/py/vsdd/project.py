"""Project detection: the governing project, the state directory, worktrees,
story and spike detection (hooks.md 2.4, 2.8; blueprint 4.7).

Purely file-backed: no subprocess, no network. Git facts that need more than
reading ``.git`` files belong to the hook layer's ``gitfs`` (H1), which builds
on :func:`read_branch` here.

Resolution rules the designs fix:

- the project root is the nearest ancestor directory holding
  ``.factory/factory.toml`` (state.md 2.12: the file exists if and only if the
  project is initialised for 1.0). :func:`find_project_root` is the Python twin
  of ``py/find-root.sh`` (hooks.md 2.8) and follows the same rules, so the
  shell's session project and the Python governing project cannot disagree:
  the walk stops below ``$HOME`` and ``/`` — a stray ``~/.factory`` adopts
  nothing — a linked worktree's ``.git`` pointer pulls its main checkout into
  the walk, and no symlink is followed, so a root compares equal to the
  ``VSDD_FACTORY_ROOT`` the launcher passes,
- the state directory is ``<root>/.factory``, exactly one per project and
  never present inside a story or spike worktree,
- worktrees live at ``.worktrees/<id>/`` for a story, ``.worktrees/_integration/``
  for wave and release gates (``_integration/<repo>/`` per member repository in
  a hub), and ``.worktrees/spike-<name>/`` for a named spike (blueprint 4.7).
  A story id carries the grammar of blueprint 4.8 (``S-9.01``): any other
  non-dot directory under ``.worktrees/`` is not a story,
- a spike is recognised two ways (hooks.md ``in_spike``): the worktree name
  starts with ``spike-`` or the branch is on ``spike/*`` — which is what makes
  a quick spike in a platform worktree (``.claude/worktrees/<id>``) a spike,
  since :func:`detect` reads the branch of the worktree that contains the path,
- a branch classes a place only at a real linked worktree of the project:
  at or below its resolved root, its pointer naming a folder of the project's
  own git directory that names it back (ORCH-704) — a forged pointer, under
  the temporary directory or in a folder of the project, is no worktree.
  Where the path and the root as spelled name no worktree because their
  spellings part — the pointer's own spelling against the caller's, a linked
  temporary folder between them — :func:`detect` spells the path anew under
  the root's own spelling and asks the place of that (the ruling on
  fix-worktree-by-place-r2-C2-1: a permit never depends on how the root is
  spelled, and of two answers the narrower stands), anchoring on the
  SHORTEST ancestor of the path as spelled that resolves to the root, so a
  link inside one worktree that passes through the root's place a second
  time does not undo the first pass (co-final-product-117-C1-1), and
  skipping the walk at once where the path as spelled already lies under
  the root as spelled (co-final-product-117-C1-2), a holder under
  ``.worktrees`` naming no worktree by its spelling wherever its resolved
  place is not its spelled one — a slot that is itself a symbolic link,
  ``.worktrees`` itself a link among them — in either question, the
  resolved question answering alone (ORCH-1063,
  co-final-product-117-r2-C1-1); only where the re-spelling names nothing is
  the place asked once more with both sides resolved (ORCH-766): a place is
  a worktree's by where it is, not by how it is spelled.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from .config import ConfigError, loads as _load_config

__all__ = [
    "FACTORY_DIR",
    "CONFIG_NAME",
    "Worktree",
    "Project",
    "find_project_root",
    "find_state_dir",
    "is_initialised",
    "has_legacy_state",
    "classify_worktree",
    "containing_worktree",
    "read_branch",
    "main_checkout",
    "story_branch_id",
    "path_class",
    "holding_worktree_root",
    "class_against_root",
]

FACTORY_DIR = ".factory"
CONFIG_NAME = "factory.toml"

_INTEGRATION = "_integration"
_SPIKE_PREFIX = "spike-"

# blueprint 4.8 story grammar: S-<major>.<two digits>
STORY_GRAMMAR = re.compile(r"S-\d+\.\d{2}")

_DEFAULT_STORY_PATTERN = "story/{id}"
_DEFAULT_SPIKE_PATTERN = "spike/{name}"


def _pattern_regex(pattern: str) -> re.Pattern:
    """``story/{id}`` becomes ``^story/(?P<id>.+)$``; a literal fallback when
    the pattern carries no placeholder."""
    head, _, _tail = pattern.partition("{")
    if _tail == "" and "{" not in pattern:
        return re.compile(re.escape(pattern))
    name = "id" if "{id}" in pattern else "name"
    prefix = pattern.split("{", 1)[0]
    return re.compile(re.escape(prefix) + f"(?P<{name}>.+)$")


def _branch_patterns(root: Path) -> tuple[re.Pattern, re.Pattern]:
    """The ``[branches]`` story and spike patterns of the project, as regexes.

    Falls back to the design defaults when the configuration file does not
    parse — a broken configuration relaxes nothing here, and its errors are
    the survey's to report.
    """
    story, spike = _DEFAULT_STORY_PATTERN, _DEFAULT_SPIKE_PATTERN
    try:
        text = (root / FACTORY_DIR / CONFIG_NAME).read_text(encoding="utf-8")
        branches = _load_config(text, root / FACTORY_DIR / CONFIG_NAME).get("branches")
        story = branches.get("story") or story
        spike = branches.get("spike") or spike
    except (OSError, ConfigError, UnicodeDecodeError):
        pass
    return _pattern_regex(story), _pattern_regex(spike)


def find_state_dir(start: Path | str) -> Path | None:
    """Nearest ancestor directory (or ``start`` itself) holding ``.factory/``.

    The questions are ``os.path`` ones, not pathlib predicates: a word of a
    tool call can carry a component past the file-name limit, and on Python
    3.11 to 3.13 pathlib's predicates raise ``OSError`` ``ENAMETOOLONG``
    where ``os.path`` answers ``False`` (finding ci-longname-C1-1). Every
    probe of a candidate answers ``False`` on an ``OSError``: a state
    directory the process may not search reads as absent
    (widen-importer-r4-C1-1), so the finder never raises on one."""
    current = Path(os.path.abspath(start))
    if os.path.isfile(current):
        current = current.parent
    while True:
        if os.path.isdir(current / FACTORY_DIR):
            return current / FACTORY_DIR
        parent = current.parent
        if parent == current:
            return None
        current = parent


def is_initialised(state_dir: Path) -> bool:
    """A project is initialised for 1.0 iff ``factory.toml`` exists.

    Asked through ``os.path``: the state directory can carry a word of a
    tool call past the file-name limit, which pathlib's ``is_file`` raises
    on under Python 3.11 to 3.13 where ``os.path`` answers ``False``
    (finding ci-longname-C1-1). A state directory the process may not
    search reads as not initialised: the probe never raises
    (widen-importer-r4-C1-1, ``os.path.isfile``'s contract)."""
    return os.path.isfile(state_dir / CONFIG_NAME)


def _worktree_main(path: Path) -> Path | None:
    """The main checkout when ``path`` carries a linked-worktree ``.git``
    file, read the way the shell twin ``py/find-root.sh`` reads it: the
    pointer's first line — a final newline is not required — carries the
    exact prefix ``gitdir: `` and holds ``.git/worktrees/``; the main
    checkout is the path before its first ``/.git/worktrees/``, joined to
    ``path`` when the line's path is relative, then normalised. The shell
    twin joins a relative path the same way but leaves the ``..`` standing,
    so the two name the same directory in different spellings
    (fix-git-forms-r3-C2-1). Everything
    behind ``/.git/worktrees/`` — a trailing carriage return among it — is
    the worktree's own name and is not read. The reading takes every pointer
    git itself follows — the carriage return, the missing and the doubled
    final newline, and the two carriage returns, each measured at the
    installed git — so a worktree git works in is never 'in no factory
    project' to :func:`find_project_root` (the ruling on the finding
    fix-git-forms-r2-C2-1). The strict reader of a branch
    (:func:`~hooks.gitfs.pointer_dir`, which answers the target only in the
    form git writes) stays with :func:`read_branch` and
    :func:`main_checkout` (the finding fix-git-forms-C2-4). The ``.git``
    question is an ``os.path`` one: a word of a tool call can carry a
    component past the file-name limit, which pathlib's ``is_file`` raises
    on under Python 3.11 to 3.13 where ``os.path`` answers ``False``
    (finding ci-longname-C1-1)."""
    if not os.path.isfile(path / ".git"):
        return None
    try:
        data = (path / ".git").read_bytes()
    except OSError:
        return None
    line = data.partition(b"\n")[0]
    if not line.startswith(b"gitdir: "):
        return None
    target = line[len(b"gitdir: ") :]
    main, separator, _name = target.partition(b"/.git/worktrees/")
    if not separator or not main:
        return None
    gitdir = Path(os.fsdecode(main))
    candidate = gitdir if gitdir.is_absolute() else path / gitdir
    return Path(os.path.normpath(candidate))


def find_project_root(start: Path | str, home: Path | str | None = None) -> Path | None:
    """Nearest ancestor holding an initialised ``.factory/factory.toml``.

    The Python twin of ``py/find-root.sh`` (hooks.md 2.8): the walk stops below
    ``home`` (``$HOME``, default) and the filesystem root, so a stray
    ``~/.factory`` adopts nothing; at every directory whose ``.git`` is a
    linked-worktree pointer, the main checkout is tested too; and no symlink is
    resolved, so for a pointer whose path is absolute the returned root
    compares equal to the string path the launcher hands over in
    ``VSDD_FACTORY_ROOT`` (a relative pointer is handed over unnormalised by
    the shell twin, fix-git-forms-r3-C2-1) — including the pointer world W9,
    a story worktree whose own pointer spells the main checkout through a
    link that lies outside the project's tree: the asked path lies under the
    pointer's spelling no more, the walk's stop — the link's own spelling,
    which holds the ``factory.toml`` — stands, and the project is named by
    the folder that answer spells. One rule is read after
    the walk, and the link's target text is never read: where the asked
    path lies below the walk's stop as spelled, the root is the nearest
    ancestor of the stop, as spelled, that is the same place the stop leads
    to (``os.path.samefile``, a failed comparison read as no) — the same
    place in the spelling the asked path is under, so it holds the
    ``factory.toml`` the walk found — and where no ancestor is the place,
    the walk's stop, as the base answered. The stop need not itself be a
    symbolic link: a stop whose spelling runs through a link above it (a
    link ``up -> <hub>/..`` inside a story worktree, the asked path below
    ``<t1>/up/hub``) answers the link's place by its nearest same-place
    ancestor, the hub as the asked path is spelled — where the second
    pass's guard answered the stop's own spelling (the ruling on
    co-final-product-257-r3-C1-1). At a hub this closes the
    class of ORCH-1064 for every spelling: a link inside a member's story
    worktree to the hub's root — plain, relative, with a trailing separator
    or a dot part, a ``..`` behind another link, or a chain of links — roots
    the walk at the hub, and the forms through it get no permit (the ruling
    on co-final-product-257-r2-C1-1; the ORCH-1766 redirect this rule
    replaces answered the target's text made normal, and only where that
    text was the place the stop leads to).

    ``None`` outside a factory project: the hooks stay silent there
    (decision D24). A ``home`` of ``None`` means ``$HOME`` (finding SL1-48):
    the walk always stops below the person's home directory unless a caller
    passes an explicit ``home`` of its own. The questions of the walk are
    ``os.path`` ones, not pathlib predicates: the walk is driven with the
    tool call's own target, whose word can carry a component past the
    file-name limit, which pathlib's predicates raise on under Python 3.11
    to 3.13 where ``os.path`` answers ``False`` (finding
    ci-longname-C1-1).
    """
    root = _nearest_initialised_root(start, home)
    if root is None:
        return None
    asked = Path(os.path.abspath(start))
    # co-final-product-257-r2-C1-1, the ruling (X1): the target's text is
    # not read. The root of a path below a link is the nearest ancestor of
    # the link, as spelled, that is the same place as the link leads to
    # (os.path.samefile, a failed comparison read as no); where none is, the
    # walk's stop, which holds the factory.toml, as the base answered. The
    # search runs for every walk's stop the asked path lies below, link or
    # not: a stop whose spelling runs through a link above it answers that
    # link's place — the nearest same-place ancestor, a plain folder (the
    # ruling on co-final-product-257-r3-C1-1).
    if asked != root and str(asked).startswith(str(root) + os.sep):
        node = root
        while True:
            parent = node.parent
            try:
                same = os.path.samefile(parent, root)
            except (OSError, ValueError):
                same = False
            if (same
                    and str(asked).startswith(str(parent) + os.sep)):
                # the inner startswith is implied by the outer one for every
                # ancestor but ``/`` (a spelled ancestor of the stop lies
                # above the stop, hence above nothing the asked path is
                # under); at ``/`` the doubled separator never matches an
                # ``abspath``.
                return parent
            if parent == node:
                break
            node = parent
    return root


def _nearest_initialised_root(start: Path | str,
                              home: Path | str | None) -> Path | None:
    """The walk of :func:`find_project_root`: the nearest ancestor of
    ``start`` (or the main checkout a linked-worktree pointer at one names)
    holding an initialised ``.factory/factory.toml``."""
    current = Path(os.path.abspath(start))
    if os.path.isfile(current):
        current = current.parent
    if home is None:
        home = os.environ.get("HOME") or None  # an empty HOME is unset
    stop_home = os.path.abspath(str(home)) if home is not None else None
    while True:
        # Home and the filesystem root are walked up to, never used as roots.
        if current == Path("/") or (stop_home is not None and current == Path(stop_home)):
            return None
        candidate = current / FACTORY_DIR
        if os.path.isdir(candidate) and is_initialised(candidate):
            return current
        main = _worktree_main(current)
        if main is not None:
            candidate = main / FACTORY_DIR
            if os.path.isdir(candidate) and is_initialised(candidate):
                return main
        parent = current.parent
        if parent == current:
            return None
        current = parent


def has_legacy_state(root: Path | str) -> bool:
    """Pre-1.0 state: a ``.factory/`` with ``STATE.md`` and no ``factory.toml``."""
    state_dir = Path(root) / FACTORY_DIR
    return (
        os.path.isdir(state_dir)
        and os.path.isfile(os.path.join(state_dir, "STATE.md"))
        and not is_initialised(state_dir)
    )


@dataclass(frozen=True)
class Worktree:
    """One classified worktree entry.

    ``kind`` is ``"story"``, ``"spike"`` or ``"integration"``; ``id`` the story
    id, spike name, or ``""`` for the integration worktree; ``repo`` names the
    member repository of a hub's ``_integration/<repo>/`` worktree.
    """

    kind: str
    id: str
    path: Path
    repo: str = field(default="")


def classify_worktree(name: str) -> Worktree | None:
    """Classify a ``.worktrees/<name>`` entry by its directory name.

    ``_integration`` is the wave and release worktree and ``spike-<name>`` a
    named spike; a story id must carry the blueprint 4.8 grammar
    (``S-9.01``). Any other name classifies as None: ``tmp`` is not a story,
    and neither is a bare ``spike-`` with no name.
    """
    if name == _INTEGRATION:
        return Worktree("integration", "", Path(".worktrees") / name)
    if name.startswith(_SPIKE_PREFIX) and len(name) > len(_SPIKE_PREFIX):
        return Worktree("spike", name[len(_SPIKE_PREFIX) :], Path(".worktrees") / name)
    if STORY_GRAMMAR.fullmatch(name):
        return Worktree("story", name, Path(".worktrees") / name)
    return None


def containing_worktree(path: Path | str, root: Path | str | None = None) -> Worktree | None:
    """The worktree under ``.worktrees`` that contains ``path``.

    Anchored on the project root's own ``.worktrees`` directory when ``root``
    is given, so a vendored ``.worktrees`` deeper inside a story does not
    classify; without ``root``, the nearest ``.worktrees`` above the path is
    used. ``_integration/<repo>/`` carries the repository name. The question
    of the path is an ``os.path`` one: ``detect`` hands it the call's path,
    whose word can carry a component past the file-name limit, which
    pathlib's ``is_file`` raises on under Python 3.11 to 3.13 where
    ``os.path`` answers ``False`` (finding ci-longname-C1-1).
    """
    current = Path(os.path.abspath(path))
    if os.path.isfile(current):
        current = current.parent
    if root is not None:
        anchor = Path(os.path.abspath(root)) / ".worktrees"
    else:
        anchor = _nearest_worktrees_parent(current) / ".worktrees"
    try:
        relative = current.relative_to(anchor)
    except ValueError:
        return None
    parts = relative.parts
    if not parts:
        return None
    worktree = classify_worktree(parts[0])
    if worktree is None:
        return None
    holder = anchor / parts[0]
    repo = ""
    if worktree.kind == "integration" and len(parts) >= 2 and not parts[1].startswith("."):
        # _integration/<repo>/ scopes the worktree to one member repository.
        repo = parts[1]
        holder = holder / repo
    return Worktree(worktree.kind, worktree.id, holder, repo)


def _nearest_worktrees_parent(current: Path) -> Path:
    parts = current.parts
    if ".worktrees" not in parts:
        return current
    at = len(parts) - 1 - parts[::-1].index(".worktrees")
    return Path(*parts[:at])


def read_branch(repo: Path | str) -> str | None:
    """The checked-out branch of a checkout or linked worktree, or None.

    Resolves the place's git directory through the one pointer half
    (:func:`~hooks.gitfs.pointer_dir`, which reads the pointer at the level
    of bytes and only in the form git writes, without git's own test of the
    candidate — the findings fix-git-forms-C2-4, fix-git-forms-r2-C1-1), then
    reads ``HEAD`` by the one reader of the name it carries
    (``hooks/gitfs.py``, :func:`~hooks.gitfs.head_name`), which answers only
    the forms git itself writes (the ruling on the finding
    widen-rules-order-r5-C1-1): the branch is the name of a ``HEAD`` of
    exactly ``ref: refs/heads/<name>`` and one newline, git's own refname
    check and loose-ref reading passed; a detached state is the commit SHA
    the reader read; every other state of ``HEAD`` — a link, another
    spacing, a name git refuses, a branch whose loose file is a symbolic ref
    — is unreadable and reads ``None``, so a caller acts on a branch name or
    on nothing, never on another name than git's own.
    """
    base = Path(repo)
    # The import is delayed because hooks.gitfs imports this module.
    from .hooks.gitfs import head_name, pointer_dir

    try:
        gitdir = pointer_dir(base)
    except OSError:
        return None
    if gitdir is None:
        return None
    answer = head_name(gitdir)
    if answer is None:
        return None
    _kind, value = answer
    return value


def main_checkout(worktree: Path | str) -> Path | None:
    """The main checkout of a linked worktree, or None when ``worktree`` is one.

    Resolves the ``.git`` pointer file through the one pointer half
    (:func:`~hooks.gitfs.pointer_dir`): ``gitdir: <main>/.git/worktrees/<name>``
    resolves to ``<main>``, normalised, so a relative gitdir from git 2.48
    (``worktree.useRelativePaths``) compares equal to an absolute one. A
    pointer not in the form git writes — the no-space ``gitdir:<path>``
    among them, which git itself refuses ('invalid gitfile format',
    measured) — names no main checkout (the finding fix-git-forms-C2-4).
    Events and locks live with the main project, which is why worktree calls
    resolve here first (hooks.md 2.12).
    """
    base = Path(worktree)
    # The import is delayed because hooks.gitfs imports this module.
    from .hooks.gitfs import pointer_dir

    try:
        gitdir = pointer_dir(base)
    except OSError:
        return None
    if gitdir is None:
        return None
    gitdir = Path(os.path.normpath(gitdir))
    # <main>/.git/worktrees/<name> -> <main>
    if len(gitdir.parents) >= 3 and gitdir.parent.name == "worktrees":
        return gitdir.parents[2]
    return None


def story_branch_id(branch: str, pattern: re.Pattern) -> str | None:
    """The story id a checked-out story branch holds, or None."""
    match = pattern.match(branch)
    if not match:
        return None
    return match.group("id" if "id" in pattern.groupindex else "name")


@dataclass(frozen=True)
class Project:
    """The governing project for a path: what ``Ctx.project`` holds."""

    root: Path
    state_dir: Path
    worktree: Worktree | None
    branch: str | None = None

    @property
    def in_spike(self) -> bool:
        return self.worktree is not None and self.worktree.kind == "spike"


def _branch_home(path: Path) -> Path | None:
    """The nearest directory of ``path`` that is a linked git worktree.

    The questions are ``os.path`` ones, not pathlib predicates: ``detect``
    hands it the call's path, whose word can carry a component past the
    file-name limit, which pathlib's predicates raise on under Python 3.11
    to 3.13 where ``os.path`` answers ``False`` (finding
    ci-longname-C1-1)."""
    current = Path(os.path.abspath(path))
    if os.path.isfile(current):
        current = current.parent
    while True:
        if os.path.isfile(current / ".git"):
            return current
        parent = current.parent
        if parent == current:
            return None
        current = parent


def _project_git_dir(root: Path) -> Path | None:
    """THE PROJECT'S OWN git directory, resolved: git's own common directory
    of the checkout at the resolved ``root`` — its ``.git`` folder; or, where
    the root's ``.git`` is a file naming ``G``, the common directory of
    ``G``, as git itself takes it: the target of ``G/commondir``, joined to
    ``G`` when relative, where that file stands, and ``G`` itself where it
    does not. A linked worktree's git folder carries ``commondir`` = ``../..``,
    so a root that is itself a linked worktree (a ``.factory/factory.toml``
    committed into the code branch makes each worktree its project's root)
    answers ``<main>/.git`` of ``<main>/.git/worktrees/<name>``; a submodule's
    ``.git/modules/<name>`` and a directory made by ``git init
    --separate-git-dir`` carry none and are their project's own
    (fix-worktree-by-place-C1-1). ``commondir`` is read as git reads it: the
    bytes, the trailing newlines and carriage returns trimmed; an empty file,
    over which git stops, names none. ``None`` when the root holds no
    ``.git``. The pointer is read by :func:`~hooks.gitfs.pointer_dir`, the
    one pointer half :func:`read_branch` reads through. Raises what the reads
    raise: the one caller, :func:`_real_linked_worktree`, catches."""
    # The import is delayed because hooks.gitfs imports this module.
    from .hooks.gitfs import pointer_dir

    entry = root / ".git"
    if os.path.isdir(entry):
        return Path(os.path.realpath(entry))
    if not os.path.isfile(entry):
        return None
    pointed = pointer_dir(root)
    if pointed is None:
        return None
    gitdir = Path(os.path.realpath(pointed))
    common = gitdir / "commondir"
    if not os.path.lexists(common):
        return gitdir
    data = common.read_bytes()
    if not data:
        return None
    named = Path(os.fsdecode(data.rstrip(b"\r\n")))
    return Path(os.path.realpath(named if named.is_absolute() else gitdir / named))


def _hub_member_git_dirs(root: Path) -> list[Path]:
    """The git directories of the member repositories the hub configuration
    at ``root`` names, resolved (the ruling on ORCH-750 for a hub): each
    ``[[repo]]`` entry's directory as :func:`vsdd.hub.member_dir` takes it,
    read by :func:`_project_git_dir`. The configuration is read here, once
    per call, and the reader never raises: a configuration that cannot be
    read or parsed, a project that is no hub's, a member whose path the hub
    refuses and a member whose folder holds no ``.git`` each name no
    directory. Never a git directory found by walking up from a worktree,
    which a forger could plant."""
    try:
        # The imports are delayed: config imports policy, hub imports config.
        from . import config as _config
        from . import hub as _hub

        configuration = _config.load(root / FACTORY_DIR / "factory.toml")
        if not _hub.is_hub(configuration):
            return []
        directories = []
        for entry in _hub.entries(configuration):
            try:
                directory = _hub.member_dir(root, entry)
            except (_hub.HubError, RuntimeError):
                # RuntimeError: Path.resolve raises it for a symlink loop
                # under Python 3.11 and 3.12 (3.14 does not, the finding
                # fix-worktree-own-pointer-C1-2) — that member names no
                # directory, and the others still count.
                continue
            own = _project_git_dir(directory)
            if own is not None:
                directories.append(own)
        return directories
    except (OSError, ValueError):
        return []


def _real_linked_worktree(home: Path, root: Path) -> bool:
    """Whether ``home``, a folder holding a ``.git`` file, is A REAL LINKED
    WORKTREE OF THE PROJECT at ``root`` (the finding ORCH-704): the resolved
    folder lies AT or below the resolved root (at: a root that is itself a
    linked worktree) and not under its state directory; its ``.git`` is a
    file ``gitdir: G``; ``G`` is a folder of the ``worktrees`` of A GIT
    DIRECTORY OF THE PROJECT — the project's own
    (:func:`_project_git_dir`), and, where the project's configuration is a
    hub's, each member repository's among them
    (:func:`_hub_member_git_dirs`; a hub member's story worktree is a real
    worktree of the member, whose place is the hub's ``.worktrees``); and
    the text of ``G/gitdir`` names that ``.git`` back. A folder that only
    holds a pointer is no worktree of the project — wherever it stands, and
    whatever git folder it names: a back pointer alone is not enough, for a
    git folder of a forger's own making carries one, and neither is a git
    folder that merely stands below the root, for a builder may write one in
    its own worktree.

    Read at the level the module's other readers read: the pointer by
    :func:`~hooks.gitfs.pointer_dir` — the bytes, in the form git writes —
    so the git folder judged here is the very one :func:`read_branch` reads
    ``HEAD`` from; and the pointer's target is read as git opens it, taken
    as written, joined to the place and resolved with no normalisation
    first, so a ``..`` behind a link is resolved as the kernel resolves it,
    to the target of the link's parent: a pointer whose physical reading
    differs from the pointer half's normalised answer names another folder
    than the one git opens and is no pointer of its place (ORCH-750). The
    back pointer as bytes, its trailing white space
    trimmed as git's own reader of that file trims it, joined to ``G`` when
    relative (git >= 2.48's ``worktree.useRelativePaths``); places compared
    resolved, the ``.git`` entry itself as named, so a ``.git`` that is a
    link to a real worktree's pointer names no worktree. Never raises: a
    file that cannot be read, or a path that names none (a NUL among its
    bytes), is no worktree."""
    # The import is delayed because hooks.gitfs imports this module.
    from .hooks.gitfs import gitfile_target, pointer_dir

    try:
        base = Path(os.path.realpath(root))
        place = Path(os.path.realpath(home))
        if place != base and base not in place.parents:
            return False
        state = base / FACTORY_DIR
        if place == state or state in place.parents:
            return False
        entry = place / ".git"
        if not os.path.isfile(entry):
            return False
        pointed = pointer_dir(place)
        if pointed is None:
            return False
        # git opens the pointer's target as written: a `..` behind a link is
        # resolved by the kernel to the parent of the link's target, while
        # the pointer half normalises lexically before any link is resolved.
        # Where the two readings differ, the normalised answer names another
        # folder than the one git opens, and a pointer whose physical
        # reading — the target as written, joined to the place and resolved
        # with no normalisation first — differs from ``os.path.realpath`` of
        # the pointer half's answer is no pointer of its place (ORCH-750).
        # The target is taken through the one form reader,
        # ``gitfs.gitfile_target``, never a second parse.
        raw = gitfile_target((place / ".git").read_bytes())
        if raw is None:
            return False
        named = Path(os.fsdecode(raw))
        physical = Path(os.path.realpath(
            named if named.is_absolute() else place / named))
        if physical != Path(os.path.realpath(pointed)):
            return False
        gitdir = physical
        own = _project_git_dir(base)
        homes = [] if own is None else [own / "worktrees"]
        if own is None or gitdir.parent != own / "worktrees":
            homes.extend(each / "worktrees" for each in _hub_member_git_dirs(base))
        if not os.path.isdir(gitdir) or gitdir.parent not in homes:
            return False
        back = Path(os.fsdecode((gitdir / "gitdir").read_bytes().rstrip(b" \t\n\v\f\r")))
        if not back.is_absolute():
            back = gitdir / back
        return Path(os.path.realpath(back)) == entry
    except (OSError, ValueError):
        return False


def _under_root_spelling(path: Path | str, root: Path | str) -> str | None:
    """``path`` spelled anew under ``root``'s own spelling, or ``None``.

    The SHORTEST ancestor of ``path`` AS SPELLED whose resolved form is the
    resolved ``root`` is taken — the walk comes from the filesystem root
    down, one ``realpath`` to an ancestor — the rest of the path as spelled
    below it is kept, and the answer is ``<root>/<rest>``: the same physical
    place in the spelling the root itself holds. The shortest ancestor, not
    the longest: a link inside one worktree that passes through the root's
    place a second time — a link to the main checkout, the path going on
    into another story's worktree — must not undo the first pass, or the two
    spellings of one world answer differently (co-final-product-117-C1-1).
    ``None`` where no ancestor of the path as spelled resolves to the root's
    place (a worktree parked outside the project's tree), and where the
    whole path already is the root's place. And ``None`` at once, before any
    resolving, where the path as spelled already is or lies under the root
    as spelled: there the question to ask is the place as spelled, and a
    main-checkout path pays the walk for an answer the caller already holds
    (co-final-product-117-C1-2). The questions are ``os.path`` ones and a
    resolving that fails (an ``OSError``, a ``ValueError``: a NUL among the
    bytes) answers ``None`` and never raises; the caller then asks the
    resolved question, whose own guard catches the failure again
    (fix-worktree-by-place-r2-C2-1: a permit never depends on how the
    project's root is spelled — the place as spelled under the root, not the
    place resolved past every link of the path, is what both spellings of
    one world answer alike)."""
    try:
        abs_path = os.path.abspath(path)
        abs_root = os.path.abspath(root)
        # the separator appended only where missing, the join's own work: no
        # arm of a conditional stands here for a root the caller spelled
        # with a trailing separator, which after ``abspath`` is the
        # filesystem root alone (co-final-product-117-C2-1)
        under_root = os.path.join(abs_root, "")
        if abs_path == abs_root or abs_path.startswith(under_root):
            return None
        real_root = os.path.realpath(root)
        segments: list[str] = []
        current = abs_path
        while True:
            parent, tail = os.path.split(current)
            if parent == current:
                break
            segments.append(tail)
            current = parent
        segments.reverse()  # from the filesystem root down
        prefix = current  # the filesystem root
        for index, tail in enumerate(segments):
            prefix = os.path.join(prefix, tail)
            if os.path.realpath(prefix) == real_root:
                rest = segments[index + 1:]
                if not rest:
                    return None
                return os.path.join(str(root), *rest)
        return None
    except (OSError, ValueError):
        return None


def _slot_is_link(worktree: Worktree, root: Path | str) -> bool:
    """Whether the holder of ``worktree`` — the :class:`Worktree`
    :func:`containing_worktree` named from a path's spelling — fails to hold
    by that spelling (ORCH-1063; the check co-final-product-117-r2-C1-1).

    Asked by :func:`detect` where a question of place has named a worktree
    by its spelling, handed the very :class:`Worktree` that question
    returned: the holder judged is ``worktree.path``, the one
    :func:`containing_worktree` built, whose member rule is that function's
    alone — the helper derives no part of the holder a second time (the
    finding co-final-product-117-r2-C2-1). One measured rule instead of a
    link test of one component: the holder — the slot
    ``<root>/.worktrees/<first part>``, with the member repository appended
    for ``_integration/<repo>`` — is taken by its spelling only where its
    resolved place IS the spelled one,

        os.path.realpath(holder)
        == os.path.join(os.path.realpath(root), ".worktrees", *holder_parts)

    and the answer is ``True`` wherever the comparison fails: a slot that
    is itself a symbolic link, a ``.worktrees`` that is one, a member
    folder that is one — in every such case the resolved question answers
    alone, the real worktree for a slot that leads to one and none for a
    slot that leads out of the project, and a real worktree under a
    ``.worktrees`` that is a link out of the project names none by its
    place under the root either, its story rows refused as project code in
    either spelling of the root (the spec's worktrees page, "How a call's
    place is read"). ``False`` where the holder's spelling is the spelled
    one it is named by, and, never raising, ``True`` where a question
    fails (an ``OSError``, or a ``ValueError``: a NUL among the bytes
    ``realpath`` refuses, a holder spelled outside the root's own
    ``.worktrees``), the spelling then naming none as well."""
    try:
        holder = worktree.path
        holder_parts = Path(holder).relative_to(
            Path(os.path.abspath(root)) / ".worktrees").parts
        spelled = os.path.join(os.path.realpath(root), ".worktrees",
                               *holder_parts)
        return os.path.realpath(holder) != spelled
    except (OSError, ValueError):
        return True


def detect(path: Path | str) -> Project | None:
    """Resolve the governing project for ``path`` in one call.

    Walks up from the path to the nearest initialised state directory
    (hooks.md ``Ctx.project``); classifies the containing worktree by its
    place, and reads the branch of the linked worktree that contains the
    path, so a spike is recognised from its branch (``spike/*``) even outside
    ``.worktrees/`` — in a platform worktree (``.claude/worktrees/<id>``)
    too. The branch, and the story id a branch gives a place, rest only on a
    REAL linked worktree of the project (:func:`_real_linked_worktree`): a
    folder that only holds a pointer is no worktree, its branch is not read,
    and neither is the branch of a real worktree above it in its place
    (ORCH-704).

    The place is a matter of where the worktree IS, not how either side is
    spelled: where the path and the root as spelled name no worktree — the
    root answering in the spelling the worktree's own pointer holds when the
    project is made under a linked temporary folder (macOS's ``/var``
    against ``/private/var``) while the caller's path spells the place
    resolved — the question is asked once more with both sides resolved
    (ORCH-766). A resolving that fails (an ``OSError``, a ``ValueError``: a
    NUL among the bytes) names none and never raises. The worktree's path is
    then the resolved one. Who reads :attr:`Project.worktree.path`:
    ``rules/auto_allow.py`` ``_worktree_holding`` resolves it;
    ``hooks/model.py`` reads its kind and id (``Ctx.story_at``,
    ``Ctx.spike_at``) and ``_HookProject.build`` hands the worktree on to
    ``ctx.project.worktree``, whose path no rule reads today;
    ``hooks/paths.py`` and ``rules/read_walls.py`` never read this answer —
    each asks :func:`containing_worktree` itself and resolves that answer.
    """
    root = find_project_root(path)
    if root is None:
        return None
    # co-final-product-117-r2 (ORCH-1063, the pass's check C1-1): a holder
    # under .worktrees whose resolved place is not its spelled one — a slot
    # that is itself a symbolic link, .worktrees a link among them — names
    # no worktree by its spelling, in the question as spelled and in the
    # re-spelled one alike: there the resolved question answers alone (of
    # two answers the narrower stands).
    worktree = containing_worktree(path, root=root)
    if worktree is not None and _slot_is_link(worktree, root):
        worktree = None
    if worktree is None:
        # fix-worktree-by-place-r2-C2-1: the path is first spelled anew under
        # the root's own spelling and the place of THAT is asked, so a link
        # inside one worktree to another worktree of the project names the
        # caller's own worktree however the root is spelled — the place as
        # spelled, never the place resolved past every link of the path.
        respelled = _under_root_spelling(path, root)
        if respelled is not None:
            worktree = containing_worktree(respelled, root=root)
            if worktree is not None and _slot_is_link(worktree, root):
                worktree = None
        if worktree is None:
            # ORCH-766: the same question with both sides resolved — a root named
            # in the spelling the worktree's own pointer holds (through a linked
            # temporary folder) against a path spelled resolved, or the other way
            # round. A resolving that fails (an OSError, a ValueError: a NUL
            # among the bytes) names none and never raises. Reached where the
            # re-spelling named nothing: no ancestor of the path as spelled is
            # the root's place (a worktree parked outside the project's tree),
            # or the place as spelled under the root names no worktree either.
            try:
                worktree = containing_worktree(
                    os.path.realpath(path), root=os.path.realpath(root))
            except (OSError, ValueError):
                worktree = None
    branch = None
    branch_home = _branch_home(Path(os.path.abspath(path)))
    if branch_home is not None and not _real_linked_worktree(branch_home, root):
        branch_home = None
    if branch_home is not None:
        branch = read_branch(branch_home)
    story_pattern, spike_pattern = _branch_patterns(root)

    kind = worktree.kind if worktree else None
    identifier = worktree.id if worktree else ""
    location = worktree.path if worktree else None
    spike_branch = story_branch_id(branch, spike_pattern) if branch else None
    story_branch = story_branch_id(branch, story_pattern) if branch else None
    if kind == "story" and not STORY_GRAMMAR.fullmatch(identifier):
        kind, identifier, location = None, "", None

    if kind is None and branch is not None:
        if spike_branch is not None:
            kind, identifier = "spike", spike_branch
            location = branch_home
        elif story_branch is not None and STORY_GRAMMAR.fullmatch(story_branch):
            kind, identifier = "story", story_branch
            location = branch_home
    elif kind == "story" and story_branch is not None and STORY_GRAMMAR.fullmatch(story_branch):
        identifier = story_branch

    classified = Worktree(kind, identifier, location) if kind else None
    return Project(
        root=root,
        state_dir=root / FACTORY_DIR,
        worktree=classified,
        branch=branch,
    )


def _holding_worktree_root(path: Path) -> Path | None:
    """The nearest ancestor of ``path`` that is a git worktree root: the
    first directory upward whose ``.git`` (file or directory) exists.

    The two questions are ``os.path`` ones, not pathlib predicates: a word
    of a tool call can carry a component past the file-name limit, and on
    Python 3.11 to 3.13 pathlib's ``is_file``/``exists`` raise ``OSError``
    ``ENAMETOOLONG`` where ``os.path`` answers ``False`` (finding CI-1).
    A path that cannot be asked about is a path that is not there."""
    current = Path(os.path.abspath(path))
    if os.path.isfile(current):
        current = current.parent
    while True:
        if os.path.exists(current / ".git"):
            return current
        parent = current.parent
        if parent == current:
            return None
        current = parent


def holding_worktree_root(path: Path) -> Path | None:
    """The public name of the holder walk :func:`_holding_worktree_root`
    makes: the nearest ancestor of ``path`` that is a git worktree root —
    the first directory upward whose ``.git`` (file or directory) exists.
    The rule of the write walls reads the walk beside the classifier's own
    (the planted anchor's governing root is the holder it answers; finding
    fix-create-own-file-C1-7 (3), one home for the walk)."""
    return _holding_worktree_root(path)


def _class_match(path, root, *, data, classes: dict | None = None) -> str | None:
    """The one home of the class match (the ruling's (P4), the head's word
    (W1)): the root-relative spelling, the check of ``.``, the compiled
    globs of ``[_product].precedence`` in their order, the full match —
    asked by :func:`path_class`'s tail and by :func:`class_against_root`
    alike. ``None`` when the path stands outside ``root``, spells no
    component, or no glob matches."""
    try:
        relative = Path(os.path.abspath(path)).relative_to(
            Path(os.path.abspath(root))
        )
    except ValueError:
        return None
    posix = relative.as_posix()
    if not posix or posix == ".":
        return None
    for name, regexes in compiled_class_globs(None, data, classes):
        for regex in regexes:
            if regex.fullmatch(posix):
                return name
    return None


def class_against_root(path, root, *, data, classes: dict | None = None) -> str | None:
    """The product class of ``path`` read against ``root`` as its governing
    worktree root: the first class of ``[_product].precedence`` whose glob
    matches the root-relative spelling — the match :func:`path_class`
    performs, with the root handed in instead of discovered. ``data`` is
    the parsed configuration the caller already holds, and ``classes`` the
    shipped class table the caller parsed (ORCH-1644 (T1)): neither is
    loaded here a second time. ``None`` when the path stands outside
    ``root``, spells no component, or no glob matches. ``path_class``'s own
    answer keeps every byte."""
    return _class_match(path, root, data=data, classes=classes)


def compiled_class_globs(stop: str | None, data: dict,
                         classes: dict | None = None) -> list[tuple[str, list]]:
    """The compiled globs of every class that precedes ``stop`` in
    ``[_product].precedence``, each class's globs read from ``data`` by the
    class's ``from_config`` (policy classes.toml) and compiled by
    :func:`vsdd.globs.glob_regex`, as ``(class, regexes)`` pairs in the
    precedence's own order — ``stop`` ``None`` walks the whole precedence.
    The precedence's one home (C1-5): :func:`path_class` asks it a
    precedence at a time, and the toolchain file's hold-back
    (:mod:`vsdd.state.toolchain`) asks it once of the planned table, so
    the two readings of the classes above a class cannot drift apart."""
    from .globs import glob_regex
    from .policy import load as load_policy

    if classes is None:
        classes = load_policy("classes")
    rows: list[tuple[str, list]] = []
    for name in classes["_product"]["precedence"]:
        if stop is not None and name == stop:
            break
        from_config = classes.get(name, {}).get("from_config", "")
        section, _, key = from_config.partition(".")
        value = (data.get(section) or {}).get(key, []) if isinstance(data, dict) else []
        # A value that is no list passes over, as the base's loop passed it
        # over: the loop read a class only where no earlier class's globs had
        # matched, so a later class holding no list was read never and the
        # answer stood (the finding ORCH-1343). No configuration the loader
        # passes reaches this: config.py refuses such a table at the load,
        # and hooks/paths.py hands the loaded configuration over.
        globs = value if isinstance(value, list) else []
        rows.append((name, [glob_regex(str(one)) for one in globs]))
    return rows


def path_class(path, *, root=None, config=None,
               classes: dict | None = None) -> str | None:
    """The product class of an absolute path, by ``[_product].precedence``
    (state-core.md 3.4).

    The first class in the precedence whose ``from_config`` globs match the
    path relative to the root of the git worktree holding it. ``None`` when
    no glob matches, when the path is in no project, or when it is under
    ``.factory/``. ``root`` and ``config`` spare a caller that has them the
    search and the load (the hook passes both); when ``path_class`` loads the
    file itself, an invalid one raises ``ConfigError``. ``classes`` hands the
    shipped class table down (the hook's context parsed it for its own call,
    ORCH-1644 (T1)); ``None`` loads the table here, as today.
    """
    from .config import ConfigError  # re-exported name, kept close to its use
    from .config import load as load_config

    del ConfigError  # only named for the contract; loads() raises it
    path = Path(os.path.abspath(path))
    if root is None:
        root = find_project_root(path, home=os.environ.get("HOME"))
        if root is None:
            return None
    root = Path(os.path.abspath(root))
    state_dir = root / FACTORY_DIR
    try:
        relative_to_root = path.relative_to(root)
    except ValueError:
        return None
    if relative_to_root.parts[:1] == (FACTORY_DIR,):
        return None
    if config is None:
        config = load_config(state_dir / CONFIG_NAME)
    data = getattr(config, "data", config)

    # At a hub the classes' globs are the member's view's (plan
    # widen/wave-4/hub-state.md: the member's [paths] govern its tree), the
    # member read from the tree the path sits in; a story worktree of a
    # member — under the hub's .worktrees — names its member through the
    # worktree's own main checkout. The member is read against the project
    # root, which a caller's ``root`` hint need not be (a worker judges the
    # paths of a story worktree through ``root=<the worktree>``).
    from .hub import is_hub as _layout_is_hub

    if _layout_is_hub(config):
        from .hub import repo_of_tree, view

        hub_root = root
        try:
            configured = (hub_root / FACTORY_DIR / CONFIG_NAME).is_file()
        except OSError:
            configured = False
        if not configured:
            hub_root = find_project_root(path, home=os.environ.get("HOME"))
            if hub_root is None:
                hub_root = root
        repo = repo_of_tree(hub_root, config, path)
        if not repo:
            holder = _holding_worktree_root(path)
            if holder is not None:
                main = main_checkout(holder)
                if main is not None:
                    repo = repo_of_tree(hub_root, config, main)
        if repo:
            data = getattr(view(config, repo), "data", None) or data

    worktree_root = _holding_worktree_root(path) or root
    return _class_match(path, worktree_root, data=data, classes=classes)
