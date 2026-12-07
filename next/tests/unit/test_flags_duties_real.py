"""The flag scenarios' measured halves (`rl`): each command the dumped
prompts dictate is run through the real ``bin/vsdd`` in a real project, and
the run ends as the canned half (`fs`, tests/workflows/flag.test.mjs) says.
Plan widen/wave-6/flags-duties-b.md 3.4's measured column, D3's two halves:
every `rl` test runs ``node tests/workflows/flag_scenario.mjs dump <name>``,
shows the real tool printing the answers the canned half stands for, and --
where the scenario's answers are the tool's own JSON -- feeds the real
answers back as the overlay of ``dump <name> <file>`` and asserts the status
`fs` asserts. The pairs fed back are the module's ``toolJson``: ``TIES``
below holds them, one test holds the table equal to the module, and every
replay goes through ``_dump``, which checks its pairs against the
declaration (WR-flags-duties-b-4).

`rl::approval` runs since `flags-approve` landed: the checkpoint's close
of its run is the canned answer (a declared tie now), and the next
survey's fill turns the flags on.
On the tree this file stands every expected-failure twin but one is
resolved and runs as a plain test: the F-ON half of `rl::moved` against a
cycle baseline record (WR-flags-duties-b-2 / F2-2, repaired by the landed
flags-story), the withdrawal's passing red record and its last-read green
(WR-flags-duties-b-1 and WB-flags-duties-b-2, repaired by the landed
flags-story, the withdrawal exempted in F-USED), the cleanup story's green
pass (WR-flags-duties-b-F1-1, repaired by the landed scoping of s1), the
real new-fix answer's schema trip (WR-flags-duties-b-C1-2, repaired by
flags-lifecycle's array) and the checkpoint without a cycle
(WR-flags-duties-b-8, whose premise was the test world's empty cycle). The
outstanding one is ``test_rl_removal_auto_checkout_v2_verbatim``, which
waits on lifecycle's bare cleanup key (co-final-product-168-C1-3).
"""

from __future__ import annotations

import json
import os
import pathlib
import pty
import re
import subprocess
import tempfile

import pytest

from . import flags_duties_project as FD
from . import flags_story_project as WORLD

SCENARIO_MJS = FD.PROJECT_ROOT / "tests" / "workflows" / "flag_scenario.mjs"

#: The (scenario, key) pairs the `rl` half holds against the real answer:
#: the canned answers that are the real tool's own JSON, fed back as the
#: overlay of ``dump <name> <file>`` or held equal to the real answer key
#: for key (the survey units). One test holds the table equal to the
#: scenario module's own `toolJson` declaration, and every replay of the
#: measured half goes through ``_dump``, which checks its pairs against
#: that declaration (WR-flags-duties-b-4).
TIES = {
    ("required", "schedules"),
    ("approval", "close"),
    ("enable", "routes"),
    ("enablePending", "unit"),
    ("enablePending", "close"),
    ("removalHuman", "fixes"),
    ("removalHuman", "close"),
    ("removalAuto", "fixes"),
    ("moved", "unit"),
    ("withdraw", "unit"),
}


def _spell_key(text: str) -> str:
    """``text`` with the measured world's flag key spelled as the canned
    scenarios' key. The removalAuto unit is measured on the ``removeme``
    world: the ``checkout_v2`` world itself refuses — the drafted cleanup
    story's frontmatter takes the key as a bare value and the story
    record's subset refuses a bare value with an underscore (measured
    2026-12-07; reported). The spelling touches the key only: no decision
    stem enters a cleanup unit, so no ``flag-checkout-v2`` stem lie of the
    deleted ``_spell_removal`` is kept."""
    return text.replace("removeme", "checkout_v2")


def _declared() -> dict:
    """The scenario module's own declaration, read through node: per
    scenario, the ``toolJson`` keys and the ``owed`` keys with the unit
    that owns each shape."""
    program = (
        "import {FLAG_SCENARIOS as F} from " + json.dumps(str(SCENARIO_MJS)) + ";\n"
        "const out = {};\n"
        "for (const [name, row] of Object.entries(F))\n"
        "  out[name] = {toolJson: row.toolJson, owed: row.owed || {}};\n"
        "process.stdout.write(JSON.stringify(out))\n")
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", program],
        capture_output=True, text=True, timeout=180,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    assert proc.returncode == 0, (proc.returncode, proc.stdout, proc.stderr)
    return json.loads(proc.stdout)


def test_tool_json_declares_the_ties():
    """WR-flags-duties-b-4: the module's ``toolJson`` and this file's
    ``TIES`` say the same thing — every pair the `rl` half holds against
    the real answer is declared, and every declared pair is held — and
    every canned relay key a scenario holds is declared there or in
    ``owed``, which names the unit that owns the shape (the feature
    survey's units: a unit still to come, or the close-out — in this route
    world the dictated survey of the queued change request answers the
    queue's word, measured 2026-12-07)."""
    declared = _declared()
    pairs = {(name, key) for name, row in declared.items()
             for key in (row.get("toolJson") or ())}
    assert pairs == TIES, (sorted(pairs), sorted(TIES))
    owed = {name: keys for name, keys in ((name, row.get("owed") or {})
                                          for name, row in declared.items())
            if keys}
    assert owed == {
        "enable": {"units": "a feature world whose survey answers a unit "
                            "(a unit still to come, or the close-out)"},
    }, owed


def _reset_report(tree) -> None:
    """The tracked report restored, so the gate's own dirtiness check sees
    the worktree as the run left it."""
    subprocess.run(["git", "checkout", "-q", "--", "build/junit.xml"],
                   cwd=tree, capture_output=True)


def _flagged(context) -> str:
    return WORLD.FLAGGED_TEST % {"k": "checkout_v2", "key": FD.KEY}


def _cell(res) -> dict:
    return (res.get("metrics") or {}).get("flags") or {}


def _lines(res):
    return res.get("failures") or []


def _dump(name, overlay=None):
    """One run of ``flag_scenario.mjs dump <name> [<overlay file>]``: the
    scenario through its script's own scenario module, printed as
    ``{script, calls, result, error}`` (plan D3). ``overlay`` is laid over
    the canned scenario as ``runFlag`` lays it. Every overlay key of the
    measured half is a declared tie of the scenario (WR-flags-duties-b-4)
    — save the per-step merge keys ``steps`` and ``coverage``, the
    scenario's own clerk-answer mechanism, which is no tool relay; the
    replays go through this one check."""
    if overlay:
        declared = _declared().get(name) or {}
        tool_json = set(declared.get("toolJson") or ())
        for key in overlay:
            assert key in tool_json or key in ("steps", "coverage"), (
                f"{name}: {key} is no toolJson tie of the scenario: "
                f"{sorted(tool_json)}")
    argv = ["node", str(SCENARIO_MJS), "dump", name]
    if overlay is not None:
        handle, path = tempfile.mkstemp(prefix=f"overlay-{name}-", suffix=".json")
        with os.fdopen(handle, "w", encoding="utf-8") as fh:
            json.dump(overlay, fh)
        argv.append(path)
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        proc = subprocess.run(argv, capture_output=True, text=True, timeout=180,
                              env=env)
    finally:
        if overlay is not None:
            os.unlink(argv[-1])
    assert proc.returncode == 0, (proc.returncode, proc.stdout, proc.stderr)
    return json.loads(proc.stdout)


def _step(dumped, name):
    """The dumped run's last call whose step label is ``name``."""
    found = [c for c in dumped["calls"]
             if str(c["label"]).rsplit("·", 1)[-1].strip().startswith(name)]
    assert found, f"the dumped run has no {name} step: {[c['label'] for c in dumped['calls']]}"
    return found[-1]


