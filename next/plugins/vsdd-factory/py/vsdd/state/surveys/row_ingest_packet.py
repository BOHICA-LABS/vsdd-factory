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
mode, for a part of mode ``none`` the ``[commands]`` key the part's
command reads, and for a finding part of mode ``exit`` whose command failed
at the baseline and whose report key is not configured the key, the exit
code, at which gates the excuse holds and when it ends, and what the
command said at the base (ORCH-481; the rulings (2) and (6) of 2026-12-05);
for the tests part of mode ``exit`` whose command did not pass at the
baseline, the line that says what the record then does at the gates, in
words of its own (ORCH-1025).
An absent record or key gives ``survey-plan`` 5.1's line,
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


def _excuse_width(name: str, command: str) -> str:
    """The excuse's width for the finding part ``name``, read from the gates'
    own tables (the ruling (6) of 2026-12-05), never said by hand: the green
    gate judges a part whose command its comparison runs (gatelib's
    GREEN_COMMANDS), the wave gate its CHECKS row, and the release gate the
    row whose target is the wave gate's own check object — the release gate's
    scan row is the exit-alone check, which no report-readable arm excuses,
    so where no gate judges the part with the excuse the width is empty
    (ORCH-664: the packet says no gate excuses it)."""
    from ...gates import gate_release, gate_wave
    from ...gates.gatelib import GREEN_COMMANDS

    gates: list[str] = []
    if command in GREEN_COMMANDS:
        gates.append("a story's green gate")
    wave_targets = dict(gate_wave.CHECKS)
    if name in wave_targets:
        gates.append("the wave gate")
    for _table, row, target in gate_release.ROWS:
        if row == name and name in wave_targets and wave_targets[name] == target:
            gates.append(f"the release gate's {name} row")
    if not gates:
        return ""
    if len(gates) == 1:
        return gates[0]
    return ", ".join(gates[:-1]) + " and " + gates[-1]


def _sarif_parts() -> set:
    """The baseline part's names whose rows measure a SARIF report, read from
    gates/baseline.py's ``PARTS`` the way ``_part_reports`` reads them: the
    packet's excuse line is written for the three finding parts alone — the
    tests part's gate refuses while its key is unset and its failing tests
    fail a story's gate still, so the sentence would be false for it (the
    confirm's C1-1 part 2)."""
    from ...gates.baseline import PARTS

    return {row.name for row in PARTS if row.measure == "sarif"}


def _suite_parts() -> set:
    """The baseline part's names whose rows measure a JUnit report, read from
    gates/baseline.py's ``PARTS`` the way ``_sarif_parts`` reads the finding
    rows: the packet's line for a part in mode ``exit`` is written for it in
    words of its own (ORCH-1025)."""
    from ...gates.baseline import PARTS

    return {row.name for row in PARTS if row.measure == "junit"}


def _tests_exit_words(status: int, command: str) -> str:
    """The packet's line for the tests part in mode ``exit`` whose command
    did not pass at the baseline (ORCH-1025), in words of its own — never the
    finding parts' sentence, which names an unset report key, untrue of
    tests. The line says what the record then does at the gates, as the
    judge reads the record (gates/baseline.py's ``judge_tests``: a positive
    status excused while the suite exits the recorded status; a death by
    signal, in either shape the record holds one, and a cannot-start code,
    excusing nothing) and as the refusal's remedy names it — the one home of
    the fifth round's (Z1): a story's green gate, once it has kept a
    readable report of the suite at that story's base, measures the part
    again. The line names no step that does not work: a death by signal in
    the runner's shape is named by the signal's number, the shell's 128
    above it reads the same way the judge reads it (ORCH-1803), and the
    boundary value -1 keeps the judge's own words, a command that did not
    run or one killed by signal 1."""
    from ...gates.baseline import signal_ended, signal_number

    if status in (126, 127):
        return (f"[commands] {command} did not run at the baseline (cannot "
                f"start, exit {status}): every failing case of a story is "
                "new until a story's green gate measures the part again, "
                "once it has kept a readable report of the suite at that "
                "story's base")
    if signal_ended(status):
        if status == -1:
            head = (f"[commands] {command} did not run at the baseline, or "
                    "was killed by signal 1")
        else:
            head = (f"[commands] {command} was killed by signal "
                    f"{signal_number(status)} at the baseline")
        return (f"{head}: every failing case of a story is new until a "
                "story's green gate measures the part again, once it has "
                "kept a readable report of the suite at that story's base")
    return (f"[commands] {command} failed at the baseline (exit {status}) "
            "and wrote no readable report: its failures are excused at the "
            f"green gate and the wave gate while the suite exits {status}; "
            "a story's green gate measures the part again once it has kept "
            "a readable report of the suite at that story's base")


