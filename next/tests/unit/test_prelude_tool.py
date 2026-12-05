"""The prelude's ties to the tool (prelude.md section 7, s1 to s7, plus s8 and
s9 from the round-three findings): the survey's
empty object at both ends of the wall, the two empty builders agreeing, and the
`gate plan --story` seam. Standard library only; run from ``next/``:
``uv run --no-sync python -B -m pytest -q tests/unit/test_prelude_tool.py``.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from vsdd.cli.dispatch import empty_of
from vsdd.schema import load_registry, validate

import pytest

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
PRELUDE = NEXT / "workflow-lib" / "prelude.js"
LAUNCH_SH = PLUGIN / "py" / "launch.sh"

sys.path.insert(0, str(PLUGIN / "py"))

SCHEMAS = PLUGIN / "schemas"
REGISTRY = load_registry(SCHEMAS)

NODE_RUNNER = """
import fs from 'node:fs'
import vm from 'node:vm'
const [casesPath, preludePath, harnessPath] = process.argv.slice(1)
const prelude = fs.readFileSync(preludePath, 'utf8')
const answers = JSON.parse(fs.readFileSync(casesPath, 'utf8'))
const out = {}
for (const [key, code] of answers) {
  const sandbox = Object.create(null)
  for (const name of Object.getOwnPropertyNames(globalThis)) sandbox[name] = globalThis[name]
  sandbox.SHIM = {}
  const realm = vm.createContext(sandbox)
  const wrapped = `(async () => {\\n${prelude}\\n${code}\\n})`
  try {
    const value = await new vm.Script(wrapped, { filename: key }).runInContext(realm)()
    out[key] = JSON.stringify(value === undefined ? null : value)
  } catch (e) {
    out[key] = 'THREW: ' + String(e && e.message)
  }
}
console.log(JSON.stringify(out))
"""


def _run_node(codes: dict[str, str]) -> dict[str, str]:
    import tempfile

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
        json.dump(list(codes.items()), handle)
        path = handle.name
    try:
        done = subprocess.run(
            ["node", "--input-type=module", "-e", NODE_RUNNER, path, str(PRELUDE),
             str(NEXT / "tests" / "workflows" / "harness.mjs")],
            capture_output=True, text=True, timeout=120,
        )
        assert done.returncode == 0, done.stderr
        return json.loads(done.stdout)
    finally:
        os.unlink(path)


def _survey_call(root: Path, subject: str, marker: str | None) -> subprocess.CompletedProcess:
    environ = {
        "HOME": str(root.parent),
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
    }
    if marker is not None:
        environ["VSDD_CALLER"] = marker
    return subprocess.run(
        ["sh", str(LAUNCH_SH), "cli", "survey", "story", "--subject", subject, "--json"],
        cwd=str(root), env=environ, capture_output=True, text=True, timeout=120,
    )


# The seven required members of the survey's config (ORCH-205): the walker at
# test_s1 names each, and the empty config below pins the whole of a refusal's.
MEMBERS = ("tier_override", "review_rules", "holdout", "notes", "revise", "guidance", "frame")
EMPTY_CONFIG = {
    "tier_override": None,
    "review_rules": "",
    "holdout": {"mean_min": 0, "must_pass_min": 0, "stddev_max": 0},
    "notes": [],
    "revise": {},
    "guidance": "",
    "frame": {},
}

# The contract the story_ready fixture story cites (BC-1.00.001), in the shape the shipped
# registry validates; the plan gate's P-CITE reads it from the tracked spec tree.
CONTRACT_MD = """---
id: BC-1.00.001
title: The contract
status: draft
subsystem: SS-01
capability: CAP-001
origin: new
---

## Behavior
The behaviour is specified.

## Preconditions
None.

## Postconditions
The behaviour holds.

## Invariants
It stays true.

## Edge cases
The empty case.

