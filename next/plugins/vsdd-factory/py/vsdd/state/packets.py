"""Decision packets: what a person reads when a story waits (plan
survey-2.md 3.6, records/decision.md, finding D7).

:func:`render` builds the summary line and the packet; :func:`open_decision`
writes both through records' ``decision_open`` and logs ``decision.opened``.
The packet stays under 11,000 bytes, inside the record family's 12,000-byte
packet cap: the head (``# <id>``, the summary) and the whole choice section
are paid first and are never cut — the decide lines are the packet's point
(S4R-survey-2-C1-1) — and the decided and evidence blocks share the bytes
left over, whole lines dropped from their tail, each cut "(and N more)";
an earlier measure's also-said line yields before any other line: the
earlier measures' lines are paid from the bytes the fitted blocks leave, in
pool order, each whole while the budget bears it together with the one
count line for the rest, and where not even that count line fits it is
left out — the earlier measures' lines stand in the step record alone
(ORCH-1105).
Opening ``finding.<s>`` again replaces the record and the keys waived in it,
so the packet lists them ("repeat them to keep them"). Paths in a packet are
written relative to the project root (D33-21): a teammate's clone reads no
machine's absolute paths.
"""

from __future__ import annotations

from .store import root_of

__all__: list[str] = []  # the facade lists only state-api names

_PACKET_BUDGET = 11_000
_SUMMARY_CAP = 160
_MORE_LINES_SHOWN = 5
#: Characters of one evidence line: a single fat line (a step's long reason,
#: say) is clipped here, since the fit can only drop whole lines.
_LINE_CAP = 1_200
#: How far back from the cap a cut looks for a space (ORCH-285): prose is
#: cut at a word, but a word longer than this window — a long path, a name
#: with no space — is cut at the cap itself, its start kept.
_WORD_WINDOW = 80
#: Bytes of one stuck delivery line: multi-byte text can be several times
#: its character length in bytes, while the budget counts bytes, so the
#: delivery detail and needs_person are clipped by bytes (S4R-survey-2-C1-1).
_LINE_BYTES = 1_200


def _bytes(text: str) -> int:
    return len(text.encode("utf-8"))


def render(kind: str, story: str, detail: dict, *, root) -> tuple[str, str]:
    """The ``(summary, packet)`` for one decision: what is decided, the
    evidence, the kind's choice lines from records' ``KINDS``, and the decide
    line. ``detail`` is the assess decision row. The head and the choice
    section are kept whole; the decided and evidence blocks are fitted into
    the bytes that are left (S4R-survey-2-C1-1)."""
    root = root_of(root)
    ident = str(detail.get("id") or f"{kind}.{story}")
    summary = _scrub(_summary_line(ident, kind, story, detail), root)
    reason = str(detail.get("reason", "") or "")
    head_block = f"# {ident}\n\n{summary}\n\n"
    # The last line of every packet is the who-settles sentence (ORCH-166).
    tail_block = settle_line(ident) + "\n"
    choice_block = _choice_block(
        _choices(kind, ident, reason,
                 skips=bool(detail.get("skips")),
                 nothing_changed=bool(detail.get("nothing_changed")
                                      or detail.get("nothing_to_merge"))))
    body_budget = (_PACKET_BUDGET - _bytes(head_block) - _bytes(choice_block)
                   - _bytes(tail_block))
    decided = [
        _Earlier(_scrub(str(line), root)) if isinstance(line, _Earlier)
        else _scrub(line, root)
        for line in _decided(kind, story, detail, root)
    ]
    evidence = [_scrub(line, root) for line in _evidence(kind, story, detail, root)]
    decided_block, evidence_block = _fit(decided, evidence, max(body_budget, 0))
    packet = head_block + decided_block + evidence_block + choice_block + tail_block
    if _bytes(packet) > _PACKET_BUDGET:
        # Reachable only when head and choices alone cross the budget, which
        # the caps forbid (a 160-character summary, a bounded choice list):
        # the body clip of last resort (S4R-survey-2-10). Never an over-cap
        # packet — decision_open refuses over_cap — and the closure is
        # written either way.
        packet = packet.encode("utf-8")[:_PACKET_BUDGET].decode("utf-8", "ignore")
    return summary, packet


class _Earlier(str):
    """An earlier measure's also-said line on its way into the fit
    (ORCH-1105): a ``str``, so every scrub and clip reads it as a line, and
    the fit pays these only from the bytes the other blocks leave — the
    earlier measures' lines never push the position, the failing-gates
    block, the evidence or the last measure's lines out of the packet."""


def _earlier_count(number: int) -> str:
    """The one line that names the earlier measures' removal lines the fit
    hid (ORCH-1105): how many stand in the step record alone."""
    if number == 1:
        return ("One more removal line of an earlier measure stands in the "
                "step record alone.")
    return (f"{number} more removal lines of earlier measures stand in the "
            "step record alone.")


