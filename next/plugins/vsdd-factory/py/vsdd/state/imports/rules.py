"""Load and check the conversion table, and classify an old file (plan 3.2
and 3.3; the kinds, statuses and paths are the artifact registry's, never
copies).

``classify(rel, text)`` returns one :class:`Verdict`. The deferred-item row
names the register file itself; its open rows are the planner's, through
``oldfm.debt_items``. A file outside every row is ``not_imported`` and stays
at the tag. :class:`RulesError` is an internal error: the table ships with
the plugin, and a row the checks refuse is a broken build, not bad input.
"""

from __future__ import annotations

import functools
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

from ..artifacts import registry
from . import oldfm

__all__ = ["RulesError", "Verdict", "classify", "load", "render_mint"]

_HERE = Path(__file__).resolve().parent

#: The registry id form each ``lead`` derivation matches in a stem, per kind.
#: A leading id may be followed by a slug (plan 3.3: "a slug goes").
_LEAD_RE = {
    "contract": re.compile(r"BC-\d+\.\d{2}\.\d{3}"),
    "subsystem": re.compile(r"SS-\d{2,}"),
    "adr": re.compile(r"ADR-\d{3,}"),
    "verification-property": re.compile(r"VP-\d{3,}", re.IGNORECASE),
    "story": re.compile(r"S-\d+\.\d{2}"),
}


class RulesError(Exception):
    """The conversion table is broken: an internal error, never input."""


#: The mint's group placeholder, spelled as the catalogue spells it.
_MINT_GROUP = "{group}"


def render_mint(mint: str, group: str, n: int) -> str:
    """Render a registry mint with its group and its sequence number: the
    importer's own renderer (WR-importer-13), the catalogue's being a
    private name of another package's module. It spells the same grammar
    the catalogue's does -- ``{group}`` and ``{n}`` with an optional format
    spec, everything else literal -- and a test ties it byte for byte to
    the catalogue's own over every kind's mint (as A2 ties the flush
    message form)."""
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
                raise RulesError(f"mint {mint!r}: an unclosed {{n")
            spec = mint[index + 2 : end]
            out.append(format(n, spec[1:] if spec.startswith(":") else ""))
            index = end + 1
            continue
        out.append(mint[index])
        index += 1
    return "".join(out)


@dataclass(frozen=True)
class Verdict:
    """One file's conversion: the kind, the identifier, the new path, the
    new status, and the reason a file is not converted ("" when it is).

    The reason carries the row's side derivations as comma-separated marks:
    ``accepted`` (the id joins the imported spec decision's ``accepted``
    list), ``proven`` (the import closure's ``proven``), ``done`` (the story
    gets a delivery closure); and, for a story whose id does not fit,
    ``renumber`` (plan D6)."""

    kind: str
    id: str
    to: str
    status: str
    reason: str = ""

    def marks(self) -> set[str]:
        return set(self.reason.split(",")) if self.reason else set()

    @property
    def accepted(self) -> bool:
        return "accepted" in self.marks()

    @property
    def proven(self) -> bool:
        return "proven" in self.marks()

    @property
    def done(self) -> bool:
        return "done" in self.marks()

    @property
    def renumbered(self) -> bool:
        return "renumber" in self.marks()


@functools.cache
def load() -> dict:
    """The table, checked once: kinds exist, globs and cells are whole."""
    with (_HERE / "rules.toml").open("rb") as handle:
        table = tomllib.load(handle)
    kinds = registry().kinds
    for row in table.get("leave", []):
        if "glob" not in row:
            raise RulesError("a [[leave]] row without a glob")
    for raw in table.get("move", []):
        for cell in ("kind", "from", "id"):
            if cell not in raw:
                raise RulesError(f"a [[move]] row for {raw.get('kind', '?')} has no {cell}")
        if raw["kind"] not in kinds and "to" not in raw:
            raise RulesError(f"the {raw['kind']} row has no `to` and names no registry kind")
    for name in ("sections", "rename"):
        for key, value in table.get(name, {}).items():
            if not isinstance(value, dict):
                raise RulesError(f"[{name}.{key}] is not a table")
    return table


