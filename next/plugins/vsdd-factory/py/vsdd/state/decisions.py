"""The decision store (topics/decisions.md, records/decision.md,
rules/decisions.md; plan records.md section 3).

The grammar: ``<id> <choice> [key=value ...] [-- note]`` — every value named,
a key may repeat, free text after ``--``; no positional values, no quoted
strings. The nine kinds and their choices are :data:`KINDS`, the shipped form
of spec ``tables/decision-kinds.toml``. Settling writes the decision record
and nothing else: it runs no git and promotes no file, which is what keeps it
inside the hook's four-second deadline. ``digest`` and ``spec_approved`` are
the one meaning of "the specification is approved".
"""

from __future__ import annotations

import re
from importlib import import_module
from dataclasses import dataclass, field
from pathlib import Path

from .store import (
    DecisionRefused,
    StoreCorrupt,
    StoreError,
    StoreRefused,
    read_record,
    root_of,
    safe_segment,
    write_record,
)
from .sync import M_WHO as NO_IDENTITY_MESSAGE

__all__ = ["settle_decision", "spec_locked", "artifact_locked", "guidance_locked"]

RECORD_CAP = 4_000
PACKET_CAP = 12_000

#: The refusal of a settle with team use on and no identity git could stamp
#: (T-WHO): the sync's one home for the sentence, read here and not retyped
#: (WR-team-records-13).

#: The refusal of a second settle of a decision this clone has settled and
#: not published yet (T-SETTLE); the status lines carry the same sentence.
UNPUBLISHED_MESSAGE = (
    "{id} is settled here and not yet published ({state}): nothing acts on "
    "it until the remote holds it. vsdd sync"
)

#: The closure key whose list names the properties a verify closure proved
#: (plan records-locks 3.1, decision D3: the spec names no key, this one is
#: it).
PROVEN_KEY = "proven"

_KEY_RE = re.compile(r"^[a-z][a-z0-9_-]*$")

_REQUIRED, _OPTIONAL, _REPEAT = "required", "optional", "repeat"


@dataclass(frozen=True)
class Choice:
    """One choice a kind accepts: its verb, the status it sets, the keys its
    line shows and no other, the values those keys may take, whether a note
    is required, the reasons the record may carry for the choice to be
    available, and whether the slice builds it."""

    verb: str
    status: str
    keys: dict[str, str] = field(default_factory=dict)
    values: dict[str, tuple[str, ...]] = field(default_factory=dict)
    note_required: bool = False
    any_of: frozenset[str] = frozenset()
    reasons: frozenset[str] = frozenset()
    built: bool = True
    #: The one line of what the choice does to the run, printed under the
    #: choice in a decision packet (ORCH-166, ORCH-206: a person decides on
    #: what each choice does); empty where the kind names no line.
    line: str = ""


def _c(spec: str, *, status: str, keys: dict[str, str] | None = None,
       values: dict[str, tuple] | None = None, note: bool = False, any_of=(),
       reasons=(), built: bool = True, effect: str = "") -> Choice:
    verb, _, _rest = spec.partition(" ")
    return Choice(
        verb,
        status,
        keys=dict(keys or {}),
        values={key: tuple(allowed) for key, allowed in (values or {}).items()},
        note_required=note,
        any_of=frozenset(any_of),
        reasons=frozenset(reasons),
        built=built,
        line=effect,
    )


def _group(choices: list[Choice]) -> tuple[Choice, ...]:
    return tuple(choices)


#: tables/decision-kinds.toml as data. The verb maps to the status of the list
# it is in (topic decisions: approve -> approved, revise and hold -> revise,
# drop, reject and descope -> rejected). ``amend`` and ``open-spike`` also
# write their request, through the settlement sync after the record (D10,
# P3OPS-14 part 1).
KINDS: dict[str, dict[str, tuple[Choice, ...]]] = {
    "brief": {
        "approved": _group([_c("approve", status="approved")]),
        "revise": _group([_c("revise -- <guidance>", status="revise", note=True)]),
        "rejected": _group([_c("drop", status="rejected")]),
    },
    "spec": {
        "approved": _group([
            _c("approve [variant=<id>] [topology=single or split] [flags=<source>]",
               status="approved",
               keys={"variant": _OPTIONAL, "topology": _OPTIONAL,
                     "flags": _OPTIONAL},
               values={"topology": ("single", "split")}),
        ]),
        "revise": _group([_c("revise [stage=<name>] -- <guidance>", status="revise",
                             keys={"stage": _OPTIONAL}, note=True)]),
        "rejected": _group([_c("drop", status="rejected")]),
    },
    "release": {
        "approved": _group([_c("approve", status="approved")]),
        "revise": _group([_c("hold -- <guidance>", status="revise", note=True)]),
        "rejected": _group([]),
    },
    "ideas": {
        "approved": _group([
            _c("select pursue=<ids> research=<ids> defer=<ids> reject=<ids>", status="approved",
               keys={"pursue": _OPTIONAL, "research": _OPTIONAL, "defer": _OPTIONAL,
                     "reject": _OPTIONAL},
               any_of=("pursue", "research", "defer", "reject")),
        ]),
        "revise": _group([]),
        "rejected": _group([]),
    },
    "merge": {
        "approved": _group([_c("approve", status="approved")]),
        "revise": _group([]),
        "rejected": _group([_c("reject [until=<yyyy-mm-dd>]", status="rejected",
                               keys={"until": _OPTIONAL})]),
    },
    "plan": {
        "approved": _group([_c("approve", status="approved")]),
        "revise": _group([_c("revise -- <guidance>", status="revise", note=True)]),
        "rejected": _group([]),
    },
    "finding": {
        "approved": _group([
            _c("waive key=<key> [key=<key> ...] -- <reason>", status="approved",
               keys={"key": _REPEAT}, note=True),
            _c("waive-coverage item=<item> [item=<item> ...] -- <reason>", status="approved",
               keys={"item": _REPEAT}, note=True),
        ]),
        "revise": _group([_c("direct -- <guidance>", status="revise", note=True)]),
        "rejected": _group([_c("descope", status="rejected")]),
    },
    "spec-gap": {
        "approved": _group([_c("amend", status="approved")]),
        "revise": _group([_c("not-a-gap -- <reason>", status="revise", note=True)]),
        "rejected": _group([_c("descope", status="rejected")]),
    },
    "blocked": {
        "approved": _group([
            _c("retry", status="approved",
               effect="runs the blocked step once more with your note as "
                      "guidance and keeps every stage that is done"),
            _c("open-spike name=<name> (for spike_limit)", status="approved",
               keys={"name": _REQUIRED}, reasons=("spike_limit",),
               effect="writes a spike request; the unit waits until that "
                      "spike is closed"),
            _c("skip", status="approved", reasons=("environment",),
               effect="leaves the blocked step out and goes on"),
        ]),
        "revise": _group([_c("direct -- <guidance>", status="revise", note=True,
                             effect="runs the unit once more with your note in "
                                    "every task of the run that follows")]),
        "rejected": _group([_c("descope", status="rejected",
                               effect="takes the unit out of the cycle")]),
    },
}

#: The four reasons a blocked decision carries (tables/decision-kinds.toml,
#: field reason in the decision-record schema).
BLOCKED_REASONS = ("spike_limit", "environment", "stuck", "reviewer")


def _choices_of(kind: str) -> list[Choice]:
    return [choice for status in KINDS[kind].values() for choice in status]


def _cycle_names(project) -> list[str]:
    from .cycles import cycles_dir

    directory = cycles_dir(project)
    names: list[str] = []
    if directory.is_dir():
        names = sorted(
            entry.name for entry in directory.iterdir() if (entry / "cycle.json").is_file()
        )
    if "_standing" not in names:
        names.append("_standing")
    return names


def _decision_path(project, cycle: str, bare: str):
    from .cycles import cycle_dir

    checked_cycle, checked_bare = safe_segment(cycle), safe_segment(bare)
    return cycle_dir(project, checked_cycle) / "decisions" / f"{checked_bare}.json"


def _decisions_dir(project, cycle: str):
    from .cycles import cycle_dir

    return cycle_dir(project, safe_segment(cycle)) / "decisions"


def parse_decide(tokens: list[str]) -> tuple[str, str, list[tuple[str, str]], str]:
    """The one grammar (topic decisions): id, choice, ``key=value`` pairs as
    typed, and the note — the tokens after a lone ``--``, joined by one
    space. Keys match ``[a-z][a-z0-9_-]*``; a value with no key, an empty
    value or a malformed key refuses ``bad_grammar``."""
    if len(tokens) < 2 or not tokens[0] or not tokens[1]:
        raise StoreRefused("bad_grammar", "usage: decide <id> <choice> [key=value ...] [-- note]")
    ident, choice = tokens[0], tokens[1]
    pairs: list[tuple[str, str]] = []
    note_parts: list[str] = []
    in_note = False
    for token in tokens[2:]:
        if in_note:
            note_parts.append(token)
            continue
        if token == "--":
            in_note = True
            continue
        key, sep, value = token.partition("=")
        if not sep or not _KEY_RE.fullmatch(key) or not value:
            raise StoreRefused(
                "bad_grammar", f"every value is named and a key may repeat: {token!r}"
            )
        pairs.append((key, value))
    return ident, choice, pairs, " ".join(note_parts)


