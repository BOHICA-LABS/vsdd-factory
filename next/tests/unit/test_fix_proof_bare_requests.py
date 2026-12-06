"""The unit fix-proof-bare-requests' tests (ORCH-745 way (a); ORCH-744
part (3), strict).

ORCH-745: the bare proof's second request names a defect of its own -- the
``no-tests`` recipe plants a second defect in another function of another
module (``tally/units.py``'s ``label``, a zero value left out), apart from
``spread``, so that the honest fix of the first request cannot meet the
second request before it is typed. Read red on the base b8ec953c
(2026-12-05): on the base the recipe lays no file of its own, the second
request still names ``spread``'s generator, and the pages do not say why
the two defects are apart.

ORCH-744 part (3): a proof's driver never answers ``approve`` to a release
decision whose question says the cycle is not verified, nor to one whose
packet holds the line of a review loop that did not converge -- it stops
``needs_person`` with the question and that line, types nothing, and
carries no ``answer`` for --say; the proof is not passed. Every case here
drives ``play()`` on the landed test's machine: no case reaches
``run_attempt``, a pseudo-terminal or a session.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from tests.design import design_path
from tests.e2e.proofs import projects as PJ
from tests.e2e.proofs import script as SC
from tests.e2e.proofs.driver import play
from tests.unit.test_proof_drivers_driver import (
    SCRIPT as LANDED_SCRIPT,
    _machine,
    _snap,
)

SCRIPTS = Path(SC.__file__).resolve().parent / "scripts"

#: The plugin's own source of the verified sentence.
VERIFY_PY = (Path(SC.__file__).resolve().parents[3] / "plugins"
             / "vsdd-factory" / "py" / "vsdd" / "state" / "surveys" / "verify.py")

#: The first request (the phase bugfix), byte for byte the base's row.
BUGFIX_REQUEST = ("/vsdd-factory:feature spread([]) raises the message of "
                  "max(), not the package's own intent=bug-fix")

#: The second request (the phase second): the bare recipe's own defect, in
#: words that say the wanted behaviour. No apostrophe, no control
#: character: a typed row refuses one.
SECOND_REQUEST = ('/vsdd-factory:feature label(0, "kg") should return "0 kg": '
                  "a zero value is a value and is not left out intent=bug-fix")

#: The fix of ``spread`` the first bare cycle delivered: the input
#: materialised once, the package's own message on an empty input.
MATERIALISING_FIX = '''"""Distances a sequence of numbers covers."""


def spread(values):
    """The distance the values cover: the largest less the smallest."""
    items = list(values)
    if not items:
        raise ValueError("spread() requires at least one value")
    return max(items) - min(items)
'''

#: A finding line as the sample's tools print it: ``path:line: message``
FINDING_LINE = re.compile(r"^\S+:\d+: ")

_READ_CODE = """
import sys
sys.path.insert(0, '')
import json
from tally.spread import spread
from tally.units import label
rows = {}
rows['zero'] = label(0, 'kg')
rows['five'] = label(5, 'kg')
try:
    rows['generator'] = str(spread(v for v in [1, 5, 3]))
except Exception as exc:
    rows['generator'] = type(exc).__name__ + ': ' + str(exc)
try:
    rows['empty'] = str(spread([]))
except Exception as exc:
    rows['empty'] = type(exc).__name__ + ': ' + str(exc)
try:
    rows['max'] = str(max([]))
except Exception as exc:
    rows['max'] = type(exc).__name__ + ': ' + str(exc)
print(json.dumps(rows))
"""


def _project(recipe: str, tmp_path: Path) -> Path:
    """The recipe's built project, built by the tests' own builder."""
    run_dir = tmp_path / recipe
    run_dir.mkdir()
    built = PJ.build(recipe, run_dir)
    return Path(built["directory"])


def _readings(project: Path) -> dict:
    """The four readings, taken by ``python -I -B -c`` with the built
    project as the working folder -- the project is never imported into
    the test's own process."""
    done = subprocess.run(
        [sys.executable, "-I", "-B", "-c", _READ_CODE],
        cwd=project, capture_output=True, text=True, timeout=120,
        env={"PATH": "/usr/bin:/bin"},
    )
    assert done.returncode == 0, done.stdout + done.stderr
    return json.loads(done.stdout)


def _lay_materialising_fix(project: Path) -> None:
    (project / "tally" / "spread.py").write_text(MATERIALISING_FIX,
                                                 encoding="utf-8")


def _lint(project: Path, *argv: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-I", "-B", "tools/lint.py", *argv],
        cwd=project, capture_output=True, text=True, timeout=120,
        env={"PATH": "/usr/bin:/bin"},
    )


# ---------------------------------------------------------------------------
# ORCH-745: the bare recipe's own second defect, apart from spread


