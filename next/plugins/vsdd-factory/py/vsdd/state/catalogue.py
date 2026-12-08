"""The catalogue (plans/widen/wave-1/catalogue.md 3.2, 3.3; topics
stored-and-derived, computed-status, templates).

The index of every artifact file (``index``, cached under
``.factory/local/index.json``), the computed status of one entry
(``status``), the reverse links of an identifier (``links``), the coverage
view (``coverage``), the stamper behind ``vsdd new`` (``stamp``) and the
lint-facing skeleton check (``skeleton_problems``). A bad file or a bad cache
never raises here: it is ``unreadable``, or the cache is rebuilt.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from . import artifacts
from .artifacts import ArtifactError, RegistryError  # noqa: F401 (re-exported)
from .store import StoreCorrupt, StoreRefused, locked, safe_segment, write_via_tmp

__all__ = []

_NOW = time.time_ns
_CACHE_SCHEMA = "vsdd/index/1"
_GRACE_NS = 2_000_000_000
_TMP_SUBDIR = ("local", "tmp")


# ------------------------------------------------------------------ entries ---

@dataclass(frozen=True)
class Entry:
    """One artifact file as the views see it."""

    rel: str
    kind: str
    id: str
    title: str
    written: str
    frontmatter: dict
    criteria: tuple
    items: tuple
    readable: bool
    problem: str


def _natural(ident: str) -> list:
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", str(ident))]


def _iso(epoch_seconds: float) -> str:
    return datetime.fromtimestamp(epoch_seconds, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _plain(value):
    """Frontmatter values the views and the cache can carry: a date becomes
    its ISO spelling, containers flatten recursively."""
    if hasattr(value, "isoformat") and not isinstance(value, str):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: _plain(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_plain(item) for item in value]
    return value


def _entry(root: Path, rel: str, kind_name: str, mtime: float) -> Entry:
    """One entry, read straight from the file. Never raises: a bad file is an
    unreadable entry."""
    kind = artifacts.registry().kinds[kind_name]
    stamp = _iso(mtime)
    base_id = kind.id_of(rel) or Path(rel).stem
    if kind.fmt == "raw":
        # a raw file is bytes; its size was checked, there is no text to read
        return Entry(rel, kind_name, base_id, "", stamp, {}, (), (), True, "")
    try:
        text = (root / rel).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return Entry(rel, kind_name, base_id, "", stamp, {}, (), (), False, str(exc))
    if kind.fmt in ("toml", "json"):
        # D4: the body must parse. A file that does not is an unreadable
        # entry, never a row of empty values (a finding of the widening).
        try:
            _parse_body(kind.fmt, text)
        except ValueError as exc:
            return Entry(rel, kind_name, base_id, "", stamp, {}, (), (), False, str(exc))
        return Entry(rel, kind_name, base_id, "", stamp, {}, (), (), True, "")
    frontmatter: dict = {}
    body = text
    if kind.fm_spec is not None and kind.fmt == "":
        from ..frontmatter import FrontmatterError, split as split_frontmatter

        try:
            frontmatter, body = split_frontmatter(text)
        except FrontmatterError as exc:
            return Entry(rel, kind_name, base_id, "", stamp, {}, (), (), False, str(exc))
    crit = tuple(artifacts.criteria(body)) if "Acceptance criteria" in kind.headings else ()
    items = tuple(artifacts.defined_items(body, kind_name))
    # Kind.id_of is the one reader of an id from a path (a widening finding:
    # preferring the frontmatter id here gave ux-overview's `id: UX-MAIN` one
    # name in `list` and another in load_artifact). The stem is the stand-in
    # for a row with no id cell, never the directory's name.
    ident = base_id
    return Entry(
        rel=rel,
        kind=kind_name,
        id=ident,
        title=str(frontmatter.get("title", "")),
        written=stamp,
        frontmatter={key: _plain(value) for key, value in frontmatter.items()},
        criteria=crit,
        items=items,
        readable=True,
        problem="",
    )


def _parse_body(fmt: str, text: str) -> None:
    """A ``toml`` or ``json`` body parsed, or ``ValueError``."""
    if fmt == "toml":
        import tomllib

        tomllib.loads(text)
    else:
        import json

        json.loads(text)


# ------------------------------------------------------------------- cache ---

def _table_digest() -> str:
    from .. import policy

    table = Path(policy.__file__).resolve().with_name("artifacts.toml")
    return hashlib.sha256(table.read_bytes()).hexdigest()


def _cache_path(root: Path) -> Path:
    return root / ".factory" / "local" / "index.json"


def _load_cache(root: Path, digest: str) -> dict:
    """The cached per-path records when the cache is sound; ``{}`` when it is
    absent, not JSON, not an object, or of another schema or registry."""
    try:
        raw = json.loads(_cache_path(root).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(raw, dict):
        return {}
    if raw.get("schema") != _CACHE_SCHEMA or raw.get("registry") != digest:
        return {}
    entries = raw.get("entries")
    if not isinstance(entries, dict):
        return {}
    return {key: hit for key, hit in entries.items() if isinstance(hit, dict)}


def _write_cache(root: Path, entries: dict, written_ns: int, digest: str) -> None:
    payload = {
        "schema": _CACHE_SCHEMA,
        "registry": digest,
        "written_ns": written_ns,
        "entries": entries,
    }
    try:
        write_via_tmp(_cache_path(root), json.dumps(payload).encode("utf-8"))
    except OSError:
        pass  # 5.1: an unwritable cache is ignored; the files were read


def _entry_to_cache(entry: Entry, size: int, mtime_ns: int, written_ns: int) -> dict:
    record = asdict(entry)
    record["frontmatter"] = dict(entry.frontmatter)
    record["criteria"] = [list(ac) for ac in entry.criteria]
    record["items"] = [list(item) for item in entry.items]
    record.update({"size": size, "mtime_ns": mtime_ns, "written_ns": written_ns})
    return record


def _entry_from_cache(hit: dict) -> Entry:
    return Entry(
        rel=hit["rel"],
        kind=hit["kind"],
        id=hit["id"],
        title=hit["title"],
        written=hit["written"],
        frontmatter=hit["frontmatter"],
        criteria=tuple(tuple(ac) for ac in hit["criteria"]),
        items=tuple(tuple(item) for item in hit["items"]),
        readable=hit["readable"],
        problem=hit["problem"],
    )


def index(root) -> dict[str, Entry]:
    """Every file whose kind is a kind: ``rel -> Entry``, from the cache when
    it proves fresh (D13), from the files otherwise."""
    root = Path(root)
    digest = _table_digest()
    cached = _load_cache(root, digest)
    written_ns = _NOW()  # taken before the files are read
    entries: dict[str, Entry] = {}
    records: dict[str, dict] = {}
    dirty = False
    for rel in artifacts.tree_rels(root):
        kind_name = artifacts.kind_of(rel)
        if kind_name in (None, "_unknown"):
            continue
        try:
            stat = (root / rel).stat()
        except OSError:
            continue
        size, mtime_ns = stat.st_size, stat.st_mtime_ns
        hit = cached.get(rel)
        if (
            hit is not None
            and hit.get("size") == size
            and hit.get("mtime_ns") == mtime_ns
            and hit.get("mtime_ns", 0) + _GRACE_NS <= hit.get("written_ns", 0)
        ):
            try:
                entries[rel] = _entry_from_cache(hit)
                records[rel] = hit
                continue
            except (KeyError, TypeError):
                pass  # a malformed record is a miss, never a failure
        entries[rel] = _entry(root, rel, kind_name, stat.st_mtime)
        records[rel] = _entry_to_cache(entries[rel], size, mtime_ns, written_ns)
        dirty = True
    if dirty:
        _write_cache(root, records, written_ns, digest)
    return entries


def entries(root, kind: str, ctx=None) -> list[Entry]:
    """The entries of one kind, by id in natural order, then path. An
    optional :class:`Context` is shared with the status computations."""
    if kind not in artifacts.registry().kinds:
        raise ArtifactError(
            f"no artifact kind named {kind!r}; the kinds are: {_kind_names()}"
        )
    source = ctx.entries if ctx is not None else index(root)
    found = [entry for entry in source.values() if entry.kind == kind]
    found.sort(key=lambda entry: (_natural(entry.id or entry.rel), entry.rel))
    return found


def _kind_names() -> str:
    return ", ".join(sorted(artifacts.registry().kinds))


class Context:
    """What one command call's status computations share (a finding of the
    widening, subsuming the quadratic reads): one index read, the story-to-
    contract and supersession maps over that index, and the record stores
    read once and memoized, instead of once per entry.

    A store fault (``StoreError``, ``ConfigError``) surfaces when the map is
    first used, and once per call — the caller's dispatcher turns it into
    exit 2. Files a computation could not read are noted in ``deps``, the
    paths without which the answer is not measurable.
    """

    def __init__(self, root: Path):
        self.root = Path(root)
        self.entries: dict[str, Entry] = index(root)
        self.by_kind: dict[str, list[Entry]] = {}
        for entry in self.entries.values():
            self.by_kind.setdefault(entry.kind, []).append(entry)
        self.stories: list[Entry] = self.by_kind.get("story", [])
        self.adrs: list[Entry] = self.by_kind.get("adr", [])
        self.deps: list[str] = []
        # story ids whose delivery may name a contract, by the contract id;
        # and the supersedes edges, whole values, read from the ADR rows. A
        # story that cannot be read is collected here, not noted: only a
        # status that leans on stories notes it — a contract's implemented
        # (which of the unreadable name the contract is unknown) or an
        # epic's done — so `list` of a kind whose statuses read no story
        # stays exit 0 while a story is undecodable (a widening finding:
        # noting them here put every unreadable story in every listing).
        self.contract_stories: dict[str, list[str]] = {}
        self.unreadable_stories: list[str] = []
        for story in self.stories:
            if not story.readable:
                self.unreadable_stories.append(story.rel)
                continue  # an unreadable story names no contract with certainty
            for contract in [str(c) for c in (story.frontmatter.get("contracts") or ())]:
                self.contract_stories.setdefault(contract, []).append(story.id)
        self.supersedes: dict[str, list[str]] = {}
        for adr in self.adrs:
            if not adr.readable:
                continue
            values = adr.frontmatter.get("supersedes")
            members = (
                values if isinstance(values, list) else ([] if values is None else [values])
            )
            for target in members:
                self.supersedes.setdefault(str(target), []).append(adr.id)
        self._done: dict[str, bool] = {}
        self._accepted: frozenset | None = None
        self._spec_files: set[str] | None = None
        self._approved: bool | None = None

    def note_unreadable(self, rel: str) -> None:
        if rel not in self.deps:
            self.deps.append(rel)

    def story_done(self, story_id: str) -> bool:
        if story_id not in self._done:
            from . import decisions

            self._done[story_id] = bool(decisions.story_done(self.root, story_id))
        return self._done[story_id]

    def accepted(self) -> frozenset:
        if self._accepted is None:
            from . import decisions

            self._accepted = frozenset(decisions.accepted_records(self.root))
        return self._accepted

    def spec_files(self) -> set[str]:
        if self._spec_files is None:
            from .digests import spec_file_set

            self._spec_files = set(spec_file_set(self.root))
        return self._spec_files

    def spec_approved(self) -> bool:
        if self._approved is None:
            self._approved = spec_approved(self.root)[0]
        return self._approved


def context(root) -> Context:
    """A fresh per-call :class:`Context` (``list``, ``refs``, ``coverage``
    build one and hand it to ``status``)."""
    return Context(root)


# -------------------------------------------------------- computed status ---

_WRITTEN_OVERRIDES = frozenset({"retired", "dropped", "withdrawn", "rejected", "stale"})


def _cycle_of(entry: Entry) -> str | None:
    """The entry's cycle when it is a safe segment; ``None`` reads no record."""
    cycle = str(entry.frontmatter.get("cycle", "") or "")
    if not cycle:
        return None
    try:
        return safe_segment(cycle)
    except StoreRefused:
        return None


