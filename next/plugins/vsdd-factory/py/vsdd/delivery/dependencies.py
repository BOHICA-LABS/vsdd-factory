"""Dependency detection for the governed delivery (plan
widen/wave-3/delivery-governed.md 3.4; spec topics/governed-delivery.md,
"What the tool measures", 5.4's grammars).

Five manifest forms are read (5.4 (1)): ``package.json`` (npm),
``pyproject.toml``, ``requirements*.txt`` (pypi), ``Cargo.toml`` (cargo) and
``go.mod`` (go). A manifest is judged only when it changed — by basename
reader, or by a ``paths.manifests`` glob, of which a lock file is skipped and
any other unread file is a wait. The approved list (5.4 (2)) is
``dependencies.toml`` plus the ``dependencies`` of approved ``merge``
decisions; "beyond" is equality of text (D5). Only
:class:`~vsdd.state.store.StoreCorrupt` leaves the module's readers.
"""

from __future__ import annotations

import json
import re
import typing
from pathlib import Path

from ..state import gitrun
from ..state.store import root_of

__all__ = [
    "ECOSYSTEMS", "Entry", "Manifest", "Changes", "Approved", "LIST_MAX", "ENTRY_BYTES",
    "LOCKS", "entry_text", "parse_entry", "read", "changes", "approved", "matches",
]

#: The ecosystems a manifest reader answers (3.4); the ``ecosystem`` cell of
#: a ``[[dependency]]`` row must be one of these.
ECOSYSTEMS = ("npm", "pypi", "cargo", "go")

#: The number of new entries a wait may list (D5's limit, in the spec); a
#: change with more is bound.
LIST_MAX = 20

#: The longest entry text a wait may list; a longer one is bound.
ENTRY_BYTES = 160

#: Manifest basenames that are never read (5.4 (1)): a lock file tracks its
#: manifest and is no change of the dependency set.
LOCKS = frozenset({
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml",
    "Cargo.lock", "uv.lock", "poetry.lock", "go.sum",
})

#: How deep ``git show`` reads one file (5.1: over 1 MB is not read).
SHOW_BYTES = 1_000_000


class Entry(typing.NamedTuple):
    """One dependency entry: the ecosystem, the name (a pypi name
    normalised) and the spec as the manifest writes it."""

    ecosystem: str
    name: str
    spec: str


class Manifest(typing.NamedTuple):
    """A read manifest: its entries and its rest — the document without the
    entry keys and the keys that pass unread, as such JSON (``go.mod``: its
    other lines)."""

    entries: tuple
    rest: str


class Changes(typing.NamedTuple):
    """What the changed manifests hold: the new entries, in file order, and
    the judged files that could not be read, as ``(path, why)``."""

    new: tuple
    unread: tuple


class Approved(typing.NamedTuple):
    """The approved list (D4): the entries, the ``(ecosystem, name)`` pairs
    approved with ``*``, and the reason the list approves nothing."""

    entries: tuple
    any_version: frozenset
    note: str


def entry_text(entry: Entry) -> str:
    """The entry's text in a decision record (5.4 (3)): ``<ecosystem>:<name>``,
    one space, the ``spec`` to the end."""
    return f"{entry.ecosystem}:{entry.name} {entry.spec}"


def parse_entry(text: str) -> Entry | None:
    """The entry a decision record's line holds, or ``None`` when the text is
    outside the grammar of 5.4 (3)."""
    line, _, _rest = str(text).partition("\n")
    head, sep, spec = line.partition(" ")
    ecosystem, colon, name = head.partition(":")
    if not sep or not colon or not ecosystem or not name or not spec:
        return None
    if ecosystem not in ECOSYSTEMS:
        return None
    return Entry(ecosystem, name, spec)


def matches(approved: Approved, entry: Entry) -> bool:
    """D5: "beyond" is equality of text — the list holds the entry's
    ecosystem and name with the same ``spec``, or ``*``."""
    return any(
        one.ecosystem == entry.ecosystem
        and one.name == entry.name
        and one.spec in (entry.spec, "*")
        for one in approved.entries
    )


# ------------------------------------------------------------- the readers ---
# 5.4 (1): E, the entry tables; P, the keys that pass unread; ``rest`` the
# document without E and P, as such JSON (``go.mod``: its other lines).

