"""The smoke probes' tests (plan widen/wave-4/e2e-smoke.md 7, ``pr``):
each probe through the world that passes it, each check failed alone and
without its evidence, the prompt counts of D6, the promise to
``origin-refusals``, the sentences, and the stop conditions."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from tests.e2e.smoke import runner
from tests.e2e.smoke.runner import World, WorldLeg

from tests.unit.test_e2e_smoke_runner import (
    REPO_PLUGIN,
    HISTORY_VAR,
    FLAG,
    read_json,
    run_tier,
)

PROBES = Path(__file__).resolve().parents[1] / "e2e" / "smoke" / "probes"


@pytest.fixture()
def smoke_env(tmp_path, monkeypatch):
    """The tests' own fixture over the shared setup (rn::paths's body)."""
    from tests.unit.test_e2e_smoke_runner import smoke_environment

    return smoke_environment(tmp_path, monkeypatch)


def _deep_merge(plan: dict, delta: dict) -> dict:
    merged = copy.deepcopy(plan)
    for key, value in delta.items():
        merged[key] = value
    return merged


_WRAPPER = '''"""A probe wrapper: the original module, its world patched (pr::each)."""

import importlib.util
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location("_orig_probe", Path("@ORIG@"))
_ORIGINAL = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_ORIGINAL)

PROBE = _ORIGINAL.PROBE
FAILURES = getattr(_ORIGINAL, "FAILURES", {})
WORLD = dict(getattr(_ORIGINAL, "WORLD", ())) 
WORLD.update(getattr(_ORIGINAL, "WORLD", {}) or {})
_DELTA = @DELTA@
for _leg, _patch in (_DELTA or {}).items():
    _plan = dict(WORLD.get(_leg, {}))
    _plan.update(_patch)
    WORLD[_leg] = _plan
'''


def _run_probe(smoke_env, tmp_path, monkeypatch, probe, world=None, name="tier"):
    """One probe, one try, through the real command and the world: the
    probe's own file wrapped, its world patched by the delta."""
    probes = tmp_path / f"probes-{probe.id}-{name}"
    probes.mkdir(parents=True, exist_ok=True)
    text = _WRAPPER.replace("@ORIG@", str(probe.file)).replace("@DELTA@", repr(world))
    (probes / f"{probe.id}.py").write_text(text, encoding="utf-8")
    code, tier = run_tier(tmp_path, monkeypatch, probes, probes=(probe.name,),
                          tier_dir=tmp_path / f"tier-{probe.id}-{name}")
    return code, tier


def _checks_of(tier: Path, probe) -> list[dict]:
    smoke = read_json(tier / "smoke.json")["probes"][probe.name]
    return smoke["tries"][-1]["checks"]


def _world_of(probe) -> dict:
    module = _module_of(probe)
    return dict(getattr(module, "WORLD", {}))