def _plan_wave_lists(root, cycle: str, ident: str) -> bool:
    from .cycles import closure_read

    plan = closure_read(root, cycle, "plan", "")
    waves = (plan or {}).get("waves") or {}
    if not isinstance(waves, dict):
        return False
    return any(isinstance(wave, list) and ident in wave for wave in waves.values())


def _waves(root, entry, ctx) -> bool:
    cycle = _cycle_of(entry)
    if cycle is None:
        return False
    return _plan_wave_lists(root, cycle, entry.id)


def _admitted(root, entry, ctx) -> bool:
    from .admission import admissible

    cycle = _cycle_of(entry)
    if cycle is None:
        return False
    return bool(admissible(root, cycle, entry.id)[0])


def _story_done(root, entry, ctx) -> bool:
    return ctx.story_done(entry.id)


def _proven(root, entry, ctx) -> bool:
    """A verification property is ``proven`` when a ``verify`` closure lists
    its id under ``proven`` (plan widen/wave-3/survey-upkeep.md 3.7), the
    one fact :func:`vsdd.state.decisions.proven_properties` reads."""
    from .decisions import proven_properties

    return entry.id in proven_properties(root)


def _implemented(root, entry, ctx) -> bool:
    """A contract is implemented when a ``done`` story names it (D10 row 4).
    The stories come from the call's context, read once: the context maps
    each contract to the stories that name it. The stories it could not
    read are noted here — any of them may name this contract, so the
    answer is not measurable without them."""
    for rel in ctx.unreadable_stories:
        ctx.note_unreadable(rel)
    hit = False
    for story_id in ctx.contract_stories.get(entry.id, ()):
        if ctx.story_done(story_id):
            hit = True
    return hit


