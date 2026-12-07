"""The script tests (plan 7, ``sc``): the grammar of 3.3, each refusal
beside the accepted form, and the shipped scripts.

The first break of each pair below is applied by
``tests/unit/proof_drivers_breaks.json`` (``sc``'s rows).
"""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

from tests.e2e.proofs import projects as PJ
from tests.e2e.proofs import script as SC
from tests.e2e.proofs.projects import RECIPES

# widen-proof-drivers-r2-C2-2: the PATH stand-ins around every test here
from tests.unit.proof_drivers_world import claude_stand_ins_on_path  # noqa: F401

SCRIPTS = Path(SC.__file__).resolve().parent / "scripts"

VALID = """
proof = "tiny"
recipe = "empty"

[total]
cheap = 9
"*" = 90

[caps.w]
usd = { cheap = 1.0, "*" = 2.0 }
minutes = { cheap = 5, "*" = 5 }
tools = "story"

[[phase]]
name = "go"
goal = ["next=done"]
caps = "w"

  [[phase.open]]
  id = "start"
  act = "session"
  text = "begin"
  caps = "w"
  workflow = "spec"
  expect = ["open=brief"]
"""


def _write(tmp: Path, text: str, name: str = "tiny.toml") -> Path:
    path = tmp / name
    path.write_text(text, encoding="utf-8")
    return path


def test_grammar_accepts_the_form(tmp_path):
    loaded = SC.load(_write(tmp_path, VALID))
    assert loaded.proof == "tiny"
    assert loaded.recipe == "empty"
    assert loaded.max_turns == 60
    assert loaded.total_for("cheap") == 9.0
    assert loaded.total_for("roster") == 90.0
    cap = loaded.cap_for("w", "cheap")
    assert cap == {"usd": 1.0, "minutes": 5, "tools": "story"}
    assert loaded.cap_for("w", "roster")["usd"] == 2.0
    phase = loaded.phases[0]
    assert phase.drive == "/vsdd-factory:drive"
    assert [row.id for row in phase.open] == ["start"]
    row = phase.open[0]
    assert row.act == "session"
    assert row.workflow == "spec"
    assert [str(condition) for condition in row.expect] == [
        "{'kind': 'open', 'name': 'brief'}"]
    assert SC.condition_holds({"kind": "open", "name": "brief"},
                              {"decisions": [{"kind": "brief"}]})
    assert SC.condition_holds({"kind": "next", "name": "workflow", "command": "wave"},
                              {"next": {"kind": "workflow", "command": "wave"}})
    assert SC.condition_holds({"kind": "cycle", "state": "open"}, {"cycle": {"id": "c"}})
    assert SC.condition_holds({"kind": "cycle", "state": "none"}, {"cycle": None})
    assert SC.condition_holds({"kind": "waves"}, {"cycle": {"waves": {"w1": "passed"}}})
    assert not SC.condition_holds({"kind": "waves"},
                                  {"cycle": {"waves": {"w1": "gating"}}})
    assert SC.condition_holds({"kind": "condition", "word": "ready"},
                              {"condition": "ready"})


def test_grammar_refuses_the_bare_command_spelling(tmp_path):
    path = _write(tmp_path, VALID.replace(
        'goal = ["next=done"]', 'goal = ["next=workflow:/vsdd-factory:wave"]'))
    with pytest.raises(SC.ScriptError) as raised:
        SC.load(path)
    message = str(raised.value)
    assert "status prints the bare name: write next=workflow:wave" in message
    # The remedy it names is the accepted form.
    other = tmp_path / "remedy"
    other.mkdir()
    SC.load(_write(other, VALID.replace(
        'goal = ["next=done"]', 'goal = ["next=workflow:wave"]')))


@pytest.mark.parametrize("replacement,needle", [
    ('proof = "tin"', "not the file's stem"),
    ('recipe = "nowhere"', "unknown recipe"),
])
def test_grammar_refusals_top_level(tmp_path, replacement, needle):
    text = VALID.replace('proof = "tiny"', replacement)
    if needle == "unknown recipe":
        text = VALID.replace('recipe = "empty"', replacement)
    with pytest.raises(SC.ScriptError) as raised:
        SC.load(_write(tmp_path, text))
    assert needle in str(raised.value)


