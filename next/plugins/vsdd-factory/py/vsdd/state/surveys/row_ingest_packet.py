"""The ``spec`` packet's ingest rows (plan widen/wave-3/survey-upkeep.md
3.8; finding WI-1 of ``wf-ingest``; RW S1f; ORCH-112, ORCH-181).

Four packet rows run on the sections the ingest frame declares, in the
design's order (rewrite/spec/workflows/ingest.md, "Produces"); each answers
nothing unless the close is the standing project ingest's — the live
``ingest`` run of the cycle. ``low_confidence`` quotes the ``Low
confidence:`` sentence to the end of its line, wherever on the line of the
final ``done`` ``synthesis`` record's ``summary`` it stands (the shipped
methods write it after the coverage sentence, WR-survey-upkeep-6);
``security_critical`` names the critical findings of the final ``done``
``security`` record; ``recovered_contracts`` names the recovered contract
set — the count and the ids, cut at an id with the count of what is left;
``baseline_parts`` lists the parts of the ingest's baseline with their
mode, and for a part of mode ``none`` the ``[commands]`` key the part's
command reads. An absent record or key gives ``survey-plan`` 5.1's line,
never an empty section — an absent baseline record says so by name; a
baseline that cannot serve is the line ``baseline: <error>``.
"""

from __future__ import annotations

__all__: list[str] = []

_INGEST = "ingest"
_SYNTHESIS = "synthesis"
_SECURITY = "security"
_LOW_CONFIDENCE = "Low confidence:"

#: The contract ids a packet lists before it names the count of the rest.
_CONTRACT_IDS_SHOWN = 8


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


def recovered_contracts(root, cycle, detail) -> list:
    """The recovered contract set (ORCH-112, ruling 2): the count and the
    ids of the catalogue's contract entries — the set the checkpoint's own
    ``baseline_contracts`` row renews the record from after the close — cut
    at an id with the count of what is left. Not the ingest baseline
    record: at the decide step, where this packet is built, the record
    still holds the survey's take, whose contracts predate the files the
    run recovered."""
    if not isinstance(detail, dict) or not _closing_frame(root, cycle):
        return []
    from ..packets import _clip_bytes, _scrub
    from ..store import root_of

    project = root_of(root)
    from ..catalogue import entries as catalogue_entries

    ids = sorted(str(entry.id)
                 for entry in catalogue_entries(project, "contract"))
    shown = ids[:_CONTRACT_IDS_SHOWN]
    line = f"contracts: {len(ids)}"
    if shown:
        line += ": " + ", ".join(shown)
    if len(ids) > len(shown):
        line += f" ({len(ids) - len(shown)} more)"
    return [f"- {_clip_bytes(_scrub(line, project))}"]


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
    commands = _part_commands()
    lines: list[str] = []
    for part in record.parts.values():
        lines.append(f"- {_clip_bytes(_scrub(f'{part.name}: {part.mode}', project))}")
        if part.mode == "none" and part.name in commands \
                and not _command_set(project, commands[part.name]):
            # ORCH-181: a part of mode none whose command is not configured
            # names the [commands] key, so the packet says what is not
            # measured and by which missing line.
            words = f"not measured: [commands] {commands[part.name]} is not set"
            lines.append(f"- {_clip_bytes(_scrub(words, project))}")
    return lines


def _command_set(root, command: str) -> bool:
    """Whether the part's command is configured (P3REQ-04's reading)."""
    from ...config import ConfigError, load

    try:
        config = load(root / ".factory" / "factory.toml")
        return bool(str(config.get("commands", command) or "").strip())
    except (ConfigError, OSError):
        return False


def _part_commands() -> dict:
    """The baseline part's name to the ``[commands]`` key its command reads
    (gates/baseline.py's own rows, mutation's included)."""
    from ...gates.baseline import PARTS

    return {row.name: row.command for row in PARTS}


def recovered_toolchain(root, cycle, detail) -> list:
    """The toolchain lines the approval will write into ``factory.toml``
    (ORCH-112, ruling 2), through the one reader. A file that is absent
    prints nothing — the frame's declared line says so; a file the apply
    would refuse names the refusal here (C1-1: a refused file holds keys of
    its own, so the declared line "holds no command the configuration
    lacks" would print a falsehood)."""
    if not isinstance(detail, dict) or not _closing_frame(root, cycle):
        return []
    from ..packets import _clip_bytes, _scrub
    from ..store import root_of
    from ..toolchain import recovered_commands, refused_at_application

    project = root_of(root)
    answer = recovered_commands(project)
    state = str(answer.get("state", ""))
    if state == "refused" and answer.get("error"):
        # ORCH-358: the sentence's one home is the helper; this frame's own
        # noun is the recovered toolchain, and the helper names the file.
        sentence = refused_at_application('recovered toolchain', project, answer['error'])
        return [f"- {sentence}"]
    lines = []
    if state == "ok":
        lines = [
            f"- {_clip_bytes(_scrub(f'{key} = {value}', project))}"
            for key, value in answer.get("commands") or []
        ]
    # ORCH-440: after the [commands] lines, each [paths] line the approval
    # will write, through the plan's one reader and in the spec frame's own
    # form, the plan's note with them — the catch-all's replacement is read
    # by the person who approves the recovered baseline. The reader answers
    # a store it cannot read with "refused" and no lines of its own, so the
    # commands' lines stand alone there; no try of this row's is needed.
    from ..toolchain import planned_lines
    from .spec import _planned_line

    planned = planned_lines(project)
    lines += [
        f"- {_clip_bytes(_scrub(_planned_line(row), project))}"
        for row in (planned.get("lines") or [])
        if row.get("table") == "paths"
    ]
    return lines


from . import Row  # noqa: E402

ROWS = (
    Row("packet", "confidence", "low_confidence", low_confidence),
    Row("packet", "confidence", "security_critical", security_critical),
    Row("packet", "contracts", "recovered_contracts", recovered_contracts),
    Row("packet", "baseline", "baseline_parts", baseline_parts),
    Row("packet", "toolchain", "recovered_toolchain", recovered_toolchain),
)
