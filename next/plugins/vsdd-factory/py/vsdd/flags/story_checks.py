"""The nine story checks (package F2; tables/flag-story-checks.toml).

One module: the tokens and criteria of F-STATES (D3, D4), the scans the
story gates read them with, the ``Gate`` the red gate, the re-freeze and the
green gate drive (plan widen/wave-3/flags-story.md 3.1 to 3.4), the review
items of F-ITEMS (3.5) and the key handling of F-KEY (3.6). ``flags-plan``
(F5) and ``flags-jobs`` (F6) code against the public names below.

No import of ``vsdd.gates`` or ``vsdd.state`` at module level: the hook's
rule ``secrets`` imports this module in every hook process (F-KEY), and the
gate modules import it in theirs.
"""

from __future__ import annotations

import collections
import hashlib
import json
import re
from dataclasses import dataclass

from . import records as RC
from . import scanner as SC
from . import settings as ST

__all__ = [
    "MARKER",
    "LIST_MAX",
    "NAME_MAX",
    "EVIDENCE_BYTES",
    "Entries",
    "Entry",
    "Found",
    "FlagsUnmeasured",
    "Gate",
    "Item",
    "Scope",
    "Tokens",
    "bypasses",
    "criteria_texts",
    "entries",
    "key_variables",
    "marked_lines",
    "names_flag_off",
    "normal",
    "product_env",
    "reads",
    "records",
    "review_items",
    "scope",
    "scrub_env",
    "settings",
    "tokens",
    "turned_on",
    "unit_items",
]

#: The marker that excuses a bypass match (F-INTERFACE); spliced so this
#: source file does not itself carry it.
MARKER = "VSDD-" + "NOT-A-FLAG:"

#: At most 8 names a list of the evidence carries, with its total.
LIST_MAX = 8

#: A name on a list is cut to 100 characters.
NAME_MAX = 100

#: The record's evidence is cut to this many bytes; ``unmeasured`` first,
#: then the name lists; the totals stay.
EVIDENCE_BYTES = 1200


class FlagsUnmeasured(Exception):
    """The flags side of a gate cannot be measured; the text is the one
    failure line."""


Tokens = collections.namedtuple("Tokens", "states moved own")
Item = collections.namedtuple("Item", "path line key fallback")
Entry = collections.namedtuple("Entry", "path line key value")
Found = collections.namedtuple("Found", "items problems")
Entries = collections.namedtuple("Entries", "by_key outside problems")


@dataclass(frozen=True)
class Scope:
    """What the story's flag is (3.1): ``key`` the story's flag, ``k`` its
    encoded form, ``change`` the story's ``flag_change`` ("" behind), ``owner``
    whether the record names this story as the flag's owner, ``record`` the
    record's frontmatter and ``repo`` the story's member repository."""

    key: str
    k: str
    change: str
    owner: bool
    record: dict
    repo: str


# --------------------------------------------------------------------------
# Pure: the tokens (D3) and the criteria (D4)


def _state_re(state: str, k: str):
    return re.compile(rf"(?i)(?<![A-Za-z0-9])flag_{state}_{re.escape(k)}(?=$|__|[^A-Za-z0-9_])")


def _moved_re(k: str):
    # the moved token begins with its own separator: the `__` is the boundary
    return re.compile(
        rf"(?i)__flag_(?:old|pending)_{re.escape(k)}(?=$|__|[^A-Za-z0-9_])"
    )


def tokens(name: str, k: str) -> Tokens:
    """The flag tokens of one test name (D3): the states the name carries,
    the moved token (``old`` or ``pending``, "" with none) and the own name
    (the name with a moved token cut). Tokens compare without case; no
    letter or digit comes directly before a token, and after it comes the
    end of the name, ``__`` or a character that is not a letter, a digit or
    ``_``."""
    states = tuple(state for state in ("on", "off", "default") if _state_re(state, k).search(name))
    moved = ""
    own = name
    match = _moved_re(k).search(name) if k else None
    if match:
        moved = "old" if match.group(0).lower().startswith("__flag_old") else "pending"
        own = name[: match.start()] + name[match.end():]
    return Tokens(states, moved, own)


def named_criteria(name: str, k: str) -> list[str]:
    """The criteria a test name names (F-STATES' map rule): once every token
    of the flag is taken out of the name, ``ac<n>`` with no letter or digit
    directly before it and no digit directly after it. Moved and come-back
    tests name no criterion; the callers leave them out before calling."""
    stripped = name
    for state in ("on", "off", "default"):
        stripped = _state_re(state, k).sub("", stripped)
    if k:
        stripped = _moved_re(k).sub("", stripped)
    return [f"AC-{match.group(1)}" for match in re.finditer(r"(?i)(?<![A-Za-z0-9])ac(\d+)(?!\d)", stripped)]


def criteria_texts(body: str) -> dict[str, str]:
    """A criterion's text (D4): from its heading to the next heading,
    outside code fences. A heading line is one for which
    ``vsdd.state.story_unit.acs`` gives an id."""
    from ..state.story_unit import acs

    out: dict[str, str] = {}
    current: str | None = None
    parts: list[str] = []
    fence = False
    for line in body.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
            if current is not None:
                parts.append(line)
            continue
        if fence:
            if current is not None:
                parts.append(line)
            continue
        ids = acs(line)
        if ids:
            if current is not None:
                out[current] = "\n".join(parts)
            current = ids[0]
            parts = []
            continue
        if current is not None:
            parts.append(line)
    if current is not None:
        out[current] = "\n".join(parts)
    return out


def names_flag_off(text: str) -> bool:
    """Whether a criterion's text holds the words ``flag off``, compared
    without case."""
    return re.search(r"flag\s+off", text or "", re.IGNORECASE) is not None


def normal(value: str) -> str:
    """The comparison form of D6: casefolded, one pair of quotes stripped."""
    text = str(value).strip().casefold()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in ("'", '"'):
        text = text[1:-1]
    return text


# --------------------------------------------------------------------------
# The records and the story's scope


def records(project) -> dict[str, dict]:
    """Every flag record's frontmatter by key. A record that does not parse
    raises :class:`StoreCorrupt`."""
    from ..state import artifacts as A
    from ..state.store import StoreCorrupt, root_of

    kind = A.registry().kinds.get("flag")
    if kind is None:
        return {}
    root = root_of(project)
    # the kind's directory is the glob's path before its one starred
    # segment (the file part; the stem kind's dir_cell being empty)
    parts = kind.raw_glob.split("/")
    starred = next(index for index, one in enumerate(parts) if "*" in one)
    directory = root / "/".join(parts[:starred])
    out: dict[str, dict] = {}
    if not directory.is_dir():
        return out
    for path in sorted(directory.glob("*.md")):
        stem = path.stem
        key = A.key_of_stem(stem) or stem
        try:
            frontmatter = A.load_artifact(root, path.relative_to(root)).frontmatter
        except _unreadable() as exc:  # a record that does not parse
            raise StoreCorrupt(f"{path.relative_to(root)}: the flag record does not parse ({exc})") from exc
        out[str(key)] = dict(frontmatter)
    return out


def _frontmatter(project, story: str) -> dict:
    """The story's frontmatter; a story file that is gone or unreadable
    raises :class:`FlagsUnmeasured`."""
    from ..state.artifacts import ArtifactError, load_artifact
    from ..state.store import root_of

    try:
        return dict(load_artifact(root_of(project), story).frontmatter)
    except ArtifactError as exc:
        raise FlagsUnmeasured(f"the story {story} cannot be read: {exc}") from exc


def scope(project, story: str, config) -> Scope | None:
    """The story's flag scope, or ``None`` while flags are not on. A story
    file that cannot be read raises :class:`FlagsUnmeasured`; a flag record
    that does not parse raises :class:`StoreCorrupt`."""
    data = _flags_data(config)
    if ST.state(data) != "on":
        return None
    frontmatter = _frontmatter(project, story)
    key = str(frontmatter.get("flag", "") or "")
    if not key:
        return None
    all_records = records(project)
    record = all_records.get(key)
    if record is None:
        record = {}
    change = str(frontmatter.get("flag_change", "") or "")
    return Scope(
        key=key,
        k=RC.encoded_form(key),
        change=change,
        owner=str(record.get("story", "") or "") == story,
        record=record,
        repo=str(frontmatter.get("repo", "") or ""),
    )


def story_scope(project, story: str, config) -> "Scope | None":
    """The gate's scope of one story (D1, WR-flags-story-C2-3): the story's
    own scope, or — while the flags are on — the empty scope for a story
    that names no flag; ``None`` only while the flags are off. The one
    definition the gate and the cache rule both read: a second literal, or
    a second state reading, would let the stamp of a story with no flag
    drift between the gate and the cache rule."""
    if ST.state(_flags_data(config)) != "on":
        return None
    found = scope(project, story, config)
    if found is None:
        # WR-flags-story-1: flags on and the story names no flag. The gate
        # still runs the every-story clauses (F-REGISTERED, F-INTERFACE,
        # F-DEFINITION, F-DEFAULT, F-KEY); the empty scope says the story
        # names no flag, and F-STATES, F-ON and F-USED stand down.
        return Scope(key="", k="", change="", owner=False, record={}, repo="")
    return found