def test_grammar_refuses_unknown_key_on_script(tmp_path):
    with pytest.raises(SC.ScriptError) as raised:
        SC.load(_write(tmp_path, VALID + '\n[wat]\nx = 1\n'))
    assert "unknown key" in str(raised.value)


def test_grammar_refuses_unknown_condition_word(tmp_path):
    with pytest.raises(SC.ScriptError) as raised:
        SC.load(_write(tmp_path, VALID.replace('goal = ["next=done"]',
                                               'goal = ["done=yes"]')))
    assert "unknown condition" in str(raised.value)


def test_grammar_refuses_unknown_condition_and_act(tmp_path):
    with pytest.raises(SC.ScriptError) as raised:
        SC.load(_write(tmp_path, VALID.replace('goal = ["next=done"]',
                                               'goal = ["wat"]')))
    assert "conditions read kind=value" in str(raised.value)
    with pytest.raises(SC.ScriptError) as raised:
        SC.load(_write(tmp_path, VALID.replace('act = "session"', 'act = "pause"')))
    assert "unknown act" in str(raised.value)
    with pytest.raises(SC.ScriptError) as raised:
        SC.load(_write(tmp_path, VALID.replace('caps = "w"', 'caps = "gone"', 1)))
    assert "unknown caps" in str(raised.value)


def test_grammar_refuses_bad_answers(tmp_path):
    with pytest.raises(SC.ScriptError) as raised:
        SC.load(_write(tmp_path, VALID + '\n[answers]\nspec = ""\n'))
    assert "the words after the id" in str(raised.value)
    with pytest.raises(SC.ScriptError) as raised:
        SC.load(_write(tmp_path, VALID + '\n[answers]\nspec = "a=b c="\n'))
    assert "refused" in str(raised.value)


def test_grammar_refuses_reserved_ids_and_unknown_keys(tmp_path):
    reserved = VALID.replace('id = "start"', 'id = "decide"')
    with pytest.raises(SC.ScriptError) as raised:
        SC.load(_write(tmp_path, reserved))
    assert "the loop's own" in str(raised.value)
    with pytest.raises(SC.ScriptError) as raised:
        SC.load(_write(tmp_path, VALID + '\n[wat]\nx = 1'))
    assert "unknown key" in str(raised.value)


def test_grammar_refuses_bad_destinations(tmp_path):
    bad = VALID.replace(
        '  [[phase.open]]\n  id = "start"\n  act = "session"\n  text = "begin"\n'
        '  caps = "w"\n  workflow = "spec"\n  expect = ["open=brief"]',
        '  [[phase.open]]\n  id = "mark"\n  act = "commit"\n  text = "../up.txt=audit"')
    with pytest.raises(SC.ScriptError) as raised:
        SC.load(_write(tmp_path, bad))
    assert ".." in str(raised.value)


def test_a_phase_without_caps_is_refused(tmp_path):
    """WR-3: the loop's rows take the phase's caps; a phase without one is
    refused at load, never played uncapped."""
    with pytest.raises(SC.ScriptError) as raised:
        SC.load(_write(tmp_path, VALID.replace('goal = ["next=done"]\ncaps = "w"', 'goal = ["next=done"]', 1)))
    assert "a phase names caps" in str(raised.value)


def test_the_driver_exports_the_acts():
    """WR-17: ``DR.ACTS`` is the plan's promised shared name, one home in
    the loader, re-exported by the driver."""
    from tests.e2e.proofs import driver as DR

    assert DR.ACTS == SC.ACTS
    assert "session" in DR.ACTS and "commit" in DR.ACTS
    assert DR.DECISION_ID_RE is SC.DECISION_ID_RE
    assert DR.RESERVED_IDS == SC.RESERVED_IDS


def _simple(action: str, text: str) -> str:
    """The valid script's single row, retyped: a terminal or a commit row."""
    return VALID.replace('act = "session"', f'action = "{action}"').replace(
        "act =", "act =", 1)


ROW = '''  id = "start"
  act = "session"
  text = "begin"
  caps = "w"
  workflow = "spec"
  expect = ["open=brief"]'''

TERMINAL_ROW = '''  id = "start"
  act = "terminal"
  text = "make the project"'''


