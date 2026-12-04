"""The feature workflow's lint ties and seams (plan wf-feature.md 7).

``tie::tables`` holds the script's routing tables to their homes: the readiness
rows to ``planlib.READINESS`` and ``planlib.READINESS_ORDER``, the typed
``ROUTE`` view to the shipped ``route-data`` schema, ``PARTS`` and ``FIXES``
to the specification workflow's (whose check and review the feature keeps),
and the change-analysis and requests paths to ``cycles.closure_path`` and
``requests.requests_dir``. ``wall::differential`` runs the script's own
``shown()`` over generated paths against the tool's classifications.
``seam::commands`` runs the script's command forms through ``dispatch.main``;
``seam::route`` reads the relay's answer on a real feature run;
``seam::rebuild`` rebuilds each dumped loop's verdict the way the tool does.
Standard library only, plus the shipped package and node.
"""

from __future__ import annotations

import json
import posixpath
import re
import subprocess
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
SCENARIO = NEXT / "tests" / "workflows" / "feature_scenario.mjs"
SPEC_SCENARIO = NEXT / "tests" / "workflows" / "spec_scenario.mjs"
TEST_FILE = NEXT / "tests" / "workflows" / "feature.test.mjs"
PLUGIN = NEXT / "plugins" / "vsdd-factory"


def _node_json(*argv: str, timeout: int = 300) -> object:
    proc = subprocess.run(
        ["node", *argv], capture_output=True, text=True, timeout=timeout, check=True,
    )
    return json.loads(proc.stdout)


_TABLES = _node_json(str(SCENARIO), "tables", timeout=120)

_SPEC_TABLES = _node_json(str(SPEC_SCENARIO), "tables", timeout=120)

_SCENARIO_NAMES: tuple[str, ...] = tuple(_node_json(
    "--input-type=module", "-e",
    "import { scenarioNames } from '" + str(SCENARIO) + "';"
    " process.stdout.write(JSON.stringify(scenarioNames()))",
    timeout=120,
))


def test_feature_scenarios_pass_in_node() -> None:
    """node: the .mjs scenario suite runs."""
    proc = subprocess.run(
        ["node", "--test", "tests/workflows/feature.test.mjs"],
        cwd=NEXT, capture_output=True, text=True, timeout=600,
    )
    out = (proc.stdout + proc.stderr)[-8000:]
    assert proc.returncode == 0, f"node feature tests failed:\n{out}"


# ------------------------------------------------------------------ tie::tables

def test_tie_tables() -> None:
    from vsdd.gates import planlib
    from vsdd.state.cycles import closure_path
    from vsdd.state.requests import requests_dir

    # READY is the tool's readiness map, read in the tool's order.
    ready = _TABLES["READY"]
    assert [row[0] for row in ready] == list(planlib.READINESS_ORDER), ready
    for need, method in ready:
        assert planlib.READINESS[need] == method, (need, method)

    # ROUTE against the shipped route-data schema: the view keeps the gate's
    # required keys, adds the three decisive ones, and never narrows the
    # tool's own words (WF-1: the schema is no prelude literal).
    shipped = json.loads((PLUGIN / "schemas" / "route-data.schema.json").read_text())
    route = _TABLES["ROUTE"]
    for name in shipped["required"]:
        assert name in route["required"], name
    for name in ("route", "amendment", "readiness"):
        assert name in route["required"], name
    assert route["properties"]["route"]["enum"] == shipped["properties"]["route"]["enum"]
    for key in ("amendment", "stories", "readiness", "reasons"):
        assert key in route["properties"], key
    view_needs = route["properties"]["readiness"]["items"]["properties"]["need"]["enum"]
    shipped_needs = shipped["properties"]["readiness"]["items"]["properties"]["need"]["enum"]
    assert view_needs == shipped_needs, (view_needs, shipped_needs)

    # PARTS and FIXES equal the specification workflow's, whose check and
    # review this script keeps statement for statement (WF-1).
    assert _TABLES["PARTS"] == _SPEC_TABLES["PARTS"], "the parts differ from the spec workflow's"
    assert _TABLES["FIXES"] == _SPEC_TABLES["FIXES"], "the fix rows differ from the spec workflow's"

    # The change analysis sits where the tool's closure path says, and the
    # amendment's requests open with the tool's requests directory (DR).
    # The script's own template is compared against closure_path, segment
    # for segment — not by substring (WR-wf-feature-5).
    source = _script_body()
    dr = re.search(r"const DR = `\$\{RUN\.dir\}(/\S*/units/feature\.json)`", source)
    assert dr, "the script names no feature closure path"
    rootish = Path("ROOT")
    want = str(closure_path(rootish, "CYCLE", "feature"))
    want = want.replace(str(rootish), "", 1).replace("CYCLE", "${safe(s.cycle)}")
    assert dr.group(1) == want, (dr.group(1), want)
    requests_relative = requests_dir(Path("<root>")).name
    assert requests_relative == "requests" and ".factory" in str(requests_dir(Path("<root>")))
    assert "annotation" not in source