def _said_of(reason: str) -> str:
    """What the command said at the base, as the part's reason kept it (the
    ruling (6) of 2026-12-05): the tail after the reason's marker, quoted
    into the packet's line."""
    marker = "the command said: "
    at = reason.find(marker)
    if at < 0:
        return ""
    return reason[at + len(marker):].strip()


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
    reports = _part_reports()
    sarif_parts = _sarif_parts()
    suite_parts = _suite_parts()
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
        if part.mode == "exit" and (part.exit or 0) != 0 \
                and part.name in sarif_parts and part.name in commands \
                and reports.get(part.name) \
                and not _command_set(project, reports[part.name]):
            # ORCH-481: a part measured by its exit status whose command
            # failed at the baseline cannot fail a story's gate while the
            # exit is the one recorded — the packet says at which gates the
            # excuse holds (the ruling (6) of 2026-12-05: the width is read
            # from the gates' tables, said per part), when it ends (the
            # command first passes at a story's base, or the report key is
            # configured), and what the command said at the base, where no
            # exit status tells whether the tool ran. The line is written
            # only while the key is unset (the confirm's C1-1): a part whose
            # report key stands configured — its report unreadable at the
            # base — gets no line, for the sentence would be false; and for
            # the finding parts alone (C1-1 part 2), never for tests. Where
            # no gate judges the part with the excuse, the line says that
            # instead (ORCH-664: the green gate does not run commands.scan,
            # and the release gate's scan row is the exit-alone check).
            gates = _excuse_width(part.name, commands[part.name])
            if gates:
                words = (
                    f"[commands] {commands[part.name]} failed at the baseline "
                    f"(exit {part.exit}); excused, while {commands[part.name]} exits "
                    f"{part.exit} as it did at the baseline, at {gates}; it ends "
                    f"when {commands[part.name]} first passes at a story's base or "
                    f"commands.{reports[part.name]} is configured"
                )
            else:
                words = (
                    f"[commands] {commands[part.name]} failed at the baseline "
                    f"(exit {part.exit}); no gate excuses it: the green gate "
                    f"does not run commands.{commands[part.name]}, and the "
                    f"release gate's {part.name} row fails on a non-zero exit "
                    f"while no report is readable"
                )
            said = _said_of(part.reason)
            if said:
                words += f"; the command said at the base: {said}"
            lines.append(f"- {_clip_bytes(_scrub(words, project))}")
        if part.mode == "exit" and (part.exit or 0) != 0 \
                and part.name in suite_parts and part.name in commands:
            # ORCH-1025: the tests part measured `exit` with a failing status
            # gets a line in words of its own, what the record then does at
            # the gates — the finding parts' sentence is never written for it
            # (its report key is untrue of tests), and the part's own line
            # keeps what the command said at the base as theirs does.
            words = _tests_exit_words(part.exit or 0, commands[part.name])
            said = _said_of(part.reason)
            if said:
                words += f"; the command said at the base: {said}"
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


def _part_reports() -> dict:
    """The baseline part's name to the ``[commands]`` key its report reads,
    as ``_part_commands`` reads the command's; the part whose row names no
    report key (mutation) reads empty."""
    from ...gates.baseline import PARTS

    return {row.name: row.report for row in PARTS}