def test_a_terminal_row_types_vsdd(tmp_path):
    """WR-18: a terminal row that is not vsdd, and one that carries its own
    -C, are refused at load; the bare vsdd form is the remedy."""
    with pytest.raises(SC.ScriptError) as raised:
        SC.load(_write(tmp_path, VALID.replace(ROW, TERMINAL_ROW)))
    assert "a terminal row types vsdd" in str(raised.value)
    carrying = VALID.replace(ROW, '''  id = "start"
  act = "terminal"
  text = "vsdd -C elsewhere status"''')
    with pytest.raises(SC.ScriptError) as raised:
        SC.load(_write(tmp_path, carrying))
    assert "-C" in str(raised.value)
    SC.load(_write(tmp_path, VALID.replace(ROW, '''  id = "start"
  act = "terminal"
  text = "vsdd status"''')))


def test_a_commit_row_without_a_source_is_refused(tmp_path):
    """WR-18: a commit row reads destination=source."""
    with pytest.raises(SC.ScriptError) as raised:
        SC.load(_write(tmp_path, VALID.replace(ROW, '''  id = "start"
  act = "commit"
  text = "tally/audit.py"''')))
    assert "destination=source" in str(raised.value)


def test_a_commit_row_whose_source_is_missing_is_refused(tmp_path):
    """WR-1: a commit row naming a stem the recipe lacks is refused at load
    (``Script._check_commit_sources``, 5.1): the error names the stem, and
    nothing is made."""
    text = VALID.replace('recipe = "empty"', 'recipe = "brownfield"').replace(
        ROW, '''  id = "start"
  act = "commit"
  text = "tally/audit.py=no-such-stem"''')
    with pytest.raises(SC.ScriptError) as raised:
        SC.load(_write(tmp_path, text))
    message = str(raised.value)
    assert "no-such-stem" in message, message
    assert "is no file" in message


def test_a_cap_names_a_figure_for_the_tiers(tmp_path):
    """WR-3: a cap with no figure for a tier (and for *) is refused at
    load -- a session is never played with no dollars and no minutes."""
    tables = ('usd = { cheap = 1.0, "*" = 2.0 }\nminutes = { cheap = 5, "*" = 5 }',)
    broken = [
        'usd = { cheap = 1.0 }',
        'usd = { cheap = 1.0, "*" = 2.0 }\nminutes = { cheap = 5 }',
    ]
    for block in broken:
        text = VALID.replace(tables[0], block)
        with pytest.raises(SC.ScriptError) as raised:
            SC.load(_write(tmp_path, text))
        assert "a figure for cheap and for *" in str(raised.value)
    # a cap with no minutes table at all is refused too
    text = VALID.replace('minutes = { cheap = 5, "*" = 5 }\n', "")
    with pytest.raises(SC.ScriptError) as raised:
        SC.load(_write(tmp_path, text))
    assert "a figure for cheap and for *" in str(raised.value)
    # the remedy: the accepted form (both tiers spelled) loads
    SC.load(_write(tmp_path, VALID))


def test_next_kinds_are_the_kinds_status_prints(tmp_path):
    """WR-18: ``next=`` names a kind status prints -- done, human or
    workflow; an unknown kind is refused."""
    unknown = VALID.replace('goal = ["next=done"]', 'goal = ["next=never"]')
    with pytest.raises(SC.ScriptError) as raised:
        SC.load(_write(tmp_path, unknown))
    assert "status prints done, human or workflow" in str(raised.value)
    for kind in ("done", "human", "workflow"):
        SC.load(_write(tmp_path, VALID.replace('goal = ["next=done"]',
                                               f'goal = ["next={kind}"]')))


def test_grammar_refuses_non_numeric_total(tmp_path):
    """WR-18: a non-number in ``[total]`` is the loader's refusal."""
    with pytest.raises(SC.ScriptError) as raised:
        SC.load(_write(tmp_path, VALID.replace('cheap = 9', 'cheap = "nine"')))
    assert "is a number" in str(raised.value)


def test_grammar_refuses_duplicate_row_ids(tmp_path):
    """WR-18: two rows of one id are refused -- the loop reads a done row
    by its id, and a duplicate would be silently skipped."""
    twice = VALID.replace(
        '  expect = ["open=brief"]',
        '  expect = ["open=brief"]\n'
        '  [[phase.open]]\n  id = "start"\n  act = "session"\n'
        '  text = "again"\n  caps = "w"')
    with pytest.raises(SC.ScriptError) as raised:
        SC.load(_write(tmp_path, twice))
    assert "names two rows" in str(raised.value)