def _survey_story(root):
    """The real ``vsdd survey story`` in a story world, as the dumped
    scenario's clerk relay dictates it."""
    code, survey_answer, err = FD.vsdd_json(root, "survey", "story",
                                            "--subject", FD.STORY,
                                            "--wait", "120")
    assert code == 0 and survey_answer.get("ok") is True, (code, survey_answer, err)
    return survey_answer


#: The keys of a survey unit that are the world's own, named and measured
#: in these worlds on 2026-12-07 (the withdraw, moved and enablePending
#: runs, surveyed at the tests' end state): the story's identifiers and the
#: worlds' paths — the story's id and its contract rows (``bcs``,
#: ``bc_paths``), the worlds' worktree, tree, branch, base, head,
#: story_path and demo_dir, and the story's evidence diff (``diff_patch``,
#: the path of the last gate's diff record in the world) — which no canned
#: scenario can carry (the scenarios' own story is S-1.01 behind BC-1.01.001,
#: the worlds' is S-9.01 behind BC-1.00.001), and the real answer's
#: open-findings cell, which the scenario's canned unit leaves off, and the
#: story's evidence log (``test_output``, the path of the last gate's log in
#: the world). The story's stage (``position``: 'green' after a passing
#: green in moved and enablePending, 'red' at the withdrawal's refused
#: green, measured 2026-12-07) cannot ride in a canned unit — the story
#: script routes on it ('ready' is the canned world's dispatching state) —
#: so it is excluded like the paths. The world's dirtiness at the survey is
#: no exclusion: the canned units carry the measured ``dirty: true``. Every
#: other key either side carries is compared by ``_tie_story_unit``: a key
#: the canned unit holds that the real tool prints otherwise then fails,
#: with no chosen list of keys.
WORLD_BOUND_UNIT_KEYS = frozenset({
    "id", "worktree", "tree", "branch", "base", "head", "story_path",
    "bcs", "bc_paths", "demo_dir", "open_findings", "diff_patch",
    "test_output", "position",
})


def _tie_story_unit(dumped, survey_answer):
    """The canned survey unit held against the real one (WR-flags-duties-b-4,
    the landed survey's tie): not a chosen list — every key either side
    carries is compared, but the world-bound keys of
    ``WORLD_BOUND_UNIT_KEYS`` (the worlds' paths and identifiers, measured
    in these worlds), so a canned value the real tool prints otherwise
    fails, whichever key it rides on."""
    canned_units = _step(dumped, "survey")["result"].get("units") or []
    assert canned_units, dumped
    real_units = survey_answer.get("units") or []
    assert len(real_units) == 1, survey_answer
    canned, real = canned_units[0], real_units[0]
    compared = ({key for key in real if key not in WORLD_BOUND_UNIT_KEYS}
                | {key for key in canned if key not in WORLD_BOUND_UNIT_KEYS})
    assert compared, (canned, real)
    for key in sorted(compared):
        assert canned.get(key) == real.get(key), (key, canned.get(key),
                                                  real.get(key))


def _on_plan_project(tmp_path):
    """The flags-plan world with flags on and the cycle's baseline stamped:
    ``flags.require`` asks for the risky kinds once a product exists."""
    from . import flags_plan_project as PLAN
    from .state_fixtures import integration_branch
    from vsdd.state import cycles as _cycles
    from vsdd.state.cycles import cycle_dir as _cycle_dir
    from vsdd.state.store import write_record as _write_record

    root = PLAN.on_project(tmp_path)
    record = _cycles.cycle_read(root, "c-1") or {}
    record["baseline"] = integration_branch(root)
    _write_record(_cycle_dir(root, "c-1") / "cycle.json", record,
                  cap=None, schema="cycle-record")
    return root


def _plan_run(root) -> str:
    """A live plan run of the cycle: the run the story gate judges."""
    from .gate_plan_project import SESSION
    from vsdd.state.locks import run_begin

    begun = run_begin(root, scope="plan", workflow="plan", subject="",
                      session=SESSION, cycle="c-1")
    run_record = begun.get("run") or {}
    return str(run_record["id"] if isinstance(run_record, dict) else run_record)


def test_rl_required(tmp_path):
    """rl::required - ``gate plan`` refuses a story flags.require asks for
    with neither flag nor flag_exempt; the remedy typed, it passes; the
    real answers fed back as the overlay end the run as fs says."""
    from . import flags_plan_project as PLAN

    root = _on_plan_project(tmp_path)
    story = "S-1.01"
    PLAN.write_story(root, story, PLAN.flagged_story(
        story, criticality="high", contracts=[], kind="feature"))
    code, res, err = FD.vsdd_json(root, "gate", "plan", "--story", story,
                                  "--run", _plan_run(root))
    assert code == 1, (code, res, err)
    line = ("S-1.01 must ship behind a flag (flags.require is high-risk): "
            "name one in flag, or give flag_exempt: <reason>")
    assert res["failures"] == [line], res
    # the remedy: the exemption typed, the gate passes
    PLAN.write_story(root, story, PLAN.flagged_story(
        story, criticality="high", contracts=[], kind="feature",
        flag_exempt="the cycle's baseline, by the person's word"))
    code, passing, err = FD.vsdd_json(root, "gate", "plan", "--story", story,
                                      "--run", _plan_run(root))
    assert code == 0 and passing.get("passed") is True, (code, passing, err)
    # D3's tie: the canned half's schedule answer is the gate's own line;
    # the real answers, laid over the scenario, run it as the tool said.
    dumped = _dump("required")
    canned = _step(dumped, "schedule-1")["result"]
    assert canned["failures"] == [line], canned
    real = [{k: v for k, v in answer.items() if k in canned}
            for answer in (res, passing)]
    replay = _dump("required", {"schedules": real})
    assert replay["result"]["status"] == dumped["result"]["status"], replay
    assert replay["result"]["status"] == "done", replay


def test_rl_kinds(tmp_path):
    """rl::kinds - D4's stop at the plan gate, both sentences: a flag
    turned on is a feature story, a flag removed is a fix story; each
    remedy typed as the sentence says, and the gate passes."""
    from . import flags_plan_project as PLAN
    from .flags_story_project import write_flag_record
    from vsdd.state.commits import flush

    for change, wrong, remedy, sentence in (
        ("enable", "fix", "feature",
         "S-1.01: flag_change: enable on a story whose kind is not feature"),
        ("remove", "feature", "fix",
         "S-1.01: a story that removes a flag whose kind is not fix"),
    ):
        world = tmp_path / change
        world.mkdir()
        root = _on_plan_project(world)
        path = pathlib.Path(write_flag_record(
            root, "wizard", remove_when="date:2026-12-31"))
        # the record's owning story is this story, so the owner chain
        # holds, and the default is a plain boolean
        text = path.read_text(encoding="utf-8").replace(
            f"story: {WORLD.STORY}", "story: S-1.01").replace(
            'default: "false"', "default: false")
        path.write_text(text, encoding="utf-8")
        flush(root, "the wizard record")

        def filed(kind):
            PLAN.write_story(root, "S-1.01", PLAN.flagged_story(
                "S-1.01", kind=kind, flag="wizard", flag_change=change,
                contracts=[]))
            story_path = (pathlib.Path(root) / ".factory" / "stories" /
                          "E-1" / "S-1.01.md")
            body = story_path.read_text(encoding="utf-8")
            if "### AC-2" not in body:
                body += ("\n### AC-2\n\nWith the flag off, "
                         "the behaviour that exists holds.\n")
                story_path.write_text(body, encoding="utf-8")

        filed(wrong)
        code, res, err = FD.vsdd_json(root, "gate", "plan", "--story", "S-1.01",
                                      "--run", _plan_run(root))
        assert code == 1, (code, res, err)
        assert sentence in _lines(res), res
        # the remedy: filed again as the kind the change asks for
        filed(remedy)
        code, res, err = FD.vsdd_json(root, "gate", "plan", "--story", "S-1.01",
                                      "--run", _plan_run(root))
        assert code == 0, (code, res, err)
        assert res.get("passed") is True, res


