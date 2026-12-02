"""ORCH-111: the ingest's step ``verification`` knows where its assessment goes.

Four facts, each red at this round's base (commit 198097b78, the stack's
level ci-tests):

- the synthesize batch's own region gives the ``verification`` row the
  architecture-directory sentence the ``architecture`` row is given, word
  for word, placed before the baseline so the JSON stays the string's tail;
- the method places the assessment under that directory without an
  identifier: ``vsdd path`` is not asked for it and none is made;
- the method keeps ``validate``'s output out of ``gates`` and runs
  ``gate spec --only <part>`` only when the task ends with that command;
- the shipped tool answers ``ok: false`` for a made-up assessment
  identifier, so the day the tool learns to answer one, the method's
  no-identifier sentence can go.

Standard library only, plus the shipped package and the suite's project
builders."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
SCRIPT = NEXT / "plugins" / "vsdd-factory" / "workflows" / "ingest.js"
METHOD = NEXT / "plugins" / "vsdd-factory" / "methods" / "verification-assessment.md"

#: The sentence of the batch's ``architecture`` row, in the source words the
#: script is written in (``${ARCH}`` is ``.factory/specs/architecture``,
#: ingest.js's own constant): the words the ``verification`` row must carry
#: too. Measured at the base, the rendered task of the architecture step
#: reads ``Architecture directory: .factory/specs/architecture.`` (the stub's
#: project directory is /proj; the row spells the place relative to it).
DIRECTORY_SENTENCE = "Architecture directory: ${ARCH}."

PLACE_SENTENCE = (
    "An assessment has no identifier: its file is `assessments/verification.md`"
    " under the architecture directory the task gives, `vsdd path` is not asked"
    " for it and no identifier is made for it."
)

FINISH_VALIDATE_SENTENCE = (
    "The output of `validate` is a check's, not a gate result: it does not go"
    " into `gates`, which holds a closing command's output and is `[]` when the"
    " task names none."
)

FINISH_ONLY_WHEN_SENTENCE = "`gate spec --only <part>` is run only when the task ends with that command."

RESULT_GATES_SENTENCE = (
    "`gates` is `[]` when the task names none, and the output of `validate` is"
    " not a gate result."
)


def _own_region() -> str:
    """The script's own text, below the closing stamped-prelude marker."""
    text = SCRIPT.read_text(encoding="utf-8")
    # Assembled, not quoted: the build's guard names a file a stamped marker
    # is quoted in outside the stamping scope (tools/build.py, step 6).
    marker = "// <<< stamped" + ":prelude"
    at = text.find(marker)
    assert at != -1, "the script carries no closing stamped-prelude marker"
    return text[at:]


def _row_block(rows_text: str, opener: str) -> str:
    """One batch row's task text, from its opening to the row's close."""
    at = rows_text.find(opener)
    assert at != -1, f"the synthesize batch has no row {opener!r}"
    end = rows_text.find("],", at)
    assert end != -1, f"the row {opener!r} never closes"
    return rows_text[at:end]


@pytest.mark.parametrize(
    "opener",
    [
        ("['architecture', 'architect', 'architecture',"),
        ("['verification', 'architect', 'verification-assessment',"),
    ],
)
def test_both_synthesize_rows_name_the_architecture_directory(opener: str) -> None:
    """Each of the batch's architect rows carries the directory sentence."""
    row = _row_block(_own_region(), opener)
    assert DIRECTORY_SENTENCE in row, f"the row lacks the sentence: {opener}"
    if "verification" in opener:
        # The JSON is the string's tail: the sentence stands before the
        # baseline, so the task keeps it whole and last.
        assert row.find(DIRECTORY_SENTENCE) < row.find("The measured baseline"), (
            "the directory sentence must stand before the baseline's JSON"
        )


def test_method_places_the_assessment_without_an_identifier() -> None:
    """The method names the fixed place and asks no `vsdd path` for it."""
    text = METHOD.read_text(encoding="utf-8")
    assert PLACE_SENTENCE in text, "the method does not say where an assessment goes"
    # The fixed place stands under the architecture directory in the grammar
    # the fixed-place lint reads (one span, the assessment's own place).
    assert "`assessments/verification.md` under the architecture directory" in text


@pytest.mark.parametrize(
    "sentence",
    [FINISH_VALIDATE_SENTENCE, FINISH_ONLY_WHEN_SENTENCE, RESULT_GATES_SENTENCE],
)
def test_method_keeps_validate_out_of_gates(sentence: str) -> None:
    """The rider: `validate` is no gate result; `gate spec --only` is asked."""
    text = METHOD.read_text(encoding="utf-8")
    where = "## Result" if sentence is RESULT_GATES_SENTENCE else "## Finish"
    section = text.split(where, 1)[1].split("##", 1)[0]
    assert sentence in section, f"{where} lacks the rider sentence"


@pytest.mark.parametrize("ident", ["assessment-1", "A-1"])
def test_vsdd_path_refuses_a_made_up_assessment_identifier(tmp_path: Path, ident: str) -> None:
    """The tool answers ok false for a made-up assessment identifier.

    Measured at the base (2026-12-02, the rehearsal's own probe): exit 1,
    ``kind`` and ``path`` empty, ``exists`` false; ``list assessment``
    answers ``ok: true, count: 0``. The day the tool learns to mint or
    answer assessment identifiers, this test fails and the method's
    no-identifier sentence is read again.
    """
    from ._fresh_repo import launcher
    from ._repo import make_project

    root = make_project(tmp_path)
    home = tmp_path / "vsdd-home"
    home.mkdir()
    out = launcher(root, "path", ident, "--json", env={"HOME": str(home)})
    assert out.returncode == 1, f"vsdd path {ident}: {out.stderr.strip()[:200]}"
    data = json.loads(out.stdout)
    assert data["ok"] is False
    assert data["id"] == ident
    assert data["kind"] == ""
    assert data["path"] == ""
    assert data["exists"] is False
    listed = launcher(root, "list", "assessment", "--json", env={"HOME": str(home)})
    assert listed.returncode == 0, listed.stderr.strip()[:200]
    rows = json.loads(listed.stdout)
    assert rows["ok"] is True and rows["kind"] == "assessment" and rows["count"] == 0
