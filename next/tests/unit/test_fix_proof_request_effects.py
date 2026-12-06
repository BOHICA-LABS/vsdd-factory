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
import shutil
import subprocess
import sys
import tomllib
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
#: must answer it row for row.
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
    ("brown-hub", "delivery", "terminal", "vsdd config set delivery.mode local"),
    ("brown-hub", "feature", "session", "/vsdd-factory:feature Add the median to the summary and show it in the report intent=feature"),
    ("brown-import", "import", "terminal", "vsdd import --auto-allow extended"),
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


def _read_file_defines(project: Path, file: str, name: str) -> tuple:
    """The file-form ``defines`` read on the built project: a top-level
    function of that name, read as Python source. A file that is absent
    is not met."""
    path = project / file
    if not path.is_file():
        return False, f"no file {file}"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = [node.name for node in tree.body
             if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
    return name in names, f"top-level functions of {file}: {names}"


def _read_file_table(project: Path, file: str, table: str, value) -> tuple:
    """The file-form ``table``/``value`` read on the built project: the
    file, read as TOML, holds that value under that table, whatever the
    key is called."""
    path = project / file
    if not path.is_file():
        return False, f"no file {file}"
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    reached = data
    for part in table.split("."):
        reached = reached.get(part) if isinstance(reached, dict) else None
        if reached is None:
            break
    if not isinstance(reached, dict):
        return False, f"no table {table} in {file}"
    return value in reached.values(), f"the values of {table}: {list(reached.values())}"


def _call_reader() -> str:
    """The child's source: the test's own small reader, one home in
    ``_CHILD_SOURCE``."""
    return _CHILD_SOURCE


_CHILD_SOURCE = '''
import ast, importlib, json, sys
from pathlib import Path
sys.path.insert(0, "")


def main():
    payload = json.loads(sys.argv[1])
    answer = {"met": False, "detail": "", "got": ""}
    if "module" in payload:
        dotted, where = payload["module"], payload["module"]
    else:
        under, name = payload["under"], payload["find"]
        found = []
        for path in sorted((Path(".") / under).rglob("*.py")):
            try:
                tree = ast.parse(path.read_text(encoding="utf-8"))
            except SyntaxError:
                continue
            if any(isinstance(node, ast.FunctionDef) and node.name == name
                   for node in tree.body):
                found.append(path.as_posix())
        if len(found) != 1:
            answer["detail"] = ("%d file(s) under %s/ define %s: %s"
                                % (len(found), under, name, found))
            print(json.dumps(answer))
            return
        dotted = found[0][:-len(".py")].replace("/", ".")
        if dotted.endswith(".__init__"):
            dotted = dotted[:-len(".__init__")]
        where = found[0]
    answer["module"] = dotted
    answer["where"] = where
    try:
        module = importlib.import_module(dotted)
        value = eval(payload["call"], vars(module))
    except BaseException as exc:
        kind, message = type(exc).__name__, str(exc)
        if "raises" not in payload:
            answer["detail"] = "%s: %s" % (kind, message)
            print(json.dumps(answer))
            return
        comparator = None
        if "message_not_of" in payload:
            try:
                eval(payload["message_not_of"], {})
            except BaseException as other:
                comparator = [type(other).__name__, str(other)]
        answer["met"] = (kind == payload["raises"]
                         and [kind, message] != comparator)
        answer["raised"] = [kind, message]
        answer["comparator"] = comparator
        print(json.dumps(answer))
        return
    if "raises" in payload:
        answer["detail"] = "the call answers %r instead of raising" % (value,)
    elif "equals" in payload:
        answer["met"] = value == payload["equals"]
        answer["got"] = repr(value)
    elif "holds" in payload:
        answer["met"] = isinstance(value, dict)
        if answer["met"]:
            answer["met"] = payload["holds"] in value.values()
        answer["got"] = repr(value)
    print(json.dumps(answer))


main()
'''


def _read_call(effect: dict, cwd: Path) -> dict:
    """One call effect read in a child process of its own: the working
    folder the built project (the member's folder at the hub), a bound of
    60 seconds, the barest PATH, and never an import into this test's
    process."""
    payload = {key: effect[key] for key in
               ("module", "under", "find", "call", "equals", "holds",
                "raises", "message_not_of") if key in effect}
    done = subprocess.run(
        [sys.executable, "-I", "-B", "-c", _CHILD_SOURCE, json.dumps(payload)],
        cwd=cwd, capture_output=True, text=True, timeout=60,
        env={"PATH": "/usr/bin:/bin"},
    )
    assert done.returncode == 0, done.stdout + done.stderr
    return json.loads(done.stdout)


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
    # A file under ``under`` that does not parse (C1-3): the reader passes
    # it over -- it defines nothing -- and the honest definer beside it
    # still decides the finding.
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
    definer (met, tally.stats: the draft is passed over)."""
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
    assert plays["a-draft-that-does-not-parse"][0]["met"]
    draft_play = plays["a-draft-that-does-not-parse"][0]
    assert draft_play["module"] == "tally.stats", draft_play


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