def test_rl_enable_pending(tmp_path):
    """rl::enablePending - the turn-on story refused while a ``pending``
    test remains: green names it; the remedy typed, it passes."""
    root, run, tree = FD.make_story_world(tmp_path, change="enable", world="red")
    env = FD.env_with(root, "vsdd-factory:implementer")
    code, res, err = FD.vsdd_json(root, "gate", "red", "--story", FD.STORY,
                                  "--run", run, "--wait", "120", env=env)
    assert res.get("passed") is True, (res, err)
    WORLD.fixed_world(root)
    pending = _flagged(WORLD).replace(
        "def test_bill_always(self):", "def test_delay__flag_pending_checkout_v2(self):")
    FD.commit_in(tree, {
        "tests/test_pending.py": pending,
        "src/flagdefs.py": '"""The definitions."""\n\ncheckout_v2 = True\n',
    }, "the entry serves the flag on; the pending test is still here")
    _reset_report(tree)
    code, res, err = FD.vsdd_json(root, "gate", "green", "--story", FD.STORY,
                                  "--run", run, "--wait", "120", env=env)
    assert code == 1, (code, res, err)
    lines = _lines(res)
    assert any("the pending test " in one and "is in the report, and the story turns "
               "checkout_v2 on" in one for one in lines), res
    assert any("is moved and passes with checkout_v2 on: give it its own name "
               "back and re-freeze" in one for one in lines), res
    # the remedy: the pending test given its own name back
    FD.commit_in(tree, {"tests/test_pending.py": _flagged(WORLD)},
                 "the pending test is a plain test again")
    _reset_report(tree)
    code, res, err = FD.vsdd_json(root, "gate", "green", "--story", FD.STORY,
                                  "--run", run, "--wait", "120", env=env)
    assert code == 0, (code, res, err)
    assert res.get("passed") is True, res
    real_items = _cell(res).get("review_items")
    # D3's ties (WR-flags-duties-b-4), each held against the real side, no
    # whole-run string: the pending test the real gate refused is the one
    # the canned implementer names and the canned run's summary carries, and
    # the canned survey unit's review items are the ones the real green
    # answer measured.
    dumped = _dump("enablePending")
    assert dumped["result"]["status"] == "partial", dumped
    implement = _step(dumped, "implement")["result"]
    pending_named = re.search(r"the pending test (\S+) is in the report",
                              " | ".join(lines))
    assert pending_named, lines
    pending_name = pending_named.group(1).rsplit("::", 1)[-1]
    assert pending_name in str(implement.get("summary", "")), (pending_name, implement)
    assert pending_name in str(dumped["result"].get("summary", "")), (pending_name, dumped)
    # the survey's unit answer is tied (WR-flags-duties-b-4): the canned
    # unit is the real survey's unit, measured in this world — its review
    # items the ones the real green answer measured.
    _tie_story_unit(dumped, _survey_story(root))
    canned_unit = _step(dumped, "survey")["result"]["units"][0]
    assert canned_unit.get("review_items") == real_items, (canned_unit,
                                                           real_items)
    # and the close is the checkpoint's own relay, tied now that its owner
    # has landed (WR-flags-duties-b-4): at this state — the gates' answers
    # the scenario's blocked implementer stands for — the real checkpoint
    # answers `partial` with the wave's next and no decision (measured on
    # this tree, 2026-12-07), and the canned close is that answer word for
    # word; the replayed real close ends the run as fs::enablePending
    # asserts, the word the run returns (D1).
    code, close_answer, err = FD.vsdd_json(root, "checkpoint", "story",
                                           "--run", run)
    assert code == 0 and close_answer.get("status"), (code, close_answer, err)
    canned_close = _step(dumped, "close")["result"]
    assert canned_close.get("status") == close_answer.get("status") == "partial", \
        (canned_close, close_answer)
    assert canned_close.get("decisions") == close_answer.get("decisions") == [], \
        (canned_close, close_answer)
    assert canned_close.get("next") == close_answer.get("next"), (canned_close,
                                                                 close_answer)
    replay = _dump("enablePending", {"close": [close_answer]})
    assert replay["result"]["status"] == "partial", replay


def test_rl_enable(tmp_path):
    """rl::enable - red on the definitions test; green refuses with
    F-DEFINITION's line; green once the entry serves the flag on."""
    root, run, tree = FD.make_story_world(tmp_path, change="enable", world="red")
    env = FD.env_with(root, "vsdd-factory:implementer")
    code, res, err = FD.vsdd_json(root, "gate", "red", "--story", FD.STORY,
                                  "--run", run, "--wait", "120", env=env)
    assert res.get("passed") is True, (res, err)
    WORLD.fixed_world(root)
    definitions = ('import sys\nfrom pathlib import Path\n'
                   'sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))\n'
                   'import flagdefs\n\n\n'
                   'def test_definitions_serve_on():\n'
                   '    assert flagdefs.checkout_v2 is True\n')
    FD.commit_in(tree, {"tests/test_definitions.py": definitions},
                 "the definitions test: the entry serves the flag on")
    _reset_report(tree)
    code, res, err = FD.vsdd_json(root, "gate", "green", "--story", FD.STORY,
                                  "--run", run, "--wait", "120", env=env)
    assert code == 1, (code, res, err)
    assert ("F-DEFINITION: the entry of checkout_v2 at src/flagdefs.py:3 "
            "still serves the default, and the story turns the flag on"
            in _lines(res)), res
    FD.commit_in(tree, {"src/flagdefs.py":
                        '"""The definitions."""\n\ncheckout_v2 = True\n'},
                 "the entry serves the flag on")
    _reset_report(tree)
    code, res, err = FD.vsdd_json(root, "gate", "green", "--story", FD.STORY,
                                  "--run", run, "--wait", "120", env=env)
    assert code == 0, (code, res, err)
    assert res.get("passed") is True, res
    # D3's tie: the canned route answer is the tool's own JSON. The real
    # `feature route --run` in a feature world for the flag-enable story
    # answers the trivial route with the story need, the canned answer is
    # what the tool printed, and the real answer replayed as the scenario's
    # route ends the run done, as fs says.
    from .gate_plan_project import (delta_file as _delta_file,
                                    feature_run as _feature_run,
                                    project as _route_project)

    route_root = _route_project(tmp_path / "route")
    module_map = route_root / ".factory" / "specs" / "architecture" / "modules.toml"
    module_map.parent.mkdir(parents=True, exist_ok=True)
    module_map.write_text(
        "[[module]]\nname = \"app\"\npaths = [\"src/**\"]\n"
        "subsystem = \"SS-01\"\ncriticality = \"medium\"\npure = false\n",
        encoding="utf-8")
    route_run = _feature_run(route_root, "", run_session="rl-enable")
    delta = _delta_file(route_root, intent="enhancement",
                        contracts_changed=[], contracts_added=[])
    code, route_answer, err = FD.vsdd_json(route_root, "feature", "route",
                                           "--run", route_run,
                                           "--delta-file", str(delta))
    assert code == 0 and route_answer.get("passed") is True, (code, route_answer, err)
    assert route_answer.get("route") == "trivial", route_answer
    dumped = _dump("enable")
    canned_route = _step(dumped, "route")["result"]
    assert canned_route.get("route") == route_answer.get("route"), canned_route
    assert canned_route.get("readiness") == route_answer.get("readiness"), (canned_route, route_answer)
    replay = _dump("enable", {"routes": [route_answer]})
    assert replay["result"]["status"] == "done", replay
    assert "feature route --run" in _step(dumped, "route")["prompt"], dumped
    # The survey's units answer stays owed: the dumped prompt of the survey
    # step dictates its command, and in this route world the dictated
    # survey of the queued change request answers the queue's word
    # (measured 2026-12-07: exit 1, ok false, `queued: CR-001 starts when
    # cycle c-1 closes`), so no unit is measured here — a feature world
    # whose survey can answer a unit is a unit still to come, or the
    # close-out (WR-flags-duties-b-4).
    from vsdd.cli.dispatch import decode_text

    dictated = re.search(r"^vsdd survey feature (.+)$",
                         _step(dumped, "survey")["prompt"], re.MULTILINE)
    assert dictated, _step(dumped, "survey")["prompt"]
    args, tokens = [], dictated.group(1).split()
    i = 0
    while i < len(tokens):
        one = tokens[i]
        if one == "--request-uri" and i + 1 < len(tokens):
            args += [one, decode_text(tokens[i + 1])]
            i += 2
            continue
        if one == "--wait" and i + 1 < len(tokens):
            args += [one, "120"]
            i += 2
            continue
        if one != "--json":
            args.append(one)
        i += 1
    code, survey_answer, err = FD.vsdd_json(route_root, "survey", "feature",
                                            *args)
    assert code == 1, (code, survey_answer, err)
    assert survey_answer.get("ok") is False, survey_answer
    assert "queued: CR-001 starts when cycle c-1 closes" in str(
        survey_answer.get("error", "")), (survey_answer, err)


