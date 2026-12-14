"""The decision packet of a frame's close, and the unit decision it opens
(plan survey-plan.md 3.5).

The packet's head is :func:`vsdd.state.packets.render`'s — ``# <id>``, a
blank line, the question in one line — and the frame's declared sections
follow; a row registered on the packet table appends its lines after its
section. A frame declares the sections its packet holds, in order, in one
name — ``PACKET_SECTIONS`` on the frame module (ORCH-112); a frame that
declares none keeps the nine of the first drawing. A section whose data is
absent prints the line the frame declared for it where it declared one, and
"the <step> step returned no <field>" where it did not, never an empty
section (5.1).

The packet of a ``blocked`` decision holds no section's own lines: the
blocked step's name and method, the kind and the whole reason the step gave
(ORCH-166), then the packet rows of every section, each asked once
(ORCH-284). A close's packet asks the rows of the sections of
:data:`DEFAULT_SECTIONS` its frame does not declare too, before the review
section where the frame declares one. Every packet ends with the
who-settles sentence (:func:`vsdd.state.packets.settle_line`), and the
ingest's ``spec`` packet names, before the choices, the recovered commands
to set (:data:`Frame.PACKET_RECOVERY`) and, after them, what an approval
starts (:data:`Frame.PACKET_AFTER`).

The closes of the frames ``spec``, ``ingest`` and ``plan`` print the tool's
own verdict of the unit's review (:func:`close_review`), and their closures
store it (:func:`store_review_verdict`) — ORCH-686.
"""

from __future__ import annotations

from ..store import StoreRefused, root_of

__all__: list[str] = []  # the facade lists only state-api names

#: The nine sections of the first drawing: a frame that declares none keeps
#: them, so no packet changes that the round did not look at.
DEFAULT_SECTIONS = (
    "decided", "changed", "issues", "recommended", "toolchain", "estimate",
    "ideas", "assessment", "review",
)

#: The summary cap and the packet budget of ``packets.render`` (the head is
#: paid first; the body fits what is left, inside the store's 12,000 cap).
_SUMMARY_CAP = 160
_BUDGET = 11_000


def open_unit_decision(root, *, cycle: str, kind: str, unit: str = "", detail: dict,
                       run: str = "", digest: str = "", files=(),
                       accepted=(), dependencies=(), ref: str = "",
                       frame=None) -> dict:
    """Open one decision for the unit: the record through the store, the
    packet built from the frame's declared sections (3.5's signature).
    ``unit`` ``""`` is the workflow's own decision (D7); ``digest``,
    ``files``, ``dependencies`` and ``ref`` stand in for the detail's when
    given — the ``merge`` decision binds the delivery's patch id,
    dependencies and pull request (RS P3 a), the ``release`` decision the
    ref and the commit it is approved for. ``frame`` is the frame module
    whose close opens the decision; its ``PACKET_SECTIONS`` (and, for the
    ingest, ``PACKET_RECOVERY`` and ``PACKET_AFTER``) shape the packet. A
    blocked decision's ``reason`` travels with it — the store refuses a
    ``blocked`` record without one."""
    root = root_of(root)
    from ..packets import choice_block as _choice_block
    from ..packets import choices as _choices
    from ..packets import fit as _fit
    from ..packets import settle_line as _settle_line
    from ..surveys import rows_after
    from ..decisions import decision_open
    from ..store import now as now_stamp

    ident = kind if not unit else f"{kind}.{unit}"
    summary = _scrubbed_summary(str(detail.get("summary") or _default_summary(kind, unit)), root)
    detail = {**detail, "_kind": kind, "_unit": unit}  # H4 (D10)
    head = f"# {ident}\n\n{summary}\n\n"
    reason = str(detail.get("reason", "") or "")
    if kind == "blocked":
        # ORCH-166: the blocked step, the kind and the whole reason, and
        # none of the frame's sections — whose rows are still asked, each
        # one, after the step's lines (ORCH-284: the adoption line of a
        # blocked story is another unit's wiring and comes back).
        lines = _blocked_lines(root, run, detail, cycle)
        # fix-packet-sections-r2-C1-1: the rows see the detail without its
        # "detail" key — _blocked_lines prints that text once, and a row
        # that reads it again (the waiting merge's "the delivery said")
        # repeats the reason under a label that claims a delivery spoke.
        rows_detail = {key: value for key, value in detail.items() if key != "detail"}
        lines += _asked_rows(root, cycle, rows_detail, DEFAULT_SECTIONS, rows_after)
        pre, tail = "", ""
    else:
        lines = _section_lines(root, cycle, kind, unit, detail,
                               _declared(frame), rows_after)
        pre = _recovery_block(root, frame)
        tail = _after_line(frame)
    # The head and the whole choice section are paid first and are never
    # cut; the sections share the bytes that are left (packets.render's
    # rule), so no packet crosses the store's cap and faults the checkpoint.
    settle = _settle_line(ident) + "\n"
    # ORCH-1486 part (o3): the wave's stuck packet that names no story's
    # step says where the person's note goes. The keyword rides the same tie
    # the hand-over reads, at the opening exact — the run is the one in
    # hand — and is passed for a wave's stuck blocked decision alone, so
    # every other packet keeps every byte (``None`` is the default).
    names_story_step = None
    if kind == "blocked" and reason == "stuck":
        names_story_step = _names_story_step(root, cycle, unit, run, detail)
    choice = _choice_block(_choices(kind, ident, reason,
                                    skips=bool(detail.get("skips")),
                                    names_story_step=names_story_step))
    budget = _BUDGET - _bytes(head) - _bytes(pre) - _bytes(choice) - _bytes(tail) \
        - _bytes(settle)
    body, _evidence = _fit(lines, [], max(budget, 0))
    packet = head + body + pre + choice + tail + settle
    record = decision_open(
        root,
        cycle=cycle,
        kind=kind,
        subject=unit,
        digest=digest or str(detail.get("digest", "") or ""),
        files=list(files or detail.get("files") or []),
        reason=reason,
        accepted=list(accepted or detail.get("accepted") or ()),
        dependencies=list(dependencies or detail.get("dependencies") or ()),
        ref=ref or str(detail.get("ref", "") or ""),
        skips=bool(detail.get("skips", False)),
        packet=packet,
        now=now_stamp(),
    )
    # The row carries the cycle it was opened in, so the notification and
    # the answer read its packet from there (WR-survey-plan-C1-3). A copy:
    # the record as stored stays untouched.
    row = dict(record)
    row["_cycle"] = cycle
    return row


def _declared(frame) -> tuple:
    """The frame's declared sections, in its order; the nine of the first
    drawing when the frame declares none."""
    sections = getattr(frame, "PACKET_SECTIONS", None) if frame is not None else None
    return tuple(sections) if sections else DEFAULT_SECTIONS


