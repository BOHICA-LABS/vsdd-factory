"""The idea and deferred-work registers, retirement, the debt report and the
feedback collector (spec commands/{idea-register,defer-add,defer-list,retire,
report-debt,discover-collect}.md, artifacts/{idea,deferred-item}.md; S6).

Every public function returns the object its command prints, built on every
path by its one ``_<function>_result`` builder, with every key. A code other
than ``""`` means ``ok`` false and exit 1; exit 2 is :class:`cli.Refuse`, which
the ``cmd_`` modules raise. :class:`store.StoreRefused` and
:class:`store.StoreCorrupt` (and, through them, ``ConfigError``,
``hooks.policy.PolicyInvalid`` and :class:`artifacts.RegistryError`) may leave
a function; the ``cmd_`` modules turn them into a ``Refuse``.
:class:`store.StoreBusy` is caught inside.

The one lock is ``flush.lock``: every write, with the read and the decision
before it, is inside it (section 5.2 of the plan). Killing a writer between
two writes leaves whole files and no lock; the same command again returns
them as ``duplicate`` with their ids and writes the rest.

Fact homes held here: the atomic write is the store's, the artifact checks are
``artifacts.check_text``, the UTC date is ``store.now()[:10]``, the segment
rule is ``store.safe_segment``, and the idea statuses come from the ``[idea]``
registry row. This module retypes no key list and no cap.
"""

from __future__ import annotations

import datetime as _dt
import math
import os
import re
import signal
import subprocess
import tempfile
import time
import unicodedata
from pathlib import Path
from types import SimpleNamespace

from ..frontmatter import FrontmatterError, split as split_frontmatter
from ..hooks.paths import classes_of
from . import cycles
from .artifacts import check_text, registry
from .store import (
    StoreBusy,
    StoreCorrupt,
    StoreRefused,
    locked,
    now,
    root_of,
    safe_segment,
    write_via_tmp,
)

__all__: list[str] = []

#: The classes :command:`retire` deletes in; the names are classes of
#: ``policy/classes.toml``, and ``classes_of`` must answer them exactly.
DELETABLE = ("deferred", "research")

#: The ``select`` keys of the ``ideas`` decision and the status each sets; the
#: keys are those of ``decisions.KINDS["ideas"]``, the values statuses of the
#: ``[idea]`` registry row (the ties are held by the tests).
SELECTION_STATUS = {
    "pursue": "pursue",
    "research": "research",
    "defer": "deferred",
    "reject": "rejected",
}

#: Statuses that put an idea in cool-down: the cool-down is permanent, so a
#: rejected or deferred idea is never proposed again (question 17: no period).
COOLDOWN = ("deferred", "rejected")

#: The only cap on a collected input, which has no artifact kind
#: (commands/discover-collect.md).
INPUT_MAX_BYTES = 256_000

#: The collection budget when ``--wait`` is not given, in seconds.
COLLECT_BUDGET = 100

_FRONTMATTER_LINE = 200  # a rendered frontmatter line (topics/artifact-rules.md)
_SLUG_LIMIT = 60
_TITLE_LIMIT = 150
_DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")  # ASCII digits only
_STEM_RE = re.compile(r"ID-(\d+)\Z")
_LABEL_RE = re.compile(r"[a-z0-9][a-z0-9.-]*\Z")
_ZL = (" ", " ")

_BUSY_ERROR = "another vsdd command is writing state; run the same command again"


# ------------------------------------------------------------- text rules ---


def _has_letter_or_digit(text: str) -> bool:
    return any(ch.isalnum() for ch in text)


def _title_problem(text) -> str | None:
    """The free-title grammar (surfaces 1 and 2 of section 5.4): 1 to 150
    characters once trimmed, no control characters, no U+2028 or U+2029, and
    at least one letter or digit."""
    if not isinstance(text, str):
        return "must be a string"
    trimmed = text.strip()
    if not trimmed:
        return "must not be empty"
    if len(trimmed) > _TITLE_LIMIT:
        return f"is {len(trimmed)} characters; at most {_TITLE_LIMIT}"
    for ch in trimmed:
        if ch in _ZL:
            return "must not hold U+2028 or U+2029"
        if unicodedata.category(ch) == "Cc":
            return "must not hold control characters"
    if not _has_letter_or_digit(trimmed):
        return "must hold a letter or digit"
    return None


def _checked_title(text, what: str) -> str:
    text = str(text)
    problem = _title_problem(text)
    if problem:
        raise StoreRefused("bad_text", f"the {what} {problem}")
    return text.strip()


def slug_of(title: str) -> str:
    """The slug of a title: NFKD, non-ASCII dropped, lower-cased, every run
    that is not a letter or digit made ``-``, trimmed, cut to 60."""
    decomposed = unicodedata.normalize("NFKD", title)
    lowered = "".join(ch for ch in decomposed if ord(ch) < 128).lower()
    dashed = re.sub(r"[^a-z0-9]+", "-", lowered).strip("-")
    return dashed[:_SLUG_LIMIT].rstrip("-")


def _checked_slug(slug) -> str:
    """An explicit ``--slug``: lower-case letters, digits, ``.`` and ``-``,
    starting with a letter or digit, no ``..``."""
    if not isinstance(slug, str) or not _LABEL_RE.fullmatch(slug) or ".." in slug:
        raise StoreRefused(
            "bad_text",
            f"the slug {slug!r} must hold only lower-case letters, digits, '.' and "
            "'-', and start with a letter or digit",
        )
    return slug