def _fit(decided: list[str], evidence: list[str], budget: int) -> tuple[str, str]:
    """Both blocks inside ``budget`` bytes (S4R-survey-2-C1-1): whole lines
    are dropped from the tail of the blocks until they fit — the evidence's
    first, the decided block's after — the cut named "(and N more)". At most
    ``_MORE_LINES_SHOWN`` evidence lines show while they fit. An earlier
    measure's also-said line (:class:`_Earlier`, ORCH-1105) never pushes
    another block out of the packet: the blocks are first fitted without any
    earlier measure's line and without the count line, and the earlier
    lines are then paid only from the bytes that fit leaves, never cutting a
    line the fit kept — in pool order, each whole while it fits in the room
    left together with the count line for the rest, the lines that do not
    fit named in one count line at the run's place, and where not even the
    count line fits it is left out. What is shown is built from what the
    fit kept: where the cut reached the plain lines before the run of
    earlier lines, no earlier line is said, and the count line stands right
    behind the kept prefix. The head and the choice section were paid
    before this runs, so the decide lines survive whatever the blocks do;
    the delivery detail and needs_person of a stuck packet were byte-clipped
    at the source (:func:`_stuck_extra`)."""
    e_all = [_clip(line) for line in evidence]
    d_all: list[str] = []
    earlier: set[int] = set()
    for line in decided:
        if isinstance(line, _Earlier):
            earlier.add(len(d_all))
            line = str(line)
        d_all.append(_clip(line))
    order = sorted(earlier)
    plain = [line for at, line in enumerate(d_all) if at not in earlier]
    d_shown = len(plain)
    e_shown = min(len(e_all), _MORE_LINES_SHOWN)
    while _bytes(_decided_block(plain, d_shown)) + _bytes(
        _evidence_block(e_all, e_shown)
    ) > budget:
        if e_shown > 0:
            e_shown -= 1  # one line fewer; the marker names what is still cut
        elif d_shown > 0:
            d_shown -= 1
        else:
            break  # nothing left to drop; the caller's body clip stands
    # ORCH-1105 as ruled (W1)/(W2): the earlier measures' lines are paid in
    # pool order, each whole, while the line still fits in the room left
    # together with the count line for the rest; the rest are named in the
    # one count line at the run's place. All-or-none does not stand.
    left = (budget - _bytes(_decided_block(plain, d_shown))
            - _bytes(_evidence_block(e_all, e_shown)))
    add: list[int] = []
    hidden = 0
    before_run = 0  # plain lines that stand before the run of earlier lines
    if order:
        before_run = sum(1 for at in range(order[0]) if at not in earlier)
        if d_shown >= before_run:
            # the run's place lies inside the kept prefix
            for pos, at in enumerate(order):
                if sum(_bytes(d_all[a]) + 1 for a in order[pos:]) <= left:
                    add.extend(order[pos:])  # every line still unpaid fits
                    break
                rest = len(order) - pos - 1
                need = _bytes(d_all[at]) + 1
                if rest:  # the count line for the rest must still fit too
                    need += _bytes(_earlier_count(rest)) + 1
                if need > left:
                    break
                add.append(at)
                left -= _bytes(d_all[at]) + 1
            hidden = len(order) - len(add)
            if not add and _bytes(_earlier_count(hidden)) + 1 > left:
                hidden = 0  # not even the count line fits: it is left out
        else:
            # (W1): the fit cut into the lines before the run: no earlier
            # line is said, and the count line stands right behind the kept
            # prefix, only while the room left bears it.
            if _bytes(_earlier_count(len(order))) + 1 <= left:
                hidden = len(order)
        # where not even the count line fits, it is left out: the earlier
        # measures' lines stand in the step record alone (ORCH-1105)
    # (W1): what is shown is built from what the plain fit kept — the kept
    # plain lines, the paid earlier lines or the count line at the run's
    # place where that place lies inside the kept prefix, and the plain
    # lines the fit dropped counted in the tail.
    shown_lines: list[str] = []
    if order:
        if d_shown >= before_run:
            shown_lines = (plain[:before_run]
                           + [d_all[at] for at in add]
                           + ([_earlier_count(hidden)] if hidden else [])
                           + plain[before_run:])
        else:
            shown_lines = (plain[:d_shown]
                           + ([_earlier_count(hidden)] if hidden else [])
                           + plain[d_shown:])
    else:
        shown_lines = list(plain)
    shown = len(shown_lines) - (len(plain) - d_shown)
    return _decided_block(shown_lines, shown), _evidence_block(e_all, e_shown)


def _clip(text: str, cap: int = _LINE_CAP) -> str:
    """The line cut to ``cap`` characters, the cut named, on a word
    boundary — never in the middle of one (ORCH-166); a word longer than
    :data:`_WORD_WINDOW` is cut at the cap itself, its start kept
    (ORCH-285)."""
    if len(text) <= cap:
        return text
    return _cut_word(text, cap) + " …"


