"""The baseline record and its comparison rules (record:baseline; the widen
plan ``wave-2/baseline.md`` 3.1 to 3.3).

The baseline is the ``baseline`` object of the closure record
``cycles/_standing/units/<name>.json`` (``name`` in :data:`NAMES`), with its
lists beside it as page records: ``cycles/_standing/units/baseline-page.<name>-<part>-<NNN>.json``,
each carrying the closure ``state`` ``"baseline-page"``. Pages are written
before the summary and are read only when the summary counts them, because a
closure is capped at 16,000 bytes (the widening plan's D1) and a list of
identities is not: an import brings 2,000 contract ids.

Every list item is an identity digest — the first 16 hex digits of the
SHA-256 of the identity's UTF-8 — except a contract id of at most 24
characters, which is stored as itself so :func:`read` can hand the ids back
to the importer (promise P6). The digest of a list is the SHA-256 of its
items joined by newlines; ``count`` is the number of items.

Parts rise ``none``, ``exit``, ``ids`` and never fall (D2): the judgement
rules :func:`judge_tests` and :func:`judge_findings` are pure, so the gates
and the wave gate (promise P3) can call them against any part row. A finding
part whose command is configured and whose report key is not is measured as
an exit status at the base (ORCH-481); the green gate's prepare measures a
part that stands excused again at each story's base, and of such a
re-measure only a pass is written, so the excuse ends when the part first
passes there (ORCH-664); ``none`` stays the part
whose command is unset, and a command that cannot start at the base is no
measure. ``create`` and ``read`` run no git, because the importer's workspace holds
``.factory`` and no repository (P6).
"""

from __future__ import annotations

import hashlib
import re
import signal
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from ..state.cycles import STANDING, closure_path, closure_read, closure_update
from ..state.store import (
    StoreCorrupt,
    StoreRefused,
    locked,
    read_record,
    root_of,
    safe_segment,
    write_via_tmp,
)
from .junit import JUnitError, read_report

__all__: list[str] = []

#: The base a shell adds to a program's status when the program itself was
#: ended by a signal (POSIX): the lane's ``/bin/sh -c`` answers the end of a
#: program it did not ``exec`` with 128 plus the signal's number — SIGKILL's
#: 137, SIGTERM's 143 (ORCH-1803).
SHELL_STATUS_BASE = 128


def signal_ended(code: int) -> bool:
    """Whether a status reads as a death by signal: a negative value — the
    process the signal ended, the signal's number its magnitude (ORCH-811's
    closing rule: a negative value is never a status) — or, the shell's
    shape of the same end, a positive status of 128 plus the signal's
    number, 129 up to 128 + the highest signal's number, read off the system
    here at the judging, never typed (ORCH-1803). The highest signal's
    number comes from the system's own signal names — ``valid_signals()``,
    64 on Linux, 31 on macOS — for the signal module of a system defines no
    ``SIGRTMAX`` at all there (C1-1). A -1 heard here is the did-not-run
    sentinel where its caller holds one: the decision arms that use this
    reading exclude it before it is asked."""
    if code < 0:
        return True
    return SHELL_STATUS_BASE < code <= SHELL_STATUS_BASE + max(signal.valid_signals())


def signal_number(code: int) -> int:
    """The signal's number a death-by-signal status carries: the magnitude
    of a negative value, the 128-above remainder of a shell's status."""
    return abs(code) if code < 0 else code - SHELL_STATUS_BASE


#: The closure cap of the state store, restated for the page-size check: a
#: full page of 24-character items is 13,843 bytes as ``write_record`` writes
#: it, well under it.
CLOSURE_CAP = 16_000

#: Identities per page; the one home of the page size.
PAGE_ITEMS = 400

#: An item is at most this long: a 16-hex identity digest, or a contract id
#: kept as itself.
ITEM_MAX = 24

#: Sample identities carried in the summary, each cut to 120 characters.
SAMPLE_IDS = 5
SAMPLE_CUT = 120

#: The records' names ([[record:baseline]]); the closure's workflow key too.
NAMES = ("ingest", "import", "release")

#: The modes of a part, in rise order.
MODES = ("none", "exit", "ids")


class PartRow:
    """One measured part: its name, the ``commands`` key of its command, the
    ``commands`` key of its report path, and the reader of that report
    (``junit`` or ``sarif``). ``story_gate`` says whether a story gate's
    take lists the part (RG3 Q11): the ``mutation`` part is the release
    baseline's and the ingest take's, never the green gate's."""

    def __init__(self, name: str, command: str, report: str, measure: str,
                 story_gate: bool = True):
        self.name = name
        self.command = command
        self.report = report
        self.measure = measure  # the report's reader: "junit" or "sarif" or "mutation"
        self.story_gate = story_gate

    def __repr__(self) -> str:  # pragma: no cover - diagnostics only
        return f"PartRow({self.name!r})"


def _measure_junit(tree, config, report_rel: str):
    """The failing identities of a JUnit report: the tests that fail today."""
    cases = read_report(Path(tree) / report_rel)
    return [
        identity
        for identity, case in cases.items()
        if case.failed or case.harness_error
    ]


def _measure_sarif(tree, config, report_rel: str):
    """The finding identities of a SARIF report in the measured tree."""
    return [one.identity for one in read_sarif(Path(tree) / report_rel, tree)]


def _row(name: str, command: str, report: str, measure: str) -> PartRow:
    return PartRow(name, command, report, measure)


#: The measured parts, in write order. ``mutation`` is a later part
#: (``gate-release`` adds its row over ``mutation.scores``; finding BL-1),
#: which is why it is in :data:`DESIGN_PARTS` and not here.
PARTS: tuple[PartRow, ...] = (
    _row("tests", "test", "test_report", "junit"),
    _row("lint", "lint", "lint_report", "sarif"),
    _row("format", "format_check", "format_report", "sarif"),
    _row("scan", "scan", "scan_report", "sarif"),
)

#: Every part the design measures, today's rows and the ones a later unit adds.
DESIGN_PARTS = ("tests", "lint", "format", "scan", "mutation")

#: Which baseline a cycle uses: ``cycle.json``'s ``baseline`` matched by the
#: first row that takes the value (5.4 (3)); ``release``, the standing record
#: of the highest release, takes every value the first two rows do not — the
#: version ``baseline_of`` writes and the tag the hotfix opening writes.
SOURCES: tuple[tuple, ...] = (
    (lambda value: value == "ingest", "ingest"),
    (lambda value: value == "import", "import"),
    (lambda value: bool(value), "release"),
)


class BaselineError(Exception):
    """A baseline record that cannot serve; ``code`` is ``corrupt``,
    ``no_record`` or ``unsafe_id``."""

    def __init__(self, code: str, message: str | None = None):
        super().__init__(message or code)
        self.code = code


class ReportError(Exception):
    """A finding report that cannot be read (5.4 (2)): never an empty list."""


@dataclass(frozen=True)
class Part:
    """One part of a read record: its state and its items."""

    name: str
    mode: str
    at: str
    exit: int | None
    count: int
    ids: Counter
    sample: list[str] = field(default_factory=list)
    reason: str = ""


@dataclass(frozen=True)
class Baseline:
    """A read baseline record."""

    name: str
    head: str
    release_tag: str
    facts: dict
    parts: dict
    contracts: frozenset


# --------------------------------------------------------------------------
# Identity digests


def ident(identity: str) -> str:
    """The item of an identity: the first 16 hex digits of the SHA-256 of its
    UTF-8 (3.1)."""
    return hashlib.sha256(str(identity).encode("utf-8")).hexdigest()[:16]


def digest_of(items) -> str:
    """The SHA-256 of the items joined by newlines."""
    return hashlib.sha256("\n".join(items).encode("utf-8")).hexdigest()


def _paged_count(total: int) -> int:
    return (total + PAGE_ITEMS - 1) // PAGE_ITEMS


# --------------------------------------------------------------------------
# Creating and reading


def _baseline_safe_segment(name: str, repo: str = "") -> str:
    """The subject's segment, made safe: at a member the subject is D4's
    ``<name>.<repo>`` — workflow ``ingest``, subject ``<repo>`` — so the
    member's records and pages never collide with the single project's."""
    if name not in NAMES:
        raise StoreRefused("unsafe_id", f"{name!r} is not a baseline name")
    return safe_segment(f"{name}.{repo}" if repo else name)


def _ci_fact(root, config) -> bool:
    """The ``ci`` fact at the write: ``delivery.checks.ci_required`` (P11)
    when delivery is on the stack, else ``delivery.ci != "none"`` (D2)."""
    data = getattr(config, "data", config)
    delivery = data.get("delivery", {}) if isinstance(data, dict) else {}
    delivery = delivery if isinstance(delivery, dict) else {}
    try:
        from ..delivery.checks import ci_required
    except ImportError:  # delivery-pr is not on the stack yet (P11)
        return delivery.get("ci", "") != "none"
    try:
        return bool(ci_required(root, config))
    except (TypeError, ValueError):  # a stand-in fact, never a gate failure
        return delivery.get("ci", "") != "none"