BASE_BILL = '''"""The old behaviour, as the base report holds it."""

import unittest

from tests import flag_setup  # the override variable, loaded once


class TestBill(unittest.TestCase):
    def test_bill(self):
        from checkout import expedited

        self.assertEqual(expedited([1, 2]), [1, 2])


if __name__ == "__main__":
    unittest.main()
'''

MOVED = BASE_BILL.replace(
    "def test_bill(self):", "def test_bill__flag_old_checkout_v2(self):")

#: The module the story changes, as the base holds it before the story's
#: first commit: the behaviour with no flag wire yet. Planted so the base
#: report holds ``test_bill`` passing and the baseline's tests part is
#: taken against the old behaviour the flag's stories change.
BASE_CHECKOUT = '''"""The story's source: the behaviour is not written yet."""


def expedited(items):
    return items
'''

#: A test of the moved world that fails its first on-run and passes its
#: second: the marker file it writes under the tree on the first run is
#: what the second run reads. Planted in the world's base, so the baseline
#: record's tests part takes it in passing there and its on-run failure is
#: the judge's rerun class (widen-flags-duties-b-r2-C1-1).
FLAKY_ONCE = '''"""Fails its first on-run and passes its second."""

import json
import os
import unittest
from pathlib import Path

MARKER = Path(__file__).resolve().parent.parent / "build" / "first_on_run.marker"


class TestFlakyOnce(unittest.TestCase):
    def test_flaky_once(self):
        raw = os.environ.get(%r, "")
        on = bool(json.loads(raw).get("checkout_v2")) if raw else False
        if not on:
            return
        if MARKER.exists():
            return
        MARKER.parent.mkdir(parents=True, exist_ok=True)
        MARKER.write_text("the first on-run's marker")
        self.fail("the first on-run fails")


if __name__ == "__main__":
    unittest.main()
''' % WORLD.OVERRIDE_ENV


def make_moved_world(tmp_path):
    """The story behind the flag whose base report holds the old-behaviour
    test ``tests/test_bill.py``: the test the on state breaks. The base
    test is planted with the sample product, so the base report holds it
    plain (s5's own-name clause judges against it). The flaky-once test is
    planted beside it, in the base the baseline record's tests part is
    taken at (widen-flags-duties-b-r2-C1-1)."""
    import pathlib

    outer = WORLD.product

    def product(root):
        outer(root)
        (pathlib.Path(root) / "tests" / "test_bill.py").write_text(
            BASE_BILL, encoding="utf-8")
        (pathlib.Path(root) / "src" / "checkout.py").write_text(
            BASE_CHECKOUT, encoding="utf-8")
        (pathlib.Path(root) / "tests" / "test_flaky_once.py").write_text(
            FLAKY_ONCE, encoding="utf-8")
        ignore = pathlib.Path(root) / ".gitignore"
        line = "build/first_on_run.marker\n"
        ignore.write_text(
            (ignore.read_text(encoding="utf-8") if ignore.exists() else "")
            + line, encoding="utf-8")

    WORLD.product = product
    try:
        root, run = WORLD.make_project(tmp_path)
    finally:
        WORLD.product = outer
    WORLD.red_world(root)
    WORLD.give_story_flag(root, FD.STORY, FD.KEY)
    return root, run, WORLD.worktree_of(root)


def test_rl_moved(tmp_path):
    """rl::moved - green refuses with F-ON naming the test of the base
    report; renamed ``__flag_old_<k>`` and re-frozen, green passes and
    ``metrics.flags.moved`` names it."""
    root, run, tree = make_moved_world(tmp_path)
    env = FD.env_with(root, "vsdd-factory:implementer")
    writer = FD.env_with(root, "vsdd-factory:test-writer")
    code, res, err = FD.vsdd_json(root, "gate", "red", "--story", FD.STORY,
                                  "--run", run, "--wait", "120", env=env)
    assert res.get("passed") is True, (res, err)
    WORLD.fixed_world(root)
    _reset_report(tree)
    code, res, err = FD.vsdd_json(root, "gate", "green", "--story", FD.STORY,
                                  "--run", run, "--wait", "120", env=env)
    assert code == 1, (code, res, err)
    fon = [one for one in _lines(res)
           if one.startswith("F-ON: ") and "test_bill" in one
           and "fails with checkout_v2 on" in one]
    assert fon, res
    real_items = _cell(res).get("review_items")
    # the remedy: the test the on state breaks travels under __flag_old_<k>
    FD.commit_in(tree, {"tests/test_bill.py": MOVED}, "the old test travels")
    _reset_report(tree)
    code, res, err = FD.vsdd_json(root, "gate", "red", "--story", FD.STORY,
                                  "--run", run, "--refreeze", "--wait", "120",
                                  env=writer)
    assert res.get("passed") is True, (res, err)
    moved = _cell(res).get("moved") or []
    assert "tests.test_bill.TestBill::test_bill" in moved, (moved, res)
    _reset_report(tree)
    code, res, err = FD.vsdd_json(root, "gate", "green", "--story", FD.STORY,
                                  "--run", run, "--wait", "120", env=env)
    assert code == 0, (code, res, err)
    assert res.get("passed") is True, res
    # D3's tie: the real F-ON refusal rides the unchanged test-defects
    # prompt of the canned moved scenario, as d31-fix-2-C1-2 wants.
    dumped = _dump("moved")
    assert dumped["result"]["status"] == "done", dumped
    assert "The implementer reports these frozen tests as wrong:" in _step(
        dumped, "test-defects")["prompt"], dumped
    # and the canned survey unit is the real survey's unit, measured in
    # this world (WR-flags-duties-b-4): its review items are the ones the
    # real green answer measured.
    assert real_items == ["flag-off:checkout_v2"], (real_items, res)
    _tie_story_unit(dumped, _survey_story(root))
    replay = _dump("moved", {"steps": {"implement": {
        "status": "blocked",
        "summary": "the frozen test test_bill asserts the old total",
        "gates": [], "head": "",
        "data": {"test_defects": [{
            "path": "gate green", "test": "test_bill",
            "reason": fon[0],
        }]},
    }}})
    assert json.dumps(fon[0])[1:-1] in _step(
        replay, "test-defects")["prompt"], replay
    assert replay["result"]["status"] == "done", replay


