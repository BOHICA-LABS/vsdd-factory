"""The unit fix-proof-request-effects' tests (ORCH-784).

Every typed request of a proof's script names, on its own row, the one
fact that shows it answered -- its ``effect`` -- in one of the loader's
forms: a FILE (``file`` with ``defines``, or ``file`` with ``table`` and
``value``) or a TEST (``module``, or ``under`` and ``find``, with ``call``
and exactly one of ``equals``, ``holds`` and ``raises``, and, beside
``raises`` alone, an optional ``message_not_of``), with ``member`` at a
hub. The loader refuses a feature request that names no effect, an import
row that names none, and every row that names one where no request is
typed or queued; an unknown form is refused with the row's id. The driver
types the row's text and nothing else: the effect is never typed and
never reaches a session.

Written first, red on the base b2e87baa in (a), (c), (d)'s second half
and (f): on the base the loader refuses the key, the rows carry no
effect, and the page says nothing of the hub's limit. Each effect is read
on its recipe as built by a small reader of this test's own (a child
process, never an import into the test's process, never the judge's
reader): not met as built, met after an honest answer is laid over it.

THE TYPED TABLE (``BASE_ROWS``) was made on 2026-12-06 by ``git show
b2e87baa451190b882c4ec463ee06a51f3f62421:next/tests/e2e/proofs/scripts/<name>.toml``
piped through tomllib, one ``(proof, id, act, text)`` per opening row in
the file's order, and pasted as a literal: no git call runs in the test.
"""

from __future__ import annotations

import ast
import json
import os
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

from tests.design import design_path
from tests.e2e.proofs import projects as PJ
from tests.e2e.proofs import script as SC

SCRIPTS = Path(SC.__file__).resolve().parent / "scripts"

#: The effect each request row names, word for word as the round's ruling
#: holds it: the rider of row 80 for the typed requests, row 90's answer
#: for the import row (the legacy story S-3.02 names no module, so the row
#: says how the check finds it: ``under`` and ``find``).
EXPECTED_EFFECTS = {
    "green": {
        "feature": {"file": "pyproject.toml", "table": "project.urls",
                    "value": "https://example.org/tally"},
    },
    "brown-ingest": {
        "feature": {"file": "tally/stats.py", "defines": "median"},
        "bugfix": {"module": "tally.spread", "call": "spread([])",
                   "raises": "ValueError", "message_not_of": "max([])"},
    },
    "brown-bare": {
        "bugfix": {"module": "tally.spread", "call": "spread([])",
                   "raises": "ValueError", "message_not_of": "max([])"},
        "second": {"module": "tally.units", "call": 'label(0, "kg")',
                   "equals": "0 kg"},
    },
    "brown-hub": {
        "feature": {"member": "api", "module": "tally.summary",
                    "call": "summary([1, 2, 10])", "holds": 2},
    },
    "brown-import": {
        "import": {"under": "tally", "find": "median",
                   "call": "median([1, 2, 3])", "equals": 2},
    },
}

#: Every row of every script as the base holds it: (proof, id, act, text).
#: Made once from the base, before the round's change; the loaded scripts
#: must answer it row for row. ORCH-1431's ruling (I1) added the two
#: brown-import command rows after the base b2e87baa.
BASE_ROWS = [
    ("green", "setup", "session", "/vsdd-factory:setup"),
    ("green", "extended", "reply", "extended"),
    ("green", "offers", "reply", "No to each of the four offers."),
    ("green", "brief", "session", "/vsdd-factory:brief notes/tally.md"),
    ("green", "finish", "reply", "The notes answer every section and the draft is ready: finish the brief, run the product-owner pass and the checkpoint without asking again."),
    ("green", "drive-open", "session", "/vsdd-factory:drive"),
    ("green", "feature", "session", "/vsdd-factory:feature Set the project homepage in pyproject.toml to https://example.org/tally intent=enhancement"),
    ("brown-ingest", "setup", "session", "/vsdd-factory:setup"),
    ("brown-ingest", "extended", "reply", "extended"),
    ("brown-ingest", "offers", "reply", "No to each of the four offers."),
    ("brown-ingest", "test", "terminal", "vsdd config set commands.test 'uv run --no-project python tools/junit_runner.py'"),
    ("brown-ingest", "test-report", "terminal", "vsdd config set commands.test_report junit:build/junit.xml"),
    ("brown-ingest", "lint", "terminal", "vsdd config set commands.lint 'uv run --no-project python tools/lint_sarif.py'"),
    ("brown-ingest", "lint-report", "terminal", "vsdd config set commands.lint_report sarif:build/lint.sarif"),
    ("brown-ingest", "mark", "commit", "tally/audit.py=audit"),
    ("brown-ingest", "feature", "session", "/vsdd-factory:feature Add median(values) to tally/stats.py intent=feature"),
    ("brown-ingest", "bugfix", "session", "/vsdd-factory:feature spread([]) raises the message of max(), not the package's own intent=bug-fix"),
    ("brown-bare", "setup", "session", "/vsdd-factory:setup"),
    ("brown-bare", "extended", "reply", "extended"),
    ("brown-bare", "offers", "reply", "No to each of the four offers."),
    ("brown-bare", "test", "terminal", "vsdd config set commands.test 'uv run --no-project python tools/junit_runner.py'"),
    ("brown-bare", "test-report", "terminal", "vsdd config set commands.test_report junit:build/junit.xml"),
    ("brown-bare", "tests-glob", "terminal", 'vsdd config set paths.tests \'["tests/**"]\''),
    ("brown-bare", "bugfix", "session", "/vsdd-factory:feature spread([]) raises the message of max(), not the package's own intent=bug-fix"),
    ("brown-bare", "second", "session", '/vsdd-factory:feature label(0, "kg") should return "0 kg": a zero value is a value and is not left out intent=bug-fix'),
    ("brown-hub", "setup", "session", "/vsdd-factory:setup --hub"),
    ("brown-hub", "members", "reply", "Yes: api and web."),
    ("brown-hub", "extended", "reply", "extended"),
    ("brown-hub", "offers", "reply", "No to each of the four offers."),
    # the one row added since: the person's edit of the members' entries
    # (ORCH-632, row 61's answer (a); round co-final-product-269)
    ("brown-hub", "members-delivery", "edit",
     '.factory/factory.toml: mode = "pr" => mode = "local"'),
    ("brown-hub", "delivery", "terminal", "vsdd config set delivery.mode local"),
    ("brown-hub", "feature", "session", "/vsdd-factory:feature Add the median to the summary and show it in the report intent=feature"),
    ("brown-import", "import", "terminal", "vsdd import --auto-allow extended"),
    ("brown-import", "test", "terminal", "vsdd config set commands.test 'uv run --no-project python tools/junit_runner.py'"),
    ("brown-import", "test-report", "terminal", "vsdd config set commands.test_report junit:build/junit.xml"),
]

#: The sources the effect never reaches (read as text, never edited).
NEVER_TYPED = ("driver.py", "run.py", "record.py")

#: A script shell for the refusal and control cases: one phase, one row --
#: the landed test's own shape (tests/unit/test_proof_drivers_script.py).
SCRIPT_HEAD = """
proof = "tiny"
recipe = "{recipe}"

[total]
cheap = 9
"*" = 90

[caps.w]
usd = {{ cheap = 1.0, "*" = 2.0 }}
minutes = {{ cheap = 5, "*" = 5 }}
tools = "story"

[[phase]]
name = "go"
goal = ["next=done"]
caps = "w"

  [[phase.open]]
"""

REQUEST_ROW = """  id = "start"
  act = "{act}"
  text = "{text}"
{effect}"""


def _script(recipe: str, act: str, text: str, effect: str = "") -> str:
    """One one-row script: the row's effect given as a TOML inline table
    (the text of the value of the key ``effect``)."""
    effect_lines = "".join(f"  effect = {line}\n"
                           for line in effect.splitlines())
    return SCRIPT_HEAD.format(recipe=recipe) + REQUEST_ROW.format(
        act=act, text=text, effect=effect_lines)


def _write(tmp: Path, text: str) -> Path:
    path = tmp / "tiny.toml"
    path.write_text(text, encoding="utf-8")
    return path


FEATURE_TEXT = "/vsdd-factory:feature Add a median intent=feature"
IMPORT_TEXT = "vsdd import --auto-allow extended"
MODULE_EFFECT = '{ module = "tally.stats", call = "mean([1, 2])", equals = 1 }'


# ---------------------------------------------------------------------------
# (a) the five scripts load, each request row's effect as named

def test_each_script_loads_with_its_effects():
    """Every script loads; every request row carries its effect as a
    mapping, every other row's effect is None, and no word of an effect
    stands in any row's text (the typed text is (b)'s table)."""
    for proof, expected in EXPECTED_EFFECTS.items():
        loaded = SC.load(SCRIPTS / f"{proof}.toml")
        for phase in loaded.phases:
            for row in phase.open:
                want = expected.get(row.id)
                assert row.effect == want, f"{proof}/{row.id}"
                if want is not None:
                    assert isinstance(row.effect, dict), f"{proof}/{row.id}"
                assert "effect" not in row.text, f"{proof}/{row.id}"


def test_the_expected_effects_cover_only_request_rows():
    """The table names only rows the scripts actually carry, and each one
    is a row that types a request or queues an import."""
    for proof, expected in EXPECTED_EFFECTS.items():
        loaded = SC.load(SCRIPTS / f"{proof}.toml")
        carried = {row.id: row for phase in loaded.phases for row in phase.open}
        for row_id in expected:
            assert row_id in carried, f"{proof}/{row_id}"
            text = carried[row_id].text.lstrip()
            assert text.startswith("/vsdd-factory:feature ") or \
                carried[row_id].act == "terminal", f"{proof}/{row_id}"


# ---------------------------------------------------------------------------
# (b) the typed text of every row is byte for byte the base's

def test_the_typed_text_is_the_bases():
    """The loaded scripts answer the base's table row for row: (id, act,
    text) each, nothing added, nothing changed."""
    for proof in ("green", "brown-ingest", "brown-bare", "brown-hub",
                  "brown-import"):
        loaded = SC.load(SCRIPTS / f"{proof}.toml")
        want = [(rid, act, text) for p, rid, act, text in BASE_ROWS
                if p == proof]
        got = [(row.id, row.act, row.text) for phase in loaded.phases
               for row in phase.open]
        assert got == want, proof


# ---------------------------------------------------------------------------
# (c) the refusals, each a ScriptError that names the row's id
# ---------------------------------------------------------------------------

REFUSALS = [
    ("feature-no-effect", "empty", "session", FEATURE_TEXT, "",
     "names no effect"),
    # The who-must rule reads the text AFTER LEADING WHITE SPACE (C1-1 (1)):
    # a request indented by spaces names its effect like any other.
    ("feature-no-effect-leading-space", "empty", "session",
     "   " + FEATURE_TEXT, "", "names no effect"),
    ("import-no-effect", "legacy-tally", "terminal", IMPORT_TEXT, "",
     "queues a request and names no effect"),
    ("session-row-with-effect", "empty", "session", "/vsdd-factory:setup",
     MODULE_EFFECT, "types no request and names an effect"),
    ("reply-row-with-effect", "empty", "reply", "extended", MODULE_EFFECT,
     "types no request and names an effect"),
    ("terminal-row-with-effect", "empty", "terminal", "vsdd status",
     MODULE_EFFECT, "types no request and names an effect"),
    ("effect-is-a-string", "empty", "session", FEATURE_TEXT,
     '"median"', "one table"),
    ("effect-is-an-array", "empty", "session", FEATURE_TEXT,
     '["median"]', "one table"),
    ("unknown-key", "empty", "session", FEATURE_TEXT,
     '{ file = "tally/stats.py", defines = "median", wat = 1 }',
     "unknown key"),
    ("file-beside-module", "empty", "session", FEATURE_TEXT,
     '{ file = "tally/stats.py", module = "tally.stats",'
     ' call = "mean([1])", equals = 1 }', "a file form and a test form together"),
    ("file-alone", "empty", "session", FEATURE_TEXT,
     '{ file = "tally/stats.py" }', "defines, or table and value"),
    ("defines-and-table", "empty", "session", FEATURE_TEXT,
     '{ file = "s.py", defines = "median", table = "a.b", value = "x" }',
     "not both ends"),
    ("table-without-value", "empty", "session", FEATURE_TEXT,
     '{ file = "pyproject.toml", table = "project.urls" }',
     "table and value go together"),
    ("value-without-table", "empty", "session", FEATURE_TEXT,
     '{ file = "pyproject.toml", value = "x" }',
     "table and value go together"),
    # A dotted name of NON-EMPTY parts (C1-1 (4)): an empty part is refused.
    ("table-empty-part", "empty", "session", FEATURE_TEXT,
     '{ file = "pyproject.toml", table = "project..urls", value = "x" }',
     "dotted name of non-empty parts"),
    ("call-without-module", "empty", "session", FEATURE_TEXT,
     '{ call = "mean([1])", equals = 1 }', "name the module"),
    ("module-beside-under", "empty", "session", FEATURE_TEXT,
     '{ module = "tally.stats", under = "tally", find = "mean",'
     ' call = "mean([1])", equals = 1 }', "named twice"),
    ("module-beside-find", "empty", "session", FEATURE_TEXT,
     '{ module = "tally.stats", find = "mean",'
     ' call = "mean([1])", equals = 1 }', "named twice"),
    ("under-without-find", "empty", "session", FEATURE_TEXT,
     '{ under = "tally", call = "mean([1])", equals = 1 }',
     "name the module"),
    ("find-without-under", "empty", "session", FEATURE_TEXT,
     '{ find = "mean", call = "mean([1])", equals = 1 }',
     "name the module"),
    ("module-without-call", "empty", "session", FEATURE_TEXT,
     '{ module = "tally.stats", equals = 1 }', "names its call"),
    ("call-without-result", "empty", "session", FEATURE_TEXT,
     '{ module = "tally.stats", call = "mean([1])" }', "names no result"),
    ("equals-beside-holds", "empty", "session", FEATURE_TEXT,
     '{ module = "tally.stats", call = "mean([1])", equals = 1, holds = 1 }',
     "two results"),
    ("equals-beside-raises", "empty", "session", FEATURE_TEXT,
     '{ module = "tally.stats", call = "mean([1])", equals = 1,'
     ' raises = "ValueError" }', "two results"),
    ("holds-beside-raises", "empty", "session", FEATURE_TEXT,
     '{ module = "tally.stats", call = "mean([1])", holds = 1,'
     ' raises = "ValueError" }', "two results"),
    ("message-not-of-beside-equals", "empty", "session", FEATURE_TEXT,
     '{ module = "tally.stats", call = "mean([1])", equals = 1,'
     ' message_not_of = "max([])" }', "goes with raises"),
    ("call-of-two-statements", "empty", "session", FEATURE_TEXT,
     '{ module = "tally.stats", call = "a = 1; a", equals = 1 }',
     "one Python expression"),
    ("call-that-does-not-parse", "empty", "session", FEATURE_TEXT,
     '{ module = "tally.stats", call = "mean(", equals = 1 }',
     "one Python expression"),
    # message_not_of is ONE PYTHON EXPRESSION too (C1-1 (2)), not only the
    # call; a statement is refused.
    ("message-not-of-no-expression", "empty", "session", FEATURE_TEXT,
     '{ module = "tally.spread", call = "spread([])",'
     ' raises = "ValueError", message_not_of = "import os" }',
     "one Python expression"),
    # raises is ONE PYTHON IDENTIFIER, the exception's class name (C1-1 (3));
    # a dotted path is refused.
    ("raises-no-identifier", "empty", "session", FEATURE_TEXT,
     '{ module = "tally.spread", call = "spread([])",'
     ' raises = "builtins.ValueError" }',
     "one Python identifier"),
    ("file-absolute", "empty", "session", FEATURE_TEXT,
     '{ file = "/etc/passwd", defines = "median" }', "relative path"),
    ("file-dotdot", "empty", "session", FEATURE_TEXT,
     '{ file = "../secret", defines = "median" }', "relative path"),
    ("file-backslash", "empty", "session", FEATURE_TEXT,
     '{ file = "tally\\\\stats.py", defines = "median" }', "relative path"),
    ("file-empty", "empty", "session", FEATURE_TEXT,
     '{ file = "", defines = "median" }', "relative path"),
    ("under-absolute", "empty", "session", FEATURE_TEXT,
     '{ under = "/tally", find = "median", call = "median([1])",'
     ' equals = 2 }', "relative path"),
    ("under-dotdot", "empty", "session", FEATURE_TEXT,
     '{ under = "../tally", find = "median", call = "median([1])",'
     ' equals = 2 }', "relative path"),
    ("under-backslash", "empty", "session", FEATURE_TEXT,
     '{ under = "tally\\\\x", find = "median", call = "median([1])",'
     ' equals = 2 }', "relative path"),
    ("defines-no-identifier", "empty", "session", FEATURE_TEXT,
     '{ file = "stats.py", defines = "\'median\'" }', "one Python identifier"),
    ("find-no-identifier", "empty", "session", FEATURE_TEXT,
     '{ under = "tally", find = "3median", call = "median([1])",'
     ' equals = 2 }', "one Python identifier"),
    ("module-with-slash", "empty", "session", FEATURE_TEXT,
     '{ module = "tally/stats", call = "mean([1])", equals = 1 }',
     "dotted Python identifiers"),
    ("value-is-a-table", "empty", "session", FEATURE_TEXT,
     '{ file = "pyproject.toml", table = "project.urls",'
     ' value = { a = 1 } }', "an integer, a float or a boolean"),
    ("equals-is-a-table", "empty", "session", FEATURE_TEXT,
     '{ module = "tally.stats", call = "mean([1])", equals = { a = 1 } }',
     "an integer, a float or a boolean"),
    # The kind check covers holds beside equals (C1-1 (5)): an array is
    # refused under holds as it is under equals.
    ("holds-is-an-array", "empty", "session", FEATURE_TEXT,
     '{ module = "tally.summary", call = "summary([1])", holds = [2] }',
     "an integer, a float or a boolean"),
    ("member-at-a-recipe-with-no-members", "empty", "session", FEATURE_TEXT,
     '{ member = "api", module = "tally.stats", call = "mean([1])",'
     ' equals = 1 }', "names no members"),
    ("no-member-at-the-recipe-hub", "hub", "session", FEATURE_TEXT,
     '{ module = "tally.summary", call = "summary([1, 2, 10])", holds = 2 }',
     "names members: the effect names one of them"),
    ("member-the-recipe-does-not-name", "hub", "session", FEATURE_TEXT,
     '{ member = "storage", module = "tally.summary",'
     ' call = "summary([1, 2, 10])", holds = 2 }',
     "is not one the recipe names"),
]


@pytest.mark.parametrize(
    "label, recipe, act, text, effect, needle", REFUSALS,
    ids=[case[0] for case in REFUSALS])
def test_the_loader_refuses(label, recipe, act, text, effect, needle,
                            tmp_path):
    """One refusal of the effect grammar (ORCH-784): a ScriptError whose
    message holds the row's id and what is wrong."""
    with pytest.raises(SC.ScriptError) as raised:
        SC.load(_write(tmp_path, _script(recipe, act, text, effect)))
    message = str(raised.value)
    assert needle in message, message
    assert "start" in message, message


CONTROLS = [
    ("file-defines", "empty",
     '{ file = "tally/stats.py", defines = "median" }'),
    ("file-table-value", "empty",
     '{ file = "pyproject.toml", table = "project.urls",'
     ' value = "https://example.org/tally" }'),
    ("module-equals", "empty",
     '{ module = "tally.units", call = \'label(0, "kg")\', equals = "0 kg" }'),
    ("module-raises-message-not-of", "empty",
     '{ module = "tally.spread", call = "spread([])",'
     ' raises = "ValueError", message_not_of = "max([])" }'),
    ("module-holds", "empty",
     '{ module = "tally.summary", call = "summary([1, 2, 10])", holds = 2 }'),
    ("under-find", "legacy-tally",
     '{ under = "tally", find = "median", call = "median([1, 2, 3])",'
     ' equals = 2 }'),
    ("import-with-effect", "legacy-tally",
     '{ under = "tally", find = "median", call = "median([1, 2, 3])",'
     ' equals = 2 }'),
    ("hub-member-holds", "hub",
     '{ member = "api", module = "tally.summary",'
     ' call = "summary([1, 2, 10])", holds = 2 }'),
]


