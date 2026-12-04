"""The release workflow's node scenarios and its design ties (widen wave-5
wf-release.md 7, rows p1 to p3).

p1 runs the .mjs scenario suite, so a pytest run covers the shipped
``plugins/vsdd-factory/workflows/release.js`` on every row of the plan's 3.4.
p2 ties the retrospective task's research directory to the glob of
``research-report`` in ``artifacts.registry()``, and the retro step's agent and
method to their row of ``tables/step-methods.toml``, both through
``design_path``. p3 holds ``step_name_problems`` over the shipped script and
``vsdd.state.surveys.row_release.facts`` of a real project against the r6
example, read by the script through ``node release_scenario.mjs dump``'s
overlay form. Standard library only, plus the shipped package.
"""

import importlib.util
import json
import re
import shutil
import subprocess
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
SCENARIO = NEXT / "tests" / "workflows" / "release_scenario.mjs"
SCRIPT = NEXT / "plugins" / "vsdd-factory" / "workflows" / "release.js"

_spec = importlib.util.spec_from_file_location("vsdd_sl_release", NEXT / "tests" / "lint" / "shipped_lint.py")
SL = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(SL)

#: The r6 example's aggregate over ``story``: the eight counts pairwise
#: distinct (3, 9, 6, 1, 2, 4, 5, 7), so a count read under the wrong name
#: fails (WR-wf-release-6 part 1). The same numbers the scenario's ``facts()``
#: and test_wf_release_rows.py hold.
STORY_ROW = {
    "perimeter": "story", "units": 3, "passes": 9, "rounds": 6, "converged": 1,
    "open": 2, "advisory": 4, "dismissed": 5, "waived": 7,
}
VERIFY_ROW = {
    "perimeter": "verify", "units": 1, "passes": 1, "rounds": 1, "converged": 1,
    "open": 0, "advisory": 0, "dismissed": 0, "waived": 0,
}


def test_the_silence_classifier_keeps_the_stamped_relays_sentence() -> None:
    """ORCH-120: the close's silence classifier names the stamped relay's own
    lost-answer sentence once, as ``RELAY_LOST`` in the script's own region,
    and the sentence is the one the stamped prelude answers with."""
    text = SCRIPT.read_text(encoding="utf-8")
    # The closer marker is assembled, not spelled: the build's scan refuses the
    # literal outside a stamping scope.
    closer = "// " + "<" * 3 + " stamped:prelude"
    stamped_at = text.index(closer)
    own = text[stamped_at:]
    found = re.search(r"const RELAY_LOST = '([^']+)'", own)
    assert found, "the script's own region names no RELAY_LOST constant"
    stamped = re.search(r"error: '([^']*returned nothing, twice\.)'", text)
    assert stamped, "the stamped relay answers no lost-answer sentence"
    assert found.group(1) == stamped.group(1)


def _node() -> str:
    node = shutil.which("node")
    if not node:
        raise AssertionError("node is not on PATH; the release scenarios cannot run")
    return node


def test_release_scenarios_pass_in_node() -> None:
    proc = subprocess.run(
        ["node", "--test", "tests/workflows/release.test.mjs"],
        cwd=NEXT,
        capture_output=True,
        text=True,
        timeout=600,
    )
    out = (proc.stdout + proc.stderr)[-8000:]
    assert proc.returncode == 0, f"node release tests failed:\n{out}"


def _dump(node: str, name: str, target: Path, overlay: dict | None = None) -> dict:
    """``node release_scenario.mjs dump <name> [<overlay>]``: the form prints
    the run's {result, error, calls, prompts} on stdout and reads the optional
    file as the overlay of WR-wf-release-2 - the file is an input, and is
    never written by the form."""
    command = ["node", str(SCENARIO), "dump", name]
    if overlay is not None:
        target.write_text(json.dumps(overlay), encoding="utf-8")
        command.append(str(target))
    proc = subprocess.run(command, cwd=NEXT, capture_output=True, text=True, timeout=300)
    assert proc.returncode == 0, f"dump {name} failed:\n{proc.stdout}\n{proc.stderr}"
    return json.loads(proc.stdout)


def _registry_glob(pattern: str) -> re.Pattern:
    parts = pattern.split("*")
    return re.compile(".*".join(re.escape(part) for part in parts))


def test_the_retro_task_carries_the_registry_and_table_homes(tmp_path) -> None:
    from vsdd.state.artifacts import registry

    entry = registry().kinds["research-report"]
    raw = entry.raw_glob
    assert raw, "research-report: the registry row carries no glob"
    directory = raw.split(",")[0].strip().rsplit("/", 1)[0]  # .factory/research

    dumped = _dump(_node(), "clean", tmp_path / "clean.json")
    assert dumped["error"] is None, dumped["error"]
    retro = next(p for p in dumped["prompts"] if "Retrospective of cycle" in p)
    research_dir = re.search(r"Research directory: \S+?/\.factory/research", retro).group(0)
    assert research_dir.endswith("/.factory/research"), research_dir
    # p2's break: the reports spelling is not the registry's directory.
    assert ".factory/reports" not in research_dir
    assert directory in research_dir, (
        f"the research directory {research_dir!r} does not spell the registry glob {raw!r}"
    )

    # The step's agent and method are the table's row, read through design_path.
    import tomllib

    table = tomllib.loads(SL._check.design_path("tables/step-methods.toml").read_text(encoding="utf-8"))
    row = next(
        step for step in table["step"]
        if step["workflow"] == "release" and step["stage"] == "retro"
    )
    assert row["agents"] == ["researcher"]
    assert row["methods"] == ["retrospective"]
    assert "Method: retrospective." in retro