def render_frontmatter(pairs) -> str:
    """Render one frontmatter block. A string is double-quoted with ``\\`` and
    ``\\"`` escaped; a date is bare. A rendered line over 200 characters is
    ``bad_text``."""
    lines = ["---"]
    for key, value in pairs:
        if isinstance(value, _dt.date):
            rendered = value.isoformat()
        else:
            rendered = '"' + str(value).replace("\\", "\\\\").replace('"', '\\"') + '"'
        line = f"{key}: {rendered}"
        if len(line) > _FRONTMATTER_LINE:
            raise StoreRefused(
                "bad_text",
                f"the frontmatter line {key!r} is {len(line)} characters; at most {_FRONTMATTER_LINE}",
            )
        lines.append(line)
    return "\n".join(lines) + "\n---\n"


def _text_of(value) -> str:
    """A frontmatter value as the string a row carries; a date is its ISO
    text."""
    if isinstance(value, _dt.date):
        return value.isoformat()
    return str(value) if value is not None else ""


def _today() -> _dt.date:
    """The UTC date, from the store's clock."""
    return _dt.date.fromisoformat(now()[:10])


# ------------------------------------------------------------------ write ---


def _proofs(root, config, rel: str, text: str, want, replace: bool) -> list:
    """The destruction proofs of section 5.3 and the artifact checks; call it
    holding ``flush.lock``. A proof failure is a refusal (``not_owned``,
    ``not_a_file``, ``exists``); a check failure comes back as the problem
    list and nothing is written while the list is not empty.

    ``want`` is the exact class tuple the path must have over its literal and
    its resolved form; ``replace`` permits writing over a regular file.
    """
    absolute = Path(root) / rel
    holder = SimpleNamespace(root=Path(root), config=config)
    classes = classes_of(absolute, holder)
    if classes != tuple(want):
        raise StoreRefused(
            "not_owned", f"{rel} is in {', '.join(classes)}; this write is in {'/'.join(want)}"
        )
    if os.path.lexists(absolute):
        if absolute.is_symlink() or not absolute.is_file():
            raise StoreRefused("not_a_file", f"{rel} is not a regular file")
        if not replace:
            raise StoreRefused("exists", f"{rel} exists; give another name with --slug <slug>")
    return [
        problem
        for problem in check_text(rel, text, config=config)
        if problem.severity == "error"
    ]


def _write_checked(root, config, rel: str, text: str, want, replace: bool) -> list:
    """The one write path: the proofs, then the atomic write; returns the
    check problems (an empty list means the bytes are in place)."""
    problems = _proofs(root, config, rel, text, want, replace)
    if problems:
        return problems
    write_via_tmp(Path(root) / rel, text.encode("utf-8"))
    return []


def _first_problem(problems) -> str:
    """The reason of the first ``{code, message}`` problem row."""
    if not problems:
        return ""
    first = problems[0]
    return f"{first['code']}: {first['message']}"


def _as_dicts(problems) -> list[dict]:
    """The check problems as ``{code, message}`` rows: what a result prints."""
    return [
        {"code": problem.code, "message": problem.message}
        if not isinstance(problem, dict)
        else dict(problem)
        for problem in problems
    ]


#: The checked write other units' writers call (H6): the flag register's
#: item is written through it, as the deferred register's own.
write_checked = _write_checked


# ------------------------------------------------------------------ defer ---


def _defer_add_result(*, path="", slug="", code="", error="", count=0, problems=None) -> dict:
    return {
        "ok": code == "",
        "code": code,
        "path": path,
        "slug": slug,
        "error": error,
        "count": count,
        "problems": list(problems or []),
    }


def _deferred_dir(project) -> Path:
    return Path(root_of(project)) / ".factory" / "deferred"


def _deferred_rels(project) -> list[str]:
    root = root_of(project)
    base = _deferred_dir(root)
    if not base.is_dir():
        return []
    return sorted(path.relative_to(root).as_posix() for path in base.rglob("*.md"))


def defer_add(
    project,
    *,
    title: str,
    target: str = "unscheduled",
    source: str = "",
    severity: str = "",
    body: str = "",
    slug: str = "",
    config,
    wait: float = 3.0,
) -> dict:
    """Add one entry to the deferred-work register (``vsdd defer add``)."""
    root = root_of(project)
    texts = {"title": _checked_title(title, "title")}
    for name, value in (("target", target), ("source", source), ("severity", severity)):
        if not isinstance(value, str):
            raise StoreRefused("bad_text", f"the {name} is not a string")
        # The checked text is the stored text: the grammar judges the trimmed
        # text, so a control character at either edge would ride into the file
        # on the untrimmed value (d::text_grammar).
        texts[name] = _checked_title(value, name) if value or name == "target" else value
    if not isinstance(body, str):
        raise StoreRefused("bad_text", "the body is not a string")
    derived = _checked_slug(slug) if slug else slug_of(texts["title"])
    if not derived:
        raise StoreRefused("no_slug", "no file name can be made from the title; give --slug <name>")
    rel = f".factory/deferred/{derived}.md"
    text = render_frontmatter(
        [
            ("title", texts["title"]),
            ("target", texts["target"]),
            ("source", texts["source"]),
            ("severity", texts["severity"]),
            ("decided", _today()),
        ]
    ) + (body if body == "" or body.endswith("\n") else body + "\n")
    try:
        with locked(root, "flush.lock", wait):
            try:
                problems = _write_checked(root, config, rel, text, ("deferred",), replace=False)
            except StoreRefused as exc:
                return _defer_add_result(
                    path=rel, slug=derived, code=exc.code, error=str(exc), count=len(_deferred_rels(root))
                )
            rows = _as_dicts(problems)
            code = "artifact_invalid" if problems else ""
            return _defer_add_result(
                path=rel,
                slug=derived,
                code=code,
                error=_first_problem(rows),
                count=len(_deferred_rels(root)),
                problems=rows,
            )
    except StoreBusy:
        return _defer_add_result(
            path=rel, slug=derived, code="busy", error=_BUSY_ERROR, count=len(_deferred_rels(root))
        )


