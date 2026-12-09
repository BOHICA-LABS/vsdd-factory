"""The decisions rule (rules/decisions.md; plan wave-2 rules-order 3.5).

Delivery gate H7: a decision is settled only by a person. The person types
``/vsdd-factory:decide <id> <choice> [key=value ...] [-- note]``, the
platform fires ``UserPromptExpansion`` before any model reads the message,
and this rule settles the decision through the state design's one settle
function and hands the model the next command as context. Everything else is
refused, loudly, with the remedy its code carries.

``_refuse`` builds every block in the order the paths of plan 3.5 give, and
logs ``decision.refused`` with the decision, the choice and the code.
"""

from __future__ import annotations

import json
import os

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

#: The roads to a descope: the unit decisions whose rejected settle takes
#: the story out of the cycle (ORCH-1467, D2).
_SETTLE_ROADS = ("blocked", "finding", "spec-gap", "merge")

#: The sentence that names no story (co-final-product-290-C1-5, ORCH-1609):
#: what the hook answers for a fault of the read — the record stands by
#: then, and the hook never fails closed for the sentence's sake.
_FIXED_SENTENCE = ("the stories that named {story} as a dependency no longer "
                   "wait on it once the wave survey has taken it out; that "
                   "survey names them.")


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

    # The id is resolved once, before the settle (3.3): the qualified id is
    # what the settle settles and what the publish job names. After the
    # settle a bare id held by two cycles would resolve to nothing — both
    # records would then be stored settled.
    qualified = _where(root, ident)
    settled = _settle(ctx, root, ident, choice, values, note, qualified)
    if isinstance(settled, Block):
        return settled

    # ORCH-184: a typed settlement commits its own record through the flush
    # every other writer uses — with team use off no job is started, so
    # nothing else would commit it, and the state directory is clean after
    # the settle that status's own check calls clean. A fault of the commit
    # is a problem of status, never of the settlement (it never raises).
    # ORCH-1742: the flush is partial — the settled decision's own record
    # and packet, the subject's unit record, and the settle's request file
    # (ORCH-1876: no more than that — the cycle's whole tree would still
    # carry a pile of uncommitted records past the deadline) — so the pile
    # of uncommitted state files no longer rides the hook's call; what
    # stands beside the settle is left for the next whole flush.
    try:
        from ..state.commits import flush

        flush(root, f"decide {str(settled.get('id', ''))}",
              paths=_settlement_files(root, settled, qualified))
    except Exception:
        pass

    # The publish of a typed settlement on a team clone (T-SETTLE): the id
    # resolved before the settle, the job started after it. Nothing after
    # the record refuses — a fault of the publish is told, the decision
    # stands.
    try:
        published_note = _publish(ctx, root, qualified)
    except Exception as exc:
        published_note = _fallback_note(exc)
    text, system = _context(ctx, root, settled, note, tail_note=published_note,
                            qualified=qualified)
    ctx.log("decision.recorded", "info",
            decision=str(settled.get("id", "")), choice=str(settled.get("choice", "")))
    return Context(text=text, system=system)


def _settlement_files(root, settled, qualified: str) -> tuple[str, ...]:
    """ORCH-1742, narrowed by ORCH-1876: the state-relative paths the typed
    road's flush commits — the settled decision's own record and packet
    (the record the settle wrote; the packet the open wrote, standing
    uncommitted beside it in the world the landed settle test of ORCH-184
    pins), the subject's unit record (the closure the subject's own
    workflow wrote, uncommitted in that same world), and the request files
    a settled ``spec-gap amend`` or ``blocked open-spike`` leaves behind (a
    freshly minted one, and the same decision's active requests the settle
    drops; with team use on the settle mints no request — the next sync's
    reconcile does, D3 — and the clone record never leaves the clone,
    T-LOCAL). ORCH-1876: the cycle's whole tree is NOT named — with some
    thousands of uncommitted records under cycles/<cycle>/ (a plan's
    admissions written with no flush between them) the call still passed
    the hook's four-second deadline's end and the session showed the typed
    decision as blocked while it stood recorded; the call's work no longer
    grows with the pile, and the cycle's other records wait for the next
    whole flush, which commits them as it always did. Only the two listings
    sit under guards, and each costs its half alone — the settlement's own
    files are committed all the same, the way ``settle_decision``'s own
    guard around the sync keeps the record: a fault of the request store
    (a request file that does not parse, co-final-product-356-C1-2) costs
    the request half, a fault of the units tree (a cycle with no units tree
    to list) the unit-record half. The unit-record half raises no refusal
    of its own (co-final-product-381-C1-1): the suffix is the subject as it
    stands — the tail of the bare id the settle already validated — read
    against the listed names and never built into a path, where
    ``safe_segment`` of the subject alone would refuse ids it accepts
    whole (``blocked._x``) and empty the flush; where the units tree
    cannot be listed, the unit record waits for the next whole flush, as
    every flush fault leaves it today."""
    cycle = qualified.rpartition("@")[2] if qualified else ""
    if not cycle:
        return ()
    from ..state.store import StoreError, safe_segment

    bare = str(settled.get("id", ""))
    if not bare:
        return ()
    seg = safe_segment(cycle)
    own = [
        f"cycles/{seg}/decisions/{safe_segment(bare)}.json",
        f"cycles/{seg}/decisions/{safe_segment(bare)}.md",
    ]
    subject = bare.partition(".")[2]
    if subject:
        # The suffix is the subject as it stands — the tail of the bare id
        # the settle already validated (co-final-product-381-C1-1) — read
        # against the listed names and never built into a path:
        # ``safe_segment`` of the subject alone refuses ids it accepts
        # whole (``blocked._x``), and the refusal would empty the flush.
        try:
            from ..state.cycles import cycle_dir

            units = cycle_dir(root, seg) / "units"
            own.extend(
                f"cycles/{seg}/units/{name}"
                for name in sorted(os.listdir(units))
                if name.endswith(f".{subject}.json")
            )
        except OSError:
            pass
    try:
        from ..state.requests import requests_list

        for one in requests_list(root, cycle=cycle):
            ident = str(one.get("id", ""))
            if ident and str(one.get("decision", "")) == bare:
                own.append(f"requests/{ident}.md")
    except StoreError:
        pass
    return tuple(own)


