"""The verdict rebuilt from a story's stored passes (topics/verdicts.md,
topics/evidence-lookup.md; plan step-4 verdicts.md, package G3).

``vsdd.state.verdict`` is the one flat name (state-api.md). Everything else
here is reached through the module: the convergence rule lives in
:mod:`vsdd.state.convergence`, and this module rebuilds the loop inputs from
the step records (``rebuild``) and replays them.

Nothing here grounds a finding (PL4-1): the stored ``grounded`` mark is
trusted (decision D5), because grounding ran once, when the result was
stored, and later fixes would unground the findings of early passes (VSA-07).
A step record that does not parse raises records' ``StoreCorrupt`` (D14):
skipping it could turn an open loop into a converged one.
"""

from __future__ import annotations

import importlib
import inspect
import re
from dataclasses import dataclass, field

from .steps import RETRY_SUFFIX

__all__ = ["verdict"]

_PLUGIN_PREFIX = "vsdd-factory:"

#: The review methods of the story perimeter: method to (owner, whether its
#: ``coverage`` accounts for the review items). Held to the roster by
#: ``test_review_methods_table``; no shipped table says it twice (decision D2).
REVIEW_METHODS = {
    "review-story-diff": ("adversary", True),
    "security-review": ("security-reviewer", False),
}

#: The arbiter's method and owner; a stored type owns it as
#: ``vsdd-factory:<owner>``.
ARBITER = ("arbitrate", "architect")

#: The fix method whose resolutions join first (decision D6).
FIX_FIRST = "test-fixes"

#: The data schema of the fix records: ``_classify``'s fall-through counts a
#: done record of no owned method by pass when its data validates against
#: this schema, under every row's ``fix`` mode (decision D6). The
#: step-results rule reads the name here, beside the review methods and the
#: arbiters of :data:`PERIMETERS`, when it demands the pass identity
#: (ORCH-31); no set of its names is typed twice.
FIX_DATA = "fix-data"

#: The retry suffix of the prelude's gated loop: attempt ``i`` above the first
#: is named ``<name>-retry<i - 1>`` (workflow-lib/prelude.js). One home of the
#: pattern, :data:`vsdd.state.steps.RETRY_SUFFIX`, read here and by
#: ``state/surveys/done.py`` and ``row_scan.py`` (widen-wf-spec-r4-C1-4,
#: WR-survey-upkeep-15).
_RETRY_SUFFIX = RETRY_SUFFIX


def _reviewer_of(name: str) -> str:
    """The reviewer of a review record: the step's name as the workflow first
    gave it — the prelude names a retry ``<name>-retry<n>``."""
    return _RETRY_SUFFIX.sub("", name)


def _retry_rank(name: str) -> int:
    """The ``n`` of a ``<name>-retry<n>`` step name, 0 for the bare name: the
    first half of a review record's rank, the attempt the second — the prelude
    restarts the attempt at 1 under each retry name."""
    matched = _RETRY_SUFFIX.search(name)
    return int(matched.group().removeprefix("-retry")) if matched else 0


# ------------------------------------------------------------ the perimeters --


@dataclass(frozen=True)
class Perimeter:
    """One row of the perimeter table (interface 3.2, plan widen wave-2
    verdicts-rest.md): which workflows it serves, the review methods with
    their owners and whether a method's ``coverage`` accounts for the items,
    the arbiter (``None`` at the specification), the loop-1 cap — a key of
    ``[convergence]`` or a number, with per-workflow overrides — and how the
    fix step is read. A measured row (wave, release) reads its rounds from
    :data:`ROUND_SOURCES` and builds holdout findings at its ``scope``."""

    name: str
    workflows: tuple[str, ...]
    methods: dict[str, tuple[str, bool]]
    arbiter: tuple[str, str] | None
    cap: object  # "passes" | "rounds" | int
    fix: str  # "gated" | "plain" | "implicit"
    cap_overrides: dict = field(default_factory=dict)
    measured: bool = False
    scores: tuple[str, str] = ()
    scope: str = ""


#: The five perimeters and their rows (interface 3.2). ``story`` keeps
#: ``REVIEW_METHODS`` and ``ARBITER`` and the gated fix as built.
PERIMETERS: dict[str, Perimeter] = {
    "story": Perimeter(
        name="story",
        workflows=("story",),
        methods=dict(REVIEW_METHODS),
        arbiter=ARBITER,
        cap="passes",
        fix="gated",
    ),
    "spec": Perimeter(
        name="spec",
        workflows=("spec", "feature", "ingest"),
        methods={
            "review-specs": ("adversary", True),
            "ui-review": ("ui-reviewer", False),
            "review-scenarios": ("scenario-reviewer", True),
        },
        arbiter=None,
        cap="passes",
        fix="plain",
        cap_overrides={"ingest": 2},
    ),
    "plan": Perimeter(
        name="plan",
        workflows=("plan",),
        methods={"review-stories": ("adversary", True)},
        arbiter=ARBITER,
        cap=2,
        fix="plain",
    ),
    "wave": Perimeter(
        name="wave",
        workflows=("wave",),
        methods={
            "review-wave": ("adversary", False),
            "security-review": ("security-reviewer", False),
            "ui-review": ("ui-reviewer", False),
        },
        arbiter=ARBITER,
        cap="rounds",
        fix="implicit",
        measured=True,
        scores=("holdout-eval", "holdout-evaluator"),
        scope="integration",
    ),
    "release": Perimeter(
        name="release",
        workflows=("verify", "multi"),
        methods={
            "review-system": ("adversary", False),
            "security-review": ("security-reviewer", False),
            "ui-review": ("ui-reviewer", False),
        },
        arbiter=ARBITER,
        cap="rounds",
        fix="implicit",
        measured=True,
        scores=("holdout-eval", "holdout-evaluator"),
        scope="system",
    ),
}

#: ``workflows`` inverted: one workflow names its perimeter.
WORKFLOW_PERIMETER: dict[str, str] = {
    workflow: name for name, row in PERIMETERS.items() for workflow in row.workflows
}

#: The loop-1 item sources, in join order (interface 3.3, N2): a perimeter's
#: items come from every row named for it, each
#: ``fn(project, workflow, subject) -> list[str] | None``, imported when read.
#: ``vsdd.gates.gate_spec.items`` and ``gate_plan.items`` are the N2 promise.
ITEM_SOURCES: list[tuple[str, str, str]] = [
    ("story", "vsdd.state.verdicts", "story_items"),
    ("spec", "vsdd.gates.gate_spec", "items"),
    ("plan", "vsdd.gates.gate_plan", "items"),
]

#: The measured-round sources of the measured rows (N1): the module and
#: function that read a wave's or a release's rounds.
ROUND_SOURCES: dict[str, tuple[str, str]] = {
    "wave": ("vsdd.gates.gate_wave", "review_rounds"),
    "release": ("vsdd.gates.gate_release", "review_rounds"),
}

_WAIVED_WALLED = re.compile(r"^walled:([0-9a-f]{12})$")


def _row_of(workflow: str) -> Perimeter:
    """The perimeter row a workflow is served by; ``bad_perimeter`` for a
    workflow of no row (interface 3.3)."""
    name = WORKFLOW_PERIMETER.get(workflow)
    if name is None:
        from .store import StoreRefused

        raise StoreRefused("bad_perimeter", f"no perimeter serves the workflow {workflow!r}")
    return PERIMETERS[name]

_EMPTY_VERDICT = {
    "perimeter": "story",
    "subject": "",
    "head": "",
    "passes": 0,
    "rounds_used": 0,
    "outcome": "failed",
    "reason": "no_result",
    "blocking": [],
    "advisory": [],
    "deferred": [],
    "dismissed": [],
    "coverage_missing": [],
}


def changed_files(project, since: str, head: str) -> list[str] | None:
    """The files changed between two commits, sorted — ``git diff --name-only
    --no-renames`` at the project root. ``None`` when git cannot say.

    The one definition of "the files changed" (VSA-03, PL4-7): the green
    gate's ``--since`` result and delivery call this and write none of their
    own. ``--no-renames`` so two callers cannot differ (decision D7): a
    renamed file is a deletion and an addition, and both names count.
    """
    from .gitrun import GitError, git
    from .store import root_of

    since, head = str(since or ""), str(head or "")
    if not since or not head:
        return None
    try:
        out = git(
            root_of(project),
            "-c",
            "core.quotePath=false",
            "diff",
            "--name-only",
            "-z",
            "--no-renames",
            since,
            head,
        )
    except GitError:
        return None
    return sorted(line for line in out.split("\0") if line)


# ------------------------------------------------------------- the rebuild ---


def _valid(data, schema: str) -> bool:
    from ..schema import is_valid
    from .store import _registry, schema_of

    return isinstance(data, dict) and is_valid(data, schema_of(schema), _registry())


def _owner_of(method: str, row: Perimeter | None = None, scores: tuple[str, str] = ()) -> str | None:
    """The stored ``agent_type`` that owns ``method``, or ``None`` for a
    method that is neither a review method of the row nor the arbiter's —
    and, when ``scores`` is the row's pair, the evaluator's owner (R2: a
    scores record carries the owner of ``scores``). One owner test for every
    record kind."""
    row = row or PERIMETERS["story"]
    if method in row.methods:
        return _PLUGIN_PREFIX + row.methods[method][0]
    if row.arbiter is not None and method == row.arbiter[0]:
        return _PLUGIN_PREFIX + row.arbiter[1]
    if scores and method == scores[0]:
        return _PLUGIN_PREFIX + scores[1]
    return None


#: The one owner test, read across module lines by the evaluation writer
#: (the one-home rule; the shape of ``steps.under_holdout``).
owner_of = _owner_of


