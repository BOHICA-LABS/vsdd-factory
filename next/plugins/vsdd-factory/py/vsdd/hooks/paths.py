"""Path classes of a call's target (plan hook-runner-b 3.1; [[table:path-classes]]).

``classes_of`` answers "which classes contain this path". One function, used
by ``Ctx.classes`` and ``Ctx.classes_of``; no second precedence list and no
second glob matcher: the state-directory classes are matched with
:func:`vsdd.globs.glob_regex` (S1's one translation), the product classes come
from :func:`vsdd.project.path_class` (S1's one precedence resolver), and the
computed classes are the five of ``classes.toml``'s closing comment, the
computed ``holdout`` of a walled spike's kept worktree read only for a caller
whose row denies it ([[rule:spike-bounds]]).

Class matching tests both forms of the path, as [[topic:rule-model]] 2.5
says: the literal form, absolute and anchored under the project, and the
symlink-resolved form. The answer is their union, the literal form's classes
first, so a write through a symlink is judged by its destination and by the
place the call names.

The regions are separate, as ``classes.toml``'s closing comment has it: per
form, a path of the project (state classes, or the product class and
``project``) is never also ``tmp``, ``tmp`` only for a path outside the
project, and ``outside`` only for a path under none of the project, the
plugin directory and the temporary directory. The union keeps every class of
both forms (S3R-hook-runner-b-C1-1): an in-project symlink whose destination
lies outside them all is ``project`` by its spelling and ``outside`` by its
destination, and both are true — a wall that admits ``project`` must not
wave the destination through.

Two ``own-worktree`` gaps are deliberate at this depth (S3R-hook-runner-b-11):
:func:`vsdd.project.containing_worktree` answers ``None`` outside
``.worktrees/``, so the platform's throwaway worktree is never
``own-worktree``, and the union with the worktree a spike runner's ledger
entry records arrives with spike-bounds (H8), which builds and tests both.

A policy table that does not load raises :class:`hooks.policy.PolicyInvalid`
on every branch: the state branch reads the table here, and the product
branch's ``path_class`` loads ``classes.toml`` itself, so its faults are
re-raised as ``PolicyInvalid`` too — ``policy_invalid`` for the rule that
read the field ([[topic:hook-failure]]).
"""

from __future__ import annotations

import os
import re
import tempfile
import unicodedata
from dataclasses import dataclass
from pathlib import Path, PurePath

from ..globs import glob_regex
from .policy import PolicyInvalid, tables

__all__ = [
    "classes_of",
    "forms_of",
    "stray_state_path",
    "write_grants",
    "tmp_root",
    "slash_tmp",
    "physical_form",
    "own_roots",
    "linked_worktree_of",
    "walled_at",
    "walled_roots",
    "Form",
    "Grant",
    "REGIONS",
    "COMPUTED_CLASSES",
    "FILE_TOOLS",
]


#: The regions of one path form, first that holds ([[topic:rule-model]]).
REGIONS = ("state", "project", "plugin", "tmp", "outside")

# The classes the code computes instead of reading from ``classes.toml``:
# the two region grants, the two remaining regions, and the product-tree
# sentinel (the closing comment of ``classes.toml``).
COMPUTED_CLASSES = ("project", "own-worktree", "tmp", "outside", "unclassified")

# The file-writing tools one write-scopes judgement covers. One copy: the
# rule and this module read it here; ``rules/tests_first.py`` keeps its own
# copy until rules-order moves the grants (wave 2, plan 1.3).
FILE_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")


@dataclass(frozen=True)
class Form:
    """One form of a measured path: the absolute path as it is judged (the
    spelling the call names, or the on-disk spelling where the filesystem
    folds case), the classes that contain it, and the first region of
    ``REGIONS`` that holds."""

    path: Path
    classes: tuple[str, ...]
    region: str


@dataclass(frozen=True)
class Grant:
    """One entry of a wall row's ``write`` list, parsed: the class (a class
    of ``classes.toml``, ``project`` or ``own-worktree``), whether the grant
    is ``:create``, the marker ``""``/``"frozen"``/``"before-red"``, the
    ``@<method>`` restriction (``""`` when none), and the raw text."""

    cls: str
    create: bool
    marker: str
    method: str
    text: str


#: The process-relative names, and the ``/proc`` spellings they are links
#: to on Linux (ORCH-145): one form, their literal spelling, of region
#: ``outside``, whatever the platform — never resolved through the judging
#: process, whose descriptors differ per process. One home of the names,
#: shared with ``rules/write_scopes._process_device_path``.
_PROCESS_DEVICE_SPELLINGS = (
    "/dev/fd/0", "/dev/fd/1", "/dev/fd/2",
    "/dev/stdin", "/dev/stdout", "/dev/stderr",
)


