"""The frame package's lint (WR-survey-plan-19): a broad ``except
Exception`` in ``vsdd/state/surveys/`` stands only in the reasoned places
of the allow-list — the entry-point boundaries, the never-raise contracts
and the advisory answers. Everywhere else the stores' typed errors rise.

Adding a broad handler means adding a reasoned entry here; the test fails
on a new site, on a fuller site and on a stale entry alike."""

from __future__ import annotations

import ast
from pathlib import Path

from vsdd.state import surveys

PACKAGE_DIR = Path(surveys.__file__).resolve().parent

#: ``(file, function)`` -> (how many broad handlers it may hold, why).
ALLOWED: dict[tuple[str, str], tuple[int, str]] = {
    ("row_release.py", "published"): (
        1,
        "an unreadable release closure is no release published: the command "
        "is asked and the close rule keeps the cycle open (wf-release 5.1)",
    ),
    ("row_release.py", "facts_row"): (
        1,
        "the facts ride a best-effort frame: a faulting attachment is a "
        "config note, the survey still answers (wf-release 5.1)",
    ),
    ("row_release.py", "published_row"): (
        1,
        "a row that raises would cost the release its lock; an unreadable "
        "closure leaves assess's decision standing (wf-release 5.1)",
    ),
    ("row_release.py", "facts"): (
        1,
        "a source that does not read is an empty list named in "
        "not_measured, never a broken survey (wf-release 5.1)",
    ),
    ("push_rows.py", "push_rows"): (
        3,
        "the story checkpoint's push step never raises (plan widen/wave-2/"
        "survey-story.md 3.2): the step's fault, a faulting table read and "
        "each row's fault are the returned error text, named",
    ),
    ("__init__.py", "run_survey"): (
        2,
        "the entry-point boundary: any fault after the lock is path H (5.1), "
        "and the release on a checked end is best-effort",
    ),
    ("__init__.py", "run_checkpoint"): (
        2,
        "the entry-point boundary mapped to ok false with the lock released "
        "(5.1), and the release whose fault reaches the error "
        "(WR-survey-plan-15)",
    ),
    ("__init__.py", "_run_rows"): (
        1,
        "a push row's fault is the named text in the answer's error, never "
        "a broken checkpoint (the story body's push contract, "
        "WR-records-locks-6; WR-survey-build-7)",
    ),
    ("steps.py", "checkpoint_run"): (
        1,
        "an unreadable run record is the dispatcher's refusal naming the file",
    ),
    ("steps.py", "checkpoint_release"): (
        2,
        "the release is best-effort with LOUD notes either way (3.2's last row)",
    ),
    ("steps.py", "release_quietly"): (
        2,
        "never raises by contract: the fault path's release must not mask "
        "the fault it cleans up after",
    ),
    ("steps.py", "route_next"): (
        1,
        "the next-step answer is advisory; a fault answers 'could not be "
        "computed' instead of breaking the command",
    ),
    ("steps.py", "open_cycles"): (
        1,
        "a corrupt cycle record is reported loudly by the precondition row "
        "that reads it first",
    ),
    ("steps.py", "_head"): (
        1,
        "the answer's head is advisory; an uncomputable head is empty",
    ),
    ("steps.py", "accepted"): (
        1,
        "an unparseable ADR side file is not an accepted ADR of the "
        "specification",
    ),
    ("steps.py", "_closed_status"): (
        1,
        "an ended run answers from the closures; an unreadable decision is "
        "conservatively needs_human",
    ),
    ("steps.py", "_decision_reading"): (
        1,
        "the one-reading rule's read of a decision the checkpoint opened "
        "(ORCH-1363): a reading that cannot be taken counts as open, so "
        "the base's answer stands; the rule re-orders a coherent answer "
        "and moves nothing it could not read",
    ),
    ("steps.py", "_reconcile_requests"): (
        1,
        "a surprise after the close is a checked Stop, a store refusal a "
        "note (5.1)",
    ),
    ("steps.py", "_prune_standing"): (
        1,
        "a surprise after the close is a checked Stop, a store refusal a "
        "note (5.1)",
    ),
    ("notify.py", "notify"): (
        2,
        "notify never raises (3.5): a failure is the notify.failed event",
    ),
    ("notify.py", "_events_dir"): (
        1,
        "resolving the events directory guards against a silent worker "
        "(WR-survey-plan-19); a fault here is the loud notify.failed",
    ),
    ("notify.py", "_packet_path"): (
        1,
        "a packet path that cannot be built is empty, and notify still "
        "sends the event",
    ),
    ("notify.py", "_failed"): (
        2,
        "the failure logger itself must not raise (notify never raises); "
        "the default events location stands in when the resolver faults "
        "(WR-survey-plan-19)",
    ),
    ("notify_worker.py", "_log"): (
        1,
        "the detached worker must not crash on a logging fault",
    ),
    ("packet.py", "_asked_rows"): (
        1,
        "a packet row's fault becomes its named line, never a broken packet "
        "(5.1's row)",
    ),
    ("packet.py", "_picked_blocked_record"): (
        1,
        "a blocked step record that cannot be read gives no pick to either "
        "of its readers: for the printed step _blocked_step leaves the "
        "packet to the detail's own words, the record read advisory "
        "(ORCH-166, 5.1); asked whether the wave's stuck packet names a "
        "story's step, _names_story_step answers no, so the packet says no "
        "task hears a retry's note and a direct's stands in the wave's "
        "review tasks alone; nothing reports the unreadable record at this "
        "place (ORCH-1486, ORCH-2726; the named limit's third order, "
        "ORCH-2728)",
    ),
    ("brief.py", "_next"): (
        1,
        "the route in the brief result is advisory",
    ),
    ("ingest.py", "_inventory"): (
        1,
        "the inventory is display-only; git absent means no inventory",
    ),
    ("plan.py", "checkpoint_closure"): (
        1,
        "a surprise settling the amendment request is a checked Stop, a "
        "store refusal a note (5.1)",
    ),
    ("row_spikes.py", "spike_prune"): (
        1,
        "the retention repair's fault is swallowed on purpose: nothing is "
        "returned or logged, and `vsdd status` measures the leftover "
        "(survey-upkeep 3.2, 5.1; the one broad catch)",
    ),
    ("row_hand_commits.py", "_notice"): (
        1,
        "the survey's hand-commit notice is the unit's one broad except "
        "(hand-commits-1 5.1): whatever rises, the survey's answer is the "
        "base's and the record says why",
    ),
    ("feature.py", "survey_request"): (
        1,
        "the read that chooses the queue's sentence moves no answer "
        "(ORCH-2307, ORCH-2379): where it cannot be made — a store that "
        "does not parse, any error the reader raises — the queue answers "
        "the sentence it answered before the unit, and no error of that "
        "read reaches the person",
    ),
}