def _cut_word(text: str, cap: int) -> str:
    """The text inside ``cap`` characters, cut after the last whole word the
    cap allows (ORCH-166: a reason is cut at a word, never mid-word), by the
    one cut rule (:func:`_cut`). Text within the cap stands whole — a word
    is never lost to the cut."""
    if len(text) <= cap:
        return text
    return _cut(text[:cap])


def _cut(cut: str) -> str:
    """The one cut rule of :func:`_clip`, :func:`_clip_bytes` and
    :func:`_cut_word` (ORCH-285): the cut falls back to the last space only
    when that space lies inside the last :data:`_WORD_WINDOW` characters of
    the cut; where the last word is longer, the text stands cut at the cap,
    so a long name keeps its first 1,200 characters and prose loses at most
    one word."""
    at = cut.rfind(" ")
    if at < 0 or at < len(cut) - _WORD_WINDOW:
        return cut
    return cut[:at].rstrip()


def _clip_bytes(text: str, cap: int = _LINE_BYTES) -> str:
    """The line cut to ``cap`` bytes, the cut named: the budget counts bytes,
    so a multi-byte line is capped by bytes too, at a word boundary
    (S4R-survey-2-C1-1; ORCH-166) — the same one rule, the window measured
    in bytes of the encoded cut (ORCH-285)."""
    if _bytes(text) <= cap:
        return text
    raw = text.encode("utf-8")[:cap]
    at = raw.rfind(b" ")
    if at >= 0 and at >= len(raw) - _WORD_WINDOW:
        raw = raw[:at].rstrip(b" ")
    return raw.decode("utf-8", "ignore") + " …"


def _decided_block(lines: list[str], shown: int) -> str:
    part = ["## What is decided", *lines[:shown]]
    if shown < len(lines):
        part.append(f"(and {len(lines) - shown} more)")
    return "\n".join(part) + "\n\n"


def _evidence_block(lines: list[str], shown: int) -> str:
    if not lines:
        return ""
    part = ["## The evidence", *lines[:shown]]
    if shown < len(lines):
        part.append(f"(and {len(lines) - shown} more)")
    return "\n".join(part) + "\n\n"


def _choice_block(lines: list[str]) -> str:
    return "\n".join(["## How to decide", "Settle with one of:", *lines, ""])


def open_decision(root, *, cycle: str, story: str, decision: dict, run: str) -> dict:
    """Records' ``decision_open`` with the rendered packet, and the event
    ``decision.opened``. Raises what ``decision_open`` raises."""
    from ..events import EventLog, events_dir_for
    from .decisions import decision_open
    from .runs import run_read

    root = root_of(root)
    kind = str(decision.get("kind", "") or "")
    summary, packet = render(kind, story, decision, root=root)
    record = decision_open(
        root,
        cycle=cycle,
        kind=kind,
        subject=story,
        reason=str(decision.get("reason", "") or ""),
        packet=packet,
    )
    session = str((run_read(root, run) or {}).get("session", "") or "unknown")
    EventLog(events_dir_for(root), session).log(
        "decision.opened",
        decision=record.get("id", ""),
        kind=kind,
        subject=story,
        run=run,
        summary=summary,
    )
    return record


# ------------------------------------------------------------------ pieces ---


def _summary_line(ident: str, kind: str, story: str, detail: dict) -> str:
    headline = str(
        detail.get("summary")
        or {
            "finding": "a review loop reached its cap with findings open",
            "spec-gap": "a reviewer showed the specification silent or wrong",
            "blocked": "the story cannot continue",
        }.get(kind, "the story needs a decision")
    )
    line = f"{ident}: {headline} (story {story})"
    if len(line) > _SUMMARY_CAP:
        # cut at a word, never in the middle of one (ORCH-166)
        line = _cut_word(line, _SUMMARY_CAP - 1).rstrip() + "…"
    return line


def _decided(kind: str, story: str, detail: dict, root) -> list[str]:
    if kind == "finding":
        return [
            f"The story {story} waited on its review until the cap: a person "
            "waives the findings, grants one direct round, or descopes the story."
        ]
    if kind == "spec-gap":
        return [
            f"A reviewer showed that the approved specification is silent or wrong "
            f"on a point the story {story} depends on: amend, or answer not-a-gap, "
            "or descope the story."
        ]
    if kind == "blocked":
        reason = str(detail.get("reason", "") or "")
        if detail.get("nothing_changed") or detail.get("nothing_to_merge"):
            # co-final-product-332-C2-1 (U3): the head line says what the
            # stop is and names descope and direct; it offers no retry, whose
            # line above names the dead end it is.
            lines = [
                f"The story {story} cannot continue"
                + (f" ({reason})" if reason else "")
                + ": the delivery found nothing to merge: descope it, or "
                "direct the next round."
            ]
        else:
            lines = [
                f"The story {story} cannot continue"
                + (f" ({reason})" if reason else "")
                + ": retry when the cause is gone, direct the next round, or "
                "descope."
            ]
        stuck = reason == "stuck"
        if stuck:
            lines.extend(_no_red_words(detail, root, story))
            lines.extend(_stuck_extra(root, story))
        return lines
    return [str(detail.get("detail", "") or "The story needs a decision.")]


