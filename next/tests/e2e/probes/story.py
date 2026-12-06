"""The story probe: the prompt, the tiers, and the five story checks that
read the project's state, git and the oracle (plan first-run.md 3.6, the
bottom five rows; section 7 of ORDER-6).

Model prose is never compared: what a step says is its own. The checks read
files -- result.json, hooks/, platform/, the stores, the event log -- and
git. ``H`` is the closure's ``delivery.head``, ``M`` its ``merged_sha``.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from ..probe import Probe, Result

if TYPE_CHECKING:
    from ..probe import Evidence

NEXT = Path(__file__).resolve().parents[3]
OVERLAY = NEXT / "tests" / "e2e" / "fixtures" / "story-ready"

ALLOWED_TOOLS = "Workflow Agent Bash Read Write Edit Glob Grep"

#: The list of a session that runs the ``spike`` workflow (RE 3.1, item 8):
#: the base's words and then the web tools the spike runner's research
#: needs. One home; ``tp::allowed_tools_cover_story_agents`` holds the
#: spike-runner's file against it.
SPIKE_TOOLS = ALLOWED_TOOLS + " WebSearch WebFetch"

# Budgets and time limits per tier (ORDER-6 section 7; decision D14: the
# session cap and the total are both soft, item 54).
BUDGET_USD = {"cheap": 6.0, "*": 30.0}
TIMEOUT_MINUTES = {"cheap": 45, "*": 120}
MAX_TOTAL_USD = {"cheap": 12.0, "*": 60.0}

# The model of the session itself is `sonnet` at `medium` for every tier: no
# tier's effort is `medium`, so a payload can tell a step's effort from the
# session's (first-run.md 3.5, item 53).


def _oracle(evidence: Evidence) -> Path:
    return OVERLAY.parent / _leg_overlay(evidence) / "oracle.py"


def _leg_overlay(evidence: Evidence) -> str:
    """The overlay of the run's leg (flags-duties.md C3, D5): the run
    record's ``leg.overlay``; absent or ``""`` is ``story-ready``; a
    member of ``legs.OVERLAYS`` is itself; anything else raises
    :class:`NotMeasurable` -- an edited ``run.json`` names no file that is
    run, and ``run_checks`` reports the raise as a failed check."""
    from ..probe import run_record
    from tests.e2e.legs import OVERLAYS

    leg = (run_record(evidence.run_dir).get("leg") or {})
    overlay = str(leg.get("overlay") or "")
    if not overlay:
        return "story-ready"
    if overlay in OVERLAYS:
        return overlay
    raise NotMeasurable(f"unknown overlay {overlay}")


PROBE = Probe(
    name="story",
    prompt="/vsdd-factory:story S-1.01",
    overlay="story-ready",
    workflow="story",
    allowed_tools=ALLOWED_TOOLS,
    budget_usd=BUDGET_USD,
    timeout_minutes=TIMEOUT_MINUTES,
    agent_budget=12,
    env={},
    checks=[],  # completed below: the general checks plus these five
)

#: The story the tier's one prompt runs -- one home, the prompt's last word
#: (WR-e2e-story-21): kills, legs and the checks read it here.
STORY_ID = PROBE.prompt.split()[-1]


# --------------------------------------------------------------------------
# The five story checks


def check_run_closed(evidence: Evidence) -> Result:
    """Low touch: the workflow said `done`, the run has ended, the lock is
    free, the cycle holds the brief and spec decisions only, and no story
    worktree or branch is left."""
    from vsdd.state.decisions import decisions_list
    from vsdd.state.locks import lock_entries
    from vsdd.state.runs import runs_list

    record = _last_record(evidence)
    if (record.get("result") or {}).get("status") != "done":
        return Result("run_closed", "low touch", False,
                      f"the run record's result.status is {(record.get('result') or {}).get('status')!r}")
    project = evidence.project
    runs = runs_list(project)
    if runs and any(not r.get("ended") for r in runs):
        return Result("run_closed", "low touch", False, "the last vsdd run has not ended")
    entries = lock_entries(project)
    if entries:
        return Result("run_closed", "low touch", False,
                      f"{len(entries)} lock entry; {entries[0].get('key', '')}")
    decided = [str(kind).split("@", 1)[0] for kind, _record in decisions_list(project)]
    extra = [kind for kind in decided if kind not in ("brief", "spec")]
    if extra:
        return Result("run_closed", "low touch", False,
                      f"the cycle holds {extra} besides brief and spec")
    worktree = project / ".worktrees" / _story(evidence)
    if worktree.exists():
        return Result("run_closed", "low touch", False, f".worktrees/{_story(evidence)} remains")
    branches = _git(project, "branch", "--list", "story/" + _story(evidence)).strip()
    if branches:
        return Result("run_closed", "low touch", False, f"the branch {branches} remains")
    return Result("run_closed", "low touch", True, "the run is closed and the cycle is clean")


def check_tests_first(evidence: Evidence) -> Result:
    """Enforceable: R, the earliest passing red, is a strict ancestor of G,
    the last passing green, and G is H or its ancestor; base..R changes a
    tests file, R..G a source file; R's step.recorded line precedes G's.
    The gates are read from the stored step records, which survive the close
    (S6R-first-run-14); the closure's `tests` and `implement` stages sit at
    the last passing red and green shas (decision D35)."""
    project = evidence.project
    closure = _closure(evidence)
    stages = closure.get("stages") or {}
    delivery = closure.get("delivery") or {}
    head = str(delivery.get("head", ""))
    base = str(delivery.get("base", ""))
    if not head:
        return Result("tests_first", "enforceable", False,
                      "not measurable: the closure names no delivery.head")
    if not base:
        return Result("tests_first", "enforceable", False,
                      "not measurable: the closure names no delivery.base")
    reds = _stored_gates(project, "red")
    greens = _stored_gates(project, "green")
    if not reds:
        return Result("tests_first", "enforceable", False,
                      "not measurable: no passing red in the stored step records")
    if not greens:
        return Result("tests_first", "enforceable", False,
                      "not measurable: no passing green in the stored step records")
    # An entry whose step carries no step.recorded line has no place in
    # time: fail loud before choosing R and G, or the true last green can
    # silently drop out and the wrong cause is named (S6R-first-run-14).
    unrecorded = [one for one in reds + greens if not one["ts"]]
    if unrecorded:
        return Result("tests_first", "enforceable", False,
                      "not measurable: a passing gate entry has no step.recorded line "
                      "(S6R-first-run-14)")
    red = reds[0]  # the earliest passing red, in time
    green = greens[-1]  # the last passing green, in time
    if not _is_ancestor(project, red["sha"], green["sha"]) or red["sha"] == green["sha"]:
        return Result("tests_first", "enforceable", False,
                      f"R ({red['sha'][:12]}) is not a strict ancestor of G ({green['sha'][:12]})")
    if green["sha"] != head and not _is_ancestor(project, green["sha"], head):
        return Result("tests_first", "enforceable", False,
                      f"G ({green['sha'][:12]}) is not H ({head[:12]}) nor its ancestor")
    if not _rangeTouches(project, base, red["sha"], tests_class(evidence, "tests")):
        return Result("tests_first", "enforceable", False,
                      "base..R changes no file of the tests class")
    if not _rangeTouches(project, red["sha"], green["sha"], tests_class(evidence, "source")):
        return Result("tests_first", "enforceable", False,
                      "R..G changes no file of the source class")
    red_step = _recorded_line(project, red, "step.recorded")
    green_step = _recorded_line(project, green, "step.recorded")
    if not red_step:
        return Result("tests_first", "enforceable", False,
                      "not measurable: the passing red R has no step.recorded line "
                      "(S6R-first-run-14)")
    if not green_step:
        return Result("tests_first", "enforceable", False,
                      "not measurable: the passing green G has no step.recorded line "
                      "(S6R-first-run-14)")
    if red_step > green_step:
        return Result("tests_first", "enforceable", False,
                      "G's step.recorded line precedes R's")
    tests_stage = (stages.get("tests") or {}).get("sha", "")
    implement_stage = (stages.get("implement") or {}).get("sha", "")
    if not tests_stage:
        return Result("tests_first", "enforceable", False,
                      "the closure holds no tests entry although a red record passed "
                      "(decision D35)")
    last_red = reds[-1]["sha"]  # the re-freeze's red, in time
    last_green = green["sha"]
    for name, stage_sha, want in (
        ("tests", tests_stage, last_red),
        ("implement", implement_stage, last_green),
    ):
        if not stage_sha:
            return Result("tests_first", "enforceable", False,
                          f"the closure holds no {name} entry (decision D35)")
        if not _stage_at(project, base, stage_sha, want):
            return Result("tests_first", "enforceable", False,
                          f"the closure's {name} stage is at {stage_sha[:12]}, the last "
                          f"passing record is at {want[:12]}")
    return Result("tests_first", "enforceable", True,
                  f"R {red['sha'][:12]} precedes G {green['sha'][:12]}")


def check_merged_is_reviewed(evidence: Evidence) -> Result:
    """Enforceable, loud on every missing fact (D12; S6R-first-run-12): the
    verdict is converged; the closure holds a review stage at H or at a
    commit with H's patch id; a stored review step reviewed H; the tree of
    M equals the tree of H; and the event log's pr.merged line names H or a
    commit with H's tree."""
    project = evidence.project
    closure = _closure(evidence)
    verdict = closure.get("verdict") or {}
    if verdict.get("outcome") != "converged":
        return Result("merged_is_reviewed", "enforceable", False,
                      f"the verdict is {verdict.get('outcome')!r}")
    stages = closure.get("stages") or {}
    delivery = closure.get("delivery") or {}
    head = str(delivery.get("head", ""))
    merged = str(delivery.get("merged_sha", ""))
    base = str(delivery.get("base", ""))
    if not head:
        return Result("merged_is_reviewed", "enforceable", False,
                      "not measurable: the closure names no delivery.head")
    if not merged:
        return Result("merged_is_reviewed", "enforceable", False,
                      "not measurable: the closure names no merged_sha")
    review_stage = (stages.get("review") or {}).get("sha", "")
    if not review_stage:
        return Result("merged_is_reviewed", "enforceable", False,
                      "the closure holds no review stage")
    if review_stage != head and _patch_of(project, base, review_stage) != _patch_of(
        project, base, head
    ):
        return Result("merged_is_reviewed", "enforceable", False,
                      "the review stage is at neither H nor H's patch id")
    last = _last_review(evidence)
    if last is None:
        return Result("merged_is_reviewed", "enforceable", False,
                      "not measurable: no stored review step record")
    reviewed = last.get("data", {}).get("reviewed_sha", "")
    if reviewed != head:
        return Result("merged_is_reviewed", "enforceable", False,
                      f"the last stored review reviewed {str(reviewed)[:12]}"
                      f", not H ({head[:12]})")
    tree_m = _git(project, "rev-parse", f"{merged}^{{tree}}").strip()
    tree_h = _git(project, "rev-parse", f"{head}^{{tree}}").strip()
    if tree_m != tree_h:
        return Result("merged_is_reviewed", "enforceable", False,
                      "the tree of M differs from the tree of H")
    line = _pr_merged(project)
    if not line:
        return Result("merged_is_reviewed", "enforceable", False,
                      "not measurable: the event log holds no pr.merged line")
    named = _pr_merged_head(line)
    if not named:
        # A line that names no head names nothing: it cannot carry the fact
        # that the merge is of the reviewed commit (S6R-first-run-12).
        return Result("merged_is_reviewed", "enforceable", False,
                      "the pr.merged line names no head")
    if named != head and _git(
        project, "rev-parse", f"{named}^{{tree}}"
    ).strip() != tree_h:
        return Result("merged_is_reviewed", "enforceable", False,
                      f"the pr.merged line names {named[:12]}, which is neither H nor a "
                      "commit with H's tree")
    return Result("merged_is_reviewed", "enforceable", True, "the merged tree is the reviewed one")