def resolve_decision(project, id: str) -> tuple[str, str]:
    """The cycle and bare id of ``id``: ``id@cycle`` as written; a bare id is
    sought in the open cycles and ``_standing`` (decision D9) — the one
    record of that id whose status is ``open``, else the one record; a
    settlement this clone has not published yet counts open (D1), so a bare
    id it holds resolves instead of growing a second holder; more
    than one at either level is ``ambiguous``, with the qualified ids in
    ``.choices``. Closed cycles are never searched, so a settled decision in
    a closed cycle cannot make a bare read ambiguous."""
    from .cycles import cycles_open

    if "@" in id:
        bare, _, cycle = id.partition("@")  # <id>@<cycle>, the id may hold dots
        record = read_record(_decision_path(project, cycle, bare))
        if record is None:
            raise StoreRefused("unknown", f"no decision {id!r}")
        return cycle, bare
    candidates = [record["id"] for record in cycles_open(project)]
    if "_standing" not in candidates:
        candidates.append("_standing")
    listed = unpublished_ids(project)
    for prefer_open in (True, False):
        holders: list[str] = []
        for cycle in candidates:
            record = read_record(_decision_path(project, cycle, id))
            if record is None:
                continue
            # The stored status, read through the doors' rule (D1): a
            # settlement this clone has not published yet counts as open
            # (WR-team-records-2), so a bare id it holds does not grow a
            # second holder.
            if prefer_open and record.get("status") != "open" and f"{id}@{cycle}" not in listed:
                continue
            holders.append(cycle)
        if len(holders) == 1:
            return holders[0], id
        if len(holders) > 1:
            raise DecisionRefused(
                "ambiguous",
                f"{id!r} names a decision in more than one cycle; qualify it as "
                + " or ".join(f"{id}@{cycle}" for cycle in sorted(holders)),
                choices=sorted(f"{id}@{cycle}" for cycle in holders),
            )
    raise StoreRefused("unknown", f"no decision {id!r}")


def decision_read(project, id: str) -> dict:
    """The decision record, resolving a bare id like
    :func:`resolve_decision`; ``unknown`` when there is none. The record
    comes back through :func:`_view`, the reader's door."""
    cycle, bare = resolve_decision(project, id)
    record = read_record(_decision_path(project, cycle, bare))
    if record is None:
        raise StoreRefused("unknown", f"no decision {id!r}")
    return _view(project, record, cycle, unpublished_ids(project))


def decisions_list(project, *, cycle=None, kind=None) -> list[tuple[str, dict]]:
    """Every decision record as ``(qualified id, record)``, by cycle and id.
    The records come back through :func:`_view`, the reader's door."""
    found: list[tuple[str, dict]] = []
    names = [cycle] if cycle is not None else _cycle_names(project)
    listed = unpublished_ids(project)
    for name in names:
        directory = _decisions_dir(project, name)
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("*.json")):
            # The kind is in the file's name (``<kind>.json`` or
            # ``<kind>.<subject>.json``, the one shape ``decision_open``
            # writes): a kind-filtered read is decided on the name before
            # the record is read, so a record of another kind that does not
            # read cannot take the listing down (WR-team-records-1).
            if kind is not None:
                stem = path.name[: -len(".json")]
                if not (stem == kind or stem.startswith(f"{kind}.")):
                    continue
            record = read_record(path, "decision-record")
            if record is None:
                continue
            if kind is not None and record.get("kind") != kind:
                continue
            found.append((f"{record['id']}@{name}", _view(project, record, name, listed)))
    return found


def latest_decision(project, kind: str) -> tuple[str, dict] | None:
    """The newest decision of the kind, by the records' stored places
    (:func:`order_key`, T-ORDER), not by a time."""
    found = decisions_list(project, kind=kind)
    if not found:
        return None
    found.sort(key=order_key(found))
    return found[-1]


def _readable_list(project, kind: str) -> tuple[list[tuple[str, dict]], list[str]]:
    """The kind's records that can be read, listed as :func:`decisions_list`
    lists them, with the state-relative paths of the siblings whose read
    raised ``StoreCorrupt``: one unreadable sibling is no undo of a place
    measured or of a link read from the records that can be read
    (widen-team-records-r2-C1-1). The doors keep their own fault (5.1): a
    listing asked by a reader still raises."""
    found: list[tuple[str, dict]] = []
    skipped: list[str] = []
    listed = unpublished_ids(project)
    for name in _cycle_names(project):
        directory = _decisions_dir(project, name)
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("*.json")):
            # The kind is in the file's name, as decisions_list decides it
            # before the record is read (WR-team-records-1).
            stem = path.name[: -len(".json")]
            if not (stem == kind or stem.startswith(f"{kind}.")):
                continue
            try:
                record = read_record(path, "decision-record")
            except StoreCorrupt:
                skipped.append(f"cycles/{name}/decisions/{path.name}")
                continue
            if record is None:
                continue
            if record.get("kind") != kind:
                continue
            found.append((f"{record['id']}@{name}", _view(project, record, name, listed)))
    return found, skipped


def unpublished_ids(project) -> frozenset[str]:
    """The ids in the clone record's ``sync.unpublished`` (T-SETTLE) —
    empty with team use off or without a record. ``StoreCorrupt`` from a
    record that does not read leaves, the doors' own (5.1). The one reader
    of the list, named for its callers outside the store
    (WR-team-records-13)."""
    from .claims import team_on

    if not team_on(project):
        return frozenset()
    from .clone import clone_read

    record = clone_read(project)
    listed = ((record or {}).get("sync") or {}).get("unpublished") or ()
    return frozenset(str(one) for one in listed if str(one))


def record_location(project, ident: str) -> tuple[str, str]:
    """The state-relative path of ``ident``'s record — the one the closing
    sync flushes — and its qualified id, resolved once (3.2): the pair the
    terminal settle names to the sync and checks the list by, with no path
    parsed back into an id (WR-team-records-13). The one home of the record
    path's shape: the sync's job reader takes it from here, and one
    exception class (``StoreError``, a refusal or a corrupt record among
    the store's reads) is caught. ``("", "")`` when the id does not resolve
    here."""
    try:
        cycle, bare = resolve_decision(project, ident)
    except StoreError:
        return "", ""
    return f"cycles/{cycle}/decisions/{bare}.json", f"{bare}@{cycle}"


def _view(project, record: dict, cycle: str, listed: frozenset[str]) -> dict:
    """The reader's view of a record (D1, T-SETTLE): a settlement this
    clone has not published yet reads as it was left open, marked
    ``unpublished``, so no gate, survey, route or delivery acts on it until
    the remote holds it. Nothing is stored differently; the two doors
    (:func:`decisions_list`, :func:`decision_read`) answer the view."""
    qualified = f"{record.get('id', '')}@{cycle}"
    if qualified not in listed:
        return record
    view = dict(record)
    for key in [key for key in view if key.startswith("settled")]:
        del view[key]
    view["status"] = "open"
    view["choice"] = ""
    view["values"] = {}
    view["note"] = ""
    view["unpublished"] = True
    return view


def _follows_of(record: dict) -> int | None:
    """The record's stored place (T-ORDER), ``None`` when it carries none:
    the one reader of the key (WR-team-records-13). A ``follows`` that is
    not an integer — a fetched record's odd field — is no key (5.1)."""
    follows = record.get("follows")
    if isinstance(follows, int) and not isinstance(follows, bool):
        return follows
    return None


def order_key(pairs):
    """The sort key of one ``(qualified id, record)`` pair of ``pairs``, by
    the record's stored place (D4, T-ORDER): ``(1, follows, id)`` for a
    record carrying an integer ``follows``, ``(0, opened, id)`` for one
    without — an older record of a single clone. Times order only what no
    link orders (D5); the qualified id breaks a tie."""
    def key(pair):
        qualified, record = pair
        follows = _follows_of(record)
        if follows is not None:
            return (1, follows, str(qualified))
        return (0, str(record.get("opened", "") or ""), str(qualified))
    return key


def order_problem(project, kind: str) -> list[str]:
    """The qualified ids sharing the greatest ``follows`` of the kind, when
    more than one: the ``decision_order`` problem (D4 — two records at the
    greatest place, neither is the latest). Empty when the kind's order has
    one head, and when no record of the kind carries the key."""
    places: dict[int, list[str]] = {}
    for qualified, record in decisions_list(project, kind=kind):
        follows = _follows_of(record)
        if follows is not None:
            places.setdefault(follows, []).append(qualified)
    if not places:
        return []
    heads = places[max(places)]
    return heads if len(heads) > 1 else []


def _spec_link(qualified: str, follows: int | None) -> str:
    """The link as it is stored: ``<id>@<cycle>:<follows>``, or
    ``<id>@<cycle>-`` without the key — the writer's half of the one grammar
    :func:`parse_spec_link` reads (T-ORDER, WR-team-records-5)."""
    return f"{qualified}:{follows}" if follows is not None else f"{qualified}-"


#: The grammar of a stored ``spec`` link (T-ORDER, 5.1; the ruling of
#: WR-team-records-C2-2): fully matched, ASCII digits only.
_SPEC_LINK = re.compile(r"(.+)@([^@:]+)(?::([0-9]+)|-)\Z")


def parse_spec_link(value) -> tuple[str, str, int | None] | None:
    """The one total reader of a ``spec`` link (T-ORDER, 5.1): the empty
    link, ``("", "", None)``, for the str ``''`` alone; the
    ``(id, cycle, follows)`` of ``<id>@<cycle>:<follows>`` for a str that
    fully matches the grammar — ``None`` follows for the ``<id>@<cycle>-``
    form, ASCII digits only — and no key (``None``) for anything else,
    non-str values included, so that no value raises. The inverse of
    :func:`_spec_link`, the writer's half (WR-team-records-5;
    WR-team-records-C2-2)."""
    if not isinstance(value, str):
        return None
    if value == "":
        return ("", "", None)
    match = _SPEC_LINK.fullmatch(value)
    if match is None:
        return None
    follows = match.group(3)
    return match.group(1), match.group(2), int(follows) if follows is not None else None