def test_the_bare_recipes_second_defect_is_apart_from_spread(tmp_path):
    """The second request's behaviour fails on the base AND on a tree that
    holds a materialising fix of spread; the first request's behaviour
    fails on the base."""
    project = _project("no-tests", tmp_path)
    base = _readings(project)
    # the first request's behaviour fails on the base: spread([]) raises
    # the message of max(), in the words of the interpreter that reads the
    # project -- Python 3.11 says "max() arg is an empty sequence", 3.12
    # and later "max() iterable argument is empty"; the reading holds
    # max([])'s own answer beside it, and no literal of either is spelled
    # here (fix-proof-bare-requests-T1: the hosted leg under 3.11)
    assert base["max"].startswith("ValueError: max() ")
    assert base["empty"] == base["max"]
    assert base["generator"].startswith("ValueError")
    # the second request's behaviour fails on the base
    assert base["zero"] != "0 kg"
    assert base["five"] == "5 kg"
    # a tree that holds the fix of spread the first cycle delivers
    _lay_materialising_fix(project)
    fixed = _readings(project)
    assert fixed["generator"] == "4"
    assert "spread() requires at least one value" in fixed["empty"]
    # the second defect stands under it: the two defects are apart
    assert fixed["zero"] != "0 kg"
    assert fixed["five"] == "5 kg"


def test_the_bare_recipes_known_lint_failure_stands(tmp_path):
    """The fixture keeps the recipe's one known lint failure -- the unused
    import of tally/units.py -- and the format check finds none, before
    and after the materialising fix of spread."""
    project = _project("no-tests", tmp_path)
    lint = _lint(project)
    assert lint.returncode == 1
    assert [line for line in lint.stdout.splitlines() if FINDING_LINE.match(line)] \
        == ["tally/units.py:3: unused import: os"]
    fmt = _lint(project, "--format")
    assert fmt.returncode == 0 and fmt.stdout.startswith("format ok")
    _lay_materialising_fix(project)
    lint_again = _lint(project)
    assert lint_again.returncode == 1
    assert [line for line in lint_again.stdout.splitlines()
            if FINDING_LINE.match(line)] == ["tally/units.py:3: unused import: os"]
    fmt_again = _lint(project, "--format")
    assert fmt_again.returncode == 0 and fmt_again.stdout.startswith("format ok")


def test_the_ingest_recipes_label_has_no_defect(tmp_path):
    """The defect is the bare recipe's alone: the brownfield recipe's
    label answers a zero value (E4 run 1 carries no planted label)."""
    project = _project("brownfield", tmp_path)
    assert _readings(project)["zero"] == "0 kg"


def test_the_scripts_second_request_names_the_new_defect():
    """The phase second's one row asks for the recipe's own defect in
    words that say the wanted behaviour: it holds ``should``, names
    ``label(``, holds no apostrophe and no control character, and its
    words ``spread`` and ``generator`` are gone. The phase bugfix's row is
    byte for byte the base's. The test names the phases it means and the
    order it means them in; it does not pin the table's whole list of
    phases, which a later round may add to (ORCH-69)."""
    loaded = SC.load(SCRIPTS / "brown-bare.toml")
    phases = {phase.name: phase for phase in loaded.phases}
    assert "bugfix" in phases and "second" in phases
    assert list(phases).index("bugfix") < list(phases).index("second")
    second = phases["second"].open
    assert [row.id for row in second] == ["second"]
    text = second[0].text
    assert text == SECOND_REQUEST
    assert "should" in text and "label(" in text
    from tests.e2e.fixtures.load import REFUSED_CHARACTERS

    assert not REFUSED_CHARACTERS.search(text)
    assert "spread" not in text and "generator" not in text
    bugfix = phases["bugfix"].open
    assert [row.id for row in bugfix] == ["bugfix"]
    assert bugfix[0].text == BUGFIX_REQUEST


def test_the_pages_say_why_the_two_defects_are_apart():
    """Run 2's paragraph on the proof's page names the two defects and why
    no fix of the first can meet the second request; the sample page
    carries the recipe's second defect on its ``no-tests`` line."""
    page = design_path("packaging/proof-brownfield.md").read_text(encoding="utf-8")
    assert "plants two defects in two functions of two modules" in page
    assert "no fix of the first can meet the second request" in page
    assert "(P3REQ-03)" in page
    assert "A second bug fix follows" not in page
    sample = design_path("packaging/sample-project.md").read_text(encoding="utf-8")
    assert "a second defect of its own in `tally/units.py`" in sample


# ---------------------------------------------------------------------------
# ORCH-744 part (3): the driver's stop at a release that says not verified


def _script_with_release(answer: str) -> str:
    """The landed script with a release answer added."""
    assert "release" not in LANDED_SCRIPT
    return LANDED_SCRIPT.replace("[answers]", f'[answers]\nrelease = "{answer}"')


RELEASE_OK = _script_with_release("approve")
RELEASE_HOLD = _script_with_release("hold -- note")

VERIFIED_Q = "the cycle is verified at 0123456789ab"
NOT_VERIFIED_Q = ("the cycle is NOT verified at 0123456789ab: the review loop "
                  "ended blocked (spec_gap), 1 finding(s) block")
