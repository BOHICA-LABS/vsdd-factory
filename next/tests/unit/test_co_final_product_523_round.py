"""The round's own lint (ORCH-588, round co-final-product-523): the
greenfield proof's own input holds together. The script's ``feature``
phase asks for a change of a manifest, and the brief the script hands
the product names that manifest: the one sentence the orchestrating
session ruled on 2026-12-05, read in the project the recipe ``empty``
lays, in the brief's Constraints section, cut as the landed test
``test_the_laid_brief_names_the_machines_tools`` cuts it.

The script is read through the scripts' own loader
(:func:`tests.e2e.proofs.script.load`), never by a pattern over the
script's text; the brief is read in the project the recipe lays, joined
to one line, so each sentence reads whole however the brief wraps it:
the files the script's effects name over the whole brief, the ruled
sentence over its Constraints section alone.
"""

from pathlib import Path

from tests.e2e.proofs import projects as PJ
from tests.e2e.proofs import script as SC

# widen-proof-drivers-r2-C2-2: the PATH stand-ins around every test here
from tests.unit.proof_drivers_world import (  # noqa: F401
    claude_stand_ins_on_path)

SCRIPTS = Path(SC.__file__).resolve().parent / "scripts"

#: the ruled sentence, word for word: it reads whole out of the brief's
#: one line, whatever wrapping the brief gives it
MANIFEST_SENTENCE = (
    "The package has one manifest, pyproject.toml, with the project table "
    "alone (name, version, description, requires-python); nothing builds "
    "or installs it in this cycle.")


def test_the_laid_brief_names_the_effect_files_and_the_sentence(tmp_path):
    """ORCH-588: every file a phase of the greenfield script names in its
    effect is named in the brief the script hands the product (the whole
    laid brief, joined to one line), and the laid brief's Constraints
    section (behind ``## Constraints`` and before ``## Notes``, cut as
    ``test_the_laid_brief_names_the_machines_tools`` cuts it and joined to
    one line) carries the manifest sentence whole: the sentence's ruled
    place (co-final-product-523-C1-1)."""
    script = SC.load(SCRIPTS / "green.toml")
    brief_rows = [row for phase in script.phases for row in phase.open
                  if row.act == "session"
                  and row.text.startswith("/vsdd-factory:brief ")]
    assert brief_rows, "the script types no brief row"
    brief_arg = brief_rows[0].text[len("/vsdd-factory:brief "):].strip()
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    PJ.build("empty", run_dir)
    laid = (run_dir / "project" / brief_arg).read_text(encoding="utf-8")
    # one line, so each sentence reads whole however the brief wraps it
    one_line = " ".join(laid.split())
    for row in (row for phase in script.phases for row in phase.open
                if row.effect is not None and "file" in row.effect):
        assert row.effect["file"] in one_line, (
            f"row {row.id}: the effect names {row.effect['file']!r}, "
            "which the brief the script hands the product never names")
    # the sentence in its ruled place: the Constraints section, cut as the
    # landed test cuts it and joined to one line (co-final-product-523-C1-1)
    constraints = laid.split("## Constraints", 1)[1].split("## Notes", 1)[0]
    constraints = " ".join(constraints.split())
    assert MANIFEST_SENTENCE in constraints, (
        "the laid brief's Constraints section does not carry the ruled "
        "manifest sentence whole")
