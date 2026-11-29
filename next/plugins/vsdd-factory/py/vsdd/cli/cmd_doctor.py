"""``vsdd doctor`` (command doctor.md, plan doctor.md 3.1): the operator's
table of checks, and ``--install-shim`` for the terminal shim.

Every path of 3.1 keys the same object: ``state``, ``root``, ``checks``,
``branches``, ``counts`` and ``shim``. Exit 0 when nothing failed, exit 1
when a check failed (D1: only ``fail`` stops a factory run), exit 2 for
usage and for a shim this plugin did not write (the dispatcher's refusal).
An invalid ``factory.toml`` is a line, never exit 2.
"""

from __future__ import annotations

from .dispatch import Command, Reply

__all__ = ["COMMANDS"]


def configure(parser) -> None:
    parser.add_argument(
        "--install-shim", action="store_true",
        help="write the terminal shim at ~/.local/bin/vsdd",
    )


def run(invocation, args) -> Reply:
    from ..doctor import report as dreport
    from ..doctor import shim as dshim
    from ..doctor import table as table_module

    if getattr(args, "install_shim", False):
        return _install_shim(invocation, dshim, dreport)
    env = table_module.environment(invocation)
    built = dreport.build(env)
    return Reply(ok=built["ok"], data={key: value for key, value in built.items()
                                       if key != "ok"}, text=dreport.render(built))


def _install_shim(invocation, dshim, dreport) -> Reply:

    target, action = dshim.install(dict(invocation.environ))
    built = dreport.install_report(
        invocation.condition,
        str(invocation.root) if invocation.root is not None else "",
        {"path": str(target), "action": action},
    )
    return Reply(ok=built["ok"], data={key: value for key, value in built.items()
                                       if key != "ok"},
                 text=_shim_text(target, action))


def _shim_text(target, action: str) -> str:
    if action == "unchanged":
        return f"the shim at {target} is this plugin's and stays\n"
    return f"the shim at {target} was {action}\n"


COMMANDS = (
    Command(
        words=("doctor",),
        summary="check the machine, the project, the sandbox needs and the delivery",
        run=run,
        configure=configure,
        needs="none",
    ),
)