def _section_lines(root, cycle: str, kind: str, unit: str, detail: dict,
                   sections: tuple, rows_after) -> list[str]:
    """The packet's sections in the frame's order: a section's own field
    lines, then its rows'; when neither holds data, the line the frame
    declared for the section — in the part's own words, never a stranger's
    "returned no" line (ORCH-112, ruling 2).

    The rows of the sections of :data:`DEFAULT_SECTIONS` the frame does not
    declare are still asked, in the nine's order, their lines printed before
    the review section where the frame declares one — a row is another
    unit's wiring and a frame's declaration says only which sections print
    their own lines (ORCH-284)."""
    lines: list[str] = []
    declared = {entry if isinstance(entry, str) else entry[0] for entry in sections}
    undeclared = [name for name in DEFAULT_SECTIONS if name not in declared]
    for entry in sections:
        name, declared_empty = (entry, None) if isinstance(entry, str) else entry
        if name == "review" and undeclared:
            # ORCH-284: the undeclared sections' rows, before the review
            lines += _asked_rows(root, cycle, detail, undeclared, rows_after)
            undeclared = []
        held = detail.get(name)
        if name == "delta" and not _holds(held):
            # P3SEAM-01: the cycle's stored change analysis, from the one
            # reader; a cycle that stores none keeps the declared line.
            held = _delta_analysis(root, cycle)
        if name == "review" and held is None:
            # The review section prints the verdict: the open findings of the
            # unit's last loop, both positions, where the close detail
            # carries none of its own (plan widen/wave-3/survey-build.md 2).
            held = _verdict_review(root, kind, unit)
        produced = _field_lines(name, held) if _holds(held) else []
        produced += _asked_rows(root, cycle, detail, (name,), rows_after)
        if not produced:
            produced = [declared_empty] if declared_empty else _field_lines(name, held)
        lines += produced
        lines += [""]
    if undeclared:
        # ORCH-284: no review declared — the undeclared sections' rows last
        lines += _asked_rows(root, cycle, detail, undeclared, rows_after)
    return lines


def _asked_rows(root, cycle: str, detail: dict, sections, rows_after) -> list[str]:
    """The rows of ``sections``, in order, each asked once (ORCH-284): what
    a row returns is printed as it stands — no heading, no absent-data line,
    nothing when a row returns nothing."""
    lines: list[str] = []
    for name in sections:
        for _name, fn in rows_after("packet", name):
            try:
                got = fn(root, cycle, detail)
            except Exception as exc:
                got = [f"the {name} row could not be read: {exc}"]
            lines += [str(line) for line in got]
    return lines


def _holds(field) -> bool:
    """Whether a section's field carries data of its own (5.1: an absent
    key, an empty list, an empty mapping and an empty string do not)."""
    if isinstance(field, list):
        return bool(field)
    if isinstance(field, dict):
        return bool(field)
    if isinstance(field, str):
        return bool(field)
    return field is not None


def _blocked_lines(root, run: str, detail: dict, cycle: str = "") -> list[str]:
    """The body of a ``blocked`` decision's packet (ORCH-166): the blocked
    step's name and method, the kind, and the whole reason the step gave,
    cut at a word — from the run's blocked step record where the run is
    known, else from the detail's own words. A walled review loop's blocked
    step (the scenario review) prints :data:`WALL_LINE` in the reason's
    place, the step's name, method and kind lines kept
    (fix-spec-closes-on-failed-scenarios-C1-2; topics/walled-findings.md).
    A detail that names a child's stop (the ``child`` mark of
    ``surveys/outcome.py``, ORCH-1017) prints no line of
    :func:`_stuck_lines` — the frame's own loop lines print for the frame's
    own stops alone. ``cycle``, the cycle the decision stands in, reaches
    :func:`open_unit_decision` here by a keyword with a default (every
    caller that passes none answers as today): the verify unit's own stuck
    packet carries the reader's lines behind the frame's loop lines
    (ORCH-660 part (4))."""
    from ..packets import _cut_word

    lines: list[str] = []
    detail_text = str(detail.get("detail", "") or "")
    step = _blocked_step(root, run, detail_text)
    if step is not None:
        name, method, reason, walled = step
        lines.append(f"- the blocked step is {name} (method {method})")
        shown = reason or detail_text
        if shown:
            lines.append(f"- the step's whole reason: "
                         f"{_cut_word(WALL_LINE if walled else shown, 600)}")
    elif detail_text:
        lines.append(f"- {_cut_word(detail_text, 600)}")
    reason_kind = str(detail.get("reason", "") or "")
    if reason_kind:
        lines.append(f"- the kind is {reason_kind}")
    # ORCH-1017: a detail that names a child's stop (outcome.py's "child"
    # mark) prints no line of ::_stuck_lines — at the child's stop the
    # frame's loop never ran, and the child's naming lines speak in the
    # frame's place; the frame's own loop lines print for the frame's own
    # stops alone.
    if detail.get("child"):
        reason_kind = ""
    if reason_kind == "stuck" and run:
        # ORCH-660 part (4): the verify unit's own stuck packet carries the
        # reader's lines — never a story's decision and never a child's —
        # and (ORCH-2004, ORCH-2005) its left-open keys are the verdict's
        # blocking keys alone. The same predicate (T1) gates the cut and
        # the reader; every other packet is the base's, byte for byte.
        own_unit = _own_verify_unit(root, run, cycle, detail) is not None
        lines += _stuck_lines(root, run, cycle, own_unit=own_unit)
        lines += _verify_unit_lines(root, run, cycle, detail)
    review = detail.get("review")
    if isinstance(review, list):
        lines += [f"- {item}" for item in review]
    return lines


def _own_verify_unit(root, run: str, cycle: str, detail: dict) -> dict | None:
    """The packet ORCH-660's part (4) names, one predicate for the
    blocking-only cut (ORCH-2004, ORCH-2005) and for the reader's lines:
    the cycle in hand, no child mark, the run's workflow verify, the
    detail's unit empty or the workflow's own. Answers the run's record
    when this is the verify unit's own stuck packet, and ``None`` for
    every other packet; a fault of the run's read is no packet."""
    if not cycle or str(detail.get("child", "") or ""):
        return None
    from ..store import StoreError, root_of

    try:
        from ..runs import run_read

        record = run_read(root_of(root), run) or {}
    except (StoreError, OSError, ValueError):
        return None
    workflow = str(record.get("workflow", "") or "")
    if workflow != "verify":
        return None
    unit = str(detail.get("_unit", "") or "")
    if unit and unit != workflow:
        return None
    return record


def _verify_unit_lines(root, run: str, cycle: str, detail: dict) -> list[str]:
    """ORCH-660 part (4), the wiring: the verify unit's own stuck packet
    (the predicate :func:`_own_verify_unit` answers) carries the reader's
    lines behind the frame's loop lines, each as a line of the body's list
    (``- ``), in no other packet. A story's decision (its unit the story's
    id) and a detail with the ``child`` mark carry none of these lines —
    those packets stay byte for byte."""
    record = _own_verify_unit(root, run, cycle, detail)
    if record is None:
        return []
    from ..packets import verify_stuck_lines

    return ["- " + line for line in verify_stuck_lines(
        root, cycle, str(record.get("subject", "") or ""))]