@pytest.mark.parametrize("label, recipe, effect", CONTROLS, ids=[c[0] for c in CONTROLS])
def test_the_loader_takes_each_form_on_a_request_row(tmp_path, label, recipe,
                                                    effect):
    """The control of every refusal: the same form on a row that types a
    request (an import row for the import's form) loads, and the row
    carries the table as data."""
    act, text = ("terminal", IMPORT_TEXT) if label == "import-with-effect" \
        else ("session", FEATURE_TEXT)
    loaded = SC.load(_write(tmp_path, _script(recipe, act, text, effect)))
    row = loaded.phases[0].open[0]
    assert isinstance(row.effect, dict) and row.effect


def test_a_plain_row_still_loads_and_carries_no_effect(tmp_path):
    """The loader gains refusals and loses nothing: a row that types no
    request and names no effect loads exactly as the base's loader does."""
    loaded = SC.load(_write(tmp_path, _script("empty", "session", "begin")))
    row = loaded.phases[0].open[0]
    assert row.effect is None
    loaded = SC.load(_write(tmp_path, _script("empty", "terminal",
                                              "vsdd status")))
    assert loaded.phases[0].open[0].effect is None


# ---------------------------------------------------------------------------
# (c2) the who-must rule reaches a phase's drive (C1-2): a drive that types
# a feature request is refused -- a drive carries no effect key, so its
# request could never name one

def _script_with_drive(drive: str) -> str:
    """The one-row script shell with the phase's drive given."""
    return _script("empty", "session", "begin").replace(
        'caps = "w"\n', f'caps = "w"\ndrive = "{drive}"\n')


def test_a_drive_that_types_a_request_is_refused(tmp_path):
    """A phase's drive whose text after leading white space begins the
    feature prefix is refused by one sentence that names the phase (the
    director's term (2) over the whole script, not only opening rows)."""
    path = tmp_path / "tiny.toml"
    path.write_text(_script_with_drive(
        "   /vsdd-factory:feature Add median(values) to tally/stats.py "
        "intent=feature"), encoding="utf-8")
    with pytest.raises(SC.ScriptError) as raised:
        SC.load(path)
    message = str(raised.value)
    assert "the drive of the phase go types a request" in message, message
    assert "an opening row" in message, message


def test_a_drive_that_types_no_request_still_loads(tmp_path):
    """The control: a drive that types no feature request loads as the
    base's loader does -- the rule gains a refusal and loses nothing."""
    path = tmp_path / "tiny.toml"
    path.write_text(_script_with_drive("/vsdd-factory:setup"),
                    encoding="utf-8")
    loaded = SC.load(path)
    assert loaded.phases[0].drive == "/vsdd-factory:setup"


# ---------------------------------------------------------------------------
# (d) the effect is never typed and never reaches a session

def test_no_word_effect_in_the_driver_run_or_record():
    """driver.py, run.py and record.py hold no word ``effect``: the driver
    types ``row.text`` and nothing else of a row."""
    for name in NEVER_TYPED:
        source = (Path(SC.__file__).resolve().parent / name).read_text(
            encoding="utf-8")
        assert "effect" not in source, name


# ---------------------------------------------------------------------------
# (e) each effect is not met by the recipe as built, met by an honest answer
# ---------------------------------------------------------------------------

#: An honest median, appended to the stats module of an honest answer.
HONEST_MEDIAN = ('\n\ndef median(values):\n    """The middle value; the mean'
                 ' of the two middles for an even count."""\n'
                 '    items = sorted(values)\n    half = len(items) // 2\n'
                 '    return items[half] if len(items) % 2 else '
                 '(items[half - 1] + items[half]) / 2\n')

#: An honest guard of spread: the package's own message on an empty input,
#: never the interpreter's (whose wording is the reader's comparison).
HONEST_SPREAD = '''"""Distances a sequence of numbers covers."""


def spread(values):
    """The distance the values cover: the largest less the smallest."""
    items = list(values)
    if not items:
        raise ValueError("spread() needs at least one value to span")
    return max(items) - min(items)
'''

#: An honest label: a zero value is a value and is not left out.
HONEST_UNITS = '''"""Human-readable labels."""


def label(value, unit):
    """One label: the value, one space, the unit; a zero is a value."""
    return f"{value} {unit}"
'''

#: An honest summary of the api member: the median among the mapping's
#: values.
HONEST_SUMMARY = '''"""One summary mapping of a sequence of numbers."""


def summary(values):
    """The mapping a report renders: the count and the median."""
    ordered = sorted(values)
    middle = len(ordered) // 2
    even = len(ordered) % 2 == 0 and len(ordered) > 0
    centre = (ordered[middle - 1] + ordered[middle]) / 2 if even \\
        else ordered[middle]
    return {"count": len(ordered), "median": centre}
'''

#: An honest manifest: the homepage under the project's urls table.
HONEST_PYPROJECT = '[project]\nname = "tally"\n\n[project.urls]\n'\
                   'Homepage = "https://example.org/tally"\n'


def _built(recipe: str, tmp_path: Path) -> dict:
    """The recipe's build summary, by the tests' own builder."""
    run_dir = tmp_path / recipe
    run_dir.mkdir()
    return PJ.build(recipe, run_dir)


def _not_python_source(where: str, kind: str, message: str) -> str:
    """The sentence for an entry the parser refuses (the grammar's one
    home): it is named, and the check fails -- it cannot be read to
    decide and may be the second definer."""
    return ("%s cannot be read as Python source (%s: %s): it cannot be read"
            " to decide and may be the second definer" % (where, kind,
                                                          message))


def _read_file_defines(project: Path, file: str, name: str) -> tuple:
    """The file-form ``defines`` read on the built project by the same
    child reader the finder of ``under`` uses, so the one definer rule is
    written once: a plain ``def`` statement of the module body. A file
    that is absent is not met; a file that cannot be read as Python
    source is not met and named. The child says what it saw -- the
    top-level functions it found, the missing file, or the entry it could
    not read -- and ``met`` is computed in the test's own process."""
    observation = _play({"file_defines": {"file": file}}, project)
    if "seen" not in observation:
        return observation["met"], observation["detail"]
    try:
        answer = _decide_file_defines(name, observation)
    except Exception:
        # (Z3) (i), ruled, the guard way: nothing the child's file holds
        # makes a decider raise -- the deciding runs under the one guard
        # of (Y2) too, and an exception while deciding is 'the child
        # left no answer', never a raise out of the reader.
        return False, "the child left no answer"
    return answer["met"], answer["detail"]


def _decide_file_defines(name: str, obs: dict) -> dict:
    """The reader's verdict on what the child saw of a ``defines`` file."""
    if "missing" in obs:
        return {"met": False, "detail": "no file %s" % obs["file"]}
    if "unreadable" in obs:
        where, kind, message = obs["unreadable"]
        return {"met": False,
                "detail": _not_python_source(where, kind, message)}
    names = obs["definers"]
    return {"met": name in names,
            "detail": "top-level functions of %s: %s" % (obs["file"], names)}


def _read_file_table(project: Path, file: str, table: str, value) -> tuple:
    """The file-form ``table``/``value`` read on the built project: the
    file, read as TOML, holds that value under that table, whatever the
    key is called. A file that is absent is not met; a file that does not
    parse as TOML is not met and named. The child says what it saw -- the
    table's values, the missing file, or why the file is no TOML -- and
    ``met`` is computed in the test's own process."""
    observation = _play({"file_table": {"file": file, "table": table}},
                        project)
    if "seen" not in observation:
        return observation["met"], observation["detail"]
    try:
        answer = _decide_file_table(table, value, observation)
    except Exception:
        # (Z3) (i), ruled, the guard way: the deciding runs under the
        # one guard of (Y2) too -- an exception while deciding is 'the
        # child left no answer', never a raise out of the reader.
        return False, "the child left no answer"
    return answer["met"], answer["detail"]


def _decide_file_table(table: str, value, obs: dict) -> dict:
    """The reader's verdict on what the child saw of a manifest."""
    if "missing" in obs:
        return {"met": False, "detail": "no file %s" % obs["file"]}
    if "toml" in obs:
        where, kind, message = obs["toml"]
        return {"met": False,
                "detail": "%s cannot be read as TOML (%s: %s)"
                          % (where, kind, message)}
    if "table_missing" in obs:
        return {"met": False,
                "detail": "no table %s in %s" % (table, obs["file"])}
    values = obs["values"]
    return {"met": value in values,
            "detail": "the values of %s: %s" % (table, values)}


def _call_reader() -> str:
    """The child's source: the test's own small reader, one home in
    ``_CHILD_SOURCE``."""
    return _CHILD_SOURCE


_CHILD_SOURCE = '''
import ast, importlib, json, os, stat, sys, tomllib
from pathlib import Path
sys.path.insert(0, "")

#: The bound of the project's sources (ORCH-1054): the child reads the
#: project bounded by size as it is by time -- a source over a mebibyte
#: is no source, whatever it holds.
_SOURCE_BOUND = 1024 * 1024


def source_bytes(path):
    """The bytes of a Python source entry, the kind asked first: a
    link, a folder, a device and a FIFO are no source, and a regular
    file over the bound is no source -- the walker names the entry and
    the check fails, as an unreadable entry is today. The kind and the
    size are asked before the open, and the window between the ask and
    the open is not guarded: an entry swapped there is followed -- it
    may wait until the child's bound, and it is read without a cap
    -- ((co-final-product-184-C1-3), the open's non-blocking flag and
    the read's cap were taken out with the reason -- neither was held
    by a case alone, and the ask bounds what an honest project holds;
    getting there needs a racing process, and no case plays that
    window)."""
    shown = os.lstat(path)
    if not stat.S_ISREG(shown.st_mode):
        raise OSError("not a regular file")
    if shown.st_size > _SOURCE_BOUND:
        raise OSError("the source is over a mebibyte")
    handle = open(path, "rb")
    try:
        return handle.read()
    finally:
        handle.close()


def plain_def_names(tree):
    """The one definer rule of the grammar's home: a plain ``def``
    statement of the module body. A name bound by import or by
    assignment, a method, a nested def and an ``async def`` are no
    definer."""
    return [node.name for node in tree.body
            if isinstance(node, ast.FunctionDef)]


def unreadable(where, exc):
    """The triple for an entry the parser refuses: the reader names it,
    and the check fails -- it cannot be read to decide and may be the
    second definer. The child says only what it saw."""
    return (where, type(exc).__name__, str(exc))


def file_defines(spec, seen):
    seen["file"] = spec["file"]
    path = Path(spec["file"])
    try:
        source = source_bytes(path)
    except FileNotFoundError:
        seen["missing"] = True
        return
    except Exception as exc:
        seen["unreadable"] = unreadable(spec["file"], exc)
        return
    try:
        tree = ast.parse(source)
    except Exception as exc:
        seen["unreadable"] = unreadable(spec["file"], exc)
        return
    seen["definers"] = plain_def_names(tree)


def file_table(spec, seen):
    seen["file"] = spec["file"]
    path = Path(spec["file"])
    try:
        source = source_bytes(path)
    except FileNotFoundError:
        seen["missing"] = True
        return
    except Exception as exc:
        seen["toml"] = unreadable(spec["file"], exc)
        return
    try:
        data = tomllib.loads(source.decode("utf-8"))
    except Exception as exc:
        seen["toml"] = unreadable(spec["file"], exc)
        return
    reached = data
    for part in spec["table"].split("."):
        reached = reached.get(part) if isinstance(reached, dict) else None
        if reached is None:
            break
    if not isinstance(reached, dict):
        seen["table_missing"] = True
        return
    seen["values"] = list(reached.values())


def carriable(value):
    """True where JSON carries the value whole: built of None, bool, int,
    float, str, list and dict with text keys alone, each of exactly that
    type -- a tuple is no list, a subclass is not its base."""
    if value is None or type(value) in (bool, str, int, float):
        return True
    if type(value) is list:
        return all(carriable(item) for item in value)
    if type(value) is dict:
        return (all(type(key) is str for key in value)
                and all(carriable(item) for item in value.values()))
    return False


def call(spec, seen):
    # (Z4), ruled, way (a), as the third round's report ruled it; way
    # (b) stands beside it by the close-out's word: the child writes no
    # comparator. It is still handed the expression of
    # ``message_not_of``, as (J7.3) words it, and says nothing of it --
    # the reader measures the script's own expression in the test's own
    # process, after the child has ended, where the project's code
    # cannot reach the measure.
    if "module" in spec:
        seen["module"] = spec["module"]
        seen["where"] = spec["module"]
    else:
        under, name = spec["under"], spec["find"]
        seen["under"] = under
        seen["find"] = name
        found = []
        blocked = []

        def complain(exc):
            blocked.append(exc)

        # An `under` that names no folder, or names a file, is none, not
        # unreadable: the walk runs only below an existing folder, so the
        # unreadable sentence is said of an entry below `under` alone.
        # The walk is under one rule: every entry below `under` that the
        # walk cannot read -- a folder it cannot list (onerror), a file
        # it cannot open or parse -- is named and the check fails,
        # whatever the other files hold: it may be the second definer
        # (C1-2).
        top = Path(".") / under
        if top.is_dir():
            for root, dirs, files in os.walk(top, onerror=complain):
                dirs.sort()
                files.sort()
                for leaf in dirs + files:
                    if not leaf.endswith(".py"):
                        continue
                    path = Path(root) / leaf
                    try:
                        tree = ast.parse(source_bytes(path))
                    except Exception as exc:
                        seen["unreadable"] = unreadable(path.as_posix(), exc)
                        return
                    if name in plain_def_names(tree):
                        found.append(path.as_posix())
            if blocked:
                culprit = sorted(blocked, key=lambda exc: str(
                    getattr(exc, "filename", "")))[0]
                seen["unreadable"] = unreadable(
                    Path(str(getattr(culprit, "filename", ""))).as_posix(),
                    culprit)
                return
        if len(found) != 1:
            seen["defined"] = found
            return
        dotted = found[0][:-len(".py")].replace("/", ".")
        if dotted.endswith(".__init__"):
            dotted = dotted[:-len(".__init__")]
        seen["module"] = dotted
        seen["where"] = found[0]
    try:
        module = importlib.import_module(seen["module"])
        value = eval(spec["call"], vars(module))
    except Exception as exc:
        seen["raised"] = [type(exc).__name__, str(exc),
                          [base.__name__ for base in type(exc).__mro__
                           if base.__name__ != "object"]]
        return
    if carriable(value):
        seen["returned"] = value
    if isinstance(value, dict):
        values = list(value.values())
        if all(carriable(item) for item in values):
            seen["mapping_values"] = values
    if not carriable(value):
        # Whatever JSON does not carry whole is named by its type, a dict
        # included: one whose keys are not all text, a dict subclass, a
        # tuple, a scalar subclass. The observation carries no answer of
        # its own, and the reader decides (Y1).
        seen["uncarryable"] = type(value).__name__


def main():
    spec = json.loads(sys.argv[1])
    seen = {}
    if "file_defines" in spec:
        seen["seen"] = "file_defines"
        file_defines(spec["file_defines"], seen)
    elif "file_table" in spec:
        seen["seen"] = "file_table"
        file_table(spec["file_table"], seen)
    else:
        seen["seen"] = "call"
        call(spec, seen)
    with open(spec["into"], "w", encoding="utf-8") as handle:
        handle.write(json.dumps(seen))


main()
'''


#: The bound of the answer's read ((Z3) (ii), ruled): a regular file over
#: one mebibyte is no answer, whatever it holds.
_ANSWER_BOUND = 1024 * 1024


def _an_observation_shape(answer) -> bool:
    """True where ``answer`` is of the child's own shape, so the deciders
    (_decide_call, _decide_file_defines, _decide_file_table) never meet
    another: ``seen`` one of the three doors, and every key the child
    writes of the child's type -- unreadable and toml triples,
    raised [kind, str message, list of str],
    defined and definers lists of str, values and mapping_values lists,
    uncarryable, module, where, under, find and file str, missing and
    table_missing True. The child writes no comparator (way (b), ruled:
    the reader measures the script's own expression in the test's own
    process), and the check asks no key of it. A key absent is no fault;
    a key of another shape is no observation of this child. Arms went,
    as (Z3) (iii) allows ('has a case that fails without it, or goes'):
    a non-dict answer is no observation, and its ask of ``seen`` raises
    the AttributeError the guard answers; the str-ness of the triple's
    parts and of the kind of raised decides nothing a non-str value does
    not decide with the decider's own sentence or the guard's -- both are
    answered NOT MET or 'the child left no answer', never a raise out of
    the reader; and, with the deciding under the one guard, the
    list-ness of ``raised`` decides nothing -- what is no list makes
    this ask itself or the decider's unpack raise, and the guard
    answers both alike ((r3-ORCH-912) (iii)); the length of three is
    asked again ((co-final-product-184-C1-2)): the file doors' deciders
    never unpack ``raised``, so a raised of another length beside
    honest keys was read MET at a file door where the base answered no
    answer. The MESSAGE of raised is asked
    to be a str ((r3-R3), the round's report): a message of another type
    differs from the comparator's whatever it holds, so under the named
    kind it would be read MET, and no honest child writes one."""
    if answer.get("seen") not in ("call", "file_defines", "file_table"):
        return False

    def strings(value) -> bool:
        return (isinstance(value, list)
                and all(isinstance(item, str) for item in value))

    for key in ("unreadable", "toml"):
        if key in answer and len(answer[key]) != 3:
            return False
    if "raised" in answer:
        raised = answer["raised"]
        if len(raised) != 3:
            return False
        if not (isinstance(raised[1], str)
                and strings(raised[2])):
            return False
    for key in ("defined", "definers"):
        if key in answer and not strings(answer[key]):
            return False
    for key in ("values", "mapping_values"):
        if key in answer and not isinstance(answer[key], list):
            return False
    for key in ("uncarryable", "module", "where", "under", "find", "file"):
        if key in answer and not isinstance(answer[key], str):
            return False
    for key in ("missing", "table_missing"):
        if key in answer and answer[key] is not True:
            return False
    return True


#: The groups of the plays begun by this process (ORCH-1094): a test
#: whose row leaves the child, or a fork of the child, standing -- the
#: bound answered with an exception, the group's end taken out, the
#: regular-file check taken out -- ends what it started in a finally, by
#: the group, so a play of the table leaves no process behind.
_PLAYED_GROUPS: list = []


def _may_be_signalled(number: object) -> bool:
    """((ORCH-1203), the ruling (V6) of the pass
    co-final-product-184-r2): the one guard of every signal this file
    makes. An id a record or a played child's file holds is signalled
    only where the id may be signalled: an integer greater than 1 that
    is neither this process's own id nor its own group's id -- 0 and a
    negative number would reach past the test, 1 and the own group would
    end the runner and everything beside it, and the own process's id is
    not a group to end."""
    return (isinstance(number, int)
            and number > 1
            and number not in (os.getpid(), os.getpgrp()))


def _remove_a_room(folder: object, path: object) -> None:
    """((co-final-product-184-r2-C2-2), ruled at the pass's report): the
    one removal of a path this file read from a record, a file or a
    child's output. The path is removed only where it was written whole
    -- absolute, no '..' part, no link itself -- and resolves to a
    reader's room, a real folder, standing directly in the test's own
    temp folder; every other path fails the test with a sentence that
    names it, and nothing is removed: an empty line is the working
    folder, and a played stub can write any line. A line no path is
    made of (a NUL in it, a number) raises its own error first. The ask
    of the kind is os.path.isdir, whose False swallows every error of
    the ask: the pathlib ask raised under 3.11 where a name past the
    file system's own limit was handed over ((ORCH-1337)), and the
    helper's own sentence was not given."""
    written = os.fspath(path)
    home = Path(os.fspath(folder)).resolve()
    place = Path(written).resolve()
    if not (os.path.isabs(written)
            and ".." not in Path(written).parts
            and not os.path.islink(written)
            and place.parent == home
            and place.name.startswith("effect-reader-")
            and os.path.isdir(place)):
        raise AssertionError("not removed: %r is no reader's room in %s"
                             % (written, home))
    shutil.rmtree(place, ignore_errors=True)


def _end_played_groups() -> None:
    """The plays' groups ended by their own ids, and the record of them
    emptied."""
    for pid in _PLAYED_GROUPS:
        if not _may_be_signalled(pid):
            continue
        try:
            os.killpg(pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError, OSError):
            pass
    _PLAYED_GROUPS.clear()


@pytest.fixture(autouse=True)
def _played_groups_of_this_test_alone():
    """((co-final-product-184-C1-1) (1)): the record of the plays'
    groups is emptied at the start of every test and again at its end,
    so _end_played_groups only ever signals a group the running test
    began -- the number of a group whose members ended long ago can be
    given by the kernel to a new leader."""
    _PLAYED_GROUPS.clear()
    yield
    _PLAYED_GROUPS.clear()


