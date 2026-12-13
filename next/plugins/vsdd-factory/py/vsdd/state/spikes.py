"""The spike ledger (commands/spike-{open,record,close}.md; artifact
spike-ledger-entry.md; plans widen/wave-1/registers-spikes.md and
widen/wave-3/spike-walled.md).

One ledger per project in two places, ``.factory/spikes/SP-<NNN>.md`` and,
for a walled spike, ``.factory/holdout/evaluations/_spikes/SP-<NNN>.md``,
outside every spike worktree: a ledger that lived in a throwaway worktree
could not stop a question being asked twice. The three operations —
:func:`spike_open`, :func:`spike_record`, :func:`spike_close` — read, decide
and write inside one ``flush.lock`` hold each (:sect:`5.2` of the plan); git
and the two named-spike files run outside it. Each command makes one write,
so a kill leaves the next call a state the transition table takes from the
row above.

On the hook path: the top-level imports are the standard library, ``.store``
and ``..frontmatter`` only; configuration, policy, git and the schema registry
are imported inside functions.

Names of the artifact row (sixteen frontmatter keys) come from
``py/vsdd/policy/artifacts.toml``; the size cap is enforced through
:func:`vsdd.state.artifacts.check_text`, never duplicated here.
"""

from __future__ import annotations

import hashlib
import os
import re
import unicodedata
from pathlib import Path

from ..frontmatter import FrontmatterError, split as split_frontmatter
from .store import (
    StoreCorrupt,
    StoreRefused,
    locked,
    now as now_stamp,
    parse_time,
    root_of,
    write_via_tmp,
)

__all__ = ["spike_entry"]

#: The one grammar of a ledger identifier (decision D3 of the plan). Minted
#: ``SP-<n:03d>``; a fourth digit grows past 999; never full. This is the
#: pattern the registry row's ``id`` cell carries (promise P4).
ID_RE = re.compile(r"^SP-(\d{3,})$")

#: The one grammar of a named spike's name (decision D12; fact 4: a branch
#: ``spike/<name>`` must pass ``git check-ref-format --branch``). Shared with
#: ``cycles``, whose ``open-spike name=<n>`` request file carries a name.
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,47}$")

#: ``--ref``: the prelude's ``safe`` grammar (decision D9). ``integration`` and
#: the absent option mean ``[branches].integration``.
REF_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,199}$")

_LEDGER = ".factory/spikes"

#: The second place of the ledger (decision D1 of widen/wave-3/spike-walled):
#: a walled spike's entry, inside the holdout wall — a name no cycle can
#: have, so no evaluation directory of ``holdout/evaluations`` collides with
#: it. One identifier sequence spans both places.
WALLED_DIR = ".factory/holdout/evaluations/_spikes"
_KIND = "spike-ledger-entry"
_MAX_FRONTMATTER_LINE = 200
_QUESTION_CUT = 160
_PER_DAY_SECONDS = 24 * 60 * 60
_PARENT_HOPS = 4
#: How many session lines the file keeps (decision D1: the last ten).
_SESSIONS_KEPT = 10

def worktree_rel(name: str) -> str:
    """The project-relative worktree directory of the named spike, built once
    from ``project``'s own worktree classification. ``project`` owns the one
    ``.worktrees`` spelling (finding WR-registers-spikes-10); a name that
    classifies to nothing is refused, so no second literal is kept here."""
    from .. import project as project_module

    classified = project_module.classify_worktree(f"spike-{name}")
    if classified is None:
        raise SpikeRefused("bad_name", f"{name!r} is not a spike name")
    return classified.path.as_posix()


#: Verdicts a cached return may carry (decision D6). ``inconclusive`` and
#: ``refused`` are never returned: an inconclusive experiment taught nothing a
#: second one would not redo, and a refused spike never ran.
ANSWERED_VERDICTS = ("confirmed", "refuted", "answered")

_SESSION_FIELDS = ("at", "run", "agent", "increment")

#: The codes of ``runs.run_require`` that map onto the closed refusal list
#: for every entrance that names a run. ``unsafe_id`` maps onto
#: ``run_unknown`` (it is outside the closed list; the message names the
#: run-id grammar, as 5.1 does for a ledger id), the others pass through
#: (finding WR-registers-spikes-C1-1).
_RUN_CODES = ("run_unknown", "run_ended")
_RUN_ID_GRAMMAR = "a run id looks like r-20261126-0930-ab"


def _run_code(exc: StoreRefused) -> SpikeRefused | None:
    """``runs``' refusal of an entrance's run id, mapped onto the closed list;
    ``None`` for a code that is not ours to map. The caller raises it chained
    to ``exc``."""
    if exc.code == "unsafe_id":
        return SpikeRefused("run_unknown", f"{exc}; {_RUN_ID_GRAMMAR}")
    if exc.code in _RUN_CODES:
        return SpikeRefused(exc.code, str(exc))
    return None


class SpikeRefused(StoreRefused):
    """A spike refusal; ``code`` is one of the closed reason list in the
    plan's section 3.1. The command layer turns it into the exit-1 reply."""


# --------------------------------------------------------------- entries ----

_ENTRY_STRINGS = (
    "id",
    "name",
    "asker",
    "asker_type",
    "agent",
    "run",
    "ref",
    "opened",
    "verdict",
    "method",
    "answer",
    "follow_up",
    "recorded",
    "worktree",
    "branch",
    "question_hash",
)


def _blank_entry(path) -> dict:
    entry = {key: "" for key in _ENTRY_STRINGS}
    entry.update(
        {
            # ``question`` comes from the body on reading, never from the cut
            # frontmatter line; an empty one is a real empty string.
            "question": "",
            "minutes": 0,
            "read_deny": [],
            "evidence": [],
            "artifacts": [],
            "confidence": 0,
            "sessions": [],
            "path": str(path),
        }
    )
    return entry


def ledger_dir(project) -> Path:
    return root_of(project) / _LEDGER


def _walled_dir(project) -> Path:
    return root_of(project) / WALLED_DIR


def _entry_rel(ledger_id: str, walled: bool = False) -> str:
    """The project-relative path of one entry — what the reply carries and
    what ``check_text`` judges (an absolute path matches no kind). The place
    holding the entry decides: the ledger's own, or, for a walled entry, the
    second place inside the holdout wall."""
    return f"{WALLED_DIR if walled else _LEDGER}/{ledger_id}.md"


def _scan_place(directory: Path, rel_dir: str) -> list[tuple[str, dict]]:
    """Every ledger file of one place, unordered; a file that does not parse
    or carries no ``id`` raises :class:`StoreCorrupt` naming the path. A place
    that exists but is no directory is the ledger's reading failing, never an
    empty ledger, and so is a listing that cannot be read — a place at mode
    000, say, which ``glob`` would answer with nothing (finding
    WR-spike-walled-4)."""
    if directory.exists() and not directory.is_dir():
        raise StoreCorrupt("corrupt", f"{directory}: is not a directory")
    if not directory.is_dir():
        return []
    try:
        names = sorted(entry.name for entry in os.scandir(directory))
    except OSError as exc:
        raise StoreCorrupt("corrupt", f"{directory}: cannot be listed: {exc}") from exc
    found: list[tuple[str, dict]] = []
    for name in names:
        if not name.endswith(".md") or not ID_RE.fullmatch(name[:-3]):
            continue
        path = directory / name
        try:
            # newline='' keeps the file's carriage returns exact, so a text
            # section's round trip is the file's, not read_text's translation
            # (finding WR-registers-spikes-C1-2, part 4).
            with open(path, encoding="utf-8", newline="") as handle:
                text = handle.read()
        except OSError as exc:
            raise StoreCorrupt("corrupt", f"{path}: cannot be read: {exc}") from exc
        found.append((name[:-3], parse_entry(text, f"{rel_dir}/{name[:-3]}.md")))
    return found


def _walled_place(project, unreadable: list[str] | None) -> list[tuple[str, dict]]:
    """The walled place's entries, asked without raising for the caller that
    judges (ORCH-1383): when ``unreadable`` is a list, the ask of a place
    whose parent cannot be entered refuses with an ``OSError`` under 3.11 to
    3.13 where 3.14 answers False, so the ask is put the way
    :func:`vsdd.state.artifacts.tree_rels` puts its own — the ``OSError`` is
    heard, the place is recorded once in ``unreadable`` (the folder named
    alone, project-relative, the interpreter's text and the absolute path
    carried in no answer) and the place answers as empty. A place that is
    absent answers an empty one, no fault. Without the list the reader
    answers as the base does (the round-2 finding co-final-product-275-C1-1,
    WR-spike-walled-4: nothing is silently an empty ledger): a place that
    stands and cannot be listed raises :class:`StoreCorrupt` naming it, and
    a place that stands and is no directory, or whose entries cannot all be
    read, raises as before — the answer the base gives wherever its own ask
    does not refuse, read under 3.11 to 3.13 as the 3.14 answer of an
    absent place when the ask itself refuses."""
    directory = _walled_dir(project)
    try:
        standing = directory.is_dir()
    except OSError:
        standing = None  # the ask itself refuses: judged by the stat below
    if standing is False:
        try:
            directory.stat()
        except (FileNotFoundError, NotADirectoryError):
            return []  # absent between the asks: an empty place, no fault
        except OSError:
            standing = None  # the place cannot be asked about: recorded below
        else:
            raise StoreCorrupt("corrupt", f"{directory}: is not a directory")
    if standing is None:
        # the ask itself refuses: the 3.14 answer of the base, an absent
        # place, recorded where a caller judges
        if unreadable is not None and WALLED_DIR not in unreadable:
            unreadable.append(WALLED_DIR)
        return []
    try:
        names = sorted(entry.name for entry in os.scandir(directory))
    except OSError as exc:
        if unreadable is None:
            # no caller judges the reading: the ledger's reading failing is
            # the answer, the raise the base's _scan_place gives a standing
            # place whose listing cannot be read
            raise StoreCorrupt(
                "corrupt", f"{directory}: cannot be listed: {exc}") from exc
        # the place stands and cannot be listed: recorded once, answers empty
        if WALLED_DIR not in unreadable:
            unreadable.append(WALLED_DIR)
        return []
    found: list[tuple[str, dict]] = []
    for name in names:
        if not name.endswith(".md") or not ID_RE.fullmatch(name[:-3]):
            continue
        path = directory / name
        try:
            # newline='' keeps the file's carriage returns exact, so a text
            # section's round trip is the file's, not read_text's translation
            # (finding WR-registers-spikes-C1-2, part 4) — the same reading
            # :func:`_scan_place` gives the public place.
            with open(path, encoding="utf-8", newline="") as handle:
                text = handle.read()
        except OSError as exc:
            raise StoreCorrupt("corrupt", f"{path}: cannot be read: {exc}") from exc
        found.append((name[:-3], parse_entry(text, f"{WALLED_DIR}/{name[:-3]}.md")))
    return found


