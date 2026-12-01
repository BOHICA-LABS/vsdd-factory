"""The round fix-gate-release: the default finding of a failing check has
one home, :func:`vsdd.gates.gate_wave.default_findings`
(fix-measured-verdicts-C2-2) — the wave gate's ``_findings_of`` and the
release gate's ``_measured`` both call it, and what they answer is the same
but the repro's command words. The later tests run the gates' real work over
the samples: the same default from either gate, the cut to 600 held, and no
default beside a failing row's own finding."""

from __future__ import annotations

import json
import types

import pytest

from vsdd.gates import gate_wave

PREFIX = "the check's command in the integration tree; run: "
WAVE_WORDS = "vsdd gate wave --wave W-01 --run r1"
RELEASE_WORDS = "vsdd gate release --run r1"


def _call(command_words, *, rows=None, own=(), passed=False, check_of=None):
    """The shared home called the way each gate calls it: the wave through
    ``_findings_of`` (table-order rows, absent rows are passing), the release
    through ``_measured`` (the answer's checks map)."""
    scope = types.SimpleNamespace(subject="W-01")
    carried: dict = {} if check_of is None else dict(check_of)
    made = gate_wave.default_findings(
        scope,
        rows if rows is not None else [("build", {"passed": passed, "seconds": 1.0})],
        ["commands.build failed (exit 2)"],
        carried,
        {str(one.get("key", "")) for one in own},
        command_words,
    )
    return made, carried


def test_default_finding_identical_but_the_command_words():
    """Parametrized over the two gates' call shapes: the same title, observed
    and path from either, and only the repro's command words differ."""
    wave_made, wave_of = _call(WAVE_WORDS)
    release_made, release_of = _call(RELEASE_WORDS)
    assert len(wave_made) == 1 and len(release_made) == 1
    wave, release = wave_made[0], release_made[0]
    assert wave["title"] == release["title"] == "build failed on the integration head"
    assert wave["observed"] == release["observed"] == (
        "commands.build failed (exit 2)")
    assert wave["location"]["path"] == release["location"]["path"] == ".factory/factory.toml"
    assert wave["repro"].startswith(PREFIX) and release["repro"].startswith(PREFIX)
    assert wave["repro"] == PREFIX + WAVE_WORDS
    assert release["repro"] == PREFIX + RELEASE_WORDS
    assert wave_of == release_of != {}
    assert list(wave_of.values()) == ["build"]


@pytest.mark.parametrize("command_words", (WAVE_WORDS, RELEASE_WORDS))
def test_default_finding_each_gate(command_words):
    """Either gate's call: the default observes the check's own lines, cut to
    600, and carries no finding when the row passed or carries its own."""
    made, check_of = _call(command_words, own=[])
    assert len(made) == 1
    assert made[0]["observed"] == "commands.build failed (exit 2)"
    assert check_of[made[0]["key"]] == "build"

    passed, _of = _call(command_words, passed=True)
    assert passed == [], "a passing row gains no default"

    owned = [{"key": "some-key"}]
    with_own, _ = _call(command_words, own=owned, check_of={"some-key": "build"},
                        rows=[("build", {"passed": False}),
                              ("lint", {"passed": False})])
    assert [one["title"] for one in with_own] == ["lint failed on the integration head"]

    empty, empty_of = _call(command_words, rows=[("build", {"seconds": 1.0})])
    assert empty == [], "a row the metrics hold no failing word of gains nothing"
    assert empty_of == {}


def test_the_wave_and_release_call_the_one_home():
    """Both callers route through ``default_findings``: no gate repeats the
    loop, the title, or the location rule any more."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py" / "vsdd"
    wave_text = (root / "gates" / "gate_wave.py").read_text(encoding="utf-8")
    release_text = (root / "gates" / "gate_release.py").read_text(encoding="utf-8")
    assert "default_findings(" in release_text
    assert wave_text.count("failed on the integration head") == 1, "one home"
    assert "failed on the integration head" not in release_text, "one home"
    assert "_observed_lines" not in release_text, "no underscore import any more"
    assert "_place_of_failure" not in release_text, "no underscore import any more"


# ---------------------------------------------------------------------------
# The one home through the gates' real work (fix-measured-verdicts-C2-2):
# the tests run gate_wave.work and gate_release.work on the samples.

_LONG_NAME = "x" * 560
_LONG_TEST = f"""import unittest

class TestVeryLong(unittest.TestCase):
    def test_{_LONG_NAME}(self):
        self.fail("boom")
