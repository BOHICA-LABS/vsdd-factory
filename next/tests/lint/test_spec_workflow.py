"""The spec workflow's lint ties and seams (plan wf-spec.md 7).

``tie::tables`` holds the script's three tables to their homes: the parts to
``gate_spec.PARTS``, the class globs and the planner writers, the fix rows to
the agent files' method lists, and the stage list to the frame's gated stage.
The tables travel from the script's own text (``spec_scenario.mjs`` reads the
``tables:spec`` block, so no table is typed twice). ``wall::differential``
runs the script's own ``shown()`` — not a transcription of it — over
generated paths against the tool's classifications: the class globs,
``gate_spec.part_of`` on a real project, and ``vsdd.project.path_class`` for
the project paths. ``seam::stages`` runs a real ``survey spec`` over the
dumped scenario's stored records; ``seam::commands`` runs the script's
command forms through ``dispatch.main``; ``seam::rebuild`` rebuilds each
dumped loop's verdict the way the tool does. Standard library only, plus the
shipped package and node.
"""

from __future__ import annotations

import json
import posixpath
import shutil
import subprocess
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
SCENARIO = NEXT / "tests" / "workflows" / "spec_scenario.mjs"
TEST_FILE = NEXT / "tests" / "workflows" / "spec.test.mjs"
PLUGIN = NEXT / "plugins" / "vsdd-factory"

# The script's tables, read by the scenario module from the script's own text (one home).
_TABLES = (
    json.loads(
        subprocess.run(
            ["node", str(SCENARIO), "tables"],
            capture_output=True, text=True, timeout=120, check=True,
        ).stdout
    )
)


def _node() -> str:
    node = shutil.which("node")
    if not node:
        raise AssertionError("node is not on PATH; the spec scenarios cannot run")
    return node


def test_spec_scenarios_pass_in_node() -> None:
    """node: the .mjs scenario suite runs."""
    proc = subprocess.run(
        ["node", "--test", "tests/workflows/spec.test.mjs"],
        cwd=NEXT, capture_output=True, text=True, timeout=600,
    )
    out = (proc.stdout + proc.stderr)[-8000:]
    assert proc.returncode == 0, f"node spec tests failed:\n{out}"


# ------------------------------------------------------------------ tie::tables

def test_tie_tables() -> None:
    from tests.lint import test_agent_files as af

    parts, fixes, stages = _TABLES["PARTS"], _TABLES["FIXES"], _TABLES["STAGES"]

    from vsdd.gates import gate_spec
    from vsdd.policy import load as load_policy

    classes = load_policy("classes")
    # PARTS: part, class and owner against gate_spec.PARTS, the class globs and the writer.
    assert [p[0] for p in parts] == list(gate_spec.PARTS), "the parts and the gate's parts differ"
    assert all(isinstance(p, list) and len(p) == 3 for p in parts)
    for row in parts:
        part, directory, owner = row
        klass = gate_spec.PARTS[part]
        globs = [str(one) for one in classes.get(klass, {}).get("globs", [])]
        assert any(
            _glob_cuts(glob) == directory or _glob_cuts(glob).startswith(directory)
            for glob in globs
        ), f"part {part}: {directory} is not under the globs of {klass}"
        writer = classes.get(klass, {}).get("writer", "")
        assert owner in writer, f"part {part}: {owner} is not the writer of {klass} ({writer})"
    # FIXES: every method is listed by the owning agent's methods (AF's inverted table), and
    # every prefix sits under the class's globs.
    listed = {m for ms in af.AGENT_METHODS.values() for m in ms}
    for prefix, method, klass in fixes:
        assert method in listed, f"fix row {prefix}: the method {method} is listed by no agent"
        globs = [str(one) for one in classes.get(klass, {}).get("globs", [])]
        assert any(
            _glob_cuts(glob) and prefix.startswith(_glob_cuts(glob).rstrip("/") + "/") or _glob_cuts(glob) == prefix.rstrip("/")
            for glob in globs
        ), f"fix row {prefix}: not under the globs of {klass}"
        owners = {row[2] for row in parts if _prefix_under_part(prefix, row[1])}
        for owner in owners:
            agent_methods = af.AGENT_METHODS.get(owner, [])
            assert method in agent_methods, (
                f"fix row {prefix}: the method {method} is not listed by the {owner}"
            )
    # STAGES: the frame's gated stage is a stage the script knows.
    from vsdd.state.surveys import FRAMES

    frame = FRAMES["spec"]
    for stage, _gate in frame.gates:
        assert stage in stages, f"the gated stage {stage} is missing from the script's stages"


