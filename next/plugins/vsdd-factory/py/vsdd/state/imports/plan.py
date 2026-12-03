"""The pure planner of the import (plan 3.2, D2, D4 to D8).

``build_plan`` maps the old mount's files to the new tree and nothing else:
no write, no git, no store. A dry run, an import and a restart therefore
agree file for file (D2). Every planned file is checked with the artifact
registry's own ``check_text`` at its new path, its own path waived and
references off (D4); the check's verdicts route the file to imported,
waived, nonconforming or left out. ``build_plan`` never raises (P7): a file
the planner cannot read is a left-out entry, never an exception.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

from ...config import loads as load_config
from ..artifacts import check_text, kind_of, registry
from . import oldfm, rules
from .emit import render

__all__ = ["Plan", "build_plan"]

#: Error codes a file may carry into the new tree (plan D4): imported as it
#: is and listed ``nonconforming``; its next edit must conform it. A long
#: body line reports as ``size_cap`` -- as does an over-cap file, whose own
#: path the check has waived; the planner measures the size itself and lists
#: an over-cap file under ``waived`` instead.
CONFORM_LATER_CODES = frozenset(
    {"heading_missing", "criterion_contract", "forbidden_pattern", "table_malformed", "size_cap"}
)


def _conform_later(kind: str) -> frozenset:
    """``CONFORM_LATER_CODES`` for one file's kind, widened by the heading
    ``id_mismatch`` of a kind that holds items (ORCH-124): an old project's
    domain or supplement file with one heading such as ``## CAP-01:`` is
    imported as it is and listed ``nonconforming`` — today it is imported
    without a word — where an ``id_mismatch`` of any other kind stays
    fatal."""
    if any(item.in_kind == kind for item in (registry().items or {}).values()):
        return CONFORM_LATER_CODES | {"id_mismatch"}
    return CONFORM_LATER_CODES

#: Stories one request carries at most (plan 3.4: 60 stories a request).
STORIES_PER_REQUEST = 60

#: A story number is two digits: 99 stories a epic, then it spills (D6).
MAX_STORY_NUMBER = 99

_EPIC_ID = re.compile(r"(?:E|EPIC)-(\d+)", re.IGNORECASE)
_STORY_ID = re.compile(r"S-(\d+)\.(\d{2})")
_DATE_STEM = re.compile(r"(\d{4}-\d{2}-\d{2})(?:-(.+))?$")


class _WaivingConfig:
    """A config view whose ``[caps] waived`` names one path: the checked
    file's own path is waived for the size check (plan D4); every other cell
    stands as the loader filled it."""

    def __init__(self, data: dict, path: str):
        caps = dict(data.get("caps") or {})
        caps["waived"] = [each for each in caps.get("waived", []) if each != path] + [path]
        self.data = {**data, "caps": caps}


@dataclass(frozen=True)
class Plan:
    """The whole plan: the files, the record ids, and every list the report
    shows. ``writes`` is keyed by the new project-relative path."""

    writes: dict[str, bytes]
    done: tuple[str, ...]
    accepted: tuple[str, ...]
    proven: tuple[str, ...]
    contracts: tuple[str, ...]
    requests: tuple[dict, ...]
    converted: tuple[dict, ...]
    left_out: tuple[dict, ...]
    nonconforming: tuple[dict, ...]
    waived: tuple[dict, ...]
    renamed: tuple[dict, ...]
    defaults: tuple[dict, ...]
    not_imported: tuple[str, ...]


@dataclass
class _Out:
    """The mutable accumulator behind the frozen :class:`Plan`."""

    writes: dict[str, bytes] = field(default_factory=dict)
    done: list[str] = field(default_factory=list)
    accepted: list[str] = field(default_factory=list)
    proven: list[str] = field(default_factory=list)
    contracts: list[str] = field(default_factory=list)
    requests: list[dict] = field(default_factory=list)
    converted: list[dict] = field(default_factory=list)
    left_out: list[dict] = field(default_factory=list)
    nonconforming: list[dict] = field(default_factory=list)
    waived: list[dict] = field(default_factory=list)
    renamed: list[dict] = field(default_factory=list)
    defaults: list[dict] = field(default_factory=list)
    not_imported: list[str] = field(default_factory=list)
    now: str = ""
    epics: dict = field(default_factory=dict)       # epic number -> title
    in_flight: list[tuple] = field(default_factory=list)  # (epic, id)

    def drop(self, rel: str, reason: str) -> None:
        self.left_out.append({"path": rel, "reason": reason})


def build_plan(files: dict[str, bytes], *, now: str, head: str, release_tag: str,
               config_text: str) -> Plan:
    """The plan as a pure function of its arguments (plan 3.2).

    ``files`` maps the old mount's paths (as ``git ls-files -z`` lists them)
    to their bytes. ``config_text`` is the ``factory.toml`` the detection
    rendered; the import's ``[caps]`` appendix hangs off it. ``head`` is the
    integration branch's commit and ``release_tag`` the old release tag,
    facts of the baseline record the applier writes, never the planner.
    """
    del head, release_tag  # the applier's record facts (plan 3.4)
    out = _Out()
    out.now = now
    config = load_config(config_text)
    data = getattr(config, "data", config) or {}
    kinds = registry().kinds

    stories: list[tuple[str, dict, str, rules.Verdict]] = []
    holdouts: list[tuple[str, str, rules.Verdict]] = []

    for rel in sorted(files):
        try:
            text = (files[rel].decode("utf-8") if isinstance(files[rel], bytes)
                    else str(files[rel]))
        except UnicodeDecodeError:
            text = None
        if text is not None and not text.strip():
            out.drop(rel, "unreadable")
            continue
        try:
            verdict = rules.classify(rel, text or "")
        except oldfm.Unread as exc:
            out.drop(rel, _unread_reason(exc))
            continue
        if verdict.kind in ("leave", "none"):
            out.not_imported.append(rel)
        elif text is None and verdict.kind != "design-system":
            # bytes no text kind can read: left out (plan 5.1), where only
            # the raw kinds ride undecoded (WR-importer-1)
            out.drop(rel, "unreadable")
        elif verdict.kind == "deferred-item":
            _plan_register(out, rel, text, now)
        elif verdict.kind == "holdout-scenario":
            holdouts.append((rel, text, verdict))
        elif verdict.kind == "story":
            fm, body = _old_parts(out, rel, text)
            if fm is not None:
                stories.append((rel, text, fm, body, verdict))
        else:
            _emit_one(out, rel, text or "", verdict, data, kinds, raw=files[rel])

    _plan_holdouts(out, holdouts, data, kinds)
    _plan_stories(out, stories, data, kinds)
    _plan_requests(out)

    out.done.sort()
    out.accepted.sort()
    out.proven.sort()
    out.contracts.sort()
    out.not_imported.sort()
    out.converted.sort(key=lambda entry: entry["from"])
    out.left_out.sort(key=lambda entry: entry["path"])
    out.nonconforming.sort(key=lambda entry: entry["path"])
    out.waived.sort(key=lambda entry: entry["path"])
    out.defaults.sort(key=lambda entry: (entry["path"], entry["key"]))
    return Plan(
        writes=dict(out.writes),
        done=tuple(out.done),
        accepted=tuple(out.accepted),
        proven=tuple(out.proven),
        contracts=tuple(out.contracts),
        requests=tuple(out.requests),
        converted=tuple(out.converted),
        left_out=tuple(out.left_out),
        nonconforming=tuple(out.nonconforming),
        waived=tuple(out.waived),
        renamed=tuple(out.renamed),
        defaults=tuple(out.defaults),
        not_imported=tuple(out.not_imported),
    )


def _unread_reason(exc: oldfm.Unread) -> str:
    """The left-out reason of an unread old file (plan 5.1)."""
    if exc.code == "unreadable":
        return "unreadable"
    if exc.code == "register_unread":
        return "register_unread"
    return "unread"


# --------------------------------------------------------------- one file ---


def _old_parts(out: _Out, rel: str, text: str) -> tuple[dict | None, str]:
    try:
        return oldfm.read(text)
    except oldfm.Unread as exc:
        out.drop(rel, "unreadable" if exc.code == "unreadable" else "unread")
        return None, ""


def _emit_one(out: _Out, rel: str, text: str, verdict: rules.Verdict, data: dict,
              kinds, *, ident: str | None = None, extra: dict | None = None,
              raw: bytes | None = None, old_id: str = "") -> bool:
    """Convert one classified file and, when the check allows it, plan the
    write. ``ident`` and ``extra`` carry the story pass's renumbering,
    ``old_id`` is the story's former identifier (its prefix leaves the
    title), ``raw`` the file's own bytes. Returns True when the file went
    in."""
    unfit = next(
        (part for part in verdict.reason.split(",")
         if part in ("id_unfit", "status_unknown")),
        "",
    )
    if unfit:
        # The reasons the rules keep with the file: an id or a status the
        # registry does not admit is a left-out entry of its own, never a
        # plain wrong_kind (WR-importer-7).
        out.drop(rel, unfit)
        return False
    if verdict.kind == "design-system":
        # A raw kind: the bytes ride unchanged, no frontmatter, no rewrite,
        # no decode (a PNG, a Latin-1 file: WR-importer-1).
        return _accept_raw(out, rel, verdict, raw if raw is not None else text.encode("utf-8"), kinds)
    fm, body = _old_parts(out, rel, text)
    if fm is None:
        return False
    entry = kinds.get(verdict.kind)
    spec = entry.fm_spec if entry is not None and isinstance(entry.fm_spec, dict) else {}
    ident = verdict.id if ident is None else ident
    title = _title_of(fm, body, ident, old_id)
    if title is None:
        out.drop(rel, "title_unread")
        return False
    order = list(dict.fromkeys(["id", "title", "status", *spec]))
    front: dict = {}
    if "id" in spec and ident:
        front["id"] = ident
    front["title"] = title
    if "status" in spec and verdict.status:
        front["status"] = verdict.status
    mapped = _mapped_front(out, rel, verdict, spec, fm)
    if mapped is None:
        return False
    front.update(mapped)
    if extra:
        front.update(extra)
    new_text = render(front, order) + "\n" + _rewrite_body(body, verdict.kind)
    accepted = _accept(out, rel, verdict, new_text, data, kinds, ident=ident)
    if accepted and verdict.kind == "epic":
        match = re.fullmatch(r"\.factory/stories/E-(\d+)/epic\.md", verdict.to)
        if match:
            out.epics[int(match.group(1))] = title
    return accepted


def _accept_raw(out: _Out, rel: str, verdict: rules.Verdict, raw: bytes, kinds) -> bool:
    """The D4 routing of one raw (design-system) file: its bytes ride as
    they are, measured for the cap and never decoded."""
    if kind_of(verdict.to) != verdict.kind:
        out.drop(rel, "wrong_kind")
        return False
    out.writes[verdict.to] = raw
    out.converted.append({"from": rel, "to": verdict.to, "kind": verdict.kind,
                          "id": verdict.id})
    cap = kinds[verdict.kind].max_bytes
    if cap is not None and len(raw) > cap:
        out.waived.append({"path": verdict.to, "bytes": len(raw), "cap": cap})
    return True


def _accept(out: _Out, rel: str, verdict: rules.Verdict, new_text: str, data: dict,
            kinds, *, ident: str | None = None) -> bool:
    """The D4 routing of one converted file: check it at its own path, then
    imported, waived, nonconforming, or left out."""
    if kind_of(verdict.to) != verdict.kind:
        out.drop(rel, "wrong_kind")
        return False
    ident = verdict.id if ident is None else ident
    problems = check_text(verdict.to, new_text, config=_WaivingConfig(data, verdict.to))
    errors = [problem for problem in problems if problem.severity == "error"]
    later = _conform_later(verdict.kind)
    fatal = [problem for problem in errors if problem.code not in later]
    if fatal:
        out.drop(rel, fatal[0].code)
        return False
    out.writes[verdict.to] = new_text.encode("utf-8")
    out.converted.append({"from": rel, "to": verdict.to, "kind": verdict.kind, "id": ident})
    codes = sorted({problem.code for problem in errors} & later)
    if codes:
        out.nonconforming.append({"path": verdict.to, "codes": codes})
    cap = kinds[verdict.kind].max_bytes
    size = len(new_text.encode("utf-8"))
    if cap is not None and size > cap:
        out.waived.append({"path": verdict.to, "bytes": size, "cap": cap})
    if verdict.kind == "contract" and verdict.status == "draft":
        out.contracts.append(ident)
    marks = verdict.marks()
    if "done" in marks and ident:
        out.done.append(ident)
    if "accepted" in marks and ident:
        out.accepted.append(ident)
    if "proven" in marks and ident:
        out.proven.append(ident)
    return True


def _mapped_front(out: _Out, rel: str, verdict: rules.Verdict, spec: dict,
                  fm: dict) -> dict | None:
    """The row's key mapping against the old frontmatter, coerced to the
    registry's types, its starred defaults recorded (D7). ``None`` when a
    needed key is unread (plan 5.1)."""
    front: dict = {}
    for key, cell in rules.keys_of(verdict.kind).items():
        source = cell.get("from", "")
        if source in ("title_or_heading", "alias"):
            continue  # the planner's D5 path, and the story pass's
        if "fixed" in cell:
            front[key] = str(cell["fixed"])
            continue
        value = fm.get(source)
        if value in (None, "") and cell.get("fallback"):
            value = fm.get(cell["fallback"])
        text = "" if value is None else str(value).strip()
        if cell.get("lower"):
            text = text.lower()
        mapping = cell.get("map", {})
        if text in mapping:
            front[key] = str(mapping[text])
            _record_default(out, verdict, cell, key, front, had=text)
            continue
        if mapping and "default" in cell and text:
            # An old value the row does not map (origin: migrated,
            # proof_method: tla) takes the cell's starred default instead of
            # riding raw into a frontmatter_invalid write (WR-importer-2).
            front[key] = str(cell["default"])
            _record_default(out, verdict, cell, key, front, had=text)
            continue
        if "single" in cell:
            front[key] = text if text == cell["single"] else str(cell.get("default", text))
            if text != cell["single"]:
                # a facade story chose its kind; only the defaulted feature
                # kind is a default (WR-importer-7)
                _record_default(out, verdict, cell, key, front, had=text)
            continue
        if text == "":
            if "default" in cell:
                front[key] = str(cell["default"])
                _record_default(out, verdict, cell, key, front, had="")
                continue
            continue  # absent with no default: the check names what is missing
        typed = _coerce(spec.get(key, "str"), value)
        if typed is None:
            out.drop(rel, f"unread:{key}")
            return None
        front[key] = typed
    return front


def _record_default(out: _Out, verdict, cell, key, front, *, had: str) -> None:
    """Plan D7: a starred default is listed, once a file rides with it. The
    map's own answers are conversions, not defaults; only a key with a
    ``default`` cell that answered from emptiness is one."""
    if "default" not in cell:
        return
    if had and "map" in cell and had in cell["map"]:
        return
    out.defaults.append({"path": verdict.to, "key": key, "value": front[key]})


def _coerce(spec, value):
    """One old value cast to the registry key's type; ``None`` when the
    value cannot ride (an optional key is dropped, a required one leaves the
    file out). A list cell is the registry's value enumeration: the value
    rides as text, the write check judges it."""
    if not isinstance(spec, str):
        return str(value)
    base = spec.rstrip("?")
    if base.startswith("list"):
        items = value if isinstance(value, list) else [value]
        return [str(each) for each in items]
    if isinstance(value, list):
        return None
    if base == "int":
        try:
            return int(str(value).strip())
        except ValueError:
            return None
    if base == "bool":
        text = str(value).strip().lower()
        return text == "true" if text in ("true", "false") else None
    return str(value)


def _title_of(fm: dict, body: str, ident: str, old_id: str = "") -> str | None:
    """Plan D5: the old ``title`` key, else the first level-1 heading less a
    leading ``<words> <id>:``. No title anywhere leaves the file out. A
    level-2 heading is no title (WR-importer-7); ``old_id`` is the story's
    former identifier, whose prefix leaves the title with the new one."""
    value = fm.get("title")
    if isinstance(value, str) and value.strip():
        return value.strip()
    for level, text in oldfm.headings(body):
        if level != 1:
            continue
        return _heading_title(text, ident, old_id) or None
    return None


def _heading_title(text: str, ident: str, old_id: str = "") -> str:
    for candidate in (ident, old_id):
        if candidate:
            cut = re.search(rf"\b{re.escape(candidate)}\s*:\s*(.+)$", text)
            if cut:
                return cut.group(1).strip()
    return text.strip()


def _rewrite_body(body: str, kind: str) -> str:
    """Drop the table's level-2 sections and rename its headings (plan 3.3,
    D5): a heading compares without a leading number and a trailing
    ``(Recommended)``. Headings inside a fenced block are text, not
    structure (WR-importer-9): the walk is oldfm's, the one both readers
    share."""
    drops = set(rules.sections_of("every").get("drop", []))
    drops |= set(rules.sections_of(kind).get("drop", []))
    table = rules.renamings_of(kind)
    heads = {index: (level, text) for index, level, text in oldfm.heading_walk(body)}
    out_lines: list[str] = []
    skipping = False
    for index, line in enumerate(body.splitlines()):
        if index in heads:
            level, text = heads[index]
            if level == 2:
                normalized = _normalize_heading(text)
                if normalized in drops:
                    skipping = True
                    continue
                skipping = False
                if normalized in table:
                    keep = re.match(r"^(#+\s+)?(\d+(?:\.\d+)*[.\s]+)?(.*)$", text)
                    hashes = keep.group(1) or "## "
                    number = keep.group(2) or ""
                    out_lines.append(f"{hashes}{number}{table[normalized]}".rstrip())
                    continue
            elif level == 1:
                skipping = False
        elif skipping:
            continue
        out_lines.append(line)
    if not out_lines:
        return ""
    tail = "\n" if body.endswith("\n") else ""
    return "\n".join(out_lines) + tail


def _normalize_heading(text: str) -> str:
    stripped = re.sub(r"^\d+(?:\.\d+)*[.\s]+", "", text).strip()
    return re.sub(r"\s+\(Recommended\)$", "", stripped)


# ----------------------------------------------------------- special kinds --


def _plan_holdouts(out: _Out, holdouts: list, data: dict, kinds) -> None:
    """The holdout scenarios, in two passes over every holdout file at once
    (plan 3.3): ``id``, else the stem's ``HS-nnn`` if unique and not under
    ``wave-scenarios/``, claimed first; then the next free id, in byte order
    (WR-importer-7: a file without an id no longer takes the id another
    file declared)."""
    infos: list[tuple[str, str, dict, rules.Verdict]] = []
    for rel, text, verdict in holdouts:
        try:
            fm, _body = oldfm.read(text)
        except oldfm.Unread as exc:
            out.drop(rel, _unread_reason(exc))
            continue
        infos.append((rel, text, fm, verdict))

    desires: list[tuple[str, str]] = []
    for rel, _text, fm, _verdict in infos:
        if "wave-scenarios/" in rel:
            continue  # its stem is not an id here (plan 3.3)
        fm_id = str(fm.get("id", "")).strip()
        if re.fullmatch(r"HS-\d{3,}", fm_id):
            desires.append((rel, fm_id))
            continue
        stem = re.match(r"HS-\d{3,}", rules.stem_of(rel))
        desires.append((rel, stem.group(0).upper() if stem else ""))

    counts: dict[str, int] = {}
    for _rel, claimed in desires:
        if claimed:
            counts[claimed] = counts.get(claimed, 0) + 1
    used: set[str] = set()
    assignment: dict[str, str] = {}
    for rel, claimed in desires:
        if claimed and counts.get(claimed) == 1 and claimed not in used:
            assignment[rel] = claimed
            used.add(claimed)
    for rel, _text, _fm, _verdict in infos:
        if rel not in assignment:
            number = 1
            while (candidate := f"HS-{number:03d}") in used:
                number += 1
            used.add(candidate)
            assignment[rel] = candidate
    for rel, text, _fm, verdict in infos:
        ident = assignment[rel]
        to = kinds["holdout-scenario"].expected_rel(ident)
        tuned = rules.Verdict("holdout-scenario", ident, to or "", verdict.status, "")
        _emit_one(out, rel, text, tuned, data, kinds)


def _plan_register(out: _Out, rel: str, text: str, now: str) -> None:
    """The technical-debt register: its open rows become deferred items; the
    register file itself stays at the tag. The register file need carry no
    frontmatter; its shape is the debt table's (plan 5.4)."""
    out.not_imported.append(rel)
    try:
        _fm, body = oldfm.read(text)
    except oldfm.Unread:
        _fm, body = {}, text  # no fenced block: the table is the whole file
    try:
        rows = oldfm.debt_items(body)
    except oldfm.Unread:
        out.left_out.append({"path": rel, "reason": "register_unread"})
        return
    for row in rows:
        if row is None:  # a resolved row: no item (R6)
            continue
        ident = row["id"]
        to = f".factory/deferred/{ident}.md"
        verdict = rules.Verdict("deferred-item", ident, to, "", "")
        front = {
            "title": row["title"],
            "target": "unscheduled",
            "source": row["source"],
            "severity": row["severity"],
            "decided": _date_of(now),
        }
        new_text = render(front, ["title", "target", "source", "severity", "decided"])
        if _accept(out, rel, verdict, new_text, {}, registry().kinds):
            # the default rides only when the item does (WR-importer-18)
            out.defaults.append({"path": to, "key": "target", "value": "unscheduled"})