def deferred(project) -> list[dict]:
    """Every deferred-work entry as a row of strings, by slug. A bad entry
    never raises: ``problem`` says why and the other cells are ``""``."""
    root = root_of(project)
    rows = []
    for rel in _deferred_rels(root):
        path = root / rel
        row = {
            "path": rel,
            "slug": path.stem,
            "title": "",
            "target": "",
            "source": "",
            "severity": "",
            "decided": "",
            "problem": "",
        }
        try:
            text = path.read_text(encoding="utf-8")
            frontmatter, _body = split_frontmatter(text)
        except (OSError, FrontmatterError) as exc:
            row["problem"] = f"{rel}: {exc}"
            rows.append(row)
            continue
        for key in ("title", "target", "source", "severity"):
            row[key] = _text_of(frontmatter.get(key))
        row["decided"] = _text_of(frontmatter.get("decided", ""))
        rows.append(row)
    rows.sort(key=lambda row: row["slug"])
    return rows


def _defer_list_result(*, entries=None, error="") -> dict:
    entries = list(entries or [])
    return {"ok": error == "", "count": len(entries), "entries": entries, "error": error}


def defer_list(project) -> dict:
    """List the deferred-work register (``vsdd defer list``); read-only."""
    entries = deferred(project)
    broken = [row["problem"] for row in entries if row["problem"]]
    if broken:
        return _defer_list_result(entries=entries, error=broken[0])
    if not entries:
        return _defer_list_result(error="the deferred-work register is empty")
    return _defer_list_result(entries=entries)


# ---------------------------------------------------------------- retire ---


def _retire_result(*, path="", code="", classes="", error="") -> dict:
    return {"ok": code == "", "code": code, "path": path, "class": classes, "error": error}


def _deletable_leaf(literal: Path) -> bool:
    """The leaf half of the second checker: the given leaf is a regular file
    and no link. The class decision is ``classes_of``'s, and the prefix half
    of the checker is the physical-form containment ``_class_contains``
    judges beside it (fix-release-seam-C1-2)."""
    return not os.path.islink(literal) and literal.is_file()


def _matched_below(physical: Path, base: Path) -> Path | None:
    """The ancestor of ``physical`` -- the form itself included -- that is
    ``os.path.samefile`` ``base``, or ``None`` when none is. Containment by
    identity, not by the spelling: ``realpath`` keeps the case the path was
    typed with, and where the filesystem folds case the class directory is
    reached by spellings the globs of ``classes.toml`` do not carry
    (fix-retire-physical-C1-3). A candidate that does not exist answers no
    on its own, so a leaf that is merely absent is no exclusion."""
    for candidate in (physical, *physical.parents):
        try:
            if os.path.samefile(candidate, base):
                return candidate
        except OSError:
            continue
    return None


def _matched_ancestor(root, physical: Path, klass: str) -> Path | None:
    """The class directory ``<root>/.factory/<klass>`` matched by identity
    among the ancestors of the physical form (fix-retire-physical-C1-3)."""
    return _matched_below(physical, Path(os.path.realpath(root)) / ".factory" / klass)


def _class_contains(root, physical: Path, klass: str) -> bool:
    """Whether the physical form of a path -- every link followed, ``..``
    applied after the links -- stands in ``<root>/.factory/<klass>``, under
    ``research`` never under its ``inputs`` (commands/retire.md's sentence
    on the resolved path). Decided by identity: one of the form's ancestors
    is the class directory itself, and, for research, none is its
    ``inputs`` (fix-retire-physical-C1-3)."""
    base = Path(os.path.realpath(root)) / ".factory" / klass
    if _matched_below(physical, base) is None:
        return False
    if klass == "research":
        if _matched_below(physical, base / "inputs") is not None:
            return False
    return True


def _unlink_pinned(root, physical: Path, matched: Path | None) -> tuple[str, str]:
    """Unlink the leaf of the judged physical path through directory handles:
    the chain from the project's real root is opened one component at a time,
    none following a link, the leaf read through the last handle (a regular
    file and no link) and unlinked through the same handle, so the object
    unlinked is the object judged however the names move meanwhile
    (fix-release-seam-C1-2). The walked components are the class directory
    matched by identity in the judgement, spelled below the real root, and
    the form's own names below it (fix-retire-physical-C1-3); ``("", "")``
    when the leaf was unlinked, else the refusal code and its reason."""
    import errno
    import stat

    if matched is None:
        # the containment was bypassed and the judged form left the class:
        # nothing is unlinked un-pinned
        return (
            "not_deletable",
            f"{physical} no longer meets the disk as the path that was judged; "
            "vsdd retire deletes only in deferred and research",
        )
    root_real = Path(os.path.realpath(root))
    try:
        parts = (*matched.relative_to(root_real).parts, *physical.relative_to(matched).parts)
    except ValueError:
        return (
            "not_deletable",
            f"{physical} no longer meets the disk as the path that was judged; "
            "vsdd retire deletes only in deferred and research",
        )
    try:
        handle = os.open(os.path.realpath(root), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            for part in parts[:-1]:
                deeper = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=handle)
                os.close(handle)
                handle = deeper
            stamped = os.lstat(parts[-1], dir_fd=handle)
            if not stat.S_ISREG(stamped.st_mode):
                return "not_a_file", f"{physical.name} is not a regular file"
            os.unlink(parts[-1], dir_fd=handle)
        finally:
            os.close(handle)
    except FileNotFoundError:
        return "not_found", f"{physical.name} does not exist"
    except OSError as exc:
        if exc.errno in (errno.ELOOP, errno.ENOTDIR):
            # a link stands where a directory of the judged chain was, or the
            # component is no directory: the disk no longer matches the form
            # that was judged (Linux answers ENOTDIR for a link met with
            # O_NOFOLLOW | O_DIRECTORY, macOS ELOOP)
            return (
                "not_deletable",
                f"{physical} no longer meets the disk as the path that was judged; "
                "vsdd retire deletes only in deferred and research",
            )
        raise
    return "", ""