def test_broad_handlers_are_only_in_the_reasoned_places():
    violations: list[str] = []
    stale: list[str] = []
    seen: set[tuple[str, str]] = set()
    for path in sorted(PACKAGE_DIR.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        funcs = [
            node for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]
        counted: dict[str, int] = {}
        for node in ast.walk(tree):
            if not isinstance(node, ast.ExceptHandler):
                continue
            if not _is_broad(node.type):
                continue
            fn = next(
                (f.name for f in funcs if f.lineno <= node.lineno <= f.end_lineno),
                "?",
            )
            counted[fn] = counted.get(fn, 0) + 1
        for fn, count in counted.items():
            key = (path.name, fn)
            seen.add(key)
            if key not in ALLOWED:
                violations.append(f"{path.name}:{fn} has a broad except Exception")
            elif ALLOWED[key][0] < count:
                violations.append(
                    f"{path.name}:{fn} holds {count} broad handlers, "
                    f"{ALLOWED[key][0]} reasoned"
                )
    for key in ALLOWED:
        if key not in seen:
            stale.append(f"{key[0]}:{key[1]}")
    assert not violations, violations
    assert not stale, f"stale allow-list entries: {stale}"


def _is_broad(type_node) -> bool:
    if isinstance(type_node, ast.Name):
        return type_node.id in ("Exception", "BaseException")
    if isinstance(type_node, ast.Attribute):
        return type_node.attr in ("Exception", "BaseException")
    return False