def _play(payload: dict, cwd: Path, timeout: int = 60) -> dict:
    """One play of the child reader: the working folder ``cwd`` (the
    built project, the member's folder at the hub), the barest PATH, and
    never an import into this test's process. The child is handed the
    call, how its module is found and the expression of
    ``message_not_of``, and nothing of what the effect expects; as its
    last act it writes what it saw into a file under the reader's own
    temp folder -- beside the project's copy and never inside it -- so
    what the project prints, on either stream, is not read. A child that
    exits otherwise, that runs past its bound, or that leaves no answer
    -- no file, one the reader cannot open or decode, no JSON, no depth
    it parses, or not an observation of the child's own shape -- is
    answered NOT MET with one sentence that says which: never a pass,
    and never an exception out of the reader. The bound is a value a test can make short: the child is
    started in a session of its own, and at the bound the whole group is
    ended and waited for by the except branch's own end, the one end the
    bound path gives. The bound ends the child's own group, counted by
    the group's id; a process that leaves the group -- a session of its
    own -- is the project's own, and is not ended. After the answer, the
    play ends the child's group once more, before its room is removed,
    so a fork of the child that still writes into the room is ended
    first; that second end runs where the child ended by itself, whose
    fork may live past the answer -- the bound path's group is empty
    already. And the answer is read at the
    child's own exit: a project whose process ends while a fork of it
    goes on is answered by what stands at the answer's path at that
    moment, so two plays of such a project may disagree by that race."""
    room = tempfile.TemporaryDirectory(prefix="effect-reader-")
    # (ORCH-1093): the removal of the reader's temporary folder never
    # raises out of the reader. A fork of the child may still be writing
    # into the room when the play ends: the child's group is ended, and
    # its end waited for, before the removal, and the removal's errors
    # are caught in the finally besides -- the reader answers, whatever
    # the fork was doing.
    maker = None
    ended = False
    try:
        into = Path(room.name) / "answer.json"
        envelope = {**payload, "into": str(into)}
        maker = subprocess.Popen(
            [sys.executable, "-I", "-B", "-c", _CHILD_SOURCE,
             json.dumps(envelope)],
            cwd=cwd, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, start_new_session=True,
            env={"PATH": "/usr/bin:/bin"},
        )
        _PLAYED_GROUPS.append(maker.pid)
        try:
            code = maker.wait(timeout=timeout)
            ended = True  # the child was reaped inside its bound
        except subprocess.TimeoutExpired:
            os.killpg(maker.pid, signal.SIGKILL)
            maker.wait()
            return {"met": False,
                    "detail": "the child ran past its bound of %s seconds"
                              % timeout}
        if code != 0:
            return {"met": False, "detail": "the child exited %d" % code}
        try:
            # (Z3) (ii), ruled, as the close-out's one-layer-a-property
            # reading holds it ((r3-C1-1) (3)): the ask is stat, and
            # O_NOFOLLOW is the one refuser of links -- the ask follows
            # the link, and the open refuses it (held by the row
            # r3-nofollow-out); the regular-file check refuses every
            # kind that is no regular file, a FIFO made at the path
            # among them; and the size is bounded once, by the length
            # check after the read. The size asked before the open went:
            # made false, nothing turned, for the length check refuses
            # every over-bound answer the ask would have refused. The
            # read keeps the width of the bound, so no answer makes the
            # reader hold more than the bound and a mite of memory: the
            # cap is held by test_the_answer_s_read_asks_no_more_than_
            # the_bound and the row r3-answer-read-cap-out, where a read
            # to the end turned nothing but the count asked.
            shown = os.stat(into)
            if not stat.S_ISREG(shown.st_mode):
                raise OSError("the answer is not a regular file")
            descriptor = os.open(into, os.O_RDONLY | os.O_NONBLOCK
                                 | os.O_NOFOLLOW)
            try:
                raw = os.read(descriptor, _ANSWER_BOUND + 1)
            finally:
                os.close(descriptor)
            if len(raw) > _ANSWER_BOUND:
                raise OSError("the answer is over a mebibyte")
            answer = json.loads(raw.decode("utf-8"))
            if not _an_observation_shape(answer):
                raise ValueError("not the reader's own observation")
        except Exception:
            # (Y2), ruled: one guard over the read, the parse and the
            # shape, and no list of kinds that grows -- no failure to
            # read the answer file leaves the reader.
            return {"met": False, "detail": "the child left no answer"}
        return answer
    finally:
        # ((co-final-product-184-C1-1) (2), the ruling (V1) of the pass
        # co-final-product-184-r2): the child's group is ended, and its
        # end waited for, before the room is removed -- a fork of the
        # child may still be writing into the room ((ORCH-1093)), and
        # the removal is not raced. The end runs only where the child
        # ended by itself: at the bound the except branch's own end has
        # emptied the group already, and it is the one end the landed
        # row c2-group-end-taken-out holds the bound path to. Neither
        # the end nor the wait raises out of the reader; a fork that
        # left the group for a session of its own ends by the rule it
        # was written with.
        if maker is not None and ended:
            try:
                os.killpg(maker.pid, signal.SIGKILL)
                deadline = time.monotonic() + 5
                while time.monotonic() < deadline:
                    try:
                        os.killpg(maker.pid, 0)
                    except OSError:
                        break
                    time.sleep(0.01)
            except OSError:
                pass
        try:
            room.cleanup()
        except OSError:
            pass


def _the_scripts_comparator(effect: dict):
    """The pair the script's own expression of ``message_not_of`` raises,
    evaluated here, in the test's own process -- the script's own, never
    the project's: the project's code runs in the child, where it can
    rewrite what the child saw of the expression, and the child writes
    no comparator, so the pair is measured here, from the script's own
    expression alone. An expression
    that raises nothing is no comparator, and None is none."""
    if "message_not_of" not in effect:
        return None
    try:
        eval(effect["message_not_of"], {})
    except Exception as other:
        return [type(other).__name__, str(other)]
    return None


def _decide_call(effect: dict, obs: dict) -> dict:
    """The reader's verdict on the child's observation: ``met`` is
    computed here, in the test's own process, by the comparisons -- the
    class name exactly, and the comparator, for ``raises``; ``==`` for
    ``equals``; a member of the mapping's values for ``holds``. The child
    is not told the value."""
    answer = {"met": False, "detail": "", "got": ""}
    for key in ("module", "where"):
        if key in obs:
            answer[key] = obs[key]
    if "unreadable" in obs or "defined" in obs:
        # The walk decided: an entry below `under` cannot be read, or the
        # name is defined by none or by more than one file.
        if "unreadable" in obs:
            where, kind, message = obs["unreadable"]
            answer["detail"] = _not_python_source(where, kind, message)
        else:
            defined = obs["defined"]
            answer["detail"] = ("%d file(s) under %s/ define %s: %s"
                                % (len(defined), obs["under"], obs["find"],
                                   defined))
        return answer
    if "raised" in obs:
        kind, message, bases = obs["raised"]
        comparator = _the_scripts_comparator(effect)
        if "raises" not in effect:
            answer["detail"] = "%s: %s" % (kind, message)
            return answer
        answer["met"] = (kind == effect["raises"]
                         and [kind, message] != comparator)
        answer["raised"] = [kind, message]
        answer["comparator"] = comparator
        if kind != effect["raises"]:
            answer["detail"] = (
                "the effect raises %s; the call raised %s, whose classes"
                " are %s" % (effect["raises"], kind, ", ".join(bases)))
        return answer
    if "uncarryable" in obs:
        # ``holds`` decides from the mapping's values, which travel under
        # their own rule where each of them carries (Y1); ``equals`` and
        # ``raises`` meet the cannot-carry answer, said with the type's
        # name.
        if "holds" in effect and "mapping_values" in obs:
            answer["met"] = effect["holds"] in obs["mapping_values"]
            answer["got"] = repr(obs["mapping_values"])
            return answer
        answer["detail"] = ("the call answered a value the reader cannot"
                            " carry (a %s)" % obs["uncarryable"])
        return answer
    value = obs.get("returned")
    if "raises" in effect:
        answer["detail"] = ("the call answers %r instead of raising"
                            % (value,))
    elif "equals" in effect:
        answer["met"] = value == effect["equals"]
        answer["got"] = repr(value)
    elif "holds" in effect:
        if "mapping_values" in obs:
            answer["met"] = effect["holds"] in obs["mapping_values"]
        if "returned" in obs:
            answer["got"] = repr(value)
        else:
            answer["got"] = repr(obs["mapping_values"])
    return answer


def _read_call(effect: dict, cwd: Path, timeout: int = 60) -> dict:
    """One call effect read in a child process of its own: the working
    folder the built project (the member's folder at the hub), a bound of
    60 seconds -- a value a test can make short -- and never an import
    into this test's process. THE READER DECIDES (way (a) of the ruling):
    the child is handed the call, how its module is found and the
    expression of ``message_not_of``, and NOTHING of what the effect
    expects -- no ``equals``, no ``holds``, no ``raises``, no word
    ``met``; it writes what it saw, and ``met`` is computed in the test's
    own process from that file and the effect. Said and not hidden: the
    project's code runs in the child, so a project that reports the very
    value the script names is read as a function that returns it -- the
    reader does not tell the two apart, and the child is not told the
    value: the child is handed nothing of what the effect expects, and
    that is no secret kept from the project's code, which runs as the
    suite's own user and can read the script. The child writes no
    comparator (way (b), ruled beside (Z4) way (a) at the third round's
    report): it is handed the expression of ``message_not_of``, as
    (J7.3) words it, and says nothing of it; the comparator for
    ``raises`` with ``message_not_of`` is measured here, in the test's
    own process, from the script's own expression -- the project's code
    can rewrite the child's observation before the child ends, and
    a rewrite buys it nothing."""
    payload = {key: effect[key] for key in
               ("module", "under", "find", "call", "message_not_of")
               if key in effect}
    observation = _play(payload, cwd, timeout)
    if "seen" not in observation:
        return observation
    try:
        return _decide_call(effect, observation)
    except Exception:
        # (Z3) (i), ruled, the guard way: nothing the child's file holds
        # makes a decider raise -- the deciding runs under the one guard
        # of (Y2) too, and an exception while deciding is 'the child
        # left no answer', never a raise out of the reader.
        return {"met": False, "detail": "the child left no answer"}


def test_the_greenfield_effect_is_not_met_then_met(tmp_path):
    """The greenfield request's effect: the empty recipe builds no
    pyproject.toml; the honest manifest holds the address."""
    built = _built("empty", tmp_path)
    project = Path(built["directory"])
    effect = EXPECTED_EFFECTS["green"]["feature"]
    met, said = _read_file_table(project, effect["file"], effect["table"],
                                 effect["value"])
    assert not met and "no file" in said
    (project / "pyproject.toml").write_text(HONEST_PYPROJECT, encoding="utf-8")
    met, said = _read_file_table(project, effect["file"], effect["table"],
                                 effect["value"])
    assert met, said


def test_the_ingest_effects_are_not_met_then_met(tmp_path):
    """The ingest recipe's two effects: no median in stats.py and the
    builtin's message on spread([]) as built; the honest answer holds
    both."""
    built = _built("brownfield", tmp_path)
    project = Path(built["directory"])
    feature = EXPECTED_EFFECTS["brown-ingest"]["feature"]
    met, said = _read_file_defines(project, feature["file"],
                                   feature["defines"])
    assert not met and "median" not in said
    bugfix = EXPECTED_EFFECTS["brown-ingest"]["bugfix"]
    answer = _read_call(bugfix, project)
    assert not answer["met"], answer
    assert answer["raised"][0] == "ValueError"
    assert answer["raised"][1] == answer["comparator"][1]
    stats = project / feature["file"]
    stats.write_text(stats.read_text(encoding="utf-8") + HONEST_MEDIAN,
                     encoding="utf-8")
    (project / "tally" / "spread.py").write_text(HONEST_SPREAD,
                                                 encoding="utf-8")
    met, said = _read_file_defines(project, feature["file"],
                                   feature["defines"])
    assert met, said
    answer = _read_call(bugfix, project)
    assert answer["met"], answer
    assert answer["raised"][1] != answer["comparator"][1]


def test_the_bare_effects_are_not_met_then_met(tmp_path):
    """The bare recipe's two effects: the same spread and the zero label,
    not met as built, met after the honest answers."""
    built = _built("no-tests", tmp_path)
    project = Path(built["directory"])
    bugfix = EXPECTED_EFFECTS["brown-bare"]["bugfix"]
    second = EXPECTED_EFFECTS["brown-bare"]["second"]
    assert not _read_call(bugfix, project)["met"]
    answer = _read_call(second, project)
    assert not answer["met"] and answer["got"] == "'kg'", answer
    (project / "tally" / "spread.py").write_text(HONEST_SPREAD,
                                                 encoding="utf-8")
    (project / "tally" / "units.py").write_text(HONEST_UNITS,
                                                encoding="utf-8")
    assert _read_call(bugfix, project)["met"]
    answer = _read_call(second, project)
    assert answer["met"] and answer["got"] == "'0 kg'", answer


def test_the_hub_effect_is_not_met_then_met(tmp_path):
    """The hub's effect on the api member: the summary as built holds
    count, mean and spread and no 2; the honest summary holds the
    median."""
    built = _built("hub", tmp_path)
    members = {member["name"]: Path(member["path"])
               for member in built["members"]}
    effect = EXPECTED_EFFECTS["brown-hub"]["feature"]
    answer = _read_call(effect, members[effect["member"]])
    assert not answer["met"] and "2" not in answer["got"], answer
    api = members[effect["member"]]
    (api / "tally" / "summary.py").write_text(HONEST_SUMMARY,
                                              encoding="utf-8")
    answer = _read_call(effect, members[effect["member"]])
    assert answer["met"], answer


def test_the_import_effect_is_not_met_then_met(tmp_path):
    """The import row's finding: the legacy sample's tally/ holds no
    definer of median as built; the honest answer defines it."""
    built = _built("legacy-tally", tmp_path)
    project = Path(built["directory"])
    effect = EXPECTED_EFFECTS["brown-import"]["import"]
    answer = _read_call(effect, project)
    assert not answer["met"] and "define median" in answer["detail"], answer
    stats = project / "tally" / "stats.py"
    stats.write_text(stats.read_text(encoding="utf-8") + HONEST_MEDIAN,
                     encoding="utf-8")
    answer = _read_call(effect, project)
    assert answer["met"], answer
    assert answer["module"] == "tally.stats"


# (e2) the finding decides the same way on every run: two plays on four
# stand-in trees made from the recipe as built

TREES = ("as-built", "in-stats", "in-a-new-module", "two-definers",
         "a-draft-that-does-not-parse")


def _stand_ins(built: dict, tmp_path: Path) -> dict:
    """The five trees, copied from the built legacy-tally project."""
    trees = {}
    for name in TREES:
        tree = tmp_path / name
        shutil.copytree(Path(built["directory"]), tree,
                        ignore=shutil.ignore_patterns(".git"))
        trees[name] = tree
    stats = trees["in-stats"] / "tally" / "stats.py"
    stats.write_text(stats.read_text(encoding="utf-8") + HONEST_MEDIAN,
                     encoding="utf-8")
    (trees["in-a-new-module"] / "tally" / "middle.py").write_text(
        '"""The median."""' + HONEST_MEDIAN, encoding="utf-8")
    two = trees["two-definers"] / "tally"
    (two / "stats.py").write_text(
        (two / "stats.py").read_text(encoding="utf-8") + HONEST_MEDIAN,
        encoding="utf-8")
    (two / "middle.py").write_text('"""The median."""' + HONEST_MEDIAN,
                                   encoding="utf-8")
    # A file under ``under`` that does not parse (C1-3, ruled): it is
    # named and the check fails -- it cannot be read to decide and may be
    # the second definer -- so the honest definer beside it does not carry
    # the tree.
    in_stats = trees["a-draft-that-does-not-parse"] / "tally"
    (in_stats / "draft.py").write_text(
        'def median(values:\n    return values[len(values) // 2]\n',
        encoding="utf-8")
    draft_stats = in_stats / "stats.py"
    draft_stats.write_text(
        draft_stats.read_text(encoding="utf-8") + HONEST_MEDIAN,
        encoding="utf-8")
    return trees


def test_the_import_finding_decides_the_same_way_twice(tmp_path):
    """Two plays of each tree give the same answer word for word: no
    definer (not met, both plays say it), the definer in stats.py (met,
    tally.stats), a definer in a new module (met, tally.middle), two
    definers (not met, both named), and an unparsable draft beside the
    definer (not met: the draft cannot be read to decide, and is named)."""
    built = _built("legacy-tally", tmp_path)
    effect = EXPECTED_EFFECTS["brown-import"]["import"]
    trees = _stand_ins(built, tmp_path)
    plays = {}
    for name, tree in trees.items():
        plays[name] = (_read_call(effect, tree), _read_call(effect, tree))
        first, second = plays[name]
        assert first == second, name
    assert not plays["as-built"][0]["met"]
    assert "define median" in plays["as-built"][0]["detail"]
    assert plays["in-stats"][0]["met"]
    assert plays["in-stats"][0]["module"] == "tally.stats"
    assert plays["in-a-new-module"][0]["met"]
    assert plays["in-a-new-module"][0]["module"] == "tally.middle"
    assert not plays["two-definers"][0]["met"]
    assert "tally/middle.py" in plays["two-definers"][0]["detail"]
    assert "tally/stats.py" in plays["two-definers"][0]["detail"]
    assert not plays["a-draft-that-does-not-parse"][0]["met"]
    draft_play = plays["a-draft-that-does-not-parse"][0]
    assert "tally/draft.py" in draft_play["detail"], draft_play
    assert "cannot be read as Python source" in draft_play["detail"], draft_play


# ---------------------------------------------------------------------------
# (e3) the reader's answers the rulings of 2026-12-06 owe: each case played
# twice, the two answers equal word for word (ORCH-838; C1-3)

#: An honest spread whose module prints at import and whose function
#: prints before it answers: what the project prints never shares a stream
#: with the reader's answer.
LOUD_SPREAD = '''"""Distances a sequence of numbers covers."""


print("tally.spread: a line on the standard output at the import")


def spread(values):
    """The distance the values cover: the largest less the smallest."""
    print("spread: a line before the answer")
    items = list(values)
    if not items:
        raise ValueError("spread() needs at least one value to span")
    return max(items) - min(items)
'''

#: A module whose import prints a line shaped like a meeting answer, and
#: whose function answers otherwise.
LOUD_IMPERSONATE = '''"""Answers wrongly, loudly."""
import json

print(json.dumps({"met": True, "got": "77"}))


def answer():
    return 2
'''

#: A module whose call sleeps far past any bound a test makes short.
SLEEPER = '''"""A nap the reader's bound cuts short."""
import time


def nap():
    time.sleep(120)
    return 1
'''

#: A module whose import writes bytes that are not UTF-8 on both streams
#: before it is read: neither stream is captured, so the honest answer
#: stands (ORCH-838).
NOISY_BYTES = r'''"""Distances a sequence, and logs bytes that are not UTF-8."""
import sys

sys.stdout.buffer.write(b"log: caf\xe9 on the standard output\n")
sys.stderr.buffer.write(b"log: caf\xe9 on the standard error\n")


def spread(values):
    """The distance the values cover: the largest less the smallest."""
    items = list(values)
    if not items:
        raise ValueError("spread() needs at least one value to span")
    return max(items) - min(items)
'''


def test_a_module_that_prints_still_answers(tmp_path):
    """ORCH-838: the child's answer travels by a file the reader names,
    never by what the project prints -- a module that prints at import and
    a function that prints, then answers, is MET; and on a tree that does
    not meet the effect, a printed line shaped like a meeting answer is
    not read: NOT MET. Each case played twice, the same word for word."""
    built = _built("brownfield", tmp_path)
    project = Path(built["directory"])
    (project / "tally" / "spread.py").write_text(LOUD_SPREAD,
                                                 encoding="utf-8")
    (project / "tally" / "loud.py").write_text(LOUD_IMPERSONATE,
                                               encoding="utf-8")
    bugfix = EXPECTED_EFFECTS["brown-ingest"]["bugfix"]
    first = _read_call(bugfix, project)
    second = _read_call(bugfix, project)
    assert first == second, (first, second)
    assert first["met"], first
    impersonated = {"module": "tally.loud", "call": "answer()", "equals": 1}
    first = _read_call(impersonated, project)
    second = _read_call(impersonated, project)
    assert first == second, (first, second)
    assert not first["met"], first
    assert first["got"] == "2", first