def _accepted(root, entry, ctx) -> bool:
    return entry.id in ctx.accepted()


def _superseded(root, entry, ctx) -> bool:
    """An accepted ADR names this one in ``supersedes`` (D10 row 5). Whole
    values are compared — ``ADR-0010`` never supersedes ``ADR-001`` (a
    finding of the widening). An unreadable ADR leaves the edge unknown: it
    is noted, the answer not measurable without it."""
    for adr in ctx.adrs:
        if not adr.readable:
            ctx.note_unreadable(adr.rel)
    accepted = ctx.accepted()
    return any(adr_id in accepted for adr_id in ctx.supersedes.get(entry.id, ()))


def _epic_done(root, entry, ctx) -> bool:
    """Every story of the epic's directory is done or dropped (D10 row 6).
    Stories come from the call's context; an unreadable one leaves the epic's
    state unknown and is noted."""
    directory = Path(entry.rel).parent
    found = 0
    for story in ctx.stories:
        if Path(story.rel).parent != directory:
            continue
        if not story.readable:
            ctx.note_unreadable(story.rel)
            continue
        found += 1
        if str(story.frontmatter.get("status", "")) == "dropped":
            continue
        if not ctx.story_done(story.id):
            return False
    return found > 0


def _spec_status(root, entry, ctx) -> str | None:
    from .decisions import decision_status, latest_decision

    if entry.kind == "brief":
        hit = latest_decision(root, "brief")
        if hit is not None and decision_status(root, hit[0]) == "approved":
            return "approved"
        return None
    if entry.kind == "verification-property":
        return "active" if ctx.spec_approved() else None
    if entry.rel in ctx.spec_files():
        return "approved" if ctx.spec_approved() else None
    return None


def spec_approved(root) -> tuple[bool, str]:
    """The one meaning of "the specification is approved" (decision D10)."""
    from .decisions import spec_approved as approved

    return approved(root)


def status(root, entry: Entry, ctx: Context | None = None) -> str:
    """The computed status of one entry (decision D10). A written terminal
    status is shown; else the first row that holds; else as written. Raises
    ``StoreError`` (a corrupt closure or decision) and ``ConfigError`` — no
    status is guessed when a record cannot be read. Pass a :class:`Context`
    to share the call's one index and one read of the stores."""
    root = Path(root)
    if ctx is None:
        ctx = Context(root)
    written = str(entry.frontmatter.get("status", "") or "")
    if written in _WRITTEN_OVERRIDES:
        return written
    for kinds, name, predicate in _status_rows():
        if entry.kind not in kinds:
            continue
        if name in ("in-progress", "ready") and _cycle_of(entry) is None:
            continue
        try:
            if predicate(root, entry, ctx):
                return name
        except StoreRefused:
            continue  # an unsafe cycle reads no record
    if entry.kind in ("verification-property", "brief") or _in_spec_set(root, entry, ctx):
        named = _spec_status(root, entry, ctx)
        if named:
            return named
    return written


def _in_spec_set(root, entry, ctx) -> bool:
    return entry.rel in ctx.spec_files()


def _flag_state(wanted: str):
    """One flag record state's predicate (plan D7): the computed state of
    the record equals ``wanted``. Computes through
    :mod:`vsdd.flags.records`, fed from the call's one
    :class:`~vsdd.state.catalogue.Context` — its story entries and its
    delivery fact, read once per call, not once per record. The entries
    go to the reader whole, the unreadable ones among them: an unreadable
    entry's empty frontmatter matches no key, and the predicate notes
    every unreadable entry for the caller, so a listing tells a story it
    cannot read. A :class:`StoreCorrupt` out of
    :func:`vsdd.flags.records.state` (an unparsable closure read through
    ``ctx.story_done``) leaves :func:`catalogue.status` as the
    :class:`StoreError` its docstring names; ``lock_unreadable`` belongs
    to the lock path (:func:`vsdd.state.decisions.artifact_locked` through
    :func:`vsdd.flags.records.frozen`)."""
    from ..flags import records as RC

    def predicate(root, entry, ctx) -> bool:
        for story in ctx.stories:
            if not story.readable:
                ctx.note_unreadable(story.rel)
        return (
            RC.state(
                root,
                entry.frontmatter,
                stories=ctx.stories,
                story_done=ctx.story_done,
            )
            == wanted
        )

    return predicate


_STATUS_ROWS: list | None = None


