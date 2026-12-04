"""ORCH-169: a refusal tells the writer how a list is written in a factory
file's frontmatter. A list-typed key whose value is no list is refused with
the flat form (`<key> is a list: write <key>: [A, B] on one line, [] for
none`), a block list under its key is refused with the flat form named after
the flat-line sentence, and a bare scalar that holds an underscore and is no
number spelling is refused with the subset's words instead of the number
words. The shared planner sentence P2b carries the list form; every method
that carries P2b carries the clause. Through `vsdd validate --json`, through
the case table of the artifacts rule, and through the reader.

Measured on the base a649cc50 (2026-12-03): every refusal below raised
today's words (`must be a list, got str`; no list hint; `is a YAML number
spelling` for `snake_case`), so the assertions on the new words were red on
the base and green with the round's fix."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from tests.hooks import test_rule_tables as tables
from tests.hooks.test_runner import base_env
from tests.lint.test_agents_product_files import PLANNER_TEXT
from tests.unit._repo import make_project
from vsdd.frontmatter import FrontmatterError, parse

BIN = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "bin" / "vsdd"

#: The clause the planner sentence P2b gained (the round's ruling 4), and the
#: refusal words the three refusals name.
LIST_CLAUSE = "a list is one line, `key: [A, B]`, and `[]` for none"
P2B_SENTENCE = (
    "Frontmatter is flat: one `key: value` a line; a value holding a colon "
    "and a space goes in double quotes; a list is one line, `key: [A, B]`, "
    "and `[]` for none."
)

CASE_NAME = "a subsystem's bare depends_on list is refused with the flat form"

#: Bare list values the rehearsal's architect tried and the registry refuses.
TRIED_LIST_VALUES = (
    ("depends_on: SS-01 SS-02", "depends_on"),
    ("depends_on: SS-01, SS-02", "depends_on"),
    ("subsystems: SS-01, SS-02, SS-03", "subsystems"),
)

#: Bare values with an underscore that read as no number (the rehearsal's
#: title among them); the refusal names the subset, not a number spelling.
UNDERSCORE_VALUES = ("junit_runner.py and lint.py", "snake_case", "a_b", "v1_2")

#: Number spellings keep today's words: a leading ``+``, a hex or octal
#: lead, or digits with an optional sign, one dot or an exponent once the
#: underscores are out (1_000, -1_0, 1_000.5, 1_0e3).
NUMBER_SPELLINGS = ("1_000", "-1_0", "1_000.5", "1_0e3", "+5", "0x1F", "0o17",
                    "0_1", "01_000", "-0_5")


def vsdd(root: Path, *args: str):
    proc = subprocess.run([str(BIN), "-C", str(root), *args], capture_output=True, text=True)
    return proc.returncode, proc.stdout, proc.stderr


def write_artifact(root: Path, rel: str, frontmatter: str, body: str = "The ingest service.\n"):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\n{frontmatter}---\n\n{body}", encoding="utf-8")
    return rel


def error_problems(root: Path) -> list[dict]:
    """The problems of ``vsdd validate --json`` over the planted files."""
    code, out, err = vsdd(root, "validate", "--json")
    payload = json.loads(out)
    assert payload["ok"] is False, out + err
    return payload["problems"]


@pytest.mark.parametrize("line,key", TRIED_LIST_VALUES, ids=[a[0] for a in TRIED_LIST_VALUES])
def test_bare_list_value_is_refused_with_the_flat_form(line: str, key: str, tmp_path):
    """A list-typed key with a bare value names the one-line list form, in
    the words the ruling gives, and the old type wording is gone."""
    root = make_project(tmp_path)
    if key == "subsystems":
        rel = write_artifact(
            root,
            ".factory/specs/architecture/decisions/ADR-001.md",
            f'id: "ADR-001"\ntitle: One service\nstatus: proposed\n{line}\n',
            body="The decision.\n",
        )
    else:
        rel = write_artifact(
            root,
            ".factory/specs/architecture/SS-01.md",
            f'id: "SS-01"\ntitle: Ingest\nstatus: active\n{line}\n',
        )
    problems = [
        p
        for p in error_problems(root)
        if p["code"] == "frontmatter_invalid" and p["path"] == rel
    ]
    assert problems, error_problems(root)
    wanted = f"{key} is a list: write {key}: [A, B] on one line, [] for none"
    assert any(wanted in p["message"] for p in problems), problems
    joined = " ".join(p["message"] for p in problems)
    assert "must be a list" not in joined, joined


@pytest.mark.parametrize(
    "frontmatter",
    ['depends_on: [SS-01]', "depends_on:"],
    ids=["flow list", "empty key"],
)
def test_a_subsystem_the_round_does_not_touch_validates(frontmatter: str, tmp_path):
    """The form the reader takes validates, and an optional list left empty
    stays out of the refusals (nothing the reader accepts changes)."""
    root = make_project(tmp_path)
    rel = write_artifact(
        root, ".factory/specs/architecture/SS-01.md",
        f'id: "SS-01"\ntitle: Ingest\nstatus: active\n{frontmatter}\n',
    )
    code, out, err = vsdd(root, "validate", "--json")
    payload = json.loads(out)
    assert payload["ok"] is True, out + err
    assert [p for p in payload["problems"] if p["path"] == rel] == [], payload["problems"]


BLOCK_LIST_REL = ".factory/specs/architecture/SS-01.md"
BLOCK_LIST_FRONT = 'id: "SS-01"\ntitle: Ingest\nstatus: active\ndepends_on:\n- SS-02\n'
NO_KEY_FRONT = 'id: "SS-01"\ntitle: Ingest\nstatus: active\n- SS-02\n'
INDENTED_FRONT = 'id: "SS-01"\ntitle: Ingest\nstatus: active\n depends_on: [SS-02]\n'


def test_block_list_under_its_key_names_the_flat_form(tmp_path):
    """A list on lines of its own keeps the flat-line sentence and gains the
    flat list form with the key of the nearest empty key line."""
    root = make_project(tmp_path)
    rel = write_artifact(root, BLOCK_LIST_REL, BLOCK_LIST_FRONT)
    problems = [
        p for p in error_problems(root)
        if p["code"] == "frontmatter_invalid" and p["path"] == rel
    ]
    assert problems, error_problems(root)
    message = " ".join(p["message"] for p in problems)
    assert "not a flat key" in message, message
    assert "A list is written on its key's line: depends_on: [A, B]." in message, message


def test_dash_line_with_no_empty_key_above_names_the_generic_key(tmp_path):
    """Where no line above is a `key:` line with an empty value, the hint
    names the placeholder ``key`` and not a guessed key."""
    root = make_project(tmp_path)
    rel = write_artifact(root, BLOCK_LIST_REL, NO_KEY_FRONT)
    problems = [
        p for p in error_problems(root)
        if p["code"] == "frontmatter_invalid" and p["path"] == rel
    ]
    assert problems, error_problems(root)
    message = " ".join(p["message"] for p in problems)
    assert "A list is written on its key's line: key: [A, B]." in message, message


def test_a_space_led_line_keeps_today_words(tmp_path):
    """A line that begins with a space is refused as before, with no list
    hint (the hint is the dash line's)."""
    root = make_project(tmp_path)
    rel = write_artifact(root, BLOCK_LIST_REL, INDENTED_FRONT)
    problems = [
        p for p in error_problems(root)
        if p["code"] == "frontmatter_invalid" and p["path"] == rel
    ]
    assert problems, error_problems(root)
    message = " ".join(p["message"] for p in problems)
    assert "not a flat key" in message, message
    assert "A list is written" not in message, message


@pytest.mark.parametrize("value", UNDERSCORE_VALUES)
def test_bare_underscore_value_names_the_subset(value: str):
    """A bare value with an underscore that reads as no number is refused
    with the subset's words and no number wording."""
    with pytest.raises(FrontmatterError) as raised:
        parse(f"---\ntitle: {value}\n---\n")
    message = str(raised.value)
    assert "a bare value with an underscore is outside the subset: put it in quotes" in message, message
    assert "number spelling" not in message, message


@pytest.mark.parametrize("value", NUMBER_SPELLINGS)
def test_number_spellings_keep_their_words(value: str):
    """The number spellings keep today's words: digits, a leading ``+``, a
    hex or octal lead, one dot or an exponent, underscores permitted."""
    with pytest.raises(FrontmatterError) as raised:
        parse(f"---\ntitle: {value}\n---\n")
    assert f"{value!r} is a YAML number spelling; quote it to keep it as text" in str(raised.value)


def test_quoted_underscore_value_is_taken():
    assert parse('---\ntitle: "junit_runner.py and lint.py"\n---\n') == {
        "title": "junit_runner.py and lint.py"
    }


def test_the_case_table_case_blocks_the_subsystem_with_the_form(tmp_path):
    """The round's case in the artifacts rule's table, run in process: the
    write is blocked `frontmatter_invalid` and the refusal carries the flat
    list form (the table's launcher leg runs it under each interpreter)."""
    case = next(case for case in tables.cases() if case["name"] == CASE_NAME)
    payload_text, project, body = tables.case_payload(tmp_path, case)
    mode = tables.case_mode(body)
    code, _out, err = tables.helpers.run_hook(payload_text, mode, env=base_env(project))
    assert code == 10, err
    assert "artifacts/frontmatter_invalid" in err, err
    assert "depends_on is a list: write depends_on: [A, B] on one line, [] for none" in err, err
    assert "must be a list" not in err, err


def test_planner_sentence_names_the_list_form():
    """The one home of P2b in code carries the list clause."""
    assert P2B_SENTENCE in PLANNER_TEXT["P2b"]
    assert LIST_CLAUSE in PLANNER_TEXT["P2b"]


def test_every_method_that_carries_p2b_carries_the_list_clause():
    """Every method whose text carries the P2b sentence carries the clause
    (19 method files at the base; the walk is by name, no count pinned)."""
    methods = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "methods"
    carriers = [
        path for path in sorted(methods.glob("*.md")) if "Frontmatter is flat" in path.read_text(encoding="utf-8")
    ]
    names = {path.name for path in carriers}
    assert {"architecture.md", "story.md", "recover-contracts.md"} <= names
    lacking = [path.name for path in carriers if LIST_CLAUSE not in path.read_text(encoding="utf-8")]
    assert lacking == [], lacking