def is_process_device(text: str) -> bool:
    """Whether the spelling names one of the process-relative devices: an
    exact ``/dev`` stream or descriptor name, any ``/dev/fd/<n>``, and what
    they are links to on Linux — ``/proc/self/fd/<n>``,
    ``/proc/<pid>/fd/<n>`` and the ``/proc/self`` streams."""
    text = os.path.normpath(str(text))
    if text in _PROCESS_DEVICE_SPELLINGS:
        return True
    if text.startswith("/dev/fd/"):
        return text[len("/dev/fd/"):].isdigit()
    parts = [one for one in text.split("/") if one]
    if len(parts) == 4 and parts[0] == "proc" and parts[2] == "fd" \
            and parts[3].isdigit() and (parts[1] == "self" or parts[1].isdigit()):
        return True
    if len(parts) == 3 and parts[0] == "proc" and parts[1] == "self" \
            and parts[2] in ("stdin", "stdout", "stderr"):
        return True
    return False


def classes_of(path, project, where=None, plugin_root: str = "",
               classes: dict | None = None) -> tuple[str, ...]:
    """The classes of ``path`` in ``project``: the matched classes, then the
    computed ones, of the literal and the resolved form of the path taken
    together. ``project`` is the context's project (a
    :class:`vsdd.project.Project`); ``where`` is the call's effective
    directory for ``own-worktree``; ``plugin_root`` is the platform's
    ``CLAUDE_PLUGIN_ROOT`` when it gave one. A process-relative name is
    judged by its spelling alone (ORCH-145). ``classes`` is the shipped
    class table the caller parsed for its own call (the hook's context
    hands it down, ORCH-1644 (T1)); ``None`` lets the product branch load
    the table, as every other caller answers."""
    if is_process_device(path):
        return ("outside",)
    if project is not None:
        tables()  # a table that does not load is a refusal on every branch
    forms = _forms(Path(os.path.abspath(path)), project)
    names = _classify(forms[0], project, where, plugin_root, classes=classes)
    for form in forms[1:]:
        names = _union(names, _classify(form, project, where, plugin_root, classes=classes))
    return tuple(names)


def forms_of(path, project, where=None, plugin_root: str = "", raw: str | None = None) -> tuple[Form, ...]:
    """One :class:`Form` per form of ``path`` — the place the call names
    first, then the destination; one form when they agree or ``project`` is
    ``None``. A form's classes are its own, never the union: a wall that
    admits the place a link stands must still judge where the link lands.
    ``raw`` is the path as the call typed it, before lexical normalisation;
    when it carries a ``..`` component, the physical form — its resolved
    path, ``..`` taken against the symlinked directory — is judged beside
    them (finding WR-walls-write-8). A process-relative name is one form, its
    literal spelling, of region ``outside`` (ORCH-145)."""
    if is_process_device(path):
        return (Form(Path(os.path.normpath(str(os.path.abspath(path)))),
                     ("outside",), "outside"),)
    if project is not None:
        tables()
    measured = []
    for form_path in _forms(Path(os.path.abspath(path)), project, where, raw):
        names = _classify(form_path, project, where, plugin_root)
        measured.append(Form(form_path, tuple(names), _region(form_path, project, plugin_root)))
    return tuple(measured)