_JSON = dict(sort_keys=True, separators=(",", ":"))

_PY_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
_PY_SEPARATORS = re.compile(r"[-_.]+")

_NPM_ENTRY_KEYS = ("dependencies", "devDependencies", "peerDependencies",
                   "optionalDependencies")
_NPM_PASS_KEYS = frozenset({
    "name", "version", "description", "license", "author", "files", "main", "module",
    "types", "exports", "bin", "repository", "scripts", "engines", "private", "type",
})
_PYPROJECT_PASS_KEYS = frozenset({
    "name", "version", "description", "readme", "requires-python", "license", "authors",
    "urls", "scripts",
})
_CARGO_PASS_KEYS = frozenset({
    "package", "lib", "bin", "test", "bench", "features", "profile", "lints",
})
_TOOL_PASS_KEYS = ("ruff", "pytest", "mypy", "coverage")
#: Of ``[tool.uv]``, the keys that pass unread: each names no dependency, no
#: source of one, no index, no constraint on a dependency and no resolution
#: strategy (ORCH-423: a greenfield project's first manifest carries
#: ``package = false``, and a scaffold's first delivery must not open a merge
#: decision for it; fix-first-manifest-C1-2 extends the two the leg met, by
#: uv's settings reference). ``package`` and ``managed`` name no dependency;
#: ``required-version`` is a constraint on uv itself, as ``requires-python``
#: is; ``default-groups`` picks among dependency groups whose entries are
#: read anyway; ``build-backend`` is uv_build's layout table, beside
#: ``build-system.build-backend``, which passes; the rest are operational
#: (caches, concurrency, linking, Python management, previews). Every other
#: key of the table — ``dev-dependencies``, ``sources``, ``index``,
#: ``constraint-dependencies``, ``resolution``, ``workspace`` and the like —
#: stays in the rest.
_TOOL_UV_PASS_KEYS = (
    "package",
    "managed",
    "required-version",
    "default-groups",
    "build-backend",
    "cache-keys",
    "cache-dir",
    "no-cache",
    "compile-bytecode",
    "link-mode",
    "concurrent-downloads",
    "concurrent-builds",
    "concurrent-installs",
    "python-preference",
    "python-downloads",
    "preview-features",
)


def _pypi_entry(raw) -> Entry | None:
    """A Python string: the name ``[A-Za-z0-9][A-Za-z0-9._-]*`` and the rest,
    whitespace removed, as the ``spec``; the name lower-cased, each run of
    ``-_.`` one ``-``."""
    if not isinstance(raw, str):
        return None
    text = raw.strip()
    found = _PY_NAME.match(text)
    if not found:
        return None
    name = _PY_SEPARATORS.sub("-", found.group(0)).lower()
    # the rest, whitespace removed (WR-delivery-governed-10): "requests
    # >= 2.31" and "requests>=2.31" carry one spec
    return Entry("pypi", name, "".join(text[found.end():].split()))


def _spec_of(value) -> str | None:
    """The ``spec`` of one table value: a string is it; a table is its JSON,
    sorted keys, no spaces; anything else is outside the grammar."""
    if isinstance(value, str):
        return value
    if isinstance(value, (bool, int, float, list, dict)):
        return json.dumps(value, **_JSON)
    return None


def _pair(ecosystem: str, name, value) -> Entry | None:
    """One table pair (5.4 (1)): a name with no space or control character,
    and a value of :func:`_spec_of`."""
    name = str(name)
    if not name or any(character.isspace() for character in name):
        return None
    if any(ord(character) < 32 or ord(character) == 127 for character in name):
        return None
    spec = _spec_of(value)
    if spec is None:
        return None
    return Entry(ecosystem, name, spec)


def _pairs_of(ecosystem: str, table) -> list | None:
    """Every pair of one entry table (5.4 (1)); ``None`` — the reader is not
    read, the story waits — when the value is no table or one item is
    outside the grammar (WR-delivery-governed-2)."""
    if not isinstance(table, dict):
        return None
    out: list = []
    for name, value in table.items():
        entry = _pair(ecosystem, name, value)
        if entry is None:
            return None
        out.append(entry)
    return out