def _classify(
    records,
    subject: str,
    *,
    workflows: tuple[str, ...] = ("story",),
    fix_mode: str = "gated",
    scores: tuple[str, str] = (),
    arbiter: tuple[str, str] | None = ARBITER,
) -> dict:
    """Rules 2 to 5 of the plan's rebuild: which records count, and why the
    rest do not. The winner of one ``(run, loop, pass, method, reviewer)`` —
    the reviewer being the step's name as the workflow first gave it, a retry
    ``<name>-retry<n>`` the same reviewer — is ranked by the retry first and
    the attempt second: a retry outranks the bare name, the highest attempt
    outranks the lower ones of one name (the prelude restarts the attempt at 1
    under each retry name); the loser is skipped with ``attempt``. A pass's
    review records are counted by reviewer, not by method: a spec pass
    dispatches one adversary a part under the one method (WB-wf-spec-1).
    ``workflows`` carries the perimeter's workflows (records of other
    workflows are unread); ``fix_mode`` is the row's fix kind; ``scores``,
    when given, collects the measured row's holdout score records."""
    reviews: dict = {}
    arbitrations: dict = {}
    fixes: dict = {}
    scores_found: dict = {}
    skipped: list = []
    walled: list = []
    first_index_of_run: dict = {}
    order = 0
    row = PERIMETERS[_row_name_of(workflows)]
    for index, record in enumerate(records):
        step = record.get("step") or {}
        if step.get("workflow") not in workflows or step.get("subject") != subject:
            continue
        run = str(step.get("run", "") or "")
        first_index_of_run.setdefault(run, order)
        order += 1
        _walled_from(record, walled)
        pass_no = step.get("pass")
        if not isinstance(pass_no, int) or isinstance(pass_no, bool) or pass_no < 1:
            continue  # without a pass nothing counts it, and nothing lists it
        loop_no = step.get("loop") or 1
        attempt = step.get("attempt", 0)
        method = str(step.get("method", "") or "")
        status = record.get("status", "")
        step_key = f"{step.get('name', '')}.{attempt}"

        owner = _owner_of(method, row, scores)
        if owner is not None and record.get("agent_type", "") != owner:
            skipped.append({"index": index, "run": run, "step": step_key, "why": "agent_type"})
            continue
        if method in row.methods:
            if status == "blocked":
                state = "blocked"
            elif status == "done":
                state = "ok" if _valid(record.get("data"), "review-data") else "invalid"
            else:
                continue  # any other status is ignored
            name = str(step.get("name", "") or "")
            key = (run, loop_no, pass_no, method, _reviewer_of(name))
            retry = _retry_rank(name)
            candidate = {
                "attempt": attempt,
                "retry": retry,
                "index": index,
                "step": step_key,
                "state": state,
                "data": record.get("data") or {},
                "method": method,
            }
            prior = reviews.get(key)
            if prior is None or (retry, attempt) > (prior["retry"], prior["attempt"]):
                if prior is not None:
                    skipped.append(
                        {"index": prior["index"], "run": run, "step": prior["step"], "why": "attempt"}
                    )
                reviews[key] = candidate
            else:
                skipped.append({"index": index, "run": run, "step": step_key, "why": "attempt"})
            continue
        if scores and method == scores[0]:
            # A scores record of the measured row (R2): done with valid
            # holdout-data; per run, loop, pass and step name the highest
            # attempt counts.
            if status == "blocked":
                state = "blocked"
            elif status == "done":
                state = "ok" if _valid(record.get("data"), "holdout-data") else "invalid"
            else:
                continue
            key = (run, loop_no, pass_no, step.get("name", ""))
            candidate = {
                "attempt": attempt,
                "index": index,
                "step": step_key,
                "state": state,
                "head": record.get("head", ""),
                "data": record.get("data") or {},
            }
            prior = scores_found.get(key)
            if prior is None or attempt > prior["attempt"]:
                if prior is not None:
                    skipped.append(
                        {"index": prior["index"], "run": run, "step": prior["step"], "why": "attempt"}
                    )
                scores_found[key] = candidate
            else:
                skipped.append({"index": index, "run": run, "step": step_key, "why": "attempt"})
            continue
        if arbiter is not None and method == arbiter[0]:
            if status != "done":
                continue
            if not _valid(record.get("data"), "ruling-data"):
                skipped.append({"index": index, "run": run, "step": step_key, "why": "data"})
                continue
            key = (run, loop_no)
            prior = arbitrations.get(key)
            if prior is None or attempt > prior["attempt"]:
                if prior is not None:
                    skipped.append(
                        {"index": prior["index"], "run": run, "step": prior["step"], "why": "attempt"}
                    )
                arbitrations[key] = {
                    "attempt": attempt,
                    "index": index,
                    "step": step_key,
                    "pass": pass_no,
                    "data": record.get("data") or {},
                }
            else:
                skipped.append({"index": index, "run": run, "step": step_key, "why": "attempt"})
            continue
        if status != "done":
            continue
        if not _valid(record.get("data"), "fix-data"):
            skipped.append({"index": index, "run": run, "step": step_key, "why": "data"})
            continue
        if fix_mode == "plain":
            # R4, plain: done, a pass, valid fix-data — no gate of its own.
            fixes.setdefault((run, loop_no, pass_no), []).append(
                {"method": method, "data": record.get("data") or {}}
            )
            continue
        head = record.get("head", "")
        if not any(
            isinstance(gate, dict) and gate.get("passed") is True and gate.get("sha", "") == head
            for gate in record.get("gates") or []
        ):
            skipped.append({"index": index, "run": run, "step": step_key, "why": "gate"})
            continue
        fixes.setdefault((run, loop_no, pass_no), []).append(
            {"method": method, "data": record.get("data") or {}}
        )
    skipped.sort(key=lambda entry: entry["index"])
    return {
        "reviews": reviews,
        "arbitrations": arbitrations,
        "fixes": fixes,
        "scores": scores_found,
        "skipped": skipped,
        "walled": walled,
        "first_index_of_run": first_index_of_run,
    }


def _row_name_of(workflows: tuple[str, ...]) -> str:
    """The perimeter name whose workflows this tuple is — the rows' own
    tuples are identified by identity, so a caller cannot pass a stranger."""
    for name, row in PERIMETERS.items():
        if row.workflows == tuple(workflows):
            return name
    return "story"


def _walled_from(record: dict, walled: list) -> None:
    """A walled finding is one returned by ``vsdd-factory:scenario-reviewer``
    or located under ``.factory/holdout/`` — whatever its key, the empty
    text included (ORCH-1191: the wall fails closed; a record that already
    stands with an empty key contributes it, and its walled key is the hash
    of the empty text). The predicate is :func:`is_walled`'s — one test, one
    definition. The key walls once here; two walled findings that share the
    empty key are each replaced by the one walled key they hash to, and
    neither leaves the list it stood in."""
    data = record.get("data")
    if not isinstance(data, dict) or record.get("status", "") != "done":
        return
    findings = data.get("findings")
    if not isinstance(findings, list):
        return
    agent_type = record.get("agent_type", "")
    for finding in findings:
        if not isinstance(finding, dict) or not is_walled(agent_type, finding):
            continue
        key = finding.get("key", "")
        if key not in walled:
            walled.append(key)


def _coverage_missing(items, winners, row=None) -> list:
    """Rule 7: the loop's items that no record of an accounting method marks
    ``checked`` or ``not_checkable`` (S5P-N9: only the lens that owns the
    items accounts for them)."""
    row = row or PERIMETERS["story"]
    accounted: set = set()
    for winner in winners:
        if not row.methods.get(winner["method"], ("", False))[1] or winner["state"] != "ok":
            continue
        for entry in winner["data"].get("coverage") or []:
            if entry.get("state") in ("checked", "not_checkable"):
                accounted.add(entry.get("item"))
    return [item for item in items if item not in accounted]


def _first_pass_head(groups) -> str | None:
    """The head of the loop's first pass: the one ``reviewed_sha`` its valid
    winners agree on; ``None`` when that first pass is not ok."""
    for pass_no in sorted({key[2] for key in groups}):
        winners = [groups[key] for key in groups if key[2] == pass_no and groups[key] is not None]
        blocked = any(w["state"] == "blocked" for w in winners)
        invalid = any(w["state"] == "invalid" for w in winners)
        valid = [w for w in winners if w["state"] == "ok"]
        heads = {str(w["data"].get("reviewed_sha", "")) for w in valid}
        if blocked or invalid or not valid or len(heads) != 1:
            return None
        return next(iter(heads))
    return None


def rebuild(
    records,
    *,
    subject: str,
    cap: int,
    waived,
    acs,
    changed,
    perimeter: str = "story",
    workflow: str = "",
    rounds=None,
    holdout=None,
    extra=None,
    hand=None,
) -> dict:
    """The pure core: the same result :func:`rebuilt` returns, from step
    records in stored order. ``changed(since, head)`` returns a list or
    ``None`` (plan step-4 verdicts.md 3.3, rules 1 to 9). ``perimeter`` names
    the row of :data:`PERIMETERS` the records are read as; ``workflow``, when
    given, must be one of the row's workflows. ``acs`` carries the loop-1
    items — ``None`` when they cannot be said, which makes the loop's passes
    not ok; ``rounds`` the measured rounds of N1 for a measured row;
    ``holdout`` the three thresholds. ``hand(head)`` answers the pass's hand
    items as ``(items | None, why)`` (T-ITEMS; plan widen/wave-6/
    hand-commits.md 3.4). ``problems`` is ``[]`` here: the whys
    of missing sources are the store layer's (:func:`rebuilt`)."""
    if perimeter not in PERIMETERS:
        from .store import StoreRefused

        raise StoreRefused("bad_perimeter", f"no perimeter named {perimeter!r}")
    row = PERIMETERS[perimeter]
    if workflow and workflow not in row.workflows:
        from .store import StoreRefused

        raise StoreRefused(
            "bad_perimeter", f"no perimeter serves the workflow {workflow!r} as {perimeter!r}"
        )
    classified = _classify(
        records,
        subject,
        workflows=row.workflows,
        fix_mode=row.fix,
        scores=row.scores,
        arbiter=row.arbiter,
    )
    return _rebuild(
        classified,
        subject=subject,
        cap=cap,
        waived=waived,
        acs=acs,
        changed=changed,
        row=row,
        rounds=rounds,
        holdout=holdout,
        extra=extra,
        hand=hand,
    )