## Test vectors
One vector.
"""


def test_s1_started_survey_prints_the_seven_members(tmp_path):
    """Row 3 of 1.4: started, `config` has the seven members."""
    from . import story_ready

    root = story_ready.make_project(tmp_path)
    marker = story_ready.write_caller(root)
    done = _survey_call(root, "S-9.01", marker)
    assert done.returncode == 0, done.stderr
    survey = json.loads(done.stdout)
    for member in MEMBERS:
        assert member in survey["config"], member
    errors = validate(survey, json.loads((SCHEMAS / "survey.schema.json").read_text(encoding="utf-8")), REGISTRY)
    assert not errors, "; ".join(str(e) for e in errors)


@pytest.mark.origin_refused
def test_s2_refused_survey_prints_the_empty_config(tmp_path):
    """Row 3 of 1.4: refused, `config` is the empty one of 3.3."""
    from . import story_ready

    root = story_ready.make_project(tmp_path)
    done = _survey_call(root, "S-9.01", None)
    assert done.returncode == 1, done.stderr
    survey = json.loads(done.stdout)
    assert survey["config"] == EMPTY_CONFIG
    errors = validate(survey, json.loads((SCHEMAS / "survey.schema.json").read_text(encoding="utf-8")), REGISTRY)
    assert not errors, "; ".join(str(e) for e in errors)


def test_s3_usage_error_prints_the_empty_config(tmp_path):
    """A usage error (exit 2) prints the empty config too."""
    from . import story_ready

    root = story_ready.make_project(tmp_path)
    story_ready.write_caller(root)
    done = subprocess.run(
        ["sh", str(LAUNCH_SH), "cli", "survey", "story", "--subject", "S-9.01", "--bogus-flag", "--json"],
        cwd=str(root), env={"HOME": str(tmp_path), "PATH": os.environ.get("PATH", "/usr/bin:/bin")},
        capture_output=True, text=True, timeout=120,
    )
    assert done.returncode == 2, done.stderr
    survey = json.loads(done.stdout)
    assert survey["config"] == EMPTY_CONFIG


def test_empty_configs_keys_are_the_schemas_required():
    """The empty config's keys are exactly the `required` of survey.schema.json's
    `config`: the equality pins of s2 and s3 hold the whole of it, and the next
    change of the schema's own members shows here."""
    schema = json.loads((SCHEMAS / "survey.schema.json").read_text(encoding="utf-8"))
    required = schema["properties"]["config"]["required"]
    assert sorted(EMPTY_CONFIG) == sorted(required)