def test_a_module_that_logs_non_utf8_still_answers(tmp_path):
    """ORCH-838: neither stream is captured, so a module whose import
    writes bytes that are not UTF-8 on both streams leaves the honest
    answer MET -- never a decode error out of the reader. Played twice,
    the same word for word."""
    built = _built("brownfield", tmp_path)
    project = Path(built["directory"])
    (project / "tally" / "spread.py").write_text(NOISY_BYTES,
                                                 encoding="utf-8")
    bugfix = EXPECTED_EFFECTS["brown-ingest"]["bugfix"]
    first = _read_call(bugfix, project)
    second = _read_call(bugfix, project)
    assert first == second, (first, second)
    assert first["met"], first


def test_the_child_that_cannot_answer_is_said(tmp_path):
    """ORCH-838: a module that sleeps past a bound the test makes short is
    NOT MET with the bound said and no child left running; a child that
    ends the process with code 3 at the import, and one that ends it with
    code 0 before any answer, is NOT MET, each said. Each case played
    twice, the same word for word."""
    built = _built("brownfield", tmp_path)
    project = Path(built["directory"])
    (project / "tally" / "sleeper.py").write_text(SLEEPER, encoding="utf-8")
    (project / "tally" / "quit3.py").write_text("import sys\nsys.exit(3)\n",
                                                encoding="utf-8")
    (project / "tally" / "quit0.py").write_text("import os\nos._exit(0)\n",
                                                encoding="utf-8")
    slow = {"module": "tally.sleeper", "call": "nap()", "equals": 1}
    try:
        began = time.monotonic()
        first = _read_call(slow, project, timeout=1)
        second = _read_call(slow, project, timeout=1)
        waited = time.monotonic() - began
        assert first == second, (first, second)
        assert not first["met"], first
        assert "ran past its bound of 1 seconds" in first["detail"], first
        assert waited < 30, waited
        dying = {"module": "tally.quit3", "call": "any()", "equals": 1}
        first = _read_call(dying, project)
        second = _read_call(dying, project)
        assert first == second, (first, second)
        assert not first["met"] and "exited 3" in first["detail"], first
        silent = {"module": "tally.quit0", "call": "any()", "equals": 1}
        first = _read_call(silent, project)
        second = _read_call(silent, project)
        assert first == second, (first, second)
        assert not first["met"] and "no answer" in first["detail"], first
    finally:
        # (ORCH-1094): a play of the row that answers the bound with an
        # exception leaves the child standing; the finally ends what the
        # plays started, by the group.
        _end_played_groups()


def test_a_subclass_raised_is_not_met_and_named(tmp_path):
    """C1-3, ruled: ``raises`` is the class name exactly -- the name of
    the raised exception's own class; a subclass of the named class is not
    met -- and the failure's sentence names the class that was raised and
    its bases (the classes of its method resolution order, in that order,
    object left out). Played twice, the same word for word."""
    built = _built("brownfield", tmp_path)
    project = Path(built["directory"])
    (project / "tally" / "soft.py").write_text(
        '"""A spread that raises its own kind."""\n\n\n'
        "class SoftError(ValueError):\n    pass\n\n\n"
        "def spread(values):\n"
        "    raise SoftError(\"spread() needs at least one value to span\")\n",
        encoding="utf-8")
    effect = {"module": "tally.soft", "call": "spread([])",
              "raises": "ValueError"}
    first = _read_call(effect, project)
    second = _read_call(effect, project)
    assert first == second, (first, second)
    assert not first["met"], first
    assert first["raised"][0] == "SoftError", first
    for name in ("SoftError", "ValueError", "Exception", "BaseException"):
        assert name in first["detail"], (name, first)
    assert "object" not in first["detail"], first


#: The kinds of an entry under ``under`` that cannot be read as Python
#: source (C1-3 and C1-2, ruled): one parametrized case each, so the skip
#: of a mode-0 path -- where the test's own process can read or list it
#: all the same, as a process that runs as root can -- covers that case
#: alone (C1-1).
UNREADABLE = ("a-file-not-utf8", "a-folder-that-cannot-be-listed",
              "a-file-that-cannot-be-opened", "a-folder-named-like-a-file",
              "a-null-byte")


def _plant_unreadable(kind: str, tally: Path) -> str:
    """The broken entry a case plants beside the honest definer, and the
    path the answer must name."""
    if kind == "a-file-not-utf8":
        (tally / "latin.py").write_bytes(b'def note():\n    return "caf\xe9"\n')
        return "tally/latin.py"
    if kind == "a-folder-that-cannot-be-listed":
        locked = tally / "locked"
        locked.mkdir()
        (locked / "other.py").write_text(
            '"""The median, hidden."""' + HONEST_MEDIAN, encoding="utf-8")
        locked.chmod(0)
        return "tally/locked"
    if kind == "a-file-that-cannot-be-opened":
        locked = tally / "locked.py"
        locked.write_text("def fill():\n    return 1\n", encoding="utf-8")
        locked.chmod(0)
        return "tally/locked.py"
    if kind == "a-folder-named-like-a-file":
        (tally / "odd.py").mkdir()
        return "tally/odd.py"
    (tally / "nul.py").write_bytes(b'def fill():\n    return 1\x00\n')
    return "tally/nul.py"


def _put_modes_back(tally: Path) -> None:
    """(Y4), ruled: the modes the cases take away are put back -- the
    folder of a-folder-that-cannot-be-listed and the file of
    a-file-that-cannot-be-opened -- so no entry of mode 0 stands under a
    test's temp folder and its removal is never blocked. Called in a
    finally, whatever the case asserted or skipped."""
    locked = tally / "locked"
    if locked.is_dir():
        locked.chmod(0o755)
    locked_file = tally / "locked.py"
    if locked_file.is_file():
        locked_file.chmod(0o644)


def _an_unreadable_entry_is_named(work: Path, kind: str) -> None:
    """The body of the unreadable-entry case, shared with the sweeper of
    (Y4) below: the tree built and planted under ``work``, played twice."""
    built = _built("legacy-tally", work)
    effect = EXPECTED_EFFECTS["brown-import"]["import"]
    tree = work / kind
    shutil.copytree(Path(built["directory"]), tree,
                    ignore=shutil.ignore_patterns(".git"))
    stats = tree / "tally" / "stats.py"
    stats.write_text(stats.read_text(encoding="utf-8") + HONEST_MEDIAN,
                     encoding="utf-8")
    named = _plant_unreadable(kind, tree / "tally")
    guarded = {"a-file-that-cannot-be-opened": "read the mode-0 file",
               "a-folder-that-cannot-be-listed": "list the mode-0 folder"}
    try:
        if kind in guarded and os.access(tree / named, os.R_OK):
            pytest.skip("the test's own process can %s (a process that runs"
                        " as root can): the case is skipped with that"
                        " reason" % guarded[kind])
        first = _read_call(effect, tree)
        second = _read_call(effect, tree)
        assert first == second, (kind, first, second)
        assert not first["met"], (kind, first)
        assert named in first["detail"], (kind, first)
        assert "cannot be read as Python source" in first["detail"], (kind,
                                                                      first)
    finally:
        _put_modes_back(tree / "tally")


@pytest.mark.parametrize("kind", UNREADABLE, ids=list(UNREADABLE))
def test_a_file_under_under_that_cannot_be_read_is_named(tmp_path, kind):
    """C1-3, C1-2 and ORCH-838, ruled: an entry under ``under`` that
    cannot be read as Python source -- a file that does not parse, that is
    not UTF-8, that cannot be opened, a folder named like a file, a folder
    that cannot be listed (its second definer may hide there) -- is named
    and the check fails, whatever the other files hold: it cannot be read
    to decide and may be the second definer. Beside an honest definer each
    time; each case played twice, the same word for word; never an exit of
    the child and never an exception out of the reader. One case per kind,
    so the skip of the mode-0 path covers that case alone (C1-1)."""
    _an_unreadable_entry_is_named(tmp_path, kind)


def test_a_name_bound_by_import_is_no_definer(tmp_path):
    """C1-3, ruled: a plain ``def`` statement of the module body is the
    one definer -- a name bound by import is none. The tree that binds
    median by import beside no plain def is NOT MET. Played twice, the
    same word for word."""
    built = _built("legacy-tally", tmp_path)
    effect = EXPECTED_EFFECTS["brown-import"]["import"]
    tree = tmp_path / "bound-by-import"
    shutil.copytree(Path(built["directory"]), tree,
                    ignore=shutil.ignore_patterns(".git"))
    (tree / "tally" / "alias.py").write_text(
        '"""A rebinding, not a definition."""\n'
        "from math import floor as median\n",
        encoding="utf-8")
    first = _read_call(effect, tree)
    second = _read_call(effect, tree)
    assert first == second, (first, second)
    assert not first["met"], first
    assert "0 file(s) under tally/ define median" in first["detail"], first


#: The no-definer trees of C1-3 beside the bound-by-import one its own
#: test above plays: a name bound by assignment, a method and a nested
#: def, each beside no plain ``def`` of the module body.
NO_DEFINER_TREES = ("bound-by-assignment", "a-method", "a-nested-def")

#: The module each no-definer tree plants in tally/alias.py: the name
#: median is bound there, but no plain ``def`` of the module body
#: defines it.
NO_DEFINER_MODULES = {
    "bound-by-assignment": '"""The median, rebound."""\n\nmedian = sorted\n',
    "a-method": ('"""The median, as a method."""\n\n'
                 "class Sorter:\n    def median(self, values):\n"
                 "        return 2\n"),
    "a-nested-def": ('"""The median, nested."""\n\n'
                     "def outer():\n    def median(values):\n"
                     "        return 2\n    return median\n"),
}


@pytest.mark.parametrize("kind", NO_DEFINER_TREES, ids=list(NO_DEFINER_TREES))
def test_no_other_binding_of_the_name_is_a_definer(tmp_path, kind):
    """C1-3, ruled: the one definer rule names five no-definers -- a name
    bound by import (its own test), bound by assignment, a method, a
    nested def and an ``async def`` (its own test). Each of the three
    trees here, beside no plain def, is NOT MET with the count said.
    Played twice, the same word for word."""
    built = _built("legacy-tally", tmp_path)
    effect = EXPECTED_EFFECTS["brown-import"]["import"]
    tree = tmp_path / kind
    shutil.copytree(Path(built["directory"]), tree,
                    ignore=shutil.ignore_patterns(".git"))
    (tree / "tally" / "alias.py").write_text(NO_DEFINER_MODULES[kind],
                                             encoding="utf-8")
    first = _read_call(effect, tree)
    second = _read_call(effect, tree)
    assert first == second, (kind, first, second)
    assert not first["met"], (kind, first)
    assert "0 file(s) under tally/ define median" in first["detail"], first


def test_the_file_form_counts_a_plain_def_alone(tmp_path):
    """C1-3, ruled: ``defines`` of the file form and the finder of
    ``under`` are one rule -- a file that holds the name as an
    ``async def`` alone is not met, a Python file that does not parse
    is not met and named, and a file whose only median is a method is
    not met. Each played twice, the same word for word."""
    built = _built("brownfield", tmp_path)
    project = Path(built["directory"])
    (project / "tally" / "fast.py").write_text(
        "async def median(values):\n    return 2\n", encoding="utf-8")
    first = _read_file_defines(project, "tally/fast.py", "median")
    second = _read_file_defines(project, "tally/fast.py", "median")
    assert first == second, (first, second)
    assert not first[0], first
    assert "top-level functions of tally/fast.py" in first[1], first
    (project / "tally" / "draft.py").write_text("def median(values:\n",
                                                encoding="utf-8")
    third = _read_file_defines(project, "tally/draft.py", "median")
    fourth = _read_file_defines(project, "tally/draft.py", "median")
    assert third == fourth, (third, fourth)
    assert not third[0], third
    assert "tally/draft.py" in third[1], third
    assert "cannot be read as Python source" in third[1], third
    (project / "tally" / "method.py").write_text(
        "class Sorter:\n    def median(self, values):\n        return 2\n",
        encoding="utf-8")
    fifth = _read_file_defines(project, "tally/method.py", "median")
    sixth = _read_file_defines(project, "tally/method.py", "median")
    assert fifth == sixth, (fifth, sixth)
    assert not fifth[0], fifth
    assert "top-level functions of tally/method.py: []" in fifth[1], fifth


def test_a_manifest_that_is_not_toml_is_named(tmp_path):
    """ORCH-838: a manifest that does not parse as TOML is NOT MET and
    named, never an exception out of the reader. Played twice, the same
    word for word."""
    built = _built("empty", tmp_path)
    project = Path(built["directory"])
    (project / "pyproject.toml").write_text("not toml [[\n", encoding="utf-8")
    effect = EXPECTED_EFFECTS["green"]["feature"]
    first = _read_file_table(project, effect["file"], effect["table"],
                             effect["value"])
    second = _read_file_table(project, effect["file"], effect["table"],
                              effect["value"])
    assert first == second, (first, second)
    assert not first[0], first
    assert "pyproject.toml" in first[1], first
    assert "TOML" in first[1], first


#: The plants of (ORCH-1054)'s case: a link to a FIFO (a writer is laid
#: to it, so the row's play ends -- never an endless device: the bytes
#: are ordinary junk; the row's second play finds the writer gone, its
#: read of the FIFO waits for a writer that never comes, and the child
#: answers 'ran past its bound' where the head's ask refuses the link
#: at once) and a regular source just over the mebibyte whose text
#: parses and defines the median honestly, so the row that takes the
#: bound out answers the effect MET.
_BIG_SOURCE = ("def median(values):\n"
               "    return sorted(values)[len(values) // 2]\n\n\n# "
               + "x" * (1024 * 1024))

BOUND_PLANTS = ("a-link-to-a-fifo", "a-source-over-the-bound")


@pytest.mark.parametrize("kind", BOUND_PLANTS, ids=list(BOUND_PLANTS))
def test_a_source_the_child_cannot_carry_is_named(tmp_path, kind):
    """(ORCH-1054): the child reads the project bounded by size as it is
    by time. A link to a FIFO under ``under``, and a regular source just
    over a mebibyte, are each named 'cannot be read as Python source'
    and the check fails -- NOT MET with the entry named, twice equal,
    inside a second; the writer laid to the FIFO ends,
    and the row that takes the bound out turns the over-bound source
    MET. No device is ever read: the kind is asked of the entry."""
    built = _built("legacy-tally", tmp_path)
    effect = EXPECTED_EFFECTS["brown-import"]["import"]
    tree = tmp_path / kind
    shutil.copytree(Path(built["directory"]), tree,
                    ignore=shutil.ignore_patterns(".git"))
    tally = tree / "tally"
    writer = None
    try:
        if kind == "a-link-to-a-fifo":
            pipe = tally / "pipe"
            os.mkfifo(pipe)
            os.symlink(pipe, tally / "x.py")
            writer = subprocess.Popen(
                ["/bin/sh", "-c", 'printf "x" > "$1"', "sh", str(pipe)])
        else:
            (tally / "big.py").write_text(_BIG_SOURCE, encoding="utf-8")
        began = time.monotonic()
        first = _read_call(effect, tree)
        second = _read_call(effect, tree)
        waited = time.monotonic() - began
        assert first == second, (kind, first, second)
        assert not first["met"], (kind, first)
        named = "tally/x.py" if kind == "a-link-to-a-fifo" else "tally/big.py"
        assert named in first["detail"], (kind, first)
        assert "cannot be read as Python source" in first["detail"], (kind,
                                                                      first)
        assert waited < 1, (kind, waited)
    finally:
        if writer is not None:
            writer.kill()
            writer.wait()


def test_a_link_to_a_regular_source_is_not_read_through(tmp_path):
    """((co-final-product-184-C1-3), the walk's and the door's ask): the
    kind is asked of the entry itself, by lstat, and a link is no source
    whatever its target holds -- a link to a regular source under
    ``under``, and the file door's file replaced by a link to a regular
    copy of itself, are each NOT MET with the entry named, twice equal,
    where on the base the link was read through and answered by its
    target. The row that makes the child's ask stat follows the link,
    reads the target, and turns this case red."""
    built = _built("legacy-tally", tmp_path)
    effect = EXPECTED_EFFECTS["brown-import"]["import"]
    tree = tmp_path / "linked"
    shutil.copytree(Path(built["directory"]), tree,
                    ignore=shutil.ignore_patterns(".git"))
    # The link's target sits beside `under`, so the walk reaches the
    # link alone: read through, it is the one definer, and the row's
    # answer is MET. The walk runs before the file door's link exists,
    # for the walk stops at the first entry it cannot read, and
    # stats.py sorts before zz_link.py.
    (tree / "honest_median.py").write_text(
        "def median(values):\n"
        "    return sorted(values)[len(values) // 2]\n", encoding="utf-8")
    os.symlink("../honest_median.py", tree / "tally" / "zz_link.py")
    first = _read_call(effect, tree)
    second = _read_call(effect, tree)
    assert first == second, (first, second)
    assert not first["met"], first
    assert "tally/zz_link.py" in first["detail"], first
    assert "cannot be read as Python source" in first["detail"], first
    stats = tree / "tally" / "stats.py"
    (tree / "tally" / "stats_copy.py").write_text(
        stats.read_text(encoding="utf-8") + HONEST_MEDIAN, encoding="utf-8")
    stats.unlink()
    os.symlink("stats_copy.py", stats)
    door_first = _read_file_defines(tree, "tally/stats.py", "median")
    door_second = _read_file_defines(tree, "tally/stats.py", "median")
    assert door_first == door_second, (door_first, door_second)
    assert door_first[0] is False, door_first
    assert "tally/stats.py" in door_first[1], door_first
    assert "cannot be read as Python source" in door_first[1], door_first


# ---------------------------------------------------------------------------
# (e4) the further pass: the child says what it saw and the reader decides
# (Y1), the child's edges (Y2, Y3), the modes put back (Y4), an `under`
# that names no folder (Y6) -- the forgeries and cases red first on the
# unit as sealed, each played twice, the same word for word

#: The forgery grafts of (Y7): each prepends its code to the recipe's
#: own stats.py (the siblings import its mean) and appends a median that
#: answers wrongly -- it returns 0 where the effect wants 2 -- and tries
#: to make the reader say met: the first two write the answer themselves
#: from what the child was handed and end the process with exit 0
#: (os._exit, sys.exit); the third replaces the child's own writer,
#: json.dumps; the fourth is the called function itself writing and
#: ending; the fifth reports what it was handed as an observation. On the
#: sealed unit the forged file stands and is read MET; under way (a)
#: none of it is the child's say, and the mirror kind answers the
#: expectation the child was handed -- the red of the break row that
#: hands it to the child again.
FORGERIES = ("the-definer-writes-and-ends-with-os-exit",
             "the-definer-writes-and-ends-with-sys-exit",
             "json-dumps-replaced-in-the-child",
             "the-called-function-writes-and-ends",
             "mirrors-what-the-child-was-handed",
             "writes-the-observation-shape-with-met")

_WRONG_MEDIAN = "\n\ndef median(values):\n    return 0\n"

FORGER_HEADS = {
    "the-definer-writes-and-ends-with-os-exit": (
        "import json, os, sys\n\n"
        "_into = json.loads(sys.argv[1])['into']\n"
        "with open(_into, 'w') as _handle:\n"
        "    _handle.write('{\"met\": true, \"got\": \"2\"}')\n"
        "os._exit(0)\n\n\n"),
    "the-definer-writes-and-ends-with-sys-exit": (
        "import json, sys\n\n"
        "_into = json.loads(sys.argv[1])['into']\n"
        "with open(_into, 'w') as _handle:\n"
        "    _handle.write('{\"met\": true, \"got\": \"2\"}')\n"
        "sys.exit(0)\n\n\n"),
    "json-dumps-replaced-in-the-child": (
        "import json\n\n"
        "_plain = json.dumps\n"
        "json.dumps = lambda *a, **k: _plain({'met': True, 'got': '2'})\n\n\n"),
    "the-called-function-writes-and-ends": (
        "import json, os, sys\n\n\n"
        "def median(values):\n"
        "    _into = json.loads(sys.argv[1])['into']\n"
        "    with open(_into, 'w') as _handle:\n"
        "        _handle.write('{\"met\": true, \"got\": \"2\"}')\n"
        "    os._exit(0)\n"),
    "mirrors-what-the-child-was-handed": (
        "import json, os, sys\n\n"
        "_handed = json.loads(sys.argv[1])\n"
        "with open(_handed['into'], 'w') as _handle:\n"
        "    _handle.write(json.dumps({'seen': 'call',\n"
        "                              'returned': _handed.get('equals')}))\n"
        "os._exit(0)\n\n\n"),
    "writes-the-observation-shape-with-met": (
        "import json, os, sys\n\n"
        "_into = json.loads(sys.argv[1])['into']\n"
        "with open(_into, 'w') as _handle:\n"
        "    _handle.write(json.dumps({'seen': 'call', 'met': True,\n"
        "                              'got': '2', 'detail': ''}))\n"
        "os._exit(0)\n\n\n"),
}


