"""The status section ``spike-labels`` (ORCH-54, part 5 of its ruling): the
spike labels of a form the spike-bounds rule cannot read.

The rule logs ``spike.label_unread`` when a step journal's label is neither the
step form ``spike <n> <run>: <key>`` nor the named form ``spike open|close
<name>`` — the drift between the label's writer and its reader — and while
only the event log held the event, the spike bounds went off for those spikes
with no row of ``vsdd status`` naming it. This row reads the two newest daily
event files, by the reader :func:`status_report.recent_events`, and names each
label (the rider of ORCH-54's part 5: a reader a person is promised).

Reads only (5.4; the model is :mod:`vsdd.state.status_rule_errors`): a line
that is no JSON object is skipped by the shared reader, a ``spike.label_unread``
without a label is skipped, and an event file that cannot be read raises in the
shared reader and answers no row here — the report's own events part names it
``unreadable`` (5.1). A label reaches no line of the status raw: the printed
form of each label is made first (a label that is printable whole is its own
printed form; only a label that is not is flattened character by character,
``status_rule_errors.one_line``, the one flattener — the ruling (Y3)), labels
whose printed forms agree are named once and counted once, and the forms that
are blanks alone are one form. A form longer than :data:`LABEL_CHARS` is cut
and its length said, at most :data:`LABELS_LISTED` are named, and the row's
marks put each printed label in double quotes in the composed text — so a
label's words never read as the status's own (the ruling (Y2)); the
``labels`` field ``--json`` prints beside the composed text carries the printed
forms without the marks. The briefing's one line for the row is its ``Problem:``
line — the section adds no line of its own (the ruling (Y1)(a)) — and
``Problem: <text> Fix: <fix>`` together is at most :data:`LINE_CHARS`
characters, the bound counting the whole line, the events directory's path of
the Fix among its characters, and one label always named (the ruling (Y1)(b)).

The event's type is held in :data:`EVENT_SPIKE_LABEL_UNREAD` here and not read
from :mod:`vsdd.rules.spike_bounds` (the ruling (Y0)): a fresh interpreter's
``vsdd status`` — the dispatcher's own gate — imports no module of
``vsdd.rules``, and the tie to the rule's own constant is a test's.
"""

from __future__ import annotations

import os

#: The event's type, held here so the status imports no module of
#: ``vsdd.rules`` (the ruling (Y0)); one test ties it to the rule's own
#: constant, ``rules.spike_bounds.EVENT_SPIKE_LABEL_UNREAD``, and a break row
#: changes this constant alone.
EVENT_SPIKE_LABEL_UNREAD = "spike.label_unread"

#: A label longer than this is cut, and its length said (ORCH-54, part 5 (i)).
LABEL_CHARS = 120

#: At most this many labels are named; the rest is a count (ORCH-54, part 5 (i)).
LABELS_LISTED = 5

#: ``Problem: <text> Fix: <fix>`` — the briefing's one line for the row — is
#: at most this many characters, as the briefing prints it (the ruling (Y1)(b)).
LINE_CHARS = 400

#: One label is always named: where the first does not fit as it is printed it
#: is cut further, its length said, never under this many of its characters;
#: only the fixed words, the path and that one label cut to the floor together
#: pass :data:`LINE_CHARS`, by that excess alone (the ruling (Y1)(b)).
MIN_SHOWN = 24

#: A label that prints as blanks alone is said in these words — the row's own,
#: never a mark around nothing (the ruling (Y2)). ``_piece`` and ``_said``
#: read this one constant, so the two sayings cannot drift apart.
BLANKS_FORM = "(a label of blanks alone)"

_PROBLEM = "Problem: "
_FIXSEP = " Fix: "

__all__: list[str] = []  # the facade lists only state-api names


def problems(root, obj) -> list[dict]:
    """One problem naming the labels of the ``spike.label_unread`` events in
    the two newest daily event files; ``[]`` when no such event stands there
    — none at all, or only in older files than the two newest, which the
    shared reader does not read. The events come from the directory the
    report resolved (``obj``'s ``_events_dir``, WR-survey-story-14), or the
    process environment's when the row is called directly."""
    from ..events import events_dir_of
    from . import status_report

    directory = obj.get("_events_dir")
    if directory is None:
        try:
            directory = events_dir_of(os.environ, root)
        except Exception:
            return []
    try:
        events = status_report.recent_events(directory)
    except Exception:
        return []  # an unreadable event file is the core's ``unreadable`` (5.1)
    labels = sorted(
        {
            event["label"]
            for event in events
            if event.get("type") == EVENT_SPIKE_LABEL_UNREAD
            and isinstance(event.get("label"), str)
            and event["label"]
        }
    )
    if not labels:
        return []
    said = _forms(labels)
    shown = [_said(form) for form in said[:LABELS_LISTED]]
    fix = (
        "update the vsdd-factory plugin; until its label reader knows this "
        "form a spike runner is not held to the step and run it was sent "
        f"for (events: {directory})"
    )
    return [
        {
            "code": "spike_label_unread",
            "labels": shown,
            "more": len(said) - len(shown),
            "text": _printable(_text(said, fix)),
            "fix": _printable(fix),
        }
    ]