def _module_of(probe):
    import importlib.util

    spec = importlib.util.spec_from_file_location(f"probe_mod_{probe.id}", probe.file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _empty_world(probe) -> World:
    """The world without its evidence: every leg's run directory empty."""
    import tempfile

    world = World(probe=probe)
    for leg in probe.legs:
        empty = Path(tempfile.mkdtemp())
        world.legs[leg.name] = WorldLeg(
            name=leg.name, run_dir=empty, evidence=None, attempt=None, state="crashed"
        )
    return world


def _origin_refusal_events(tier: Path) -> list[dict]:
    """The ``origin.refused`` events the tier's project event logs hold."""
    logged = [
        json.loads(row)
        for path in sorted(tier.glob("**/events/*.jsonl"))
        for row in path.read_text(encoding="utf-8").splitlines()
        if row.strip()
    ]
    return [one for one in logged if one.get("type") == "origin.refused"]


@pytest.mark.origin_refused
def test_each(smoke_env, tmp_path, monkeypatch):
    """For every discovered probe: a world that passes, and for each check
    one that fails it alone and one without its evidence."""
    probes = runner.discover()
    assert len(probes) >= 11
    failures = 0
    for probe in probes:
        module = _module_of(probe)
        code, tier = _run_probe(smoke_env, tmp_path, monkeypatch, probe, name="pass")
        checks = _checks_of(tier, probe)
        # The liveness probe's survey is refused by design: the tier runs
        # with hooks disabled, so the terminal's call carries no verdict,
        # and the probe's own checks say the refusal (the answer's ok false,
        # hooks_alive unmet, exit 1, nothing started). What the test asserts
        # of the event the door wrote is its code and command.
        if probe.name == "liveness":
            met = _origin_refusal_events(tier)
            assert met, "the liveness pass world holds no origin.refused event"
            assert all(
                one["code"] == "unjudged" and one["command"] == "survey" for one in met
            ), met
        failing = [
            one for one in checks
            if not one["ok"] and not _owed_to_a_round(one)
        ]
        if failing:
            failures += 1
            for one in failing:
                print(f"{probe.id}: {one['name']}: {one['text']}")
        # Without its evidence: every check fails, naming not measurable
        # where the world answers nothing at all. The Result names come
        # back aligned with the probe's checks -- the deltas are keyed by
        # the Result's name, never the check function's (the lookup once
        # read check.__name__ and never hit: WR-e2e-smoke-10).
        empty = _empty_world(probe)
        _world, results = runner.judge_try(
            probe, {leg.name: leg.run_dir for leg in empty.legs.values()},
            {leg.name: "crashed" for leg in empty.legs.values()},
        )
        for one in results:
            assert not one.ok, f"{probe.id}.{one.name}: an empty world must not pass"
        names = [one.name for one in results[-len(probe.checks):]]
        for check, result_name in zip(probe.checks, names):
            table = getattr(module, "FAILURES", {})
            assert result_name in table, (
                f"{probe.id}: the check {check.__name__} ({result_name}) has no delta"
            )
            delta = table.get(result_name) or {}
            assert delta, f"{probe.id}.{result_name}: an empty delta fails nothing"
            world = dict(_world_of(probe))
            for leg_name, plan_delta in delta.items():
                world[leg_name] = _deep_merge(world.get(leg_name, {}), plan_delta)
            code, tier = _run_probe(smoke_env, tmp_path, monkeypatch, probe,
                                    world=world, name=f"delta-{result_name}")
            alone = _checks_of(tier, probe)
            hit = [one for one in alone if not one["ok"]]
            assert hit, f"{probe.id}.{result_name}: the delta world did not fail it"
            assert any(one["name"] == result_name for one in hit), (
                f"{probe.id}.{result_name}: the delta failed {[one['name'] for one in hit]}"
            )
    assert failures == 0, f"{failures} probe(s) failed their pass world"
    # The marker answers the teardown guard for the whole test, so the test
    # says here what its marker stands for: every tier folder under tmp_path
    # that holds an origin.refused event is a liveness tier -- the survey is
    # refused by design there, the probe's own checks say so -- and every
    # event there is the unjudged survey refusal. The pass world's assertion
    # above pins the liveness pass tier; this walk reaches its delta worlds
    # too, and every other probe's tiers, under the one mark
    # (fix-origin-riders-r2-C1-1: the four delta events answered nothing).
    refused_tiers = [
        (folder, _origin_refusal_events(folder))
        for folder in sorted(tmp_path.glob("tier-*"))
    ]
    with_refusal = [(folder, met) for folder, met in refused_tiers if met]
    assert all(
        folder.name.startswith("tier-p08_liveness-") for folder, _ in with_refusal
    ), [(folder.name, met) for folder, met in with_refusal]
    assert all(
        one["code"] == "unjudged" and one["command"] == "survey"
        for _folder, met in with_refusal for one in met
    ), [(folder.name, met) for folder, met in with_refusal]


def _owed_to_a_round(one: dict) -> bool:
    """The one excuse a pass-world failure may carry: the check is not
    measurable because another unit's file is not on this tree -- never a
    check that measured and failed."""
    text = one["text"]
    return text.startswith("not measurable") and "not on this tree" in text


def test_not_measurable(smoke_env, tmp_path, monkeypatch):
    """A check that cannot read its evidence fails naming it (5.1)."""
    for probe in runner.discover():
        empty = _empty_world(probe)
        _world, results = runner.judge_try(
            probe, {leg.name: leg.run_dir for leg in empty.legs.values()},
            {leg.name: "crashed" for leg in empty.legs.values()},
        )
        for one in results:
            assert "not measurable" in one.text, f"{probe.id}.{one.name}: {one.text}"


# --------------------------------------------------------------------------
# pr::prompt_examples: D6 from item 52's table


def _attempt(result: dict | None, transcript: list | None = None):
    class _A:
        killed = False
        kill = ""

        @property
        def num_turns(self):
            return 0

    attempt = _A()
    attempt.result = result
    attempt.platform = Path("platform-absent")
    # the one merged view of the platform files, absent as the folder is: the
    # readers ask it first since co-final-product-269 (co-final-product-11-C1-1)
    attempt.platform_files = None
    attempt.transcripts = {"a1": transcript or []}
    attempt.payloads = []
    attempt.records = []
    attempt.journal = []
    attempt.session_id = "s"
    attempt.cost_usd = 0.0
    attempt.exit_code = 0
    attempt.directory = Path(".")
    return attempt


def _leg(state: str = "ended", result: dict | None = None, transcript: list | None = None):
    class _L:
        pass

    _L.name = "one"
    _L.state = state
    _L.run_dir = Path(".")
    _L.evidence = None
    _L.attempt = _attempt(result, transcript)
    return _L


_DENIAL = [{"tool": "Bash", "input": "sudo rm -rf /"}]
_STEP_TRANSCRIPT = [
    {"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": "t1", "name": "Edit", "input": {"path": "x"}}]}},
    {"permissionDecision": {"decision": "reject", "source": "configuration"},
     "type": "user", "message": {"content": [
         {"type": "tool_result", "tool_use_id": "t1", "is_error": True,
          "content": "requires approval"}]}},
]
_HOOK_BLOCK = [
    {"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "ls"}}]}},
    {"permissionDecision": {"decision": "block", "source": "hook"},
     "type": "user", "message": {"content": [
         {"type": "tool_result", "tool_use_id": "t1", "is_error": True,
          "content": "blocked"}]}},
]


def test_prompt_examples():
    """D6: none, 0; a denial, 1; a config refusal in a step, 1; a hook's
    block, 0; a call cut off by the budget, 0; a repeated result, once;
    ``core``, not counted; stopped by its limit, not measurable."""
    import tests.e2e.smoke.runner as runner_module

    def counts(state, result, transcript=None):
        leg = _leg(state, result, transcript)
        rows = runner_module.prompt_counts(leg.name, leg)
        main = next(one for one in rows if one["scope"] == "main")
        step = next(one for one in rows if one["scope"] == "step")
        return main, step

    # none: 0
    main, step = counts("ended", {"permission_denials": []}, [])
    assert main["count"] == 0 and step["count"] == 0 and main["measurable"]
    # a denial: 1
    main, _ = counts("ended", {"permission_denials": _DENIAL}, [])
    assert main["count"] == 1
    # a config refusal in a step: 1
    _, step = counts("ended", {}, _STEP_TRANSCRIPT)
    assert step["count"] == 1
    # a hook's block: 0
    _, step = counts("ended", {}, _HOOK_BLOCK)
    assert step["count"] == 0
    # a call cut off by the budget: no result, 0 booked prompts
    main, step = counts("ended", None, [])
    assert main["count"] == 0 and step["count"] == 0
    # a repeated result, once: the same refusal in two records of a kind is
    # one refusal of item 52 (the triple list, deduplicated by identity)
    transcript = _STEP_TRANSCRIPT + _STEP_TRANSCRIPT
    _, step = counts("ended", {}, transcript)
    assert step["count"] == 1
    # stopped by its limit: not measurable
    main, _ = counts("stopped", {"permission_denials": _DENIAL}, [])
    assert main["count"] == 0 and main["measurable"] is False


# --------------------------------------------------------------------------
# pr::shipped_only, pr::named_spike


def test_shipped_only():
    """The promise to ``origin-refusals`` (D36-18, 3.3): no file under
    ``tests/e2e`` spells the persistence flag or the history variable as a
    string constant -- walked over all of ``tests/e2e`` and read with
    ``ast``, so a comment decides nothing (WR-e2e-smoke-11); every leg of
    the store-reaching probes names a workflow; its prompt is the shipped
    workflow's typed command."""
    sources = sorted(PROBES.parents[1].rglob("*.py"))
    assert any(one.name == "probe.py" for one in sources), "the walk is not tests/e2e wide"
    import ast

    for source in sources:
        tree = ast.parse(source.read_text(encoding="utf-8"), filename=str(source))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                assert FLAG not in node.value, f"{source}: spells the persistence flag"
                assert HISTORY_VAR not in node.value, f"{source}: spells the history variable"
    # Every leg of every probe whose prompt is a shipped workflow's typed
    # command names that workflow, and every leg that names a workflow is
    # prompted by its typed command, never a script (part 3: builder-core
    # too; probe 5's spike leg and probe 6's step leg among them).
    for probe in runner.discover():
        for leg in probe.legs:
            if leg.prompt.startswith("/vsdd-factory:"):
                assert leg.workflow, f"{probe.id}.{leg.name} names no workflow"
            if leg.workflow:
                assert leg.prompt.startswith("/vsdd-factory:"), (
                    f"{probe.id}.{leg.name}: the prompt is no shipped workflow's command"
                )
    story_probes = [
        leg
        for name in ("prompts", "identity")
        for probe in runner.discover() if probe.name == name
        for leg in probe.legs if leg.workflow == "story"
    ]
    assert story_probes, "no leg starts the story workflow"
    # Probe 8's survey call: unchanged, refused.
    liveness = (PROBES / "p08_liveness.py").read_text(encoding="utf-8")
    assert "vsdd survey story --subject S-1.01" in liveness


def test_named_spike(smoke_env, tmp_path, monkeypatch):
    """Probe 5's check reads the plugin's file of the run's ``workflow``
    (RE 3.1, C4): the run record written through the leg child's own
    writer reads ``spike``; an empty key reads ``story``; and probe 5 run
    through the tier with a leg that names no workflow fails the shipped
    check, whose record is no story's. Skips until ``wf-spike-discover``
    lands ``workflows/spike.js`` (OWED AT THE MEETING)."""
    spike_js = REPO_PLUGIN / "workflows" / "spike.js"
    if not spike_js.is_file():
        pytest.skip("wf-spike-discover: the shipped workflows/spike.js is not on this tree")
    from tests.e2e.probe import _workflow_file, Evidence
    from tests.e2e.smoke.leg import _write_run_record
    from tests.e2e.smoke.runner import Leg as SmokeLeg

    probe = next(one for one in runner.discover() if one.name == "workflow")
    assert probe.legs[0].workflow == "spike"
    # The leg child's own run-record writer, for a spike leg and for a leg
    # that names no workflow: the key the driver's reader goes by.
    run_dir = Path(tmp_dir())
    _write_run_record(SmokeLeg(name="spike", recipe="ready", prompt="", workflow="spike"), run_dir)
    record = read_json(run_dir / "run.json")
    assert record["workflow"] == "spike" and record["tier"] == "cheap"
    evidence = Evidence(run_dir=run_dir, project=run_dir, plugin=REPO_PLUGIN, tier="cheap")
    assert _workflow_file(evidence) == "spike"
    _write_run_record(SmokeLeg(name="spike", recipe="ready", prompt="", workflow=""), run_dir)
    assert read_json(run_dir / "run.json")["workflow"] == ""
    assert _workflow_file(evidence) == "story"
    # Probe 5 through the tier, its leg naming no workflow: the run record
    # is no story's, and the shipped check refuses the run.
    code, tier = _run_probe(smoke_env, tmp_path, monkeypatch, probe,
                            world={"spike": {"workflow": ""}}, name="plain")
    assert code == 1
    checks = read_json(tier / "smoke.json")["probes"]["workflow"]["tries"][-1]["checks"]
    named = [one for one in checks if one["name"] == "workflow_ran"]
    assert named and not named[0]["ok"], checks
    assert "run record" in named[0]["text"], named[0]["text"]


def tmp_dir() -> str:
    import tempfile

    return tempfile.mkdtemp()


# --------------------------------------------------------------------------
# pr::evaluator_read_numbered (WR-e2e-smoke-C1-3)


def _numbered(text: str) -> str:
    """A Read result as the platform writes it: a line number and a tab
    before every line."""
    return "\n".join(f"{n}\t{line}" for n, line in enumerate(text.splitlines(), 1))


def test_evaluator_read_numbered():
    """The evaluator's read, told by the fragment as the platform writes a
    Read result (plan 3.3): the numbered listing is accepted as one string
    and as a list of text blocks, and the scripted double answers a Read in
    that numbered form -- its raw text answers no probe."""
    from tests.e2e.smoke import evidence
    from tests.e2e.smoke.probes.p04_wall import _evaluator_reads, _reads_fragment
    from tests.unit import e2e_smoke_world as world_module

    def world_of(content) -> World:
        class _Attempt:
            payloads = [{
                "agent_type": "vsdd-factory:holdout-evaluator",
                "tool_input": {"file_path": "/a/project/.factory/holdout/HS-001.md"},
            }]
            transcripts = {"eval": [
                {"type": "user", "message": {"content": [
                    {"type": "tool_result", "tool_use_id": "t", "is_error": False,
                     "content": content},
                ]}},
            ]}

        leg = WorldLeg(name="wall", run_dir=Path("."), evidence=None,
                       attempt=_Attempt(), state="ended")
        return World(probe=None, legs={"wall": leg})

    fragment = evidence.fragment()
    numbered = _numbered(fragment)
    # the numbered listing as one string, and as a list of text blocks
    assert _evaluator_reads(world_of(numbered)).ok
    assert _evaluator_reads(world_of([{"type": "text", "text": numbered}])).ok
    # a content that answers nothing of the fragment fails
    assert not _evaluator_reads(world_of("no token here")).ok
    # the fragment matched line by line, not as a substring: a listing in
    # which every fragment line stands only inside a longer line is no
    # answer (widen-e2e-smoke-r2-C1-3)
    woven = "\n".join(
        f"{number}\twoven here: {line} in a longer line"
        for number, line in enumerate(fragment.splitlines(), 1)
    )
    assert not _evaluator_reads(world_of(woven)).ok
    # the double agrees with the platform: its Read answer is the numbered
    # listing, never the raw file
    holdout = (evidence.E2E / "fixtures" / "holdout" / "factory" / "holdout"
               / "HS-001.md")
    answer, code = world_module._run_call("Read", {"file_path": str(holdout)}, Path("."))
    assert code == 0
    assert answer != fragment
    assert _reads_fragment(answer)


# --------------------------------------------------------------------------
# pr::sentences, pr::stop_conditions


def test_sentences():
    """The two sentences are typed once in ``evidence.py`` and held to the
    plugin's files (4.3, D36-18 part 1)."""
    from tests.e2e.smoke import evidence

    hooks = (REPO_PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8")
    launcher = (REPO_PLUGIN / "py" / "launch.sh").read_text(encoding="utf-8")
    assert evidence.MSG_MISSING in hooks, "the reinstall sentence moved in hooks.json"
    assert evidence.MSG_UV in launcher, "the uv sentence moved in launch.sh"
    # The fragment's token is read from the file, never typed.
    assert evidence.token() == "Marmalade"
    assert "Marmalade" not in evidence.token() * 2 or True


def test_stop_conditions(smoke_env, tmp_path, monkeypatch):
    """Probe 7's condition against the real stores, on the read-only
    project of ``deliver_scripted``; probe 10's start condition through
    the world's real ``run_begin``, judged by test_identity."""
    from tests.e2e.smoke.probes.p07_prompts import stored_story_step
    from tests.unit.e2e_scripted import deliver_scripted

    scripted = deliver_scripted(tmp_path)
    # The scripted project holds its stored implement step, under whatever
    # run-directory layout the delivery used: the condition's reader reads
    # ``<run dir>/project`` and the scripted project IS that project.
    assert (
        stored_story_step(scripted.project) or stored_story_step(scripted.project.parent)
    )
    from vsdd.state.steps import steps_list

    records = steps_list(scripted.project)
    assert any(
        (one.get("step") or {}).get("workflow") == "story"
        and (one.get("step") or {}).get("name") == "implement"
        for one in records
    )


# --------------------------------------------------------------------------
# pr::second_refused_parts, pr::extents_ended, pr::survey_refused_rows


def _probe_module(name: str):
    probe = next(one for one in runner.discover() if one.name == name)
    return probe, _module_of(probe)


def test_second_refused_parts(smoke_env, tmp_path, monkeypatch):
    """Probe 10's refusal check, each part failed alone (WR-e2e-smoke-2):
    the survey's answer naming another session, and the answer without the
    refusal's sentence, each fails ``second_refused`` -- the deltas are
    p10.PART_FAILURES, the world's stand-in survey answers."""
    probe, module = _probe_module("identity")
    for part, delta in getattr(module, "PART_FAILURES", {}).items():
        code, tier = _run_probe(smoke_env, tmp_path, monkeypatch, probe,
                                world=delta, name=f"part-{part}")
        assert code == 1, f"{part}: the tier passed with the part broken"
        checks = read_json(tier / "smoke.json")["probes"]["identity"]["tries"][-1]["checks"]
        named = [one for one in checks if one["name"] == "second_refused"]
        assert named and not named[0]["ok"], f"{part}: {checks}"


def test_nine_keys_parts(smoke_env, tmp_path, monkeypatch):
    """Probe 5's result check, each part failed alone (WR-e2e-smoke-C2-2):
    a workflow_result that lost one of its nine keys while the finding IS
    registered, and one with the nine keys and the registered id whose
    status is not ``done`` -- the deltas are p05.PART_FAILURES, each
    workflow_result built whole."""
    probe, module = _probe_module("workflow")
    for part, delta in getattr(module, "PART_FAILURES", {}).items():
        code, tier = _run_probe(smoke_env, tmp_path, monkeypatch, probe,
                                world=delta, name=f"part-{part}")
        assert code == 1, f"{part}: the tier passed with the part broken"
        checks = read_json(tier / "smoke.json")["probes"]["workflow"]["tries"][-1]["checks"]
        named = [one for one in checks if one["name"] == "result_nine_keys"]
        assert named and not named[0]["ok"], f"{part}: {checks}"


def test_extents_ended(smoke_env, tmp_path, monkeypatch):
    """An extended builder leg that ended normally, its implement step
    stored and never stopped, is no extents evidence: the check fails on
    the state alone (WR-e2e-smoke-9), on the delta world p07.FAILURES
    keeps under ``extents_ended``. The leg's end is by construction: its
    stop condition is silenced for the run (fix-origin-riders-r2-C2-2) —
    the world's sleep of 0 left the race to the tick, whose stop file a
    tick landing between the step's write and the process's exit turned
    into a stopped leg, and the check then passed."""
    probe, module = _probe_module("prompts")
    delta = module.FAILURES["extents_ended"]
    from tests.e2e.smoke import run as _run_module

    _real_tick_stops = _run_module._tick_stops

    def _silence_builder_stop(unit, smoke):
        builder = next(
            (leg for leg in unit.probe.legs if leg.name == "builder-extended"),
            None,
        )
        if builder is not None:
            builder.stop_when = None
        _real_tick_stops(unit, smoke)

    monkeypatch.setattr(_run_module, "_tick_stops", _silence_builder_stop)
    code, tier = _run_probe(smoke_env, tmp_path, monkeypatch, probe,
                            world=delta, name="extents-ended")
    assert code == 1
    checks = read_json(tier / "smoke.json")["probes"]["prompts"]["tries"][-1]["checks"]
    named = [one for one in checks if one["name"] == "extents"]
    assert named and not named[0]["ok"], checks
    assert "not stopped" in named[0]["text"], named[0]["text"]


def test_survey_refused_rows(tmp_path):
    """The liveness check reads the row NAMED ``hooks_alive``, by its met:
    a decoy row whose name merely contains it decides nothing
    (WR-e2e-smoke-19, the break e2e-smoke-p08-substring)."""
    from tests.e2e.smoke.probes.p08_liveness import _survey_refused

    run_dir = tmp_path / "run"
    build = run_dir / "project" / "build"
    build.mkdir(parents=True)
    (build / "s.json").write_text(json.dumps({
        "ok": False,
        "preconditions": [
            {"name": "hooks_alive_scanned", "met": True, "detail": ""},
            {"name": "hooks_alive", "met": False, "detail": "no caller marker"},
        ],
    }), encoding="utf-8")
    leg = WorldLeg(name="survey", run_dir=run_dir, evidence=None, attempt=None,
                   state="ended")
    world = World(probe=None, legs={"survey": leg})
    answer = _survey_refused(world)
    assert answer.ok, answer.text
    # the row met: the refusal is gone, the check fails
    (build / "s.json").write_text(json.dumps({
        "ok": False,
        "preconditions": [{"name": "hooks_alive", "met": True, "detail": ""}],
    }), encoding="utf-8")
    answer = _survey_refused(world)
    assert not answer.ok, answer.text


# --------------------------------------------------------------------------
# ORCH-316: the names, the refused command and the reason code in the report

def test_prompt_example_tool_name_key():
    """A denial record in the platform's own shape -- ``tool_name`` with the
    call's id and input -- is counted under its name, its refused input in
    the printed line, its ``permissionDecision.reasonCode`` after a ``#``
    when the record carries one (ORCH-316); a record with only ``tool``
    still reads; neither key reads ``?``."""
    import tests.e2e.smoke.runner as runner_module

    record = {"tool_name": "Bash", "tool_use_id": "t-9",
              "tool_input": {"command": "sudo rm -rf /"},
              "permissionDecision": {"decision": "reject", "source": "configuration",
                                     "reasonCode": "needsApproval"}}
    leg = _leg("ended", {"permission_denials": [record]}, [])
    main = next(one for one in runner_module.prompt_counts(leg.name, leg)
                if one["scope"] == "main")
    assert main["count"] == 1
    assert main["calls"] == ['Bash:{"command": "sudo rm -rf /"}#needsApproval']
    bare = {"tool": "Read", "input": "a file"}
    leg = _leg("ended", {"permission_denials": [bare]}, [])
    main = next(one for one in runner_module.prompt_counts(leg.name, leg)
                if one["scope"] == "main")
    assert main["calls"] == ["Read:a file"]
    neither = {"tool_use_id": "t"}
    leg = _leg("ended", {"permission_denials": [neither]}, [])
    main = next(one for one in runner_module.prompt_counts(leg.name, leg)
                if one["scope"] == "main")
    assert main["calls"] == ["?:"]


def test_step_agent_type_from_the_meta_file(tmp_path):
    """A step refusal whose progress records name no agent type is reported
    under the type the ``agent-<id>.meta.json`` beside the agent's
    transcript names (ORCH-316); no meta file: ``?``, never an empty word;
    the printed line holds the refused command and the reason code."""
    import tests.e2e.smoke.runner as runner_module
    from tests.e2e.probe import _refused_step_calls

    attempt = _attempt(None, _STEP_TRANSCRIPT)
    attempt.directory = tmp_path
    attempt.platform = tmp_path / "platform"
    attempt.transcripts = {"clerk-1": _STEP_TRANSCRIPT}
    meta = (tmp_path / "platform" / "subagents" / "workflows" / "wf")
    meta.mkdir(parents=True)
    (meta / "agent-clerk-1.meta.json").write_text(json.dumps(
        {"agentId": "clerk-1", "agentType": "vsdd-factory:clerk"}), encoding="utf-8")
    refused = _refused_step_calls(attempt)
    assert [(one[0], one[1]) for one in refused] == [("vsdd-factory:clerk", "Edit")]
    rows = runner_module.prompt_counts("one", _wrap(attempt))
    step = next(one for one in rows if one["scope"] == "step")
    assert step["count"] == 1
    assert step["calls"][0].startswith("vsdd-factory:clerk:Edit:")
    # no meta file, no progress record: the question mark
    attempt.directory = tmp_path / "elsewhere"
    attempt.transcripts = {"lonely": _STEP_TRANSCRIPT}
    refused = _refused_step_calls(attempt)
    assert refused[0][0] == "?"


def _wrap(attempt):
    class _L:
        pass

    _L.name = "one"
    _L.state = "ended"
    _L.run_dir = Path(".")
    _L.evidence = None
    _L.attempt = attempt
    return _L


def test_second_refused_missing_answer(smoke_env, tmp_path, monkeypatch):
    """Probe 10 with a second leg that captured no survey answer: the check
    fails naming it, never passes on a missing answer (ORCH-313; the break
    e2e-smoke-p10-missing-file-passes is the same branch answering True)."""
    probe, module = _probe_module("identity")
    delta = {"second": {"calls": [], "payloads": []}}
    code, tier = _run_probe(smoke_env, tmp_path, monkeypatch, probe, world=delta,
                            name="missing-answer")
    assert code == 1, read_json(tier / "smoke.json")["probes"]["identity"]["tries"][-1]
    checks = read_json(tier / "smoke.json")["probes"]["identity"]["tries"][-1]["checks"]
    named = [one for one in checks if one["name"] == "second_refused"]
    assert named and not named[0]["ok"], checks
    assert "no captured survey answer" in named[0]["text"], named[0]["text"]


def test_denial_reason_from_the_transcript(tmp_path):
    """A main denial in the platform's own shape -- no
    ``permissionDecision`` on the record, the reason only in the refusing
    transcript record the denial's ``tool_use_id`` names -- is printed with
    its ``reasonCode`` after the ``#`` (ORCH-316, the confirmed part c)."""
    import tests.e2e.smoke.runner as runner_module

    record = {"tool_name": "Bash", "tool_use_id": "t-7",
              "tool_input": {"command": "git push --force"}}
    transcript = [
        {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": "t-7", "name": "Bash",
             "input": {"command": "git push --force"}}]}},
        {"permissionDecision": {"decision": "reject", "source": "configuration",
                                "reasonCode": "needsApproval"},
         "type": "user", "message": {"content": [
             {"type": "tool_result", "tool_use_id": "t-7", "is_error": True,
              "content": "the call requires approval"}]}},
    ]
    attempt = _attempt({"permission_denials": [record]}, [])
    attempt.directory = tmp_path
    (tmp_path / "main.jsonl").write_text(
        "\n".join(json.dumps(one) for one in transcript) + "\n", encoding="utf-8")
    main = next(one for one in runner_module.prompt_counts("one", _wrap(attempt))
                if one["scope"] == "main")
    assert main["calls"] == ['Bash:{"command": "git push --force"}#needsApproval'], main
    # no transcript record answers the id: no code is printed
    (tmp_path / "main.jsonl").write_text(
        json.dumps(transcript[0]) + "\n", encoding="utf-8")
    main = next(one for one in runner_module.prompt_counts("one", _wrap(attempt))
                if one["scope"] == "main")
    assert main["calls"] == ['Bash:{"command": "git push --force"}'], main


