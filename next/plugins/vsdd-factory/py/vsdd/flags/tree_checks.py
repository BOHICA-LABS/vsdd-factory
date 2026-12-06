"""The whole-tree flag check (package F6; tables/flag-release-checks.toml,
plan widen/wave-4/flags-jobs.md).

``CHECK`` is the row ``flags`` of the three gates — ``gate wave``,
``gate release`` and ``gate sweep`` — and ``RUNBOOK`` is the row ``runbook``
of the release gate's ``baseline`` check. Both are
:class:`vsdd.gates.treejob.Check` instances with no command: the whole check
is the judge, run in the job's own process over the integration tree at
``scope.head`` (D1).

``measure`` loops ``FORMS``: the whole-tree forms of the rows of
[[table:flag-story-checks]] (F-REGISTERED, F-INTERFACE, F-USED, F-DEFINITION,
F-DEFAULT) and of [[table:flag-release-checks]] (F-RUNBOOK, F-REMOVE), each
form naming the gates it runs in. ``measure`` answers a :class:`Measured` —
the failure lines, the findings, the sweep's ``fixable`` keys and the
evidence (3.4); :func:`_outcome` alone builds the judge's ``Outcome`` from
it. In the sweep, ``metrics`` carries the evidence and ``fixable`` (D8).
The evidence is kept per job in ``MEM``
(``.factory/local/flags-checks.json``, FJ-4) and read back by :func:`last`,
:func:`on`, :func:`removal` and :func:`story_released` for
``flags-lifecycle``.

Module-level imports: the standard library and ``vsdd.gates.treejob``; any
other inside the function that calls it (plan 3.1). Every refusal a caller
can repair names its remedy (M1 to M4). A check that switches off without
saying so is the worst defect this project can have: where it cannot
measure, it fails with ``cannot measure: ...`` and says why (plan 5.1) — it
never passes by default.
"""

from __future__ import annotations

import collections
import datetime
import re
import stat
from pathlib import Path, PurePosixPath

from ..gates import treejob as TJ

__all__ = [
    "CHECK",
    "FORMS",
    "MEM_NAME",
    "NOT_ON",
    "PLACES_MAX",
    "REFUSED_MAX",
    "RUNBOOK",
    "SWEEP_MAX",
    "CheckFault",
    "Measured",
    "headed",
    "last",
    "measure",
    "on",
    "product_record",
    "removal",
    "story_released",
]

#: The evidence file's name, under ``.factory/local/`` (FJ-4).
MEM_NAME = "flags-checks.json"

#: The most findings one refusing clause contributes a job (3.2).
REFUSED_MAX = 8

#: The most findings one sweep-only row returns (3.3's last column).
SWEEP_MAX = 20

#: The most ``unkeyed_at`` places the evidence carries (3.4).
PLACES_MAX = 50

#: Why a row is not due (3.2's first row), by the flags state.
NOT_ON = {
    "off": "flags are off",
    "requested": "flags requested, flag system not chosen",
}

#: M4's text; ``<code>`` is the store's refusal code (5.1's last row).
M4_TEXT = "flags: the evidence could not be kept ({code}): run the gate again"

#: The grammar of an epic id (``E-9``): the stories of an epic are the
#: catalogue's story files in the epic's directory. ``vsdd.project`` names
#: only the story grammar, so the epic half lives here, beside its one
#: reader :func:`_epic_released`.
EPIC_GRAMMAR = re.compile(r"E-\d+")

#: The day form of a removal's ``until`` (D6, 5.1's fourth row): exactly
#: ``yyyy-mm-dd``, no compact ``yyyymmdd``.
UNTIL_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


class Measured(
    collections.namedtuple("Measured", "failures findings fixable evidence")
):
    """The answer of :func:`measure` (3.1): the failure lines, the
    findings, the sweep's ``fixable`` keys (``None`` in the wave and the
    release) and the evidence dict (3.4)."""


class CheckFault(Exception):
    """One clause cannot measure its inputs (5.1); ``lines`` are the failure
    lines, ``clause`` keys the finding, ``path`` the finding's location."""

    def __init__(self, clause: str, lines, path: str = ""):
        super().__init__(
            "; ".join(str(one) for one in lines) if lines else "cannot measure"
        )
        self.clause = clause
        self.lines = tuple(str(one) for one in lines)
        self.path = path


# --------------------------------------------------------------------------
# Small shared helpers


def _flags_data(config) -> dict:
    """The ``[flags]`` section of a loaded configuration (3.5's one read,
    WR-flags-jobs-14: every caller of this module goes through here, never
    to ``SCK._flags_data`` directly)."""
    from . import story_checks as SCK

    return SCK._flags_data(config)


def _same_value(a: str, b: str) -> bool:
    from . import story_checks as SCK

    return SCK.normal(a) == SCK.normal(b)


def _cap_names(names) -> list[str]:
    """A name list at the evidence's limits: at most 8 names of 100
    characters (SCK's own cap; WR-flags-jobs-14 — the one call, never a
    copy, until the owed public name of flags-story stands)."""
    from . import story_checks as SCK

    return SCK._cap(list(names))


def _add_unmeasured(evidence: dict, line: str, count: int = 1) -> None:
    """One unmeasured sentence, 100 characters, at most 8 kept; ``n`` counts
    every one, the cut list only the kept ones (3.4)."""
    kept = evidence["unmeasured"]
    short = line[:100]
    if short not in kept:
        kept.append(short)
        evidence["unmeasured"] = kept[-8:]
    evidence["unmeasured_n"] = evidence.get("unmeasured_n", 0) + count


def evidence_count(ev: dict, name: str) -> None:
    ev["refused"][name] = ev["refused"].get(name, 0) + 1


# --------------------------------------------------------------------------
# The scans of a collect, taken once and handed to the forms
# (WR-flags-jobs-18).


class _Scans:
    """The tree scans one collect shares: the reads, the bypasses, the
    definition entries and the tracked source files, each taken at the first
    form that needs it, never twice."""

    def __init__(self, scope):
        self._scope = scope
        self._reads = None
        self._bypasses = None
        self._entries = None
        self._source = None
        self._records = None
        # D8's readiness answers of this collect: the due keys that answered
        # true, asked once in _form_remove and read by _fixable, never asked
        # again (widen-flags-jobs-r2-C1-1)
        self.ready = set()

    def records(self) -> dict:
        """Every flag record's frontmatter, read once per collect
        (WR-flags-jobs-18)."""
        if self._records is None:
            from . import story_checks as SCK

            self._records = SCK.records(self._scope.root)
        return self._records

    def reads(self):
        if self._reads is None:
            from . import story_checks as SCK

            self._reads = SCK.reads(self._scope.tree, self._scope.config,
                                    repo=_repo_of(self._scope))
        return self._reads

    def bypasses(self):
        if self._bypasses is None:
            from . import story_checks as SCK

            self._bypasses = SCK.bypasses(self._scope.tree, self._scope.config,
                                          repo=_repo_of(self._scope))
        return self._bypasses

    def entries(self):
        if self._entries is None:
            from . import story_checks as SCK

            self._entries = SCK.entries(self._scope.tree, self._scope.config,
                                        _repo_of(self._scope))
        return self._entries

    def source_files(self) -> list:
        if self._source is None:
            from ..gates import gatelib

            self._source = gatelib.tracked_of_class(
                Path(self._scope.tree), self._scope.config, "source")
        return self._source


# --------------------------------------------------------------------------
# The clauses (3.3). Each form answers a list of findings, fills the
# evidence, and raises CheckFault when it cannot measure.


def _record_reads(ev: dict, found) -> None:
    """The evidence's read counts and places (3.4), shared by the rows that
    scan reads."""
    keyed = [item for item in found.items if item.key]
    unkeyed = [item for item in found.items if not item.key]
    ev["reads"]["keyed"] = len(keyed)
    ev["reads"]["unkeyed"] = len(unkeyed)
    places = [f"{item.path}:{item.line}" for item in unkeyed]
    ev["unkeyed_at"] = places[:PLACES_MAX]
    ev["unkeyed_at_n"] = len(places)
    ev["files"] = _cap_names(list(ev["files"]) + [item.path for item in found.items])


