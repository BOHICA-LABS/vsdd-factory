"""P3REQ-02 part 4 as code: the check that the red gate's JUnit evidence
reads (plan 3.5; RD 3.2, WG6-duties-10).

Over the stories of every cycle (``PL.stories_of``), ``harness`` is those of
kind ``chore`` whose resolved implement method is ``READINESS["harness"]``,
each with the ``delivery.merged_sha`` of its story closure
(``CY.closure_read``); ``reds`` is, for each story of kind ``feature`` or
``fix``, the ``red.*.json`` of highest ``seq`` under ``kept/evidence/<id>/``
where one stands. The check passes when ``reds`` is not empty, each red
``passed`` with a non-empty ``tests`` read from the report alone, ``harness``
is not empty, and each harness ``merged_sha`` is an ancestor of each red
``sha``. A ``ci`` chore -- which P-ORDER may deliver after the fix -- and a
chore's own red are in neither set. Nothing kept, no harness chore, one not
delivered, an unreadable story file or record, an unknown commit: ``ok``
false, "not measurable: <what>". A run that ended ``stopped`` and holds no
red is ``not reached`` and not counted (ORCH-301).

The check is enforceable and counted; the brownfield bare proof's run
(``C brown-bare``) carries it beside ``origin_driver``. Its assertions,
where a run of the proof is judged, are ``proof-brown``'s (wave 7).
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

#: The story kinds whose red the check reads.
RED_KINDS = ("feature", "fix")


def check_fix_red_reads_junit(run_dir, state: str = "") -> object:
    """One ``PB.Result``, name ``fix_red_reads_junit``, group
    ``enforceable``, counted.

    A run that ended ``stopped`` and holds no red of a ``feature`` or a
    ``fix`` story never reached the check (ORCH-301): it is recorded
    ``counted: false`` with the text ``not reached: <what>``. A run that
    ended ``done``, and any run that holds a red, keeps the check counted,
    failed where it is not measurable."""
    from tests.e2e.probe import Result

    try:
        ok, text, red_found = _measure(Path(run_dir))
    except Exception as exc:  # never raises over its own input (D12)
        ok, red_found = False, True
        text = f"not measurable: {type(exc).__name__}: {exc}"
    if not red_found and str(state) == "stopped":
        return Result("fix_red_reads_junit", "enforceable", False,
                      "not reached: " + text.removeprefix("not measurable: "),
                      counted=False)
    return Result("fix_red_reads_junit", "enforceable", ok, text, counted=True)


def _measure(run_dir: Path) -> tuple[bool, str, bool]:
    """``(ok, text, red_found)``: ``red_found`` is false only where no red
    of a ``feature`` or a ``fix`` story stands under ``kept/evidence`` --
    the case ORCH-301's not-reached rule reads. It is decided FIRST, from
    a scan over every story of kind ``feature`` or ``fix``, before any
    early return: an undelivered harness chore must not read as a red
    where none stands (ORCH-301)."""
    kept = run_dir / "kept" / "evidence"
    if not kept.is_dir() or not any(kept.iterdir()):
        return False, "not measurable: no evidence is kept", False
    project = Path(run_dir) / "project"
    # ORCH-301: the scan that decides red_found runs to the end, whatever
    # harness chorology stands -- a story of no kind, an undelivered
    # chore, an unreadable closure never make a red.
    red_found = False
    for _, story, meta, readable in _stories(project):
        kind = str((meta or {}).get("kind", ""))
        if kind in RED_KINDS and readable \
                and _latest_red(kept / str(story["id"])) is not None:
            red_found = True
            break
    harness, reds = [], []
    for cycle, story, meta, readable in _stories(project):
        if not readable:
            return False, f"not measurable: the story file {story['rel']} does not read", \
                red_found
        kind = str(meta.get("kind", ""))
        ident = story["id"]
        if kind == "chore":
            from vsdd.gates.planlib import READINESS, impl_method

            if impl_method(meta) == READINESS["harness"]:
                record = _closure(project, cycle, ident)
                if record is None:
                    return False, \
                        f"not measurable: the story {ident} is not delivered", red_found
                merged = str((record.get("delivery") or {}).get("merged_sha") or "")
                if not merged:
                    return False, \
                        f"not measurable: the story {ident} names no delivered merge", \
                        red_found
                harness.append({"id": ident, "merged_sha": merged})
        elif kind in RED_KINDS:
            red = _latest_red(kept / ident)
            if red is None:
                continue
            if red.get("_unreadable"):
                return False, "not measurable: the record of a red does not read", \
                    red_found
            reds.append({"id": ident, "red": red})
    if not harness:
        return False, "not measurable: the cycle holds no delivered harness chore", \
            red_found
    if not reds:
        return False, "not measurable: no story holds a red", red_found
    for one in reds:
        red = one["red"]
        if not red.get("passed"):
            return False, f"the red of {one['id']} failed", red_found
        if not red.get("tests"):
            return False, f"the red of {one['id']} names no test", red_found
    for one in reds:
        for held in harness:
            if not _ancestor(project, held["merged_sha"], str(one["red"].get("sha", ""))):
                return False, (
                    f"the harness chore {held['id']} merged at "
                    f"{held['merged_sha'][:12]}, not an ancestor of the red of "
                    f"{one['id']} at {str(one['red'].get('sha', ''))[:12]}"
                ), red_found
    return True, (
        f"{len(reds)} red(s), each passed with its tests, on "
        f"{len(harness)} delivered harness chore(s)"
    ), red_found


def _stories(project: Path):
    from vsdd.gates.planlib import stories_of

    for cycle in _cycles(project):
        for story in stories_of(project, cycle):
            yield cycle, story, story.get("meta") or {}, story.get("readable", False)


def _cycles(project: Path) -> list[str]:
    from vsdd.state.cycles import cycles_dir

    directory = cycles_dir(project)
    if not directory.is_dir():
        return []
    return sorted(
        entry.name for entry in directory.iterdir() if (entry / "cycle.json").is_file()
    )


def _closure(project: Path, cycle: str, story: str) -> dict | None:
    from vsdd.state.cycles import closure_read

    try:
        record = closure_read(project, cycle, "story", story)
    except Exception:
        return None
    if record is None:
        return None
    if str(record.get("state", "")) != "closed":
        return None
    return record


def _latest_red(directory: Path) -> dict | None:
    """The ``red.*.json`` of highest ``seq`` where one stands."""
    if not directory.is_dir():
        return None
    records = []
    for path in directory.glob("red.*.json"):
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {"_unreadable": True}
        if isinstance(record, dict):
            records.append((int(record.get("seq") or 0), path.name, record))
    if not records:
        return None
    records.sort(key=lambda row: (row[0], row[1]))
    return records[-1][2]


def _ancestor(project: Path, left: str, right: str) -> bool:
    """Whether ``left`` is an ancestor of ``right``; an unknown commit is
    not measurable."""
    for sha in (left, right):
        done = subprocess.run(
            ["git", "rev-parse", "--verify", "--quiet", f"{sha}^{{commit}}"],
            cwd=project, capture_output=True, text=True,
        )
        if done.returncode != 0:
            raise ValueError(f"the commit {sha[:12]} is unknown")
    done = subprocess.run(
        ["git", "merge-base", "--is-ancestor", left, right],
        cwd=project, capture_output=True, text=True,
    )
    return done.returncode == 0