def _waived_expanded(waived, walled_keys) -> list:
    """R1 of the waiver rule: an entry ``^walled:<12 hex>$`` also waives every
    walled finding key of the unit that hashes to it."""
    out = list(waived)
    for entry in waived:
        matched = _WAIVED_WALLED.match(str(entry))
        if not matched:
            continue
        for key in walled_keys:
            if key not in out and walled_key(key) == entry:
                out.append(key)
    return out


def _rebuild(classified, *, subject, cap, waived, acs, changed, row=None, rounds=None, holdout=None,
             extra=None, given=None, hand=None, loop=1):
    from .convergence import replay

    row = row or PERIMETERS["story"]
    measured = row.measured
    skipped = [
        {"run": entry["run"], "step": entry["step"], "why": entry["why"]}
        for entry in classified["skipped"]
    ]
    waived = _waived_expanded(waived, classified["walled"])
    empty = dict(_EMPTY_VERDICT, perimeter=row.name, subject=subject)
    loop_map: dict = {}
    for key in classified["reviews"]:
        loop_map.setdefault((key[0], key[1]), {})[key] = classified["reviews"][key]
    rounds_by_run: dict = {}
    if measured:
        for entry in rounds or []:
            run = str(entry.get("run", "") or "")
            try:
                round_no = int(entry.get("round", 0))
            except (TypeError, ValueError):
                round_no = 0
            if run and round_no >= 1:
                rounds_by_run.setdefault(run, {})[round_no] = entry
        # A measured row's passes exist for its rounds even where no review
        # record reached the store (a failed round has none to enrich it).
        # The rounds join the loop that is judged (ORCH-1364): they are the
        # judged loop's own entries, so they stand with the records of that
        # loop, and at the loop-1 judgments they stand where they always
        # stood.
        for run, rounds_here in rounds_by_run.items():
            groups = loop_map.setdefault((run, loop), {})
            for round_no in rounds_here:
                if not any(key[2] == round_no for key in groups):
                    groups[(run, 1, round_no, "__round__")] = None
    if not loop_map:
        return {
            "verdict": empty,
            "loops": [],
            "skipped": skipped,
            "chain": False,
            "passes_used": 0,
            "walled": classified["walled"],
            "problems": [],
        }
    first_of_run = classified["first_index_of_run"]
    ordered_loops = sorted(
        loop_map,
        key=lambda k: (first_of_run.get(k[0], 1 << 30), k[1]),
    )
    loops = []
    problems: list = []
    previous_head = None
    verdict = empty
    for loop_key in ordered_loops:
        run, loop_no = loop_key
        groups = loop_map[loop_key]
        first_pass_head = _first_pass_head(groups)
        if loop_no == loop:
            if measured:
                # R8: a measured row has no items — the script is handed
                # coverage_missing [] (decision D3).
                items: list | None = []
            else:
                items = None if acs is None else list(acs)
        else:
            # A later loop accounts for the files changed since the verdict of
            # the loop before it, at the head its own first pass reviewed;
            # not computable makes its passes not ok (rule 8, VSA-03).
            if previous_head is None or first_pass_head is None:
                items = None
            else:
                items = changed(previous_head, first_pass_head)
        used = 0
        if loop_no == loop:
            # Rule 9 with D4: the script arbitrates at the first pass where
            # ``used + pass`` reaches the cap, and the arbitration step's
            # identity carries that pass — so an arbitration record at pass
            # ``p`` replays with the figure the script was given,
            # ``max(0, cap - p)``. Without one, the judged loop's passes of
            # earlier runs only. The stored closure count is not a floor
            # here (S4R-verdicts-C1-1, S4R-verdicts-15): it cannot tell an
            # earlier run's passes from this run's own.
            arbitration = classified["arbitrations"].get(loop_key)
            if arbitration is not None and isinstance(arbitration.get("pass"), int):
                used = max(0, cap - arbitration["pass"])
            elif given and run in given:
                # S4R-verdicts-15: the figure the survey handed the script
                # for this run, recorded on the run record — rule 9's count
                # only for a run without it.
                used = given[run]
            else:
                used = len(
                    {
                        (pair_run, pass_no)
                        for (pair_run, pair_loop, pass_no, _method, _reviewer) in
                        classified["reviews"]
                        if pair_loop == loop
                        and first_of_run.get(pair_run, 0) < first_of_run.get(run, 0)
                    }
                )
        passes = []
        rounds_here = rounds_by_run.get(run) if measured else None
        score_keys = [
            key for key in classified["scores"] if key[0] == run and key[1] == loop_no
        ]
        pass_numbers = sorted({key[2] for key in groups})
        for pass_no in pass_numbers:
            winners = [groups[key] for key in groups if key[2] == pass_no]
            winners = [w for w in winners if w is not None]
            winners.sort(key=lambda w: list(row.methods).index(w["method"]))
            # A winner whose data is not review-data made its pass not ok; the
            # hold names it (ORCH-256 b), so it is listed beside the skipped
            # entries, with its own why.
            for w in winners:
                if w["state"] == "invalid":
                    skipped.append({"run": run, "step": w["step"], "why": "invalid"})
            blocked = any(w["state"] == "blocked" for w in winners)
            invalid = any(w["state"] == "invalid" for w in winners)
            valid = [w for w in winners if w["state"] == "ok"]
            heads = {str(w["data"].get("reviewed_sha", "")) for w in valid}
            round_entry = rounds_here.get(pass_no) if rounds_here else None
            if round_entry is not None:
                review = _measured_review(
                    classified,
                    row,
                    score_keys,
                    (run, loop_no, pass_no),
                    round_entry,
                    winners,
                    items,
                    subject,
                    holdout or {},
                    rounds_here or {},
                )
            elif measured:
                # R7: a pass takes the round with its run and number; none
                # answers not ok.
                review = {"ok": False}
            elif blocked:
                review = {"ok": False, "blocked": True}
            elif (
                bool(valid)
                and not blocked
                and not invalid
                and len(heads) == 1
                and items is not None
            ):
                findings: list = []
                checks: list = []
                for method in row.methods:
                    for winner in valid:
                        if winner["method"] == method:
                            findings.extend(winner["data"].get("findings") or [])
                            checks.extend(winner["data"].get("claim_checks") or [])
                review = {
                    "ok": True,
                    "head": next(iter(heads)),
                    "findings": findings,
                    "claim_checks": checks,
                    "coverage_missing": _coverage_missing(items, winners, row),
                }
            else:
                review = {"ok": False}
            if extra is not None and review.get("ok"):
                # F-ITEMS (D31-8, D11): the flag items are judged pass by
                # pass, a marker a fix adds asked about in that loop.
                review, flag_problem = _extra_review(
                    review, extra, loop_no, previous_head, winners
                )
                if flag_problem:
                    problems.append(flag_problem)
            if hand is not None and review.get("ok") and (
                round_entry is None or round_entry.get("passed")
            ):
                # T-ITEMS (D5, H3): the hand items are judged pass by pass,
                # in each round whose range holds the commit — a pass whose
                # round failed adds nothing, as the scripts do.
                review = _hand_review(review, hand, winners, problems)
            if round_entry is not None and not round_entry.get("passed"):
                # R7: the pass's own reviewer records are skipped when the
                # round they belong to failed.
                for winner in winners:
                    skipped.append(
                        {"run": run, "step": winner["step"], "why": "round_failed"}
                    )
            passes.append(
                {
                    "review": review,
                    "fix": _fix_of(classified, row, run, loop_no, pass_no, pass_numbers[-1]),
                }
            )
        ruling = classified["arbitrations"].get(loop_key)
        input_ = {
            "perimeter": row.name,
            "subject": subject,
            # The judged loop replays at the cap with its own count (ORCH-1364);
            # the loops before it replay as a judged loop's history replays,
            # held at 2, as every unjudged loop's replay was.
            "cap": cap if loop_no == loop else 2,
            "used": used if loop_no == loop else 0,
            "waived": list(waived),
            "arbiter": row.arbiter is not None,
            "passes": passes,
            "arbitration": (ruling or {}).get("data"),
        }
        verdict = replay(input_)
        loops.append({"run": run, "loop": loop_no, "input": input_, "verdict": verdict})
        previous_head = verdict.get("head", "") or None
    # The verdict is the judged loop's own (ORCH-1364): the loops before it
    # are the history the judged loop's verdict stands beside, whatever
    # order the records' first appearances gave the groups. At loop 1 the
    # last group's verdict is the verdict, as it always was.
    if loop != 1:
        for entry in reversed(loops):
            if entry["loop"] == loop:
                verdict = entry["verdict"]
                break
    return {
        "verdict": verdict,
        "loops": loops,
        "skipped": skipped,
        "chain": _chain(loops),
        "passes_used": len(
            {
                (pair_run, pass_no)
                for (pair_run, pair_loop, pass_no, _method, _reviewer) in
                classified["reviews"]
                if pair_loop == 1
            }
        ),
        "walled": classified["walled"],
        "problems": problems,
    }