def _status_rows() -> list:
    """The rows of D10 in order; ``STATUS_ROWS`` is a later unit's to append
    to (survey-build adds ``proven``). Each row is ``(kinds, name,
    predicate)``: ``kinds`` a frozenset of kind names, ``predicate(root,
    entry, ctx) -> bool`` with ``entry`` the catalogue :class:`Entry` and
    ``ctx`` the call's :class:`Context` — whose ``story_done(id)``,
    ``accepted()``, ``spec_files()`` and ``spec_approved()`` read the record
    stores once per call. A predicate raises ``StoreError`` or
    ``ConfigError`` for a record it cannot read, and returns ``False`` when
    it does not hold; ``StoreRefused`` (an unsafe cycle) is taken as no. The
    ``descoped`` story row's predicate (ORCH-762) is bound late — a lambda
    over :func:`_story_descoped`, named below this table's one build at
    import — so the build names the reader only when a row is asked."""
    global _STATUS_ROWS
    if _STATUS_ROWS is None:
        _STATUS_ROWS = [
            (frozenset({"story"}), "done", _story_done),
            # ORCH-762: a story whose closure carries the descope mark and no
            # recorded merge, before the in-progress row can take it. The
            # predicate is the landed one of the coverage view, bound late:
            # the table is built at import, above the reader's def.
            (frozenset({"story"}), "descoped",
             lambda root, entry, ctx: _story_descoped(root, entry)),
            (frozenset({"story"}), "in-progress", _admitted),
            (frozenset({"story"}), "ready", _waves),
            (frozenset({"contract"}), "implemented", _implemented),
            (frozenset({"adr"}), "accepted", _accepted),
            (frozenset({"adr"}), "superseded", _superseded),
            (frozenset({"epic"}), "done", _epic_done),
            # A verification property a verify closure proved (survey-upkeep
            # 3.7): the row reads the one reader, decisions.proven_properties.
            (frozenset({"verification-property"}), "proven", _proven),
            # The flag record's computed states (plan D7; flags-core):
            # nothing writes them, and exactly one holds per record.
            (frozenset({"flag"}), "removed", _flag_state("removed")),
            (frozenset({"flag"}), "live", _flag_state("live")),
            (frozenset({"flag"}), "planned", _flag_state("planned")),
        ]
    return _STATUS_ROWS


STATUS_ROWS = _status_rows()


# ------------------------------------------------------------------ walls ---

def _reveal_classes(key: str) -> list[str]:
    from ..policy import load as load_policy

    walls = load_policy("walls")
    classes = walls.get("reveals", {}).get(key, [])
    return [name for name in classes if isinstance(name, str)]


def _path_classifier(root):
    """Membership in the classes of a path, from ``hooks.paths.classes_of``
    (a finding of the widening: no second first-match classifier over
    ``classes.toml``). The answer is every class holding the file, so a file
    of a nested class counts for its container's wall as well."""
    from ..hooks.paths import classes_of
    from ..project import Project

    project = Project(root=Path(root), state_dir=Path(root) / ".factory", worktree=None)
    memo: dict[str, frozenset[str]] = {}

    def classify(rel: str) -> frozenset[str]:
        if rel not in memo:
            found = classes_of(Path(root) / rel, project)
            memo[rel] = frozenset(name for name in found if isinstance(name, str))
        return memo[rel]

    return classify


def _visibility(root, key: str, include_walled: bool, entries):
    """ ``(visible, counters)``: a file of a class the reveal entry names is
    left out unless the flag is given. The counters count each walled file
    once per call, not once per test of ``visible`` (a finding of the
    widening)."""
    wanted = set(_reveal_classes(key))
    classify = _path_classifier(root)
    counters = {"omitted": 0, "included": 0}
    if wanted:
        for entry in entries.values():
            if wanted.intersection(classify(entry.rel)):
                counters["included" if include_walled else "omitted"] += 1

    def visible(entry: Entry) -> bool:
        return include_walled or not wanted.intersection(classify(entry.rel))

    return visible, counters


def _unreadable(entries: dict, visible) -> list[str]:
    return sorted(rel for rel, entry in entries.items() if not entry.readable and visible(entry))


def _linked(entry: Entry, ident: str) -> list[str]:
    """The ``via`` values a file's front matter and criteria give an id (D9)."""
    vias: list[str] = []
    for key, value in entry.frontmatter.items():
        if key in ("id", "title", "aliases"):
            continue
        members = value if isinstance(value, list) else [value]
        if ident in [str(member) for member in members if member is not None]:
            vias.append(key)
    for name, idents in entry.criteria:
        if ident in idents:
            vias.append(f"{entry.id}#{name}")
    return vias


def links(root, ident: str, *, include_walled: bool = False) -> dict:
    """The reverse links of one identifier (D8, D9): the targets that are the
    id — its file, the item bearing it, or a file listing it in ``aliases`` —
    and the files that link to it. Without the flag, each file of a class the
    ``refs --include-walled`` reveal names is left out; an id whose own file
    is left out is unknown."""
    root = Path(root)
    ident = str(ident)
    ctx = Context(root)
    entries = ctx.entries
    visible, counters = _visibility(root, "refs --include-walled", include_walled, entries)
    own = [entry for entry in entries.values() if entry.id == ident]
    if own and not all(visible(entry) for entry in own):
        # The id's own file is walled away: the id reads as unknown.
        return {
            "id": ident,
            "targets": [],
            "links": [],
            "walled": dict(counters),
            "unreadable": [],
        }
    targets: list[dict] = []
    seen: set[str] = set()
    for entry in sorted(entries.values(), key=lambda e: e.rel):
        if not visible(entry):
            continue
        is_target = entry.id == ident or ident in [
            str(alias) for alias in (entry.frontmatter.get("aliases") or []) if alias
        ]
        defined = ident in [str(item[0]) for item in entry.items]
        if (is_target or defined) and entry.rel not in seen:
            seen.add(entry.rel)
            targets.append(
                {
                    "kind": entry.kind,
                    "id": entry.id,
                    "path": entry.rel,
                    "title": entry.title,
                    "status": status(root, entry, ctx),
                }
            )
    back: list[dict] = []
    for entry in sorted(entries.values(), key=lambda e: e.rel):
        if not visible(entry) or not entry.readable:
            continue
        for via in _linked(entry, ident):
            back.append(
                {
                    "kind": entry.kind,
                    "id": entry.id,
                    "path": entry.rel,
                    "via": via,
                }
            )
    return {
        "id": ident,
        "targets": targets,
        "links": back,
        "walled": dict(counters),
        "unreadable": _unreadable(entries, visible),
    }


# ---------------------------------------------------------------- coverage --

