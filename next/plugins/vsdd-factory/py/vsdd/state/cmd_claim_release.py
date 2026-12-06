"""``vsdd claim release`` (commands/claim-release.md; plan widen/wave-5/
team-handoff.md 3.2).

Gives up a work claim this clone holds, after publishing the work it
covers. The main session and a person may call it (D33-4's author row); an
implementer is refused by the gate guard, not here. With team use off the
answer is the state ``off`` at exit 1 (``RESOLUTIONS-records.md`` T2): it
is a state of the claim, as ``free`` is — nothing is held, so nothing can
be released — and not a usage error. Exit 0 ``released``; exit 1 for every
other state; exit 2 (:class:`~vsdd.cli.dispatch.Refuse`) for a bad scope
or a scope whose claim's cycle cannot be determined.
"""

from __future__ import annotations

import argparse

from ..cli.dispatch import Command, Reply, Refuse
from .store import root_of

__all__ = ["COMMANDS"]

_SUMMARY = ("give up a work claim this clone holds, after publishing the "
            "work it covers")


def configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("scope", help="the scope of the claim, story.S-7.03 or cycle or spec")
    parser.add_argument("--cycle", metavar="id", default="",
                        help="the cycle whose claim it is; else the one cycle holding it")


def run(inv, args) -> Reply:
    from .claims import ClaimError
    from .handoff import release
    from .store import StoreBusy, StoreCorrupt, StoreRefused

    root = root_of(inv.root)
    scope = str(args.scope or "").strip()
    cycle = str(args.cycle or "").strip()
    try:
        answer = release(root, scope, cycle)
    except ClaimError as exc:
        # The usage refusal, exit 2: a scope that does not parse, no cycle
        # or several holding it (WR-team-handoff-6: this, and only this,
        # is the command's exit 2).
        raise Refuse(f"claim release: {exc} (the scopes are story.<id>, cycle, "
                     "spec, open and open.hotfix)") from exc
    except StoreBusy as exc:
        return _busy(root, scope, cycle, exc)
    except StoreCorrupt as exc:
        return _fault(root, scope, cycle, "failed", exc)
    except StoreRefused as exc:
        return _fault(root, scope, cycle, "failed", exc)
    text = _text(answer)
    code = 0 if answer.get("ok") else 1
    return Reply(ok=bool(answer.get("ok")), data=dict(answer), text=text, code=code)


def _display_cycle(root, scope: str, typed: str) -> str:
    """The cycle the command's answers display: the one the caller typed,
    else the one the claim files name — best effort beside the fault, the
    walk's OSError its only real fault (WR-team-handoff-C2-3: the broad
    catch hid every other fault of the reader)."""
    found = str(typed or "")
    if not found:
        try:
            from .handoff import _cycles_holding

            holding = _cycles_holding(root, scope)
            found = holding[0] if holding else ""
        except OSError:
            found = ""
    return found


def _busy(root, scope: str, typed: str, exc: Exception) -> Reply:
    """Another process held ``sync.lock`` through the wait: exit 1
    ``busy``, the answer naming the cycle the caller typed or the claim
    files name, and the act to repeat (WR-team-handoff-6: ``vsdd status``
    names no act and an empty cycle prints nothing to repeat)."""
    found = _display_cycle(root, scope, typed)
    repeated = (f"vsdd claim release {scope} --cycle {found}" if found
                else f"vsdd claim release {scope}")
    answer = {
        "ok": False, "state": "busy", "scope": scope, "cycle": found,
        "claim": {}, "handoff": {}, "sync": {}, "error": str(exc),
        "remedy": f"run {repeated} again when the other sync ends",
    }
    return Reply(ok=False, data=answer, text=_text(answer), code=1)


def _fault(root, scope: str, typed: str, state: str, exc: Exception) -> Reply:
    """A store fault as an answer of the command, exit 1, the fault named
    with the file it names and the cycle the caller typed or the claim
    files name, as ``_busy`` names it (WR-team-handoff-6: not the usage
    exit; WR-team-handoff-C2-4: the found cycle is named, not only the
    typed one). The display's walk may meet the very fault answered here:
    the answer is owed regardless, the cycle display alone is dropped."""
    from .store import StoreCorrupt, StoreRefused

    try:
        found = _display_cycle(root, scope, typed)
    except (StoreCorrupt, StoreRefused):
        found = str(typed or "")
    answer = {
        "ok": False, "state": state, "scope": scope, "cycle": found,
        "claim": {}, "handoff": {}, "sync": {}, "error": str(exc),
        "remedy": "vsdd status",
    }
    return Reply(ok=False, data=answer, text=_text(answer), code=1)


def _text(answer: dict) -> str:
    lines = [
        f"{answer.get('scope', '')} of {answer.get('cycle', '')}: {answer.get('state', '')}",
    ]
    handoff = answer.get("handoff") or {}
    if handoff:
        lines.append(
            f"  handed: {handoff.get('state', '')}"
            + (f", red {handoff.get('red', '')}" if handoff.get("red") else "")
            + (f", pushed {str(handoff.get('pushed', ''))[:12]}"
               if handoff.get("pushed") else "")
        )
    sync = answer.get("sync") or {}
    if sync:
        lines.append(f"  sync: {sync.get('state', '')}")
    if answer.get("error"):
        lines.append(f"  error: {answer['error']}")
    if answer.get("remedy"):
        lines.append(f"  remedy: {answer['remedy']}")
    return "\n".join(lines)


COMMANDS = (
    Command(
        words=("claim", "release"),
        summary=_SUMMARY,
        run=run,
        configure=configure,
        needs="mounted",
    ),
)