def _without(table: dict, keys) -> dict:
    return {key: value for key, value in table.items() if key not in keys}


def _rest(rest: dict) -> str:
    """The rest as such JSON (sorted keys, no spaces); the empty document
    reads empty, so an absent manifest (``absent is empty``) is equal to one
    whose keys are all entry keys or keys that pass unread."""
    kept = {key: value for key, value in rest.items() if value}
    return json.dumps(kept, **_JSON) if kept else ""


def _read_package_json(text: str):
    """``package.json`` (npm). E: the pairs of ``dependencies``,
    ``devDependencies``, ``peerDependencies``, ``optionalDependencies``. One
    item outside the grammar leaves the whole file unread."""
    document = json.loads(text)
    if not isinstance(document, dict):
        return None
    entries: list = []
    for key in _NPM_ENTRY_KEYS:
        if key in document:
            made = _pairs_of("npm", document[key])
            if made is None:
                return None
            entries.extend(made)
    rest = _without(document, _NPM_ENTRY_KEYS)
    rest = _without(rest, _NPM_PASS_KEYS)
    return Manifest(tuple(entries), _rest(rest))


def _read_pyproject(text: str):
    """``pyproject.toml`` (pypi). E: the strings of ``project.dependencies``,
    ``project.optional-dependencies.*``, ``dependency-groups.*``,
    ``build-system.requires``. One item outside the grammar leaves the whole
    file unread."""
    import tomllib

    document = tomllib.loads(text)
    if not isinstance(document, dict):
        return None
    entries: list = []
    project = document.get("project") or {}
    if not isinstance(project, dict):
        return None
    lists: list = []
    values = project.get("dependencies")
    if values is not None:
        lists.append(("flat", values))
    for table in (project.get("optional-dependencies"),
                  document.get("dependency-groups")):
        if table is None:
            continue
        if not isinstance(table, dict):
            return None
        lists.append(("table", table))
    build_system = document.get("build-system") or {}
    if not isinstance(build_system, dict):
        return None
    requires = build_system.get("requires")
    if requires is not None:
        lists.append(("flat", requires))
    for kind, one in lists:
        if kind == "flat":
            if not isinstance(one, list):
                return None
            for value in one:
                entry = _pypi_entry(value)
                if entry is None:
                    return None
                entries.append(entry)
            continue
        for group in one.values():
            if not isinstance(group, list):
                return None
            for value in group:
                entry = _pypi_entry(value)
                if entry is None:
                    return None
                entries.append(entry)
    tool = document.get("tool") or {}
    kept = {key: value for key, value in tool.items() if key not in _TOOL_PASS_KEYS}
    uv = kept.get("uv")
    if isinstance(uv, dict):
        # the keys of [tool.uv] that name no dependency pass unread; a table
        # left empty by them leaves the rest empty (ORCH-423)
        left = _without(uv, _TOOL_UV_PASS_KEYS)
        if left:
            kept["uv"] = left
        else:
            del kept["uv"]
    rest = {
        "project": _without(project,
                            ("dependencies", "optional-dependencies",
                             *_PYPROJECT_PASS_KEYS)),
        "dependency-groups": {},
        "build-system": {},
        "tool": kept,
    }
    return Manifest(tuple(entries), _rest(rest))


def _read_requirements(text: str):
    """``requirements*.txt`` (pypi): each line, a comment dropped; blank
    lines pass. A line that begins ``-``, holds ``://`` or ends ``\\``: the
    file is not read; a line outside the entry grammar is, too."""
    entries: list = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        cut = stripped.find(" #")
        if cut >= 0:
            stripped = stripped[:cut].rstrip()
        if not stripped:
            continue
        if stripped.startswith("-") or "://" in stripped or stripped.endswith("\\"):
            return None
        entry = _pypi_entry(stripped)
        if entry is None:
            return None
        entries.append(entry)
    return Manifest(tuple(entries), "")


_CARGO_SECTIONS = ("dependencies", "dev-dependencies", "build-dependencies")