def coverage(root, *, include_walled: bool = False) -> dict:
    """The derived coverage and traceability view (D8): per contract the
    stories, criteria, properties and scenarios that reach it; the
    capabilities and screens with what reaches them. A story whose own
    cycle's story closure holds ``descoped`` and no recorded merge
    (``delivery.merged_sha``) is listed apart in each contract's row under
    ``descoped`` and never counts as cover; a descoped story whose merge is
    recorded is read as any delivered story and counts as cover — a merged
    delivery wins (ORCH-726; ORCH-921). The contracts no other story's
    criterion reaches are the view's top key ``descoped``, and
    ``uncovered`` stays the list it would be without the descope."""
    root = Path(root)
    ctx = Context(root)
    entries = ctx.entries
    visible, counters = _visibility(root, "coverage --include-walled", include_walled, entries)
    table: dict[str, dict] = {}
    for entry in entries.values():
        if entry.kind != "contract" or not visible(entry):
            continue
        if str(entry.frontmatter.get("status", "")) == "retired":
            continue  # a retired contract is not listed
        table[entry.id] = {
            "id": entry.id,
            "path": entry.rel,
            "status": status(root, entry, ctx),
            "stories": [],
            "criteria": [],
            "properties": [],
            "scenarios": [],
        }
    lost: dict[str, list] = {}  # contract -> the criteria of descoped stories (ORCH-726)
    for story in entries.values():
        if story.kind != "story" or not visible(story):
            continue
        if str(story.frontmatter.get("status", "")) == "dropped":
            continue  # a dropped story covers nothing
        contracts = [str(c) for c in (story.frontmatter.get("contracts") or [])]
        if _story_descoped(root, story):
            # ORCH-726: a descoped story is listed apart and never counts as
            # cover; its criteria are kept aside, so that `uncovered` stays
            # the list it was and the contract reads descoped with its story.
            for contract in contracts + [one for _name, idents in story.criteria for one in idents]:
                if contract in table and story.id not in table[contract].setdefault("descoped", []):
                    table[contract]["descoped"].append(story.id)
            for name, idents in story.criteria:
                for ident in idents:
                    if ident in table:
                        lost.setdefault(ident, []).append(f"{story.id}#{name}")
            continue
        for contract in contracts:
            if contract in table:
                table[contract]["stories"].append(story.id)
        for name, idents in story.criteria:
            for ident in idents:
                if ident in table:
                    table[ident]["criteria"].append(f"{story.id}#{name}")
    for other_kind, field_name in (("verification-property", "properties"), ("holdout-scenario", "scenarios")):
        for other in entries.values():
            if other.kind != other_kind or not visible(other):
                continue
            for contract in [str(c) for c in (other.frontmatter.get("contracts") or [])]:
                if contract in table:
                    table[contract][field_name].append(other.id)
    contracts = [table[ident] for ident in sorted(table, key=_natural)]
    uncovered = [row["id"] for row in contracts if not row["criteria"] and row["id"] not in lost]
    descoped = [row["id"] for row in contracts if not row["criteria"] and row["id"] in lost]
    capabilities = _capability_rows(root, entries, visible)
    screens = _screen_rows(root, entries, visible)
    view = {
        "contracts": contracts,
        "uncovered": uncovered,
        "capabilities": capabilities,
        "screens": screens,
        "walled": dict(counters),
        "unreadable": _unreadable(entries, visible),
    }
    if descoped:  # the key stands only where a contract is descoped with its story
        view["descoped"] = descoped
    return view


def _story_descoped(root, story) -> bool:
    """Whether the story's closure of its own cycle (the story file's
    ``cycle``) holds ``descoped`` — the mark the survey's descope writes
    (ORCH-726) — and its delivery is not recorded: a closure that also holds
    ``delivery.merged_sha`` sets the story apart not (ORCH-921, a merged
    delivery wins, the one expression the change log's lister reads the pair
    by, so the view, the traceability row and the packet's lines tell a
    descoped-and-merged story as delivered everywhere). A story with no safe
    cycle, or no closure, is not; a closure
    that cannot be read is not either — ANY fault the read raises is taken
    as no (the ruling to ORCH-795: a closure the view cannot read says
    nothing of a descope), for a damaged record the base's view never read:
    the view answers as it would without the descope rule, and the story's
    own readers still refuse on the record as they do on the base. The catch
    is spelled out because every fault a read of a store record can leave is
    one the base never met: a :class:`StoreRefused` or
    :class:`StoreCorrupt`, a decoding error, a JSON the parser refuses (the
    int-digit limit among them), a nesting it cannot climb, a record it
    cannot find. And a closure that is not a regular file (a FIFO in its
    place, a folder, a device, however a link points at them) is turned away
    before the read, so the view never waits on a record whose read does not
    end; the path itself is taken inside the same try, where an id that is
    no safe segment raises."""
    cycle = _cycle_of(story)
    if cycle is None:
        return False
    from .cycles import closure_path, closure_read

    try:
        path = closure_path(root, cycle, "story", story.id)
        if not stat.S_ISREG(os.stat(path).st_mode):
            return False
        closure = closure_read(root, cycle, "story", story.id)
    except (StoreRefused, StoreCorrupt, UnicodeDecodeError, ValueError,
            RecursionError, OSError):
        return False
    record = closure or {}
    # A merged delivery wins (ORCH-921, the ruling on the third round's
    # report): the code the merge shipped is in the release, so the mark
    # sets a story apart only while its delivery is not recorded — the one
    # expression the change log's lister reads the pair by
    # (gates/release_files.py::stories).
    return bool(record.get("descoped")
                and not (record.get("delivery") or {}).get("merged_sha"))


# The public name of the view's guarded read of a story's mark: a reader
# outside this module (the release packet's row) asks the mark through the
# same guard and imports no underscore name.
story_descoped = _story_descoped


def _capability_rows(root, entries, visible) -> list[dict]:
    contracts: dict[str, list[str]] = {}
    for entry in entries.values():
        if entry.kind != "contract":
            continue
        cap = entry.frontmatter.get("capability")
        if cap:
            contracts.setdefault(str(cap), []).append(entry.id)
    epics: dict[str, list[str]] = {}
    for entry in entries.values():
        if entry.kind != "epic":
            continue
        for cap in entry.frontmatter.get("capabilities") or []:
            epics.setdefault(str(cap), []).append(entry.id)
    defined: dict[str, str] = {}
    for entry in entries.values():
        if entry.kind != "domain-spec":
            continue
        for ident, _title in entry.items:
            defined.setdefault(ident, entry.rel)
    rows: list[dict] = []
    for ident in sorted(set(defined) | set(contracts) | set(epics), key=_natural):
        rows.append(
            {
                "id": ident,
                "path": defined.get(ident, ""),
                "contracts": sorted(contracts.get(ident, [])),
                "epics": sorted(epics.get(ident, [])),
            }
        )
    return rows


