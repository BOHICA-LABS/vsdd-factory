"""The ``purity-advice`` rule ([[rule:purity-advice]]): advise when a write
puts a side-effect pattern into a file on a pure-core path.

Advice only, fail open: the call is never blocked and a fault never becomes
one. The rule judges the text the call writes — ``content`` of a ``Write``,
``new_string`` of an ``Edit``, each edit of a ``MultiEdit`` (D4) — not the
file after the call, which is H4's ``Ctx.new_content`` (WSR-2 lefts that
decision to the ``status`` unit).

A file is on a pure path when a configured glob matches its path relative to
its worktree (``containing_worktree``, else the project root) or a trailing
part of that path after a ``/`` (D5); never under ``.factory/`` or outside the
project. Patterns are literal substrings.
"""

from __future__ import annotations

import os
from pathlib import Path

from ..hooks.model import Advise
from ..project import containing_worktree

__all__ = ["DEFAULT_PATTERNS", "DEFAULT_PURE_PATHS", "check"]

#: The default ``pure_paths`` of [[rule:purity-advice]].
DEFAULT_PURE_PATHS = ("*/pure/**", "*/core/**", "*/kernel/**", "*_pure.rs", "*.pure.ts")

#: The default ``side_effect_patterns``: the patterns of the old
#: ``plugins/vsdd-factory/hooks/purity-check.sh``, in its order.
DEFAULT_PATTERNS = (
    "std::fs",
    "std::env::var",
    "std::process",
    "std::io::stdin",
    "reqwest",
    "hyper::",
    "tokio::spawn",
    "tokio::time::sleep",
    "tokio::fs",
    "println!",
    "eprintln!",
    "File::open",
    "File::create",
    "fetch(",
    "process.env",
    "fs.readFile",
    "fs.writeFile",
)

_CODE = "side_effect_in_pure_core"

_WRITTEN_TEXT_FIELDS = (("Write", "content"), ("Edit", "new_string"))


def check(ctx, cfg):
    """Return one :class:`Advise` when the written text holds a pattern on a
    pure path; ``None`` otherwise and on any unexpected input (5.1)."""
    if ctx.event != "PreToolUse" or ctx.tool not in ("Write", "Edit", "MultiEdit"):
        return None
    texts = _written_texts(ctx)
    if not texts:
        return None
    options = cfg.options if cfg is not None else {}
    configured_paths = options.get("pure_paths")
    if configured_paths is None:
        pure_paths = list(DEFAULT_PURE_PATHS)
    else:
        pure_paths = _string_list(configured_paths)
    if not pure_paths:
        return None  # an explicitly empty list: no advice (5.1)
    configured_patterns = options.get("side_effect_patterns")
    if configured_patterns is None:
        patterns = list(DEFAULT_PATTERNS)
    else:
        patterns = _string_list(configured_patterns)
    if not patterns:
        return None
    relative, base = _relative_path(ctx)
    if relative is None:
        return None
    matched = _pure_globs(pure_paths, relative, ctx)
    if not matched:
        return None
    # Patterns are reported in the configured order (WR-review: first
    # appearance across a MultiEdit's edits is not the order the
    # configuration names), whichever edit of the call carries them.
    hits: list[str] = []
    for pattern in patterns:
        if not pattern or pattern in hits:
            continue
        if any(isinstance(text, str) and pattern in text for text in texts):
            hits.append(pattern)
    if not hits:
        return None
    message = (
        f"{relative.as_posix()} is on a pure-core path and this {ctx.tool} "
        f"writes {', '.join(hits)}; move the side effect behind an interface."
    )
    return Advise(_CODE, message)


def _written_texts(ctx) -> list[str]:
    """The texts the call writes, in order: ``content`` of a ``Write``,
    ``new_string`` of an ``Edit``, each ``new_string`` of a ``MultiEdit``
    (D4). An unexpected shape contributes nothing (5.1)."""
    if ctx.tool == "MultiEdit":
        edits = ctx.tool_input.get("edits")
        if not isinstance(edits, list):
            return []
        return [edit.get("new_string") for edit in edits if isinstance(edit, dict)]
    field_name = dict(_WRITTEN_TEXT_FIELDS).get(ctx.tool)
    if field_name is None:
        return []
    return [ctx.tool_input.get(field_name)]


def _string_list(value) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str)]


def _relative_path(ctx):
    """``(relative path, base)`` for the call's target: relative to the
    worktree that holds it, else to the project root. ``(None, None)`` when
    the call names no file, no project governs it, or it lies outside the
    project or under ``.factory/`` — there is no advice to give (5.1)."""
    target = ctx.target
    if target is None:
        return None, None
    project = ctx.project
    if project is None:
        return None, None
    # The resolved target is compared with the resolved root: a project
    # reached through a symlinked directory (macOS /var against /private/var)
    # spells its root differently from the resolved file (WR-review).
    root = Path(os.path.realpath(project.root))
    try:
        resolved = target.resolve()
    except OSError:
        resolved = target
    worktree = containing_worktree(resolved, root=root)
    base = worktree.path if worktree is not None else root
    try:
        relative = resolved.relative_to(base)
    except ValueError:
        return None, None
    if ".." in relative.parts:
        return None, None
    if ".factory" in relative.parts:
        return None, None
    return relative, base


def _pure_globs(pure_paths, relative, ctx):
    """The configured globs that match the relative path or one of its
    trailing parts after a ``/`` (D5). A glob that does not compile is no
    silent non-match: it is logged as ``rule.error`` and the other globs
    still answer."""
    import re as _re

    from ..hooks.model import EVENT_RULE_ERROR

    candidates = [relative.as_posix()]
    parts = relative.parts
    for index in range(1, len(parts)):
        candidates.append("/".join(parts[index:]))
    matched = []
    for glob in pure_paths:
        try:
            if any(_fullmatch(glob, candidate) for candidate in candidates):
                matched.append(glob)
        except (_re.error, ValueError) as exc:
            ctx.log(
                EVENT_RULE_ERROR,
                "error",
                rule="purity-advice",
                error=f"bad pure_paths glob {glob!r}: {exc}",
                fail="open",
            )
    return matched


def _fullmatch(glob: str, text: str) -> bool:
    """Compile and match one configured glob. A glob that does not compile
    raises: the caller reports it (5.1 — the worst case is a bad glob that
    silently never matches)."""
    from ..globs import glob_regex

    return glob_regex(glob).fullmatch(text) is not None