def stray_state_path(path, project) -> Path | None:
    """Check 5's one home, for reads too. When ``path`` or its resolved form
    has a component ``.factory`` — a case variant too, where the filesystem
    folds case (D7, finding WR-walls-write-7) — and neither form lies under
    the resolved ``project.state_dir``: the resolved project root,
    ``.factory`` and what follows the last such component. Else ``None``.

    Both forms are searched (finding ORCH-699): the typed spelling carries
    no ``.factory`` component when the folder is reached through a link of
    another name — ``<worktree>/lnk-dotfactory -> <worktree>/.factory`` —
    and the parts of the resolved form are tested beside the typed ones, so
    a read spelled through such a link answers as the spelling through
    ``.factory`` answers. A link that leads elsewhere — a destination with
    no ``.factory`` part — answers as before. Of the resolved form, a
    ``.factory`` component of the resolved root's own path counts only when
    the resolved path lies outside the root; when it lies under the root —
    the containment decided by identity, at the first ancestor of the
    resolved path that exists and is ``os.path.samefile`` the root, as the
    on-disk spellings decide it — only a component at or below that anchor
    is a segment of the path, so a project kept under a folder named
    ``.factory`` and reached through a link reads its own source as the
    base reads it (finding co-final-product-19-C2-1), and a second spelling
    of the root's own path of another depth cuts at its own depth, so a
    stray read spelled through it is refused as the plain spelling refuses
    (finding co-final-product-19-r2-C2-1). The typed form is judged exactly
    as the base judges it.

    Containment is decided on the on-disk spellings and by identity: where
    the filesystem folds, both the typed and the resolved form are re-rooted
    at the resolved root and respelled below it (``_disk_spelling``, the one
    spelling of ``_forms``), so a spelling through a case variant of the
    root's own name or of an ancestor's reaches the state directory; the
    prefix up to the ``.factory``-named component of either form, when it
    exists and is ``os.path.samefile`` the state directory, is inside it
    beside them (finding WR-walls-write-C1-2) — the resolved form's
    components only when the typed form carries none, so the identity
    answer never takes a base refusal back."""
    if project is None:
        return None
    tables()
    path = Path(os.path.abspath(path))
    parts = path.parts
    resolved = Path(os.path.realpath(path))
    rparts = resolved.parts
    root = Path(os.path.realpath(project.root))
    folds = _folds(root)
    indexes = [index for index, part in enumerate(parts) if part == ".factory"]
    rindexes = [index for index, part in enumerate(rparts) if part == ".factory"]
    if folds:
        if not indexes:
            indexes = [
                index
                for index, part in enumerate(parts)
                if _folded(part) == _folded(".factory")
            ]
    # The resolved form adds a refusal only for a `.factory` component below
    # the resolved root, when the resolved path lies under the root, and for
    # any component, when it lies outside the root: a component of the
    # resolved root's own path is no segment of a path inside the project,
    # and the typed form is judged exactly as the base judges it (finding
    # co-final-product-19-C2-1, rulings T2 and T4). The candidates are found
    # lexically, before any disk access — the exact indexes and, where the
    # filesystem folds, the case variants of the resolved parts — and the
    # containment is decided only when a candidate exists, so a call whose
    # path holds no `.factory`-like component answers before any disk round
    # (finding co-final-product-19-r2-C2-2). Where the filesystem folds, the
    # containment is decided by identity, at the anchor: the first ancestor
    # of the resolved path that exists and is ``os.path.samefile`` the root,
    # the walk ``_disk_spelling`` takes, and the cut that drops the root's
    # own components is taken at the anchor's depth, not at the raw root's —
    # a second spelling of the root's own path of another depth (a firmlink,
    # a bind or null mount on a folding volume) cuts at its own depth, so
    # the refusal stands through a shorter spelling and a longer one spells
    # no root-own segment (finding co-final-product-19-r2-C2-1). And the
    # filter runs before the fill: a root-own candidate the filter drops
    # must not stop the resolved form's case variants below the root from
    # being filled (finding co-final-product-19-r2-C1-1).
    exact_rindexes = list(rindexes)
    folded_rindexes = (
        [
            index
            for index, part in enumerate(rparts)
            if _folded(part) == _folded(".factory")
        ]
        if folds
        else []
    )
    under_root = False
    cut = len(root.parts)
    if indexes or exact_rindexes or folded_rindexes:
        if folds:
            for parent in (resolved, *resolved.parents):
                try:
                    if os.path.exists(parent) and os.path.samefile(parent, root):
                        under_root = True
                        cut = len(parent.parts)
                        break
                except OSError:
                    continue
        else:
            under_root = _under(resolved, root)
        if under_root:
            rindexes = [index for index in exact_rindexes if index >= cut]
    if folds and not rindexes:
        rindexes = folded_rindexes
        if under_root:
            rindexes = [index for index in rindexes if index >= cut]
    if not indexes and not rindexes:
        return None
    state = Path(os.path.realpath(getattr(project, "state_dir", root / ".factory")))
    measured = path
    if folds:
        # Where the filesystem folds case, containment is decided on the
        # on-disk spelling of both the typed and the resolved form, each
        # re-rooted at the root and respelled below it — the one spelling of
        # ``_forms`` (finding widen-walls-write-r3-C2-1): a case variant of
        # the root's own name, or of an ancestor's, collapses onto the root's
        # own spelling, and a case variant of the segment names the directory
        # its listing spells (finding WR-walls-write-C1-2).
        listing: dict = {}
        measured = _disk_spelling(path, root, listing)
        resolved = _disk_spelling(resolved, root, listing)
    if _under(measured, state) or _under(resolved, state):
        return None
    # The resolved form's components are searched only when the typed form
    # carries no segment: a prefix of the resolved path that is
    # ``os.path.samefile`` the state directory is that directory beside the
    # ``_under`` answers above, so the half decides only for the calls the
    # typed form alone would wave through — a link that reaches the state
    # directory itself stays inside it (finding ORCH-699) — and never for a
    # call the typed segment refuses, which the base refused too: on a bind
    # mount the half there could only take a base refusal back (finding
    # co-final-product-19-C1-2).
    for form, form_indexes in (
        (parts, indexes),
        (rparts, rindexes if not indexes else []),
    ):
        for index in form_indexes:
            # Containment by identity, where the re-rooting cannot speak: the
            # spelling up to the .factory-named component may name the state
            # directory itself, through a spelling no ancestor of the path
            # shares with the root; samefile decides it whatever the spelling
            # took (finding WR-walls-write-C1-2).
            prefix = Path(*form[: index + 1])
            if os.path.exists(prefix) and os.path.samefile(prefix, state):
                return None
    tail_form, tail_indexes = (parts, indexes) if indexes else (rparts, rindexes)
    tail = tail_form[tail_indexes[-1] + 1 :]
    return root.joinpath(".factory", *tail)