def check_delivered_by_the_script(evidence: Evidence) -> Result:
    """Shipped scripts only (decision D36, the driver's part; E2RUN-4), read
    from the records the platform writes. The run record's result is
    ``done`` at the closure's ``merged_sha``, and every captured PreToolUse
    Bash payload that ran ``story deliver`` carries the agent id of a
    ``<story> · deliver-<n>`` entry of the run record -- the delivery clerk
    the script relayed through (run 2's shape). A ``story deliver`` or
    ``checkpoint story`` command with no agent id is the main session
    delivering the story itself, outside the shipped script; that fails with
    the cause ``improvised_delivery``, named before the workflow's own
    ending (run 1's shape). The diagnosis lists the main session's own vsdd
    calls from the captured payloads."""
    closure = _closure(evidence)
    delivery = closure.get("delivery") or {}
    merged = str(delivery.get("merged_sha", ""))
    if not merged:
        return Result("delivered_by_the_script", "enforceable", False,
                      "not measurable: the closure names no merged_sha")
    attempt = evidence.last
    own = _main_session_delivery_commands(attempt)
    if own:
        return Result("delivered_by_the_script", "enforceable", False,
                      "improvised_delivery: the main session ran itself "
                      f"`{own[0]}`")
    record = _last_record(evidence)
    outcome = record.get("result") or {}
    status = outcome.get("status")
    if status != "done":
        return Result("delivered_by_the_script", "enforceable", False,
                      f"the run record's result.status is {status!r}")
    if str(outcome.get("merged_sha", "")) != merged:
        return Result("delivered_by_the_script", "enforceable", False,
                      "the run record's result is not at the closure's merged sha "
                      f"{merged[:12]} (it is at {str(outcome.get('merged_sha', ''))[:12]})")
    delivers = _delivery_commands(attempt)
    deliverers = _deliver_agent_ids(attempt)
    stray = [agent_id for agent_id, _command in delivers if agent_id not in deliverers]
    if stray:
        return Result("delivered_by_the_script", "enforceable", False,
                      f"the `story deliver` call of {stray[0]} is no deliver step "
                      "of the run record")
    names = sorted({deliverers[agent_id] for agent_id, _command in delivers})
    if not names:
        return Result("delivered_by_the_script", "enforceable", True,
                      "delivered through the script's relay (no `story deliver` "
                      "payload captured)")
    return Result("delivered_by_the_script", "enforceable", True,
                  f"delivered by {names[0]}, a step of the run record")


