"""The decisions rule (rules/decisions.md; plan wave-2 rules-order 3.5).

Delivery gate H7: a decision is settled only by a person. The person types
``/vsdd-factory:decide <id> <choice> [key=value ...] [-- note]``, the
platform fires ``UserPromptExpansion`` before any model reads the message,
and this rule settles the decision through the state design's one settle
function and hands the model the next command as context. Everything else is
refused, loudly, with the retyping line.

``_refuse`` builds every block in the order the paths of plan 3.5 give, and
logs ``decision.refused`` with the decision, the choice and the code.
"""

from __future__ import annotations

import json

from ..hooks.model import Block, Context

__all__ = ["check", "SELFTEST_CASES", "COMMAND"]

#: The typed command the rule settles (the events table's matcher).
COMMAND = "vsdd-factory:decide"

_NOT_TYPED = (
    "A person types this command; in a terminal: vsdd decide <id> <choice>.")

_PAUSED_RESUME = (
    "The driver was paused at this decision. Resume the driver loop: start "
    "the command in `next` with the Workflow tool and continue."
)

_DRIVER_SESSION = "sess_decision_selftest"


def check(ctx, cfg):
    """Settle one typed decision, or refuse it with the line that fixes it."""
    if ctx.event != "UserPromptExpansion" or ctx.prompt_command != COMMAND:
        return None
    if ctx.agent_id or ctx.agent_type:
        return _refuse(ctx, "", "not_typed", _NOT_TYPED, "")
    if (ctx.raw.get("expansion_type") or "") != "slash_command":
        return _refuse(ctx, "", "not_typed", _NOT_TYPED, "")
    if not ctx.session_id:
        return _refuse(ctx, "", "not_typed", _NOT_TYPED, "")
    tokens = (ctx.prompt_args or "").split()
    ident, choice, values, note = "", "", [], ""
    try:
        ident, choice, values, note = _parse(tokens)
    except Grammar as exc:
        return _refuse(ctx, "", "bad_grammar", _grammar_line(exc), "")
    except StoreFault as exc:
        return _refuse(ctx, "", "store_failed",
                       f"The decision store failed ({exc}). Report the fault.")

    root = ctx.root or ctx.cwd
    from ..state import mount

    try:
        mounted = mount.detect(root)
    except Exception as exc:
        return _refuse(ctx, ident, "state_unmounted",
                       f"The state could not be read "
                       f"({type(exc).__name__}: {exc}).", choice)
    if mounted != "ready":
        return _refuse(ctx, ident, "state_unmounted", "Run /vsdd-factory:status --fix.",
                       choice)

    settled = _settle(ctx, root, ident, choice, values, note)
    if isinstance(settled, Block):
        return settled

    text, system = _context(ctx, root, settled)
    ctx.log("decision.recorded", "info",
            decision=str(settled.get("id", "")), choice=str(settled.get("choice", "")))
    return Context(text=text, system=system)


def _parse(tokens):
    """The one grammar, the state design's (topic decisions): the id, the
    choice, the ``key=value`` pairs, the note after ``--``. A fault of no
    store type — a decision file that cannot be read, say — is the store's
    fault, not the grammar's (the finding WR-rules-order-14)."""
    from ..state.decisions import parse_decide
    from ..state.store import StoreRefused

    try:
        return parse_decide(tokens)
    except StoreRefused as exc:
        raise Grammar(str(exc)) from exc
    except Exception as exc:
        raise StoreFault(f"{type(exc).__name__}: {exc}") from exc


class Grammar(Exception):
    """The typed arguments are outside the one grammar."""


class StoreFault(Exception):
    """A fault of no store type rose while the grammar or the settle ran:
    answered as ``store_failed``, its type named (the finding
    WR-rules-order-14)."""


def _grammar_line(exc) -> str:
    return (
        "Type /vsdd-factory:decide <id> <choice> [key=value ...] [-- note]."
        + (f" ({exc})" if str(exc) and "usage" not in str(exc) else "")
    )


