"""The formal scope of the release gate (plan gate-release.md D12): the
verification properties whose module the cycle's range touched, and the
harness rule.

The set: properties neither ``withdrawn`` nor ``retired``, of method
``proof``, ``model-check`` or ``fuzz``, whose ``module`` has a changed file
or cannot be told (no map, no such module, changes unknown). One has a
harness when a tracked ``harness``-class file at the measured commit holds
its id as a whole token — the property's ``harness`` frontmatter key has no
reader here (GR-4): a locked file cannot follow a harness story.
``unit``, ``property`` and ``manual`` properties are listed, never proven.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from ...state.store import root_of
from .. import gatelib
from . import modules

__all__ = ["Due", "METHODS", "LISTED", "due", "harnessed", "token_re"]

#: The methods the release gate measures (D12); the others are listed only.
METHODS = ("proof", "model-check", "fuzz")

#: The methods that are listed and never proven (GR-4).
LISTED = ("unit", "property", "manual")


@dataclass
class Due:
    """The formal scope of one range: ``props``, the D12 set of ``(id,
    method, rel)``; ``manual``, the ids of the listed-only methods;
    ``suite``, every active property id in scope; ``problems``, the lines
    for property files that name an unknown method — each is due, and the
    harness row fails naming the file."""

    props: list = field(default_factory=list)
    manual: list = field(default_factory=list)
    suite: list = field(default_factory=list)
    problems: list = field(default_factory=list)

    @property
    def ids(self) -> list:
        return [one[0] for one in self.props]


def due(scope) -> Due:
    """The D12 set of the scope's range. It reads the catalogue, the range
    and the module map — never a command. A module map that cannot be
    read, a range git cannot list, a property file that does not load or a
    catalogue that cannot be listed leave every active property due
    (5.1 h), a problem naming the file."""
    from ...state.verdicts import changed_files

    root = root_of(scope.root)
    changed = changed_files(root, scope.base, scope.head)
    mods = _mods(root)
    map_broken = _map_broken(root)
    answer = Due()
    listed, problems = _properties(root)
    if problems:
        answer.problems.extend(problems)
        changed = None      # the range is not trustworthy: everything due
        map_broken = True
    for entry in listed:
        meta = entry.frontmatter if isinstance(entry.frontmatter, dict) else {}
        ident = str(meta.get("id", "") or entry.id or "")
        if not ident:
            continue
        answer.suite.append(ident)
        method = str(meta.get("method", ""))
        if method not in METHODS and method not in LISTED:
            answer.problems.append(
                f"formal: property {ident} names the unknown method {method or '(none)'}: "
                f"{entry.rel}"
            )
            answer.props.append((ident, "", entry.rel))
            continue
        if method in LISTED:
            answer.manual.append(ident)
            continue
        if changed is None or map_broken or _touched(mods, changed, str(meta.get("module", ""))):
            answer.props.append((ident, method, entry.rel))
    return answer


def _map_broken(root) -> bool:
    try:
        modules.read(root)
    except modules.ModuleMapError:
        return True
    return False


def _mods(root):
    """The module rows, or ``()`` when the map cannot be read."""
    try:
        return modules.read(root)
    except modules.ModuleMapError:
        return ()


def _touched(mods, changed, module: str) -> bool:
    """Whether the property is in the set: its module has a changed file in
    the range, or cannot be told (no module, no such module) — D12."""
    if not module:
        return True  # no module: due
    row = None
    for candidate in mods:
        if candidate.name == module:
            row = candidate
            break
    if row is None:
        return True  # no such module: due
    return any(modules.module_of(mods, relative) is row for relative in changed)


def _properties(root):
    """The non-retired verification-property entries of the project, as
    ``(entries, problems)``: an entry that does not load — or a catalogue
    that cannot be listed at all — is a problem naming the file, and makes
    every active property due (5.1 h); it is never dropped, so formal
    cannot pass blind (the review's finding 6). ``withdrawn`` and
    ``retired`` entries are excluded here."""
    from ...state.catalogue import ArtifactError, entries

    out = []
    problems: list = []
    try:
        found = entries(root, "verification-property")
    except ArtifactError as exc:
        return [], [f"formal: the verification properties cannot be listed: {exc}"]
    for entry in found:
        if not entry.readable:
            problems.append(
                f"formal: the property file {entry.rel} does not load"
                + (f": {entry.problem}" if entry.problem else ""))
            continue
        status = str((entry.frontmatter or {}).get("status", ""))
        if status not in ("withdrawn", "retired"):
            out.append(entry)
    return out, problems


def token_re(ident: str):
    """The whole-token pattern of one id, over bytes (plan 4: matches
    ``// VP-012: p`` and ``VP-012.``, not ``xVP-012``, ``VP-0123``,
    ``A-VP-012``, ``VP-012a``, ``_VP-012``, ``VP-012_x`` or ``VP-012-1`` —
    the boundaries are word characters and hyphens)."""
    return re.compile(
        ("(?<![A-Za-z0-9_-])" + re.escape(ident) + "(?![A-Za-z0-9_-])").encode("utf-8"))


def harnessed(tree, config, ids) -> set:
    """The ids of ``ids`` a tracked ``harness``-class file at ``tree``
    holds as a whole token (D12), read over the bytes of each file."""
    wanted = set(ids)
    if not wanted:
        return set()
    patterns = {ident: token_re(ident) for ident in wanted}
    found: set = set()
    for relative in gatelib.tracked_of_class(tree, config, "harness"):
        try:
            data = (Path(tree) / relative).read_bytes()
        except OSError:
            continue
        for ident, pattern in patterns.items():
            if ident not in found and pattern.search(data):
                found.add(ident)
    return found