def _no_red_words(detail: dict, root, story: str) -> list[str]:
    """The red gate's measured facts said in plain words (ORCH-757; row 75's
    answer, term (i)), before the stuck extras: what the gate measured on
    the story's base, that ``retry`` and ``direct`` end at the same stop
    while the behaviour stands, what a descope leaves as the removal
    measured it, and the removal lines the failing-gates block does not
    show, whole. Said only where the decision row carries the facts under
    ``no_red`` — the record's last ``red`` entry's facts, read by
    :func:`vsdd.state.unit_outcome._entry_facts`: every packet outside the
    ruling is equal byte for byte. (1) where every new test passed, that
    they passed on the story's base, with the count and the commit the gate
    measured; then, only there and where the step took no line out of the
    base, that the gate names no delivering story here (it can name one
    only where the step took lines out of the base; ORCH-740's naming is
    another round's), and only where no failed red entry of the record
    holds a removal line of a place — the gate itself names the story that
    wrote such a line, and the failing-gates block below may show it
    (ORCH-951). (2) where the step took out what the base holds and
    the entry holds no ``no red test``, what the gate measured, each with
    its count: the places it found, the red new tests it counted beside
    them, and that a test red only because lines of the base were taken out
    is no honest red — the gate's figures do not say of a red test that the
    removal made it red, so no more is said (ORCH-885); where the entry
    holds ``no red test``, the sentence of the removal alone, true of that
    line — with the passing of the new tests said only where the entry
    holds no skipped or unbuilt new test beside it (C1-1). (3) where a base
    test is gone, that it is gone, named. (4) where (1) is said and nowhere
    else — not beside a skipped or unbuilt new test, not for a base test
    gone alone, not for a removal alone: a second run can cure those, and
    the figures of a removal alone cannot bear the same stop (ORCH-885) —
    that retry and direct end at the same stop. (5) for every such
    decision, what a descope leaves, as measured: the worktree is removed,
    unless the step left a file uncommitted in it, and then the worktree and
    the file stay; the tests are merged nowhere; what was committed stays
    on the story's branch. (6) each whole removal line the failing-gates
    block does not show, after ``The red gate also said: `` — the lines of
    every failed red entry of the record (ORCH-951; one span with
    ``earlier_removal``, C1-2), the last entry's own first and the earlier
    failed entries' after it in record order (ORCH-1105), each flattened on
    one line the way the status sections flatten theirs, and read with that
    block's own reader and cap, so every removal line of the last measure
    stands in the packet exactly once, and a delivery the gate names is
    named in the packet with no further change (C1-3); the earlier
    measures' lines are paid in pool order, each whole while the budget
    bears it beside the packet's other blocks together with the one count
    line for the rest, and the lines that do not fit are named in that
    count line, itself said only while the budget bears it too; where not
    even that count line fits, it is left out (ORCH-1105)."""
    facts = detail.get("no_red")
    if not isinstance(facts, dict):
        return []
    lines: list[str] = []
    passed_all = bool(facts.get("passed_all"))
    removed = [str(place) for place in facts.get("removed") or []]
    also = [str(place) for place in facts.get("also") or []]
    also_open = [str(place) for place in facts.get("also_open") or []]
    gone = [str(item) for item in facts.get("gone") or []]
    earlier_removal = bool(facts.get("earlier_removal"))
    red = facts.get("red")
    if passed_all:
        count = facts.get("new")
        if isinstance(count, int) and not isinstance(count, bool) and count > 0:
            sentence = (f"The gate counted {count} new tests, and every one "
                        "of them passed on the story's base")
        else:
            sentence = "Every new test of the step passed on the story's base"
        sha = str(facts.get("sha", "") or "")
        if sha:
            sentence += f" (the gate measured commit {sha})"
        lines.append(sentence + ".")
        # ORCH-951: the sentence is said only where no failed red entry of
        # the record holds a removal line of a place — the gate names the
        # story that wrote such a line, and the failing-gates block below
        # shows it.
        if not (removed or also or also_open or earlier_removal):
            lines.append(
                "The gate names no delivering story here: it can name one "
                "only where the step took lines out of the base; a story "
                "the step's own account below names is the step's guess."
            )
    if removed:
        sentence = (
            "The red gate found that the step took out what the story's "
            f"base holds ({', '.join(removed)})"
        )
        if isinstance(red, int) and not isinstance(red, bool) and red > 0:
            sentence += f"; the gate counted {red} red new tests beside that"
        sentence += ("; a test that is red only because lines of the base "
                     "were taken out is no honest red.")
        lines.append(sentence)
    if also:
        lines.append(
            "The step also took out what the story's base holds "
            f"({', '.join(also)}), and its new tests still passed."
        )
    if also_open:
        lines.append(
            "The step also took out what the story's base holds "
            f"({', '.join(also_open)})."
        )
    if gone:
        lines.append(
            "A test of the story's base is gone from the step's tree: "
            + ", ".join(gone) + "."
        )
    if passed_all:
        lines.append(
            "While that behaviour stands on the base, retry and direct end "
            "at the same stop: the next run of the step meets the same red "
            "gate."
        )
    lines.append(
        "A descope takes the story out of the cycle and removes its "
        "worktree — save where the step left a file uncommitted in it: "
        "there the removal is not forced, and the worktree and the file "
        "stay; the tests its writer wrote are merged nowhere, and what "
        "was committed stays on the story's branch."
    )
    shown = _failing_gate_lines(root, story)
    said: list[str] = []
    pool = [str(line) for line in facts.get("lines") or []]
    last_count = facts.get("lines_last")
    if (not isinstance(last_count, int) or isinstance(last_count, bool)
            or not 0 <= last_count <= len(pool)):
        last_count = len(pool)  # a facts dict without the count: spare no line
    from .status_rule_errors import one_line
    for at, line in enumerate(pool):
        flat = one_line(line)  # a failure line stands on one line (ORCH-1106)
        rendered = _clip(_scrub(flat, root))
        if any(block.endswith(rendered) for block in shown):
            continue  # the failing-gates block shows it: the line stands there once
        if rendered in said:
            continue  # ORCH-951: an equal line of an earlier entry stands once too
        said.append(rendered)
        if at >= last_count:
            # an earlier measure's line: the fit may hide it for the packet's
            # other blocks, and the count line names what it hides (ORCH-1105)
            lines.append(_Earlier(f"The red gate also said: {flat}"))
        else:
            lines.append(f"The red gate also said: {flat}")
    return lines