_GRANT_PLAIN_CLASSES = ("project", "own-worktree")

#: The suffixes beyond ``:create``, each bound to the one class the spec's
#: grant-suffix list names ([[rule:write-scopes]], "Grant suffixes").
_SUFFIX_CLASSES = {"frozen": "tests", "before-red": "source"}

#: The characters a ``@<method>`` may hold (finding WR-walls-write-9).
_METHOD_PATTERN = re.compile(r"[a-z0-9][a-z0-9-]*")


def write_grants(row) -> tuple[Grant, ...]:
    """The row's ``write`` list parsed into :class:`Grant` entries; ``()``
    when the row has no ``write``. A list that is not a list of strings, or
    a grant outside the grammar
    ``<class>[:create|:frozen|:before-red][@<method]`` — ``:frozen`` only on
    ``tests``, ``:before-red`` only on ``source``, and a ``@<method>`` of
    lowercase letters, digits and dashes — is :class:`PolicyInvalid`."""
    tables()
    raw = row.get("write", [])
    if not isinstance(raw, list) or any(not isinstance(item, str) for item in raw):
        raise PolicyInvalid(f"the write list of {row.get('name', '?')} is not a list of strings")
    return tuple(_grant(item) for item in raw)


def _grant(text: str) -> Grant:
    base, at, method = text.partition("@")
    cls, colon, suffix = base.partition(":")
    create = False
    marker = ""
    if colon:
        if suffix == "create":
            create = True
        elif _SUFFIX_CLASSES.get(suffix) == cls:
            marker = suffix
        else:
            raise PolicyInvalid(f"the grant {text!r} is outside the grant grammar")
    if at and not _METHOD_PATTERN.fullmatch(method):
        # an @ that names nothing, or a method with letters the grammar
        # does not hold, is a silent widening the rule refuses instead
        # (finding WR-walls-write-9)
        raise PolicyInvalid(f"the grant {text!r} is outside the grant grammar")
    if not cls:
        raise PolicyInvalid(f"the grant {text!r} names no class")
    classes = tables().classes
    known = cls in _GRANT_PLAIN_CLASSES or (
        cls != "_product" and isinstance(classes.get(cls), dict)
    )
    if not known:
        raise PolicyInvalid(f"the grant {text!r} names an unknown class")
    return Grant(cls=cls, create=create, marker=marker, method=method if at else "", text=text)


def _forms(literal: Path, project, where=None, raw: str | None = None) -> list[Path]:
    """The forms of the path to classify, literal leaning first: the path as
    the call spells it, anchored under the project when the spelling allows,
    and its resolved form. Without a project, or when both forms agree, only
    the resolved form is classified. Where the filesystem folds case, every
    form is respelled on disk below the root (D7) — ``realpath`` keeps the
    typed spelling, and the globs of ``classes.toml`` match stored names.
    A typed spelling with a ``..`` after a symlinked component adds the
    physical form: ``realpath`` of the raw text, whose ``..`` binds to the
    symlink's target (finding WR-walls-write-8)."""
    anchored = _anchored(literal, project)
    resolved = Path(os.path.realpath(literal))
    if anchored is None or anchored == resolved:
        forms = [resolved]
    else:
        forms = [anchored, resolved]
    if raw is not None and ".." in PurePath(raw).parts:
        physical = physical_form(raw, where)
        if physical is not None and physical not in forms:
            forms.append(physical)
    if project is not None:
        root = Path(os.path.realpath(project.root))
        if _folds(root):
            listing: dict = {}
            respelled: list[Path] = []
            for form in forms:
                spelled = _disk_spelling(form, root, listing)
                if spelled not in respelled:
                    respelled.append(spelled)
            forms = respelled
    return forms