def _date_of(now: str) -> date:
    """The run's date, the reader's one bare value."""
    try:
        return date.fromisoformat(now[:10])
    except ValueError:
        return date(1970, 1, 1)


# ------------------------------------------------------------------ stories --


def _old_story_id(fm: dict, rel: str) -> str:
    """The story's old identifier as text, for aliases and byte order."""
    value = str(fm.get("story_id", "")).strip()
    if value:
        return value
    match = _STORY_ID.search(rules.stem_of(rel))
    return match.group(0) if match else ""


def _epic_number(fm: dict) -> int | None:
    match = _EPIC_ID.match(str(fm.get("epic_id", "")).strip())
    return int(match.group(1)) if match else None


def _plan_stories(out: _Out, stories: list, data: dict, kinds) -> None:
    """Plan D6: fit ids stand; an unfit id takes the next number in the epic
    its ``epic_id`` names, else in the first epic number above all in use,
    in byte order of the old ids; a full epic (99) spills into the next.
    The old id goes into ``aliases``; ``depends_on`` is rewritten."""
    # item: (rel, text, fm, body, verdict)
    ordered = sorted(stories, key=lambda item: (_old_story_id(item[2], item[0]), item[0]))
    occupied: dict[int, set[int]] = {}
    for _rel, _text, fm, _body, verdict in ordered:
        if verdict.id:
            match = _STORY_ID.fullmatch(verdict.id)
            if match:
                occupied.setdefault(int(match.group(1)), set()).add(int(match.group(2)))

    def allocate(epic: int) -> tuple[int, int]:
        while True:
            taken = occupied.setdefault(epic, set())
            free = 1
            while free in taken:
                free += 1
            if free <= MAX_STORY_NUMBER:
                taken.add(free)
                return epic, free
            epic += 1  # a full epic spills into the next

    assignments: dict[str, str] = {}
    spare_epic: int | None = None
    for rel, _text, fm, _body, verdict in ordered:
        if not verdict.renumbered:
            continue
        epic = _epic_number(fm)
        if epic is None:
            # D6: the epic the story's epic_id names, else the first epic
            # number above all in use; the old directory decides nothing
            # (WR-importer-7: the directory rule is dropped)
            in_use = set(occupied) | set(out.epics)
            if spare_epic is None:
                spare_epic = (max(in_use) + 1) if in_use else 1
            epic = spare_epic
        epic_num, story_num = allocate(epic)
        # D6: the format is the registry row's mint, never typed here
        # (WR-importer-13); the group is the epic number, the sequence the
        # story's, and the rendered id fills the row's own directory. The
        # renderer is the importer's own, tied to the catalogue's by a test.
        new_id = rules.render_mint(kinds["story"].mint, str(epic_num), story_num)
        assignments[rel] = new_id
        old = _old_story_id(fm, rel)
        if old:
            out.renamed.append({"old": old, "new": new_id})
    rename_map = {entry["old"]: entry["new"] for entry in out.renamed}

    def by_new_id(item):
        return assignments.get(item[0], item[4].id or item[0])

    for rel, text, fm, _body, verdict in sorted(ordered, key=by_new_id):
        ident = assignments.get(rel, verdict.id)
        if not ident:
            continue  # no id anywhere: not a convertible story
        extra: dict = {}
        old = _old_story_id(fm, rel)
        if old and old != ident:
            extra["aliases"] = [old]
        deps = fm.get("depends_on")
        if isinstance(deps, list) and deps:
            extra["depends_on"] = [_rewritten(each, rename_map) for each in deps]
        to = _story_to(ident)
        tuned = rules.Verdict(verdict.kind, ident, to, verdict.status, verdict.reason)
        if _emit_one(out, rel, text, tuned, data, kinds, ident=ident, extra=extra,
                     old_id=old):
            if verdict.status == "draft" and not verdict.done:
                epic = _epic_number(fm)
                if epic is None:
                    match = _STORY_ID.fullmatch(ident)
                    epic = int(match.group(1)) if match else 1
                out.in_flight.append((epic, ident))


