"""The digest an approval is bound to (topics/digests.md).

SHA-256 over the sorted lines ``<path>\\t<sha256 of the file's bytes>\\n``, cut
to 16 hex characters. ``root`` is required: a tracked digest must not depend
on where the clone sits. A ``spec`` decision covers the three specification
classes except ``brief`` and ``guidance``, so drafting a brief or editing the
guidance never makes a ``spec`` approval stale.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

from .store import StoreRefused, root_of

__all__ = ["digest"]  # the facade lists only state-api names

DIGEST_LENGTH = 16

#: The ref a ``release`` decision binds to: an ordinary ``refs/`` name. A
#: colon (``ref:`` files), a leading dot, ``..`` and a trailing garbage are
#: refused before git sees it (plan records-locks 3.2).
RELEASE_REF_RE = re.compile(r"^refs/[A-Za-z0-9][A-Za-z0-9._/-]*$")

#: A whole git commit id: SHA-1 or SHA-256, lowercase hex.
COMMIT_ID_RE = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")

RELEASE_TIMEOUT = 2


def release_digest(project, ref, *, timeout: int = RELEASE_TIMEOUT) -> str:
    """The whole commit id ``ref`` names — for a ``release`` decision "the
    digest is the commit" (topics/digests.md).

    Refuses ``bad_ref`` unless ``ref`` matches the ``refs/`` grammar with no
    ``..``, and ``digest_missing_ref`` when git does not resolve it, fails,
    or the 2 s are spent. The whole id, never cut: staleness is one
    ``rev-parse`` that compares it with what the ref names now (decision
    D4).
    """
    from .gitrun import GitError, git as run_git

    ref = str(ref)
    if ".." in ref or not RELEASE_REF_RE.fullmatch(ref):
        raise StoreRefused("bad_ref", f"not a refs/ name a decision may bind to: {ref!r}")
    try:
        raw = run_git(
            root_of(project),
            "rev-parse",
            "--verify",
            "--quiet",
            f"{ref}^{{commit}}",
            check=False,
            timeout=timeout,
        )
    except GitError as exc:
        raise StoreRefused("digest_missing_ref", f"{ref}: cannot be read: {exc}") from exc
    commit = raw.strip()
    if not COMMIT_ID_RE.fullmatch(commit):
        raise StoreRefused("digest_missing_ref", f"{ref}: git names no commit for it")
    return commit


def digest(paths, *, root) -> str:
    """The digest of exactly these files, as they are.

    ``paths`` are root-relative POSIX paths, sorted here; a missing file
    refuses ``digest_missing_file``. Nothing is left out of a file: approval
    changes no file, so the whole bytes are hashed.
    """
    root = Path(root)
    lines: list[str] = []
    for path in sorted({str(p).replace("\\", "/") for p in paths}):
        file = root / path
        try:
            data = file.read_bytes()
        except OSError as exc:
            raise StoreRefused("digest_missing_file", f"{path}: cannot be read: {exc}") from exc
        lines.append(f"{path}\t{hashlib.sha256(data).hexdigest()}\n")
    whole = hashlib.sha256("".join(lines).encode("utf-8")).hexdigest()
    return whole[:DIGEST_LENGTH]


# The five class names of the specification set, one definition for every
# consumer (plan F5, WB-artifacts-rule-5): the three specification classes,
# and the two classes the set leaves out, which ``artifact_lock`` reads. The
# globs are the shipped classes table's own (py/vsdd/policy/classes.toml),
# resolved through the same glob semantics every consumer shares.
SPEC_CLASSES = ("spec-product", "spec-arch", "spec-ux")
BRIEF_CLASS = "brief"
GUIDANCE_CLASS = "guidance"
OUTSIDE_CLASSES = (BRIEF_CLASS, GUIDANCE_CLASS)


def spec_file_set(project) -> list[str]:
    """The sorted paths of the specification file set: every file in the three
    specification classes except the classes ``brief`` and ``guidance``."""
    from ..globs import glob_regex
    from ..policy import load as load_policy

    root = root_of(project)
    classes = load_policy("classes")
    outside = [
        glob_regex(glob)
        for name in OUTSIDE_CLASSES
        for glob in classes.get(name, {}).get("globs", [])
    ]
    inside = [
        glob_regex(glob) for name in SPEC_CLASSES for glob in classes.get(name, {}).get("globs", [])
    ]
    base = root / ".factory"
    if not base.is_dir():
        return []
    found: list[str] = []
    for path in sorted(base.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if any(pattern.fullmatch(rel) for pattern in outside):
            continue
        if any(pattern.fullmatch(rel) for pattern in inside):
            found.append(rel)
    return found


def spec_digest(project) -> tuple[str, list[str]]:
    """The digest of the specification file set and the set itself; a
    ``spec`` decision stores the digest only (records/decision.md)."""
    paths = spec_file_set(project)
    return digest(paths, root=root_of(project)), paths
