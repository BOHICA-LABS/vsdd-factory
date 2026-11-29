"""The ``vsdd gate plan`` command (commands/gate-plan.md): the plan checks,
and — with ``--story --run`` — one story judged and, on a fast route,
admitted."""

from __future__ import annotations

from ..cli.dispatch import Command, Refuse, Reply
from . import gate_plan


def _configure(parser) -> None:
    parser.add_argument("--story", default="", help="one story: judge and admit it")
    parser.add_argument("--run", default="", help="the run the story is admitted to")
    parser.add_argument("--cycle", default="", help="the cycle, when several are open")


def _run(inv, args) -> Reply:
    story = str(getattr(args, "story", "") or "")
    run = str(getattr(args, "run", "") or "")
    cycle = str(getattr(args, "cycle", "") or "")
    if story and not run:
        raise Refuse("--story needs --run <id>: the run the story is admitted to")
    if story:
        result = gate_plan.measure_story(inv.root, story, run, wait=inv.wait,
                                         retry=inv.retry_command(), cycle=cycle)
    else:
        result = gate_plan.measure(inv.root, "", "", wait=inv.wait,
                                   retry=inv.retry_command(), cycle=cycle)
    result.pop("run", None)
    if result.get("ok") and result.get("passed"):
        return Reply.of(result, 0)
    return Reply.of(result, 1)


COMMANDS = (
    Command(
        words=("gate", "plan"),
        summary="check the plan; --story judges one story and admits it on a fast route",
        run=_run,
        configure=_configure,
        needs="mounted",
        output="gate-result",
        failure={"gate": "plan", "subject": "plan"},
    ),
)
