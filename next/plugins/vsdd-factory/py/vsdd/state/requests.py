"""The change-request store and the settlement request files
(artifacts/change-request.md; the widen plan's section 3.2).

A request lives at ``.factory/requests/CR-<NNN>.md``, the one copy a cycle
record names. The stored frontmatter carries ``id``, ``title``, ``status``,
``received``, ``cycle`` and ``amendment`` and — for the two settlement kinds
— ``decision`` and ``spike`` (promise P3 and D3). ``kind``, ``body`` and
``rel`` are derived on read and never written as frontmatter.

The cap and the statuses are the shipped ``change-request`` registry row's,
read through the artifact registry and never retyped here.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from .artifacts import LINE_LIMIT
from .store import StoreRefused, root_of, safe_segment, write_via_tmp

__all__: list[str] = []

#: The registry's ``change-request`` id cell (promise P3; cross test X1 holds
#: the two together). Minted as ``CR-{n:03d}`` and never full: the width
#: grows past 999.
REQUEST_ID_RE = re.compile(r"CR-(\d{3,})")

TITLE_CAP = 120

_BODY_LINE_CAP = LINE_LIMIT


def requests_dir(project) -> Path:
    return root_of(project) / ".factory" / "requests"


def request_path(project, id: str) -> Path:
    """The file of request ``id``; ``unsafe_id`` for anything that is not a
    request id (5.1's row: ``CR-01``, ``cr-001``, ``CR-001/../x``)."""
    if not isinstance(id, str) or not REQUEST_ID_RE.fullmatch(id):
        raise StoreRefused("unsafe_id", f"{id!r} is not a request id of the form CR-<NNN>")
    return requests_dir(project) / f"{id}.md"


# ------------------------------------------------------------ the registry ---


def _kind():
    """The shipped change-request kind: the one home of the cap, the
    statuses and the frontmatter keys."""
    from .artifacts import registry

    return registry().kinds["change-request"]


def _statuses() -> tuple:
    spec = _kind().fm_spec or {}
    cell = spec.get("status")
    return tuple(cell) if isinstance(cell, list) else ()


def _cap():
    return _kind().max_bytes


# ---------------------------------------------------------------- writing ---


def _quote(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def _render(meta: dict, body: str) -> bytes:
    """The file text: flat frontmatter lines, an empty line, the body."""
    lines = ["---"]
    for key in ("id", "title", "status", "received", "cycle"):
        lines.append(f"{key}: {_quote(str(meta.get(key, '')))}")
    lines.append(f'amendment: {"true" if meta.get("amendment") else "false"}')
    if meta.get("decision"):
        lines.append(f"decision: {_quote(str(meta['decision']))}")
    if meta.get("spike"):
        lines.append(f"spike: {_quote(str(meta['spike']))}")
    lines.append("---")
    text = "\n".join(lines) + "\n\n" + body
    if not text.endswith("\n"):
        text += "\n"
    return text.encode("utf-8")


def _fold(line: str) -> list[str]:
    """One body line over 1,000 characters, folded to pieces of at most that
    many (D3)."""
    if len(line) <= _BODY_LINE_CAP:
        return [line]
    return [line[start : start + _BODY_LINE_CAP] for start in range(0, len(line), _BODY_LINE_CAP)]


def _widest_meta(meta: dict) -> dict:
    """The meta as the largest write of the status table would leave it: the
    row's longest status word in place of the status and — while ``cycle``
    is empty — a cycle id of ``cycles.CYCLE_ID_MAX`` characters (the widest
    ``cycles.CYCLE_ID_RE`` admits) in place of the cycle. The one measure
    behind every cap check here, so a request accepted once can always make
    every transition its status table allows."""
    from .cycles import CYCLE_ID_MAX

    widest = dict(meta)
    statuses = _statuses()
    longest = max(statuses, key=len) if statuses else ""
    if len(longest) > len(str(widest.get("status", ""))):
        widest["status"] = longest
    if not widest.get("cycle"):
        widest["cycle"] = "x" * CYCLE_ID_MAX
    return widest


def _headroom(meta: dict) -> int:
    """The bytes a later transition of this request can still spend beyond
    the file as it stands: the rendered frontmatter of
    :func:`_widest_meta` against the frontmatter as written. The cap is not
    consulted here; its one caller, :func:`_settlement_body`, has already
    returned when the kind carries no cap."""
    return len(_render(_widest_meta(meta), "")) - len(_render(meta, ""))


def _bytes(path: Path, meta: dict, body: str) -> bytes:
    """The write's bytes: the fold, the render, the cap, the read-back — the
    statements :func:`_write` runs before its write, unchanged, shared with
    the minted path's render (T-MINT)."""
    folded = "\n".join(piece for raw in body.split("\n") for piece in _fold(raw))
    data = _render(meta, folded)
    cap = _cap()
    if cap is not None:
        # One rule for every write (WR-cycles-C2-1): the size that counts is
        # the largest the status table can make of this file — a queued
        # request grows into the cycle id, any request into a longer status
        # word — so what is accepted here never refuses over_cap at a later
        # transition. The widest render is never shorter than the plain one.
        widest = _render(_widest_meta(meta), folded)
        if len(widest) > cap:
            raise StoreRefused(
                "over_cap",
                f"{path.name} reaches {len(widest)} bytes as its transitions write it;"
                f" the cap is {cap}",
            )
    _validate_written(path, data)
    return data


def _write(path: Path, meta: dict, body: str) -> None:
    write_via_tmp(path, _bytes(path, meta, body))


def _validate_written(path: Path, data: bytes) -> None:
    """The file is read back before it lands: it parses again and the shipped
    registry's ``check_text`` takes it; any error refuses
    ``request_invalid`` and nothing is written."""
    from ..frontmatter import FrontmatterError, split as split_frontmatter
    from .artifacts import check_text

    try:
        text = data.decode("utf-8")
        split_frontmatter(text)
    except (UnicodeDecodeError, FrontmatterError) as exc:
        raise StoreRefused("request_invalid", f"{path.name}: does not read back: {exc}") from exc
    rel = Path(*path.parts[-3:]).as_posix()  # .factory/requests/CR-<NNN>.md
    problems = check_text(rel, text, config=None)
    errors = [problem for problem in problems if problem.severity == "error"]
    if errors:
        detail = "; ".join(f"{problem.message}" for problem in errors[:3])
        raise StoreRefused("request_invalid", f"{path.name}: {detail}")


def _control_char(text: str) -> str:
    """The first control or line-separator character: the Unicode categories
    ``Cc``, ``Zl`` and ``Zp`` — the bare ``ord`` list missed U+0085, U+2028
    and U+2029, which read back as separators and broke the file."""
    import unicodedata

    for char in text:
        if unicodedata.category(char) in ("Cc", "Zl", "Zp"):
            return char
    return ""


def request_new(project, *, title: str, body: str, now=None) -> dict:
    """Queue a new change request: the next number, ``status`` ``queued``.

    Refuses ``bad_title`` (empty, over 120 characters, a control
    character), ``empty_request`` and ``over_cap``. The number is minted
    under the flush lock, so two processes mint two ids (T8)."""
    from .store import locked, now as now_stamp

    if not isinstance(title, str) or not title:
        raise StoreRefused("bad_title", "a request needs a title")
    if len(title) > TITLE_CAP:
        raise StoreRefused("bad_title", f"the title is {len(title)} characters; the cap is 120")
    control = _control_char(title)
    if control:
        raise StoreRefused("bad_title", f"the title carries the control character {control!r}")
    if not body or not body.strip():
        raise StoreRefused("empty_request", "a request needs a body")
    from .minting import on as _mint_on

    if _mint_on(project):
        return _request_minted(project, title=title, body=body, now=now)

    with locked(project, "flush.lock"):
        ident = _next_id(project)
        meta = {
            "id": ident,
            "title": title,
            "status": "queued",
            "received": now or now_stamp(),
            "cycle": "",
            "amendment": False,
            "decision": "",
            "spike": "",
        }
        _write(request_path(project, ident), meta, body)
    return request_read(project, ident)


def _request_minted(project, *, title: str, body: str, now=None) -> dict:
    """``request_new`` on a team clone (T-MINT): the id is minted inside a
    sync, and the command answers it only once the remote holds the file
    (plan widen/wave-5/team-mint.md 3.2). The request is the caller's
    ``title`` and ``body`` — nothing the tool adds. A render refusal of
    this site's own (the cap, the read-back) is raised as it is raised
    today; every other failed mint refuses ``not_minted`` with M-MINT."""
    from . import mint_sites as ms
    from .store import now as now_stamp

    root = root_of(project)
    # The cap is judged before the mint, with the id the store would give:
    # offline, a body over the cap answers over_cap — the site's own
    # refusal — not a mint that cannot run (WR-team-mint-9; plan 5.1).
    probe = {
        "id": _next_id(project),
        "title": title,
        "status": "queued",
        "received": now or now_stamp(),
        "cycle": "",
        "amendment": False,
        "decision": "",
        "spike": "",
    }
    _bytes(Path(root) / ".factory" / "requests" / f"{probe['id']}.md",
           probe, body)
    render_refused: list = []

    def render(ident: str):
        meta = {
            "id": ident,
            "title": title,
            "status": "queued",
            "received": now or now_stamp(),
            "cycle": "",
            "amendment": False,
            "decision": "",
            "spike": "",
        }
        rel = f".factory/requests/{ident}.md"
        try:
            data = _bytes(Path(root) / rel, meta, body)
        except StoreRefused as exc:
            render_refused.append(exc)
            raise
        return rel, data

    result = ms.through(root, "change-request", "",
                        {"title": title, "body": body}, render)
    if not result["ok"]:
        if render_refused:
            raise render_refused[0]
        raise StoreRefused("not_minted", ms.line(result))
    return request_read(project, result["id"])


def _next_id(project) -> str:
    """``CR-<n>``, one above the highest request file so numbered."""
    directory = requests_dir(project)
    highest = 0
    if directory.is_dir():
        for entry in directory.iterdir():
            stem = entry.name[:-3] if entry.name.endswith(".md") else entry.name
            match = REQUEST_ID_RE.fullmatch(stem)
            if match:
                highest = max(highest, int(match.group(1)))
    return f"CR-{highest + 1:03d}"


# ---------------------------------------------------------------- reading ---


def _read_path(path: Path) -> dict | None:
    """The request record at ``path``; ``None`` when the file is absent,
    ``StoreCorrupt`` when it does not read, parse or validate (5.1's row: a
    list never skips it). A file that is no UTF-8 text is one of these: the
    store's own fault named with the file (ORCH-1878), taken by every place
    that takes a request which does not parse."""
    from ..frontmatter import FrontmatterError, split
    from .store import StoreCorrupt

    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError) as exc:
        raise StoreCorrupt("corrupt", f"{path}: cannot be read: {exc}") from exc
    try:
        meta, body = split(text)
    except FrontmatterError as exc:
        raise StoreCorrupt("corrupt", f"{path}: does not parse: {exc}") from exc
    ident = str(meta.get("id", ""))
    status = str(meta.get("status", ""))
    if not REQUEST_ID_RE.fullmatch(ident) or ident != path.stem:
        raise StoreCorrupt("corrupt", f"{path}: frontmatter id {ident!r} does not name this file")
    if status not in _statuses():
        raise StoreCorrupt(
            "corrupt", f"{path}: status {status!r} is not one of {', '.join(_statuses())}"
        )
    amendment = bool(meta.get("amendment", False))
    spike = str(meta.get("spike", ""))
    # The separating blank line after the closing fence is framing, not body:
    # cut it here, so the body written is the body read back, byte for byte,
    # across any number of rewrites.
    if body.startswith("\n"):
        body = body[1:]
    return {
        "id": ident,
        "title": str(meta.get("title", "")),
        "status": status,
        "received": str(meta.get("received", "")),
        "cycle": str(meta.get("cycle", "")),
        "amendment": amendment,
        "decision": str(meta.get("decision", "")),
        "spike": spike,
        "kind": "amendment" if amendment and not spike else ("spike" if spike else "change"),
        "body": body,
        "rel": f".factory/requests/{path.name}",
    }


def request_read(project, id: str) -> dict | None:
    """The request record, or ``None``; ``StoreCorrupt`` for a file that
    does not parse or validate."""
    path = request_path(project, id)
    safe_segment(id)
    return _read_path(path)


def requests_list(project, *, status=None, cycle=None, kind=None) -> list[dict]:
    """Every request, by number; the filters narrow. A file that does not
    parse or validate is never skipped."""
    directory = requests_dir(project)
    found: list[dict] = []
    if not directory.is_dir():
        return found
    for path in sorted(directory.glob("*.md")):
        record = _read_path(path)
        if record is None:
            continue
        if status is not None and record["status"] != status:
            continue
        if cycle is not None and record["cycle"] != cycle:
            continue
        if kind is not None and record["kind"] != kind:
            continue
        found.append(record)
    found.sort(key=_number)
    return found


def requests_queued(project) -> list[dict]:
    """The queued requests, oldest number first: the queue's order."""
    return requests_list(project, status="queued")


def amendments_active(project, cycle: str) -> list[dict]:
    """The cycle's active amendment requests, oldest number first: the one
    query the route's ``_amendment_phase`` (rows 10 and 14) and the plan
    checkpoint's D10 read through (WR-survey-story-10, WR-survey-story-C1-4).
    The feature frame and the unmet-precondition check still type their own
    ``requests_list`` over every cycle; they move onto this query,
    cycle-scoped, when survey-build builds the frame's tables."""
    return requests_list(project, cycle=cycle, kind="amendment", status="active")


def spike_release_due(project, item: dict) -> bool:
    """D10's judgement, one home for the write and the read: the request's
    spike holds a verdict recorded after the request was ``received`` —
    :func:`_reconcile_spikes` marks the request ``done`` by it, and the
    route's read-only hold (``surveys.settle.held_by``) judges the release
    by it. The spikes module absent reads as not due."""
    try:
        from .spikes import named_entry
    except ImportError:
        return False
    if not item.get("spike"):
        return False
    entry = named_entry(project, item["spike"])
    if not entry:
        return False
    recorded = str(entry.get("recorded", ""))
    if not entry.get("verdict", "") or not recorded:
        return False
    from .store import parse_time

    return parse_time(recorded) > parse_time(item["received"])


def _number(record: dict) -> int:
    match = REQUEST_ID_RE.fullmatch(record["id"])
    return int(match.group(1)) if match else 0


def request_set(project, id: str, *, status: str, cycle: str = "") -> dict:
    """Move one request to ``status``; the transition table of 5.2 walked
    here. The read, the table walk and the write are one critical section,
    so two overlapping calls cannot walk the table against different reads
    (5.2). The same status again is a no-op; any other pair is
    ``bad_transition``. ``queued`` to ``active`` needs ``cycle``, else
    ``cycle_required``."""
    from .store import locked

    with locked(project, "flush.lock"):
        record = request_read(project, id)
        if record is None:
            raise StoreRefused("unknown", f"no request {id!r}")
        if status == record["status"]:
            return record
        if status == "active" and not cycle:
            raise StoreRefused("cycle_required", "making a request active needs its cycle")
        allowed = {
            ("queued", "active"),
            ("queued", "dropped"),
            ("active", "dropped"),
            ("active", "done"),
        }
        if (record["status"], status) not in allowed:
            raise StoreRefused("bad_transition", f"{record['status']} cannot become {status}")
        record["status"] = status
        if cycle:
            record["cycle"] = cycle
        _write(request_path(project, id), record, record["body"])
    return record


# -------------------------------------------------------- the settlements ---


def settlement_wants(kind: str, choice: str, values) -> str:
    """``amendment`` for a settled ``spec-gap amend``, ``spike`` for a
    settled ``blocked open-spike``, ``""`` for every other pair. A spike
    name that ``spikes.NAME_RE`` does not fully match refuses ``bad_name``;
    without the spikes module, ``not_built``."""
    values = values or {}
    wanted = ""
    if kind == "spec-gap" and choice == "amend":
        wanted = "amendment"
    elif kind == "blocked" and choice == "open-spike":
        wanted = "spike"
    if wanted == "spike":
        name = str(values.get("name", ""))
        try:
            from .spikes import NAME_RE
        except ImportError:
            raise StoreRefused(
                "not_built", "the spike register is not built yet; the name is not checked"
            ) from None
        if not NAME_RE.fullmatch(name):
            raise StoreRefused("bad_name", f"{name!r} is not a spike name")
    return wanted


def fast_route_amend_check(project, cycle, record, choice: str, values, note: str,
                           *, now: str) -> None:
    """ORCH-944's settle check, a row of
    :data:`state.decisions.SETTLE_CHECKS`: an ``amend`` of the feature
    frame's own ``spec-gap`` decision — the bare id ``spec-gap.feature`` —
    in a cycle of the feature workflow whose route is a fast one or not yet
    written (the kinds and the route asked of
    :func:`state.cycles.feature_cycle_on_a_fast_route`, the predicate the
    dead-end rule's reader asks too, beside the decision's kind and choice
    here) refuses
    ``fast_route_amend``, the named limit C1's sentence with the way out.
    Nothing is written; on a standard route, and in a plan run, the settle
    answers as the base answers and the amendment request is written. The
    refusal stands where the amendment could never be held: the survey
    marks a run as holding the amendment only where the cycle's route reads
    ``standard`` (:func:`surveys.feature._mark_amendment`), so every later
    run of a fast-route amend was refused at the route gate, a dead end a
    person met after the settle."""
    from .cycles import feature_cycle_on_a_fast_route

    if str(record.get("kind", "")) != "spec-gap" or choice != "amend":
        return
    if str(record.get("id", "")).split("@", 1)[0] != "spec-gap.feature":
        return
    if feature_cycle_on_a_fast_route(project, cycle) is None:
        return
    raise StoreRefused(
        "fast_route_amend",
        "1.0 keeps amendments out of a fast-route cycle: descope this "
        "change, then /vsdd-factory:feature closes the cycle with no "
        "release, then file it again with the request corrected and the "
        "request starts",
    )


def settlement_sync(project, cycle: str, record: dict) -> dict | None:
    """The one settlement interface's second half: make this settled
    decision's request exist, active, keyed on ``(cycle, decision,
    received)`` (D2). An active request of the same decision with another
    ``received``, or of another kind, becomes ``dropped`` — a record
    re-settled to a choice that wants no request drops its active request
    too — and a ``done`` one is left. Returns the request record, or
    ``None`` when nothing is wanted.

    A record treated as settled that carries no ``settled`` stamp refuses
    ``request_invalid``."""
    from .store import locked

    stamp = str(record.get("settled", ""))
    if record.get("status") != "open" and not stamp:
        raise StoreRefused("request_invalid", f"{record.get('id', '?')} carries no settled stamp")
    decision = str(record.get("id", ""))
    wanted = settlement_wants(
        str(record.get("kind", "")), str(record.get("choice", "")), record.get("values", {})
    )
    if record.get("status") == "open":
        return None
    with locked(project, "flush.lock"):
        # The drop pass runs for every settled record, one that re-settled
        # from amend to a choice wanting nothing included.
        for item in requests_list(project, cycle=cycle):
            if item["status"] != "active" or item["decision"] != decision:
                continue
            if not wanted or item["received"] != stamp or item["kind"] != wanted:
                request_set(project, item["id"], status="dropped")
        if not wanted:
            return None
        mine = [
            item
            for item in requests_list(project, cycle=cycle)
            if item["decision"] == decision and item["received"] == stamp
        ]
        if mine:
            return mine[0]
        from .minting import on as _mint_on

        if _mint_on(project):
            # T-MINT: the settle runs in a hook, with its deadline and no
            # network, inside this flush lock; the request is owed and the
            # next reconcile — outside this lock, after the command's
            # opening sync — mints it (plan D3).
            return None
        ident = _next_id(project)
        label = "Amendment" if wanted == "amendment" else "Spike"
        meta = {
            "id": ident,
            "title": f"{label}: {decision}@{cycle}",
            "status": "active",
            "received": stamp,
            "cycle": cycle,
            "amendment": wanted == "amendment",
            "decision": decision,
            "spike": str(record.get("values", {}).get("name", "")) if wanted == "spike" else "",
        }
        body = _settlement_body(
            project, cycle, decision, stamp, str(record.get("note", "")), meta
        )
        _write(request_path(project, ident), meta, body)
    return request_read(project, ident)


def _settlement_body(project, cycle: str, decision: str, stamp: str, note: str, meta: dict) -> str:
    """D3's body: the first line, the note, the packet's text — folded the
    way :func:`_write` folds, then cut to the byte budget the cap leaves, the
    packet first and on a character boundary, the note after it; the first
    line is always kept. The measure is the folded bytes, because every fold
    adds a byte: measuring the unfolded text would admit a packet that
    ``_write`` then refuses ``over_cap``. The budget also reserves the bytes
    a later transition spends when it re-writes the same body under a longer
    status word."""
    from .cycles import cycle_dir

    packet = _packet_text(cycle_dir(project, cycle) / "decisions" / f"{decision}.md")

    def assembled(a_note: str, a_packet: str) -> str:
        lines = [f"Decision {decision}@{cycle}, settled {stamp}"]
        if a_note:
            lines.extend(["", a_note])
        if a_packet:
            lines.extend(["", a_packet])
        return "\n".join(lines)

    cap = _cap()
    if cap is None:
        return assembled(note, packet)

    def size(a_note: str, a_packet: str) -> int:
        """The bytes :func:`_write` writes for this body: the fold runs
        first, exactly as there."""
        body = "\n".join(
            piece for raw in assembled(a_note, a_packet).split("\n") for piece in _fold(raw)
        )
        return len(_render(meta, body))

    # A later transition re-writes the same body under the status table, so
    # the cut leaves the head-room that trade can spend — the same measure
    # every write keeps (WR-cycles-C2-1) — and the re-write cannot land
    # over_cap.
    budget = cap - _headroom(meta)

    if size(note, packet) <= budget:
        return assembled(note, packet)

    def longest_prefix(text: str, other: str) -> str:
        """The longest prefix of ``text`` whose body size beside ``other``
        fits the budget (``size`` is symmetric in its two parts, so ``other``
        may stand in either slot). The size never shrinks as the prefix
        grows, so the predicate is monotone and the search exact."""
        low, high = 0, len(text)
        while low < high:
            middle = (low + high + 1) // 2
            if size(other, text[:middle]) <= budget:
                low = middle
            else:
                high = middle - 1
        return text[:low]

    if size(note, "") <= budget:
        # The note fits whole; the packet is cut to the bytes the budget
        # leaves.
        packet = longest_prefix(packet, note) if packet else ""
        return assembled(note, packet)
    note = longest_prefix(note, "")
    packet = ""
    return assembled(note, packet)


def _packet_text(path) -> str:
    """The decision packet's text, for the request body; absent reads as
    nothing."""
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError:
        return ""


def requests_reconcile(project, cycle: str) -> list[str]:
    """Bring the cycle's request files level with its decisions (5.2's third
    row): the queued request an open cycle's record names is made ``active``
    (the recovery of a kill between the opening's two writes, 5.2 row 1),
    ``settlement_sync`` runs for every settled ``spec-gap`` and ``blocked``
    decision, then D10 — an active spike request becomes ``done`` once its
    spike holds a verdict recorded after the request was received. Returns
    the ids changed or created."""
    from .cycles import cycle_read
    from .decisions import decisions_list
    from .store import locked

    changed: list[str] = []
    with locked(project, "flush.lock"):
        before = {item["id"]: item["status"] for item in requests_list(project, cycle=cycle)}
        opened = cycle_read(project, cycle)
        if opened is not None and not opened.get("closed"):
            named = str(opened.get("request", ""))
            if REQUEST_ID_RE.fullmatch(named):
                attached = request_read(project, named)
                if (
                    attached is not None
                    and attached["status"] == "queued"
                    and attached["cycle"] in ("", cycle)
                ):
                    request_set(project, named, status="active", cycle=cycle)
        for _qualified, decision_record in decisions_list(project, cycle=cycle):
            if decision_record.get("kind") not in ("spec-gap", "blocked"):
                continue
            try:
                settlement_sync(project, cycle, decision_record)
            except StoreRefused as exc:
                if exc.code != "not_built":
                    raise
                # Without the spike register a blocked settlement's request
                # cannot be checked; the amend settlements carry on (D10).
                continue
        after = {item["id"]: item["status"] for item in requests_list(project, cycle=cycle)}
        changed.extend(ident for ident, state in after.items() if state != before.get(ident))
        changed.extend(_reconcile_spikes(project, cycle))
    # The owed requests are minted here, outside the lock; then D10 is run
    # over what the mint just wrote — a spike request whose spike closed
    # before the request stood is done now, not at the next reconcile
    # (WR-team-mint-9). The second pass runs only when something was
    # minted: D10 already ran under the lock, and with team use off
    # nothing runs differently (WR-team-mint-C1-2).
    minted_now = _mint_owed(project, cycle)
    changed.extend(minted_now)
    if minted_now:
        changed.extend(_reconcile_spikes(project, cycle))
    # One reconcile can both create a request and — D10, the ledger's verdict
    # recorded after the settled stamp — make it done: each id once, in
    # first-seen order (5.2 row 3; WR-cycles-C2-4).
    return list(dict.fromkeys(changed))


def owed(project, cycle: str) -> list[dict]:
    """The cycle's settled decisions whose request does not stand yet
    (T-MINT): read through :func:`decisions_list`, so a settlement this
    clone has not published reads as it was left open and is never owed
    (team-records 3.1), for which :func:`settlement_wants` names a request
    and no request of that decision and settled stamp stands."""
    from .decisions import decisions_list
    from .store import StoreRefused as _refused

    out: list[dict] = []
    for _qualified, record in decisions_list(project, cycle=cycle):
        kind = str(record.get("kind", ""))
        if kind not in ("spec-gap", "blocked"):
            continue
        if str(record.get("status", "open")) == "open":
            continue
        stamp = str(record.get("settled", ""))
        if not stamp:
            continue
        try:
            wanted = settlement_wants(kind, str(record.get("choice", "")),
                                      record.get("values", {}))
        except _refused as exc:
            if exc.code == "not_built":
                continue  # no spike register: the request cannot be checked
            raise
        if not wanted:
            continue
        decision = str(record.get("id", ""))
        if any(item["decision"] == decision and item["received"] == stamp
               for item in requests_list(project, cycle=cycle)):
            continue
        out.append(record)
    return out


def _mint_owed(project, cycle: str) -> list[str]:
    """Mint the requests :func:`owed` names, one mint an owed decision,
    outside ``flush.lock`` (plan D3); the ids made. Team use off owes
    nothing. A failed mint refuses ``not_minted`` and leaves
    :func:`requests_reconcile`: the callers answer a reconcile that cannot
    complete, and the request stays owed."""
    from . import mint_sites as ms
    from .minting import on as _mint_on
    from .store import locked

    root = root_of(project)
    if not _mint_on(root):
        return []
    made: list[str] = []
    for record in owed(project, cycle):
        wanted = settlement_wants(str(record.get("kind", "")),
                                  str(record.get("choice", "")),
                                  record.get("values", {}))
        if not wanted:
            continue
        decision = str(record.get("id", ""))
        stamp = str(record.get("settled", ""))
        spike_name = str((record.get("values") or {}).get("name", "")) \
            if wanted == "spike" else ""
        label = "Amendment" if wanted == "amendment" else "Spike"
        title = f"{label}: {decision}@{cycle}"
        render_refused: list = []

        def render(ident: str, _meta_fields=(
                title, stamp, cycle, wanted, decision, spike_name, record)):
            _title, _stamp, _cycle, _wanted, _decision, _spike, _record = _meta_fields
            # the mint's sync may have brought the rival request in: look
            # again for what would make the mint needless (plan 3.1), the
            # reads under flush.lock inside the mint's sync.lock
            with locked(project, "flush.lock"):
                for item in requests_list(project, cycle=cycle):
                    if item["decision"] == _decision and item["received"] == _stamp:
                        raise StoreRefused(
                            "exists", f"{item['rel']} already holds "
                            f"{_decision}'s request of {_stamp}"
                        )
            meta = {
                "id": ident,
                "title": _title,
                "status": "active",
                "received": _stamp,
                "cycle": _cycle,
                "amendment": _wanted == "amendment",
                "decision": _decision,
                "spike": _spike,
            }
            body = _settlement_body(project, cycle, _decision, _stamp,
                                    str(_record.get("note", "")), meta)
            rel = f".factory/requests/{ident}.md"
            try:
                data = _bytes(Path(root) / rel, meta, body)
            except StoreRefused as exc:
                render_refused.append(exc)
                raise
            return rel, data

        def found(_decision=decision, _stamp=stamp):
            for item in requests_list(project, cycle=cycle):
                if item["decision"] == _decision and item["received"] == _stamp:
                    return item["id"], item["rel"]
            return None

        values = {
            "title": title,
            "received": stamp,
            "cycle": cycle,
            "amendment": wanted == "amendment",
            "decision": decision,
            "spike": spike_name,
        }
        result = ms.through(root, "change-request", "", values, render, found=found)
        if not result["ok"]:
            if render_refused:
                raise render_refused[0]
            raise StoreRefused("not_minted", ms.line(result))
        if result["state"] != "found":
            made.append(result["id"])
    return made


def _reconcile_spikes(project, cycle: str) -> list[str]:
    """D10: the ledger is the truth, and an older spike of the name releases
    nothing. Without the spikes module every request stays as it is. The
    judgement is :func:`spike_release_due`, shared with the route's
    read-only hold."""
    changed: list[str] = []
    for item in requests_list(project, cycle=cycle, kind="spike", status="active"):
        if spike_release_due(project, item):
            request_set(project, item["id"], status="done")
            changed.append(item["id"])
    return changed
