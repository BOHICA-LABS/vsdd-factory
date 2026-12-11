"""The artifact registry reader and the checks one file must pass
(state-core.md 3.5; rule:artifacts; topic:artifact-rules).

``vsdd.policy.load("artifacts")`` is the single definition. This module
compiles its rows once per process and checks one file's text at write time
(hook rule ``artifacts``) or a whole tree at once (``vsdd validate``). Reason
codes are those of spec rules/artifacts.md except ``artifact_frozen`` (which
needs the record stores, built later), plus ``criterion_contract``.

Registry-cell grammar, decided in the plan (decision 7):

- a ``glob`` cell is alternatives separated by ``", "`` outside parentheses;
  ``<word>`` is ``*``; a trailing ``.(a, b)`` expands; an alternative with no
  ``/`` takes the first alternative's directory;
- a frontmatter type is ``str``, ``int``, ``bool``, ``date``, ``ref:<kind>``
  or ``list[<type>]``, with a trailing ``?`` for optional, or a list of
  allowed values; ``""`` or a string holding a space is an untyped optional
  key; a string ``frontmatter`` cell means no frontmatter to check;
- typed keys without ``?`` are required; null counts as absent; absent, null
  and ``""`` pass an optional list or reference cell alike — ``""`` is the
  flat empty form a writer leaves for a list or a reference it does not name
  (the same emptiness a value list admits by holding ``""``), while an
  optional str, int, bool or date cell takes null or absence only, besides
  its own type (finding STACK-catalogue-1).
"""

from __future__ import annotations

import fnmatch
import functools
import os
import re
from dataclasses import dataclass, replace as _dc_replace
from pathlib import Path

from ..frontmatter import FrontmatterError, split as split_frontmatter
from ..globs import glob_regex
from ..policy import load as load_policy

__all__ = []  # the facade lists only state-api names; mount.py exports detect

_CONSTANT_REF_PATTERNS = {
    # Open-ended (the wave's id rule; close-out finding of the widening):
    # the width of the mint is a minimum, never a cap — SS-100, CAP-1000 and
    # SCR-1000 are identifiers.
    "capability": r"CAP-\d{3,}",
    "subsystem": r"SS-\d{2,}",
    "screen": r"SCR-\d{3,}",
}

_EXT_RE = re.compile(r"\.([A-Za-z0-9]+)$")
_PAREN_ALT_RE = re.compile(r"^(.*)\.\(([^()]*)\)$")
_WORD_PLACEHOLDER_RE = re.compile(r"<[^<>]*>")
_AC_HEADING_RE = re.compile(r"^(AC-\d+)\s*(?:\(([^()]*)\))?$")
#: The head of the same form, unanchored: what a refused heading holds
#: beyond the form, read so the refusal can name the heading as it must
#: appear (ORCH-1462). Never takes a heading the strict pattern refuses.
_AC_LOOSE_HEAD_RE = re.compile(r"(AC-\d+)\s*(?:\(([^()]*)\))?")
# The token of an `### AC-<N> (...)` heading's parenthesis: `_check_criteria`
# cuts the parenthesis with it (co-final-product-36-C2-1). `contracts_listed`
# reads it only to judge that each part parted by white space or semicolons
# of a comma piece is a whole token, never to cut the string itself
# (co-final-product-70-r2).
_CONTRACT_TOKEN_RE = re.compile(r"[A-Za-z]+[-0-9.A-Za-z]*")
# The one separator cut between the whole tokens of a `contracts` string's
# comma piece (co-final-product-70-r2, ORCH-969): white space and
# semicolons, nothing else — a slash or a pipe between two ids separates no
# more.
_CONTRACT_STRING_SEPARATOR_RE = re.compile(r"[\s;]+")


class RegistryError(Exception):
    """A registry row is outside the decided grammar; names the row."""


class ArtifactError(Exception):
    """An artifact is absent or unreadable."""


@dataclass(frozen=True)
class Problem:
    """One reason a file is not a valid artifact of its kind."""

    rel: str
    code: str
    message: str
    severity: str  # "error" | "warning"


@dataclass(frozen=True)
class Artifact:
    kind: str
    id: str
    rel: str
    frontmatter: dict
    body: str


def percent_stem(key: str) -> str:
    """The percent stem of a flag key (plan D5): every character outside
    ``a-z0-9._-`` written as ``%XX`` for each byte of its UTF-8 form, upper
    case hex. A tidy key is its own stem. Total: every ``str`` answers, a
    lone surrogate among them (the scanner's reading of a source file that
    is not UTF-8, plan D9) — one of ``surrogateescape``'s own range
    (U+DC80 to U+DCFF) rides as the byte its escaped form carries, any
    other surrogate (the rest of U+D800 to U+DFFF) through
    ``surrogatepass``."""
    out: list[str] = []
    for char in key:
        if char in _TIDY_CHARS:
            out.append(char)
        else:
            try:
                out.extend(
                    f"%{byte:02X}" for byte in char.encode("utf-8", "surrogateescape")
                )
            except UnicodeEncodeError:
                out.extend(
                    f"%{byte:02X}" for byte in char.encode("utf-8", "surrogatepass")
                )
    return "".join(out)


def key_of_stem(stem: str) -> str | None:
    """The key a canonical percent stem carries: :func:`percent_stem`'s
    inverse, ``None`` for any other text — a bad escape, lower case hex, a
    non-canonical encoding (``%61`` for ``a``), bytes that are no UTF-8,
    characters that cannot begin a file name of text at all (a lone
    surrogate). Never raises."""
    if "%" not in stem:
        return stem if _CANONICAL_RE.fullmatch(stem) else None
    pieces: list[bytes] = []
    index = 0
    while index < len(stem):
        if stem[index] == "%":
            pair = stem[index + 1 : index + 3]
            if len(pair) != 2 or not _HEX_RE.fullmatch(pair):
                return None
            pieces.append(bytes((int(pair, 16),)))
            index += 3
        else:
            try:
                pieces.append(stem[index].encode("utf-8"))
            except UnicodeEncodeError:  # a lone surrogate: no key carries it
                return None
            index += 1
    try:
        key = b"".join(pieces).decode("utf-8")
    except UnicodeDecodeError:
        return None
    return key if percent_stem(key) == stem else None


_TIDY_CHARS = "abcdefghijklmnopqrstuvwxyz0123456789._-"
_HEX_RE = re.compile("[0-9A-F]{2}")
#: The tidy alphabet's two pattern classes, composed from
#: :data:`_TIDY_CHARS` — the one home of the characters a key's own
#: spelling may carry (records shares the tidy form's pattern).
_TIDY_FIRST = "".join(char for char in _TIDY_CHARS if char.isalnum())
_TIDY_REST = "".join(re.escape(char) for char in _TIDY_CHARS)
_CANONICAL_RE = re.compile(f"(?:[{_TIDY_REST}]|%[0-9A-F]{{2}})*")

#: A new key is held to the tidy form by the plan gate
#: ([[table:flag-checks]]'s F-RECORD; artifacts/flag.md, "Who writes and
#: who reads"), and ``vsdd new flag`` stamps only one (plan D12). Anchored,
#: so ``match`` or ``search`` is the same test as ``fullmatch``; re-shared
#: by :mod:`vsdd.flags.records`.
TIDY_RE = re.compile(f"^[{_TIDY_FIRST}][{_TIDY_REST}]*\\Z")

#: The stem schemes a row's ``stem`` cell may name. ``percent`` is the flag
#: key's (plan D5); the cell is the name, so a later scheme is one row here.
STEMS = {"percent": percent_stem}


@dataclass
class Kind:
    """One registry row, compiled."""

    name: str
    raw: dict
    patterns: tuple = ()
    raw_glob: str = ""
    id_re: re.Pattern | None = None
    dir_cell: str = ""
    ext: str = ".md"
    fm_spec: dict | None = None
    headings: tuple = ()
    max_bytes: int | None = None
    forbid: tuple = ()
    tables: bool = False
    mint: str = ""
    group_re: str = ""
    fmt: str = ""
    max_files: int | None = None
    lock: str = ""
    template: str = ""
    stem: str = ""

    def expected_rel(self, ident: str) -> str | None:
        """The path the kind's ``dir`` cell derives from an identifier.

        The rendered directory replaces the kind glob's own wildcard
        directory segment (``E-*`` for stories, ``*`` for contracts). An
        empty ``dir`` adds no segment: the identifier then rides in the file
        name, which is a file part with no wildcard's name unchanged (an
        epic: ``E-7/epic.md``), or the file part's wildcard replaced when it
        has one (a subsystem: ``SS-03.md``).
        """
        if self.id_re is None:
            return None
        match = self.id_re.fullmatch(ident)
        if match is None:
            return None
        directory = self.dir_cell
        for index, group in enumerate(match.groups(""), start=1):
            directory = directory.replace(f"{{{index}}}", group)
        base = self.raw_glob.split(",", 1)[0].strip()
        segments = _WORD_PLACEHOLDER_RE.sub("*", base).split("/")
        dirs, file_part = segments[:-1], segments[-1]
        if self.stem:
            # A stem kind (plan D5, D6): the file name is the encoded key,
            # whatever the row's file part spells; a name over 255 bytes has
            # no path, so no existence test ever sees an OSError. A key that
            # does not round-trip through its own stem — a lone surrogate
            # among them (the scanner's reading of a file that is not
            # UTF-8) — is no text a file name can carry: no path.
            encode = STEMS[self.stem]
            if key_of_stem(encode(ident)) != ident:
                return None
            file_name = encode(ident) + self.ext
            if len(file_name.encode("utf-8", "surrogateescape")) > 255:
                return None
            return "/".join(dirs) + f"/{file_name}"
        if "*" in file_part:
            prefix = file_part.split("*", 1)[0]
            stem = ident[len(prefix) :] if ident.startswith(prefix) else ident
            file_name = file_part.replace("*", stem, 1)
        else:
            file_name = file_part
        wild = [index for index, segment in enumerate(dirs) if "*" in segment]
        if directory:
            if wild:
                dirs[wild[-1]] = directory
            else:
                dirs.append(directory)
        return "/".join(dirs) + f"/{file_name}"

    def alternate_rels(self, ident: str) -> tuple[str, ...]:
        """The further paths the kind's glob cell derives for the same
        identifier (plan widen/wave-3/spike-walled 3.3): for each alternative
        after the first of a multi-alternative cell, ``expected_rel`` of the
        row recompiled with that alternative alone, where it differs from the
        first alternative's answer; ``()`` for a single-alternative cell and
        when no alternative derives another path."""
        expected = self.expected_rel(ident)
        if expected is None:
            return ()
        found: list[str] = []
        alternatives = _alternatives(self.raw_glob, self.name)
        if len(alternatives) < 2:
            return ()
        for alternative in alternatives[1:]:
            other = _dc_replace(self, raw_glob=alternative).expected_rel(ident)
            if other is not None and other != expected and other not in found:
                found.append(other)
        return tuple(found)

    def id_of(self, rel: str) -> str | None:
        """The identifier of a path of this kind: the one reader of an id
        from a path. A file part with a wildcard holds the id in its stem
        (``SS-03.md``); a file part without one holds it in the directory's
        name when the ``id`` cell matches that name (an epic lives at
        ``E-7/epic.md`` and its id is ``E-7``). A row with no ``id`` cell has
        no identifier of its own: the file stem stands in (the brief, the
        toolchain), never the directory's name. A stem kind's id is the key
        its file stem decodes to, ``None`` for a stem that is not
        canonical."""
        posix = Path(rel).as_posix()
        if not any(pattern.fullmatch(posix) for pattern in self.patterns):
            return None
        if self.stem:
            return key_of_stem(Path(posix).stem)
        base = self.raw_glob.split(",", 1)[0].strip()
        file_part = _WORD_PLACEHOLDER_RE.sub("*", base).split("/")[-1]
        if "*" not in file_part and self.id_re is not None:
            directory = Path(posix).parent.name
            if self.id_re.fullmatch(directory):
                return directory
        return Path(posix).stem


@dataclass(frozen=True)
class Item:
    """One ``[[item]]`` row, compiled: an identified item a file of kind
    ``in_kind`` defines with a level-2 heading ``## <id>: <title>``."""

    name: str
    raw_pattern: str
    in_kind: str
    mint: str
    group_re: str = ""
    pattern: re.Pattern | None = None


# ----------------------------------------------------------- compilation ---

def _alternatives(cell: str, where: str) -> list[str]:
    """Split on ``", "`` outside parentheses, expand a trailing ``.(a, b)``."""
    parts: list[str] = []
    depth = 0
    current = ""
    for char in cell:
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        elif char == "," and depth == 0:
            parts.append(current)
            current = ""
            continue
        current += char
    if current.strip():
        parts.append(current)
    expanded: list[str] = []
    for part in parts:
        part = part.strip()
        if not part:
            raise RegistryError(f"{where}: an empty alternative in glob {cell!r}")
        paren = _PAREN_ALT_RE.match(part)
        if paren:
            prefix, options = paren.group(1), paren.group(2)
            expanded.extend(f"{prefix}.{option.strip()}" for option in options.split(","))
        else:
            expanded.append(part)
    first = expanded[0]
    directory = first.rsplit("/", 1)[0] if "/" in first else ""
    filled: list[str] = []
    for alternative in expanded:
        if "/" not in alternative and directory:
            filled.append(f"{directory}/{alternative}")
        else:
            filled.append(alternative)
    return filled