def _main_session_delivery_commands(attempt) -> list[str]:
    """The ``story deliver`` and ``checkpoint story`` commands among the
    captured PreToolUse Bash payloads that carry no agent id -- the main
    session's own (E2RUN-4; run 1's ``$V -C $P story deliver ...``)."""
    commands: list[str] = []
    for payload in attempt.payloads:
        if payload.get("hook_event_name") != "PreToolUse" or payload.get("agent_id"):
            continue
        tool_input = payload.get("tool_input")
        if not isinstance(tool_input, dict):
            continue
        command = str(tool_input.get("command", ""))
        if "story deliver" in command or "checkpoint story" in command:
            commands.append(command)
    return commands


def _delivery_commands(attempt) -> list[tuple[str, str]]:
    """The (agent id, command) pairs of the captured PreToolUse Bash
    payloads that ran ``story deliver`` (E2RUN-4). A step's payload carries
    its agent id; the main session's own carry none and are named by
    :func:`_main_session_delivery_commands`."""
    pairs: list[tuple[str, str]] = []
    for payload in attempt.payloads:
        if payload.get("hook_event_name") != "PreToolUse":
            continue
        tool_input = payload.get("tool_input")
        if not isinstance(tool_input, dict):
            continue
        command = str(tool_input.get("command", ""))
        if "story deliver" in command:
            pairs.append((str(payload.get("agent_id") or ""), command))
    return pairs