def _empty_part(head: str, reason: str = "") -> dict:
    return {
        "mode": "none",
        "at": head,
        "exit": None,
        "count": 0,
        "pages": 0,
        "digest": digest_of([]),
        "sample": [],
        "reason": reason,
    }


def _empty_summary(name: str, head: str, release_tag: str, project) -> dict:
    return {
        "kind": "summary",
        "v": 1,
        "source": name,
        "head": head,
        "release_tag": release_tag,
        "facts": {"suite": None, "junit": None, "ci": _ci_of_root(project)},
        "contracts": {"count": 0, "pages": 0, "digest": digest_of([])},
        "parts": {row.name: _empty_part(head) for row in PARTS},
    }


def _ci_of_root(project) -> bool:
    """The ``ci`` fact of the project the write happens in."""
    root = root_of(project)
    from ..config import ConfigError, load

    try:
        config = load(root / ".factory" / "factory.toml")
    except ConfigError:
        return False
    return _ci_fact(root, config)


def _contracts_items(contracts) -> list[str]:
    """The page items of the contract ids: an id of at most 24 characters is
    its own item, the rest are identity digests (3.1), all sorted."""
    items = []
    for one in contracts:
        text = str(one)
        items.append(text if len(text) <= ITEM_MAX else ident(text))
    return sorted(items)


def _write_pages(project, name: str, part: str, items: list[str],
                 repo: str = "") -> int:
    """Write the page records of one list, page 1 upward; returns the page
    count. Each page is a closure of workflow ``baseline-page`` with the
    state ``baseline-page`` (P17). A record already at a page's path must be
    a baseline page, else ``not_a_page`` (5.3 (b)). At a member the pages
    carry the member's subject ``<name>.<repo>``."""
    return _write_pages_of(project, _page_name(name, repo), part, items)


def _page_name(name: str, repo: str) -> str:
    return f"{name}.{repo}" if repo else name


def page_subject(full: str, part: str, number: int) -> str:
    """The subject of one baseline page record, as :func:`_write_pages_of`
    builds it — the store makes the file ``baseline-page.<subject>.json``
    of it. This is the one home of a page file's name's form: the filter
    of ``state/preconditions.py`` asks this same function when it judges
    which files of the standing folder are pages of the record
    (co-final-product-101-r4, the ruling (K2))."""
    return f"{full}-{part}-{number:03d}"


def _write_pages_of(project, full: str, part: str, items: list[str]) -> int:
    total = _paged_count(len(items))
    for number in range(1, total + 1):
        subject = page_subject(full, part, number)

        def mutate(record, _chunk=items[(number - 1) * PAGE_ITEMS : number * PAGE_ITEMS],
                   _number=number, _part=part):
            record["state"] = "baseline-page"
            record["baseline"] = {
                "kind": "page",
                "v": 1,
                "part": _part,
                "page": _number,
                "items": list(_chunk),
            }

        _refuse_foreign_page(project, subject)
        closure_update(project, STANDING, "baseline-page", subject, mutate)
    return total


def _refuse_foreign_page(project, subject: str) -> None:
    existing = closure_read(project, STANDING, "baseline-page", subject)
    if existing is None:
        return
    payload = existing.get("baseline") or {}
    if existing.get("workflow") != "baseline-page" or payload.get("kind") != "page":
        raise StoreRefused(
            "not_a_page",
            f"a record that is no baseline page stands at {subject!r}; move it aside",
        )


def _drop_pages_beyond(project, name: str, counts: dict, *, repo: str = "") -> None:
    """Remove the page records of ``name`` beyond the new summary's counts —
    a ``create(replace=True)`` makes the old lists void — after the new
    summary is written, so a concurrent reader never meets a summary whose
    pages are gone (5.2 (2)). A record at a page's path that is no baseline
    page is left standing, so the write that follows refuses with
    ``not_a_page`` (5.3 (b)). At a member the pages carry the member's
    subject (the widening's WR-hub-gates-3)."""
    name = _page_name(name, repo)
    directory = closure_path(project, STANDING, "baseline-page", "x").parent
    if not directory.is_dir():
        return
    for part, keep in counts.items():
        # [0-9], never \d, as _pages_of's pattern: the reader and the drop
        # take the same page names (co-final-product-101-r4-C1-5)
        pattern = re.compile(
            rf"^baseline-page\.{re.escape(name)}-{re.escape(part)}-([0-9]+)\.json$"
        )
        for path in sorted(directory.iterdir()):
            match = pattern.fullmatch(path.name)
            if not match:
                continue
            if int(match.group(1)) <= keep:
                continue
            record = closure_read(project, STANDING, "baseline-page",
                                  path.name[len("baseline-page."):-len(".json")])
            payload = (record or {}).get("baseline") or {}
            if record is not None and (
                record.get("workflow") != "baseline-page" or payload.get("kind") != "page"
            ):
                continue  # a foreign record: the page write refuses, it is not ours
            path.unlink()


def create(project, name: str, *, head: str, release_tag: str = "", contracts=(),
           replace: bool = False, repo: str = "") -> dict:
    """Write the summary with every part ``none`` and the contract ids paged
    (P6); the one writer of a first record. With a record already there: as
    stored when it names this ``head``, else ``StoreRefused
    ("baseline_exists")`` — or, with ``replace``, rewritten unless the
    specification is approved (``"baseline_approved"``, read under the lock,
    5.3 (c)); a contract difference given with ``replace`` rewrites too, the
    one write of the ingest renewal, under this lock and the same guard
    (WR-survey-upkeep-5). ``name`` outside :data:`NAMES` is ``unsafe_id``.
    Runs no git."""
    _baseline_safe_segment(name, repo)
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", str(head)):
        raise StoreRefused("unsafe_id", f"head {head!r} is not a 40- or 64-hex commit id")
    root = root_of(project)
    with locked(root, "baseline.lock"):
        existing = closure_read(root, STANDING, name, repo)
        if existing is not None and existing.get("baseline"):
            stored = existing["baseline"]
            renewal = replace and _contract_difference(stored, contracts)
            if (_valid_enough(stored) and stored.get("head") == head
                    and _reads_whole(root, name, repo) and not renewal):
                return stored
            if not replace:
                raise StoreRefused(
                    "baseline_exists",
                    f"a baseline for {name} exists at {str(stored.get('head'))[:12]}; "
                    "pass replace to measure again",
                )
            if name != "release":
                _refuse_approved(root)
        summary = _empty_summary(name, head, release_tag, root)
        items = _contracts_items(contracts)
        # The pages and the summary are written before any old page is
        # dropped, so a reader never meets a summary whose pages are already
        # gone (5.2 (2); the review's finding 20 part 4).
        summary["contracts"] = {
            "count": len(items),
            "pages": _write_pages(root, name, "contracts", items, repo=repo),
            "digest": digest_of(items),
        }

        def mutate(record, _summary=summary):
            record["baseline"] = _summary

        closure_update(root, STANDING, name, repo, mutate)
        _drop_pages_beyond(root, name, {**{row.name: 0 for row in PARTS},
                                        "contracts": summary["contracts"]["pages"]},
                           repo=repo)
        return summary


def _valid_enough(stored) -> bool:
    """Whether a stored object can be compared against at all: a well-formed
    summary or a stale page. Anything else is replaceable."""
    return isinstance(stored, dict) and stored.get("kind") == "summary"


def _contract_difference(stored, contracts) -> bool:
    """Whether the contract ids given differ from the stored record's page
    (WR-survey-upkeep-5): the ingest renewal rewrites when they do. A stored
    record whose contracts page is misshaped is a difference."""
    page = stored.get("contracts") if isinstance(stored, dict) else None
    if not isinstance(page, dict) or "digest" not in page:
        return True
    return str(page.get("digest", "")) != digest_of(_contracts_items(contracts))


def _reads_whole(root, name: str, repo: str = "") -> bool:
    """Whether the stored record reads whole (WR-baseline-4): a corrupt
    record at the same head is measured again (5.1), never returned as
    stored — the second take would raise corrupt again."""
    try:
        read(root, name, repo=repo)
    except BaselineError:
        return False
    return True


def _refuse_approved(root) -> None:
    from ..state.decisions import spec_approved

    approved, detail = spec_approved(root)
    if approved:
        raise StoreRefused(
            "baseline_approved",
            f"the specification is approved ({detail or 'approved'}); a baseline is not "
            "measured again over it",
        )


_PAGE_ITEM_RE = re.compile(r"^.{1,24}$", re.DOTALL)

_HEAD_RE = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")


def _validate_against_schema(payload, where: str) -> None:
    """The payload against the shipped ``baseline`` schema (3.2, 5.1: the
    schema is the one home of the shape; WR-baseline-5): any problem is
    ``corrupt``, never a loose read."""
    from ..schema import validate as _validate
    from ..state.store import schema_of

    problems = _validate(payload, schema_of("baseline"))
    if problems:
        raise BaselineError("corrupt", f"{where}: {problems[0]}")