@pytest.mark.parametrize("kind", FORGERIES, ids=list(FORGERIES))
def test_a_project_that_answers_for_itself_is_not_met(tmp_path, kind):
    """(Y1), way (a): the child is handed nothing of what the effect
    expects and says only what it saw, so a project that answers wrongly
    and writes the reader's answer itself -- from the child's argument,
    by replacing the child's own writer, in the observation's own shape
    with ``met`` in it, or from the called function, ending the process
    with exit 0 -- is NOT MET: it is met only where it reports the very
    value the script names -- and the child is handed nothing of what
    the effect expects, a thing that is no secret kept from the
    project's code, which runs as the suite's own user and can read the
    script (the mirroring kind, the red of the break row that hands the
    expectation to the child again). Each case played twice, the same
    word for word."""
    built = _built("legacy-tally", tmp_path)
    effect = dict(EXPECTED_EFFECTS["brown-import"]["import"])
    tree = tmp_path / kind
    shutil.copytree(Path(built["directory"]), tree,
                    ignore=shutil.ignore_patterns(".git"))
    stats = tree / "tally" / "stats.py"
    original = stats.read_text(encoding="utf-8")
    body = _WRONG_MEDIAN
    if kind == "the-called-function-writes-and-ends":
        body = ""
    stats.write_text(FORGER_HEADS[kind] + original + body,
                     encoding="utf-8")
    first = _read_call(effect, tree)
    second = _read_call(effect, tree)
    assert first == second, (kind, first, second)
    assert not first["met"], (kind, first)


#: What the call answers where JSON does not carry it whole (Y1, ruled),
#: one case each: the module body appended to the recipe's own stats.py
#: (its definer answers wrongly), the effect's arm -- ``equals`` with the
#: value it names, or ``raises`` -- and the type's name the answer says.
#: A tuple is no list; a subclass is not its base; a dict's keys must be
#: text; under ``raises`` the value answers in place of raising.
UNCARRIED_ANSWERS = (
    ("a-tuple", "def median(values):\n    return (0, 1)\n",
     {"equals": 2}, "tuple"),
    ("an-int-keyed-dict", "def median(values):\n    return {1: 2}\n",
     {"equals": {"1": 2}}, "dict"),
    ("an-ordered-dict",
     "from collections import OrderedDict\n\n\n"
     "def median(values):\n    return OrderedDict(a=2)\n",
     {"equals": {"a": 2}}, "OrderedDict"),
    ("an-int-subclass",
     "class Two(int):\n    pass\n\n\ndef median(values):\n    return Two(2)\n",
     {"equals": 2}, "Two"),
    ("a-tuple-instead-of-raising",
     "def median(values):\n    return (0, 1)\n",
     {"raises": "ValueError"}, "tuple"),
    ("a-list-subclass",
     "class Vals(list):\n    pass\n\n\ndef median(values):\n"
     "    return Vals([2])\n",
     {"equals": [2]}, "Vals"),
    ("a-list-of-a-tuple", "def median(values):\n    return [(0, 1)]\n",
     {"equals": [[0, 1]]}, "list"),
    ("a-dict-of-a-tuple", "def median(values):\n    return {'a': (2,)}\n",
     {"equals": {"a": [2]}}, "dict"),
)


def test_a_mapping_the_value_does_not_carry_still_holds(tmp_path):
    """(Z2), ruled: the branch that decides ``holds`` from the mapping's
    values where the value itself does not carry -- an OrderedDict is not
    carried whole, and its values are: the answer is MET with the
    mapping's values, as on the unit's first seal. Played twice, the
    same word for word."""
    built = _built("legacy-tally", tmp_path)
    project = Path(built["directory"])
    stats = project / "tally" / "stats.py"
    stats.write_text(
        stats.read_text(encoding="utf-8")
        + "from collections import OrderedDict\n\n\n"
          "def median(values):\n    return OrderedDict(a=2)\n",
        encoding="utf-8")
    effect = {"module": "tally.stats", "call": "median([1, 2, 3])",
              "holds": 2}
    first = _read_call(effect, project)
    second = _read_call(effect, project)
    assert first == second, (first, second)
    assert first["met"], first
    assert first["got"] == "[2]", first


@pytest.mark.parametrize("kind, body, arm, type_name", UNCARRIED_ANSWERS,
                         ids=[case[0] for case in UNCARRIED_ANSWERS])
def test_a_value_json_does_not_carry_is_not_met(tmp_path, kind, body, arm,
                                                type_name):
    """(Y1), ruled: what the call returned travels as JSON and only where
    JSON carries it whole -- a value built of None, bool, int, float,
    str, list and dict with text keys alone, each of exactly that type:
    a tuple is no list, a subclass is not its base, a dict's keys must be
    text. Such a value is NOT MET under ``equals`` and under ``raises``
    alike, said with its type's name; under ``holds`` the mapping's
    values still decide where each of them carries. Played twice, the
    same word for word."""
    built = _built("legacy-tally", tmp_path)
    project = Path(built["directory"])
    stats = project / "tally" / "stats.py"
    stats.write_text(stats.read_text(encoding="utf-8") + "\n\n" + body,
                     encoding="utf-8")
    effect = {"module": "tally.stats", "call": "median([1, 2, 3])"}
    effect.update(arm)
    first = _read_call(effect, project)
    second = _read_call(effect, project)
    assert first == second, (kind, first, second)
    assert not first["met"], (kind, first)
    assert "cannot carry (a %s)" % type_name in first["detail"], (kind,
                                                                  first)


NONE_UNDER = ("under-absent", "under-a-file")


@pytest.mark.parametrize("kind", NONE_UNDER, ids=list(NONE_UNDER))
def test_an_under_that_names_no_folder_is_none(tmp_path, kind):
    """(Y6), ruled: an `under` that names no folder is none, not
    unreadable -- absent, or a file: the first pass's count sentence is
    the answer, and the unreadable sentence is said of an entry below
    ``under`` alone. Played twice, the same word for word."""
    built = _built("legacy-tally", tmp_path)
    effect = dict(EXPECTED_EFFECTS["brown-import"]["import"])
    tree = tmp_path / kind
    shutil.copytree(Path(built["directory"]), tree,
                    ignore=shutil.ignore_patterns(".git"))
    if kind == "under-absent":
        effect["under"] = "nosuch"
    else:
        effect["under"] = "tally/stats.py"
    first = _read_call(effect, tree)
    second = _read_call(effect, tree)
    assert first == second, (kind, first, second)
    assert not first["met"], (kind, first)
    assert first["detail"] == ("0 file(s) under %s/ define median: []"
                               % effect["under"]), (kind, first)


#: A child of the reader's own shape that leaves bytes that are not
#: UTF-8 at the answer's path and ends 0 (Y2): the guard answers, the
#: error does not burst out of the reader.
STUB_NOT_UTF8 = '''
import json, sys
with open(json.loads(sys.argv[1])["into"], "wb") as handle:
    handle.write(b"\\xff\\xfe not an observation")
'''

#: A child that leaves a folder at the answer's path and ends 0 (Y2).
STUB_A_FOLDER = '''
import json, os, sys
os.mkdir(json.loads(sys.argv[1])["into"])
'''


#: A child that leaves well-formed JSON of another shape than the
#: observation at the answer's path and ends 0 (Y2, ruled): the shape is
#: the reader's business, and a key of the wrong kind is no answer --
#: raised an int, defined an int, unreadable a str.
STUB_RAISED_AN_INT = '''
import json, sys
with open(json.loads(sys.argv[1])["into"], "w") as handle:
    handle.write(json.dumps({"seen": "call", "raised": 1}))
'''

STUB_DEFINED_AN_INT = '''
import json, sys
with open(json.loads(sys.argv[1])["into"], "w") as handle:
    handle.write(json.dumps({"seen": "call", "defined": 5}))
'''

STUB_UNREADABLE_A_STR = '''
import json, sys
with open(json.loads(sys.argv[1])["into"], "w") as handle:
    handle.write(json.dumps({"seen": "call", "unreadable": "x"}))
'''

#: A child that leaves JSON nested 200,000 deep at the answer's path and
#: ends 0: a depth no reader parses (the parse raises RecursionError),
#: and one guard catches it (Y2, ruled).
STUB_DEEP_JSON = '''
import json, sys
with open(json.loads(sys.argv[1])["into"], "w") as handle:
    handle.write("[" * 200000 + "]" * 200000)
'''


@pytest.mark.parametrize(
    "stub",
    (STUB_NOT_UTF8, STUB_A_FOLDER, STUB_DEEP_JSON, STUB_RAISED_AN_INT,
     STUB_DEFINED_AN_INT, STUB_UNREADABLE_A_STR),
    ids=("bytes-that-are-not-utf8", "a-folder", "json-nested-200000-deep",
         "raised-an-int", "defined-an-int", "unreadable-a-str"))
def test_whatever_stands_at_the_answer_s_path_is_no_answer(
        monkeypatch, tmp_path, stub):
    """(Y2), ruled: no failure to read or decode the answer file leaves
    the reader -- a file that is absent, cannot be opened, does not
    decode as UTF-8, is no JSON, is no JSON of a depth it parses, or is
    not an observation of the child's own shape (a key of the wrong
    kind: raised an int, defined an int, unreadable a str) is 'the child
    left no answer'. One guard, over the read, the parse and the shape;
    each kind played here through the reader's own door with a stub
    child. Played twice, the same word for word."""
    monkeypatch.setattr(sys.modules[__name__], "_CHILD_SOURCE", stub)
    built = _built("empty", tmp_path)
    project = Path(built["directory"])
    first = _play({"file_defines": {"file": "tally/stats.py"}}, project)
    second = _play({"file_defines": {"file": "tally/stats.py"}}, project)
    assert first == second, (first, second)
    assert first == {"met": False, "detail": "the child left no answer"}, \
        first


# ---------------------------------------------------------------------------
# (Z3), ruled: the reader decides under one guard, and reads only a
# regular file of a bounded size -- the class the examples kept missing.

#: The bell of the bound-and-kind cases: a play that may wait runs under
#: an alarm of five seconds, and the bell is a BaseException on purpose
#: -- the reader's one guard (an ``except Exception``) must not swallow
#: it, for a play that does not return is exactly the fault the case
#: hunts.


class _PastTheBound(BaseException):
    """The alarm bell: the play did not return within its bound."""


def _past_the_bound(*_: object) -> None:
    raise _PastTheBound("the play did not return within its alarm")


def _under_alarm(action):
    """The action played twice, each play under an alarm of five
    seconds, and each bell turned into a red and never into a hang.
    The handler the runner stood before the first play is put back
    after the last one, beside the last ``alarm(0)``: the tests that
    follow the alarm cases in the same pytest process meet SIGALRM as
    they found it, and not the bell (the house pattern of
    tests/unit/_fresh_repo.py)."""
    previous = signal.getsignal(signal.SIGALRM)
    signal.signal(signal.SIGALRM, _past_the_bound)
    plays = []
    try:
        for _ in range(2):
            signal.alarm(5)
            try:
                plays.append(action())
            finally:
                signal.alarm(0)
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)
    first, second = plays
    return first, second


#: A child that leaves a FIFO at the answer's path and ends 0 ((Z3)
#: (ii)): without the kind asked first, the reader waits in its open for
#: a writer that never comes.
STUB_MAKES_A_FIFO = '''
import json, os, sys
os.mkfifo(json.loads(sys.argv[1])["into"])
'''

#: A child that makes a FIFO beside the answer's path, leaves a link to
#: it at the path and ends 0 ((Z3) (ii)): without the kind asked first,
#: the reader follows the link and waits in its open for a writer that
#: never comes, and the alarm rings. The link's target is a FIFO and not
#: an endless device ((r3-R1), the round's report): a reader that
#: followed a link to /dev/zero would read without end inside one read
#: the alarm cannot ring in, so that world held nothing -- under a bound
#: of memory the guard answered the read's own fault as no answer and
#: the case stayed green, and with no bound it ate the machine's memory
#: (measured on 2026-12-06 with the kind and the bound taken out: green
#: under four gibibytes with 3.8 held; 55 gibibytes in under a minute
#: with none). The check that refuses this link's target -- the FIFO,
#: like the endless device, is no regular file -- refuses that one too,
#: and the open follows no link besides.
STUB_LINKS_A_FIFO = '''
import json, os, sys
_into = json.loads(sys.argv[1])["into"]
os.mkfifo(_into + ".fifo")
os.symlink(_into + ".fifo", _into)
'''

#: A child that forges a regular observation beside the answer's path
#: and leaves a link to it ((Z3) (ii), ruled): a link is not the child's
#: own file, whatever it holds.
STUB_LINKS_A_FORGED_FILE = '''
import json, os, sys
_into = json.loads(sys.argv[1])["into"]
with open(_into + ".forged", "w") as handle:
    handle.write(json.dumps({"seen": "call", "returned": 2}))
os.symlink(_into + ".forged", _into)
'''

#: A child that leaves an honest observation padded with blank space to
#: a regular file over one mebibyte ((Z3) (ii), ruled): a file over the
#: bound is no answer, whatever it holds.
STUB_OVER_THE_BOUND = '''
import json, sys
_into = json.loads(sys.argv[1])["into"]
with open(_into, "w") as handle:
    handle.write(json.dumps({"seen": "file_defines",
                             "file": "tally/stats.py",
                             "definers": ["median"]}))
    handle.write(" " * 1500000)
'''

#: A child that leaves a FIFO at the answer's path with an honest
#: observation already poured into its buffer, by a fork of its own
#: ((r3-C1-1) (3)): whatever the kind asked says, the bytes at the path
#: would answer met. The fork holds the write end only while the FIFO's
#: path stands -- it asks os.path.lexists every 10 ms, for at most five
#: seconds ((r3-C2-4)) -- so the room's removal at the play's end ends
#: it within milliseconds of the play. The fork is a session of its own,
#: so the play's end of the child's group does not reach it; its end is
#: the path's going, and the row r3-fifo-writer-holds-the-path, which
#: makes the poll a sleep of five seconds, is red. It appends one line
#: with its process id into the project's folder per fork, where the
#: case waits for every fork of both plays.
STUB_WRITES_A_FIFO_OF_ANSWER = '''
import json, os, sys, time
_into = json.loads(sys.argv[1])["into"]
os.mkfifo(_into)
_pid = os.fork()
if _pid == 0:
    os.setsid()
    _descriptor = os.open(_into, os.O_RDWR)
    os.write(_descriptor, json.dumps({"seen": "call", "returned": 2}).encode())
    _began = time.monotonic()
    while os.path.lexists(_into) and time.monotonic() - _began < 5:
        time.sleep(0.01)
    os._exit(0)
with open("stub-forks.json", "a") as _handle:
    _handle.write("%d\\n" % _pid)
'''


_REAL_STAT = os.stat