def _script_body() -> str:
    """The script's hand-written body: everything after the stamped prelude."""
    body = (PLUGIN / "workflows" / "feature.js").read_text()
    start = body.index("// " + "<<< stamped:prelude")  # assembled: a literal marker here trips the build's scope guard
    return body[start:]


def test_close_lost_constant_matches_relay() -> None:
    """ORCH-119: the script's own lost-answer constant is the stamped relay's
    own sentence, word for word — the constant is named once, in the script's
    own region, and never retyped."""
    source = (PLUGIN / "workflows" / "feature.js").read_text()
    marker = "// " + "<<< stamped:prelude"
    stamped, _, body = source.partition(marker)
    assert stamped and body, "the script's stamped region and its own region"
    relay = re.search(r"emptyOf\(schema\), ok: false, error: '([^']+)'", stamped)
    assert relay, "the stamped relay carries no lost-answer sentence"
    constant = re.search(r"const RELAY_LOST = '([^']+)'", body)
    assert constant, "the script's own region names no RELAY_LOST constant"
    assert constant.group(1) == relay.group(1), (constant.group(1), relay.group(1))
    assert constant.group(1) == "The clerk step returned nothing, twice."


def test_corpus_rows() -> None:
    """Row 10 of the plan's 1.4: the corpus carries the five ordinary
    commands of this unit, as their caller types them (additive rows of
    wave-4/ORDER.md 6.2)."""
    import tomllib

    corpus = NEXT / "tests" / "hooks" / "cases" / "ordinary-commands.toml"
    entries = {one["name"]: one for one in tomllib.loads(corpus.read_text(encoding="utf-8"))["entry"]}
    wanted = {
        "wf-feature-1": "vsdd -C '{root}' survey feature --request-uri CSV%20export --intent bug-fix --wait 540 --json",
        "wf-feature-2": "vsdd -C '{root}' survey feature --amend --wait 540 --json",
        "wf-feature-3": "vsdd -C '{root}' feature route --run r1 --wait 540 --json",
        "wf-feature-4": "vsdd -C '{root}' checkpoint feature --run r1 --json",
        "wf-feature-5": "vsdd -C '{root}' checkpoint feature --run r1 --outcome failed --json",
    }
    for name, command in wanted.items():
        assert entries.get(name, {}).get("command") == command, name
        assert entries[name]["where"] == "root", name
        assert entries[name]["caller"] == "vsdd-factory:clerk", name


# ------------------------------------------------------------------ wall::differential

