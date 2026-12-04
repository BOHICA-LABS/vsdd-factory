"""The ingest workflow's lint: the node suite through pytest, the ties of the
script's constants to the shipped policy tables, and the build check
(plan widen/wave-3/wf-ingest.md 7, the ``lint::`` rows). Standard library
only, plus the shipped package and tools/build.py."""

from __future__ import annotations

import functools
import hashlib
import importlib.util
import json
import re
import signal
import subprocess
import tomllib
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
SCRIPT = NEXT / "plugins" / "vsdd-factory" / "workflows" / "ingest.js"
SCENARIO = NEXT / "tests" / "workflows" / "ingest_scenario.mjs"
MANIFEST = NEXT / "plugins" / "vsdd-factory" / "py" / "vsdd" / "hooks" / "workflow-scripts.toml"

_spec = importlib.util.spec_from_file_location("vsdd_build", NEXT / "tools" / "build.py")
_build = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(_build)

# The hand-written region of the script: everything outside the stamped prelude.
SOURCE = SCRIPT.read_text(encoding="utf-8")
_OPEN = '>' * 3 + ' stamped:prelude'
_CLOSE = '<' * 3 + ' stamped:prelude'
_START = SOURCE.index('// ' + _OPEN)
_END = SOURCE.index('// ' + _CLOSE)
HAND_WRITTEN = SOURCE[:_START] + SOURCE[_END + len('// ' + _CLOSE):]

