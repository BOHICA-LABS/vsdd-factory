"""Which lock is in force for a state path (plan artifacts-rule 3.2;
[[topic:spec-lock]], [[rule:artifacts]]).

Three locks, in the order the rule and ``vsdd validate`` weigh them: a kind
the record stores froze once and for all (``frozen``), the two guidance files
while a cycle is open (``guidance``), and the specification set while the
latest ``spec`` decision is approved and no amendment run is live
(``set``). The predicates are the record stores' own
(:mod:`vsdd.state.decisions`), read and never retyped; the class globs are
the shipped classes table's; the kinds are the shipped registry's.

A path the lock cannot be measured for answers ``LockUnmeasured`` here and
``lock_unreadable`` in the callers: a lock that switches the check off
without saying so is the worst defect this project can have.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

from ..globs import glob_regex
from ..policy import load as load_policy
from . import artifacts as A
from . import decisions as DEC
from .digests import BRIEF_CLASS, GUIDANCE_CLASS, SPEC_CLASSES
from .gitrun import GitError
from .store import StoreError, StoreRefused, root_of, safe_segment

__all__ = []  # the facade lists only state-api names


class LockUnmeasured(Exception):
    """A path the lock cannot be placed for: a ``lock`` cell nothing answers
    for (``cause`` ``unanswered_cell``), or a stem no record can carry
    (``cause`` ``unplaced_stem``)."""

    def __init__(self, message: str, cause: str):
        super().__init__(message)
        self.cause = cause


@dataclass(frozen=True)
class Lock:
    """One lock in force: ``frozen``, ``guidance`` or ``set``, on the
    project-relative path ``rel``, of the artifact kind ``artifact``."""

    kind: str
    rel: str
    artifact: str


# The class names are digests' one definition, read here and not spelled a
# second time (plan F5, WB-artifacts-rule-5): the guidance class first,
# because a contained class is matched before the class that holds it.


def governs(rel: str) -> str:
    """``"guidance"`` when a glob of the guidance class matches the
    project-relative path; ``"set"`` when one of the three specification
    classes does and the brief class does not; else ``""``."""
    posix = Path(rel).as_posix()
    classes = load_policy("classes")
    if _any_class(classes, (GUIDANCE_CLASS,), posix):
        return "guidance"
    if _any_class(classes, SPEC_CLASSES, posix) and not _any_class(classes, (BRIEF_CLASS,), posix):
        return "set"
    return ""


def _any_class(classes, names, posix: str) -> bool:
    for name in names:
        for glob in classes.get(name, {}).get("globs", []):
            if glob_regex(glob).fullmatch(posix):
                return True
    return False


def reason(lock: Lock) -> str:
    """The block sentence of one lock; the ``set`` sentence is the one
    ``catalogue``'s interim rule read."""
    if lock.kind == "set":
        return f"{lock.rel}: the specification is approved and locked; it changes in an amendment run"
    if lock.kind == "guidance":
        return f"{lock.rel}: guidance is locked while a cycle is open; it is edited between cycles"
    frozen = {
        "adr": "an approved specification accepted this decision record",
        "verification-property": "this property is proven",
        "story": "this story is delivered",
    }
    return f"{lock.rel} is frozen: {frozen.get(lock.artifact, f'this {lock.artifact} is final')}"


def write_lock(project, rel: str) -> Lock | None:
    """The lock a write of ``rel`` meets now, or ``None`` when none does.

    Raises :class:`LockUnmeasured` for a path it cannot place — a ``lock``
    cell nothing answers for, a stem no record can carry — and the
    predicates' :class:`~vsdd.state.store.StoreCorrupt`; nothing else. The
    order is the plan's D4: a kind the record stores freeze, then guidance,
    then the specification set.
    """
    posix = Path(rel).as_posix()
    kind_name = A.kind_of(posix)
    registry_ = A.registry()
    row = registry_.kinds.get(kind_name) if kind_name is not None else None
    cell = row.lock if row is not None else ""
    if cell and cell != "spec":
        if kind_name not in DEC.FROZEN_KINDS:
            raise LockUnmeasured(
                f"{posix}: the {kind_name} row's lock cell {cell!r} is answered by no record store",
                cause="unanswered_cell",
            )
        if not _placed(row, posix):
            raise LockUnmeasured(f"{posix}: no record can carry this stem", cause="unplaced_stem")
        if DEC.artifact_locked(project, posix):
            return Lock("frozen", posix, kind_name or "")
    return _unfrozen(project, posix, kind_name)


def _unfrozen(project, posix: str, kind_name: str | None) -> Lock | None:
    """The locks after the frozen step of ``write_lock``: the guidance class
    while a cycle is open, then the specification set."""
    klass = governs(posix)
    if klass == "guidance" and DEC.guidance_locked(project):
        return Lock("guidance", posix, kind_name or "")
    if klass == "set" and DEC.spec_locked(project):
        return Lock("set", posix, kind_name or "")
    return None