def _hand_source(project, workflow: str, subject: str, row: str = "",
                 cycle: str = ""):
    """The hand items of one pass at its head (T-ITEMS, plan
    widen/wave-6/hand-commits.md 3.4): ``HC.review_items`` for this
    perimeter, answered once per head and remembered — the pass loop asks
    for the same head twice when a verdict is re-read. The row the closure
    serves rides on the callable: it is the row the ``no hand items``
    problem line names (3.4's ``<row>``, the perimeter, never the
    workflow). ``cycle`` names the cycle the verdict judges: a source that
    takes it is handed it by keyword (``_takes_cycle``) and reads the
    judged cycle's own closure (co-final-product-471-C1-3). At a hub no
    member's items are presented (T-ITEMS' ``unmeasured`` cell, HC-6): the
    callable answers ``([], "")``."""
    from .handcommits import at_hub
    from .store import root_of

    if at_hub(root_of(project)):
        def at_hub(head: str) -> tuple:
            return ([], "")

        return at_hub

    def hand(head: str) -> tuple:
        from .handcommits import review_items as hc_review_items

        key = str(head or "")
        if key not in items_by_head:
            if _takes_cycle(hc_review_items):
                items_by_head[key] = hc_review_items(
                    project, workflow, subject, key, cycle=cycle)
            else:
                items_by_head[key] = hc_review_items(
                    project, workflow, subject, key)
        return items_by_head[key]

    items_by_head: dict = {}
    hand.row = row or workflow
    return hand


def _hand_review(review, hand, winners, problems):
    """The pass's hand items (T-ITEMS, D5; plan widen/wave-6/hand-commits.md
    3.4): each item that no winner of the pass with state ``ok``, of any
    method, marks ``checked``, added to the pass's ``coverage_missing`` —
    the rule the shipped scripts apply. Items that cannot be said
    (``None``) make the pass not ok and say why: ``not_checkable`` accounts
    for none of them. Answers the review; a problem line goes to
    ``problems``."""
    items, why = hand(str(review.get("head", "") or ""))
    if items is None:
        problems.append(f"no hand items for {getattr(hand, 'row', '')}: {why}")
        return {"ok": False}
    covered: set = set()
    for winner in winners:
        if winner["state"] != "ok":
            continue
        for entry in winner["data"].get("coverage") or []:
            if entry.get("state") == "checked":
                covered.add(entry.get("item"))
    missing = [item for item in items if item not in covered]
    if not missing:
        return review
    built = dict(review)
    built["coverage_missing"] = list(review.get("coverage_missing") or []) + missing
    return built


def _extra_review(review, extra, loop_no, previous_head, winners):
    """The pass's flag items (F-ITEMS, plan widen/wave-3/flags-story.md 3.5):
    the items ``extra`` reads at the pass's head — ``since`` the head of the
    loop before, "" at loop 1 — that no review record of the pass marks
    ``checked``, added to the pass's ``coverage_missing``. ``not_checkable``
    does not account for one of these items (no other evidence covers what
    it asks). Answers ``(review, problem)``; a problem makes the pass not
    ok."""
    from ..flags.story_checks import FlagsUnmeasured

    since = previous_head or ""
    head = str(review.get("head", "") or "")
    try:
        items = extra(since, head)
    except FlagsUnmeasured as exc:  # the failure line, the pass not ok
        return {"ok": False}, f"the flag items cannot be said: {exc}"
    except Exception as exc:  # the items are owed, not free: a fault says so
        return {"ok": False}, f"the flag items cannot be said: {exc}"
    covered: set = set()
    for winner in winners:
        if winner["state"] != "ok":
            continue
        for entry in winner["data"].get("coverage") or []:
            if entry.get("state") == "checked":
                covered.add(entry.get("item"))
    missing = [item for item in items if item not in covered]
    if not missing:
        return review, None
    built = dict(review)
    built["coverage_missing"] = list(review.get("coverage_missing") or []) + missing
    return built, None


def _flag_extra(project, subject):
    """The ``extra`` callable of the story perimeter's rebuild: the flag
    items of one pass at its head (F-ITEMS)."""

    def extra(since: str, head: str) -> list:
        from ..flags.story_checks import review_items

        return review_items(project, subject, since=since, head=head)

    return extra


def _fix_of(classified, row, run, loop_no, pass_no, last_pass: int = 1):
    """R4: the fix entry of one pass. ``gated`` reads the pass's stored fix
    records as built; ``plain`` the same without a gate of its own — both
    from :func:`_classify`. ``implicit`` fixes nothing on record: a pass
    followed by another of its loop has ``{ok: True, resolutions: []}`` (the
    script claims every open finding fixed), the last has none."""
    if row.fix == "implicit":
        return {"ok": True, "resolutions": []} if pass_no != last_pass else None
    entries = classified["fixes"].get((run, loop_no, pass_no), [])
    resolutions: list = []
    for entry in sorted(entries, key=lambda e: (0 if e["method"] == FIX_FIRST else 1,)):
        resolutions.extend(entry["data"].get("resolutions") or [])
    return {"ok": True, "resolutions": resolutions} if entries else None


_ROUND_KEYS = ("run", "round", "sha", "passed", "findings", "needs", "batches", "holdout")


def _measured_review(classified, row, score_keys, pass_key, round_entry, winners, items, subject, holdout_cfg, rounds=None):
    """R7: the review of one measured pass, from its round and its stored
    records. ``score_keys`` are the pass's scores-record keys, run and loop
    already filtered. ``rounds`` is the run's round-entry map, number to
    entry: the earlier rounds of the loop, whose stored findings name the keys
    the measurement can resolve (ORCH-39)."""
    run, loop_no, pass_no = pass_key
    sha = str(round_entry.get("sha", "") or "")
    if not round_entry.get("passed"):
        # R7, and the wave script's own review step (`if (!g.passed) return
        # { ok: true, head: g.sha, findings: g.findings, ... }`): a failed
        # round gives the pass the round's findings and head, so the replay
        # judges them — its own reviewer records are skipped below. A failed
        # round that stores no finding answers not ok (the backstop of
        # co-final-product-516-r2): the verdict never reads converged over a
        # round that stands failed — the gate is run whole again, which
        # measures the failed check and stores its findings.
        stored = list(round_entry.get("findings") or [])
        if not stored:
            return {"ok": False}
        return {
            "ok": True,
            "head": sha,
            "findings": stored,
            "claim_checks": [],
            "coverage_missing": [],
        }
    needs = round_entry.get("needs") or {}
    first_method = next(iter(row.methods), None)
    wanted = [first_method] if first_method else []
    if needs.get("security"):
        wanted.append("security-review")
    if needs.get("ui"):
        wanted.append("ui-review")
    for method in wanted:
        if not any(w["method"] == method and w["state"] == "ok" for w in winners):
            return {"ok": False}
        for winner in winners:
            if winner["method"] == method and str(
                winner["data"].get("reviewed_sha", "")
            ) != sha:
                return {"ok": False}
    entries = [classified["scores"][key] for key in score_keys if key[2] == pass_no]
    blocked_or_invalid = [e for e in entries if e["state"] != "ok"]
    if len(entries) != int(round_entry.get("batches", 0)) or blocked_or_invalid:
        return {"ok": False}
    scores_values: list = []
    symptoms: list = []
    for entry in entries:
        data = entry["data"]
        if entry["head"] and sha and entry["head"] != sha:
            return {"ok": False}
        if data.get("reviewed_sha") and str(data["reviewed_sha"]) != sha:
            return {"ok": False}
        scores_values.extend(data.get("scores") or [])
        symptoms.extend(data.get("symptoms") or [])
    opts = dict(holdout_cfg)
    opts.update(round_entry.get("holdout") or {})
    opts["scope"] = row.scope
    opts["symptoms"] = symptoms
    from .convergence import holdout_findings

    findings: list = []
    checks: list = []
    for method in row.methods:
        for winner in winners:
            if winner["method"] == method:
                findings.extend(winner["data"].get("findings") or [])
                checks.extend(winner["data"].get("claim_checks") or [])
    findings.extend(holdout_findings(subject, scores_values, opts))
    # ORCH-39: the measurement is the confirmation of a claim on a finding a
    # measured check or a scenario score raised. A key the loop's earlier
    # rounds raised from measurement — claimed by the pass before, whose
    # implicit fix claims every open finding — and not raised again by this
    # round is resolved here, before the reviewers' own checks, whose word on
    # a key keeps theirs.
    raised = {str(one.get("key", "")) for one in findings}
    # ORCH-48: the one rule, taken from what holdout_findings measures. A
    # scenario counts as scored when its record says it ran; a holdout key is
    # resolved by a round that ran a scenario — a per-scenario key only when
    # its own scenario ran, a whole-sample key (:mean, :spread) when at
    # least one scenario ran. A round that lists a scenario without running
    # it measures nothing of it, and no mean is computed from an empty ran
    # set: such a claim stays open.
    scored = {str(one.get("scenario", "")) for one in scores_values if one.get("ran")}
    scored_holdout = int(round_entry.get("batches", 0)) >= 1

    def scenario_of(key: str) -> str:
        parts = key.split(":")
        if len(parts) >= 3 and parts[-1] in ("mean", "spread"):
            return parts[-1]  # a whole-sample key: any scenario that ran covers it
        return parts[1] if len(parts) > 1 else ""

    resolved: list = []
    for key in _measured_keys_before(classified, row, score_keys, pass_no, rounds or {}, subject, holdout_cfg):
        if key in raised or any(one["key"] == key for one in resolved):
            continue
        if key.startswith("holdout:"):
            if not scored_holdout:
                continue  # the round scored no scenario: nothing checked it
            pseudo = scenario_of(key) in ("mean", "spread")
            if not pseudo and scenario_of(key) not in scored:
                continue  # its scenario was not among what the round ran
            if pseudo and not scored:
                continue  # a whole-sample claim asks a scenario that ran
        resolved.append({"key": key, "outcome": "resolved"})
    return {
        "ok": True,
        "head": sha,
        "findings": findings,
        "claim_checks": resolved + checks,
        "coverage_missing": [],
    }