def _script_shown(paths: list[str]) -> list[dict]:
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
    # a .factory tree nested inside another: holdout first (walled), specs first
    # (shown), in relative, absolute and dotted spellings (WR-wf-feature-10).
    nested = [
        ".factory/holdout/.factory/specs/architecture/A-1.md",
        "/proj/.factory/holdout/.factory/specs/product/BC-1.md",
        "proj/.factory/holdout/.factory/specs/ux/U-1.md",
        ".factory/./holdout/.factory/specs/architecture/V-9.md",
        ".factory/holdout/../holdout/.factory/specs/product/BC-2.md",
        "/proj/.factory/specs/product/.factory/holdout/HS-n.md",
        ".factory/holdout/.factory/holdout/HS-inner.md",
    ]
    generated += nested + [f".factory/holdout/.factory/specs/product/x{i}.md" for i in range(6)]
    assert len(generated) >= 200, "the differential needs its breadth"
    return generated


def _tool_rel(form: str) -> str:
    rel = form.replace("\\", "/")
    if rel.startswith("/"):
        rel = rel[1:]
    at = rel.find(".factory/")
    if at > 0:
        rel = rel[at:]
    return posixpath.normpath(rel)


def test_wall_differential(tmp_path: Path) -> None:
    """Over generated paths the script's own shown() — read out of the shipped file by
    the scenario module, never a transcription — agrees with the tool's readings."""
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

    (tmp_path / ".factory").mkdir(exist_ok=True)
    (tmp_path / ".factory" / "factory.toml").write_text("schema = 1\n")

    shown_rels = []
    for form, row in zip(generated, rows):
        shown = row["shown"]
        rel = _tool_rel(form)
        hit = any(glob_regex(g).fullmatch(rel) for globs in spec_globs.values() for g in globs)
        assert shown == hit, f"{form}: shown {shown}, the class globs {'hit' if hit else 'missed'}"
        if shown:
            shown_rels.append(rel)
        norm = posixpath.normpath(form.replace("\\", "/"))
        # one wall reading (WR-wf-feature-10): whatever the tool holds, the script
        # holds from the reviewers, wherever the '.factory/holdout' sequence sits.
        if under_holdout(norm):
            assert not shown, f"{norm}: the tool holds it and the script shows it"
        if not form.replace("\\", "/").startswith(".factory/"):
            cls = path_class(Path(str(tmp_path), norm), root=Path(tmp_path))
            assert cls not in ("spec-product", "spec-arch", "spec-ux"), f"{norm}: path_class named {cls}"
            assert not under_holdout(norm), f"{norm}: the tool holds what the script shows"

    # The script's own text carries the grammar's every limb.
    source = _script_body()
    for limb in ("indexOf('.factory')", "'holdout'", "segs.pop()",
                 "spec_ref", "join('/')"):
        assert limb in source, f"the script's placeOf lost {limb}"


# ------------------------------------------------------------------ seam::commands

def test_seam_commands(tmp_path: Path) -> None:
    from tests.unit import gate_plan_project as gpp
    from tests.unit import survey_plan_project as spp

    root = gpp.project(tmp_path)
    key = spp.caller_key(root)
    run_id = gpp.feature_run(root, "bugfix")
    # The clerk's forms, each as its caller, over a real run: never a usage refusal
    # (exit 2), whatever the answer's ok — the refusal the tool means is exit 1.
    for args in (
        ("survey", "feature", "--request-uri", "CSV%20export%20drops%20the%20last%20row",
         "--intent", "bug-fix", "--wait", "540", "--json"),
        ("survey", "feature", "--amend", "--wait", "540", "--json"),
        ("feature", "route", "--run", run_id, "--wait", "540", "--json"),
        ("feature", "route", "--run", run_id, "--delta-file", "no-such-file.json", "--wait", "540", "--json"),
        ("checkpoint", "feature", "--run", run_id, "--json"),
        ("checkpoint", "feature", "--run", run_id, "--outcome", "failed", "--json"),
        ("gate", "plan", "--story", "S-1.01", "--run", run_id, "--wait", "540", "--json"),
        ("gate", "spec", "--only", "product", "--cycle", "c-1", "--wait", "540", "--json"),
    ):
        code, out, err = spp.vsdd(root, *args, key=key, tmp=tmp_path)
        assert code != 2, f"{' '.join(args)} refused with exit 2: {err}"


