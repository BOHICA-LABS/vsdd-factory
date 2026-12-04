"""The ``vsdd release`` command (plan widen/wave-4/release.md 3.1).

The cheap half of the job: it checks what a caller causes — the run, the
cycle, the layout — and attaches the release job. The command re-attaches
while the job runs and answers the result object, the release-result schema;
a result made for another run is not served: attach again, as ``story
deliver`` does.
"""

from __future__ import annotations

from ..cli.dispatch import Command, Refuse, Reply
from . import release

_SUMMARY = ("run the release of one cycle as one job: the release commit, the "
            "release branch, the tag, the publish commands, the baseline, and "
            "the target branch last")

_JOB = "release"


def _configure(parser) -> None:
    parser.add_argument("--run", required=True, help="the run the caller works in")


def _marker_of(inv) -> dict | None:
    if not inv.caller_key:
        return None
    from ..state.callers import caller

    return caller(inv.caller_key, project=inv.root)


def _session_of(marker: dict | None, inv) -> str:
    if marker and marker.get("session_id"):
        return str(marker["session_id"])
    environ = getattr(inv, "environ", {}) or {}
    return str(environ.get("VSDD_SESSION", "") or "")


def _limit_of(root, config, cycle: str) -> int:
    """``limits.gate_minutes`` plus, in ``pr`` mode, the CI wait for each
    landing the run's cycle has (3.1: two; a hotfix three). The kind is the
    run cycle's own, never the first open cycle's (WR-release-10). The
    defaults are the configuration loader's own (WR-release-15)."""
    from .release import _default

    try:
        minutes = int(config.get("limits", "gate_minutes"))
    except (AttributeError, KeyError, TypeError, ValueError):
        minutes = int(_default("limits", "gate_minutes"))
    mode = str(_default("delivery", "mode"))
    landings = 2
    try:
        mode = str(config.get("delivery", "mode") or _default("delivery", "mode"))
    except (AttributeError, KeyError, TypeError):
        mode = str(_default("delivery", "mode"))
    if mode == "pr":
        try:
            ci = int(config.get("delivery", "ci_wait_minutes"))
        except (AttributeError, KeyError, TypeError, ValueError):
            ci = int(_default("delivery", "ci_wait_minutes"))
        landings = 3 if _cycle_kind(root, cycle) == "hotfix" else 2
        minutes += ci * landings
    return minutes * 60


def _cycle_kind(root, cycle: str) -> str:
    from ..state.cycles import cycle_read

    try:
        record = cycle_read(root, cycle) or {}
    except Exception:  # noqa: BLE001 - the limit is only ever a number
        return ""
    return str(record.get("kind", "") or "")


def _result_reply(data: dict) -> Reply:
    ok = bool(data.get("ok"))
    return Reply.of(data, 0 if ok else 1)


def _run(inv, args) -> Reply:
    run_id = str(getattr(args, "run", "") or "")
    root = inv.root
    config = inv.config  # a ConfigError escapes: the dispatcher exits 2
    from ..state.cycles import cycle_read
    from ..state.runs import run_require
    from ..state.store import StoreRefused

    try:
        record = run_require(root, run_id)
    except StoreRefused as exc:
        return _refused_result(f"the run could not serve ({exc.code}): {exc}")
    workflow = str(record.get("workflow", "") or "")
    if workflow != _JOB:
        return _refused_result(
            f"run {run_id!r} runs {workflow or 'no workflow'}, not {_JOB}")
    cycle = str(record.get("cycle", "") or "")
    if not cycle or cycle_read(root, cycle) is None:
        return _refused_result(f"the run's cycle {cycle!r} has no cycle record")
    if str(config.get("project", "layout") or "single") == "hub":
        return _refused_result("the project layout is a hub: its release is not "
                               "built yet")
    marker = _marker_of(inv)
    session_id = _session_of(marker, inv)
    from ..schema import validate
    from ..state.store import registry, schema_of

    result = _attach(root, run_id, cycle, session_id, config, inv)
    pending = result.get("state") == "pending"
    if not pending:
        problems = validate(result, schema_of("release-result"), registry())
        if problems:
            raise Refuse("the release result fails its schema: "
                         + "; ".join(str(one) for one in problems[:5]))
    return _result_reply(result)


def _refused_result(message: str) -> Reply:
    return Reply.of(release.result("", ok=False, error=message), 1)


def _attach(root, run_id: str, cycle: str, session_id: str, config, inv) -> dict:
    """Attach, twice at most: a result made for another run is not served —
    attach again, as ``story deliver`` does (plan 3.1)."""
    from . import jobs

    spec = jobs.JobSpec(
        command=_JOB,
        subject=cycle,
        commit="",
        work="vsdd.gates.release:work",
        args={"cycle": cycle, "run": run_id, "session": session_id},
        error_shape=empty_of_release(),
        session_id=session_id or None,
        limit_seconds=_limit_of(root, config, cycle),
    )
    outcome = jobs.attach(root, spec, wait=inv.wait, retry=inv.retry_command())
    result = dict(outcome.output)
    if not outcome.pending and result.get("run") and result["run"] != run_id:
        outcome = jobs.attach(root, spec, wait=inv.wait, retry=inv.retry_command())
        result = dict(outcome.output)
    result.pop("run", None)
    return result


def empty_of_release() -> dict:
    from ..cli.dispatch import empty_of

    return empty_of("release-result")


COMMANDS = (
    Command(
        words=("release",),
        summary=_SUMMARY,
        run=_run,
        configure=_configure,
        needs="mounted",
        output="release-result",
        failure={},
    ),
)