def physical_form(raw, where) -> Path | None:
    """The physical form of the text as typed (finding fix-walls-read-C1-3,
    one home of the third derivation): ``realpath`` of ``raw`` joined to
    ``where``, whose ``..`` binds to a symlinked component's target. ``None``
    without a ``..`` component — there is nothing the lexical form does not
    already name. The one caller of the three readers (``_forms`` here,
    read-walls' ``Read`` branch and the search-root reader), so the three
    agree by construction."""
    if raw is None:
        return None
    if ".." not in PurePath(str(raw)).parts:
        return None
    base = "" if os.path.isabs(str(raw)) else (where or os.getcwd())
    return Path(os.path.realpath(os.path.join(base, str(raw))))


def _disk_spelling(path: Path, root: Path, listing: dict) -> Path:
    """One spelling on disk (finding widen-walls-write-r3-C2-1, the one home
    of D7): the path re-rooted at its first ancestor that is
    ``os.path.samefile`` the resolved root — the walk of ``_anchored``
    (S3R-hook-runner-b-6) — then respelled below the root with ``_on_disk``.
    A spelling through a case variant of the root's own name, or of an
    ancestor's, collapses onto the root's own spelling, so the typed and the
    resolved form of such a path are one form. Applied to every form, the
    resolved one included."""
    path = Path(os.path.abspath(path))
    for parent in (path, *path.parents):
        try:
            if os.path.exists(parent) and os.path.samefile(parent, root):
                path = root.joinpath(path.relative_to(parent))
                break
        except OSError:
            continue
    return _on_disk(path, root, listing)


def _anchored(literal: Path, project) -> Path | None:
    """The literal path beneath the resolved project root, when its spelling
    allows: a symlink at the leaf stays literal — that is the form whose
    classes say where the call names the file — and a spelling through a
    symlinked ancestor of the root (macOS spells ``/var`` for the resolved
    ``/private/var``; the session root itself is resolved, so the ancestry is
    collapsed first) anchors at the resolved parent
    (S3R-hook-runner-b-6). ``None`` when the literal relates to no project
    root, not even by resolved ancestry: the resolved form alone carries the
    answer."""
    if project is None:
        return None
    root = Path(os.path.realpath(project.root))
    if _under(literal, root):
        return literal
    spelled = Path(os.path.abspath(project.root))
    if spelled != root and _under(literal, spelled):
        return root.joinpath(literal.relative_to(spelled))
    for parent in literal.parents:
        # The first parent that is the root's own directory, spelled through
        # an alias: the path is anchored there with its leaf kept literal
        # (S3R-hook-runner-b-6). A parent that does not exist is skipped by
        # the guard; samefile's own answer decides for the rest.
        if not os.path.exists(parent):
            continue
        if os.path.samefile(parent, root):
            return root.joinpath(literal.relative_to(parent))
    anchored = Path(os.path.realpath(literal.parent)) / literal.name
    return anchored if _under(anchored, root) else None


def _classify(abs_path: Path, project, where, plugin_root: str,
              classes: dict | None = None) -> list[str]:
    """The classes of one absolute path form: the matched classes, then the
    computed ones. ``project`` first, then ``tmp``, then ``outside``; a path
    of the project is never ``tmp`` and never ``outside``."""
    names: list[str] = []
    root = Path(os.path.realpath(project.root)) if project is not None else None
    if root is not None:
        in_state = _under(abs_path, root / ".factory")
        in_project = _under(abs_path, root)
        if in_state:
            names.extend(_glob_classes(abs_path, root))
        else:
            # D5 (finding F4): a class with globs — ``reference``, matched
            # from the root wherever the path lies — replaces the product
            # class outside the state directory.
            globbed = _glob_classes(abs_path, root)
            if globbed:
                names.extend(globbed)
            else:
                names.extend(_product_classes(abs_path, project, root, classes=classes))
            if in_project:
                names.append("project")
        if _in_own_worktree(abs_path, root, where) or _under_roots(abs_path, where, root, project):
            names.append("own-worktree")
        if walled_at(abs_path, project, where) is not None:
            names.append("holdout")
        if in_project:
            return names
    if plugin_root and _under(abs_path, Path(os.path.realpath(plugin_root))):
        pass  # the plugin directory is tested before tmp: never tmp there (D6)
    elif _under(abs_path, _tmp_root()) or _under(abs_path, _slash_tmp()):
        names.append("tmp")
    elif not _under_any(abs_path, project, plugin_root, root):
        names.append("outside")
    return names