def retire(project, path, *, config, wait: float = 3.0) -> dict:
    """Delete one file in a class that allows deletion (``vsdd retire``).
    The read and the decision run under ``flush.lock`` with the unlink
    (section 5.2 of the plan). The path is judged in its physical form --
    every link followed, ``..`` applied after the links -- and the unlink
    acts on the file that form judged, reached through directory handles
    that follow no link (fix-release-seam-C1-2)."""
    root = root_of(project)
    literal = Path(path)
    holder = SimpleNamespace(root=root, config=config)
    try:
        with locked(root, "flush.lock", wait):
            classes = classes_of(literal, holder)
            shown = ", ".join(classes)
            if classes not in {(name,) for name in DELETABLE}:
                return _retire_result(
                    path=str(path),
                    code="not_deletable",
                    classes=shown,
                    error=f"{path} is in {shown}; vsdd retire deletes only in deferred and research",
                )
            klass = classes[0]
            tail = os.path.basename(os.fspath(literal))
            if tail in ("", ".", ".."):
                # no leaf of its own: the physical form is the whole path,
                # which ends as a directory
                physical = Path(os.path.realpath(literal))
            else:
                # the physical form of the parent -- every link followed,
                # ``..`` applied after the links -- joined to the leaf as
                # named, so the leaf check and the unlink act on the file
                # the path names and never on a link's former target
                # (fix-retire-physical-C1-2)
                physical = Path(
                    os.path.realpath(os.path.join(os.getcwd(), os.fspath(literal.parent)))
                ) / tail
            matched = _matched_ancestor(root, physical, klass)
            if not _class_contains(root, physical, klass):
                return _retire_result(
                    path=str(path),
                    code="not_deletable",
                    classes=shown,
                    error=f"{path} resolves through a link to {physical}, not the {klass} file "
                    "it was judged as; vsdd retire deletes only in deferred and research",
                )
            if not os.path.lexists(literal):
                return _retire_result(
                    path=str(path), code="not_found", classes=shown, error=f"{path} does not exist"
                )
            if not _deletable_leaf(literal):
                return _retire_result(
                    path=str(path),
                    code="not_a_file",
                    classes=shown,
                    error=f"{path} is not a regular file of the class {klass}",
                )
            code, reason = _unlink_pinned(root, physical, matched)
            if code:
                return _retire_result(path=str(path), code=code, classes=shown, error=reason)
            return _retire_result(path=str(path), classes=klass)
    except StoreBusy:
        return _retire_result(path=str(path), code="busy", error=_BUSY_ERROR)


# ----------------------------------------------------------- idea registry ---


def _idea_result(
    *, ideas=None, code="", registered=0, duplicates=0, cooldown=0, problems=None, error=""
) -> dict:
    return {
        "ok": code == "",
        "code": code,
        "ideas": list(ideas or []),
        "registered": registered,
        "duplicates": duplicates,
        "cooldown": cooldown,
        "problems": list(problems or []),
        "error": error,
    }


def _selection_result(*, code="", changed=0, unchanged=0, problems=None, error="") -> dict:
    return {
        "ok": code == "",
        "code": code,
        "changed": changed,
        "unchanged": unchanged,
        "problems": list(problems or []),
        "error": error,
    }


def _status_values() -> list:
    """The statuses of the ``[idea]`` registry row: the one home."""
    row = registry().kinds["idea"]
    return [str(value) for value in (row.fm_spec.get("status") or [])]


def ideas(project) -> list[dict]:
    """The idea registry as rows ``{id, title, status, score, decided, path}``
    by id; a broken file raises ``StoreCorrupt`` naming it."""
    root = Path(root_of(project))
    base = root / ".factory" / "ideas"
    statuses = _status_values()
    rows = []
    if not base.is_dir():
        return rows
    for path in sorted(base.glob("*.md")):
        match = _STEM_RE.fullmatch(path.stem)
        if not match:
            raise StoreCorrupt(f"{path}: an idea file's name is not ID-<number>")
        try:
            text = path.read_text(encoding="utf-8")
            frontmatter, _body = split_frontmatter(text)
        except (OSError, FrontmatterError) as exc:
            raise StoreCorrupt(f"{path}: {exc}") from exc
        ident = frontmatter.get("id")
        if ident is None or str(ident) != path.stem:
            raise StoreCorrupt(f"{path}: the id does not match the file name")
        status = _text_of(frontmatter.get("status"))
        if status not in statuses:
            raise StoreCorrupt(f"{path}: the status {status!r} is not one of the registry's")
        rows.append(
            {
                "id": path.stem,
                "title": _text_of(frontmatter.get("title")),
                "status": status,
                "score": _text_of(frontmatter.get("score", "")),
                "decided": _text_of(frontmatter.get("decided", "")),
                "path": path.relative_to(root).as_posix(),
            }
        )
    rows.sort(key=lambda row: (int(_STEM_RE.fullmatch(row["id"]).group(1)), row["id"]))
    return rows


def _idea_key(title: str) -> str:
    """Two titles are one idea when their keys are equal: NFKC, casefolded,
    every run that is not a letter or digit made one space, trimmed."""
    text = unicodedata.normalize("NFKC", title).casefold()
    spaced = "".join(ch if ch.isalnum() else " " for ch in text)
    return re.sub(r" +", " ", spaced).strip()