def _form_registered(scope, config, tree, ev, scans) -> list:
    """F-REGISTERED: a keyed read whose key has no record, or whose record
    is ``dropped`` or ``removed``. Refuses in every job; the read's file."""
    from ..state.store import StoreCorrupt
    from . import records as RC

    found = scans.reads()
    if found.problems:
        raise CheckFault("F-REGISTERED", found.problems)
    _record_reads(ev, found)
    known = scans.records()
    findings = []
    seen: set[str] = set()
    for item in (one for one in found.items if one.key):
        if item.key in seen:
            continue
        record = known.get(item.key)
        if record is None:
            why = "no record"
        elif str(record.get("status", "")) == "dropped":
            why = "dropped"
        else:
            # judged once per key: the seen check above keeps a second read
            # from asking again (WR-flags-jobs-18)
            try:
                if not RC.removed(scope.root, item.key):
                    seen.add(item.key)
                    continue
            except StoreCorrupt as exc:
                raise CheckFault("F-REGISTERED", [f"the records cannot be read: {exc}"])
            why = "removed"
        seen.add(item.key)
        evidence_count(ev, "registered")
        if len(findings) >= REFUSED_MAX:
            continue
        findings.append(TJ.finding(
            scope, "flags",
            title=f"flag {item.key} is read but {why}",
            observed=f"a read of {item.key} at {item.path}:{item.line}: the record is {why}",
            repro=f"the read of {item.key} at {item.path}:{item.line} has {why}: "
                  "an approved proposal sets the key, or a person writes it under "
                  "[flags], or a story that withdraws the flag removes the read",
            path=item.path,
            clause=f"F-REGISTERED:{item.key}",
            category="code",
        ))
    return findings


def _form_interface(scope, config, tree, ev, scans) -> list:
    """F-INTERFACE: each unmarked bypass outside the interface (D3), sweep
    only, fixable; refuses nothing. D3 marks on the whole tree: a match
    whose own line, or the line before, carries ``SCK.MARKER`` and text
    after it is excused."""
    found = scans.bypasses()
    if found.problems:
        raise CheckFault("F-INTERFACE", found.problems)
    unmarked = [item for item in found.items if not _marked_on_tree(tree, item)]
    ev["files"] = _cap_names(list(ev["files"]) + [item.path for item in unmarked])
    ev["bypasses"] = [f"{item.path}:{item.line}" for item in unmarked[:PLACES_MAX]]
    ev["bypasses_n"] = len(unmarked)
    findings = []
    for item in unmarked:
        if len(findings) >= SWEEP_MAX:
            break
        made = TJ.finding(
            scope, "flags",
            title=f"a bypass outside the interface, {item.path} line {item.line}",
            observed=f"the line reaches flag {item.key or '(unkeyed)'} around the interface",
            repro=f"{item.path}:{item.line} matches a bypass pattern outside "
                  "flags.interface: move the read behind the interface, or mark "
                  "the line with the reason it is no flag",
            path=item.path,
            clause=f"F-INTERFACE:{item.key or '-'}",
            category="code",
        )
        made["severity"] = "medium"
        findings.append(made)
    return findings


