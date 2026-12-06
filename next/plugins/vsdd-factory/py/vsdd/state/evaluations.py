"""The holdout evaluation file (records/holdout-evaluation.md,
topics/walled-findings.md; plan widen wave-2 verdicts-rest.md 3.4).

``.factory/holdout/evaluations/<cycle>/<unit>-<n>.json``, inside the holdout
wall, holds the run's holdout scores and the full form of every walled
finding; ``<unit>`` is the unit's key (``story.S-1.01``, ``wave.W-01``), so a
story's file lies under its story's claim and a wave's under the cycle's.
Only code writes it (``vsdd checkpoint`` calls
:func:`evaluation_write`). Write-once: a name that exists is never written
again, and a file whose content is already the newest one of its stem is not
rewritten. The cap is the ``[holdout-evaluation]`` row's ``max_bytes`` of the
artifacts table — one home, read, not retyped.
"""

from __future__ import annotations

from pathlib import Path

from .store import (
    StoreRefused,
    locked,
    read_record,
    root_of,
    safe_segment,
)

__all__ = []  # the facade lists only state-api names

#: The shipped ``[holdout-evaluation]`` row's ``max_bytes``; what the row says
#: is authoritative (``eval::cap_tie`` holds the two together).
EVALUATION_CAP = 24_000

EVALUATION_LOCK_WAIT = 2.0


def _evaluation_cap() -> int:
    """The artifacts table's ``max_bytes`` for the evaluation file. A broken
    table raises: 5.1 lists no fallback for it, and the row is shipped."""
    from ..policy import load as load_policy

    table = load_policy("artifacts")
    return table["holdout-evaluation"]["max_bytes"]


def evaluations_dir(root, cycle: str) -> Path:
    """``.factory/holdout/evaluations/<cycle>`` — inside the holdout wall."""
    return (
        root_of(root)
        / ".factory"
        / "holdout"
        / "evaluations"
        / safe_segment(cycle)
    )


def evaluation_write(
    project,
    *,
    cycle: str,
    workflow: str,
    subject: str,
    run: str,
    commit: str = "",
    seed: str = "",
) -> dict:
    """Collect the run's holdout scores and walled findings for one unit and
    write the evaluation file. Answers ``{written, path, walled, scores}``:
    ``written`` false with the newest file's ``path`` when that file already
    holds this content, and with ``""`` when there is nothing to write — no
    scores and no walled finding in the run's records. Refuses
    ``unsafe_id`` for a cycle or unit that is not a safe segment,
    ``over_cap`` over the row's ``max_bytes`` and ``StoreBusy`` when
    ``flush.lock`` is not had within two seconds; a file there that fails its
    schema raises ``StoreCorrupt``."""
    from ..schema import is_valid
    from .store import _registry, schema_of
    from .verdicts import (
        PERIMETERS,
        WORKFLOW_PERIMETER,
        is_walled,
        owner_of,
    )

    name = WORKFLOW_PERIMETER.get(workflow)
    if name is None:
        raise StoreRefused("bad_perimeter", f"no perimeter serves the workflow {workflow!r}")
    row = PERIMETERS[name]
    # The unit's key names the file (ORCH-782): ``story.<id>``, ``wave.<id>``,
    # as the claims' scope table and the identifiers table name it; a unit
    # with no subject keeps the workflow's name. A file an earlier version
    # wrote under the bare subject is not of this stem: left, never counted.
    stem = (f"{safe_segment(workflow)}.{safe_segment(subject)}" if subject
            else safe_segment(workflow))
    safe_cycle = safe_segment(cycle)

    scores_values: list = []
    symptoms: list = []
    walled: dict = {}
    walled_order: list = []
    scores_count = 0
    for record in _run_records(project, run, workflow, subject):
        status = record.get("status", "")
        data = record.get("data")
        method = str((record.get("step") or {}).get("method", "") or "")
        # R2: a scores record is one of the evaluator's, stored by the owner
        # of ``scores`` — the same owner test the verdict applies.
        if (
            row.scores
            and status == "done"
            and method == row.scores[0]
            and record.get("agent_type", "") == owner_of(method, row, row.scores)
        ):
            valid = isinstance(data, dict) and is_valid(
                data, schema_of("holdout-data"), _registry()
            )
            if valid:
                scores_values.extend(data.get("scores") or [])
                symptoms.extend(data.get("symptoms") or [])
                scores_count += 1
        if status != "done" or not isinstance(data, dict):
            continue
        agent_type = record.get("agent_type", "")
        for finding in data.get("findings") or []:
            if not isinstance(finding, dict):
                continue
            if is_walled(agent_type, finding):
                key = finding.get("key")
                if key not in walled:
                    walled_order.append(key)
                walled[key] = finding  # the last record holding a key wins
    walled_list = [walled[key] for key in walled_order]
    if not scores_values and not walled_list:
        return {"written": False, "path": "", "walled": [], "scores": 0}
    content = {
        "commit": str(commit),
        "seed": str(seed),
        "scores": scores_values,
        "symptoms": symptoms,
        "walled_findings": walled_list,
    }
    directory = evaluations_dir(root_of(project), safe_cycle)
    newest = _newest_of(directory, stem)
    if newest is not None:
        stored = read_record(newest, "holdout-evaluation")
        if stored == content:
            return {
                "written": False,
                "path": str(newest),
                "walled": list(walled_order),
                "scores": len(scores_values),
            }
    number = _next_number(directory, stem)
    path = directory / f"{stem}-{number}.json"
    text = _encoded(content)
    cap = _evaluation_cap()
    if len(text.encode("utf-8")) > cap:
        raise StoreRefused(
            "over_cap",
            f"the evaluation of {subject or workflow!r} is {len(text.encode('utf-8'))} bytes,"
            f" over the {cap} the evaluation file holds",
        )
    from .store import write_record

    with locked(project, "flush.lock", wait=EVALUATION_LOCK_WAIT):
        # Numbered and written under the store's lock (5.2), and the name is
        # always free: one more than every number there (5.3).
        number = _next_number(directory, stem)
        path = directory / f"{stem}-{number}.json"
        write_record(path, content, cap=cap, schema="holdout-evaluation")
    return {
        "written": True,
        "path": str(path),
        "walled": list(walled_order),
        "scores": len(scores_values),
    }


def _run_records(project, run: str, workflow: str, subject: str) -> list:
    from . import steps

    return steps.steps_list(project, run_id=run, workflow=workflow, subject=subject)


def _encoded(content: dict) -> str:
    import json

    return json.dumps(content, ensure_ascii=False, sort_keys=True, indent=1)


def _newest_of(directory: Path, stem: str) -> Path | None:
    """The highest-numbered file of the stem, or ``None``."""
    highest: tuple[int, Path] | None = None
    for path in directory.glob(f"{stem}-*.json"):
        digits = path.stem[len(stem) + 1 :]
        if not digits.isdigit():
            continue
        number = int(digits)
        if highest is None or number > highest[0]:
            highest = (number, path)
    return highest[1] if highest else None


def _next_number(directory: Path, stem: str) -> int:
    """One above every number in a name ``<stem>-<n>.json`` there, 1 for
    none; a stray name is ignored."""
    highest = 0
    for path in directory.glob(f"{stem}-*.json"):
        digits = path.stem[len(stem) + 1 :]
        if digits.isdigit() and int(digits) > highest:
            highest = int(digits)
    return highest + 1