CONVERGE_LINE = "the review loop did not converge: spec:tally/spread.py:spread"


def _release(question: str) -> dict:
    return {"id": "release", "kind": "release", "question": question,
            "packet": "packet.md", "blocked": False}


def _packet(tmp_path: Path, question: str, *lines: str) -> None:
    body = "# release\n\n" + question + "\n\n## What is decided\n"
    body += "".join(f"- {line}\n" for line in lines)
    (tmp_path / "packet.md").write_text(body, encoding="utf-8")


def _played(tmp_path: Path, script_text: str, question: str, *lines: str):
    _packet(tmp_path, question, *lines)
    row = _release(question)
    snaps = [_snap(1, decisions=[row]), _snap(2, decisions=[row]),
             _snap(3, next_=("done", "", {}))]
    driver, recorder = _machine(tmp_path, snaps, script_text)
    state, stop = play(driver)
    return state, stop, recorder


@pytest.mark.parametrize("question, lines, typed", [
    (VERIFIED_Q, (), True),
    (VERIFIED_Q, ("no hand commit",), True),
    (NOT_VERIFIED_Q, (CONVERGE_LINE,), False),
    (NOT_VERIFIED_Q, (), False),
    (VERIFIED_Q, (CONVERGE_LINE,), False),
])
def test_a_release_over_a_not_verified_verify_is_left_to_a_person(
        tmp_path, question, lines, typed):
    """A release decision the script would approve is typed only when its
    question says the cycle is verified AND its packet holds no line of a
    loop that did not converge; otherwise the loop stops needs_person with
    the question and that line, types nothing -- no ('decide', 'release')
    call -- and carries no answer for --say."""
    state, stop, recorder = _played(tmp_path, RELEASE_OK, question, *lines)
    assert recorder.calls == ([("row", "start"), ("decide", "release")] if typed
                              else [("row", "start")])
    if typed:
        assert state == "done" and stop is None
        return
    assert state == "stopped"
    expected = f"release is not answered: {question}"
    if CONVERGE_LINE in lines:
        expected += f"; {CONVERGE_LINE}"
    assert stop.reason == "needs_person" and stop.detail == expected
    assert stop.answer == ""


def test_a_release_the_script_answers_with_another_word_is_typed(tmp_path):
    """A release decision the script answers with another word than
    approve is typed as written, whatever its packet holds."""
    state, stop, recorder = _played(tmp_path, RELEASE_HOLD, VERIFIED_Q,
                                    CONVERGE_LINE)
    assert recorder.calls == [("row", "start"), ("decide", "release")]
    assert state == "done" and stop is None


def test_another_kind_saying_not_verified_is_answered_as_before(tmp_path):
    """A decision of another kind whose question holds the words NOT
    verified is answered as before: the rule is the release kind's."""
    row = {"id": "brief", "kind": "brief", "question": NOT_VERIFIED_Q,
           "packet": "packet.md", "blocked": False}
    _packet(tmp_path, NOT_VERIFIED_Q, CONVERGE_LINE)
    snaps = [_snap(1, decisions=[row]), _snap(2, decisions=[row]),
             _snap(3, next_=("done", "", {}))]
    driver, recorder = _machine(tmp_path, snaps, LANDED_SCRIPT)
    state, stop = play(driver)
    assert recorder.calls == [("row", "start"), ("decide", "brief")]
    assert state == "done" and stop is None


def test_the_drivers_verified_sentence_is_the_products():
    """The driver's sentence is the product's: the constant is read beside
    the literal of state/surveys/verify.py, never spelled twice."""
    from tests.e2e.proofs import driver

    source = VERIFY_PY.read_text(encoding="utf-8")
    found = re.search(r'f"(the cycle is verified at )\{', source)
    assert found, "the product's verified sentence is not in verify.py"
    assert driver.VERIFIED == found.group(1)
    assert '"the review loop did not converge: "' in source
    assert driver.NOT_CONVERGED == "- the review loop did not converge"


def test_the_stop_reads_back_through_the_record(tmp_path):
    """Through the record: after the stop the record's state is stopped,
    its stop reason needs_person and its detail the line."""
    from tests.e2e.proofs.run import _finish

    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "run.json").write_text('{"attempts": []}', encoding="utf-8")
    _packet(tmp_path, NOT_VERIFIED_Q, CONVERGE_LINE)
    row = _release(NOT_VERIFIED_Q)
    snaps = [_snap(1, decisions=[row]), _snap(2, decisions=[row]),
             _snap(3, next_=("done", "", {}))]
    driver, _recorder = _machine(tmp_path, snaps, RELEASE_OK)
    driver.total_usd = 1.0
    state, stop = play(driver)
    assert state == "stopped" and stop is not None
    record = _finish(driver, state, stop)
    assert record["state"] == "stopped"
    assert record["stop"]["reason"] == "needs_person"
    assert record["stop"]["detail"] == (f"release is not answered: {NOT_VERIFIED_Q}"
                                        f"; {CONVERGE_LINE}")
    assert " --say " not in record["stop"]["resume"]
