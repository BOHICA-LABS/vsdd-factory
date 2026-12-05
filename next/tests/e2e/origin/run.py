"""The origin probe's command (plan origin-proof.md 3.4):

    uv run --no-sync python -B tests/e2e/origin/run.py probe|facts [<name> ...]
        [--dir D] [--total USD] [--within MIN] [--claude BIN] [--claude-home H]
        [--assert-only] [--list]
    uv run --no-sync python -B tests/e2e/origin/run.py tested --artifacts DIR ...

Exit 0 when every item passed, 1 when an item failed twice or a try was
not started, 2 when the command refused and nothing was made, 130 when it
was interrupted; ``tested`` exits 0, 1 or 2 by RP 2.1's table.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

#: Run as a script (``python -B tests/e2e/origin/run.py``), the tree root
#: and the plugin's ``py/`` are what make ``tests`` and ``vsdd`` importable.
_HERE = Path(__file__).resolve()
sys.path.insert(0, str(_HERE.parents[3]))
sys.path.insert(0, str(_HERE.parents[3] / "plugins" / "vsdd-factory" / "py"))


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] not in ("probe", "facts", "tested"):
        _usage()
        return 2
    mode = argv[0]
    args = _parser(mode).parse_args(argv[1:])
    if mode == "tested":
        return _tested_main(args)
    from tests.e2e.origin import runner

    return runner.main(mode, list(args.names), args)


def _tested_main(args) -> int:
    from tests.e2e.origin import runner
    from vsdd.doctor import checks_origin

    constant = getattr(checks_origin, "TESTED_THROUGH", "")
    answer = runner.tested([Path(one) for one in args.artifacts], constant)
    print(json.dumps(answer))
    for problem in answer["problems"]:
        print(problem, file=sys.stderr)
    if answer["state"] == "equal":
        return 0
    return 2 if answer["state"] == "unmeasured" else 1


def _parser(mode: str) -> argparse.ArgumentParser:
    if mode == "tested":
        parser = argparse.ArgumentParser(prog=f"run.py {mode}")
        parser.add_argument("--artifacts", nargs="+", required=True)
        return parser
    parser = argparse.ArgumentParser(prog=f"run.py {mode}")
    parser.add_argument("names", nargs="*")
    parser.add_argument("--dir", default="")
    parser.add_argument("--total", default=None)
    parser.add_argument("--within", default=None)
    parser.add_argument("--claude", default="claude")
    parser.add_argument("--claude-home", dest="claude_home", default="")
    parser.add_argument("--plugin-source", dest="plugin_source", default="")
    parser.add_argument("--assert-only", dest="assert_only", action="store_true")
    parser.add_argument("--list", dest="list", action="store_true")
    return parser


def _usage() -> None:
    print(
        "usage: run.py probe|facts [<name> ...] [--dir D] [--total USD] [--within MIN]"
        " [--claude BIN] [--claude-home H] [--assert-only] [--list]\n"
        "       run.py tested --artifacts DIR [DIR ...]",
        file=sys.stderr,
    )


if __name__ == "__main__":
    sys.exit(main())