def _stuck_lines(root, run: str, cycle: str = "", *,
                 own_unit: bool = False) -> list[str]:
    """ORCH-390: what a stuck unit's packet names beside the reason — the
    loop that is at its cap with its counts as the store holds them, the
    judged cycle's own counts (co-final-product-412-C1-5: the cycle the
    call names, else the run record's own cycle, so a cycle open beside the
    unit's does not pool into them), and
    the open findings of the last review pass — the judged cycle's own last
    pass, where a cycle is named (co-final-product-446-C1-1), the first
    eight ids and the count of the rest. A walled finding of that pass
    prints its walled key
    and nothing of its own (ORCH-810, topics/walled-findings.md): walled
    where the verdict's walled set of the run's workflow and subject holds
    the key (:func:`verdicts.rebuilt`), where :func:`verdicts.is_walled`
    answers so for the agent type and finding of any record of the pass
    that carries the key, done or not, or where it answers so for any
    review record of the run's workflow, of any subject, run, pass,
    attempt or status (ORCH-992, ORCH-906); where the store cannot give
    the walled set (a
    ``StoreError``, an ``OSError`` or a ``ValueError``) every key of the
    line is its walled key — the wall fails closed, any other fault
    rising. One limit of the walk: a step record of the run's workflow, of
    any subject, that does not parse or fails its schema takes BOTH
    left-open lines out of the packet — the own loop's and the scenario
    review's — because both walks read the workflow's whole list (the walk
    raises for the whole list); before this unit's third round a record
    took out only the line of the loop whose subject holds it. In the
    verify unit's own stuck packet (``own_unit``; ORCH-2004, ORCH-2005)
    the keys of the frame's own last pass are cut, before the wall's
    mapping, to the keys the counted verdict holds as blocking — an
    advisory finding is not "left open"; every other packet keeps every
    key of the pass.
    Read from the run's own record, the verdict store and the step
    records; what the store does not hold prints no line."""
    from ..store import StoreError, root_of

    project = root_of(root)
    try:
        from ..runs import run_read

        record = run_read(project, run) or {}
        workflow = str(record.get("workflow", "") or "")
        subject = str(record.get("subject", "") or "")
    except (StoreError, OSError, ValueError):
        return []
    lines: list[str] = []
    if not workflow:
        return lines
    # co-final-product-412-C1-5: the judged cycle — the cycle the call
    # names, else the run record's own — scopes the loop counters and the
    # two left-open readers (co-final-product-446-C1-1), as
    # :func:`row_stages._cycle_kw` hands the judged cycle to the counter
    # rows; with neither named every count is the pooled one.
    judged = cycle or str(record.get("cycle", "") or "")
    try:
        from .. import verdicts

        used = int(verdicts.rounds_used(project, subject, workflow=workflow,
                                        cycle=judged) or 0)
        passes = int(verdicts.passes_used(project, subject, workflow=workflow,
                                          cycle=judged) or 0)
        cap = int(verdicts.cap_of(project, workflow) or 0)
    except (StoreError, OSError, ValueError):
        used, passes, cap = 0, 0, 0
    if used or cap:
        said = ""
        if workflow == "multi":
            # a hub behind a later verification says which verification the
            # line's figures are of (ORCH-2412): the count stays one run's —
            # the most rounds ONE run of the loop reached — never a total
            try:
                loop_now = verdicts._judged_loop(project, "verify", judged)
            except (StoreError, OSError, ValueError):
                loop_now = 1
            if loop_now > 1:
                said = (f" in verification {loop_now} of the cycle (the "
                        f"rounds of the verifications before it are not "
                        f"counted)")
        at = " at its cap" if cap and used >= cap else ""
        lines.append(
            f"- the {workflow} loop{at}: rounds used {used} of {cap}, "
            f"passes counted {passes}{said}"
        )
    try:
        found, walked = _last_pass_findings(project, workflow, subject,
                                            judged)
    except (StoreError, OSError, ValueError):
        found, walked = None, set()
    if found is not None:
        # ORCH-2004, ORCH-2005 (co-final-product-250-r2): an advisory finding
        # is not "left open" — in the verify unit's own stuck packet alone
        # (``own_unit``, the packet ORCH-660's part (4) names), where the
        # verdict reads with a result (never ``failed``/``no_result``; by
        # the verdict's own contract no counted pass reads so), the keys
        # the function has found for the frame's own last pass are cut to
        # the keys the verdict holds as blocking, before the wall's mapping
        # below. Where the verdict has no result or cannot be read, the
        # line stands as it stands here, with every key of the pass. The
        # mapping, its fail-closed arm, the cut at eight and the count of
        # the rest keep their text; the four counter calls above and below
        # were not changed there (co-final-product-412-C1-5 has since
        # handed them the judged cycle).
        if own_unit:
            try:
                from .. import verdicts as _verdicts

                verdict_now = _verdicts.verdict(project, subject,
                                                workflow=workflow,
                                                cycle=cycle)
                counted = (
                    str(verdict_now.get("reason", "") or "") != "no_result"
                    and str(verdict_now.get("outcome", "") or "") != "failed"
                )
            except (StoreError, OSError, ValueError):
                counted = False
            else:
                if counted:
                    blocking = {
                        str(f.get("key", ""))
                        for f in verdict_now.get("blocking") or []
                        if isinstance(f, dict)
                    }
                    found = [(key, places) for key, places in found
                             if key in blocking]
        # ORCH-810: the keys of the frame's own last pass, a walled finding
        # by its walled key alone — the verdict's walled set, or the record's
        # own agent type and location where the verdict does not count the
        # pass; ORCH-906: every occurrence of a key counts, whatever the
        # record's status, so the key hides when any of them is walled, and
        # a key any review record of the run's workflow, of any subject,
        # run, pass, attempt or status, walls hides wherever it stands of
        # the line (ORCH-992). On a store fault every key hides (the wall
        # fails closed).
        try:
            walled = set(verdicts.rebuilt(project, subject, workflow=workflow)
                         .get("walled") or [])
        except (StoreError, OSError, ValueError):
            walled = None
        ids = [
            verdicts.walled_key(key)
            if walled is None or key in walled or key in walked
            else key
            for key, places in found
        ]
        shown = ids[:8]
        more = f" ({len(ids) - len(shown)} more)" if len(ids) > len(shown) else ""
        words = ", ".join(shown) + more if ids else "none"
        lines.append(f"- the last review pass left open: {words}")
    # ORCH-754: the frame's other review loop (the scenario review), where
    # it holds a pass, beside the unit's own lines — its counts and the keys
    # its last pass left open, every key as its walled key
    # (topics/walled-findings.md): no scenario finding in clear.
    second = REVIEW_LOOPS.get(workflow, ())[1:]
    if not second:
        return lines
    loop_name, loop_at = second[0]
    try:
        from .. import verdicts

        loop_used = int(verdicts.rounds_used(project, loop_at, workflow=workflow,
                                             cycle=judged) or 0)
        loop_passes = int(verdicts.passes_used(project, loop_at, workflow=workflow,
                                               cycle=judged) or 0)
        loop_cap = int(verdicts.cap_of(project, workflow) or 0)
    except (StoreError, OSError, ValueError):
        return lines
    if not loop_passes:
        return lines
    loop_at_cap = " at its cap" if loop_cap and loop_used >= loop_cap else ""
    lines.append(f"- the {loop_name} loop{loop_at_cap}: rounds used "
                 f"{loop_used} of {loop_cap}, passes counted {loop_passes}")
    try:
        loop_ids = [verdicts.walled_key(key)
                    for key in _last_pass_ids(project, workflow, loop_at,
                                              judged)]
        shown = loop_ids[:8]
        more = (f" ({len(loop_ids) - len(shown)} more)"
                if len(loop_ids) > len(shown) else "")
        words = ", ".join(shown) + more if loop_ids else "none"
        lines.append(f"- the {loop_name} review's last pass left open: {words}")
    except (StoreError, OSError, ValueError):
        pass
    return lines