def _text(forms: list[str], fix: str) -> str:
    """The row's text: as many of the first printed labels as fit are named,
    the rest counted under ``; and <K> more`` — every printed form the text
    does not name (the ruling (Y2)). ``Problem: <text> Fix: <fix>`` is at
    most :data:`LINE_CHARS` characters as the briefing prints it, the bound
    counting the whole line (the ruling (Y1)(b))."""
    total = len(forms)
    noun = "label" if total == 1 else "labels"
    head = f"the spike-bounds rule cannot read {total} spike {noun}: "
    room = LINE_CHARS - len(_PROBLEM) - len(head) - len(_FIXSEP) - len(fix)
    parts: list[str] = []
    used = 0
    for index, form in enumerate(forms[:LABELS_LISTED]):
        sep = 2 if parts else 0  # the "; " between two named labels
        tail = f"; and {total - index - 1} more" if index + 1 < total else ""
        spare = room - used - sep - len(tail)
        want = _piece(form, min(len(form), LABEL_CHARS))
        if len(want) > spare:
            if not parts:
                want = _forced(form, spare)  # one label is always named
            else:
                break
        parts.append(want)
        used += sep + len(want)
    text = head + "; ".join(parts)
    if total > len(parts):
        text += f"; and {total - len(parts)} more"
    return text


def _forced(form: str, spare: int) -> str:
    """The first label's piece, cut further where it does not fit as it is
    printed — its length said, never under :data:`MIN_SHOWN` of its
    characters (the ruling (Y1)(b)): one label is always named. Where even
    the floor does not fit, the shorter of the floor piece and the piece
    holding the label whole stands (a label of at most :data:`LABEL_CHARS`
    characters whose whole is the shorter is not cut for nothing
    — co-final-product-150-r2-C1-2), and the line passes the bound by that
    excess alone."""
    floor = min(MIN_SHOWN, len(form))
    for k in range(min(len(form), LABEL_CHARS), floor, -1):
        piece = _piece(form, k)
        if len(piece) <= spare:
            return piece
    candidates = [_piece(form, floor)]
    if len(form) <= LABEL_CHARS:
        candidates.append(_piece(form, len(form)))
    return min(candidates, key=len)


def _piece(form: str, k: int) -> str:
    """The row's piece for a printed form: the label in the row's marks, and
    the length said where the piece shows fewer characters than the form
    has. A form of blanks alone is said :data:`BLANKS_FORM` — the row's own
    words, never a mark around nothing."""
    if not form:
        return BLANKS_FORM
    shown = form[:k] if k < len(form) else form
    piece = _marked(shown)
    if k < len(form):
        piece += f" (the label is {len(form)} characters)"
    return piece


def _marked(shown: str) -> str:
    """The row's marks around a printed label (the ruling (Y2)): the label
    stands in double quotes, a double quote inside it printed as a single
    one."""
    return '"' + shown.replace('"', "'") + '"'


def _forms(labels: list[str]) -> list[str]:
    """The labels' printed forms, those that print alike named once, in the
    raw labels' order (the ruling (Y2)): a label that is printable whole is
    its own printed form and only a label that is not is flattened character
    by character (the ruling (Y3)), and every form that prints as blanks
    alone is one form."""
    forms: list[str] = []
    seen: set[str] = set()
    for label in labels:
        form = _printed(label)
        if form not in seen:
            seen.add(form)
            forms.append(form)
    return forms


def _printed(label: str) -> str:
    """The label as it prints, before the cut: ``str.isprintable`` says in
    one call whether the label is its own printed form; only a label that is
    not is flattened character by character, by the one flattener (the
    ruling (Y3) on the round's flattening). A form that prints as blanks
    alone is carried as the one empty form."""
    form = label if label.isprintable() else _one_line(label)
    return form if form.strip() else ""


def _said(form: str) -> str:
    """The printed form as the ``labels`` field prints it: a form longer than
    :data:`LABEL_CHARS` is cut and its length said (ORCH-54, part 5 (i)), and
    a form that prints as blanks alone is said :data:`BLANKS_FORM` (the
    ruling (Y2))."""
    if not form:
        return BLANKS_FORM
    if len(form) <= LABEL_CHARS:
        return form
    return f"{form[:LABEL_CHARS]} (the label is {len(form)} characters)"


def _printable(text: str) -> str:
    """The composed problem text on one line, by the one flattener: no
    control character of a label reaches a line of the status (ORCH-54, part
    5 (i); the model's ``_one_line``)."""
    return _one_line(text)


def _one_line(text: str) -> str:
    from .status_rule_errors import one_line

    return one_line(text)