def _glob_cuts(glob: str) -> str:
    """A class glob of the form ``.factory/specs/product/**`` cut to its directory."""
    cut = glob
    for token in ("/**", "/*", "*"):
        if cut.endswith(token):
            cut = cut[: -len(token)]
    if cut.startswith(".factory/"):
        cut = cut[len(".factory/"):]
    return cut.rstrip("/")


def _prefix_under_part(prefix: str, directory: str) -> bool:
    return prefix == directory.rstrip("/") or prefix.startswith(directory.rstrip("/") + "/")


# ------------------------------------------------------------------ wall::differential

def _script_shown(paths: list[str]) -> list[dict]:
    """The script's own shown() over each path, by the scenario module's wall form."""
    proc = subprocess.run(
        ["node", str(SCENARIO), "wall", *paths],
        capture_output=True, text=True, timeout=300,
    )
    assert proc.returncode == 0, f"wall failed:\n{proc.stdout}\n{proc.stderr}"
    return json.loads(proc.stdout)


def _generated_paths() -> list[str]:
    stems = ["product/BC-1.md", "product/domain/DC-1.md", "architecture/A-1.md",
             "architecture/properties/V-1.md", "ux/U-1.md", "holdout/HS-001.md",
             "research/2026-11-01-notes.md", "analysis/module-map.md"]
    generated: list[str] = []
    for stem in stems:
        generated += [
            f".factory/{stem}", f"/proj/.factory/{stem}", f"proj/.factory/{stem}",
            f".factory/{stem}/../{stem}", f".factory//{stem}", f".factory/./{stem}",
            f".factory/{stem}".replace("/", "\\"),
        ]
    generated += [f"src/module{i}.py" for i in range(30)]
    generated += [f"docs/note{i}.md" for i in range(30)]
    generated += [f"tests/test{i}.py" for i in range(30)]
    generated += [f".factory/specs/product/sub/file{i}.md" for i in range(20)]
    generated += [f".factory/holdout/deeper/HS-{i:03d}.md" for i in range(20)]
    generated += [f".factory/specs/../holdout/HS-9-{i:03d}.md" for i in range(20)]
    assert len(generated) >= 200, "the differential needs its breadth"
    return generated


def _tool_rel(form: str) -> str:
    """The path as the tool spells it: slashes, the project prefix cut, dots resolved."""
    rel = form.replace("\\", "/")
    if rel.startswith("/"):
        rel = rel[1:]
    at = rel.find(".factory/")
    if at > 0:
        rel = rel[at:]
    return posixpath.normpath(rel)


def test_wall_differential(tmp_path: Path) -> None:
    """Over generated paths the script's own shown() — read out of the shipped file by
    the scenario module, never a transcription — agrees with the tool's readings: a shown
    place is one the specification classes' globs classify, a walled place is never shown,
    the gate's own ``part_of`` puts each shown file in its part on a real project whose
    specification files exist, and the plain project paths ``path_class`` classifies are
    classified away from the specification directories."""
    from vsdd.gates import gate_spec
    from vsdd.globs import glob_regex
    from vsdd.policy import load as load_policy
    from vsdd.project import path_class
    from vsdd.state.steps import under_holdout

    generated = _generated_paths()
    rows = _script_shown(generated)
    assert len(rows) == len(generated)

    classes = load_policy("classes")
    spec_globs = {
        name: [str(one) for one in classes.get(name, {}).get("globs", [])]
        for name in ("spec-product", "spec-arch", "spec-ux")
    }
    holdout_globs = [str(one) for one in classes.get("holdout", {}).get("globs", [])]

    # a minimal project, so the tool's readers read a configuration and classify for real
    (tmp_path / ".factory").mkdir(exist_ok=True)
    (tmp_path / ".factory" / "factory.toml").write_text("schema = 1\n")

    shown_rels = []
    for form, row in zip(generated, rows):
        shown, _walled = row["shown"], row["shown"]
        rel = _tool_rel(form)
        hit = any(glob_regex(g).fullmatch(rel) for globs in spec_globs.values() for g in globs)
        assert shown == hit, f"{form}: shown {shown}, the class globs {'hit' if hit else 'missed'}"
        walled_hit = any(glob_regex(g).fullmatch(rel) for g in holdout_globs)
        assert not (walled_hit and shown), f"{form}: a walled place is shown"
        if shown:
            shown_rels.append(rel)
        if not form.replace("\\", "/").startswith(".factory/"):
            norm = form.replace("\\", "/")
            cls = path_class(Path(str(tmp_path), norm), root=Path(tmp_path))
            assert cls not in ("spec-product", "spec-arch", "spec-ux"), (
                f"{norm}: path_class named {cls}"
            )
            assert not under_holdout(norm), f"{norm}: the tool holds what the script shows"

    # the real project: the specification files exist on disk, and the gate's own
    # classification (part_of) puts each shown file in its part, holdout in scenarios
    for rel in sorted(set(shown_rels)):
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("# the file\n")
    from vsdd.config import load as load_config

    config = load_config(tmp_path / ".factory" / "factory.toml")
    all_rels = sorted({_tool_rel(one).replace("\\", "/") for one in generated})
    parts = gate_spec.part_of(all_rels, config)
    placed = {rel for rels in parts.values() for rel in rels}
    for rel in sorted(set(shown_rels)):
        assert rel in placed, f"{rel}: the gate's part_of did not classify a shown file"
    for part, rels in parts.items():
        for rel in rels:
            _, row = next((f, r) for f, r in zip(generated, rows) if _tool_rel(f) == rel)
            if part == "scenarios":
                assert not row["shown"], f"{rel}: a scenario file shown to a holdout-blind caller"
            else:
                assert row["shown"], f"{rel}: the gate classified {part} where the script holds"

    # the script's own text carries the grammar's every limb
    source = _spec_source()
    for limb in ("lastIndexOf('/.factory/')", "startsWith('.factory/')", "segs.pop()",
                 "spec_ref", "join('/')"):
        assert limb in source, f"the script's placeOf lost {limb}"