def _last_pass_findings(project, workflow: str, subject: str, cycle: str = ""
                        ) -> tuple[list[tuple[str, list[tuple[dict, str]]]],
                                   set[str]]:
    """The findings of the highest pass's reviewer steps, by key, and the
    keys any review record of the run's workflow, of any subject, run,
    pass, attempt or status, walls (ORCH-992): ``(key, occurrences)``,
    each occurrence a ``(finding, agent type)`` pair — the records
    :func:`_last_pass_ids` draws its keys from, every finding of the pass
    that carries the key kept, each with its own record's agent type, what
    :func:`verdicts.is_walled` reads beside the verdict's own walled set
    (ORCH-810; ORCH-906: a key walls where any of its occurrences walls).
    The key stands at its first place. Beside them, the keys
    :func:`verdicts.is_walled` reads walled in any review record the walk
    visits, whatever its pass, attempt or status (ORCH-906: such a key
    hides wherever it stands of the line) — the records the line gathers
    among them: ``walked`` covers the gathered records too. One walk of
    the step records of the workflow, of every subject: a review record of
    another subject feeds the walled keys alone, never gathered into the
    line and never counted for the highest pass; the highest pass, and of
    each name the latest attempt, are the run's own subject's. Where
    ``cycle`` names the judged cycle (co-final-product-446-C1-1), only the
    records of that cycle's runs are gathered for the line, through
    :func:`verdicts._cycle_scope` — the scope the counters read at
    (ORCH-2018) — so a second open cycle's later pass neither replaces the
    judged cycle's own last pass nor its keys; a record of another cycle's
    run feeds the walled keys alone. The walled-key walk keeps visiting
    every record of the workflow whatever the scope: the wall fails
    closed. A step
    record of the workflow, of any subject, that does not parse or fails
    its schema raises for the whole list, and the caller takes both
    left-open lines — the own loop's and the scenario review's — out of
    the packet, because both walks read the whole list; before this
    unit's third round a record took out only the line of the loop whose
    subject holds it."""
    from .. import verdicts
    from ..steps import steps_list

    best_pass: int = -1
    gathered: dict[str, tuple[list, str]] = {}
    walked: set[str] = set()
    records = steps_list(project, workflow=workflow)
    # co-final-product-446-C1-1: the judged cycle's records alone are
    # gathered for the line (the kept places of :func:`verdicts._cycle_scope`);
    # the walled-key walk below visits every record whatever the scope.
    kept_at: set[int] | None = None
    if cycle:
        kept_at = set(verdicts._cycle_scope(project, records, cycle)[1])
    for index, record in enumerate(records):
        step = record.get("step") or {}
        name = str(step.get("name", "") or "")
        pass_no = step.get("pass")
        if not name.startswith("review-") or not isinstance(pass_no, int):
            continue
        data = record.get("data") or {}
        findings = data.get("findings")
        if not isinstance(findings, list):
            continue
        agent = str(record.get("agent_type", "") or "")
        for one in findings:
            if isinstance(one, dict) and verdicts.is_walled(agent, one):
                walked.add(str(one.get("key", "")))
        if str(step.get("subject", "") or "") != subject:
            # ORCH-992: a review record of another subject of the workflow
            # (the frame's other review loop, another story of it) feeds
            # the set of walled keys alone.
            continue
        if kept_at is not None and index not in kept_at:
            # co-final-product-446-C1-1: a record of another cycle's run
            # feeds the set of walled keys alone.
            continue
        if pass_no < best_pass:
            continue
        if pass_no > best_pass:
            best_pass = pass_no
            gathered = {}
        gathered[name] = (findings, agent)
    found: list[tuple[str, list[tuple[dict, str]]]] = []
    places: dict[str, int] = {}
    for findings, agent in gathered.values():
        for one in findings:
            if not isinstance(one, dict):
                continue
            key = str(one.get("key", ""))
            if not key:
                continue
            at = places.get(key)
            if at is None:
                places[key] = len(found)
                found.append((key, [(one, agent)]))
            else:
                found[at][1].append((one, agent))
    return found, walked


def _last_pass_ids(project, workflow: str, subject: str, cycle: str = ""
                   ) -> list[str]:
    """The keys of the highest pass's reviewer findings, by step name — the
    spec and feature loops run one desk reviewer a part per pass, so a pass
    is more than one record, and the latest attempt of a name wins
    (ORCH-390). Where ``cycle`` names the judged cycle, the records of that
    cycle's runs alone are gathered (co-final-product-446-C1-1)."""
    found, _walked = _last_pass_findings(project, workflow, subject, cycle)
    return [key for key, _places in found]


def _picked_blocked_record(root, run: str, detail: str = ""):
    """The record of the step the decision was opened for, as ``(name,
    record)`` — the step :func:`vsdd.state.unit_outcome.blocked_row` chose,
    named by the detail's own ``step <name>:`` marker, needs_spike included;
    a detail that names no step falls back to the run's first final record
    whose status is ``blocked``. ``None`` when the run is unknown or holds
    neither. The one pick :func:`_blocked_step` reads, shared with
    :func:`_names_story_step` (ORCH-1486: one reading, not two)."""
    if not run:
        return None
    from ..steps import final_records

    try:
        records = final_records(root, run)
    except Exception:
        return None
    wanted = _detail_step(detail)
    record = dict(records).get(wanted) if wanted else None
    if record is None:
        for name, candidate in records:
            if candidate.get("status", "") == "blocked":
                wanted, record = name, candidate
                break
    if record is None:
        return None
    return wanted, record


def _names_story_step(root, cycle: str, unit: str, run: str, detail: dict):
    """Whether the wave's stuck packet names a story's step — the keyword of
    :func:`vsdd.state.packets._choices` (ORCH-1486 part (o3)), read from the
    same tie the hand-over reads, at the opening exact: the run being the
    one in hand. ``None`` when the decision is no wave's — the unit named by
    no wave of the plan closure, a hub part's ``W-NN.<repo>`` read by
    :func:`vsdd.hub.split_subject` as the wave survey reads its own subject
    — so no keyword moves any other packet. ``False`` where the record the
    packet's reader picks is none or carries no story of the wave as its
    ``step.subject``, ``True`` where it carries one."""
    from ..cycles import closure_read
    from ...hub import split_subject

    waves = (closure_read(root, cycle, "plan", "") or {}).get("waves") or {}
    listed = waves.get(split_subject(unit)[0]) if isinstance(waves, dict) else None
    if not isinstance(listed, list):
        return None
    picked = _picked_blocked_record(root, run, str(detail.get("detail", "") or ""))
    if picked is None:
        return False
    _name, record = picked
    subject = str((record.get("step") or {}).get("subject", "") or "")
    return subject in [str(item) for item in listed]


