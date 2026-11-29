"""The ``vsdd story new-fix`` command (plan widen/wave-3/delivery-governed.md
3.5; spec commands/story-new-fix.md).

Argument checking and the reply: the work is :func:`vsdd.delivery.newfix.new_fix`,
run in the caller's process — the command writes fix stories and admits them,
and the relay reads the units at once. A usage defect is ``Refuse`` (exit 2):
no mode or two, a ``--round`` that is no positive integer or absent where it
is owed, an unsafe id.
"""

from __future__ import annotations

from ..cli.dispatch import Command, Refuse, Reply
from ..state.store import StoreRefused, safe_segment

_SUMMARY = "write the fix stories of a wave, verify or maintenance run and admit each"


def _configure(parser) -> None:
    group = parser.add_argument_group()
    group.add_argument("--wave", default="", help="the wave whose fix round is served")
    group.add_argument("--verify", action="store_true", help="serve a verify run")
    group.add_argument("--maintain", action="store_true", help="serve a maintenance run")
    group.add_argument("--round", dest="round_number", type=int, default=0,
                       help="the fix round the run serves")
    group.add_argument("--run", required=True, help="the run the caller works in")


def _positive(text) -> int:
    try:
        number = int(text)
    except (TypeError, ValueError):
        raise Refuse(f"--round needs a positive integer, not {text!r}") from None
    if number < 1:
        # an absent --round (0) is one owed, not a mistyped one (3.5)
        raise Refuse("--round needs a positive integer")
    return number


def run(inv, args) -> Reply:
    from .newfix import new_fix

    chosen = []
    if getattr(args, "wave", ""):
        chosen.append("wave")
    if getattr(args, "verify", False):
        chosen.append("verify")
    if getattr(args, "maintain", False):
        chosen.append("maintain")
    if len(chosen) != 1:
        raise Refuse("one of --wave <id>, --verify or --maintain is needed")
    mode = chosen[0]
    wave = str(getattr(args, "wave", "") or "")
    round_number = getattr(args, "round_number", 0) or 0
    if mode == "maintain":
        if round_number:
            round_number = _positive(round_number)
    else:
        round_number = _positive(round_number)
    if mode == "wave":
        if not wave:
            raise Refuse("--wave needs a wave id")
        try:
            safe_segment(wave)
        except StoreRefused as exc:
            raise Refuse(f"the wave id is not safe: {exc}") from exc
    run_id = str(getattr(args, "run", "") or "")
    if not run_id:
        raise Refuse("--run needs a run id")
    try:
        safe_segment(run_id)
    except StoreRefused as exc:
        raise Refuse(f"the run id is not safe: {exc}") from exc
    result = new_fix(inv.root, run_id=run_id, wave=wave, verify=mode == "verify",
                     maintain=mode == "maintain", round_number=round_number)
    return Reply.of(result, 0 if result.get("ok") else 1)


COMMANDS = (
    Command(
        words=("story", "new-fix"),
        summary=_SUMMARY,
        run=run,
        configure=_configure,
        needs="mounted",
        output="survey",
        failure={},
    ),
)