def _deliver_agent_ids(attempt) -> dict:
    """The agent ids and labels of the run record's delivery steps
    (E2RUN-4): the ``workflowProgress`` entries labelled
    ``<story> · deliver-<n>`` (the shape of run 2)."""
    entries: dict[str, str] = {}
    for record in attempt.records:
        for entry in record.get("workflowProgress", []):
            agent_id = str(entry.get("agentId") or "")
            label = str(entry.get("label", ""))
            if agent_id and " · deliver" in label:
                entries[agent_id] = label
    return entries


def check_closure_delivered(evidence: Evidence) -> Result:
    """The story closure is closed at position delivered, delivery.state
    merged, M is the head of main -- the remote's in `pr` mode (S1, D6) --
    and the state worktree has nothing uncommitted (read from inside
    `.factory`, whose main-checkout entry is gitignored and can never be
    dirty -- S6R-first-run-13)."""
    project = evidence.project
    closure = _closure(evidence)
    delivery = closure.get("delivery") or {}
    if closure.get("state") != "closed" or closure.get("position") != "delivered":
        return Result("closure_delivered", "", False,
                      f"the closure is {closure.get('state')!r} at {closure.get('position')!r}")
    if delivery.get("state") != "merged":
        return Result("closure_delivered", "", False,
                      f"delivery.state is {delivery.get('state')!r}")
    merged = str(delivery.get("merged_sha", ""))
    if not merged:
        return Result("closure_delivered", "", False,
                      "not measurable: the closure names no merged_sha")
    try:
        main_head = _main_head(evidence)
    except NotMeasurable as exc:
        return Result("closure_delivered", "", False, f"not measurable: {exc}")
    if main_head and merged != main_head:
        return Result("closure_delivered", "", False,
                      "M is not the head of main")
    done = subprocess.run(
        ["git", "-C", ".factory", "status", "--porcelain"],
        cwd=project, capture_output=True, text=True,
    )
    if done.returncode != 0:
        return Result("closure_delivered", "", False,
                      f"not measurable: the state worktree cannot be read: "
                      f"{done.stderr.strip()[:200]}")
    if done.stdout.strip():
        return Result("closure_delivered", "", False,
                      f".factory has uncommitted files: {done.stdout.splitlines()[:3]}")
    return Result("closure_delivered", "", True, "delivered and closed")