def _measured_keys_before(classified, row, score_keys, pass_no, rounds, subject, holdout_cfg):
    """The keys of the loop's earlier rounds that measurement raised
    (ORCH-39): the findings a failed round stored — a gate's own findings,
    never a reviewer's — and the holdout findings a passed round's scores
    built. Only these the measurement of a later passed round may resolve; a
    reviewer's finding is resolved by a reviewer alone. In the records the
    tool reads, these two channels are the whole of a measured raise."""
    from .convergence import holdout_findings

    keys: list = []
    for number, entry in sorted((rounds or {}).items()):
        if number >= pass_no:
            continue
        keys.extend(
            str(one.get("key", ""))
            for one in entry.get("findings") or []
            if isinstance(one, dict)
        )
        if not entry.get("passed"):
            continue  # a failed round's raise is its stored findings alone
        entries = [
            classified["scores"][key]
            for key in score_keys
            if key[2] == number and classified["scores"][key]["state"] == "ok"
        ]
        scores_values: list = []
        symptoms: list = []
        for data in (one["data"] for one in entries):
            scores_values.extend(data.get("scores") or [])
            symptoms.extend(data.get("symptoms") or [])
        opts = dict(holdout_cfg)
        opts.update(entry.get("holdout") or {})
        opts["scope"] = row.scope
        opts["symptoms"] = symptoms
        keys.extend(str(one["key"]) for one in holdout_findings(subject, scores_values, opts))
    return keys


def _chain(loops) -> bool:
    """Rule 9: true when, from the last loop back to the nearest loop 1, every
    verdict is converged."""
    for entry in reversed(loops):
        if entry["verdict"].get("outcome") != "converged":
            return False
        if entry["loop"] == 1:
            return True
    return False


# ------------------------------------------------------- the story's tools ---


def _story_tree(root, subject: str):
    """``.worktrees/<subject>/`` when it exists, else ``None``; ``None`` too
    for a subject that is no story id."""
    from . import worktrees
    from .store import StoreRefused

    try:
        tree = worktrees.story_path(root, subject)
    except (worktrees.WorktreeError, StoreRefused):
        return None
    return tree if (tree / ".git").exists() else None


def _patch_id(tree, base: str, head: str) -> str:
    from .gitrun import GitError
    from .store import StoreRefused

    if tree is None or not base or not head:
        return ""
    from .gate_evidence import patch_id

    try:
        return patch_id(tree, base, head)
    except (GitError, StoreRefused):
        return ""


def waivers(project, subject: str, key: str | None = None) -> list[str]:
    """The settled waivers for the story: from every approved ``finding``
    decision with the id ``finding.<subject>``, ``waive`` gives each word of
    ``values['key']`` and ``waive-coverage`` gives ``coverage:<at>:<item>``
    for each word of ``values['item']`` — ``<at>`` is ``key`` whenever the
    caller gives one, ``''`` included, and ``subject`` only where the caller
    gives none, as :func:`_waivers_named`'s docstring says (PL4-5: this one
    builder of ``waived``). ``key`` is the subject the verdict that counts
    the waivers is read at, where that is not ``subject`` — a judged frame's
    project run is read at the subject its records carry (``''``) while the
    person's waivers sit on ``finding.<waivers_from>`` — so the settled
    coverage word matches the verdict's own coverage keys (finding
    co-final-product-161-C2-3)."""
    return _waivers_named(project, subject, key=key)


def _waivers_named(project, subject: str, names=None,
                   key: str | None = None) -> list[str]:
    """The read :func:`waivers` makes — the approved ``finding.<subject>``
    decisions of every cycle's, or of the ``names`` of cycles only, in the
    same order either way (one body for both, PL4-5). ``key`` is the subject
    a ``waive-coverage`` word is formed at, the read subject the caller
    gives; it is ``subject`` where the caller gives none — the one home of
    the coverage key's form. The read subject may be ``''`` (a judged
    frame's project run), so a given ``key=None`` and a given ``key=''``
    read differently."""
    from .decisions import decisions_list

    wanted = f"finding.{subject}"
    at = subject if key is None else key
    out: list[str] = []
    if names is None:
        pairs = decisions_list(project, kind="finding")
    else:
        pairs = []
        for name in names:
            pairs.extend(decisions_list(project, cycle=name, kind="finding"))
    for _qualified, record in pairs:
        if record.get("id") != wanted or record.get("status") != "approved":
            continue
        choice = record.get("choice", "")
        values = record.get("values") or {}
        field = "key" if choice == "waive" else "item"
        for word in str(values.get(field, "")).split():
            item = word if choice == "waive" else f"coverage:{at}:{word}"
            if item and item not in out:
                out.append(item)
    return out


def waivers_in_cycle(project, subject: str, cycle: str,
                     key: str | None = None) -> list[str]:
    """The settled waivers the cycle the verdict judges may count (finding
    co-final-product-326-r3-C1-1: the read of another cycle's records ruled
    under (N1)'s rule): the approved ``finding.<subject>`` decisions of the
    judged cycle and of the closed cycles. A waiver settled in another cycle
    stands with that cycle while it is open — the judged cycle does not
    close over it — and speaks for the defect once that cycle has closed.
    ``key`` is the subject the coverage word is formed at (:func:`waivers`)."""
    from .cycles import cycles_open
    from .decisions import _cycle_names

    open_names = {str(record.get("id", "") or "") for record in cycles_open(project)}
    names = [name for name in _cycle_names(project)
             if name == cycle or name not in open_names]
    return _waivers_named(project, subject, names, key=key)


def walled_key(key) -> str:
    """The walled key of a finding key: ``walled:`` and the first 12 hex
    characters of the SHA-256 of the key's UTF-8 (topic walled-findings)."""
    import hashlib

    return f"walled:{hashlib.sha256(str(key).encode('utf-8')).hexdigest()[:12]}"


def is_walled(agent_type: str, finding) -> bool:
    """Whether a finding is walled: one returned by the
    ``vsdd-factory:scenario-reviewer``, or one whose location lies under
    ``.factory/holdout/`` — whatever its key, the empty text included
    (ORCH-1191: the wall fails closed; a record that already stands with an
    empty key answers its walled key, the hash of the empty text). One test
    with :func:`_walled_from`."""
    if not isinstance(finding, dict):
        return False
    if agent_type == _PLUGIN_PREFIX + "scenario-reviewer":
        return True
    from .steps import under_holdout

    location = finding.get("location") or {}
    path = location.get("path", "") if isinstance(location, dict) else ""
    return isinstance(path, str) and under_holdout(path)


def story_items(project, workflow: str, subject: str) -> list[str] | None:
    """The loop-1 items of the story row: the story's acceptance criteria,
    read from the artifact (decision D9). ``ArtifactError`` when the story
    file is gone, as built."""
    from .store import root_of

    return _story_acs(root_of(project), subject)


def items(project, workflow: str, subject: str) -> list[str] | None:
    """The loop-1 items of one unit (interface 3.3, R8; LAUNCH-NOTES [2]):
    the :data:`ITEM_SOURCES` rows of its perimeter, joined in list order —
    ``[]`` for a measured row, which has no items (the script is handed
    ``coverage_missing: []``). ``None`` — the passes cannot be ok — when the
    perimeter has no source, a source fails to import or answer, or answers
    ``None``. ``ArtifactError`` from the story row is raised, as built."""
    values, _problems = _items_from_sources(project, workflow, subject)
    return values


def _takes_cycle(function) -> bool:
    """Whether an items source takes the judged cycle (N2's optional fourth
    parameter): a source with a parameter named ``cycle`` takes it, and the
    cycle is passed by keyword (ORCH-1810); a source written before it keeps
    the three-parameter call, and its read stays the one open cycle's
    (fix-feature-close-packet-C2-1)."""
    try:
        return "cycle" in inspect.signature(function).parameters
    except (TypeError, ValueError):  # a callable without a readable signature
        return False


def _items_from_sources(project, workflow: str, subject: str, cycle: str = ""):
    """:func:`items` with the whys of a ``None`` answer beside it, for
    :func:`rebuilt`'s ``problems``. ``cycle`` names the cycle the verdict
    judges: a source that takes it reads the judged cycle, not the one open
    cycle (fix-feature-close-packet-C2-1)."""
    row = _row_of(workflow)
    problems: list = []
    joined: list = []
    matched = False
    from .artifacts import ArtifactError

    for perimeter_name, module_name, function_name in ITEM_SOURCES:
        if perimeter_name != row.name:
            continue
        matched = True
        try:
            module = importlib.import_module(module_name)
            function = getattr(module, function_name)
            if _takes_cycle(function):
                got = function(project, workflow, subject, cycle=cycle)
            else:
                got = function(project, workflow, subject)
        except ArtifactError:
            # The story row's error is the store's (as built): the story
            # file is gone. Another row's source that cannot read its
            # artifact is a problems line, like every other fault (5.1).
            if row.name == "story":
                raise
            problems.append(f"no items for {row.name}: {module_name}.{function_name} failed")
            continue
        except Exception as exc:  # noqa: BLE001 — the broad except of 5.1
            problems.append(f"no items for {row.name}: {module_name}.{function_name} failed: {exc}")
            continue
        if got is None:
            if row.name == "spec" and workflow == "ingest":
                # ORCH's settle for the ingest (WR-wf-ingest-C2-3): a
                # project still ingesting has no recovered specification
                # files for the spec gate's scope to name, so the ingest's
                # loop items are none — the recorded passes stand alone and
                # the script is handed ``coverage_missing: []``. The spec
                # and feature runs keep the problems line: a specification
                # with no readable items is no converged review.
                continue
            problems.append(
                f"no items for {row.name}: {module_name}.{function_name} returned nothing"
            )
            continue
        joined.extend(got)
    if not matched:
        if row.measured:
            # R8: a measured row has no items — not a missing source.
            return [], []
        problems.append(f"no items for {row.name}: no source")
        return None, problems
    if problems:
        return None, problems
    return joined, []


