"""The baseline's ``mutation`` part (plan gate-release.md 3.8, RG3 Q11,
BL-1): the row joins ``PARTS`` with ``story_gate`` false, a real take
measures it over ``mutation.scores``, the green gate never does, and the
release inherits what the part holds."""

import json
from pathlib import Path
from types import SimpleNamespace

from tests.unit import wave_checks_project as sample
from tests.unit.gate_project import STORY
from vsdd.gates import baseline as bl

MAP = [{"name": "tally", "paths": ["tally/*"], "criticality": "medium"}]


def _printer(payload, tmp_path_factory) -> str:
    """The fake mutation command's source report, under pytest's own
    temporary root (the review's finding 18: no stray ``mkdtemp`` folder is
    left behind)."""
    source = tmp_path_factory.mktemp("gr-part") / "source.json"
    source.write_text(json.dumps(payload), encoding="utf-8")
    return "cp '" + str(source) + "' {report}"


def _files(**per_file) -> dict:
    return {"files": {name: {"mutants": [{"status": one} for one in statuses]}
                      for name, statuses in per_file.items()}}


def _ctx(ns, key="part0000take0000"):
    return SimpleNamespace(
        root=ns.root, key=key, remaining=lambda: 60.0,
        run=lambda command, cwd, output: _sh(ns, command, output))


def _sh(ns, command, output):
    import subprocess

    done = subprocess.run(["sh", "-c", command], cwd=ns.root, capture_output=True,
                          text=True)
    Path(output).write_text(done.stdout + done.stderr, encoding="utf-8")
    # the JobContext.run contract: returncode, seconds, output
    return SimpleNamespace(returncode=done.returncode, seconds=0.0,
                           output=str(output))


def _part_of(ns, name="ingest"):
    from vsdd.state.cycles import closure_read

    record = closure_read(ns.root, "_standing", name, "") or {}
    return (record.get("baseline") or {}).get("parts", {}).get("mutation") or {}


def _with_baseline(ns, items):
    rp_baseline = __import__("tests.unit.release_project", fromlist=["baseline_with"])
    rp_baseline.baseline_with(ns, "ingest", parts={"mutation": {
        "mode": "ids", "items": items}})
    rp_set_cycle(ns)


def rp_set_cycle(ns):
    from vsdd.state.cycles import cycle_read, cycle_write

    record = cycle_read(ns.root, ns.cycle) or {}
    record["baseline"] = "ingest"
    cycle_write(ns.root, record)


def test_mutation_part(tmp_path, tmp_path_factory):
    """Q11 through a real take: ``ids`` with one identity per module under
    its rate; ``exit`` when the tool fails; ``none`` with no command."""
    ns = sample.project(tmp_path, commands={"mutation": "exit 3"},
                        modules=MAP, changes={STORY: {"tally/blade.py": "x = 1\n"}})
    bl.create(ns.root, "ingest", head=ns.scope.base, release_tag="")
    answer = bl.take(_ctx(ns), "ingest", ns.scope.base, config=ns.scope.config, outputs=[])
    part = _part_of(ns)
    # the tool wrote no report at all: the part answers exit with its reason
    assert part.get("mode") == "exit", part
    assert "no-report" in part.get("reason", "") or part.get("reason"), part
    del answer

    ns2 = sample.project(tmp_path_factory.mktemp("none"), commands={}, modules=MAP,
                         changes={STORY: {"tally/blade.py": "x = 1\n"}})
    bl.create(ns2.root, "ingest", head=ns2.scope.base, release_tag="")
    bl.take(_ctx(ns2, "part0000take0001"), "ingest", ns2.scope.base,
            config=ns2.scope.config, outputs=[])
    part = _part_of(ns2)
    assert part.get("mode") == "none", part

    # ids: seven killed of ten, under the 0.8 rate, one identity
    ns3 = sample.project(tmp_path_factory.mktemp("third"),
                         commands={"mutation": "exit 3"}, modules=MAP,
                         changes={STORY: {"tally/blade.py": "x = 1\n"}})
    wave_project_set_keys(ns3)
    payload = _files(**{"tally/blade.py": ["Killed"] * 7 + ["Survived"] * 3})
    source = ns3.root / "report-source.json"
    source.write_text(json.dumps(payload), encoding="utf-8")
    from vsdd.config import load as _load

    wave_project_set_command(ns3, f"cp '{source}' {{report}}")
    bl.create(ns3.root, "ingest", head=ns3.scope.base, release_tag="")
    bl.take(_ctx(ns3, "part0000take0002"), "ingest", ns3.scope.base,
            config=_load(ns3.root / ".factory" / "factory.toml"), outputs=[])
    part = _part_of(ns3)
    assert part.get("mode") == "ids", part
    assert part.get("count") == 1, part


def wave_project_set_keys(ns):
    from tests.unit._repo import set_keys

    set_keys(ns.root, "mutation", **{"kill_rate": {"medium": 0.8}})


def wave_project_set_command(ns, command):
    from tests.unit._repo import set_keys

    set_keys(ns.root, "commands", mutation=command)
    from vsdd.config import load

    ns.scope.config = load(ns.root / ".factory" / "factory.toml")