@functools.lru_cache(maxsize=1)
def registry() -> "Registry":
    """The compiled registry, built once from the shipped policy table."""
    raw = load_policy("artifacts")
    kinds: dict[str, Kind] = {}
    items: dict[str, Item] = {}
    unknown_policy = "block"
    outside = tuple(
        glob_regex(cell)
        for cell in (raw.get("_outside") or ())
        if isinstance(cell, str)
    )
    for name, row in raw.items():
        if name in ("story-kind", "_outside"):
            continue
        if name == "item":
            if isinstance(row, dict):
                row = [row]
            if not isinstance(row, list):
                raise RegistryError("[[item]] rows must be tables")
            for entry in row:
                item = _compile_item(entry)
                items[item.name] = item
            continue
        if name == "_unknown":
            if isinstance(row, dict) and isinstance(row.get("policy"), str):
                unknown_policy = row["policy"]
            continue
        if not isinstance(row, dict):
            raise RegistryError(f"[{name}] is not a table")
        kinds[name] = _compile_kind(name, row)
    # A ref: target with no pattern anywhere is a compile-time fault: left
    # alone it would surface later as a RegistryError from the middle of a
    # check, or as a frontmatter problem blamed on the agent's file. The
    # error names the row and the key holding the bad cell, not only the
    # target (plan 3.5: the RegistryError names the row).
    for kind in kinds.values():
        for key, target in _ref_targets(kind):
            try:
                _ref_pattern(kinds, target, items)
            except RegistryError as exc:
                raise RegistryError(f"[{kind.name}].{key}: {exc}") from exc
    for item in items.values():
        if item.in_kind not in kinds:
            raise RegistryError(f"[[item]] {item.name}: no kind named {item.in_kind!r}")
    return Registry(raw=raw, kinds=kinds, unknown_policy=unknown_policy, items=items, outside=outside)


@dataclass
class Registry:
    raw: dict
    kinds: dict[str, Kind]
    unknown_policy: str
    items: dict | None = None
    outside: tuple = ()

    @property
    def territory(self) -> frozenset[str]:
        """The first directories under ``.factory/`` the globs name."""
        found: set[str] = set()
        for kind in self.kinds.values():
            for alternative in _alternatives(kind.raw_glob, f"[{kind.name}]"):
                parts = alternative.split("/")
                if len(parts) >= 2 and parts[0] == ".factory":
                    found.add(parts[1])
        return frozenset(found)


_SCALAR_TYPES = ("str", "int", "bool", "date")


def _validate_type_cell(name: str, key: str, cell) -> None:
    """One frontmatter cell against the decision-7 grammar, at compile time.

    A cell a check cannot interpret must fail the registry build, not surface
    later as a ``RegistryError`` in the middle of a write, or as a frontmatter
    problem blamed on the agent's file.
    """
    where = f"[{name}].{key}"
    if isinstance(cell, list):
        if not cell or not all(isinstance(item, str) for item in cell):
            raise RegistryError(
                f"{where}: an allowed-values cell is a non-empty list of strings"
            )
        return
    if not isinstance(cell, str):
        raise RegistryError(f"{where}: the cell is not a type, an allowed-values list or a string")
    if cell == "" or " " in cell:
        return  # untyped optional key: presence only
    descriptor = cell[:-1] if cell.endswith("?") else cell
    if descriptor in _SCALAR_TYPES:
        return
    if descriptor.startswith("ref:"):
        if not descriptor[len("ref:") :]:
            raise RegistryError(f"{where}: a ref: names a kind")
        return
    if descriptor.startswith("list[") and descriptor.endswith("]"):
        inner = descriptor[len("list[") : -1]
        if inner in _SCALAR_TYPES or (inner.startswith("ref:") and len(inner) > len("ref:")):
            return
        raise RegistryError(f"{where}: unknown list member type {inner!r}")
    raise RegistryError(f"{where}: unknown registry type {descriptor!r}")


def _compile_kind(name: str, row: dict) -> Kind:
    glob_cell = row.get("glob")
    if not isinstance(glob_cell, str):
        raise RegistryError(f"[{name}] has no glob cell")
    alternatives = _alternatives(glob_cell, f"[{name}]")
    patterns = tuple(glob_regex(_WORD_PLACEHOLDER_RE.sub("*", alt)) for alt in alternatives)

    ext = ".md"
    ext_match = _EXT_RE.search(alternatives[0].rsplit("/", 1)[-1])
    if ext_match:
        ext = ext_match.group(0)

    id_cell = row.get("id")
    id_re = None
    if isinstance(id_cell, str) and id_cell:
        try:
            # ASCII: \d matches only 0-9, so an Arabic-Indic or fullwidth
            # digit is no identifier digit (a finding of the widening).
            id_re = re.compile(id_cell, re.ASCII)
        except re.error as exc:
            raise RegistryError(f"[{name}]: bad id pattern {id_cell!r}: {exc}") from exc

    fm_cell = row.get("frontmatter", None)
    if isinstance(fm_cell, dict):
        fm_spec = fm_cell
        for fm_key, cell in fm_spec.items():
            _validate_type_cell(name, fm_key, cell)
    elif fm_cell is None or isinstance(fm_cell, str):
        fm_spec = None  # a string cell means no frontmatter to check
    else:
        raise RegistryError(f"[{name}]: frontmatter must be a table or a string")

    headings = tuple(row.get("headings", ()))
    forbid = tuple(re.compile(p) for p in row.get("forbid", ()))
    max_bytes = row.get("max_bytes")
    if max_bytes is not None and not isinstance(max_bytes, int):
        raise RegistryError(f"[{name}]: max_bytes must be an integer")
    fmt = row.get("format", "")
    if fmt not in ("", "toml", "json", "raw"):
        raise RegistryError(f"[{name}]: unknown format {fmt!r}")
    max_files = row.get("max_files")
    if max_files is not None and (not isinstance(max_files, int) or max_files < 1):
        raise RegistryError(f"[{name}]: max_files must be a positive integer")
    mint = str(row.get("mint", ""))
    group_re = str(row.get("group", ""))
    if mint:
        _check_mint(name, mint, group_re, id_re)
    elif "group" in row:
        raise RegistryError(f"[{name}]: a group cell without a mint")
    stem = str(row.get("stem", ""))
    if stem and stem not in STEMS:
        raise RegistryError(f"[{name}]: unknown stem scheme {stem!r}")
    return Kind(
        name=name,
        raw=row,
        patterns=patterns,
        raw_glob=glob_cell,
        id_re=id_re,
        dir_cell=str(row.get("dir", "")),
        ext=ext,
        fm_spec=fm_spec,
        headings=headings,
        max_bytes=max_bytes,
        forbid=forbid,
        tables=bool(row.get("tables", False)),
        mint=mint,
        group_re=group_re,
        fmt=fmt,
        max_files=max_files,
        lock=str(row.get("lock", "")),
        template=str(row.get("template", "")),
        stem=stem,
    )


def _compile_item(entry) -> Item:
    """One ``[[item]]`` row against the decided grammar (3.1)."""
    if not isinstance(entry, dict):
        raise RegistryError("[[item]] rows must be tables")
    where = f"[[item]] {entry.get('id', '')}"
    name = entry.get("id")
    if not isinstance(name, str) or not name:
        raise RegistryError(f"{where}: an item needs an id")
    pattern = entry.get("pattern")
    if not isinstance(pattern, str) or not pattern:
        raise RegistryError(f"{where}: an item needs a pattern")
    in_kind = entry.get("in")
    if not isinstance(in_kind, str) or not in_kind:
        raise RegistryError(f"{where}: an item needs the kind that defines it")
    mint = entry.get("mint")
    if not isinstance(mint, str) or not mint:
        raise RegistryError(f"{where}: an item needs a mint")
    group_re = str(entry.get("group", ""))
    try:
        compiled = re.compile(pattern, re.ASCII)
    except re.error as exc:
        raise RegistryError(f"{where}: bad pattern {pattern!r}: {exc}") from exc
    _check_mint(where, mint, group_re, compiled)
    return Item(
        name=name,
        raw_pattern=pattern,
        in_kind=in_kind,
        mint=mint,
        group_re=group_re,
        pattern=compiled,
    )


_MINT_N_RE = re.compile(r"\{n(?::[^{}]*)?\}")
_MINT_GROUP = "{group}"


def _render_mint(mint: str, group: str, n: int) -> str:
    """Render ``mint`` with the group and the sequence number."""
    out: list[str] = []
    index = 0
    while index < len(mint):
        if mint.startswith(_MINT_GROUP, index):
            out.append(group)
            index += len(_MINT_GROUP)
            continue
        if mint.startswith("{n", index):
            end = mint.find("}", index)
            if end < 0:
                raise RegistryError(f"mint {mint!r}: an unclosed {{n")
            spec = mint[index + 2 : end]
            out.append(format(n, spec[1:] if spec.startswith(":") else ""))
            index = end + 1
            continue
        out.append(mint[index])
        index += 1
    return "".join(out)


def _mint_source(mint: str, group_re: str) -> str:
    """A regex over the identifiers ``mint`` renders: named groups ``g`` and
    ``n`` split an identifier back into its group and number."""
    out: list[str] = []
    index = 0
    while index < len(mint):
        if mint.startswith(_MINT_GROUP, index):
            if not group_re:
                raise RegistryError(f"mint {mint!r}: a group place with no group cell")
            out.append(f"(?P<g>{group_re})")
            index += len(_MINT_GROUP)
            continue
        if mint.startswith("{n", index):
            end = mint.find("}", index)
            if end < 0:
                raise RegistryError(f"mint {mint!r}: an unclosed {{n")
            out.append(r"(?P<n>\d+)")
            index = end + 1
            continue
        out.append(re.escape(mint[index]))
        index += 1
    return "".join(out)


def _group_sample(source: str) -> str | None:
    """A string the group regex matches, for the compile-time render check.

    Handles the grammar the shipped rows use (literals, ``\\d``, character
    classes, the quantifiers ``+ * ? {k}``); ``None`` when it cannot, which
    leaves the render check unrunnable for that row, not failed.
    """
    out: list[str] = []
    index = 0
    length = len(source)
    while index < length:
        char = source[index]
        if char == "\\" and index + 1 < length:
            nxt = source[index + 1]
            if nxt == "d":
                atom = "1"
            elif nxt.isalnum():
                return None
            else:
                atom = nxt
            index += 2
        elif char == "[":
            end = source.find("]", index)
            if end < 0:
                return None
            body = source[index + 1 : end].lstrip("^")
            if body.startswith("A-Z"):
                atom = "A"
            elif body.startswith("a-z"):
                atom = "a"
            elif body.startswith("0-9"):
                atom = "1"
            elif body:
                atom = body[0]
            else:
                return None
            index = end + 1
        elif char.isalnum() or char in ".-":
            atom = char
            index += 1
        else:
            return None
        if index < length and source[index] == "+":
            index += 1
        elif index < length and source[index] == "?":
            index += 1
        elif index < length and source[index] == "{":
            end = source.find("}", index)
            if end < 0:
                return None
            try:
                count = int(source[index + 1 : end])
            except ValueError:
                return None
            atom = atom * count
            index = end + 1
        elif index < length and source[index] == "*":
            index += 1
        out.append(atom)
    sample = "".join(out)
    if re.fullmatch(source, sample):
        return sample
    return None


def _check_mint(name: str, mint: str, group_re: str, id_re: re.Pattern | None) -> None:
    """A ``mint`` that renders no identifier is a compile-time fault (5.1)."""
    if "{n" not in mint:
        raise RegistryError(f"[{name}]: mint {mint!r} renders no id; it has no {{n}}")
    if _MINT_GROUP in mint and not group_re:
        raise RegistryError(f"[{name}]: mint {mint!r} takes a group; the row has no group cell")
    if group_re and _MINT_GROUP not in mint:
        raise RegistryError(f"[{name}]: mint {mint!r} has no {{group}}; the row has a group cell")
    if group_re:
        try:
            re.compile(group_re)
        except re.error as exc:
            raise RegistryError(f"[{name}]: bad group pattern {group_re!r}: {exc}") from exc
    if id_re is None:
        return
    sample = _group_sample(group_re) if group_re else ""
    if group_re and sample is None:
        return  # the group grammar is beyond the sampler: nothing to render
    rendered = _render_mint(mint, sample, 1)
    if not id_re.fullmatch(rendered):
        raise RegistryError(
            f"[{name}]: mint {mint!r} renders {rendered!r}, "
            f"which matches no {name} id"
        )


def _ref_pattern(kinds: dict[str, Kind], target: str, items: dict | None = None) -> re.Pattern:
    """The syntax pattern of a ``ref:<kind>`` target (decision 8): a kind id
    row, an [[item]] pattern, or a constant."""
    kind = kinds.get(target)
    if kind is not None and kind.id_re is not None:
        return kind.id_re
    if items and target in items:
        return items[target].pattern
    constant = _CONSTANT_REF_PATTERNS.get(target)
    if constant is not None:
        return re.compile(constant, re.ASCII)
    raise RegistryError(f"ref:{target}: a kind with no id row and no constant pattern")