def turned_on(project, key: str) -> bool:
    """Whether a delivered story names the key with ``flag_change: enable``
    (D8)."""
    from ..state import catalogue, decisions

    try:
        entries = [
            entry
            for entry in catalogue.index(_root_of(project)).values()
            if entry.kind == "story" and entry.readable
        ]
    except _unreadable() as exc:
        raise FlagsUnmeasured(f"the catalogue cannot be read: {exc}") from exc
    for entry in entries:
        front = entry.frontmatter
        if str(front.get("flag", "")) != key or str(front.get("flag_change", "")) != "enable":
            continue
        if decisions.story_done(project, str(entry.id)):
            return True
    return False


def finished(project, key: str, tree, config) -> tuple[bool, str]:
    """D8's rule for ``env start``: whether the live, temporary, boolean flag
    ``key`` is finished — every story behind it that is not descoped is
    delivered, and no ``tests`` file of the tree holds its ``pending``
    token. Answers ``(True, "")`` when it is, else ``(False, why)``."""
    from ..state import catalogue, decisions, story_unit

    all_records = records(project)
    record = all_records.get(key)
    if record is None:
        return False, "no record"
    if str(record.get("status", "")) == "dropped":
        return False, "dropped"
    try:
        if RC.removed(project, key):
            return False, "removed"
    except _unreadable() as exc:
        return False, f"unmeasured ({exc})"
    if str(record.get("type", "")) != "boolean":
        return False, f"type {record.get('type') or 'unknown'}"
    if str(record.get("lifetime", "")) != "temporary":
        return False, f"lifetime {record.get('lifetime') or 'unknown'}"
    root = _root_of(project)
    try:
        state = RC.state(project, record)
    except _unreadable() as exc:
        return False, f"unmeasured ({exc})"
    if state != "live":
        return False, state
    pending = _moved_re(RC.encoded_form(key))
    try:
        from ..gates.gatelib import tracked_of_class

        for path in tracked_of_class(tree, config, "tests"):
            text = (tree / path).read_text(encoding="utf-8", errors="replace")
            if pending.search(text):
                return False, f"pending token in {path}"
    except FlagsUnmeasured:
        return False, "the tests files cannot be listed"
    except OSError as exc:
        return False, f"unmeasured ({exc})"
    try:
        entries_here = [
            entry
            for entry in catalogue.index(root).values()
            if entry.kind == "story" and entry.readable
        ]
    except _unreadable() as exc:
        return False, f"unmeasured ({exc})"
    from ..state.cycles import cycles_dir

    names = []
    directory = cycles_dir(project)
    if directory.is_dir():
        names = sorted(entry.name for entry in directory.iterdir())
    for entry in entries_here:
        front = entry.frontmatter
        if str(front.get("flag", "")) != key or str(front.get("flag_change", "")):
            continue
        if not decisions.story_done(project, str(entry.id)):
            descoped = False
            for name in names:
                blocking = story_unit.unit_decisions(root, name, str(entry.id))["blocking"]
                if blocking is not None and blocking.get("status") == "rejected":
                    descoped = True
                    break
            if not descoped:
                return False, f"story {entry.id} not delivered"
    return True, ""


def _root_of(project):
    from ..state.store import root_of

    return root_of(project)


def _unreadable() -> tuple:
    """The errors a flags reading answers (5.1): git's, the file system's,
    the store's record classes and TOML's — and the configuration's own
    reading error, which is the 3.5 row's invalid configuration. Everything
    else is a defect and surfaces."""
    from ..config import ConfigError
    from ..state.artifacts import ArtifactError
    from ..state.gitrun import GitError
    from tomllib import TOMLDecodeError

    return (GitError, OSError, ArtifactError, TOMLDecodeError, ConfigError)


def _store_corrupt() -> tuple:
    from ..state.store import StoreCorrupt

    return (StoreCorrupt,)


#: The entry modes the checkout's scan lists (``git ls-files -s``): the
#: regular file's two and a symbolic link's ``120000``, whose unreadable
#: link is answered cannot measure as on the base; a gitlink's ``160000``
#: is left out. The second table of its kind beside
#: :data:`scanner._REGULAR_MODES` and :data:`scanner.TEXT_MODES` — named
#: in the round's return for the owner of flags/scanner.py to unite.
_ENTRY_TEXT_MODES = ("100644", "100755", "120000")


def _gatelib_tracked(tree, config, wanted: str) -> list[str]:
    """The checkout's tracked entries of one class whose object is text,
    de-duplicated and sorted (finding co-final-product-73-C1-2, ruling
    (W2), confined by co-final-product-238-C1-1 to this listing, the one
    :func:`_files_of_class` serves without a rev; every other listing
    keeps :func:`gatelib.tracked_of_class`): a submodule that is not
    checked out — a gitlink, mode ``160000`` — is no file of the project,
    its files are another repository's, and it is not scanned, so a story
    of such a project is judged instead of answered cannot measure. A
    symbolic link is listed as on the base and answered cannot measure
    when it cannot be read; so is a regular file."""
    from pathlib import Path

    from .. import project as project_mod
    from ..state import gitrun

    root = Path(tree)
    names: list[str] = []
    for row in gitrun.git(tree, "ls-files", "-s", "-z").split("\0"):
        if not row:
            continue
        meta, separator, name = row.partition("\t")
        if not separator or meta.split(" ", 1)[0] not in _ENTRY_TEXT_MODES:
            continue
        names.append(name)
    return [
        name for name in sorted(set(names))
        if project_mod.path_class(root / name, root=root, config=config) == wanted
    ]


def _files_of_class(tree, config, class_name: str, rev: str) -> list[str]:
    """The files of one class the scan reads: with ``rev`` the commit's,
    classed as :func:`tracked_of_class` classes a path (finding
    WR-flags-plan-F1-1 — a file staged but absent at the head, or held by
    the head and untracked in the checkout, otherwise leaves the counts and
    the inherited records short); without ``rev`` the checkout's tracked
    entries whose object is text, the regular files and the symbolic links
    among them and a gitlink no file of the project (finding
    co-final-product-73-C1-2, ruling (W2) with the confinement of
    co-final-product-238-C1-1)."""
    if not rev:
        return _gatelib_tracked(tree, config, class_name)
    from pathlib import Path

    from ..project import path_class

    root = Path(tree)
    return [
        name for name in SC.files_at(tree, rev)
        if path_class(root / name, root=root, config=config) == class_name
    ]


def _flags_data(config) -> dict:
    """The ``[flags]`` section of a loaded configuration; ``{}`` without."""
    data = getattr(config, "data", None)
    if not isinstance(data, dict):
        return {}
    flags = data.get("flags")
    return flags if isinstance(flags, dict) else {}


# --------------------------------------------------------------------------
# The scans (reads, bypasses, test settings, definition entries)


def _scan(tree, config, which: str, class_name: str, *, added=None, repo="", rev="") -> Found:
    """One pattern scan over the tracked files of one class; ``added`` keeps
    only the matches that span an added line. With ``rev`` the files are
    the commit's, not the checkout's (finding WR-flags-plan-F1-1)."""
    data = _flags_data(config)
    patterns = ST.compiled(data, which, repo)
    problems: list[str] = []
    if not patterns:
        return Found([], problems)
    try:
        files = _files_of_class(tree, config, class_name, rev)
    except _unreadable() as exc:
        return Found([], [f"cannot measure: the {class_name} files cannot be listed ({exc})"])
    keywords = {"added": added} if added is not None else {}
    if rev:
        keywords["rev"] = rev
    found = SC.scan(tree, files, [pattern.pattern for pattern in patterns], **keywords)
    if found.failed:
        problems.append(f"cannot measure: {found.failed}")
    for path in found.stopped:
        problems.append(f"cannot measure: the scan of {path} was stopped")
    for path in found.unreadable:
        problems.append(f"cannot measure: {path} cannot be read")
    items = [
        Item(match.path, match.line, match.groups.get("key") or "", match.groups.get("default"))
        for match in found.matches
        if added is None or match.added
    ]
    return Found(items, problems)


def reads(tree, config, *, added=None, repo="", rev="") -> Found:
    """The reads of the read patterns in the ``source`` files: an item a
    match, its key the named group ``key`` ("" unkeyed) and its fallback the
    group ``default``'s text, ``None`` with none."""
    return _scan(tree, config, "read_patterns", "source", added=added, repo=repo, rev=rev)