#: The public name (plan widen/wave-3/survey-upkeep.md 3.7; SB-F10):
#: ``registers`` had no public reader of "this title is registered" but the
#: key, and the scan's close rule (3.8) compares a candidate's title with
#: the registry by it. One name, the one body: ``idea_key is _idea_key``.
idea_key = _idea_key


def _rendered_length(key: str, value: str) -> int:
    """The length of the frontmatter line ``render_frontmatter`` would give
    ``key`` and ``value``: the same escaping, measured before any write."""
    escaped = str(value).replace("\\", "\\\\").replace('"', '\\"')
    return len(f"{key}: \"{escaped}\"")


def _check_candidate(candidate) -> None:
    """The candidate grammar (surface 2 of section 5.4): one JSON object with
    exactly ``title``, ``summary`` and ``score``. Every refusal here happens
    before the lock, including the frontmatter-line cap the rendered title
    and score must keep."""
    where = "an idea candidate"
    if not isinstance(candidate, dict):
        raise StoreRefused("bad_candidate", f"{where} is not a JSON object")
    if set(candidate) != {"title", "summary", "score"}:
        raise StoreRefused(
            "bad_candidate", f"{where} holds {sorted(candidate)}; exactly title, summary, score"
        )
    problem = _title_problem(candidate["title"])
    if problem:
        raise StoreRefused("bad_candidate", f"{where}: the title {problem}")
    # The line is measured on the stored form: register_ideas stores the
    # title trimmed, so the padded length would refuse a candidate whose
    # stored line is inside the cap (g::grammar_differential).
    length = _rendered_length("title", str(candidate["title"]).strip())
    if length > _FRONTMATTER_LINE:
        raise StoreRefused(
            "bad_candidate",
            f"{where}: the rendered title line is {length} characters; at most {_FRONTMATTER_LINE}",
        )
    if not isinstance(candidate["summary"], str):
        raise StoreRefused("bad_candidate", f"{where}: the summary is not a string")
    score = candidate["score"]
    if isinstance(score, bool) or not isinstance(score, (int, float)):
        raise StoreRefused("bad_candidate", f"{where}: the score is not a number")
    try:
        as_float = float(score)
    except (OverflowError, ValueError):
        as_float = None
    if as_float is None or not (math.isfinite(as_float) and score >= 0):
        raise StoreRefused("bad_candidate", f"{where}: the score must be finite and not below 0")
    length = _rendered_length("score", f"{as_float:.2f}")
    if length > _FRONTMATTER_LINE:
        raise StoreRefused(
            "bad_candidate",
            f"{where}: the rendered score line is {length} characters; at most {_FRONTMATTER_LINE}",
        )


def _next_idea_number(base: Path) -> int:
    """The highest number among ``ID-<digits>.md`` plus one; a gap is never
    filled. The one place T-MINT replaces."""
    highest = 0
    if base.is_dir():
        for path in base.glob("ID-*.md"):
            match = _STEM_RE.fullmatch(path.stem)
            if match:
                highest = max(highest, int(match.group(1)))
    return highest + 1


def _idea_text(ident: str, title: str, status: str, score, decided, summary: str = "") -> str:
    """One idea file. The score is the quoted decimal ``f"{score:.2f}"``; the
    reader refuses floats. The trimmed summary is the body."""
    decided_value = decided if decided is not None else _today()
    body = summary.strip()
    if body:
        body += "\n"
    return render_frontmatter(
        [
            ("id", ident),
            ("title", title),
            ("status", status),
            ("score", f"{float(score):.2f}"),
            ("decided", decided_value),
        ]
    ) + body


def register_ideas(project, candidates: list[dict], *, config, wait: float = 3.0) -> dict:
    """Register candidate ideas (``vsdd idea register``): duplicates and ideas
    in cool-down removed; the rest registered with fresh ids."""
    root = root_of(project)
    candidates = list(candidates)
    for candidate in candidates:
        _check_candidate(candidate)  # every candidate before the lock (D4)
    from .minting import on as _mint_on

    if _mint_on(root):
        return _register_minted(root, candidates, config=config, wait=wait)
    try:
        with locked(root, "flush.lock", wait):
            index = {}
            for row in ideas(root):
                index.setdefault(_idea_key(row["title"]), row)
            base = Path(root) / ".factory" / "ideas"
            number = _next_idea_number(base)
            # One row a candidate, in candidate order (3.4); the title is
            # stored trimmed, as the grammar spells it.
            rows: list = [None] * len(candidates)
            planned = []
            for position, candidate in enumerate(candidates):
                title = str(candidate["title"]).strip()
                key = _idea_key(title)
                hit = index.get(key)
                if hit is not None:
                    outcome = "cooldown" if hit["status"] in COOLDOWN else "duplicate"
                    rows[position] = {
                        "title": title,
                        "id": hit["id"],
                        "status": hit["status"],
                        "outcome": outcome,
                        "path": hit["path"],
                    }
                    continue
                ident = f"ID-{number:03d}"
                number += 1
                rel = f".factory/ideas/{ident}.md"
                index[key] = {"id": ident, "status": "proposed", "path": rel}
                planned.append((position, ident, rel, title, candidate["score"], candidate["summary"]))
            problems = []
            for _position, ident, rel, title, score, summary in planned:
                text = _idea_text(ident, title, "proposed", score, None, summary)
                problems.extend(
                    problem
                    for problem in check_text(rel, text, config=config)
                    if problem.severity == "error"
                )
            if problems:
                rows = _as_dicts(problems)
                return _idea_result(code="artifact_invalid", problems=rows, error=_first_problem(rows))
            for position, ident, rel, title, score, summary in planned:
                text = _idea_text(ident, title, "proposed", score, None, summary)
                try:
                    written = _write_checked(root, config, rel, text, ("ideas",), replace=False)
                except StoreRefused as exc:
                    return _idea_result(code=exc.code, error=str(exc))
                if written:
                    problem_rows = _as_dicts(written)
                    return _idea_result(
                        code="artifact_invalid", problems=problem_rows, error=_first_problem(problem_rows)
                    )
                rows[position] = {
                    "title": title,
                    "id": ident,
                    "status": "proposed",
                    "outcome": "registered",
                    "path": rel,
                }
            return _idea_result(
                ideas=rows,
                registered=sum(1 for row in rows if row["outcome"] == "registered"),
                duplicates=sum(1 for row in rows if row["outcome"] == "duplicate"),
                cooldown=sum(1 for row in rows if row["outcome"] == "cooldown"),
            )
    except StoreBusy:
        return _idea_result(code="busy", error=_BUSY_ERROR)