def _placed(row, posix: str) -> bool:
    """Whether the record stores can place the file: a kind with a ``stem``
    cell (flags-core's, read by ``getattr``) places it by the registry's own
    id reader, any other by its stem being a segment a record can carry."""
    if getattr(row, "stem", ""):
        return row.id_of(posix) is not None
    try:
        safe_segment(Path(posix).stem)
    except StoreRefused:
        return False
    return True


def taken(root, rel: str, text: str) -> list[A.Problem]:
    """The ``id_mismatch`` problems of the item headings of ``text``: an id
    the file defines twice, or one another file of its directory and kind
    defines. Ids compare through the item's mint — the one spelling it
    renders is the id, so one number in two spellings is one id
    (WB-artifacts-rule-6). An unreadable neighbour is one ``unreadable``
    problem. Never raises."""
    problems: list[A.Problem] = []
    posix = Path(rel).as_posix()
    kind_name = A.kind_of(posix)
    if kind_name in (None, "_unknown"):
        return problems
    registry_ = A.registry()
    items = [item for item in (registry_.items or {}).values() if item.in_kind == kind_name]
    if not items:
        return problems
    root = Path(root)
    heads = A.defined_items(text, kind_name)
    minted_heads = [_canonical(items, ident) for ident, _title in heads]
    seen: set[str] = set()
    counted: dict[str, int] = {}
    for minted in minted_heads:
        counted[minted] = counted.get(minted, 0) + 1
    for minted in minted_heads:
        if counted[minted] > 1 and minted not in seen:
            seen.add(minted)
            problems.append(
                A.Problem(
                    posix,
                    "id_mismatch",
                    f"{minted} is defined more than once by this file",
                    "error",
                )
            )
    defined_elsewhere = _neighbour_items(root, posix, kind_name, items, problems)
    for (_ident, _title), minted in zip(heads, minted_heads):
        if counted.get(minted, 0) > 1:
            continue  # the twice-defined answer is given above
        other = defined_elsewhere.get(minted)
        if other is None:
            continue
        message = f"{minted} is already taken: {other} defines it"
        nxt = _next_free(root, items, minted)
        if nxt:
            message += f"; the next free id is {nxt}"
        problems.append(A.Problem(posix, "id_mismatch", message, "error"))
    return problems


def _canonical(items, ident: str) -> str:
    """The one spelling of the item id ``ident``: the id read back through
    the mint of the first item whose pattern it matches and rendered again
    (WB-artifacts-rule-6), so ``CAP-0001`` and ``CAP-001`` compare equal.
    An id no item of ``items`` answers for, or that cannot be split into
    group and number, is its own spelling."""
    for item in items:
        if item.pattern.fullmatch(ident) is None:
            continue
        try:
            source = re.compile(A._mint_source(item.mint, item.group_re), re.ASCII)
            match = source.fullmatch(ident)
            if match is None:
                return ident
            group = match.group("g") if "g" in source.groupindex else ""
            return A._render_mint(item.mint, group, int(match.group("n")))
        except (A.RegistryError, re.error, KeyError, ValueError):
            return ident
    return ident


def _neighbour_items(
    root: Path, rel: str, kind_name: str, items: list, problems: list
) -> dict[str, str]:
    """The item ids the other files of ``rel``'s directory and kind define,
    as ``mint spelling -> defining path``; an unreadable neighbour is one
    ``unreadable`` problem in ``problems``."""
    defined: dict[str, str] = {}
    directory = Path(rel).parent
    try:
        entries = sorted(os.scandir(root / directory), key=lambda entry: entry.name)
    except OSError:
        return defined
    for entry in entries:
        if not entry.is_file() or entry.name == Path(rel).name:
            continue
        other = (directory / entry.name).as_posix()
        if A.kind_of(other) != kind_name:
            continue
        try:
            other_text = (root / other).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            problems.append(
                A.Problem(other, "unreadable", f"{other} cannot be read or decoded: {exc}", "error")
            )
            continue
        for ident, _title in A.defined_items(other_text, kind_name):
            defined.setdefault(_canonical(items, ident), other)
    return defined


def _next_free(root, items, ident: str) -> str:
    """The next free id of the item ``ident`` belongs to, when the allocator
    answers: a grouped item needs its group spelled, which the caller's scan
    does not carry, and then no id is named."""
    for item in items:
        if item.pattern.fullmatch(ident) is None:
            continue
        try:
            return A.next_id(root, item.name)
        except A.ArtifactError:
            return ""
    return ""


def tree_problems(project, rels=None, *, condition) -> list[A.Problem]:
    """The lock problems of ``vsdd validate`` (the plan's D5, D6), never
    raising: a checked file changed since the last state commit under a lock
    that counts is ``artifact_frozen`` — a deleted file among them
    (WB-artifacts-rule-4); a whole-tree run adds the set changed after its
    approval; a path whose stem no record can carry takes no frozen row here,
    the content check's ``id_mismatch`` being its answer, and its guidance
    and set locks are weighed still (WR-artifacts-rule-C2-2); anything
    unmeasurable — no mount, a corrupt record, a git fault — is one
    ``lock_unreadable`` error naming the artifact whose lock was being
    measured, the state directory when no artifact was (mount, the state
    walk; WR-flags-core-F1-1)."""
    try:
        return _tree_problems(project, rels, condition)
    except (LockUnmeasured, StoreError, GitError, OSError) as exc:
        return _unreadable(exc)


