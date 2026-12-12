"""The status section ``claims`` (plan widen/wave-4/team-claims.md 3.6).

Everything reads the mounted state and the clone record with no fetch;
nothing writes. A loss whose cycle the mount's own record shows closed is
told with the close typed again for its fix (ORCH-2436): the record is
read once a distinct cycle, every fault of the read answering as not
known closed. The key's compact JSON is bounded by
:data:`CLAIMS_BYTES` (RS P7, ``status_team.SYNC_BYTES``'s twin), cut
under the ``work_claims`` / ``work_claims_more`` convention the wave's
one schema editor declares. With team use off the section answers
nothing at all.
"""

from __future__ import annotations

import json
from pathlib import Path

from .store import root_of

__all__: list[str] = []

#: The bound of the ``work_claims`` key's compact JSON (RS P7).
CLAIMS_BYTES = 1500

_BRIEF_LISTED = 3

#: The lost-claim line's fix when a holder is named — the base's, byte for
#: byte (ORCH-2393 touches the free case alone).
_CLAIM_LOST_HELD_FIX = "vsdd status --json lists the holders; vsdd claim take takes one over"

#: The lost-claim line's fix for a scope no clone holds (ORCH-2393): there
#: the take answers ``no claim stands`` with the scope's state free
#: (measured on the base, the kept s09 world, 2026-12-11), so the fix names
#: the way back that works — the workflow started again takes the claim,
#: and its closing checkpoint publishes the record — the take's own remedy
#: line.
_CLAIM_LOST_FREE_FIX = "start the workflow that takes the scope; vsdd status"

#: The lost-claim line's fix when the entry's cycle is already closed on
#: this clone's mount (ORCH-2436): the close typed again — a person's step
#: in the person's own terminal, as the take also is — forgets the loss
#: and commits the record the lost-claim selection held back, and the
#: next ``vsdd sync`` publishes it. The two standing texts above stand for
#: a cycle not known closed.
_CLAIM_LOST_CLOSED_FIX = ("in your own terminal: vsdd cycle close --cycle {cycle} "
                          "(the cycle is closed: the close typed again forgets "
                          "the loss and commits what it held back; the next "
                          "vsdd sync publishes it)")


def _team_on(root) -> bool:
    from .claims import team_on

    return team_on(root)


def _known_closed(base, entry, seen: dict) -> bool:
    """True only where the mount's own record of ``entry``'s cycle reads
    closed (ORCH-2436) — the tell is the cycle record's ``closed`` field
    and never a field of the entry. The record is read with
    :func:`.cycles.cycle_read`, the mounted file alone: no fetch, no git
    call, nothing written, once a distinct cycle in one call of
    :func:`problems` (``seen`` is the call's memo). An entry whose cycle
    is no string, a cycle the mount does not hold, and every fault of the
    read — a file that does not parse, fails its schema or is no regular
    file (:class:`.store.StoreCorrupt`), a name that is no safe segment
    (:class:`.store.StoreRefused`), whatever else the read raises —
    answers as not known closed, so the claims section never fails where
    the base's answers (held by the round's rows (b) and (c), tests (T1)
    and (T5) of test_co_final_product_490_round.py)."""
    cycle = entry.get("cycle")
    if not isinstance(cycle, str):
        return False
    if cycle in seen:
        return seen[cycle]
    from .cycles import cycle_read

    try:
        record = cycle_read(base, cycle)
    except Exception:
        answer = False
    else:
        answer = isinstance(record, dict) and bool(record.get("closed"))
    seen[cycle] = answer
    return answer


def collect(root, obj: dict) -> dict:
    """The ``work_claims`` key: each claim one entry — ``scope``, ``cycle``,
    ``name``, ``email``, ``clone``, ``label``, ``at``, ``run``, ``mine``,
    ``unreadable`` — this clone's first, cut from the end to
    :data:`CLAIMS_BYTES` beside ``work_claims_more``. Nothing with team
    use off."""
    _ = obj
    base = root_of(root)
    if not _team_on(base):
        return {}
    from .claims import claims_all

    entries = []
    for record in claims_all(base):
        holder = record.get("holder") or {}
        entries.append({
            "scope": str(record.get("scope", "")),
            "cycle": str(record.get("cycle", "")),
            "name": str(holder.get("name", "")),
            "email": str(holder.get("email", "")),
            "clone": str(holder.get("clone", "")),
            "label": str(holder.get("label", "")),
            "at": str(record.get("at", "")),
            "run": str(record.get("run", "")),
            "mine": bool(record.get("mine")),
            "unreadable": str(record.get("unreadable", "")) if record.get("unreadable") else "",
        })
    key = {"work_claims": entries}
    _fit(key)
    return key