def test_scerror_is_a_valueerror(tmp_path):
    with pytest.raises(ValueError):
        SC.load(_write(tmp_path, VALID.replace('proof = "tiny"', 'proof = "x"')))


# --------------------------------------------------------------------------
# The shipped scripts


@pytest.mark.parametrize("name", ["green", "brown-ingest", "brown-bare",
                                  "brown-import", "brown-hub"])
def test_shipped_scripts_load(name):
    loaded = SC.load(SCRIPTS / f"{name}.toml")
    assert loaded.proof == name
    assert loaded.recipe in RECIPES
    assert loaded.answers, "every script answers decisions"
    for kind, words in loaded.answers.items():
        from vsdd.state.decisions import parse_decide

        ident, choice, pairs, note = parse_decide(["<id>", *words.split()])
        assert ident == "<id>" and choice


def test_shipped_scripts_our_corrections(tmp_path):
    """The caps the measurements raised (the launch, item D), the rows N10
    gained, and each script's commit source lies beside it."""
    ingest = SC.load(SCRIPTS / "brown-ingest.toml")
    assert ingest.cap_for("setup", "cheap")["minutes"] == 20
    assert ingest.cap_for("brief", "cheap")["minutes"] == 20
    assert ingest.cap_for("drive", "cheap")["minutes"] == 420
    rows = [row for phase in ingest.phases for row in phase.open]
    texts = [row.text for row in rows if row.act == "terminal"]
    assert any("commands.test " in text for text in texts)
    assert any("commands.test_report" in text for text in texts)
    assert any("commands.lint " in text for text in texts)
    assert any("commands.lint_report" in text for text in texts)
    mark = [row for row in rows if row.act == "commit"]
    assert mark and mark[0].text == "tally/audit.py=audit"
    source = RECIPES["brownfield"] / "audit.txt"
    assert source.is_file()
    hub = SC.load(SCRIPTS / "brown-hub.toml")
    hub_rows = [row.text for phase in hub.phases for row in phase.open
                if row.act == "terminal"]
    assert any("delivery.mode local" in text for text in hub_rows)
    green = SC.load(SCRIPTS / "green.toml")
    drive = green.cap_for("drive", "cheap")
    assert drive["tools"] == "none"  # green drives with no tools allowed
    bare = SC.load(SCRIPTS / "brown-bare.toml")
    assert [phase.name for phase in bare.phases] == ["ingest", "bugfix", "second"]
    bare_texts = [row.text for phase in bare.phases for row in phase.open
                  if row.act == "terminal"]
    assert any("commands.test " in text for text in bare_texts)
    assert any("commands.test_report" in text for text in bare_texts)
    assert any("paths.tests" in text for text in bare_texts)
    imported = SC.load(SCRIPTS / "brown-import.toml")
    only = imported.phases[0].open[0]
    assert only.act == "terminal" and only.expect


def test_bare_script_types_the_persons_configuration():
    """ORCH-521: the bare leg no longer rests on what the ingest's
    architect happens to recover -- its script types the person's lines the
    project's README gives, as brown-ingest does: three terminal rows in
    the phase ingest, after ``offers``, the test command, its report and
    the tests glob."""
    bare = SC.load(SCRIPTS / "brown-bare.toml")
    ingest = SC.load(SCRIPTS / "brown-ingest.toml")
    ingest_rows = {row.id: row.text for phase in ingest.phases
                   for row in phase.open}
    bare_open = [row for phase in bare.phases if phase.name == "ingest"
                 for row in phase.open]
    assert [row.id for row in bare_open] == [
        "setup", "extended", "offers", "test", "test-report", "tests-glob"]
    typed = bare_open[-3:]
    for row in typed:
        assert row.act == "terminal"
    # The first two texts are brown-ingest's own, read from that script.
    assert typed[0].text == ingest_rows["test"]
    assert typed[1].text == ingest_rows["test-report"]
    # The tests glob, in the spelling the command accepts (measured
    # 2026-12-05: the unquoted `["tests/**"]` loses its double quotes to
    # the shell and is refused as one TOML value).
    assert typed[2].text == 'vsdd config set paths.tests \'["tests/**"]\''