def _where(root, ident: str) -> str:
    """The qualified id of the typed decision, resolved once before the
    settle (3.3) — the settle and the publish job both take it; ``""`` when
    it does not resolve here, and the settle then takes the id as typed and
    refuses in the store's own words."""
    from ..state.decisions import resolve_decision

    try:
        cycle, bare = resolve_decision(root, ident)
    except Exception:
        return ""
    return f"{bare}@{cycle}"


def _publish(ctx, root, qualified: str) -> str:
    """The publish of a typed settlement on a team clone (D33-20, PR7-5):
    the job layer's worker started and left — ``wait=0``, the rule's hook
    keeps its deadline and starts no network call of its own (D3) — keyed
    by the decision, with the fallback for the remedy. The note answers;
    nothing after the record refuses. Team use is asked first (the finding
    WR-team-records-2): a solo project is told no publish note at all, and
    an id that did not resolve there tells the fallback only on a team
    clone — the settlement stands unpublished until the next sync."""
    from ..state import claims, sync

    if not claims.team_on(root):
        return ""
    if not qualified:
        return (
            "The id does not resolve here; the next sync publishes the settlement."
        )
    try:
        from ..gates import jobs

        jobs.attach(
            root,
            sync.job_spec(root, session=ctx.session_id, label="", settle=qualified),
            wait=0,
            retry="vsdd sync",
        )
    except Exception as exc:
        return _fallback_note(exc)
    return (
        "It is being published; nothing acts on it until the remote holds it. "
        "If status still lists it: vsdd sync."
    )


def _fallback_note(exc: Exception) -> str:
    """The one fallback sentence (WR-team-records-13): a publish that did
    not start tells the next sync."""
    return (
        "The publication could not be started "
        f"({type(exc).__name__}: {exc}); the next sync publishes the settlement."
    )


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