@dataclass(frozen=True)
class _Row:
    """One [[move]] row of the table, compiled."""

    kind: str
    glob: object
    to: str
    id_mode: str
    id_key: str
    status: dict
    keys: dict
    side: str


@functools.cache
def _compiled() -> tuple[tuple[dict, ...], tuple[_Row, ...]]:
    table = load()
    leaves = tuple(((_compile(row["glob"]),) for row in table.get("leave", [])))
    moves = tuple(
        _Row(
            kind=raw["kind"],
            glob=_compile(raw["from"]),
            to=raw.get("to", ""),
            id_mode=raw["id"],
            id_key=raw.get("id_key", "id"),
            status=raw.get("status") or {},
            keys=raw.get("keys", {}),
            side=raw.get("side", ""),
        )
        for raw in table.get("move", [])
    )
    return leaves, moves


def _compile(glob: str):
    from ...globs import glob_regex

    return glob_regex(glob)


def _sections() -> dict:
    return load().get("sections", {})


def _renames() -> dict:
    return load().get("rename", {})


def stem_of(rel: str) -> str:
    """The old path's file stem: the name without its extension."""
    name = rel.rsplit("/", 1)[-1]
    return name.rsplit(".", 1)[0] if "." in name else name


def _status_of(row: _Row, fm: dict) -> tuple[str, str]:
    """The new status and a reason ("" when converted): the row's status
    cell against the old frontmatter."""
    cell = row.status
    if not cell:
        return "", ""  # a kind with no status at all
    if "fixed" in cell:
        return str(cell["fixed"]), ""
    value = str(fm.get(cell.get("key", ""), "")).strip()
    if not value and cell.get("fallback"):
        value = str(fm.get(cell["fallback"], "")).strip()
    if cell.get("lower"):
        value = value.lower()
    mapping = cell.get("map", {})
    if value in mapping:
        return str(mapping[value]), ""
    if "default" in cell:
        return str(cell["default"]), ""
    return "", "status_unknown"


def _side_marks(row: _Row, fm: dict, status: str) -> list[str]:
    """The row's side derivations, as reason marks (plan 3.3's Status
    column: accepted decision records, proven properties, done stories)."""
    marks: list[str] = []
    old = str(fm.get(row.status.get("key", "status"), "")).strip().lower()
    if row.side == "accept" and old in ("accepted", "approved", "superseded"):
        marks.append("accepted")
    if row.side == "prove":
        if str(fm.get("verification_lock", "")).strip().lower() in ("true", "yes") and status == "draft":
            marks.append("proven")
    if row.side == "close" and old in ("merged", "done"):
        marks.append("done")
    return marks


def _lead_id(kind: str, rel: str) -> str:
    """The stem's leading registry-form id, "" when the stem has none."""
    match = _LEAD_RE[kind].search(stem_of(rel))
    if match is None:
        return ""
    return match.group(0).upper()


def _identifier(row: _Row, rel: str, fm: dict) -> tuple[str, str]:
    """(id, reason): the id the row derives, or why it has none."""
    if row.id_mode == "lead":
        ident = _lead_id(row.kind, rel)
        return ident, ("" if ident else "id_unfit")
    if row.id_mode == "key":
        if row.kind == "epic":
            value = str(fm.get(row.id_key, "")).strip()
            match = re.fullmatch(r"(?:E|EPIC)-(\d+)", value, re.IGNORECASE)
            if match is None:
                return "", "id_unfit"
            # The registry's mint renders the number (WR-importer-C1-2): the
            # old EPIC-001 and E-1 spell one epic, E-1, whose directory is
            # the one its stories number into.
            return render_mint(registry().kinds["epic"].mint, "", int(match.group(1))), ""
        value = str(fm.get(row.id_key, "")).strip()
        if re.fullmatch(_LEAD_RE[row.kind], value):
            return value, ""
        ident = _lead_id(row.kind, rel)
        return ident, ("" if ident else "id_unfit")
    if row.id_mode == "holdout":
        return "", ""  # unique or next free: the planner's, with all files in view
    if row.id_mode == "derive":
        return "", ""  # research-report's date-slug: the planner's
    if row.id_mode == "none":
        return "", ""
    return "", "id_unfit"