def _names_doc_file(request: str, docs_class) -> bool:
    """True when a word of ``request`` names an entry of the docs class
    ``detect_values`` reports, by its stem, ignoring case: a plain entry
    answers to its name or to its stem ('README.md' answers to README,
    readme and README.md), and a glob entry answers to a word that begins
    with its literal part ('docs/**' answers to a word that begins
    'docs/')."""
    for word in request.split():
        low = word.lower()
        for entry in docs_class:
            if entry.lower() == low:
                return True
            stem = entry.rpartition(".")[0].lower()
            if stem and stem == low:
                return True
            if "*" in entry and low.startswith(entry.split("*", 1)[0].lower()):
                return True
    return False


def test_green_feature_request_is_a_manifest_enhancement(tmp_path):
    """ORCH-502: the greenfield proof's feature request is a manifest-class
    enhancement with no contract change -- never a file of the proof
    project's docs class. The design gives documentation to a ``docs``
    story the workflow feature never writes (ORCH-501), so a README request
    leaves the phase unable to reach next=done on any tree."""
    green = SC.load(SCRIPTS / "green.toml")
    opens = [row for phase in green.phases if phase.name == "feature"
             for row in phase.open]
    assert len(opens) == 1
    row = opens[0]
    assert row.act == "session"
    text = row.text
    assert text.startswith("/vsdd-factory:feature ")
    assert text.endswith(" intent=enhancement")
    request = text[len("/vsdd-factory:feature "):-len(" intent=enhancement")]
    # The docs class is read the way the product reads it, through
    # vsdd.state.detection.detect_values -- the reader init calls (as
    # test_detection_leaves_the_sample_commands_unset does): the recipe
    # gives the unconditional docs default of
    # py/vsdd/state/detection.py::_paths (VSA-17); a docs folder would
    # serve paths.docs too.
    from vsdd.state.detection import detect_values

    run_dir = tmp_path / "run"
    run_dir.mkdir()
    PJ.build("empty", run_dir)
    docs_class = detect_values(run_dir / "project")[0]["paths.docs"]
    assert "README.md" in docs_class and "CLAUDE.md" in docs_class
    # No word of the request names a file of that class: the check comes
    # before the word-for-word equality, so it is the guard (a break that
    # keeps the wording but not the manifest class turns red here).
    assert not _names_doc_file(request, docs_class)
    # The same predicate flags the sentence ORCH-502 measured (it names the
    # README without the extension) and spares the ruled sentence.
    assert _names_doc_file("Say in the README which functions the package"
                           " offers", docs_class)
    # The request between the prefix and the suffix, word for word (the
    # orchestrating session's ruling on ORCH-502).
    assert text == ("/vsdd-factory:feature Set the project homepage in "
                    "pyproject.toml to https://example.org/tally"
                    " intent=enhancement")


def test_green_finish_reply_states_the_approvals():
    """ORCH-507: the phase build's ``finish`` reply names the product-owner
    pass and the checkpoint and states their approval outright, so the
    brief session never ends its turn on a question the script cannot
    answer."""
    green = SC.load(SCRIPTS / "green.toml")
    build = [phase for phase in green.phases if phase.name == "build"]
    assert len(build) == 1
    assert [row.id for row in build[0].open] == [
        "setup", "extended", "offers", "brief", "finish", "drive-open"]
    finish = build[0].open[4]
    assert finish.act == "reply"
    assert "product-owner pass" in finish.text
    assert "checkpoint" in finish.text
    assert finish.text == (
        "The notes answer every section and the draft is ready: finish the"
        " brief, run the product-owner pass and the checkpoint without"
        " asking again.")
    assert [str(condition) for condition in finish.expect] == [
        "{'kind': 'open', 'name': 'brief'}"]


def test_shipped_scripts_data_form(tmp_path):
    """E11: the shipped scripts are data a test reads, not files a count
    pins: five scripts, each loads from its own path."""
    names = sorted(path.stem for path in SCRIPTS.glob("*.toml"))
    assert names == ["brown-bare", "brown-hub", "brown-import", "brown-ingest",
                     "green"]
    for name in names:
        data = tomllib.loads((SCRIPTS / f"{name}.toml").read_text(encoding="utf-8"))
        assert data["proof"] == name