def test_s5_the_two_empty_builders_agree_per_command():
    """s5: for every command with an output schema, empty_of(name) equals emptyOf(S_*) in Node."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("vsdd_build_s5", NEXT / "tools" / "build.py")
    build_mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(build_mod)
    codes = {}
    for filename, literal in build_mod.LITERAL_NAMES.items():
        if not (SCHEMAS / filename).is_file():
            continue
        name = filename.removesuffix(".schema.json")
        codes[name] = f"return emptyOf({literal})\n"
    node_answers = _run_node(codes)
    for name, code in codes.items():
        node_value = json.loads(node_answers[name])
        py_value = empty_of(name)
        assert py_value == node_value, f"{name}: empty_of and emptyOf disagree"


def test_s6_gate_plan_story_through_gated_each(tmp_path):
    """s6: a real `gate plan --story --run` result (N3), given to gated(each) in Node, passes."""
    from . import story_ready

    root = story_ready.make_project(tmp_path)
    marker = story_ready.write_caller(root)
    # The plan gate's both-scope checks read the story's points and the contracts its criteria
    # cite: give the fixture story its points and the contract it cites, then approve the set.
    from .state_fixtures import approve_spec, spec_file

    story_file = root / ".factory" / "stories" / "E-9" / "S-9.01.md"
    story_text = story_file.read_text(encoding="utf-8")
    assert "criticality: medium" in story_text
    spec_file(
        root,
        ".factory/stories/E-9/S-9.01.md",
        story_text.replace("criticality: medium", "criticality: medium\npoints: 3"),
    )
    spec_file(root, ".factory/specs/product/contracts/1.00/BC-1.00.001.md", CONTRACT_MD)
    approve_spec(root, "c-1")
    environ = {"HOME": str(tmp_path), "PATH": os.environ.get("PATH", "/usr/bin:/bin"), "VSDD_CALLER": marker}
    # The gate plan's story path needs a run in flight (--story needs --run): open one through
    # the real code, then let the plan gate admit the story on its own measurement.
    from vsdd.state import runs

    run_record = runs.run_open(root, workflow="story", cycle="c-1", session=story_ready.SESSION, subject="S-9.01")
    done = subprocess.run(
        ["sh", str(LAUNCH_SH), "cli", "gate", "plan", "--story", "S-9.01", "--run", run_record["id"], "--json"],
        cwd=str(root), env=environ, capture_output=True, text=True, timeout=180,
    )
    entry = json.loads(done.stdout)
    assert entry.get("ok") is True and entry.get("passed") is True, (
        f"the plan gate did not admit the fixture story: {done.stdout}{done.stderr}"
    )
    assert isinstance(entry.get("metrics", {}).get("missing"), list), entry
    runner = (
        "import fs from 'node:fs'\n"
        "import os from 'node:os'\n"
        "import path from 'node:path'\n"
        "import { pathToFileURL } from 'node:url'\n"
        "const harness = await import(pathToFileURL(HARNESS_URL).href)\n"
        "const [casesPath, preludePath, payloadPath] = process.argv.slice(1)\n"
        "const payload = JSON.parse(fs.readFileSync(payloadPath, 'utf8'))\n"
        "const codes = JSON.parse(fs.readFileSync(casesPath, 'utf8'))\n"
        "const dir = fs.mkdtempSync(path.join(os.tmpdir(), 's6-'))\n"
        "const out = {}\n"
        "for (const [key, code] of codes) {\n"
        "  const file = harness.stampedTempWorkflow(dir, key, code)\n"
        "  const run = await harness.runWorkflowFile(file, {\n"
        "    args: {},\n"
        "    agents: { '*': (prompt) => {\n"
        "      const identity = JSON.parse(/Return step = ({.*?}) unchanged\\./.exec(prompt)[1])\n"
        "      return { step: identity, status: 'done', summary: '', head: 'h1', gates: [payload.entry], data: { units: [{ id: 'S-9.01' }] } }\n"
        "    } },\n"
        "  })\n"
        "  out[key] = JSON.stringify(run.error ? { error: String(run.error.message) } : run.result)\n"
        "}\n"
        "fs.rmSync(dir, { recursive: true, force: true })\n"
        "console.log(JSON.stringify(out))\n"
    ).replace("HARNESS_URL", json.dumps(str(NEXT / "tests" / "workflows" / "harness.mjs")))
    codes = {"s6": (
        "RUN.wf = 'story'\n"
        f"const r = await gated('implementer', 'work', 'S-9.01', 'Do it.', {json.dumps(entry['gate'])}, {{ method: 'tdd', each: 'story' }})\n"
        "return { status: r.status, summary: r.summary }\n"
    )}
    import tempfile

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
        json.dump(list(codes.items()), handle)
        path = handle.name
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as payload:
        json.dump({"entry": entry}, payload)
        payload_path = payload.name
    try:
        done2 = subprocess.run(
            ["node", "--input-type=module", "-e", runner, path, str(NEXT / "workflow-lib" / "prelude.js"), payload_path],
            capture_output=True, text=True, timeout=120,
        )
        assert done2.returncode == 0, done2.stderr
        answers = json.loads(done2.stdout)
    finally:
        os.unlink(payload_path)
        os.unlink(path)
    answer = json.loads(answers["s6"])
    # gated(each) measures over the entry: with nothing missing (N3) the story passes.
    assert answer["status"] == "done", answer


def test_s7_the_walls_tie_to_the_tool():
    """s7: every key the tool lists under walled, walled() in Node reads as one (RW P3's tie).

    The tool's side runs through public code: one review record of one finding per location
    path, given to ``verdicts.rebuild``, whose ``walled`` list is the tool's answer.
    """
    from vsdd.state import verdicts

    paths = [
        "holdout", "holdout/a", ".factory/holdout/a", "/p/.factory/holdout/a",
        "C:\\p\\.factory\\holdout\\x", "specs/../holdout/a", ".factory/../holdout/x",
        "./holdout/a", ".factory/./holdout/a", "a/.factory/holdout/b",
        "/x/.factory/holdout/a", "/holdout/top",
    ]
    paths += [f"s{i}/.factory/holdout/x{i}" for i in range(10)]
    paths += [f"../escape{i}/holdout/y" for i in range(5)]
    paths += ["", ".", "..", "/", ".factory/", "holdoutx/a", "x/.factory/holdouty/z"]
    paths += [f"d{i}/holdout" for i in range(10)]
    assert len(paths) >= 40
    findings = [
        {
            "key": f"code:s7-{index}", "title": f"t{index}", "severity": "high", "category": "code",
            "scope": "unit", "owner": "implementer", "location": {"path": path}, "spec_ref": "BC-1",
            "repro": "r", "observed": "o", "expected": "e",
        }
        for index, path in enumerate(paths)
    ]
    record = {
        "step": {"run": "r1", "workflow": "story", "name": "review", "subject": "S-9.01",
                 "loop": 1, "pass": 1, "attempt": 1, "method": "review-story-diff"},
        "agent_type": "vsdd-factory:adversary",
        "status": "done",
        "head": "h1",
        "data": {"reviewed_sha": "h1", "findings": findings, "claim_checks": [], "coverage": []},
    }
    rebuilt = verdicts.rebuild(
        [record], subject="S-9.01", cap=3, waived=[], acs=[], changed=lambda since, head: [],
    )
    tool_walled = [False] * len(paths)
    for key in rebuilt["walled"]:  # the key is code:s7-<index>, the path's place in the list
        tool_walled[int(str(key).rsplit("-", 1)[-1])] = True
    codes = {"s7": (
        "const paths = JSON.parse(JSON.stringify(PATHS))\n"
        "return paths.map((p) => walled({ location: { path: p } }))\n"
    ).replace("PATHS", "__PATHS__")}
    import tempfile

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
        json.dump(list(codes.items()), handle)
        path = handle.name
    try:
        runner = (
            "import fs from 'node:fs'\n"
            "import vm from 'node:vm'\n"
            "const [casesPath, preludePath, pathsPath] = process.argv.slice(1)\n"
            "const prelude = fs.readFileSync(preludePath, 'utf8')\n"
            "const paths = JSON.parse(fs.readFileSync(pathsPath, 'utf8'))\n"
            "const codes = JSON.parse(fs.readFileSync(casesPath, 'utf8'))\n"
            "const out = {}\n"
            "for (const [key, code] of codes) {\n"
            "  const sandbox = Object.create(null)\n"
            "  for (const name of Object.getOwnPropertyNames(globalThis)) sandbox[name] = globalThis[name]\n"
            "  sandbox.__PATHS__ = paths\n"
            "  const realm = vm.createContext(sandbox)\n"
            "  const wrapped = `(async () => {\\n${prelude}\\n${code}\\n})`\n"
            "  try {\n"
            "    const value = await new vm.Script(wrapped, { filename: key }).runInContext(realm)()\n"
            "    out[key] = JSON.stringify(value === undefined ? null : value)\n"
            "  } catch (e) {\n"
            "    out[key] = 'THREW: ' + String(e && e.message)\n"
            "  }\n"
            "}\n"
            "console.log(JSON.stringify(out))\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as pf:
            json.dump(paths, pf)
            pf_path = pf.name
        try:
            done = subprocess.run(
                ["node", "--input-type=module", "-e", runner, path, str(NEXT / "workflow-lib" / "prelude.js"), pf_path],
                capture_output=True, text=True, timeout=120,
            )
            assert done.returncode == 0, done.stderr
            answers = json.loads(done.stdout)
        finally:
            os.unlink(pf_path)
    finally:
        os.unlink(path)
    node_walled = json.loads(answers["s7"])
    # One-sided (RW P3's tie): every path the tool holds walled, walled() reads as one; walled()
    # is also true for absolute paths, which the tool's own reading never reaches.
    for path, tool, node in zip(paths, tool_walled, node_walled):
        if tool:
            assert node, f"{path}: the tool holds it walled, walled() does not"
    for absolute in ("/x/.factory/holdout/a", "/holdout/top"):
        assert node_walled[paths.index(absolute)] is True, f"{absolute}: walled() misses the absolute path"


def test_s4b_empty_of_never_raises_on_a_union(tmp_path, monkeypatch):
    """s4's real body: ``empty_of`` itself, on a oneOf that is a string, a dict and a number —
    no null branch, so nothing empties to null, and no raise (plan s4). Each guard of the
    reading is exercised alone (WR-prelude-4): a oneOf that is a bare number walks the
    ``isinstance(branches, list)`` guard, a list with non-schema members the
    ``isinstance(branch, dict)`` one."""
    import vsdd.cli.dispatch as dispatch

    schema = {
        "type": "object",
        "properties": {
            "x": {"type": "string"},
            "u0": {"oneOf": [{"type": "string"}, {"type": "object", "properties": {"a": {"type": "string"}}, "required": ["a"]}, {"type": "number"}]},
            "u1": {"oneOf": [{"type": "string"}, {"type": "integer"}]},
            "u2": {"oneOf": {"type": "string"}},
            "u3": {"oneOf": "neither list nor dict"},
            "u4": {"oneOf": 3},
            "u5": {"oneOf": ["x", {"type": "string"}, 3]},
        },
        "required": ["x", "u0", "u1", "u2", "u3", "u4", "u5"],
    }
    path = tmp_path / "s4b.schema.json"
    path.write_text(json.dumps(schema), encoding="utf-8")
    monkeypatch.setattr(dispatch, "_schema_path", lambda name: path)
    assert dispatch.empty_of("s4b") == {"x": "", "u0": "", "u1": "", "u2": "", "u3": "", "u4": "", "u5": ""}


def test_s8_walled_reads_a_non_string_path_as_text():
    """s8 (WR-prelude-C2-2, the str guard): a location.path that is null or a
    number is read as text, never a raise — the tool's ``_walled`` answers
    False, and so does the prelude's ``walled()`` for the same inputs."""
    from vsdd.state import convergence

    paths = [None, 0, 7, ""]
    for path in paths:
        got = convergence._walled({"category": "code", "location": {"path": path}})
        assert got is False, path
    codes = {
        "s8": (
            "const paths = JSON.parse(JSON.stringify(PATHS))\n"
            "return paths.map((p) => walled({ category: 'code', location: { path: p } }))\n"
        ).replace("PATHS", json.dumps(paths)),
    }
    answers = _run_node(codes)
    assert json.loads(answers["s8"]) == [False] * len(paths)


def test_s9_walk_on_after_an_ended_pass_still_reads_its_fix():
    """s9 (widen-prelude-r3-C1-1): a pass whose review failed has ended, but the
    walk-on still reads that pass's fix record — its dispute and note travel to
    the next pass's claims, the arbiter sees the note and dismisses the key at
    the cap, and the loop converges clean."""
    from vsdd.state import convergence

    finding = {
        "key": "code:a", "title": "t", "severity": "high", "category": "code",
        "scope": "unit", "owner": "implementer", "location": {"path": "x.py"},
        "spec_ref": "BC-1", "repro": "", "observed": "o", "expected": "e",
    }
    loop = {
        "perimeter": "story", "subject": "S-9.01", "cap": 3, "used": 0,
        "waived": [], "arbiter": True,
        "arbitration": {"rulings": [{"key": "code:a", "ruling": "not_defect", "reason": "r"}]},
        "passes": [
            {
                "review": {"ok": True, "head": "h1", "findings": [dict(finding)],
                           "claim_checks": [], "coverage_missing": []},
                "fix": {"ok": True, "resolutions": []},
            },
            {
                "review": {"ok": False},
                "fix": {"ok": True, "resolutions": [
                    {"key": "code:a", "resolution": "disputed", "commit": "", "note": "n"}
                ]},
            },
            {
                "review": {"ok": True, "head": "h1", "findings": [dict(finding)],
                           "claim_checks": [], "coverage_missing": []},
                "fix": {"ok": True, "resolutions": []},
            },
        ],
    }
    trace: list = []
    verdict = convergence.replay(loop, trace)
    assert (verdict["outcome"], verdict["reason"]) == ("converged", "clean"), verdict
    assert verdict["dismissed"] == [{"key": "code:a", "by": "arbiter", "reason": "r"}]
    # pass 3's claims are the walk-on's, built from pass 2's fix record
    assert trace[2]["claims"] == [
        {"key": "code:a", "path": "x.py", "resolution": "disputed", "commit": ""}
    ]
    # and the note the fixer filed travels to the arbiter
    assert trace[2]["arbitrate"] == {"keys": ["code:a"], "notes": [["code:a", "n"]]}