def _settle(ctx, root, ident, choice, values, note, qualified: str = ""):
    """The settle, through the state design's one function; a refusal comes
    back as the block that names the retyping. The id settled is the
    qualified one ``_where`` resolved (3.3), or the id as typed when it did
    not resolve — the store refuses that in its own words."""
    from ..state import decisions
    from ..state.store import StoreBusy, StoreCorrupt, StoreError, StoreRefused

    try:
        return decisions.settle_decision(root, qualified or ident, choice, values, note,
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


def _context(ctx, root, settled, note: str = "", tail_note: str = "",
             qualified: str = "") -> tuple[str, str]:
    """The model's context: the decision, the choice and the next command;
    the typed note, held after the recorded sentence; the dependents'
    sentence of a descope road behind it (:func:`_dependents_sentence`);
    the publish note of a settlement on a team clone; the driver's resume
    line when the flag pauses at this decision in this session
    (rules/decisions.md step 5, word for word). A fault in the next command
    or the driver read is told after ``next:``, which the context always
    carries (the finding WR-rules-order-14)."""
    ident = str(settled.get("id", ""))
    choice = str(settled.get("choice", ""))
    pairs = " ".join(
        f"{key}={value}" for key, value in (settled.get("values") or {}).items()
    )
    recorded = f"{choice} {pairs}".strip()
    if note:
        recorded = f"{recorded} -- {note}".strip()
    system = f"vsdd-factory: decision {ident} recorded: {choice}"
    tail = ""
    nxt = _next_command(root)
    if isinstance(nxt, Block):
        tail = nxt.reason
    else:
        tail = f"next: {json.dumps(nxt, separators=(',', ':'))}"
    if tail_note:
        tail = f"{tail} {tail_note}"
    paused = _paused_line(ctx, root, ident, qualified)
    if isinstance(paused, Block):
        tail = f"{tail} {paused.reason}"
    elif paused:
        tail = f"{tail} {paused}"
    recorded_line = f"vsdd-factory: decision {ident} is recorded: {recorded}."
    dependents = _dependents_sentence(settled, qualified)
    if dependents:
        recorded_line = f"{recorded_line} {dependents}"
    return (f"{recorded_line} {tail}", system)


def _dependents_sentence(settled, qualified: str) -> str:
    """The dependents' words of the descope roads (ORCH-1467, D2; the words
    ORCH-1609), appended behind the recorded sentence for the decision typed
    in the session. Only for a settled, rejected decision of kind
    ``blocked``, ``finding``, ``spec-gap`` or ``merge`` whose unit fits the
    story grammar and whose cycle the typed id resolved to; ``""`` for
    every other settle (a `retry`, a `direct`, a `skip` — nothing was
    descoped). The form is decided once by the measure (the ruling to
    co-final-product-290-C1-5): the hook's whole call with the helper's
    read, on a specification of two thousand stories with the catalogue's
    index cold, took 4.004, 4.004 and 4.007 s at the runner's own four-second
    deadline — the helper's read alone 0.752, 0.755 and 0.783 s cold and
    0.507, 0.509 and 0.512 s warm (measured 2026-12-08) — so the typed road
    answers the fixed sentence always, which names no story, and reads no
    catalogue: the hook reads no clock and no count of stories at run time,
    and it never fails closed for the sentence's sake (the wave survey, at
    its own leisure, names the stories)."""
    ident = str(settled.get("id", ""))
    kind, _, unit = ident.partition(".")
    cycle = str(qualified or "").rpartition("@")[2]
    if (str(settled.get("status", "")) != "rejected" or not unit or not cycle
            or kind not in _SETTLE_ROADS):
        return ""
    from ..project import STORY_GRAMMAR

    if not STORY_GRAMMAR.fullmatch(unit):
        return ""
    return _FIXED_SENTENCE.format(story=unit)


def _next_command(root):
    """The route's object for the next command; a fault is told, never swallowed
    (plan 5.1)."""
    from ..state import route

    try:
        return route.next_step(root)
    except Exception as exc:
        return Block("", f"The next command could not be computed "
                         f"({type(exc).__name__}: {exc}).", "")


def _paused_line(ctx, root, ident, qualified: str = ""):
    """The resume sentence when the driver flag pauses at this decision in
    this session; a fault is told (plan 5.1). The flag's ``at`` and the
    settled decision are read in one form (the finding
    fix-route-waits-C1-3): the route's rows give the qualified id, the
    record's own id is bare, and the store's one resolver of an id's two
    forms reads the flag — a qualified id equals the bare one of the same
    cycle, a qualified id of another cycle is another decision."""
    from ..state import driver

    try:
        flag = driver.driver_read(root)
    except Exception as exc:
        return Block("", f"The driver flag could not be read "
                         f"({type(exc).__name__}: {exc}).", "")
    at = str(flag.get("at", ""))
    if (str(flag.get("state", "")) == "paused"
            and (at == ident or _same_decision(root, at, qualified))
            and str(flag.get("session", "")) == ctx.session_id):
        return _PAUSED_RESUME
    return ""


def _same_decision(root, at: str, qualified: str) -> bool:
    """Whether the flag's ``at`` names the settled decision's qualified id,
    through the store's resolver of an id's two forms (the finding
    fix-route-waits-C1-3): ``x@c`` resolves to itself, a bare id to the
    ``x@c`` of the cycle that holds it; an id that resolves to nothing, or
    to more than one decision, names none here."""
    if not qualified:
        return False
    from ..state.decisions import resolve_decision

    try:
        cycle, bare = resolve_decision(root, at)
    except Exception:
        return False
    return f"{bare}@{cycle}" == qualified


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
    if code == "no_identity":
        return "Set the two lines git names, then type the command again."
    if code == "not_open":
        # ORCH-49: the decision is already settled — the retype the general
        # line asks for is refused the same way, so the remedy is its own.
        return ("The decision is settled; nothing is to be typed; "
                "vsdd status shows what is open.")
    if code == "stale":
        # Read with ORCH-49 and measured: the record stays open and the
        # digest is recomputed live, so the retype is refused ``stale``
        # again; the step that opened the decision re-opens it.
        return ("What the decision approves has changed since it was opened; "
                "typing the command again is refused the same way; the step "
                "that opened the decision re-opens it.")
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
