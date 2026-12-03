"""The ``spec`` packet's ingest rows (plan widen/wave-3/survey-upkeep.md
3.8; finding WI-1 of ``wf-ingest``; RW S1f).

Three packet rows run after the ``review`` section of every decision
packet; each answers nothing unless the close is the standing project
ingest's — the live ``ingest`` run of the cycle. ``low_confidence`` quotes
the ``Low confidence:`` sentence to the end of its line, wherever on the
line of the final ``done`` ``synthesis`` record's ``summary`` it stands
(the shipped methods write it after the coverage sentence,
WR-survey-upkeep-6); ``security_critical`` names the critical
findings of the final ``done`` ``security`` record; ``baseline_parts``
lists the parts of the ingest's baseline with their mode. An absent record
or key gives ``survey-plan`` 5.1's line, never an empty section — an
absent baseline record says so by name; a baseline
that cannot serve is the line ``baseline: <error>``.
"""

from __future__ import annotations

__all__: list[str] = []

_INGEST = "ingest"
_SYNTHESIS = "synthesis"
_SECURITY = "security"
_LOW_CONFIDENCE = "Low confidence:"


def _closing_run(root, cycle: str) -> str:
    """The run id of the cycle's live ingest run — the close the packet is
   built for; ``""`` when none is live. A corrupt run store rises (5.1):
   the packet's builder names the row's fault."""
    from ..runs import runs_list

    live = [record for record in runs_list(root, live=True, workflow=_INGEST)
            if str(record.get("cycle", "")) == str(cycle)]
    return str(live[-1].get("id", "")) if live else ""


def _closing_frame(root, cycle: str) -> bool:
    """Whether the packet's close is the project ingest's: the live ingest
    run's subject is empty (a reference ingest closes with no decision)."""
    from ..runs import runs_list

    live = [record for record in runs_list(root, live=True, workflow=_INGEST)
            if str(record.get("cycle", "")) == str(cycle)]
    return bool(live) and str(live[-1].get("subject", "")) == ""


def _record_lines(root, cycle: str, step: str, field: str, read) -> list:
    """The lines of the close's final ``done`` record of ``step``, read by
    ``read(record)``; an absent record is 5.1's line."""
    from .row_scan import final_done_records

    run_id = _closing_run(root, cycle)
    if not run_id:
        return [f"the {step} step returned no {field}"]
    records = final_done_records(root, run_id, (step,))
    record = records.get(step)
    if record is None:
        return [f"the {step} step returned no {field}"]
    return read(record)


def low_confidence(root, cycle, detail) -> list:
    if not isinstance(detail, dict) or not _closing_frame(root, cycle):
        return []
    from ..packets import _clip_bytes, _scrub
    from ..store import root_of

    def read(record: dict) -> list:
        summary = record.get("summary")
        if not isinstance(summary, str):
            return [f"the {_SYNTHESIS} step returned no summary"]
        lines = []
        for line in summary.splitlines():
            at = line.find(_LOW_CONFIDENCE)
            if at >= 0:
                # Quoted from the marker to the end of its line, wherever on
                # the line it stands: the shipped methods write
                # "Covered: N of N files. Low confidence: ..." (WR-survey-upkeep-6).
                lines.append(line[at:])
        return lines

    project = root_of(root)
    return [
        f"- {_clip_bytes(_scrub(line, project))}"
        for line in _record_lines(project, cycle, _SYNTHESIS, "summary", read)
    ]


def security_critical(root, cycle, detail) -> list:
    if not isinstance(detail, dict) or not _closing_frame(root, cycle):
        return []
    from ..packets import _clip_bytes, _scrub
    from ..store import root_of

    def read(record: dict) -> list:
        data = record.get("data")
        findings = data.get("findings") if isinstance(data, dict) else None
        if not isinstance(findings, list):
            return [f"the {_SECURITY} step returned no findings"]
        lines = [
            f"{one.get('key', '')}: {one.get('title', '')}"
            for one in findings
            if isinstance(one, dict) and str(one.get("severity", "")) == "critical"
        ]
        return lines

    project = root_of(root)
    return [
        f"- {_clip_bytes(_scrub(line, project))}"
        for line in _record_lines(project, cycle, _SECURITY, "findings", read)
    ]


def baseline_parts(root, cycle, detail) -> list:
    if not isinstance(detail, dict) or not _closing_frame(root, cycle):
        return []
    from ..packets import _clip_bytes, _scrub
    from ..store import root_of

    project = root_of(root)
    from ...gates.baseline import BaselineError, read

    try:
        record = read(project, _INGEST)
    except BaselineError as exc:
        return [f"baseline: {exc}"]
    if record is None:
        return [f"no baseline record stands for the {_INGEST} ingest: "
                "the record was never created"]
    return [
        f"- {_clip_bytes(_scrub(f'{part.name}: {part.mode}', project))}"
        for part in record.parts.values()
    ]


from . import Row  # noqa: E402

ROWS = (
    Row("packet", "review", "low_confidence", low_confidence),
    Row("packet", "review", "security_critical", security_critical),
    Row("packet", "review", "baseline_parts", baseline_parts),
)