def _check_summary_shape(baseline) -> None:
    """The summary's shape: the schema first, then the semantic bounds the
    schema cannot state — the head is 40 or 64 hex (5.1: corrupt, never
    loose)."""
    if not isinstance(baseline, dict) or baseline.get("kind") != "summary":
        raise BaselineError("corrupt", "the baseline summary is missing its kind")
    _validate_against_schema(baseline, "the baseline summary")
    if not isinstance(baseline.get("head"), str) or not _HEAD_RE.fullmatch(
        str(baseline.get("head"))
    ):
        raise BaselineError("corrupt", "the baseline summary's head is not a commit id")


def _check_part_rows(stored_parts) -> None:
    """The part rows the reader asks of a summary (the review's finding
    C1-1): every row a story gate takes must be a dict, a row gone raising
    ``the baseline summary's <part> part is missing``; a part the record
    predates — a row no story gate takes (the mutation part, RG3 Q11) —
    is filled as none in place: the next take measures it, the record is
    not corrupt (the review's finding 12). The one home of the walk, called
    by :func:`read` and by the clause's own judge of a stored payload
    (``state/preconditions._payload_sound``): the reader's own check
    called, never copied (the ruling (S5) of co-final-product-101-r4)."""
    if not isinstance(stored_parts, dict):
        raise BaselineError("corrupt", "the baseline summary's parts are misshaped")
    for row in PARTS:
        if not isinstance(stored_parts.get(row.name), dict):
            if getattr(row, "story_gate", True):
                raise BaselineError(
                    "corrupt", f"the baseline summary's {row.name} part is missing"
                )
            stored_parts[row.name] = {
                "mode": "none", "at": "", "exit": None, "count": 0,
                "pages": 0, "digest": digest_of([]), "sample": [],
                "reason": "the part is newer than this record",
            }


def read(project, name: str, *, repo: str = "") -> Baseline | None:
    """The record's :class:`Baseline`, or ``None`` when there is no closure,
    or its ``baseline`` is absent or ``{}``. A summary that fails its shape,
    a missing page, a count or digest not met: :class:`BaselineError
    ("corrupt")` (5.1). Runs no git. At a member, ``repo`` reads the
    member's pages, written under its own subject (the widening's
    WR-hub-gates-3)."""
    _baseline_safe_segment(name, repo)
    root = root_of(project)
    closure = closure_read(root, STANDING, name, repo)
    if closure is None:
        return None
    baseline = closure.get("baseline")
    if not baseline:
        return None
    _check_summary_shape(baseline)
    _check_part_rows(baseline.get("parts"))
    parts: dict[str, Part] = {}
    for part_name, row in baseline["parts"].items():
        items = _read_part_items(root, name, part_name, row, repo=repo)
        parts[part_name] = Part(
            name=part_name,
            mode=row["mode"],
            at=str(row.get("at", "")),
            exit=row.get("exit"),
            count=int(row.get("count", 0)),
            ids=Counter(items),
            sample=[str(one) for one in row.get("sample", [])][:SAMPLE_IDS],
            reason=str(row.get("reason", "")),
        )
    contracts = _read_contract_items(root, name, baseline, repo=repo)
    return Baseline(
        name=name,
        head=str(baseline["head"]),
        release_tag=str(baseline.get("release_tag", "")),
        facts=dict(baseline["facts"]),
        parts=parts,
        contracts=frozenset(contracts),
    )


def _pages_of(root, name: str, part: str, repo: str = "") -> list[dict]:
    """The page records of one list, in page order; a missing page number,
    a misshaped page or a baseline payload that fails the schema is corrupt."""
    name = _page_name(name, repo)
    directory = closure_path(root, STANDING, "baseline-page", "x").parent
    found: dict[int, dict] = {}
    if directory.is_dir():
        for path in sorted(directory.iterdir()):
            # [0-9], never \d: the digits are the writer's own ASCII form,
            # so the reader and the record's filter
            # (state/preconditions._of_the_writer) take the same names — a
            # page a person named with non-ASCII digits is no page of the
            # record (co-final-product-101-r4-C1-5). Three digits, the
            # writer's padding; from page 1,000 on four and more that do
            # not begin with 0, as the writer's own {number:03d} writes
            # them (ORCH-1419): any other name is no page.
            match = re.fullmatch(
                rf"baseline-page\.{re.escape(name)}-{re.escape(part)}-([0-9]{{3}}|[1-9][0-9]{{3,}})\.json",
                path.name,
            )
            if not match:
                continue
            try:
                record = read_record(path, "closure-record")
            except (StoreCorrupt, ValueError) as exc:
                # a page that does not parse is corrupt; a busy store or an
                # unreadable file rises (the review's finding 15 part 2)
                raise BaselineError("corrupt", f"{path.name}: {exc}") from exc
            if record is None:
                continue
            payload = record.get("baseline")
            if (
                record.get("state") != "baseline-page"
                or not isinstance(payload, dict)
                or payload.get("kind") != "page"
                or payload.get("part") != part
            ):
                raise BaselineError("corrupt", f"{path.name}: not a {part} page")
            _validate_against_schema(payload, f"{path.name}")
            found[int(match.group(1))] = payload
    pages: list[dict] = []
    for number in range(1, len(found) + 1):
        if number not in found:
            raise BaselineError("corrupt", f"the {name} {part} page {number} is missing")
        pages.append(found[number])
    return pages


def _read_part_items(root, name: str, part: str, row: dict, repo: str = "") -> list[str]:
    """The items of one part: read from its pages when the summary counts
    any, checked against the summary's count and digest. Pages beyond the
    summary's count are not counted (5.2 (2): a kill between pages leaves
    them, and the next measure writes pages 1 to n again)."""
    items: list[str] = []
    pages = _pages_of(root, name, part, repo=repo)[: max(int(row.get("pages", 0)), 0)]
    for page in pages:
        page_items = page.get("items")
        if not isinstance(page_items, list) or any(
            not isinstance(one, str) or not _PAGE_ITEM_RE.fullmatch(one) for one in page_items
        ):
            raise BaselineError("corrupt", f"the {name} {part} pages hold a misshaped item")
        if page_items != sorted(page_items):
            raise BaselineError("corrupt", f"the {name} {part} pages are not sorted")
        items.extend(page_items)
    # Every part's count, digest and page count is checked, an empty one too
    # (WR-baseline-5 part 4).
    if len(items) != int(row.get("count", 0)):
        raise BaselineError(
            "corrupt", f"the {name} {part} count is {row.get('count')}, items {len(items)}"
        )
    if digest_of(items) != row.get("digest"):
        raise BaselineError("corrupt", f"the {name} {part} digest does not match its items")
    if len(pages) != int(row.get("pages", 0)):
        raise BaselineError("corrupt", f"the {name} {part} page count does not match")
    return items


def _read_contract_items(root, name: str, baseline: dict, repo: str = "") -> list[str]:
    contracts = baseline.get("contracts")
    if not isinstance(contracts, dict):
        raise BaselineError("corrupt", "the baseline summary's contracts are misshaped")
    items: list[str] = []
    pages = _pages_of(root, name, "contracts", repo=repo)[: max(int(contracts.get("pages", 0)), 0)]
    for page in pages:
        page_items = page.get("items")
        if not isinstance(page_items, list) or any(
            not isinstance(one, str) or not _PAGE_ITEM_RE.fullmatch(one) for one in page_items
        ):
            raise BaselineError("corrupt", "a contracts page holds a misshaped item")
        items.extend(page_items)
    if len(items) != int(contracts.get("count", 0)) or digest_of(items) != contracts.get(
        "digest"
    ):
        raise BaselineError("corrupt", "the contracts count or digest does not match its pages")
    return items


def load(project, cycle: str, *, repo: str = "") -> Baseline | None:
    """The baseline the cycle names: ``cycle.json``'s ``baseline`` matched
    against :data:`SOURCES`, then :func:`read`. ``None`` when the cycle
    names none; ``no_record`` when the name is no source's or no record is
    there (3.2). At a member, ``repo`` reads the member's record, D4's
    ``ingest.<repo>`` (the widening's hub-gates). A hotfix whose line is not
    the standing release record's is served nothing: the gates run strict
    until it closes (D8, Q2); the cycle record ``_other_line`` reads is the
    hub's own."""
    root = root_of(project)
    from ..state.cycles import cycle_read

    named = (cycle_read(root, cycle) or {}).get("baseline", "")
    if not named:
        return None
    name = next((row_name for match, row_name in SOURCES if match(named)), "")
    if not name:
        raise BaselineError("no_record", f"{named!r} names no baseline this tool measures")
    record = read(root, name, repo=repo)
    if record is None:
        raise BaselineError("no_record", f"the cycle names {name}, and no record is there")
    if name == "release" and _other_line(root, cycle, named, record):
        raise BaselineError(
            "no_record",
            f"the hotfix is cut from {named!r}, and the release baseline is of "
            f"{record.release_tag or str(record.head)[:12]}",
        )
    return record