def _blocked_step(root, run: str, detail: str = ""):
    """The record of the step the decision was opened for, as ``(name,
    method, reason, walled)`` — the step
    :func:`vsdd.state.unit_outcome.blocked_row` chose, named by the detail's
    own ``step <name>:`` marker, needs_spike included; its record gives the
    method and the reason (ORCH-166: one reading, not two), and ``walled``
    says whether the record is a walled review loop's
    (:func:`_walled_loop`, C1-2). ``None`` when the run is unknown or holds
    neither."""
    got = _picked_blocked_record(root, run, detail)
    if got is None:
        return None
    wanted, record = got
    step = record.get("step") or {}
    blocked = record.get("blocked") or {}
    return (
        str(step.get("name", "") or wanted or ""),
        str(step.get("method", "") or ""),
        str(blocked.get("reason", "") or "") or _detail_reason(detail, wanted),
        _walled_loop(step, record),
    )


def _walled_loop(step: dict, record: dict) -> bool:
    """Whether a blocked step record is a walled review loop's
    (fix-spec-closes-on-failed-scenarios-C1-2): its subject one of the fixed
    subjects of :data:`REVIEW_LOOPS` — the scenario loops — or the record
    the scenario-reviewer's, the agent rule of
    :func:`verdicts.is_walled`. A scenario reviewer that blocks names the
    scenario it could not review; the packet prints its reason only behind
    the wall."""
    from .. import verdicts

    if str(step.get("subject", "") or "") in _WALLED_SUBJECTS:
        return True
    agent = str(record.get("agent_type", "") or "")
    return agent == verdicts._PLUGIN_PREFIX + "scenario-reviewer"


def _detail_step(detail: str) -> str:
    """The step name a blocked row's detail carries — ``step <name>: ...``
    (:func:`vsdd.state.unit_outcome._row_blocked_record` spells it) — or
    ``""`` when the detail names none."""
    text = str(detail or "").strip()
    if text.startswith("step ") and ":" in text:
        return text[len("step "):].split(":", 1)[0].strip()
    return ""


def _detail_reason(detail: str, name: str) -> str:
    """The words after the detail's ``step <name>:`` — a needs_spike row's
    reason rides there, its record carrying no ``blocked`` key."""
    text = str(detail or "").strip()
    head = f"step {name}:"
    return text[len(head):].strip() if name and text.startswith(head) else ""


def _recovery_block(root, frame) -> str:
    """ORCH-181: the recovered commands the person may set before the
    approval, one `vsdd config set` line each, under the frame's sentence —
    above "## How to decide". A toolchain file that is absent, that does not
    parse, or that the apply would refuse prints nothing here (the reader
    answers no command; a refused file is the status problem's, ORCH-199).
    The apply's decision is the plan's whole reading, not the file check's
    alone (co-final-product-65-C1-3): where the plan is refused for a fault
    the file check does not see — a ``[[repo]]`` table where the project is
    no hub, a ``factory.toml`` that does not load — the approval would
    refuse, so the block prints nothing and the refusal's sentence the
    toolchain row prints stands in the packet with no line to set
    (workflows/ingest.md, the close)."""
    sentence = getattr(frame, "PACKET_RECOVERY", "") if frame is not None else ""
    if not sentence:
        return ""
    from ..toolchain import command_lines, recovered_commands

    answer = recovered_commands(root)
    if str(answer.get("state", "")) != "ok" or not answer.get("commands"):
        return ""
    from ..toolchain import planned_lines

    plan = planned_lines(root)
    if str(plan.get("state", "")) == "refused" and plan.get("error"):
        return ""
    return sentence + "\n" + "\n".join(command_lines(answer["commands"])) + "\n\n"


def _after_line(frame) -> str:
    """ORCH-185: the frame's one line of what an approval starts, printed
    after the choices and before the who-settles sentence."""
    line = getattr(frame, "PACKET_AFTER", "") if frame is not None else ""
    return f"{line}\n" if line else ""


def _bytes(text: str) -> int:
    return len(text.encode("utf-8"))


def _scrubbed_summary(summary: str, root) -> str:
    """The head's summary: machine paths out (D33-21) and the cap cut at a
    word (ORCH-166: a headline is never cut mid-word, nor mid-path)."""
    from ..packets import _scrub, _cut_word

    line = _scrub(summary, root)
    if len(line) > _SUMMARY_CAP:
        return _cut_word(line, _SUMMARY_CAP - 1).rstrip() + "…"
    return line


#: The words a walled finding's line carries in place of its title
#: (topics/walled-findings.md: the walled key and the severity only, with
#: this line). The one constant of the line for the packet and for
#: ``vsdd review show`` (state/cmd_review.py::_render_findings reads this
#: name when it prints a walled finding, so the two move together;
#: fix-spec-close-packet-C2-4). A copy stands as
#: state/surveys/verify.py::_WALL_LINE, tied by
#: tests/unit/test_fix_release_decision_ref.py.
WALL_LINE = "details are inside the holdout wall"

#: The severities in their order, the highest first (ORCH-722): a finding
#: of severity critical or high is a severe one, and the advisory lines of
#: a close name the highest severity their verdicts hold.
_SEVERITIES = ("critical", "high", "medium", "low")

#: The severities the close's packet names an advisory finding at
#: (ORCH-722: a medium or low advisory finding is counted in the head line
#: and not listed).
_SEVERE = frozenset({"critical", "high"})

#: The review loops each judged frame's close reads, in the order they run
#: (ORCH-686; fix-spec-close-packet-C1-1): ``(loop, subject)`` — the loop's
#: name as its head line prints it (``""`` for the unit's own review) and
#: the subject its records carry, ``None`` for the subject rule of
#: :func:`.row_stages._judge_subject` (the records' subject, with the
#: decision unit's waivers). A loop of a fixed subject is read as
#: :func:`.row_stages._stages_row` reads the ``scenarios`` verdict: at that
#: subject, with that subject's own waivers. The specification's review is
#: two loops (workflows/spec.md, the review stage), and the close is judged
#: by both; a frame not named reads no loop — the hub's ``multi``, whose
#: close borrows the ingest's detail, runs no review of its own
#: (workflows/multi.md). A test ties this table to the stages row's reads.
REVIEW_LOOPS = {
    "spec": (("", None), ("scenario", "scenarios")),
    "feature": (("", None), ("scenario", "scenarios")),
    "ingest": (("", None),),
    "plan": (("", None),),
}