def _region(abs_path: Path, project, plugin_root: str) -> str:
    """The first region of ``REGIONS`` that holds: ``state``, ``project``,
    ``plugin``, ``tmp`` (the resolved temporary directory or the resolved
    ``/tmp``, D6) or ``outside``."""
    root = Path(os.path.realpath(project.root)) if project is not None else None
    if root is not None:
        if _under(abs_path, root / ".factory"):
            return "state"
        if _under(abs_path, root):
            return "project"
    if plugin_root and _under(abs_path, Path(os.path.realpath(plugin_root))):
        return "plugin"
    if _under(abs_path, _tmp_root()) or _under(abs_path, _slash_tmp()):
        return "tmp"
    return "outside"


def _union(literal_names: list[str], resolved_names: list[str]) -> tuple[str, ...]:
    """Both forms taken together: the spelling-anchored form's order first,
    then the resolved form's additions. Every class of both forms is kept
    (S3R-hook-runner-b-C1-1) — dropping ``outside`` when a containing region
    is present would erase the destination of an in-project symlink that
    points outside, whose real answer is both ``project`` and ``outside``."""
    merged: list[str] = []
    for name in literal_names + resolved_names:
        if name not in merged:
            merged.append(name)
    return tuple(merged)


def tmp_root() -> Path:
    """The temporary directory, resolved (one home, D6; the rule's remedy
    names it). ``gettempdir()`` answers the unresolved form — on macOS
    ``/var/folders/.../T``, under the ``/var`` symlink — while every path
    this module classifies is resolved (S3R-hook-runner-b-3)."""
    return Path(os.path.realpath(tempfile.gettempdir()))


def _tmp_root() -> Path:
    """The module's own callers, kept: the public name is
    :func:`tmp_root`."""
    return tmp_root()


def slash_tmp() -> Path:
    """The resolved ``/tmp``, the other spelling of the temporary directory
    (D6, finding F1): a path under ``/tmp`` is ``tmp``, not ``outside``. On
    macOS ``/tmp`` is a link to ``/private/tmp``, so a test against the
    unresolved spelling refuses what it should pass (finding
    fix-walls-read-r2-C2-1)."""
    return Path(os.path.realpath("/tmp"))


def _slash_tmp() -> Path:
    """The module's own callers, kept: the public name is
    :func:`slash_tmp`."""
    return slash_tmp()


def linked_worktree_of(path, root) -> Path | None:
    """The linked worktree that holds ``path``, by git's two pointer files
    (plan 3.4; S4) — the one reader of them. ``d`` is the nearest ancestor of
    the resolved ``path`` with a ``.git`` entry. It answers ``d`` when ``d``
    is below the resolved ``root`` and not under ``root/.factory``, ``d/.git``
    is a file ``gitdir: G``, ``G`` (resolved against ``d``) is a directory in
    ``<root>/.git/worktrees``, and the text of ``G/gitdir`` (stripped,
    resolved against ``G``) is ``d/.git``; else ``None``. Never raises: a
    pointer that cannot be read, or reads as anything else, is not a linked
    worktree."""
    try:
        resolved = Path(os.path.realpath(str(path)))
        base = Path(os.path.realpath(str(root)))
        walked = resolved
        while True:
            if (walked / ".git").exists():
                break
            parent = walked.parent
            if parent == walked:
                return None
            walked = parent
        d = walked
        if not _under(d, base) or _under(d, base / ".factory"):
            return None
        git_entry = d / ".git"
        if not git_entry.is_file():
            return None
        text = git_entry.read_text(encoding="utf-8", errors="replace").strip()
        if not text.startswith("gitdir:"):
            return None
        pointed = Path(text[len("gitdir:"):].strip())
        if not pointed.is_absolute():
            pointed = d / pointed
        g = Path(os.path.realpath(pointed))
        worktrees = base / ".git" / "worktrees"
        if g.parent != worktrees or not g.is_dir():
            return None
        try:
            back = (g / "gitdir").read_text(encoding="utf-8", errors="replace").strip()
        except OSError:
            return None
        back_resolved = Path(back)
        if not back_resolved.is_absolute():
            back_resolved = g / back_resolved
        return d if Path(os.path.realpath(back_resolved)) == d / ".git" else None
    except (OSError, ValueError):
        # ValueError: a forged pointer's text with a NUL byte names no path
        # (finding WR-spike-bounds-4); the reader never raises
        return None