def _screen_rows(root, entries, visible) -> list[dict]:
    screens: dict[str, str] = {}
    for entry in entries.values():
        if entry.kind == "screen" and visible(entry):
            screens.setdefault(entry.id, entry.rel)
    stories: dict[str, list[str]] = {}
    flows: dict[str, list[str]] = {}
    for entry in entries.values():
        if entry.kind == "story":
            for scr in entry.frontmatter.get("screens") or []:
                stories.setdefault(str(scr), []).append(entry.id)
        if entry.kind == "flow":
            for scr in entry.frontmatter.get("screens") or []:
                flows.setdefault(str(scr), []).append(entry.id)
    rows: list[dict] = []
    for ident in sorted(set(screens) | set(stories) | set(flows), key=_natural):
        rows.append(
            {
                "id": ident,
                "path": screens.get(ident, ""),
                "stories": sorted(stories.get(ident, [])),
                "flows": sorted(flows.get(ident, [])),
            }
        )
    return rows


# ------------------------------------------------------------------ stamp ----

_SEGMENT_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
_BARE_VALUE_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_./@:+-]*$")


def _plugin_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _render_value(value) -> str:
    """A frontmatter value rendered to read back (D7): bare only when the
    frontmatter reader reads the bare text back as the same string — the
    round trip closes the class (finding WR-flags-plan-5) — double-quoted
    when it would be misread: a YAML 1.1 spelling of a bool or null, a
    number spelled in any of YAML's ways, a float, a trailing colon among
    them."""
    if isinstance(value, bool):
        return "true" if value else "false"
    text = str(value)
    if text and _BARE_VALUE_RE.fullmatch(text) and not text[-1] == ":" \
            and _reads_back_bare(text):
        return text
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _reads_back_bare(text: str) -> bool:
    """Whether the frontmatter reader takes ``k: <text>`` bare and reads it
    back as the same string: a number, a YAML 1.1 spelling or any other
    misread sends the value to quotes (finding WR-flags-plan-5)."""
    from ..frontmatter import FrontmatterError, parse

    try:
        parsed = parse("---\nk: " + text + "\n---\n")
    except (FrontmatterError, ValueError):
        return False
    return parsed.get("k") == text


def _skeleton(root, row) -> str:
    if not row.template:
        raise ArtifactError(f"{row.name} has no skeleton; nothing stamps it")
    path = _plugin_root() / "templates" / row.template
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ArtifactError(f"{row.name}: its skeleton {row.template} is missing: {exc}") from exc


def _frontmatter_cell(kind: artifacts.Kind, key: str):
    cell = (kind.fm_spec or {}).get(key)
    return cell


def _typed(cell, raw: str, kind_name: str, key: str):
    """One given value typed by its cell: a ``list[...]`` cell splits on
    comma (D7); an allowed-values cell keeps the string."""
    descriptor = str(cell or "")
    if isinstance(cell, list):
        return raw
    base = descriptor[:-1] if descriptor.endswith("?") else descriptor
    if base == "int":
        try:
            return int(raw)
        except ValueError:
            raise ArtifactError(f"{key}: {raw!r} is not an integer") from None
    if base == "bool":
        if raw in ("true", "false"):
            return raw == "true"
        raise ArtifactError(f"{key}: {raw!r} is not true or false")
    if base.startswith("list["):
        return [part.strip() for part in raw.split(",")] if raw else []
    return raw


def _compose(kind: artifacts.Kind, ident: str, values: dict, skeleton: str) -> str:
    """The stamped text: the skeleton's keys in order, id minted, status the
    skeleton's, every required key given, a key not given left out (D7). The
    missing keys are refused together, so one refusal names the whole remedy
    (a finding of the widening)."""
    if not kind.fm_spec or not kind.template:
        raise ArtifactError(f"{kind.name} has no frontmatter to stamp")
    from ..frontmatter import split as split_frontmatter

    template_fm, _body = split_frontmatter(skeleton)
    lines: list[str] = ["---"]
    given = dict(values)
    missing = [
        key
        for key in kind.fm_spec
        if key not in ("id", "status") and key not in given and artifacts._required_key_missing(kind, key)
    ]
    if missing:
        raise ArtifactError(f"give {missing[0]}=<value> for: {', '.join(missing)}")
    status_value = template_fm.get("status", "")
    for key in kind.fm_spec:
        if key == "id":
            lines.append(f"id: {_render_value(ident)}")
            continue
        if key == "status":
            lines.append(f"status: {_render_value(status_value)}")
            continue
        if key in given:
            value = _typed(kind.fm_spec[key], given.pop(key), kind.name, key)
            if isinstance(value, list):
                rendered = "[" + ", ".join(_render_value(item) for item in value) + "]"
            else:
                rendered = _render_value(value)
            lines.append(f"{key}: {rendered}")
            continue
    lines.append("---")
    body = skeleton.split("---", 2)[-1]
    return "\n".join(lines) + body


def _segment_name(kind: artifacts.Kind, name: str) -> str:
    """The path below the kind's directory for a named kind, checked (5.4.1)."""
    if not name:
        raise ArtifactError(f"{kind.name} needs its name as the second word")
    parts = name.split("/")
    for part in parts:
        if not _SEGMENT_RE.fullmatch(part):
            raise ArtifactError(
                f"{name!r} is not a name of lowercase letters, digits and dashes joined by /"
            )
    base = kind.raw_glob.split(",", 1)[0].strip()
    base = artifacts._WORD_PLACEHOLDER_RE.sub("*", base)
    segments = base.split("/")
    directory = []
    for segment in segments[:-1]:
        if "*" in segment:
            break
        directory.append(segment)
    file_part = segments[-1]
    ext = kind.ext
    rel = "/".join(directory + parts) + ext
    del file_part
    return rel


def _single_file_rel(kind: artifacts.Kind) -> str:
    base = kind.raw_glob.split(",", 1)[0].strip()
    return artifacts._WORD_PLACEHOLDER_RE.sub("*", base)