def _readable_spec_in_force(project) -> tuple[str, list[str]]:
    """:func:`spec_in_force` measured over the ``spec`` records that can be
    read, with the paths of the siblings it skipped
    (widen-team-records-r2-C1-1)."""
    readable, skipped = _readable_list(project, "spec")
    if not readable:
        return "", skipped
    readable.sort(key=order_key(readable))
    qualified, record = readable[-1]
    if record.get("status") != "approved":
        return "", skipped
    return _spec_link(qualified, _follows_of(record)), skipped


def spec_in_force(project) -> str:
    """The link of the ``spec`` decision in force (T-ORDER): of the latest
    ``spec`` decision, when stored ``approved``, ``<id>@<cycle>:<follows>``
    — ``-`` without the key — and ``""`` otherwise. A spec record that does
    not read is no measure's undo: the link is read from the records that
    can be read (widen-team-records-r2-C1-1)."""
    link, _skipped = _readable_spec_in_force(project)
    return link


def _not_open_message(id: str, record: dict) -> str:
    """The ``not_open`` refusal (M-SETTLED): a record the remote holds
    settled names the choice, the time, the person and the clone, in the
    one sentence — the rule's and the terminal's refusal carry this
    message, so the settlement is told once
    (WR-team-records-13)."""
    base = f"{id!r} is {record.get('status')}, not open"
    if not record.get("settled"):
        return base
    facts = f"It was settled {record.get('choice', '') or '?'} at {record.get('settled')}"
    if record.get("settled_by_person"):
        facts += f" by {record['settled_by_person']}"
    if record.get("settled_on"):
        facts += f" on clone {record['settled_on']}"
    return f"{base}. {facts}"


def _release_hub_head(project) -> str | None:
    """The hub head of a release decision's project (RESOLUTIONS-hub.md P2):
    ``SH.head_of(SH.hub_heads(...))``, or ``None`` when the project is no
    hub or its configuration does not load — the caller takes today's
    statements then. A member whose head cannot be measured raises
    ``HubError``/``GitError``: answered as the empty head, which is every
    digest's other — the decision reads stale, never approved."""
    from ..hub import HubError, is_hub
    from ..config import ConfigError, load
    from ..state.gitrun import GitError
    from .store import StoreError, root_of

    try:
        root = root_of(project)
    except StoreError:
        return None
    try:
        config = load(Path(root) / ".factory" / "factory.toml")
    except (ConfigError, OSError):
        return None  # a configuration that does not load: today's statements
    if not is_hub(config):
        return None
    try:
        from .hub import head_of, hub_heads

        return head_of(hub_heads(root, config))
    except (HubError, ConfigError, GitError):  # RH P2.1, P1: exactly these
        return ""  # a member that is not measured: stale, never approved


def _stale(project, record: dict) -> bool:
    """Whether what the decision approves has changed since it was opened.

    A ``spec`` decision covers the current specification file set, not the
    list it stored: a contract added after the approval stales it, and a
    covered file deleted since reads as stale too, never as a missing-file
    refusal. A ``release`` decision is stale when its ``ref`` no longer
    names the commit it bound, cannot be read, or is missing (decision D4);
    the stored status stays ``approved`` when the ref moves on — only the
    read settles and the reads of :func:`decision_status` see ``stale``.
    Every other kind digests exactly the files it stored.
    """
    if record.get("kind") == "release":
        # RESOLUTIONS-hub.md P2, first statement: at a hub the decision is
        # measured by the one hub head over every member — the digest the
        # verify close wrote. A configuration that does not load, and a
        # single project, take the statements below unchanged.
        hub_head = _release_hub_head(project)
        if hub_head is not None:
            return hub_head != str(record.get("digest", "") or "")
        ref = record.get("ref", "")
        if not ref:
            return True
        from .digests import release_digest

        try:
            current = release_digest(project, ref)
        except StoreRefused:
            return True
        return current != record.get("digest", "")
    if record.get("kind") == "spec":
        from .digests import spec_digest

        try:
            current, files = spec_digest(project)
        except StoreRefused:
            return True  # a file of the set is gone: stale, not an error
        stored = record.get("digest", "")
        if not stored and not files:
            return False  # nothing was bound and the set is empty
        return current != stored
    if not record.get("files"):
        return False
    from .digests import digest

    try:
        current = digest(record["files"], root=root_of(project))
    except StoreRefused:
        return True
    return current != record.get("digest", "")


def decision_status(project, id: str) -> str:
    """The stored status of the decision — or ``stale`` when that is ``open``
    or ``approved`` and the kind's digest no longer matches (topic digests)."""
    record = decision_read(project, id)
    status = record.get("status", "")
    if status in ("open", "approved") and _stale(project, record):
        return "stale"
    return status


def spec_approved(project) -> tuple[bool, str]:
    """The one meaning of "the specification is approved": the latest ``spec``
    decision reads ``approved`` and its digest still matches. Two ``spec``
    decisions at the greatest place share the newest position and neither is
    the latest (D4): the answer is ``False`` with the problem's ids."""
    problem = order_problem(project, "spec")
    if problem:
        return False, "the newest place is shared: " + ", ".join(sorted(problem))
    latest = latest_decision(project, "spec")
    if latest is None:
        return False, "no spec decision"
    qualified, _record = latest
    status = decision_status(project, qualified)
    if status != "approved":
        return False, status
    return True, ""


def decision_open(
    project,
    *,
    cycle: str,
    kind: str,
    packet: str,
    subject: str = "",
    digest: str = "",
    files=(),
    reason: str = "",
    dependencies=(),
    accepted=(),
    ref: str = "",
    skips: bool = False,
    now: str | None = None,
) -> dict:
    """Write the ``open`` record and the packet, replacing that id's record.
    Refuses ``bad_kind``, ``bad_reason`` (a blocked decision carries one of
    the four reasons), ``bad_digest`` (a ``release`` decision needs the ref
    it binds to and the whole commit id as its digest) and ``over_cap``. The
    packet goes first, through the temporary directory and a replace; the
    record is the commit point, so a kill between the two writes leaves no
    open decision without a packet. A sibling of the kind whose record does
    not read stops no opening: the answer names the skipped paths under
    ``unreadable_siblings``, a key the stored record does not carry
    (widen-team-records-r2-C1-1)."""
    from .digests import COMMIT_ID_RE, RELEASE_REF_RE
    from .store import locked, now as now_stamp, write_via_tmp

    if kind not in KINDS:
        raise StoreRefused("bad_kind", f"{kind!r} is not one of the nine kinds")
    if kind == "blocked":
        if not reason:
            raise StoreRefused("bad_reason", "a blocked decision carries its reason")
        if reason not in BLOCKED_REASONS:
            raise StoreRefused(
                "bad_reason",
                "a blocked decision's reason is one of "
                + ", ".join(BLOCKED_REASONS),
            )
    if kind == "release" and (
        not ref
        or ".." in ref
        or not RELEASE_REF_RE.fullmatch(ref)
        or not COMMIT_ID_RE.fullmatch(str(digest or ""))
    ):
        # Checked before anything is written: a refused decision leaves no
        # packet behind (plan records-locks 3.2).
        raise StoreRefused(
            "bad_digest",
            "a release decision needs ref=<a refs/ name> and the whole commit id it names "
            "as its digest",
        )
    ident = kind if not subject else f"{kind}.{subject}"
    safe_segment(cycle)
    safe_segment(ident)  # id and subject are path segments: traversal refuses here
    record = {
        "id": ident,
        "kind": kind,
        "status": "open",
        "choice": "",
        "values": {},
        "note": "",
        "digest": digest,
        "opened": now or now_stamp(),
    }
    if reason:
        record["reason"] = reason
    if skips:
        # ORCH-206: the decision's detail marked its blocked step one the
        # script may leave out (an optional environment check). Nothing on
        # the base sets it yet; the field is the marker the packet and the
        # settle refusal read.
        record["skips"] = True
    if files and kind != "spec":
        # A spec decision stores no files (co-spec-state-C1-3): the
        # specification set of a mid-sized project passes the record's cap,
        # and nothing reads the list — the digest's own file set is the
        # truth (records/decision.md).
        record["files"] = list(files)
    if accepted:
        record["accepted"] = list(accepted)
    if dependencies:
        record["dependencies"] = list(dependencies)
    if ref:
        record["ref"] = ref
    # The place is measured and the record written inside ``flush.lock``
    # (WR-team-records-3): two concurrent opens read each other's record
    # and take the same place when the measuring races the write.
    with locked(project, "flush.lock"):
        unreadable = _place(project, kind, subject, record)
        directory = _decision_path(project, cycle, ident).parent
        packet_path = directory / f"{ident}.md"
        data = packet.encode("utf-8")
        if len(data) > PACKET_CAP:
            raise StoreRefused("over_cap", f"packet {packet_path.name} is {len(data)} bytes")
        directory.mkdir(parents=True, exist_ok=True)
        write_via_tmp(packet_path, data)
        write_record(
            _decision_path(project, cycle, ident), record, cap=RECORD_CAP,
            schema="decision-record",
        )
    if unreadable:
        # A line of the opening's answer, not of the stored record: the
        # paths of the siblings the place and the link were measured over
        # without (widen-team-records-r2-C1-1).
        answer = dict(record)
        answer["unreadable_siblings"] = unreadable
        return answer
    return record