def _read_cargo(text: str):
    """``Cargo.toml`` (cargo). E: the pairs of ``dependencies``,
    ``dev-dependencies``, ``build-dependencies``,
    ``workspace.dependencies``, and of those three under ``target.*``. One
    item outside the grammar leaves the whole file unread."""
    import tomllib

    document = tomllib.loads(text)
    if not isinstance(document, dict):
        return None
    entries: list = []

    def pairs(table, key: str) -> list | None:
        if key in table:
            return _pairs_of("cargo", table[key])
        return []

    for section in _CARGO_SECTIONS:
        made = pairs(document, section)
        if made is None:
            return None
        entries.extend(made)
    workspace = document.get("workspace") or {}
    if not isinstance(workspace, dict):
        return None
    made = pairs(workspace, "dependencies")
    if made is None:
        return None
    entries.extend(made)
    targets = document.get("target") or {}
    if not isinstance(targets, dict):
        return None
    for one in targets.values():
        if isinstance(one, dict):
            for section in _CARGO_SECTIONS:
                made = pairs(one, section)
                if made is None:
                    return None
                entries.extend(made)
    rest = _without(document, (*_CARGO_SECTIONS, "target"))
    rest = _without(rest, _CARGO_PASS_KEYS)
    workspace_row = _without(workspace,
                             ("dependencies", "members", "exclude", "resolver"))
    if "workspace" in document:
        rest["workspace"] = workspace_row
    return Manifest(tuple(entries), _rest(rest))


_GO_PAIR = re.compile(r"(\S+)\s+(\S+)\s*$")  # exactly <path> <version>
_GO_INNER = re.compile(r"^require\s+\(")


def _read_go_mod(text: str):
    """``go.mod`` (go). E: ``require <path> <version>``, alone or inside
    ``require (`` and ``)``, a ``//`` comment dropped. P: the lines
    ``module``, ``go``, ``toolchain``. The rest is the file's other lines.
    A line of a ``require`` block outside the grammar leaves the whole file
    unread (WR-delivery-governed-2)."""
    entries: list = []
    other: list = []
    inside = False
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        body = _go_comment_dropped(line)
        if not body:
            continue
        if _GO_INNER.match(body):
            inside = True
            continue
        if body == ")":
            inside = False
            continue
        if inside:
            found = _GO_PAIR.match(body)
            if not found:
                return None
            entries.append(Entry("go", found.group(1), found.group(2)))
            continue
        found = None
        starts_require = body.startswith("require") and (
            len(body) == 7 or body[7].isspace())
        if starts_require:
            found = _GO_PAIR.match(body[7:].strip())
            if not found:
                return None
        if found:
            entries.append(Entry("go", found.group(1), found.group(2)))
            continue
        if body.split(None, 1)[0] in ("module", "go", "toolchain"):
            continue  # the lines that pass unread
        other.append(raw)
    return Manifest(tuple(entries), "\n".join(other))


def _go_comment_dropped(line: str) -> str:
    cut = line.find("//")
    return (line[:cut] if cut >= 0 else line).strip()


#: Reader by basename (5.4 (1)): a basename is matched whole, and
#: ``requirements*.txt`` by the star.
_READERS = (
    ("package.json", _read_package_json),
    ("pyproject.toml", _read_pyproject),
    ("Cargo.toml", _read_cargo),
    ("go.mod", _read_go_mod),
)

_REQUIREMENTS = re.compile(r"requirements\S*\.txt")


def _reader_of(basename: str):
    for name, reader in _READERS:
        if basename == name:
            return reader
    if _REQUIREMENTS.fullmatch(basename):
        return _read_requirements
    return None


def read(basename: str, text: str) -> Manifest | None:
    """The manifest one basename reader makes of ``text``; ``None`` when the
    document is outside the grammar of its reader (the story waits)."""
    reader = _reader_of(basename)
    if reader is None:
        return None
    try:
        made = reader(text)
    except (ValueError, KeyError, AttributeError, TypeError):
        return None
    if made is None:
        return None
    entries, rest = made
    seen: set = set()
    kept: list = []
    for entry in entries:
        if (entry.ecosystem, entry.name, entry.spec) not in seen:
            seen.add((entry.ecosystem, entry.name, entry.spec))
            kept.append(entry)
    return Manifest(tuple(kept), rest)


# ------------------------------------------------------------------ changes ---