# -------------------------------------------------------------- the kinds ---

def kind_of(rel: str) -> str | None:
    """The kind of a project-relative POSIX path: a kind's name, ``"_unknown"``
    under an artifact directory with no matching kind, ``None`` outside the
    artifact directories (records, ``factory.toml``, ``local/``) and for the
    ``_outside`` paths, which are no artifact."""
    registry_ = registry()
    posix = Path(rel).as_posix()
    if posix.startswith("./"):
        posix = posix[2:]
    parts = posix.split("/")
    if len(parts) < 2 or parts[0] != ".factory":
        return None
    if any(pattern.fullmatch(posix) for pattern in registry_.outside):
        return None
    if parts[1] not in registry_.territory:
        return None
    for name, kind in registry_.kinds.items():
        if any(pattern.fullmatch(posix) for pattern in kind.patterns):
            return name
    return "_unknown"


def path_for(ident: str) -> tuple[str, str] | None:
    """``(kind, rel)`` an identifier derives to, or None for an unknown shape.

    A stem kind is skipped: its ``id`` cell matches any text, so it would
    derive a path for every identifier and answer first (plan 3.2). A stem
    kind's file is found by its path, whose id :func:`load_artifact` and the
    catalogue read with :meth:`Kind.id_of`."""
    registry_ = registry()
    for name, kind in registry_.kinds.items():
        if kind.stem:
            continue
        rel = kind.expected_rel(ident)
        if rel is not None:
            return name, rel
    return None


def item_rel(root, ident: str) -> tuple[str, str, str | None] | None:
    """``(item, the kind of its files, the defining file)`` when ``ident``
    matches an ``[[item]]`` pattern (ORCH-125): ``vsdd path`` answers the
    item's name as ``kind`` and the path of the file whose heading defines
    it, ``None`` for that path when no heading does. ``None`` for an
    identifier that matches no item, where today's answer stands."""
    for item in (registry().items or {}).values():
        if item.pattern is not None and item.pattern.fullmatch(ident):
            rel = None
            if root is not None:
                known = _items_in_tree(root, tree_rels(root))
                found = known.get(item.name, {}).get(ident)
                rel = found[0] if found else None
            return item.name, item.in_kind, rel
    return None


def load_artifact(root, ident_or_rel) -> Artifact:
    """Read one artifact by identifier or by project-relative path."""
    root = Path(root)
    registry_ = registry()
    given = str(ident_or_rel)
    if given.startswith(".factory"):
        rel = Path(given).as_posix()
        kind_name = kind_of(rel)
        if kind_name in (None, "_unknown"):
            raise ArtifactError(f"{rel} matches no artifact kind")
    else:
        hit = path_for(given)
        if hit is None:
            raise ArtifactError(f"no artifact kind matches identifier {given!r}")
        kind_name, rel = hit
    path = root / rel
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ArtifactError(f"cannot read {rel}: {exc}") from exc
    try:
        frontmatter, body = split_frontmatter(text)
    except FrontmatterError as exc:
        raise ArtifactError(f"{rel}: {exc}") from exc
    kind = registry_.kinds[kind_name]
    # Kind.id_of is the one reader of an id from a path (a widening finding:
    # preferring the frontmatter id here gave ux-overview's `id: UX-MAIN` one
    # name in `list` and another in load_artifact). The stem stands in for a
    # row with no id cell, never the frontmatter's id; the rel always matches
    # the kind's patterns, so id_of answers, the stem when the row has no id
    # cell.
    ident = kind.id_of(rel) or path.stem
    return Artifact(kind=kind_name, id=str(ident), rel=rel, frontmatter=frontmatter, body=body)


# ---------------------------------------------------------------- checking ---

def _type_problem(spec: object, value, key: str) -> str | None:
    """One key against its registry type cell; None when it passes."""
    if isinstance(spec, list):
        if value is None and "" in spec:
            return None  # a value list holding "" is optional
        if value not in spec:
            return f"{key} must be one of {'|'.join(str(s) for s in spec)}, got {value!r}"
        return None
    descriptor = str(spec)
    if descriptor == "" or " " in descriptor:
        return None  # untyped optional key: presence only
    optional = descriptor.endswith("?")
    base = descriptor[:-1] if optional else descriptor
    if value is None:
        return None if optional else f"{key} is required"
    if base == "str":
        if not isinstance(value, str):
            return f"{key} must be a string, got {type(value).__name__}"
    elif base == "int":
        if isinstance(value, bool) or not isinstance(value, int):
            return f"{key} must be an integer, got {type(value).__name__}"
    elif base == "bool":
        if not isinstance(value, bool):
            return f"{key} must be true or false, got {value!r}"
    elif base == "date":
        if not hasattr(value, "year"):
            return f"{key} must be a date (YYYY-MM-DD), got {value!r}"
    elif base.startswith("ref:"):
        if not isinstance(value, str):
            return f"{key} must be a {base} identifier, got {type(value).__name__}"
    elif base.startswith("list["):
        inner = base[len("list[") : -1]
        if value == "" and optional:
            return None  # the flat empty form of an optional list
        if not isinstance(value, list):
            return f"{key} is a list: write {key}: [A, B] on one line, [] for none"
        for item in value:
            inner_problem = _type_problem(inner, item, key)
            if inner_problem:
                return inner_problem
    else:
        return f"{key}: unknown registry type {descriptor!r}"
    return None


def _ref_targets(kind: Kind) -> list[tuple[str, str]]:
    """``(key, target_kind)`` for every ``ref:`` and ``list[ref:...]`` cell."""
    out: list[tuple[str, str]] = []
    for key, spec in (kind.fm_spec or {}).items():
        if not isinstance(spec, str) or spec == "" or " " in spec:
            continue
        base = spec[:-1] if spec.endswith("?") else spec
        if base.startswith("list[ref:"):
            out.append((key, base[len("list[ref:") : -1]))
        elif base.startswith("ref:"):
            out.append((key, base[len("ref:") :]))
    return out


def _required_key_missing(kind: Kind, key: str) -> bool:
    """The registry cell marks ``key`` required (typed, no ``?``); an
    allowed-values list is optional when it holds ``""``."""
    cell = (kind.fm_spec or {}).get(key)
    if isinstance(cell, list):
        return "" not in cell
    if not isinstance(cell, str) or cell == "" or " " in cell:
        return False
    return not cell.endswith("?")


def _check_identity(kind: Kind, rel: str, frontmatter: dict) -> list[Problem]:
    if kind.id_re is None:
        return []
    problems: list[Problem] = []
    ident = frontmatter.get("id")
    if ident is None:
        if _required_key_missing(kind, "id"):
            problems.append(
                Problem(rel, "id_mismatch", f"{rel}: no id in the frontmatter", "error")
            )
        return problems
    ident = str(ident)
    expected = kind.expected_rel(ident)
    if expected is None:
        if kind.stem:
            # a stem kind's id cell matches any text: the only way the path
            # is missing is the name limit (plan D6)
            over = len((STEMS[kind.stem](ident) + kind.ext).encode("utf-8")) > 255
            detail = (
                f"{ident!r} has no path: its file name passes 255 bytes"
                if over
                else f"{ident!r} carries no key the {kind.name} path scheme encodes"
            )
        else:
            detail = (
                f"{ident!r} does not match the {kind.name} identifier pattern "
                f"{kind.id_re.pattern!r}"
            )
        problems.append(Problem(rel, "id_mismatch", detail, "error"))
    elif Path(rel).as_posix() in kind.alternate_rels(ident):
        pass  # a second place the kind's glob cell names for the same id
    elif expected != Path(rel).as_posix():
        problems.append(
            Problem(
                rel,
                "id_mismatch",
                f"a {kind.name} with id {ident} belongs at {expected}, not {rel}",
                "error",
            )
        )
    return problems


def _fence_run(stripped: str) -> tuple[str, int] | None:
    """The line's leading run of a fence marker as ``(character, length)``
    when it holds three or more of one marker — a backtick or a tilde —
    else ``None``: both fence spellings the export grammar and
    ``story_unit.acs`` already read, opened by three or more of one
    marker and closed by a run of the same marker at least as long
    (CommonMark's rule; finding WB-catalogue-1)."""
    if not stripped:
        return None
    first = stripped[0]
    if first not in "`~":
        return None
    run = len(stripped) - len(stripped.lstrip(first))
    if run < 3:
        return None
    return first, run


def heading_lines(body: str) -> list[tuple[int, int, str]]:
    """The ``(index, level, text)`` of the heading lines outside code
    fences: the library's one public walker, whose line indices the
    flags-jobs judge (:func:`vsdd.flags.tree_checks.headed`) and the plan
    checks' walk read, and whose ``(level, text)`` pairs :func:`_headings`
    answers (ORCH-259; the walkers it ends, WR-flags-jobs-6,
    WR-flags-jobs-C1-2, WR-flags-plan-8). A code fence opens with three
    or more of one marker, backtick or tilde, and closes with a run of
    the same marker at least as long, so a heading inside a fence of
    either spelling is no heading (WB-catalogue-1). The index is the
    line's own, counted from the body's start."""
    found: list[tuple[int, int, str]] = []
    fenced = False
    opener = ("`", 3)
    for index, line in enumerate(body.splitlines()):
        stripped = line.strip()
        run = _fence_run(stripped)
        if fenced:
            if run is not None and run[0] == opener[0] and run[1] >= opener[1]:
                fenced = not fenced
            continue
        if run is not None:
            fenced = not fenced
            opener = run
            continue
        # `fenced` is off here; the row's text is also the pinned form of
        # the heading-needs-a-space break row of flags_jobs_breaks.json.
        if fenced or not stripped.startswith("#"):
            continue
        level = len(stripped) - len(stripped.lstrip("#"))
        text = stripped[level:].strip()
        if text:
            found.append((index, level, text))
    return found


def _headings(body: str) -> list[tuple[int, str]]:
    """``(#, text)`` of the heading lines outside code fences: the
    :func:`heading_lines` walker's ``(level, text)`` projection, unchanged
    in what it answers (ORCH-259)."""
    return [(level, text) for _index, level, text in heading_lines(body)]


#: A body line is at most this many characters (topics/artifact-rules.md,
#: Size caps; decision 10 makes an over-long line a ``size_cap``).
LINE_LIMIT = 1000


def _line_problem(kind: Kind, rel: str, body: str) -> list[Problem]:
    """Body lines over ``LINE_LIMIT`` characters are a ``size_cap``."""
    if kind.max_bytes is None:
        return []
    over = [
        (number, len(line))
        for number, line in enumerate(body.splitlines(), start=1)
        if len(line) > LINE_LIMIT
    ]
    if not over:
        return []
    # The number is the body's own, counted from the end of the front
    # matter: the message says "body line" so it is not read as the file's.
    first, size = over[0]
    more = "" if len(over) == 1 else f" ({len(over)} lines are over)"
    pronoun = "it" if len(over) == 1 else "them"
    return [
        Problem(
            rel,
            "size_cap",
            f"{rel} body line {first} is {size:,} characters; "
            f"a body line is at most {LINE_LIMIT:,}{more}. Break {pronoun} or split the file.",
            "error",
        )
    ]


def _size_problem(kind: Kind, rel: str, text: str, config, old_size) -> list[Problem]:
    return _cap_problem(kind, rel, len(text.encode("utf-8")), config, old_size)


def _cap_problem(kind: Kind, rel: str, size: int, config, old_size) -> list[Problem]:
    cap = kind.max_bytes
    if cap is None:
        return []
    data = getattr(config, "data", config) or {}
    caps = data.get("caps", {}) if isinstance(data, dict) else {}
    # A waiver names the path with or without the `.factory/` prefix: the
    # spec's example is relative to the state directory (finding S3R-21).
    inside_state = rel[len(".factory/") :] if rel.startswith(".factory/") else rel
    for pattern in caps.get("waived", []) if isinstance(caps, dict) else []:
        compiled = glob_regex(str(pattern))
        if compiled.fullmatch(rel) or (inside_state != rel and compiled.fullmatch(inside_state)):
            return []
    raised = caps.get(kind.name)
    if isinstance(raised, int) and raised > 0:
        cap = raised  # the validated value is the cap (finding SL1-49)
    if size <= cap or (old_size is not None and size <= old_size):
        return []
    return [
        Problem(
            rel,
            "size_cap",
            f"{rel} would be {size:,} bytes; the cap is {cap:,}. Make the file smaller or split it.",
            "error",
        )
    ]