def stamp(root, kind: str, name: str = "", values=None, *, config, tidy: bool = True) -> dict:
    """Write one artifact of ``kind`` from its skeleton (5.2): the next free
    id (or the named path), rendered, checked, linked into place under
    ``flush.lock``. ``ArtifactError`` for each refusal, ``StoreBusy`` when the
    lock is not had. Returns ``{kind, id, path, created}``. With
    ``tidy=False`` a stem kind's name is held to the row's ``id`` cell in
    place of the tidy key form (plan widen/wave-3/flags-plan.md 3.4): the
    inherited keys any existing code may already read."""
    root = Path(root)
    values = {str(k): str(v) for k, v in (values or {}).items()}
    registry_ = artifacts.registry()
    if kind not in registry_.kinds:
        raise ArtifactError(
            f"no artifact kind named {kind!r}; the kinds are: {_kind_names()}"
        )
    row = registry_.kinds[kind]
    if row.mint and row.id_re is None:
        # a minted kind with no id row: ``new`` derives no path for it, so it
        # is refused before the lock, naming the command that stamps it
        # (a finding of the widening; a review report is review prepare's).
        raise ArtifactError(
            f"{kind} is not stamped by new: its owning command mints the id "
            f"(review-report: vsdd review prepare, the verdicts unit)"
        )
    if values:
        if row.fm_spec is None:
            raise ArtifactError(
                f"{', '.join(sorted(values))}: a {kind} takes no key=value"
            )
        if "id" in values:
            raise ArtifactError("id is minted or derived from the path; give no id=")
        if "status" in values:
            raise ArtifactError("status comes from the skeleton; give no status=")
        unknown = [key for key in values if key not in row.fm_spec]
        if unknown:
            raise ArtifactError(f"{', '.join(sorted(unknown))}: no such key of a {kind}")
    skeleton = _skeleton(root, row) if row.template else None
    if skeleton is None:
        raise ArtifactError(f"{kind} has no skeleton; nothing stamps it")
    from . import mint_sites as _ms
    from .minting import on as _mint_on

    if row.mint and _ms.minted(kind, name) and _mint_on(root):
        # T-MINT: the mint is a first branch, outside this flush lock (plan
        # widen/wave-5/team-mint.md D1); the id is taken inside a sync and
        # the command answers it only once the remote holds the file.
        return _stamp_minted(root, row, kind, name, values, skeleton, config)
    attempts = 0
    with locked(root, "flush.lock"):
        while True:
            # 5.2, the kill points: (1) the number or the existence test,
            # (2) render and check, (3) the temporary file, (4) the link.
            # A minted kind repeats from 1 while the path is taken, at most
            # 20 times; another kind answers created: false.
            if row.mint:
                ident = artifacts.next_id(root, kind, name)
                rel = row.expected_rel(ident)
                if (root / rel).exists():
                    attempts += 1
                    if attempts >= 20:
                        return {"kind": kind, "id": ident, "path": rel, "created": False}
                    continue
            elif name:
                if getattr(row, "stem", ""):
                    # flags-core (plan D12): a stem kind's name is the id,
                    # held to the tidy key form; the path is the encoded
                    # stem's, which the id cell of any text cannot derive.
                    # tidy=False (flags-plan 3.4) holds the name to the row's
                    # id cell instead: the inherited keys' wider form.
                    from ..flags.records import TIDY_RE

                    if tidy:
                        if not TIDY_RE.fullmatch(name):
                            raise ArtifactError(
                                f"{name!r} is not a key of lowercase letters, digits, "
                                "dots, dashes and underscores beginning with a letter "
                                "or digit"
                            )
                    elif row.id_re is None or row.id_re.fullmatch(name) is None:
                        raise ArtifactError(f"{name!r} is outside the {kind} id cell")
                    rel = row.expected_rel(name)
                    if rel is None:
                        raise ArtifactError(f"{name!r} has no path: its file name passes 255 bytes")
                    ident = name
                else:
                    rel = _segment_name(row, name)
                    if artifacts.kind_of(rel) != kind:
                        raise ArtifactError(f"{name!r} is no path of a {kind}")
                    ident = row.id_of(rel) or ""
                if (root / rel).exists():
                    return {"kind": kind, "id": "", "path": rel, "created": False}
            else:
                rel = _single_file_rel(row)
                if "*" in Path(rel).name:
                    raise ArtifactError(f"{kind} needs its name as the second word")
                if (root / rel).exists():
                    return {"kind": kind, "id": "", "path": rel, "created": False}
                ident = row.id_of(rel) or Path(rel).stem
            # The lock rule of new (1.3), one reader for every lock: the
            # specification set while it is approved and no amendment runs,
            # the two guidance files while a cycle is open, and the record
            # stores' frozen kinds (artifact_lock; flags-core adds its
            # branch above this lock line).
            from . import artifact_lock

            lock = artifact_lock.write_lock(root, rel)
            if lock is not None:
                raise ArtifactError(artifact_lock.reason(lock))
            if row.fm_spec is None:
                text = skeleton  # a comments skeleton: stamped as it stands
            else:
                text = _compose(row, ident, values, skeleton)
            problems = artifacts.check_text(rel, text, config=config, references=root)
            if problems:
                detail = "; ".join(f"{p.code}: {p.message}" for p in problems[:5])
                raise ArtifactError(f"{rel} would not validate: {detail}")
            final = root / rel
            # 5.4.1: the resolved path lies under the state directory, and no
            # segment below .factory is a symlink that resolves it elsewhere
            # (a finding of the widening). Checked before anything is created:
            # a refusal must not leave directories outside, and a dangling
            # symlink is refused here, not a mkdir error deeper in.
            probe = root
            for part in Path(rel).parts[:-1]:
                probe = probe / part
                if part != ".factory" and probe.is_symlink():
                    raise ArtifactError(
                        f"{name!r} resolves through the symlink "
                        f"{probe.relative_to(root).as_posix()!r}; it is refused"
                    )
            if not final.parent.resolve().is_relative_to((root / ".factory").resolve()):
                raise ArtifactError(f"{rel!r} resolves outside the state directory")
            final.parent.mkdir(parents=True, exist_ok=True)
            tmp_dir = root / ".factory" / "local" / "tmp"
            tmp_dir.mkdir(parents=True, exist_ok=True)
            tmp = tmp_dir / f".{final.name}.{os.getpid()}.tmp"
            tmp.write_text(text, encoding="utf-8")
            try:
                try:
                    os.link(tmp, final)
                except FileExistsError:
                    # (5.3) new creates and never replaces: the link refused
                    # leaves the bytes at the path alone.
                    if row.mint:
                        attempts += 1
                        if attempts >= 20:
                            return {"kind": kind, "id": ident, "path": rel, "created": False}
                        continue
                    return {"kind": kind, "id": ident, "path": rel, "created": False}
            finally:
                tmp.unlink(missing_ok=True)
            return {"kind": kind, "id": ident, "path": rel, "created": True}