def _no_rounds(workflow: str, why: str) -> str:
    return f"no measured rounds for {_row_of(workflow).name}: {why}"


def _rounds_from_sources(project, workflow: str, subject: str,
                         cycle: str = ""):
    """The measured rounds of a measured row, read through
    :data:`ROUND_SOURCES` (N1); ``(rounds, problems)``. A source that is
    missing, raises or answers ``None``, and a round that lacks a key of the
    promise, is ``None`` with the why — the passes cannot be measured. The
    table is keyed by the row's name, not by the workflow: the release row
    serves both ``verify`` and ``multi``. ``cycle`` names the cycle the
    verdict judges: a source that takes it is handed it by keyword
    (``_takes_cycle``, as ``_items_from_sources`` serves the items sources)
    and reads the judged cycle's own closure; a source written to the
    two-parameter call keeps it, and with no cycle named every call is the
    one open cycle's read."""
    source = ROUND_SOURCES.get(_row_of(workflow).name)
    if source is None:
        return None, [_no_rounds(workflow, "no source")]
    module_name, function_name = source
    try:
        module = importlib.import_module(module_name)
        function = getattr(module, function_name)
        if _takes_cycle(function):
            got = function(project, subject, cycle=cycle)
        else:
            got = function(project, subject)
    except Exception as exc:  # noqa: BLE001 — the broad except of 5.1
        return None, [_no_rounds(workflow, str(exc))]
    if got is None:
        return None, [_no_rounds(workflow, "no rounds")]
    for entry in got:
        for key in _ROUND_KEYS:
            if key not in entry:
                return None, [_no_rounds(workflow, f"a round lacks {key}")]
    return list(got), []


def cap_of(project, workflow: str = "story") -> int:
    """The loop-1 cap of one workflow: the row's key of ``[convergence]`` or
    its own number, with the row's per-workflow overrides (``ingest`` 2)."""
    row = _row_of(workflow)
    if workflow in row.cap_overrides:
        return row.cap_overrides[workflow]
    from .store import root_of

    if isinstance(row.cap, int) and not isinstance(row.cap, bool):
        return row.cap
    return max(1, _config_value(root_of(project), "convergence", row.cap, 3))


def granted_rounds(rounds_used: int, cap: int) -> int:
    """The counter a run with a person's ``direct`` standing reports: a
    direct grants exactly one more round, so the count is capped at
    ``cap - 1`` and the granted pass fits the convergence arithmetic
    (P3OPS-09, plan survey-2.md 3.3; the wave's and verify's reading of a
    standing direct, ORCH-40). The one clamp: the story unit's
    ``build`` clamps by it too."""
    return min(rounds_used, max(cap - 1, 0))


def _config_value(root, section: str, key: str, default: int) -> int:
    from ..config import load

    config = load(root / ".factory" / "factory.toml")
    data = getattr(config, "data", config)
    value = (data.get(section) or {}).get(key, default)
    if isinstance(value, int) and not isinstance(value, bool) and value >= 1:
        return value
    return default


def _config_cap(root) -> int:
    """The story's loop-1 cap: ``convergence.passes`` — the one reader of
    that key, which ``story_unit._passes_cap`` calls."""
    return _config_value(root, "convergence", "passes", 3)


def _holdout_thresholds(root) -> dict:
    """The three thresholds of ``[holdout]``, as the survey hands them to the
    script (topic holdout-findings)."""
    from ..config import load

    config = load(root / ".factory" / "factory.toml")
    data = getattr(config, "data", config).get("holdout") or {}
    out: dict = {}
    for key in ("mean_min", "must_pass_min", "stddev_max"):
        if key in data:
            out[key] = data[key]
    return out


def passes_used(project, subject: str, *, workflow: str = "story",
                cycle: str = "") -> int:
    """The number of distinct ``(run, pass)`` pairs of loop 1 that hold a
    reviewer record, over every run. Where ``cycle`` names the cycle the
    verdict judges, the records of that cycle's runs alone are counted, as
    :func:`_compute` scopes them (the run record's own ``cycle`` is the one
    definition, ORCH-2018); with no cycle named every count is today's.
    The pairs are the judged loop's own (ORCH-1364): a second verification
    of a cycle runs at the loop the survey started and its passes are its
    own count — loop 1's pairs are the first verification's, and the loops
    of every workflow without a loop read as they always did."""
    from . import steps

    row = _row_of(workflow)
    records = steps.steps_list(project, workflow=workflow, subject=subject)
    if cycle:
        records, _kept_at, _skipped, _holds = _cycle_scope(project, records, cycle)
    classified = _classify(
        records,
        subject,
        workflows=row.workflows,
        fix_mode=row.fix,
        scores=row.scores,
        arbiter=row.arbiter,
    )
    loop = _judged_loop(project, workflow, cycle)
    return len(
        {
            (pair_run, pass_no)
            for (pair_run, pair_loop, pass_no, _method, _reviewer) in classified["reviews"]
            if pair_loop == loop
        }
    )


def _judged_loop(project, workflow: str, cycle: str = "") -> int:
    """The loop of the verification now judged (ORCH-1364): the verify
    closure's own ``loop``, which the verify survey stamps when a
    verification after a close begins a loop of its own. 1 without one —
    every closure written before the loop was carried, every workflow whose
    closure carries no loop, and every read a fault meets: the counts are
    then the loop-1 counts they always were."""
    if workflow != "verify":
        return 1
    from .cycles import closure_find, closure_read
    from .store import StoreError

    try:
        closure = (closure_read(project, cycle, "verify", "") if cycle
                   else closure_find(project, "verify", ""))
    except StoreError:
        return 1
    if not isinstance(closure, dict):
        return 1
    value = closure.get("loop", 1)
    if isinstance(value, int) and not isinstance(value, bool) and value >= 1:
        return value
    return 1


def _closure_rounds_used(project, subject: str, workflow: str = "story",
                         cycle: str = "") -> int:
    """The stored closure verdict's ``rounds_used`` (0 without one). With a
    cycle named, that cycle's stored closure alone (ORCH-2018). Of a
    closure whose verification runs a later loop (ORCH-1364), that loop's
    own stored verdict alone: the loops before it carried their counts, and
    the loop now judged begins at 0 until a pass of its own closes."""
    from .cycles import closure_find, closure_read

    closure = (closure_read(project, cycle, workflow, subject) if cycle
               else closure_find(project, workflow, subject))
    if closure is None:
        return 0
    loop = _judged_loop(project, workflow, cycle)
    stored = closure.get("verdict") or {}
    if loop != 1:
        per_loop = closure.get("verdicts")
        own = per_loop.get(str(loop)) if isinstance(per_loop, dict) else None
        if not isinstance(own, dict):
            return 0  # the judged loop has no verdict of its own yet
        stored = own
    value = stored.get("rounds_used")
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return value
    return 0


def rounds_used(project, subject: str, *, workflow: str = "story",
                cycle: str = "") -> int:
    """The largest of :func:`passes_used` (a round counts as a pass), the
    stored closure verdict's ``rounds_used``, each loop-1 verdict's
    ``rounds_used``, and a figure a survey recorded on a run record plus
    that run's own passes (S4R-verdicts-15: the count travels over a
    hand-off), so a clone with no run records never lowers it and a capped
    arbitration tells its extra pass. The figure the script is handed as
    ``used`` (decision D13, D4). Where ``cycle`` names the cycle the
    verdict judges, every term reads that cycle's own records and stored
    figures (ORCH-2018); with no cycle named every count is today's. Every
    term reads the loop the verification now judges alone (ORCH-1364): a
    second verification of a cycle begins at its own 0."""
    largest = max(
        passes_used(project, subject, workflow=workflow, cycle=cycle),
        _closure_rounds_used(project, subject, workflow, cycle),
        _given_plus_own(project, subject, workflow, cycle),
    )
    from .artifacts import ArtifactError

    loop = _judged_loop(project, workflow, cycle)
    try:
        _computed, rebuilt_ = _compute(project, subject, workflow, cycle=cycle,
                                       loop=loop)
    except ArtifactError:
        return largest
    if rebuilt_ is None:
        return largest
    for entry in rebuilt_["loops"]:
        if entry["loop"] != loop:
            continue
        value = entry["verdict"].get("rounds_used")
        if isinstance(value, int) and not isinstance(value, bool) and value > largest:
            largest = value
    return largest


def _rounds_given(project, subject: str) -> dict:
    """The figure each run record carries for ``subject`` (S4R-verdicts-15):
    ``{run id: the rounds_used the survey handed the script for it}``."""
    from .runs import runs_list
    from .store import root_of

    out: dict = {}
    for record in runs_list(root_of(project)):
        given = (record.get("rounds_given") or {}).get(subject) \
            if isinstance(record.get("rounds_given"), dict) else None
        if isinstance(given, int) and not isinstance(given, bool) and given > 0:
            out[str(record.get("id", ""))] = given
    return out