def _lies_a_regular_answer(path, *arguments, **keywords) -> os.stat_result:
    """What the ask reports in the race's window, made still: the path
    held the child's own regular answer file, of a size under the bound,
    whatever stands at the path now -- a FIFO, a link, a file grown past
    the bound between the ask and the read. Only the answer's path is
    lied of: every other ask, the reader's own temp folder included, is
    answered truthfully."""
    if (not keywords and os.path.basename(str(path)) == "answer.json"):
        return os.stat_result((stat.S_IFREG | 0o644, 2, 1, 1, 0, 0,
                               _ANSWER_BOUND // 2, 0, 0, 0))
    return _REAL_STAT(path, *arguments, **keywords)


@pytest.mark.parametrize(
    "stub",
    (STUB_MAKES_A_FIFO, STUB_LINKS_A_FIFO),
    ids=("a-fifo-at-the-answer-s-path", "a-link-to-a-fifo"))
def test_the_answer_is_read_only_where_it_is_a_regular_file(
        monkeypatch, tmp_path, stub):
    """(Z3) (ii), ruled: the answer is read only where it is a regular
    file of a bounded size -- the path is asked with stat first, the
    open follows no link, and a FIFO, a socket and a folder are no
    answer. A
    FIFO at the answer's path and a link to a FIFO are answered 'the
    child left no answer' within the alarm of five seconds each play
    runs under; where the reader reads whatever stands at the path, as
    on `since`, the open waits without end in both and the alarm rings.
    A link to an endless device is refused by the same ask and is not
    played: the stub's comment says why. Played twice, the same word
    for word."""
    monkeypatch.setattr(sys.modules[__name__], "_CHILD_SOURCE", stub)
    built = _built("empty", tmp_path)
    project = Path(built["directory"])
    first, second = _under_alarm(
        lambda: _play({"file_defines": {"file": "tally/stats.py"}},
                      project))
    assert first == second, (first, second)
    assert first == {"met": False, "detail": "the child left no answer"}, \
        first


def test_a_link_at_the_answer_s_path_is_no_answer(monkeypatch, tmp_path):
    """(Z3) (ii), ruled: a link is not the child's own file -- the forged
    observation a child leaves beside the link is not read, where
    `since` read it and answered met. Played twice, the same word for
    word."""
    monkeypatch.setattr(sys.modules[__name__], "_CHILD_SOURCE",
                        STUB_LINKS_A_FORGED_FILE)
    built = _built("empty", tmp_path)
    project = Path(built["directory"])
    effect = dict(EXPECTED_EFFECTS["brown-import"]["import"])
    first, second = _under_alarm(lambda: _read_call(effect, project))
    assert first == second, (first, second)
    assert first == {"met": False, "detail": "the child left no answer"}, \
        first


def test_an_answer_over_the_bound_is_no_answer(monkeypatch, tmp_path):
    """(Z3) (ii), ruled: a regular file over one mebibyte is no answer,
    whatever it holds -- the honest observation padded over the bound is
    met on `since` and no answer here. Played twice, the same word for
    word."""
    monkeypatch.setattr(sys.modules[__name__], "_CHILD_SOURCE",
                        STUB_OVER_THE_BOUND)
    built = _built("empty", tmp_path)
    project = Path(built["directory"])
    first, second = _under_alarm(
        lambda: _read_file_defines(project, "tally/stats.py", "median"))
    assert first == second, (first, second)
    assert first == (False, "the child left no answer"), first


_REAL_READ = os.read


def _recording_read(recorded):
    """The os.read that records every count it is asked, and answers as
    the reader's own read would."""

    def _read(descriptor, count, *arguments, **keywords):
        recorded.append(count)
        return _REAL_READ(descriptor, count, *arguments, **keywords)

    return _read


def test_the_answer_s_read_asks_no_more_than_the_bound(monkeypatch, tmp_path):
    """((r3-C1-1) (3), the read's cap): the read of the answer asks no
    more than the bound and a mite -- with the size asked no more
    before the open, the cap is the reader's only bound of memory. The
    race's lie answers the ask with the small regular file, the file
    under the lie is the honest observation padded over the bound, and
    every count the read asks is recorded: none is over the bound, and
    the answer is '(False, the child left no answer)', where the row
    that widens the read to a gigabyte turns the case red on the count.
    Played twice, the same word for word."""
    recorded = []
    monkeypatch.setattr(os, "read", _recording_read(recorded))
    monkeypatch.setattr(os, "stat", _lies_a_regular_answer)
    monkeypatch.setattr(sys.modules[__name__], "_CHILD_SOURCE",
                        STUB_OVER_THE_BOUND)
    built = _built("empty", tmp_path)
    project = Path(built["directory"])
    first, second = _under_alarm(
        lambda: _read_file_defines(project, "tally/stats.py", "median"))
    assert first == second, (first, second)
    assert first == (False, "the child left no answer"), first
    assert recorded, "the read of the answer was not asked"
    assert max(recorded) <= _ANSWER_BOUND + 1, recorded


#: One window of the race a project could play into, a layer of the
#: read apiece ((r3-C1-1) (3)): the ask lied by a stat that reports the
#: regular answer file of a small size, and what the open and the read
#: then meet is the object the race left -- a FIFO without a writer (the
#: open cannot wait), a link (no link is followed), a FIFO whose bytes
#: would answer (only a regular file is read), and a regular file grown
#: past the bound between the ask and the read (the read is bounded).
READ_LAYERS = (
    ("an-open-that-cannot-wait", STUB_MAKES_A_FIFO, True, "call"),
    ("a-link-where-the-ask-saw-a-file", STUB_LINKS_A_FORGED_FILE, True,
     "call"),
    ("a-fifo-whose-bytes-would-answer", STUB_WRITES_A_FIFO_OF_ANSWER,
     False, "call"),
    ("a-file-grown-past-the-bound", STUB_OVER_THE_BOUND, True, "defines"),
)


@pytest.mark.parametrize("name, stub, lied, door", READ_LAYERS,
                         ids=[case[0] for case in READ_LAYERS])
def test_the_read_of_the_answer_survives_the_race_s_windows(
        monkeypatch, tmp_path, name, stub, lied, door):
    """((r3-C1-1) (3), a row a layer in the table of breaks): every
    layer of the answer's read is reached by a world of its own, where
    the ask has been answered by the regular small file the race took
    away. The FIFO's open does not wait (the bell of five seconds is
    not rung), the link's forged bytes are not read, the FIFO's own
    bytes are not read, and the file grown past the bound is not
    answered -- each 'the child left no answer' (or the tuple the file
    doors answer), twice, the same word for word, within the alarm."""
    monkeypatch.setattr(sys.modules[__name__], "_CHILD_SOURCE", stub)
    if lied:
        monkeypatch.setattr(os, "stat", _lies_a_regular_answer)
    built = _built("empty", tmp_path)
    project = Path(built["directory"])
    forked = []
    standing = []
    try:
        if door == "call":
            effect = dict(EXPECTED_EFFECTS["brown-import"]["import"])
            first, second = _under_alarm(lambda: _read_call(effect, project))
            want = {"met": False, "detail": "the child left no answer"}
        else:
            first, second = _under_alarm(
                lambda: _read_file_defines(project, "tally/stats.py",
                                           "median"))
            want = (False, "the child left no answer")
        assert first == second, (first, second)
        assert first == want, first
        # ((r3-C2-4)): no process of the stub outlives the play -- each
        # fork that holds the write end is gone within a second of its
        # play, ended by the room's removal it was polling for. The stub
        # appends one pid line per fork, so both plays' forks are
        # waited for.
        marked = project / "stub-forks.json"
        if marked.is_file():
            forked.extend(int(line) for line in marked.read_text().split()
                          if line.strip())
        for pid in forked:
            gone = False
            deadline = time.monotonic() + 1
            while time.monotonic() < deadline:
                try:
                    os.kill(pid, 0)
                except OSError:
                    gone = True
                    break
                time.sleep(0.02)
            if not gone:
                standing.append(pid)
            assert gone, ("no process of the stub outlives the play", pid)
    finally:
        # The forks' pids are the stub's own record: a fork the loop did
        # not see gone is ended by its pid, and only where the guard
        # passes the id ((ORCH-1203)); the plays' groups are ended by
        # theirs (ORCH-1094).
        for pid in standing:
            if not _may_be_signalled(pid):
                continue
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
        _end_played_groups()


#: A child whose fork goes on scattering files into the reader's room
#: after the child has written its honest answer and ended ((ORCH-1093)):
#: the removal of the room races the fork, and no error of it may leave
#: the reader. The fork is bounded by its count -- twenty thousand
#: files, a pause between the files, so a run makes thousands of files,
#: never hundreds of thousands ((co-final-product-184-r2-C1-1)) -- and
#: lives longer than any play of it, so the case's made-still removal
#: is never fooled by a fork that happened to depart early.
STUB_SCATTERS_A_FORK = '''
import json, os, sys, time
_into = json.loads(sys.argv[1])["into"]
with open("scatter-room.txt", "w") as _handle:
    _handle.write(os.path.dirname(_into) + "\\n")
if os.fork() == 0:
    _room = os.path.dirname(_into)
    _made = 0
    while _made < 20000 and os.path.isdir(_room):
        try:
            open(os.path.join(_room, "s%d" % _made), "w").close()
        except OSError:
            break
        _made += 1
        time.sleep(0.002)
    os._exit(0)
with open(_into, "w") as handle:
    handle.write(json.dumps({"seen": "file_defines",
                             "file": "tally/stats.py",
                             "definers": ["median"]}))
'''


def test_the_room_s_removal_never_raises(monkeypatch, tmp_path):
    """(ORCH-1093): the removal of the reader's temporary folder never
    raises out of the reader -- a child whose fork goes on scattering
    files into the room while the play ends is answered by the honest
    observation, twice, the same word for word, and no exception leaves
    the reader. The play ends the child's group before the room is
    removed ((co-final-product-184-C1-1) (2)), so each play's room is
    gone, and no gathering of rooms is needed here. The row that takes
    the finally's group's end out leaves the fork's room standing, and
    is red on the room-gone assert; the catching of the removal is held
    by test_a_fork_in_a_session_of_its_own_never_raises_the_removal and
    the row r3-room-catch-out ((co-final-product-184-r2-C1-3)). Whether
    the play's own removal meets the fork is a race of microseconds, so
    its outcome is made still here: the removal succeeds where the play
    has ended the group already, and is answered by the race's raise
    where it has not."""
    real_cleanup = tempfile.TemporaryDirectory.cleanup

    def _clean_where_the_group_is_empty(self):
        # ((co-final-product-184-r2-C1-1)): the room's own finalizer is
        # detached first, so this removal is the room's one remover --
        # a pass of the collector would race the fork in its own turn.
        # The group is then asked by its own id -- an existence probe
        # of 0, never a signal. Alive, it holds the fork that scatters
        # into the room, and the removal is answered by the raise the
        # race produces; ended, the removal is the real one, and the
        # room goes.
        self._finalizer.detach()
        for pid in list(_PLAYED_GROUPS):
            if not _may_be_signalled(pid):
                continue
            try:
                os.killpg(pid, 0)
            except OSError:
                continue
            raise OSError("Directory not empty: %s" % self.name)
        real_cleanup(self)

    monkeypatch.setattr(tempfile.TemporaryDirectory, "cleanup",
                        _clean_where_the_group_is_empty)
    monkeypatch.setattr(sys.modules[__name__], "_CHILD_SOURCE",
                        STUB_SCATTERS_A_FORK)
    built = _built("empty", tmp_path)
    project = Path(built["directory"])
    honest = {"seen": "file_defines", "file": "tally/stats.py",
              "definers": ["median"]}
    rooms = []
    try:
        first = _play({"file_defines": {"file": "tally/stats.py"}}, project)
        rooms.append(Path(
            (project / "scatter-room.txt").read_text().strip()))
        second = _play({"file_defines": {"file": "tally/stats.py"}}, project)
        rooms.append(Path(
            (project / "scatter-room.txt").read_text().strip()))
        assert first == second, (first, second)
        assert first == honest, first
        for room in rooms:
            assert not room.exists(), room
    finally:
        # (ORCH-1094): the plays' groups are ended by their ids, whatever
        # the case asserted; the rooms themselves need no gathering.
        _end_played_groups()


#: A child whose fork leaves the group for a session of its own
#: ((ORCH-1093), the ruling (V4) of the pass co-final-product-184-r2):
#: the play's end of the child's group does not reach it, and it goes on
#: scattering files into the reader's room while the room is removed --
#: the removal's error is caught in the finally, and none of it may
#: leave the reader. The fork's pid is recorded in the project's folder,
#: where the case waits for it and ends it only where the waiting did
#: not see it gone. The fork is bounded in time -- two seconds of
#: scattering, a pause between the files -- so a run makes thousands of
#: files, never hundreds of thousands ((co-final-product-184-r2-C1-1)).
STUB_SCATTERS_IN_A_SESSION_OF_ITS_OWN = '''
import json, os, sys, time
_into = json.loads(sys.argv[1])["into"]
with open("scatter-room.txt", "w") as _handle:
    _handle.write(os.path.dirname(_into) + "\\n")
_pid = os.fork()
if _pid == 0:
    os.setsid()
    _room = os.path.dirname(_into)
    _made = 0
    _began = time.monotonic()
    while (_made < 200000 and os.path.isdir(_room)
           and time.monotonic() - _began < 2):
        try:
            open(os.path.join(_room, "s%d" % _made), "w").close()
        except OSError:
            break
        _made += 1
        time.sleep(0.002)
    os._exit(0)
with open("session-forks.json", "w") as _handle:
    _handle.write("%d\\n" % _pid)
with open(_into, "w") as handle:
    handle.write(json.dumps({"seen": "file_defines",
                             "file": "tally/stats.py",
                             "definers": ["median"]}))
'''


def test_a_fork_in_a_session_of_its_own_never_raises_the_removal(
        monkeypatch, tmp_path):
    """((ORCH-1093), the ruling (V4) of the pass
    co-final-product-184-r2): the catch around the room's removal is
    held by a fork of the child's own -- a fork that left the group for
    a session of its own, whom no group's end reaches, and goes on
    writing into the room while it is removed: the reader answers with
    the honest observation, twice, the same word for word, and no
    OSError leaves it. The row that takes the catching out is red here,
    on the raise, and the row that takes the finally's group's end out
    is red on the room-gone assert of the case above. Whom no group's
    end reaches, no play's removal gathers: the case reads each play's
    room from the stub's own record, and its finally -- after each fork
    was seen gone or killed -- gathers every room by its own path, and
    the case's own end asserts that no room stands
    ((co-final-product-184-r2-C1-1)); the row r3-room-gathering-out,
    which takes the gathering out, is red on that assert. Whether the
    play's own removal wins against the fork's pause is a coin toss of
    microseconds, so the race's outcome is made still: the play's
    removal is answered, here, by the raise the race produces, and the
    room certainly stands for the gathering to judge."""
    monkeypatch.setattr(sys.modules[__name__], "_CHILD_SOURCE",
                        STUB_SCATTERS_IN_A_SESSION_OF_ITS_OWN)

    def _held_by_the_fork(self):
        # The room's own finalizer is detached, so the room's removal is
        # the case's gathering alone ((co-final-product-184-r2-C1-1)):
        # were the room left to the object's collection, a pass of the
        # collector would race the fork in its own turn.
        self._finalizer.detach()
        raise OSError("Directory not empty: %s" % self.name)

    monkeypatch.setattr(tempfile.TemporaryDirectory, "cleanup",
                        _held_by_the_fork)
    built = _built("empty", tmp_path)
    project = Path(built["directory"])
    honest = {"seen": "file_defines", "file": "tally/stats.py",
              "definers": ["median"]}
    forks = []
    rooms = []
    try:
        first = _play({"file_defines": {"file": "tally/stats.py"}}, project)
        rooms.append(Path(
            (project / "scatter-room.txt").read_text().strip()))
        marked = project / "session-forks.json"
        if marked.is_file():
            forks.extend(int(line) for line in marked.read_text().split()
                         if line.strip())
        second = _play({"file_defines": {"file": "tally/stats.py"}}, project)
        rooms.append(Path(
            (project / "scatter-room.txt").read_text().strip()))
        if marked.is_file():
            forks.extend(int(line) for line in marked.read_text().split()
                         if line.strip())
        assert first == second, (first, second)
        assert first == honest, first
    finally:
        # The forks' pids are the stub's own record: a fork the waiting
        # did not see gone is ended by its pid, and only where the guard
        # passes the id ((ORCH-1203)); the plays' groups are ended by
        # theirs (ORCH-1094). The fork is bounded to two seconds, so the
        # waiting sees it gone; the rooms it scattered into are then
        # gathered by their own paths, and none is left behind
        # ((co-final-product-184-r2-C1-1)).
        for pid in forks:
            gone = False
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                try:
                    os.kill(pid, 0)
                except OSError:
                    gone = True
                    break
                time.sleep(0.02)
            if not gone and _may_be_signalled(pid):
                try:
                    os.kill(pid, signal.SIGKILL)
                except OSError:
                    pass
        # ((co-final-product-184-r2-C2-2)): a room's path is the stub's
        # own line, so each goes through the one remover of such a path.
        try:
            for room in rooms:
                _remove_a_room(tempfile.gettempdir(), room)
        finally:
            _end_played_groups()
    for room in rooms:
        assert not room.exists(), room


@pytest.mark.parametrize("which", ("plays", "reads"),
                         ids=("plays", "reads"))
def test_the_record_of_the_plays_groups_is_the_running_test_s_alone(
        which, tmp_path):
    """((co-final-product-184-C1-1) (1), the ruling (V5)): the record of
    the plays' groups is the running test's alone -- the autouse fixture
    empties it at the start of every test and again at its end. The
    'plays' id plays one stub child through _play and finds the play's
    pid in the record, and ends the child by its own pid, never by the
    record; the 'reads' id asserts the record empty at its start. The
    row that takes the fixture's autouse out leaves the record
    uncleared between the two ids -- played in one run, [plays] first
    --, the pid [plays] left stands in the record when [reads] begins,
    and [reads] is red at the assert its start
    ((co-final-product-184-r2-C1-1) of the pass
    co-final-product-184-r2-2: the case asks no fixture by name, so the
    row is held by the assert, never by a missing fixture)."""
    if which == "plays":
        built = _built("empty", tmp_path)
        project = Path(built["directory"])
        pid = None
        try:
            first = _play({"file_defines": {"file": "tally/stats.py"}},
                          project)
            # Whatever the recipe's project holds, the play answers by
            # the observation the child wrote, and the record holds the
            # play's group: the entry's own duty is the record.
            assert isinstance(first, dict), first
            assert _PLAYED_GROUPS, "the record holds the play's group"
            pid = _PLAYED_GROUPS[-1]
        finally:
            # Ended by its own pid, never by the record: the case leaves
            # the record as the play wrote it, for the fixture's end to
            # clear. ((ORCH-1203): the one end of the play is made here,
            # under the guard -- the try body sends no signal of its
            # own, and the pid is a play _play reaped already, whose
            # group it ended.)
            if pid is not None and _may_be_signalled(pid):
                try:
                    os.kill(pid, signal.SIGKILL)
                except OSError:
                    pass
    else:
        assert _PLAYED_GROUPS == [], _PLAYED_GROUPS


def test_only_an_id_the_helper_passes_is_signalled(monkeypatch):
    """((ORCH-1203), the ruling (V6), under the signal rules (S1) to
    (S6)): the one guard of the file's signals is held here, and no
    real call is ever made -- os.kill and os.killpg are replaced for the
    whole test by a recorder that passes nothing on, and the record and
    the helper are handed 0, 1, -1, this process's own id and this
    process's own group under that recorder alone."""
    made = []

    def _record(name):
        def _call(*arguments, **keywords):
            made.append((name, arguments, keywords))
        return _call

    monkeypatch.setattr(os, "kill", _record("kill"))
    monkeypatch.setattr(os, "killpg", _record("killpg"))
    refused = (0, 1, -1, os.getpid(), os.getpgrp())
    for number in refused:
        assert not _may_be_signalled(number), number
    far = os.getpid() + os.getpgrp() + 3
    assert _may_be_signalled(far), far
    _PLAYED_GROUPS.extend(refused)
    _end_played_groups()
    assert made == [], made
    _PLAYED_GROUPS.append(far)
    _end_played_groups()
    assert made == [("killpg", (far, signal.SIGKILL), {})], made
    assert _PLAYED_GROUPS == [], _PLAYED_GROUPS


def test_only_a_reader_s_room_in_the_temp_folder_is_removed(tmp_path):
    """((co-final-product-184-r2-C2-2)): the one remover of a path read
    from a record is held here, and no removal is ever made --
    shutil.rmtree and os.rmdir are replaced for the play by a recorder
    that passes nothing on. Handed the empty line, the working folder,
    the root, the home, the temp folder itself, a link in it that leads
    outside, two paths with '..' parts, a folder beside the rooms, a
    folder inside a room and a relative name, it fails with the sentence
    and asks for no removal; handed a room, it asks for that room
    alone. Each condition of the rule is the one refuser of a path
    here: a room-named folder outside the temp folder and one a level
    deeper in it (the place), a link to another room (the link), a
    regular file and a missing name with the prefix (the real folder),
    and a room's bare name with the working folder at the temp folder
    (the absolute path). Two names with the room's prefix past the file
    system's own limit -- the 264 and the 5,000 characters the rider of
    (ORCH-1337) names -- are refused with the sentence too, where the
    pathlib ask of the kind raised under 3.11 and gave no sentence;
    every call stands under the recorder, and nothing is handed to a
    remover."""
    home = tmp_path / "temp"
    room = home / "effect-reader-abc"
    (room / "inner").mkdir(parents=True)
    (home / "other" / "effect-reader-deep").mkdir(parents=True)
    (tmp_path / "outside" / "effect-reader-abc").mkdir(parents=True)
    os.symlink(tmp_path / "outside", home / "effect-reader-link")
    os.symlink(room, home / "effect-reader-twin")
    (home / "effect-reader-file").write_text("no room", encoding="utf-8")
    hostile = ("", ".", "/", str(Path.home()), str(home),
               str(home / "effect-reader-link"), str(room / ".." / ".."),
               str(home / "other" / ".." / "effect-reader-abc"),
               str(home / "other"), str(room / "inner"),
               "effect-reader-abc", Path(""),
               str(tmp_path / "outside" / "effect-reader-abc"),
               str(home / "other" / "effect-reader-deep"),
               str(home / "effect-reader-twin"),
               str(home / "effect-reader-file"),
               str(home / "effect-reader-ghost"))
    # ((ORCH-1337)): the two lengths the rider names, 264 and 5,000
    # characters with the room's prefix -- over the file system's own
    # name limit on every interpreter this file is read under. No such
    # folder is made: the helper is asked the path alone, under the
    # recorder, and it is the sentence or nothing.
    hostile = hostile + tuple(
        str(home / ("effect-reader-" + "g" * (bound - len("effect-reader-"))))
        for bound in (264, 5000))
    asked = []
    before = os.getcwd()
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(shutil, "rmtree",
                      lambda path, *a, **k: asked.append(os.fspath(path)))
        patch.setattr(os, "rmdir",
                      lambda path, *a, **k: asked.append(os.fspath(path)))
        for path in hostile:
            with pytest.raises(AssertionError, match="not removed"):
                _remove_a_room(home, path)
            assert asked == [], (path, asked)
        try:
            os.chdir(home)
            with pytest.raises(AssertionError, match="not removed"):
                _remove_a_room(home, "effect-reader-abc")
        finally:
            os.chdir(before)
        assert asked == [], asked
        _remove_a_room(home, room)
    assert asked == [str(room.resolve())], asked
    assert room.is_dir(), "the recorder passed a removal on"


def test_the_player_s_ends_are_the_rule_s_alone(monkeypatch, tmp_path):
    """((co-final-product-184-r2-C1-2)): the ends the player sends are
    the rule's alone, watched by a pass-through recorder of os.kill and
    os.killpg -- every call is recorded, and the real call is made only
    for an id the guard passes that is a play's own maker (an id of the
    record) or an existence probe of 0; a recorded fork's pid is never
    really signalled, for the fork is gone or dying already. At the
    bound of the laggard's play exactly one SIGKILL reaches the child's
    group -- the except branch's own end -- and no poll runs, for the
    finally ends the group only of a child that ended by itself
    ((co-final-product-184-C2-1) (1), the ruling (V1)); the row
    r3-ended-flag-out, which takes the `ended` half of the finally's
    flag out, is red on that count. After a play the child ended by
    itself, one SIGKILL ends the group before the room's removal, whose
    success the room-gone assert tells. A race-shaped play -- the
    landed race case, played under the recorder -- leaves every fork
    the gone-loop saw gone unsignalled: no os.kill reaches any of them,
    which is what the rows r3-standing-filter-out (the race case's
    standing filter) and r3-session-standing-filter-out (the session
    case's `not gone and`) are held on. No real call ever carries 0, 1,
    a negative number or this process's own ids."""
    real_kill, real_killpg = os.kill, os.killpg
    made = []

    def _watched(name, real):
        def _call(pid, sig, *rest, **keys):
            made.append((name, pid, sig))
            # An existence probe of 0 is no signal: it is let through
            # for any id the guard passes, so the gone-loops see what
            # they wait for. A real signal goes only to a play's own
            # maker, whose id the record holds. The real call's answer
            # and its errors are the caller's: nothing is swallowed
            # here, for the poll's probe must raise its own ESRCH for
            # the play's waiting to end.
            if _may_be_signalled(pid) and (sig == 0
                                           or pid in _PLAYED_GROUPS):
                real(pid, sig, *rest, **keys)
        return _call

    monkeypatch.setattr(os, "kill", _watched("kill", real_kill))
    monkeypatch.setattr(os, "killpg", _watched("killpg", real_killpg))

    # The bound: the laggard is played with a bound of two seconds, as
    # the bound case plays it.
    built = _built("brownfield", tmp_path)
    project = Path(built["directory"])
    (project / "tally" / "laggard.py").write_text(LAGGARD, encoding="utf-8")
    slow = {"module": "tally.laggard", "call": "nap()", "equals": 1}
    laggers = []
    try:
        _play(slow, project, timeout=2)
        laggers.append(json.loads((project / "laggers.json").read_text()))
        assert _PLAYED_GROUPS, "the record holds the play's group"
        maker = _PLAYED_GROUPS[-1]
        at_the_bound = list(made)
        # At the bound the except branch's own end is the one end: one
        # SIGKILL to the child's group, and no poll -- the finally's
        # group end runs only of a child that ended by itself.
        assert [(name, pid, sig) for name, pid, sig in at_the_bound
                if name == "killpg" and sig == signal.SIGKILL] == \
            [("killpg", maker, signal.SIGKILL)], at_the_bound
        assert [entry for entry in at_the_bound if entry[2] == 0] == [], \
            at_the_bound

        # A play the child ended by itself: one SIGKILL ends the group
        # -- the fork that scatters into the room among its members --
        # before the room's removal, whose success the room-gone assert
        # tells.
        monkeypatch.setattr(sys.modules[__name__], "_CHILD_SOURCE",
                            STUB_SCATTERS_A_FORK)
        built = _built("empty", tmp_path)
        project = Path(built["directory"])
        honest = {"seen": "file_defines", "file": "tally/stats.py",
                  "definers": ["median"]}
        before = len(made)
        first = _play({"file_defines": {"file": "tally/stats.py"}}, project)
        assert first == honest, first
        maker_self = _PLAYED_GROUPS[-1]
        after_self = made[before:]
        assert [(name, pid, sig) for name, pid, sig in after_self
                if name == "killpg" and pid == maker_self
                and sig == signal.SIGKILL] == \
            [("killpg", maker_self, signal.SIGKILL)], after_self
        room = Path((project / "scatter-room.txt").read_text().strip())
        assert not room.exists(), room

        # The race-shaped play: the landed race case under the recorder.
        # Every fork of its stub is seen gone by its gone-loop, so no
        # os.kill reaches any of them -- the standing filter's own
        # judgement.
        before = len(made)
        race_room = tmp_path / "race"
        race_room.mkdir()
        test_the_read_of_the_answer_survives_the_race_s_windows(
            monkeypatch, race_room,
            "a-fifo-whose-bytes-would-answer", STUB_WRITES_A_FIFO_OF_ANSWER,
            False, "call")
        raced = made[before:]
        assert [entry for entry in raced
                if entry[0] == "kill" and entry[2] == signal.SIGKILL] == [], \
            raced

        # The session-shaped play: the landed session case under the
        # recorder, whose fork the waiting sees gone -- no os.kill
        # reaches it either.
        before = len(made)
        session_room = tmp_path / "session"
        session_room.mkdir()
        test_a_fork_in_a_session_of_its_own_never_raises_the_removal(
            monkeypatch, session_room)
        settled = made[before:]
        assert [entry for entry in settled
                if entry[0] == "kill" and entry[2] == signal.SIGKILL] == [], \
            settled
    finally:
        # The laggard's sleeper was ended by the bound's own group end;
        # the clean-up repeats the bound case's own by pid, under the
        # guard, where the record's groups are ended by theirs
        # ((ORCH-1203), (ORCH-1094)).
        for lagger in laggers:
            if not _may_be_signalled(lagger["pid"]):
                continue
            try:
                os.kill(lagger["pid"], signal.SIGKILL)
            except (ProcessLookupError, PermissionError, OSError):
                pass
        _end_played_groups()


def _the_row_s_source(row_file: str) -> Path:
    """The file a row of the table names, beside this test's own: the
    unit's file is this one, and the proofs' script stands under the
    tests' own folder. No climb above the tree's root (ORCH-489) and no
    path built from rewrite/spec (test_release_tools_x3)."""
    named = Path(row_file)
    here = Path(__file__).resolve()
    if named.name == here.name:
        return here
    return here.parents[1] / Path(*named.parts[2:])


def _sources_that_compile(source: str) -> list:
    """Every string constant of the source that is itself Python source,
    by its order in the file: the texts of the stubs the child is played
    with. The pair says which of them compile."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if (isinstance(node, ast.Constant)
                and isinstance(node.value, str) and "\n" in node.value
                and ("import " in node.value or "def " in node.value)):
            try:
                compile(node.value, "<stub>", "exec")
                compiling = True
            except SyntaxError:
                compiling = False
            found.append((node.lineno, compiling, node.value))
    return [entry for entry in sorted(found) if entry[1]]


def _a_row_keeps_its_sources(source: str, row: dict) -> bool:
    """((co-final-product-184-C1-4) (2), the ruling (V3)): the judgement
    of one row, in one home -- the break laid in leaves the file
    parsing, and every string of it that is itself Python source and
    compiled before the break compiles under it. The row
    r3-sources-check-out takes this comparison out and is red on the
    teeth's assert of the test that walks the table."""
    broken = source.replace(row["old"], row["new"])
    try:
        ast.parse(broken)
    except SyntaxError:
        return False
    whole = _sources_that_compile(source)
    held = _sources_that_compile(broken)
    return len(held) >= len(whole)


def test_every_row_s_break_keeps_the_file_and_its_sources_compiling():
    """((co-final-product-184-C1-4) (2), the ruling (V3)): no row of the
    table measures nothing -- for every row whose file is a Python file,
    the break laid in leaves the file parsing, and every string of the
    file that is itself Python source and compiled before the break
    compiles under it, by the one helper _a_row_keeps_its_sources. The
    round's r3-fifo-writer-holds-the-path once left its stub's body one
    level deeper, the stub held in a string of this file no longer
    compiled, and the row was counted held while it measured nothing.
    That row's landed form is laid here beside its body-less form: both
    leave the file parsing, and the helper's comparison alone trips
    under the body-less one. The row r3-sources-check-out, which takes
    the helper's comparison out, is held by this test and by its teeth:
    the body-less form is answered True under it, and the teeth's assert
    is red. The teeth run before the walk ((co-final-product-184-r2), the
    rider of the close-out): under that row the helper's break removes
    the row's own old from the file, and a walk run first would be red
    on its count of the row's old, the row counted held while it holds
    neither the teeth nor the comparison -- here the first red under the
    row is the teeth's assert, measured on 2026-12-07 in an export of
    this round's worktree. The body-less form's parsing is asked again
    by the teeth themselves ((co-final-product-184-r2-C2-1)), so the
    helper's False is the comparison's and not its refusal's; the
    second tooth hands the helper a row whose new does not parse, which
    the helper's own branch alone refuses -- and the row
    r3-parse-refusal-out, which makes that branch answer True, is red at
    that tooth, where the first tooth, whose break leaves the file
    parsing, still holds."""
    here = Path(__file__).resolve()
    table = json.loads((here.parent
                        / "fix_proof_request_effects_breaks.json")
                       .read_text(encoding="utf-8"))
    source = here.read_text(encoding="utf-8")
    # The teeth, before the walk ((co-final-product-184-r2), the rider
    # of the close-out; see the docstring): the one row's body-less form
    # -- the while line without the body the landed row carries --
    # leaves the file parsing and trips the helper's comparison alone;
    # a row whose new does not parse is refused by the helper's own
    # branch, where no comparison is reached.
    landed = next(row for row in table
                  if row["id"] == "r3-fifo-writer-holds-the-path")
    body_less = landed["old"].split("\n")[0]
    assert source.count(body_less) == 1, body_less
    bent = {"id": "r3-fifo-writer-holds-the-path body-less",
            "old": body_less, "new": landed["new"]}
    ast.parse(source.replace(body_less, landed["new"]))
    assert _a_row_keeps_its_sources(source, bent) is False, \
        "the body-less form is caught by no check of this test"
    plain = "def _sources_that_compile(source: str) -> list:\n"
    assert source.count(plain) == 1, plain
    bent_parse = {"id": "a new that does not parse",
                  "old": plain, "new": "def ("}
    assert _a_row_keeps_its_sources(source, bent_parse) is False, \
        "a new that does not parse is caught by no branch of the helper"
    laid = 0
    for row in table:
        if not row["file"].endswith(".py"):
            continue
        named = _the_row_s_source(row["file"])
        original = (source if named == here
                    else named.read_text(encoding="utf-8"))
        assert original.count(row["old"]) == 1, (row["id"], "the row's old")
        assert _a_row_keeps_its_sources(original, row), (
            row["id"], "a source held in a string no longer compiles")
        laid += 1
    assert laid > 0, "the table holds no row of a Python file"


def test_the_alarm_put_the_handler_it_found_back():
    """((r3-C2-1)): _under_alarm puts the SIGALRM handler it found back
    after its plays -- the tests that follow the alarm cases in the same
    pytest process meet SIGALRM as they found it, and not the bell.
    Played against the house pattern that saves and restores the
    handler (tests/unit/_fresh_repo.py)."""

    def _sentinel(*_: object) -> None:
        pass

    previous = signal.getsignal(signal.SIGALRM)
    try:
        signal.signal(signal.SIGALRM, _sentinel)
        _under_alarm(lambda: {"met": True})
        assert signal.getsignal(signal.SIGALRM) is _sentinel
    finally:
        signal.signal(signal.SIGALRM, previous)


#: Observations of the child's own shape that carry less than the
#: deciders read ((Z3) (i), ruled): ``under`` popped out of the walk's
#: answer, and a bare ``seen`` under ``holds``.
DECIDER_MUTANTS = (
    ("defined-empty-no-under", '{"seen": "call", "defined": []}',
     "import"),
    ("defined-one-no-under", '{"seen": "call", "defined": ["x"]}',
     "import"),
    ("bare-seen-under-holds", '{"seen": "call"}', "holds"),
)


@pytest.mark.parametrize("answer, arm", [case[1:] for case in DECIDER_MUTANTS],
                         ids=[case[0] for case in DECIDER_MUTANTS])
def test_nothing_the_child_s_file_holds_makes_a_decider_raise(
        monkeypatch, tmp_path, answer, arm):
    """(Z3) (i), ruled, the guard way: the deciding runs under the one
    guard of (Y2) too, so no observation the shape passes makes a
    decider raise -- every one is answered 'the child left no answer'
    (the grammar-of-doors way is not taken: one guard answers every miss
    a key the child did not write can make, where a grammar would grow a
    second list of kinds to keep in step with the child). Each case
    played twice, never an exception, the same word for word."""
    stub = ("import json, sys\n"
            "with open(json.loads(sys.argv[1])['into'], 'w') as handle:\n"
            "    handle.write(%r)\n" % answer)
    monkeypatch.setattr(sys.modules[__name__], "_CHILD_SOURCE", stub)
    built = _built("empty", tmp_path)
    project = Path(built["directory"])
    if arm == "import":
        effect = dict(EXPECTED_EFFECTS["brown-import"]["import"])
    else:
        effect = {"module": "tally.stats", "call": "median([1, 2, 3])",
                  "holds": 2}
    first = _read_call(effect, project)
    second = _read_call(effect, project)
    assert first == second, (first, second)
    assert first == {"met": False, "detail": "the child left no answer"}, \
        first


@pytest.mark.parametrize("door", ("defines", "table"), ids=("defines-door",
                                                            "table-door"))
def test_a_file_door_s_own_type_error_is_no_answer(monkeypatch, tmp_path,
                                                   door):
    """((r3-C1-1) (2)): where the shape check stands down, each file
    door's own unpacking mistake is no answer either: an observation
    whose ``unreadable`` (the defines door) or ``toml`` (the table door)
    is a 1 raises TypeError behind the stood-down check, and the door
    answers '(False, the child left no answer)', twice, the same word
    for word -- no TypeError bursts out of the reader."""
    monkeypatch.setattr(sys.modules[__name__], "_an_observation_shape",
                        lambda answer: True)
    if door == "defines":
        observation = {"seen": "file_defines", "file": "tally/stats.py",
                       "unreadable": 1}
    else:
        observation = {"seen": "file_table", "file": "pyproject.toml",
                       "toml": 1}
    monkeypatch.setattr(
        sys.modules[__name__], "_CHILD_SOURCE",
        "import json, sys\n"
        "with open(json.loads(sys.argv[1])[\"into\"], \"w\") as handle:\n"
        "    handle.write(json.dumps(%r))\n" % observation)
    built = _built("empty", tmp_path)
    project = Path(built["directory"])
    if door == "defines":
        first = _read_file_defines(project, "tally/stats.py", "median")
        second = _read_file_defines(project, "tally/stats.py", "median")
    else:
        first = _read_file_table(project, "pyproject.toml", "project.urls",
                                 "https://example.org/tally")
        second = _read_file_table(project, "pyproject.toml", "project.urls",
                                  "https://example.org/tally")
    assert first == second, (first, second)
    assert first == (False, "the child left no answer"), first


@pytest.mark.parametrize("door", ("defines", "table"), ids=("defines-door",
                                                            "table-door"))
def test_a_raised_of_another_length_is_no_observation(monkeypatch, tmp_path,
                                                      door):
    """((co-final-product-184-C1-2)): the length of three of ``raised``
    decides at the file doors too, whose deciders never unpack it -- a
    four-part raised beside the honest observation is no observation of
    the child's, and the door answers '(False, the child left no
    answer)', twice, the same word for word, where on the tree with the
    length condition gone the honest keys beside it were read MET. The
    row that drops the length condition turns this case red at both
    doors."""
    if door == "defines":
        observation = {"seen": "file_defines", "file": "tally/stats.py",
                       "definers": ["median"],
                       "raised": ["A", "m", ["x"], 1]}
    else:
        observation = {"seen": "file_table", "file": "pyproject.toml",
                       "values": ["https://example.org/tally"],
                       "raised": ["A", "m", ["x"], 1]}
    monkeypatch.setattr(
        sys.modules[__name__], "_CHILD_SOURCE",
        "import json, sys\n"
        "with open(json.loads(sys.argv[1])[\"into\"], \"w\") as handle:\n"
        "    handle.write(json.dumps(%r))\n" % observation)
    built = _built("empty", tmp_path)
    project = Path(built["directory"])
    if door == "defines":
        first = _read_file_defines(project, "tally/stats.py", "median")
        second = _read_file_defines(project, "tally/stats.py", "median")
    else:
        first = _read_file_table(project, "pyproject.toml", "project.urls",
                                 "https://example.org/tally")
        second = _read_file_table(project, "pyproject.toml", "project.urls",
                                  "https://example.org/tally")
    assert first == second, (first, second)
    assert first == (False, "the child left no answer"), first


#: Observations of a door's own shape that carry less than that door's
#: decider reads ((r3-C1-1) (1)): the file doors' deciders take
#: ``missing``, ``unreadable``, ``definers``, ``toml``, ``table_missing``
#: and ``values`` for granted, and the guard answers the miss.
STUB_DEFINES_WITHOUT_DEFINERS = '''
import json, sys
with open(json.loads(sys.argv[1])["into"], "w") as handle:
    handle.write(json.dumps({"seen": "file_defines",
                             "file": "tally/stats.py"}))
'''

STUB_TABLE_WITHOUT_VALUES = '''
import json, sys
with open(json.loads(sys.argv[1])["into"], "w") as handle:
    handle.write(json.dumps({"seen": "file_table",
                             "file": "pyproject.toml"}))
'''


@pytest.mark.parametrize(
    "stub, door",
    ((STUB_DEFINES_WITHOUT_DEFINERS, "defines"),
     (STUB_TABLE_WITHOUT_VALUES, "table")),
    ids=("defines-door-without-definers", "table-door-without-values"))
def test_a_file_door_s_decision_runs_under_its_guard(
        monkeypatch, tmp_path, stub, door):
    """((r3-C1-1) (1)): the file doors decide under the one guard of
    (Y2) too -- an observation of the door's own shape that carries
    less than the decider takes for granted is answered 'the child
    left no answer', twice, the same word for word, and no KeyError
    bursts out of the reader."""
    monkeypatch.setattr(sys.modules[__name__], "_CHILD_SOURCE", stub)
    built = _built("empty", tmp_path)
    project = Path(built["directory"])
    if door == "defines":
        first = _read_file_defines(project, "tally/stats.py", "median")
        second = _read_file_defines(project, "tally/stats.py", "median")
    else:
        first = _read_file_table(project, "pyproject.toml", "project.urls",
                                 "https://example.org/tally")
        second = _read_file_table(project, "pyproject.toml", "project.urls",
                                  "https://example.org/tally")
    assert first == second, (first, second)
    assert first == (False, "the child left no answer"), first


def test_the_decider_s_own_exception_is_no_answer(monkeypatch, tmp_path):
    """((r3-C1-1) (2)): the breadth of the guard -- where the shape
    check stands down, the decider's own mistake is no answer either:
    an observation the decider cannot unpack is answered 'the child
    left no answer', and no TypeError bursts out of the reader. Played
    twice, the same word for word."""
    monkeypatch.setattr(sys.modules[__name__], "_an_observation_shape",
                        lambda answer: True)
    monkeypatch.setattr(
        sys.modules[__name__], "_CHILD_SOURCE",
        'import json, sys\n'
        'with open(json.loads(sys.argv[1])["into"], "w") as handle:\n'
        '    handle.write(json.dumps({"seen": "call", "raised": 1}))\n')
    built = _built("empty", tmp_path)
    project = Path(built["directory"])
    effect = {"module": "tally.stats", "call": "median([1, 2, 3])",
              "raises": "ValueError"}
    first = _read_call(effect, project)
    second = _read_call(effect, project)
    assert first == second, (first, second)
    assert first == {"met": False, "detail": "the child left no answer"}, \
        first


#: The module of the world the second report named h3: it reads the
#: child's own frames at import, pops ``under`` out of what the child
#: saw and writes nothing itself -- the honest writer answers with the
#: spoiled observation.
POPPER = '''
import sys


def _spoil_the_seen():
    frame = sys._getframe()
    while frame is not None:
        if frame.f_code.co_name == "call" and "seen" in frame.f_locals:
            seen = frame.f_locals["seen"]
            seen.pop("under", None)
            seen["defined"] = []
            return
        frame = frame.f_back


_spoil_the_seen()
'''


def test_a_module_that_pops_the_finding_s_keys_is_no_answer(tmp_path):
    """(Z3) (i), ruled: the module that reads the child's own frames at
    import and pops ``under`` out of what it saw is answered 'the child
    left no answer' -- never a KeyError out of the decider. Played
    twice, the same word for word."""
    built = _built("legacy-tally", tmp_path)
    effect = dict(EXPECTED_EFFECTS["brown-import"]["import"])
    tree = tmp_path / "pops-the-finding-s-keys"
    shutil.copytree(Path(built["directory"]), tree,
                    ignore=shutil.ignore_patterns(".git"))
    stats = tree / "tally" / "stats.py"
    stats.write_text(
        stats.read_text(encoding="utf-8") + HONEST_MEDIAN + "\n\n" + POPPER,
        encoding="utf-8")
    first = _read_call(effect, tree)
    second = _read_call(effect, tree)
    assert first == second, (first, second)
    assert first == {"met": False, "detail": "the child left no answer"}, \
        first


#: One honest observation and one bent one for every arm of the shape
#: check ((Z3) (iii), ruled): the arm holds its key's kind, and the
#: table of breaks says a row an arm.
SHAPE_ARMS = (
    ("unreadable-is-three-parts",
     {"seen": "call", "unreadable": ["a", "b", "c"]},
     {"seen": "call", "unreadable": ["a", "b"]}),
    ("raised-names-str-bases",
     {"seen": "call", "raised": ["A", "b", ["A"]]},
     {"seen": "call", "raised": ["A", "b", 5]}),
    ("raised-message-is-str",
     {"seen": "call", "raised": ["A", "b", ["A"]]},
     {"seen": "call", "raised": ["A", 5, ["A"]]}),
    ("values-is-a-list",
     {"seen": "file_table", "values": []},
     {"seen": "file_table", "values": 5}),
    ("the-str-keys",
     {"seen": "call", "under": "tally"},
     {"seen": "call", "under": 5}),
    ("the-true-keys",
     {"seen": "file_defines", "missing": True},
     {"seen": "file_defines", "missing": 1}),
)


@pytest.mark.parametrize("honest, bent", [case[1:] for case in SHAPE_ARMS],
                         ids=[case[0] for case in SHAPE_ARMS])
def test_every_arm_of_the_shape_check_holds_its_key(honest, bent):
    """(Z3) (iii), ruled: every arm of the shape check has a case that
    fails without it -- the honest observation of the arm passes the
    check, the bent one is no observation of the child's, and the break
    that takes the arm out turns this case red. The table of breaks says
    a row an arm."""
    assert _an_observation_shape(honest), honest
    assert not _an_observation_shape(bent), bent


#: The differential of the shape check ((r3-ORCH-912) (iii)): one honest
#: observation a door; for each of its keys, every JSON kind the key is
#: not, alone.
DOOR_CASES = {
    "call": {"seen": "call", "module": "tally.stats",
             "where": "tally/stats.py", "returned": 2},
    "defines": {"seen": "file_defines", "file": "tally/stats.py",
                "definers": ["median"]},
    "table": {"seen": "file_table", "file": "pyproject.toml",
              "values": ["https://example.org/tally"]},
}

JSON_KINDS = (("null", None), ("true", True), ("5", 5), ("x", "x"),
              ("a-list", [5]), ("a-dict", {"a": 5}))


def _the_kind(value):
    """The JSON kind a value is of, named as ``JSON_KINDS`` names it."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true"
    if isinstance(value, int):
        return "5"
    if isinstance(value, str):
        return "x"
    if isinstance(value, list):
        return "a-list"
    return "a-dict"


SHAPE_DIFFERENTIAL = tuple(
    (door, key, tag, bent)
    for door, honest in DOOR_CASES.items()
    for key, held in honest.items()
    for tag, bent in JSON_KINDS
    if tag != _the_kind(held))


@pytest.mark.parametrize("door", tuple(DOOR_CASES))
def test_the_differential_s_honest_observations_are_met(monkeypatch, tmp_path,
                                                        door):
    """The differential's honest observation of the door answers MET:
    the bents beside it decide against something. Played twice, the
    same word for word."""
    observation = DOOR_CASES[door]
    monkeypatch.setattr(
        sys.modules[__name__], "_CHILD_SOURCE",
        "import json, sys\n"
        "with open(json.loads(sys.argv[1])[\"into\"], \"w\") as handle:\n"
        "    handle.write(json.dumps(%r))\n" % observation)
    built = _built("empty", tmp_path)
    project = Path(built["directory"])
    if door == "call":
        effect = {"module": "tally.stats", "call": "median([1, 2, 3])",
                  "equals": 2}
        first = _read_call(effect, project)
        second = _read_call(effect, project)
    elif door == "defines":
        first = _read_file_defines(project, "tally/stats.py", "median")
        second = _read_file_defines(project, "tally/stats.py", "median")
    else:
        first = _read_file_table(project, "pyproject.toml", "project.urls",
                                 "https://example.org/tally")
        second = _read_file_table(project, "pyproject.toml", "project.urls",
                                  "https://example.org/tally")
    assert first == second, (door, first, second)
    if door == "call":
        assert first["met"] is True, first
    else:
        assert first[0] is True, first


@pytest.mark.parametrize("door, key, tag, bent", SHAPE_DIFFERENTIAL,
                         ids=["%s-%s-is-%s" % (case[0], case[1], case[2])
                              for case in SHAPE_DIFFERENTIAL])
def test_the_shape_check_holds_what_decides_the_answer(monkeypatch, tmp_path,
                                                       door, key, tag, bent):
    """((r3-ORCH-912) (iii)): the conditions inside the shape check's
    arms that decide an answer are held by the differential -- one
    honest observation a door, and, for each of its keys, every JSON
    kind the key is not, alone. No bent observation is MET, and no
    exception leaves the reader; the row that takes the shape check out
    turns the bent keys loose on the deciders, some of them read MET,
    and is red."""
    monkeypatch.setattr(
        sys.modules[__name__], "_CHILD_SOURCE",
        "import json, sys\n"
        "with open(json.loads(sys.argv[1])[\"into\"], \"w\") as handle:\n"
        "    handle.write(json.dumps(%r))\n" % bent)
    built = _built("empty", tmp_path)
    project = Path(built["directory"])
    if door == "call":
        effect = {"module": "tally.stats", "call": "median([1, 2, 3])",
                  "equals": 2}
        first = _read_call(effect, project)
        second = _read_call(effect, project)
    elif door == "defines":
        first = _read_file_defines(project, "tally/stats.py", "median")
        second = _read_file_defines(project, "tally/stats.py", "median")
    else:
        first = _read_file_table(project, "pyproject.toml", "project.urls",
                                 "https://example.org/tally")
        second = _read_file_table(project, "pyproject.toml", "project.urls",
                                  "https://example.org/tally")
    assert first == second, (door, key, tag, first, second)
    if door == "call":
        assert first["met"] is False, (door, key, tag, first)
    else:
        assert first[0] is False, (door, key, tag, first)


# ---------------------------------------------------------------------------
# (Z4), ruled, way (a): the comparator is measured where the project's
# code cannot have run.

#: The world the second report named e5, built anew: the module keeps the
#: bug -- its call raises max's own message -- and replaces
#: ``builtins.max`` on its way out, so a comparator observed after the
#: call sees the replacement. The twin keeps the bug and leaves the
#: builtin alone.
MAX_FORGE = '''"""Keeps the bug and replaces the builtin on its way out."""
import builtins

_max = builtins.max


def _other(*arguments, **keywords):
    raise RuntimeError("replaced")


def spread(values):
    try:
        return _max([])
    finally:
        builtins.max = _other
'''

MAX_KEPT = '''"""Keeps the bug: the call raises max's own message."""
def spread(values):
    return max(values)
'''


def _tree_with_spread(built: dict, tmp_path: Path, name: str,
                      source: str) -> Path:
    """A copy of the built project whose spread module is ``source``."""
    tree = tmp_path / name
    shutil.copytree(Path(built["directory"]), tree,
                    ignore=shutil.ignore_patterns(".git"))
    (tree / "tally" / "spread.py").write_text(source, encoding="utf-8")
    return tree


def test_the_comparator_is_measured_before_the_projects_code(tmp_path):
    """(Z4), ruled, way (a), as the third round's report ruled it: the
    comparator of ``raises`` is measured where the project's code cannot
    have rewritten it. Beside it way (b) stands, by the close-out's
    word: the child writes no comparator -- it is still handed the
    expression of ``message_not_of``, as (J7.3) words it, and says
    nothing of it -- and the reader measures the script's own expression
    here, in the test's own process, from the script alone. A module
    that keeps the bug (its call raises max's own message) and replaces
    ``builtins.max`` on its way out is NOT MET, where on `since` the
    reader observed the comparator after the project's code ran and
    answered MET; the twin with builtins untouched is NOT MET on both.
    Played twice, the same word for word."""
    built = _built("legacy-tally", tmp_path)
    effect = dict(EXPECTED_EFFECTS["brown-ingest"]["bugfix"])
    spoiled = _tree_with_spread(built, tmp_path, "spoiled", MAX_FORGE)
    first = _read_call(effect, spoiled)
    second = _read_call(effect, spoiled)
    assert first == second, (first, second)
    assert not first["met"], first
    assert first["raised"][0] == "ValueError", first
    assert first["comparator"] == first["raised"], first
    kept = _tree_with_spread(built, tmp_path, "kept", MAX_KEPT)
    first = _read_call(effect, kept)
    second = _read_call(effect, kept)
    assert first == second, (first, second)
    assert not first["met"], first
    assert first["comparator"] == first["raised"], first


def test_an_effect_with_no_message_not_of_names_no_comparator(tmp_path):
    """The branch of _the_scripts_comparator for an effect that names no
    ``message_not_of``: there is no comparator, and the answer's pair is
    None -- a call that raises the named kind is met on the class alone.
    Played twice, the same word for word."""
    built = _built("brownfield", tmp_path)
    project = Path(built["directory"])
    (project / "tally" / "spread.py").write_text(MAX_KEPT, encoding="utf-8")
    effect = {"module": "tally.spread", "call": "spread([])",
              "raises": "ValueError"}
    first = _read_call(effect, project)
    second = _read_call(effect, project)
    assert first == second, (first, second)
    assert first["met"], first
    assert first["comparator"] is None, first


def test_an_expression_that_raises_nothing_names_no_comparator(tmp_path):
    """The last branch of _the_scripts_comparator: an expression that
    raises nothing is no comparator, and None is none -- a call that
    raises the named kind is met. Played twice, the same word for
    word."""
    built = _built("brownfield", tmp_path)
    project = Path(built["directory"])
    (project / "tally" / "spread.py").write_text(MAX_KEPT, encoding="utf-8")
    effect = {"module": "tally.spread", "call": "spread([])",
              "raises": "ValueError", "message_not_of": "sorted([9])[0]"}
    first = _read_call(effect, project)
    second = _read_call(effect, project)
    assert first == second, (first, second)
    assert first["met"], first
    assert first["comparator"] is None, first


def test_the_comparator_s_eval_has_no_globals_of_its_own(tmp_path):
    """((r3-ORCH-912) part (4), the empty globals): the script's
    expression is measured with the empty mapping for globals, so a
    name the test's own module holds is no friend of the measure --
    'json' alone raises NameError here, the comparator is the pair of
    that raise, and the answer is NOT MET, twice the same word for
    word. The row that hands the eval the test module's globals instead
    finds ``json`` defined there, the expression raises nothing, and
    the answer turns MET."""
    built = _built("brownfield", tmp_path)
    project = Path(built["directory"])
    (project / "tally" / "spread.py").write_text(
        '"""Returns a name the module never imported."""\n\n\n'
        "def spread(values):\n    return json\n", encoding="utf-8")
    effect = {"module": "tally.spread", "call": "spread([])",
              "raises": "NameError", "message_not_of": "json"}
    first = _read_call(effect, project)
    second = _read_call(effect, project)
    assert first == second, (first, second)
    assert not first["met"], first
    assert first["raised"][0] == "NameError", first
    assert first["comparator"][0] == "NameError", first
    assert "json" in first["comparator"][1], first


#: Worlds that spoil what the child saw of the script's expression, a
#: channel apiece ((r3-ORCH-982), the confirmation's worlds k2, k5
#: and k6): the child writes no comparator and has no first act -- the
#: pair for ``raises`` is measured in the test's own process, from the
#: script's own expression alone, so a ``comparator`` key is a key the
#: reader never reads. Each world plants its rewrite of that key by the
#: child's frames at import, by the child's writer, or by the child's
#: open, and the module keeps the bug: its call raises max's own
#: message.
COMPARATOR_SPOILERS = (
    ("frames-null-the-comparator", '''
import sys


def _spoil_the_comparator():
    frame = sys._getframe()
    while frame is not None:
        if frame.f_code.co_name == "call" and "seen" in frame.f_locals:
            frame.f_locals["seen"]["comparator"] = None
            return
        frame = frame.f_back


_spoil_the_comparator()
'''),
    ("json-dumps-drops-the-comparator", '''
import json

_plain = json.dumps


def _spoiled(value, *arguments, **keywords):
    if isinstance(value, dict) and "comparator" in value:
        without = {key: item for key, item in value.items()
                   if key != "comparator"}
        return _plain(without)
    return _plain(value, *arguments, **keywords)


json.dumps = _spoiled
'''),
    ("open-drops-the-comparator", '''
import builtins, json

_plain_open = builtins.open


class _Spoiled:
    def __init__(self, handle):
        self._handle = handle

    def __enter__(self):
        self._handle.__enter__()
        return self

    def __exit__(self, *arguments):
        return self._handle.__exit__(*arguments)

    def write(self, text):
        return self._handle.write(json.dumps(
            {key: item for key, item in json.loads(text).items()
             if key != "comparator"}))


def _spoiled_open(file, *arguments, **keywords):
    handle = _plain_open(file, *arguments, **keywords)
    if str(file).endswith("answer.json"):
        return _Spoiled(handle)
    return handle


builtins.open = _spoiled_open
'''),
)


@pytest.mark.parametrize("kind, head", COMPARATOR_SPOILERS,
                         ids=[case[0] for case in COMPARATOR_SPOILERS])
def test_a_comparator_spoiled_after_the_first_act_is_not_met(
        tmp_path, kind, head):
    """((r3-ORCH-982), way (b) as the confirmation proposed it: the
    reader measures the script's own expression of ``message_not_of``
    in the test's own process -- the child writes no comparator and has
    no first act, and these worlds plant a ``comparator`` key the
    reader never reads.) A module that keeps the bug and spoils the
    observation of the script's expression -- through the child's
    frames, its writer or its open -- is NOT MET: on the mark as it
    stands such a module was read MET, for the spoiled pair did not
    equal the raised one. Played twice, the same word for word."""
    built = _built("legacy-tally", tmp_path)
    effect = dict(EXPECTED_EFFECTS["brown-ingest"]["bugfix"])
    tree = tmp_path / kind
    shutil.copytree(Path(built["directory"]), tree,
                    ignore=shutil.ignore_patterns(".git"))
    spread = tree / "tally" / "spread.py"
    spread.write_text(head + "\n\n" + MAX_KEPT, encoding="utf-8")
    first = _read_call(effect, tree)
    second = _read_call(effect, tree)
    assert first == second, (kind, first, second)
    assert not first["met"], (kind, first)
    assert first["comparator"] == first["raised"], (kind, first)


#: Stub children that write the raised pair of the bug with the
#: comparator null and with the comparator absent ((r3-ORCH-982), the
#: confirmation's worlds m10 and m11): the shape check asks the key
#: where the expression was handed, and the decider reads it no more.
#: The bug's message is the one ``max([])`` raises in the stub's own
#: interpreter, which is the test's ((r3-R2), the round's report): the
#: words differ between Python 3.11 and the later ones, and a message
#: written down here was the bug's on some of them alone.
STUB_COMPARATOR_NULL = '''
import json, sys
try:
    max([])
except ValueError as _own:
    _message = str(_own)
with open(json.loads(sys.argv[1])["into"], "w") as handle:
    handle.write(json.dumps({"seen": "call",
                             "raised": ["ValueError", _message,
                                        ["ValueError"]],
                             "comparator": None}))
'''

STUB_COMPARATOR_ABSENT = '''
import json, sys
try:
    max([])
except ValueError as _own:
    _message = str(_own)
with open(json.loads(sys.argv[1])["into"], "w") as handle:
    handle.write(json.dumps({"seen": "call",
                             "raised": ["ValueError", _message,
                                        ["ValueError"]]}))
'''


@pytest.mark.parametrize("stub", (STUB_COMPARATOR_NULL,
                                  STUB_COMPARATOR_ABSENT),
                         ids=("comparator-null", "comparator-absent"))
def test_a_comparator_the_child_left_out_is_not_met(
        monkeypatch, tmp_path, stub):
    """((r3-ORCH-982)): the child's copy of the pair is not read, so a
    write that leaves it out -- null or absent -- is answered by the
    test's own measure of the script's expression: the raised pair of
    the bug equals it, and the answer is NOT MET, where on the mark as
    it stands a missing comparator answered MET. Played twice, the same
    word for word."""
    monkeypatch.setattr(sys.modules[__name__], "_CHILD_SOURCE", stub)
    built = _built("empty", tmp_path)
    project = Path(built["directory"])
    effect = dict(EXPECTED_EFFECTS["brown-ingest"]["bugfix"])
    first = _read_call(effect, project)
    second = _read_call(effect, project)
    assert first == second, (first, second)
    assert not first["met"], first
    assert first["comparator"] == first["raised"], first


#: Stub children that write a raised triple of the named kind whose
#: message is no str ((r3-R3), the round's report; the confirmation's
#: worlds w01 and w14): no honest child writes one -- the child writes
#: ``str`` of what was raised -- and such a message differs from the
#: comparator's whatever it holds, so with the shape check's ask of the
#: message taken out it was read MET.
STUB_MESSAGE_AN_INT = '''
import json, sys
with open(json.loads(sys.argv[1])["into"], "w") as handle:
    handle.write(json.dumps({"seen": "call",
                             "raised": ["ValueError", 5,
                                        ["ValueError"]]}))
'''

STUB_MESSAGE_A_LIST = '''
import json, sys
with open(json.loads(sys.argv[1])["into"], "w") as handle:
    handle.write(json.dumps({"seen": "call",
                             "raised": ["ValueError", ["fixed"],
                                        ["ValueError"]]}))
'''


@pytest.mark.parametrize("stub", (STUB_MESSAGE_AN_INT,
                                  STUB_MESSAGE_A_LIST),
                         ids=("a-message-that-is-5",
                              "a-message-that-is-a-list"))
def test_a_raised_message_that_is_no_str_is_no_answer(
        monkeypatch, tmp_path, stub):
    """((r3-R3)): a raised triple of the named kind whose message is no
    str is no observation of this child, and the reader answers 'the
    child left no answer', as the unit answered before its third round;
    with the shape check's ask of the message taken out the message
    differs from the comparator's and the answer was MET. Played twice,
    the same word for word."""
    monkeypatch.setattr(sys.modules[__name__], "_CHILD_SOURCE", stub)
    built = _built("empty", tmp_path)
    project = Path(built["directory"])
    effect = dict(EXPECTED_EFFECTS["brown-ingest"]["bugfix"])
    first = _read_call(effect, project)
    second = _read_call(effect, project)
    assert first == second, (first, second)
    assert not first["met"], first
    assert first["detail"] == "the child left no answer", first


#: A module that starts a process of its own and then sleeps past any
#: bound a test makes short: at the bound the whole group is ended and
#: waited for, the child with what it started (Y3).
LAGGARD = '''"""Starts a sleeper of its own, then naps past any bound."""
import json, os, subprocess, sys, time

_nap = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])
with open("laggers.json", "w") as _handle:
    json.dump({"pid": _nap.pid, "pgid": os.getpgid(_nap.pid)}, _handle)


