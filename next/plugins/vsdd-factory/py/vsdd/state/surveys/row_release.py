"""The release frame's two rows (plan widen/wave-5 wf-release.md 3.5): the
facts the retrospective's task carries, gathered by the survey row, and the
checkpoint row by which a published release closes its cycle (WREL-1).

Both rows return at once in any frame but ``release`` and never raise. The
release frame itself is ``survey-build``'s: this module holds only rows, so
it imports nothing at module level but :class:`~vsdd.state.surveys.Row`.
"""

from __future__ import annotations

from . import Row

__all__ = ["ROWS"]

#: The five sources a fact list comes from, in the order the task names
#: them; a source that did not read is named in ``not_measured``.
_SOURCES = ("perimeters", "runs", "spikes", "decisions", "failures")


def _count(value) -> int | None:
    """A count of the facts' grammar: an integer of 0 or more."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if value < 0:
        return None
    return value


def _perimeters(root, cycle: str) -> list[dict]:
    """The cycle's closure verdicts, by perimeter (a closure with no usable
    verdict is not a row of any perimeter). A closure of a later
    verification loop rounds over its per-loop verdicts; every other count
    is the top verdict's (ORCH-2398)."""
    from ..cycles import closures_list

    rows: dict[str, dict] = {}
    for record in closures_list(root, cycle):
        verdict = record.get("verdict") if isinstance(record, dict) else None
        if not isinstance(verdict, dict):
            continue
        name = verdict.get("perimeter")
        if not isinstance(name, str) or not name:
            raise ValueError("a closure verdict carries no string perimeter")
        counts = {
            "units": 1,
            "passes": _count(verdict.get("passes")),
            "rounds": _count(verdict.get("rounds_used")),
            "converged": 1 if verdict.get("outcome") == "converged" else 0,
            "open": 0 if verdict.get("outcome") == "converged" else 1,
            "advisory": _count(verdict.get("advisory")),
            "dismissed": _count(verdict.get("dismissed")),
            "waived": _count(verdict.get("waived")),
        }
        # a closure that carries a per-loop verdict map — a verification of
        # a later loop of its cycle (ORCH-1364) — rounds over its loops;
        # the passes and every other count stay the top verdict's (ORCH-2398)
        per_loop = record.get("verdicts")
        if isinstance(per_loop, dict) and per_loop:
            own = [one for one in per_loop.values() if isinstance(one, dict)]
            if own:
                summed = [_count(one.get("rounds_used")) for one in own]
                counts["rounds"] = (sum(summed)
                                    if all(value is not None
                                           for value in summed) else None)
        bad = [key for key, value in counts.items() if value is None]
        if bad:
            raise ValueError(f"a closure verdict count is unusable: {', '.join(sorted(bad))}")
        row = rows.get(name)
        if row is None:
            rows[name] = dict(perimeter=name, **counts)
        else:
            for key, value in counts.items():
                row[key] += value
    return [rows[name] for name in sorted(rows)]


def _run_records(root, cycle: str) -> list[dict]:
    from ..runs import runs_list

    records = []
    for record in runs_list(root):
        if isinstance(record, dict) and record.get("cycle", "") == cycle:
            records.append(record)
    return records


def _runs(root, cycle: str) -> list[dict]:
    counts: dict[str, int] = {}
    for record in _run_records(root, cycle):
        workflow = record.get("workflow", "")
        if not isinstance(workflow, str) or not workflow:
            raise ValueError("a run record carries no workflow name")
        counts[workflow] = counts.get(workflow, 0) + 1
    return [{"workflow": name, "count": counts[name]} for name in sorted(counts)]


def _spikes(root, cycle: str) -> list[dict]:
    from ..spikes import spikes_list

    run_ids = set()
    for record in _run_records(root, cycle):
        run_id = record.get("id", "")
        if isinstance(run_id, str) and run_id:
            run_ids.add(run_id)
    counts: dict[str, int] = {}
    for entry in spikes_list(root):
        if not isinstance(entry, dict):
            continue
        run = entry.get("run", "")
        if not (isinstance(run, str) and run and run in run_ids):
            continue
        verdict = entry.get("verdict", "")
        if not isinstance(verdict, str):
            raise ValueError("a spike ledger entry carries a verdict that is no string")
        counts[verdict] = counts.get(verdict, 0) + 1
    return [{"verdict": name, "count": counts[name]} for name in sorted(counts)]


def _decisions(root, cycle: str) -> list[dict]:
    from ..decisions import decisions_list

    counts: dict[str, int] = {}
    for _qualified, record in decisions_list(root, cycle=cycle):
        kind = record.get("kind", "") if isinstance(record, dict) else ""
        if not isinstance(kind, str) or not kind:
            raise ValueError("a decision record carries no kind")
        counts[kind] = counts.get(kind, 0) + 1
    return [{"kind": name, "count": counts[name]} for name in sorted(counts)]