def _register_minted(root, candidates: list[dict], *, config, wait: float = 3.0) -> dict:
    """``register_ideas`` on a team clone (T-MINT; plan widen/wave-5/
    team-mint.md 3.2): the candidates are planned under ``flush.lock`` as
    today — the index, the duplicates, the cool-down, ``check_text`` of
    each planned text — then minted one idea after another in candidate
    order, one file a mint (plan D2). A candidate another clone registered
    meanwhile is found by its title's key; its row is ``duplicate`` or
    ``cooldown``. A mint that fails ends the call with the rows so far,
    code ``not_minted`` with M-MINT; the command again finds those as
    duplicates and registers the rest."""
    from . import mint_sites as ms
    from .artifacts import check_text
    from .store import StoreBusy

    rows: list = [None] * len(candidates)
    try:
        with locked(root, "flush.lock", wait):
            index = {}
            for row in ideas(root):
                index.setdefault(_idea_key(row["title"]), row)
            base = Path(root) / ".factory" / "ideas"
            number = _next_idea_number(base)
            planned = []
            for position, candidate in enumerate(candidates):
                title = str(candidate["title"]).strip()
                key = _idea_key(title)
                hit = index.get(key)
                if hit is not None:
                    rows[position] = {
                        "title": title,
                        "id": hit["id"],
                        "status": hit["status"],
                        "outcome": "cooldown" if hit["status"] in COOLDOWN else "duplicate",
                        "path": hit["path"],
                    }
                    continue
                ident = f"ID-{number:03d}"
                number += 1
                rel = f".factory/ideas/{ident}.md"
                index[key] = {"id": ident, "status": "proposed", "path": rel}
                planned.append((position, ident, title, candidate["score"],
                                candidate["summary"]))
            problems = []
            for _position, ident, title, score, summary in planned:
                rel = f".factory/ideas/{ident}.md"
                text = _idea_text(ident, title, "proposed", score, None, summary)
                problems.extend(
                    problem
                    for problem in check_text(rel, text, config=config)
                    if problem.severity == "error"
                )
            if problems:
                problem_rows = _as_dicts(problems)
                return _idea_result(code="artifact_invalid", problems=problem_rows,
                                    error=_first_problem(problem_rows))
    except StoreBusy:
        # as with team use off: a busy lock is the command's code busy, exit 1,
        # never an internal error (WR-team-mint-5)
        return _idea_result(code="busy", error=_BUSY_ERROR)
    for position, _ident, title, score, summary in planned:
        values = {
            "title": title,
            "score": f"{float(score):.2f}",
            "summary": str(summary).strip(),
        }

        def render(ident: str, *, _title=title, _score=score, _summary=summary):
            # The path is derived from the id the mint took in the fetched
            # tree — never from the number planned before the sync (finding
            # WR-team-mint-1) — and the title is asked again on the fetched
            # register under flush.lock: a candidate another clone registered
            # meanwhile makes this mint needless (plan 3.1; T-MINT).
            with locked(root, "flush.lock", wait):
                for row in ideas(root):
                    if _idea_key(row["title"]) == _idea_key(_title):
                        raise StoreRefused(
                            "exists", f"{row['path']} already holds this idea's title"
                        )
                text = _idea_text(ident, _title, "proposed", _score, None, _summary)
            return f".factory/ideas/{ident}.md", text.encode("utf-8")

        def found(_title=title, _position=position):
            with locked(root, "flush.lock", wait):
                for row in ideas(root):
                    if _idea_key(row["title"]) == _idea_key(_title):
                        rows[_position] = {
                            "title": _title,
                            "id": row["id"],
                            "status": row["status"],
                            "outcome": "cooldown" if row["status"] in COOLDOWN
                            else "duplicate",
                            "path": row["path"],
                        }
                        return row["id"], row["path"]
            return None

        result = ms.through(root, "idea", "", values, render, found=found)
        if not result["ok"]:
            return _idea_result(
                code="not_minted",
                ideas=[one for one in rows if one is not None],
                registered=sum(1 for one in rows
                               if one is not None and one.get("outcome") == "registered"),
                error=ms.line(result),
            )
        if result["state"] == "found":
            continue  # found() wrote the row
        rows[position] = {
            "title": title,
            "id": result["id"],
            "status": "proposed",
            "outcome": "registered",
            "path": result["path"],
        }
    return _idea_result(
        ideas=[one for one in rows if one is not None],
        registered=sum(1 for one in rows
                       if one is not None and one.get("outcome") == "registered"),
        duplicates=sum(1 for one in rows
                       if one is not None and one.get("outcome") == "duplicate"),
        cooldown=sum(1 for one in rows
                     if one is not None and one.get("outcome") == "cooldown"),
    )