#: The fixed subjects of :data:`REVIEW_LOOPS`' other loops — ``scenarios``:
#: a blocked step of such a loop is a walled loop's, its reason printed
#: behind the wall (fix-spec-closes-on-failed-scenarios-C1-2).
_WALLED_SUBJECTS = frozenset(
    subject
    for loops in REVIEW_LOOPS.values()
    for _loop, subject in loops[1:]
    if subject
)

#: The frames whose close is a specification's decision (row 74 term i): the
#: ``spec`` frame closes the specification, the ``ingest`` frame a recovered
#: one, and the stacked feature frame's close is a specification's too
#: (fix-feature-close-packet). The plan's decision is not one, so its close
#: prints no domain block (ORCH-828, ruling b). A frame added later joins
#: this set by name; the block is never granted by not being the plan.
SPEC_FRAMES = frozenset({"spec", "ingest", "feature"})


def review_loops(ctx) -> list[tuple[str, str, str]]:
    """``[(loop, read at, waivers at)]``: the frame's review loops of
    :data:`REVIEW_LOOPS`, each with the subject its verdict is read at and
    the unit whose ``finding.`` decision carries its waivers (``""``: the
    subject read)."""
    from .row_stages import _judge_subject

    loops = []
    for loop, subject in REVIEW_LOOPS.get(ctx.frame.workflow, ()):
        if subject is None:
            read_at, waivers_at = _judge_subject(ctx)
        else:
            read_at, waivers_at = subject, ""
        loops.append((loop, read_at, waivers_at))
    return loops


#: The one sentence under which the packet names the advisory findings left
#: open in the domain files (row 74 term i, ORCH-738).
DOMAIN_SENTENCE = (
    "advisory findings left open in the domain files; where a domain file and "
    "a contract disagree, the contract is what a builder follows:"
)

#: The product part's domain directory under the state root: the places whose
#: advisory findings the close's packet names (the place read as
#: :func:`vsdd.state.convergence.placed` reads it).
DOMAIN_DIR = "specs/product/domain/"


def close_review(ctx, noun: str) -> tuple[str, list[str]]:
    """The tool's own verdict of the unit's review, as a close's packet
    prints it (ORCH-686): ``(summary, lines)``.

    Each loop of the frame (:func:`review_loops`) is read through
    :mod:`vsdd.state.verdicts` at the subject its records carry, the unit's
    own review with the decision unit's waivers — the pair
    :func:`.row_stages._judge_subject` answers. Each loop gives a head line
    — ``the review`` for the unit's own, ``the <loop> review`` for another
    — with the outcome, the reason, the passes and the rounds used; then
    each of its open findings, blocking first, then the deferred, as
    ``<position>: <key> (<severity>): <title>`` (:func:`_open_line`), a
    walled finding masked by that loop's own walled set. Beside them, the
    loop's advisory findings left open in the product domain files stand
    under one sentence (:data:`DOMAIN_SENTENCE`) at a specification's
    decision — the frame's workflow in :data:`SPEC_FRAMES` (ORCH-828) — and
    an advisory finding whose rating fell from the pass before is named with
    both ratings and the reviewer's sentence
    (:func:`_advisory_lines`; row 74 as answered); each advisory finding of
    severity critical or high is named after the open findings, as
    ``advisory: <key> (<severity>, advisory): <title>`` — a medium or low
    advisory finding is counted in the head line and not listed
    (ORCH-722). A finding whose key the loop's own waivers hold the person
    settled: it is neither counted nor listed as taken as advisory — no
    clause, no line, no count in the summary, no lifting of the highest
    severity (ORCH-2313).
    A loop other than
    the unit's own that has no counted pass is said in one line and moves
    no summary (the loop is not owed its end: the close's gate, ORCH-754,
    would have held for a loop that is).

    ``summary`` is ``<noun> is ready to approve`` when every loop that ran
    converged; it names the cap and counts the blocking findings of every
    loop stopped at its cap; a loop that ended neither way is named with
    its outcome, its reason and its open count; a converged close that took
    findings of severity critical or high as advisory says how many and how
    severe, in place of ``ready to approve`` alone — over counted findings
    of one severity as ``<n> finding(s) of severity <highest> was/were
    taken as advisory and is/are listed below``, and over counted findings
    whose severities differ as ``<n> finding(s), the highest of severity
    <highest>, were taken as advisory and are listed below`` (ORCH-722,
    ORCH-2310). A fault of a
    read is loud
    in ``ctx.errors`` and is the section's last line, no finding of that
    loop printed, its walled set not being known; the close still opens its
    decision."""
    from .. import verdicts
    from ..store import StoreError
    from .row_stages import _cycle_kw

    workflow = ctx.frame.workflow
    lines: list[str] = []
    at_cap = False
    capped = 0
    unsettled = ""
    domain_said = False
    severe_total = 0
    severe_top = ""
    severities: set = set()
    for loop, read_at, waivers_at in review_loops(ctx):
        named = f"{loop} review" if loop else "review"
        cycle_kw = _cycle_kw(ctx)
        try:
            verdict = verdicts.verdict(ctx.root, read_at, workflow=workflow,
                                       waivers_from=waivers_at,
                                       **_cycle_kw(ctx))
            open_ = [(position, finding) for position in ("blocking", "deferred")
                     for finding in (verdict.get(position) or [])]
            # The loop's own mask for every finding line the loop prints
            # (fix-spec-severity-reading-C1-1): the open findings and the
            # advisory lines alike — on `open_` alone a loop with no open
            # finding printed its walled advisory findings in clear.
            walled = set(verdicts.rebuilt(ctx.root, read_at, workflow=workflow)
                         .get("walled") or []) if (open_ or verdict.get("advisory")) else set()
            # The loop's own waivers, the same settled waivers the verdict
            # counted: the read the verdict's own computation makes, no
            # fault path beside its own (ruling T2 of the unit's second
            # pass). A finding whose key they hold the person settled — it
            # is taken as advised by no one: not counted in the head
            # line's clause, not listed, not counted in the summary, and it
            # lifts no highest severity (ORCH-2313, way (A)).
            waived_keys = set(
                verdicts.waivers_in_cycle(ctx.root, waivers_at or read_at,
                                          cycle_kw["cycle"], key=read_at)
                if cycle_kw else verdicts.waivers(ctx.root,
                                                  waivers_at or read_at,
                                                  key=read_at))
            if waived_keys and walled:
                # a walled finding's waiver as the store expands it
                # (:func:`verdicts._waived_expanded`): the walled word
                # counts for every key of the loop's wall that hashes to it
                waived_keys.update(one for one in walled
                                   if verdicts.walled_key(one) in waived_keys)
        except (StoreError, ValueError) as exc:  # 5.1: named, never silent
            line = f"the {named} verdict could not be read: {exc}"
            ctx.errors.append(line)
            return f"{noun}'s review verdict could not be read", lines + [line]
        if loop and not verdict.get("passes"):
            lines.append(f"the {named} has no pass on record")
            continue
        outcome = str(verdict.get("outcome", "") or "")
        reason = str(verdict.get("reason", "") or "")
        why = f" ({reason})" if reason else ""
        # ORCH-722: where the loop's verdict holds an advisory finding of
        # severity critical or high, the head line also names the loop's
        # advisory findings' count — a medium or low one among them
        # counted — and their highest severity. A loop with none of
        # severity critical or high prints the head line as before, byte
        # for byte.
        advisory = [one for one in verdict.get("advisory") or []
                    if isinstance(one, dict)
                    and str(one.get("key", "") or "") not in waived_keys]
        severe = [one for one in advisory
                  if str(one.get("severity", "")) in _SEVERE]
        head = (f"the {named} {outcome}{why}: "
                f"{_counted(verdict.get('passes'), 'pass', 'passes')}, "
                f"{_counted(verdict.get('rounds_used'), 'round', 'rounds')} used")
        if severe:
            head += (f"; {_counted(len(advisory), 'advisory', 'advisory')}, "
                     f"the highest {_highest(advisory)}")
            severe_total += len(severe)
            severities.update(str(one.get("severity", "")) for one in severe)
            top = _highest(advisory)
            if not severe_top or _rank(top) < _rank(severe_top):
                severe_top = top
        lines.append(head)
        lines += [_open_line(position, finding, walled, ctx.root)
                  for position, finding in open_]
        # ORCH-722: each advisory finding of severity critical or high,
        # named after the open findings — its key and title, never
        # 'converged, clean' over a high finding; a finding the advisory
        # blocks below name already (a rating that fell, one left open in
        # the domain files) is named there and not twice.
        spared = _spared(advisory, workflow)
        lines += [_open_line("advisory", one, walled, ctx.root, mark="advisory")
                  for one in severe if not spared(one)]
        # The two kinds of line of the specification's packet (row 74 as
        # answered, ORCH-738 and ORCH-737 part (2)): a finding whose rating
        # fell from the pass before, named with both ratings and the
        # reviewer's sentence on its own line after the open findings, and
        # the advisory findings left open in the product domain files under
        # the one sentence that the contract is what a builder follows —
        # the sentence only where such a finding stands (ORCH-738: a fallen
        # finding outside the domain files does not ride under it).
        fallen, domain = _advisory_lines(verdict, walled, ctx.root)
        lines += fallen
        if domain and workflow in SPEC_FRAMES:
            if not domain_said:
                lines.append(DOMAIN_SENTENCE)
                domain_said = True
            lines += domain
        blocking = len(verdict.get("blocking") or [])
        if outcome == "converged":
            continue
        if outcome == "blocked" and reason == "cap":
            at_cap = True
            capped += blocking
        elif not unsettled:
            unsettled = (f"{noun}'s {named} ended {outcome}{why} with "
                         f"{_counted(blocking, 'finding', 'findings')} open")
    if at_cap:  # the cap and its count first (fix-spec-close-packet-C2-1)
        summary = (f"{noun}'s review stopped at its cap with "
                   f"{_counted(capped, 'finding', 'findings')} open")
        if unsettled:  # each loop that ended neither way named beside it
            summary += "; " + unsettled
    elif unsettled:
        summary = unsettled
    else:
        summary = f"{noun} is ready to approve"
        # ORCH-722: a converged close that took findings of severity
        # critical or high as advisory says so, and sends the reader to the
        # review section's lines that name them. Where the counted findings
        # carry one severity the sentence names it; where they differ, the
        # count and the highest stand alone, the count under no one
        # severity (ruling T3 of the unit's second pass, ORCH-2310).
        if severe_total:
            if len(severities) == 1:
                taken = "was taken" if severe_total == 1 else "were taken"
                listed = "is listed below" if severe_total == 1 else "are listed below"
                summary += (f"; {_counted(severe_total, 'finding', 'findings')} of "
                            f"severity {severe_top} {taken} as advisory and "
                            f"{listed}")
            else:
                summary += (f"; {_counted(severe_total, 'finding', 'findings')}, "
                            f"the highest of severity {severe_top}, were "
                            "taken as advisory and are listed below")
    return summary, lines


