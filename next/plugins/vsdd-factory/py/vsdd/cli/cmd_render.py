"""``vsdd render diagram`` on the command line (package T5;
commands/render-diagram.md).

One table from the source's suffix to the engine and its arguments (D7):
a Mermaid file renders through the pinned package run with ``npx``; an
Excalidraw or draw.io file goes to the program of its name on ``PATH``, and
when no program is there the source file is the deliverable and the call
still succeeds (D6). A diagram goes to its engine unread.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from ..cli.dispatch import Command, Refuse, Reply
from ..export import engine

_SUMMARY = "render a Mermaid, Excalidraw or draw.io diagram to SVG or PNG"

_SUFFIXES = (".mmd", ".excalidraw", ".drawio")

#: The engines that are programs of the person's ``PATH`` rather than pins.
_ON_PATH = {".excalidraw": "excalidraw", ".drawio": "drawio"}


def _configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "file",
        metavar="<file.mmd|.excalidraw|.drawio>",
        help="the diagram's source file",
    )
    parser.add_argument(
        "--format", choices=("svg", "png"), default="svg", help="the output format (svg, by default)"
    )
    parser.add_argument(
        "--out",
        metavar="<file>",
        default=None,
        help="where the rendered file goes (beside the source, by default)",
    )
    parser.add_argument("--replace", action="store_true", help="replace an existing target")


def _engine_argv(source: Path, outfile: Path, suffix: str) -> list[str]:
    """The engine's argv of D7, one row per suffix."""
    if suffix == ".mmd":
        return [
            "npx",
            "--no",
            "--",
            engine.ENGINE_PINS["mermaid"],
            "-q",
            "-i",
            str(source),
            "-o",
            str(outfile),
        ]
    if suffix == ".excalidraw":
        return ["excalidraw", "render", str(source), "--out", str(outfile)]
    if suffix == ".drawio":
        return ["drawio", "--export", "--output", str(outfile), str(source)]
    raise Refuse(f"{source} does not end in one of {', '.join(_SUFFIXES)}")


def _run(inv, args: argparse.Namespace) -> Reply:
    source = Path(args.file)
    if not source.is_absolute():
        source = inv.start / source
    # No symlink is resolved: the default target stands beside the file the
    # call names, and the engines follow the link themselves.
    suffix = source.suffix
    if suffix not in _SUFFIXES:
        raise Refuse(f"{source} does not end in one of {', '.join(_SUFFIXES)}")
    if suffix == ".mmd":
        engine.require_node(inv.environ)
    engine.read_source(source, suffixes=_SUFFIXES, decode=False)
    fmt = args.format
    out = None
    if args.out is not None:
        out = Path(args.out)
        if not out.is_absolute():
            out = inv.start / out
    program = _ON_PATH.get(suffix)
    # Every refusal of the target but its existence is answered whether the
    # exporter is there or not (plan 5.1: the command refuses what it could
    # not write, exit 2); only the exists check is waived for a call with no
    # exporter, which writes nothing.
    has_exporter = program is None or engine.program_available(program, inv.environ)
    target = engine.resolve_target(
        source,
        fmt=fmt,
        out=out,
        replace=bool(args.replace),
        root=inv.root,
        check_exists=has_exporter,
    )
    if not has_exporter:
        # Answered here, on the one lookup: deliver is never called with the
        # source as a target, so a program that appears on PATH in between
        # cannot smuggle an engine run past the answer (and with --replace an
        # engine never runs over the source itself).
        return Reply.of(
            engine.no_exporter_result(
                source=source, fmt=fmt, engine_name=program or "", program=program or ""
            ),
            0,
        )

    def build(private: Path) -> list[str]:
        return _engine_argv(source, private / f"out.{fmt}", suffix)

    result, code = engine.deliver(
        build,
        source=source,
        target=target,
        fmt=fmt,
        engine=engine.ENGINE_PINS["mermaid"] if suffix == ".mmd" else (program or ""),
        setup_kind="mermaid" if suffix == ".mmd" else None,
        replace=bool(args.replace),
        environ=inv.environ,
    )
    return Reply.of(result, code)


COMMANDS = (
    Command(
        words=("render", "diagram"),
        summary=_SUMMARY,
        run=_run,
        configure=_configure,
        needs="initialised",
    ),
)