def _entries(project, unreadable: list[str] | None = None) -> list[dict]:
    """The full entries of both places by identifier — the one reader the
    commands share; the public readers seal what it returns. One identifier
    in both places is the ledger's reading failing. The walled place is
    asked without raising (ORCH-1383): a place the walk cannot enter —
    where 3.11 to 3.13 raise out of the ask and 3.14 answers False — is
    recorded once in ``unreadable``, named alone, and answers as empty, the
    walk :func:`vsdd.state.artifacts.tree_rels` gives."""
    found = _scan_place(ledger_dir(project), _LEDGER)
    found += _walled_place(project, unreadable)
    seen: dict[str, dict] = {}
    for identifier, entry in found:
        if identifier in seen:
            raise StoreCorrupt(
                "corrupt",
                f"{seen[identifier]['path']}: the identifier is in the ledger "
                f"twice, also at {entry['path']}",
            )
        seen[identifier] = entry
    ordered = sorted(seen.items(), key=lambda pair: (_id_number(pair[0]), pair[0]))
    return [entry for _, entry in ordered]


def entry_walled(entry: dict) -> bool:
    """Whether the entry sits at the walled place: its ``path`` lies directly
    in :data:`WALLED_DIR` (decision D1)."""
    path = str(entry.get("path", ""))
    return Path(path).parent.as_posix() == WALLED_DIR


def sealed(entry: dict) -> dict:
    """The outside view of a walled entry (decision D3): a copy with the same
    24 keys whose seven text fields are blanked — question, answer, method,
    follow-up, evidence, artifacts, confidence. Everything else a reader
    outside the spike commands may know: the id, the name, the worktree and
    the fields of section 3's changed promises."""
    copy = dict(entry)
    for key in ("question", "answer", "method", "follow_up"):
        copy[key] = ""
    copy["evidence"] = []
    copy["artifacts"] = []
    copy["confidence"] = 0
    return copy


def holdout_readers(config, asker_type: str) -> tuple[bool, bool]:
    """``(any, every)``: whether any, and whether every, type of the
    ``+``-joined string may read ``holdout`` (decision D2 with D5's every). An
    empty segment is ``main``; a type reads by :func:`_asker_deny` of its row;
    a row with no ``read_deny`` list — a named table of ``walls.toml`` that is
    no caller's row — reads nothing. ``PolicyInvalid`` of the tables passes."""
    from ..hooks.policy import tables

    reads: list[bool] = []
    for segment in str(asker_type or "").split("+"):
        one = segment or "main"
        if tables().row(one).get("read_deny") is None:
            reads.append(False)
            continue
        reads.append("holdout" not in _asker_deny(config, one))
    any_reads = any(reads)
    return any_reads, (all(reads) if reads else False)


def walled_worktrees(project) -> tuple[tuple[Path, str, frozenset[str]], ...]:
    """The worktree roots the walled entries record (decision D7): for each
    walled entry with a ``worktree``, by identifier, the resolved path, the
    identifier and the entry's agent ids — its ``agent`` and every ``sessions``
    agent. A story or integration worktree is never walled and is left out.

    The cost of decision D9 keeps its order: with no walled place this reads
    one directory listing and parses nothing — no public entry is read on the
    bound's every call, and a corrupt public entry is no fault of the walled
    ledger — and the public place lends its names to the duplicate-id check,
    its entries' bodies unread."""
    from ..project import containing_worktree

    root = root_of(project)
    walled_dir = _walled_dir(project)
    if not walled_dir.is_dir():
        if walled_dir.exists():
            raise StoreCorrupt("corrupt", f"{walled_dir}: is not a directory")
        return ()
    found = _scan_place(walled_dir, WALLED_DIR)
    public = _public_names(project)
    roots: list[tuple[Path, str, frozenset[str]]] = []
    for identifier, entry in found:
        if identifier in public:
            raise StoreCorrupt(
                "corrupt",
                f"{entry['path']}: the identifier is in the ledger twice, "
                f"also at {_LEDGER}/{identifier}.md",
            )
        stored = entry["worktree"]
        if not isinstance(stored, str) or not stored:
            continue
        resolved = Path(os.path.realpath(str(_absolute(project, stored))))
        worktree = containing_worktree(resolved, root)
        if worktree is not None and worktree.kind in ("story", "integration"):
            continue
        agents = {
            line.get("agent", "")
            for line in [entry, *entry["sessions"]]
            if isinstance(line, dict) and line.get("agent", "")
        }
        roots.append((resolved, identifier, frozenset(agents)))
    return tuple(roots)


def _public_names(project) -> set[str]:
    """The ledger identifiers of the public place, names only (decision D9's
    cost): the duplicate-id check of :func:`walled_worktrees` reads no public
    entry's body."""
    directory = ledger_dir(project)
    if not directory.is_dir():
        return set()
    try:
        names = [entry.name for entry in os.scandir(directory)]
    except OSError as exc:
        raise StoreCorrupt("corrupt", f"{directory}: cannot be listed: {exc}") from exc
    return {
        name[:-3]
        for name in names
        if name.endswith(".md") and ID_RE.fullmatch(name[:-3])
    }


def spikes_list(project, *, open_only: bool = False, named_only: bool = False,
                unreadable: list[str] | None = None) -> list[dict]:
    """Every ledger entry by identifier, both places (decision D1); a walled
    entry sealed (decision D3). ``[]`` when there is no ledger yet.

    A file that does not parse, or that carries no ``id``, raises
    :class:`StoreCorrupt` naming the path — nothing is silently dropped. Files
    whose stem is no ledger identifier are not ledger entries and are skipped.
    A walled place whose listing cannot be read is no raise only for the
    caller that judges: when ``unreadable`` is a list, it is recorded there
    once, the folder named alone (ORCH-1383); without the list the place
    raises :class:`StoreCorrupt`, as the base reads it.
    """
    entries = [
        sealed(entry) if entry_walled(entry) else entry
        for entry in _entries(project, unreadable)
    ]
    if open_only:
        entries = [entry for entry in entries if not entry["verdict"]]
    if named_only:
        entries = [entry for entry in entries if entry["name"]]
    return entries


def _id_number(identifier: str) -> int:
    match = ID_RE.fullmatch(identifier)
    return int(match.group(1)) if match else 0


def named_entry(project, name: str) -> dict | None:
    """The newest entry of that name, or ``None``; its ``verdict`` and
    ``recorded`` are ``""`` until ``spike close`` sets both."""
    if not isinstance(name, str) or not name:
        return None
    matches = [e for e in spikes_list(project) if e["name"] == name]
    return matches[-1] if matches else None


def spike_entry(project, agent_id: str, worktree):
    """The entry a spike runner must finish (the state-API hook path).

    The newest entry whose ``agent`` is the non-empty ``agent_id``, recorded
    or not; else the newest open one whose ``worktree`` is the given
    ``worktree``, both resolved; else ``None``. Never writes; raises only
    :class:`StoreCorrupt`, naming the path.
    """
    entries = spikes_list(project)
    if agent_id:
        mine = [e for e in entries if e["agent"] == agent_id]
        if mine:
            return mine[-1]
    if worktree:
        wanted = _resolved(worktree)
        for entry in reversed(entries):
            if entry["verdict"]:
                continue
            if entry["worktree"] and _resolved(_absolute(project, entry["worktree"])) == wanted:
                return entry
    return None


def _resolved(path) -> str:
    return os.path.realpath(str(path))


def _absolute(project, stored: str) -> Path:
    path = Path(stored)
    if not path.is_absolute():
        path = root_of(project) / path
    return path


def finding_of(entry: dict) -> dict:
    """The ``spike-finding`` of a recorded entry; else ``not_recorded``. A
    sealed walled entry carries no finding outside the spike commands:
    ``walled``."""
    if not entry.get("verdict"):
        raise SpikeRefused("not_recorded", f"spike {entry.get('id', '')} has no finding yet")
    if entry_walled(entry) and not entry.get("question"):
        raise SpikeRefused(
            "walled",
            f"spike {entry.get('id', '')} is walled; its finding is returned "
            "only through vsdd spike open",
        )
    finding = {
        "ledger_id": entry["id"],
        "question": entry["question"],
        "verdict": entry["verdict"],
        "answer": entry["answer"],
        "method": entry["method"],
        "evidence": list(entry["evidence"]),
        "confidence": entry["confidence"],
        "cached": False,
        "artifacts": list(entry["artifacts"]),
        "follow_up": entry["follow_up"],
    }
    return finding


# ------------------------------------------------------------- pure bits ----

def normalise(question: str) -> str:
    """Decision D5: NFKC, casefold, whitespace runs to one space, stripped."""
    text = unicodedata.normalize("NFKC", str(question)).casefold()
    return re.sub(r"\s+", " ", text).strip()


def question_hash(question: str) -> str:
    """SHA-256 of the normalised question, in hex."""
    return hashlib.sha256(normalise(question).encode("utf-8")).hexdigest()


def unit_of(asker: str) -> str:
    """A step key's first two segments (workflow/subject), else the word."""
    parts = str(asker).split("/")
    if len(parts) >= 2:
        return "/".join(parts[:2])
    return str(asker)


def covers(entry_deny, asker_deny) -> bool:
    """Decision D6, one direction only: every class the asker's rows deny is
    in the entry's ``read_deny``. An asker's ``read_allow`` is not carried —
    the stricter result."""
    return set(asker_deny or ()) <= set(entry_deny or ())


def limit_reason(entrance: str, limits, counts) -> str:
    """The first limit the counts have reached, or ``""`` (decision D7).

    ``counts`` maps ``per_run``/``per_day``/``max_open`` to the count to
    compare. A count at least the limit refuses (decision D34: 0 means none,
    so it refuses at 0 too). ``per_run`` binds the step and dispatch
    entrances only; the run entrance — a person's spike — is never counted.
    """
    per_run, per_day, max_open = limits
    if entrance in ("step", "dispatch"):
        if per_run is not None and counts.get("per_run", 0) >= per_run:
            return "per_run"
    if per_day is not None and counts.get("per_day", 0) >= per_day:
        return "per_day"
    if max_open is not None and counts.get("max_open", 0) >= max_open:
        return "max_open"
    return ""


def spike_branch(config, name: str) -> str:
    """The branch of the named spike: ``[branches].spike`` with the name in it."""
    return str(config.get("branches", "spike")).replace("{name}", name)


# ---------------------------------------------------------------- render ----
#
# The one body grammar (decision D1). Writing and reading are exact inverses:
# every line of a text section is kept, blank ones included; a line that
# begins with a run of backslashes and then ``#`` is written with one ``\``
# prefixed and reading removes exactly one, so a text line cannot forge a
# heading; list items fold their newlines to spaces; an empty run in a
# session line is written ``-``.

_ORDER = (
    "id",
    "question",
    "asker",
    "run",
    "ref",
    "opened",
    "minutes",
    "verdict",
    "method",
    "agent",
    "asker_type",
    "read_deny",
    "question_hash",
    "worktree",
    "branch",
    "name",
)


#: Every character that would break the one-line-per-value grammar: the C0
#: controls, DEL, the C1 controls (U+0085 among them — ``str.splitlines``
#: splits on it) and the Unicode line separators U+2028 and U+2029 (finding
#: WR-registers-spikes-C1-2, part 3).
_CONTROLS = re.compile("[\x00-\x1f\x7f-\u009f\u2028\u2029]")