def _normalise(values) -> dict[str, str]:
    """The pair list or mapping as the record stores it; a repeated key is
    stored as its values joined by one space (decision D9)."""
    if isinstance(values, dict):
        return {str(key): str(value) for key, value in values.items()}
    joined: dict[str, str] = {}
    for key, value in values:
        key, value = str(key), str(value)
        joined[key] = f"{joined[key]} {value}" if key in joined else value
    return joined


def settle_decision(
    project,
    id: str,
    choice: str,
    values,
    note: str,
    session_id: str,
    *,
    settled_by: str | None = None,
    now: str | None = None,
    person: str | None = None,
    clone: str | None = None,
) -> dict:
    """Settle the decision: write the record, then the request the two
    settlement choices owe (a fault of that write leaves the record
    standing).

    Refuses in this order: ``unknown``, ``ambiguous``, ``unpublished``
    (T-SETTLE: a decision this clone has settled and not published yet),
    ``not_open``, ``stale``, ``bad_choice`` (listing the kind's choices,
    and raised too when the record's reason does not allow the choice),
    ``bad_key``, ``note_required`` (a choice that carries a note),
    ``not_built``; on a team clone then
    ``no_identity`` (T-WHO), then the refusal of a settle check
    (:data:`SETTLE_CHECKS`: F-APPROVE's row, then the capped close's
    ``note_required``, ORCH-712, then the waive's open-word row,
    ORCH-562, then the fast-route spec-gap ``amend``'s row, ORCH-944), and
    ``bad_name`` last (an ``open-spike``
    name that is not a spike name) — the two writes follow it
    (WR-team-records-11).
    The read-modify-write holds ``flush.lock``
    (decision D1). A settlement whose record write is refused or faults
    takes its id back out of the list under the same lock; the id stays
    listed only where the store already holds the settlement or cannot be
    read (ORCH-572, widen-team-handoff-r4-C1-2;
    co-final-product-48-C2-1): the list names no settlement the store
    answers it does not hold (a record that cannot be read keeps its
    listing, and the sweep and the next sync decide), and a kill between
    the two writes stays the sweep's to take out (5.2). ``settled_by``
    defaults to ``session`` with a session id, else ``terminal``.
    ``person`` and ``clone`` name who settled and
    from which clone (T-WHO); ``None`` asks :func:`who`. Both are stored,
    and the settlement listed, only with team use on: a solo project's
    settle stores neither field nor list (WR-team-records-10).
    """
    from .store import locked, now as now_stamp

    cycle, bare = resolve_decision(project, id)
    path = _decision_path(project, cycle, bare)
    with locked(project, "flush.lock"):
        record = read_record(path, "decision-record")
        if record is None:
            raise StoreRefused("unknown", f"no decision {id!r}")
        listed = unpublished_ids(project)
        if f"{bare}@{cycle}" in listed:
            raise StoreRefused(
                "unpublished",
                UNPUBLISHED_MESSAGE.format(id=f"{bare}@{cycle}", state=_sync_state(project)),
            )
        if record.get("status", "") != "open":
            raise StoreRefused("not_open", _not_open_message(id, record))
        if _stale(project, record):
            raise StoreRefused("stale", f"what {id!r} approves has changed since it was opened")
        if record.get("kind") not in KINDS:
            raise StoreRefused("bad_kind", f"{record.get('kind')!r} is not one of the nine kinds")
        kind_choices = _choices_of(record["kind"])
        by_verb = {choice.verb: choice for choice in kind_choices}
        picked = by_verb.get(choice)
        if picked is None:
            raise DecisionRefused(
                "bad_choice",
                f"{choice!r} is not a choice of {record['kind']}",
                choices=[c.verb for c in kind_choices],
            )
        if picked.reasons and record.get("reason", "") not in picked.reasons:
            raise DecisionRefused(
                "bad_choice",
                f"{choice} is available only to a decision opened with the reason "
                + " or ".join(sorted(picked.reasons))
                + f"; this one carries {record.get('reason', '')!r}",
                choices=[c.verb for c in kind_choices],
            )
        if picked.verb == "skip" and not record.get("skips", False):
            # ORCH-206: `skip` is listed only for a blocked step the script
            # may leave out — an optional environment check. The marker is
            # the decision record's `skips` field, written when the decision
            # is opened from a detail that carries it; no step record of the
            # base marks a step so, and the refusal is the packet's own words
            # (the packet lists skip for no blocked decision).
            raise DecisionRefused(
                "bad_choice",
                "skip is available only to a blocked step the script may leave "
                "out, and no step of this decision carries that mark",
                choices=[c.verb for c in kind_choices],
            )
        stored_values = _normalise(values)
        if not isinstance(values, dict):
            seen_counts: dict[str, int] = {}
            for key, _value in values:
                seen_counts[str(key)] = seen_counts.get(str(key), 0) + 1
            for key, count in seen_counts.items():
                if count > 1 and picked.keys.get(key) != _REPEAT:
                    raise StoreRefused("bad_key", f"{key!r} may not repeat on {choice}")
        for key in stored_values:
            if key not in picked.keys:
                raise StoreRefused(
                    "bad_key", f"{key!r} is not a key of {choice}; the line shows {picked.keys}"
                )
        for key, allowed in picked.values.items():
            if key in stored_values and stored_values[key] not in allowed:
                raise StoreRefused(
                    "bad_key",
                    f"{key} must be one of " + ", ".join(allowed)
                    + f"; got {stored_values[key]!r}",
                )
        for key, mode in picked.keys.items():
            if mode in (_REQUIRED, _REPEAT) and key not in stored_values:
                raise StoreRefused("bad_key", f"{choice} needs {key}=<value>")
        if picked.any_of and not any(key in stored_values for key in picked.any_of):
            raise StoreRefused(
                "bad_key",
                f"{choice} needs at least one of " + ", ".join(sorted(picked.any_of)),
            )
        if picked.note_required and not note:
            raise StoreRefused("note_required", f"{choice} carries a note: {choice} -- <text>")
        if not picked.built:
            raise StoreRefused(
                "not_built", f"{choice} is not built yet; the slice leaves it out (decision D10)"
            )
        # Who settles, asked of git (T-WHO, D3) — refused before anything is
        # written. The identity is read from git itself, with no network.
        # With team use off the settle stores neither field nor list (3.1
        # promises the list to a team clone; WR-team-records-10): a solo
        # project is refused nothing for want of an identity.
        team = team_use_on(project)
        if team:
            if person is None or clone is None:
                asked = who(project)
                person = asked[0] if person is None else person
                clone = asked[1] if clone is None else clone
            if not person:
                raise StoreRefused("no_identity", NO_IDENTITY_MESSAGE)
        stamp = now or now_stamp()
        # Who settles, on the record the rows are handed — no new argument
        # of a row, whose signature the rows share: the importer's own
        # settle (``settled_by import``, the (N1)(i) measure) is judged by
        # no gate of a person's approval. Both ride as transients of the
        # record dict, taken back before the record is written: who settles
        # is assigned in the stored record after the checks, as it always
        # was, so the record's keys keep the stored order
        # (ORCH-1155; co-final-product-190-r2-C1-2).
        record[_ID_AS_TYPED_KEY] = id
        record[_WHO_SETTLES_KEY] = settled_by or ("session" if session_id else "terminal")
        try:
            _settle_checks(project, cycle, record, choice, stored_values, note, now=stamp)
        finally:
            record.pop(_ID_AS_TYPED_KEY, None)
            record.pop(_WHO_SETTLES_KEY, None)
        # The request the two settlement choices owe (P3OPS-14 part 1): the
        # wants are judged before the record is written — an open-spike name
        # that is not a spike name refuses ``bad_name`` and nothing is
        # written — and the request itself is written after it, so a fault
        # of the sync leaves the settlement standing and the next
        # ``requests_reconcile`` writes the request (D3).
        from . import requests as requests_store

        requests_store.settlement_wants(record["kind"], choice, stored_values)
        record["status"] = picked.status
        record["choice"] = choice
        record["values"] = stored_values
        record["note"] = note
        record["settled"] = stamp
        record["settled_by"] = settled_by or ("session" if session_id else "terminal")
        record["settled_by_session"] = session_id or ""
        if team:
            record["settled_by_person"] = person
            record["settled_on"] = clone
            # The list, then the record (5.2): a kill between the two writes
            # leaves an id whose file is the remote's, which the next sweep
            # takes out.
            listed_before = f"{bare}@{cycle}" in listed
            _list(project, cycle, bare)
            try:
                write_record(path, record, cap=RECORD_CAP, schema="decision-record")
            except BaseException:
                # ORCH-572, widen-team-handoff-r4-C1-2: a refused or faulted
                # record write takes the settlement's id back out of the
                # list under the same lock, so the list names no settlement
                # the store answers it does not hold (a record that cannot
                # be read keeps its listing, and the sweep and the next sync
                # decide). The ``unpublished`` refusal at the head of this
                # function lets no listed id reach this line today, so
                # ``not listed_before`` is a guard only. The take-back is
                # decided by what the store holds, not by the exception's class
                # (co-final-product-48-C1-1): the hook's deadline and a
                # KeyboardInterrupt land at the next bytecode and can land
                # after os.replace has put the settled record in place —
                # there the record IS the settlement, the id stays listed,
                # and every reader treats the decision as open until the
                # sync publishes it (T-SETTLE). The kill's world above is
                # unchanged: no write, no take-back, the sweep decides.
                if not listed_before and not _stored_settlement(path, record):
                    _delist(project, cycle, bare)
                raise
        else:
            write_record(path, record, cap=RECORD_CAP, schema="decision-record")
        try:
            requests_store.settlement_sync(project, cycle, record)
        except StoreError:  # D3: the record stands; the request follows
            pass
        return record


