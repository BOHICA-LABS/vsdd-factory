"""fix-delta-bug-report (ORCH-612, part 1): the delta method's step 2 says
what a bug report is and what a changed contract is, and the words follow
the shipped tables.

Two sentences are appended to the end of step 2's line (a bug-fix request
reports the behaviour to change, never the behaviour wanted; a contract
that records that behaviour is a changed contract, a recovered contract
stating what the code does today); this lint is the line's hold: the three
carriers stand on the step-2 line exactly once, the line is held closed
(the base c1476a516 of 2026-12-05, then the two sentences, then
nothing), and the words rest on the shipped schema, on step 3's fields,
on the route's own rule (`vsdd.gates.feature_route.derive`, asked, never
changed) and on the recovery method's reason. A line found by its text:
no hash, no line number, no line count (ORCH-557, ORCH-567).

Red first, on the base: the carrier cases (1). Green on the base: the
bound and the both-directions cases (2) to (5) - the rule and the tables
are not this round's to change; they turn red if a later change takes the
ground from under the sentences. Measured on the base: the step-2 line
grows from 826 to 1,149 characters (under the 1,400 characters the
round's ruling bounds it by; topics/method-files.md bounds a method at
150 lines) and the file keeps its 26 lines.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from vsdd.gates import feature_route as FR

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
METHOD_PATH = PLUGIN / "methods" / "delta-analysis.md"
SCHEMA_PATH = PLUGIN / "schemas" / "delta-data.schema.json"
RECOVER_PATH = PLUGIN / "methods" / "recover-contracts.md"

#: Step 2's line as the base c1476a516 holds it, whole: the bound. Nothing
#: before the two appended sentences may move, so the line as it stands
#: begins with this text byte for byte.
BASE_STEP2 = (
    "2. What it touches: `vsdd -C <project dir> list contract --json` for the "
    "contracts in scope, `vsdd -C <project dir> refs <id> --json` for each id it "
    "names, and the module map, `modules.toml`: `vsdd -C <project dir> list "
    "module-map --json` answers with the map's file path, relative to the project "
    "directory, in its `rows[].path`, and a `Read` of that path under the project "
    "directory is allowed. "
    "`modules` holds the map's module names under whose `paths` a file the change "
    "touches lies; a file under no module's `paths` names no module; a module the "
    "change adds anew is named too, and having no row in the map it is never "
    "trivial. "
    "`critical_modules` holds the map's critical modules among `modules`. "
    "A map that is absent or cannot be read is said in the summary, and is never "
    "replaced by module names read off the source tree."
)

#: The step-2 line is found by its opening text, never by a number.
STEP2_OPEN = "2. What it touches:"
#: The field-writing step's opening: step 4 since the delta step's
#: met-request step (ORCH-678) stands before the fields are written.
STEP3_OPEN = "4. `Write`"

#: The module map's sentence, the base line's last: the two sentences stand
#: after it.
MODULE_MAP_SENTENCE = (
    "A map that is absent or cannot be read is said in the summary, and is "
    "never replaced by module names read off the source tree."
)

#: The two appended sentences, whole. The first is carrier (1a) itself.
SENTENCE_ONE = (
    "A request whose intent is `bug-fix` reports what is wrong: the behaviour "
    "it names is the behaviour to change, never the behaviour wanted."
)
SENTENCE_TWO = (
    "A contract that records that behaviour is a changed contract and its id "
    "goes in `contracts_changed`: a recovered contract states what the code "
    "does today, a defect as the code behaves."
)

#: Carriers (1b) and (1c), as the round words them.
CARRIER_TWO = (
    "A contract that records that behaviour is a changed contract and its id "
    "goes in `contracts_changed`"
)
CARRIER_THREE = (
    "a recovered contract states what the code does today, a defect as the "
    "code behaves"
)

#: Case (5): the sentences name no route and send nobody to a person.
FORBIDDEN_WORDS = ("route", "bugfix", "hotfix", "trivial", "standard",
                   "amendment", "decision", "ask")
CHOOSE_ROUTE_LINE = "Choose the route: the tool derives it from your delta data."
SHRINK_LINE = "Shrink the delta to reach a fast route."

#: The recovery method's own words, the reason's home (read, never edited).
RECOVERY_REASON = "stating what the code does today"
RECOVERY_DEFECT = "a defect is recorded as the code behaves, not as it ought to"


def _method_text() -> str:
    return METHOD_PATH.read_text(encoding="utf-8")


def _step2_line(text: str) -> str:
    lines = [line for line in text.splitlines() if line.startswith(STEP2_OPEN)]
    assert len(lines) == 1, lines
    return lines[0]


def _step3_line(text: str) -> str:
    lines = [line for line in text.splitlines() if line.startswith(STEP3_OPEN)]
    assert len(lines) == 1, lines
    return lines[0]


def _delta(**overrides) -> dict:
    """One delta of the nine keys, shaped as the leg's was (the model of
    test_fix_delta_module_map)."""
    base = {"intent": "bug-fix", "severity": "",
            "contracts_changed": ["BC-1.01.003"], "contracts_added": [],
            "modules": ["tally"], "critical_modules": [], "ui": False,
            "cross_repo": [], "files_estimate": 2}
    base.update(overrides)
    return base


# ---------------------------------------------------------------------------
# (1) the carriers, red first


def test_the_carriers_stand_once_on_the_step2_line():
    """Each carrier stands on the step-2 line exactly once: the first
    sentence whole, then its two heads. Red on the base, where the line
    carries neither sentence."""
    line = _step2_line(_method_text())
    for carrier in (SENTENCE_ONE, CARRIER_TWO, CARRIER_THREE):
        assert line.count(carrier) == 1, carrier


# ---------------------------------------------------------------------------
# (2) the bound and the order


def test_the_base_line_is_the_beginning_of_the_step2_line():
    """The bound: the base's step-2 line whole stands at the line's
    beginning byte for byte - the appended sentences may grow the line only
    at its end. Green on the base (there the line is the constant)."""
    line = _step2_line(_method_text())
    assert line.startswith(BASE_STEP2), line[: len(BASE_STEP2) + 80]


def test_the_step2_line_is_the_base_and_the_two_sentences():
    """The hold is closed, not by prefix: the line is the base's own, then
    the two sentences, then nothing. A sentence appended after the two -
    one that makes every bug report a changed contract, or one that sends
    the architect to ask the filer - is red here, where the word list and
    the carriers do not refuse it. With the landed
    test_fix_delta_module_map holding everything outside step 2 byte for
    byte, the method file is then held whole."""
    line = _step2_line(_method_text())
    assert line == BASE_STEP2 + " " + SENTENCE_ONE + " " + SENTENCE_TWO, line


def test_the_sentences_stand_after_the_module_maps_sentence():
    """Either the line is the base's own, or the three carriers stand on it
    and every one of them stands after the module map's sentence - moved
    before it, the base line is no longer the line's beginning and this is
    red. Green on the base."""
    line = _step2_line(_method_text())
    if line == BASE_STEP2:
        return
    after = line.find(MODULE_MAP_SENTENCE) + len(MODULE_MAP_SENTENCE)
    for carrier in (SENTENCE_ONE, CARRIER_TWO, CARRIER_THREE):
        at = line.find(carrier)
        assert at >= 0, carrier
        assert at > after, (carrier, line)


# ---------------------------------------------------------------------------
# (3) the words follow the shipped tables, and the tables still say what
# the words rest on


def test_the_schema_and_step3_name_the_field_the_sentence_names():
    """`contracts_changed` is a property and a required key of the shipped
    delta schema and a field step 3 names; `bug-fix` is a word of the
    schema's intent enum and of the route's own intent list. Green on the
    base."""
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    assert "contracts_changed" in schema["properties"]
    assert "contracts_changed" in schema["required"]
    assert "bug-fix" in schema["properties"]["intent"]["enum"]
    assert "`contracts_changed`" in _step3_line(_method_text())
    assert "bug-fix" in FR.intents()


def test_the_route_rule_turns_on_the_field_the_sentence_names():
    """Asked of the product's own function: a bug-fix delta that names a
    changed contract answers standard, the same delta with none answers
    bugfix; with the severity critical the two answers are standard and
    hotfix. Green on the base: the rule is not changed."""
    route, reasons = FR.derive(_delta(), critical=set())
    assert route == "standard", reasons
    assert "not a bugfix: contracts changed" in reasons, reasons
    route, reasons = FR.derive(_delta(contracts_changed=[]), critical=set())
    assert route == "bugfix", reasons
    route, reasons = FR.derive(_delta(severity="critical"), critical=set())
    assert route == "standard", reasons
    route, reasons = FR.derive(
        _delta(contracts_changed=[], severity="critical"), critical=set())
    assert route == "hotfix", reasons


# ---------------------------------------------------------------------------
# (4) the reason is the recovery method's own


def test_the_reason_is_the_recovery_methods_own():
    """The second sentence's reason - what a recovered contract is - is the
    recovery method's own words. Green on the base: the file is read, never
    edited; if those words go, this lint says so."""
    recovered = RECOVER_PATH.read_text(encoding="utf-8")
    assert RECOVERY_REASON in recovered
    assert RECOVERY_DEFECT in recovered


# ---------------------------------------------------------------------------
# (5) the sentences name no route and send nobody to a person


def test_the_sentences_name_no_route_and_send_nobody_to_a_person():
    """No word of the route's vocabulary, of the amendment or of asking a
    person stands in the two sentences (the tail of the line after the
    base's own); and the method's two Do-not lines - the route is the
    tool's, and no shrinking - still stand, once each."""
    line = _step2_line(_method_text())
    assert line.startswith(BASE_STEP2)
    sentences = line[len(BASE_STEP2):]
    for word in FORBIDDEN_WORDS:
        assert not re.search(rf"\b{re.escape(word)}\b", sentences, re.IGNORECASE), (
            word, sentences)
    text = _method_text()
    assert text.count(CHOOSE_ROUTE_LINE) == 1, CHOOSE_ROUTE_LINE
    assert text.count(SHRINK_LINE) == 1, SHRINK_LINE
