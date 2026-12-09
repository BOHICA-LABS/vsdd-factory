"""The round's own tests (co-final-product-288, a last close-out round on
the brownfield proofs' own material): the import proof's script holds the
person's two command rows and its digest moves with the script (ORCH-1431,
ruling (I1)), and the legacy-tally recipe's two delivered contracts say
what the sample's code does (ORCH-1470, ruling (S4))."""

from __future__ import annotations

import hashlib
import tomllib
from pathlib import Path

import pytest

from tests.e2e.proofs import brown_checks as BC
from tests.e2e.proofs import projects as PJ
from tests.e2e.proofs import script as SC

SCRIPTS = Path(SC.__file__).resolve().parent / "scripts"

#: The person's two rows, as brown-bare.toml and brown-ingest.toml hold them.
TEST_ROW = "vsdd config set commands.test 'uv run --no-project python tools/junit_runner.py'"
TEST_REPORT_ROW = "vsdd config set commands.test_report junit:build/junit.xml"


def _rows(proof: str) -> list[dict]:
    """The script's opening rows, read as TOML in the file's order."""
    data = tomllib.loads((SCRIPTS / f"{proof}.toml").read_text(encoding="utf-8"))
    return [row for phase in data.get("phase") or []
            for row in (phase.get("open") or []) if isinstance(row, dict)]


def test_the_import_script_holds_the_persons_two_command_rows():
    """ORCH-1431, ruling (I1): behind the import row the script holds the
    person's two rows that set commands.test and commands.test_report, word
    for word the rows test and test-report of brown-bare.toml."""
    import_rows = _rows("brown-import")
    texts = [str(row.get("text", "")) for row in import_rows]
    assert texts[0] == "vsdd import --auto-allow extended", texts
    assert texts[1] == TEST_ROW, texts
    assert texts[2] == TEST_REPORT_ROW, texts
    ids = [str(row.get("id", "")) for row in import_rows[:3]]
    assert ids == ["import", "test", "test-report"], ids
    bare_texts = [str(row.get("text", "")) for row in _rows("brown-bare")
                  if str(row.get("id", "")) in ("test", "test-report")]
    assert texts[1:3] == bare_texts, texts


def test_the_import_scripts_digest_moves_with_it():
    """The digest the judge's table holds for brown-import is the sha256 of
    the tree's own script: the table moves when the script moves."""
    raw = (SCRIPTS / "brown-import.toml").read_bytes()
    assert BC.SCRIPT_DIGESTS["brown-import"] == hashlib.sha256(raw).hexdigest()


def _sample_stats() -> dict:
    """The sample project's tally.stats, read from its source and run in
    this process: the code the recipe's contracts are brought level with."""
    e2e = Path(PJ.__file__).resolve().parent.parent
    path = e2e / "sample-project" / "tally" / "stats.py"
    namespace: dict = {}
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), namespace)
    return namespace


@pytest.mark.parametrize("name,function", [
    ("BC-mean.txt", "mean"),
    ("BC-variance.txt", "variance"),
])
def test_the_recipe_contracts_say_what_the_samples_code_does(name, function):
    """ORCH-1470, ruling (S4): each delivered contract of the legacy-tally
    recipe names the exception the sample's code raises for an empty
    sequence, carries the taxonomy's message and the test vector -- word for
    what a reviewer would otherwise sharpen."""
    text = (PJ.RECIPES["legacy-tally"] / name).read_text(encoding="utf-8")
    assert "raises `ValueError`" in text, text
    assert f"a message naming `{function}()`" in text, text
    assert f"{function}([]) raises ValueError" in text, text
    # and the words are the code's: the class and the message are the
    # sample's own, measured here
    stats = _sample_stats()
    with pytest.raises(ValueError) as excinfo:
        stats[function]([])
    assert function in str(excinfo.value), str(excinfo.value)
    assert type(excinfo.value).__name__ == "ValueError"


def test_a_record_that_names_the_trunks_import_script_is_refused(tmp_path):
    """ORCH-2001 (the reading of term (3) on USER row 136, its term (2)):
    one script, never both. The record of an import world names the tree's
    own script with the digest the table holds, and check_record answers
    ok; the same record with the digest the trunk pins for its import
    script -- the script before ORCH-1431's two rows -- is refused by
    check_record itself, with what was read and what is owed. So is that
    record with the script entry a leg played from the trunk's script
    writes: the trunk's script as a real file under its own sha256, at a
    checkout's place in a folder that holds the script alone (the entry
    is the leg's, the rest of the record the import world's). And the pin
    is not read by a prefix: the table's digest with its last character
    changed is refused (containment is not measured here). A later change
    of the import script moves this test as well as the table: the trunk's
    script is rebuilt here from the tree's script and its two rows."""
    from tests.e2e.proofs import record as RC
    from tests.unit import test_proof_brown_checks as TM

    trunks = "f75193f66f691fcf1676ee13019c37ca6dbf6dca3402418a2f2fc97221efbdd9"
    own = BC.SCRIPT_DIGESTS["brown-import"]
    assert own != trunks
    w = TM.world3(tmp_path)
    record = RC.read(w.run_dir)
    place = record["script"]["path"]
    assert record["script"]["sha256"] == own, record["script"]
    answer = BC.check_record(BC._collected(w.run_dir))
    assert answer.ok is True, answer.text

    record["script"]["sha256"] = trunks
    RC.write_atomically(w.run_dir, record)
    answer = BC.check_record(BC._collected(w.run_dir))
    assert answer.ok is False, answer.text
    assert answer.text == (
        f"the record names the script {record['script']['path']} ({trunks}), "
        f"not the tree's own script of brown-import ({own})"), answer.text

    # the script entry of a leg played from the trunk's script: the tree's
    # script without the person's two rows, a real file at a checkout's
    # place in a folder of its own, named as the driver names what it played
    rows = "".join(
        f'  [[phase.open]]\n  id = "{ident}"\n  act = "terminal"\n'
        f'  text = """{said}"""\n\n'
        for ident, said in (("test", TEST_ROW), ("test-report", TEST_REPORT_ROW)))
    script = (SCRIPTS / "brown-import.toml").read_text(encoding="utf-8")
    assert script.endswith(rows), script[-len(rows) - 80:]
    played = (tmp_path / "trunk" / "next" / "tests" / "e2e" / "proofs" / "scripts"
              / "brown-import.toml")
    played.parent.mkdir(parents=True)
    played.write_bytes(script[:-len(rows)].encode("utf-8"))
    record["script"] = RC.script_ref(played)
    assert record["script"]["sha256"] == trunks, record["script"]
    RC.write_atomically(w.run_dir, record)
    answer = BC.check_record(BC._collected(w.run_dir))
    assert answer.ok is False, answer.text
    assert answer.text == (
        f"the record names the script {played} ({trunks}), "
        f"not the tree's own script of brown-import ({own})"), answer.text

    # the pin is not read by a prefix: its last character changed is refused
    record["script"] = {"path": place,
                        "sha256": own[:-1] + ("0" if own[-1] != "0" else "1")}
    RC.write_atomically(w.run_dir, record)
    answer = BC.check_record(BC._collected(w.run_dir))
    assert answer.ok is False, answer.text