# --------------------------------------------------------- the team half ---
# Who settles (T-WHO), the unpublished list and its sweep (T-SETTLE), the
# settle checks (RR P1) and the stored order (T-ORDER).


def team_use_on(project) -> bool:
    """Whether team use is on for ``project`` (the claims store's one
    reader, read and not retyped)."""
    from .claims import team_on

    return team_on(project)


def who(project) -> tuple[str, str]:
    """The person and the clone of the acting clone (T-WHO): the identity
    line of ``preflight.run(..., network=False)`` — the identity git itself
    stamps, with no network call (D3) — and the clone record's ``id``.
    ``("", "")`` with team use off, without a readable record, and when git
    gives no identity, which the settle refuses ``no_identity``."""
    if not team_use_on(project):
        return ("", "")
    person = _identity_line(project)
    clone = ""
    try:
        from .clone import clone_read

        record = clone_read(project)
        clone = str(record.get("id", "")) if record else ""
    except (StoreError, OSError, ValueError, TypeError):
        clone = ""
    return (person, clone)


def _identity_line(project) -> str:
    """The preflight's identity line: the person git stamps on a commit
    made here, ``""`` when the line refuses or the configuration file
    cannot be read. A configuration that is there but does not load raises
    as itself — that is not a missing identity
    (WR-team-records-13)."""
    from ..config import load as load_config
    from .preflight import run as run_preflight

    try:
        config = load_config(root_of(project) / ".factory" / "factory.toml")
    except OSError:
        return ""
    report = run_preflight(project, config, network=False)
    line = next(
        (one for one in report.get("lines", ()) if one.get("id") == "identity"), {}
    )
    if line.get("status") != "ok":
        return ""
    return str(line.get("message", ""))


def _sync_state(project) -> str:
    """The clone record's sync state, for the ``unpublished`` sentence;
    ``""`` without a readable record."""
    try:
        from .clone import clone_read

        record = clone_read(project)
    except (StoreError, OSError, ValueError, TypeError):
        return ""
    return str(((record or {}).get("sync") or {}).get("state", "") or "")


def _list(project, cycle: str, bare: str) -> None:
    """List ``<bare>@<cycle>`` in the clone record's ``sync.unpublished``
    (T-SETTLE), under ``flush.lock`` — the caller's, re-entered. The write
    of the record follows it (5.2)."""
    from .clone import clone_update

    qualified = f"{bare}@{cycle}"

    def mutate(record: dict) -> None:
        listed = record.setdefault("sync", {}).setdefault("unpublished", [])
        if qualified not in listed:
            listed.append(qualified)

    clone_update(project, mutate)


def _delist(project, cycle: str, bare: str) -> None:
    """Take ``<bare>@<cycle>`` back out of the clone record's
    ``sync.unpublished`` (ORCH-572, widen-team-handoff-r4-C1-2), under
    ``flush.lock`` — the caller's, re-entered. The settle's record write did
    not complete, so the list must not name the settlement: the ``unpublished``
    refusal, ``vsdd status`` and the briefing would otherwise name one. The
    other ids the list holds stay; a no-op when the record names no list."""
    from .clone import clone_update

    qualified = f"{bare}@{cycle}"

    def mutate(record: dict) -> None:
        sync = record.get("sync")
        if not isinstance(sync, dict):
            return
        listed = sync.get("unpublished")
        if not isinstance(listed, list):
            return
        sync["unpublished"] = [one for one in listed if one != qualified]

    clone_update(project, mutate)


def _stored_settlement(path, record: dict) -> bool:
    """Whether the record at ``path`` already is the settlement ``record``
    (co-final-product-48-C1-1): the settled record the write put in place,
    status and stamp alike. ``True`` also when the record cannot be read at
    that instant (co-final-product-48-C2-1): what cannot be read keeps its
    listing, as on the base, and the write's own exception — never a read
    error — leaves the settle. ``False`` when the store answers and holds
    something else — another state (the open record a refused write left)
    or no record at all — so the caller takes the settlement's id back out
    of the list."""
    # co-final-product-48-C2-1: a read that fails for any reason — the
    # store's own error, a raw error of the file system, bytes that do not
    # decode, a record too deep for the json reader — takes no id out of
    # the list: the settlement stands, the list keeps it, and the sweep and
    # the next sync decide, as on the base. The catch is wide by the
    # ruling's measure — whatever class the read fails with, the write's
    # own exception, not the read's, leaves the settle.
    try:
        stored = read_record(path, "decision-record")
    except Exception:
        return True
    if not isinstance(stored, dict):
        return False
    return (
        stored.get("status") == record.get("status")
        and stored.get("settled") == record.get("settled")
    )


#: The settle checks (RR P1): rows ``"module:function"``, run in table order
#: by :func:`_settle_checks` after the ``not_built`` check and before
#: anything is written, inside the lock the settle holds. F-APPROVE's row
#: judges ``flags`` on a ``spec`` approval and ``until`` on the reject of a
#: flag's removal (D31-4).
# >>> settle checks
SETTLE_CHECKS: tuple[str, ...] = (
    "vsdd.flags.lifecycle:settle_check",
    "vsdd.state.decisions:_cap_note_settle_check",
    "vsdd.state.decisions:_waive_open_settle_check",
    "vsdd.state.requests:fast_route_amend_check",
)
# <<< settle checks


def _settle_checks(
    project, cycle: str, record: dict, choice: str, values: dict, note: str, *, now: str
) -> None:
    """Run :data:`SETTLE_CHECKS` in table order (RR P1). A row passes by
    returning and refuses by raising a :class:`StoreError`, which leaves as
    raised; one that cannot be run — a pointer that does not resolve, or a
    row raising anything else — refuses ``settle_check_broken`` and nothing
    is written. This and :func:`published` are the module's only broad
    ``except`` (5.1)."""
    for pointer in SETTLE_CHECKS:
        module, _, function = str(pointer).partition(":")
        try:
            fn = getattr(import_module(module), function)
        except (ImportError, AttributeError, ValueError) as exc:
            raise StoreRefused("settle_check_broken", f"{pointer}: {exc!r}") from exc
        if not callable(fn):
            raise StoreRefused("settle_check_broken", f"{pointer}: not a callable")
        try:
            fn(project, cycle, record, choice, values, note, now=now)
        except StoreError:
            raise
        except Exception as exc:
            raise StoreRefused(
                "settle_check_broken", f"{pointer}: {type(exc).__name__}: {exc}"
            ) from exc


#: The decision kinds whose close runs a review loop and can therefore stop
#: at its cap (ORCH-712): the specification's decision the ``spec``,
#: ``feature`` and ``ingest`` frames open, the plan's the ``plan`` frame
#: opens. No other kind's close is judged by a verdict.
CAP_NOTE_KINDS = ("spec", "plan")

#: The key the settle rides the id as the person typed it on, for the
#: refusal's line (ORCH-1155): a transient of the record dict the rows are
#: handed, taken back before the record is written — no field of the
#: record, no new argument of a row. Read by
#: :func:`_cap_note_settle_check` alone.
_ID_AS_TYPED_KEY = "_id_as_typed"

#: The key the settle rides who settles on, beside ``_ID_AS_TYPED_KEY``:
#: the same transient, read by :func:`_cap_note_settle_check` for the
#: importer's own settle. The stored assignment of ``settled_by`` stands
#: where it always stood, after the checks, so the record's stored keys
#: keep the order the base wrote (co-final-product-190-r2-C1-2).
_WHO_SETTLES_KEY = "_who_settles"


def _cap_opening_workflows(kind: str) -> tuple[str, ...]:
    """The workflows whose close can open a bare decision of ``kind``
    (:func:`vsdd.state.surveys.multi.decision_kind`,
    :func:`vsdd.state.surveys.ingest.decision_kind`, the frames'
    ``decision``): for a ``spec`` decision the ``spec``, ``feature`` and
    ``ingest`` frames, for a ``plan`` decision the ``plan`` frame. It is
    the set the gate reads where the close that opened the decision cannot
    be told (ORCH-1153); the hub's ``multi`` runs no review of its own, so
    it contributes nothing and is not read."""
    if kind == "plan":
        return ("plan",)
    if kind == "spec":
        return ("spec", "feature", "ingest")
    return ()


def _cap_opens_bare(run: dict, kind: str) -> bool:
    """Whether the run record's close can open a bare decision of ``kind``:
    for a ``spec`` decision the ``spec`` and ``feature`` frames, the
    ``ingest`` frame with no subject (a reference ingest closes with no
    decision) and the ``multi`` where the run record holds the amendment
    (the hub's amendment close, :func:`vsdd.state.surveys.multi.decision_kind`);
    for a ``plan`` decision the ``plan`` frame."""
    workflow = str(run.get("workflow", "") or "")
    if kind == "plan":
        return workflow == "plan"
    if kind == "spec":
        if workflow in ("spec", "feature"):
            return True
        if workflow == "ingest":
            return not str(run.get("subject", "") or "")
        if workflow == "multi":
            return bool(run.get("amendment"))
    return False


