"""The hub's configuration view (config/repo.md; plan widen/wave-4/hub-state.md
3.1, decisions D2, D3).

One home of the member-list reads that need no git and no record:
:func:`is_hub`, :func:`names`, :func:`view` — the D2 rule that an override
table replaces its section whole for that member — and the subject grammar
``W-NN.<repo>`` (D4), typed once in :func:`unit_subject` and read back by
:func:`split_subject`. Everything here answers from the configuration
alone, so it is safe on a hook path; :mod:`vsdd.state.hub` adds the git and
the records on top of it.

``HubError`` carries one code of :data:`CODES`; the messages M1 to M9 of the
plan's section 3 are the callers'.

"""

from __future__ import annotations

import errno
import os
import re
from pathlib import Path

__all__: list[str] = []  # the facade lists only state-api names

#: A member name: the plan's ``[a-z0-9][a-z0-9-]{0,39}`` — 40 characters at
#: most, no dot, no underscore, no uppercase.
NAME_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")

def _loader_overrides() -> tuple[str, ...]:
    from .config import _REPO_OVERRIDES

    return tuple(_REPO_OVERRIDES)


#: The five override tables of a ``[[repo]]`` entry, read from the
#: configuration loader so the two cannot drift (the ``v::overrides_tie``
#: test); the loader spells the tuple, this module only names it
#: (WR-hub-state-23).
OVERRIDES: tuple[str, ...] = _loader_overrides()

#: The refusal codes a hub call may carry.
CODES = (
    "not_hub",
    "repo_needed",
    "unknown_repo",
    "bad_name",
    "bad_path",
    "member_missing",
    "not_a_repository",
    "story_repo",
    "unusable_member",
)

_WAVE_RE = re.compile(r"^W-([0-9][0-9]*)$")


class HubError(Exception):
    """A hub-layout failure; ``code`` is one of :data:`CODES`."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _data(config) -> dict:
    data = getattr(config, "data", config)
    return data if isinstance(data, dict) else {}


def is_hub(config) -> bool:
    """Whether the configuration's ``project.layout`` reads ``hub``."""
    project = _data(config).get("project") or {}
    return isinstance(project, dict) and str(project.get("layout", "") or "") == "hub"


def entries(config) -> list[dict]:
    """The ``[[repo]]`` entries in file order; empty when there are none."""
    rows = _data(config).get("repo") or []
    return [row for row in rows if isinstance(row, dict)] if isinstance(rows, list) else []


def names(config) -> tuple:
    """The member names in file order."""
    return tuple(str(row.get("name", "")) for row in entries(config))


def member_entry(config, name: str) -> dict | None:
    """The ``[[repo]]`` entry named ``name``, or ``None``."""
    for row in entries(config):
        if str(row.get("name", "")) == name:
            return row
    return None


def check_name(name: str) -> str:
    """The member name validated; ``bad_name`` for anything else (M5)."""
    if not NAME_RE.fullmatch(str(name)):
        raise HubError(
            "bad_name", f"{name} is not a member name (a-z, 0-9, -): --member <name>=<path>"
        )
    return str(name)


def member_dir(root, entry: dict) -> Path:
    """The member's directory: ``entry.path`` resolved against ``root``,
    staying inside it (``bad_path`` for ``..``, an absolute path, a path
    that escapes the root, and a path under the state or worktree
    directories)."""
    root = Path(root)
    raw = str(entry.get("path", "") or "")
    if not raw or raw.startswith("/") or ".." in Path(raw).parts:
        raise HubError(
            "bad_path", f"the member path {raw or '(empty)'} is not a relative path inside the project"
        )
    path = (root / raw).resolve()
    root_resolved = root.resolve()
    if path != root_resolved and root_resolved not in path.parents:
        raise HubError("bad_path", f"the member path {raw} escapes the project")
    state_names = (".factory", ".worktrees", ".git")
    if any(part in state_names for part in path.relative_to(root_resolved).parts[:-1]):
        raise HubError("bad_path", f"the member path {raw} is inside a tool directory")
    return path