def test_rl_moved_fon_with_baseline(tmp_path):
    """rl::moved's F-ON half against a cycle baseline record, driven through
    ``bin/vsdd``: the record made the public way (``vsdd.gates.baseline``'s
    ``create``, the cycle naming it, its tests part taken at the base where
    ``test_bill`` passes), keeps an on-run failure that fails its second
    run (plan 3.4's moved row; WR-flags-duties-b-2 / F2-2, repaired by the
    landed judge's rerun through the gate's own override). The record takes
    part: a test of the same world that fails its first on-run and passes
    its second is held flaky by the judge and refused no more, so a change
    that stops the gate reading the record fails this twin
    (widen-flags-duties-b-r2-C1-1)."""
    from vsdd.gates import baseline as BL
    from vsdd.state import cycles as _cycles
    from vsdd.state.cycles import cycle_dir as _cycle_dir
    from vsdd.state.store import write_record as _write_record

    root, run, tree = make_moved_world(tmp_path)
    head = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                          capture_output=True, text=True).stdout.strip()
    BL.create(root, "ingest", head=head)
    record = _cycles.cycle_read(root, "c-1") or {}
    record["baseline"] = "ingest"
    _write_record(_cycle_dir(root, "c-1") / "cycle.json", record,
                  cap=None, schema="cycle-record")
    env = FD.env_with(root, "vsdd-factory:implementer")
    code, res, err = FD.vsdd_json(root, "gate", "red", "--story", FD.STORY,
                                  "--run", run, "--wait", "120", env=env)
    assert res.get("passed") is True, (res, err)
    WORLD.fixed_world(root)
    _reset_report(tree)
    code, res, err = FD.vsdd_json(root, "gate", "green", "--story", FD.STORY,
                                  "--run", run, "--wait", "120", env=env)
    assert code == 1, (code, res, err)
    fon = [one for one in _lines(res)
           if one.startswith("F-ON: ") and "test_bill" in one
           and "fails with checkout_v2 on" in one]
    assert fon, res
    # only the record can pass this: the judge's rerun ran the on-suite a
    # second time (through the gate's own override), the flaky test passed
    # it and is held no more, while the test the on state breaks stays
    # refused. Without the record every on-run failure stands, and the
    # flaky test is refused beside test_bill (the row
    # fd-b-baseline-record-absent); with the second on-run off, the rerun
    # identities stay new and it is refused as well (fd-b-fon-rerun-off).
    assert not any("test_flaky_once" in one for one in _lines(res)), res


def test_rl_withdraw(tmp_path):
    """rl::withdraw - refused while a moved test is not back; the remedy
    typed as the F-STATES line says: the test given its own name back, then
    a plain red, and the moved test's line goes."""
    root, run, tree = FD.make_story_world(tmp_path, change="withdraw", world="red")
    env = FD.env_with(root, "vsdd-factory:implementer")
    WORLD.fixed_world(root)
    moved = _flagged(WORLD).replace(
        "def test_bill_always(self):", "def test_bill_always__flag_old_checkout_v2(self):")
    FD.commit_in(tree, {"tests/test_moved_back.py": moved},
                 "a moved test is still moved")
    _reset_report(tree)
    code, res, err = FD.vsdd_json(root, "gate", "red", "--story", FD.STORY,
                                  "--run", run, "--wait", "120", env=env)
    assert code == 1, (code, res, err)
    lines = _lines(res)
    assert any("F-STATES: the moved test " in one and "has not come back" in one
               for one in lines), res
    assert "test_bill_always__flag_old_checkout_v2" in json.dumps(lines), lines
    # the remedy, typed as the F-STATES line says: the moved test given its
    # own name back, then a plain red
    FD.commit_in(tree, {"tests/test_moved_back.py": _flagged(WORLD)},
                 "the moved test is back under its own name")
    _reset_report(tree)
    code, res, err = FD.vsdd_json(root, "gate", "red", "--story", FD.STORY,
                                  "--run", run, "--wait", "120", env=env)
    # this leg pins this unit's line alone: the F-STATES moved line is gone.
    # Whether the red record itself is accepted is WR-flags-duties-b-1's
    # state, and its twin (test_rl_withdraw_red_passes) pins that.
    lines = _lines(res)
    assert not any(one.startswith("F-STATES") for one in lines), res
    assert not any("has not come back" in one for one in lines), res
    # the real green answer (this withdrawal refuses it, the read and the
    # entry still standing) measures the story's review items — measured
    # here as ['flag-removed:checkout_v2'] — and the canned survey unit
    # carries the same list (WR-flags-duties-b-4).
    code, green, err = FD.vsdd_json(root, "gate", "green", "--story", FD.STORY,
                                    "--run", run, "--wait", "120", env=env)
    assert code == 1, (code, green, err)
    real_items = _cell(green).get("review_items")
    assert real_items == ["flag-removed:checkout_v2"], (code, green, err)
    # D3's tie: the canned withdraw story is done only when its
    # flag-removed item is checked, as the real gates' words ask — and the
    # survey step's unit is the real survey's unit, measured in this world
    # (WR-flags-duties-b-4).
    dumped = _dump("withdraw")
    assert dumped["result"]["status"] == "done", dumped
    _tie_story_unit(dumped, _survey_story(root))


def test_rl_withdraw_red_passes(tmp_path):
    """The withdrawal's red passes with no red test of its own, the kept
    record carries ``withdraw``, and ``metrics.flags.withdraw`` is true
    (plan 3.4's measured column)."""
    root, run, tree = FD.make_story_world(tmp_path, change="withdraw",
                                          world="red")
    env = FD.env_with(root, "vsdd-factory:implementer")
    WORLD.fixed_world(root)
    code, res, err = FD.vsdd_json(root, "gate", "red", "--story", FD.STORY,
                                  "--run", run, "--wait", "120", env=env)
    assert code == 0, (code, res, err)
    assert res.get("passed") is True, res
    # where flags-story keeps the promise today: the record the evidence
    # store kept. metrics.flags.withdraw is the answer's half, stamped with
    # the evidence key once C1-3 routes the withdraw result through
    # flags.stamp
    from vsdd.state.gate_evidence import evidence_read

    record = evidence_read(root, FD.STORY, "red", str(res.get("sha", "")))
    assert record is not None and record.get("withdraw") is True, record
    assert _cell(res).get("withdraw") is True, res