def _at_revision(tree, revision: str, path: str) -> tuple[str, str]:
    """``(text, why)`` for one path at one revision: absent is empty; over
    the size, not UTF-8, or a failing git call does not read. The bytes are
    capped before the strict decode (5.1, WR-delivery-governed-5)."""
    try:
        listed = gitrun.git(tree, "ls-tree", "-z", "--name-only", revision, "--", path)
    except gitrun.GitError:
        return "", "git cannot read the tree"
    if not listed.strip():
        return "", ""
    try:
        shown = _show(tree, f"{revision}:{path}")
    except gitrun.GitError:
        return "", "git show failed"
    if len(shown) > SHOW_BYTES:
        return "", "over 1 MB"
    try:
        return shown.decode("utf-8"), ""
    except UnicodeDecodeError:
        return "", "not UTF-8"


def _show(tree, spec: str) -> bytes:
    """``git show`` in bytes, one subprocess call: the store's reader is
    text, and a manifest is capped and decoded by this module (5.1). The
    environment is :func:`gitrun.git`'s, and a timeout or a git that cannot
    start leaves as a :class:`gitrun.GitError`, the unread manifest the
    story waits for (3.3, 3.4; WR-delivery-governed-C1-1)."""
    import os
    import subprocess

    full = {key: value for key, value in os.environ.items()
            if key not in gitrun._REPO_LOCATING_KEYS}
    full["LC_ALL"] = "C"
    full["GIT_TERMINAL_PROMPT"] = "0"
    try:
        done = subprocess.run(
            ["git", "show", spec], cwd=str(tree), capture_output=True, check=False,
            timeout=60, env=full,
        )
    except subprocess.TimeoutExpired:
        raise gitrun.GitError(f"git show {spec} timed out after 60 s", 124, "") from None
    except OSError as exc:
        raise gitrun.GitError(f"git show {spec} failed: {exc}", 128, "") from None
    if done.returncode != 0:
        raise gitrun.GitError(
            f"git show {spec} exited {done.returncode}", done.returncode,
            done.stderr.decode("utf-8", "replace"),
        )
    return done.stdout


def _glob_hits(path: str, globs) -> bool:
    from ..globs import glob_regex

    for pattern in globs or ():
        try:
            if glob_regex(str(pattern)).match(path):
                return True
        except re.error:
            continue
    return False


def changes(tree, since: str, head: str, files, globs) -> Changes:
    """The dependency change the story's changed files hold (D6): a changed
    file judged when its basename has a reader or a ``paths.manifests`` glob
    matches it whole; of the globbed, a name in :data:`LOCKS` is skipped and
    any other file is unread. A manifest is read when it fits its grammar at
    ``since`` and at ``head`` (absent is empty) and its ``rest`` is equal at
    both; the new entries are the head's that ``since`` lacks."""
    new: list = []
    unread: list = []
    for path in files or ():
        basename = str(path).rsplit("/", 1)[-1]
        if _reader_of(basename) is None:
            if not _glob_hits(str(path), globs):
                continue
            if basename in LOCKS:
                continue
            unread.append((str(path), "no reader reads this manifest kind"))
            continue
        base_text, base_why = _at_revision(tree, since, str(path))
        if base_why:
            unread.append((str(path), base_why))
            continue
        head_text, head_why = _at_revision(tree, head, str(path))
        if head_why:
            unread.append((str(path), head_why))
            continue
        base_manifest = read(basename, base_text) if base_text else Manifest((), "")
        head_manifest = read(basename, head_text) if head_text else Manifest((), "")
        if base_text and base_manifest is None:
            unread.append((str(path), "the merge-base does not fit the grammar"))
            continue
        if head_text and head_manifest is None:
            unread.append((str(path), "the file does not fit the grammar"))
            continue
        if base_manifest.rest != head_manifest.rest:
            unread.append((str(path), "the rest of the manifest changed"))
            continue
        lacked = {(one.name, one.spec) for one in base_manifest.entries}
        for entry in head_manifest.entries:
            if (entry.name, entry.spec) not in lacked:
                new.append(entry)
    seen: set = set()
    kept: list = []
    for entry in new:
        mark = (entry.ecosystem, entry.name, entry.spec)
        if mark not in seen:
            seen.add(mark)
            kept.append(entry)
    return Changes(tuple(kept), tuple(unread))