def _given_plus_own(project, subject: str, workflow: str, cycle: str = "") -> int:
    """The largest recorded figure plus that run's own loop-1 passes
    (S4R-verdicts-15's ``rounds_used`` half): a run whose survey recorded
    ``used`` replayed with it, its passes counted after, so the figure
    never drops when the records of the run before the hand-off are
    missing. With a cycle named, that cycle's runs alone (ORCH-2018)."""
    from .runs import runs_list
    from .steps import steps_list
    from .store import root_of

    root = root_of(project)
    row = _row_of(workflow)
    classified = _classify(
        steps_list(root, workflow=workflow, subject=subject), subject,
        workflows=row.workflows, fix_mode=row.fix, scores=row.scores,
        arbiter=row.arbiter,
    )
    per_run: dict = {}
    for key in classified["reviews"]:
        if key[1] == 1:
            per_run.setdefault(str(key[0]), set()).add(key[2])
    largest = 0
    for record in runs_list(root):
        if cycle and str(record.get("cycle", "")) != cycle:
            continue  # this unit's records, not another cycle's (ORCH-2018)
        given_map = record.get("rounds_given") or {}
        given = given_map.get(subject) if isinstance(given_map, dict) else None
        if not isinstance(given, int) or isinstance(given, bool) or given <= 0:
            continue
        own = per_run.get(str(record.get("id", "")), ())
        largest = max(largest, given + len(own))
    return largest


def _story_acs(root, subject: str) -> list[str]:
    """The story's acceptance criteria, read from the ``### AC-N`` headings
    outside code fences (decision D9). One reader with ``story_unit``'s, so
    the verdict's items and the unit's position cannot drift
    (``test_items_equal_unit_acs`` holds them together)."""
    from .artifacts import load_artifact
    from .story_unit import acs

    return acs(load_artifact(root, subject).body)


def _cycle_scope(project, records, cycle: str):
    """The reviewer records of the judged cycle's runs alone (ORCH-1906,
    rulings (N1) and (T2)): where ``cycle`` names the cycle the verdict
    judges, a record whose run record names another cycle is unread — named
    in the rebuilt read's skipped list with ``cycle`` — so a second cycle's
    later pass neither closes the judged cycle over its own blocking finding
    nor holds its clean one back. The one definition of which run belongs to
    which cycle is the run record's own ``cycle``. A record whose run record
    cannot be read or names no cycle reads as today where no run record of
    the store names another cycle than the judged one — the one-cycle world,
    the base's read; where one does, it never converges the judged cycle
    (ruling (N3)): it is held back, and its hold sentence names it. An
    id-less run record is no run's record: it names no cycle for the scope,
    and it does not make the store a several-cycle one. Returns the kept
    records, their places in ``records``, the skipped entries and the hold
    sentences."""
    from .runs import runs_list

    cycles: dict = {}
    another = False
    for record in runs_list(project):
        run_id = str(record.get("id", "") or "")
        named = str(record.get("cycle", "") or "")
        if not run_id:
            continue
        cycles[run_id] = named
        if named and named != cycle:
            another = True

    kept: list = []
    kept_at: list = []
    skipped: list = []
    holds: list = []
    for index, record in enumerate(records):
        step = record.get("step") or {}
        run_id = str(step.get("run", "") or "")
        named = cycles.get(run_id)
        if named == cycle or (not named and not another):
            # The run record names the judged cycle; or it cannot be read or
            # names no cycle and no other cycle stands in the store ((N3)):
            # read as today.
            kept.append(record)
            kept_at.append(index)
            continue
        key = f"{step.get('name', '')}.{step.get('attempt', 0)}"
        skipped.append({"index": index, "run": run_id, "step": key, "why": "cycle"})
        if not named:
            # Beside another cycle, a record whose run record cannot be read
            # or names no cycle never converges the judged cycle ((N3)): it
            # is held back, and its hold sentence names it.
            holds.append(
                "the verdict is held: the reviewer record "
                f"{key} of run {run_id} cannot be told to the judged cycle"
            )
    return kept, kept_at, skipped, holds


def _merge_skipped(classified_skipped, cycle_skipped, kept_at) -> list:
    """The rebuilt read's skipped entries in the records' order: _classify
    counts the kept records while the cycle scope counts the full record
    list, so a kept entry's index is translated back to its record's place
    before the two lists merge (finding co-final-product-326-r3-C1-2)."""
    if kept_at is not None:
        classified_skipped = [
            dict(entry, index=kept_at[entry["index"]])
            for entry in classified_skipped
        ]
    merged = [*classified_skipped, *cycle_skipped]
    merged.sort(key=lambda entry: entry["index"])
    return merged


def _compute(project, subject: str, workflow: str = "story",
             waivers_from: str = "", cycle: str = "",
             loop: int = 1) -> tuple[dict, dict | None]:
    """The verdict and its rebuild, or ``(empty, None)`` when no counted
    reviewer record exists and, for a measured row, no round does.
    ``waivers_from`` names the unit whose settled ``finding.`` decision
    carries the waivers when it is not the subject read — a judged frame's
    project run is read at the subject its records carry (``''``), while
    the person's waivers sit on ``finding.<workflow>`` (plan widen/wave-3
    survey-build.md 3.8; WR-wf-ingest-C2-3); the coverage word of a settled
    ``waive-coverage`` is formed at the subject read, so it matches the
    verdict's own coverage keys (finding co-final-product-161-C2-3). ``cycle``
    names the cycle the
    verdict judges: its items read that cycle
    (fix-feature-close-packet-C2-1), and its reviewer records are the
    records of that cycle's runs — another cycle's run is unread, and a
    record whose run record cannot be told to a cycle never converges the
    judged cycle (ORCH-1906); the waivers it reads are the judged cycle's
    and the closed cycles' decisions (finding
    co-final-product-326-r3-C1-1). ``loop`` is the loop the verification
    now judges (ORCH-1364): the replay counts the judged loop's rounds and
    passes, and at 1 it is what it always was."""
    from . import steps
    from .store import root_of
    from .unit_outcome import verdict_closes

    row = _row_of(workflow)
    records = steps.steps_list(project, workflow=workflow, subject=subject)
    cycle_skipped: list = []
    cycle_holds: list = []
    kept_at: list | None = None
    if cycle:
        records, kept_at, cycle_skipped, cycle_holds = _cycle_scope(
            project, records, cycle)
    classified = _classify(
        records,
        subject,
        workflows=row.workflows,
        fix_mode=row.fix,
        scores=row.scores,
        arbiter=row.arbiter,
    )
    merged_skipped = classified["skipped"]
    if cycle_skipped:
        merged_skipped = classified["skipped"] = _merge_skipped(
            classified["skipped"], cycle_skipped, kept_at)
    root = root_of(project)
    if row.measured:
        rounds, round_problems = _rounds_from_sources(project, workflow, subject,
                                                      cycle)
    else:
        rounds, round_problems = None, []
    if not classified["reviews"] and not (row.measured and rounds):
        # No counted record and no round: the empty verdict. With a cycle
        # named and records skipped or held, the rebuild carries them — the
        # fallback below ::rebuilt reads the unscoped records, and it must
        # not answer for a judged cycle's skipped and held ones (finding
        # co-final-product-326-r3-C1-3). ``summary`` answers None on this
        # path (PL4-4) where no record was skipped or held; where one was,
        # the rebuild below is not ``None`` and ``summary`` answers the
        # empty verdict's closure form (finding co-final-product-326-r3-C2-1);
        # the whys of a failed round source are the fallback's (``rebuilt``).
        empty = dict(_EMPTY_VERDICT, perimeter=row.name, subject=subject)
        if cycle_skipped or cycle_holds:
            return empty, {
                "verdict": dict(empty),
                "loops": [],
                "skipped": [
                    {"run": entry["run"], "step": entry["step"], "why": entry["why"]}
                    for entry in merged_skipped],
                "chain": False,
                "passes_used": len({
                    (pair_run, pass_no)
                    for (pair_run, pair_loop, pass_no, _method, _reviewer)
                    in classified["reviews"] if pair_loop == 1}),
                "walled": classified["walled"],
                "problems": list(round_problems) + list(cycle_holds),
            }
        return empty, None
    # One items read for every row: the story row through ITEM_SOURCES too,
    # a measured row's ``[]`` (R8).
    acs, item_problems = _items_from_sources(project, workflow, subject, cycle)
    rebuilt_ = _rebuild(
        classified,
        subject=subject,
        cap=cap_of(project, workflow),
        waived=(
            waivers_in_cycle(project, waivers_from or subject, cycle, key=subject)
            if cycle else waivers(project, waivers_from or subject, key=subject)
        ),
        acs=acs,
        changed=lambda since, head: changed_files(project, since, head),
        row=row,
        rounds=rounds,
        holdout=_holdout_thresholds(root),
        extra=_flag_extra(project, subject) if row.name == "story" else None,
        given=_rounds_given(project, subject),
        hand=_hand_source(project, workflow, subject, row=row.name,
                          cycle=cycle),
        loop=loop,
    )
    rebuilt_["problems"] = (
        list(item_problems) + list(round_problems) + list(rebuilt_.get("problems") or [])
    )
    if cycle_holds:
        # (N3): a record whose run cannot be told to a cycle never lets the
        # judged cycle through — what the row's own rule would close
        # (converged everywhere, a blocked cap at the specification, any
        # blocked verdict at the release) is held instead; a blocked
        # outcome the rule does not close keeps its decision open (finding
        # co-final-product-326-r3-C1-3).
        rebuilt_["problems"].extend(cycle_holds)
        if verdict_closes(rebuilt_["verdict"], row.name):
            rebuilt_["verdict"] = dict(
                rebuilt_["verdict"], outcome="failed", reason="no_result")
    return rebuilt_["verdict"], rebuilt_