def _failures(root, cycle: str) -> list[dict]:
    from ..steps import steps_list

    run_ids = [record.get("id", "") for record in _run_records(root, cycle)]
    counts: dict[str, int] = {}
    for run_id in run_ids:
        if not (isinstance(run_id, str) and run_id):
            continue
        for record in steps_list(root, run_id):
            if not isinstance(record, dict):
                continue
            if record.get("status", "") == "done":
                continue
            step = record.get("step") if isinstance(record.get("step"), dict) else {}
            workflow = step.get("workflow", "")
            if not isinstance(workflow, str) or not workflow:
                raise ValueError("a step record carries no workflow name")
            counts[workflow] = counts.get(workflow, 0) + 1
    return [{"workflow": name, "count": counts[name]} for name in sorted(counts)]


_READERS = {
    "perimeters": _perimeters,
    "runs": _runs,
    "spikes": _spikes,
    "decisions": _decisions,
    "failures": _failures,
}


def published(root, cycle: str) -> tuple[str, str]:
    """The top-level ``version`` and ``tag`` of the cycle's release closure
    when both are non-empty strings, else ``("", "")`` (RESOLUTIONS-hub.md
    P3): on them the ``release`` checkpoint closes the cycle."""
    try:
        from ..cycles import closure_read

        record = closure_read(root, cycle, "release")
        version = record.get("version", "") if isinstance(record, dict) else ""
        tag = record.get("tag", "") if isinstance(record, dict) else ""
        if isinstance(version, str) and version and isinstance(tag, str) and tag:
            return (version, tag)
    except Exception:
        pass
    return ("", "")


def facts(root, cycle: str, errors: dict | None = None) -> dict:
    """The cycle's measured facts, six keys on every path, each list sorted
    by its name; a source that does not read is an empty list, its name in
    ``not_measured`` (wf-release.md 5.1). When ``errors`` is a dict, each
    failing source's exception is carried out of this function under the
    source's name, so the row can put the reason in ``config.notes``."""
    out: dict[str, object] = {}
    not_measured: list[str] = []
    for name in _SOURCES:
        try:
            out[name] = _READERS[name](root, cycle)
        except Exception as exc:
            out[name] = []
            not_measured.append(name)
            if isinstance(errors, dict):
                errors[name] = exc
    out["not_measured"] = not_measured
    return out


def _note(config: dict, line: str) -> None:
    """One line onto ``config.notes``, keeping the notes the survey wrote."""
    notes = config.get("notes")
    config["notes"] = (list(notes) if isinstance(notes, list) else []) + [line]


def facts_row(ctx) -> None:
    """The survey row: under ``config.frame`` the answer carries ``released``
    (the release's ``version`` and ``tag``, empty until published, and
    ``day``, the release's day — the UTC day of the release decision's
    ``settled``, ``''`` where it holds none, read through the release gate's
    one home of the day, ORCH-1245) and ``retro``, the cycle's facts
    (WB-agents-analysis-4). A source of the facts that does not read leaves
    its line in ``config.notes`` (5.1)."""
    if ctx.frame.workflow != "release":
        return
    config = None
    try:
        config = ctx.output.get("config")
        if not isinstance(config, dict):
            config = {}
            ctx.output["config"] = config
            _note(config, "the release facts could not be attached: config was no object")
        frame = config.get("frame")
        if not isinstance(frame, dict):
            frame = {}
            config["frame"] = frame
        errors: dict[str, Exception] = {}
        version, tag = published(ctx.root, ctx.cycle)
        from ...gates.release import release_day

        frame["released"] = {"version": version, "tag": tag,
                             "day": release_day(ctx.root, ctx.cycle)}
        frame["retro"] = facts(ctx.root, ctx.cycle, errors)
        for name, error in errors.items():
            _note(config, f"the release facts: {name} did not read: {str(error)[:200]}")
    except Exception as exc:
        if isinstance(config, dict):
            _note(config, f"the release facts could not be attached: {str(exc)[:200]}")


def published_row(ctx) -> None:
    """The checkpoint row (WREL-1): in a ``release`` run whose release is
    published, the decision ``assess`` named is dropped, so ``decide`` asks
    the frame's close rule and the cycle closes."""
    if ctx.frame.workflow != "release":
        return
    try:
        assessed = getattr(ctx, "assessed", None)
        if not isinstance(assessed, dict):
            return
        version, tag = published(ctx.root, ctx.cycle)
        if version and tag:
            assessed["decision"] = None
    except Exception:
        pass


ROWS = (
    Row("survey", "answer", "release_facts", facts_row),
    Row("checkpoint", "assess", "release_published", published_row),
)