def _spec_source() -> str:
    """The script's hand-written body: everything after the stamped prelude."""
    body = (PLUGIN / "workflows" / "spec.js").read_text()
    start = body.index('// ' + '<<< stamped:prelude')  # assembled: a literal marker here trips the build's scope guard
    return body[start:]


# ------------------------------------------------------------------ seam::stages

def test_seam_stages(tmp_path: Path) -> None:
    from tests.unit import survey_plan_project as spp

    root = spp.make(tmp_path)
    # ORCH-374, part 4: the plain make leaves [commands] empty — an empty
    # repository by the toolchain scoping — so the close is held for the
    # absent toolchain file and the next survey's done set loses
    # `architecture`, the architect sent back to write it. This seam holds
    # no toolchain stage: the file stands from the start.
    toolchain = root / ".factory" / "specs" / "architecture" / "toolchain.toml"
    toolchain.parent.mkdir(parents=True, exist_ok=True)
    toolchain.write_text(
        '[commands]\ntest = "python -m pytest -q"\n'
        'test_report = "junit:report.xml"\n'
        '[paths]\ntests = ["tests/**"]\n',
        encoding="utf-8",
    )
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "spec", "--wait", "540", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the survey refused: {code} {err}"
    answer = json.loads(out)
    run_id = answer["run_id"]
    assert run_id, f"the survey opened no run: {out[:200]}"

    # The dumped run carries both assessment steps, whose stage the frame's
    # stored lists would skip on the plain profile (ORCH-204): the storage rule
    # under test is indifferent to which steps the run dispatched.
    dumped = _dump("assessBoth")
    records = _records(dumped)
    # The subjects the script emitted, read before anything stores a record: _records
    # copies each dumped result shallowly, so record["step"] is the dumped step dict
    # itself and the store loop below writes into it. This mapping is read off the fresh
    # dump, before that loop can touch it, and is the yardstick the read-back is compared
    # with after the loop (widen-wf-spec-r3-C1-1).
    emitted_subjects = {
        (r["step"]["name"], r["step"].get("attempt", 1)): r["step"]["subject"] for r in records
    }
    from vsdd.state.steps import store_step

    for record in records:
        record["step"]["run"] = run_id
        record["step"]["workflow"] = "spec"
        # Each record keeps the subject the script emitted: '' for the run's own steps,
        # 'scenarios' for the scenario loop's. store_step keeps the field as given;
        # _literal_segment spells '' as '_' only in the path segment, never in the stored
        # record (WR-wf-spec-13).
        if "run" in record:
            record["run"] = run_id
        store_step(root, record, record["agent_type"], record.get("worktree_head", ""))

    # The stored records are the ones the run's own verdict reads. Read back, each stored
    # record's subject equals the emitted one captured above the loop; and verdict over
    # the run's subject ('') counts the specification loop's reviewer records and answers
    # at least one pass. Under the old '_' overwrite the stored subjects came out
    # {'_', 'scenarios'} where the script emitted {'', 'scenarios'}, and the verdict read
    # none of them: outcome 'failed', passes 0 (WR-wf-spec-13).
    from vsdd.state import verdicts as verdicts_mod
    from vsdd.state.steps import steps_list

    stored_subjects = {
        (r["step"]["name"], r["step"].get("attempt", 1)): r["step"]["subject"]
        for r in steps_list(root, run_id)
    }
    assert stored_subjects == emitted_subjects, (
        "a stored record's subject differs from what the script emitted: "
        f"{stored_subjects} != {emitted_subjects}"
    )
    rebuilt = verdicts_mod.verdict(root, "", workflow="spec")
    assert rebuilt["passes"] >= 1, (
        f"the run's verdict read no stored record: outcome {rebuilt.get('outcome')!r}, "
        f"passes {rebuilt.get('passes')!r}"
    )

    code, out, err = spp.vsdd(root, "survey", "spec", "--wait", "540", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the second survey refused: {code} {err}"
    again = json.loads(out)
    done = set(again["done"])
    for name in ("domain", "contracts", "architecture", "properties",
                 "assessments-clones", "scenarios"):
        assert name in done, f"the survey's done lacks {name}: {sorted(done)}"
    assert "checks" not in done or _gate_passed(root, key, tmp_path), \
        "a gated stage done without its gate"


def _gate_passed(root, key, tmp_path) -> bool:
    """r3-C2-2's ruling: the survey's answer keeps its twenty typed keys and
    carries no gate answers — a gated stage reads done only when its gate
    passed (row_stages._gated_stages), so the arm asks the gate's own
    command for `passed` in this world."""
    from tests.unit import survey_plan_project as spp

    code, out, err = spp.vsdd(root, "gate", "spec", "--json", key=key, tmp=tmp_path)
    assert code == 0, (out, err)
    return json.loads(out).get("passed") is True


def _dump(name: str) -> dict:
    proc = subprocess.run(
        ["node", str(SCENARIO), "dump", name],
        capture_output=True, text=True, timeout=300,
    )
    assert proc.returncode == 0, f"dump {name} failed:\n{proc.stdout}\n{proc.stderr}"
    return json.loads(proc.stdout)


def _records(dumped: dict) -> list[dict]:
    """Each dumped step result, shaped as the step-results rule stores it."""
    records = []
    calls = dumped["loops"][0]["calls"] + dumped["loops"][1]["calls"] if len(dumped["loops"]) > 1 else dumped["loops"][0]["calls"]
    for n, call in enumerate(calls):
        result = call["result"]
        if not (result.get("step") or {}).get("run"):
            continue
        record = dict(result)
        record["agent_type"] = call["agent_type"]
        record["worktree_head"] = result.get("head") or ""
        record["agent_id"] = f"ag-{n}"
        records.append(record)
    return records


# ------------------------------------------------------------------ seam::commands

def test_seam_commands(tmp_path: Path) -> None:
    from tests.unit import survey_plan_project as spp
    from tests.unit.state_fixtures import CYCLE

    root = spp.make(tmp_path)
    key = spp.caller_key(root)
    # The clerk's forms: never a usage refusal (exit 2), whatever the answer's ok. The
    # checkpoint runs with the run id the survey opened, as the relay does.
    code, out, err = spp.vsdd(root, "survey", "spec", "--wait", "540", "--json", key=key, tmp=tmp_path)
    assert code == 0, err
    run_id = json.loads(out)["run_id"]
    for args in (
        ("survey", "spec", "--wait", "540", "--json"),
        ("survey", "spec", "--guidance-uri", "tighten%20the%20%2A%20contracts", "--wait", "540", "--json"),
        ("gate", "spec", "--cycle", CYCLE, "--wait", "540", "--json"),
        ("checkpoint", "spec", "--run", run_id, "--json"),
        ("gate", "spec", "--only", "product", "--cycle", CYCLE, "--wait", "540", "--json"),
        ("gate", "spec", "--only", "architecture", "--cycle", CYCLE, "--wait", "540", "--json"),
        ("gate", "spec", "--only", "ux", "--cycle", CYCLE, "--wait", "540", "--json"),
        ("gate", "spec", "--only", "scenarios", "--cycle", CYCLE, "--wait", "540", "--json"),
    ):
        code, out, err = spp.vsdd(root, *args, key=key, tmp=tmp_path)
        assert code != 2, f"{' '.join(args)} refused with exit 2: {err}"

    # H1 (RW S5): the gate result's metrics gains items, by part in scope; scenarios only for
    # a caller that reads holdout, which a plain dispatch does not.
    from tests.unit.state_fixtures import spec_file

    spec_file(root, ".factory/specs/product/BC-1.md", "# BC-1\n")
    spec_file(root, ".factory/specs/architecture/A-1.md", "# A-1\n")
    code, out, err = spp.vsdd(root, "gate", "spec", "--cycle", CYCLE, "--wait", "540", "--json", key=key, tmp=tmp_path)
    assert code in (0, 1), err
    gate = json.loads(out)
    items = gate["metrics"]["items"]
    del gate
    assert items.get("product") and items.get("architecture"), f"H1's items: {items}"
    assert "scenarios" not in items, "a holdout-blind caller got the scenario items"
    code, out, err = spp.vsdd(root, "gate", "spec", "--only", "product", "--cycle", CYCLE,
                              "--wait", "540", "--json", key=key, tmp=tmp_path)
    assert code in (0, 1), err
    only = json.loads(out)["metrics"]["items"]
    assert set(only) == {"product"}, f"--only scopes the part: {only}"


# ------------------------------------------------------------------ seam::rebuild

#: Scenarios whose dumped loops the tool's rebuild cannot be compared with, with
#: the reason (WB-wf-spec-1's acceptance allows the table; every other scenario
#: that runs a loop must rebuild to the script's verdict and skip nothing).
#: Three run no reviewer at all — no review record exists, so the rebuild reads
#: no loop from the records — and two carry the run's ``rounds_used`` on the
#: survey's frame (N4, WF wf-spec-7), which the stored records do not carry.
UNREBUILDABLE = {
    "loopUsed2": "rounds_used rides the run's frame (N4); the records alone count 1 pass",
    "scenarioUsed2": "the scenario loop's rounds_used rides the frame (N4); the records alone say 1",
    "loopUsed3": "rounds_used 3 at cap 3: no reviewer is dispatched, so no review record exists",
    "reviewNoParts": "no specification part has items: no reviewer is dispatched, no review record exists",
    "scenNoItems": "no part has items: the specification loop dispatches no reviewer, "
    "so no review record exists; the scenario loop never runs",
}

#: Every scenario the module holds, read from the module itself — the list is
#: never typed here.
_SCENARIO_NAMES: tuple[str, ...] = tuple(json.loads(
    subprocess.run(
        [
            "node",
            "--input-type=module",
            "-e",
            "import { scenarioNames } from '" + str(SCENARIO) + "';"
            " process.stdout.write(JSON.stringify(scenarioNames()))",
        ],
        capture_output=True, text=True, timeout=120, check=True,
    ).stdout
))


@pytest.mark.parametrize("name", _SCENARIO_NAMES)
def test_seam_rebuild(name: str) -> None:
    """Every scenario of the module: where the run leaves a loop, the dumped
    records rebuild to the script's verdict and skip nothing (WB-wf-spec-1);
    a scenario the table exempts cannot rebuild, for the reason it gives."""
    if name in UNREBUILDABLE:
        pytest.skip(UNREBUILDABLE[name])
    run_rebuild(name)


def run_rebuild(name: str) -> None:
    """The dumped records rebuild to the script's verdict, the way the tool does
    (verdicts.rebuild, perimeter spec): each loop's outcome, reason, passes and
    coverage_missing against the tool's items, spelled as the gate prints them."""
    from vsdd.state import verdicts

    dumped = _dump(name)
    if not dumped["loops"]:
        # The run ended before any loop ran: no verdict was computed, and
        # there is nothing the tool could rebuild.
        return
    assert dumped["error"] is None, f"{name}: {dumped['error']}"
    for loop in dumped["loops"]:
        records = []
        for n, call in enumerate(loop["calls"]):
            result = call["result"]
            if not (result.get("step") or {}).get("run"):
                continue
            record = dict(result)
            record["agent_type"] = call["agent_type"]
            record["worktree_head"] = result.get("head") or ""
            record["agent_id"] = f"ag-{n}"
            records.append(record)

        def changed(since: str, head: str):
            return []

        rebuilt = verdicts.rebuild(
            records,
            subject=loop["subject"],
            cap=loop["cap"],
            waived=dumped["waived"],
            acs=loop["items"],
            changed=changed,
            perimeter="spec",
            workflow="spec",
        )
        assert rebuilt["skipped"] == [], f"{name}: records the tool skips: {rebuilt['skipped']}"
        verdict = rebuilt["loops"][-1]["verdict"]
        for field in ("outcome", "reason", "passes", "rounds_used"):
            assert verdict[field] == loop["verdict"][field], (
                f"{name}: field {field}: rebuild {verdict[field]!r} != "
                f"script {loop['verdict'][field]!r}"
            )
        assert len(verdict["coverage_missing"]) == loop["verdict"]["uncovered"], (
            f"{name}: coverage_missing {verdict['coverage_missing']!r} != "
            f"script uncovered {loop['verdict']['uncovered']!r}"
        )