def bypasses(tree, config, *, added=None, repo="", rev="") -> Found:
    """The bypass matches outside ``flags.interface`` in the ``source``
    files; a marked line is excused by the gate, which lists it."""
    found = _scan(tree, config, "bypass_patterns", "source", added=added, repo=repo, rev=rev)
    interface = ST.value(_flags_data(config), "interface", repo) or ()
    kept = [item for item in found.items if not _under_interface(item.path, interface)]
    return Found(kept, found.problems)


def _under_interface(path: str, interface) -> bool:
    from ..globs import glob_regex

    for glob in interface:
        try:
            if glob_regex(str(glob)).fullmatch(path) is not None:
                return True
        except re.error:  # a glob that is no pattern: the literal spelling
            if str(glob) == path:
                return True
    return False


def settings(tree, config, *, added=None, repo="", rev="") -> Found:
    """The test settings: the matches of the test patterns in the ``tests``
    files. With ``added``, only the matches on the lines the diff adds."""
    return _scan(tree, config, "test_patterns", "tests", added=added, repo=repo, rev=rev)


def entries(tree, config, repo="") -> Entries:
    """The definition entries at a tree (D6): a match of a definition
    pattern (its group ``key`` the flag, its group ``value`` the served
    value, ``None`` with none), or, with no pattern, the whole of each
    definitions file keyed by its stem. ``outside`` lists the
    ``path:line`` of lines no entry covers."""
    data = _flags_data(config)
    globs = ST.value(data, "definitions", repo) or ()
    patterns = ST.compiled(data, "definition_patterns", repo)
    problems: list[str] = []
    try:
        files = [
            path
            for path in _all_tracked(tree)
            if _under_any(path, globs)
        ]
    except _unreadable() as exc:
        return Entries({}, [], [f"cannot measure: the definitions files cannot be listed ({exc})"])
    by_key: dict[str, list[Entry]] = collections.OrderedDict()
    outside: list[str] = []
    if not patterns:
        for path in files:
            key = _stem_of(path)
            by_key.setdefault(key, []).append(Entry(path, 1, key, None))
        return Entries(by_key, [], problems)
    if not files:
        return Entries({}, [], problems)
    found = SC.scan(tree, files, [pattern.pattern for pattern in patterns])
    if found.failed:
        problems.append(f"cannot measure: {found.failed}")
    for path in found.stopped:
        problems.append(f"cannot measure: the scan of {path} was stopped")
    for path in found.unreadable:
        problems.append(f"cannot measure: {path} cannot be read")
    by_file: dict[str, list[int]] = collections.defaultdict(list)
    for match in found.matches:
        key = match.groups.get("key") or ""
        entry = Entry(match.path, match.line, key, match.groups.get("value"))
        by_key.setdefault(key, []).append(entry)
        by_file[match.path].append(match.line)
    # An entry covers its own line through the line before the file's next
    # entry; the file's last entry covers its own line alone. Every other
    # line of a definitions file is outside every entry.
    for path in files:
        lines_here = sorted(set(by_file.get(path, ())))
        covered: set[int] = set()
        for index, start in enumerate(lines_here):
            end = lines_here[index + 1] - 1 if index + 1 < len(lines_here) else start
            covered.update(range(start, end + 1))
        if not lines_here:
            covered = set()
        outside.extend(f"{path}:{line}" for line in _file_lines(tree, path) if line not in covered)
    return Entries(by_key, sorted(outside), problems)


def _stem_of(path: str) -> str:
    name = path.rsplit("/", 1)[-1]
    return name.rsplit(".", 1)[0]


def _under_any(path: str, globs) -> bool:
    return _under_interface(path, globs)


def _file_lines(tree, path: str) -> list[int]:
    try:
        count = len((tree / path).read_text(encoding="utf-8", errors="replace").splitlines())
    except OSError:
        return []
    return list(range(1, count + 1))


def _all_tracked(tree) -> list[str]:
    from ..state import gitrun

    return sorted({one for one in gitrun.git(tree, "ls-files", "-z").split("\0") if one})


def added_lines(tree, base: str, head: str, files=None) -> dict:
    """The added lines of the diff, per file (the scanner's one home)."""
    return SC.added_lines(tree, base, head, files)


def marked_lines(repo, base: str, head: str, config) -> list[str]:
    """The marked lines of the diff (D5): the added lines of a ``source``
    file that carry ``MARKER`` and text after it, or whose line before
    does. The added lines are the scanner's (:func:`scanner.added_lines`):
    the file names from one ``--name-status`` pass — never from a patch
    header, which git quotes (finding ORCH-880) — and each file's patch
    from a call of its own with its paths literal and no textconv, every
    hunk's own lines counted, a blank context line among them. A line's
    own text and the line before it are the head blob's, read by ``git
    cat-file``: the line before an added line is the new side's line
    above, whether the diff prints it as context or not, so no setting of
    the person's that reshapes a patch's context (``diff.suppressBlankEmpty``,
    ``GIT_DIFF_OPTS``, a prefix setting) moves a mark. Only an entry whose
    kind at the head is a blob is read (finding co-final-product-73-C1-1),
    the kinds read through the scanner's :func:`scanner.entries_at` and
    its :data:`scanner.TEXT_MODES`, the
    one home of the ``ls-tree`` parse (finding co-final-product-73-C2-1):
    a gitlink (mode ``160000``, a submodule not checked out) has no text
    lines and carries no mark — its one added line, ``Subproject commit
    <sha>``, never carries the marker, which is what the whole-diff reader
    the base answered from saw — and ``cat-file blob`` on it would fault.
    ``GitError`` leaves."""
    from ..state import gitrun

    kinds: dict[str, bytes] | None = None
    out: list[str] = []
    for path, numbers in SC.added_lines(repo, base, head).items():
        if not numbers or not _is_source(repo, path, config):
            continue
        if kinds is None:
            kinds = SC.entries_at(repo, head)
        if kinds.get(path, b"") not in SC.TEXT_MODES:
            continue  # a gitlink has no text lines and carries no mark
        lines = _blob_lines(gitrun.git_bytes(repo, "cat-file", "blob", f"{head}:{path}"))
        for number in sorted(numbers):
            if _after_marker(_blob_line(lines, number)) or _after_marker(
                _blob_line(lines, number - 1)
            ):
                out.append(f"{path}:{number}")
    return out


def _blob_lines(raw: bytes) -> list[str]:
    """The lines of one blob, split on the newline alone — the split a
    patch's bytes take, so a carriage return stays in its line."""
    return raw.decode("utf-8", "surrogateescape").split("\n")


def _blob_line(lines: list[str], number: int) -> str:
    """Line ``number``, from 1; ``""`` when the blob has no such line —
    line 0 is the line above a file's first line."""
    return lines[number - 1] if 0 < number <= len(lines) else ""


def _marked_from_diff(raw: bytes, repo, config) -> list[str]:
    """D5's grammar over one diff's bytes: the one home the differential
    (``scan::marked_differential``) feeds synthetic diffs to."""
    out: list[str] = []
    current_file = ""
    number = 0
    previous = ""
    in_hunk = False
    lines = raw.split(b"\n")
    if lines and lines[-1] == b"":
        lines = lines[:-1]
    for line in lines:
        text = line.decode("utf-8", "surrogateescape")
        if text.startswith("+++ b/"):
            current_file = text[6:]
            in_hunk = False
            continue
        if text.startswith("--- ") or text.startswith("diff --git") or text.startswith("index "):
            in_hunk = False
            continue
        if text.startswith("@@"):
            match = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)", text)
            if match is None:
                from ..state import gitrun

                raise gitrun.GitError(f"hunk line outside the grammar: {text!r}", 0, text)
            number = int(match.group(1))
            in_hunk = True
            previous = ""
            continue
        if not in_hunk or not current_file:
            continue
        if text.startswith("+"):
            body = text[1:]
            if _after_marker(body) or _after_marker(previous):
                if _is_source(repo, current_file, config):
                    out.append(f"{current_file}:{number}")
            previous = body
            number += 1
        elif text.startswith(" "):
            previous = text[1:]
            number += 1
    return out


def _after_marker(text: str) -> bool:
    if MARKER not in text:
        return False
    return bool(text.split(MARKER, 1)[1].strip())


def _is_source(tree, path: str, config) -> bool:
    from .. import project as project_mod

    return project_mod.path_class(tree / path, root=tree, config=config) == "source"


# --------------------------------------------------------------------------
# The review items of F-ITEMS (3.5)