def _stuck_extra(root, story: str) -> list[str]:
    """For ``stuck``: the position, the closure's last delivery state with its
    detail and needs_person, and the failing gate lines (VSA-09). Machine
    paths are scrubbed out of the tracked packet (D33-21) — before the byte
    clip, so no cut can carry a fragment of one in (S4R-survey-2-C2-1) — the
    delivery detail and needs_person are clipped by bytes (S4R-survey-2-C1-1)
    and the gate lines are character-clipped (S4R-survey-2-10). The gate lines
    come last: the fit cuts them, with "(and N more)", before the delivery
    facts."""
    from .cycles import closure_find

    closure = closure_find(root, "story", story) or {}
    lines = [f"Position: {closure.get('position', '')!r}."]
    delivery = closure.get("delivery") or {}
    state = str(delivery.get("state", "") or "")
    if state:
        lines.append(f"Last delivery state: {state}.")
        if delivery.get("detail"):
            # Scrub before the byte clip (S4R-survey-2-C2-1): a cut landing
            # inside the project root's path would leave a prefix _scrub no
            # longer matches, and a machine path fragment into the packet.
            lines.append(f"Delivery said: {_clip_bytes(_scrub(str(delivery['detail']), root))}")
        if state == "refused" and delivery.get("needs_person"):
            lines.append(
                f"A person is needed: {_clip_bytes(_scrub(str(delivery['needs_person']), root))}."
            )
        elif state == "awaiting_merge" and delivery.get("needs_person"):
            # G4B-4: a waiting merge names the person it waits for too
            # (configured, dependency or protected_path).
            lines.append(
                f"A person is needed: {_clip_bytes(_scrub(str(delivery['needs_person']), root))}."
            )
    failing = _failing_gate_lines(root, story)
    if failing:
        lines.append("Failing gates:")
        lines.extend(f"  {line}" for line in failing)
    return lines