def view(config, name: str):
    """The member's view of the configuration (D2): ``layout`` ``single`` and
    no ``[[repo]]`` entries, each override table of the entry replacing its
    section whole, ``name`` the member's. Code given a view acts as in a
    single project."""
    from .config import Config

    entry = member_entry(config, name)
    if entry is None:
        raise HubError("unknown_repo", f"--repo {name} is no [[repo]] entry")
    data = dict(_data(config))
    data.pop("repo", None)
    project = dict(data.get("project") or {}) if isinstance(data.get("project"), dict) else {}
    project["layout"] = "single"
    data["project"] = project
    for key in OVERRIDES:
        if key in entry:
            data[key] = entry[key]
    top = _top_name(config)
    if top:
        project["name"] = top
    return Config(data, getattr(config, "path", None))


def _top_name(config) -> str:
    project = _data(config).get("project") or {}
    name = project.get("name", "") if isinstance(project, dict) else ""
    return str(name or "")


def _symlink_loop(root, entry) -> bool:
    """Whether the entry's path stops in a symbolic link loop — the same
    physical test under every Python: ``os.path.realpath`` with
    ``strict=True`` raises ``OSError`` with ``errno.ELOOP`` there, where
    ``Path.resolve`` raised ``RuntimeError`` on Python 3.11 and 3.12 alone
    (finding ORCH-1001)."""
    candidate = Path(root) / str(entry.get("path", "") or "")
    try:
        os.path.realpath(candidate, strict=True)
    except OSError as exc:
        return exc.errno == errno.ELOOP
    return False


def _unusable_member(root, config, inside) -> None:
    """The second pass of :func:`repo_of_tree`, after a walk that placed no
    member: of the members whose ``member_dir`` raises ``RuntimeError``
    there, the one that is no symbolic link loop and whose own path holds
    the judged tree answers ``unusable_member``, so a member whose folder
    is sound is never read as the hub's own tree, and a member beside it
    keeps its own answer (finding ORCH-1001). A ``HubError`` of
    ``member_dir`` stays a skipped status problem, not a path-class fault
    (WR-hub-state-7)."""
    for entry in entries(config):
        try:
            member_dir(root, entry)
        except HubError:
            continue
        except RuntimeError:
            if _symlink_loop(root, entry):
                continue
            candidate = Path(os.path.realpath(
                Path(root) / str(entry.get("path", "") or "")))
            if inside == candidate or candidate in inside.parents:
                raise HubError(
                    "unusable_member",
                    f"the member path {entry.get('path', '')} cannot be resolved",
                ) from None


def repo_of_tree(root, config, tree) -> str:
    """The member whose directory contains ``tree``; ``""`` when the tree is
    the hub's own, ``unknown_repo`` when it names no entry. An entry whose
    path is not usable is skipped — a status problem, not a path-class
    fault (WR-hub-state-7); after a walk that placed no member, the second
    pass (:func:`_unusable_member`) answers ``unusable_member`` for the
    trees under a member whose ``member_dir`` raises a ``RuntimeError``
    that is no symbolic link loop, so a member whose folder is sound is
    never read as the hub's own tree (finding ORCH-1001)."""
    root = Path(root).resolve()
    try:
        inside = Path(tree).resolve()
    except OSError:
        inside = Path(tree)
    for entry in entries(config):
        try:
            directory = member_dir(root, entry)
        except (HubError, RuntimeError):
            continue
        if directory == inside or directory in inside.parents:
            return str(entry.get("name", ""))
    _unusable_member(root, config, inside)
    if inside == root or root in inside.parents:
        return ""
    raise HubError("unknown_repo", f"the tree {tree} is no member's directory")


def unit_subject(subject: str, repo: str) -> str:
    """D4's subject of a wave's part: ``W-NN.<repo>`` — typed once here."""
    return f"{subject}.{repo}"


def split_subject(subject: str) -> tuple:
    """``("W-NN", "repo")`` for a part's subject, ``(subject, "")`` without a
    ``.`` part or when the head is no wave id."""
    text = str(subject or "")
    head, _, repo = text.rpartition(".")
    if repo and _WAVE_RE.fullmatch(head):
        return head, repo
    return text, ""