def _settle(ctx, root, ident, choice, values, note):
    """The settle, through the state design's one function; a refusal comes
    back as the block that names the retyping."""
    from ..state import decisions
    from ..state.store import StoreBusy, StoreCorrupt, StoreError, StoreRefused

    try:
        return decisions.settle_decision(root, ident, choice, values, note,
                                         ctx.session_id)
    except StoreBusy:
        return _refuse(ctx, ident, "busy", "Type the command again.", choice=choice)
    except StoreCorrupt as exc:
        return _refuse(ctx, ident, "store_corrupt",
                       f"The decision store is unreadable ({exc}). Report the fault.",
                       choice=choice)
    except StoreRefused as exc:
        reason = str(exc).rstrip(".")
        fix = None
        if exc.code == "not_open":
            settled = _previous_choice(root, ident)
            if settled:
                # the sentence ends once: the caller adds the final period
                reason = f"{reason}. It was settled {settled[0]} at {settled[1]}"
        if exc.code in ("ambiguous", "bad_choice"):
            choices = getattr(exc, "choices", None) or []
            if choices:
                fix = "Type it again with one of: " + ", ".join(choices) + "."
        return _refuse(ctx, ident, exc.code, reason + ".", choice=choice, fix=fix)
    except StoreError as exc:
        return _refuse(ctx, ident, "store_failed",
                       f"The decision store failed ({exc}). Report the fault.",
                       choice=choice)
    except Exception as exc:
        # a fault of no store type still answers the rule's word, its type
        # named, never the runner's crash (the finding WR-rules-order-14)
        return _refuse(ctx, ident, "store_failed",
                       f"The decision store failed "
                       f"({type(exc).__name__}: {exc}). Report the fault.",
                       choice=choice)


def _previous_choice(root, ident):
    """The choice and moment of the settlement of ``ident``, for the
    ``not_open`` line; ``None`` when the record cannot be read."""
    from ..state.decisions import decision_read

    try:
        record = decision_read(root, ident)
    except Exception:
        return None
    if not record:
        return None
    return str(record.get("choice", "")), str(record.get("settled", ""))


def _context(ctx, root, settled) -> tuple[str, str]:
    """The model's context: the decision, the choice and the next command;
    the driver's resume line when the flag pauses at this decision in this
    session (rules/decisions.md step 5, word for word). A fault in the next
    command or the driver read is told after ``next:``, which the context
    always carries (the finding WR-rules-order-14)."""
    ident = str(settled.get("id", ""))
    choice = str(settled.get("choice", ""))
    pairs = " ".join(
        f"{key}={value}" for key, value in (settled.get("values") or {}).items()
    )
    recorded = f"{choice} {pairs}".strip()
    system = f"vsdd-factory: decision {ident} recorded: {choice}"
    tail = ""
    nxt = _next_command(root)
    if isinstance(nxt, Block):
        tail = nxt.reason
    else:
        tail = f"next: {json.dumps(nxt, separators=(',', ':'))}"
    paused = _paused_line(ctx, root, ident)
    if isinstance(paused, Block):
        tail = f"{tail} {paused.reason}"
    elif paused:
        tail = f"{tail} {paused}"
    return (f"vsdd-factory: decision {ident} is recorded: {recorded}. {tail}",
            system)


def _next_command(root):
    """The route's object for the next command; a fault is told, never swallowed
    (plan 5.1)."""
    from ..state import route

    try:
        return route.next_step(root)
    except Exception as exc:
        return Block("", f"The next command could not be computed "
                         f"({type(exc).__name__}: {exc}).", "")


def _paused_line(ctx, root, ident):
    """The resume sentence when the driver flag pauses at this decision in
    this session; a fault is told (plan 5.1)."""
    from ..state import driver

    try:
        flag = driver.driver_read(root)
    except Exception as exc:
        return Block("", f"The driver flag could not be read "
                         f"({type(exc).__name__}: {exc}).", "")
    if (str(flag.get("state", "")) == "paused"
            and str(flag.get("at", "")) == ident
            and str(flag.get("session", "")) == ctx.session_id):
        return _PAUSED_RESUME
    return ""


def _refuse(ctx, ident: str, code: str, reason: str, choice: str = "",
            fix: str | None = None) -> Block:
    """Every block: logged ``decision.refused`` with the choice, and loud;
    the retyping hint rides the fix line, never the reason
    (the finding WR-rules-order-14)."""
    ctx.log("decision.refused", "warn",
            decision=ident, choice=choice, code=code)
    return Block(code, reason, fix or _fix_line(code))


def _fix_line(code: str) -> str:
    if code == "state_unmounted":
        return "Run /vsdd-factory:status --fix."
    if code == "not_typed":
        return "A person types this command; in a terminal: vsdd decide <id> <choice>."
    if code == "bad_grammar":
        return "Type /vsdd-factory:decide <id> <choice> [key=value ...] [-- note]."
    if code == "busy":
        return "Type the command again."
    return "Type the command again with the line above in mind."


#: The selftest case: the rule's own payload, the typed command with no
#: arguments, refused ``bad_grammar`` through the real launcher
#: (session-rules 3.6; the M4 payload of probe round 7).
SELFTEST_CASES = (
    {
        "code": "bad_grammar",
        "payload": {
            "hook_event_name": "UserPromptExpansion",
            "session_id": _DRIVER_SESSION,
            "cwd": "{root}",
            "permission_mode": "default",
            "expansion_type": "slash_command",
            "command_name": "vsdd-factory:decide",
            "command_args": "",
            "prompt": "/vsdd-factory:decide",
        },
    },
)