def verify_stuck_lines(root, cycle: str, subject: str, *,
                       closure_subject: str = "") -> list[str]:
    """ORCH-660 part (4): the facts a verify unit's stuck packet names
    beside the cap's own words, in the packet's own words — whether the
    unit is closed, the cycle's release decision and how it reads (a stale
    one with the ref, the commit the ref names now and the digest the
    decision is for), and, while the unit is not closed, the last close's
    hold lines, the close's own rule asked (:func:`surveys.verify.hold_lines`,
    the one home). The last review pass's left-open line is the packet's own
    (``state/surveys/packet.py`` :func:`_stuck_lines`, under that packet's
    own wall) and is not answered here. Read through the store's own
    readers here, as :func:`_stuck_extra` reads the closure; a store fault
    takes the fact's line out, the packet's walkers failing soft. A closure
    record that cannot be read is not "not closed": the closed line and the
    hold lines leave, the release decision's lines stand (ORCH-2006).
    ``subject`` is the run subject the close's verdicts are keyed on,
    ``closure_subject`` the verify closure's subject (``""`` for the built
    frame, which locks)."""
    from .cycles import closure_read
    from .store import StoreError

    closure = None
    faulted = False
    for candidate in (closure_subject, subject, ""):
        try:
            found = closure_read(root, cycle, "verify", candidate)
        except (StoreError, OSError, ValueError):
            found = None
            faulted = True
        if found is not None:
            closure = found
            break
    closed = (closure is not None
              and str(closure.get("state", "") or "") == "closed")
    unread = closure is None and faulted
    lines: list[str] = []
    if closed:
        lines.append(f"The verify unit is closed ({closure.get('closed', '')}).")
    elif not unread:
        lines.append("The verify unit is not closed.")
    lines.extend(_release_decision_lines(root, cycle))
    if not closed and not unread:
        lines.extend(_hold_lines(root, cycle, subject))
    return lines


def _hold_lines(root, cycle: str, subject: str) -> list[str]:
    """The last close's hold lines, asked of the close's own rule
    (``surveys/verify.py`` :func:`hold_lines`) — one home, the close's own
    reasoning (co-final-product-250-C1-1). A fault of the close's own reads
    (the store's, git's, the hub's, a worktree's, or the frame's judged
    baseline ``Stop``) takes the hold lines out of the packet and nothing
    rises; a broken import rises, as everywhere in the packet's builders."""
    from ..hub import HubError
    from .gitrun import GitError
    from .store import StoreError
    from .surveys import Stop
    from .surveys.verify import hold_lines
    from .worktrees import WorktreeError

    try:
        return hold_lines(root, cycle, subject)
    except (Stop, StoreError, OSError, ValueError, GitError, HubError,
            WorktreeError):
        return []


def _release_decision_lines(root, cycle: str) -> list[str]:
    """The cycle's ``release`` decision and its stored reading; a stale one
    names the ref, the commit the ref names now and the digest the decision
    is for (ORCH-660 (b), read where the packet can carry it)."""
    from .decisions import decision_status, decisions_list
    from .store import StoreError

    try:
        rows = decisions_list(root, cycle=cycle, kind="release")
    except (StoreError, OSError, ValueError):
        return []
    lines: list[str] = []
    for qualified, record in rows:
        if str(record.get("subject", "") or ""):
            continue  # the frame's own decision is subjectless (D7)
        try:
            status = decision_status(root, qualified)
        except (StoreError, OSError, ValueError):
            continue
        line = f"The cycle's release decision {record.get('id', '')} reads {status}."
        if status == "stale":
            detail = _stale_facts(root, record)
            if detail:
                line = f"{line[:-1]} ({detail})."
        lines.append(line)
    if not lines:
        lines.append("The cycle opens no release decision.")
    return lines


def _stale_facts(root, record: dict) -> str:
    """The ref, the commit it names now and the digest the decision is for;
    empty when git cannot say (the sentence stands without them)."""
    from .digests import release_digest
    from .store import StoreRefused

    ref = str(record.get("ref", "") or "")
    digest = str(record.get("digest", "") or "")
    if not ref or not digest:
        return ""
    try:
        named = release_digest(root, ref)
    except StoreRefused:
        return ""
    return (f"{ref} names {named[:12]}, the decision is for "
            f"{digest[:12]}")


def _failing_gate_lines(root, story: str) -> list[str]:
    """The newest failing gate entries of the story's step records, newest
    first, at most five; a re-freeze is named ``red``. Each line is
    flattened on one line (a failure line of a gate entry stands as one
    line of the packet: ORCH-1106), scrubbed of machine paths (a job log
    under .factory/local/, an absolute worktree path) and clipped, before
    it enters the tracked packet."""
    from .steps import steps_list
    from .status_rule_errors import one_line

    lines: list[str] = []
    records = steps_list(root, workflow="story", subject=story)
    for record in reversed(records):
        for entry in reversed(record.get("gates") or []):
            if not isinstance(entry, dict) or entry.get("passed") is not False:
                continue
            sha = str(entry.get("sha", "") or "")
            failures = entry.get("failures") or []
            why = str(failures[0]) if failures else str(entry.get("error", "") or "failed")
            line = _clip(_scrub(one_line(f"{entry.get('gate', '?')} at {sha[:12]}: {why}"), root))
            if line not in lines:
                lines.append(line)
            if len(lines) >= _MORE_LINES_SHOWN:
                return lines
    return lines