def verdict(project, subject: str, *, workflow: str = "story",
            waivers_from: str = "", cycle: str = "") -> dict:
    """The verdict of the unit's last loop, valid against
    ``verdict.schema.json``; findings keep their stored ``grounded`` mark.

    With no counted reviewer record: ``passes`` 0, ``rounds_used`` 0,
    ``outcome`` ``failed``, ``reason`` ``no_result``, empty lists — never
    ``None``; "no pass is stored" is tested as ``summary(...) is None``
    (PL4-4). Raises records' ``StoreCorrupt`` for an unreadable step record
    and the artifact registry's ``ArtifactError`` when loops exist and the
    story file is gone. A workflow of no row raises ``bad_perimeter``;
    without one, any id is read as a story id. ``waivers_from`` names the
    unit whose settled ``finding.`` decision carries the waivers when it is
    not the subject read (a judged frame's project run, WR-wf-ingest-C2-3).
    ``cycle`` names the cycle the verdict judges — the caller's cycle, that
    its items read the judged cycle and not the one open cycle, and its
    reviewer records are the records of the judged cycle's runs
    (fix-feature-close-packet-C2-1; ORCH-1906)."""
    computed, _rebuilt = _compute(project, subject, workflow,
                                  waivers_from=waivers_from, cycle=cycle,
                                  loop=_judged_loop(project, workflow, cycle))
    return computed


def rebuilt(project, subject: str, *, workflow: str = "story",
            cycle: str = "") -> dict:
    """``{verdict, loops, skipped, chain, passes_used, walled, problems}``:
    what :func:`verdict` computes, with the loops' inputs, the reasons a
    record was left out, the walled findings' keys (decision D12) and the
    whys of sources that could not be read — on the empty path a round
    source that failed or is missing is named here too (5.1). ``cycle``
    names the cycle the verdict judges: its items and its reviewer records
    read that cycle's (fix-feature-close-packet-C2-1; ORCH-1906). The
    fallback reads the unscoped records: :func:`_compute` returns a rebuild
    whenever the cycle's scope skipped or held a record, so the fallback
    runs only over the records the scope kept (ORCH-2018). The counts read
    the loop the verification judges alone (ORCH-1364)."""
    computed, rebuilt_ = _compute(project, subject, workflow, cycle=cycle,
                                  loop=_judged_loop(project, workflow, cycle))
    if rebuilt_ is not None:
        return rebuilt_
    classified = _classify(_records(project, subject, workflow), subject, **_row_kwargs(workflow))
    problems: list = []
    if _row_of(workflow).measured:
        _rounds, round_problems = _rounds_from_sources(project, workflow, subject,
                                                       cycle)
        problems.extend(round_problems)
    return {
        "verdict": computed,
        "loops": [],
        "skipped": [
            {"run": entry["run"], "step": entry["step"], "why": entry["why"]}
            for entry in classified["skipped"]
        ],
        "chain": False,
        "passes_used": passes_used(project, subject, workflow=workflow),
        "walled": classified["walled"],
        "problems": problems,
    }


def _row_kwargs(workflow: str) -> dict:
    row = _row_of(workflow)
    return {
        "workflows": row.workflows,
        "fix_mode": row.fix,
        "scores": row.scores,
        "arbiter": row.arbiter,
    }


def _records(project, subject: str, workflow: str = "story") -> list:
    from . import steps

    return steps.steps_list(project, workflow=workflow, subject=subject)


def public_verdict(project, subject: str, *, workflow: str = "story") -> dict:
    """:func:`verdict` with each walled finding replaced by its walled key,
    severity and the ``walled`` mark: all a packet or a closure may carry.
    Where the verification judged is a later loop of its cycle
    (ORCH-1364), the read is the judged loop's, as :func:`rebuilt` reads
    it."""
    loop = _judged_loop(project, workflow)
    # at the first loop the call is the base's to the letter: a landed test
    # stands _compute in with three parameters
    # (tests/unit/test_verdicts.py::test_public_verdict_hides_walled)
    if loop == 1:
        computed, rebuilt_ = _compute(project, subject, workflow)
    else:
        computed, rebuilt_ = _compute(project, subject, workflow, loop=loop)
    if rebuilt_ is None:
        return computed
    walled = set(rebuilt_["walled"])

    def walled_as(key) -> str | None:
        if key in walled:
            return walled_key(key)
        return None

    def replace(finding):
        walled_as_ = walled_as(finding.get("key"))
        if walled_as_ is not None:
            return {
                "key": walled_as_,
                "severity": finding.get("severity", ""),
                "walled": True,
            }
        return finding

    out = dict(computed)
    for field_name in ("blocking", "advisory", "deferred"):
        out[field_name] = [replace(finding) for finding in computed[field_name]]
    # A walled finding that was withdrawn or dismissed keeps its key in clear
    # here otherwise, and the arbiter's reason with it (S4R-verdicts-11); the
    # empty reason keeps the entry valid against verdict.schema.json.
    dismissed = []
    for entry in computed["dismissed"]:
        walled_as_ = walled_as(entry.get("key"))
        if walled_as_ is not None:
            dismissed.append({"key": walled_as_, "by": entry.get("by", ""), "reason": ""})
        else:
            dismissed.append(entry)
    out["dismissed"] = dismissed
    return out


def summary(project, subject: str, *, workflow: str = "story",
            cycle: str = "") -> dict | None:
    """The closure form of the computed verdict — what the checkpoint stores
    as the closure's ``verdict``. ``None`` when the unit has no counted
    reviewer record in any run and, where a cycle is named, no record was
    skipped for another cycle's run or held; the closure then keeps what it
    has. ``cycle`` names the cycle the verdict judges: its items and its
    reviewer records read that cycle's
    (fix-feature-close-packet-C2-1; ORCH-1906); where it is named, no
    counted record of its own stands and a record was skipped or is held,
    the form of the empty verdict is answered
    (finding co-final-product-326-r3-C2-1)."""
    computed, rebuilt_ = _compute(project, subject, workflow, cycle=cycle,
                                  loop=_judged_loop(project, workflow, cycle))
    if rebuilt_ is None:
        return None
    return _closure_form(project, subject, computed, workflow, cycle=cycle)


def _closure_form(project, subject: str, computed: dict, workflow: str = "story",
                  cycle: str = "") -> dict:
    """The story tree is asked for only when the workflow is ``story`` — the
    patch id is the one thing it serves, and the form already writes ``''``
    for every other workflow's. With a cycle named, ``rounds_used`` and
    ``waived`` read the judged cycle's own counts (ORCH-2018) and the form
    reads the judged cycle's own closure record — the ``base`` of the
    ``patch_id`` — where a read over every open cycle would find the
    records of several cycles and refuse the form the judged cycle asks
    for (co-final-product-412-C1-1); with no cycle named the read is
    today's."""
    from .cycles import closure_find, closure_read
    from .store import root_of

    root = root_of(project)
    tree = _story_tree(root, subject) if workflow == "story" else None
    closure = (closure_read(project, cycle, workflow, subject) if cycle
               else closure_find(project, workflow, subject)) or {}
    base = (closure.get("delivery") or {}).get("base", "")
    return {
        "perimeter": computed["perimeter"],
        "head": computed["head"],
        "patch_id": _patch_id(tree, base, str(computed["head"] or ""))
        if workflow == "story"
        else "",
        "passes": computed["passes"],
        "rounds_used": rounds_used(project, subject, workflow=workflow, cycle=cycle),
        "outcome": computed["outcome"],
        "advisory": len(computed["advisory"]),
        "dismissed": len(computed["dismissed"]),
        "waived": len(waivers_in_cycle(project, subject, cycle, key=subject))
        if cycle else len(waivers(project, subject)),
    }


def covering(project, subject: str, *, head: str | None = None) -> dict | None:
    """The review lookup of ``topics/evidence-lookup.md``: the computed
    verdict about ``head`` — by head, or by ``git patch-id`` of the diff from
    the closure's ``delivery.base`` — when it is converged and its chain holds;
    otherwise the closure's stored verdict when that is converged and covers.
    ``None`` without a worktree, a closure or a base (decision D8: the verdict
    about the commit asked about wins, computed before stored)."""
    from . import worktrees
    from .cycles import closure_find
    from .store import root_of

    root = root_of(project)
    tree = _story_tree(root, subject)
    if tree is None:
        return None
    closure = closure_find(project, "story", subject)
    if closure is None:
        return None
    base = (closure.get("delivery") or {}).get("base", "")
    if not base:
        return None
    head = head if head is not None else worktrees.head(tree)
    computed, rebuilt_ = _compute(project, subject)
    if _covers(tree, base, str(computed.get("head") or ""), head):
        if computed["outcome"] == "converged" and rebuilt_["chain"]:
            return _closure_form(project, subject, computed)
        return None
    stored = closure.get("verdict") or {}
    if stored.get("outcome") != "converged":
        return None
    # The stored verdict covers with its own head, by the same test as the
    # computed one: nothing writes ``delivery.head`` before a merge, and a
    # later commit recorded there must not serve a verdict about an earlier
    # one (S4R-verdicts-1).
    if _covers(tree, base, str(stored.get("head") or ""), head):
        return stored
    return None


def _covers(tree, base: str, verdict_head: str, head: str) -> bool:
    """The cover test: the same commit, or a non-empty patch id in common."""
    if verdict_head and verdict_head == head:
        return True
    if not verdict_head:
        return False
    ours = _patch_id(tree, base, verdict_head)
    return bool(ours) and ours == _patch_id(tree, base, head)