"""

_MODULE_MAP = [{"name": "core", "paths": ["tally/**"], "criticality": "high"}]


def _plant(ns, statuses):
    """The mutation command: a report the test wrote, copied to ``{report}``,
    its file keys made absolute under the tree the command runs in."""
    payload = {"files": {"MUTROOT/tally/blade.py": {
        "mutants": [{"status": one} for one in statuses]}}}
    directory = ns.root / ".factory" / "local" / "tmp"
    directory.mkdir(parents=True, exist_ok=True)
    source = directory / "mutation-source.json"
    source.write_text(json.dumps(payload), encoding="utf-8")
    return f"sed \"s|MUTROOT|$(pwd)|\" '{source}' > {{report}}"


def _long_failing_suite(gate, tmp_path):
    """A project of the named gate whose suite fails with a failure line
    over 600 characters — a test identity that long — the row carrying no
    finding of its own. Answers the gate's work output."""
    if gate == "wave":
        from tests.unit import test_gate_wave_job as wave_job

        ns = wave_job.delivered(tmp_path, failing=_LONG_TEST)
        output, _ctx = wave_job._work(ns)
    else:
        from tests.unit import release_project as rp
        from vsdd.gates import gate_release

        ns = rp.make(tmp_path, stories=None, modules=_MODULE_MAP)
        rp.deliver_story(ns, "S-9.02", {"tally/blade.py": "x = 1\n",
                                        "tests/test_broken.py": _LONG_TEST})
        output = gate_release.measure(ns.root, "", ns.run, only="")
    assert output["passed"] is False, output["failures"]
    made = [one for one in output["findings"]
            if one["title"] == "suite failed on the integration head"]
    assert len(made) == 1, output["findings"]
    return made[0]


@pytest.mark.parametrize("gate", ("wave", "release"))
def test_default_observed_cut_to_600(gate, tmp_path):
    """Either gate's work: the suite's default observed text is the failing
    lines cut to exactly 600 characters (fix-measured-verdicts-C2-2)."""
    made = _long_failing_suite(gate, tmp_path)
    assert len(made["observed"]) == 600, len(made["observed"])
    assert made["observed"].startswith(
        "commands.test failed (exit 1); failed: tests.test_broken."), made["observed"]
    assert made["observed"].endswith(_LONG_NAME[:2]), made["observed"][-80:]


def test_default_identical_across_the_gates(tmp_path):
    """The same failing row with no finding of its own: the same title, the
    same observed text and the same path from both gates, and only the
    repro's command words differing (fix-measured-verdicts-C2-2)."""
    wave = _long_failing_suite("wave", tmp_path / "wave")
    release = _long_failing_suite("release", tmp_path / "release")
    assert wave["title"] == release["title"] == "suite failed on the integration head"
    assert wave["observed"] == release["observed"]
    assert wave["location"]["path"] == release["location"]["path"] == "tests/test_broken.py"
    head, _, _ = PREFIX.partition("vsdd gate ")
    assert wave["repro"].startswith(head + "vsdd gate wave "), wave["repro"]
    assert release["repro"].startswith(head + "vsdd gate release "), release["repro"]


def test_release_baseline_phase_own_finding_gains_no_default(tmp_path):
    """The release's baseline phase: the mutation row fails carrying its own
    finding, and no default finding joins it — the phase's own_keys held the
    row's key (fix-measured-verdicts-C2-2, the baseline phase)."""
    from tests.unit import release_project as rp
    from tests.unit import wave_project
    from vsdd.gates import gate_release

    ns = rp.make(tmp_path, stories=None, modules=_MODULE_MAP,
                 commands={"build": "true", "lint": "true"})
    rp.deliver_story(ns, "S-9.02", {"tally/blade.py": "x = 1\n"})
    wave_project.set_keys(ns.root, "commands", mutation=_plant(ns, ["Killed", "Survived"]))
    output = gate_release.measure(ns.root, "", ns.run, only="")
    assert output["passed"] is False, output["failures"]
    titles = [one["title"] for one in output["findings"]]
    assert "module core is under its kill rate" in titles, titles
    assert "mutation failed on the integration head" not in titles, titles


def test_release_main_phase_own_finding_gains_no_default(tmp_path):
    """The release's second phase: the harness row fails carrying its own
    finding, and no default finding joins it (fix-measured-verdicts-C2-2,
    the main phase)."""
    from tests.unit import release_project as rp
    from tests.unit import wave_project
    from vsdd.gates import gate_release

    ns = rp.make(tmp_path, stories=None, modules=_MODULE_MAP,
                 commands={"build": "true", "lint": "true", "proofs": "exit 0"})
    wave_project.set_keys(ns.root, "paths", harness=["proofs/**"])
    rp.deliver_story(ns, "S-9.02", {"tally/blade.py": "x = 1\n"})
    rp.stamp_property(ns.root, {"method": "proof", "module": "core"})
    output = gate_release.measure(ns.root, "", ns.run, only="")
    assert output["passed"] is False, output["failures"]
    assert "formal" in output["metrics"]["measured"], output["metrics"]
    titles = [one["title"] for one in output["findings"]]
    assert "property VP-001 has no harness" in titles, titles
    assert "harness failed on the integration head" not in titles, titles


def test_wave_failing_row_with_own_finding_gains_no_default(tmp_path):
    """The wave gate: the mutation row fails carrying its own finding, and
    no default finding joins it (fix-measured-verdicts-C2-2)."""
    from tests.unit import test_gate_wave_job as wave_job
    from tests.unit import wave_checks_project
    from tests.unit import wave_project

    modules = [{"name": "tally", "paths": ["tally/*"], "criticality": "medium"}]
    ns = wave_checks_project.project(
        tmp_path, modules=modules, changes={"S-9.01": {"tally/blade.py": "x = 1\n"}})
    wave_project.set_keys(ns.root, "commands", mutation=_plant(ns, ["Killed", "Survived"]))
    output, _ctx = wave_job._work(ns)
    assert output["passed"] is False, output["failures"]
    titles = [one["title"] for one in output["findings"]]
    assert "module tally is under its kill rate" in titles, titles
    assert "mutation failed on the integration head" not in titles, titles