def review_items(project, story: str, *, since: str = "", head: str = "") -> list[str]:
    """The flag items a story's review accounts for (3.5). Not on: ``[]``.
    With ``since``, the key items wait for a range that touches a file of
    class ``source`` or ``tests``, ``not-a-flag`` follows the range, and
    ``flag-system`` is a loop-one item alone. A story file that is gone, a
    head with no recorded base, a git failure or an invalid configuration
    raise :class:`FlagsUnmeasured`."""
    from ..flags import settings as _st

    try:
        data = _flags_data(_config_of(project))
        on = _st.state(data) == "on"
    except _unreadable() as exc:
        raise FlagsUnmeasured(f"the flags configuration cannot be read: {exc}") from exc
    if not on:
        return []
    frontmatter = _frontmatter(project, story)
    key = str(frontmatter.get("flag", ""))
    items: list[str] = []
    range_touches = True
    if since:
        changed = _changed_of_class(project, since, head)
        range_touches = bool(changed["source"] or changed["tests"])
    if key and range_touches:
        if RC.removes(frontmatter):
            items.append(f"flag-removed:{key}")
        else:
            items.append(f"flag-off:{key}")
    if not since and _cites_flag_contract(frontmatter, data):
        items.append("flag-system")
    if head:
        range_base = since or _story_base_or_raise(project, story)
        try:
            marked = marked_lines(_root_of(project), range_base, head, _config_of(project))
        except _unreadable() as exc:
            raise FlagsUnmeasured(f"the diff cannot be read: {exc}") from exc
        if marked:
            items.append("not-a-flag")
    return items


def _story_base_or_raise(project, story: str) -> str:
    """The story's recorded base; a story with none raises
    :class:`FlagsUnmeasured` (3.5's fourth row)."""
    base = _story_base(project, story)
    if not base:
        raise FlagsUnmeasured(f"the story {story} has no recorded base")
    return base


def unit_items(project, story: str, head: str) -> list[str]:
    """The story unit's items: the key-decided items, ``not-a-flag`` from
    the worktree when it can be said. Never raises for a reading the four
    answered classes fault; a defect surfaces."""
    try:
        return review_items(project, story, head=head or "")
    except FlagsUnmeasured:
        pass
    except _unreadable():
        return []
    # the head part raised: the key-decided items alone, with not-a-flag
    # when the worktree says it
    try:
        data = _flags_data(_config_of(project))
        if _state(data) != "on":
            return []
    except _unreadable():
        return []
    items: list[str] = []
    answered = _unreadable() + (FlagsUnmeasured,)
    try:
        frontmatter = _frontmatter(project, story)
        key = str(frontmatter.get("flag", ""))
        if key:
            if RC.removes(frontmatter):
                items.append(f"flag-removed:{key}")
            else:
                items.append(f"flag-off:{key}")
        if _cites_flag_contract(frontmatter, data):
            items.append("flag-system")
    except answered:
        # the story file gone is one of the answered classes: the unit's
        # reader answers the key-decided items alone, here none (3.5)
        return items
    try:
        head_now = _head_of(project, story)
        if head_now:
            base = _story_base(project, story)
            if base and marked_lines(_root_of(project), base, head_now, _config_of(project)):
                items.append("not-a-flag")
    except FlagsUnmeasured:
        pass
    except _unreadable():
        pass
    return items


def _state(data) -> str:
    return ST.state(data)


def _config_of(project):
    from ..config import load

    return load(_root_of(project) / ".factory" / "factory.toml")


def _cites_flag_contract(frontmatter: dict, data: dict) -> bool:
    """Whether the story cites a contract of ``flags.contracts`` (3.5): the
    configured table maps the configuration's contract names to the
    well-formed ids, and the story's ``contracts`` frontmatter names the
    ids. Read by ``ST.value``, as every flags key is."""
    contracts = ST.value(data, "contracts") or ()
    if isinstance(contracts, dict):
        configured = {str(one) for one in contracts.values()}
    else:
        configured = {str(one) for one in contracts}
    named = {str(one) for one in (frontmatter.get("contracts") or ())}
    return bool(named & configured)


def _story_base(project, story: str) -> str:
    """The base the story's closure record delivered against (the one home
    is ``cycles.closure_find``)."""
    from ..state.cycles import closure_find

    record = closure_find(project, "story", story) or {}
    return str((record.get("delivery") or {}).get("base", "") or "")


def _head_of(project, story: str) -> str:
    from ..state import worktrees

    root = _root_of(project)
    tree = worktrees.story_path(root, story)
    if (tree / ".git").exists():
        from ..state import gitrun

        return gitrun.git(tree, "rev-parse", "HEAD")
    return ""


def _changed_of_class(project, since: str, head: str) -> dict:
    from .. import project as project_mod
    from ..state.verdicts import changed_files

    root = _root_of(project)
    names = changed_files(root, since, head)
    if names is None:
        raise FlagsUnmeasured(f"the files changed since {since[:12]} cannot be listed")
    out = {"source": [], "tests": []}
    for path in names:
        try:
            kind = project_mod.path_class(root / path, root=root, config=_config_of(project))
        except _unreadable() as exc:
            raise FlagsUnmeasured(f"the class of {path} cannot be read: {exc}") from exc
        if kind in out:
            out[kind].append(path)
    return out


# --------------------------------------------------------------------------
# F-KEY (3.6): the key variables in commands' environments


def key_variables(config) -> frozenset[str]:
    """The variables ``flags.key_env`` names while flags are on; never
    raises."""
    try:
        data = _flags_data(config)
        if ST.state(data) != "on":
            return frozenset()
        named = ST.value(data, "key_env") or ()
        return frozenset(str(one) for one in named)
    except _unreadable():
        return frozenset()


def scrub_env(env: dict, config) -> None:
    """While on, each key variable removed from ``env`` and the override
    variable, when named, set to ``{}`` (F-KEY). Mutates ``env``."""
    try:
        data = _flags_data(config)
        if ST.state(data) != "on":
            return
    except _unreadable():
        return
    for name in key_variables(config):
        env.pop(name, None)
    override = str(ST.value(data, "override_env") or "")
    if override:
        env[override] = "{}"


def product_env(project, config, subject: str, tree) -> tuple[dict, str]:
    """The override for ``vsdd env start`` (D8) and the product log's line
    (# vsdd flags: on <keys or none>; left <key (why), ...>). ``({}, "")``
    unless on. Never raises: a flag record that does not parse, or a story
    file that is gone, leaves every flag off and the line says why (5.1,
    ``env::unmeasured``)."""
    try:
        data = _flags_data(config)
        if ST.state(data) != "on":
            return {}, ""
    except _unreadable() as exc:
        return {}, f"# vsdd flags: on none; left all ({exc})"

    def _on() -> tuple[dict, str]:
        override_name = str(ST.value(data, "override_env") or "")
        subject_story = False
        frontmatter: dict = {}
        try:
            frontmatter = _frontmatter(project, subject)
            subject_story = bool(frontmatter.get("flag")) and not RC.removes(frontmatter)
        except (FlagsUnmeasured, *_unreadable()):
            subject_story = False
        override: dict[str, bool] = {}
        left: list[str] = []
        keys: list[str] = []
        if subject_story:
            key = str(frontmatter.get("flag", ""))
            override[key] = True
            keys = [key]
        else:
            all_records = records(project)
            for key in sorted(all_records):
                done, why = finished(project, key, tree, config)
                if done:
                    override[key] = True
                    keys.append(key)
                else:
                    left.append(f"{key} ({why})")
        line = "# vsdd flags: on " + (" ".join(keys) if keys else "none")
        if left:
            line += "; left " + ", ".join(left)
        if override_name:
            return {override_name: json.dumps(override, sort_keys=True)}, line
        return {}, line

    try:
        return _on()
    except (FlagsUnmeasured, *_store_corrupt()) as exc:
        return {}, f"# vsdd flags: on none; left all ({exc})"


# --------------------------------------------------------------------------
# The gate (3.1 to 3.4)


def _cap(names) -> list[str]:
    """A name list at the evidence's limits: at most ``LIST_MAX`` names of
    ``NAME_MAX`` characters, the total beside them."""
    kept = sorted(names)[:LIST_MAX]
    return [one[:NAME_MAX] for one in kept]


