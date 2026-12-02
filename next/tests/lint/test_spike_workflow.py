"""The spike workflow's lint: the node suite through pytest, the name grammar
tied to the tool's own, and the dictated spike commands held to the runner's
method (plan widen/wave-3/wf-spike-discover.md 7, the ``ls::`` rows).
Standard library only."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
SCRIPT = NEXT / "plugins" / "vsdd-factory" / "workflows" / "spike.js"
METHOD = NEXT / "plugins" / "vsdd-factory" / "methods" / "spike.md"


@pytest.fixture
def _plugin_on_path(monkeypatch: pytest.MonkeyPatch):
    """The shipped package's import root, restored after every test."""
    monkeypatch.syspath_prepend(str(NEXT / "plugins" / "vsdd-factory" / "py"))


def test_ls_node() -> None:
    """The spike scenario suite passes in node (ls::node)."""
    proc = subprocess.run(
        ["node", "--test", "tests/workflows/spike.test.mjs"],
        cwd=NEXT,
        capture_output=True,
        text=True,
        timeout=600,
    )
    out = (proc.stdout + proc.stderr)[-8000:]
    assert proc.returncode == 0, f"node spike tests failed:\n{out}"


@pytest.mark.usefixtures("_plugin_on_path")
def test_name_grammar() -> None:
    """The script's NAME constant is the tool's own spike-name grammar, read
    from the shipped state module (ls::name_grammar; plan 4.3)."""
    from vsdd.state import spikes

    source = SCRIPT.read_text(encoding="utf-8")
    match = re.search(r"const NAME = /\^(.+)\$/", source)
    assert match, "the script names no NAME constant"
    assert f'^{match.group(1)}$' == spikes.NAME_RE.pattern, (match.group(1), spikes.NAME_RE.pattern)
    # And the object-form refusals carry the same shape: the scenario's refs of the plan's 5.1
    # — a name with a space, an accent, a glob or a climb is refused before any survey.
    for bad in ("ba d", "é", "*", "../x", "-x", ""):
        assert spikes.NAME_RE.fullmatch(bad) is None or bad == "", bad


def test_relay_lost_literal() -> None:
    """The close classifier's RELAY_LOST is the stamped relay()'s own word after
    two dead clerk calls, letter for letter (WR-wf-spike-discover-C1-1): a
    classifier that drifts from the relay's literal reads a lost answer as a
    refusal, or a refusal as silence."""
    source = SCRIPT.read_text(encoding="utf-8")
    stamped = re.search(
        r"return \{ \.\.\.emptyOf\(schema\), ok: false, error: '([^']+)' \}", source)
    assert stamped, "the stamped relay() states no lost-answer literal"
    mine = re.search(r"const RELAY_LOST = '([^']+)'", source)
    assert mine, "the script's close classification names no RELAY_LOST literal"
    assert mine.group(1) == stamped.group(1), (mine.group(1), stamped.group(1))


def test_method_commands() -> None:
    """Every spike subcommand and option of the dictated prompts is in the
    runner's method (ls::method_commands; plan 4.3): the commands are read
    from the dumped runs of the shipped script, and each names no subcommand
    or option the method does not teach."""
    method = METHOD.read_text(encoding="utf-8")
    dumped_lines: list[str] = []
    for scenario in ("quick", "open", "close"):
        proc = subprocess.run(
            ["node", "tests/workflows/spike_scenario.mjs", "dump", scenario],
            cwd=NEXT, capture_output=True, text=True, timeout=120,
        )
        assert proc.returncode == 0, f"dump {scenario} failed:\n{proc.stdout}\n{proc.stderr}"
        calls = json.loads(proc.stdout)["calls"]
        for call in calls:
            dumped_lines.extend(call["commands"])
    assert dumped_lines, "the dumped runs dictate no spike command"
    spike_lines = [line for line in dumped_lines if re.search(r"spike (open|record|close)", line)]
    assert spike_lines, "the dumped runs dictate no spike command"
    for line in spike_lines:
        for option in re.findall(r"--[a-z-]+", line):
            if option == "--json":
                continue
            # The option is taught in some code span of the method (a shape or a command).
            taught = re.search(r"`[^`]*" + re.escape(option) + r"[^`]*`", method)
            assert taught, f"{option} of {line!r} is not in methods/spike.md"
        sub = re.search(r"spike (open|record|close)", line)
        assert sub is not None, line
        assert sub.group(1) in method, sub.group(1)
