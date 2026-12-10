"""The release's files (plan widen/wave-4/release.md 3.5, 5.4): the
configured ``[release]`` version files and the change log.

A version file is read and written by ``key`` and the path's suffix
(5.4 (1)): ``.toml`` or ``.json`` with a dotted key, read by ``tomllib`` or
``json``; no ``key``: the whole file is the version and a newline. The value
is a string. The write replaces one quoted occurrence of the old value, the
first after which the document parses equal to the old one but for the key;
none: refused (:class:`ReleaseFileError`, message M-FILE). Everything else
is refused the same way.

The change log (5.4 (2)): the section ``## <V> - <day>``, a blank line, the
lines, a blank line, goes before the first line that begins ``## ``, else at
the end; an absent file starts ``# Changelog``; with a line ``## <V>`` there,
nothing is added.
"""

from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass
from pathlib import Path

__all__: list[str] = []


class ReleaseError(Exception):
    """A release that cannot go on; ``message`` is one line."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class ReleaseFileError(ReleaseError):
    """A release file that cannot serve (5.4); ``path`` and ``why`` make the
    M-FILE message ``<path>: <why>: <help>``, the remedy naming the
    configuration key at fault — ``set release.version_files`` for a file's
    own faults, ``set release.tag_format`` for the tag format's
    (WR-release-14)."""

    def __init__(self, path: str, why: str, help: str = "set release.version_files"):
        super().__init__(f"{path}: {why}: {help}")
        self.path = path
        self.why = why
        self.help = help


def release_files(config) -> tuple[str, ...]:
    """Every path the release writes (D3's check): the configured version
    files' paths, then the change log's, in order, without repeats. Used
    with :func:`vsdd.gates.baseline` nowhere: the check holds the release
    commit's diff inside this set."""
    def read(key: str):
        try:
            return config.get("release", key)
        except (AttributeError, KeyError, TypeError):
            return None

    files: list[str] = []
    for entry in list(read("version_files") or ()):
        path = str(dict(entry).get("path", "") or "")
        if path and path not in files:
            files.append(path)
    log = str(read("changelog") or "")
    if log and log not in files:
        files.append(log)
    return tuple(files)


# ------------------------------------------------------------- the version ---


#: The manifests whose version the release's own readers and writers serve
#: (ORCH-644): the manifest's file name -> the dotted key. The one home of
#: the three pairs — the detection
#: (:func:`..state.detection.version_files`) names no manifest this table
#: does not hold, and this table names no kind :func:`read_version` and
#: :func:`write_version` refuse. Which of the three holds its version as a
#: string the write replaces is read per file, by
#: :func:`version_key_of`: a manifest whose version a build tool computes
#: (a pyproject ``[project] dynamic`` entry) stands in this table and
#: yields no answer of its own.
MANIFEST_VERSION_KEYS = {
    "pyproject.toml": "project.version",
    "Cargo.toml": "package.version",
    "package.json": "version",
}


def version_key_of(text: str, name: str) -> tuple[str | None, str]:
    """The dotted version key the manifest kind ``name`` serves, read out of
    the file's ``text``: ``(key, "")`` when the version stands in the file
    as a string the release's own readers and writers take
    (:func:`read_version`, :func:`write_version`); ``(None, why)`` when it
    does not. A version a build tool computes is named as such, never
    guessed (ORCH-644: a manifest with a dynamic version sets nothing and
    says why)."""
    key = MANIFEST_VERSION_KEYS.get(name)
    if key is None:
        return None, f"{name} is no manifest the release writes the version of"
    suffix = "." + name.rsplit(".", 1)[-1] if "." in name else ""
    try:
        data = _parse(text, {"path": name, "key": key}, suffix, name)
    except ReleaseFileError as exc:
        return None, str(exc)
    value = _dighed(data, key)
    if name == "pyproject.toml" and not isinstance(value, str):
        declared = _dighed(data, "project.dynamic")
        if isinstance(declared, list) and "version" in declared:
            return None, (f"{name} declares a dynamic version: the release "
                          "cannot write it")
    if not isinstance(value, str):
        return None, f"{name} holds no version string at {key}"
    return key, ""


def _open(text: str, entry: dict, suffix: str):
    """The parsed document of a version file; a ``None`` document means the
    whole file is the version (no ``key``)."""
    key = str(entry.get("key", "") or "")
    if not key:
        return None
    if suffix == ".toml":
        return tomllib.loads(text)
    return json.loads(text)


def _parse(text: str, entry: dict, suffix: str, path: str):
    try:
        return _open(text, entry, suffix)
    except (ValueError, RecursionError) as exc:
        raise ReleaseFileError(path, f"does not parse: {exc}") from exc


def _dighed(data, key: str):
    """The value at a dotted key; ``None`` sets a missing key apart."""
    node = data
    for part in key.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def _with_key(data, key: str, value: str):
    """A copy of ``data`` with the dotted ``key`` set to ``value``; ``None``
    when a key on the path is not a table."""
    parts = key.split(".")
    out = dict(data) if isinstance(data, dict) else None
    if out is None:
        return None
    node = out
    for part in parts[:-1]:
        inner = node.get(part)
        if not isinstance(inner, dict):
            return None
        copy = dict(inner)
        node[part] = copy
        node = copy
    node[parts[-1]] = value
    return out


def read_version(text: str, entry: dict) -> str:
    """The version a file holds (5.4 (1)). ``entry`` is the configured
    ``{"path", "key"}`` table; the suffix of ``entry["path"]`` picks the
    reader. No ``key``: the whole text stripped. The value is a string."""
    path = str(entry.get("path", "") or "")
    key = str(entry.get("key", "") or "")
    if not key:
        return text.strip()
    suffix = "." + path.rsplit(".", 1)[-1] if "." in path else ""
    if suffix not in (".toml", ".json"):
        raise ReleaseFileError(
            path, "reads by its suffix (.toml or .json), and the suffix is neither"
        )
    data = _parse(text, entry, suffix, path)
    if not isinstance(data, dict):
        raise ReleaseFileError(path, "holds no table the key reads into")
    value = _dighed(data, key)
    if value is None:
        raise ReleaseFileError(path, f"holds no key {key}")
    if not isinstance(value, str):
        raise ReleaseFileError(path, f"holds a non-string at {key}")
    return value


def _documents_equal(old_parse, new_parse, key: str, version: str) -> bool:
    """Whether the new document is the old one with the one key changed."""
    expected = _with_key(old_parse, key, version)
    return new_parse == expected


_QUOTE_CHARS = "\"'"


def _occurrences(text: str, old: str) -> list[int]:
    """The offsets of quoted occurrences of ``old`` in ``text``, in order:
    an opening quote, the value, a closing quote."""
    found: list[int] = []
    start = 0
    while True:
        index = text.find(old, start)
        if index < 0:
            return found
        end = index + len(old)
        before = text[index - 1:index]
        after = text[end:end + 1]
        if before in _QUOTE_CHARS and after in _QUOTE_CHARS:
            found.append(index)
        start = end
    # pragma: no cover - unreachable


def write_version(text: str, entry: dict, version: str) -> str:
    """The file's text with the version written (5.4 (1)): one quoted
    occurrence of the old value replaced, the first after which the document
    parses equal to the old one but for the key; none: refused. A file
    without a ``key`` is the version and a newline."""
    path = str(entry.get("path", "") or "")
    key = str(entry.get("key", "") or "")
    if not key:
        return version + "\n"
    suffix = "." + path.rsplit(".", 1)[-1] if "." in path else ""
    if suffix not in (".toml", ".json"):
        raise ReleaseFileError(
            path, "writes by its suffix (.toml or .json), and the suffix is neither"
        )
    old = read_version(text, entry)
    if old == version:
        return text
    old_parse = _parse(text, entry, suffix, path)
    for index in _occurrences(text, old):
        head = text[:index] + version + text[index + len(old):]
        new_parse = _parse(head, entry, suffix, path)
        if _documents_equal(old_parse, new_parse, key, version):
            return head
    raise ReleaseFileError(path, f"holds no replaceable {old}")


# ----------------------------------------------------------- the change log ---


def changelog(text: str, version: str, day: str, lines: list[str]) -> str:
    """The change log with the release's section in place (5.4 (2)). An
    empty ``text`` is an absent file: it starts ``# Changelog``. A section
    for ``version`` that is there already: the text stands. The section goes
    before the first line that begins ``## ``, else at the end, separated by
    one blank line from whatever stands before it; the text ends with one
    newline and no blank line (WR-release-15)."""
    section = [f"## {version} - {day}", ""]
    section += list(lines or [])
    body = text if text.endswith("\n") or not text else text + "\n"
    if any(_is_section_line(line, version) for line in body.splitlines()):
        return body
    if not body.strip():
        body = "# Changelog\n"
    existing = body.splitlines()
    # drop a trailing empty line: the written text ends with one newline
    while existing and existing[-1] == "":
        existing.pop()
    at = next((i for i, one in enumerate(existing) if one.startswith("## ")),
              len(existing))
    before = existing[:at]
    after = existing[at:]
    if before and before[-1] != "":
        before = before + [""]  # the section is set off by one blank line
    out = before + section
    if after:
        out += [""] + after  # the section's own blank line closes it
    return "\n".join(out) + "\n"


def _is_section_line(line: str, version: str) -> bool:
    """Whether the line is already a section heading of ``version`` (5.4 (2))."""
    stripped = line.strip()
    return stripped == f"## {version}" or stripped.startswith(f"## {version} ")


# ------------------------------------------------------------ the sections ---


@dataclass(frozen=True)
class SectionRow:
    """One line-maker of the change log: ``<name>`` reads ``<module>:<function>``,
    called ``fn(root, cycle) -> list[str]``."""

    name: str
    work: str


#: The line-makers of the change log, in write order, between the markers
#: other units add to (plan 3.5; flags-lifecycle adds its row, second).


# >>> release sections
SECTIONS: tuple[SectionRow, ...] = (
    SectionRow("stories", "vsdd.gates.release_files:stories"),
    SectionRow("flags", "vsdd.flags.lifecycle:changelog"),
    SectionRow("hand", "vsdd.state.handcommits:changelog"),
)
# <<< release sections


_TITLE_CUT = 120


def _one_line(title: str) -> str:
    """The title on one line, control characters dropped, cut at 120
    characters (5.1: a title with a newline, of 300 characters, with an
    accented letter)."""
    cleaned = "".join(ch for ch in str(title) if ch.isprintable())
    cleaned = " ".join(cleaned.split())
    return cleaned[:_TITLE_CUT]


def _merged_delivery(closure) -> bool:
    """Whether the closure's delivery record says the story is merged
    (ORCH-771): ``delivery.state`` ``merged`` with a ``merged_sha`` beside
    it — the one record of a merge (ORCH-1450): a merged pull request's
    link alone is no recorded merge, for a descoped story and for one that
    is not. A frame's child story stands here after its delivery: its
    closure stays open at position ready."""
    delivery = closure.get("delivery") or {}
    if str(delivery.get("state", "")) != "merged":
        return False
    return bool(delivery.get("merged_sha"))


def _descoped_apart(closure) -> bool:
    """Whether the closure is a descoped story with no recorded merge
    (ORCH-771): the descope mark stands and the delivery holds no
    ``merged_sha``."""
    delivery = closure.get("delivery") or {}
    return bool(closure.get("descoped")) and not delivery.get("merged_sha")


def stories(root, cycle: str, *, repo: str = "") -> list[str]:
    """One line a delivered story of the cycle (5.4 (2)): ``- <title> (<id>)``.
    A story whose title cannot be read contributes its id alone. A story
    whose delivery record says merged takes its line although its closure
    stands open at position ready — a frame's child story. A story the
    cycle descoped, no merge recorded, is named apart after the delivered
    ones, ``- descoped: <title> (<id>)``. At a hub (``repo``,
    RESOLUTIONS-hub.md P9) the delivered stories whose ``repo`` frontmatter
    is the member alone."""
    from ..delivery.deliver import title as story_title
    from ..state.cycles import closures_list

    lines: list[str] = []
    for closure in closures_list(root, cycle):
        if str(closure.get("workflow", "") or "") != "story":
            continue
        story = str(closure.get("subject", "") or "")
        if not story:
            continue
        # a story a person took out of the cycle was not delivered; a merge
        # that is recorded wins: merged work is in the release
        if closure.get("descoped") and not (closure.get("delivery") or {}).get("merged_sha"):
            continue
        if str(closure.get("state", "") or "") != "closed" and \
                str(closure.get("position", "") or "") != "delivered" and \
                not _merged_delivery(closure):
            continue
        if repo and not _story_of(root, story, repo):
            continue
        try:
            head = f"- {_one_line(story_title(root, story))} ({story})"
        except Exception:  # noqa: BLE001 - a title that cannot be read is no stop
            head = f"- {story}"
        lines.append(head)
    # ORCH-771: a descoped story with no recorded merge takes no delivered
    # line; it is named apart, after the delivered ones, so the change log
    # shows what the cycle planned and did not ship
    descoped: list[str] = []
    for closure in closures_list(root, cycle):
        if str(closure.get("workflow", "") or "") != "story" \
                or not _descoped_apart(closure):
            continue
        story = str(closure.get("subject", "") or "")
        if not story:
            continue
        if repo and not _story_of(root, story, repo):
            continue
        try:
            head = f"- descoped: {_one_line(story_title(root, story))} ({story})"
        except Exception:  # noqa: BLE001 - a title that cannot be read is no stop
            head = f"- descoped: {story}"
        descoped.append(head)
    return lines + descoped


def _story_of(root, story: str, repo: str) -> bool:
    """Whether the story's ``repo`` frontmatter names the member (P9)."""
    from ..frontmatter import split as split_frontmatter
    from ..state.artifacts import path_for

    hit = path_for(story)
    if hit is None:
        return False
    try:
        front, _body = split_frontmatter(
            (Path(root) / hit[1]).read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        return False
    return str(front.get("repo", "") or "") == repo


def section_lines(root, cycle: str, *, repo: str = "") -> list[str]:
    """Every configured section's lines, in table order (the ``commit``
    part's reader). A row is the promised ``("<name>", "<module>:<function>")``
    tuple (plan 3.5), or a :class:`SectionRow` — both are read
    (WR-release-9). Rows take the member's ``repo`` at a hub and are called
    as today in a single project (RESOLUTIONS-hub.md P9); a row that does
    not take the keyword fails the member's part loudly. A line-maker that
    cannot be imported is a :class:`ReleaseError` — the change log is never
    written short."""
    import importlib

    lines: list[str] = []
    for row in SECTIONS:
        try:
            name, work = (row.name, row.work) if isinstance(row, SectionRow) else row
        except (AttributeError, TypeError, ValueError) as exc:
            raise ReleaseError(f"the change log's section table holds a row this "
                               f"release cannot read: {row!r}; then run "
                               "/vsdd-factory:release again") from exc
        module_part, _, maker = str(work).partition(":")
        try:
            fn = getattr(importlib.import_module(module_part), maker)
        except (ImportError, AttributeError) as exc:
            raise ReleaseError(
                f"the change log's {name} section cannot be read: {exc}"
            ) from exc
        if repo:
            try:
                made = fn(root, cycle, repo=repo)
            except TypeError as exc:
                # P9: a row that does not take the keyword fails the member's
                # part at a hub — loud, never a short change log
                raise ReleaseError(f"part changelog crashed: {exc}") from exc
            lines.extend(made)
        else:
            lines.extend(fn(root, cycle))
    return lines