def _rank(severity: str) -> int:
    """A severity's place in :data:`_SEVERITIES`, the highest first; a word
    that names no severity ranks last (ORCH-722)."""
    try:
        return _SEVERITIES.index(severity)
    except ValueError:
        return len(_SEVERITIES)


def _highest(findings: list) -> str:
    """The highest severity the findings carry, ``"-"`` when none names
    one (ORCH-722)."""
    return min((str(one.get("severity", "")) for one in findings
                if isinstance(one, dict)),
               key=_rank, default="-")


def _spared(advisory: list, workflow: str):
    """The predicate over the loop's advisory findings that answers whether
    the close's packet names the finding in one of its other advisory
    blocks — a rating that fell from the pass before, or one left open in
    the product domain files (:func:`_advisory_lines`); a severe advisory
    of those two kinds is named there, not twice (ORCH-722). A fallen
    rating is named in its own line in every frame; a domain finding rides
    under the sentence only where the frame's close prints the domain block
    — the frame's workflow in :data:`SPEC_FRAMES` — so the plan's close,
    whose packet has no domain block, names its domain-placed advisory
    findings among the advisory lines (co-final-product-453-C1-3)."""
    from .. import convergence

    def spared(finding: dict) -> bool:
        if finding.get("fell_from") is not None:
            return True
        return (workflow in SPEC_FRAMES
                and convergence.placed(
                    finding.get("location")).startswith(DOMAIN_DIR))

    return spared


def _advisory_lines(verdict: dict, walled: set, root) -> tuple[list[str], list[str]]:
    """The advisory block of one loop's verdict (fix-spec-severity-reading)
    as two groups, ``(fallen, domain)``: the advisory findings that lie
    outside a domain file of the product part and carry ``fell_from`` — a
    fallen rating is named with both ratings wherever it stands — and every
    advisory finding left open in a domain file (:data:`DOMAIN_DIR`), the
    lines that stand under the one sentence. The tool cannot read whether a
    finding says that a domain file disagrees with a contract: it names
    every advisory finding left open in a domain file, which never misses
    one the term means."""
    from .. import convergence

    fallen: list[str] = []
    domain: list[str] = []
    for finding in verdict.get("advisory") or []:
        if not isinstance(finding, dict):
            continue
        in_domain = convergence.placed(finding.get("location")).startswith(DOMAIN_DIR)
        if not in_domain and finding.get("fell_from") is None:
            continue
        line = _open_line("advisory", finding, walled, root)
        (domain if in_domain else fallen).append(line)
    return fallen, domain


