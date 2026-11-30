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


def test_lint_node() -> None:
    """The ingest scenario suite passes in node (lint::node)."""
    proc = subprocess.run(
        ["node", "--test", "tests/workflows/ingest.test.mjs"],
        cwd=NEXT,
        capture_output=True,
        text=True,
        timeout=600,
    )
    out = (proc.stdout + proc.stderr)[-8000:]
    assert proc.returncode == 0, f"node ingest tests failed:\n{out}"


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
