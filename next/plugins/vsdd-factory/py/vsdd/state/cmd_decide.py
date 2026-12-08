"""``vsdd decide`` (commands/decide.md; plan records.md section 3).

``vsdd decide <id> <choice> [key=value ...] [-- note]`` — parsed from the raw
tokens by the one grammar. Settles by writing the decision record and nothing
else; exit 0 settled, 1 refused by ``settle_decision`` (and, with team use
on, a settlement the remote does not hold yet), 2 for bad grammar and
for a caller that is not a person. On a team clone it syncs before the
settle and after it, the closing sync carrying the record alone, so the
answer is on the remote when the command returns (T-SETTLE). It logs
``decision.recorded`` or ``decision.refused`` as session ``terminal``; the
stores log nothing.
"""

from __future__ import annotations

from ..cli.dispatch import Command, Reply, Refuse
from ..events import TERMINAL_SESSION, EventLog, events_dir_for
from .decisions import (
    UNPUBLISHED_MESSAGE,
    parse_decide,
    record_location,
    settle_decision,
    team_use_on,
    unpublished_ids,
)
from .store import DecisionRefused, StoreError


def _log(log: EventLog, type_: str, **fields) -> None:
    """Log, but never raise: the event is the record's witness, and a log
    failure after the settle must not crash the command."""
    try:
        log.log(type_, **fields)
    except Exception:
        pass


def _answer(decision, error: str, message: str, choices, published: bool,
            sync_state: str):
    """The reply's every key (plan widen/wave-5/team-records.md 3.2). A
    settled approval of a capped review answers with the count beside the
    note (ORCH-712): ``open_findings`` — the record's count, said in
    ``message`` as ``approved with <n> finding open`` (``findings`` when
    the count is not one, the refusal's own noun). A refused call, and
    every settlement that is not such an approval, answer exactly as
    before: the guard on ``error`` keeps the ``unpublished`` refusal of a
    closing sync, whose record already carries the count, saying the
    refusal's own words (co-final-product-190-C1-2)."""
    answer = {
        "decision": decision,
        "error": error,
        "message": message,
        "choices": list(choices or []),
        "published": bool(published),
        "sync": str(sync_state),
    }
    count = decision.get("open_findings") if isinstance(decision, dict) else None
    if error == "" and isinstance(count, int) and not isinstance(count, bool) \
            and count > 0:
        answer["open_findings"] = count
        counted = f"{count} finding{'' if count == 1 else 's'} open"
        answer["message"] = f"approved with {counted}"
    return answer


def _run(inv, args) -> Reply:
    inv.require_person("decide")
    log = EventLog(events_dir_for(inv.root), TERMINAL_SESSION)
    tokens = list(args.tokens)
    try:
        ident, choice, pairs, note = parse_decide(tokens)
    except StoreError as exc:
        ident = tokens[0] if tokens else ""
        choice = tokens[1] if len(tokens) > 1 else ""
        _log(log, "decision.refused", decision=ident, choice=choice, code=exc.code)
        raise Refuse(f"decide: {exc}") from exc
    team = team_use_on(inv.root)
    sync_state = ""
    record_path = ""
    qualified = ""
    if team:
        # The opening sync: the settle answers the remote's records, and a
        # sync that does not end well (``synced``, and team-off's ``off``
        # and ``no_remote``) writes nothing (T-SETTLE).
        from .sync import sync as run_sync

        opened = run_sync(inv.root, "decide")
        sync_state = str(opened.get("state", ""))
        if not opened.get("ok"):
            _log(log, "decision.refused", decision=ident, choice=choice,
                 code=f"sync_{sync_state}")
            return Reply(ok=False, data=_answer(
                None, f"sync_{sync_state}",
                str(opened.get("remedy") or opened.get("error") or ""), [], False,
                sync_state,
            ))
        # The record's path and the qualified id, resolved once, before the
        # settle (3.2; WR-team-records-13): the path is the one the closing
        # sync flushes, the id the one the list is read by.
        record_path, qualified = record_location(inv.root, ident)
    try:
        record = settle_decision(inv.root, ident, choice, pairs, note, session_id="")
    except DecisionRefused as exc:
        _log(log, "decision.refused", decision=ident, choice=choice, code=exc.code)
        return Reply(ok=False, data=_answer(
            None, exc.code, str(exc), exc.choices, False, sync_state,
        ))
    except StoreError as exc:
        _log(log, "decision.refused", decision=ident, choice=choice, code=exc.code)
        return Reply(ok=False, data=_answer(
            None, exc.code, str(exc), [], False, sync_state,
        ))
    _log(log, "decision.recorded", decision=record.get("id", ""), choice=choice)
    if team:
        return _publish(inv, log, record, qualified, record_path)
    # ORCH-184: the terminal settle commits its own record through the flush
    # every other writer uses — the state directory is clean after it, what
    # status's own check calls clean.
    from .commits import flush

    flush(inv.root, f"decide {record.get('id', '')}")
    return Reply(data=_answer(record, "", "", [], True, sync_state))


def _publish(inv, log: EventLog, record: dict, qualified: str, path: str) -> Reply:
    """The closing sync, carrying the record alone (T-SETTLE): the answer is
    on the remote when the command returns. Still listed at its end, the
    settlement is told and refused ``unpublished``."""
    from .store import root_of
    from .sync import sync as run_sync

    closed = run_sync(inv.root, "decide", paths=(path,) if path else ())
    sync_state = str(closed.get("state", ""))
    if closed.get("ok") and qualified and qualified not in unpublished_ids(root_of(inv.root)):
        return Reply(data=_answer(record, "", "", [], True, sync_state))
    _log(log, "decision.refused", decision=record.get("id", ""),
         choice=record.get("choice", ""), code="unpublished")
    return Reply(ok=False, data=_answer(
        record, "unpublished",
        UNPUBLISHED_MESSAGE.format(id=qualified, state=sync_state),
        [], False, sync_state,
    ))


COMMANDS = (
    Command(
        words=("decide",),
        summary="settle a decision: decide <id> <choice> [key=value ...] [-- note]",
        run=_run,
        needs="mounted",
        raw=True,
    ),
)
