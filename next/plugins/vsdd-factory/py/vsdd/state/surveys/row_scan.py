"""Stages judged with no step record (plan widen/wave-3/survey-upkeep.md
3.8; RW S1f, promised to ``wf-spike-discover``; D9, D10).

The ``scan`` row serves a ``discover`` scan — a run with no subject and no
request: its ``register`` stage counts for the close (D8) when the run
holds final ``done`` records of the three scoring steps and every candidate
of the final ``done`` ``synthesize`` record is in the idea registry, by
:func:`vsdd.state.registers.idea_key` — never by the script's word (D9).
The row's twin runs at the checkpoint's ``stages``, the same judgment. The
``finding`` row serves a ``spike`` run: the stage is the ledger's entry,
which the runner's own commands wrote (D10); the script's summary is not
read.
"""

from __future__ import annotations

__all__: list[str] = []

_SCORES = ("score-product-owner", "score-architect", "score-adversary")
_SYNTHESIZE = "synthesize"


def final_done_records(root, run_id: str, names) -> dict:
    """The run's final ``done`` records whose ``-retry<n>``-cut step name is
    one of ``names``, keyed by the cut name (D1's walk: the highest attempt
    wins, the status must be ``done``). The walk is
    :func:`vsdd.state.steps.final_records`, the one walk
    ``done.final_stages`` reads too (WR-survey-upkeep-15)."""
    from ..steps import cut_retry, final_records

    wanted = set(names)
    out: dict[str, dict] = {}
    for name, record in final_records(root, run_id):
        if record.get("status", "") != "done":
            continue
        base = cut_retry(name)
        if base in wanted:
            out[base] = record
    return out


def _candidate_titles(record: dict) -> list:
    """The titles of the synthesize record's ``data.candidates``; the second
    answer is a fault line, when the data is not the shape the rule reads
    (5.1)."""
    data = record.get("data")
    if not isinstance(data, dict):
        return [], f"the {_SYNTHESIZE} record's candidates are not an object"
    candidates = data.get("candidates")
    if candidates is None:
        return [], ""
    if not isinstance(candidates, list):
        return [], f"the {_SYNTHESIZE} record's candidates are not a list"
    titles = []
    for one in candidates:
        title = one.get("title") if isinstance(one, dict) else one
        if not isinstance(title, str) or not title.strip():
            return [], "a candidate's title is not a title"
        titles.append(title)
    return titles, ""


def _register_judgment(root, run_id: str) -> tuple:
    """``(done, holds)``: whether ``register`` counts for the close, and the
    lines the close is held with (D9). A corrupt registry or ledger rises
    (5.1: the checkpoint answers ok false with the store's message)."""
    from ..registers import idea_key, ideas

    records = final_done_records(root, run_id, set(_SCORES) | {_SYNTHESIZE})
    missing = [name for name in _SCORES if name not in records]
    if missing or _SYNTHESIZE not in records:
        return False, []
    titles, fault = _candidate_titles(records[_SYNTHESIZE])
    if fault:
        return False, [fault]
    if not titles:
        return True, []  # no candidate: done
    keys = {idea_key(str(row["title"])) for row in ideas(root)}
    holds = [
        f'the scan\'s candidate "{title}" is not in the idea registry: '
        "run /vsdd-factory:discover again"
        for title in titles
        if idea_key(title.strip()) not in keys
    ]
    return not holds, holds


def _scan_stage(ctx) -> None:
    from .discover import mode

    if ctx.frame.workflow != "discover" or mode(ctx) != "scan":
        return  # an assessment run: the rule is not asked
    if not ctx.run_id:
        return
    done, holds = _register_judgment(ctx.root, ctx.run_id)
    if done:
        done_list = ctx.measured.setdefault("done", [])
        if "register" not in done_list:
            done_list.append("register")
    ctx.hold.extend(holds)


def _finding_stage(ctx) -> None:
    if ctx.frame.workflow != "spike" or not ctx.run_id:
        return
    from ..spikes import spikes_list

    entries = spikes_list(ctx.root)
    for entry in entries:
        if str(entry.get("run", "")) == ctx.run_id and entry.get("verdict"):
            _mark(ctx, "finding")
            return
        if entry.get("name"):  # a named spike: a session line of the run
            for line in entry.get("sessions") or []:
                if str((line or {}).get("run", "")) == ctx.run_id:
                    _mark(ctx, "finding")
                    return


def _mark(ctx, name: str) -> None:
    done = ctx.measured.setdefault("done", [])
    if name not in done:
        done.append(name)


from . import Row  # noqa: E402

ROWS = (
    Row("survey", "done", "scan", _scan_stage),
    Row("checkpoint", "stages", "scan", _scan_stage),
    Row("survey", "done", "spike_finding", _finding_stage),
    Row("checkpoint", "stages", "spike_finding", _finding_stage),
)
