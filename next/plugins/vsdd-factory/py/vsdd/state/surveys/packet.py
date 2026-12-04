"""The decision packet of a frame's close, and the unit decision it opens
(plan survey-plan.md 3.5).

The packet's head is :func:`vsdd.state.packets.render`'s — ``# <id>``, a
blank line, the question in one line — and the nine ordered sections follow;
a row registered on the packet table appends its lines after its section. A
section whose data is absent or of another type prints the line "the
<step> step returned no <field>", never an empty section (5.1).
"""

from __future__ import annotations

from ..store import StoreRefused, root_of

__all__: list[str] = []  # the facade lists only state-api names

_SECTIONS = (
    "decided", "changed", "issues", "recommended", "toolchain", "estimate",
    "ideas", "assessment", "review",
)

#: The summary cap and the packet budget of ``packets.render`` (the head is
#: paid first; the body fits what is left, inside the store's 12,000 cap).
_SUMMARY_CAP = 160
_BUDGET = 11_000


def open_unit_decision(root, *, cycle: str, kind: str, unit: str = "", detail: dict,
                       run: str = "", digest: str = "", files=(),
                       accepted=(), dependencies=(), ref: str = "") -> dict:
    """Open one decision for the unit: the record through the store, the
    packet built from the sections (3.5's signature). ``unit`` ``""`` is the
    workflow's own decision (D7); ``digest``, ``files``, ``dependencies`` and
    ``ref`` stand in for the detail's when given — the ``merge`` decision
    binds the delivery's patch id, dependencies and pull request (RS P3 a),
    the ``release`` decision the ref and the commit it is approved for. A
    blocked decision's ``reason`` travels with it — the store refuses a
    ``blocked`` record without one."""
    root = root_of(root)
    from ..packets import choice_block as _choice_block
    from ..packets import choices as _choices
    from ..packets import fit as _fit
    from ..surveys import rows_after
    from ..decisions import decision_open
    from ..store import now as now_stamp

    ident = kind if not unit else f"{kind}.{unit}"
    summary = str(detail.get("summary") or _default_summary(kind, unit))
    if len(summary) > _SUMMARY_CAP:  # the head's summary cap, as render's
        summary = summary[: _SUMMARY_CAP - 1].rstrip() + "…"
    detail = {**detail, "_kind": kind, "_unit": unit}  # H4 (D10)
    lines: list[str] = []
    for name in _SECTIONS:
        held = detail.get(name)
        if name == "review" and held is None:
            # The review section prints the verdict: the open findings of the
            # unit's last loop, both positions, where the close detail
            # carries none of its own (plan widen/wave-3/survey-build.md 2).
            held = _verdict_review(root, kind, unit)
        lines += _field_lines(name, held)
        for _name, fn in rows_after("packet", name):
            try:
                got = fn(root, cycle, detail)
            except Exception as exc:
                got = [f"the {name} row could not be read: {exc}"]
            lines += [str(line) for line in got]
        lines += [""]
    # The head and the whole choice section are paid first and are never
    # cut; the sections share the bytes that are left (packets.render's
    # rule), so no packet crosses the store's cap and faults the checkpoint.
    head = f"# {ident}\n\n{summary}\n\n"
    choice = _choice_block(_choices(kind, ident, str(detail.get("reason", ""))))
    budget = _BUDGET - _bytes(head) - _bytes(choice)
    body, _evidence = _fit(lines, [], max(budget, 0))
    packet = head + body + choice
    record = decision_open(
        root,
        cycle=cycle,
        kind=kind,
        subject=unit,
        digest=digest or str(detail.get("digest", "") or ""),
        files=list(files or detail.get("files") or []),
        reason=str(detail.get("reason", "") or ""),
        accepted=list(accepted or detail.get("accepted") or ()),
        dependencies=list(dependencies or detail.get("dependencies") or ()),
        ref=ref or str(detail.get("ref", "") or ""),
        packet=packet,
        now=now_stamp(),
    )
    # The row carries the cycle it was opened in, so the notification and
    # the answer read its packet from there (WR-survey-plan-C1-3). A copy:
    # the record as stored stays untouched.
    row = dict(record)
    row["_cycle"] = cycle
    return row


def _bytes(text: str) -> int:
    return len(text.encode("utf-8"))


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
