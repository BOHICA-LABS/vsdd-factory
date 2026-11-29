"""The ``vsdd plan schedule`` command (commands/plan-schedule.md): one job
(commands/gate-plan.md 3.4) that layers the waves, assigns the scenarios,
measures the plan gate, records the baseline check, and estimates."""

from __future__ import annotations

from ..cli.dispatch import Command, Refuse, Reply
from ..state.digests import digest
from ..state.runs import run_require
from . import gate_plan
from . import planlib as PL
from . import schedule


def _configure(parser) -> None:
    parser.add_argument("--run", required=True, help="the live plan run")


def _result_ok(result: dict) -> bool:
    return bool(result.get("ok")) and bool(result.get("passed"))


def _measure(inv, subject: str, run: str) -> dict:
    """The command's reads, inside the guard (3.4): the run, the cycle's
    stories and the plan's digest are the stores' to refuse, and a refusal
    answers ``ok: false``, exit 1, with the class — never an internal error."""
    record = run_require(inv.root, run)
    cycle = str(record.get("cycle", ""))
    route = PL.stored_route(inv.root, cycle)
    if route in ("trivial", "bugfix", "hotfix"):
        raise PL.PlanRefused(
            "not_standard",
            f"plan schedule runs on the standard route; the route is {route}",
        )
    stories = PL.stories_of(inv.root, cycle)
    rels = [one["rel"] for one in stories]
    plan_digest = digest([rel for rel in rels if (inv.root / rel).is_file()],
                         root=inv.root) if rels else ""
    job = schedule.job_spec(cycle=cycle, plan_digest=plan_digest, run=run,
                            sha=gate_plan.plan_sha(inv.root, cycle))
    outcome = schedule.attach(inv.root, job, wait=inv.wait, retry=inv.retry_command())
    output = dict(outcome.output)
    output["pending"] = bool(outcome.pending)
    if outcome.pending:
        output.setdefault("ok", True)
        output.setdefault("state", "pending")
    return output


def _run(inv, args) -> Reply:
    if not inv.root:
        raise Refuse("this is not an initialised vsdd-factory project")
    guarded = PL.guarded(_measure, gate="plan",
                         subject=lambda *_parts: "plan")
    result = guarded(inv, "", str(args.run or ""))
    pending = bool(result.pop("pending", False))
    result.pop("run", None)
    if pending or _result_ok(result):
        return Reply.of(result, 0)
    return Reply.of(result, 1)


COMMANDS = (
    Command(
        words=("plan", "schedule"),
        summary="layer the waves, assign the scenarios, run the plan gate, "
                "record the baseline check and estimate",
        run=_run,
        configure=_configure,
        needs="mounted",
        output="gate-result",
        failure={"gate": "plan", "subject": "plan"},
    ),
)