def _unreadable(exc: Exception) -> list[A.Problem]:
    """The fold of a fault on the lock's road: the artifact whose lock was
    being measured carries the problem, its message keeping the store
    fault's own naming of the record behind it (a story file's, say); a
    fault with no artifact of its own — no mount, the state walk — names
    the state directory (WR-flags-core-F1-1)."""
    rel = getattr(exc, "rel", "")
    if rel:
        return [
            A.Problem(
                rel,
                "lock_unreadable",
                f"the lock of {rel} cannot be read: {exc}",
                "error",
            )
        ]
    return [
        A.Problem(
            ".factory",
            "lock_unreadable",
            f"the lock of the state directory cannot be read: {exc}",
            "error",
        )
    ]


def _tree_problems(project, rels, condition) -> list[A.Problem]:
    if condition != "ready":
        return [
            A.Problem(
                ".factory",
                "lock_unreadable",
                f"the state directory is not mounted (condition {condition!r}); "
                "nothing says what changed since the last state commit",
                "error",
            )
        ]
    root = root_of(project)
    changed = set(A.changed_paths(root, deletions=True))
    selected = changed if rels is None else changed.intersection(rels)
    problems: list[A.Problem] = []
    set_counts: bool | None = None
    for rel in sorted(selected):
        try:
            lock = _measured(project, rel)
        except Exception as exc:
            # One path's store fault is that path's lock_unreadable, not
            # the state directory's (WR-flags-core-F1-1).
            exc.rel = rel
            raise
        if lock is None:
            continue
        if lock.kind == "set":
            # D5: a set lock counts only when the approval no longer holds —
            # while the digest matches, the files are as approved.
            if set_counts is None:
                set_counts = not DEC.spec_approved(project)[0]
            if not set_counts:
                continue
        problems.append(
            A.Problem(
                rel,
                "artifact_frozen",
                reason(lock) + "; it differs from the last state commit",
                "error",
            )
        )
    if rels is None:
        stale = _set_stale_uncommitted(project, selected)
        if stale is not None:
            problems.append(stale)
    return problems


def _measured(project, rel):
    """One path's lock: ``write_lock``, and the unplaced stem's second
    weighing of the guidance and set locks. Raised out of the tree walk,
    the exception reaches ``tree_problems``, which names ``rel`` on it —
    the artifact whose lock was being measured (WR-flags-core-F1-1)."""
    try:
        return write_lock(project, rel)
    except LockUnmeasured as exc:
        if exc.cause != "unplaced_stem":
            raise
        # An unplaced stem is no frozen row here — the content check's
        # id_mismatch already names the file — but the path's guidance
        # and set locks are weighed still (WR-artifacts-rule-C2-2).
        return _unfrozen(project, rel, A.kind_of(Path(rel).as_posix()))


def _one_open_cycle(project) -> str:
    """The id of the one open cycle; with none, or more than one, ``""`` —
    the reach the status ``spec-stale`` row reads with since ORCH-198
    (:mod:`vsdd.state.status_spec_stale`, whose copy of this judgement the
    tie test holds equal)."""
    from .cycles import cycles_open

    try:
        open_cycles = cycles_open(project)
    except Exception:
        return ""
    if len(open_cycles) == 1:
        return str(open_cycles[0].get("id", ""))
    return ""


def _set_stale_uncommitted(project, selected: set[str]):
    """The whole-tree row: the set locked, its decision stale — the digest
    no longer matches — and no file of the set among the changed paths, so
    the change is already committed (the plan's D5 row three). The guard
    answers on the paths' classes and not on what is still on disk, so a
    deleted set file counts too (fix-artifacts-rule-C1-1). The stale read
    is the status row's judgement over the status row's reach since
    ORCH-198: with one cycle open, that cycle's own latest ``spec``
    decision — its own committed evolve leaving the standing decision
    stale is the cycle's work, which the cycle's own decision approves at
    the checkpoint, so the standing stale decision is no error
    (ORCH-238); with none, or more than one, the project's latest, whose
    ``spec_locked`` approval the row's guard reads."""
    if not DEC.spec_locked(project):
        return None
    from .surveys.settle import stale_approved_spec

    found = stale_approved_spec(root_of(project), _one_open_cycle(project))
    if found is None:
        return None
    qualified, _record = found
    if any(governs(rel) == "set" for rel in selected):
        return None
    return A.Problem(
        ".factory/specs",
        "artifact_frozen",
        f"the specification changed after {qualified} approved it, and the change is committed",
        "error",
    )