def _rewritten_idea(root, row: dict, status: str, settled: _dt.date) -> str:
    """The idea file's text with ``status`` and the settled ``decided`` set;
    the body and the score are kept as stored. A missing score is refused,
    never invented."""
    path = Path(root) / row["path"]
    frontmatter, body = split_frontmatter(path.read_text(encoding="utf-8"))
    score = _text_of(frontmatter.get("score", ""))
    if not score:
        raise StoreRefused("bad_selection", f"{row['path']}: the idea has no score to keep")
    return render_frontmatter(
        [
            ("id", row["id"]),
            ("title", _text_of(frontmatter.get("title"))),
            ("status", status),
            ("score", score),
            ("decided", settled),
        ]
    ) + body


def apply_selection(project, values, decided: str, *, config, wait: float = 3.0) -> dict:
    """Set idea statuses from a settled ``ideas`` decision: ``values`` as the
    decision record stores them (ids split on commas and spaces), ``decided``
    ``YYYY-MM-DD``. Raises, before any write."""
    root = root_of(project)
    if not isinstance(decided, str) or not _DATE_RE.fullmatch(decided):
        raise StoreRefused("bad_selection", f"the settled date {decided!r} is not YYYY-MM-DD")
    try:
        settled = _dt.date.fromisoformat(decided)
    except ValueError as exc:
        raise StoreRefused("bad_selection", f"the settled date {decided!r} is not a date: {exc}") from exc
    wanted: list[tuple[str, str]] = []
    seen: dict[str, str] = {}
    for key, raw in dict(values).items():
        if key not in SELECTION_STATUS:
            raise StoreRefused(
                "bad_selection",
                f"{key!r} is not one of the select lists ({', '.join(sorted(SELECTION_STATUS))})",
            )
        status = SELECTION_STATUS[key]
        for ident in (token for token in re.split(r"[,\s]+", str(raw)) if token):
            if ident in seen:
                raise StoreRefused("duplicate_id", f"{ident} is in both {seen[ident]} and {key}")
            seen[ident] = key
            wanted.append((ident, status))
    try:
        with locked(root, "flush.lock", wait):
            existing = {row["id"]: row for row in ideas(root)}
            for ident, _status in wanted:
                if ident not in existing:
                    raise StoreRefused("unknown_idea", f"{ident} is not in the idea registry")
            jobs = []
            changed = unchanged = 0
            for ident, status in wanted:
                row = existing[ident]
                if row["status"] == status and row["decided"] == decided:
                    unchanged += 1
                    continue
                jobs.append((row, _rewritten_idea(root, row, status, settled)))
            problems = []
            try:
                for row, text in jobs:
                    problems.extend(_proofs(root, config, row["path"], text, ("ideas",), replace=True))
            except StoreRefused as exc:
                return _selection_result(code=exc.code, unchanged=unchanged, error=str(exc))
            if problems:
                rows = _as_dicts(problems)
                return _selection_result(
                    code="artifact_invalid", unchanged=unchanged, problems=rows,
                    error=_first_problem(rows),
                )
            for row, text in jobs:
                write_via_tmp(Path(root) / row["path"], text.encode("utf-8"))
                changed += 1
            return _selection_result(changed=changed, unchanged=unchanged)
    except StoreBusy:
        return _selection_result(code="busy", error=_BUSY_ERROR)


# ------------------------------------------------------------ report debt ---


def _unit_of(record: dict) -> str:
    workflow = str(record.get("workflow", ""))
    subject = str(record.get("subject", ""))
    return f"{workflow}.{subject}" if subject else workflow


def _verdict_counts(closures, key: str) -> list[dict]:
    rows = []
    for cycle, record in closures:
        count = (record.get("verdict") or {}).get(key, 0)
        if count:
            rows.append({"cycle": cycle, "unit": _unit_of(record), "count": count})
    return rows


def _waiver_rows(closures) -> list[dict]:
    return _verdict_counts(closures, "waived")


def _advisory_rows(closures) -> list[dict]:
    return _verdict_counts(closures, "advisory")


def _flaky_rows(closures) -> list[dict]:
    rows = []
    for cycle, record in closures:
        tests = record.get("flaky") or []
        if tests:
            rows.append({"cycle": cycle, "unit": _unit_of(record), "tests": list(tests)})
    return rows


def _baseline_rows(closures) -> list[dict]:
    rows = []
    for cycle, record in closures:
        baseline = record.get("baseline") or {}
        if baseline:
            rows.append({"cycle": cycle, "unit": _unit_of(record), "baseline": dict(baseline)})
    return rows


def _flag_rows(root) -> list[dict]:
    """The ``flags`` rows of the debt report (H6, 3.5): the lifecycle's
    derivation, over the flags state and the records, not the closures."""
    from ..flags.lifecycle import debt

    return debt(root)


#: The rows of the debt report, in print order: ``(key, function)``; a key
#: of :data:`ROOT_ROWS` takes the project root, the rest the closures.
DEBT_ROWS = (
    ("waivers", _waiver_rows),
    ("advisories", _advisory_rows),
    ("flaky", _flaky_rows),
    ("baselines", _baseline_rows),
    ("flags", _flag_rows),
)

#: The debt rows read the project root instead of the closure records (H6).
ROOT_ROWS = frozenset({"flags"})