def _check_criteria(rel: str, frontmatter: dict, body: str) -> list[Problem]:
    problems: list[Problem] = []
    seen: dict[str, int] = {}
    contracts = contracts_listed(frontmatter)
    acs: list[tuple[str, str]] = []
    for level, text in _headings(body):
        if level != 3:
            continue
        if not text.startswith("AC-"):
            continue
        match = _AC_HEADING_RE.match(text)
        if match:
            acs.append((match.group(1), match.group(2) or ""))
        else:
            # `### AC-1: Title (...)` escapes both the contract check and the
            # uniqueness check silently, so it is flagged outright. The
            # reason names what the line holds beyond the form — words
            # between the id and the bracket, a square bracket for the round
            # one, words after the bracket — and that the heading line ends
            # with the bracket, and gives the heading as it must read: the
            # id and the first of the line's contract tokens the story's
            # contracts list holds, so following the advice answers no
            # second refusal (ORCH-1462: the refusal a story-writer can
            # follow on the first turn, after nineteen writes the base's
            # words could not cure).
            loose = _AC_LOOSE_HEAD_RE.match(text)
            heading = "AC-N"
            beyond = text
            faults: list[str] = []
            listed = [str(item) for item in contracts] if contracts else []
            if loose is not None:
                heading = loose.group(1)
                beyond = text[len(loose.group(1)):]
                named = next(
                    (token for token in _CONTRACT_TOKEN_RE.findall(beyond)
                     if token in listed),
                    "",
                )
                if named:
                    heading = f"{heading} ({named})"
                elif listed:
                    # the line holds no contract the story lists: the reason
                    # says so and the advised heading carries the story's
                    # contract — or one of them, where the story lists
                    # several — so writing the advice answers no second
                    # refusal (the pass's (G6); 540 of the round's 1,852
                    # twice-refused advices)
                    faults.append("the line names none of the story's "
                                  f"contracts ({', '.join(listed)})")
                    heading = (f"{heading} ({listed[0]})" if len(listed) == 1
                               else f"{heading} (one of {', '.join(listed)})")
                if "(" in beyond or "[" in beyond:
                    # a bracket fault is named only where the line holds a
                    # bracket, and the tail is computed from a bracket the
                    # line holds (the pass's (G6))
                    head = beyond.split("(", 1)[0].split("[", 1)[0].strip()
                    if head:
                        faults.append(f"the words {head!r} stand between the "
                                      "id and the bracket")
                    if "[" in beyond:
                        faults.append("the bracket is a square one, where the "
                                      "form takes a round one")
                    tail = (beyond.rpartition(")")[2] if ")" in beyond
                            else beyond.rpartition("]")[2])
                    if tail.strip():
                        faults.append(
                            f"the words {tail.strip()!r} follow the bracket")
                else:
                    # a line with no bracket: the reason names the missing
                    # form and the words after the id, once — no bracket
                    # named where the line holds none
                    faults.append("the line holds no '(<contract>)' after "
                                  "the id")
                    if beyond.strip():
                        faults.append(f"the words {beyond.strip()!r} "
                                      "follow the id")
                closing = (" The heading line ends with the bracket; the "
                           "criterion's words go on the next line. Write "
                           f"the heading alone as '### {heading}'.")
            else:
                # an id without a number: the reason says so, and the advice
                # is the form, not a literal the rule refuses (the pass's
                # (G6); 1,312 of the twice-refused advices were '### AC-N')
                fault_id = text.split(":", 1)[0].strip()
                faults.append(f"the id {fault_id!r} holds no number")
                closing = (" The heading line ends with the bracket; the "
                           "criterion's words go on the next line.")
            reason = "; ".join(faults)
            problems.append(
                Problem(
                    rel,
                    "criterion_contract",
                    f"{text!r} is not an '### AC-N (<contract>)' heading"
                    + (f": {reason}." if reason else ".")
                    + closing,
                    "error",
                )
            )
    for name, _paren in acs:
        seen[name] = seen.get(name, 0) + 1
    for name, count in sorted(seen.items()):
        if count > 1:
            problems.append(
                Problem(
                    rel,
                    "criterion_contract",
                    f"{name} appears {count} times; acceptance criteria are unique",
                    "error",
                )
            )
    if contracts:
        listed = [str(item) for item in contracts]
        for name, paren in acs:
            tokens = _CONTRACT_TOKEN_RE.findall(paren)
            if not any(token in listed for token in tokens):
                problems.append(
                    Problem(
                        rel,
                        "criterion_contract",
                        f"{name} names none of the story's contracts ({', '.join(listed)})",
                        "error",
                    )
                )
    return problems


def _check_tables(kind: Kind, rel: str, body: str) -> list[Problem]:
    problems: list[Problem] = []
    rows: list[int] = []
    fenced = False
    opener = ("`", 3)
    for line in body.splitlines():
        stripped = line.strip()
        run = _fence_run(stripped)  # WB-catalogue-1: the walker's fence grammar
        if fenced:
            if run is not None and run[0] == opener[0] and run[1] >= opener[1]:
                fenced = not fenced
            continue
        if run is not None:
            fenced = not fenced
            opener = run
            continue
        if fenced:
            continue
        is_row = stripped.startswith("|") and stripped.endswith("|")
        if not is_row:
            if rows:
                header_cells = rows[0]
                for index, cells in enumerate(rows[1:], start=1):
                    if cells != header_cells:
                        problems.append(
                            Problem(
                                rel,
                                "table_malformed",
                                f"table row {index} has {cells} cells; its header has {header_cells}",
                                "error",
                            )
                        )
                rows = []
            continue
        inner = stripped[1:-1]
        rows.append(len(inner.split("|")))
    if rows:
        header_cells = rows[0]
        for index, cells in enumerate(rows[1:], start=1):
            if cells != header_cells:
                problems.append(
                    Problem(
                        rel,
                        "table_malformed",
                        f"table row {index} has {cells} cells; its header has {header_cells}",
                        "error",
                    )
                )
    return problems


def check_text(
    rel,
    text: str,
    *,
    config,
    references=None,
    old_size: int | None = None,
    items=None,
    root=None,
) -> list[Problem]:
    """The write-time check of one project-relative POSIX path.

    ``references`` is a project root: give it to also report
    ``dangling_reference`` for references to identified kinds and items.
    ``items`` may carry the identifiers the tree defines, per item id, so the
    reference check need not scan the tree again; it is computed when None.
    ``root`` is the project root, accepted for the callers that hold one
    (the per-file check weighs the file's shape only; the empty repository's
    minimum is the status surfaces' judgement, ORCH-374 part 4, r3-C1-1).
    """
    rel = Path(rel).as_posix()
    registry_ = registry()
    kind_name = kind_of(rel)
    if kind_name is None:
        return []
    if kind_name == "_unknown":
        severity = "error" if registry_.unknown_policy == "block" else "warning"
        return [
            Problem(
                rel,
                "unknown_artifact_path",
                f"{rel} is under the state directory but matches no artifact kind",
                severity,
            )
        ]
    kind = registry_.kinds[kind_name]
    problems: list[Problem] = []

    if kind.fmt == "toml" or kind.fmt == "json":
        # D4: the body must parse; size and line limits still apply.
        problems.extend(_parse_problem(kind, rel, text))
        frontmatter, body = {}, text
    elif kind.fmt == "raw":
        # D4: a raw file is checked for its size only.
        problems.extend(_size_problem(kind, rel, text, config, old_size))
        return problems
    elif kind.fm_spec is None:
        frontmatter, body = {}, text
    else:
        try:
            frontmatter, body = split_frontmatter(text)
        except FrontmatterError as exc:
            problems.append(Problem(rel, "frontmatter_invalid", str(exc), "error"))
            frontmatter, body = {}, text
        else:
            problems.extend(_check_frontmatter_keys(kind, rel, frontmatter))
        problems.extend(_check_flat_frontmatter(kind, rel, text))
        problems.extend(_check_identity(kind, rel, frontmatter))

    problems.extend(_check_required_headings(kind, rel, body))
    problems.extend(_check_criteria_if_any(kind, rel, frontmatter, body))
    if kind_name == "story":
        # The written story's stage-method keys against the shipped lists
        # (ORCH-526), read beside the frontmatter's key check: the
        # write-time rule, `vsdd validate` and the plan gate answer alike
        # from this one home, and no story is judged twice.
        from ..rules.artifacts import story_method_problems

        problems.extend(story_method_problems(rel, text))
    problems.extend(_size_problem(kind, rel, text, config, old_size))
    problems.extend(_line_problem(kind, rel, body))
    problems.extend(_check_forbidden(kind, rel, body))
    problems.extend(_check_item_headings(registry_, kind, rel, body))
    if kind.tables:
        problems.extend(_check_tables(kind, rel, body))
    if kind_name == "toolchain":
        # ORCH-199: a toolchain file the apply would refuse is refused at
        # the write and reported by validate, by the apply's own check —
        # one function, read here, not a copy.
        problems.extend(_toolchain_problems(rel, text))
        # ORCH-374, part 4, r3-C1-1 way (b): the empty-repository minimum is
        # a project-level judgement, asked by `vsdd validate`, by status and
        # by the spec gate's S-VALID — never a problem of this per-file
        # check, so the opening flush never refuses a file the write took.
    problems.extend(
        _check_references(registry_, kind, rel, frontmatter, references, items)
    )
    return problems


def _toolchain_problems(rel: str, text: str) -> list[Problem]:
    from .toolchain import file_refusal

    refusal = file_refusal(text)
    if not refusal:
        return []
    return [Problem(rel, "toolchain_refused", refusal, "error")]


def _parse_problem(kind: Kind, rel: str, text: str) -> list[Problem]:
    """D4: a ``toml`` or ``json`` body that does not parse is a fault."""
    try:
        if kind.fmt == "toml":
            import tomllib

            tomllib.loads(text)
        else:
            import json

            json.loads(text)
    except ValueError as exc:
        return [
            Problem(
                rel,
                "frontmatter_invalid",
                f"{rel} is not sound {kind.fmt.upper()}: {exc}",
                "error",
            )
        ]
    return []


_FLAT_LINE_LIMIT = 200


def _flat_block_list_key(lines: list[str]) -> str:
    """The key of the nearest line above that is a ``key:`` line with an
    empty value, for the flat check's list hint (ORCH-169); the literal
    ``key`` where there is none."""
    for above in reversed(lines):
        match = re.match(r"\s*([A-Za-z0-9_.-]+):\s*$", above)
        if match:
            return match.group(1)
    return "key"


def _check_flat_frontmatter(kind: Kind, rel: str, text: str) -> list[Problem]:
    """D6: for a row with a template, the frontmatter block is flat: a line
    over 200 characters, or one starting with a space or a dash (a nested
    map, a multi-line value, a block list), is ``frontmatter_invalid``."""
    if not kind.template:
        return []
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return []
    problems: list[Problem] = []
    for number, line in enumerate(lines[1:], start=2):
        if line.strip() == "---":
            break
        if len(line) > _FLAT_LINE_LIMIT:
            problems.append(
                Problem(
                    rel,
                    "frontmatter_invalid",
                    f"{rel} frontmatter line {number} is {len(line)} characters; "
                    f"at most {_FLAT_LINE_LIMIT}.",
                    "error",
                )
            )
        elif line.startswith(" ") or line.startswith("-"):
            message = (
                f"{rel} frontmatter line {number} is not a flat key: value line "
                "(no nested maps, no multi-line values)."
            )
            if line.startswith("-"):
                # A block list under its key is how a writer writes a list the
                # subset takes on one line (ORCH-169): name the flat form.
                message += (
                    " A list is written on its key's line: "
                    f"{_flat_block_list_key(lines[: number - 1])}: [A, B]."
                )
            problems.append(
                Problem(
                    rel,
                    "frontmatter_invalid",
                    message,
                    "error",
                )
            )
    return problems


def _check_frontmatter_keys(kind: Kind, rel: str, frontmatter: dict) -> list[Problem]:
    problems: list[Problem] = []
    spec = kind.fm_spec or {}
    for key in frontmatter:
        if key not in spec:
            problems.append(
                Problem(
                    rel,
                    "frontmatter_invalid",
                    f"{key}: unknown key for a {kind.name}",
                    "error",
                )
            )
    for key, cell in spec.items():
        present = key in frontmatter
        value = frontmatter.get(key)
        if not present and _required_key_missing(kind, key):
            problems.append(Problem(rel, "frontmatter_invalid", f"{key} is required", "error"))
            continue
        if present:
            problem = _type_problem(cell, value, key)
            if problem:
                problems.append(Problem(rel, "frontmatter_invalid", problem, "error"))
    return problems


def _check_required_headings(kind: Kind, rel: str, body: str) -> list[Problem]:
    level_two = {text for level, text in _headings(body) if level == 2}
    problems: list[Problem] = []
    for heading in kind.headings:
        if heading not in level_two:
            problems.append(
                Problem(rel, "heading_missing", f"no '## {heading}' heading", "error")
            )
    return problems


def _check_criteria_if_any(kind: Kind, rel: str, frontmatter: dict, body: str) -> list[Problem]:
    if "Acceptance criteria" not in kind.headings:
        return []
    return _check_criteria(rel, frontmatter, body)


def _check_forbidden(kind: Kind, rel: str, body: str) -> list[Problem]:
    problems: list[Problem] = []
    for pattern in kind.forbid:
        match = pattern.search(body)
        if match:
            problems.append(
                Problem(
                    rel,
                    "forbidden_pattern",
                    f"{rel} holds the forbidden pattern {pattern.pattern!r}",
                    "error",
                )
            )
    return problems


def _mint_example(mint: str, group: str = "<GROUP>") -> str:
    """A ``mint`` cell rendered with its lowest ``n`` (1): the example form
    a refusal and a method name. ``group`` stands in for a ``{group}``
    cell."""
    try:
        return mint.format(n=1, group=group)
    except (KeyError, IndexError, ValueError):
        return ""


def _article(name: str) -> str:
    return "an" if name[:1].lower() in "aeiou" else "a"