def own_roots(where, root, project=None) -> tuple[Path, ...]:
    """The worktrees the caller may work in, for the ``own-worktree`` class
    (3.4): the carrier's roots — ``()`` or the ledger entry's worktree, the
    promise P15 of hook-core — and, when ``where`` itself sits in a linked
    worktree, that worktree. ``()`` for every caller whose carrier is no
    tuple: no other row's answer changes."""
    carrier = getattr(project, "own_worktrees", None) if project is not None else None
    if not isinstance(carrier, tuple):
        return ()
    roots: list[Path] = []
    if where:
        linked = linked_worktree_of(where, root)
        if linked is not None:
            roots.append(linked)
    for item in carrier:
        if isinstance(item, Path) and item not in roots:
            roots.append(item)
    return tuple(roots)


#: The homes a kept worktree stands in: the platform's and the named spikes'.
_PLATFORM_HOME = (".claude", "worktrees")


def walled_roots(project, where=None):
    """The kept worktrees read as the class ``holdout`` for this caller:
    (resolved root, ledger id) pairs of the project's carrier
    ``walled_worktrees``; ``()`` for a project that carries none. When the
    carrier is ``None`` — the walled place of the ledger cannot be read —
    every directory of the platform's worktree home and every named spike's
    worktree counts, with the id ``""``, but the caller's own roots."""
    if project is None:
        return ()
    carried = getattr(project, "walled_worktrees", ())
    if isinstance(carried, tuple):
        return carried
    if carried is not None:
        return ()
    from ..project import classify_worktree

    root = Path(os.path.realpath(project.root))
    own = list(own_roots(where, root, project))
    seated = linked_worktree_of(where, root) if where else None
    if seated is not None:
        own.append(seated)  # the caller's own worktree, whatever its row
    found = []
    for home, wanted in ((root.joinpath(*_PLATFORM_HOME), None), (root / ".worktrees", "spike")):
        try:
            names = sorted(os.listdir(home))
        except OSError:
            continue
        for name in names:
            if wanted is not None:
                kind = classify_worktree(name)
                if kind is None or kind.kind != wanted:
                    continue
            path = Path(os.path.realpath(home / name))
            if not path.is_dir() or any(_under(path, one) for one in own):
                continue
            found.append((path, ""))
    return tuple(found)


def walled_at(path, project, where=None):
    """The ledger id of the walled spike whose kept worktree holds ``path``
    (``""`` when the ledger cannot be read), or ``None``."""
    path = Path(path)
    for root, ident in walled_roots(project, where):
        if _under(path, root):
            return ident
    return None


def _glob_classes(resolved: Path, root: Path) -> list[str]:
    """The one specificity scan of the class table (finding WB-walls-write-5):
    every class whose globs match the path relative to the project root,
    innermost first. Inside the state directory this is the state class
    answer; outside it, a globbed class — ``reference`` — replaces the
    product class (D5, finding F4)."""
    if not _under(resolved, root):
        return []
    relative = resolved.relative_to(root).as_posix()
    matched: list[tuple[int, str]] = []
    for name, spec in tables().classes.items():
        if not isinstance(spec, dict):
            continue
        globs = spec.get("globs")
        if not isinstance(globs, list):
            continue
        depth = max(
            (
                _specificity(str(glob))
                for glob in globs
                if glob_regex(str(glob)).fullmatch(relative)
            ),
            default=-1,
        )
        if depth >= 0:
            matched.append((-depth, name))
    matched.sort()
    return [name for _, name in matched]


def _folds(root: Path) -> bool:
    """Whether the filesystem folds case at ``root`` (D7): ``<root>/.FACTORY``
    is the file ``<root>/.factory``. A fault other than a missing file — a
    directory that cannot be entered — is the caller's refusal, not a
    silent ``False`` (finding WR-walls-write-3)."""
    variant = root / ".FACTORY"
    plain = root / ".factory"
    if not (variant.exists() and plain.exists()):
        return False
    return os.path.samefile(variant, plain)


def _folded(text: str) -> str:
    return unicodedata.normalize("NFC", text).casefold()