def _marked_on_tree(tree, item) -> bool:
    """D3: the match's line, or the line before it, holds ``SCK.MARKER``
    and text after it, on the tree's own file."""
    from . import story_checks as SCK

    try:
        lines = (Path(tree) / item.path).read_text(
            encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return False
    for number in (item.line, item.line - 1):
        if 1 <= number <= len(lines):
            text = lines[number - 1]
            if SCK.MARKER in text and text.split(SCK.MARKER, 1)[1].strip():
                return True
    return False


def _inherited_unknown(record) -> bool:
    """3.4's ``unknown``: an inherited record, not dropped, whose type or
    whose lifetime is unknown (WR-flags-jobs-9). The one rule for
    :func:`_form_used`'s fill and for F-REMOVE's evidence line."""
    if str(record.get("status", "")) == "dropped":
        return False
    if str(record.get("origin", "")) != "inherited":
        return False
    lifetime = str(record.get("lifetime", "unknown") or "unknown")
    return (str(record.get("type", "unknown")) == "unknown"
            or lifetime == "unknown")


def _check_ready(scope, key: str) -> bool | None:
    """D8's readiness of one due flag, asked once, here where F-REMOVE makes
    its row (widen-flags-jobs-r2-C1-1): the answer rides the scans' ``ready``
    set to :func:`_fixable`, which asks nothing again — a second ask's fault
    would drop the whole measurement. ``None`` stands for the module's
    absence, or its shipping no ``cleanup_ready`` yet: no fault, nothing due
    is fixable meanwhile, and :func:`_fixable` notes D8's line. A tree fault
    of ``vsdd.flags.lifecycle.cleanup_ready`` is F-REMOVE's own
    cannot-measure, under the form's per-form handler (5.1,
    WR-flags-jobs-C2-1) — never the loss of the other rows' measurement, and
    never a silent not-ready."""
    try:
        from ..flags.lifecycle import cleanup_ready as project_ready
    except ImportError:
        return None
    try:
        return project_ready(scope.root, key)
    except OSError as exc:
        raise CheckFault(
            "F-REMOVE",
            [f"the removal readiness of {key} cannot be read: {exc}"]) from exc


def _form_used(scope, config, tree, ev, scans) -> list:
    """F-USED: a record ``active`` and ``live`` that no keyed read names
    and, if ``inherited``, no bypass match with group ``key``. Refuses in
    every job; the record's path. The evidence's ``unknown`` is filled here
    from the records for every gate: the inherited records of unknown type
    or lifetime (3.4, WR-flags-jobs-9)."""
    from ..state.store import StoreCorrupt
    from . import records as RC

    found = scans.reads()
    if found.problems:
        raise CheckFault("F-USED", found.problems)
    bypassed = scans.bypasses()
    if bypassed.problems:
        raise CheckFault("F-USED", bypassed.problems)
    known = scans.records()
    repo = _repo_of(scope)
    if repo:
        # F-USED expects the records whose ``repo`` is the member and those
        # a delivered story of it names (FJ-7); a record that names no
        # member at all is one line, never a silent drop (WR-hub-deliver-17)
        stranger = [key for key, record in known.items()
                    if not _member_record(scope.root, record, repo)
                    and _no_member(scope.root, record)]
        known = {key: record for key, record in known.items()
                 if _member_record(scope.root, record, repo)}
        if stranger:
            raise CheckFault(
                "F-USED", [f"flag {key}: names no member: not measured"
                           for key in sorted(stranger)])
    for key, record in sorted(known.items()):
        if _inherited_unknown(record):
            ev["unknown"] = _append(ev["unknown"], key)
    read_keys = {item.key for item in found.items if item.key}
    bypass_keys = {item.key for item in bypassed.items if item.key}
    findings = []
    for key, record in sorted(known.items()):
        if str(record.get("status", "")) in ("dropped", "removed"):
            continue
        try:
            live = RC.state(scope.root, record) == "live"
        except StoreCorrupt as exc:
            raise CheckFault("F-USED", [f"the records cannot be read: {exc}"])
        if not live or key in read_keys:
            continue
        inherited = str(record.get("origin", "")) == "inherited"
        if not inherited or key not in bypass_keys:
            rel = RC.rel_of(key) or ".factory/factory.toml"
            evidence_count(ev, "used")
            if len(findings) >= REFUSED_MAX:
                continue
            expected = (
                "and no bypass match reaches it" if inherited
                else "and the record is not inherited"
            )
            findings.append(TJ.finding(
                scope, "flags",
                title=f"the live flag {key} is read nowhere",
                observed=f"the record at {rel} is live and no read names it {expected}",
                repro=f"the flag {key} has no read in the tree: read it behind "
                      "the interface, or a story that withdraws the flag removes "
                      "the record",
                path=rel,
                clause=f"F-USED:{key}",
                category="code",
            ))
    return findings


def _form_definition(scope, config, tree, ev, scans) -> list:
    """F-DEFINITION: an entry whose key has no record (M3's remedy). Refuses
    in every job; the definitions file."""
    parsed = scans.entries()
    if parsed.problems:
        raise CheckFault("F-DEFINITION", parsed.problems)
    known = scans.records()
    ev["files"] = _cap_names(list(ev["files"]) + [path for path, _n in _entry_files(parsed)])
    findings = []
    seen: set[str] = set()
    for key, group in parsed.by_key.items():
        if not key or key in known or key in seen:
            continue
        seen.add(key)
        entry = group[0]
        evidence_count(ev, "definition")
        if len(findings) >= REFUSED_MAX:
            continue
        findings.append(TJ.finding(
            scope, "flags",
            title=f"the definitions define {key}, which has no record",
            observed=f"{entry.path}:{entry.line} defines {key}",
            repro=M3_TEXT.format(file=entry.path, key=key),
            path=entry.path,
            clause=f"F-DEFINITION:{key}",
            category="code",
            owner="story-writer",
        ))
    return findings


def _entry_files(parsed):
    seen: dict[str, None] = {}
    for group in parsed.by_key.values():
        for entry in group:
            seen.setdefault(entry.path, None)
    return list(seen.items())


#: M3's text, the one home (3.3's M3).
M3_TEXT = ("{file} defines {key}, which has no record: record and read the "
           "key, or a story that withdraws the flag removes the entry")


def _form_default(scope, config, tree, ev, scans) -> list:
    """F-DEFAULT: each key that counts by D11, sweep only, fixable; refuses
    nothing. Reads that captured none are ``unmeasured``, never a finding."""
    from . import story_checks as SCK

    found = scans.reads()
    if found.problems:
        raise CheckFault("F-DEFAULT", found.problems)
    known = scans.records()
    by_key: dict[str, list] = {}
    for item in found.items:
        by_key.setdefault(item.key, []).append(item)
    counted: list[str] = []
    unmeasured_reads = 0
    for key, items in sorted(by_key.items()):
        if not key:
            continue
        # the scanner maps an unmatched group to "": a fallback it did not
        # capture is the empty value, never None (D11's "captured none")
        with_fallback = [item for item in items if item.fallback]
        if not with_fallback:
            unmeasured_reads += len(items)
            continue
        default = (known.get(key) or {}).get("default")
        values = {str(item.fallback) for item in with_fallback}
        counts = (
            len({SCK.normal(one) for one in values}) > 1
            or default is None
            or any(not _same_value(one, str(default)) for one in values)
        )
        if counts:
            counted.append(key)
    if unmeasured_reads:
        _add_unmeasured(ev, f"fallback not measured at {unmeasured_reads} reads")
    ev["defaults"] = _cap_names(counted)
    ev["defaults_n"] = len(counted)
    findings = []
    for key in counted:
        if len(findings) >= SWEEP_MAX:
            break
        made = TJ.finding(
            scope, "flags",
            title=f"the fallbacks of {key} disagree with its default",
            observed=f"the captured fallbacks of {key} differ from one another "
                     "or from the record's default",
            repro=f"the reads of {key} carry fallbacks that disagree: give one "
                  "value everywhere, or align the record's default",
            path=".factory/factory.toml",
            clause=f"F-DEFAULT:{key}",
            category="code",
        )
        made["severity"] = "medium"
        findings.append(made)
    return findings


def _form_runbook(scope, config, tree, ev, scans, *, check: str = "flags") -> list:
    """F-RUNBOOK: the runbook must exist and hold the two headings with text
    under them (D10). Refuses in the sweep's ``flags`` row and, alone, in
    the release baseline's ``runbook`` row (``check="runbook"``); M2's
    remedy turns it green. ``check`` names the row's findings: the sweep's
    keys ride ``flags``, the runbook row's ride ``runbook`` (3.3)."""
    missing = _required(scope, scans, "F-RUNBOOK")
    if missing:
        raise CheckFault("F-RUNBOOK", missing)
    data = _flags_data(config)
    relative = _runbook_value(data, _repo_of(scope))
    if not isinstance(relative, str) or not relative \
            or relative.startswith("/") \
            or ".." in PurePosixPath(relative).parts \
            or not _regular_inside(tree, relative):
        # 5.1's sixth row: not a relative path inside the tree, or no
        # regular file there — a link, a directory, an absolute path — is
        # the `missing` refusal, whatever the cause.
        shown = relative if isinstance(relative, str) else repr(relative)
        evidence_count(ev, "runbook")
        return [_runbook_finding(
            scope, check, "missing", shown,
            title=f"{shown} is missing",
            repro=(f"{shown} is missing: the runbook is not a relative path "
                   "to a regular file of the tree: an approved proposal sets "
                   "it, or a person writes it under `[flags]`"))]
    body = _read_utf8(tree, relative)
    findings = []
    for phrase, code in (("Kill switch", "kill-switch"),
                         ("Verify a rollback", "verify-rollback")):
        if headed(body, phrase):
            continue
        evidence_count(ev, "runbook")
        if len(findings) >= REFUSED_MAX:
            continue
        findings.append(_runbook_finding(
            scope, check, code, relative,
            title=f"{relative} has no heading containing `{phrase}`",
            repro=M2_TEXT.format(path=relative, phrase=phrase)))
    return findings


def _runbook_value(data, repo: str = ""):
    """The runbook key's value, ``None`` when the key holds nothing; the
    member's own at a hub (``repo``)."""
    from . import settings as ST

    return ST.value(data, "runbook", repo)


def _runbook_finding(scope, check: str, code: str, path: str, *, title: str,
                     repro: str) -> dict:
    """One F-RUNBOOK refusal: the codes ``missing``, ``kill-switch`` and
    ``verify-rollback``, category ``docs``, owner ``technical-writer``
    (3.3), the clause ``F-RUNBOOK.<code>:<path>``."""
    return TJ.finding(
        scope, check,
        title=title,
        observed=repro,
        repro=repro,
        path=path,
        clause=f"F-RUNBOOK.{code}:{path}",
        category="docs",
        owner="technical-writer",
    )


#: M2's text, the one home (3.3's M2).
M2_TEXT = "{path} has no heading containing `{phrase}` with text under it"

#: M1's text, the one home (3.3's M1); the failure line gains the
#: ``flags: <row>: cannot measure:`` front.
M1_TEXT = "flags: {key} is empty: an approved proposal sets it, or a person " \
    "writes it under `[flags]`"


def _regular_inside(tree, relative: str) -> bool:
    """5.1's sixth row with WR-flags-jobs-5: every component of
    ``relative`` under ``tree`` exists as a real directory or, at the end, a
    regular file. Links are followed by nothing: a symlink — to a file
    inside the tree or outside it — is refused as ``missing``."""
    current = Path(tree)
    for part in PurePosixPath(relative).parts:
        current = current / part
        try:
            mode = current.lstat().st_mode
        except OSError:
            return False
        if not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
            return False
    return stat.S_ISREG(current.lstat().st_mode)


def _read_utf8(tree, relative: str) -> str:
    path = Path(tree) / relative
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        raise CheckFault("F-RUNBOOK",
                         [f"the runbook {relative} cannot be read: {exc}"],
                         path=relative)


def headed(body: str, phrase: str) -> bool:
    """D10: a heading whose text contains ``phrase`` (case ignored), outside
    code fences, with a line under it that is neither blank nor a heading,
    before the next heading of its level or above.

    The headings are the one public walker's,
    :func:`state.artifacts.heading_lines` — finding each heading again by
    its text mistakes a fenced copy of the heading for the heading itself
    (WR-flags-jobs-6, WR-flags-jobs-C1-2; the one walker is ORCH-259's).
    The fence delimiter itself, read here as the walker reads it, is neither
    a heading nor text under one."""
    from ..state.artifacts import heading_lines

    wanted = str(phrase).casefold()
    at = {index: (level, text)
          for index, level, text in heading_lines(body)}
    armed: tuple[int, int] | None = None
    for index, line in enumerate(body.splitlines()):
        stripped = line.strip()
        if index in at:
            level, text = at[index]
            if armed is not None and level <= armed[0]:
                armed = None
            if wanted in text.casefold():
                armed = (level, index)
            continue
        if stripped.startswith("```"):
            continue
        if armed is not None and stripped:
            return True
    return False


def _form_remove(scope, config, tree, ev, scans) -> list:
    """F-REMOVE: due flags are fixable findings (D8); ``not-on`` and
    ``unknown`` lifetime are traceability findings; refuses nothing. At
    most ``SWEEP_MAX`` findings a sweep, in path order, the rest counted
    (3.3)."""
    findings = []
    known = scans.records() if scans is not None else {}
    for row in _removal_rows(scope, scans=scans):
        key, state = row["key"], row["state"]
        if state == "due":
            ready = _check_ready(scope, key)
            made = TJ.finding(
                scope, "flags",
                title=f"the flag {key} is due for removal",
                observed=f"the removal condition of {key} is met and the flag is on",
                repro=f"the flag {key} (record {row['rel']}) is due: a fix story "
                      "with flag_change: remove takes it out",
                path=row["rel"],
                clause="remove-due",
                category="code",
            )
            made["severity"] = "medium"
            findings.append(made)
            ev["remove"]["due"] = _append(ev["remove"]["due"], key)
            if ready and scans is not None:
                scans.ready.add(made["key"])
        elif state in ("not-on", "unknown"):
            what = ("is due and not on" if state == "not-on"
                    else "has an unknown lifetime")
            made = TJ.finding(
                scope, "flags",
                title=f"the flag {key} {what}",
                observed=f"the flag {key} ({row['rel']}) {what}",
                repro=f"the flag {key} {what}: a person turns it on, asks for "
                      "its removal, or decides its lifetime",
                path=row["rel"],
                clause="remove-not-on" if state == "not-on" else "lifetime-unknown",
                category="traceability",
                owner="story-writer",
            )
            made["severity"] = "low"
            findings.append(made)
            bucket = "not_on" if state == "not-on" else "unknown"
            ev["remove"][bucket] = _append(ev["remove"][bucket], key)
            if state == "unknown" and _inherited_unknown(known.get(key) or {}):
                # 3.4's `unknown`: the inherited records of unknown type or
                # lifetime, in the evidence beside the sweep's findings —
                # the one rule with _form_used's fill (WR-flags-jobs-9).
                ev["unknown"] = _append(ev["unknown"], key)
        elif state in ev["remove"]:
            ev["remove"][state] = _append(ev["remove"][state], key)
        if not row["measured"] and state in ("due", "not-on"):
            _add_unmeasured(ev, "on state not measured")
    findings.sort(key=lambda one: (str(one.get("location", {}).get("path", "")),
                                   str(one.get("key", ""))))
    if len(findings) > SWEEP_MAX:
        ev["remove"]["rest"] = len(findings) - SWEEP_MAX
        findings = findings[:SWEEP_MAX]
    return findings


def _append(names: list, name: str) -> list:
    kept = names + ([] if name in names else [name])
    return _cap_names(kept)


# --------------------------------------------------------------------------
# F-REMOVE's computation (D6, D7, D8)


def _removal_rows(scope, *, today: str = "", scans=None) -> list[dict]:
    """One row per live temporary flag: ``key``, ``rel``, ``state``
    (``waiting``, ``not-on``, ``held``, ``removing``, ``due`` or
    ``unknown``), ``met``, ``on``, ``measured``."""
    from ..state.store import StoreCorrupt, now, root_of
    from . import records as RC
    from . import story_checks as SCK

    root = root_of(scope.root)
    day = today or now()[:10]
    try:
        known = scans.records() if scans is not None else SCK.records(root)
    except StoreCorrupt as exc:
        raise CheckFault("F-REMOVE", [f"the records cannot be read: {exc}"])
    member = _repo_of(scope)
    if member:
        stranger = [key for key, record in known.items()
                    if not _member_record(root, record, member)
                    and _no_member(root, record)]
        if stranger:
            raise CheckFault(
                "F-REMOVE", [f"flag {key}: names no member: not measured"
                             for key in sorted(stranger)])
        known = {key: record for key, record in known.items()
                 if _member_record(root, record, member)}
    rows: list[dict] = []
    for key, record in sorted(known.items()):
        if str(record.get("status", "")) == "dropped":
            continue
        try:
            if RC.removed(root, key):
                continue
        except StoreCorrupt as exc:
            raise CheckFault("F-REMOVE", [f"the records cannot be read: {exc}"])
        lifetime = str(record.get("lifetime", "unknown") or "unknown")
        rel = RC.rel_of(key) or ""
        if lifetime == "permanent":
            # the lifetime is judged before the type: a permanent record of
            # any type is out of the removal's scope (WR-flags-jobs-10)
            continue
        try:
            live = RC.state(root, record) == "live"
        except StoreCorrupt as exc:
            raise CheckFault("F-REMOVE", [f"the records cannot be read: {exc}"])
        if not live:
            # only live records take a row: a planned flag is nobody's
            # removal yet (WR-flags-jobs-10)
            continue
        if str(record.get("type", "unknown")) != "boolean" or lifetime == "unknown":
            rows.append(_row(key, rel, "unknown",
                             inherited=str(record.get("origin", "")) == "inherited"))
            continue
        raw = str(record.get("remove_when", "") or "")
        if not raw:
            rows.append(_row(key, rel, "waiting"))
            continue
        kind, ident = _remove_when(raw, key)
        met = _condition_met(scope, kind, ident, day)
        is_on, measured = _flag_on(scope, key, record, scans) if met else (False, True)
        if not met:
            rows.append(_row(key, rel, "waiting"))
            continue
        if not is_on:
            rows.append(_row(key, rel, "not-on", met=True, on=False, measured=measured))
            continue
        until = _hold_until(root, key)
        if until > day:
            rows.append(_row(key, rel, "held", met=True, on=True, measured=measured))
            continue
        if _open_removal_story(root, key):
            rows.append(_row(key, rel, "removing", met=True, on=True, measured=measured))
            continue
        rows.append(_row(key, rel, "due", met=True, on=True, measured=measured))
    return rows


def _row(key: str, rel: str, state: str, *, met=False, on=False, measured=True,
         inherited=False) -> dict:
    return {"key": key, "rel": rel, "state": state, "met": met,
            "on": on, "measured": measured, "inherited": inherited}


def _remove_when(raw: str, key: str) -> tuple[str, str]:
    """D6's forms through ``PC.remove_when`` (flags-plan's promise); a form
    outside the grammar, or one naming no story or epic, is 5.1's fourth
    row. The module is imported here, never at module level."""
    from ..state.artifacts import ArtifactError

    try:
        from . import plan_checks as PC
    except ImportError as exc:
        raise CheckFault(
            "F-REMOVE",
            ["the flags plan module is not on the tree (flags-plan)"]) from exc
    try:
        kind, ident = PC.remove_when(raw)
    except ArtifactError:
        raise CheckFault("F-REMOVE", [_unreadable(raw, key)])
    if kind == "date":
        if not UNTIL_RE.fullmatch(ident) or not _real_day(ident):
            raise CheckFault("F-REMOVE", [_unreadable(raw, key)])
    else:
        if not _is_known_subject(ident):
            raise CheckFault("F-REMOVE", [_unreadable(raw, key)])
    return kind, ident


def _unreadable(raw: str, key: str) -> str:
    return (f"flags: {key}: remove_when {raw!r} is not a condition the tool "
            "reads: write date:<yyyy-mm-dd> or after:<story or epic id>")


def real_day(text: str) -> bool:
    """Whether ``text`` is a ``yyyy-mm-dd`` day (one home; WR-flags-
    lifecycle-F2-1: the lifecycle module reads this public name)."""
    try:
        datetime.date.fromisoformat(text)
    except ValueError:
        return False
    return True


#: The reader's former private name, kept for the callers flags-jobs grew.
_real_day = real_day


def _is_known_subject(ident: str) -> bool:
    """The id grammar of D6, by grammar and never by a character of the id
    (WR-flags-jobs-1): a story reads ``S-<n>.<two digits>`` from
    ``vsdd.project``; an epic reads ``E-<n>``."""
    from ..project import STORY_GRAMMAR

    return bool(STORY_GRAMMAR.fullmatch(ident) or EPIC_GRAMMAR.fullmatch(ident))


def _condition_met(scope, kind: str, ident: str, day: str) -> bool:
    if kind == "date":
        return ident <= day
    from ..project import STORY_GRAMMAR

    if STORY_GRAMMAR.fullmatch(ident):
        return story_released(scope.root, ident)
    return _epic_released(scope, ident)


def _epic_released(scope, ident: str) -> bool:
    """D6: the epic's directory holds a story not ``dropped``, and each such
    story is released. The epic's stories are the catalogue's story files in
    the epic's own directory; when none is left that is not dropped, the
    condition is not met (WR-flags-jobs-1)."""
    from ..state import catalogue
    from ..state.store import root_of

    root = root_of(scope.root)
    entries = catalogue.index(root).values()
    mine = [entry for entry in entries
            if entry.kind == "story" and entry.readable
            and PurePosixPath(str(entry.rel)).parent.name == ident]
    lived = [entry for entry in mine
             if str(entry.frontmatter.get("status", "")) != "dropped"]
    if not lived:
        return False
    return all(story_released(root, str(entry.id)) for entry in lived)


def _hold_until(root, key: str) -> str:
    """The day the flag's removal is held until, ``""`` when no record
    holds it: FL-6 (RR P6), the pick of :func:`lifecycle.decision_of` is
    the one answer the two readers agree on — held exactly when the picked
    record is ``rejected`` with an ``until`` ahead, read through the one
    reader of a day. An ``until`` that is no ``yyyy-mm-dd`` day is 5.1's
    fourth row, never a silent skip (WR-flags-jobs-13)."""
    from ..state.store import root_of

    try:
        from .lifecycle import decision_of
    except ImportError:
        # the lifecycle module is not on the tree (or ships nothing): no
        # record is picked, nothing is held — the sweep's word for it is
        # _fixable's unmeasured line (WR-flags-jobs-3)
        return ""

    pick = decision_of(root_of(root), key)
    if pick is None or str(pick.get("status", "")) != "rejected":
        return ""
    until = str((pick.get("values") or {}).get("until", "") or "")
    if not UNTIL_RE.fullmatch(until) or not real_day(until):
        name = str(pick.get("id", "merge.flag-" + key))
        raise CheckFault(
            "F-REMOVE",
            [f"flags: {key}: the rejected removal {name} holds until "
             f"{until!r}, which is no day: write the decision's until as "
             "yyyy-mm-dd"])
    return until


def _open_removal_story(root, key: str) -> bool:
    """Whether an open story removes ``key``: a story naming it with
    ``flag_change`` remove or withdraw, still not delivered."""
    from ..state import catalogue
    from ..state.decisions import story_done
    from . import records as RC

    entries = catalogue.index(root).values()
    for entry in entries:
        if entry.kind != "story" or not entry.readable:
            continue
        front = entry.frontmatter
        if str(front.get("flag", "")) == key and RC.removes(front) \
                and not story_done(root, str(entry.id)):
            return True
    return False


def _flag_on(scope, key: str, record: dict, scans=None) -> tuple[bool, bool]:
    """D7: a released story names the key with ``flag_change: enable`` and
    the entry's captured value, where there is one, differs from the
    record's ``default``. With none: on by the story alone, measured
    false."""
    story = _enable_story(scope.root, key)
    if story is None:
        return False, False
    value = _captured_value(scope, key, scans)
    if value is None:
        return True, False
    default = record.get("default")
    if default is None:
        return True, True
    return not _same_value(value, str(default)), True


def _enable_story(root, key: str) -> str | None:
    """The released story that names the key with ``flag_change: enable``,
    or ``None``. Released, not merely delivered: the story's cycle has
    closed with a version (D7, WR-flags-jobs-2)."""
    from ..state import catalogue

    entries = catalogue.index(root).values()
    for entry in entries:
        if entry.kind != "story" or not entry.readable:
            continue
        front = entry.frontmatter
        if str(front.get("flag", "")) == key \
                and str(front.get("flag_change", "")) == "enable" \
                and story_released(root, str(entry.id)):
            return str(entry.id)
    return None


def _captured_value(scope, key: str, scans=None) -> str | None:
    from . import story_checks as SCK

    parsed = scans.entries() if scans is not None else SCK.entries(
        scope.tree, scope.config, _repo_of(scope))
    if parsed.problems:
        raise CheckFault("F-REMOVE", parsed.problems)
    for entry in reversed(parsed.by_key.get(key, [])):
        if entry.value:  # "" is an unmatched group, no captured value
            return entry.value
    return None


# --------------------------------------------------------------------------
# The forms table, the evidence and the Measured / Outcome (3.1 to 3.4)


def _repo_of(scope) -> str:
    """The member a scope measures (FJ-7): ``scope.repo``, ``""`` at the
    hub level and in a single project."""
    return str(getattr(scope, "repo", "") or "")


def _member_record(root, record: dict, repo: str) -> bool:
    """Whether the record is the member's (FJ-7): its ``repo`` names the
    member, or its enabling story is a story of the member."""
    if str(record.get("repo", "")) == repo:
        return True
    story = str(record.get("story", "") or "")
    if not story:
        return False
    from ..config import ConfigError
    from ..hub import HubError
    from ..state.artifacts import ArtifactError
    from ..state.hub import unit_site

    try:
        return unit_site(root, "story", story).name == repo
    except (HubError, ArtifactError, ConfigError, OSError, ValueError):
        return False


def _no_member(root, record: dict) -> bool:
    """Whether the record names no member at all (WR-hub-deliver-17): no
    ``repo`` of its own and an enabling story that resolves to no member.
    Such a record is named, never silently dropped."""
    if str(record.get("repo", "")):
        return False
    story = str(record.get("story", "") or "")
    if not story:
        return True
    from ..config import ConfigError
    from ..hub import HubError
    from ..state.artifacts import ArtifactError
    from ..state.hub import unit_site

    try:
        return not unit_site(root, "story", story).name
    except (HubError, ArtifactError, ConfigError, OSError, ValueError):
        return True  # a story that cannot be read names no member either


def _hub_requires_repo(project, repo: str) -> None:
    """FJ-7: at a hub a reader called with no member raises
    :class:`SCK.FlagsUnmeasured`; a configuration that cannot be read is
    named, never passed as a single project (WR-hub-deliver-17)."""
    if repo:
        return
    from ..config import ConfigError, load
    from ..hub import is_hub
    from ..state.store import root_of
    from . import story_checks as SCK

    root = root_of(project)
    try:
        config = load(Path(root) / ".factory" / "factory.toml")
    except (ConfigError, OSError) as exc:
        raise SCK.FlagsUnmeasured(
            f"the flags check cannot read the configuration: {exc}") from exc
    if is_hub(config):
        raise SCK.FlagsUnmeasured(
            "in a hub the flags check measures one member: pass repo=<name>")


#: The forms table (3.1): ``(id, gates, fn)``, the one table ``measure``
#: loops over. F-REGISTERED, F-USED and F-DEFINITION are the whole-tree
#: forms of the three jobs; F-INTERFACE, F-DEFAULT and F-REMOVE are the
#: sweep's alone; F-RUNBOOK runs in the sweep and, alone, as the release
#: baseline's ``runbook`` row — never twice in one release job
#: (WR-flags-jobs-4).
FORMS = (
    ("F-REGISTERED", ("wave", "release", "sweep"), _form_registered),
    ("F-INTERFACE", ("sweep",), _form_interface),
    ("F-USED", ("wave", "release", "sweep"), _form_used),
    ("F-DEFINITION", ("wave", "release", "sweep"), _form_definition),
    ("F-DEFAULT", ("sweep",), _form_default),
    ("F-RUNBOOK", ("sweep",), _form_runbook),
    ("F-REMOVE", ("sweep",), _form_remove),
)

#: The rows that refuse in every job; the sweep-only rows return findings
#: with no failure line (3.3's table).
REFUSING = frozenset({"F-REGISTERED", "F-USED", "F-DEFINITION", "F-RUNBOOK"})

#: The configuration keys each form needs set (5.1's first row, through
#: flags-plan's ``PC.required_empty``; WR-flags-jobs-7).
REQUIRED = {
    "F-REGISTERED": ("read_patterns",),
    "F-INTERFACE": ("bypass_patterns", "interface"),
    "F-USED": ("read_patterns",),
    "F-DEFINITION": ("definitions",),
    "F-DEFAULT": ("read_patterns",),
    "F-RUNBOOK": ("runbook",),
    "F-REMOVE": (),
}


def _required(scope, scans, name: str) -> list[str]:
    """M1's text per empty key of the form's required configuration (5.1's
    first row), and the one ``no file of class source`` line when the tree
    holds no tracked source file. One call of ``PC.required_empty`` per
    form, over the form's keys (the promise answers the empty keys,
    WR-flags-jobs-C1-1)."""
    keys = list(REQUIRED.get(name, ()))
    if not keys:
        return [] if name == "F-RUNBOOK" else _required_source(scans, name)
    try:
        from . import plan_checks as PC
    except ImportError as exc:
        raise CheckFault(
            name, ["the flags plan module is not on the tree (flags-plan)"]) from exc
    empty = PC.required_empty(scope.config, keys)  # the promise: list[str]
    lines = [M1_TEXT.format(key=f"flags.{key}")[len("flags: "):] for key in empty]
    return lines + _required_source(scans, name)


def _required_source(scans, name: str) -> list[str]:
    """The one ``no file of class source`` line of 5.1's first row; every
    form but F-RUNBOOK scans a source file."""
    if name != "F-RUNBOOK" and not scans.source_files():
        return ["no file of class source in the tree"]
    return []


def _blank() -> dict:
    """The evidence, every key on every path (3.4). The list keys carry at
    most their cap; the ``_n`` keys count every entry (WR-flags-jobs-9)."""
    return {
        "rows": [],
        "files": [],
        "reads": {"keyed": 0, "unkeyed": 0},
        "unkeyed_at": [],
        "unkeyed_at_n": 0,
        "bypasses": [],
        "bypasses_n": 0,
        "defaults": [],
        "defaults_n": 0,
        "unknown": [],
        "refused": {"registered": 0, "used": 0, "definition": 0, "runbook": 0},
        "remove": {"due": [], "not_on": [], "unknown": [], "held": [],
                   "removing": [], "rest": 0},
        "unmeasured": [],
        "unmeasured_n": 0,
    }

#: The evidence's lists in the order the compaction spends them (3.4):
#: ``unkeyed_at``, then ``unmeasured``, then the rest; one rule, lose from
#: the end, for every list (WR-flags-jobs-9).
_FIT_ORDER = (
    ("unkeyed_at",),
    ("unmeasured",),
    ("bypasses",),
    ("defaults",),
    ("unknown",),
    ("files",),
    ("remove", "due"),
    ("remove", "not_on"),
    ("remove", "unknown"),
    ("remove", "held"),
    ("remove", "removing"),
)


def _fit(ev: dict) -> dict:
    """Compact the evidence under ``SCK.EVIDENCE_BYTES`` (3.4): the one
    rule — lose entries from the end — over every list, in ``_FIT_ORDER``'s
    order; the counts stay."""
    import json

    from . import story_checks as SCK

    def weight(candidate: dict) -> int:
        return len(json.dumps(candidate, ensure_ascii=False).encode("utf-8"))

    def at(path):
        node = ev
        for part in path[:-1]:
            node = node[part]
        return node[path[-1]]

    probe = weight(ev)
    exhausted = False
    while probe > SCK.EVIDENCE_BYTES and not exhausted:
        exhausted = True
        for path in _FIT_ORDER:
            while probe > SCK.EVIDENCE_BYTES and at(path):
                at(path).pop()
                exhausted = False
                probe = weight(ev)
    return ev


def measure(scope, *, today: str = "") -> Measured:
    """The whole flags check over one scope (3.1): the :class:`Measured`
    with the failure lines, the findings, the sweep's ``fixable`` keys and
    the evidence. Writes nothing, and raises for nothing a project holds:
    every fault of 5.1's rows becomes a failure line."""
    ev = _blank()
    try:
        got, lines, ev, ready = _collect(scope, today=today)
    except _fault_classes() as exc:  # 5.1: exactly the row-three classes, loud
        return _fault_measured(exc)
    ev["rows"] = [name for name, gates, _fn in FORMS if scope.gate in gates]
    fixable = _fixable(scope, got, ev, ready)
    _fit(ev)
    return Measured(failures=list(lines), findings=list(got), fixable=fixable,
                    evidence=ev)


def _fault_measured(exc: Exception) -> Measured:
    """5.1's row three when it escapes the forms: the exception's text is
    the failure line, and the evidence keeps its keys."""
    ev = _blank()
    line = f"flags: cannot measure: {type(exc).__name__}: {exc}"[:400]
    _add_unmeasured(ev, line)
    return Measured(failures=[line], findings=[], fixable=None, evidence=ev)


def _outcome(scope, *, today: str = "") -> TJ.Outcome:
    """``_outcome`` alone builds the ``Outcome`` (3.2), from the
    :class:`Measured` :func:`measure` answers."""
    got = measure(scope, today=today)
    metrics = {"evidence": got.evidence}
    if got.fixable is not None:
        metrics["fixable"] = got.fixable
    return TJ.Outcome(failures=got.failures, findings=got.findings,
                      metrics=metrics)


def _fault_classes() -> tuple:
    """5.1's row three: the classes a project's own state raises, which the
    check answers as a failure line, never a crash."""
    from ..config import ConfigError
    from ..state.artifacts import ArtifactError
    from ..state.gitrun import GitError
    from ..state.store import StoreCorrupt
    from . import story_checks as SCK

    return (StoreCorrupt, ArtifactError, SCK.FlagsUnmeasured, GitError,
            OSError, ConfigError)


def _collect(scope, *, today: str = "") -> tuple[list, list, dict, set]:
    """Run the forms of ``scope.gate``: the findings, the failure lines, the
    evidence and the ready set — D8's due keys whose readiness answered
    true, asked once in :func:`_form_remove` (widen-flags-jobs-r2-C1-1).
    One handler per form, for ``CheckFault`` and exactly
    5.1's row-three classes, building the finding and keeping the evidence
    keys (WR-flags-jobs-8); none broad beyond it."""
    failures: list[str] = []
    findings: list[dict] = []
    ev = _blank()
    hub = _hub_line(scope)
    if hub:
        for name, gates, _fn in FORMS:
            if scope.gate not in gates:
                continue
            line = f"flags: {name}: cannot measure: {hub}"
            failures.append(line)
            findings.append(TJ.finding(
                scope, "flags",
                title=f"{name} cannot measure at a hub",
                observed=line,
                repro=line,
                path=".factory/factory.toml",
                clause=f"{name}:unmeasured",
                category="spec",
                owner="architect",
            ))
        _add_unmeasured(ev, hub)
        return findings, failures, ev, set()
    scans = _Scans(scope)
    ran = False
    for name, _gates, function in FORMS:
        if scope.gate not in _gates:
            continue
        ran = True
        try:
            missing = _required(scope, scans, name)
            if missing:
                raise CheckFault(name, missing)
            got = function(scope, scope.config, scope.tree, ev, scans)
        except (CheckFault, *_fault_classes()) as exc:
            findings.append(_unmeasured_finding(scope, name, exc, failures, ev))
            continue
        findings.extend(got)
        if name in REFUSING and got:
            counted = ev["refused"].get(_counter_of(name), len(got))
            first = "; ".join(
                str(one.get("location", {}).get("path", "?")) for one in got[:3])
            failures.append(
                f"flags: {name}: {counted} finding(s): {first}")
    if not ran:
        # 5.1: a gate with no row of FORMS cannot measure (WR-flags-jobs-8).
        line = f"flags: cannot measure: no form for gate {scope.gate}"
        failures.append(line)
        _add_unmeasured(ev, line)
        findings.append(TJ.finding(
            scope, "flags",
            title=f"no form for gate {scope.gate}",
            observed=line,
            repro=line,
            path=".factory/factory.toml",
            clause="no-form:unmeasured",
            category="integration",
            owner="devops",
        ))
    return findings, failures, ev, scans.ready


def _unmeasured_finding(scope, name: str, exc: Exception, failures: list,
                        ev: dict) -> dict:
    """The cannot-measure finding of one form's fault: the line, the
    finding and the evidence's ``unmeasured`` bookkeeping."""
    if isinstance(exc, CheckFault):
        text = exc.lines[0] if exc.lines else "cannot measure"
        path = exc.path or ".factory/factory.toml"
    else:
        text = str(exc) or type(exc).__name__
        path = ".factory/factory.toml"
    line = f"flags: {name}: cannot measure: {text}"
    failures.append(line)
    _add_unmeasured(ev, line)
    cause = _configuration_cause(exc)
    return TJ.finding(
        scope, "flags",
        title=f"{name} cannot measure",
        observed=line,
        repro=line,
        path=path,
        clause=f"{name}:unmeasured",
        category="spec" if cause else "integration",
        owner="architect" if cause else "devops",
    )


def _counter_of(name: str) -> str:
    """The evidence's ``refused`` key of a refusing row."""
    return {"F-REGISTERED": "registered", "F-USED": "used",
            "F-DEFINITION": "definition", "F-RUNBOOK": "runbook"}[name]


def _hub_line(scope) -> str:
    """N1 (Q1): ``"in a hub"`` when the check cannot measure a hub, else
    ``""``. Two facts, read in this order: ``scope.repo``, set by a
    per-member run, is not empty; or the project's own configuration —
    ``<scope.root>/.factory/factory.toml``, loaded here, never
    ``scope.config``, which a member's run reads as a view — says layout
    ``hub``. A configuration that cannot be loaded is named in the answer,
    as 5.1's row three."""
    try:
        repo = str(getattr(scope, "repo", "") or "")
        if repo:
            return ""  # FJ-7: with the member named, the member is measured
        from ..config import ConfigError, load

        try:
            cfg = load(Path(scope.root) / ".factory" / "factory.toml")
        except ConfigError as exc:
            return f"the configuration cannot be loaded: {exc}"
        data = getattr(cfg, "data", cfg)
        if not isinstance(data, dict):
            return ""
        project = data.get("project")
        layout = project.get("layout", "single") if isinstance(project, dict) \
            else "single"
        return "in a hub" if layout == "hub" else ""
    except Exception as exc:  # the project's own read: answered, never a crash
        return f"the layout cannot be read: {exc}"


def _configuration_cause(exc: Exception) -> bool:
    """5.1: a configuration cause takes ``spec``/``architect``; anything
    else ``integration``/``devops``. M1's empty key and the path refusals
    are the configuration's."""
    if not isinstance(exc, CheckFault):
        return False
    text = exc.lines[0] if exc.lines else ""
    return "is empty" in text or "not a relative path" in text or "not a path" in text


def _fixable(scope, findings: list, ev: dict, ready=()) -> list[str] | None:
    """D8, sweep only: the bypass, default and runbook keys are fixable;
    ``remove-due`` only when the readiness asked once in
    :func:`_form_remove` answered true — this never calls
    ``vsdd.flags.lifecycle.cleanup_ready`` again (widen-flags-jobs-r2-C1-1).
    Until ``flags-lifecycle`` ships the module nothing due is, and
    ``unmeasured`` says so. Only a form's own refusal clauses are fixable —
    never a row's ``<row>:unmeasured`` finding (WR-flags-jobs-3)."""
    if scope.gate != "sweep":
        return None
    keys = []
    for made in findings:
        clause = str(made.get("spec_ref", ""))
        if clause.endswith(":unmeasured") or clause == "no-form:unmeasured":
            continue
        if clause.startswith(("F-INTERFACE", "F-DEFAULT", "F-RUNBOOK")):
            keys.append(str(made.get("key", "")))
    try:
        # the name read through the from-import: a lifecycle module that
        # ships no `cleanup_ready` yet is 'not built yet' — the same answer
        # as the module's absence, never an AttributeError out of measure
        # (WR-flags-jobs-3)
        from ..flags.lifecycle import cleanup_ready as project_ready  # noqa: F401
    except ImportError:
        _add_unmeasured(ev, "removal stories not built yet")
        return keys
    for made in findings:
        if str(made.get("spec_ref", "")) == "remove-due":
            key = str(made.get("key", ""))
            if key in ready:
                keys.append(key)
    return keys


def _due(scope) -> str:
    """The due rule (3.1): the flags state alone, read from
    ``scope.config``, never the tree."""
    from . import settings as ST

    state = ST.state(_flags_data(scope.config))
    if state == "on":
        return ""
    return NOT_ON.get(state, NOT_ON["off"])


def _remember(root, scope, ev: dict, passed: bool) -> str:
    """Read, change and write ``MEM`` under its lock, after measuring
    (5.2). A corrupt file is replaced whole (5.3). Returns ``""`` or M4's
    line when the evidence could not be kept."""
    from ..state.store import (
        StoreBusy,
        StoreCorrupt,
        locked,
        now,
        write_record,
    )

    repo = str(getattr(scope, "repo", "") or "")
    subject = str(getattr(scope, "subject", ""))
    if repo:
        # FJ-7: the member's evidence is kept under the member's own name
        from ..hub import unit_subject

        subject = unit_subject(str(getattr(scope, "gate", "")), repo)
    entry = {
        "gate": str(getattr(scope, "gate", "")),
        "subject": subject,
        "sha": str(getattr(scope, "head", "") or ""),
        "at": now(),
        "passed": bool(passed),
        "flags": ev,
    }
    path = mem_path(root)
    key = _mem_key(entry["gate"], entry["subject"], entry["sha"])
    try:
        with locked(root, "flags-checks.lock", wait=3):
            current = _mem_current(path)
            current["checks"].pop(key, None)
            current["checks"][key] = entry
            write_record(path, _trimmed(current), cap=6000)
    except StoreBusy as exc:
        return M4_TEXT.format(code=exc.code if hasattr(exc, "code") else "busy")
    except StoreCorrupt:
        try:
            with locked(root, "flags-checks.lock", wait=3):
                write_record(path, {"schema": 1, "checks": {key: entry}}, cap=6000)
        except (StoreBusy, StoreCorrupt) as exc:
            return M4_TEXT.format(code=getattr(exc, "code", "refused"))
    except Exception as exc:  # the write refused: the gate says so (M4)
        code = getattr(exc, "code", "refused")
        return M4_TEXT.format(code=code)
    return ""


def _mem_current(path) -> dict:
    from ..state.store import read_record

    current = read_record(path) if path.is_file() else None
    if not isinstance(current, dict) or current.get("schema") != 1 \
            or not isinstance(current.get("checks"), dict):
        return {"schema": 1, "checks": {}}
    return current


def _mem_key(gate: str, subject: str, sha: str) -> str:
    import json

    return json.dumps([gate, subject, sha], ensure_ascii=False, separators=(",", ":"))


def _trimmed(current: dict) -> dict:
    """The file under 6000 bytes: the oldest entries lose from the front."""
    import json

    checks = current["checks"]
    while checks and len(json.dumps(current, ensure_ascii=False).encode("utf-8")) > 6000:
        checks.pop(next(iter(checks)))
    return current


def mem_path(root) -> Path:
    """The evidence file's path under the project's ``.factory/local``."""
    from ..state.store import state_dir_of

    return state_dir_of(root) / "local" / MEM_NAME


# --------------------------------------------------------------------------
# The two checks (3.1, 3.2)


def _judged(scope, ran, check: str) -> TJ.Outcome:
    """The judges' shared path: measure, then keep the evidence in ``MEM``
    (5.2). ``RUNBOOK`` is F-RUNBOOK alone: no metrics, no ``MEM``."""
    if check != "flags":
        return _runbook_outcome(scope)
    outcome = _outcome(scope)
    ev = dict(outcome.metrics.get("evidence") or {})
    kept = _remember(_root_of(scope), scope, ev, not outcome.failures)
    if kept:
        return TJ.Outcome(failures=list(outcome.failures) + [kept],
                          findings=outcome.findings, flaky=outcome.flaky,
                          metrics=outcome.metrics)
    return outcome


def _runbook_outcome(scope) -> TJ.Outcome:
    """F-RUNBOOK alone (3.2): the runbook row of the release baseline. No
    metrics, no ``MEM``; the row's findings ride ``runbook``."""
    ev = _blank()
    try:
        scans = _Scans(scope)
        missing = _required(scope, scans, "F-RUNBOOK")
        if missing:
            raise CheckFault("F-RUNBOOK", missing)
        findings = _form_runbook(scope, scope.config, scope.tree, ev, scans,
                                 check="runbook")
    except (CheckFault, *_fault_classes()) as exc:
        if isinstance(exc, CheckFault):
            text = exc.lines[0] if exc.lines else "cannot measure"
            path = exc.path or ".factory/factory.toml"
        else:
            text = str(exc) or type(exc).__name__
            path = ".factory/factory.toml"
        line = f"flags: F-RUNBOOK: cannot measure: {text}"
        return TJ.Outcome(
            failures=[line],
            findings=[TJ.finding(
                scope, "runbook",
                title="F-RUNBOOK cannot measure",
                observed=line,
                repro=line,
                path=path,
                clause="F-RUNBOOK:unmeasured",
                category="spec" if _configuration_cause(exc) else "integration",
                owner="architect" if _configuration_cause(exc) else "devops",
            )],
        )
    failures = []
    if findings:
        first = "; ".join(str(one.get("location", {}).get("path", "?"))
                          for one in findings[:3])
        failures.append(f"flags: F-RUNBOOK: {len(findings)} finding(s): {first}")
    return TJ.Outcome(failures=failures, findings=findings)


def _root_of(scope):
    from ..state.store import root_of

    return root_of(scope.root)


CHECK = TJ.Check(
    "flags",
    due=_due,
    commands=lambda scope: [],
    judge=lambda scope, ran: _judged(scope, ran, "flags"),
)

RUNBOOK = TJ.Check(
    "runbook",
    due=_due,
    commands=lambda scope: [],
    judge=lambda scope, ran: _judged(scope, ran, "runbook"),
)


# --------------------------------------------------------------------------
# The readers (3.5)


def last(project, gate: str = "", *, repo: str = "") -> dict | None:
    """``MEM``'s entry for the gate, else the newest — the newest by the
    order the entries were written, a re-measured entry at the end
    (WR-flags-jobs-10); ``None`` with none. With ``repo`` (FJ-7) the
    member's own entries are read: the entry named
    ``VH.unit_subject(gate, repo)``, else the newest whose subject ends with
    the member. At a hub with no member: ``SCK.FlagsUnmeasured``.
    ``StoreCorrupt`` for a file that is not ``{schema: 1, checks: {…}}``.
    The entry is the promised ``{gate, subject, sha, at, passed, flags}``
    and no key of the file's own."""
    from ..hub import unit_subject
    from ..state.store import StoreCorrupt, read_record

    _hub_requires_repo(project, repo)
    path = mem_path(project)
    if not path.is_file():
        return None
    record = read_record(path)
    if not isinstance(record, dict) or record.get("schema") != 1 \
            or not isinstance(record.get("checks"), dict):
        raise StoreCorrupt("corrupt", f"{MEM_NAME} is not a flags-checks record")
    entries = [dict(one) for one in record["checks"].values()]
    if not entries:
        return None
    if repo:
        named = [one for one in entries
                 if one.get("subject") == unit_subject(gate, repo)]
        if not named:
            named = [one for one in entries
                     if str(one.get("subject", "")).endswith(f".{repo}")]
        entries = named
        if not entries:
            return None
    if gate:
        for one in reversed(entries):
            if one.get("gate") == gate:
                return one
    return entries[-1]


def story_released(project, story: str) -> bool:
    """D6: a cycle directory holds the story's closure with
    ``delivery.merged_sha``, and that cycle's record holds ``closed`` and a
    ``version`` that is not empty (a dropped cycle closes with none, D39).
    Every cycle directory is walked, closed ones included."""
    from ..state.cycles import cycles_dir, cycle_read
    from ..state.store import root_of

    root = root_of(project)
    directory = cycles_dir(root)
    if not directory.is_dir():
        return False
    for cycle_path in sorted(directory.iterdir()):
        if not (cycle_path / "cycle.json").is_file() and not (cycle_path).is_dir():
            continue
        closure = closure_read_quiet(project, cycle_path.name, "story", story)
        if closure is None:
            continue
        if not (closure.get("delivery") or {}).get("merged_sha"):
            continue
        record = cycle_read(root, cycle_path.name)
        if record is None:
            continue
        if bool(record.get("closed")) and bool(str(record.get("version", "") or "")):
            return True
    return False


def closure_read_quiet(project, cycle: str, workflow: str, subject: str):
    """One :func:`closure_read` that answers ``None`` only for a dropped
    cycle's closure, which need not parse (D39); every other corruption
    raises, so it reaches F-REMOVE's handler and ``removal``'s promised
    ``FlagsUnmeasured`` (WR-flags-jobs-8)."""
    from ..state.cycles import closure_read, cycle_dropped
    from ..state.store import StoreCorrupt

    if not cycle_dropped(project, cycle):
        return closure_read(project, cycle, workflow, subject)
    try:
        return closure_read(project, cycle, workflow, subject)
    except StoreCorrupt:
        return None


def on(project, key: str, *, entries=None, repo: str = "") -> tuple[bool, bool]:
    """D7 as a reader: whether the flag ``key`` is on, and whether the
    answer is measured. Reads the definition entries when ``entries`` is
    not given — the member's own at a hub (FJ-7). At a hub with no member:
    ``SCK.FlagsUnmeasured``. Raises the promised classes: ``StoreCorrupt``,
    ``ArtifactError``, ``SCK.FlagsUnmeasured`` — a fault of the
    configuration or the tree is a :class:`SCK.FlagsUnmeasured` at this
    boundary, never the raw ``ConfigError`` (WR-flags-jobs-10)."""
    from ..state.store import StoreCorrupt, root_of
    from . import story_checks as SCK

    _hub_requires_repo(project, repo)
    root = root_of(project)
    try:
        record = SCK.records(root).get(key)
    except StoreCorrupt:
        raise
    except Exception as exc:
        raise SCK.FlagsUnmeasured(
            f"the record of {key} cannot be read: {exc}") from exc
    if record is None:
        return False, True
    story = _enable_story(root, key)
    if story is None:
        return False, False
    value = None
    if entries is not None:
        for entry in reversed(list(entries)):
            if getattr(entry, "value", ""):  # "" is no captured value
                value = entry.value
                break
    else:
        from ..config import load
        from ..state import worktrees

        try:
            tree = worktrees.integration_path(root, repo=repo)
        except OSError:
            tree = root  # only its own documented class, never any fault
        except worktrees.WorktreeError as exc:
            raise SCK.FlagsUnmeasured(
                f"the entries of {key} cannot be read: {exc}") from exc
        try:
            parsed = SCK.entries(tree, load(root / ".factory" / "factory.toml"),
                                 repo)
        except _reader_classes() as exc:
            raise SCK.FlagsUnmeasured(
                f"the entries of {key} cannot be read: {exc}") from exc
        for entry in reversed(parsed.by_key.get(key, [])):
            if entry.value:  # "" is an unmatched group, no captured value
                value = entry.value
                break
    if value is None:
        return True, False
    default = record.get("default")
    if default is None:
        return True, True
    return not _same_value(value, str(default)), True


def _reader_classes() -> tuple:
    """The classes :func:`on` translates at its boundary (3.5)."""
    from ..config import ConfigError
    from ..state.store import StoreCorrupt

    return (ConfigError, OSError, StoreCorrupt)


def removal(project, config, tree, *, today: str = "", repo: str = "") -> list[dict]:
    """One row per live, temporary, non-permanent flag: ``key``, ``rel``,
    ``state``, ``met``, ``on``, ``measured``. At a hub (``repo``, FJ-7) the
    member's records and definitions are read; with no member there,
    ``SCK.FlagsUnmeasured``. Raises the promised classes (``StoreCorrupt``,
    ``ArtifactError``, ``SCK.FlagsUnmeasured``): a fault of the removal's
    inputs leaves as a :class:`SCK.FlagsUnmeasured`, never as this module's
    own ``CheckFault`` (WR-flags-jobs-10)."""

    class _Scope:
        pass

    _hub_requires_repo(project, repo)
    scope = _Scope()
    scope.root = project
    scope.tree = tree
    scope.config = config
    scope.gate = "sweep"
    scope.head = ""
    scope.base = ""
    scope.repo = repo
    try:
        return _removal_rows(scope, today=today)
    except CheckFault as exc:
        from . import story_checks as SCK

        raise SCK.FlagsUnmeasured("; ".join(exc.lines)) from exc


# --------------------------------------------------------------------------
# The job record (3.6; D31-9, parts 4 and 5)


def product_record(root, config, subject: str, tree) -> dict:
    """The ``flags`` key of a started product's job record (FJ-3):
    ``{"flags": {"on": [keys], "on_n": n}}`` — the keys the override
    variable ``SCK.product_env`` sets true, sorted, 8 names cut at 100
    characters, ``on_n`` their total. ``{}`` when ``config`` is ``None`` or
    flags are not on; never raises."""
    try:
        import json

        from . import settings as ST
        from . import story_checks as SCK

        if config is None:
            return {}
        data = _flags_data(config)
        if ST.state(data) != "on":
            return {}
        env, _line = SCK.product_env(root, config, subject, tree)
        on_keys: list[str] = []
        for _name, raw in (env or {}).items():
            try:
                values = json.loads(raw)
            except (ValueError, TypeError):
                continue
            if not isinstance(values, dict):
                continue
            on_keys.extend(str(one) for one, flag in values.items() if flag is True)
        on_keys = sorted(set(on_keys))
        if not on_keys:
            return {"flags": {"on": [], "on_n": 0}}
        return {"flags": {"on": [one[:100] for one in on_keys[:8]],
                          "on_n": len(on_keys)}}
    except Exception:
        return {}
