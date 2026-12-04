"""The discover workflow's lint: the node suite through pytest, the relay
literals tied to the keys the two commands print, the brief and research paths
tied to the shipped artifact globs, and the seven score dimensions tied to the
role lines of methods/score-ideas.md (plan widen/wave-3/wf-spike-discover.md 7,
the ``ld::`` rows). Standard library only."""

from __future__ import annotations

import re
import subprocess
import tomllib
from pathlib import Path

from tests.design import design_path

NEXT = Path(__file__).resolve().parents[2]
SCRIPT = NEXT / "plugins" / "vsdd-factory" / "workflows" / "discover.js"
POLICY = NEXT / "plugins" / "vsdd-factory" / "py" / "vsdd" / "policy" / "artifacts.toml"
METHOD = NEXT / "plugins" / "vsdd-factory" / "methods" / "score-ideas.md"


def test_ld_node() -> None:
    """The discover scenario suite passes in node (ld::node)."""
    proc = subprocess.run(
        ["node", "--test", "tests/workflows/discover.test.mjs"],
        cwd=NEXT,
        capture_output=True,
        text=True,
        timeout=600,
    )
    out = (proc.stdout + proc.stderr)[-8000:]
    assert proc.returncode == 0, f"node discover tests failed:\n{out}"


def _literal(name: str) -> str:
    """The hand-written definition of a literal object in the script, as text."""
    source = SCRIPT.read_text(encoding="utf-8")
    match = re.search(rf"^const {name} = \{{", source, re.M)
    assert match, f"the script names no literal {name}"
    start = match.start()
    depth = 0
    for i in range(start, len(source)):
        if source[i] == "{":
            depth += 1
        elif source[i] == "}":
            depth -= 1
            if depth == 0:
                return source[start : i + 1]
    raise AssertionError(f"the literal {name} never closes")


def test_relay_literals() -> None:
    """OUT_COLLECT and OUT_REGISTER require exactly the keys the two commands
    print (ld::relay_literals; plan 4.3, D11), read from the command spec
    pages that are the keys' one home and from the tool's own result
    builders, so drift in either direction is seen."""
    import sys

    sys.path.insert(0, str(NEXT / "plugins" / "vsdd-factory" / "py"))
    try:
        from vsdd.state import registers
    finally:
        sys.path.pop(0)
    tool_keys = {
        "OUT_COLLECT": list(registers._collect_result()),
        "OUT_REGISTER": list(registers._idea_result()),
    }
    for literal, page, head in [
        ("OUT_COLLECT", design_path("commands/discover-collect.md"), "discover-collect"),
        ("OUT_REGISTER", design_path("commands/idea-register.md"), "idea-register"),
    ]:
        text = page.read_text(encoding="utf-8")
        assert head in ("discover-collect", "idea-register")
        match = re.search(r"One JSON object with (.+?)\.", text, re.S)
        assert match, f"{head}: the output keys are not named in one sentence"
        keys = re.findall(r"`([a-z_]+)`", match.group(1))
        assert keys, f"{head}: no keys read"
        literal_text = _literal(literal)
        required = re.search(r"required: \[(.*)\]", literal_text).group(1)
        wanted = re.findall(r"'([a-z_]+)'", required)
        assert wanted == keys, f"{head}: the literal requires {wanted}, the command prints {keys}"
        assert wanted == tool_keys[literal], (
            f"{head}: the literal requires {wanted}, the tool builds {tool_keys[literal]}"
        )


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


def test_score_bounds() -> None:
    """S_SCORE_DATA's value carries minimum 1 and maximum 10 (ld::score_bounds,
    WR-wf-spike-discover-6 part 4): the schema holds each value to 1 to 10,
    and the scoring loop checks the range again (discover.js holds
    row.value >= 1 && row.value <= 10 beside its later score > 0 check)."""
    literal = _literal("S_SCORE_DATA")
    value = re.search(r'"value": \{(.*?)\}', literal, re.S)
    assert value, "S_SCORE_DATA names no value property"
    minimum = re.search(r'"minimum": (\d+)', value.group(1))
    maximum = re.search(r'"maximum": (\d+)', value.group(1))
    assert minimum and minimum.group(1) == "1", value.group(1)
    assert maximum and maximum.group(1) == "10", value.group(1)


def test_paths() -> None:
    """The research directory and the brief slug of the script are tied to the
    shipped artifact globs (ld::paths; plan 4.3): the research reports live
    under the research-report kind's directory, a brief is named for the idea
    it briefs. The comparison is exact: the script's directory is the glob's
    directory, no prefix added or removed."""
    rows = tomllib.loads(POLICY.read_text(encoding="utf-8"))
    kinds = rows.get("kind") or rows
    research_glob = None
    idea_glob = None
    for name, row in kinds.items():
        if not isinstance(row, dict):
            continue
        glob = row.get("glob", "")
        if glob.startswith(".factory/research/"):
            research_glob = glob
        if glob.startswith(".factory/ideas/"):
            idea_glob = glob
    assert research_glob, "no research glob in the shipped policy"
    assert idea_glob, "no idea glob in the shipped policy"
    source = SCRIPT.read_text(encoding="utf-8")
    # The research directory is the glob's directory, exactly as the prompts
    # spell it: <project>/.factory/research.
    directory = re.search(r"const researchDir = '([a-z./-]+)'", source)
    assert directory, "the script names no research directory"
    assert research_glob.startswith(directory.group(1) + "/"), (directory.group(1), research_glob)
    # The brief step is named for the idea: brief-<id>, slug idea-<id>.
    assert re.search(r"slug for the report file name: idea-", source, re.I), "the brief names no idea slug"
    assert "ID-<NNN>" in idea_glob, idea_glob


def test_dimensions() -> None:
    """The seven dimensions of the script's mean are the role lines of
    methods/score-ideas.md (ld::dimensions; plan 4.3)."""
    text = METHOD.read_text(encoding="utf-8")
    wanted: list[str] = []
    for line in text.splitlines():
        match = re.match(r"\s*- (product-owner|architect|adversary): (.*)\.", line)
        if match:
            wanted.extend(re.findall(r"`([a-z]+)`", match.group(2)))
    assert len(wanted) == 7, wanted
    source = SCRIPT.read_text(encoding="utf-8")
    match = re.search(r"const DIMENSIONS = \[(.*)\]", source)
    assert match, "the script names no DIMENSIONS constant"
    have = re.findall(r"'([a-z]+)'", match.group(1))
    assert have == wanted, (have, wanted)