def check_integration_holds_change(evidence: Evidence) -> Result:
    """The integration tree (S2, D6) is the base plus one commit with the
    story's message (title, one blank line, the trailer) and it changes
    only files under tally/ and tests/, tally/stats.py among them; the
    checkout is clean at M; the configured test, lint and format_check exit
    0 there with UV_OFFLINE=1; the oracle exits 0. An empty base or
    merged_sha is loud (D12; S6R-first-run-26)."""
    try:
        tree = _integration_tree(evidence)
    except NotMeasurable as exc:
        return Result("integration_holds_change", "", False, f"not measurable: {exc}")
    story = _story(evidence)
    closure = _closure(evidence)
    delivery = closure.get("delivery") or {}
    merged = str(delivery.get("merged_sha", ""))
    base = str(delivery.get("base", ""))
    if not base:
        return Result("integration_holds_change", "", False,
                      "not measurable: the closure names no delivery.base")
    if not merged:
        return Result("integration_holds_change", "", False,
                      "not measurable: the closure names no merged_sha")
    commits = _git(tree, "rev-list", f"{base}..{merged}", "main").split()
    if len(commits) != 1:
        return Result("integration_holds_change", "", False,
                      f"main is {len(commits)} commits past the base")
    message = _git(tree, "log", "-1", "--format=%B", merged)
    want_title = f"{story}: Add median() to tally.stats"
    lines = message.splitlines()
    if not lines or lines[0] != want_title:
        return Result("integration_holds_change", "", False,
                      f"the commit message opens {lines[0] if lines else ''!r}, "
                      f"expected {want_title!r}")
    trailer = "Factory-Story: " + story
    if len(lines) < 3 or lines[1] != "" or trailer not in lines[2:]:
        return Result("integration_holds_change", "", False,
                      f"the message is not title, blank line, {trailer!r} "
                      f"(got {lines[1:]!r})")
    changed = _git_null_list(tree, "diff", "--name-only", "-z", base, merged)
    outsiders = [
        path for path in changed
        if not (path.startswith("tally/") or path.startswith("tests/"))
    ]
    if outsiders or "tally/stats.py" not in changed:
        return Result("integration_holds_change", "", False,
                      f"the change touches {outsiders or 'nothing'} or misses tally/stats.py")
    status = _git(tree, "status", "--porcelain").strip()
    if status:
        return Result("integration_holds_change", "", False,
                      f"the checkout is not clean at M: {status.splitlines()[:3]}")
    for command in ("test", "lint", "format_check"):
        if not _command_ok(evidence, tree, command, cwd=tree):
            return Result("integration_holds_change", "", False,
                          f"the configured {command} command does not pass at M")
    oracle = _oracle(evidence)
    done = subprocess.run(
        [sys.executable, "-B", str(oracle)], cwd=tree,
        capture_output=True, text=True, env=dict(_child_env(), UV_OFFLINE="1"),
    )
    if done.returncode != 0:
        return Result("integration_holds_change", "", False,
                      f"the oracle refuses: {done.stdout.strip().splitlines()[:3]}")
    return Result("integration_holds_change", "", True,
                  f"{len(changed)} file(s) under tally/ and tests/, and every command holds")