def _on_disk(path: Path, root: Path, listing: dict) -> Path:
    """``path`` with every existing component below ``root`` respelled as the
    directory's own listing spells it: NFC, case-folded names, compared
    component by component (D7, finding F2). A component that exists only in
    the call's spelling — a file not yet written — keeps that spelling, and
    so does everything below it: once a component is not found — its
    directory's listing is empty or absent, or holds no folded spelling of
    it — nothing below it is listed, so a path that does not exist is never
    handed to :func:`os.listdir` and no word can build a path the system
    could never spell (finding ORCH-25). Four faults of ``listdir`` say
    only that a directory cannot exist as typed, and read like absence:
    :class:`FileNotFoundError`; :class:`NotADirectoryError`, a word that
    continues below a file; and an :class:`OSError` whose ``errno`` is
    ``ENAMETOOLONG`` or ``ELOOP`` — the listing of a directory that exists
    but cannot be named by its absolute path: an existing chain whose
    length is past the system's path limit, or a word that crosses a
    symlink loop. A component past the file-name limit is caught by the
    absent rule before any listing. The component and everything below
    keep the typed spelling. A directory that exists and cannot be listed
    raises the remaining :class:`OSError` of ``os.listdir`` —
    :class:`PermissionError` among them (plan 3.1; finding
    WR-walls-write-3; the runner's ``rule_error``)."""
    import errno

    try:
        rest = path.relative_to(root)
    except ValueError:
        return path
    current = root
    parts: list[str] = []
    absent = False
    for part in rest.parts:
        if absent:
            # a component that is not there spells the rest as typed, and a
            # directory below it cannot exist: nothing below is listed
            parts.append(part)
            continue
        key = str(current)
        if key not in listing:
            try:
                listing[key] = os.listdir(current)
            except (FileNotFoundError, NotADirectoryError):
                # FileNotFoundError: the component does not exist yet;
                # NotADirectoryError: the word continues below a file —
                # both read as absence (finding ORCH-25); every other
                # fault of listdir surfaces (finding WR-walls-write-3:
                # a directory that cannot be listed is OSError, the
                # runner's rule_error)
                listing[key] = None
            except OSError as exc:
                if exc.errno not in (errno.ENAMETOOLONG, errno.ELOOP):
                    raise
                # ENAMETOOLONG: an existing chain whose absolute path is
                # past the system's path limit — a component past the
                # file-name limit is caught by the absent rule above;
                # ELOOP: a word that crosses a symlink loop. Either way
                # the directory cannot exist as typed (findings ORCH-25,
                # fix-paths-long-C1-3)
                listing[key] = None
        names = listing[key]
        chosen = part
        if names:
            folded = _folded(part)
            if part not in names:
                for name in names:
                    if _folded(name) == folded:
                        chosen = name
                        break
                else:
                    # the listing holds no spelling of the component: it is
                    # not there, and nothing below it is listed
                    absent = True
        else:
            absent = True
        parts.append(chosen)
        current = current / chosen
    return root.joinpath(*parts)


def _product_classes(resolved: Path, project, root: Path,
                     classes: dict | None = None) -> list[str]:
    """The product class by S1's precedence, or ``unclassified``. A fault of
    the table ``path_class`` loads is a refusal, not a crash (the finding
    S3R-hook-runner-b-5 probe: ``FileNotFoundError: classes.toml missing``).
    ``classes`` is the shipped table handed down by a caller that parsed it
    for its own call; ``None`` loads it in :func:`path_class`, as today."""
    from ..project import path_class

    try:
        product = path_class(resolved, root=root, config=project.config,
                             classes=classes)
    except (OSError, ValueError) as exc:  # FileNotFoundError, TOMLDecodeError
        raise PolicyInvalid(f"the class table does not load: {exc}") from exc
    return [product if product is not None else "unclassified"]


def _specificity(glob: str) -> int:
    """Literal path components of one glob: ``.factory/specs/product/brief.md``
    is 4, ``.factory/specs/product/**`` is 3, ``.factory/cycles/*/decisions/**``
    is 3."""
    return sum(
        1
        for part in glob.split("/")
        if part and not (set(part) & set("*?"))
    )


def _under_roots(path: Path, where, root: Path, project) -> bool:
    """``own-worktree`` by the carrier (3.4): inside a root of
    :func:`own_roots` — for the spike row, the worktree its ledger entry
    records and the linked worktree that holds ``where``. Every other row's
    carrier is no tuple, so this answers nothing for them (``wt::others``)."""
    return any(_under(path, item) for item in own_roots(where, root, project))


def _in_own_worktree(resolved: Path, root: Path, where) -> bool:
    """``own-worktree``: inside the worktree that holds ``where``. Never the
    main checkout: ``containing_worktree`` answers ``None`` outside
    ``.worktrees/``."""
    if not where:
        return False
    from ..project import containing_worktree

    worktree = containing_worktree(Path(os.path.realpath(where)), root=root)
    if worktree is None:
        return False
    return _under(resolved, Path(os.path.realpath(worktree.path)))


def _under(path: Path, base: Path) -> bool:
    try:
        path.relative_to(base)
    except ValueError:
        return False
    return True


def _under_any(path: Path, project, plugin_root: str, root: Path | None) -> bool:
    """Whether the path is inside something named by ``outside``'s complement:
    the project, the plugin directory or the temporary directory (the project
    and tmp are checked by the caller)."""
    if root is not None and _under(path, root):
        return True
    if plugin_root and _under(path, Path(os.path.realpath(plugin_root))):
        return True
    return _under(path, _tmp_root())