class Gate:
    """The flags side of one story gate measurement. Built by
    :meth:`open`; ``red``, ``refreeze``, ``static``, ``suite`` and ``stamp``
    are the five calls the gate bodies make (plan 3.1)."""

    def __init__(self, root, spec: dict, *, since: str, suite, command, base_cases,
                 base_tree, judge=None, job_key: str = ""):
        self.root = root
        self.spec = spec
        self.since = since
        self.judge = judge
        self._baseline_record = None
        self._suite_run = suite
        self._command = command
        self._base_cases = base_cases
        self._base_tree = base_tree
        self.job_key = job_key
        self.counted: list = []
        self.failures: list[str] = []
        self.suite_ran = False
        self._green = False
        self.tree = spec["worktree"]
        self.config = spec["config"]
        self.scope = story_scope(root, spec["story"], spec["config"])
        self._added: dict | None = None
        self._on_suite: dict[str, int] = {}
        self._plain_cases: dict = {}
        self._settings_stamp = ""
        self._head_states: dict | None = None
        self._override: dict = {}
        if self.scope is not None:
            self._settings_stamp = settings_stamp(spec, self.scope)

    @classmethod
    def open(cls, root, spec: dict, *, since: str, suite, command, base_cases, base_tree,
             judge=None, job_key: str = "") -> "Gate | None":
        """The gate of one measurement, or ``None`` while flags are not on
        (D1: such a project runs the base's code). A story that names no
        flag still gets its gate when the flags are on; its empty scope
        holds only the every-story clauses. A fault that is not a reading
        of the flags configuration is no silent off: it leaves, so the gate
        body's handler makes the gate fail out loud with the line."""
        built = cls(root, spec, since=since, suite=suite, command=command,
                    base_cases=base_cases, base_tree=base_tree, judge=judge, job_key=job_key)
        if built.scope is None:
            return None
        return built

    # -- shared readings ----------------------------------------------

    def added(self) -> dict:
        """The diff's added lines, read once."""
        if self._added is None:
            self._added = SC.added_lines(self.tree, self.spec["base"], self.spec["head"])
        return self._added

    def frontmatter(self) -> dict:
        return _frontmatter(self.root, self.spec["story"])

    def _settings_items(self) -> Found:
        return settings(self.tree, self.config, added=self.added())

    def _reads_items(self, *, whole_tree: bool = False) -> Found:
        if whole_tree:
            return reads(self.tree, self.config)
        return reads(self.tree, self.config, added=self.added())

    def _bypass_items(self) -> Found:
        return bypasses(self.tree, self.config, added=self.added())

    def _records(self) -> dict:
        return records(self.root)

    def _fail_line(self, row: str, text: str) -> str:
        return f"{row}: {text}"

    def _criteria_texts(self) -> dict[str, str]:
        """The story's criteria texts (D4), read through the public loader,
        as ``_frontmatter`` reads the frontmatter (WR-flags-story-18)."""
        from ..state.artifacts import load_artifact
        from ..state.store import root_of

        try:
            artifact = load_artifact(root_of(self.root), self.spec["story"])
        except _unreadable():
            return {}
        return criteria_texts(artifact.body)

    # -- F-STATES at red (and the re-freeze's share) --------------------

    def red(self, head_cases, base_ids, counted, frozen, tests_files):
        """F-STATES at the red gate: ``None`` when the measurement goes on
        (with :attr:`counted` and :attr:`failures` set), else the whole
        ``(record, metrics, failures)`` of a withdrawal."""
        self.counted = list(counted)
        self.failures = []
        if not self.scope.key:
            return None
        self.observe_head(dict(head_cases or {}), set(base_ids or ()))
        from ..state.gate_evidence import evidence

        earlier = evidence(self.root, "red", self.spec["story"])
        if self.scope.change == "withdraw":
            return self._withdraw(earlier, head_cases, frozen)
        frontmatter = self.frontmatter()
        k = self.scope.k
        if not k:
            self.failures.append(
                self._fail_line("F-STATES", f"the flag {self.scope.key} has no encoded form")
            )
            return None
        new_ids = {case.identity: (case, file) for case, file in counted}
        states: dict[str, list[str]] = {"on": [], "off": [], "default": []}
        for identity, (case, file) in new_ids.items():
            found = tokens(identity, k)
            for state in found.states:
                states[state].append(identity)
        behind = self.scope.change == ""
        # s1: a state with no new test — a story behind a flag only; an
        # enable or removal story is refused by its own clauses below
        if behind:
            for state in ("on", "off", "default"):
                if not states[state]:
                    self.failures.append(
                        self._fail_line("F-STATES", f"no new test in the state {state}")
                    )
        # the off/default and moved tests must pass (s2), are evidence of no
        # criterion (s4), and none of them counts towards the share (D2);
        # tests that have come back are in no share either (WR-flags-story-6)
        back_own = {tokens(other, k).own for other in (base_ids or ()) if tokens(other, k).moved}
        keep: list = []
        texts = self._criteria_texts()
        for case, file in counted:
            found = tokens(case.identity, k)
            if found.moved:
                if behind and not case.passed:
                    self.failures.append(
                        self._fail_line("F-STATES",
                                        f"the moved test {case.identity} does not pass")
                    )
                # s5: the base report holds its own name, plain or moved
                if self.scope.change in ("", "enable") and base_ids is not None:
                    own_plain = found.own in base_ids
                    own_moved = any(tokens(other, k).own == found.own and tokens(other, k).moved
                                    for other in base_ids)
                    if not (own_plain or own_moved):
                        self.failures.append(
                            self._fail_line(
                                "F-STATES",
                                f"the moved test {case.identity} is no test of the base",
                            )
                        )
                continue
            if found.states and found.states != ("on",):
                if behind and not case.passed:
                    self.failures.append(
                        self._fail_line(
                            "F-STATES",
                            f"the test {case.identity} does not pass in the state "
                            f"{found.states[-1]}",
                        )
                    )
                twin = _case_twin(case, True)
                keep.append((twin, file))
                continue
            if not found.states and case.identity in back_own:
                continue  # a test that has come back: no share, tests or criteria
            keep.append((case, file))
        # s4: an off or default test naming no criterion, or one whose text
        # lacks `flag off`
        if behind:
            for identity in list(states["off"]) + list(states["default"]):
                case = new_ids.get(identity, (None, None))[0]
                if case is None:
                    continue
                found = tokens(identity, k)
                if found.moved:
                    continue
                names = named_criteria(identity, k)
                if not names:
                    self.failures.append(
                        self._fail_line("F-STATES", f"the test {identity} names no criterion")
                    )
                    continue
                for name in names:
                    text = texts.get(name, "")
                    if not names_flag_off(text):
                        self.failures.append(
                            self._fail_line(
                                "F-STATES",
                                f"the criterion {name} of {identity} does not say the behaviour "
                                "with the flag off",
                            )
                        )
        if self.scope.change in ("", "enable"):
            self._missing(head_cases, base_ids, k)
            # s7's precondition (WR-flags-story-10): the empty test_patterns
            # is refused out loud here, not only at green
            self.failures.extend(self._required_keys(keys=("test_patterns",)))
            self._settings_clauses()
            self.failures.extend(self._pending_move_lines())
        if self.scope.change == "remove":
            self._removal_refusals(frontmatter, head_cases)
        self.counted = keep
        return None

    def _withdraw(self, earlier, head_cases, frozen):
        """s10: a withdrawal asks for no red test, applies no share and maps
        no test to a criterion; it refuses a moved test of the base report
        whose own name the head lacks. The record carries the frozen set it
        was handed and the evidence, so the gate's stored record is whole."""
        failures: list[str] = []
        if head_cases:
            k = self.scope.k
            for identity in head_cases:
                found = tokens(identity, k)
                if found.moved and found.own not in head_cases:
                    failures.append(
                        self._fail_line(
                            "F-STATES",
                            f"the moved test {identity} of the base report has not come back",
                        )
                    )
        record = {
            "gate": "red",
            "subject": self.spec["story"],
            "sha": self.spec["head"],
            "passed": not failures,
            # WR-flags-story-C1-2: the withdrawal's patch, so the record is
            # found by patch id after an amend or rebase of the story.
            "patch_id": self._patch_id(),
            "withdraw": True,
            "frozen": list(frozen or ()),
            "tests": [],
            "criteria": {},
        }
        metrics = self._withdraw_metrics()
        self.stamp(record, metrics, earlier=earlier)
        return record, metrics, failures

    def _withdraw_metrics(self) -> dict:
        return {"new": 0, "red": 0, "exempt": 0, "base_tests": 0, "no_file": 0,
                "seconds": 0.0}

    def _patch_id(self) -> str:
        """The patch id of the story's diff at this head (the one home is
        ``gate_evidence.patch_id``); a story with no diff is ``""``."""
        from ..state.gate_evidence import patch_id

        return patch_id(self.tree, self.spec["base"], self.spec["head"])

    def _missing(self, head_cases, base_ids, k):
        """s6: a base test with no token that the head lacks must be in the
        head report as a moved test."""
        if not base_ids or head_cases is None:
            return
        for identity in base_ids:
            found = tokens(identity, k)
            if found.states or found.moved:
                continue
            if identity in head_cases:
                continue
            moved_back = any(
                tokens(other, k).moved and tokens(other, k).own == identity
                for other in head_cases
            )
            if not moved_back:
                self.failures.append(
                    self._fail_line(
                        "F-STATES",
                        f"the test {identity} is missing, and the head report holds no moved "
                        "test for it",
                    )
                )

    def _settings_clauses(self):
        """s7: an added ``tests`` line setting a key that has no record."""
        try:
            found = self._settings_items()
        except _unreadable() as exc:
            self.failures.append(
                self._fail_line("F-STATES", f"cannot measure: the test settings ({exc})")
            )
            return
        all_records = self._records()
        for item in found.items:
            if item.key and item.key not in all_records:
                self.failures.append(
                    self._fail_line(
                        "F-STATES",
                        f"{item.path}:{item.line} sets the key {item.key}, which has no record",
                    )
                )

    def _pending_move_lines(self) -> list[str]:
        """s8 (D9): a new ``pending`` move is refused while the flag is
        turned on. Answering lines, so the clause runs at the red gate, in
        the re-freeze and at green (D31-11). A catalogue that cannot be
        read raises: the clause is not excused by a measure it cannot say."""
        if not turned_on(self.root, self.scope.key):
            return []
        k = self.scope.k
        return [
            self._fail_line(
                "F-STATES",
                f"{path}:{line} moves a test to pending while {self.scope.key} "
                "is turned on",
            )
            for path, lines in sorted(self.added().items())
            for line in sorted(lines)
            if _moved_re(k).search(_line_at(self.tree, path, line))
        ]

    def _removal_refusals(self, frontmatter, head_cases):
        """s9: a ``pending`` test of the flag in the base report, for a
        story that removes it. The callers scope it: red and the re-freeze
        call it for a story whose ``flag_change`` is ``remove`` alone
        (WR-flags-story-5, the clauses are scoped to their change)."""
        k = self.scope.k
        if head_cases:
            for identity in head_cases:
                found = tokens(identity, k)
                if found.moved == "pending":
                    self.failures.append(
                        self._fail_line(
                            "F-STATES",
                            f"the base report holds the pending test {identity}",
                        )
                    )

    # -- the re-freeze ---------------------------------------------------

    def refreeze(self, earlier, head_cases, base_ids, counted, frozen, tests_files):
        """F-STATES at the re-freeze: the withdrawal's early answer, the
        counted filtered as at red; :attr:`counted` and :attr:`failures`
        set."""
        self.counted = list(counted)
        self.failures = []
        if not self.scope.key:
            return None
        if self.scope.change == "withdraw":
            return self._withdraw(earlier, head_cases, frozen)
        if head_cases is None:
            return None
        self.suite_ran = True
        self.observe_head(dict(head_cases or {}), set(base_ids or ()))
        k = self.scope.k
        if not k:
            self.failures.append(
                self._fail_line("F-STATES", f"the flag {self.scope.key} has no encoded form")
            )
            return None
        behind = self.scope.change == ""
        back_own = {tokens(other, k).own for other in (base_ids or ()) if tokens(other, k).moved}
        keep: list = []
        for case, file in counted:
            found = tokens(case.identity, k)
            if found.moved:
                if behind and not case.passed:
                    self.failures.append(
                        self._fail_line("F-STATES",
                                        f"the moved test {case.identity} does not pass")
                    )
                continue
            if found.states and found.states != ("on",):
                if behind and not case.passed:
                    self.failures.append(
                        self._fail_line(
                            "F-STATES",
                            f"the test {case.identity} does not pass in the state "
                            f"{found.states[-1]}",
                        )
                    )
                keep.append((_case_twin(case, True), file))
                continue
            if not found.states and case.identity in back_own:
                continue  # a test that has come back: no share, tests or criteria
            keep.append((case, file))
        frontmatter = self.frontmatter()
        if self.scope.change in ("", "enable"):
            # s7's precondition (WR-flags-story-10): the empty test_patterns
            # is refused out loud here, not only at green
            self.failures.extend(self._required_keys(keys=("test_patterns",)))
            self._settings_clauses()
            self.failures.extend(self._pending_move_lines())
        if self.scope.change == "remove":
            self._removal_refusals(frontmatter, head_cases)
        self.counted = keep
        return None

    # -- green: the static clauses, then F-ON -----------------------------

    def _required_keys(self, keys=None) -> list[str]:
        """5.1's required-key row (WR-flags-story-10): a key of the approved
        table that F-CHOICE requires, standing empty, is named by the row
        that would read its measurements through it — the row fails, it
        never passes by default. ``keys`` narrows the rows to the keys of
        one gate: the red gate and the re-freeze read ``test_patterns``
        through F-STATES s7, so the empty key is refused there too and not
        only at green (WR-flags-story-10)."""
        lines: list[str] = []
        data = _flags_data(self.config)
        repo = self.scope.repo
        for key, row in (
            ("read_patterns", "F-REGISTERED"),
            ("bypass_patterns", "F-INTERFACE"),
            ("interface", "F-INTERFACE"),
            ("test_patterns", "F-STATES"),
            ("definitions", "F-DEFINITION"),
        ):
            if keys is not None and key not in keys:
                continue
            value = ST.value(data, key, repo)
            if not value:
                lines.append(f"{row}: cannot measure: flags.{key} is empty")
        return lines

    def static(self) -> list[str]:
        """The green gate's static flags clauses: F-REGISTERED, F-INTERFACE,
        F-USED, F-DEFINITION, F-DEFAULT and F-KEY's added lines — the
        every-story clauses, a flagless story's among them (WR-flags-story-1)
        — and, for a story that removes a flag, the whole tree at the head.
        F-STATES' pending-move clause (s8) runs here too, at green."""
        lines: list[str] = []
        unmeasured: list[str] = []
        added_reads: list = []
        lines.extend(self._required_keys())
        try:
            all_records = self._records()
            added = self.added()
            added_places = _added_keys(added)
            read_items = self._reads_items()
            for problem in read_items.problems:
                lines.append(f"F-REGISTERED: {problem}")
            added_reads = [
                item for item in read_items.items
                if f"{item.path}:{item.line}" in added_places
            ]
            for item in added_reads:
                record = all_records.get(item.key) if item.key else None
                if item.key and record is None:
                    lines.append(
                        f"F-REGISTERED: {item.path}:{item.line} reads {item.key}, "
                        "which has no record"
                    )
                elif item.key and str(record.get("status", "")) in ("dropped",):
                    lines.append(
                        f"F-REGISTERED: {item.path}:{item.line} reads {item.key}, "
                        "whose record is dropped"
                    )
                elif item.key and RC.removed(self.root, item.key):
                    lines.append(
                        f"F-REGISTERED: {item.path}:{item.line} reads {item.key}, "
                        "which is removed"
                    )
            for item in added_reads:
                if not item.key:
                    lines.append(
                        f"F-REGISTERED: {item.path}:{item.line} reads no key (an unkeyed read)"
                    )
            head_entries = entries(self.tree, self.config)
            lines.extend(self._interface_clause(added))
            lines.extend(self._used_clause(all_records, head_entries, read_items, added_places))
            lines.extend(self._definition_clause(all_records, head_entries, unmeasured))
            lines.extend(self._default_clause(read_items, all_records, added_reads, unmeasured))
            lines.extend(self._key_clause(unmeasured))
            if self.scope.key and self.scope.change in ("", "enable"):
                lines.extend(self._pending_move_lines())
            frontmatter = self.frontmatter()
            if RC.removes(frontmatter):
                lines.extend(self._removal_static())
        except FlagsUnmeasured as exc:
            lines.append(f"cannot measure: {exc}")
        self.observe_reads(len(added_reads),
                           sum(1 for one in added_reads if not one.key),
                           sum(1 for one in added_reads if one.fallback is None))
        self.observe_unmeasured(unmeasured)
        return [one for one in lines if one]

    def _interface_clause(self, added) -> list[str]:
        lines: list[str] = []
        found = self._bypass_items()
        for problem in found.problems:
            lines.append(f"F-INTERFACE: {problem}")
        marked = set(
            marked_lines(self.tree, self.spec["base"], self.spec["head"], self.config)
        )
        self.not_a_flag = [
            one for one in marked
        ]
        for item in found.items:
            place = f"{item.path}:{item.line}"
            if place not in _added_keys(added):
                continue
            if place in marked:
                continue  # i1 (D5): the marker excuses the bypass match
            lines.append(
                f"F-INTERFACE: {place} reaches around the interface"
            )
        return lines

    def _used_clause(self, all_records, head_entries, read_items, added_places) -> list[str]:
        """u1 and u2 for the story a record names as the flag's owner:
        an added line reads the flag, and a definition entry at the head
        has its key. The clause stands down for a withdrawal
        (``flag_change: withdraw``): the withdrawal's duty is to delete
        every read of the key and the entry with it, so a finished
        withdrawal is refused the very silence its diligence earned
        (WR-flags-duties-b-F2-3)."""
        key = self.scope.key
        record = all_records.get(key)
        if not self.scope.owner or record is None:
            return []
        if self.scope.change == "withdraw":
            return []
        lines: list[str] = []
        added_reads = [
            item for item in read_items.items
            if f"{item.path}:{item.line}" in added_places
        ]
        if not any(item.key == key for item in added_reads):
            lines.append(f"F-USED: no added line reads {key}")
        if not head_entries.by_key.get(key):
            lines.append(f"F-USED: no definition entry at the head has {key}")
        return lines

    def _definition_clause(self, all_records, head_entries, unmeasured) -> list[str]:
        lines: list[str] = []
        key = self.scope.key
        for problem in head_entries.problems:
            lines.append(f"F-DEFINITION: {problem}")
        added_paths = sorted(self.added())
        base_tree_cm = self._base_tree
        base_entries = None
        definitions_files = _definitions_files(self.tree, self.config)
        if base_tree_cm is not None and any(path in definitions_files for path in added_paths):
            # D6 (WR-flags-story-14): the tree is named for the gate's job
            # key, so two gates of one head do not share one base checkout.
            with base_tree_cm(f"flagdefs-{self.job_key or self._job_key()}") as base_worktree:
                base_entries = entries(base_worktree, self.config)
        head_by_key = head_entries.by_key
        base_by_key = (base_entries.by_key if base_entries is not None else head_by_key)
        owner = self.scope.owner
        change = self.scope.change
        for key_o in sorted(set(head_by_key) | set(base_by_key)):
            record = all_records.get(key_o)
            if record is None:
                lines.append(
                    f"F-DEFINITION: the entry of {key_o} has no record"
                )
                continue
            head_list = head_by_key.get(key_o, [])
            base_list = base_by_key.get(key_o, [])
            # WR-flags-story-19: an entry that only shifted its line is
            # unchanged; the file, the key and the served value decide.
            head_shapes = [(one.path, one.value) for one in head_list]
            base_shapes = [(one.path, one.value) for one in base_list]
            if head_shapes != base_shapes:
                named = key_o == key
                if not named and not owner:
                    lines.append(
                        f"F-DEFINITION: the entry of {key_o} changed, and the story neither "
                        "owns it nor names it"
                    )
            if owner and change == "" and record is not None:
                default = record.get("default")
                for entry in head_list:
                    if entry.value is None and default is not None:
                        unmeasured.append(f"definition value not measured: {key_o}")
                    elif entry.value is not None and default is not None:
                        if normal(entry.value) != normal(default):
                            lines.append(
                                f"F-DEFINITION: the entry of {key_o} at {entry.path}:{entry.line} "
                                f"serves {entry.value}, not the default {default}"
                            )
            if change == "enable":
                for entry in head_list:
                    if entry.value is not None and record.get("default") is not None:
                        if normal(entry.value) == normal(record.get("default")):
                            lines.append(
                                f"F-DEFINITION: the entry of {key_o} at {entry.path}:{entry.line} "
                                "still serves the default, and the story turns the flag on"
                            )
        # d2: a change to a definitions file outside every entry, in a
        # story that names no flag
        if base_entries is not None:
            added = self.added()
            outside_head = set(head_entries.outside)
            for path in added_paths:
                if path not in definitions_files:
                    continue
                for line in sorted(added.get(path, ())):
                    if f"{path}:{line}" in outside_head and not self.scope.key:
                        lines.append(
                            f"F-DEFINITION: {path}:{line} changes a definitions file outside "
                            "every entry"
                        )
        lines.extend(self._definitions_check(unmeasured))
        return lines

    def _job_key(self) -> str:
        return RC.encoded_form(self.scope.key) or "flag"

    def _definitions_check(self, unmeasured) -> list[str]:
        command = str(ST.value(_flags_data(self.config), "definitions_check") or "")
        if not command:
            added_paths = sorted(self.added())
            if any(path in _definitions_files(self.tree, self.config) for path in added_paths):
                unmeasured.append("definitions not validated")
            return []
        added_paths = sorted(self.added())
        if not any(path in _definitions_files(self.tree, self.config) for path in added_paths):
            return []
        code = self._command("definitions_check", command)
        if code != 0:
            return ["F-DEFINITION: the definitions check failed "
                    f"(exit {code})"]
        return []

    def _default_clause(self, read_items, all_records, added_reads, unmeasured) -> list[str]:
        lines: list[str] = []
        fallback_unmeasured = 0
        for item in read_items.items:
            if item.fallback is None:
                continue
            record = all_records.get(item.key) if item.key else None
            if record is None:
                continue
            default = record.get("default")
            if default is None:
                lines.append(
                    f"F-DEFAULT: {item.path}:{item.line} serves {item.fallback} as the "
                    f"fallback of {item.key}, whose record has none"
                )
            elif normal(item.fallback) != normal(str(default)):
                lines.append(
                    f"F-DEFAULT: {item.path}:{item.line} serves {item.fallback} as the "
                    f"fallback of {item.key}, whose default is {default}"
                )
        if added_reads and all(one.fallback is None for one in added_reads):
            fallback_unmeasured = len(added_reads)
        if fallback_unmeasured:
            unmeasured.append(f"fallback not measured at {fallback_unmeasured} reads")
        return lines

    def _key_clause(self, unmeasured) -> list[str]:
        lines: list[str] = []
        data = _flags_data(self.config)
        patterns = ST.compiled(data, "key_patterns", self.scope.repo)
        named = ST.value(data, "key_env") or ()
        if not named:
            unmeasured.append("no key variable named")
        elif not patterns:
            unmeasured.append("key shape not measured")
        if not patterns:
            return lines
        added = self.added()
        for path, line_numbers in sorted(added.items()):
            for number in sorted(line_numbers):
                text = _line_at(self.tree, path, number)
                for pattern in patterns:
                    if pattern.search(text):
                        lines.append(f"F-KEY: {path}:{number} names a key variable")
                        break
        return lines

    def _removal_static(self) -> list[str]:
        """d6 to d9, whole tree at the head, for a story that removes the
        flag."""
        lines: list[str] = []
        key = self.scope.key
        k = self.scope.k
        change = self.scope.change
        read_items = reads(self.tree, self.config)
        for item in read_items.items:
            if item.key == key:
                lines.append(f"F-DEFINITION: {item.path}:{item.line} still reads {key}")
        settings_found = settings(self.tree, self.config)
        for item in settings_found.items:
            if item.key == key:
                lines.append(f"F-DEFINITION: {item.path}:{item.line} still sets {key}")
        head_entries = entries(self.tree, self.config)
        for entry in head_entries.by_key.get(key, []):
            lines.append(
                f"F-DEFINITION: the entry of {key} at {entry.path}:{entry.line} is still there"
            )
        from ..gates.gatelib import tracked_of_class

        for path in tracked_of_class(self.tree, self.config, "tests"):
            try:
                text = (self.tree / path).read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for line_number, line in enumerate(text.splitlines(), start=1):
                found = tokens(line, k)
                if found.states and not (change == "remove" and found.states == ("on",)):
                    lines.append(
                        f"F-DEFINITION: {path}:{line_number} still carries the token of {key}"
                    )
        return lines

    # -- F-ON -------------------------------------------------------------

    def suite(self) -> list[str]:
        """F-ON (D7): the suite once more with the override, compared as the
        gate compares the plain run, leaving out every ``off``, ``default``
        and moved test of the flag. The head report on disk — the gate's own
        run wrote it — fills the evidence's state counts, and TAB's report
        goes into ``unmeasured`` when the override is not shown to reach the
        suite."""
        lines: list[str] = []
        if not self.scope.key:
            return lines
        override_name = str(ST.value(_flags_data(self.config), "override_env") or "")
        if not override_name:
            # 5.1, the required-key row: the row reading the key fails
            return ["F-ON: cannot measure: flags.override_env is empty"]
        self.suite_ran = True
        self._override = {override_name: json.dumps({self.scope.key: True})}
        self._observe_head_states()
        cases, code = self._suite_run(dict(self._override))
        self._on_code = code  # the on-run's status, the judge's to read (D7)
        self._plain_cases = cases
        k = self.scope.k
        rest: list[str] = []
        moved_passing: list[str] = []
        for identity, case in cases.items():
            found = tokens(identity, k)
            if found.moved:
                if case.passed:
                    moved_passing.append(identity)
                continue
            if found.states and found.states != ("on",):
                continue
            if case.failed or case.harness_error:
                rest.append(identity)
        keep, flaky, note = self.judge(rest, cases)
        for identity in keep:
            lines.append(
                f"F-ON: {identity} fails with {self.scope.key} on"
                + (" (the base report holds it)" if identity in getattr(self, "_base_ids", set()) else "")
            )
        for identity in moved_passing:
            lines.append(
                f"F-ON: {identity} is moved and passes with {self.scope.key} on: "
                "give it its own name back and re-freeze"
            )
        if self.scope.change == "enable":
            for identity, case in cases.items():
                found = tokens(identity, k)
                if found.moved == "pending":
                    lines.append(
                        f"F-ON: the pending test {identity} is in the report, and the story "
                        f"turns {self.scope.key} on"
                    )
        failed = sum(1 for case in cases.values() if case.failed or case.harness_error)
        if not cases:
            lines.append(f"F-ON: the on-run wrote no JUnit report (exit {code})")
        elif code != 0 and not failed:
            lines.append(f"F-ON: the on-run exited {code} with no failed case")
        self._on_suite = {
            "ran": 1,
            "tests": len(cases),
            "failed": failed,
            "left_out": sum(1 for identity in cases if tokens(identity, k).moved
                            or (tokens(identity, k).states
                                and tokens(identity, k).states != ("on",))),
            "moved_passing": len(moved_passing),
        }
        if note:
            lines.append(note)
        # TAB, F-ON unmeasured: with no default or moved test of the flag
        # failing, the gate cannot say the suite's setup hands the override on
        unmeasured: list[str] = []
        if not moved_passing and not any(
            tokens(identity, k).states and tokens(identity, k).states != ("on",)
            for identity, case in cases.items() if case.failed or case.harness_error
        ):
            unmeasured.append("override not shown to reach the suite")
        self.observe_unmeasured(unmeasured)
        return lines

    def _observe_head_states(self) -> None:
        """The head report on disk, before F-ON's run replaces it: the
        evidence's state counts at green come from it."""
        from ..gates.gatelib import report_relative
        from ..gates.junit import JUnitError, read_report

        counts = {"on": 0, "off": 0, "default": 0}
        rel = report_relative(self.config)
        if not rel:
            self._head_states = counts
            return
        try:
            plain = read_report(self.tree / rel)
        except (JUnitError, *_unreadable()):
            self._head_states = counts
            return
        for identity in plain:
            found = tokens(identity, self.scope.k)
            for state in found.states:
                counts[state] = counts.get(state, 0) + 1
        self._head_states = counts

    # -- the evidence -------------------------------------------------------

    def evidence(self) -> dict:
        """``metrics.flags``, every key on every path (3.4)."""
        key = self.scope.key
        k = RC.encoded_form(key)
        states = dict(self._head_states) if self._head_states is not None \
            else {"on": 0, "off": 0, "default": 0}
        moved: list[str] = []
        back: list[str] = []
        missing: list[str] = []
        if self._head_states is None:
            for case, _file in self.counted:
                found = tokens(case.identity, k)
                for state in found.states:
                    states[state] = states.get(state, 0) + 1
        head_cases = dict(getattr(self, "_last_head_identities", {}) or {})
        base_ids = set(getattr(self, "_evidence_base_ids", ()) or ())
        for identity in head_cases:
            found = tokens(identity, k)
            if found.moved:
                moved.append(found.own)
        for identity in base_ids:
            found = tokens(identity, k)
            if found.states or found.moved:
                continue
            if identity in head_cases:
                continue
            if any(tokens(other, k).own == identity and tokens(other, k).moved
                   for other in head_cases):
                continue
            missing.append(identity)
        for base_identity in base_ids:
            base_found = tokens(base_identity, k)
            if base_found.moved and base_found.own in head_cases:
                head_found = tokens(base_found.own, k)
                if not head_found.moved and not head_found.states:
                    back.append(base_found.own)
        marked = list(getattr(self, "not_a_flag", []))
        unmeasured = list(getattr(self, "_unmeasured_list", []))
        return {
            "settings": self._settings_stamp,
            "key": key,
            "change": self.scope.change,
            "states": states,
            "moved": _cap(moved),
            "moved_n": len(moved),
            "back": _cap(back),
            "back_n": len(back),
            "missing": _cap(missing),
            "missing_n": len(missing),
            "not_a_flag": _cap(marked),
            "not_a_flag_n": len(marked),
            "withdraw": self.scope.change == "withdraw",
            "reads": dict(self._reads_metrics
                          or {"added": 0, "unkeyed": 0, "fallback_unmeasured": 0}),
            "on_suite": dict(self._on_suite or {"ran": 0, "tests": 0, "failed": 0,
                                                "left_out": 0, "moved_passing": 0}),
            "unmeasured": unmeasured,
        }

    #: The gate bodies hand the readings the evidence carries in; the class
    #: defaults are nothing observed (WR-flags-story-10: the zero reading of
    #: ``reads`` has its one home in evidence()'s fallback, so a record's
    #: ``reads`` is the zero reading before the gate observes, never an
    #: empty map).
    _last_head_identities: dict = {}
    _evidence_base_ids: frozenset = frozenset()
    _unmeasured_list: list = []
    not_a_flag: list = []
    _reads_metrics: dict = {}

    def stamp(self, record: dict, metrics: dict, earlier=None) -> None:
        """Write ``metrics.flags`` (the result's) and the record's
        ``metrics.flags``, the record's copy cut under ``EVIDENCE_BYTES``
        (RS P7). A re-freeze that ran no suite copies the earlier record's
        evidence (D1). A story that names no flag stamps the every-story
        keys alone (WR-flags-story-C1-1): the empty scope's evidence, the
        review items beside them at green."""
        if not self.scope.key:
            evidence = self.evidence()
            # WR-flags-story-C2-2: the record's copy is cut before the
            # review items join, as the keyed branch cuts: the stored record
            # carries no review_items (3.3), the result's copy alone does.
            cut = _cut_evidence(evidence)
            if self._green:
                evidence = dict(evidence)
                evidence["review_items"] = self._review_items()
            metrics["flags"] = evidence
            record["metrics"] = {"flags": cut}
            return
        evidence = None
        if earlier and not self.suite_ran:
            evidence = (earlier.get("metrics") or {}).get("flags")
        if evidence is None:
            evidence = self.evidence()
        cut = _cut_evidence(evidence)
        if self._green:
            evidence = dict(evidence)
            evidence["review_items"] = self._review_items()
        metrics["flags"] = evidence
        record["metrics"] = {"flags": cut}

    def _review_items(self) -> list:
        """This measurement's review items (3.5): this ``--since``'s range,
        the worktree's answer when the range cannot be said."""
        try:
            return review_items(self.root, self.spec["story"], since=self.since,
                                head=self.spec["head"])
        except FlagsUnmeasured:
            return unit_items(self.root, self.spec["story"], self.spec["head"])

    # -- bookkeeping the gate bodies hand in ------------------------------

    def set_baseline(self, record) -> None:
        """The plain run's prepared baseline record, for the judge of the
        on-run's comparison (D7)."""
        self._baseline_record = record

    def observe_head(self, head_identities, base_ids) -> None:
        """The head report's identities and the base's, for the evidence's
        moved, back and missing lists."""
        self._last_head_identities = dict(head_identities or {})
        self._evidence_base_ids = set(base_ids or ())

    def observe_reads(self, added: int, unkeyed: int, fallback_unmeasured: int) -> None:
        self._reads_metrics = {"added": added, "unkeyed": unkeyed,
                               "fallback_unmeasured": fallback_unmeasured}

    def observe_unmeasured(self, lines) -> None:
        self._unmeasured_list = list(lines)


