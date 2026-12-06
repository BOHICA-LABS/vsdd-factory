"""Decision packets: what a person reads when a story waits (plan
survey-2.md 3.6, records/decision.md, finding D7).

:func:`render` builds the summary line and the packet; :func:`open_decision`
writes both through records' ``decision_open`` and logs ``decision.opened``.
The packet stays under 11,000 bytes, inside the record family's 12,000-byte
packet cap: the head (``# <id>``, the summary) and the whole choice section
are paid first and are never cut — the decide lines are the packet's point
(S4R-survey-2-C1-1) — and the decided and evidence blocks share the bytes
left over, whole lines dropped from their tail, each cut "(and N more)".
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
    choice_block = _choice_block(_choices(kind, ident, reason,
                                          skips=bool(detail.get("skips"))))
    body_budget = (_PACKET_BUDGET - _bytes(head_block) - _bytes(choice_block)
                   - _bytes(tail_block))
    decided = [_scrub(line, root) for line in _decided(kind, story, detail, root)]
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


def _fit(decided: list[str], evidence: list[str], budget: int) -> tuple[str, str]:
    """Both blocks inside ``budget`` bytes (S4R-survey-2-C1-1): whole lines
    are dropped from the tail of the blocks until they fit — the evidence's
    first, the decided block's after — the cut named "(and N more)". At most
    ``_MORE_LINES_SHOWN`` evidence lines show while they fit. The head and
    the choice section were paid before this runs, so the decide lines
    survive whatever the blocks do; the delivery detail and needs_person of
    a stuck packet were byte-clipped at the source (:func:`_stuck_extra`)."""
    d_all = [_clip(line) for line in decided]
    e_all = [_clip(line) for line in evidence]
    d_shown = len(d_all)
    e_shown = min(len(e_all), _MORE_LINES_SHOWN)
    while _bytes(_decided_block(d_all, d_shown)) + _bytes(
        _evidence_block(e_all, e_shown)
    ) > budget:
        if e_shown > 0:
            e_shown -= 1  # one line fewer; the marker names what is still cut
        elif d_shown > 0:
            d_shown -= 1
        else:
            break  # nothing left to drop; the caller's body clip stands
    return _decided_block(d_all, d_shown), _evidence_block(e_all, e_shown)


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
        lines = [
            f"The story {story} cannot continue"
            + (f" ({reason})" if reason else "")
            + ": retry when the cause is gone, direct the next round, or descope."
        ]
        stuck = reason == "stuck"
        if stuck:
            lines.extend(_stuck_extra(root, story))
        return lines
    return [str(detail.get("detail", "") or "The story needs a decision.")]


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


def _failing_gate_lines(root, story: str) -> list[str]:
    """The newest failing gate entries of the story's step records, newest
    first, at most five; a re-freeze is named ``red``. Each line is scrubbed
    of machine paths (a job log under .factory/local/, an absolute worktree
    path) and clipped, before it enters the tracked packet."""
    from .steps import steps_list

    lines: list[str] = []
    records = steps_list(root, workflow="story", subject=story)
    for record in reversed(records):
        for entry in reversed(record.get("gates") or []):
            if not isinstance(entry, dict) or entry.get("passed") is not False:
                continue
            sha = str(entry.get("sha", "") or "")
            failures = entry.get("failures") or []
            why = str(failures[0]) if failures else str(entry.get("error", "") or "failed")
            line = _clip(_scrub(f"{entry.get('gate', '?')} at {sha[:12]}: {why}", root))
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
    "amend": ("writes an amendment request (requests/CR-<n>.md); a story "
              "waits for the amendment run, a frame runs on"),
    "not-a-gap": ("runs the frame's next step once more with your reason as "
                  "guidance and keeps every stage that is done"),
    "descope": ("takes the unit out of the cycle; a frame with no story of "
                "its own loses nothing and runs on"),
}


def _choices(kind: str, ident: str, reason: str = "", *, skips: bool = False) -> list[str]:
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
            if kind == "spec-gap":
                # ORCH-634: the packet holds no choice command without its
                # line of what it does to the run.
                line = _SPEC_GAP_LINES.get(choice.verb, line)
            if line:
                lines.append(f"  - {line}")
    if not lines:
        lines.append(f"vsdd decide {ident} <choice> [-- note]")
    return lines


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