def test_rl_withdraw_tokens(tmp_path):
    """rl::withdraw - a withdrawal's gates say ``withdraw``: green refuses
    a token left and a read the removal missed, each with its line."""
    root, run, tree = FD.make_story_world(tmp_path, change="withdraw", world="red")
    env = FD.env_with(root, "vsdd-factory:implementer")
    WORLD.fixed_world(root)
    FD.commit_in(tree, {"tests/test_token_left.py": _flagged(WORLD)},
                 "the state tokens are still in a test's names")
    _reset_report(tree)
    code, res, err = FD.vsdd_json(root, "gate", "green", "--story", FD.STORY,
                                  "--run", run, "--wait", "120", env=env)
    assert code == 1, (code, res, err)
    assert _cell(res).get("withdraw") is True, res
    lines = _lines(res)
    assert any("still sets checkout_v2" in one for one in lines), res
    assert any("still reads checkout_v2" in one for one in lines), res


def test_rl_withdraw_deletes_the_last_read(tmp_path):
    """A withdrawal whose diff deletes the last read answers green without
    the F-USED line (WB-flags-duties-b-2, repaired by
    WR-flags-duties-b-F2-3's exemption in the landed ``_used_clause``): the
    deletion is the withdrawal's duty, not a missing use."""
    root, run, tree = FD.make_story_world(tmp_path, change="withdraw",
                                          world="red")
    env = FD.env_with(root, "vsdd-factory:implementer")
    WORLD.fixed_world(root)
    # the withdrawal's whole duty: the read, the setting test and the
    # definitions entry deleted
    for path in ("src/checkout.py", "tests/test_checkout_flags.py",
                 "src/flagdefs.py"):
        subprocess.run(["git", "rm", "-q", path], cwd=tree, check=True,
                       capture_output=True)
    FD.commit_in(tree, {"defs/flags.toml": ""}, "the last read is deleted")
    _reset_report(tree)
    code, res, err = FD.vsdd_json(root, "gate", "green", "--story", FD.STORY,
                                  "--run", run, "--wait", "120", env=env)
    lines = _lines(res)
    assert not any(one.startswith("F-USED") for one in lines), (res, err)


def test_rl_removal_human(tmp_path):
    """rl::removalHuman - new-fix refuses with M4's exact line; the
    checkpoint opens ``merge.flag-<stem>``; the person approves; the next
    maintain run's new-fix serves the cleanup story, whose green refuses
    the read left and the entry until the remedy deletes them."""
    t, finding, run = FD.make_removal_world(tmp_path, removal="human")
    code, res, err = FD.vsdd_json(t.root, "story", "new-fix", "--maintain",
                                  "--run", run)
    assert code == 1, (code, res, err)
    m4 = (f"finding {finding['key']}: removing flag removeme waits for a "
          "person: vsdd decide merge.flag-removeme approve, then "
          "/vsdd-factory:maintain")
    assert res.get("error") == m4, (res, err)
    assert not (res.get("units") or []), res
    # the checkpoint opens the removal decision
    code, checkpoint_answer, err = FD.vsdd_json(t.root, "checkpoint",
                                                "maintain", "--run", run)
    assert code == 0, (code, checkpoint_answer, err)
    assert checkpoint_answer.get("status") == "needs_human", checkpoint_answer
    named = [d for d in (checkpoint_answer.get("decisions") or [])
             if str(d.get("id", "")).startswith("merge.flag-")]
    assert named, checkpoint_answer
    assert named[0]["kind"] == "merge", checkpoint_answer
    assert named[0]["summary"] == "remove flag removeme: is it on for everyone?", checkpoint_answer
    from vsdd.state.decisions import decisions_list

    rows = [(r.get("id"), r.get("status"))
            for _q, r in decisions_list(t.root, kind="merge")]
    assert ("merge.flag-removeme", "open") in rows, rows
    # the person's answer, typed at the terminal as the packet advises
    code, out, err = _person_vsdd(t.root, "decide", "merge.flag-removeme",
                                  "approve")
    assert code == 0, (code, out, err)
    rows = [(r.get("id"), r.get("status"))
            for _q, r in decisions_list(t.root, kind="merge")]
    assert ("merge.flag-removeme", "approved") in rows, rows
    # the next maintain run: the measured sweep deposits again, new-fix
    # serves the cleanup story at once
    from vsdd.state.cycles import STANDING
    from vsdd.state.locks import run_begin

    begun = run_begin(t.root, scope=FD.MAINTAIN_SCOPE, workflow="maintain",
                      subject="", session=FD.MAINTAIN_SESSION, cycle=STANDING)
    second = begun.get("run")
    second = str(second["id"]) if isinstance(second, dict) else str(second)
    FD.deposit_flags(t.root, second, finding)
    code, res, err = FD.vsdd_json(t.root, "story", "new-fix", "--maintain",
                                  "--run", second)
    assert code == 0, (code, res, err)
    units = res.get("units") or []
    assert len(units) == 1, res
    assert units[0]["kind"] == "fix", res
    # the landed cleanup writes the unit's fixes as the array the
    # story-unit schema wants (lifecycle.py's cleanup, row
    # fd-b-cleanup-fixes-array)
    assert units[0]["fixes"] == [finding["key"]], res
    assert units[0]["review_items"] == ["flag-removed:removeme"], res
    # the cleanup story's green refuses the read left and the entry
    story = units[0]["id"]
    tree = units[0]["worktree"]
    code, res, err = FD.vsdd_json(t.root, "gate", "green", "--story", story,
                                  "--run", second, "--wait", "120")
    assert code == 1, (code, res, err)
    assert any(one.startswith("F-DEFINITION: ") and "still reads removeme" in one
               for one in _lines(res)), res
    assert any(one.startswith("F-DEFINITION: ")
               and "the entry of removeme at defs/flags.toml:" in one
               and "is still there" in one for one in _lines(res)), res
    # the remedy, typed as the duties' removal row says: the read deleted,
    # the entry deleted
    import pathlib

    pathlib.Path(tree, "src/removeme.py").unlink()
    subprocess.run(["git", "rm", "-q", "src/removeme.py"], cwd=tree,
                   capture_output=True)
    FD.commit_in(tree, {"defs/flags.toml": FD.REMOVAL_DEFS_GONE},
                 "the entry is gone")
    _reset_report(tree)
    code, res, err = FD.vsdd_json(t.root, "gate", "green", "--story", story,
                                  "--run", second, "--wait", "120")
    assert code == 1, (code, res, err)
    assert not any("still reads removeme" in one for one in _lines(res)), res
    assert not any("the entry of removeme" in one for one in _lines(res)), res
    # the exact remainder (WR-flags-duties-b-C1-1) plus the gate's own
    # second line: the world's earlier cycle was released, so the
    # maintenance cycle names that release, and the green has a static
    # failure, so the comparison is not built (fix-feature-baseline-C2-1)
    assert _lines(res) == ["no red record",
                           "the cycle has a baseline, and the comparison is "
                           "not built: every failure counts"], res
    # D3's tie, measured in the world whose flag is the scenario's own
    # (WR-flags-duties-b-4): the scenario's checkout_v2, no respelling. The
    # canned new-fix error is the real refusal's error word for word, and
    # the canned close is the real checkpoint's answer, the decision
    # compared whole (its id keeps the key's underscore — lifecycle's
    # unit_of).
    t2, _finding2, run2 = FD.make_removal_world(tmp_path / "cv2",
                                                removal="human",
                                                key="checkout_v2")
    code, refusal2, err = FD.vsdd_json(t2.root, "story", "new-fix",
                                       "--maintain", "--run", run2)
    assert code == 1 and refusal2.get("ok") is False, (code, refusal2, err)
    code, close2, err = FD.vsdd_json(t2.root, "checkpoint", "maintain",
                                     "--run", run2)
    assert code == 0 and close2.get("status") == "needs_human", (code, close2, err)
    dumped = _dump("removalHuman")
    assert dumped["result"]["status"] == "needs_human", dumped
    canned = _step(dumped, "new-fix")
    assert "story new-fix --maintain --run" in canned["prompt"], canned
    assert str(canned["result"].get("error", "")) == refusal2.get("error"), \
        (canned, refusal2)
    assert canned["result"].get("ok") == refusal2.get("ok"), (canned, refusal2)
    canned_close = _step(dumped, "close")["result"]
    canned_decision = [d for d in (canned_close.get("decisions") or [])
                       if str(d.get("id", "")).startswith("merge.flag-")]
    real_decision = [d for d in (close2.get("decisions") or [])
                     if str(d.get("id", "")).startswith("merge.flag-")]
    assert canned_decision and real_decision, (canned_close, close2)
    assert canned_decision[0] == real_decision[0], (canned_close, close2)
    assert canned_close.get("status") == close2.get("status"), (canned_close,
                                                                close2)
    # the real answers fed back end the run as fs says: the refusal is the
    # summary, the close's decision rides in the result.
    replay = _dump("removalHuman", {"fixes": [refusal2], "close": [close2]})
    assert replay["result"]["status"] == dumped["result"]["status"], replay
    assert replay["result"]["summary"] == refusal2["error"], replay
    decided = [d for d in (replay["result"].get("decisions") or [])
               if str(d.get("id", "")).startswith("merge.flag-")]
    assert decided and decided[0]["kind"] == "merge", replay["result"]
    assert decided[0]["summary"] == close2["decisions"][0]["summary"], \
        replay["result"]