def _open_line(position: str, finding: dict, walled: set, root,
               mark: str = "") -> str:
    """One open finding of a verdict (schema-valid: a mapping) as the
    packet prints it: ``<position>: <key> (<severity>): <title>``, the
    title's whitespace joined, scrubbed of machine paths and the line cut as
    the packet's other lines are. ``mark`` names the position the finding
    was read at when it is not an open one — an advisory finding's line
    carries it after the severity (``(<severity>, advisory)``, ORCH-722). A
    walled finding is its walled key and its severity with
    :data:`WALL_LINE`, and nothing of its own
    (topics/walled-findings.md; :func:`verdicts.walled_key`, the rule of
    :func:`verdicts.public_verdict`)."""
    from .. import verdicts
    from ..packets import _clip, _clip_bytes, _scrub

    key = str(finding.get("key", "") or "")
    severity = str(finding.get("severity", "") or "") or "-"
    annotated = f"{severity}, {mark}" if mark else severity
    fell = finding.get("fell_from")
    if key in walled:
        head = f"{position}: {verdicts.walled_key(key)} ({annotated})"
        if fell:  # both ratings, and no sentence (a walled finding carries none)
            head = (f"{position}: {verdicts.walled_key(key)} "
                    f"({severity}, rated {fell} by the pass before)")
        return _clip_bytes(f"{head}: {WALL_LINE}")
    title = " ".join(str(finding.get("title", "") or "").split())
    if fell:
        line = f"{position}: {key} ({severity}, rated {fell} by the pass before)"
        tail = f": {_scrub(title, root)}" if title else ""
        note = str(finding.get("fell_note") or "")
        if note:
            tail += f"; the reviewer's sentence: {_scrub(_clip(note, 300), root)}"
        return _clip_bytes(f"{line}{tail}")
    line = f"{position}: {key} ({annotated})"
    return _clip_bytes(f"{line}: {_scrub(title, root)}" if title else line)


def _counted(value, one: str, many: str) -> str:
    """``<n> <noun>``, the noun's number agreeing with the count."""
    number = value if isinstance(value, int) and not isinstance(value, bool) else 0
    return f"{number} {one if number == 1 else many}"


def store_review_verdict(ctx) -> None:
    """The unit's closure stores the tool's verdict of its review as a
    story's does (ORCH-686): when the checkpoint closed the unit and a
    counted pass stands, the closure's ``verdict`` is
    :func:`verdicts.summary` of the unit's own loop, read at the subject its
    records carry (the first loop of :func:`review_loops`); no counted pass
    writes no null verdict (the verify's rule), and a close that holds
    writes none (fix-spec-close-packet-C1-2). :func:`verdicts.summary`
    takes no ``waivers_from``, so the stored form counts the waivers of the
    subject read, not the decision unit's (fix-spec-close-packet-C1-3:
    state/verdicts.py's owner adds the parameter, and this call passes the
    loop's waivers then). Called by the judged frames' own
    ``checkpoint_closure``, after the built-in closure write. A fault of the
    read or the write is loud in ``ctx.errors`` (5.1)."""
    if not getattr(ctx, "closed", False):
        return
    loops = review_loops(ctx)
    if not loops:
        return
    from .. import verdicts
    from ..cycles import closure_update
    from ..store import StoreError
    from .row_stages import _cycle_kw

    _loop, read_at, _waivers_at = loops[0]
    try:
        stored = verdicts.summary(ctx.root, read_at, workflow=ctx.frame.workflow,
                                  **_cycle_kw(ctx))
        if stored is None:
            return

        def mutate(record: dict) -> None:
            record["verdict"] = stored

        closure_update(ctx.root, ctx.cycle, ctx.frame.workflow, ctx.subject, mutate)
    except (StoreError, ValueError) as exc:  # 5.1: named, never silent
        ctx.errors.append(f"the review verdict could not be stored in the closure: {exc}")


def _verdict_review(root, kind: str, unit: str) -> list | None:
    """The open findings with both positions — blocking, then the deferred —
    from the verdict of the decision's unit, masked for a walled finding.
    Only the specification's and the plan's closes print it; every other
    kind's section stands as the detail wrote it."""
    from ..verdicts import public_verdict

    if kind not in ("spec", "plan"):
        return None
    try:
        verdict = public_verdict(root, unit or kind, workflow=kind)
    except StoreRefused:  # no verdict is an empty section (5.1)
        return None
    # a corrupt record rises: the packet names it through the machine (5.1)
    lines = []
    for position, findings in (("blocking", verdict.get("blocking", [])),
                               ("deferred", verdict.get("deferred", []))):
        for finding in findings:
            if isinstance(finding, dict):
                lines.append(f"{position}: {finding.get('key', '')} "
                             f"({finding.get('severity', '')})")
            else:
                lines.append(f"{position}: {finding}")
    return lines or None


def _delta_analysis(root, cycle: str) -> list[str] | None:
    """The cycle's stored change analysis, as the packet prints it
    (P3SEAM-01): the route it derived, the specification files it names —
    cut as the contract ids are cut, eight and the count of the rest — and
    the why line its stored facts spell: the intent, the severity when the
    analysis holds one, the files estimate, the critical modules (the
    store's own keys: gates/feature_route.py::_store_delta adds no more,
    and gates/feature_route.py::read_delta refuses a `why`), scrubbed and
    cut at a word as the packet's other lines are. The one reader is
    :func:`vsdd.gates.planlib.stored_delta`; ``None`` when the cycle stores
    no analysis, which keeps the frame's declared line."""
    from ...gates.planlib import stored_delta

    delta = stored_delta(root, cycle)
    if not delta:
        return None
    from ..packets import _clip, _scrub
    from .row_ingest_packet import _CONTRACT_IDS_SHOWN

    lines: list[str] = []
    route = str(delta.get("route", "") or "")
    if route:
        lines.append(f"the change analysis names the {route} route")
    ids = sorted({str(one) for one in list(delta.get("contracts_changed") or [])
                  + list(delta.get("contracts_added") or [])})
    if ids:
        shown = ids[:_CONTRACT_IDS_SHOWN]
        more = f" ({len(ids) - len(shown)} more)" if len(ids) > len(shown) else ""
        lines.append(f"the analysis names: {', '.join(shown)}{more}")
    facts: list[str] = []
    intent = str(delta.get("intent", "") or "")
    if intent:
        facts.append(f"intent {intent}")
    severity = str(delta.get("severity", "") or "")
    if severity:
        facts.append(f"severity {severity}")
    estimate = delta.get("files_estimate")
    if estimate not in (None, ""):
        facts.append(f"{estimate} files estimated")
    critical = [str(one) for one in list(delta.get("critical_modules") or [])]
    if critical:
        facts.append("critical modules: " + ", ".join(critical))
    if facts:
        lines.append("why: " + _clip(_scrub(", ".join(facts), root), 600))
    return lines or None


def _default_summary(kind: str, unit: str) -> str:
    return {
        "spec": "the specification is ready to approve",
        "plan": "the plan is ready to approve",
        "ideas": "the ideas are scored; pick what to pursue",
        "brief": "the brief is ready to approve",
    }.get(kind, f"the {unit or kind} unit needs a decision")


def _field_lines(name: str, field) -> list[str]:
    """The section's lines: a key absent, empty or of another type names
    itself, never an empty section (5.1)."""
    if isinstance(field, list):
        return [f"- {item}" for item in field] or [f"the {name} step returned no {name}"]
    if isinstance(field, dict) and field:
        return [f"- {key}: {value}" for key, value in field.items()]
    return [f"the {name} step returned no {name}"]
