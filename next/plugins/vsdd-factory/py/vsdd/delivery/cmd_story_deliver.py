"""The ``vsdd story deliver`` command (plan delivery.md 3.1; D1).

The cheap half of the delivery: parse, read the caller marker for the session
id, build the job spec keyed by the story, attach. The whole delivery runs in
the worker, so a killed call loses nothing; every call of a clerk waits on the
same job by running the command again.
"""

from __future__ import annotations

from pathlib import Path

from ..cli.dispatch import Command, Refuse, Reply
from ..gates import jobs
from .deliver import EMPTY

_SUMMARY = "land the story on the target branch (local mode) and remove its worktree"


def _configure(parser) -> None:
    parser.add_argument("--story", required=True, help="the story id (S-<n>.<n>)")
    parser.add_argument("--run", required=True, help="the run the caller works in")


def _story_id(text: str) -> str:
    from ..project import classify_worktree

    if not text:
        raise Refuse("--story needs a story id")
    classified = classify_worktree(text)
    if classified is None or classified.kind != "story":
        raise Refuse(f"{text!r} is not a story id")
    return text


def _marker_of(inv) -> dict | None:
    if not inv.caller_key:
        return None
    from ..state.callers import caller

    return caller(inv.caller_key, project=inv.root)


def _limit_seconds(root) -> int:
    """The job's limit (plan delivery-pr.md 3.1): in ``pr`` mode the CI wait
    rides on the gates' minutes, so the limit is
    ``(limits.gate_minutes + delivery.ci_wait_minutes) * 60``. Local mode
    waits for no CI: its limit is the gates' minutes alone."""
    from ..config import load
    from . import checks

    config = load(Path(root) / ".factory" / "factory.toml")
    gate = int(config.get("limits", "gate_minutes"))
    if checks.delivery_mode(config) != "pr":
        return gate * 60
    wait = int(config.get("delivery", "ci_wait_minutes"))
    return (gate + wait) * 60


def run(inv, args) -> Reply:
    story = _story_id(getattr(args, "story", ""))
    run_id = str(getattr(args, "run", "") or "")
    if not run_id:
        raise Refuse("--run needs a run id")
    marker = _marker_of(inv)
    session = str(marker.get("session_id", "") or "") if marker else ""
    spec = jobs.JobSpec(
        command="story deliver",
        subject=story,
        commit="",  # the key holds no commit: delivery is keyed by the story
        work="vsdd.delivery.deliver:work",
        args={"story": story, "run": run_id, "session": session},
        error_shape=dict(EMPTY),
        session_id=session or None,
        limit_seconds=_limit_seconds(inv.root),
    )
    outcome = jobs.attach(inv.root, spec, wait=inv.wait, retry=inv.retry_command())
    result = outcome.output
    # D1: a result made for another run is not served — attach again.
    if (
        not outcome.pending
        and isinstance(result, dict)
        and result.get("run")
        and result["run"] != run_id
    ):
        outcome = jobs.attach(inv.root, spec, wait=inv.wait, retry=inv.retry_command())
        result = outcome.output
    result = dict(result)
    result.pop("run", None)
    # The result's shape is work()'s promise (3.5, S4R-delivery-12): it is
    # checked there, and a defect leaves work() for the job layer's "" row —
    # the command never trades a real result for a usage exit.
    code = 0 if result.get("ok") else 1
    return Reply.of(result, 0 if result.get("state") == "pending" else code)


COMMANDS = (
    Command(
        words=("story", "deliver"),
        summary=_SUMMARY,
        run=run,
        configure=_configure,
        needs="mounted",
        output="delivery-data",
        failure={},
    ),
)