def debt_report(project) -> dict:
    """The derived debt report (``vsdd report debt``); read-only, over every
    directory under ``.factory/cycles/`` including ``_standing``. The closure
    records are read through ``cycles`` — the one home of the closure
    layout — which skips a record that vanished between the glob and the
    read, and raises ``StoreCorrupt`` for one that fails its schema. A
    directory whose name no safe segment allows is skipped: ``closure_path``
    builds every closure through ``safe_segment``, so it holds no closure
    vsdd wrote."""
    root = Path(root_of(project))
    base = cycles.cycles_dir(root)
    closures: list[tuple[str, dict]] = []
    if base.is_dir():
        for entry in sorted(base.iterdir()):
            if not entry.is_dir():
                continue
            try:
                safe_segment(entry.name)
            except StoreRefused:
                continue  # closure_path builds every closure through safe_segment
            for record in cycles.closures_list(root, entry.name):
                closures.append((entry.name, record))
    result = {"ok": True, "units_read": len(closures)}
    for key, function in DEBT_ROWS:
        result[key] = function(root) if key in ROOT_ROWS else function(closures)
    return result


# ---------------------------------------------------------------- collect ---


_SH = "/bin/sh"


def _collect_result(
    *, ok=True, state="collected", files=None, sources=None, error=""
) -> dict:
    return {
        "ok": ok,
        "state": state,
        "files": list(files or []),
        "sources": list(sources or []),
        "error": error,
    }


def _source_row(name: str, ok: bool, code: str = "", path: str = "", nbytes: int = 0) -> dict:
    return {"name": name, "ok": ok, "code": code, "path": path, "bytes": nbytes}


def _kill_group(process: subprocess.Popen) -> None:
    """Kill the source's whole process group: its id is the pid of the child
    this call started, which has not been reaped. A ``KeyboardInterrupt`` in
    the wait takes the same road."""
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError, OSError):
        pass
    process.wait()


def collect(project, *, config, environ, budget: float) -> dict:
    """Run each configured feedback source and store its output under
    ``research/inputs/`` (``vsdd discover collect``): one at a time, in the
    configured order, under one shared budget."""
    root = root_of(project)
    sources = config.get("discover", "source") or []
    if not sources:
        return _collect_result(state="nothing_configured")
    folded_counts: dict[str, int] = {}
    for source in sources:
        key = str(source.get("name", "")).casefold()
        folded_counts[key] = folded_counts.get(key, 0) + 1
    deadline = time.monotonic() + budget
    tmp_dir = Path(root) / ".factory" / "local" / "tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    files: list[str] = []
    for source in sources:
        name = str(source.get("name", ""))
        command = str(source.get("command", ""))
        folded = name.casefold()
        if folded_counts[folded] > 1:
            rows.append(_source_row(name, False, "duplicate_name"))
            continue
        try:
            safe_segment(name)
        except StoreRefused:
            rows.append(_source_row(name, False, "unsafe_name"))
            continue
        if time.monotonic() >= deadline:
            rows.append(_source_row(name, False, "not_run"))
            continue
        row, stored = _run_source(root, config, tmp_dir, name, command, environ, deadline)
        rows.append(row)
        if stored:
            files.append(stored)
    failed = [row for row in rows if not row["ok"]]
    if failed:
        notes = "; ".join(
            f"{row['name']}: {_source_note(row['code'], row['name'])}" for row in failed
        )
        return _collect_result(
            ok=False,
            state="failed",
            files=files,
            sources=rows,
            error=f"{len(failed)} of {len(rows)} sources failed ({notes})",
        )
    return _collect_result(state="collected", files=files, sources=rows)


def _source_note(code: str, name: str) -> str:
    """The remedy a failure's message carries (the [K13] messages)."""
    if code == "unsafe_name":
        return (
            f"[[discover.source]] name {name} cannot be a directory name; "
            "use letters, digits, '.', '_', '-', starting with a letter or digit"
        )
    return code


def _run_source(root, config, tmp_dir: Path, name: str, command: str, environ, deadline: float):
    """One source: ``/bin/sh -c <command>`` in the project root, stdin closed,
    stdout to a nameless temporary file in ``.factory/local/tmp/``, stderr
    discarded (it could carry a credential into a transcript), the caller's
    environment. If ``vsdd`` itself is killed the source runs on; its output
    has no name and never reaches the state.

    Only the spawn's failure is ``spawn_failed``; anything else — a write
    that cannot land, an output that cannot be read — raises, since section
    5.1 lists no code for it."""
    with tempfile.TemporaryFile(dir=tmp_dir) as out:
        try:
            process = subprocess.Popen(
                [_SH, "-c", command],
                stdin=subprocess.DEVNULL,
                stdout=out,
                stderr=subprocess.DEVNULL,
                cwd=str(root),
                env=dict(environ),
                start_new_session=True,
            )
        except OSError:
            return _source_row(name, False, "spawn_failed"), ""
        try:
            remaining = deadline - time.monotonic()
            status = process.wait(timeout=max(remaining, 0.001))
        except subprocess.TimeoutExpired:
            _kill_group(process)
            return _source_row(name, False, "timeout"), ""
        except BaseException:
            _kill_group(process)
            raise
        if status != 0:
            return _source_row(name, False, f"exit_{status}"), ""
        if os.fstat(out.fileno()).st_size > INPUT_MAX_BYTES:
            return _source_row(name, False, "over_cap"), ""
        out.seek(0)
        data = out.read(INPUT_MAX_BYTES + 1)
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            return _source_row(name, False, "not_utf8"), ""
        rel = f".factory/research/inputs/{name}/{now()[:10]}.txt"
        try:
            with locked(root, "flush.lock"):
                problems = _write_checked(
                    root, config, rel, text, ("research-inputs", "research"), replace=True
                )
        except StoreBusy:
            return _source_row(name, False, "busy"), ""
        except StoreRefused as exc:
            return _source_row(name, False, exc.code), ""
        if problems:
            rows = _as_dicts(problems)
            return _source_row(name, False, rows[0]["code"]), ""
        return _source_row(name, True, path=rel, nbytes=len(data)), rel