def _planned_row_line(row: dict, project, room: int | None = None) -> str:
    """One planned row's packet line, in the spec frame's own form
    (:func:`surveys.spec._planned_line` itself — the frame's own noted line,
    note branch and all, co-final-product-272-C1-1; a member's row names its
    member, fix-toolchain-source-catch-all-C1-3). The plan's note is the
    point of the line (ORCH-440) — the person who approves the recovered
    baseline reads that it replaces the catch-all (term (ii) of the
    answer) — so where the noted line would pass the packet's line cap the
    note is kept out of the cut: the body is clipped to the bytes the note's
    tail leaves, and the note follows the cut, the ellipsis standing before
    it (ORCH-836). The cut itself is :func:`packets._clip_bytes`'s one
    rule — the same word-boundary clip the row's other lines take, never a
    second copy of it (co-final-product-65-C1-2). A line within the cap is
    byte for byte the frame's own form. Both frames print through this one
    helper: the spec frame's close calls it for every planned line of its
    packet, the scrub and the noted cut said once (ORCH-1369). The cap is
    measured on the line as the packet prints it: the packet's builder puts
    ``- `` before the line and clips the line it printed, so a caller that
    prints the bullet passes ``room=_LINE_BYTES - len('- ')`` and the
    helper's own cut never reaches a planned line (ORCH-1369's cap edge);
    the default — no room — is the raw cap, the landed pin's measure."""
    from ..packets import _LINE_BYTES, _clip_bytes, _scrub
    from .spec import _planned_line

    cap = _LINE_BYTES if room is None else room
    note = str(row.get("note", "") or "")
    whole = _scrub(_planned_line(row), project)
    if not note:
        return _clip_bytes(whole, cap)
    if len(whole.encode("utf-8")) <= cap:
        return whole
    body = _scrub(_planned_line(dict(row, note="")), project)
    tail = f" ({_scrub(note, project)})"
    budget = cap - len(" …".encode("utf-8")) - len(tail.encode("utf-8"))
    return f"{_clip_bytes(body, budget)}{tail}"


def recovered_toolchain(root, cycle, detail) -> list:
    """The toolchain lines the approval will write into ``factory.toml``
    (ORCH-112, ruling 2), through the one reader. A file that is absent
    prints nothing — the frame's declared line says so; a file the apply
    would refuse names the refusal here (C1-1: a refused file holds keys of
    its own, so the declared line "holds no command the configuration
    lacks" would print a falsehood). The plan's own refusal is printed the
    same way, for a fault the file's own check does not see (ORCH-837): a
    ``[[repo]]`` table where the project is no hub, or a ``factory.toml``
    that does not load — nothing would be written, so the recovered
    ``[commands]`` lines stand down and the refusal's sentence stands in
    their place, as the spec frame's packet does (ORCH-358). Where the plan
    is pending, every planned row is printed (a member's with its name, C1-3),
    the top level's ``[commands]`` lines word for word as the recovered
    reader gives them."""
    if not isinstance(detail, dict) or not _closing_frame(root, cycle):
        return []
    from ..packets import _LINE_BYTES, _clip_bytes, _scrub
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
    # ORCH-440: after the [commands] lines, each planned line the approval
    # will write, through the plan's one reader and in the spec frame's own
    # form, the plan's note with them — the catch-all's replacement is read
    # by the person who approves the recovered baseline. The top level's
    # [commands] rows are the recovered reader's lines above, word for word;
    # the plan's member rows ride with theirs (ORCH-837). Where the plan's
    # evaluation cannot read the store, the plan's reader folds the
    # StoreError into its "refused" answer with the store's fault as the
    # error, so that case prints the refusal's sentence too, as the spec
    # frame's packet does — the base's commands-alone print for it is
    # departed from on purpose (co-final-product-65-C1-1, ruling (A)).
    from ..toolchain import planned_lines

    planned = planned_lines(project)
    pstate = str(planned.get("state", ""))
    if pstate == "refused" and planned.get("error"):
        # ORCH-837: the plan is refused for a reason the file's own check
        # does not see — the sentence in the place of the commands' lines.
        sentence = refused_at_application(
            'recovered toolchain', project, planned['error'])
        return [f"- {sentence}"]
    # ORCH-1369's cap edge: the packet prints ``- `` before the line and
    # clips the line it printed, so the helper's cap is the packet's own
    # cap less the bullet's two bytes.
    room = _LINE_BYTES - len("- ")
    lines += [
        f"- {_planned_row_line(row, project, room)}"
        for row in (planned.get("lines") or [])
        if row.get("repo") or row.get("table") == "paths"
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
