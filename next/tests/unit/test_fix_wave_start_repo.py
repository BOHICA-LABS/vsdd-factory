"""The wave script's dictated start line, measured against the tool's own grammar (ORCH-1292).

``env start`` at a hub refuses a start that is no story's unless the member is named
(``gates/env.py::_site_of``, held by ``tests/unit/test_hub_gates.py::test_env``), so the start
line the wave script dictates for its UI review and holdout evaluators names the member where
the run is a member's (``config.frame.repo``), and names none in a single project. The test
reads the dictated line from the scenario module's dump form, for a run with ``repo=api`` and
for a run with none, and parses it with ``env start``'s own registered argparse parser, as
``tests/unit/test_wf_wave_seam.py`` parses a clerk line: no usage error, the parsed member
``api`` and none. The test only parses; in process, nothing is started or stopped. Standard
library only, plus the shipped package and node for the harness.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
SCENARIO = NEXT / "tests" / "workflows" / "wave_scenario.mjs"

_START_LINE = re.compile(r"`(vsdd -C \S+ env start [^`]*)`")


def _node() -> str:
    node = shutil.which("node")
    if not node:
        raise AssertionError("node is not on PATH; the wave dump form cannot run")
    return node


def _dictated_start_lines(overlay: dict) -> list[str]:
    """The ``env start`` commands the script dictates on the ``clean`` scenario laid with
    ``overlay``, read off the harness dump form, unique, in the order first dictated."""
    import tempfile

    tmp = Path(tempfile.mkdtemp(prefix="fix-wave-start-repo-"))
    overlay_file = tmp / "overlay.json"
    overlay_file.write_text(json.dumps(overlay), encoding="utf-8")
    try:
        proc = subprocess.run(
            [_node(), str(SCENARIO), "dump", "clean", str(overlay_file)],
            cwd=NEXT, capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL,
        )
        assert proc.returncode == 0, proc.stderr
        dumped = json.loads(proc.stdout)
    finally:
        overlay_file.unlink(missing_ok=True)
        tmp.rmdir()
    lines = []
    for call in dumped["calls"]:
        for match in _START_LINE.finditer(call.get("prompt", "")):
            line = match.group(1)
            if line not in lines:
                lines.append(line)
    return lines


def _parsed_arguments(line: str):
    """One dictated line parsed by ``env start``'s own registered parser; a usage error fails
    here (the grammar of ``tests/unit/test_wf_wave_seam.py::_parse_or_fail``, returning the
    namespace instead of void so the parsed member is read)."""
    from vsdd.cli.dispatch import _Parser, commands as dispatch_commands

    words = line.split()
    if words and words[0] == "vsdd":
        words = words[1:]
    if words and words[0] == "-C":  # the program's own -C, before the command's words
        words = words[2:]
    table = dispatch_commands()
    best = None
    for registered in table:
        if words[:len(registered)] == list(registered) and (best is None or len(registered) > len(best)):
            best = registered
    assert best is not None, f"{line}: no registered command matches"
    assert tuple(best)[-2:] == ("env", "start"), f"{line}: not an env start line: {best}"
    parser = _Parser(prog=f"vsdd {' '.join(best)}")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    parser.add_argument("--wait", metavar="SECONDS", default=None, help="re-attach to a long command")
    command = table[best]
    if command.configure is not None:
        command.configure(parser)
    return parser.parse_args(words[len(best):])


def test_dictated_start_line_carries_the_member_at_a_hub() -> None:
    """The start line dictated for a run with repo=api names the member for the tool's parser;
    the line of a run with no repo names none, the single project's own line."""
    member = _dictated_start_lines({"args": "W-1 repo=api"})
    assert member, "the harness dictated no start line for a member run"
    for line in member:
        args = _parsed_arguments(line)
        assert args.repo == "api", f"{line}: the member is not named: repo {args.repo!r}"
        assert args.subject == "W-1.api", f"{line}: the subject moved: {args.subject!r}"
        assert args.head, f"{line}: no head: {args.head!r}"

    single = _dictated_start_lines({})
    assert single, "the harness dictated no start line for a single project's run"
    for line in single:
        args = _parsed_arguments(line)
        assert args.repo == "", f"{line}: a member named where the run has none: {args.repo!r}"
        assert args.subject == "W-1", f"{line}: the subject moved: {args.subject!r}"
        assert args.head, f"{line}: no head: {args.head!r}"