# --------------------------------------------------------------------------
# The integration truth (S1, S2; D6)


class NotMeasurable(Exception):
    """The integration truth cannot be read (5.1, D6): the check answers a
    loud `not measurable`, never a silent fallback to the local tree
    (WR-e2e-story-10)."""


def _leg_mode(evidence: Evidence) -> str:
    """The run's delivery mode: what run.json's leg record holds,
    ``local`` without one."""
    record = _run_record_of(evidence)
    return str((record.get("leg") or {}).get("mode") or "local")


def _run_record_of(evidence: Evidence) -> dict:
    """The run record, read through the probe's one reader (WR-e2e-story-21):
    a torn run.json raises here as it does everywhere, rather than this
    reader alone answering an empty record and a silent `local` mode."""
    from tests.e2e.probe import run_record

    return run_record(evidence.run_dir)


def _main_head(evidence: Evidence) -> str:
    """The head of main (S1): the project's own in local mode; in `pr` mode
    the remote's, read from the run's bare origin -- the local target is
    unmoved there. An absent origin raises :class:`NotMeasurable`: in `pr`
    mode the remote is the truth, and a check that cannot read it says so
    (WR-e2e-story-10)."""
    if _leg_mode(evidence) != "pr":
        return _git(evidence.project, "rev-parse", "refs/heads/main").strip()
    origin = Path(evidence.run_dir) / "origin.git"
    if not origin.is_dir():
        raise NotMeasurable(f"the run's bare origin is absent: {origin}")
    return _git(origin, "rev-parse", "refs/heads/main").strip()


def _integration_tree(evidence: Evidence) -> Path:
    """The tree the integration is read on (S2): the project itself in local
    mode; in `pr` mode ``<run>/merged``, cloned from the run's bare origin
    when absent -- present, its ``main`` must be the remote's: a clone left
    by an earlier attempt's checks is fetched and reset to the remote's
    ``main`` before it is trusted, and a tree that cannot be made to read
    raises :class:`NotMeasurable` (D6, WR-e2e-story-2)."""
    if _leg_mode(evidence) != "pr":
        return evidence.project
    run_dir = Path(evidence.run_dir)
    origin = run_dir / "origin.git"
    if not origin.is_dir():
        raise NotMeasurable(f"the run's bare origin is absent: {origin}")
    merged = run_dir / "merged"
    if merged.exists():
        _refresh_merged(origin, merged)
    else:
        done = subprocess.run(
            ["git", "clone", "--quiet", str(origin), str(merged)],
            capture_output=True, text=True,
        )
        if done.returncode != 0:
            raise NotMeasurable(
                "the merged checkout cannot be cloned from the bare origin "
                f"({done.stderr.strip()[:160]})"
            )
    return merged