#: The two sections of the item-holding kinds that hold no item: the
#: glossary, named by the ``[domain-spec]`` row's lifecycle sentence, and
#: the interfaces supplement, named by requirements.md's step. Their files
#: are not read by :func:`_check_item_headings`.
_ITEMLESS_SECTIONS = frozenset({("domain-spec", "glossary"), ("supplement", "interfaces")})

#: A heading whose text before the colon is one word that ends in a hyphen
#: followed by digits and dots (``cap-1``, ``CAP-1.00.001``, ``E-AUTH-1``,
#: in any case) reads as an item identifier gone wrong; a word that ends
#: otherwise (``OAuth2``, ``IPv6``) and a heading with no colon or several
#: words before the colon stay prose.
_IDENTIFIERISH = re.compile(r"\S+-[0-9.]*[0-9][0-9.]*$")


def _check_item_headings(registry_: Registry, kind: Kind, rel: str, body: str) -> list[Problem]:
    """ORCH-124: in a kind that holds items, a level-2 heading that reads as
    an identifier yet matches no item pattern of the kind is an
    ``id_mismatch`` — the registry's reader would skip it as prose, and a
    file of headings the tool cannot see defines nothing. A section that
    holds no item is not read."""
    items = [item for item in (registry_.items or {}).values() if item.in_kind == kind.name]
    if not items:
        return []
    if (kind.name, Path(rel).stem) in _ITEMLESS_SECTIONS:
        return []
    forms = ", ".join(_mint_example(item.mint, "<AREA>") for item in items)
    problems: list[Problem] = []
    for level, heading in _headings(body):
        if level != 2:
            continue
        ident, sep, _title = heading.partition(":")
        ident = ident.strip()
        if not sep or not _IDENTIFIERISH.fullmatch(ident):
            continue
        if any(item.pattern.fullmatch(ident) for item in items):
            continue
        problems.append(
            Problem(
                rel,
                "id_mismatch",
                f"{ident!r} is no item identifier of a {kind.name} file; its items are {forms}",
                "error",
            )
        )
    return problems


def _form_clause(item, target_kind) -> str:
    """The ``; a capability is written like CAP-001 ...`` clause of a
    malformed reference (ORCH-125): the form the registry mints, and where
    the identifiers of an item live."""
    if item is not None:
        form = _mint_example(item.mint, "<AREA>")
        if form:
            return (
                f"; {_article(item.name)} {item.name} is written like {form} "
                f"and is a heading of a {item.in_kind} file"
            )
    if target_kind is not None:
        form = ""
        if target_kind.group_re:
            sample = _group_sample(target_kind.group_re)
            if sample is not None:
                form = _mint_example(target_kind.mint, sample)
        else:
            form = _mint_example(target_kind.mint)
        if not form and target_kind.id_re is not None:
            form = target_kind.id_re.pattern
        if form:
            return f"; {_article(target_kind.name)} {target_kind.name} is written like {form}"
    return ""


def _check_references(
    registry_: Registry,
    kind: Kind,
    rel: str,
    frontmatter: dict,
    references,
    items=None,
) -> list[Problem]:
    """D12: every reference is checked for existence when ``references`` is
    given — a kind's file by its derived path, an item by its heading."""
    problems: list[Problem] = []
    for key, target in _ref_targets(kind):
        pattern = _ref_pattern(registry_.kinds, target, registry_.items)  # compiled clean above
        optional = str((kind.fm_spec or {}).get(key, "")).endswith("?")
        value = frontmatter.get(key)
        if value == "" and optional:
            continue  # the flat empty form of an optional reference: no target
        values = value if isinstance(value, list) else ([] if value is None else [value])
        item = registry_.items.get(target) if registry_.items else None
        target_kind = registry_.kinds.get(target)
        for entry in values:
            ident = str(entry)
            if not pattern.fullmatch(ident):
                problems.append(
                    Problem(
                        rel,
                        "reference_malformed",
                        f"{key}: {ident!r} is not a well-formed {target} identifier"
                        + _form_clause(item, target_kind),
                        "error",
                    )
                )
                continue
            if references is None:
                continue
            if target_kind is not None and target_kind.id_re is not None:
                expected = target_kind.expected_rel(ident)
                if expected is not None and not os.path.exists(
                    Path(references) / expected
                ):
                    problems.append(
                        Problem(
                            rel,
                            "dangling_reference",
                            f"{key}: {ident} does not exist ({expected})",
                            "error",
                        )
                    )
            elif item is not None:
                if isinstance(items, dict):
                    defined = set(items.get(item.name, ()))
                else:
                    defined = set(_items_in_tree(references, tree_rels(references)).get(item.name, ()))
                if ident not in defined:
                    problems.append(
                        Problem(
                            rel,
                            "dangling_reference",
                            f"{key}: {ident} is defined by no {item.in_kind} file",
                            "error",
                        )
                    )
    return problems


# ------------------------------------------------------------------ trees ---

#: The heading reader's public name (plan widen/wave-3/flags-plan.md 2):
#: F-CHOICE reads a decision record's headings through it and copies none of
#: it. spikes's ``_check_identity`` branch, flags-plan's alias: another
#: statement of the file.
headings = _headings


def criteria(body: str) -> list[tuple[str, tuple[str, ...]]]:
    """The acceptance criteria of a story body: ``(AC-N, identifiers)`` for
    each ``### AC-N (...)`` heading, the identifiers named in its
    parentheses. Read with this module's own heading reader; never raises."""
    found: list[tuple[str, tuple[str, ...]]] = []
    for level, text in _headings(body):
        if level != 3:
            continue
        match = _AC_HEADING_RE.match(text)
        if match is None:
            continue
        paren = match.group(2) or ""
        idents = tuple(token.strip() for token in paren.split(",") if token.strip())
        found.append((match.group(1), idents))
    return found


def is_contract_id(piece: str) -> bool:
    """True when *piece* is an identifier of the contract kind: the registry's
    own id form, a full match (ORCH-635). The one home of the predicate that
    decides whether a piece of an ``### AC-<N> (...)`` heading's parenthesis
    is a contract id or a remark — ``criteria_unread`` and the plan gate's
    citation check (``gates.gate_plan._p_cite``) both read it, so the two
    answers cannot drift apart."""
    kind = registry().kinds.get("contract")
    id_re = getattr(kind, "id_re", None)
    return bool(id_re is not None and id_re.fullmatch(piece))


def contracts_listed(frontmatter: dict) -> list[str]:
    """A story's ``contracts`` value, as the readers read it: the list itself
    when the frontmatter holds one, and for a non-empty string the base's
    comma cut — each piece stripped, the empty ones dropped, as
    :func:`criteria` cuts a heading's parenthesis — where a piece made of
    two or more whole tokens of the heading's pattern (_CONTRACT_TOKEN_RE)
    parted by white space or semicolons is cut further and names each of
    them, and any other piece is read whole. The one home of the reading,
    shared by the write judge (:func:`_check_criteria`) and
    :func:`criteria_unread`, so a ``contracts`` given as one string is never
    a list of its characters (r2-C1-4; fix-plan-schedule-loop-r2-C2-1) and
    never one long id when it holds two (co-final-product-36-C1-1,
    co-final-product-36-C2-1); the further cut is the narrow one of
    co-final-product-70-r2 (ORCH-969), so no id is read out of a longer run
    of characters and a string with no token keeps the base's answer."""
    raw = frontmatter.get("contracts")
    if isinstance(raw, list):
        return [str(one) for one in raw]
    if isinstance(raw, str) and raw.strip():
        out: list[str] = []
        for piece in (one.strip() for one in raw.split(",")):
            if not piece:
                continue
            parts = _CONTRACT_STRING_SEPARATOR_RE.split(piece)
            if len(parts) > 1 and all(_CONTRACT_TOKEN_RE.fullmatch(part) for part in parts):
                out.extend(parts)
            else:
                out.append(piece)
        return out
    return []


def criteria_unread(frontmatter: dict, body: str, *, tests_stage: bool) -> list[tuple[str, str]]:
    """What the plan gate cannot read in a story's criteria, as ``(code,
    sentence)``: the one definition the story's own gate, ``vsdd validate``
    and P-COVER's sentence share (ORCH-615, ORCH-635). ``criteria`` above is
    the reader; this answers when it reads nothing a gate can hold. Reads the
    headings as ``criteria`` does, by :func:`_headings` and
    ``_AC_HEADING_RE``; never raises.

    ``no_criterion`` — the story's kind has a tests stage and the body holds
    no ``### AC-<N>`` heading at all; the sentence names the form that cures
    it. ``not_an_id`` — a piece of an ``### AC-<N> (...)`` heading's
    parenthesis (cut as ``criteria`` cuts it, at the comma, stripped) that is
    no identifier of the contract kind: the parenthesis holds contract ids and
    nothing else, and a criterion that traces to no contract is headed
    ``### AC-<N>`` alone."""
    heads: list = []
    for level, text in _headings(body):
        if level != 3:
            continue
        match = _AC_HEADING_RE.match(text)
        if match is not None:
            heads.append(match)
    out: list[tuple[str, str]] = []
    for match in heads:
        for piece in [one.strip() for one in (match.group(2) or "").split(",") if one.strip()]:
            if not is_contract_id(piece):
                out.append((
                    "not_an_id",
                    f'the heading of {match.group(1)} holds "{piece}" in its parenthesis, which is '
                    f"no contract id: write `### {match.group(1)}` alone for a criterion that traces to no contract",
                ))
    if tests_stage and not heads:
        listed = contracts_listed(frontmatter)
        if listed:
            out.append((
                "no_criterion",
                f"the story lists {', '.join(listed)} and holds no criterion heading: a criterion "
                f"is written `### AC-<N> ({listed[0]})` on a line of its own, its outcome on the lines below",
            ))
        else:
            out.append((
                "no_criterion",
                "the story holds no criterion heading: a criterion that traces to no contract is "
                "written `### AC-<N>` alone on a line of its own, its outcome on the lines below",
            ))
    return out


def defined_items(text: str, kind: str) -> list[tuple[str, str]]:
    """``(id, title)`` for each item a file body defines: a level-2 heading
    ``## <id>: <title>`` whose item's ``in`` kind is ``kind`` (or whose item
    id is ``kind``)."""
    registry_ = registry()
    wanted = [
        item
        for item in (registry_.items or {}).values()
        if item.in_kind == kind or item.name == kind
    ]
    if not wanted:
        return []
    out: list[tuple[str, str]] = []
    for level, heading in _headings(text):
        if level != 2:
            continue
        ident, sep, title = heading.partition(":")
        ident = ident.strip()
        for item in wanted:
            if item.pattern.fullmatch(ident):
                out.append((ident, title.strip() if sep else ""))
                break
    return out


def _items_in_tree(root, rels: list[str], problems=None) -> dict[str, dict[str, list[str]]]:
    """Every item the files under ``root`` define: ``item id -> id -> paths``.
    Only the files of ``rels`` are read. A file of an item-defining kind that
    cannot be read or decoded is reported as an ``unreadable`` problem when
    ``problems`` is a list and the file is not one the caller reads itself;
    no guess is left where a reference check needs the file's headings."""
    registry_ = registry()
    found: dict[str, dict[str, list[str]]] = {}
    wanted_kinds = {item.in_kind for item in (registry_.items or {}).values()}
    for rel in rels:
        kind_name = kind_of(rel)
        if kind_name not in wanted_kinds:
            continue
        try:
            text = (Path(root) / rel).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            if problems is not None:
                problems.append(
                    Problem(rel, "unreadable", f"{rel} cannot be read or decoded: {exc}", "error")
                )
            continue
        for ident, _title in defined_items(text, kind_name):
            # an item id belongs to the first item whose pattern it matches
            for item in (registry_.items or {}).values():
                if item.in_kind != kind_name:
                    continue
                if item.pattern.fullmatch(ident):
                    found.setdefault(item.name, {}).setdefault(ident, []).append(rel)
                    break
    return found


def _kind_reaches(kind) -> list[tuple[str, list[str]]]:
    """Each alternative's fixed stem with the glob segments under it, the
    ``<word>`` placeholders read as ``*``: what :func:`_kind_stems` stems
    the kind from, with the alternative's own segments kept beside the
    stem, so a caller can ask whether the kind's glob can name a path below
    a given folder. The file pattern is the last segment."""
    reaches: list[tuple[str, list[str]]] = []
    for alternative in _alternatives(kind.raw_glob, f"[{kind.name}]"):
        starred = _WORD_PLACEHOLDER_RE.sub("*", alternative)
        head = starred.split("*", 1)[0]
        folder = head.rsplit("/", 1)[0] if "/" in head else ""
        if not folder:
            continue
        segments = starred.split("/")[len(folder.split("/")):]
        reaches.append((folder, segments))
    return reaches


def _kind_stems(kind) -> list[str]:
    """The fixed stems of a kind's glob: the whole folder each alternative's
    fixed head names, cut at the last ``/`` before the first wildcard (the
    ``<word>`` placeholders counted a wildcard) — never at a wildcard that
    falls mid-segment, where the cut would leave half a folder's name. An
    alternative without a wildcard is a fixed file, and its stem is its
    parent folder. A file of the kind can stand only under a stem."""
    stems: list[str] = []
    for stem, _segments in _kind_reaches(kind):
        if stem not in stems:
            stems.append(stem)
    return stems