def test_rl_removal_auto(tmp_path):
    """rl::removalAuto - ``removal = "auto"``: the new-fix writes the
    cleanup story at once."""
    t, finding, run = FD.make_removal_world(tmp_path, removal="auto")
    code, res, err = FD.vsdd_json(t.root, "story", "new-fix", "--maintain",
                                  "--run", run)
    assert code == 0, (code, res, err)
    units = res.get("units") or []
    assert len(units) == 1, res
    assert units[0]["kind"] == "fix", res
    # the landed cleanup writes the unit's fixes as the array the
    # story-unit schema wants (lifecycle.py's cleanup, row
    # fd-b-cleanup-fixes-array)
    assert units[0]["fixes"] == [finding["key"]], res
    assert units[0]["review_items"] == ["flag-removed:removeme"], res
    # The world whose flag is the scenario's own waits on the bare-key
    # refusal of lifecycle's cleanup (co-final-product-168-C1-3); its unit
    # tie is the expected-failure twin
    # test_rl_removal_auto_checkout_v2_verbatim. Until the key is quoted,
    # the tie below measures the removeme world and spells the flag key
    # only — no decision stem enters a cleanup unit.
    # D3's tie: the canned half stands for the answer the real tool prints.
    # The canned unit is the real cleanup unit with the flag's key spelled
    # for the scenario's: its kind, review items, fixes array and
    # criticality, compared key for key (WR-flags-duties-b-4). Fed back
    # verbatim, the answer is what the maintain run delivered.
    dumped = _dump("removalAuto")
    assert dumped["result"]["status"] == "done", dumped
    canned = _step(dumped, "new-fix")["result"]
    assert len(canned.get("units") or []) == len(units), (canned, units)
    canned_unit = (canned.get("units") or [{}])[0]
    assert canned_unit.get("kind") == units[0].get("kind"), (canned_unit, units)
    assert canned_unit.get("criticality") == units[0].get("criticality"), (canned_unit, units)
    assert canned_unit.get("review_items") == [
        _spell_key(one) for one in (units[0].get("review_items") or [])
    ], (canned_unit, units)
    assert canned_unit.get("fixes") == [
        _spell_key(str(one)) for one in (units[0].get("fixes") or [])
    ], (canned_unit, units)
    replay = _dump("removalAuto", {"fixes": [res]})
    assert replay["error"] is None, replay


@pytest.mark.xfail(strict=True,
                   reason="co-final-product-168-C1-3: lifecycle._cleanup_text"
                          " writes the cleanup story's key bare, so the"
                          " checkout_v2 auto world refuses; when the key is"
                          " quoted this twin passes and is made a plain test"
                          " (and _spell_key is deleted with it)")
def test_rl_removal_auto_checkout_v2_verbatim(tmp_path):
    """The removalAuto unit tie in the world whose flag is the scenario's
    own, verbatim: ``new-fix --maintain`` answers ``ok`` true with one unit
    whose kind, criticality, review items and fixes array equal the canned
    removalAuto unit, no spelling of the key (WR-flags-duties-b-4 part 5's
    remainder; co-final-product-168-C1-2). Expected-failure until
    lifecycle._cleanup_text quotes the key (co-final-product-168-C1-3),
    which the checkout_v2 auto world waits for (measured 2026-12-07)."""
    t, _finding, run = FD.make_removal_world(tmp_path, removal="auto",
                                             key="checkout_v2")
    code, res, err = FD.vsdd_json(t.root, "story", "new-fix", "--maintain",
                                  "--run", run)
    assert code == 0 and res.get("ok") is True, (code, res, err)
    units = res.get("units") or []
    assert len(units) == 1, res
    dumped = _dump("removalAuto")
    canned_unit = (_step(dumped, "new-fix")["result"].get("units") or [{}])[0]
    assert units[0]["kind"] == canned_unit.get("kind"), (units, canned_unit)
    assert units[0]["criticality"] == canned_unit.get("criticality"), \
        (units, canned_unit)
    assert units[0]["review_items"] == canned_unit.get("review_items"), \
        (units, canned_unit)
    assert units[0]["fixes"] == canned_unit.get("fixes"), (units, canned_unit)


def test_rl_removal_auto_replay_schema(tmp_path):
    """The real new-fix answer, fed back as the overlay, delivers one
    child, done, as fs asserts. WR-flags-duties-b-C1-2 was: the real
    new-fix answer carried a unit's ``fixes`` as one string, set by
    flags-lifecycle's cleanup, where the story-unit schema wants the
    array; the landed cleanup sets the array (lifecycle.py, the cleanup
    row), so the replay delivers."""
    t, finding, run = FD.make_removal_world(tmp_path, removal="auto")
    code, res, err = FD.vsdd_json(t.root, "story", "new-fix", "--maintain",
                                  "--run", run)
    assert code == 0, (code, res, err)
    replay = _dump("removalAuto", {"fixes": [res]})
    assert replay["error"] is None, replay
    assert replay["result"]["status"] == "done", replay
    assert "1 fix stories delivered" in str(replay["result"]["summary"]), replay


#: The regression test the duties' removal row asks the test-writer for:
#: "the regression test that shows the behaviour that stays with no flag
#: set" (rewrite/spec/tables/flag-duties.toml). While the read stands the
#: behaviour is not there yet, so the test is red at the red gate; the
#: remedy's deletion of the read is what makes it pass.
REGRESSION_TEST = '''"""The behaviour that stays with no flag set."""

import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src"


class TestNoFlagBehaviour(unittest.TestCase):
    def test_no_read_of_the_removed_flag(self):
        reads = [one.name for one in sorted(SRC.glob("*.py"))
                 if "removeme" in one.read_text(encoding="utf-8")]
        self.assertEqual(reads, [])


if __name__ == "__main__":
    unittest.main()
'''