def _fold_controls(text: str) -> str:
    return _CONTROLS.sub(" ", str(text))


def _quote(value: str) -> str:
    text = _fold_controls(value).replace("\\", "\\\\").replace('"', '\\"')
    return '"' + text + '"'


def _front_value(label: str, value: str) -> str:
    """The frontmatter form of one text value: cut so the rendered line stays
    inside the frontmatter line bound with the escape inflation accounted for
    (decision D1)."""
    folded = _fold_controls(value)
    cut = min(len(folded), _QUESTION_CUT)
    while cut > 0:
        line = f"{label}: {_quote(folded[:cut])}"
        if len(line) <= _MAX_FRONTMATTER_LINE:
            return folded[:cut]
        cut = max(1, cut - max(1, (len(line) - _MAX_FRONTMATTER_LINE) // 2))
    return ""


_ESCAPE_RE = re.compile(r"\\*#")
_UNESCAPE_RE = re.compile(r"\\+#")


def _escape_body_line(line: str) -> str:
    """A text line that begins with a run of backslashes and then ``#`` is
    written with one backslash prefixed; reading removes exactly one."""
    if _ESCAPE_RE.match(line):
        return "\\" + line
    return line


def _fold_item(item: str) -> str:
    """A list item holds no newline: runs of them are folded to one space."""
    return re.sub(r"\r\n?|\n", " ", str(item))


def _body_text(value: str) -> list[str]:
    """The body lines of one text value, every line kept."""
    return [_escape_body_line(line) for line in str(value or "").split("\n")]


def render_entry(entry: dict) -> str:
    """Decision D1: the frontmatter's sixteen keys — strings double-quoted,
    control characters as spaces, ``read_deny`` a flow list, ``question`` and
    ``method`` cut to one line, the whole text in the body — then the body's
    sections, empty ones left out. A walled entry's frontmatter has no
    ``question`` and no ``method`` line (decision D4): the body carries the
    text, and the index cache copies the frontmatter where any caller may
    read it."""
    walled = entry_walled(entry)
    lines = ["---"]
    for key in _ORDER:
        value = entry.get(key, "")
        if key in ("question", "method"):
            if walled:
                continue
            value = _front_value(key, entry.get(key, ""))
            if value:
                lines.append(f"{key}: {_quote(value)}")
            continue
        if key == "read_deny":
            if value:
                rendered = ", ".join(_quote(item) for item in value)
                lines.append(f"read_deny: [{rendered}]")
            continue
        if isinstance(value, int) and not isinstance(value, bool):
            if value:
                lines.append(f"{key}: {int(value)}")
            continue
        if value:
            # Only question and method are cut (decision D1): their whole text
            # is in the body. Every other string is written whole, and
            # ``_check_text`` refuses one whose line would pass the bound —
            # nothing is cut silently (finding WR-registers-spikes-C1-2).
            lines.append(f"{key}: {_quote(_fold_controls(str(value)))}")
    lines.append("---")

    body: list[str] = []
    for heading, key in (
        ("Question", "question"),
        ("Answer", "answer"),
        ("Method", "method"),
        ("Follow-up", "follow_up"),
    ):
        text = _body_text(entry.get(key, ""))
        if entry.get(key, ""):
            body += [f"## {heading}", *text]
    for heading, key in (("Evidence", "evidence"), ("Artifacts", "artifacts")):
        if entry.get(key):
            body.append(f"## {heading}")
            body += [f"- {_fold_item(item)}" for item in entry[key]]
    if entry.get("recorded") or entry.get("confidence"):
        body.append("## Record")
        if entry.get("recorded"):
            body.append(f"recorded: {entry['recorded']}")
        if entry.get("confidence"):
            body.append(f"confidence: {entry['confidence']}")
    sessions = [s for s in (entry.get("sessions") or [])][-_SESSIONS_KEPT:]
    if sessions:
        body.append("## Sessions")
        for session in sessions:
            line = "- {at} {run} {agent}"
            if session.get("increment"):
                # An increment's line carries the mark: one fixed word
                # after the agent (ORCH-87).
                line += " increment"
            body.append(
                # An empty run is written '-', so the line always has three
                # fields (decision D1).
                line.format(
                    at=session.get("at", ""),
                    run=session.get("run", "") or "-",
                    agent=session.get("agent", ""),
                )
            )
    return "\n".join(lines + body) + "\n"


def parse_entry(text: str, path) -> dict:
    """One ledger entry from its file text; :class:`StoreCorrupt` naming the
    path when the frontmatter does not parse or the entry carries no ``id``."""
    path = Path(path)
    try:
        frontmatter, body = split_frontmatter(text)
    except FrontmatterError as exc:
        raise StoreCorrupt("corrupt", f"{path}: does not parse: {exc}") from exc
    if not isinstance(frontmatter, dict) or not frontmatter.get("id"):
        raise StoreCorrupt("corrupt", f"{path}: a spike ledger entry carries no id")
    entry = _blank_entry(path)
    for key in _ENTRY_STRINGS:
        if key in ("method",):
            continue
        value = frontmatter.get(key)
        if isinstance(value, str):
            entry[key] = value
    deny = frontmatter.get("read_deny")
    if isinstance(deny, list):
        entry["read_deny"] = [str(item) for item in deny]
    entry["minutes"] = _as_int(frontmatter.get("minutes"), path, "minutes")
    _parse_body(body, entry, path)
    return entry


def _as_int(value, path, field: str) -> int:
    if value is None or value == "":
        return 0
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise StoreCorrupt("corrupt", f"{path}: {field} is not a number: {value!r}") from exc


def _parse_body(body: str, entry: dict, path) -> None:
    section = ""
    texts: dict[str, list[str]] = {}
    lists: dict[str, list[str]] = {}
    lines = body.split("\n")
    if lines and lines[-1] == "":
        # The file's own final newline, not a lost character.
        lines.pop()
    for line in lines:
        if line.startswith("## ") and not line.startswith("\\"):
            # The heading is a column-zero ``## `` that no text line can
            # forge: an escaped text line starts with the backslash, and an
            # indented one is not a heading.
            section = line[3:].strip()
            continue
        if not line:
            # Every line is kept, blank ones included.
            if section in ("Question", "Answer", "Method", "Follow-up"):
                texts.setdefault(section, []).append("")
            continue
        if section in ("Evidence", "Artifacts"):
            if line.startswith("- "):
                lists.setdefault(section, []).append(line[2:])
            continue
        if section == "Sessions":
            if line.startswith("- "):
                # One grammar serves writing and reading: a line is marked
                # only when it splits into exactly four fields and the
                # fourth is the word `increment`; every other line is read
                # as the base read it, the agent the rest of the line
                # (ORCH-87).
                fields = line[2:].split()
                marked = len(fields) == 4 and fields[3] == "increment"
                parts = fields if marked else line[2:].split(None, 2)
                if len(parts) >= 3:
                    session = dict(zip(_SESSION_FIELDS, parts))
                    # The empty run is written '-' (decision D1).
                    session["run"] = "" if session["run"] == "-" else session["run"]
                    if marked and "increment" in session:
                        # The mark is the flag, not the word the line spells.
                        session["increment"] = True
                    entry["sessions"].append(session)
            continue
        if section == "Record":
            stripped = line.strip()
            key, _, value = stripped.partition(":")
            value = value.strip()
            if key.strip() == "recorded" and value:
                entry["recorded"] = value
            elif key.strip() == "confidence" and value:
                try:
                    entry["confidence"] = float(value)
                except ValueError as exc:
                    raise StoreCorrupt(
                        "corrupt", f"{path}: confidence is not a number: {value!r}"
                    ) from exc
            continue
        if section in ("Question", "Answer", "Method", "Follow-up"):
            if _UNESCAPE_RE.match(line):
                # Exactly one backslash comes off, the one writing added.
                line = line[1:]
            texts.setdefault(section, []).append(line)
    if texts.get("Question"):
        entry["question"] = "\n".join(texts["Question"])
    for key, heading in (("answer", "Answer"), ("method", "Method"), ("follow_up", "Follow-up")):
        if texts.get(heading):
            entry[key] = "\n".join(texts[heading])
    entry["evidence"] = lists.get("Evidence", [])
    entry["artifacts"] = lists.get("Artifacts", [])


# -------------------------------------------------------------- openings ----

#: The grammar of the product's own finding-file name (ORCH-311): the form
#: the method's step 4 teaches. A ``--json-file`` whose name matches it and
#: is not this entry's is refused, so one project's record cannot read what
#: another project's runner wrote at the one fixed path of the base.
FINDING_FILE_RE = re.compile(r"vsdd-spike-finding-.+\.json")


def finding_file_of(root, ledger_id: str) -> str:
    """The path the runner writes the finding at (ORCH-311): unique to the
    project and, the ledger id being one run's entry, to the run, under the
    temporary directory for the reason the question file has (a sandboxed
    child's temporary directory differs from the hook's). The one home: the
    open answers carry it, and the record's and close's checks read it."""
    resolved = str(root_of(root).resolve())
    digest = hashlib.sha256(resolved.encode("utf-8")).hexdigest()[:8]
    return f"/tmp/vsdd-spike-finding-{digest}-{ledger_id}.json"


def _success(state: str, entry: dict | None, ledger_id: str, finding: dict | None) -> dict:
    if entry is not None and entry_walled(entry):
        # A walled entry leaves as its sealed outside view, and no finding is
        # carried in the reply (decision D3); the cached return, whose reply
        # is built at its call site, is the one finding a walled answer gives.
        entry = sealed(entry)
        finding = None
    return {
        "state": state,
        "ledger_id": ledger_id,
        "entry": entry,
        "finding": finding,
        "reason": "",
        "error": "",
    }


def _check_name(name: str) -> None:
    if not NAME_RE.fullmatch(name or ""):
        raise SpikeRefused(
            "bad_name",
            f"{name!r} is not a spike name ([A-Za-z0-9][A-Za-z0-9_-]{{0,47}})",
        )


def _resolve_ref(root: Path, config, ref: str) -> str:
    """Decision D9: the commit ``--ref`` names, resolved. ``integration`` and
    the absent option mean ``[branches].integration``."""
    if not ref or ref == "integration":
        ref = str(config.get("branches", "integration"))
    if not REF_RE.fullmatch(ref):
        raise SpikeRefused("bad_ref", f"{ref!r} is not a valid ref")
    from . import store as store_module

    try:
        commit = store_module.git(
            root, "rev-parse", "--verify", "--quiet", "--end-of-options", f"{ref}^{{commit}}"
        ).strip()
    except StoreRefused as exc:
        raise SpikeRefused("bad_ref", f"cannot resolve {ref!r}: {exc}") from exc
    if not commit:
        raise SpikeRefused("bad_ref", f"cannot resolve {ref!r}")
    return commit


def _asker_deny(config, asker_type: str) -> list[str]:
    """The classes the asker's rows deny (decision D4: the row name; several
    joined by ``+``). The main row's relief — decision D6 of the hooks design —
    drops ``holdout`` while ``[hooks] main_session_wall`` is false."""
    from ..hooks.policy import tables

    types = [t for t in asker_type.split("+") if t] or ["main"]
    deny: list[str] = []
    for one in types:
        row = tables().row(one)
        for klass in row.get("read_deny") or []:
            if klass not in deny:
                deny.append(klass)
    if "main" in types and not config.get("hooks", "main_session_wall"):
        deny = [klass for klass in deny if klass != "holdout"]
    return deny


def _admission_types(project, marker: dict) -> list[str]:
    """The paired admission's dispatcher types, from the hook's records; the
    module's absence is ``no_asker`` until spike-bounds builds. A module that
    exists but fails to import is not mapped: its failure is no answer about
    admissions and propagates (finding WR-registers-spikes-11)."""
    try:
        from ..hooks import admissions
    except ImportError:
        import importlib.util

        # The module's absence, not the exception's text, is what maps: a
        # broken import whose message or name mentions the module must not
        # become a no_asker refusal.
        if importlib.util.find_spec("vsdd.hooks.admissions") is None:
            raise SpikeRefused(
                "no_asker", "no hook-written admission records the dispatcher of this runner"
            ) from None
        raise
    session_id = marker.get("session_id", "")
    agent_id = marker.get("agent_id", "")
    types = admissions.asker_types(project, session_id=session_id, agent_id=agent_id)
    if not types:
        raise SpikeRefused(
            "no_asker", "no hook-written admission records the dispatcher of this runner"
        )
    return list(types)


def _run_checked(project, run_id: str) -> dict:
    """``runs.run_require`` with its codes mapped onto the closed refusal
    list: every entrance that names a run goes through here."""
    from . import runs as runs_store

    try:
        return runs_store.run_require(project, run_id)
    except StoreRefused as exc:
        mapped = _run_code(exc)
        if mapped is not None:
            raise mapped from exc
        raise


def _step_asker(project, run_id: str, step: str) -> tuple[str, str, str]:
    """(question, asker, asker_type) of a step-asked spike, from the stored
    ``needs_spike`` record the hook wrote. The runner's word establishes
    nothing (topics/spikes.md, "Who asked")."""
    from . import steps as steps_store

    _run_checked(project, run_id)
    try:
        record = steps_store.step_read(project, run_id, step)
    except StoreRefused as exc:
        raise SpikeRefused("no_asker", str(exc)) from exc
    if record is None:
        raise SpikeRefused(
            "no_asker",
            f"no stored record for step {step!r} in run {run_id!r}; add "
            f"--step <workflow>/<subject>/<name>.<attempt>",
        )
    if record.get("status") != "needs_spike":
        raise SpikeRefused(
            "no_asker", f"the record of step {step!r} does not ask for a spike"
        )
    request = record.get("spike_request") or {}
    question = str(request.get("question", "") or "")
    if not normalise(question):
        raise SpikeRefused("no_asker", "the spike request carries no question")
    agent_type = str(record.get("agent_type", "") or "")
    if not agent_type:
        raise SpikeRefused("no_asker", f"the record of step {step!r} carries no agent type")
    return question, step, agent_type


def _run_asker(project, run_id: str) -> tuple[str, str, str]:
    record = _run_checked(project, run_id)
    workflow = str(record.get("workflow", "") or "")
    if workflow != "spike":
        raise SpikeRefused(
            "no_asker",
            f"run {run_id!r} is a {workflow!r} run, not a spike run; add "
            "--step <workflow>/<subject>/<name>.<attempt>",
        )
    question = str(record.get("request", "") or "")
    if not normalise(question):
        raise SpikeRefused(
            "no_asker",
            f"run {run_id!r} carries no question; add "
            "--step <workflow>/<subject>/<name>.<attempt>",
        )
    return question, "spike", "main"


def _worktree_of(root: Path, cwd: str, state_dir: Path) -> str:
    """Decision D15 with its prepared yes branch (platform probe round 8):
    the payload cwd of an isolated step agent is that step's worktree, so the
    worktree is read from the marker's cwd. ``""`` for the project root and
    the state directory — compared resolved, so a symlinked or relative
    spelling of either reads the same — and for any directory of the main
    checkout; stored relative to the root when inside it."""
    if not cwd:
        return ""
    here = Path(cwd)
    from . import store as store_module

    try:
        toplevel = store_module.git(here, "rev-parse", "--show-toplevel").strip()
    except StoreRefused as exc:
        raise SpikeRefused("git", f"cannot read the worktree of {here}: {exc}") from exc
    if not toplevel:
        raise SpikeRefused("git", f"cannot read the worktree of {here}")
    try:
        resolved = Path(toplevel).resolve()
        project_root = root.resolve()
        state = Path(state_dir).resolve()
    except OSError:
        resolved, project_root, state = Path(toplevel), root, Path(state_dir)
    if resolved == project_root or resolved == state:
        return ""
    try:
        return resolved.relative_to(project_root).as_posix()
    except ValueError:
        return resolved.as_posix()


def _over_bound(entry: dict) -> list[str]:
    """The frontmatter strings whose rendered line would pass the line bound.
    Only ``question`` and ``method`` are cut (their whole text is in the
    body), and ``read_deny`` is written whole by decision; any other string
    over the bound refuses ``entry_invalid`` naming the field (finding
    WR-registers-spikes-C1-2, part 1)."""
    over = []
    for key in _ORDER:
        if key in ("question", "method", "read_deny"):
            continue
        value = entry.get(key, "")
        if not value or (isinstance(value, int) and not isinstance(value, bool)):
            continue
        if len(f"{key}: {_quote(_fold_controls(str(value)))}") > _MAX_FRONTMATTER_LINE:
            over.append(key)
    return over


def _check_text(entry: dict, config) -> None:
    """Decision D2: the registry, through ``check_text``, is the one cap and
    the one frontmatter check; any error refuses ``entry_invalid`` so a flush
    never rejects what the tool wrote. A frontmatter string other than
    ``question`` and ``method`` whose line would pass the bound is refused
    naming the field (finding WR-registers-spikes-C1-2)."""
    over = _over_bound(entry)
    if over:
        raise SpikeRefused(
            "entry_invalid",
            "the frontmatter line of "
            + ", ".join(repr(key) for key in over)
            + f" is over {_MAX_FRONTMATTER_LINE} characters; the stored value is too long",
        )
    from .artifacts import check_text

    problems = check_text(entry["path"], render_entry(entry), config=config)
    errors = [str(problem.message) for problem in problems if problem.severity == "error"]
    if errors:
        raise SpikeRefused(
            "entry_invalid",
            "Shorten the answer, the method or the evidence in the finding file "
            "and run the same command again. " + "; ".join(errors),
        )


def _entry_bytes(entry: dict, config) -> bytes:
    """The entry's file bytes: the statements :func:`_write_entry` runs
    before its write, unchanged, shared with the minted path's render
    (T-MINT)."""
    if entry_walled(entry) and not entry.get("question"):
        # A sealed entry written back would erase the question and the answer
        # of a walled spike (decision D3): refused, the file's bytes unchanged.
        raise StoreCorrupt(
            "corrupt", f"{entry.get('path', '')}: a sealed walled entry is never written"
        )
    _check_text(entry, config)
    return render_entry(entry).encode("utf-8")


def _write_entry(root: Path, entry: dict, config) -> dict:
    path = root / entry["path"]
    try:
        write_via_tmp(path, _entry_bytes(entry, config))
    except OSError as exc:
        # a place that cannot be written — a directory at mode 555, say — is
        # the ledger's reading failing, named, not an internal error
        # (finding WR-spike-walled-4)
        raise StoreCorrupt("corrupt", f"{path}: cannot be written: {exc}") from exc
    return entry


def _next_id(project) -> str:
    """Decision D3: the highest identifier in either place plus one, under
    the lock; a gap is not filled. A place that cannot be listed is the
    ledger's reading failing — the sequence cannot be known from it, and no
    identifier is silently reused (finding WR-spike-walled-4)."""
    highest = 0
    for directory in (ledger_dir(project), _walled_dir(project)):
        if not directory.is_dir():
            continue
        try:
            names = [entry.name for entry in os.scandir(directory)]
        except OSError as exc:
            raise StoreCorrupt("corrupt", f"{directory}: cannot be listed: {exc}") from exc
        for name in names:
            if not name.endswith(".md"):
                continue
            match = ID_RE.fullmatch(name[:-3])
            if match:
                highest = max(highest, int(match.group(1)))
    return f"SP-{highest + 1:03d}"


def _top_ancestor(project, run_id: str) -> str:
    """The top of a run's parent chain, at most four hops (decision D7)."""
    from . import runs as runs_store

    current = run_id
    for _ in range(_PARENT_HOPS):
        try:
            record = runs_store.run_read(project, current)
        except StoreRefused as exc:
            mapped = _run_code(exc)
            if mapped is not None:
                raise mapped from exc
            raise
        if record is None:
            return current
        parent = str(record.get("parent", "") or "")
        if not parent:
            return current
        current = parent
    return current


def _unit_decision_id(asker: str) -> str:
    """The id of the ``blocked`` decision the asker's own unit carries
    (decision D7): the step key's second segment, the run's subject.
    ``""`` when the asker is no step key or carries no subject: a run or
    dispatch asker owns no unit decision, and with no subject
    ``decision_open`` writes the id ``blocked``, a name no asker's unit
    decision can be read under."""
    parts = str(asker).split("/")
    if len(parts) < 3 or not parts[1]:
        return ""
    return f"blocked.{parts[1]}"


def _decision_cycles(project) -> list[str]:
    """The cycles that hold decision records, by their directories: the
    cycle's own record is no part of the read — the decision's file speaks
    for its cycle, and the team mint's fetch may carry the one and not the
    other. ``_standing`` among them when it holds decisions."""
    from .cycles import cycles_dir

    directory = cycles_dir(project)
    if not directory.is_dir():
        return []
    return sorted(entry.name for entry in directory.iterdir() if entry.is_dir())


def _requested_spike_names(project, asker: str) -> list[tuple[str, str]]:
    """The settled ``open-spike`` decisions of the asker's own unit, as
    ``(name, opened)`` pairs, newest settled first (close-out finding
    WB-story-rest-2). The narrow link the records bear: the decision's own
    ``values.name``. Only the asker's own unit's record is read — the file
    ``decisions/<decision id>.json`` of every cycle, through the readers'
    door — so a sibling decision of another unit that does not parse stops
    nothing and a fresh ask opens as on the base, and a settlement this
    clone has not published yet reads open with empty values and requests
    nothing. ``[]`` when the asker owns no unit."""
    decision_id = _unit_decision_id(asker)
    if not decision_id:
        return []
    from .decisions import decision_read
    from .store import StoreRefused

    found: list[tuple[str, str, str, str]] = []
    for cycle in _decision_cycles(project):
        try:
            record = decision_read(project, f"{decision_id}@{cycle}")
        except StoreRefused:
            continue
        if record.get("choice") != "open-spike":
            continue
        name = str((record.get("values") or {}).get("name", "") or "")
        if name:
            found.append((
                str(record.get("settled", "") or ""),
                str(record.get("opened", "") or ""),
                cycle,
                name,
            ))
    # Newest settled first; a same-second tie breaks by the record's own
    # opened stamp, then by the cycle, so the order stands however fast the
    # two settlements of one unit were written.
    found.sort(key=lambda row: (row[0], row[1], row[2]), reverse=True)
    return [(name, opened) for _settled, opened, _cycle, name in found]


def _limited_question(project, asker: str, opened: str) -> str:
    """The question of the ``needs_spike`` step record that met the spike
    limit and opened the decision settled when ``opened`` was stamped
    (the ruling's one rule for the run the leg reads): among the runs whose
    record reads a ``start`` before ``opened`` and an ``ended`` that is
    neither empty nor before ``opened``, whatever their workflow, newest
    first, the first that holds a step record of the asker's unit, read
    with :func:`steps.steps_list` under ``<workflow>/<subject>`` of the
    asker's step key; in it the first final record of that kind, the one
    ``unit_outcome._row_blocked_record`` opened the decision from (the
    highest attempt of each step name, then the first by path). The window
    is the run that met the limit's own: the decision is opened inside that
    run, and the run is ended at or after its stamp, so a run that ended
    earlier — as one that never ended — is not the run that met the limit,
    and no older run stands in for it. It answers ``""`` too when more than
    one run of the window holds a record of the asker's unit — two live
    across the decision's opening are answered as on the base. The window
    takes a run only where each of its stamps — ``start`` and ``ended`` —
    is a string the store's own stamp reader takes (:func:`.store.parse_time`)
    and where both readings put the run inside: the stamps as text,
    ``raw_start < opened <= raw_ended``, and their epochs, ``start <
    opened_epoch <= ended`` (ORCH-974; the ruling of 2026-12-07 on the
    round's report). A record damaged by hand — a number, ``true`` — is no
    run of the window. Beside the window the base's own reading of the two
    stamps is taken — ``str(raw_start or "")`` and ``str(raw_ended or "")``,
    compared as text, the run taken where ``base_start and base_start <
    opened and base_ended != "" and base_ended >= opened`` — and where the
    base takes a run the window does not, and that run holds a step record
    of the asker's unit (:func:`.steps.steps_list`), the leg answers ``""``
    at once: every answer of the leg is the base's answer or ``""``, so no
    question is answered from a cache that the base opened a spike for,
    whatever stamp of a run record a hand has changed. ``""`` when
    no run of the unit qualifies: a unit whose limited run never ended is
    answered as on the base — the decision is not this asker's to answer
    yet, and no spike of it answers."""
    parts = str(asker).split("/")
    workflow, subject = parts[0], parts[1]
    from .runs import runs_list
    from .steps import steps_list

    begun: list[tuple[str, str]] = []
    opened_epoch = parse_time(opened)
    for record in runs_list(project):
        # ORCH-974, and the ruling of 2026-12-07 on the round's report (its
        # second pass): the window takes a run only where each of its
        # stamps — ``start`` and ``ended`` — is a string the store's own
        # stamp reader takes (:func:`.store.parse_time`) and where both
        # readings put it inside: the stamps as text, ``raw_start < opened
        # <= raw_ended``, and their epochs, ``start < opened_epoch <=
        # ended``. A record damaged by hand — a number, ``true`` — is no
        # run of the window. Beside the window the base's own reading of
        # the two stamps is taken — ``str(raw_start or "")`` and
        # ``str(raw_ended or "")``, compared as text — and where the base
        # takes a run the window does not, and that run holds a step
        # record of the asker's unit (:func:`.steps.steps_list`), the leg
        # answers ``""`` at once: every answer of the leg is the base's
        # answer or ``""``, so no question is answered from a cache that
        # the base opened a spike for.
        raw_start = record.get("start", "")
        raw_ended = record.get("ended", "")
        run_id = str(record.get("id", "") or "")
        if (
            isinstance(raw_start, str) and parse_time(raw_start)
            and isinstance(raw_ended, str) and parse_time(raw_ended)
        ):
            start, ended = parse_time(raw_start), parse_time(raw_ended)
            if raw_start < opened <= raw_ended and start < opened_epoch <= ended:
                begun.append((raw_start, run_id))
                continue
        base_start, base_ended = str(raw_start or ""), str(raw_ended or "")
        if (
            base_start and base_start < opened
            and base_ended != "" and base_ended >= opened
        ):
            if steps_list(project, run_id, workflow=workflow, subject=subject):
                return ""
    if not begun:
        return ""
    holding = []
    for _start, run_id in sorted(begun, reverse=True):
        found = steps_list(project, run_id, workflow=workflow, subject=subject)
        if found:
            holding.append(found)
    if len(holding) != 1:
        return ""
    records = holding[0]
    finals: dict[str, dict] = {}
    for record in records:
        name = str((record.get("step") or {}).get("name", "") or "")
        attempt = (record.get("step") or {}).get("attempt", 0)
        held = finals.get(name)
        if held is None or attempt >= (held.get("step") or {}).get("attempt", 0):
            finals[name] = record
    final = [
        record
        for record in records
        if any(record is held for held in finals.values())
    ]
    for record in final:
        if str(record.get("status", "")) == "needs_spike":
            request = record.get("spike_request") or {}
            return str(request.get("question", "") or "")
    return ""


def _cached_finding(
    project, question: str, asker: str, asker_deny: list[str], every_reads: bool = False
) -> dict | None:
    """Decision D6: the newest entry of the same hash and unit whose verdict
    is one worth returning and whose walls cover this asker's. A walled
    entry's finding is returned only when every type of the asker may read
    ``holdout`` (decision D5 of widen/wave-3/spike-walled).

    The page's promise holds for the re-ask (close-out finding
    WB-story-rest-2, the ruling's narrowest form): when the base finds
    nothing, the finding of the named spike that the asker's own unit's
    settled ``open-spike`` decision requested answers the step's re-ask —
    the question the unit's ``needs_spike`` record carried when the limit
    met, asked again in a later run, the run that met the limit ended —
    under the same walls as every cached answer, newest of the name —
    and where the leg finds no limited question it answers nothing,
    whatever the asker asks. Every other ask of the unit, a named spike of
    another unit, one the decision did not request, and an unclosed spike
    answer nothing.

    The named leg never raises and never answers on what it cannot read
    (the ruling for the leg's readers): one catch around the leg's whole
    lookup, no list of exception kinds — a record of it that does not parse
    (the unit's own decision record, a run record, the unit's step record
    in the limited run) makes the leg answer nothing, and the ask goes on
    exactly as on the base; no run that cannot be read is passed over in
    favour of an older one. What the base itself reads (the ledger, the
    asker's own step record) fails as on the base."""
    hash_of = question_hash(question)
    unit = unit_of(asker)
    for entry in reversed(_entries(project)):
        if entry["verdict"] not in ANSWERED_VERDICTS:
            continue
        if entry["question_hash"] != hash_of or unit_of(entry["asker"]) != unit:
            continue
        if entry_walled(entry) and not every_reads:
            continue
        if covers(entry["read_deny"], asker_deny):
            finding = finding_of(entry)
            finding["cached"] = True
            return {"finding": finding, "ledger_id": entry["id"]}
    try:
        for name, opened in _requested_spike_names(project, asker):
            # The unsealed read, as the base loop's: through the public reader a
            # walled entry comes back sealed, its question blanked, and its
            # finding would refuse; here it travels as every cached answer's.
            matches = [e for e in _entries(project) if e["name"] == name]
            entry = matches[-1] if matches else None
            if entry is None or entry["verdict"] not in ANSWERED_VERDICTS:
                continue
            # Only the re-ask (the ruling's bound): the named spike answers
            # this asker when it asks a question that hashes as the question
            # the unit's ``needs_spike`` record carried when the limit met;
            # the step's name is no part of the test. Every other ask of the
            # unit runs as on the base.
            limited = _limited_question(project, asker, opened)
            if not normalise(limited) or question_hash(limited) != hash_of:
                continue
            if entry_walled(entry) and not every_reads:
                continue
            if covers(entry["read_deny"], asker_deny):
                finding = finding_of(entry)
                finding["cached"] = True
                return {"finding": finding, "ledger_id": entry["id"]}
    except Exception:
        # The leg's one catch (no list of kinds): a record it reads that does
        # not parse answers nothing — the ask goes on as on the base.
        return None
    return None


def _count_per_run(project, run_id: str, entries: list[dict]) -> int:
    top = _top_ancestor(project, run_id)
    count = 0
    for entry in entries:
        if "/" not in entry["asker"] or not entry["run"]:
            continue
        if _top_ancestor(project, entry["run"]) == top:
            count += 1
    return count


def _count_per_day(entries: list[dict], now: str) -> int:
    epoch = parse_time(now)
    return sum(
        1
        for entry in entries
        if epoch - parse_time(entry["opened"]) < _PER_DAY_SECONDS
        and epoch - parse_time(entry["opened"]) >= 0
    )


def _apply_limits(project, entrance: str, config, entries: list[dict], run_id: str,
                  now: str, named_create: bool = False) -> None:
    spikes = config.get("spikes")
    counts = {
        "per_day": _count_per_day(entries, now),
    }
    if named_create:
        counts["max_open"] = sum(1 for e in entries if e["name"] and not e["verdict"])
    if entrance in ("step", "dispatch"):
        counts["per_run"] = _count_per_run(project, run_id, entries) if run_id else 0
    reason = limit_reason(
        entrance,
        (spikes["per_run"], spikes["per_day"], spikes["max_open"] if named_create else None),
        counts,
    )
    if reason:
        raise SpikeRefused("spike_limit", f"the {reason} limit of [spikes] is reached")


def _ensure_spike_files(worktree: Path, question: str) -> None:
    """The two files of the user's own convention, created if absent, never
    overwritten: ``O_CREAT | O_EXCL`` in a real ``.spike`` directory; an
    existing file, or a ``.spike`` that is not a real directory, stays as it is."""
    spike_dir = worktree / ".spike"
    if spike_dir.exists() and not (spike_dir.is_dir() and not spike_dir.is_symlink()):
        return
    try:
        if not spike_dir.exists():
            spike_dir.mkdir(parents=True, exist_ok=True)
        seeds = {
            "STATE.md": f"# Spike mission\n\n{question}\n",
            "TASKS.md": "# Tasks\n\n- [ ] answer the mission\n",
        }
        for name, text in seeds.items():
            path = spike_dir / name
            try:
                handle = os.open(path, os.O_CREAT | os.O_WRONLY | os.O_EXCL, 0o644)
                with os.fdopen(handle, "w", encoding="utf-8") as writer:
                    writer.write(text)
            except FileExistsError:
                continue
    except OSError as exc:
        # Reported, never swallowed: the two files are the spike's own state.
        raise StoreCorrupt("corrupt", f"{spike_dir}: cannot be created: {exc}") from exc


def _worktree_remedy(root: Path, branch: str, name: str, commit: str) -> str:
    """The person's remedy for a missing spike worktree. With the branch
    already in the repository, ``git worktree add`` takes it without
    ``-b`` — a second ``-b`` would fail."""
    from . import store as store_module

    try:
        existing = store_module.git(
            root, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"
        ).strip()
    except StoreRefused:
        existing = ""
    if existing:
        return (
            "a person can run "
            f"git worktree add {worktree_rel(name)} {branch} in the project root"
        )
    return (
        "a person can run "
        f"git worktree add -b {branch} {worktree_rel(name)} {commit} in the project root"
    )


def _named_worktree(project, root: Path, config, name: str, commit: str, create: bool,
                    remedy: str | None = None, repo: str = "") -> Path:
    """The worktree of a named spike, adopted or created (decision D12).

    Present, it is adopted only when its branch is the spike's; a plain
    directory is ``occupied``. Absent, the pre-check (``create=False``)
    refuses ``worktree_not_built`` when no creator exists; after the entry,
    the call with ``create=True`` makes it through ``create_spike`` at the
    stored ref — reached through ``getattr``, survey-build (3) owns the maker.
    ``remedy`` is the git-derived refusal text, computed by the caller before
    the lock (finding WR-registers-spikes-12). A ``WorktreeError`` of the
    maker carries one of the maker's own codes of the closed list; anything
    else of it is ``git``.
    """
    from . import worktrees as worktrees_store

    branch = spike_branch(config, name)
    directory = root / worktree_rel(name)
    if directory.exists():
        from .. import project as project_module

        existing = project_module.read_branch(directory)
        if existing != branch:
            if existing is None and not (directory / ".git").exists():
                raise SpikeRefused(
                    "occupied", f"{directory} is a plain directory, not a spike worktree"
                )
            raise SpikeRefused(
                "branch_mismatch",
                f"{directory} is on {existing!r}, not {branch!r}",
            )
        return directory
    creator = getattr(worktrees_store, "create_spike", None)
    if creator is None:
        if remedy is None:
            remedy = _worktree_remedy(root, branch, name, commit)
        raise SpikeRefused("worktree_not_built", remedy)
    if not create:
        return directory
    from .worktrees import WorktreeError

    try:
        return creator(root, name, branch, commit, repo=repo)
    except WorktreeError as exc:
        code = str(getattr(exc, "code", ""))
        raise SpikeRefused(
            code if code in ("not_permitted", "occupied", "branch_mismatch", "git") else "git",
            str(exc),
        ) from exc


# ------------------------------------------------------------------ open ----

def _run_member(root, run_id: str) -> str:
    """The member of the asking run: its ``repository`` field (3.9). A run
    of no member refuses ``repo_needed`` — the hub's spike names the member
    its worktree is cut in."""
    from .runs import run_read

    record = run_read(root, run_id) or {}
    member = str(record.get("repository", "") or "")
    if not member:
        raise SpikeRefused(
            "repo_needed",
            "spike open at a hub cuts its worktree in the asking run's member; "
            f"run {run_id!r} names no repository",
        )
    return member


def spike_open(
    project,
    *,
    run_id: str,
    step: str,
    question_file: dict | None,
    name: str,
    ref: str,
    asker_type: str,
    config,
    marker: dict | None,
    now: str | None = None,
) -> dict:
    """``spike open``: establish who asked, check the ledger and the limits,
    write the entry (decisions D4 to D15). Returns the reply's data or raises
    :class:`SpikeRefused`; :class:`StoreBusy`, :class:`StoreCorrupt` and a
    ``WorktreeError`` of ``create_spike`` pass through as mapped."""
    from .minting import on as _mint_on

    stamped = now or now_stamp()
    root = root_of(project)
    if name:
        _check_name(name)
    if ref and not REF_RE.fullmatch(ref):
        raise SpikeRefused("bad_ref", f"{ref!r} is not a valid ref")
    repo = ""
    if marker is None or not marker.get("agent_id"):
        raise SpikeRefused(
            "no_caller", "the calling agent is not established; no caller marker with an agent id"
        )
    if name and config.get("project", "layout") == "hub":
        # 3.9: a named spike's worktree is cut in the member the asking run
        # names with its ``repository``; a run of no member is refused
        # repo_needed. A quick spike takes none: it is the hub repository's
        # own (HS-4), and the caller is established first (WR-hub-state-19).
        repo = _run_member(root, run_id)

    if question_file is not None:
        question = str((question_file or {}).get("question", "") or "")
        if not normalise(question):
            raise SpikeRefused("no_asker", "the spike request carries no question")
        asker = "dispatch"
        # Decision D8: a dispatch by the main session has the asker type
        # ``main``, the row's name — the store records it as the empty word.
        established = "+".join(one or "main" for one in _admission_types(project, marker))
        entrance = "dispatch"
    elif step:
        question, asker, established = _step_asker(project, run_id, step)
        entrance = "step"
    else:
        question, asker, established = _run_asker(project, run_id)
        entrance = "run"
    if asker_type and asker_type != established:
        raise SpikeRefused(
            "asker_mismatch",
            f"the record says the asker is {established!r}, not {asker_type!r}",
        )
    asker_deny = _asker_deny(config, established)
    # Decision D2: a spike is walled when ANY type of its asker may read
    # holdout — one reader's question may quote a scenario.
    any_reads, every_reads = holdout_readers(config, established)
    commit = _resolve_ref(root, config, ref)

    # Every git-derived value is computed before the lock and passed in —
    # the ref above, a quick open's worktree, a named open's remedy text —
    # because git runs outside the lock (plan 5.2; finding
    # WR-registers-spikes-12).
    branch = spike_branch(config, name) if name else ""
    remedy = None
    worktree_of_cwd = ""
    if name:
        from . import worktrees as worktrees_store

        if getattr(worktrees_store, "create_spike", None) is None:
            remedy = _worktree_remedy(root, branch, name, commit)
        # The attach's worktree and files are ensured before the lock, and a
        # refused ensure writes no session line.
        preview = [e for e in _entries(project) if e["name"] == name]
        current = preview[-1] if preview else None
        if current is not None and not current["verdict"]:
            worktree_path = _named_worktree(
                project, root, config, name, current["ref"], create=True, remedy=remedy,
                repo=repo,
            )
            _ensure_spike_files(worktree_path, current["question"])
    else:
        worktree_of_cwd = _worktree_of(root, marker.get("cwd", ""), root / ".factory")

    with locked(project, "flush.lock"):
        entries = _entries(project)
        outcome, target = _open_row(entries, question=question, asker=asker,
                                    name=name, agent=marker.get("agent_id", ""))
        if name:
            if outcome == "attach":
                return _attach(project, target, marker, stamped, config)
            # The pre-check refuses before the entry: an absent worktree with
            # no creator, an occupied directory, a branch that does not match.
            _named_worktree(project, root, config, name, commit, create=False,
                            remedy=remedy)
            worktree = worktree_rel(name)
        else:
            # The row's candidate is the answer: the same agent's open entry
            # is the same entry, and no second search re-decides behind it
            # (5.2; finding widen-registers-spikes-r3-C1-1).
            if outcome == "reopen":
                return _success("opened", target, target["id"], None)
            if outcome == "cached_or_create" or outcome == "create":
                # The close-out's named-spike clause (WB-story-rest-2): on a
                # "create" outcome the base consults nothing — no recorded
                # entry of the same hash and unit stands — so this is the
                # one place the re-ask of a step whose unit's settled
                # ``open-spike`` decision requested a named spike is
                # answered from that spike's finding, instead of a second
                # entry. _cached_finding's base loop answers the worlds the
                # base answered and only the named leg is new.
                cached = _cached_finding(
                    project, question, asker, asker_deny, every_reads=every_reads
                )
                if cached is not None:
                    return {
                        "state": "cached",
                        "ledger_id": cached["ledger_id"],
                        "entry": None,
                        "finding": cached["finding"],
                        "reason": "",
                        "error": "",
                    }
            worktree = worktree_of_cwd
        _apply_limits(project, entrance, config, entries, run_id, stamped,
                      named_create=bool(name))

        # T-MINT: every value the entry takes, kept for either path — the
        # minted one, outside this lock, and the local one under it.
        fields = {
            "question": question,
            "asker": asker,
            "established": established,
            "asker_type_given": asker_type,
            "asker_deny": asker_deny,
            "agent": marker.get("agent_id", ""),
            "run_id": run_id,
            "ref": commit,
            "ref_given": ref,
            "stamped": stamped,
            "worktree": worktree,
            "branch": branch,
            "name": name,
            "entrance": entrance,
            "any_reads": any_reads,
        }
        minted_path = _mint_on(root)
        if not minted_path:
            entry = _take_entry(project, root, config, fields)
    if minted_path:
        # One rule in one bounded loop (co-final-product-155-C2-1): no
        # answer from the mint's found answer alone, for the read it
        # answered is not the row under the attach's lock. Every round
        # decides on the ledger as it stands now: a minted entry breaks
        # out to the tail below; the cached answer is the quick path's
        # own, D6; an attached found entry ensures the worktree and the
        # two files from the raw entry, then re-asks _open_row under
        # flush.lock — on the attach the session line follows, on
        # name_create the lock is left and the mint is taken once more;
        # _found_open's not-attach signal (the found entry closed within
        # the mint's window, its verdict never a named open's answer)
        # takes the mint once more directly. Three rounds, then `busy`
        # with the same-command remedy.
        for _round in range(3):
            minted = _open_minted(project, root, config, fields)
            state = minted.get("state")
            if state == "cached":
                # the fetched ledger answers the question outright (D6);
                # the quick path is the only one that caches — a named
                # open takes the row under the attach's lock instead
                # (co-final-product-155-C2-1) — so no named worktree
                # follows
                return minted
            if state == "attached":
                # The attach's own reply answers (WR-team-mint-2): the state
                # team use off answers on a tree that holds the same ledger.
                # As team use off ensures its preview before the lock, the
                # worktree is made at the entry's ref and the two files take
                # the entry's question BEFORE the session line is written, so
                # a refusal of the worktree (`occupied`, `branch_mismatch`, a
                # fault of the maker) ends the command with no session line of
                # an agent that has no worktree (ORCH-439). The raw entry feeds
                # both: a walled entry's reply is the sealed outside view,
                # whose question is blanked (widen-team-mint-r2-C1-1); the read
                # is the preview's own, outside the lock. Under flush.lock the
                # row is asked again, of the ledger as it stands now, exactly
                # as team use off's locked block asks it: while the row is
                # still the attach on this entry, the session line follows; a
                # verdict that arrived meanwhile makes the row name_create, and
                # the answer is team use off's on that ledger too — a second
                # entry of the name, minted by the next round, never a reply
                # from the closed entry or its finding
                # (co-final-product-155-C1-1).
                entry = _read_entry(project, minted["ledger_id"])
                worktree_path = _named_worktree(project, root, config, name,
                                                entry["ref"], create=True,
                                                remedy=None)
                _ensure_spike_files(worktree_path, entry["question"])
                with locked(project, "flush.lock"):
                    outcome, target = _open_row(_entries(project),
                                                question=fields["question"],
                                                asker=fields["asker"],
                                                name=name,
                                                agent=fields["agent"])
                    if target is not None and outcome == "attach":
                        return _attach(project, target,
                                       {"agent_id": fields["agent"]},
                                       fields["stamped"], config)
                # The row is name_create: the ledger takes a second entry
                # of the name, and the next round's mint decides on the
                # fetched ledger as it stands then.
                continue
            if state == "detached":
                # _found_open's not-attach signal: the found entry closed
                # within the mint's window, and a named open is never
                # answered from its verdict. The next round's mint
                # decides on the ledger as it stands now.
                continue
            break
        else:
            raise SpikeRefused(
                "busy",
                "the named spike's row moved under three rounds of opens; "
                "run the same command again",
            )
        entry = minted
    if name:
        # The entry is on disk; now the branch's worktree and the two files.
        worktree_path = _named_worktree(project, root, config, name, commit,
                                        create=True, remedy=remedy, repo=repo)
        _ensure_spike_files(worktree_path, question)
    return _success("opened", entry, entry["id"], None)


def _take_entry(project, root: Path, config, fields: dict) -> dict:
    """The local entry write (T-MINT): the statements ``spike_open`` runs
    under its lock, unchanged, at the place they stood."""
    identifier = _next_id(project)
    entry = _build_entry(fields, identifier, config)
    _write_entry(root, entry, config)
    return entry


def _open_minted(project, root: Path, config, fields: dict) -> dict:
    """The ledger entry minted inside a sync (T-MINT; plan widen/wave-5/
    team-mint.md 3.2). The render decides again on the fetched ledger with
    the row ``spike_open``'s locked block asked — :func:`_open_row`, the
    one home of that decision, quick and named alike: the same agent's
    same question, and the named spike whose open entry stands, are found
    here, not answered with a second entry beside them (the kill after an
    accepted push; WR-team-mint-2), and the quick row never answers a
    named open (WR-team-mint-C1-1). The limits are applied again, the
    other clone's entry counted. The reads take ``flush.lock`` (plan 3.1;
    finding WR-team-mint-2), inside the mint's ``sync.lock``: the order
    the lock rule states. Refuses ``not_minted`` with M-MINT."""
    from . import mint_sites as ms

    limit_refused: list = []

    def render(ident: str):
        # The mint holds sync.lock; the reads take flush.lock inside it.
        with locked(project, "flush.lock"):
            outcome, target = _open_row(_entries(root),
                                        question=fields["question"],
                                        asker=fields["asker"],
                                        name=fields["name"],
                                        agent=fields["agent"])
            if outcome not in ("create", "cached_or_create", "name_create"):
                # the mint is needless on the fetched ledger: the row the
                # table names stands already — this agent's own open entry,
                # or the named spike's, whose session line the attach adds
                # once the mint is done
                needless = (f"{target['path']} is the named spike's open "
                            "entry already" if fields["name"] else
                            f"{target['path']} is this agent's open entry "
                            "already")
                raise SpikeRefused("exists", needless)
            if outcome == "cached_or_create" or outcome == "create":
                # The create row consults too (WB-story-rest-2's
                # close-out check): a quick ask of a step whose unit's
                # settled ``open-spike`` decision requested a named spike is
                # answered from the fetched ledger, exactly as the locked
                # block answered it on the local one — not minted beside it.
                cached = _cached_finding(
                    project, fields["question"], fields["asker"],
                    fields["asker_deny"], every_reads=fields["any_reads"])
                if cached is not None:
                    raise SpikeRefused(
                        "exists",
                        f"{cached['ledger_id']} answers this question already",
                    )
            try:
                _apply_limits(root, fields["entrance"], config, _entries(root),
                              fields["run_id"], fields["stamped"],
                              named_create=bool(fields["name"]))
            except SpikeRefused as exc:
                limit_refused.append(exc)
                raise
        entry = _build_entry(fields, ident, config)
        return entry["path"], _entry_bytes(entry, config)

    def found():
        with locked(project, "flush.lock"):
            outcome, target = _open_row(_entries(root),
                                        question=fields["question"],
                                        asker=fields["asker"],
                                        name=fields["name"],
                                        agent=fields["agent"])
            if outcome == "reopen" and target is not None:
                return target["id"], target["path"]
            if outcome == "attach" and target is not None:
                return target["id"], target["path"]
            if outcome == "cached_or_create" or outcome == "create":
                cached = _cached_finding(
                    project, fields["question"], fields["asker"],
                    fields["asker_deny"], every_reads=fields["any_reads"])
                if cached is not None:
                    standing = _read_entry(project, cached["ledger_id"])
                    return standing["id"], standing["path"]
        return None

    values = {
        "question": fields["question"],
        "name": fields["name"],
        "ref": fields["ref_given"],
        "asker_type": fields["asker_type_given"],
    }
    result = ms.through(root, _KIND, "", values, render, found=found)
    if not result["ok"]:
        if limit_refused:
            raise limit_refused[0]
        raise SpikeRefused("not_minted", ms.line(result))
    if result["state"] == "found":
        return _found_open(project, config, fields, result["id"])
    return _read_entry(project, result["id"])


def _found_open(project, config, fields: dict, ledger_id: str) -> dict:
    """The answer to an open whose mint another clone, or this agent's own
    earlier call, made needless (T-MINT): the entry the ledger holds
    decides, by the row :func:`_open_row` named. An open entry of the name
    takes this agent's session line — the attach the table names, made
    after the mint, and the attach's own reply is the answer (state
    ``attached``, WR-team-mint-2: the word the shipped workflows read). A
    named open is never answered from the verdict (attaching is never
    answered from an earlier finding): the found entry closed within the
    mint's window answers the not-attach signal ``detached``, and
    ``spike_open`` takes the mint once more (co-final-product-155-C2-1).
    The quick path keeps the covering verdict's cached answer (decision
    D6) and this agent's own open entry as it stands."""
    with locked(project, "flush.lock"):
        entry = _read_entry(project, ledger_id)
        if (fields["name"] and not entry["verdict"]
                and entry["name"] == fields["name"]):
            # The row decided attach; the session line is not written here.
            # spike_open's attached branch makes sure of the worktree and
            # the two files first — the order of the path with team use
            # off, whose preview ensures them before its lock — and then
            # attaches under flush.lock, on the entry read there (ORCH-439):
            # a refusal of the worktree ends the command with no session
            # line of an agent that has no worktree on the entry.
            return _success("attached", entry, entry["id"], None)
        if fields["name"]:
            # Not the attach: the found entry carries a verdict — it closed
            # between the mint's finder read and this read, the window the
            # mint's own lock order leaves open (window 0). The verdict is
            # never the named open's answer, neither as the entry's cached
            # finding nor as the closed entry itself: the signal sends
            # spike_open to the mint once more, whose row decides on the
            # ledger as it stands now (co-final-product-155-C2-1).
            return {
                "state": "detached",
                "ledger_id": entry["id"],
                "entry": None,
                "finding": None,
                "reason": "",
                "error": "",
            }
        if entry["verdict"]:
            cached = _cached_finding(
                project, fields["question"], fields["asker"],
                fields["asker_deny"], every_reads=fields["any_reads"])
            if cached is not None and cached["ledger_id"] == entry["id"]:
                return {
                    "state": "cached",
                    "ledger_id": cached["ledger_id"],
                    "entry": None,
                    "finding": cached["finding"],
                    "reason": "",
                    "error": "",
                }
    return entry


def _build_entry(fields: dict, ident: str, config) -> dict:
    """The entry ``_take_entry`` and ``_open_minted``'s render both build:
    one shape, the fields the caller gave."""
    entry = _blank_entry(_entry_rel(ident, fields["any_reads"]))
    entry["id"] = ident
    entry.update(
        {
            "question": fields["question"],
            "asker": fields["asker"],
            "asker_type": fields["established"],
            # The runner's row joined with the asker's (decision D6).
            "read_deny": list(dict.fromkeys(
                [*(_asker_deny(config, "vsdd-factory:spike-runner")),
                 *(fields["asker_deny"] or [])]
            )),
            "agent": fields["agent"],
            "run": fields["run_id"],
            "ref": fields["ref"],
            "opened": fields["stamped"],
            "minutes": int(config.get("spikes", "minutes")),
            "worktree": fields["worktree"],
            "branch": fields["branch"],
            "name": fields["name"],
            "question_hash": question_hash(fields["question"]),
            "sessions": [
                {"at": fields["stamped"], "run": fields["run_id"],
                 "agent": fields["agent"]}
            ],
        }
    )
    entry["path"] = _entry_rel(entry["id"], fields["any_reads"])
    return entry


def _quick_row(entries: list[dict], question: str, asker: str, marker: dict):
    """The table's row a quick open faces (5.2's ``open`` column) — the one
    home of that decision (finding widen-registers-spikes-r3-C1-1): the newest
    unnamed open entry of the same hash and unit when it is this agent's own,
    whose candidate ``spike_open`` returns — the same agent's open entry is the
    same entry; a kill after the write does not make a second. When no open
    entry of the agent's is facing it, the ``recorded`` row that may return a
    finding, or no entry at all. Another agent's open entry takes neither row
    (5.2: counted, never returned), so a recorded finding of the same question
    behind it still comes back instead of a second entry (topics/spikes.md
    step 2; finding WR-registers-spikes-C2-1)."""
    hash_of = question_hash(question)
    unit = unit_of(asker)
    agent_id = marker.get("agent_id", "")
    for entry in reversed(entries):
        if entry["verdict"] or entry["name"]:
            continue
        if entry["question_hash"] == hash_of and unit_of(entry["asker"]) == unit:
            if entry["agent"] == agent_id:
                return "open_quick", entry
    for entry in reversed(entries):
        if not entry["verdict"]:
            continue
        if entry["question_hash"] == hash_of and unit_of(entry["asker"]) == unit:
            return "recorded", None
    return "none", None


def _attach(project, entry: dict, marker: dict, stamped: str, config) -> dict:
    """Attach this runner's agent id to the open named spike: a session line,
    never a search for an earlier finding and never a count against
    ``max_open`` (topics/named-spikes.md). The worktree and the two files were
    ensured before the lock; the same agent's line is replaced, so a retried
    attach does not pile up lines, and the file keeps the last ten only.
    Decision D10: ``agent`` is the runner that last opened the spike or
    attached to it; an earlier one keeps its session line."""
    root = root_of(project)
    agent_id = marker.get("agent_id", "")
    if agent_id:
        entry["agent"] = agent_id
    entry["sessions"] = [
        *[s for s in entry["sessions"] if s.get("agent", "") != agent_id],
        {"at": stamped, "run": entry["run"], "agent": agent_id},
    ]
    _write_entry(root, entry, config)
    return _success("attached", entry, entry["id"], None)


# ---------------------------------------------------------------- record ----

def registry() -> dict:
    """The one loaded schema registry (finding WR-registers-spikes-10): the
    store's cached load, public beside its :func:`.store.schema_of`, so the
    loaded registry has one home and no command loads a second."""
    from . import store as store_module

    # A package-sibling accessor: ``store`` is the registry's home this wave
    # (records-locks owns the file), and its loader caches at module level.
    return store_module._registry()


def _increment_schema() -> dict:
    """Decision D13: the ``spike-finding`` schema with ``required`` cut to
    ``answer`` and no ``verdict`` — derived, never restated."""
    base = registry()["spike-finding.schema.json"]
    return {
        **base,
        "$id": "spike-increment.schema.json",
        "required": ["answer"],
        "properties": {
            key: value for key, value in base.get("properties", {}).items() if key != "verdict"
        },
    }


def _read_entry(project, ledger_id: str) -> dict:
    if not ID_RE.fullmatch(ledger_id or ""):
        raise SpikeRefused("unknown_id", f"{ledger_id!r} is not a spike ledger id")
    root = root_of(project)
    found: list[tuple[str, str, Path]] = []
    for directory, rel_dir in ((_LEDGER, _LEDGER), (WALLED_DIR, WALLED_DIR)):
        path = root / directory / f"{ledger_id}.md"
        try:
            with open(path, encoding="utf-8", newline="") as handle:
                found.append((handle.read(), rel_dir, path))
        except FileNotFoundError:
            continue
        except OSError as exc:
            raise StoreCorrupt("corrupt", f"{path}: cannot be read: {exc}") from exc
    if not found:
        raise SpikeRefused("unknown_id", f"no spike {ledger_id!r} in the ledger")
    if len(found) > 1:
        raise StoreCorrupt(
            "corrupt",
            f"{found[0][2]}: the identifier is in the ledger twice, also at {found[1][2]}",
        )
    text, rel_dir, _path = found[0]
    return parse_entry(text, _entry_rel(ledger_id, rel_dir == WALLED_DIR))


def _owns(entry: dict, marker: dict | None) -> bool:
    if marker is None:
        return False
    agent_id = marker.get("agent_id", "")
    if not agent_id:
        return False
    if entry["agent"] == agent_id:
        return True
    return any(session.get("agent", "") == agent_id for session in entry["sessions"])


def _validate_finding(finding: dict, increment: bool) -> None:
    from ..schema import validate

    schema = _increment_schema() if increment else registry()["spike-finding.schema.json"]
    problems = validate(finding, schema, registry())
    if problems:
        detail = "; ".join(str(problem) for problem in problems[:5])
        raise SpikeRefused("finding_invalid", f"the finding does not validate: {detail}")


def _same_finding(finding: dict, entry: dict) -> bool:
    """Decision D14: the identical second record repeats the same answer.
    The whole finding is compared, normalised — the file's text and the
    entry's stored text agree whatever the paragraphs' spelling."""
    same_strings = all(
        normalise(left) == normalise(right)
        for left, right in (
            (str(finding.get("answer", "")), entry["answer"]),
            (str(finding.get("method", "") or ""), entry["method"]),
            (str(finding.get("follow_up", "") or ""), entry["follow_up"]),
        )
    )
    same_verdict = str(finding.get("verdict", "")) == entry["verdict"]
    same_evidence = [normalise(str(item)) for item in (finding.get("evidence") or [])] == [
        normalise(str(item)) for item in entry["evidence"]
    ]
    return same_strings and same_verdict and same_evidence


#: 5.2's one transition table: ``(state, event) -> outcome``. States are the
#: table's rows — no entry, open quick, open named, recorded or closed — and
#: events the table's columns: ``open`` (a quick entrance), ``open_name``,
#: ``record``, ``increment`` and ``close``. All three commands route through
#: it (finding WR-registers-spikes-12). ``record_other`` is a plain record by
#: an agent that owns nothing of the entry.
_TRANSITIONS = {
    # The "open" column: a quick entrance.
    ("none", "open"): "create",
    ("open_quick", "open"): "reopen",
    ("recorded", "open"): "cached_or_create",
    # The "open --name" column: a named entrance.
    ("none", "open_name"): "name_create",
    ("open_named", "open_name"): "attach",
    ("recorded", "open_name"): "name_create",
    # The "record" and "--increment" columns: spike_record.
    ("open_quick", "record"): "record_now",
    ("open_quick", "increment"): "not_named",
    ("open_named", "record"): "named_needs_close",
    ("open_named", "increment"): "incremented",
    ("recorded", "record_same"): "recorded",
    ("recorded", "record_diff"): "already_recorded",
    ("recorded", "increment"): "already_recorded",
    # The "close" column: spike_close.
    ("open_named", "close"): "closed",
    ("recorded", "close"): "no_open_named",
    ("none", "close"): "no_open_named",
}


def _named_row(current: dict | None) -> str:
    """The table's row a named entrance or a close faces: the newest entry of
    the name, open, recorded or absent."""
    if current is None:
        return "none"
    return "open_named" if not current["verdict"] else "recorded"


def _open_row(entries: list[dict], *, question: str, asker: str,
              name: str, agent: str):
    """The row of the transitions table an open faces, read from one
    ledger — the one home of that decision (WR-team-mint-2): a quick
    entrance asks :func:`_quick_row`, a named one :func:`_named_row`, and
    the row is looked up under the open's own event. ``spike_open``'s
    locked block and the mint's render and finder ask it of the same
    table, so a named open decides again on the fetched ledger exactly as
    the locked block decided on the local one, and the quick row is never
    asked for a named open (WR-team-mint-C1-1). Returns the outcome's name
    and the entry it answers — the open entry of the name, or the quick
    row's candidate."""
    if name:
        existing = [e for e in entries if e["name"] == name]
        current = existing[-1] if existing else None
        return _TRANSITIONS[(_named_row(current), "open_name")], current
    state, candidate = _quick_row(entries, question, asker,
                                  {"agent_id": agent})
    return _TRANSITIONS[(state, "open")], candidate


def _check_wrong_file(root, entry: dict, json_file: str | None) -> None:
    """ORCH-311: a finding file of the product's own finding form that is
    not this entry's is refused — the record reads what stands at the path
    it is handed, so the path the open printed is the path that answers. A
    file of any other name is the caller's own business and answers as on
    the base."""
    if not json_file:
        return
    name = Path(json_file).name
    if not FINDING_FILE_RE.fullmatch(name):
        return
    mine = finding_file_of(root, entry["id"])
    if name != Path(mine).name:
        raise SpikeRefused(
            "wrong_file",
            f"the finding file {name!r} is not this entry's; "
            f"write the finding to {mine}",
        )


def spike_record(
    project,
    *,
    ledger_id: str,
    finding: dict,
    increment: bool = False,
    config,
    marker: dict | None,
    now: str | None = None,
    json_file: str | None = None,
) -> dict:
    """``spike record``: validate the finding, complete the entry; with
    ``--increment``, one session of a named spike (decisions D13, D14)."""
    stamped = now or now_stamp()
    root = root_of(project)
    if marker is None or not marker.get("agent_id"):
        raise SpikeRefused(
            "no_caller", "the calling agent is not established; no caller marker with an agent id"
        )
    _validate_finding(finding or {}, increment)
    entry = _read_entry(project, ledger_id)
    if not _owns(entry, marker):
        raise SpikeRefused(
            "not_your_entry", f"spike {entry['id']} was opened by agent {entry['agent']!r}"
        )
    with locked(project, "flush.lock"):
        entry = _read_entry(project, ledger_id)
        declared = str((finding or {}).get("ledger_id", "") or "")
        if declared and declared != entry["id"]:
            raise SpikeRefused(
                "id_mismatch",
                f"the finding names {declared!r}, not this entry's {entry['id']!r}",
            )
        if not _owns(entry, marker):
            raise SpikeRefused(
                "not_your_entry", f"spike {entry['id']} was opened by agent {entry['agent']!r}"
            )
        _check_wrong_file(root, entry, json_file)
        state = "recorded" if entry["verdict"] else ("open_named" if entry["name"] else "open_quick")
        if entry["verdict"]:
            event = "increment" if increment else (
                "record_same" if _same_finding(finding or {}, entry) else "record_diff"
            )
        else:
            event = "increment" if increment else "record"
        outcome = _TRANSITIONS[(state, event)]
        if outcome == "already_recorded":
            raise SpikeRefused(
                "already_recorded",
                f"spike {entry['id']} is already recorded with verdict {entry['verdict']!r}",
            )
        if outcome == "not_named":
            raise SpikeRefused(
                "not_named",
                f"spike {entry['id']} is not a named spike; run "
                f"vsdd spike record --id {entry['id']} --json-file <path> without --increment",
            )
        if outcome == "named_needs_close":
            raise SpikeRefused(
                "named_needs_close",
                "this named spike takes one session at a time: run "
                f"vsdd spike record --id {entry['id']} --json-file <path> --increment, or "
                f"vsdd spike close --name {entry['name']} --json-file <path>",
            )
        if outcome == "record_now":
            _complete(entry, finding, stamped)
            _write_entry(root, entry, config)
            return _success("recorded", entry, entry["id"], finding_of(entry))
        if outcome == "recorded":
            return _success("recorded", entry, entry["id"], finding_of(entry))
        # incremented: one session's progress of a named spike.
        entry["answer"] = str(finding.get("answer", ""))
        entry["follow_up"] = str(finding.get("follow_up", "") or "")
        entry["sessions"] = [
            session
            for session in entry["sessions"]
            if session.get("agent", "") != marker.get("agent_id", "")
        ]
        entry["sessions"].append(
            {
                "at": stamped,
                "run": entry["run"],
                "agent": marker.get("agent_id", ""),
                # The mark: this line is one `spike record --increment` wrote.
                "increment": True,
            }
        )
        _write_entry(root, entry, config)
        return _success("incremented", entry, entry["id"], None)


def _complete(entry: dict, finding: dict, stamped: str) -> None:
    """Complete the entry from the finding: verdict, answer and the rest
    (topics/spikes.md step 4), ``recorded`` from ``store.now``."""
    entry["verdict"] = str(finding.get("verdict", ""))
    entry["answer"] = str(finding.get("answer", ""))
    entry["method"] = str(finding.get("method", "") or "")
    entry["evidence"] = [str(item) for item in (finding.get("evidence") or [])]
    entry["artifacts"] = [str(item) for item in (finding.get("artifacts") or [])]
    entry["follow_up"] = str(finding.get("follow_up", "") or "")
    entry["confidence"] = finding.get("confidence", 0)
    entry["recorded"] = stamped


# ----------------------------------------------------------------- close ----

def spike_close(
    project,
    *,
    name: str,
    finding: dict,
    config,
    marker: dict | None,
    now: str | None = None,
    json_file: str | None = None,
) -> dict:
    """``spike close``: the final finding of a named spike, entry closed.
    Needs a marker only: its runner opened nothing (decision D8)."""
    stamped = now or now_stamp()
    root = root_of(project)
    _check_name(name)
    if marker is None:
        raise SpikeRefused("no_caller", "no caller marker: the caller is not established")
    _validate_finding(finding or {}, increment=False)
    with locked(project, "flush.lock"):
        matches = [e for e in _entries(project) if e["name"] == name]
        entry = matches[-1] if matches else None
        outcome = _TRANSITIONS[(_named_row(entry), "close")]
        if outcome == "no_open_named":
            raise SpikeRefused(
                "no_open_named", f"no open named spike {name!r} in the ledger"
            )
        declared = str((finding or {}).get("ledger_id", "") or "")
        if declared and declared != entry["id"]:
            raise SpikeRefused(
                "id_mismatch",
                f"the finding names {declared!r}, not this entry's {entry['id']!r}",
            )
        _check_wrong_file(root, entry, json_file)
        _complete(entry, finding, stamped)
        _write_entry(root, entry, config)
        return _success("closed", entry, entry["id"], finding_of(entry))