def _refused_places(folders: list[str], kind) -> list[str]:
    """The refused folders where a file of ``kind`` could stand, and so a
    place the allocator must refuse beside: a folder that is a fixed stem of
    the kind's glob or an ancestor of one; and a folder inside a stem that
    the kind's glob can reach below — its segments match the glob's first
    segments under the stem (a ``*`` matches one segment, a ``**`` any run),
    and at least one segment — the file's — lies beyond it (the pass
    co-final-product-202-r2's ruling (R3) narrowed by its round-2 finding
    C2-1: beside a refused folder the glob cannot reach into, the allocator
    answers as the readable tree does). Every other refused folder is
    ``validate``'s."""
    reaches = _kind_reaches(kind)
    stems = [stem for stem, _segments in reaches]
    out: list[str] = []
    for folder in folders:
        if any(folder == stem or stem.startswith(folder + "/")
               for stem in stems):
            out.append(folder)  # a stem, or an ancestor of one
            continue
        for stem, segments in reaches:
            if not folder.startswith(stem + "/"):
                continue
            below = folder[len(stem) + 1:].split("/")
            depth = len(below)
            if any(one == "**" for one in segments[:depth + 1]):
                out.append(folder)
                break
            if depth < len(segments) and all(
                fnmatch.fnmatchcase(below[index], segments[index])
                for index in range(depth)
            ):
                out.append(folder)
                break
    return out


def next_id(tree, kind: str, group: str = "") -> str:
    """The identifier ``mint`` renders from the group's highest number plus
    one, 1 when none: the ids present are the kind's files (``Kind.id_of``)
    or, for an item id, the item's headings. ``tree`` is the project root.

    ``ArtifactError``: unknown kind; no ``mint``; a group missing, unwanted
    or not matching; the next id does not match ``id`` (a capped group is
    full).
    """
    root = Path(tree)
    registry_ = registry()
    if kind in registry_.kinds:
        entry = registry_.kinds[kind]
        mint, group_re, id_re = entry.mint, entry.group_re, entry.id_re
        if mint:
            source = _mint_source(mint, group_re)
            unreadable_folders: list[str] = []
            present = [
                value
                for value in (
                    entry.id_of(rel) for rel in tree_rels(root, unreadable_folders)
                )
                if value is not None
            ]
            refused = _refused_places(unreadable_folders, entry)
            if refused:
                raise ArtifactError(
                    f"{', '.join(refused)} cannot be read: the "
                    "allocator does not mint a number the files under it "
                    "may already hold"
                )
        else:
            present = []
        name = kind
    elif kind in (registry_.items or {}):
        item = registry_.items[kind]
        mint, group_re, id_re = item.mint, item.group_re, item.pattern
        source = _mint_source(mint, group_re)
        present = _item_ids(root, item)
        name = f"item {kind}"
    else:
        raise ArtifactError(f"no artifact kind or item named {kind!r}")
    if not mint:
        raise ArtifactError(f"{kind} has no mint cell; its identifiers are not allocated")
    if group_re and not group:
        raise ArtifactError(f"{name} needs its group as the second word ({group_re})")
    if group and not group_re:
        raise ArtifactError(f"{name} takes no group")
    if group_re and group and not re.fullmatch(group_re, group, re.ASCII):
        raise ArtifactError(f"group {group!r} does not match {group_re!r}")
    compiled = re.compile(source, re.ASCII)
    highest = 0
    for value in present:
        match = compiled.fullmatch(value)
        if match is None:
            continue
        if group_re and match.group("g") != group:
            continue  # another group's number is not ours
        highest = max(highest, int(match.group("n")))
    candidate = _render_mint(mint, group, highest + 1)
    if id_re is not None and not id_re.fullmatch(candidate):
        raise ArtifactError(
            f"{name}: the group is full; {candidate} does not match {id_re.pattern}"
        )
    return candidate


def _item_ids(root, item) -> list[str]:
    """The ids an item's headings give across the tree. A file of the item's
    kind that cannot be read or decoded is an ``ArtifactError``, never a
    silent skip: the allocator must not mint a number a heading already
    holds. A refused folder where a file of the item's kind could stand is
    the same fault: its files are unseen, so the walk names the folder in
    the same ``ArtifactError`` (the rounds co-final-product-202-2 and
    co-final-product-202-r2's rulings)."""
    out: list[str] = []
    unreadable_folders: list[str] = []
    for rel in tree_rels(root, unreadable_folders):
        if kind_of(rel) != item.in_kind:
            continue
        try:
            text = (root / rel).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise ArtifactError(f"{rel} cannot be read: {exc}") from exc
        out.extend(
            ident
            for ident, _title in defined_items(text, item.in_kind)
            if item.pattern.fullmatch(ident)
        )
    refused = _refused_places(
        unreadable_folders, registry().kinds[item.in_kind])
    if refused:
        raise ArtifactError(
            f"{', '.join(refused)} cannot be read: the "
            "allocator does not mint a number a heading under it may "
            "already hold"
        )
    return out


def _next_free_ident(item, ident: str, present) -> str:
    """The next free identifier of ``item`` after the ids ``present`` — the
    ids the tree scan already collected. Computed here, not with ``next_id``:
    that re-reads the tree and raises on an undecodable file of the item's
    kind, which the scan has already reported (a widening finding) — the
    twice-defined check must still answer."""
    source = re.compile(_mint_source(item.mint, item.group_re), re.ASCII)
    own = source.fullmatch(ident)
    group = own.group("g") if own is not None and "g" in source.groupindex else ""
    highest = 0
    for candidate in present:
        match = source.fullmatch(candidate)
        if match is None:
            continue
        if item.group_re and match.group("g") != group:
            continue
        highest = max(highest, int(match.group("n")))
    return _render_mint(item.mint, group, highest + 1)


def tree_problems(root, rels=None, *, config) -> list[Problem]:
    """The problems of the tree as a whole, not of one file: ``register_limit``
    warnings, computed over the whole tree in every mode; an item defined
    twice, naming both files and the next free id, reported when at least one
    of the files is among ``rels`` (``rels=None`` examines the whole tree).

    A folder of the tree that can be listed and not entered is one
    ``unreadable`` error, the folder named alone, when the caller's ``rels``
    are the whole tree (``rels=None``, or the walk's own full list): the
    whole-tree caller judges every folder, so a refused one is never read
    past in silence — ``vsdd validate`` exits 1 and names it, on every
    interpreter. A caller that checks a given scope is not judged here: its
    own wall decides what a refused folder means for it."""
    root = Path(root)
    registry_ = registry()
    unreadable_folders: list[str] = []
    tree = tree_rels(root, unreadable_folders)
    if rels is None:
        rels = tree
    rels = [Path(rel).as_posix() for rel in rels]
    # the whole tree is judged by what it holds, not by an order: the walk's
    # own list comes in the walk's order, a caller's list in any order --
    # both name the whole tree when they hold every path of it (R1)
    whole_tree = set(rels) >= set(tree)
    in_rels = set(rels)
    problems: list[Problem] = []
    # register_limit: a kind's files over ``max_files`` in one directory,
    # counted over the whole tree, so ``vsdd status`` (which validates the
    # changed files only) still sees a register over its limit.
    for kind in registry_.kinds.values():
        if kind.max_files is None:
            continue
        dirs: dict[str, int] = {}
        for rel in tree:
            if kind_of(rel) != kind.name:
                continue
            directory = Path(rel).parent.as_posix()
            dirs[directory] = dirs.get(directory, 0) + 1
        for directory, count in sorted(dirs.items()):
            if count > kind.max_files:
                problems.append(
                    Problem(
                        directory,
                        "register_limit",
                        f"{count} {kind.name} files in {directory}; the register holds "
                        f"{kind.max_files}. Retire or close some, or split the register.",
                        "warning",
                    )
                )
    # An item defined twice: compared across the whole tree, reported when at
    # least one of its files is among ``rels``.
    whole: list[Problem] = []
    scoped = _items_in_tree(root, tree, problems=whole)
    problems.extend(p for p in whole if p.rel in in_rels)
    for item_name, ids in sorted(scoped.items()):
        for ident, files in sorted(ids.items()):
            if len(files) < 2:
                continue
            if not any(rel in in_rels for rel in files):
                continue
            nxt = _next_free_ident(registry_.items[item_name], ident, sorted(ids))
            problems.append(
                Problem(
                    files[0],
                    "id_mismatch",
                    f"{ident} is defined by {files[0]} and {files[1]}; "
                    f"the next free {item_name} is {nxt}",
                    "error",
                )
            )
    if whole_tree:
        # the caller judges the whole tree: a folder read past is named, the
        # folder alone and nothing inside it (co-final-product-202-2)
        problems.extend(
            Problem(
                folder,
                "unreadable",
                f"{folder} cannot be listed or entered; the files under it "
                "are not checked",
                "error",
            )
            for folder in unreadable_folders
        )
    return problems


def tree_rels(root, unreadable_folders=None) -> list[str]:
    """Every file under ``.factory/``, as project-relative POSIX paths.

    The walk is this module's own ``os.scandir`` loop. In a tree whose
    every folder can be listed and entered the answer is byte for byte the
    list ``sorted(base.rglob("*"))`` gives: the same paths in the same
    order, links included — a link in the place of a folder, a link to
    nowhere and a link loop are read exactly as the ``rglob`` walk reads
    them (a link is judged where it points; the loop descends into real
    folders only).

    The walk never reads a folder past in silence (the rounds
    co-final-product-202-2 and co-final-product-202-r2's rulings). An entry
    that cannot be asked whether it is a file is no file: the ``OSError``
    of a folder that can be listed and not entered (its search bit taken
    away) reads as the answer Python 3.14 gives for the whole walk, where
    3.11 to 3.13 raise out of ``Path.is_file`` (ORCH-960) — the entry is
    read past, and the folder's own finding stands in for its paths (the
    spec gate's :func:`_scope_past_refused` reads the same way). A folder
    that cannot even be LISTED (its read bit taken away, mode 0o000 or
    0o111) is named by the loop itself: the listing's ``OSError`` — any but
    'no such file' and 'not a directory', what ``rglob`` swallowed without
    a word — records the folder, but only while the folder itself stands
    (its own ``stat`` answers): a subfolder of a parent that can be listed
    and not entered has its listing refuse too, and the parent's entry
    stands for it, so no name inside the refused folder is ever recorded.
    When ``unreadable_folders`` is a list, every folder so read past is
    appended to it ONCE, named alone and nothing inside it, on every
    interpreter."""
    base = Path(root) / ".factory"
    rels: list[str] = []
    if not base.is_dir():
        return rels
    seen: set[str] = set()
    top = Path(root)
    paths: list[Path] = []
    stack: list[Path] = [base]
    while stack:
        directory = stack.pop()
        try:
            with os.scandir(directory) as entries:
                listing = sorted(entries, key=lambda entry: entry.name)
        except (FileNotFoundError, NotADirectoryError):
            continue  # gone between the parent's listing and this ask
        except OSError:
            # the folder cannot be listed: what it holds is unknown, and
            # the folder alone is named for it (mode 0o000, 0o111, ...).
            # Named only when the folder itself stands -- its own stat
            # answers. Inside a parent that can be listed and not entered,
            # the subfolder's listing refuses too, and it is the entry tail
            # that names the parent once: no name inside the refused folder
            # is ever recorded (the pass co-final-product-202-r2's ruling).
            try:
                os.stat(directory)
            except OSError:
                continue
            if unreadable_folders is not None:
                folder = directory.relative_to(top).as_posix()
                if folder not in seen:
                    seen.add(folder)
                    unreadable_folders.append(folder)
            continue
        for entry in listing:
            path = Path(entry.path)
            paths.append(path)
            try:
                below = entry.is_dir(follow_symlinks=False)
            except OSError:
                below = False  # the entry's own ask refuses: judged by its stat
            if below:
                stack.append(path)
    for path in sorted(paths):
        try:
            standing = path.is_file()
        except OSError:
            standing = None  # the walk's own ask refused: read past below
        if standing:
            rels.append(path.relative_to(top).as_posix())
            continue
        if standing is False:
            # the interpreter answered no: its answer may swallow the
            # entry's own OSError, so the entry's stat is asked to tell a
            # plain directory from a refused folder
            try:
                if path.is_symlink():
                    continue  # a link is judged where it points, never here
            except OSError:
                pass  # the entry itself refuses: judged with its own stat
            try:
                path.stat()
            except (FileNotFoundError, NotADirectoryError):
                continue  # gone between the listing and the stat: no fault
            except OSError:
                pass  # listable, not enterable: the entry is read past
            else:
                continue  # the entry stands (a plain directory): nothing read past
        if unreadable_folders is not None:
            folder = path.parent.relative_to(top).as_posix()
            if folder not in seen:
                seen.add(folder)
                unreadable_folders.append(folder)
    return rels


def _tree_rels(root) -> list[str]:  # kept for callers inside the package
    return tree_rels(root)