def test_rl_removal_cleanup_green_passes(tmp_path):
    """The cleanup story's red and green pass when the world is written as
    the story's steps would leave it — the regression test first, red while
    the read stands; then the read and the entry deleted — and
    ``metrics.flags`` carries the flag-removed item (plan 3.4's removal
    row's last cell; WR-flags-duties-b-F1-1 was the red's s1 states demand,
    repaired by the landed scoping of s1 to the stories behind a flag)."""
    t, finding, run = FD.make_removal_world(tmp_path, removal="auto")
    code, res, err = FD.vsdd_json(t.root, "story", "new-fix", "--maintain",
                                  "--run", run)
    assert code == 0, (code, res, err)
    units = res.get("units") or []
    assert units, res
    story = units[0]["id"]
    tree = units[0]["worktree"]
    # the regression test first, red while the read stands
    FD.commit_in(tree, {"tests/test_removeme_gone.py": REGRESSION_TEST},
                 "the regression test of the behaviour that stays")
    _reset_report(tree)
    code, res, err = FD.vsdd_json(t.root, "gate", "red", "--story", story,
                                  "--run", run, "--wait", "120")
    assert code == 0, (code, res, err)
    # the remedy, typed as the duties' removal row says: the read deleted,
    # the entry deleted
    pathlib.Path(tree, "src/removeme.py").unlink()
    subprocess.run(["git", "rm", "-q", "src/removeme.py"], cwd=tree,
                   capture_output=True)
    FD.commit_in(tree, {"defs/flags.toml": FD.REMOVAL_DEFS_GONE},
                 "the entry is gone")
    _reset_report(tree)
    code, res, err = FD.vsdd_json(t.root, "gate", "green", "--story", story,
                                  "--run", run, "--wait", "120")
    assert code == 0, (code, res, err)
    assert "flag-removed:removeme" in json.dumps(_cell(res)), res


def test_rl_checkpoint_without_cycle(tmp_path):
    """A maintain run between cycles, begun in the standing cycle the real
    survey picks: the checkpoint with a due flag answers needs_human with
    the removal decision (WR-flags-duties-b-8's premise — the empty cycle
    — was the test world's; F3-1 is withdrawn at triage)."""
    t, _finding, run = FD.make_removal_world(tmp_path, removal="human")
    code, res, err = FD.vsdd_json(t.root, "checkpoint", "maintain", "--run", run)
    assert code == 0, (code, res, err)
    assert res.get("status") == "needs_human", res
    named = [d for d in (res.get("decisions") or [])
             if str(d.get("id", "")).startswith("merge.flag-")]
    assert named, res
    assert named[0]["kind"] == "merge", res
    assert named[0]["summary"] == "remove flag removeme: is it on for everyone?", res


def _person_vsdd(root, *args):
    """One ``bin/vsdd`` call as the person runs it: a terminal on standard
    input, no caller marker, so ``decide`` is honoured."""
    master, slave = pty.openpty()
    try:
        done = subprocess.run(
            [str(FD.BIN), "-C", str(root), *args, "--json"],
            stdin=slave, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, timeout=180,
            env={"HOME": str(root.parent), "PYTHONDONTWRITEBYTECODE": "1",
                 "PATH": os.environ["PATH"]},
        )
    finally:
        os.close(master)
        os.close(slave)
    return done.returncode, done.stdout, done.stderr


def test_rl_approval_confirms_the_flag_system(tmp_path):
    """rl::approval - F-APPROVE in ``vsdd decide`` (flags-approve's H1, the
    row this part's plan reserved `approval` for): the spec approval of the
    world whose toolchain proposes the flag system is refused without the
    value, M1's line typed as the remedy, and settles with
    ``flags=named``; the close of the run is the canned answer, key for
    key (the tie the module declares), and the next survey's fill turns
    ``[flags.approved].enabled`` on."""
    import json
    import tomllib

    from . import flags_plan_project as PLAN
    from .gate_plan_project import approve_spec
    from .state_fixtures import integration_branch, spec_file
    from vsdd.state import digests
    from vsdd.state import steps as steps_store
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.locks import run_begin

    root = PLAN.project(tmp_path)
    # the brief approved, and the world's spec approval refreshed over the
    # set as it then stands: the close reads no stale approval
    spec_file(root, ".factory/specs/product/brief.md", "# the brief\n")
    brief_files = [".factory/specs/product/brief.md"]
    decision_open(root, cycle="c-1", kind="brief", packet="# Brief\n",
                  digest=digests.digest(brief_files, root=root),
                  files=brief_files)
    settle_decision(root, "brief@c-1", "approve", {}, "", "sess-rl-approval")
    approve_spec(root, "c-1")
    # the flag proposal's spec decision, open, its accepted list holding
    # the proposal's decision record
    digest, files = digests.spec_digest(root)
    decision_open(root, cycle="c-1", kind="spec", packet="# Spec\n",
                  digest=digest, files=files, accepted=[PLAN.ADR])
    # the run the close closes: live, its stages standing as the shipped
    # workflow's steps stand them — the gate's evidence and one review pass
    # over the whole set
    begun = run_begin(root, scope="spec", workflow="spec", subject="",
                      session="sess-rl-approval", cycle="c-1")
    run = (begun.get("run") or {})["id"]
    code, gate, err = FD.vsdd_json(root, "gate", "spec")
    assert code == 0 and gate.get("passed") is True, (gate, err)
    head = integration_branch(root)
    items = sorted(
        str(one.relative_to(root))
        for one in (root / ".factory" / "specs").rglob("*") if one.is_file())
    coverage = [{"item": one, "state": "checked", "note": "shown"}
                for one in items]

    def _stage(name, method, agent, data, gates):
        steps_store.store_step(root, {
            "step": {"run": run, "name": name, "workflow": "spec",
                     "subject": "", "attempt": 1, "method": method,
                     "loop": 1, "pass": 1},
            "status": "done", "summary": "", "head": head,
            "artifacts": [], "gates": gates, "data": data,
        }, agent, head, origin={"state": "shipped"})

    _stage("checks", "checks", "clerk", {}, [gate])
    _stage("review-product-l1-p1", "review-specs", "vsdd-factory:adversary",
           {"reviewed_sha": gate.get("sha") or head, "findings": [],
            "claim_checks": [], "coverage": coverage}, [])

    # the close: the checkpoint's answer is the canned one, key for key
    dumped = _dump("approval")
    canned_close = _step(dumped, "close")["result"]
    assert "checkpoint spec --run" in _step(dumped, "close")["prompt"], dumped
    code, close, err = FD.vsdd_json(root, "checkpoint", "spec", "--run", run)
    assert code == 0, (close, err)
    assert close == canned_close, (close, canned_close)

    # the refusal without the value: exit 1, M1's line the message, the
    # record open and nothing settled
    code, out, err = _person_vsdd(root, "decide", "spec", "approve")
    res = json.loads(out)
    assert code == 1 and res["error"] == "flags_needed", (code, res, err)
    assert res["message"] == ("spec confirms the flag system of ADR-010: "
                              "`spec approve flags=named`"), res
    assert res["decision"] is None, res
    # the remedy typed: the approval settles
    code, out, err = _person_vsdd(root, "decide", "spec", "approve",
                                  "flags=named")
    res = json.loads(out)
    assert code == 0 and res["decision"]["status"] == "approved", (code, res,
                                                                  err)
    assert res["decision"]["values"] == {"flags": "named"}, res

    # the next survey: the F-FILL row runs at its settle, and the flags
    # state reads on
    code, survey, err = FD.vsdd_json(root, "survey", "spec")
    assert code == 0, (survey, err)
    data = tomllib.loads(
        (root / ".factory" / "factory.toml").read_text(encoding="utf-8"))
    approved = (data.get("flags") or {}).get("approved") or {}
    assert approved.get("enabled") is True, data