def _other_line(root, cycle: str, named: str, record: Baseline) -> bool:
    """Whether the cycle's line is not the standing release record's (D8):
    the cycle's ``kind`` is ``hotfix`` and ``named`` — the tag the hotfix
    opening writes — is not the record's ``release_tag``. A cycle that is no
    hotfix is always served: every release reaches the integration branch,
    so the record of the highest release is on its line."""
    from ..state.cycles import cycle_read

    record_kind = str((cycle_read(root, cycle) or {}).get("kind", "") or "")
    if record_kind != "hotfix":
        return False
    return str(named or "") != str(record.release_tag or "")


def _rise(old: str, new: str) -> bool:
    """Whether a part may move from ``old`` to ``new``: it rises over
    :data:`MODES`, may hold its mode (a new measurement, a new commit), and
    never falls (D2)."""
    if old not in MODES or new not in MODES:
        return False
    return MODES.index(new) >= MODES.index(old)


# --------------------------------------------------------------------------
# Measuring: take, in a job


def take(ctx, name: str, commit: str, *, config, outputs, parts=None,
         repo: str = "", remeasure_excused: bool = False) -> dict:
    """Measure the parts of ``name`` that can rise at ``commit``, in a
    detached worktree, under ``baseline.lock`` over read, decision and write
    (5.2). Always answers ``{parts, changed, unmeasured, facts}``;
    ``StoreBusy``, ``JobTimeout`` and ``WorktreeError`` rise to the job
    layer. ``remeasure_excused`` is the green gate's prepare's keyword: a
    finding part that stands excused is measured again at the commit (ORCH-664)."""
    root = root_of(ctx.root if not hasattr(ctx, "root") else ctx.root)
    with locked(root, "baseline.lock", wait=max(float(ctx.remaining()), 0.0)):
        return _take_locked(ctx, name, commit, config, outputs, parts, repo=repo,
                            remeasure_excused=remeasure_excused)


def _take_locked(ctx, name: str, commit: str, config, outputs, parts,
                 repo: str = "", remeasure_excused: bool = False) -> dict:
    root = root_of(ctx.root)
    _baseline_safe_segment(name, repo)
    stored = read(root, name, repo=repo)
    if stored is None:
        raise BaselineError("no_record", f"no baseline record for {name}")
    risable = set(risable_parts(root, stored, config, commit,
                                remeasure_excused=remeasure_excused))
    wanted = [row for row in PARTS
              if (parts is None or row.name in parts) and row.name in risable]
    facts = {"suite": stored.facts.get("suite"), "junit": stored.facts.get("junit")}
    measured: dict[str, dict] = {}
    changed = False
    with _detached(root, commit, f"baseline-{ctx.key}", repo=repo) as tree:
        for row in wanted:
            old = stored.parts.get(row.name)
            if old is not None and old.mode == "ids":
                measured[row.name] = _part_answer(old)
                continue  # in ids it is never written again, but by create(replace=True)
            answer, items, sample, report_read = _measure_part(
                ctx, row, tree, config, outputs, commit
            )
            new_mode = answer["mode"]
            re_measured = (remeasure_excused and old is not None and _excused(old)
                           and not _report_relative(config, row))
            if re_measured:
                # ORCH-664: of such a re-measure only a pass is written — the
                # status first recorded stays the recorded one, a status the
                # trunk took on outside a gate is not excused by being
                # measured again, and a command that cannot start writes
                # nothing.
                if answer["mode"] == "exit" and answer["exit"] == 0:
                    _write_part(root, name, row.name, answer, items, sample,
                                commit, repo=repo)
                    changed = True
            elif old is None or _rise(old.mode, new_mode):
                _write_part(root, name, row.name, answer, items, sample, commit,
                            repo=repo)
                changed = True
            measured[row.name] = answer
            if row.name == "tests":
                # D2: the facts say the test command ran only when a part
                # answer stands, and a missing tool is no suite (the review's
                # finding 7).
                facts = {"suite": answer["mode"] != "none" and answer["exit"] != 127,
                         "junit": report_read}
    summary = read(root, name, repo=repo)
    if summary is None:
        raise BaselineError("corrupt", "the summary vanished while it was measured")
    for row in PARTS:
        if row.name not in measured:
            old = summary.parts.get(row.name)
            measured[row.name] = _part_answer(old) if old else {
                "mode": "none", "count": 0, "exit": None, "reason": ""
            }
    _write_facts_maybe(root, name, facts, changed, repo=repo)
    unmeasured = [
        one for one in DESIGN_PARTS
        if one not in measured or measured[one]["mode"] == "none"
    ]
    return {
        "name": name,
        "head": commit,
        "parts": measured,
        "changed": changed,
        "unmeasured": unmeasured,
        "facts": {**facts, "ci": _ci_of_root(root)},
    }


def risable_parts(root, record, config, base: str, *,
                  tests_need_kept_report: bool = False,
                  remeasure_excused: bool = False) -> list[str]:
    """The part rows that can rise under today's configuration (D3): the
    command and its report are configured — a finding part whose report key
    is unset is the one exception, risable while it stands in ``none`` and,
    asked with ``remeasure_excused``, while it stands excused (ORCH-664) —
    and ``ids`` is never left. The green gate's prepare
    asks for ``tests_need_kept_report`` besides — its take of a ``tests``
    part in ``exit`` pays one suite run at the base, and is worth it only
    when the kept base report parses (the review's finding 1 part 2). No
    other take pays the re-measure's run: the keyword is default off."""
    out: list[str] = []
    for row in PARTS:
        old = record.parts.get(row.name)
        if old is not None and old.mode == "ids":
            continue
        if _risable_today(root, row, old, config, base, tests_need_kept_report,
                          remeasure_excused):
            out.append(row.name)
    return out


def _excused(part) -> bool:
    """Whether the part stands excused: measured by its exit status, the
    command failed there, and — with the report key unset — no comparison by
    findings is possible (ORCH-481)."""
    return part.mode == "exit" and (part.exit or 0) != 0


def _green_run_commands() -> tuple:
    """The commands the green gate runs (gatelib's GREEN_COMMANDS): the
    re-measure of an excused part is the green gate's prepare's asking, so a
    part whose command the green gate never runs is measured no more at a
    story's base (ORCH-664)."""
    from .gatelib import GREEN_COMMANDS

    return GREEN_COMMANDS


def _risable_today(root, row: PartRow, old, config, base: str,
                   tests_need_kept_report: bool,
                   remeasure_excused: bool = False) -> bool:
    command = config.command(row.command)
    if row.measure == "mutation":
        return bool(command)  # the part reads scores; no report key of its own
    report_rel = _report_relative(config, row)
    if not command:
        return False  # nothing can rise today: the stored part stands
    if not report_rel:
        if row.measure != "sarif":
            return False  # `tests` keeps D2's shape: none while a key is unset
        # A finding part whose command is configured and whose report key is
        # not is measured as an exit status at the base (ORCH-481;
        # config-keys: "Without one, the check compares exit statuses"). It
        # is risable while it stands in `none`, and — for the green gate's
        # prepare, which asks with `remeasure_excused` — while it stands
        # excused and its command is one the green gate runs: the re-measure
        # is the green gate's prepare's, and a part whose command the gate
        # never runs at a head gains nothing from it (ORCH-664; measured, the
        # scan part paid a run at each story's base for no gate to compare
        # it). The day the key is configured the part is risable again, as
        # today.
        return old is None or old.mode == "none" or (
            remeasure_excused and _excused(old)
            and row.command in _green_run_commands())
    if (tests_need_kept_report and row.name == "tests" and old is not None
            and old.mode == "exit"):
        return _kept_report_parses(root, base)
    return True


def _kept_report_parses(root, commit: str) -> bool:
    """Whether the base report kept at ``evidence/_base`` parses (D3's
    parenthesis): without one, a take could only answer ``exit`` again."""
    from ..state.gate_evidence import evidence_dir

    kept = evidence_dir(root, "_base") / f"{str(commit)[:12]}.xml"
    if not kept.is_file():
        return False
    try:
        read_report(kept)
    except JUnitError:
        return False
    return True


def _detached(root, commit: str, name: str, repo: str = ""):
    from ..state import worktrees

    return worktrees.detached(root, commit, name, repo=repo)


def _part_answer(part: Part) -> dict:
    return {
        "mode": part.mode,
        "count": part.count,
        "exit": part.exit,
        "reason": part.reason,
    }


def _cannot_start(row: PartRow, code: int) -> tuple[dict, list[str], list[str], bool]:
    """The answer for a finding part whose command cannot start at the base
    (exit 126 or 127, the orchestrating session's ruling of 2026-12-05): no
    measure, the part stays ``none`` — a tool that never ran is not excused
    as an inherited failure. One helper for both measuring branches, the
    report key's configured and its unconfigured one."""
    return (
        {
            "mode": "none",
            "count": 0,
            "exit": None,
            "reason": f"commands.{row.command} cannot start at the base "
                      f"(exit {code}): not measured",
        },
        [],
        [],
        False,
    )