def _body_of(ordered, rel: str) -> str:
    for item_rel, _text, _fm, body, _verdict in ordered:
        if item_rel == rel:
            return body
    return ""


def _story_to(ident: str) -> str:
    """The registry's own story path: the dir cell derives ``E-<n>`` from
    the identifier (WR-importer-13: the path is never retyped)."""
    return registry().kinds["story"].expected_rel(ident) or ""


def _rewritten(dep: str, rename_map: dict) -> str:
    return rename_map.get(str(dep).strip(), str(dep).strip())


def _plan_requests(out: _Out) -> None:
    """One queued request per epic in flight (plan 3.4), in epic number
    order, 60 stories a request. The request carries ids only
    (fix-battery-import-C1-1): its title is ``Resume E-<epic digits>`` and
    its body one line per story, ``- S-<epic digits>.NN``, for a story's or
    an epic's title is text of the stories class, and the request is the
    requests class, which rows denying stories may read. Ids keep a full
    request small but not bounded: at the longest title ``request_new``
    admits (120 characters, an epic number of 111 digits) the sixty lines
    measure 7139 bytes and the stored request 7369 against the
    change-request kind's 8000-byte cap, and an epic number of more than
    111 digits exceeds the title cap, which refuses the apply ``bad_title``
    -- the limit stands as stated (topics/importer.md step 4;
    fix-import-titles-C1-3, measured 2026-12-01). The split by the byte cap
    (WR-importer-16) rides no more; the sixty-story split stays."""
    groups: dict[int, list] = {}
    for epic, ident in out.in_flight:
        groups.setdefault(epic, []).append(ident)
    for epic in sorted(groups):
        rows = sorted(groups[epic])

        def emit(chunk: list, body: list) -> None:
            out.requests.append(
                {
                    "epic": f"E-{epic}",
                    "title": f"Resume E-{epic}",
                    "body": "\n".join(body),
                    "stories": list(chunk),
                }
            )

        chunk: list = []
        body: list = []
        for ident in rows:
            line = f"- {ident}"
            if chunk and len(chunk) >= STORIES_PER_REQUEST:
                emit(chunk, body)
                chunk, body = [], []
            chunk.append(ident)
            body.append(line)
        if chunk:
            emit(chunk, body)
