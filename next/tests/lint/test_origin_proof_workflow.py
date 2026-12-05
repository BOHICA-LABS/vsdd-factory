"""The probe's lint (plan origin-proof.md 7, ``lw``): the two jobs stand
below the marker with one secret and no input, ``origin``'s legs are ``C
probe --list``'s, the constant's form has its one home here, and no new
file carries a stamped marker (WG5-proof-14)."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

NEXT = Path(__file__).resolve().parents[2]
E2E_YML = NEXT / ".github" / "workflows" / "e2e.yml"
CHECKS_ORIGIN = NEXT / "plugins" / "vsdd-factory" / "py" / "vsdd" / "doctor" / "checks_origin.py"
MARKER_LINE = "# Jobs added by later units go below this line, one job each."

#: The one home of the constant's form beside ``RL.TESTED_RE``, tied by
#: ``xo::line`` (RP 2.5).
LINE = r'(?m)^TESTED_THROUGH = "(\d+\.\d+\.\d+)?"$'



def _document() -> dict:
    return yaml.safe_load(E2E_YML.read_text(encoding="utf-8"))


def _text() -> str:
    return E2E_YML.read_text(encoding="utf-8")


def test_general_problems_are_empty():
    """The lint the CI workflow already runs holds on the joined file."""
    from tests.lint.test_ci_workflow import general_problems, load_ci

    doc = load_ci(E2E_YML)
    assert general_problems(doc) == []


def test_jobs_below_the_marker_with_one_secret_and_no_input():
    text = _text()
    jobs = _document()["jobs"]
    for name in ("origin", "conformance"):
        assert name in jobs, name
    marker_at = text.index(MARKER_LINE)
    for name in ("origin:", "conformance:"):
        assert text.index(name) > marker_at, name
    dumped = yaml.safe_dump(_document())
    assert "secrets.ANTHROPIC_API_KEY" in dumped
    assert dumped.count("${{ secrets.") == dumped.count("secrets.ANTHROPIC_API_KEY")
    assert "secrets." not in dumped.replace("secrets.ANTHROPIC_API_KEY", "")
    assert "inputs." not in dumped


def test_origin_matrix_is_the_built_legs_with_no_if():
    jobs = _document()["jobs"]
    origin = jobs["origin"]
    assert "if" not in origin
    legs = list(origin["strategy"]["matrix"]["leg"])
    include = origin["strategy"]["matrix"]["include"]
    # The matrix holds the headless legs of the command itself, read from
    # the runner, never a third spelling of the list (WR-origin-proof-17).
    from tests.e2e.origin import runner as runner_mod

    built = [name for name in runner_mod.item_names("probe") if name != "interactive"]
    assert legs == built
    assert {row["leg"] for row in include} == {"interactive"}
    assert {row["os"] for row in include} == {"ubuntu-latest", "macos-latest"}
    run_step = next(one for one in origin["steps"] if "run.py probe" in one.get("run", ""))
    assert "--within 50" in run_step["run"]
    assert '"${{ matrix.leg }}"' in run_step["run"]


def test_conformance_clause_and_artifact_names():
    jobs = _document()["jobs"]
    conformance = jobs["conformance"]
    assert conformance["if"] == (
        "(github.event_name == 'schedule' || github.event_name == 'workflow_dispatch')"
        " && !contains(github.workflow_ref, '/.github/workflows/release.yml@')")
    origin = jobs["origin"]
    origin_upload = next(one for one in origin["steps"] if "upload-artifact" in str(one.get("uses", "")))
    assert origin_upload["with"]["name"] == "e2e-origin-${{ matrix.leg }}-${{ matrix.os }}"
    assert origin_upload["if"] == "always()"
    facts_step = next(one for one in conformance["steps"] if "run.py facts" in one.get("run", ""))
    assert "--within 50" in facts_step["run"]
    upload = next(one for one in conformance["steps"] if "upload-artifact" in str(one.get("uses", "")))
    assert upload["with"]["name"] == "e2e-conformance-${{ matrix.os }}"


def test_line():
    """The constant's line, once, of the one form (``LINE``, matched, not
    re-spelled); the comment above it names where the value is written
    from -- whatever the value is (WR-origin-proof-17)."""
    text = CHECKS_ORIGIN.read_text(encoding="utf-8")
    matches = list(re.finditer(LINE, text, flags=re.MULTILINE))
    assert len(matches) == 1, matches
    # The line is spelled at column 0, once, of the one form.
    assert len(re.findall(r'(?m)^TESTED_THROUGH = ".*"$', text)) == 1
    lines = text.splitlines()
    number = text[:matches[0].start()].count("\n")
    comment = lines[number - 1] if number else ""
    assert "packaging/proof-script-origin.md" in comment or "prepare" in comment, comment


def test_line_spelled_in_no_test_or_workflow_file():
    """RP 2.5: no test file spells the constant's value, while it is not
    empty, as a quoted string."""
    from vsdd.doctor import checks_origin

    value = checks_origin.TESTED_THROUGH
    if not value:
        return
    offenders = []
    for path in (NEXT / "tests").rglob("*"):
        if path.suffix not in (".py", ".mjs") or not path.is_file():
            continue
        if f'"{value}"' in path.read_text(encoding="utf-8"):
            offenders.append(str(path))
    assert offenders == []


def test_markers():
    """WG5-proof-14: no new file of this unit holds a stamped marker; the
    markers are read from the builder, never spelled here."""
    from tools.build import PRELUDE_MARKERS

    scanned = [
        NEXT / "tests" / "e2e" / "origin_driver.py",
        *sorted((NEXT / "tests" / "e2e" / "origin").glob("*")),
        *sorted((NEXT / "tests" / "e2e" / "origin" / "facts-plugin").rglob("*")),
        NEXT / "tests" / "unit" / "origin_proof_world.py",
        NEXT / "tests" / "conformance" / "origin-facts.toml",
        *sorted((NEXT / "tests" / "unit" / "fixtures" / "origin_proof").glob("*")),
    ]
    for path in scanned:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for marker in PRELUDE_MARKERS:
            assert marker not in text, (path, marker)