# The step table of the plan's 3.3 has one home: the scenario module's stepRows
# (WR-wf-ingest-14), read here through its table command. TABLE maps the row's
# key to (agent, method, data kind); the agent is '' for the fixer row, whose
# agent is the finding's owner, and whose method is the FIXERS map of the script.
@functools.lru_cache(maxsize=1)
def _scenario_table() -> dict:
    proc = subprocess.run(
        ["node", str(SCENARIO), "table"],
        cwd=NEXT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    rows = json.loads(proc.stdout)
    return {
        row["key"]: (row["agent"] or None, row["method"] or None, row["data"] or None)
        for row in rows
    }


TABLE = _scenario_table()

DATA_FIELDS = {
    "review": ("reviewed_sha", "findings", "claim_checks", "coverage"),
    "fix": ("resolutions",),
    "modules": ("modules",),
}


def _tap_not_ok(output: str) -> list[str]:
    """Every ``not ok`` block of a TAP stream whole: the line and its
    indented body (the YAML diagnostics node's TAP reporter prints)."""
    blocks: list[str] = []
    held: list[str] = []
    for line in output.splitlines():
        if line.startswith("not ok"):
            if held:
                blocks.append("\n".join(held))
            held = [line]
        elif held and line.startswith((" ", "\t")):
            held.append(line)
        elif held:
            blocks.append("\n".join(held))
            held = []
    if held:
        blocks.append("\n".join(held))
    return blocks


def _signal_name(returncode: int) -> str:
    """The signal's name when a process died by one (a negative return code
    of ``subprocess.run``), else ``""``."""
    if returncode >= 0:
        return ""
    try:
        return signal.Signals(-returncode).name
    except ValueError:
        return str(-returncode)


def _failure_message(returncode: int, stdout: str, stderr: str) -> str:
    """The message of ``test_lint_node``'s assertion: every ``not ok`` block
    whole and the dying signal first, the last 8000 characters of the output
    after them (finding widen-survey-build-r5-C2-1: a node run that ends
    early, or fails far before the end of its own output, must name its
    subtest, which a tail alone loses)."""
    not_ok = _tap_not_ok(stdout)
    head = "\n\n".join(not_ok) if not_ok else "(no `not ok` block in the TAP stream)"
    where = _signal_name(returncode)
    signal_line = f"died by signal {where}\n" if where else ""
    tail = (stdout + stderr)[-8000:]
    return f"node ingest tests failed:\n{signal_line}{head}\n----- tail -----\n{tail}"


def test_lint_node() -> None:
    """The ingest scenario suite passes in node (lint::node)."""
    proc = subprocess.run(
        ["node", "--test", "--test-reporter=tap", "tests/workflows/ingest.test.mjs"],
        cwd=NEXT,
        capture_output=True,
        text=True,
        timeout=600,
    )
    assert proc.returncode == 0, _failure_message(proc.returncode, proc.stdout, proc.stderr)


def test_the_failure_message_names_its_subtest() -> None:
    """A TAP stream whose one failure lies more than 8,000 characters before
    its end gives a message that names the failing subtest, ahead of the tail
    (finding widen-survey-build-r5-C2-1); the tail alone would lose it. The
    block is carried whole, its YAML body with it, and a death by a signal
    names the signal (finding co-tests-sweeps-C1-1)."""
    filler = "# padding that keeps the failure far before the end\n" * 250
    stream = (
        "TAP version 13\n1..2\nok 1 - the passing subtest\n"
        "not ok 2 - the failing subtest of the message\n"
        "    ---\n    message: the scenario refused the row\n    ...\n" + filler
    )
    message = _failure_message(1, stream, "")
    assert "not ok 2 - the failing subtest of the message" in message
    assert message.index("not ok 2 - the failing subtest") < message.index("----- tail -----")
    # The not-ok block is whole: its indented YAML body rides in the message,
    # ahead of the tail (a helper that keeps the `not ok` line alone fails here).
    assert "message: the scenario refused the row" in message
    assert message.index("message: the scenario refused the row") < message.index("----- tail -----")
    # A process that died by a signal names it (SIGKILL is signal 9); a clean
    # exit names none (a helper that never names a signal fails here).
    assert "died by signal SIGKILL" in _failure_message(-9, stream, "")
    assert "died by signal" not in _failure_message(1, stream, "")
    assert "the failing subtest" not in stream[-8000:], "the sample is no longer a far failure"
    # The verdict is unchanged by the reporter: a green node run is no failure.
    assert _tap_not_ok("TAP version 13\n1..2\nok 1 - one\nok 2 - two\n") == []


def test_the_message_helpers_hold_their_branches() -> None:
    """One case per branch of ``_tap_not_ok`` and ``_signal_name``, the two
    helpers behind test_lint_node's message (finding co-tests-sweeps-C2-1):
    where a TAP stream is cut into blocks, and when a dying signal is
    named."""
    streams = [
        # Two `not ok` blocks back to back, no line between them:
        # two blocks, each whole.
        (
            "not ok 1 - the first block\n    ---\n    message: the first refusal\n"
            "not ok 2 - the second block\n    ---\n    message: the second refusal\n",
            [
                "not ok 1 - the first block\n    ---\n    message: the first refusal",
                "not ok 2 - the second block\n    ---\n    message: the second refusal",
            ],
        ),
        # A block closed by a top-level line: closed whole before that line.
        (
            "not ok 1 - the first block\n    ---\n    message: the first refusal\n"
            "ok 2 - a passing top-level test\nnot ok 3 - the second block\n",
            [
                "not ok 1 - the first block\n    ---\n    message: the first refusal",
                "not ok 3 - the second block",
            ],
        ),
        # A block that ends the stream: closed whole at the end.
        (
            "ok 1 - a passing top-level test\nnot ok 2 - the last block\n"
            "    ---\n    message: the last refusal\n",
            ["not ok 2 - the last block\n    ---\n    message: the last refusal"],
        ),
        # A body indented with a tab: the tab holds the block open as a
        # space does (finding co-tests-sweeps-owed-C1-1).
        (
            "not ok 1 - a tab body\n\tmessage: the tab refusal\n",
            ["not ok 1 - a tab body\n\tmessage: the tab refusal"],
        ),
    ]
    for stream, want in streams:
        assert _tap_not_ok(stream) == want
    # A clean exit (0) and a plain failure (1) name no signal; a death by
    # SIGKILL (9) names it; a signal that has no name on this machine is
    # given as its number.
    for returncode, want in [(0, ""), (1, ""), (-9, "SIGKILL"), (-35, "35")]:
        assert _signal_name(returncode) == want
    # 35 names no member of signal.Signals on the machines this runs on
    # (Linux: 34 is SIGRTMIN and 64 SIGRTMAX, and the members between are
    # not named; macOS: the signals end at 31) - hold it here, else the
    # -35 case above measures nothing.
    with pytest.raises(ValueError):
        signal.Signals(35)


def _constant(name: str) -> str:
    match = re.search(rf"^const {name} = (?:(\d+)|'([^']+)')", HAND_WRITTEN, re.M)
    assert match, f"the script names no constant {name}"
    return match.group(1) if match.group(1) is not None else match.group(2)


def test_ties(monkeypatch: pytest.MonkeyPatch) -> None:
    """The script's path and cap constants are tied to the shipped tables
    (lint::ties): the analysis and assessment globs of
    plugins/vsdd-factory/py/vsdd/policy/artifacts.toml, the ingest gate's
    analysis directory, and the artifact kind's file cap."""
    policy = NEXT / "plugins" / "vsdd-factory" / "py" / "vsdd" / "policy" / "artifacts.toml"
    rows = tomllib.loads(policy.read_text(encoding="utf-8"))
    analysis = rows["analysis"]
    assessment = rows["assessment"]
    monkeypatch.syspath_prepend(str(NEXT / "plugins" / "vsdd-factory" / "py"))
    from vsdd.gates import gate_ingest as gi

    analysis_const = _constant("ANALYSIS")
    arch_const = _constant("ARCH")
    cap = int(_constant("MODULE_CAP"))
    reserved = int(_constant("RESERVED"))
    assert analysis_const == ".factory/analysis"
    # The [analysis] glob opens with the script's ANALYSIS and its next segment is the scope.
    assert analysis["glob"].startswith(analysis_const + "/<scope>/")
    assert "/".join(analysis["glob"].split("/")[:2]) == analysis_const
    # The scope codebase extends it to the ingest gate's analysis directory.
    assert analysis_const + "/codebase" == gi.ANALYSIS_DIR
    # The [assessment] glob opens with the script's ARCH.
    assert assessment["glob"].startswith(arch_const + "/")
    # MODULE_CAP plus RESERVED is the kind's file cap: the fixed and gap files of an ingest fit.
    assert cap + reserved == analysis["max_files"]
    assert 1 <= int(_constant("WIDTH")) <= 16
    assert int(_constant("GAP_FILES")) == 40


def test_refs(monkeypatch: pytest.MonkeyPatch) -> None:
    """lint::refs: the scenario module's refs command reads the name rule of
    D1 out of the shipped script itself, over the plan's section 4 examples
    and 500 generated strings; a name the rule takes is one safe_segment
    takes. The names ride standard input: nothing is written to the tree."""
    examples = [
        "lib.foo-1_x",      # taken
        "../x", "a/b", "a b", "é", "*", "-x", "a..b", "_standing", "ÇÇ", "", "2-infront-ok",
    ]

    def d1(name: str) -> bool:
        return bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name)) and ".." not in name

    generated: list[str] = []
    alphabet = "abcXY019._-/* é"
    seed = 9
    for _ in range(500):
        seed = (seed * 1103515245 + 12345) % (2**31)
        length = 1 + seed % 9
        name = "".join(alphabet[(seed >> (3 * i)) % len(alphabet)] for i in range(length))
        generated.append(name)
    names = examples + generated
    payload = "\n".join(names) + "\n"
    monkeypatch.syspath_prepend(str(NEXT / "plugins" / "vsdd-factory" / "py"))
    proc = subprocess.run(
        ["node", str(SCENARIO), "refs"],
        cwd=NEXT, input=payload,
        capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    verdicts = proc.stdout.split()
    assert len(verdicts) == len(names)
    for name, verdict in zip(names, verdicts):
        want = "1" if d1(name) else "0"
        assert verdict == want, f"refs judged {name!r} {verdict}, the rule says {want}"
        if verdict == "1":
            from vsdd.state.store import safe_segment

            assert safe_segment(name) == name, f"safe_segment refuses {name!r}"


def test_build_check_and_manifest() -> None:
    """build --check is clean, the manifest's ingest row matches the shipped
    file, the script is ASCII, and no test file of the unit holds the stamped
    marker strings (lint::build)."""
    drifted, problems = _build.build(check_only=True)
    assert not drifted, f"build --check names drift: {drifted}"
    assert not problems, f"build --check names problems: {problems}"

    manifest = tomllib.loads(MANIFEST.read_text(encoding="utf-8"))["scripts"]
    row = manifest["ingest"]
    data = SCRIPT.read_bytes()
    assert row["bytes"] == len(data), "the manifest's ingest bytes do not match"
    assert row["sha256"] == hashlib.sha256(data).hexdigest(), "the manifest's ingest sha256 does not match"

    # The hand-written body is ASCII; the stamped prelude's own comments are the stamp's.
    assert all(ord(ch) < 128 for ch in HAND_WRITTEN), "the ingest script's body is not ASCII"
    assert len(data) <= 256 * 1024, "the ingest script is over the 256 KB a shipped file holds"

    # No test file of the unit carries the two prelude marker strings.
    for path in [
        SCENARIO,
        NEXT / "tests" / "workflows" / "ingest.test.mjs",
        Path(__file__),
        NEXT / "tests" / "unit" / "test_wf_ingest_seam.py",
    ]:
        text = path.read_text(encoding="utf-8")
        assert (_OPEN) not in text, f"{path.name} holds the marker string"
        assert (_CLOSE) not in text, f"{path.name} holds the marker string"