def _identity_to(kind: str, ident: str) -> str:
    if not ident:
        return ""
    return registry().kinds[kind].expected_rel(ident) or ""


def _fixed_to(row: _Row, rel: str) -> str:
    """The row's fixed new path, its placeholders filled from the old one:
    ``<name>`` the old file's name (extension included), ``<ref>`` the old
    path's second segment (a semport reference), ``<rest>`` the old path
    under its first segment."""
    parts = rel.split("/")
    second = parts[1] if len(parts) > 1 else parts[0]
    under = parts[1] if len(parts) > 1 else rel
    name = parts[-1]
    if rel.startswith("design-system/"):
        under = rel[len("design-system/") :]
    return (
        row.to.replace("<name>", name)
        .replace("<ref>", second)
        .replace("<rest>", under)
    )


def _research_to(rel: str, fm: dict) -> tuple[str, str]:
    """``.factory/research/<date>-<slug>.md``: the date in the stem, else of
    the ``date`` key; no date anywhere is a left-out file (plan 3.3)."""
    this_stem = stem_of(rel)
    match = re.match(r"(\d{4}-\d{2}-\d{2})(?:-(.+))?$", this_stem)
    if match is not None:
        date, slug = match.group(1), match.group(2) or ""
    else:
        date, slug = str(fm.get("date", "")).strip(), this_stem
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
            return "", "id_unfit"
    slug = re.sub(r"[^A-Za-z0-9-]+", "-", slug).strip("-").lower()
    ident = f"{date}-{slug}" if slug else date
    return f".factory/research/{ident}.md", ""


def keys_of(kind: str) -> dict:
    """The key mapping of ``kind``'s first row (rows of one kind share it)."""
    _leaves, moves = _compiled()
    for row in moves:
        if row.kind == kind:
            return row.keys
    return {}


def sections_of(kind: str) -> dict:
    """The ``[sections]`` cell of one kind, or the ``every`` cell."""
    table = load().get("sections", {})
    return table.get(kind, table.get("every", {}))


def renamings_of(kind: str) -> dict:
    """The ``[rename]`` cell of one kind: old heading -> new heading."""
    return load().get("rename", {}).get(kind, {})


def classify(rel: str, text: str) -> Verdict:
    """The verdict for one old file: the first matching row decides.

    Raises :class:`oldfm.Unread` when a matching row needs the file's
    frontmatter and the frontmatter is outside the old grammar; the caller
    turns that into a left-out entry. A file no row matches is never read.
    """
    leaves, moves = _compiled()
    for row in leaves:
        if row[0].match(rel) is not None:
            return Verdict("leave", "", "", "", "left")
    fm: dict | None = None
    for row in moves:
        if row.glob.match(rel) is None:
            continue
        if row.id_mode == "register":
            return Verdict(row.kind, "", "", "", "")
        if fm is None:
            try:
                fm, _body = oldfm.read(text)
            except oldfm.Unread:
                fm = {}  # a row that reads no keys gets by; the rest left out
        if row.kind in ("story", "epic"):
            document_type = str(fm.get("document_type", "")).strip().lower()
            if row.kind == "story":
                if document_type and document_type != "story":
                    continue
                if not document_type and not stem_of(rel).startswith("S-"):
                    continue
            if row.kind == "epic" and document_type != "epic":
                continue
        ident, reason = _identifier(row, rel, fm)
        status, status_reason = _status_of(row, fm)
        reason = reason or status_reason
        if row.kind == "research-report" and not reason:
            to, research_reason = _research_to(rel, fm)
            reason = research_reason
        elif row.to:
            to = _fixed_to(row, rel)
        else:
            to = _identity_to(row.kind, ident) if not reason else ""
        marks = _side_marks(row, fm, status)
        if row.kind == "story" and "id_unfit" in (reason, status_reason):
            reason = "renumber"
        combined = ",".join([each for each in (reason, *marks) if each])
        return Verdict(row.kind, ident, to, status, combined)
    return Verdict("none", "", "", "", "not_imported")