def _cap_opening_runs(project, cycle: str, kind: str, record: dict) -> list[dict]:
    """The runs of the decision's cycle whose close can open a bare decision
    of the record's kind, live when the decision opened (ORCH-1153, ruling
    way (a)): the close behind a decision is the run that was live then, by
    the run and decision records alone — never a proxy of the cycle's kind.
    Live: the run started before the record's ``opened`` and had not ended,
    or ended in that second or later — the stamps are whole seconds, so
    both ends of the comparison count. A run whose close opened the
    decision is its own answer: the frames' close opens the decision and
    ends the run in one close, the one order every real close stands in."""
    opened = str(record.get("opened", "") or "")
    found: list[dict] = []
    from .runs import runs_list

    for run in runs_list(project, live=None):
        if str(run.get("cycle", "")) != str(cycle):
            continue
        if not _cap_opens_bare(run, kind):
            continue
        if str(run.get("start", "") or "") > opened:
            continue
        ended = str(run.get("ended", "") or "")
        if ended and ended < opened:
            continue
        found.append(run)
    return found


def _frame_loop_reads(project, workflow: str, subject: str = ""):
    """Every review loop of one judged frame, read as the close's packet
    prints it and :func:`_cap_review_state` counts it — one function, not a
    copy: :func:`vsdd.state.surveys.packet.review_loops` yields the loops
    with the one subject rule's ``(read at, waivers at)``
    (:func:`vsdd.state.surveys.row_stages._judge_subject`), each loop's
    verdict is read through :func:`vsdd.state.verdicts.verdict`, and the
    loop's walled set — read only where the loop holds an open or advisory
    finding, the packet's own economy — is
    :func:`vsdd.state.verdicts.rebuilt`'s. Yields ``(loop, read_at,
    waivers_at, verdict, walled)`` in table order. A fault of a read leaves
    as raised, as every reader here."""
    from types import SimpleNamespace

    from . import verdicts
    from .surveys import packet as packet_mod

    frame = import_module(f".surveys.{workflow}", __package__).FRAME
    ctx = SimpleNamespace(frame=frame, subject=subject)
    for loop, read_at, waivers_at in packet_mod.review_loops(ctx):
        verdict = verdicts.verdict(project, read_at, workflow=workflow,
                                   waivers_from=waivers_at)
        open_there = any(verdict.get(position)
                         for position in ("blocking", "deferred", "advisory"))
        walled = (
            set(verdicts.rebuilt(project, read_at, workflow=workflow).get("walled") or [])
            if open_there else set())
        yield loop, read_at, waivers_at, verdict, walled


def _cap_review_state(project, workflow: str) -> tuple[bool, int, bool]:
    """The review state of one close's workflow: ``(whether its review
    stopped at its cap, the blocking findings it left open, whether the read
    could measure)`` — the count
    the packet's summary names (:func:`vsdd.state.surveys.packet.close_review`),
    read the same way: each loop :func:`vsdd.state.surveys.packet.review_loops`
    yields for the frame — the unit's own at the subject its records carry
    with the decision unit's waivers, a fixed loop at its subject — read
    through :func:`vsdd.state.verdicts.verdict`; a loop whose outcome is not
    ``converged`` and whose reason is ``cap`` names the cap, and its
    blocking findings count toward the total. A loop whose verdict answers
    ``failed``/``no_result`` while that loop's own review records stand is a
    read that cannot measure — the empty verdict over records that are
    there (two cycles open among them: while a second cycle stands open the
    gate's items cannot pick a cycle). It is never a pass and never a fault
    of the read: the read is reported unmeasured and the caller answers it
    as the untold ask (co-final-product-190-r2-C2-1, the ruling's (K1)).
    A finding the person waived
    is not open: the verdict is read with the waivers, as the packet reads
    it. Making this and the packet's summary one function is a rider for
    after fix-stuck-packet-wall is stacked (the ruling's D1); the loops'
    shared read is :func:`_frame_loop_reads`."""
    from . import steps

    at_cap = False
    capped = 0
    for _loop, read_at, _waivers_at, verdict, _walled in _frame_loop_reads(
            project, workflow):
        records_stand = bool(
            steps.steps_list(project, workflow=workflow, subject=read_at))
        outcome = str(verdict.get("outcome", "") or "")
        if outcome == "converged":
            continue
        if (outcome == "failed" and str(verdict.get("reason", "") or "") == "no_result"
                and records_stand):
            return False, 0, False
        blocking = len(verdict.get("blocking") or [])
        if outcome == "blocked" and str(verdict.get("reason", "") or "") == "cap":
            at_cap = True
            capped += blocking
    return at_cap, capped, True


def _cap_ran_review(project, run: dict, workflow: str) -> bool:
    """Whether the candidate run stored review records of its own frame: the
    told close counts only the review records its own run stored (ORCH-1153,
    the ruling's (N1)(ii)) — the frames' close runs its review and stores its
    records under the run before the decision opens, so a candidate with no
    step record of the frame's loop ran no review, and the gate holds
    nothing: the settle step's reopen of a stale specification, opened while
    its survey's run is live, is such a close."""
    from . import steps

    return bool(steps.steps_list(project, str(run.get("id", "") or ""),
                                 workflow=workflow))


def _cap_packet_reopened(project, cycle: str, record: dict) -> bool:
    """Whether the decision's own packet is the settle step's reopen packet
    (ORCH-1153, the ruling's (N1)(ii)): the re-approval of a specification
    whose files changed is opened by
    :func:`vsdd.state.surveys.settle.reopen_stale_spec`, whose packet prints
    no verdict of any review, so the gate holds nothing against its
    re-approval. The packet's head sentence is read from the packet file
    beside the record, by the sentence's one name
    (:data:`vsdd.state.surveys.settle.REOPEN_PACKET_HEAD`, the builder's
    own; co-final-product-190-r2-C2-3); where the file cannot be read
    the close is judged as any other."""
    from .surveys.settle import REOPEN_PACKET_HEAD

    path = _decision_path(project, str(cycle), str(record.get("id", "")))
    try:
        head = path.with_suffix(".md").read_text(encoding="utf-8")[:512]
    except (OSError, ValueError):
        return False
    return REOPEN_PACKET_HEAD in head


def _cap_verdict_state(project, cycle: str, record: dict) -> tuple[bool, int, bool,
                                                                    bool]:
    """The close's verdict state behind the decision ``record``:
    ``(whether a review stopped at its cap, the blocking findings left
    open, whether the close was told, whether the read could measure)``.
    The cycle's record is read first
    where the cycle is a named one: a record that cannot be read is the
    store's own error, one that is absent is refused
    ``unknown_cycle`` as the store tells it, never read as the standing
    cycle (co-final-product-190-r2-C1-1). The close is the run of the
    decision's cycle that was live when the decision opened
    (:func:`_cap_opening_runs`); exactly one, it answers with its own
    workflow's review, the review records its own run stored
    (:func:`_cap_ran_review`): a ``multi`` run answers no review at all —
    the hub's synthesis runs no loop of its own — and a run that stored no
    step record of its frame ran no review, so the gate holds nothing there
    too. The decision's packet is read first of all: the reopen packet
    prints no verdict (:func:`_cap_packet_reopened`, the ruling's (N1)(ii)),
    and its re-approval is not asked.
    Where no such run or more than one stands (a record written before a
    run stood, a cycle whose runs are gone, two in one second) the approval
    is never silent: the review of every workflow that could have closed
    there is read, and where one of them names the cap with one or more
    open the gate asks for the note — the count of every capped read
    summed, the close having not been told, and ``told`` ``False`` so the
    refusal says so; where none does, the approve is the base's. Where a
    read cannot measure — the loop's verdict answers
    ``failed``/``no_result`` while its review records stand, two cycles
    open among them — the state is handed on unmeasured (``measured``
    ``False``, no count read) and the caller answers it as the untold ask
    (co-final-product-190-r2-C2-1, the ruling's (K1)). A fault of
    a read leaves as raised (:func:`_settle_checks`): never a pass."""
    kind = str(record.get("kind", "") or "")
    if str(cycle) != "_standing":
        from .cycles import cycle_read

        if cycle_read(project, str(cycle)) is None:
            raise StoreRefused("unknown_cycle", f"no cycle {cycle!r}")
    if _cap_packet_reopened(project, str(cycle), record):
        return False, 0, True, True
    candidates = _cap_opening_runs(project, cycle, kind, record)
    if len(candidates) == 1:
        workflow = str(candidates[0].get("workflow", "") or "")
        if workflow == "multi" or not _cap_ran_review(project, candidates[0],
                                                      workflow):
            return False, 0, True, True
        at_cap, capped, measured = _cap_review_state(project, workflow)
        if not measured:
            return False, 0, False, False
        return at_cap, capped, True, True
    at_cap = False
    capped = 0
    for workflow in _cap_opening_workflows(kind):
        one_at_cap, one_capped, one_measured = _cap_review_state(project, workflow)
        if not one_measured:
            return False, 0, False, False
        if one_at_cap:
            at_cap = True
            capped += one_capped
    return at_cap, capped, False, True