def _evidence(kind: str, story: str, detail: dict, root) -> list[str]:
    if kind == "finding":
        return _finding_evidence(root, story)
    if kind == "spec-gap":
        evidence = _finding_evidence(root, story)
        if evidence:
            return evidence
        step_reason = str(detail.get("detail", "") or "")
        return [f"A step reported: {_scrub(step_reason, root)}"] if step_reason else []
    if kind == "blocked":
        reason_text = str(detail.get("detail", "") or "")
        return [_scrub(reason_text, root)] if reason_text else []
    return []


def _finding_evidence(root, story: str) -> list[str]:
    """The blocking findings, the uncovered items, and the keys waived before
    (D7): opening ``finding.<s>`` again replaces them. After the evidence,
    the command that reads a finding whole (ORCH-560)."""
    from . import verdicts

    verdict = verdicts.public_verdict(root, story)
    lines: list[str] = []
    for finding in verdict.get("blocking") or []:
        lines.append(_finding_line(finding))
    uncovered = [str(item) for item in verdict.get("coverage_missing") or []]
    if uncovered:
        lines.append("Uncovered items: " + ", ".join(uncovered))
    waived = verdicts.waivers(root, story)
    if waived:
        lines.append("Waived before (repeat them to keep them): " + ", ".join(waived))
    if lines:
        lines.append(f"Read each finding whole with: vsdd review show {story}")
    return lines


def _finding_line(finding: dict) -> str:
    if not isinstance(finding, dict):
        return f"- {finding}"
    key = str(finding.get("key", "?"))
    severity = str(finding.get("severity", "") or "")
    location = finding.get("location") or {}
    place = ""
    if isinstance(location, dict) and location.get("path"):
        place = f" at {location.get('path')}"
        if location.get("line_start"):
            place += f":{location.get('line_start')}"
    if finding.get("walled"):
        # ORCH-560: a walled finding keeps key and severity only — its body
        # is held out of the tracked packet by the wall, its title with it.
        return f"- {key} [{severity or '-'}] (walled)"
    title = str(finding.get("title", "") or "").strip()
    if title:
        # ORCH-560: the line carries the finding's title after its key and
        # place, the packet's own line clip naming the cut.
        return _clip(f"- {key} [{severity or '-'}]{place}: {title}")
    return f"- {key} [{severity or '-'}]{place}"


#: What each choice of the kind ``spec-gap`` does to the run, printed under
#: its command in the decision packet (ORCH-634, ORCH-636). The lines' home
#: beside their verbs — the ``effect`` of a ``Choice`` in records' ``KINDS``
#: — is another unit's file while the build widens; a rider moves them
#: there, and this table is the packet's own spelling meanwhile.
_SPEC_GAP_LINES = {
    # ORCH-944: the lines say both routes in one sentence each — the
    # choice's working answer, and the fast route's — built with no
    # knowledge of the cycle's route. ORCH-2307: the descope line says
    # the fast route's order in the order that works — the bare command
    # at /vsdd-factory:feature closes the cycle with no release, then
    # the change filed again starts — and no longer says `at once` of a
    # request filed before the cycle is closed.
    "amend": ("writes an amendment request; a story waits for the "
              "amendment run; refused on a fast route: descope, file again"),
    "not-a-gap": ("runs the frame's next step once more with your reason as "
                  "guidance and keeps every stage that is done"),
    "descope": ("takes the unit out; "
                "on a fast route the cycle closes with no release at "
                "/vsdd-factory:feature, then file again"),
}


