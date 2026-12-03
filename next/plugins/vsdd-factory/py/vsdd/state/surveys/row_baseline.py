"""The baseline's late measurements (plan widen/widen/wave-3/
survey-upkeep.md 3.2, D6, D7; finding P3REQ-04 part 2, S4B-survey-2-1).

``baseline_take`` runs after the survey's ``settle``: a part of the cycle's
baseline record that reads ``none`` and whose command is now configured is
taken at the record's head through the job layer (D6) — the first survey
after the commands are filled takes what the ingest could not. A take that
has not answered is the survey's path D. ``baseline_contracts`` runs after
the checkpoint's ``closure``: at an ``ingest`` close whose recovered
contract ids differ from the record's, the record is recreated with them
(``replace=True``) and D6 takes the parts again (D7; SB-F6, G7; BL-2).
"""

from __future__ import annotations

__all__: list[str] = []


def _note(ctx, line: str) -> None:
    ctx.output.setdefault("config", {}).setdefault("notes", []).append(line)


def _command_set(root, command: str) -> bool:
    """Whether the part's command is configured now (P3REQ-04: the
    specification's approval fills ``[commands]``). A configuration that
    does not load reads as not set: the part stays ``none``, and the next
    survey tries again."""
    from ...config import ConfigError, load

    try:
        config = load(root / ".factory" / "factory.toml")
        return bool(str(config.get("commands", command) or "").strip())
    except (ConfigError, OSError):
        return False


def _records(root, ctx):
    """The cycle's baseline record, when the cycle names one of the
    baseline's own names (D6: a locked frame whose cycle names a
    baseline). ``(name, record, error)``: ``error`` the read's fault."""
    from ..cycles import cycle_read

    if not ctx.frame.lock or not ctx.cycle:
        return None, None, ""
    record = cycle_read(ctx.root, ctx.cycle) or {}
    name = str(record.get("baseline", "") or "")
    if name not in ("ingest", "import"):
        return None, None, ""
    from ...gates.baseline import BaselineError, read

    try:
        return name, read(ctx.root, name), ""
    except BaselineError as exc:
        return name, None, str(exc)


def baseline_take(ctx) -> None:
    """D6, the survey row after ``settle``: every ``none`` part whose
    command is now set is taken at the record's head. A fault of the read
    or of the take is a line in ``config.notes`` (5.1), never silence; a
    take that has not answered is path D."""
    from . import Stop

    name, record, error = _records(ctx.root, ctx)
    if name is None:
        return
    if record is None:
        _note(ctx, error or f"the baseline {name} could not be read")
        return
    from ...gates.jobs import clamp_wait

    wait = clamp_wait(ctx.inv.wait) if ctx.inv is not None else 0
    retry = ctx.inv.retry_command() if ctx.inv is not None else ""
    from ...gates.baseline import PARTS, take_job

    wanted = [
        part_row.name for part_row in PARTS
        if (record.parts.get(part_row.name) is not None
            and record.parts.get(part_row.name).mode == "none"
            and _command_set(ctx.root, part_row.command))
    ]
    if not wanted:
        return
    # One take of the record: the job measures every part at the head, so
    # one call serves every wanted part (WR-survey-upkeep-15).
    answer = take_job(ctx.root, name, record.head, wait=max(int(wait), 0),
                      retry=retry)
    if str(answer.get("state", "")) == "pending":
        # The bare path-D object, as survey-build's gate-pending rows answer
        # it: the pending keys alone, never a merge into the survey's own
        # output (WR-survey-upkeep-C1-1).
        ctx.output = {"ok": True, "state": "pending", "retry": retry}
        raise Stop("", code=0)
    if not answer.get("ok"):
        _note(ctx, str(answer.get("error", "") or "")
              or f"the baseline {name}'s {' and '.join(wanted)} "
                 "did not measure")


def baseline_contracts(ctx) -> None:
    """D7, the checkpoint row after ``closure``: the project ingest's
    recovered contracts compared with the record's; different ids renew the
    record through ``BL.create(..., replace=True)`` — the one write, under
    ``baseline.lock`` and the approval guard, which rewrites a same-head
    record whose contracts differ (WR-survey-upkeep-5). Nothing is dropped
    outside the create: a kill mid-renewal leaves the stored record
    standing, and an approved specification is refused loudly. A fault is
    loud in ``ctx.errors`` (5.1); the parts read ``none`` again for D6 to
    take (5.2)."""
    if ctx.frame.workflow != "ingest" or ctx.subject:
        return
    from ..catalogue import entries as catalogue_entries
    from ..store import StoreRefused

    ids = frozenset(str(entry.id) for entry in catalogue_entries(ctx.root, "contract"))
    from ...gates.baseline import BaselineError, create, read

    try:
        record = read(ctx.root, "ingest")
    except BaselineError as exc:
        ctx.errors.append(f"the ingest baseline cannot be read: {exc}")
        return
    if record is None:
        return
    if frozenset(record.contracts) == ids:
        return
    try:
        create(ctx.root, "ingest", head=record.head, contracts=sorted(ids),
               replace=True)
    except StoreRefused as exc:
        ctx.errors.append(f"the ingest baseline could not be renewed: {exc}")
        return


from . import Row  # noqa: E402

ROWS = (
    Row("survey", "settle", "baseline_take", baseline_take),
    Row("checkpoint", "closure", "baseline_contracts", baseline_contracts),
)