# ----------------------------------------------------------------- approved ---


def approved(root) -> Approved:
    """The approved list (D4): ``dependencies.toml``'s rows, and the
    ``dependencies`` of each ``merge`` record stored ``approved`` and
    ``settled`` later than the newest ``spec`` record stored ``approved``
    (none: all). Stamps compare as text; equal is not later. A file that is
    absent, unparsable or outside its grammar approves nothing, and a
    decision that carries a bad entry text contributes nothing: the note
    says so."""
    entries: list = []
    any_version: set = set()
    note = _note_of_file(root, entries, any_version)
    decision_note = _note_of_decisions(root, entries, any_version)
    return Approved(tuple(entries), frozenset(any_version), note or decision_note)


def _path_of(root) -> Path:
    from ..policy import load

    glob = str(load("artifacts")["dependencies"]["glob"])
    return Path(root_of(root)) / glob


def _note_of_file(root, entries: list, any_version: set) -> str:
    import tomllib

    path = _path_of(root)
    if not path.is_file():
        return f"{path.name} is absent"
    try:
        document = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        return f"{path.name} is not read ({exc})"
    # 5.4 (2): only [[dependency]] tables of the three string cells — and
    # nothing else at the top level. A file outside its grammar approves
    # nothing: the rows are collected here and joined only when every one
    # passes (WR-delivery-governed-4).
    rows = document.get("dependency")
    if rows is None:
        return f"{path.name} holds no [[dependency]] row"
    if set(document) - {"dependency"} or not isinstance(rows, list):
        return f"{path.name} is outside its grammar"
    read: list = []
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"ecosystem", "name", "version"}:
            return f"{path.name} is outside its grammar"
        ecosystem, name, version = row["ecosystem"], row["name"], row["version"]
        if (ecosystem not in ECOSYSTEMS or not isinstance(name, str) or not name
                or not isinstance(version, str) or not version):
            return f"{path.name} is outside its grammar"
        if ecosystem == "pypi":
            normalised = _pypi_entry(f"{name} {version}")
            if normalised is None:
                return f"{path.name} is outside its grammar"
            name, version = normalised.name, normalised.spec
        read.append(Entry(ecosystem, name, version))
    entries.extend(read)
    for one in read:
        if one.spec == "*":
            any_version.add((one.ecosystem, one.name))
    return ""


def _note_of_decisions(root, entries: list, any_version: set) -> str:
    from ..state.decisions import decisions_list, parse_spec_link, spec_in_force

    newest_spec = ""
    for _qualified, record in decisions_list(root, kind="spec"):
        if record.get("status") != "approved":
            continue
        settled = str(record.get("settled", ""))
        if settled > newest_spec:
            newest_spec = settled
    force = spec_in_force(root)
    note = ""
    for _qualified, record in decisions_list(root, kind="merge"):
        if record.get("status") != "approved":
            continue
        settled = str(record.get("settled", ""))
        parsed = parse_spec_link(record.get("spec"))
        if parsed is not None:
            # The record carries the link of the spec decision in force when
            # it was opened (T-ORDER), read by the one grammar and compared
            # with the one in force now: unequal, the merge decided against
            # an older specification (D33-7: M3). The empty string is a
            # link too — the link in force when none was (plan 3.1):
            # unequal to any stored link, and equal to the no-spec-in-force
            # answer, so a merge opened under no approval is not counted by
            # its time alone (WR-team-records-C1-1). Anything else — no key
            # at all, or a value the grammar refuses, non-str values
            # included — reads as no key (5.1), and the time leg decides;
            # no value raises (WR-team-records-C2-2).
            if parsed != parse_spec_link(force):
                continue
        elif newest_spec and settled <= newest_spec:
            continue  # equal is not later (D33-7: M3)
        for text in record.get("dependencies") or ():
            entry = parse_entry(str(text))
            if entry is None:
                note = note or f"the decision {record.get('id', '')} holds a bad entry text"
                continue
            entries.append(entry)
            if entry.spec == "*":
                any_version.add((entry.ecosystem, entry.name))
    return note