def _choices(kind: str, ident: str, reason: str = "", *, skips: bool = False,
             nothing_changed: bool = False,
             names_story_step: bool | None = None) -> list[str]:
    """The kind's built choice lines from records' ``KINDS``, then the decide
    line. A choice whose reasons exclude the decision's own is left out, since
    ``settle_decision`` would refuse it (S4R-survey-2-6); ``skip`` of a
    ``blocked`` decision is listed only when the decision marks its step one
    the script may leave out (ORCH-206). A choice that carries an effect line
    (``Choice.line``) prints it under its command, one line of what the choice
    does to the run (ORCH-166); the ``spec-gap`` kind's lines stand in this
    module, above (ORCH-634). Grammar of topic decisions: named values, a
    repeating key shows its repeat, the note after ``--``."""
    from .decisions import KINDS

    modes = {"required": "{k}=<value>", "optional": "[{k}=<value>]"}
    lines: list[str] = []
    for _status, group in KINDS.get(kind, {}).items():
        for choice in group:
            if not choice.built:
                continue
            if choice.reasons and reason not in choice.reasons:
                continue
            if choice.verb == "skip" and not skips:
                continue
            parts = [choice.verb]
            for key, mode in choice.keys.items():
                if mode == "repeat":
                    parts.append(f"{key}=<value> [{key}=<value> ...]")
                elif mode in modes:
                    parts.append(modes[mode].format(k=key))
            note = " -- <note>" if choice.note_required else " [-- note]"
            lines.append(f"vsdd decide {ident} {' '.join(parts)}{note}".rstrip())
            line = choice.line
            if line and kind == "blocked" and choice.verb == "retry" and reason == "stuck":
                # ORCH-390: a stuck unit has no blocked step; its retry runs
                # the frame's next step once more.
                line = ("runs the frame's next step once more with your note "
                        "as guidance and keeps every stage that is done")
            if (line and kind == "blocked" and reason == "stuck"
                    and names_story_step is False and choice.verb == "retry"):
                # ORCH-1486 part (o3): the wave's stuck packet that names no
                # story's step promises the frame's next step alone — no
                # task of it hears the person's note.
                line = ("runs the frame's next step once more and keeps "
                        "every stage that is done; no task hears the note")
            if (kind == "blocked" and reason == "stuck"
                    and names_story_step is False and choice.verb == "direct"):
                # ORCH-1486 part (o3): the note stands in the wave's review
                # tasks alone — the frame reads config.revise.note there.
                line = ("runs the unit once more; the note stands in the "
                        "wave's review tasks alone")
            if kind == "blocked" and choice.verb == "retry" and nothing_changed:
                # ORCH-684 and ORCH-1798: the story has nothing that merges;
                # another run meets the delivery's words again. The choice
                # stays (the settle is unchanged) and its line names the dead
                # end it is.
                line = ("the story has nothing to change: a retry runs it "
                        "once more, the delivery answers the same words and "
                        "this decision opens again (unless its work is first "
                        "committed in its worktree)")
            if kind == "blocked" and choice.verb == "direct" and nothing_changed:
                # co-final-product-332-C2-1 (U3): the direct's own words for
                # the marked decision — the work committed in that run, or
                # the same words and the decision again.
                line = ("runs the story once more with your note in every "
                        "task: commit its work in that run, or the delivery "
                        "answers the same words and this decision opens again")
            if kind == "blocked" and choice.verb == "descope" and nothing_changed:
                # (U3): what a descope does there, in a person's words.
                line = "takes the story out of the cycle: nothing is merged for it"
            if kind == "spec-gap":
                # ORCH-634: the packet holds no choice command without its
                # line of what it does to the run.
                line = _SPEC_GAP_LINES.get(choice.verb, line)
            if line:
                lines.append(f"  - {line}")
    if not lines:
        lines.append(f"vsdd decide {ident} <choice> [-- note]")
    if kind == "blocked" and nothing_changed:
        # co-final-product-332-C2-1 (U3): the marked packet's choice lines
        # stand descope, direct, retry, each with its own effect line.
        lines = _descope_direct_retry(lines)
    return lines


def _descope_direct_retry(lines: list[str]) -> list[str]:
    """The marked packet's choice order (co-final-product-332-C2-1, U3):
    descope, direct, retry, each with the effect line under its command. The
    marked decision holds the three choices alone — records' ``KINDS`` builds
    a ``retry``, a ``direct`` and a ``descope`` for every blocked reason, and
    the caller writes the order only where the markers stand — so the three
    pairs are always found; the fallback that pardoned any other shape was
    reachable by no input and is gone (the r2 check C1-4)."""
    order = ("descope", "direct", "retry")
    pulled: dict[str, list[str]] = {}
    at = 0
    while at < len(lines):
        line = lines[at]
        verb = ""
        if line.startswith("vsdd decide "):
            parts = line.split(" ")
            # `vsdd decide <ident> <verb> ...`: the verb is the third token
            # after the command's own two, the ident holding none.
            verb = parts[3] if len(parts) > 3 else ""
        if (verb in order and at + 1 < len(lines)
                and lines[at + 1].startswith("  - ")):
            pulled[verb] = [line, lines[at + 1]]
            at += 2
            continue
        at += 1
    out: list[str] = []
    for verb in order:
        out.extend(pulled[verb])
    return out


def settle_line(ident: str) -> str:
    """The one who-settles-it sentence (ORCH-166, ruling 4): the last line of
    every decision packet and the end of the survey's refusal for a waiting
    decision — one expression, shared by both packet builders and the
    refusal."""
    return (
        f"A person settles this: type /vsdd-factory:decide {ident} <choice> in "
        f"the session, or run vsdd decide {ident} <choice> in a terminal."
    )


# ----------------------------------------------------------------- helpers ---


def _scrub(text: str, root) -> str:
    """Machine paths out of the tracked packet (D33-21): everything under the
    project root as a root-relative path, the checkout itself named."""
    text = str(text)
    root_text = str(root)
    return text.replace(f"{root_text}/", "").replace(root_text, "the main checkout")


# Public names of the shared packet helpers (finding WR-survey-plan-25):
# the frame packet's builder imports these, not the underscore originals.
fit = _fit
choices = _choices
choice_block = _choice_block