def test_step_names_and_the_facts_example_agree(tmp_path) -> None:
    assert SL.step_name_problems(SCRIPT.read_text(encoding="utf-8")) == []

    # The r6 example, built with the real stores, read by the real rows module.
    from tests.unit import test_registers_spikes_support as sup
    from tests.unit.state_fixtures import make_project
    from vsdd.state import cycles, decisions, runs, steps
    from vsdd.state.surveys.row_release import facts

    root = make_project(tmp_path / "example")

    def verdict(perimeter, *, passes, rounds, outcome, **kw):
        return {"perimeter": perimeter, "head": "h1", "patch_id": "", "passes": passes,
                "rounds_used": rounds, "outcome": outcome, "advisory": kw.get("advisory", 0),
                "dismissed": kw.get("dismissed", 0), "waived": kw.get("waived", 0)}

    for subject, form in (("S-1.01", dict(passes=2, rounds=1, outcome="converged", advisory=4)),
                          ("S-1.02", dict(passes=3, rounds=2, outcome="blocked", dismissed=5)),
                          ("S-1.03", dict(passes=4, rounds=3, outcome="blocked", waived=7))):
        cycles.closure_update(root, "c-1", "story", subject,
                              lambda record, form=form: record.update({"verdict": verdict("story", **form)}))
    cycles.closure_update(root, "c-1", "verify", "",
                          lambda record: record.update({"verdict": verdict("verify", passes=1, rounds=1, outcome="converged")}))

    run = runs.run_open(root, workflow="story", cycle="c-1", session="sess")
    for name, status in (("implement", "blocked"), ("test", "failed"), ("review", "done")):
        steps.store_step(root, {
            "step": {"run": run["id"], "workflow": "story", "subject": "", "name": name,
                     "attempt": 1, "method": "tdd"},
            "status": status, "summary": "", "head": "h1", "data": {},
        }, "vsdd-factory:implementer", "h1")
    # Another cycle's run with a step that did not end done: not this cycle's
    # fact, and a decision of this cycle beside one of the other's.
    other = runs.run_open(root, workflow="story", cycle="c-2", session="sess")
    steps.store_step(root, {
        "step": {"run": other["id"], "workflow": "story", "subject": "", "name": "implement",
                 "attempt": 1, "method": "tdd"},
        "status": "blocked", "summary": "", "head": "h1", "data": {},
    }, "vsdd-factory:implementer", "h1")
    decisions.decision_open(root, cycle="c-1", kind="merge", packet="# merge\n")
    decisions.decision_open(root, cycle="c-2", kind="merge", packet="# other\n")

    key = "story/S-9.01/implement.1"
    sup.needs_spike_step(root, run["id"], key, "does the fold hold?")
    env = sup.marker_for(root)
    code, _reply = sup.spike(root, "spike", "open", "--run", run["id"], "--step", key, "--json", environ=env)
    assert code == 0
    code2, reply2 = sup.spike(root, "spike", "open", "--run", run["id"], "--step", key,
                              "--json", environ=env)
    assert code2 == 0

    read = facts(root, "c-1")
    assert read["perimeters"] == [STORY_ROW, VERIFY_ROW]
    assert read["runs"] == [{"workflow": "story", "count": 1}]
    assert read["decisions"] == [{"kind": "merge", "count": 1}]
    # Two named steps of this run, plus the needs_spike record the spike open
    # wrote: three records that did not end done, all of story.
    assert read["failures"] == [{"workflow": "story", "count": 3}]
    assert read["not_measured"] == []

    # The real facts, laid over `clean` through the dump's overlay form, reach
    # the researcher's task: the sentence in the prompt is the real project's,
    # not a second literal.
    dumped = _dump(_node(), "clean", tmp_path / "overlay.json", overlay={
        "survey": {
            "config": {
                "tier_override": None,
                "review_rules": "",
                "holdout": {"mean_min": 0.85, "must_pass_min": 0.6, "stddev_max": 0.15},
                "notes": [],
                "revise": {},
                "guidance": "",
                "frame": {"released": {"version": "", "tag": ""}, "retro": read},
            },
        },
    })
    assert dumped["error"] is None, dumped["error"]
    retro = next(p for p in dumped["prompts"] if "Retrospective of cycle" in p)
    story = STORY_ROW
    assert (
        f"story: {story['units']} units, {story['passes']} passes, {story['rounds']} rounds, "
        f"{story['converged']} converged, {story['open']} not converged, {story['advisory']} advisory, "
        f"{story['dismissed']} dismissed and {story['waived']} waived findings"
    ) in retro
    assert f"Runs: {read['runs'][0]['count']} {read['runs'][0]['workflow']}." in retro
    assert f"Decisions: {read['decisions'][0]['count']} {read['decisions'][0]['kind']}." in retro
    assert f"Steps that did not end done: {read['failures'][0]['count']} {read['failures'][0]['workflow']}." in retro
    assert "Not measured: none." in retro
    assert dumped["result"]["status"] == "done"