def _killed_at_base(row: PartRow, code: int) -> tuple[dict, list[str], list[str], bool]:
    """The answer for a finding part whose command was killed by a signal at
    the base (ORCH-811's closing rule of the third round: a negative value is
    never a status, so a death by signal behind a runner that execs its
    command is no measure either): the part stays ``none``, as for a command
    that cannot start. One helper for both measuring branches, the report
    key's configured and its unconfigured one; since the fourth round's (Y2)
    it serves the finding rows alone — a suite killed at the base is recorded
    in mode ``exit`` with the death's status. The status is read in both
    shapes a death by signal takes, the runner's negative value and the
    shell's 128 above the signal's number (ORCH-1803), and the reason names
    the signal's number in either."""
    return (
        {
            "mode": "none",
            "count": 0,
            "exit": None,
            "reason": f"commands.{row.command} was killed by signal "
                      f"{signal_number(code)} at the base: not measured",
        },
        [],
        [],
        False,
    )


def _measure_part(ctx, row: PartRow, tree, config, outputs, commit: str) -> tuple[dict, list[str], list[str], bool]:
    """One part at ``tree``: its command run, its report read (D7). The
    answer is ``ids`` with the identity items, ``exit`` with the exit code and
    a reason — never an empty ``ids`` (5.1) — or ``none`` when the command is
    not configured (D2). A finding part whose report key is not configured is
    measured as an exit status, the command's exit code alone (ORCH-481; D3's
    take at the base); a command of ``lint``, ``format`` or ``scan`` that
    cannot start at the base (exit 126 or 127) is no measure — the part stays
    ``none``, and a non-zero exit of the command at a story's head fails the
    gate, as for any part in ``none`` — and a suite that cannot start there
    is recorded in mode ``exit`` with its status, which the judge refuses. A
    finding command killed by a signal at the base — a negative returncode
    or the shell's 128 above the signal's number, never a status (ORCH-811's
    closing rule of the third round; ORCH-1803) — is no measure; a suite
    killed there is recorded in mode ``exit`` with the death's status — the
    negative value where the lane's shell exec'd the program, the shell's
    129 up to 128 + the highest signal's number where it did not — which
    the judge refuses (the fourth round's (Y2))."""
    if row.measure == "mutation":
        from .checks import baseline_part

        return baseline_part.measure(ctx, tree, config, outputs, commit)
    command = config.command(row.command)
    report_rel = _report_relative(config, row)
    if not command or (row.measure != "sarif" and not report_rel):
        return (
            {
                "mode": "none",
                "count": 0,
                "exit": None,
                "reason": f"commands.{row.command} or commands.{row.report} is not configured",
            },
            [],
            [],
            False,
        )
    if not report_rel:
        # The finding part's report key is unset: the exit code alone is the
        # measure (ORCH-481). The part answers `exit` here at most once —
        # `_risable_today` holds it in `none`'s risability — and the note the
        # judgement gives speaks the excuse ("failed at the baseline and has
        # no report").
        output = ctx.root / ".factory" / "local" / "tmp" / f"{ctx.key}.{row.name}.out"
        outcome = ctx.run(command, cwd=Path(tree), output=output)
        try:
            outputs.append(output.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            outputs.append("")
        if outcome.returncode in (126, 127):
            return _cannot_start(row, outcome.returncode)
        if signal_ended(outcome.returncode):
            # ORCH-811's closing rule of the third round: a negative value is
            # never a status — a command killed by a signal at the base (a
            # linter behind `exec`) is no measure. The shell's shape of the
            # same end reads too (ORCH-1803): the positive status of 128 +
            # the signal's number with which the lane's shell answers a
            # program it did not exec.
            return _killed_at_base(row, outcome.returncode)
        reason = f"commands.{row.report} is not configured: the part is " \
                 "measured as an exit status"
        said = _said(output)
        if said:
            # The ruling (6) of 2026-12-05: the reason keeps what the command
            # itself said at the base, where no exit status tells whether the
            # tool ran behind a runner.
            reason += f"; the command said: {said}"
        return (
            {
                "mode": "exit",
                "count": 0,
                "exit": outcome.returncode,
                "reason": reason,
            },
            [],
            [],
            False,
        )
    output = ctx.root / ".factory" / "local" / "tmp" / f"{ctx.key}.{row.name}.out"
    _drop_report(Path(tree), report_rel)
    outcome = ctx.run(command, cwd=Path(tree), output=output)
    try:
        outputs.append(output.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        outputs.append("")
    try:
        if row.measure == "junit":
            identities = _measure_junit(tree, config, report_rel)
        else:
            identities = _measure_sarif(tree, config, report_rel)
    except (ReportError, JUnitError) as exc:
        if row.measure == "sarif" and outcome.returncode in (126, 127):
            # The report key is configured but the command cannot start (the
            # confirm's C1-2 part 1): no measure, the same answer as the
            # unconfigured branch. The tests row keeps D2's own rule, whose
            # facts read a command that cannot start as no suite.
            return _cannot_start(row, outcome.returncode)
        if row.measure == "sarif" and signal_ended(outcome.returncode):
            # ORCH-811's closing rule of the third round, narrowed by the
            # fourth round's (Y2): the unmeasured answer for a command killed
            # by a signal at the base is the finding rows' alone — the tests
            # row keeps D2's rule and records {exit, N} with the death's
            # status, which the judge refuses. The shell's shape of the same
            # end reads too (ORCH-1803).
            return _killed_at_base(row, outcome.returncode)
        reason = f"no readable {row.name} report at {report_rel}: {exc}"
        said = _said(output)
        if said:
            reason += f"; the command said: {said}"
        return (
            {
                "mode": "exit",
                "count": 0,
                "exit": outcome.returncode,
                "reason": reason,
            },
            [],
            [],
            False,
        )
    items = [ident(one) for one in identities]
    sample = [one[:SAMPLE_CUT] for one in sorted(identities)[:SAMPLE_IDS]]
    _keep_base_report(ctx, row, tree, report_rel, commit)
    return (
        {
            "mode": "ids",
            "count": len(items),
            "exit": outcome.returncode,
            "reason": "",
        },
        items,
        sample,
        True,
    )


def _report_relative(config, row: PartRow) -> str:
    if row.measure == "junit":
        from .gatelib import report_relative

        return report_relative(config)
    return sarif_relative(config, row.report)


def _drop_report(tree: Path, report_rel: str) -> None:
    """Delete the report before its command runs; a tracked report is kept
    (5.3 (a))."""
    report = Path(tree) / report_rel
    if not report.is_file():
        return
    from ..state.store import git

    try:
        git(tree, "ls-files", "--error-unmatch", "--", report_rel)
    except StoreRefused:
        try:
            report.unlink()
        except OSError:
            pass


def _keep_base_report(ctx, row: PartRow, tree, report_rel: str, commit: str) -> None:
    """Keep a tests report just measured, so the green gate's base-case
    runner and the take share one suite run at the same commit."""
    if row.name != "tests":
        return
    source = Path(tree) / report_rel
    if not source.is_file():
        return
    from ..state.gate_evidence import evidence_dir

    kept = evidence_dir(ctx.root, "_base") / f"{str(commit)[:12]}.xml"
    if not kept.is_file():
        try:
            write_via_tmp(kept, source.read_bytes())
        except OSError:
            pass


def _write_part(root, name: str, part: str, answer: dict, items: list[str],
                sample: list[str], at: str, repo: str = "") -> None:
    pages = _write_pages(root, name, part, sorted(items), repo=repo)
    sample = [str(one)[:SAMPLE_CUT] for one in sorted(sample)[:SAMPLE_IDS]]

    def mutate(record, _part=part, _answer=answer, _pages=pages, _sample=sample, _items=items):
        baseline = record.get("baseline") or {}
        parts = baseline.get("parts") or {}
        parts[_part] = {
            "mode": _answer["mode"],
            "at": at,
            "exit": _answer["exit"],
            "count": len(_items),
            "pages": _pages,
            "digest": digest_of(sorted(_items)),
            "sample": _sample,
            "reason": _answer["reason"],
        }
        baseline["parts"] = parts
        record["baseline"] = baseline

    closure_update(root, STANDING, name, repo, mutate)


def _write_facts_maybe(root, name: str, facts: dict, changed: bool,
                       repo: str = "") -> None:
    """The facts travel with a measurement that wrote: a take where nothing
    rose rewrites nothing (the tracked closure does not move under every
    green; the review's finding 1 part 2)."""
    if changed:
        _write_facts(root, name, facts, repo=repo)


def _write_facts(root, name: str, facts: dict, repo: str = "") -> None:
    """Store the facts of the measurement just made: whether the project has
    a suite and a JUnit report, and whether CI is required at the write
    (D2)."""

    def mutate(record, _facts=facts):
        baseline = record.get("baseline") or {}
        stored = baseline.get("facts") or {}
        stored.update({k: v for k, v in _facts.items() if v is not None})
        stored["ci"] = _ci_of_root(root)
        baseline["facts"] = stored
        record["baseline"] = baseline

    closure_update(root, STANDING, name, repo, mutate)


# --------------------------------------------------------------------------
# The judgement rules (pure)


@dataclass(frozen=True)
class TestVerdict:
    """The comparison of one suite run against a part row (D4, D5). The lists
    hold the identities as the caller gave them; ``fixed`` holds the
    baseline's items — identity digests — that no longer fail."""

    new: list
    flaky: list
    inherited: list
    fixed: list
    rerun: list
    note: str


@dataclass(frozen=True)
class FindingVerdict:
    """The comparison of one findings report against a part row (D7)."""

    failed: bool
    new: list
    note: str


@dataclass(frozen=True)
class Finding:
    """One finding read from a SARIF report."""

    tool: str
    rule: str
    path: str
    line: int
    identity: str


def _uniq(identities) -> list:
    seen: set = set()
    out = []
    for one in identities:
        if one not in seen:
            seen.add(one)
            out.append(one)
    return out


def _fails_at(reference, identity: str) -> bool:
    case = reference.get(identity)
    if case is None:
        return False
    return bool(case.failed or case.errored)


def judge_tests(part: Part, first, second=None, *, reference=None, own=frozenset(),
                exit_code: int | None = None, story_green: bool = False) -> TestVerdict:
    """The suite comparison (D4, D5). ``first`` and ``second`` are identity
    lists of the cases that failed, as ``junit.read_report`` gives them; the
    reference is the story's base report (``gatelib.base_cases``; ``None``
    when the base has none) and ``own`` the story's red record's tests and
    the tests of the files the frozen set lists. When ``rerun`` is not empty
    the caller runs the suite again and calls again with ``second``.
    ``exit_code`` is the status the test command exited with now, handed by
    the gates that hold it (the green gate hands it, and so does the wave
    gate's suite at both of its calls — the fourth round's ruling (Y3) — and
    so does the flag judge at both of its calls, the on-run's status and the
    rerun's second run's; fix-baseline-exit-r3-C1-3) —
    the tests part in mode ``exit`` is judged by the same three rules the
    findings part is (ORCH-683, the ruling (R3) of 2026-12-06): the excuse
    for the recorded status alone, the two cannot-start codes before the
    equality whatever the record holds, the excuse ended when the part
    first passes (the part then rises to `ids` at the gate's prepare, and
    this arm is not reached). A record that holds a death by signal in
    either shape (a negative value, or the shell's 129 up to 128 + the
    highest signal's number) excuses nothing, handed a status or not —
    neither is ever a status (ORCH-811's closing rule of the third round;
    the fourth round's (Y1); ORCH-1803).
    ``story_green`` says that the caller is a story's green gate (the green
    gate's ``_with_baseline`` hands it, and so does the flags' judge of the
    on-run at its two calls — ORCH-1178): it chooses
    the refusal note's remedy sentence — the green gate's ``_tests_remedy``
    at this gate, the wave gate's sentence at every other caller — and
    nothing else of what the judge answers (the fifth round's (Z1) to
    (Z3))."""
    first_unique = _uniq(first)
    base_ids = part.ids
    if part.mode == "none":
        return TestVerdict(
            new=[one for one in first_unique if one in own],
            flaky=[],
            inherited=[],
            fixed=[],
            rerun=[],
            note=f"{part.name} is not measured: only the story's own tests can fail",
        )
    if part.mode == "exit" and (part.exit or 0) != 0:
        recorded = part.exit or 0
        if exit_code is not None:
            if exit_code in (126, 127):
                return TestVerdict(
                    new=list(first_unique),
                    flaky=[],
                    inherited=[],
                    fixed=[],
                    rerun=[],
                    note=f"{part.name} cannot start at this gate "
                    f"(exit {exit_code}): a tool that did not run is not excused",
                )
            if exit_code == recorded and recorded > 0 and not signal_ended(recorded):
                # ORCH-811's closing rule of the third round: a negative
                # value is never a status — the equality excuses a positive
                # recorded status alone, and the refusal note answers for a
                # record that holds a negative value. The shell's shape of a
                # death by signal reads too (ORCH-1803): a record that holds
                # the 128-above status of a suite killed at the base excuses
                # nothing, the equality as little as the refusal.
                return TestVerdict(
                    new=[one for one in first_unique if one in own],
                    flaky=[],
                    inherited=[],
                    fixed=[],
                    rerun=[],
                    note=_excuse_note(part.name, recorded),
                )
            return TestVerdict(
                new=list(first_unique),
                flaky=[],
                inherited=[],
                fixed=[],
                rerun=[],
                note=_tests_refusal_note(part.name, recorded, exit_code, story_green),
            )
        if recorded in (126, 127):
            return TestVerdict(
                new=list(first_unique),
                flaky=[],
                inherited=[],
                fixed=[],
                rerun=[],
                note=f"{part.name} cannot start at this gate "
                f"(exit {recorded}): a tool that did not run is not excused",
            )
        if signal_ended(recorded):
            # (Y1) of the fourth round: a record that holds a negative value
            # excuses nothing at any gate, handed a status or not — every
            # failing case is new. The refusal note has its one home in
            # `_tests_refusal_note`, the remedy with it (the fifth round's
            # (Z1)). The shell's shape of a death by signal reads too
            # (ORCH-1803): a record that holds the 128-above status of a
            # suite killed at the base is no status but a signal's, and
            # excuses nothing.
            return TestVerdict(
                new=list(first_unique),
                flaky=[],
                inherited=[],
                fixed=[],
                rerun=[],
                note=_tests_refusal_note(part.name, recorded, exit_code, story_green),
            )
        return TestVerdict(
            new=[one for one in first_unique if one in own],
            flaky=[],
            inherited=[],
            fixed=[],
            rerun=[],
            note=f"{part.name} failed at the baseline and has no report: "
            "it cannot fail this gate",
        )
    new: list = []
    inherited: list = []
    rerun: list = []
    for identity in first_unique:
        if ident(identity) in base_ids:
            if reference is None or _fails_at(reference, identity):
                inherited.append(identity)
                continue
            if reference is not None and identity in reference:
                rerun.append(identity)
                continue
            new.append(identity)
            continue
        if identity in own:
            new.append(identity)
        elif reference is None or identity in reference:
            rerun.append(identity)
        else:
            new.append(identity)
    flaky: list = []
    if second is not None:
        failed_second = {ident(one) for one in second}
        kept = rerun
        rerun = []
        flaky = [one for one in kept if ident(one) not in failed_second]
        new.extend(one for one in kept if ident(one) in failed_second)
    now_items = {ident(one) for one in first_unique}
    fixed = [item for item in sorted(base_ids) if item not in now_items]
    return TestVerdict(new=new, flaky=flaky, inherited=inherited, fixed=fixed,
                       rerun=rerun, note="")


#: The commands key of each part's report, the remedy's address (the same
#: rows :data:`PARTS` holds); a part outside the table reads the generic
#: remedy.
_REPORT_OF = {row.name: row.report for row in PARTS if row.report}

#: Characters of the command's own last output line a reason keeps (the
#: ruling (6) of 2026-12-05: the ingest's packet quotes it, because behind a
#: runner no exit status tells whether the tool ran).
SAID_CUT = 200


def _excuse_note(name: str, recorded: int) -> str:
    """The standing excuse's note: the landed words, which other code and
    tests read, gone on with the status the excuse holds while (the ruling
    (2) and (6) of 2026-12-05)."""
    return (
        f"{name} failed at the baseline and has no report: it cannot fail this "
        f"gate while it exits {recorded} as it did at the baseline"
    )


def _report_remedy(name: str) -> str:
    """The remedy sentence of a refusal: the report key that would let
    findings be compared by name."""
    key = _REPORT_OF.get(name, "")
    if not key:
        return "configure the part's report key, which compares findings by name"
    return f"configure commands.{key}, which compares findings by name"


def _tests_remedy(story_green: bool) -> str:
    """The one home of the tests part's remedy (the fifth round's (Z1)): a
    refusal of the tests part in mode ``exit`` names a step only where that
    step, carried out as the line says it and nothing else, in the world the
    line is written in, makes the same gate measure the part again or answer
    otherwise. At a story's green gate the prepare measures the part again
    once a readable report of the suite is kept at the story's base ((Z2);
    its timing stated as built — the kept report is written by the gate's
    own base run or by the red gate, so the run that first keeps it answers
    with the line once more and the next run measures, the fifth round's
    confirmation fix-baseline-exit-r5-C1-1); at every other caller no
    command measures the part again once the specification is approved, and
    the line says where the measuring happens and names no step ((Z3) way
    (c)) — the report key stands already wherever the part is in mode
    ``exit``, so no sentence sends anyone to configure a key, and none names
    a gate the person cannot answer."""
    if story_green:
        return ("this gate measures the part again once it has kept a "
                "readable report of the suite at the story's base, at the "
                "path commands.test_report names (the run that first keeps "
                "it measures the part at the next run)")
    return ("the wave gate measures no part again: a story's green gate does, "
            "once it has kept a readable report of the suite at that story's "
            "base (the run that first keeps it measures the part at the "
            "next run)")


def _tests_refusal_note(name: str, recorded: int, exit_code: int,
                        story_green: bool = False) -> str:
    """The refusal note of the tests part in mode ``exit`` at a status that
    is no excuse (ORCH-683, the ruling (R3) of 2026-12-06), the sentences
    the findings part's arms hold with the tests' remedy: a command that did
    not run, a death by signal with the signal named, another status with
    both statuses named. A record that holds a death by signal in either
    shape (a negative value, or the shell's 129 up to 128 + the highest
    signal's number) is named a death at the baseline, never a status (the
    fourth round's (Y2); ORCH-1803). The remedy is :func:`_tests_remedy`,
    the one home: the story's green gate's
    sentence where the caller is one, the wave gate's sentence at every
    other caller (the fifth round's (Z1) to (Z3))."""
    if signal_ended(recorded):
        # the remedy of a record that holds a negative value, the one home
        # (the fifth round's (Z1)); the shell's 128-above shape of a death
        # by signal reads too (ORCH-1803)
        if recorded == -1:
            return (f"{name} did not run at the baseline, or was killed by "
                    f"signal 1: a tool that did not run is not excused; "
                    f"{_tests_remedy(story_green)}")
        return (f"{name} was killed by signal {signal_number(recorded)} at "
                f"the baseline, and that is not excused; "
                f"{_tests_remedy(story_green)}")
    if exit_code == -1:
        return (f"{name} did not run at this gate, or was killed by "
                f"signal 1: a tool that did not run is not excused; "
                f"{_tests_remedy(story_green)}")
    if signal_ended(exit_code):
        return (f"{name} was killed by signal {signal_number(exit_code)} at "
                f"this gate, and that is not excused; "
                f"{_tests_remedy(story_green)}")
    return (f"{name} exited {recorded} at the baseline and {exit_code} at "
            f"this gate, and another status is not excused; "
            f"{_tests_remedy(story_green)}")


def _said(output) -> str:
    """The command's last non-empty output line, whitespace collapsed and
    bounded, for the part's reason to keep (the ruling (6) of 2026-12-05)."""
    try:
        text = Path(output).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    lines = [one.strip() for one in text.splitlines() if one.strip()]
    if not lines:
        return ""
    return " ".join(lines[-1].split())[:SAID_CUT]


def judge_findings(part: Part, *, exit_code: int | None, now) -> FindingVerdict:
    """The findings comparison (D7). ``now`` is the identity list of the
    report the measured tree holds now, or ``None`` without a readable one.
    ``new`` is the multiset now less the baseline."""
    if part.mode == "ids":
        if now is None:
            return FindingVerdict(
                failed=True, new=[], note=f"no readable {part.name} report now"
            )
        baseline_ids = +part.ids
        now_counter = Counter(ident(one) for one in now)
        less = now_counter - baseline_ids
        new = _expand(less, now)
        return FindingVerdict(failed=False, new=new, note="")
    if part.mode == "exit":
        recorded = part.exit or 0
        if recorded == 0:
            failed = bool(exit_code)
            return FindingVerdict(failed=failed, new=[], note="")
        if exit_code in (126, 127):
            # ORCH-812 (the ruling (R1) of 2026-12-06): the two codes are
            # judged before the equality, whatever the record holds — a
            # record that holds 127 itself excuses nothing.
            return FindingVerdict(
                failed=True,
                new=[],
                note=f"{part.name} cannot start at this gate "
                f"(exit {exit_code}): a tool that did not run is not excused",
            )
        if exit_code == recorded and recorded > 0 and not signal_ended(recorded):
            # ORCH-811's closing rule of the third round: a negative value is
            # never a status, so a record written before the take's rule
            # holds one excuses nothing — the equality is no excuse for it,
            # and the refusal arms below answer instead. The shell's shape of
            # a death by signal reads too (ORCH-1803): the 128-above status
            # is no status but a signal's, and excuses nothing.
            return FindingVerdict(
                failed=False,
                new=[],
                note=_excuse_note(part.name, recorded),
            )
        if exit_code == 0:
            return FindingVerdict(failed=False, new=[], note="")
        if exit_code is not None and (exit_code > 0 or exit_code < -1):
            # Way (A) of ORCH-662 (the orchestrating session's ruling of
            # 2026-12-05), narrowed by the ruling (R1) of 2026-12-06: the
            # excuse is the recorded status's alone, so every other value is
            # refused here — a death by signal, or a command that exits with
            # another status.
            if signal_ended(exit_code):
                return FindingVerdict(
                    failed=True,
                    new=[],
                    note=f"{part.name} was killed by signal "
                    f"{signal_number(exit_code)} at "
                    f"this gate, and that is not excused; "
                    f"{_report_remedy(part.name)}",
                )
            return FindingVerdict(
                failed=True,
                new=[],
                note=f"{part.name} exited {recorded} at the baseline and "
                f"{exit_code} at this gate, and another status is not excused; "
                f"{_report_remedy(part.name)}",
            )
        # ORCH-811 (the ruling (R1) of 2026-12-06): what is left is no exit
        # status at all — None, or a runner's -1, the "did not run" sentinels
        # of gate_wave._lint_exit, checks/scan.py and treejob_lanes, or a
        # linter killed by signal 1 behind `exec` — and it is refused: a
        # tool that did not run is not excused.
        return FindingVerdict(
            failed=True,
            new=[],
            note=f"{part.name} did not run at this gate, or was killed by "
            f"signal 1: a tool that did not run is not excused; "
            f"{_report_remedy(part.name)}",
        )
    return FindingVerdict(failed=bool(exit_code), new=[], note="")


def _expand(counter: Counter, identities) -> list:
    """The identities of a Counter difference, in the order the report gave
    them, a repeated identity repeated."""
    out = []
    for one in _uniq(identities):
        count = counter.get(ident(one), 0)
        out.extend([one] * count)
    return out


_SARIF_URI_RE = re.compile(r"^file://")


def read_sarif(path, tree) -> list[Finding]:
    """The findings of a SARIF report (5.4 (2)): an object with ``runs``; a
    run ``tool.driver.name`` and ``results``; a result ``ruleId`` and
    optionally ``locations[0].physicalLocation`` with ``artifactLocation.uri``
    — a relative path, or a ``file:`` URI under the tree, percent-decoded —
    and ``region.startLine`` from 1. Anything else is
    :class:`ReportError`, never an empty list."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise ReportError(f"{path}: cannot be read: {exc}") from exc
    import json

    try:
        data = json.loads(text)
    except ValueError as exc:
        raise ReportError(f"{path}: does not parse: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("runs"), list):
        raise ReportError(f"{path}: holds no runs")
    findings: list[Finding] = []
    for run in data["runs"]:
        if not isinstance(run, dict):
            raise ReportError(f"{path}: a run is not an object")
        tool = _sarif_tool(run, path)
        results = run.get("results")
        if not isinstance(results, list):
            raise ReportError(f"{path}: a run holds no results")
        for result in results:
            findings.append(_sarif_finding(path, tool, result, tree))
    return findings


def _encodable(text: str, path, sentence: str) -> None:
    """A name the report carries must survive the identity's own UTF-8
    digest (``ident``): a lone surrogate parses from valid JSON and yet
    crashes every encoding of it — refused here, so the reader stays a
    closed surface whose answers are ReportError, never a crash
    (co-final-product-314-C2-3)."""
    try:
        text.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ReportError(f"{path}: {sentence}") from exc


def _sarif_tool(run: dict, path) -> str:
    tool = run.get("tool") or {}
    driver = tool.get("driver") or {} if isinstance(tool, dict) else {}
    name = driver.get("name") if isinstance(driver, dict) else None
    if not isinstance(name, str) or not name:
        raise ReportError(f"{path}: a run names no tool")
    _encodable(name, path, "a run's driver name is not UTF-8")
    return name


def _sarif_finding(path, tool: str, result, tree) -> Finding:
    if not isinstance(result, dict):
        raise ReportError(f"{path}: a result is not an object")
    rule = result.get("ruleId")
    if not isinstance(rule, str) or not rule:
        raise ReportError(f"{path}: a result names no ruleId")
    _encodable(rule, path, "a result's ruleId is not UTF-8")
    line, where = _sarif_location(path, result, tree)
    identity = f"{tool}|{rule}|{where}|{_line_hash(path, tree, where, line)}"
    # the composed identity asked once, at the boundary: every field of it
    # must survive the digest's UTF-8 encoding, wherever a later field enters
    _encodable(identity, path, "a result's identity is not UTF-8")
    return Finding(tool=tool, rule=rule, path=where, line=line, identity=identity)


def _sarif_location(path, result: dict, tree) -> tuple[int, str]:
    locations = result.get("locations")
    if locations is None:
        return 0, ""
    if not isinstance(locations, list):
        # the grammar's closed surface: a location is a list, so anything else
        # is refused, never read as no location (the review's finding 17)
        raise ReportError(f"{path}: locations is not a list")
    if not locations:
        return 0, ""
    entry = locations[0] if isinstance(locations[0], dict) else None
    physical = entry.get("physicalLocation") or {} if entry is not None else {}
    if not isinstance(physical, dict):
        raise ReportError(f"{path}: a location is misshaped")
    artifact = physical.get("artifactLocation") or {}
    uri = artifact.get("uri") if isinstance(artifact, dict) else None
    if not isinstance(uri, str) or not uri:
        raise ReportError(f"{path}: a location names no artifact uri")
    where = _uri_path(uri, tree, path)
    region = physical.get("region") or {}
    line = region.get("startLine", 0) if isinstance(region, dict) else 0
    if not isinstance(line, int) or isinstance(line, bool) or line < 1:
        raise ReportError(f"{path}: a location's startLine is not an int from 1")
    return line, where


def _uri_path(uri: str, tree, path) -> str:
    """The uri as a path in the tree: a ``file:`` URI resolved under it, a
    relative one kept inside it, both percent-decoded. The boundary rule for
    the identity's third name sits here: a uri whose text or whose ``%hh``
    pairs do not decode as UTF-8 is :class:`ReportError` — the
    :class:`UnicodeError` the percent-decoder raises otherwise would crash
    every digest of the identity later (co-final-product-314-C2-3 through
    the uri, held open by the round's check co-final-product-402-C1-1)."""
    try:
        return _uri_path_decoded(uri, tree, path)
    except UnicodeError as exc:
        raise ReportError(f"{path}: a location's uri is not UTF-8") from exc


def _uri_path_decoded(uri: str, tree, path) -> str:
    if _SARIF_URI_RE.match(uri):
        rest = uri[len("file://"):]
        candidate = Path(_percent_decode(rest))
        try:
            where = candidate.resolve().relative_to(Path(tree).resolve()).as_posix()
        except ValueError as exc:
            raise ReportError(f"{path}: the file uri is not under the tree: {uri}") from exc
        return where
    relative = _percent_decode(uri)
    # a path that climbs, or an absolute one, is read outside the measured
    # tree: refused, like the review's finding 17 part 3
    if os_abs(relative) or ".." in Path(relative).parts:
        raise ReportError(f"{path}: the uri leaves the tree: {uri}")
    return relative


def _percent_decode(text: str) -> str:
    """Percent-decoding without the urllib import (shipped Python is offline
    stdlib): `%hh` pairs, decoded as UTF-8, which is all a `file:` URI's path
    carries."""
    out = bytearray()
    index = 0
    while index < len(text):
        pair = text[index + 1:index + 3]
        if text[index] == "%" and len(pair) == 2 and all(
            one in "0123456789abcdefABCDEF" for one in pair
        ):
            out.append(int(pair, 16))
            index += 3
        else:
            out.extend(text[index].encode("utf-8"))
            index += 1
    return out.decode("utf-8")


def _line_hash(path, tree, where: str, line: int) -> str:
    """The identity's line component: the line read in the measured tree,
    whitespace collapsed; ``""`` without one (D7)."""
    if not where or not line:
        return ""
    try:
        text = (Path(tree) / where).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    lines = text.splitlines()
    if line > len(lines):
        return ""
    return ident(" ".join(lines[line - 1].split()))


def sarif_relative(config, key: str) -> str:
    """The SARIF report path inside the worktree, from ``commands.<key>``
    (``sarif:<path>``); ``""`` when unset or not a path inside the tree."""
    raw = config.command(key)
    if not raw.startswith("sarif:"):
        return ""
    relative = raw[len("sarif:"):].strip()
    if not relative or os_abs(relative) or ".." in Path(relative).parts:
        return ""
    return Path(relative).as_posix()


def os_abs(relative: str) -> bool:
    from os.path import isabs

    return isabs(relative)


# --------------------------------------------------------------------------
# The job


def take_job(project, name: str, commit: str, *, wait: int | None = None, retry: str = "",
             session_id: str | None = None) -> dict:
    """Measure ``name`` at ``commit`` through the job layer: ``take``'s
    object with ``ok: true``, the pending object, or ``{ok: false, error}``.
    Job ``baseline take``, keyed by the commit; the survey's caller — no gate
    waits for one (D3)."""
    from . import jobs

    root = root_of(project)
    job = jobs.JobSpec(
        command="baseline take",
        subject=name,
        commit=commit,
        work="vsdd.gates.baseline:take_work",
        args={"name": name, "commit": commit},
        error_shape={},
        session_id=session_id,
    )
    if not retry:
        # The job re-attaches by key; the text names no command line, for no
        # registered command starts a take (the review's finding 16 part 2).
        retry = f"baseline take of {name} at {str(commit)[:12]} re-attaches by key: " \
                "rerun the caller"
    outcome = jobs.attach(root, job, wait=wait, retry=retry)
    if outcome.pending:
        return dict(outcome.output)
    output = dict(outcome.output)
    if output.get("ok"):
        output["state"] = output.get("state", "done")
        output.pop("run", None)
        return output
    return {"ok": False, "error": str(output.get("error") or "the baseline job failed")}


def take_work(ctx) -> dict:
    """The job's work (``vsdd.gates.baseline:take_work``): the record is
    created for a first measure and replaced at a new head or over a corrupt
    record — ``replace`` at the ingest's commit, unless the specification is
    approved (D11, 5.3 (c)) — then the parts are measured. Configuration
    that does not load and a refused record are the job's failure; the
    store's business rises as it is (3.2)."""
    from ..config import ConfigError, load

    try:
        config = load(ctx.root / ".factory" / "factory.toml")
    except ConfigError as exc:
        return {"ok": False, "error": f"the configuration is invalid: {exc}"}
    if str(ctx.args.get("repo", "")):
        from ..state import hub as SH

        config = SH.site(ctx.root, str(ctx.args["repo"])).config
    name, commit = ctx.args["name"], ctx.args["commit"]
    repo = str(ctx.args.get("repo", ""))
    replace = False
    try:
        stored = read(ctx.root, name, repo=repo)
    except BaselineError as exc:
        if exc.code != "corrupt":
            return {"ok": False, "error": f"the baseline record could not serve: {exc}"}
        stored, replace = None, True  # over a corrupt record: replaced
    if stored is not None and stored.head != commit:
        replace = True  # a record at another head is replaced by this measure
    if stored is None or replace:
        try:
            create(ctx.root, name, head=commit,
                   release_tag=_release_tag(_tag_git_at(ctx.root, repo), commit,
                                            _tag_format(config)),
                   replace=replace, repo=repo)
        except StoreRefused as exc:
            return {"ok": False, "error": f"the record was refused: {exc.code}: {exc}"}
    outputs: list[str] = []
    try:
        answer = take(ctx, name, commit, config=config, outputs=outputs, repo=repo)
    except BaselineError as exc:
        return {"ok": False, "error": f"the baseline record could not serve: {exc}"}
    answer["log"] = "\n".join(outputs)[-4096:]
    answer["ok"] = True
    return answer


def tag_format(config) -> str:
    """``release.tag_format`` from the configuration; ``v{version}`` when the
    key is silent (promise 3.1, the review's finding 8). The one home of the
    reading — :func:`vsdd.state.surveys.feature.release_tag_of` reads it too
    (WR-survey-upkeep-C1-2)."""
    try:
        return str(config.get("release", "tag_format") or "v{version}")
    except (KeyError, AttributeError, TypeError):
        return "v{version}"


#: The private spelling the job's own readers used before the reader went
#: public (WR-survey-upkeep-C1-2).
_tag_format = tag_format


def _tag_git_at(root, repo: str):
    """Where ``git describe`` runs: the member's own repository, for a
    member's commit is an invalid reference in the hub's own (F2)."""
    if not repo:
        return root
    from ..state import worktrees

    return worktrees._git_root(root, repo)


def _release_tag(root, commit: str, tag_format: str = "v{version}") -> str:
    """``git describe --tags --abbrev=0 --match <tag_format with {version} as
    *>`` at the commit; ``""`` when git exits 128 (3.1)."""
    from ..state.store import git

    pattern = str(tag_format or "v{version}").replace("{version}", "*")
    try:
        return git(root, "describe", "--tags", "--abbrev=0", "--match", pattern,
                   commit).strip()
    except StoreRefused:
        return ""


# --------------------------------------------------------------------------
# The mutation part (RG3 Q11, finding BL-1): the row the release baseline
# and the ingest take measure, at the end of PARTS. The row itself is the
# checks package's (one home of the measurement over ``mutation.scores``);
# it is joined here, where every reader of PARTS sees it, through an import
# that runs after this module's names exist.


def story_parts(names) -> list:
    """The names among ``names`` whose rows take in a story gate's baseline
    (RG3 Q11, the reader of ``PartRow.story_gate``): a row whose
    ``story_gate`` is false — the ``mutation`` part — is the release
    baseline's and the ingest take's, never the green gate's, which would
    block a story on kill rates the cycle did not touch."""
    rows = {row.name: row for row in PARTS}
    return [one for one in names if getattr(rows.get(one), "story_gate", True)]


def _parts_with_mutation() -> tuple:
    from .checks.baseline_part import ROW  # the checks package imports this module

    return PARTS + (ROW,)


PARTS = _parts_with_mutation()
del _parts_with_mutation