def _definitions_files(tree, config) -> set[str]:
    data = _flags_data(config)
    globs = ST.value(data, "definitions") or ()
    try:
        tracked = _all_tracked(tree)
    except _unreadable():
        return set()
    return {path for path in tracked if _under_any(path, globs)}


def _added_keys(added: dict) -> set[str]:
    keys: set[str] = set()
    for path, lines in (added or {}).items():
        for line in lines:
            keys.add(f"{path}:{line}")
    return keys


def _line_at(tree, path: str, line: int) -> str:
    try:
        text = (tree / path).read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        return lines[line - 1] if 0 < line <= len(lines) else ""
    except OSError:
        return ""


def _case_twin(case, exempt: bool):
    """A ``Case`` twin with ``exempt`` set (D2): the off and default tests
    pass the red gate's share as exempt. ``exempt`` is a property of the
    name, so the twin is a subclass that overrides it."""

    class _Twin(type(case)):
        @property
        def exempt(self):  # noqa: D102 - the share's reading of the twin
            return exempt

    twin = object.__new__(_Twin)
    twin.__dict__.update(vars(case))
    return twin


def settings_stamp(spec: dict, scope: Scope) -> str:
    """Twelve hex: the SHA-256 of the JSON of the flags' values and the
    story's ``flag`` and ``flag_change``."""
    data = _flags_data(spec["config"])
    values = data.get("values") or {}
    material = {
        "values": {name: values.get(name) for name in sorted(values) if name != "state"},
        "flag": scope.key,
        "flag_change": scope.change,
    }
    payload = json.dumps(material, sort_keys=True, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]


def _cut_evidence(evidence: dict, budget: int = EVIDENCE_BYTES) -> dict:
    """The record's copy: ``unmeasured`` first, then the name lists, cut to
    the budget; the totals stay."""
    import copy

    out = copy.deepcopy(evidence)
    spent = len(json.dumps(out, default=str))

    def shrink(key: str) -> None:
        nonlocal spent
        while out.get(key) and spent > budget:
            out[key].pop()
            spent = len(json.dumps(out, default=str))

    shrink("unmeasured")
    for key in ("not_a_flag", "missing", "back", "moved"):
        shrink(key)
    return out