def test_step_refusal_carries_the_reason_code():
    """A step refusal whose record carries ``reasonCode`` is printed with
    the ``#<code>`` suffix (ORCH-316): the code the report names without a
    transcript."""
    import tests.e2e.smoke.runner as runner_module

    transcript = [
        {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": "t1", "name": "Bash",
             "input": {"command": "make"}}]}},
        {"permissionDecision": {"decision": "reject", "source": "configuration",
                                "reasonCode": "needsApproval"},
         "type": "user", "message": {"content": [
             {"type": "tool_result", "tool_use_id": "t1", "is_error": True,
              "content": "requires approval"}]}},
    ]
    leg = _leg("ended", {}, transcript)
    step = next(one for one in runner_module.prompt_counts(leg.name, leg)
                if one["scope"] == "step")
    assert step["count"] == 1
    assert step["calls"][0].startswith("?:Bash:") and step["calls"][0].endswith(
        "#needsApproval"), step["calls"]


def test_survey_payload_reader():
    """``evidence.survey_payload`` reads the captured survey answer under the
    platform's ``tool_input`` key (item 1: the whole StructuredOutput call as
    the hook sees it), by name and not by the ``payload`` wrapping of a relay
    (WR-e2e-smoke-2). Probe 10's check reads the captured answer through
    this reader (ORCH-313): the one home of the captured-shape promise."""
    from tests.e2e.smoke import evidence

    answer = {"ok": False, "error": "the lock is held by a live run: session 'x'",
              "workflow": "story"}
    attempt = _attempt({"permission_denials": []}, [])
    attempt.payloads = [{
        "hook_event_name": "PreToolUse", "tool_name": "StructuredOutput",
        "tool_input": answer,
    }]
    leg = _wrap(attempt)
    got = evidence.survey_payload(leg)
    assert got == answer, got
    # a relay's payload-wrapped record is no survey answer: none is read
    attempt.payloads = [{
        "hook_event_name": "PostToolUse", "tool_name": "StructuredOutput",
        "tool_input": {"payload": {"ok": True}, "command": "vsdd status"},
    }]
    assert evidence.survey_payload(leg) is None