def _cap_note_settle_check(project, cycle, record, choice, values, note, *, now) -> None:
    """ORCH-712, the row of :data:`SETTLE_CHECKS`: the ``approve`` of a
    decision whose close's review stopped at its cap with findings open is
    the person's own acceptance of them, and needs their sentence — the
    note the record keeps. The close behind the decision is the run of its
    cycle that was live when the decision opened (ORCH-1153, way (a)); the
    importer's own settle (who settles: ``import``, ridden on the record
    the rows are handed) is no person's
    approval of a review and is judged by no gate here. The row is the
    read's only reader: where the close stopped at its cap, the row stores
    the count of the findings left open on the settle's own record dict, in
    ``open_findings`` — the settlement writes the record after this table
    runs, so the count lands with the approval and no other settlement
    carries it. A bare approve is refused ``note_required`` with the count
    and the id as the person typed it, naming no door (ORCH-1155); a note
    is a sentence — one of blanks, controls or invisible characters alone
    is no sentence, the class read from its one home in
    :mod:`vsdd.state.convergence` (ORCH-1154). Where the close could not be
    told, the refusal says so. A finding the person waived is not open, so
    a capped review whose every open finding was waived approves bare. A
    read that cannot measure — the loop's verdict answers
    ``failed``/``no_result`` while its review records stand, two cycles
    open among them — is the untold ask, never a fault and never a pass
    (co-final-product-190-r2-C2-1, the ruling's (K1)): the bare approve is
    refused ``note_required`` with the sentence that the close could not be
    told, naming no count where none could be read, and the approve with a
    sentence settles writing no count. A
    fault of the verdict's read leaves as raised — the store's own error as
    itself, anything else the table's ``settle_check_broken``
    (:func:`_settle_checks`): a fault of the read is never a pass, and
    never a raw fault out of the settle (co-final-product-190 round 2, the
    confirmation's open part)."""
    if choice != "approve" or str(record.get("kind", "")) not in CAP_NOTE_KINDS:
        return
    if str(record.get(_WHO_SETTLES_KEY, "")) == "import":
        return
    at_cap, capped, told, measured = _cap_verdict_state(project, cycle, record)
    if not measured:
        from .convergence import SENTENCE_CHARACTER

        if note and SENTENCE_CHARACTER.search(note):
            return
        typed = str(record.get(_ID_AS_TYPED_KEY, "") or "") or str(record.get("id", ""))
        raise StoreRefused(
            "note_required",
            f"{typed} approves a review the read cannot measure: "
            "the close that opened the decision could not be told; "
            "say why in the same command, "
            f"{typed} approve -- <why the open findings are accepted>",
        )
    if at_cap:
        record["open_findings"] = capped
    if not at_cap or capped < 1:
        return
    from .convergence import SENTENCE_CHARACTER

    if note and SENTENCE_CHARACTER.search(note):
        return
    typed = str(record.get(_ID_AS_TYPED_KEY, "") or "") or str(record.get("id", ""))
    counted = f"{capped} finding{'' if capped == 1 else 's'} open"
    untold = "" if told else "the close that opened the decision could not be told; "
    raise StoreRefused(
        "note_required",
        f"{typed} approves a review stopped at its cap with {counted}: {untold}"
        f"say why in the same command, "
        f"{typed} approve -- <why the open findings are accepted>",
    )


#: The bound on the open words a waiver refusal names (the stuck packet's
#: own bound: the first eight and the count of the rest).
_WAIVE_OPEN_SHOWN = 8

#: The choices the waive row judges, and the values key each reads.
_WAIVE_OPEN_CHOICES = {"waive": "key", "waive-coverage": "item"}


def _waive_open_set(project, unit: str) -> tuple[list[str], list[str]]:
    """The words a waiver of the decision unit may name, as ORCH-562's row
    reads them: ``(the blocking keys, the uncovered items)`` of every verdict
    the unit's settled waivers act on. The story row at the unit through
    :func:`vsdd.state.verdicts.public_verdict` — a walled finding masked by
    that reader — and, where the unit is a judged frame's decision unit, every
    review loop of the frame whose waivers are the decision unit's own
    (:func:`_frame_loop_reads`, ORCH-754; the loop's waivers are read at the
    unit ``waivers_at`` names, the empty word meaning the subject read, so a
    loop read with another decision's waivers — the fixed ``scenarios``
    loop's are ``finding.scenarios``'s — holds no open word here,
    co-final-product-161-C2-1): the frame whose name the unit bears at the
    subject a project run's records carry (``''``, the one subject rule's
    ``finding.<workflow>``), and every judged frame whose step records stand
    at the unit as their subject — a member's own run, whose waivers are the
    ones settled on ``finding.<member>`` (ORCH-903). A walled finding of a
    frame's loop stands by its ``walled:<12 hex>`` word alone, never its
    text. An empty pair is the row's signal to judge nothing: no verdict
    holds anything open, and a finding decision with no verdict behind it —
    the maintain frame's, say — is left as the base keeps it."""
    from . import steps
    from . import verdicts
    from .surveys.row_stages import JUDGED

    keys: list[str] = []
    items: list[str] = []
    story = verdicts.public_verdict(project, unit)
    keys.extend(str(finding.get("key", ""))
                for finding in story.get("blocking") or []
                if isinstance(finding, dict) and finding.get("key"))
    items.extend(str(one) for one in story.get("coverage_missing") or [])
    for frame in JUDGED:
        if unit != frame and not steps.steps_list(project, workflow=frame,
                                                  subject=unit):
            continue
        for _loop, _read_at, _waivers_at, verdict, walled in _frame_loop_reads(
                project, frame, "" if unit == frame else unit):
            if (_waivers_at or _read_at) != unit:
                continue
            for finding in verdict.get("blocking") or []:
                key = str(finding.get("key", "")) if isinstance(finding, dict) else ""
                if not key:
                    continue
                word = verdicts.walled_key(key) if key in walled else key
                if word not in keys:
                    keys.append(word)
            for one in verdict.get("coverage_missing") or []:
                word = str(one)
                if word and word not in items:
                    items.append(word)
    return keys, items


def _waive_open_settle_check(project, cycle, record, choice, values, note, *, now) -> None:
    """ORCH-562, the row of :data:`SETTLE_CHECKS`: a ``waive`` of a
    ``finding`` decision names keys of the unit's blocking findings and a
    ``waive-coverage`` its uncovered items — the evidence the decision's
    packet printed — and a word that names nothing open is refused with the
    open words named, the decision left open and nothing written. The open
    words are the unit's verdicts read through the verdicts' own readers
    (:func:`_waive_open_set`: the story row's own reader, a judged frame's
    loops whose waivers the decision's own are through
    :func:`vsdd.state.verdicts.verdict`), never a copied
    rule; a walled finding stands there by its ``walled:<12 hex>`` word
    alone, so the refusal names a walled finding by its word and never its
    text. The row judges only where something is open at all: a waive of a
    decision whose every verdict is converged or empty names nothing open to
    miss and is taken as on the base, while a ``waive-coverage`` beside a
    blocking finding with no uncovered item is refused, its refusal naming
    ``none``. The list of open words is bounded at
    :data:`_WAIVE_OPEN_SHOWN`. A fault of the verdict's read leaves as raised
    (:func:`_settle_checks`): never a pass."""
    field = _WAIVE_OPEN_CHOICES.get(choice)
    if field is None or str(record.get("kind", "")) != "finding":
        return
    ident = str(record.get("id", "") or "")
    unit = ident[len("finding."):] if ident.startswith("finding.") else ""
    if not unit:
        return
    open_keys, open_items = _waive_open_set(project, unit)
    named = str(values.get(field, "") or "").split()
    if not named or not (open_keys or open_items):
        return
    if choice == "waive":
        open_words, listing = open_keys, "the open keys are"
    else:
        open_words, listing = open_items, "the uncovered items are"
    for word in named:
        if word not in open_words:
            shown = open_words[:_WAIVE_OPEN_SHOWN]
            rest = len(open_words) - len(shown)
            listed = ", ".join(shown) if shown else "none"
            more = f" — and {rest} more" if rest > 0 else ""
            raise StoreRefused(
                "bad_key",
                f"{choice} names {word}, which is not open: {listing} {listed}{more}",
            )


def _place(project, kind: str, subject: str, record: dict) -> list[str]:
    """The stored order (T-ORDER, D4, D5), written by :func:`decision_open`
    with team use on or off: a record whose id carries no subject stores
    ``follows``, one past the greatest place of its kind in any cycle, its
    own earlier record included (the file it replaces is still on disk);
    ``0`` with none. A ``merge`` record stores ``spec``, the link of the
    spec decision in force when it was opened. A sibling whose record does
    not read is skipped for the measuring and its path named in the
    returned list, which the opening's answer carries
    (widen-team-records-r2-C1-1); the opening itself goes on."""
    skipped: list[str] = []
    if not subject:
        readable, skipped = _readable_list(project, kind)
        greatest = -1
        for _qualified, other in readable:
            follows = _follows_of(other)
            if follows is not None:
                greatest = max(greatest, follows)
        record["follows"] = greatest + 1
    if kind == "merge":
        link, link_skipped = _readable_spec_in_force(project)
        record["spec"] = link
        skipped = list(dict.fromkeys(skipped + link_skipped))
    return skipped


def published(root, *, head: str = "") -> list[str]:
    """Take the listed ids the remote holds out of the clone record's list
    (T-SETTLE, D2), answering the ids it took out. An id leaves only by
    fact F1's proof: the blob of its record's file at ``head`` — the clone
    record's ``sync.remote_head`` (R0) when no head is given — is the file
    the mount carries. Never raises: every fault, git's among them, leaves
    the id listed, and the doors then read it open still."""
    try:
        from .clone import clone_read, clone_update
        from .store import locked

        # Read, proof and write hold ``flush.lock`` (WR-team-records-3): a
        # settle writes its list and its record inside the same lock, so a
        # settle caught between the two writes is never proved held against
        # its open record and swept.
        with locked(root, "flush.lock"):
            record = clone_read(root)
            listed = list(((record or {}).get("sync") or {}).get("unpublished") or ())
            if not listed:
                return []
            if not head:
                head = str(((record or {}).get("sync") or {}).get("remote_head", "") or "")
            if not head:
                return []
            left = [one for one in listed if _remote_holds(root, head, one)]
            if not left:
                return []

            def mutate(record: dict, left=left) -> None:
                staying = list(record.get("sync", {}).get("unpublished") or ())
                record.setdefault("sync", {})["unpublished"] = [
                    one for one in staying if one not in set(left)
                ]

            clone_update(root, mutate)
            return left
    except Exception:  # 5.1: a fault of the sweep leaves everything listed
        return []