def check_paths(root, rels=None, *, config, references=True):
    """Check files of the state tree; ``rels=None`` is the whole tree.

    The bytes are read once. A ``raw`` kind is checked for its size only, so
    a PNG or a design-system file is never decoded; every other file in the
    artifact territory that cannot be read or decoded is not skipped
    silently: it is reported as an ``unreadable`` error, so a flush can never
    commit it unchecked. Defined items are collected once and handed to each
    file's check.
    """
    root = Path(root)
    unreadable_folders: list[str] = []
    if rels is None:
        rels = tree_rels(root, unreadable_folders)
    rels = [Path(rel).as_posix() for rel in rels]
    in_rels = set(rels)
    problems: list[Problem] = []
    item_map: dict | None = None
    scan_unreadable: list[Problem] = []
    if _has_item_refs(root, rels):
        # The map spans the whole tree even when only some files are checked:
        # a file checked without its domain-spec must not see its references
        # as dangling (a finding of the widening). A file of the scan outside
        # ``rels`` that cannot be read is reported, never skipped.
        item_map = {
            name: set(ids)
            for name, ids in _items_in_tree(
                root, tree_rels(root), problems=scan_unreadable
            ).items()
        }
    for rel in rels:
        rel_posix = rel
        kind_name = kind_of(rel_posix)
        if kind_name is None:
            continue  # outside the artifact territories: nothing to check
        try:
            data = (root / rel).read_bytes()
        except OSError as exc:
            # co-final-product-275-C2-4, at the problem's birth: a changed
            # path that is a link to a folder answers one line naming the
            # path alone — never the interpreter's text, never an absolute
            # place; the boundary's own name is no leak. Every other
            # unreadable path keeps the base's line. The ask cannot raise:
            # it is the round's own home :func:`link_to_folder`, whose
            # os.path lstat and stat answer False where pathlib's
            # ``is_dir`` raises PermissionError for a file in a state folder
            # that can be listed and not entered, under 3.11 to 3.13
            # (co-final-product-384-C1-1); a real folder is no link, so it
            # keeps the base's line byte for byte (held by
            # tests/unit/test_co_final_product_384_round.py::
            # test_the_two_blocks_ask_no_raising_path_object).
            if link_to_folder(root / rel):
                problems.append(
                    Problem(
                        rel_posix,
                        "unreadable",
                        f"{rel_posix} is a link to a folder; the files "
                        "under it are not checked",
                        "error",
                    )
                )
            else:
                problems.append(
                    Problem(
                        rel_posix,
                        "unreadable",
                        f"{rel_posix} cannot be read or decoded: {exc}",
                        "error",
                    )
                )
            continue
        kind = registry().kinds.get(kind_name) if kind_name != "_unknown" else None
        if kind is not None and kind.fmt == "raw":
            problems.extend(_cap_problem(kind, rel_posix, len(data), config, None))
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError as exc:
            problems.append(
                Problem(
                    rel_posix,
                    "unreadable",
                    f"{rel_posix} cannot be read or decoded: {exc}",
                    "error",
                )
            )
            continue
        problems.extend(
            check_text(
                rel_posix,
                text,
                config=config,
                references=root if references is True else (references or None),
                items=item_map,
                root=root,
            )
        )
    # A folder of the whole-tree walk that can be listed and not entered:
    # one error naming the folder alone, never a silent read past — the
    # whole-tree caller judges the tree as a whole, so ``vsdd validate``
    # (and every caller that checks ``rels=None``) refuses and names the
    # folder, on every interpreter (the round co-final-product-202-2's
    # ruling). A caller that checks a given scope is not judged here: its
    # own wall decides what a refused folder means for it.
    for folder in unreadable_folders:
        problems.append(
            Problem(
                folder,
                "unreadable",
                f"{folder} cannot be listed or entered; the files under it "
                "are not checked",
                "error",
            )
        )
    # A file of the item scan outside ``rels`` that cannot be read: reported
    # here, once, never instead of the main loop's own report of ``rels``.
    reported = {problem.rel for problem in problems if problem.code == "unreadable"}
    reported |= in_rels
    problems.extend(problem for problem in scan_unreadable if problem.rel not in reported)
    return problems


def _has_item_refs(root, rels: list[str]) -> bool:
    """Whether any file of ``rels`` carries a reference into the items."""
    registry_ = registry()
    if not registry_.items:
        return False
    kinds = {name for name, kind in registry_.kinds.items() if _ref_targets(kind)}
    return any(kind_of(rel) in kinds for rel in rels)


def changed_paths(root, *, deletions: bool = False) -> list[str]:
    """Modified and untracked files of the state worktree, as project-relative
    paths starting ``.factory/``.

    Read from ``git status --porcelain=v1 -z``: NUL-separated records are
    never C-quoted, so dotfiles, spaces and non-ASCII names come back whole.
    The ``D`` records join the answer only when ``deletions`` is asked for
    (WB-artifacts-rule-4): the lock check of ``vsdd validate`` asks, so a
    deleted frozen file is weighed; the flush gathers the deletions itself
    from the index.
    """
    root = Path(root)
    from .gitrun import git

    raw = git(root / ".factory", "status", "--porcelain=v1", "-z", "-uall")
    records = raw.split("\0")
    changed: list[str] = []
    index = 0
    while index < len(records):
        record = records[index]
        index += 1
        if not record:
            continue
        flag, name = record[:2], record[3:]
        # the paired original path follows each R or C record, whichever
        # column of the XY flag holds the letter (a worktree rename's Y
        # column among them, the pass's second check on ORCH-1291)
        if ((flag[0] in ("R", "C") or flag[1] in ("R", "C"))
                and index < len(records)):
            index += 1
        if flag == "??" or any(mark in flag for mark in "MATC"):
            changed.append(".factory/" + name)
        elif deletions and "D" in flag:
            changed.append(".factory/" + name)
    return changed


# ------------------------------------------------ the holdout wall's fold ---
# ORCH-1291, the ruling (Y1) of the orchestrating session: what stands behind
# the holdout wall is folded for a caller the wall does not admit — a count
# and the wall's word, no name, no word of a problem's text, no absolute
# place — and one rule stands once, here, in the module both printers already
# read and the state layer's other readers reach without importing a survey
# (state/surveys is another round's file): the gate's own judgement is asked,
# never copied. The flush's refusal sentence folds by the same ruling's
# precedent (state/commits.py, co-final-product-154-r3).


def holdout_stem() -> str:
    """The wall's stem — the boundary itself, what lies under it is folded —
    the gate's own constant asked, never copied (the round-2 finding's one
    home: the gate ``gates/gate_spec.py`` holds ``_HOLDOUT_REL``, and the
    printers ask it here rather than keep a second spelling). The import is
    asked inside, as :func:`reads_holdout` asks the gate's judgement."""
    from ..gates.gate_spec import _HOLDOUT_REL

    return _HOLDOUT_REL.rstrip("/")


def link_to_folder(path) -> bool:
    """Whether ``path`` is a symbolic link to a folder that can be reached —
    the one home of the ask (the ruling of co-final-product-384-C2-1): by
    :func:`os.path.islink` and :func:`os.path.isdir` and nothing else, which
    answer False where a path object's ``is_dir`` raises PermissionError for
    a link whose target cannot be stat'ed, under 3.11 to 3.13. The wall's
    two blocks — the OSError handler of :func:`check_paths` and the
    ``holdout_link`` block of ``state/cmd_validate.py`` — ask here, so no
    ask of either can raise (held by
    tests/unit/test_co_final_product_384_round.py::
    test_the_two_blocks_ask_no_raising_path_object)."""
    return os.path.islink(path) and os.path.isdir(path)


def behind_holdout(rel: str) -> bool:
    """Whether a project-relative path stands behind the holdout wall: the
    spec gate's own rule asked (:func:`gates.gate_spec._walled` — strictly
    under ``.factory/holdout/``, so the wall's own folder is not behind it; a
    fault may name the folder alone, the one answer the walls print at the
    boundary). Ask, not copy: the predicate stands once, in the gate (the
    round-2 finding's part 4; the state layer's one question,
    :func:`state.steps.under_holdout`, reads the boundary folder as inside, a
    rejected row's case, and the gate's rule is that one narrowed to the
    strictly-under case)."""
    from ..gates.gate_spec import _walled

    return _walled(str(rel).replace("\\", "/"))


def resolves_behind_holdout(root, rel) -> bool:
    """Whether the FILE a project-relative path names stands behind the
    wall, by the path as it is written — the name alone, no file system
    asked, :func:`behind_holdout` — or by where it resolves: a rel judged
    behind by its name folds however a link swings it (a holdout file that
    is a link out of the holdout folds with its name), and a rel whose real
    path lies under ``<root>/.factory/holdout`` folds with the file it
    names (the round-2 finding's part 2, the link world; the pass's (G1):
    the two answers are ORed)."""
    base = os.path.realpath(root)
    stem = os.path.join(base, *holdout_stem().split("/"))
    rel_posix = str(rel).replace("\\", "/")
    if behind_holdout(rel_posix):
        return True
    path = os.path.realpath(os.path.join(base, rel_posix))
    return path.startswith(stem + os.sep)


def names_holdout_place(text: str) -> bool:
    """Whether a text names a place at or under the holdout wall: the stem
    stands in it as whole path parts, behind the stem a ``/``, a quote, a
    blank, a bracket or the text's end, the place relative or behind the
    project's (the pass's sentence C). An error that names
    ``.factory/holdout-notes/x.md`` — a folder outside the wall whose name
    only begins like the holdout's — names no holdout place."""
    stem = holdout_stem()
    rest = str(text)
    index = rest.find(stem)
    while index >= 0:
        after = index + len(stem)
        if after >= len(rest) or rest[after] in ("/", "'", '"', " ", "(",
                                                 ")", "[", "]", "\t"):
            return True
        index = rest.find(stem, index + 1)
    return False


def names_place_under_holdout(text: str) -> bool:
    """Whether a text names a place strictly UNDER the holdout wall: the
    stem stands in it as whole path parts and a ``/`` follows it, the
    place relative or behind the project's. The boundary folder's own
    fault — ``.factory/holdout cannot be listed`` — names the wall's
    edge alone, the one answer the walls print at the boundary, and names
    no place under it (the pass's (G3)(b), whose letter is `under`, while
    (G3)(a)'s home hears `at or under`). A backslash names no folder of
    the wall: the product runs on macOS and Linux, where a backslash is
    the file name's own letter (the pass's second check, r2-C2-1)."""
    stem = holdout_stem()
    rest = str(text)
    return rest.find(stem + "/") >= 0


def reads_holdout(inv) -> bool:
    """Whether the call's caller may read behind the holdout wall: the spec
    gate's own judgement (:func:`gates.planlib.reads_holdout`, rule R1 of
    RESOLUTIONS-gates.md 4) asked once here, so every printer folds by one
    rule and no printer keeps a copy. The import is asked inside: gates read
    state, and a module-level tie would close the two layers on each other.
    A call with no caller context (``inv`` is None, the in-process stand-in
    of a test) reads as the terminal's own call does."""
    if inv is None:
        return True
    from ..gates.planlib import reads_holdout as _reads

    return _reads(inv)


def fold_behind_holdout(root, items, inv) -> tuple[list, list]:
    """The wall's fold: ``items`` is a list of ``(path, one)`` pairs, the
    answer is two lists — the ``one``s whose file is not behind the holdout
    wall, in order, and the ones that are, each judged by
    :func:`resolves_behind_holdout` with this call's root. A caller the wall
    admits reads everything shown and nothing folded — byte for byte the
    answer the base prints. What the shown ones print is the caller's own: a
    name, a word of a problem's text and an absolute place of what lies
    behind the wall stand only in the shown ones."""
    if reads_holdout(inv):
        return [one for _path, one in items], []
    shown: list = []
    walled: list = []
    for path, one in items:
        if resolves_behind_holdout(root, path):
            walled.append(one)
        else:
            shown.append(one)
    return shown, walled


def holdout_wall_word(count: int) -> str:
    """The wall's word for a folded count of checked files: the count and
    the wall's word, and no name, no word of a problem's text, no absolute
    place (ORCH-1291; the same sentence ORCH-962 folds into the status's
    ``validate_failed`` line). Where a folder that cannot be listed is
    among what the count holds (ORCH-1650), the word calls it no file:
    ``file(s) or folder(s)`` is true in both worlds."""
    return (f"{count} file(s) or folder(s) inside the holdout wall fail "
            "their checks; the product-owner runs: vsdd validate")


#: The fold's own boundary lines, exempt from the widened fold: the
#: ``holdout_walled`` error and the ``holdout_link`` warning are this
#: module's own answer at the wall's edge — the boundary's own name is no
#: leak, and neither line names a file behind it.
_FOLD_OWN_CODES = frozenset({"holdout_walled", "holdout_link"})


def class_wall_word(cls: str, count: int) -> str:
    """The walls' word for a folded count of one denied class's failing
    files (ORCH-2247, ORCH-2236): the count and the class — the walls
    themselves name a denied class in every refusal of their own — and who
    may read them, a caller whose row admits the class, and no name, no
    word of a problem's text, no value, no absolute place. The holdout's
    own word is :func:`holdout_wall_word`, byte for byte as it landed.
    Where no class can be named — the fold holds a caller's key and closed
    over a file whose classes the walls cannot read (ORCH-2289) — the word
    names the count and says so, no class invented, and its reader is the
    call with no caller key, the person at a terminal, the only call whose
    answer keeps the full form: no row is known to admit the reading, and
    the product-owner's own row denies a class, so its call folds the same
    file (C1-1)."""
    if not cls:
        return (f"{count} file(s) or folder(s) fail their checks; the walls "
                "cannot read their classes; a call with no caller key runs: "
                "vsdd validate")
    return (f"{count} file(s) or folder(s) of the {cls} class fail "
            "their checks; a caller whose row admits the class runs: "
            "vsdd validate")