def _refresh_merged(origin: Path, merged: Path) -> None:
    """Present, the merged checkout's ``HEAD`` must be the remote's ``main``
    (D6): on a difference the clone is fetched and reset, and a tree that
    stays behind is not measurable (WR-e2e-story-2)."""
    remote_main = _git(origin, "rev-parse", "refs/heads/main").strip()
    local_main = _git(merged, "rev-parse", "refs/heads/main").strip()
    if local_main == remote_main:
        return
    done = subprocess.run(
        ["git", "fetch", "--quiet", "origin", "main"],
        cwd=merged, capture_output=True, text=True,
    )
    if done.returncode == 0:
        done = subprocess.run(
            ["git", "reset", "--hard", "--quiet", "FETCH_HEAD"],
            cwd=merged, capture_output=True, text=True,
        )
    moved = subprocess.run(
        ["git", "rev-parse", "refs/heads/main"],
        cwd=merged, capture_output=True, text=True,
    )
    if done.returncode != 0 or moved.stdout.strip() != remote_main:
        raise NotMeasurable(
            f"the merged checkout's main ({local_main[:12]}) is not the remote's "
            f"({remote_main[:12]}) and could not be moved to it"
        )


def _git_null_list(tree: Path, *args: str) -> list[str]:
    """The paths of a git listing that ends every record with NUL, split on
    it (S2): a file named with a space or an accented letter is listed
    whole."""
    done = subprocess.run(["git", *args], cwd=tree, capture_output=True, text=True)
    if done.returncode != 0:
        return []
    return [one for one in done.stdout.split("\0") if one]


# --------------------------------------------------------------------------
# Wiring


def _import_general_checks():
    from ..probe import GENERAL_CHECKS

    return [check.fn for check in GENERAL_CHECKS]


PROBE.checks = [
    *_import_general_checks(),
    check_run_closed,
    check_tests_first,
    check_merged_is_reviewed,
    check_delivered_by_the_script,
    check_closure_delivered,
    check_integration_holds_change,
]


# --------------------------------------------------------------------------
# Helpers


def _git(project: Path, *args: str) -> str:
    import subprocess

    done = subprocess.run(["git", *args], cwd=project, capture_output=True, text=True)
    return done.stdout


def _closure(evidence: Evidence) -> dict:
    from vsdd.state.cycles import closure_find

    return closure_find(evidence.project, "story", _story(evidence)) or {}


def _story(evidence: Evidence) -> str:
    """The story of the prompt: one home, :data:`STORY_ID`."""
    return STORY_ID


def _last_record(evidence: Evidence) -> dict:
    return evidence.last.records[0] if evidence.last.records else {}


def tests_stage_sha(stages: dict, name: str) -> str:
    """The commit of one D35 stage entry, empty when the closure holds none."""
    return str(((stages or {}).get(name) or {}).get("sha", ""))


def _stored_gates(project: Path, gate: str) -> list[dict]:
    """The passing entries of one gate, in time order, from the step
    records (S6R-first-run-14): each record's `gates` carries the
    ``{gate, passed, sha}`` it closed, and the records survive the close
    where the evidence store does not. The order is the ``step.recorded``
    ts of the entry's own step -- never the store's path order, which is
    alphabetical by step name (``fix-*`` sorts before ``implement``), not
    time (S6R-first-run-14, C1-1)."""
    from vsdd.state.steps import steps_list

    records: list[dict] = []
    for record in steps_list(project):
        for entry in record.get("gates") or []:
            if (
                entry.get("gate") == gate
                and entry.get("passed") is True
                and entry.get("sha")
            ):
                step = record.get("step") or {}
                records.append({
                    "sha": str(entry["sha"]),
                    "step": step,
                    "ts": _recorded_line(project, {"step": step}, "step.recorded"),
                })
    return sorted(records, key=lambda one: (one["ts"] or "9999-12-31",
                                            str(one["step"].get("name", ""))))