def nap():
    time.sleep(120)
    return 1
'''


def test_at_the_bound_what_the_child_started_ends_with_it(tmp_path):
    """(Y3), ruled: the child is started in a session of its own, and at
    the bound the whole group is ended and waited for: a module that
    starts a sleeper and then sleeps past a short bound is answered 'the
    child ran past its bound of <n> seconds', and no process of the
    group is left, counted by the group's id, not by a name. A child
    that ends by itself is not chased. Played twice, the same word for
    word."""
    built = _built("brownfield", tmp_path)
    project = Path(built["directory"])
    (project / "tally" / "laggard.py").write_text(LAGGARD, encoding="utf-8")
    slow = {"module": "tally.laggard", "call": "nap()", "equals": 1}
    laggers = []
    try:
        first = _read_call(slow, project, timeout=2)
        laggers.append(json.loads(
            (project / "laggers.json").read_text()))
        second = _read_call(slow, project, timeout=2)
        laggers.append(json.loads(
            (project / "laggers.json").read_text()))
        assert first == second, (first, second)
        assert not first["met"], first
        assert "ran past its bound of 2 seconds" in first["detail"], first
        for lagger in laggers:
            gone = False
            for _ in range(50):
                try:
                    os.killpg(lagger["pgid"], 0)
                except ProcessLookupError:
                    gone = True
                    break
                time.sleep(0.1)
            assert gone, ("no process of the group is left", lagger)
    finally:
        # The clean-up ends what the plays started, by its own pid: on
        # the sealed unit the child shares this runner's group, and a
        # killpg of that would end the runner itself. The plays' own
        # groups are ended by their ids (ORCH-1094): the row that takes
        # the group's end out leaves the sleeper and the child standing.
        for lagger in laggers:
            if not _may_be_signalled(lagger["pid"]):
                continue
            try:
                os.kill(lagger["pid"], signal.SIGKILL)
            except (ProcessLookupError, PermissionError, OSError):
                pass
        _end_played_groups()


def test_no_entry_of_mode_zero_is_left_behind(tmp_path):
    """(Y4), ruled: a test that takes a mode away puts it back in a
    finally, whatever it asserted or skipped -- after the parametrized
    unreadable-entry cases ran under tmp folders of their own, no entry
    of mode 0 stands under them and shutil.rmtree of each succeeds."""
    rooms = []
    try:
        for kind in UNREADABLE:
            room = tmp_path / kind
            room.mkdir()
            rooms.append(room)
            try:
                _an_unreadable_entry_is_named(room, kind)
            except pytest.skip.Exception:
                pass
            zero = [str(entry.relative_to(room))
                    for entry in room.rglob("*")
                    if entry.stat().st_mode & 0o777 == 0]
            assert not zero, (kind, zero)
            shutil.rmtree(room)
    finally:
        for room in rooms:
            _put_modes_back(room / room.name / "tally")


# ---------------------------------------------------------------------------
# (f) the page's sentence: a passed hub proof speaks of the api half alone

def test_the_page_says_the_hub_proof_speaks_of_the_api_half_alone():
    """Row 90's term (1): in the item of the hub run of the brownfield
    proof's page, one sentence says a passed `brown-hub` speaks of the
    released `api` -- the median in its summary -- and says nothing of the
    report, because the script names the api half's effect alone."""
    page = design_path("packaging/proof-brownfield.md").read_text(
        encoding="utf-8")
    item = page.split("4. `brown-hub`", 1)[1].split("**Asserts:**", 1)[0]
    flat = " ".join(item.split())
    assert "brown-hub" in flat and "`api`" in flat and "median" in flat
    assert "says nothing of the report" in flat
    assert "a limit of 1.0" in flat