def _fit(key: dict) -> None:
    """Pop entries from the end of ``work_claims`` — the list is this
    clone's first, so the endings are the last clones' — until the
    compact JSON is under :data:`CLAIMS_BYTES`, each popped entry counted
    beside ``work_claims_more`` (RS P7)."""
    def size() -> int:
        return len(json.dumps(key, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))

    while size() > CLAIMS_BYTES and key["work_claims"]:
        key["work_claims"].pop()
        key["work_claims_more"] = int(key.get("work_claims_more", 0)) + 1


def problems(root, obj: dict) -> list[dict]:
    """``claim_lost`` — a loss the flush row remembers (unless this clone
    holds the claim again, co-final-product-79-C2-2), or a claim whose
    ``taken_from`` names this clone; ``claim_unreadable``; and
    ``claims_old_record``, the claims of a clone whose record was remade
    (plan 3.6). A loss whose cycle the mount's own record reads closed is
    told with the close typed again in the person's own terminal for its
    fix, whatever the holder (ORCH-2436)."""
    _ = obj
    base = root_of(root)
    if not _team_on(base):
        return []
    out: list[dict] = []
    from .claims_sync import flush_row

    row = flush_row(base)
    closed_seen: dict[str, bool] = {}
    for entry in row.get("lost", []):
        if _held_here(base, entry):
            continue
        out.append({
            "code": "claim_lost",
            "text": (f"the claim for {entry.get('scope', '')} of {entry.get('cycle', '')} "
                     f"is held by another clone ({entry.get('holder', '') or 'no clone'})"),
            "fix": (_CLAIM_LOST_FREE_FIX if not str(entry.get("holder", "") or "") else _CLAIM_LOST_HELD_FIX),
        })
        if _known_closed(base, entry, closed_seen):
            out[-1]["fix"] = _CLAIM_LOST_CLOSED_FIX.format(cycle=entry["cycle"])
    for record in _rows(base):
        if record.get("unreadable"):
            out.append({
                "code": "claim_unreadable",
                "text": (f"the claim file {record.get('rel', '')} does not read: "
                         f"{record.get('unreadable', '')}"),
                "fix": "vsdd sync reads the remote's version; vsdd claim take rewrites it",
            })
            continue
        taken = record.get("taken_from") or {}
        from .claims import clone_id

        if taken.get("clone", "") and taken.get("clone", "") == clone_id(base):
            out.append({
                "code": "claim_lost",
                "text": (f"the claim for {record.get('scope', '')} of "
                         f"{record.get('cycle', '')} was taken from this clone"),
                "fix": "agree the hand-over with the holder, or take the work back",
            })
    how = _clone_how(base)
    if how == "remade":
        # The claim names another id of THIS clone's label and person —
        # the identity the remade clone would write, not merely a
        # different id (finding WR-team-claims-13: the id alone flagged
        # every other clone's claim).
        from .claims import identity

        mine = identity(base)
        for record in _rows(base):
            holder = record.get("holder") or {}
            clone = str(holder.get("clone", ""))
            if not clone or clone == _clone_of(base):
                continue
            if str(holder.get("label", "")) != mine.get("label", ""):
                continue
            if str(holder.get("name", "")) != mine.get("name", "") \
                    or str(holder.get("email", "")) != mine.get("email", ""):
                continue
            out.append({
                "code": "claims_old_record",
                "text": (f"the claim for {record.get('scope', '')} of "
                         f"{record.get('cycle', '')} names another id of this "
                         "clone's label and person"),
                "fix": "vsdd claim take takes the claim over under this clone's id",
            })
    return out