def _stamp_minted(root, row, kind: str, name: str, values: dict, skeleton: str,
                  config) -> dict:
    """``stamp`` on a team clone (T-MINT; plan widen/wave-5/team-mint.md
    3.2): the id is minted inside a sync through :func:`vsdd.state.minting.
    mint`, which takes this site's request — the group and each ``key=``
    value given — and calls the render once a round, after that round's
    sync. The render applies the lock rule, composes the text as ``stamp``
    does and checks it with ``check_text``; each refusal is ``stamp``'s own
    :class:`ArtifactError`. Every other failed mint refuses with M-MINT,
    as a busy state does."""
    from . import mint_sites as ms
    from . import artifact_lock

    values = dict(values or {})
    # The request is hashed in the file's own field order — the kind's
    # ``fm_spec`` — so a caller that names the same values in another order
    # keeps one digest, and a lost answer is recovered under any ordering
    # instead of minting a second file (WR-team-mint-9). Fields outside the
    # kind's frontmatter follow, sorted, for the same steadiness.
    request: dict = {}
    if name:
        request["group"] = name
    for key in (row.fm_spec or {}):
        if key in values:
            request[key] = values[key]
    for key in sorted(one for one in values if one not in request):
        request[key] = values[key]

    def render(ident: str):
        rel = row.expected_rel(ident)
        # The mint holds sync.lock; the reads take flush.lock inside it —
        # the order the lock rule states (topics/team-records.md, Ids;
        # WR-team-mint-2 part 3), as every render of the five sites does.
        with locked(root, "flush.lock"):
            lock = artifact_lock.write_lock(root, rel)
            if lock is not None:
                raise ArtifactError(artifact_lock.reason(lock))
            text = skeleton if row.fm_spec is None else _compose(row, ident, values, skeleton)
            problems = artifacts.check_text(rel, text, config=config, references=root)
        if problems:
            detail = "; ".join(f"{p.code}: {p.message}" for p in problems[:5])
            raise ArtifactError(f"{rel} would not validate: {detail}")
        return rel, text.encode("utf-8")

    result = ms.through(root, kind, name, request, render)
    if not result["ok"]:
        raise ArtifactError(ms.line(result))
    return {"kind": kind, "id": result["id"], "path": result["path"],
            "created": True}


#: The kind's shipped skeleton, one read for every minter of it — the
#: review report's path, plan H5. ``CAT.skeleton`` is the public name.
skeleton = _skeleton


# -------------------------------------------------------------- skeletons ---

def skeleton_problems(templates_dir=None) -> list[str]:
    """Empty when the skeletons and the registry rows agree (D11)."""
    root_dir = Path(templates_dir) if templates_dir else _plugin_root() / "templates"
    problems: list[str] = []
    seen: set[str] = set()
    for name, kind in sorted(artifacts.registry().kinds.items()):
        if not kind.template:
            continue
        path = root_dir / kind.template
        if not path.is_file():
            problems.append(f"{name}: skeleton {kind.template} is missing")
            continue
        seen.add(kind.template)
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            problems.append(f"{name}: skeleton {kind.template} cannot be read: {exc}")
            continue
        problems.extend(_skeleton_problems(name, kind, text))
    for path in sorted(root_dir.iterdir()) if root_dir.is_dir() else []:
        if path.name not in seen and path.is_file() and path.name != ".gitkeep":
            problems.append(f"{path.name}: no artifact kind carries this skeleton")
    return problems


def _skeleton_problems(name: str, kind: artifacts.Kind, text: str) -> list[str]:
    problems: list[str] = []
    lines = text.splitlines()
    if len(lines) > 40:
        problems.append(f"{name}: skeleton {kind.template} is {len(lines)} lines; at most 40")
    if kind.fmt in ("toml", "json", "raw") or kind.fm_spec is None:
        for line in lines:
            if line.strip() and not line.strip().startswith("#"):
                problems.append(f"{name}: a {kind.fmt or 'body'} skeleton is comments")
                break
        return problems
    if not lines or lines[0].strip() != "---":
        problems.append(f"{name}: skeleton {kind.template} starts with no frontmatter block")
        return problems
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        problems.append(f"{name}: skeleton {kind.template} has no closed frontmatter block")
        return problems
    block = [line for line in lines[1:end] if line.strip()]
    keys = [line.split(":", 1)[0].strip() for line in block]
    if keys != list(kind.fm_spec or {}):
        wanted = list(kind.fm_spec or {})
        missing = [key for key in wanted if key not in keys]
        detail = f"missing {missing}" if missing else f"got {keys}"
        problems.append(f"{name}: skeleton keys are not the row's keys in order: {detail}")
    for line in block:
        key, _, value = line.partition(":")
        key = key.strip()
        if key == "status":
            # D11: the status holds the first allowed value of the row's list,
            # or is empty for an untyped cell (a finding of the widening).
            cell = (kind.fm_spec or {}).get("status")
            value = value.strip()
            if isinstance(cell, list):
                expected = str(cell[0])
                if value != expected:
                    problems.append(
                        f"{name}: skeleton status holds {value!r}; the first allowed "
                        f"value is {expected!r}"
                    )
                continue
            if value:
                problems.append(f"{name}: skeleton status holds {value!r}; it is empty")
            continue
        if value.strip():
            problems.append(f"{name}: skeleton key {key} holds {value.strip()!r}; it is empty")
    body = lines[end + 1 :]
    wanted = list(kind.headings)
    for heading in wanted:
        hits = [i for i, line in enumerate(body) if line.strip() == f"## {heading}"]
        if not hits:
            problems.append(f"{name}: skeleton has no '## {heading}' heading")
            continue
        under = body[hits[0] + 1] if hits[0] + 1 < len(body) else ""
        if not under.strip():
            problems.append(f"{name}: the '## {heading}' heading has no line under it")
    if not wanted and not any(line.strip() for line in body):
        problems.append(f"{name}: the skeleton body says nothing")
    return problems