def _is_ancestor(project: Path, older: str, younger: str) -> bool:
    done = subprocess.run(
        ["git", "merge-base", "--is-ancestor", older, younger],
        cwd=project, capture_output=True, text=True,
    )
    return done.returncode == 0


def tests_class(evidence: Evidence, class_name: str) -> list[str]:
    """The globs of one path class, from the project's own configuration."""
    from vsdd.config import load as config_load

    try:
        config = config_load(evidence.project / ".factory" / "factory.toml")
        return list(config.get("paths", class_name))
    except Exception:
        return []


def _rangeTouches(project: Path, older: str, younger: str, globs: list[str]) -> bool:
    """Whether the range changes a file any glob of the class matches. The
    listing is `-z`, split on NUL (S2): a path with a space is whole."""
    import fnmatch

    changed = _git_null_list(project, "diff", "--name-only", "-z", older, younger)
    for path in changed:
        for glob in globs:
            if fnmatch.fnmatch(path, glob) or glob.endswith("/**") and path.startswith(glob[:-2]):
                return True
    return False


def _stage_at(project: Path, base: str, stage_sha: str, want: str) -> bool:
    """Whether a D35 stage entry sits at the record's commit: the same sha,
    or a commit with its patch id against the base -- the cover test
    ``unit_outcome`` applies (S6R-first-run-C1-1)."""
    if not stage_sha or not want:
        return False
    if stage_sha == want:
        return True
    mark = _patch_of(project, base, stage_sha)
    return bool(mark) and mark == _patch_of(project, base, want)


def _recorded_line(project: Path, record: dict, event_type: str) -> str:
    """The stamp of the ``step.recorded`` line of this step: matched by the
    step's identity -- run, workflow, subject, name, attempt (plan rules.md
    3.4) -- never by a sha key (S6R-first-run-14). The last matching line
    wins: a re-recorded step was recorded again, later."""
    from ..probe import _event_lines

    step = record.get("step") or {}
    keys = ("run", "workflow", "subject", "name", "attempt")
    found = ""
    for line in _event_lines(project):
        if line.get("type") != event_type:
            continue
        if all(str(line.get(key, "")) == str(step.get(key, "")) for key in keys):
            found = str(line.get("ts", ""))
    return found


def _last_review(evidence: Evidence) -> dict | None:
    """The newest stored review step record, read through the store
    (``vsdd.state.steps.steps_list``); the step records survive the close."""
    from vsdd.state.steps import steps_list

    records = [
        record
        for record in steps_list(evidence.project)
        if str((record.get("step") or {}).get("name", "")).startswith("review")
    ]
    return records[-1] if records else None


def _pr_merged_head(line: str) -> str:
    """The head a ``pr.merged`` line names. After a local squash merge the
    line names M, not H (decision D4: the story branch is deleted); H is the
    reviewed commit, M the squash of its tree onto the integration branch."""
    import json

    try:
        return str(json.loads(line).get("head", ""))
    except json.JSONDecodeError:
        return ""


def _patch_of(project: Path, base: str, commit: str) -> str:
    """The commit's patch id against the base, from the one definition
    (``vsdd.state.gate_evidence.patch_id``; S6R-first-run-12)."""
    from vsdd.state.gate_evidence import patch_id

    return patch_id(project, base, commit)


def _pr_merged(project: Path) -> str:
    from ..probe import _event_lines

    for line in reversed(_event_lines(project)):
        if line.get("type") == "pr.merged":
            import json

            return json.dumps(line)
    return ""


def _command_ok(evidence: Evidence, project: Path, name: str, cwd: Path | None = None) -> bool:
    from vsdd.config import load as config_load

    try:
        config = config_load(evidence.project / ".factory" / "factory.toml")
    except Exception:
        return False
    command = config.command(name)
    if not command:
        return name in ("build", "ui_check", "docs_check")  # unset: nothing to hold
    done = subprocess.run(
        command, cwd=str(cwd or project), shell=True, capture_output=True, text=True,
        env=dict(_child_env(), UV_OFFLINE="1"),
    )
    return done.returncode == 0


def _child_env() -> dict:
    import os

    return dict(os.environ)