def _remote_holds(root, head: str, qualified: str) -> bool:
    """Whether the commit ``head`` holds the record file whose bytes the
    mount carries: the two object ids equal (fact F1, 5.3). ``False`` for a
    listed id whose parts name nothing, a file gone, and every git fault."""
    from .gitrun import GitError, git

    bare, _sep, cycle = qualified.rpartition("@")
    if not bare or not cycle:
        return False
    path = _decision_path(root, cycle, bare)
    mount = root_of(root) / ".factory"
    try:
        rel = path.relative_to(mount).as_posix()
    except ValueError:
        return False
    if not path.is_file():
        return False
    try:
        committed = git(
            mount, "rev-parse", "--verify", "--quiet", f"{head}:{rel}", timeout=30
        ).strip()
        if not committed:
            return False
        hashed = git(mount, "hash-object", "--", str(path), timeout=30).strip()
    except GitError:
        return False
    return committed == hashed


def published_row(root, result) -> None:
    """The sync's ``finished`` row (D2): every sync ends at one, so a
    settlement the sync just published leaves the list at whichever command
    ran the sync — a survey's opening sync sweeps before its preconditions
    read. The answer's ``remote_head`` is the head the sweep reads; R0 the
    fallback."""
    published(root, head=str((result or {}).get("remote_head", "") or ""))


# ------------------------------------------------------ the three locks ---
# topics/state-api.md, topics/spec-lock.md, rules/artifacts.md. Measured,
# never written to: the answers are ``True``/``False`` and the only error
# that leaves is ``StoreCorrupt`` with the path of a record that does not
# parse or fails its schema.


def amendment_live(project) -> bool:
    """Whether a live run holds an amendment whose lock entry — its own, or
    its parent's when it is a child (decision D5) — is not stale (decision
    D8), and whose request still holds (ORCH-1492, ruled r3 (R8)): a
    request set ``done`` or ``dropped`` while its amendment run lives ends
    the run's leave to write the approved set at once. A killed amendment
    run must not leave the set unlocked."""
    from . import locks as locks_store
    from . import runs as runs_store
    from .surveys.feature import amendment_leave

    for record in runs_store.runs_list(project, live=True):
        if not record.get("amendment"):
            continue
        entry = locks_store.lock_holder(project, record.get("id", ""))
        if entry is not None and not locks_store.lock_is_stale(project, entry) \
                and amendment_leave(project, record):
            return True
    return False


def accepted_records(project) -> frozenset[str]:
    """The ``accepted`` ids of every ``spec`` decision stored ``approved``, in
    any cycle: closed ones too, so an accepted record stays frozen for good
    (decision D3)."""
    accepted: set[str] = set()
    for _qualified, record in decisions_list(project, kind="spec"):
        if record.get("status") == "approved":
            accepted |= {str(item) for item in record.get("accepted", [])}
    return frozenset(accepted)


def proven_properties(project) -> frozenset[str]:
    """The ids in ``PROVEN_KEY`` of each cycle's ``verify`` closure and of
    ``_standing``'s ``import`` closure."""
    from .cycles import closure_read

    proven: set[str] = set()
    for name in _cycle_names(project):
        proven |= _proven_of(closure_read(project, name, "verify"))
    proven |= _proven_of(closure_read(project, "_standing", "import"))
    return frozenset(proven)


def _proven_of(record: dict | None) -> set[str]:
    if record is None:
        return set()
    listed = record.get(PROVEN_KEY, [])
    if not isinstance(listed, list):
        return set()
    return {str(item) for item in listed}


def story_done(project, story: str) -> bool:
    """Whether a ``story`` closure of any cycle holds ``delivery.merged_sha``
    — the one fact S3's five delivery readers read, read here rather than
    retyped (decision D3). A refused id answers ``False``: only
    ``StoreCorrupt`` leaves the callers of the predicates (promise 3.1;
    finding WR-records-locks-3)."""
    from .cycles import closure_read

    try:
        safe_segment(story)
    except StoreRefused:
        return False
    for name in _cycle_names(project):
        record = closure_read(project, name, "story", story)
        if record is None:
            continue
        delivery = record.get("delivery")
        if isinstance(delivery, dict) and delivery.get("merged_sha"):
            return True
    return False


def spec_locked(project) -> bool:
    """The specification set is locked: the latest ``spec`` decision is
    stored ``approved`` and no amendment run is live (decision D1 — the
    stored status, not the digest: a file edited behind the hook makes the
    decision read stale without unlocking the set)."""
    latest = latest_decision(project, "spec")
    if latest is None:
        return False
    return latest[1].get("status") == "approved" and not amendment_live(project)


def guidance_locked(project) -> bool:
    """The guidance files are locked with the specification while a cycle is
    open (decision D2)."""
    from .cycles import cycles_open

    return spec_locked(project) and bool(cycles_open(project))


def _frozen_accepted(project, stem: str) -> bool:
    return stem in accepted_records(project)


def _frozen_proven(project, stem: str) -> bool:
    return stem in proven_properties(project)


def _frozen_delivered(project, stem: str) -> bool:
    return story_done(project, stem)


def _frozen_removed(project, stem: str) -> bool:
    """The flag record's lock (plan D8): its computed state is ``removed``.
    ``stem`` is the file stem, the encoded key the registry's stem scheme
    decodes; a stem that is not canonical answers ``False`` — the file
    cannot carry a key."""
    from ..flags import records as RC
    from . import artifacts as A

    return RC.removed(project, A.key_of_stem(stem))


#: The kinds artifact_locked freezes once and for all: kind -> the fact that
#: answers for it. One key per row of the shipped policy table whose ``lock``
#: is not ``spec`` (test pred::frozen_kinds_tie ties the two directions).
FROZEN_KINDS = {
    "adr": _frozen_accepted,
    "verification-property": _frozen_proven,
    "story": _frozen_delivered,
    "flag": _frozen_removed,
}

def _project_rel(project, path) -> str | None:
    """The project-relative posix spelling of ``path``, which the caller
    named absolutely or project-relative: ``..`` and a symlinked root are
    normalised away and the plain path answers. ``None`` for a path outside
    the project, or one the filesystem refuses. The one normaliser of a
    locked path (WR-flags-core-11)."""
    try:
        base = root_of(project).resolve()
        candidate = Path(path)
        candidate = candidate if candidate.is_absolute() else base / candidate
        rel = candidate.resolve().relative_to(base)
    except (OSError, ValueError):
        return None
    posix = rel.as_posix()
    return posix if posix and posix != "." else None


def _placed(project, path):
    """``(project-relative posix path, stem, kind)`` for a path the caller
    named absolutely or project-relative: ``..`` and a symlinked root are
    normalised away and the plain path answers. ``None`` for a path outside
    the project, a stem the store would refuse as an id, or a path that is
    no artifact — the store's own segment grammar (:func:`safe_segment`),
    not a spot-check of characters, so every stem a record could not carry
    answers ``False`` here and never a ``StoreRefused`` deeper in (promise
    3.1; finding WR-records-locks-3). ``False`` from
    :func:`artifact_locked` is "not locked", never "writable" (plan
    records-locks 5.4)."""
    from .artifacts import kind_of

    posix = _project_rel(project, path)
    if posix is None:
        return None
    rel = Path(posix)
    stem = rel.stem
    if not stem:
        return None
    try:
        safe_segment(stem)
    except StoreRefused:
        return None
    return posix, stem, kind_of(posix)


def artifact_locked(project, path) -> bool:
    """Whether the artifact at ``path`` is frozen whatever the amendment
    state: an accepted decision record, a proven property, a done story, or
    a flag record whose computed state is ``removed`` (topics/spec-lock.md).
    ``False`` when nothing there answers — no ``.factory``, no decision or
    closure, a path of another kind — and ``StoreCorrupt`` when a record the
    answer must read does not parse."""
    placed = _placed(project, path)
    if placed is None:
        # flags-core (D8), first: a stem kind's key may hold characters the
        # record stores' segment rule refuses (the % of the encoded key), so
        # the refusal above must not read as "not locked" for one. A path of
        # a kind with a stem cell answers from the relation; every other
        # unplaced path answers False, as before.
        return _stem_kind_locked(project, path)
    _posix, stem, kind = placed
    checker = FROZEN_KINDS.get(kind)
    if checker is None:
        return False
    return checker(project, stem)


def _stem_kind_locked(project, path) -> bool:
    """The stem-kind branch of :func:`artifact_locked` (plan D8): ``True``
    from the kind's own frozen fact when ``path`` is a file of a kind with a
    ``stem`` cell, else ``False``. Never raises but the predicates' own
    ``StoreCorrupt``."""
    from . import artifacts as A

    rel = _project_rel(project, path)
    if rel is None:
        return False
    kind_name = A.kind_of(rel)
    row = A.registry().kinds.get(kind_name) if kind_name not in (None, "_unknown") else None
    if row is None or not getattr(row, "stem", ""):
        return False
    from ..flags import records as RC

    return RC.frozen(project, rel)