def uncommitted_class_word(cls: str, count: int) -> str:
    """The walls' word for a folded count of the uncommitted listing's
    entries of one denied class (ORCH-2288), the holdout's own word for that
    line as its shape (``_check_uncommitted``): the count of entries and the
    class, and who may read them, no path, no porcelain flag, no name.
    Where no class can be named (the classless bucket of ORCH-2289) the word
    says so, no class invented, and its reader is the call with no caller
    key, the person at a terminal, the only call whose answer keeps the full
    form (C1-1)."""
    if not cls:
        return (f"{count} path(s) hold uncommitted changes; a call with no "
                "caller key runs: vsdd status")
    return (f"{count} path(s) of the {cls} class hold uncommitted changes; "
            "a caller whose row admits the class runs: vsdd status")


class _CannotJudge:
    """The row of a caller whose key the fold holds and cannot judge
    (ORCH-2289): every class of the classes table denied, nothing allowed —
    the closed answer the holdout's own judgment gives there. The shape the
    fold reads (``get`` of a row, ``spike``), no wall table row: no
    refusal moves by it."""

    spike = False

    def __init__(self, names):
        self._names = list(names)

    def get(self, key, default=None):
        if key == "read_deny":
            return self._names
        if key == "read_allow":
            return []
        return default


def _every_class_row():
    """The closed row: every class of the classes table in the place of the
    deny list, nothing allowed (ORCH-2289), so that every failing file is
    folded to the walls' word and nothing the row's read_allow does not lift
    is named. A table that cannot be read leaves the list empty — the fold
    closes with no class nameable (:func:`class_wall_word`'s classless
    word)."""
    from ..hooks.policy import PolicyInvalid, tables

    try:
        names = [str(name) for name in tables().classes
                 if not str(name).startswith("_")]
    except PolicyInvalid:
        names = []
    return _CannotJudge(names)


def _walled_row(root, inv):
    """The caller's wall row for the widened fold, with the marker it was
    read from: the marker read as :func:`gates.planlib.reads_holdout` reads
    it — a call with no caller key at hand is the terminal's own,
    ``(None, None)``, the base's answer byte for byte. A key the fold holds
    but cannot judge — a marker that cannot be read (``StoreCorrupt``), a
    key that names no marker, a policy table that does not parse — answers
    the closed row (:func:`_every_class_row`, ORCH-2289): every failing
    file folds, as the holdout's own judgment denies in each of the three
    (:func:`gates.planlib.reads_holdout`). The agent type is asked of the
    shipped wall table (:func:`hooks.policy.tables`, one home; ``main`` for
    an empty type, ``other`` for a type not listed)."""
    if inv is None:
        return None, None
    key = getattr(inv, "caller_key", "")
    if not key:
        return None, None
    from ..state.callers import caller
    from ..state.store import StoreCorrupt

    try:
        marker = caller(key, project=getattr(inv, "root", root))
    except StoreCorrupt:
        return _every_class_row(), None
    if not marker:
        return _every_class_row(), None
    from ..hooks.policy import PolicyInvalid, tables

    try:
        return tables().row(str(marker.get("agent_type", ""))), marker
    except PolicyInvalid:
        return _every_class_row(), None


def _fold_project(root):
    """The governing project for the widened fold's class readings: the
    project the walls' own rule sees for a call at this root, built by the
    one builder of that shape (:func:`hooks.model._HookProject.build` —
    the configuration a product class's ``from_config`` reads included, so
    a form of the path that reaches outside the state tree is classified
    as the rule classifies it, never by a shape typed here). ``None``
    where no project root stands: the widened judgment is asked nothing,
    and the holdout's own judgment alone answers."""
    from ..hooks.model import _HookProject

    return _HookProject.build(Path(os.path.realpath(root)),
                              env=dict(os.environ))


class _FoldCaller:
    """The call the fold's joined deny list is asked by: the marker's
    ``agent_id`` and ``cwd`` over the fold's project — the attributes
    :func:`hooks.admissions.runner_entry` reads of a hook context, the
    cache the one reading a call sits in."""

    def __init__(self, project, marker):
        self.project = project
        self.agent_id = str((marker or {}).get("agent_id", ""))
        self.cwd = str((marker or {}).get("cwd", ""))
        self._cache = {}


def _joined_deny(root, row, marker):
    """The classes the walls deny the caller (ORCH-2247, the spike row):
    the read wall's own join asked (:func:`rules.read_walls.deny_list`, the
    one home of the joining) — the row's list and, for the spike row alone,
    the ``read_deny`` of the asker recorded in the runner's ledger entry
    (:func:`hooks.admissions.read_deny` over a context built from the
    marker's ``agent_id`` and the fold's project), never a list typed in
    the tool. A ledger that cannot be read or a store that answers nothing
    answers closed (ORCH-2289): every class of the classes table stands in
    the place of the row's own list, so that nothing the row's read_allow
    does not lift is named — the asker's walls counted, as the walls
    themselves refuse every call of such a runner. A table that cannot be
    read either leaves the row's own list, the one answer left."""
    deny = list(row.get("read_deny", []) or [])
    if not row.spike:
        return deny
    from ..rules.read_walls import deny_list as walls_deny_list
    from ..state.store import StoreBusy, StoreCorrupt, StoreRefused

    try:
        return list(walls_deny_list(_FoldCaller(_fold_project(root), marker),
                                    row))
    except (StoreBusy, StoreCorrupt, StoreRefused):
        from ..hooks.policy import PolicyInvalid, tables

        try:
            return [str(name) for name in tables().classes
                    if not str(name).startswith("_")]
        except PolicyInvalid:
            return deny


def _every_row_denies():
    """The classes every row of the shipped walls table denies (ORCH-2353),
    read from the table at the call and never typed here: such a class is
    the tool's own store — no caller's row is the reader of its records —
    so the walls' word for it names a reader that no row is. A ROW is a
    table of the walls file that holds a ``read_deny`` key, the read wall's
    own test of a row (a table without one is refused there); the tables
    that are no rows hold none, and no table name stands here. A table that
    cannot be read, and a table no row is read from, answer empty — nothing
    is set aside, and the fold that asks answers as without the setting
    aside (the closed side)."""
    from ..hooks.policy import PolicyInvalid, tables

    try:
        walls = tables().walls
    except PolicyInvalid:
        return frozenset()
    rows = [row for row in walls.values()
            if isinstance(row, dict) and "read_deny" in row]
    denied_everywhere = None
    for row in rows:
        denied = {str(name) for name in (row.get("read_deny") or [])}
        denied_everywhere = (denied if denied_everywhere is None
                             else denied_everywhere & denied)
    if not denied_everywhere:
        return frozenset()
    return frozenset(denied_everywhere)


def _below_own_store(root, rel, project, deny, allow, class_table,
                     universal) -> bool:
    """Whether a file whose own classes cannot be read lies below a folder
    of the tool's own store (ORCH-2408): the nearest folder on its way
    whose classes the walls can read (:func:`hooks.paths.classes_of`, the
    walls' own reading, respelled on disk where the file system folds
    case) is asked, and it answers yes where the caller's row denies a
    class of that folder and denies none of them but the classes every
    row denies. A folder whose classes cannot be read either is passed
    upward; a folder the row denies nothing of, or denies another class
    of, answers no — the fold stays closed there, as the walls do."""
    from pathlib import PurePosixPath

    from ..hooks import paths as hooks_paths
    from ..hooks import reads as hooks_reads
    from ..hooks.policy import PolicyInvalid

    for folder in PurePosixPath(rel).parents:
        if str(folder) in (".", "/"):
            break
        try:
            names = hooks_paths.classes_of(str(Path(root) / folder), project)
        except (OSError, PolicyInvalid):
            continue
        hits = hooks_reads.denied(
            names, deny, allow, class_table)
        return bool(hits) and all(cls in universal for cls in hits)
    return False


def fold_denied(root, problems, inv, keep_own_store=False) -> tuple[list, list]:
    """The walls' fold widened (ORCH-2247, ORCH-2236): of ``problems`` —
    the list the holdout's own fold has answered already, its judgment
    asked first — the problems of a file whose class the caller's row
    denies are taken out and returned as ``(class, items)`` buckets, one
    per denied class, a problem bucketed by the first class of its file
    the row denies, in the row's own deny order. The judgment is the
    walls' own, never a list of classes or callers typed in the tool:
    :func:`hooks.reads.denied` over the file's classes as
    :func:`hooks.paths.classes_of` gives them, with the caller's row and
    the walls' own joined deny list for it (:func:`_joined_deny`; the
    spike row's asker joined by the read wall's own home). The answer is
    the problems kept, in order, and the buckets. A caller no row denies
    anything of, and a call with no row at hand — no caller key at all —
    answers with nothing folded — byte for byte the base's answer — and
    the fold's own boundary lines (``holdout_walled``, ``holdout_link``)
    keep their place for every caller.

    Where the fold holds a caller's key and cannot judge, it answers
    closed (ORCH-2289): the key's marker unreadable or unknown, a policy
    table that does not parse, a spike row whose ledger cannot be read —
    every failing file folds to the walls' word, as the holdout's own
    judgment denies there, and where no class can be named the bucket's
    key is the empty string, whose word :func:`class_wall_word` gives
    classless. A file whose classes cannot be read folds the same way
    where the row denies a class, and is kept for a caller whose row
    denies none.

    With ``keep_own_store`` the fold sets the tool's own store aside
    (ORCH-2353): of the classes of a file that the caller's row denies,
    the classes that every row of the shipped wall table denies
    (:func:`_every_row_denies`) leave the judgment — a class no row admits
    is the tool's own store, and the tool's lines about its own records
    are what a person and an agent repair them by. Where no denied class
    is left the file is kept, its line the base's byte for byte; where one
    is left the file folds under the first such class, in the row's own
    deny order, with the word and the fix the fold prints for that class.
    Where the nearest folder on a failing file's way whose classes the
    walls can read is denied nothing of but the classes every row denies,
    the file is kept the same way (ORCH-2408: on a root whose spelling
    folds case, a record's own folder below the store's runs folder cannot
    be spelled).
    The two askers of the status's own three lines give the parameter; the
    fold of ``vsdd validate`` and of the status's ``validate_failed`` line
    answers as before it."""
    row, marker = _walled_row(root, inv)
    if row is None:
        return list(problems), []
    from ..hooks import paths as hooks_paths
    from ..hooks import reads as hooks_reads
    from ..hooks.policy import PolicyInvalid, tables

    closed = isinstance(row, _CannotJudge)

    def into(cls, problem):
        bucket = by_class.get(cls)
        if bucket is None:
            bucket = []
            by_class[cls] = bucket
            buckets.append((cls, bucket))
        bucket.append(problem)

    try:
        class_table = tables().classes
    except PolicyInvalid:
        class_table = None
    universal = _every_row_denies() if keep_own_store else frozenset()
    deny = _joined_deny(root, row, marker)
    allow = row.get("read_allow", []) or []
    project = _fold_project(root)
    kept: list = []
    buckets: list = []
    by_class: dict = {}
    for problem in problems:
        if getattr(problem, "code", "") in _FOLD_OWN_CODES:
            kept.append(problem)
            continue
        if class_table is None:
            # the walls' own table cannot be read: for a caller the fold
            # cannot judge the fold closes with no class nameable; a row
            # it can judge keeps the base's answer. The reader's own
            # `unreadable` line keeps its place for every caller (the
            # boundary's own answer, the landed 384 pin).
            if closed and getattr(problem, "code", "") != "unreadable":
                into("", problem)
            else:
                kept.append(problem)
            continue
        rel = str(getattr(problem, "rel", ""))
        try:
            names = (hooks_paths.classes_of(str(Path(root) / rel), project)
                     if project is not None else ())
        except (OSError, PolicyInvalid):
            # ORCH-2289, place 3: the file's classes cannot be read — the
            # fold fails closed for a caller a class is denied to, the
            # walls' word that names no class; a caller whose row denies
            # no class reads the base's answer. The reader's own
            # `unreadable` line is the boundary's own answer for a path it
            # cannot read: it keeps the ordinary line, the place naming it
            # (the landed 384 pin, the page's own sentence), for every
            # caller.
            if getattr(problem, "code", "") == "unreadable":
                kept.append(problem)
                continue
            if universal and _below_own_store(root, rel, project, deny, allow,
                                              class_table, universal):
                # ORCH-2408: the file's own classes cannot be read, and the
                # nearest folder on its way that the walls can read is the
                # tool's own store and nothing else the row denies: the
                # line keeps the base's text, as where the classes are read
                kept.append(problem)
                continue
            if deny or closed:
                into("", problem)
            else:
                kept.append(problem)
            continue
        hits = hooks_reads.denied(names, deny, allow, class_table)
        if universal:
            hits = tuple(cls for cls in hits if cls not in universal)
        if not hits:
            kept.append(problem)
            continue
        into(hits[0], problem)
    return kept, buckets