def _held_here(base, entry) -> bool:
    """True only on the claims reader's plain answer that this clone now
    holds ``entry``'s scope in its cycle — the loss the flush row
    remembers is stale (co-final-product-79-C2-2), and ``status`` does
    not tell it beside its own ``Yours:`` line. Anything else answers
    False, and the loss is told exactly as before: an entry whose scope
    or cycle is not a string, a record that cannot be read or names no
    holder, no record at all, another clone's id, and an id that is
    empty on either side (co-final-product-114-C1-1)."""
    from .claims import ClaimError, clone_id
    from .claims import read as read_claim

    if not isinstance(entry, dict):
        return False
    scope = entry.get("scope")
    cycle = entry.get("cycle")
    if not isinstance(scope, str) or not isinstance(cycle, str):
        return False
    try:
        record = read_claim(base, cycle, scope)
    except (ClaimError, TypeError, ValueError):
        return False
    if not isinstance(record, dict) or record.get("unreadable"):
        return False
    holder = record.get("holder")
    mine = clone_id(base)
    clone = str(holder.get("clone", "")) if isinstance(holder, dict) else ""
    return bool(mine) and clone == mine


def _rows(base) -> list[dict]:
    from .claims import claims_all

    return claims_all(base)


def _clone_of(root) -> str:
    from .claims import clone_id

    return clone_id(root)


def _clone_how(root) -> str:
    from .clone import clone_read
    from .store import StoreCorrupt, StoreRefused

    try:
        record = clone_read(root_of(root))
    except (StoreCorrupt, StoreRefused, OSError, ValueError, TypeError):
        return ""
    return str((record or {}).get("how", ""))


def brief(obj: dict, session_id: str) -> list[tuple[str, str]]:
    """The briefing's claims lines, slot ``running``: ``Yours:`` and
    ``Elsewhere:``, each claim with its person and its clone's label, at
    most three and then a count."""
    _ = session_id
    claims = obj.get("work_claims") or []
    if not claims:
        return []
    mine = [c for c in claims if c.get("mine") and not c.get("unreadable")]
    theirs = [c for c in claims if not c.get("mine") and not c.get("unreadable")]
    out: list[tuple[str, str]] = []
    if mine:
        out.append(("running", f"Yours: {_names(mine)}"))
    if theirs:
        out.append(("running", f"Elsewhere: {_names(theirs)}"))
    return out


def _names(entries: list[dict]) -> str:
    shown = [
        f"{entry.get('scope', '')} of {entry.get('cycle', '')} "
        f"({entry.get('name', '')}, {entry.get('label', '') or 'no label'})"
        for entry in entries[:_BRIEF_LISTED]
    ]
    more = len(entries) - _BRIEF_LISTED
    line = "; ".join(shown)
    if more > 0:
        line += f"; and {more} more"
    return line


def report(obj: dict) -> list[str]:
    """The report's ``Claims:`` block: the same two lists, whole."""
    claims = obj.get("work_claims") or []
    if not claims:
        return []
    mine = [c for c in claims if c.get("mine") and not c.get("unreadable")]
    theirs = [c for c in claims if not c.get("mine") and not c.get("unreadable")]
    out = []
    if mine:
        out.append("Claims:")
        for entry in mine:
            out.append(f"  Yours: {_names([entry])}")
    if theirs:
        if not mine:
            out.append("Claims:")
        out.append(f"  Elsewhere: {_names(theirs)}")
    for entry in claims:
        if entry.get("unreadable"):
            out.append(f"  unreadable: {entry.get('scope', '')} ({entry.get('cycle', '')})")
    return out


def checks(root, obj, inv) -> list[dict]:
    """``claim_release_unpublished``: a claim file the mount's head no
    longer has and the record's remote head still does — a release the
    next sync publishes."""
    _ = (obj, inv)
    base = root_of(root)
    if not _team_on(base):
        return []
    from .clone import clone_read
    from .gitrun import git
    from .store import StoreCorrupt, StoreRefused

    try:
        record = clone_read(base)
    except (StoreCorrupt, StoreRefused, OSError, ValueError, TypeError):
        return []
    remote_head = str(((record or {}).get("sync") or {}).get("remote_head", ""))
    if not remote_head:
        return []
    from .gitrun import GitError

    try:
        published = {
            line for line in git(base / ".factory", "ls-tree", "-r", "-z",
                                 "--name-only", remote_head, "--", "cycles/").split("\0")
            if "/claims/" in line
        }
        mounted = {
            line for line in git(base / ".factory", "ls-tree", "-r", "-z",
                                 "--name-only", "HEAD", "--", "cycles/").split("\0")
            if "/claims/" in line
        }
    except (GitError, OSError):
        return []
    pending = sorted(published - mounted)
    return [{
        "code": "claim_release_unpublished",
        "text": (f"{len(pending)} released claim(s) are not on the remote yet: "
                 + ", ".join(Path(p).stem for p in pending[:3])),
        "fix": "vsdd sync publishes the removals",
    }] if pending else []