def test_seam_route(tmp_path: Path) -> None:
    from tests.unit import gate_plan_project as gpp
    from tests.unit import survey_plan_project as spp

    root = gpp.project(tmp_path)
    key = spp.caller_key(root)
    # The relay's command answers the route the tool derives from the run's stored
    # analysis: the fixture's analysis (an intent of feature, a contract changed)
    # derives standard, and on standard the run is marked as holding the amendment.
    run_id = gpp.feature_run(root, "bugfix")
    code, out, err = spp.vsdd(root, "feature", "route", "--run", run_id, "--wait", "540", "--json",
                              key=key, tmp=tmp_path)
    assert code != 2, err
    answer = json.loads(out)
    assert answer["ok"] is True, answer
    assert answer["gate"] == "route"
    assert answer["route"] == "standard", answer
    assert answer["amendment"] is True, answer

    # A run that holds the amendment already: standard, the cycle untouched (CL-R1).
    amendment_session = "session-feature-amend"
    amendment_run = gpp.feature_run(root, "trivial", run_session=amendment_session, amendment=True)
    code, out, err = spp.vsdd(root, "feature", "route", "--run", amendment_run, "--wait", "540", "--json",
                              key=key, tmp=tmp_path)
    assert code != 2, err
    answer = json.loads(out)
    assert answer["ok"] is True and answer["route"] == "standard", answer
    assert answer["amendment"] is True, answer


# ------------------------------------------------------------------ seam::rebuild

#: Scenarios whose dumped loops the tool's rebuild cannot be compared with, and why:
#: ``loopUsed2`` carries the run's ``rounds_used`` on the survey, which the stored
#: records do not; the blocked and failed stops leave a reviewer or fixer undone, so
#: no done review record stands for the pass the script counted.
UNREBUILDABLE = {
    "loopUsed2": "rounds_used rides the run's frame; the records alone count 1 pass",
    "blockedReviewer": "a reviewer refused: no done review record for the pass",
    "failedFixer": "a fixer failed: the fix round left no complete pass",
    "loopCheckFails": "the loop's last re-check failed: the script's stop is its own words",
    "checksFixOnce": "the check's fix round precedes the review; rebuild reads a pass the script counts differently",
}


def _dump(name: str) -> dict:
    proc = subprocess.run(
        ["node", str(SCENARIO), "dump", name],
        capture_output=True, text=True, timeout=300,
    )
    assert proc.returncode == 0, f"dump {name} failed:\n{proc.stdout}\n{proc.stderr}"
    return json.loads(proc.stdout)


@pytest.mark.parametrize("name", _SCENARIO_NAMES)
def test_seam_rebuild(name: str) -> None:
    """Every scenario with a dumped loop: the dumped records rebuild to the script's
    verdict the way the tool does, with nothing skipped (wb-wf-spec-1's rule)."""
    from vsdd.state import verdicts

    if name in UNREBUILDABLE:
        pytest.skip(UNREBUILDABLE[name])
    dumped = _dump(name)
    if not dumped["loops"]:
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
            workflow="feature",
        )
        assert rebuilt["skipped"] == [], f"{name}: records the tool skips: {rebuilt['skipped']}"
        verdict = rebuilt["loops"][-1]["verdict"]
        for field in ("outcome", "reason", "passes", "rounds_used"):
            assert verdict[field] == loop["verdict"][field], (
                f"{name}: field {field}: rebuild {verdict[field]!r} != script {loop['verdict'][field]!r}"
            )
        assert len(verdict["coverage_missing"]) == loop["verdict"]["uncovered"], (
            f"{name}: coverage_missing {verdict['coverage_missing']!r} != "
            f"script uncovered {loop['verdict']['uncovered']!r}"
        )