def test_never_in_green(tmp_path, tmp_path_factory):
    """Q11: the green gate's listing leaves the mutation part out, and the
    part a take wrote stands unchanged after it."""
    ns = sample.project(tmp_path_factory.mktemp("green"), commands={"mutation": "exit 3"},
                        modules=MAP, changes={STORY: {"tally/blade.py": "x = 1\n"}})
    wave_project_set_keys(ns)
    bl.create(ns.root, "ingest", head=ns.scope.base, release_tag="")
    bl.take(_ctx(ns, "part0000green000"), "ingest", ns.scope.base,
            config=ns.scope.config, outputs=[])
    before = _part_of(ns)
    assert before, "the take wrote the part"
    rp_set_cycle(ns)
    record = bl.load(ns.root, ns.cycle)
    assert record is not None
    risable = bl.risable_parts(ns.root, record, ns.scope.config, ns.scope.base,
                               tests_need_kept_report=True)
    listed = bl.story_parts(risable)
    assert "mutation" not in listed, listed
    after = _part_of(ns)
    assert before == after


def test_never_in_green_gate(tmp_path, tmp_path_factory):
    """Q11 through a real green gate (the review's finding 8: the listing
    alone proves nothing): after a red that passes, the green gate's take
    never runs ``commands.mutation`` — the marker file stays unwritten — and
    the gate passes. Break: the ``story_parts`` condition dropped in
    ``gatelib._baseline_prepare``."""
    import json as _json
    import sys

    from tests.unit import test_baseline_green as bg

    ns_root, run, env = bg.make(tmp_path)
    marker = tmp_path / "mutation-marker"
    payload = {"files": {"tally/blade.py": {"mutants": [
        {"status": "Killed"}] * 8}}}
    source = tmp_path / "mutation-source.json"
    source.write_text(_json.dumps(payload), encoding="utf-8")
    from tests.unit._repo import set_keys

    set_keys(ns_root, "commands",
             mutation=f"touch {marker} && cp '{source}' {{report}}")
    # the module map, so the mutation row can really run: without it the
    # check's commands answer [] and the marker proves nothing (finding 8)
    from tests.unit import wave_checks_project

    wave_checks_project.write_modules(ns_root, MAP)
    bg.red_passes(ns_root, run, env, bg.suite(
        bg.case(bg.FLAKE_CLASS, "test_mean_single_value"),
        bg.case("tests.mod", "Suite::test_story_own", "fail")))
    assert not marker.exists(), "the red gate does not measure mutation"
    bg.name_baseline(ns_root, head=bg.story_base(ns_root), take=False)
    import json as _json2

    from tests.unit import gate_project

    gate_project.commit_story(ns_root, {
        "tally/blade.py": gate_project.BLADE_FIXED,
        "suite.json": _json2.dumps(bg.suite(
            bg.case(bg.FLAKE_CLASS, "test_mean_single_value"),
            bg.case("tests.mod", "Suite::test_story_own")))},
        "the fix")
    code, green, err = bg.green(ns_root, run, env)
    assert code == 0 and green["passed"] is True, (green.get("failures"), err)
    assert not marker.exists(), "the green gate's take measured mutation"
    part = _part_of(ns_root)
    # the green gate's take never wrote the part: absent, or none of an
    # earlier take — either way no kill rates were measured at the green
    assert part.get("mode", "absent") in ("none", "absent"), part
    del sys


def test_inherited(tmp_path, tmp_path_factory):
    """Q11: the part holds the failing identity; the release measures the
    same and passes; a worse score and an unheld module fail; with no
    baseline both fail (break: skip the part)."""
    ns = sample.project(tmp_path, commands={"mutation": "exit 3"}, modules=MAP,
                        changes={STORY: {"tally/blade.py": "x = 1\n"}})
    wave_project_set_keys(ns)
    payload = _files(**{"tally/blade.py": ["Killed"] * 7 + ["Survived"] * 3})
    source = ns.root / "report-source.json"
    source.write_text(json.dumps(payload), encoding="utf-8")
    wave_project_set_command(ns, f"cp '{source}' {{report}}")
    _with_baseline(ns, ["tally 7/10"])
    measured = sample.run(ns, rows=[("mutation",
                                     "vsdd.gates.checks.release_rows:MUTATION")])
    assert measured.passed, measured.failures

    # a worse score is a new identity: it fails
    payload = _files(**{"tally/blade.py": ["Killed"] * 6 + ["Survived"] * 4})
    source.write_text(json.dumps(payload), encoding="utf-8")
    ns_worse = sample.project(tmp_path_factory.mktemp("worse"), commands={
        "mutation": f"cp '{source}' {{report}}"}, modules=MAP,
        changes={STORY: {"tally/blade.py": "x = 1\n"}})
    wave_project_set_keys(ns_worse)
    _with_baseline(ns_worse, ["tally 7/10"])
    measured = sample.run(ns_worse, rows=[("mutation",
                                           "vsdd.gates.checks.release_rows:MUTATION")])
    assert not measured.passed, "a worse score fails as new"
    assert any("tally" in one for one in measured.failures)

    # with no baseline, wave-checks' judgment stands
    ns_bare = sample.project(tmp_path_factory.mktemp("bare"), commands={
        "mutation": f"cp '{source}' {{report}}"}, modules=MAP,
        changes={STORY: {"tally/blade.py": "x = 1\n"}})
    wave_project_set_keys(ns_bare)
    measured = sample.run(ns_bare, rows=[("mutation",
                                          "vsdd.gates.checks.release_rows:MUTATION")])
    assert not measured.passed, "with no baseline the module fails"
    assert any("kill rate" in one for one in measured.failures)
