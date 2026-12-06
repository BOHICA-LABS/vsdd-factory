"""The close-out's last product round (co-final-product-27, 2026-12-06).

Two limits of 1.0 are said where a user reads them, each sentence checked
against the code on b2e87baa:

- P3COV-04: 1.0 measures no coverage — ``commands.coverage`` is accepted
  and no gate runs it (the release gate's coverage row reads
  ``coverage.min`` alone, D10; the wave gate's ``DESIGN_CHECKS`` has no
  coverage), and nothing records the real service again for the
  clone-fidelity check (said in next/docs/configuration.md and in the
  /vsdd-factory:maintain section of next/docs/running-the-pipeline.md; the
  ``commands.coverage`` row of tables/config-keys.toml no longer says the
  wave gate runs it).
- D36R-F-1, as USER row 85 part (2) was answered on 2026-12-06: the
  script-origin backstop that decision D36, clause 2, allows for is not
  built in 1.0 (next/docs/troubleshooting.md; topics/script-origin.md,
  topics/script-origin-limit.md and the D36 entry of decisions-later.md
  carry the dated answer).
- ORCH-835 (co-final-product-84's close-out round, 2026-12-06): the limit
  sentence and the user pages say whose headless run the after-the-run
  check belongs to — the factory's own test runs — and that nothing checks
  a run of yours again, headless or interactive
  (packaging/script-origin-docs.md, next/docs/configuration.md,
  next/docs/architecture.md).

The design's pages and tables are read through ``tests.design.design_path``,
never by a path built from ``rewrite/spec``.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

from tests.design import design_path

NEXT = Path(__file__).resolve().parents[2]
DOC = NEXT / "docs"


def _flat(text: str) -> str:
    return " ".join(text.split())


def _config_keys_table() -> str:
    return design_path("tables/config-keys.toml").read_text(encoding="utf-8")


def test_configuration_page_names_both_limits():
    """The page where the [commands] keys are described carries both
    sentences of the coverage and clone-fidelity limit."""
    text = _flat((DOC / "configuration.md").read_text(encoding="utf-8"))
    assert text, "configuration.md is read"
    assert (
        "`commands.coverage` is accepted but no gate runs it, and a "
        "`coverage.min` floor fails `vsdd gate release` until you remove it."
    ) in text
    assert (
        "it only replays a recording made of the real service against the "
        "fake: nothing records the real service again"
    ) in text


def test_maintain_section_names_both_limits():
    """The /vsdd-factory:maintain section says what the sweep's fidelity
    replay does not catch and that no sweep measures coverage."""
    text = _flat((DOC / "running-the-pipeline.md").read_text(encoding="utf-8"))
    assert text, "running-the-pipeline.md is read"
    assert (
        "it will not notice that the real service has changed: record its "
        "behaviour again yourself when it does"
    ) in text
    assert (
        "no sweep measures coverage: `commands.coverage` is accepted and "
        "no gate runs it, and a `coverage.min` floor fails "
        "`vsdd gate release` until you remove it."
    ) in text


def test_coverage_spec_row_says_no_gate_runs_it():
    """The commands.coverage row no longer says the wave gate runs the key."""
    rows = tomllib.loads(_config_keys_table())["config_key"]
    named = [row for row in rows if row.get("key") == "commands.coverage"]
    assert len(named) == 1, "the commands.coverage row is walked"
    meaning = named[0]["meaning"]
    assert "no gate runs it in 1.0" in meaning
    assert "no gate reads the key" in meaning
    assert "the wave gate runs" not in meaning


def test_the_floor_s_reader_is_said_on_the_user_page():
    """What reads ``coverage.min`` in 1.0 is the release gate's coverage
    row (D10) — the check that fails while a floor stands, named on the
    user page; measured by
    tests/unit/test_gate_release_rows.py::test_coverage_refused, which
    this tree plays whole."""
    page = _flat((DOC / "configuration.md").read_text(encoding="utf-8"))
    assert "a `coverage.min` floor fails `vsdd gate release`" in page
    meaning = [
        row for row in tomllib.loads(_config_keys_table())["config_key"]
        if row.get("key") == "commands.coverage"
    ][0]["meaning"]
    assert "no gate reads the key" in meaning


def test_troubleshooting_names_the_second_check_and_its_limit():
    """The page that tells what a refusal is also says the origin check is
    no security boundary and that the second check is not in 1.0."""
    text = _flat((DOC / "troubleshooting.md").read_text(encoding="utf-8"))
    assert text, "troubleshooting.md is read"
    assert (
        "The second check decision D36 named for that case — the "
        "platform's own run record, read at the wave, verify and release "
        "gates through a run id and a session folder kept with each step "
        "record — is not in 1.0"
    ) in text
    assert (
        "so nothing measures a step's origin after a run has ended"
    ) in text
    assert (
        "after a run has ended nothing shipped with the plugin measures a "
        "step's origin again"
    ) in text


def test_script_origin_pages_carry_the_dated_answer():
    """The design's pages say the decision and its date."""
    topic = _flat(
        design_path("topics/script-origin.md").read_text(encoding="utf-8"))
    assert (
        'Not in 1.0, by an answer of 2026-12-06 given on the user\'s behalf: '
        '[[topic:script-origin-limit]], "The backstop"'
    ) in topic
    assert (
        "not in 1.0, by an answer of 2026-12-06 given on the user's behalf, "
        "which the user can overrule; the limit and the answer are"
    ) in topic
    assert (
        "| The limit, the backstop not in 1.0, what was not probed |"
    ) in topic
    assert "the open backstop" not in topic
    limit = _flat(
        design_path("topics/script-origin-limit.md").read_text(encoding="utf-8"))
    assert (
        "## The backstop of clause 2: not in 1.0, by an answer given on "
        "the user's behalf on 2026-12-06"
    ) in limit
    assert (
        "The answer was given on the user's behalf on 2026-12-06, and the "
        "user can overrule it. It is recorded under D36 in "
        "[[doc:decisions-later]]: the backstop is not built in 1.0"
    ) in limit
    assert (
        "what was asked about that, and the answer given on the user's "
        "behalf on 2026-12-06, are in the next section"
    ) in limit
    built = _flat(
        design_path("topics/decisions-built.md").read_text(encoding="utf-8"))
    assert (
        "The backstop of clause 2 is not in 1.0, by an answer given on the "
        "user's behalf on 2026-12-06 ([[doc:decisions-later]])."
    ) in built


def test_origin_docs_say_whose_run_is_checked_again():
    """ORCH-835: the limit sentence and the pages that carry it say whose
    headless run the after-the-run check belongs to — the factory's own
    test runs (O-DRIVER, next/tests/e2e/origin_driver.py, called by the
    test tiers' drivers alone) — and that nothing checks a run of yours
    again, headless or interactive."""
    pack = _flat(
        design_path("packaging/script-origin-docs.md").read_text(encoding="utf-8"))
    assert (
        "The factory's own test runs check a headless run again afterwards"
    ) in pack
    assert (
        "Nothing checks a run of yours again, headless or interactive."
    ) in pack
    config = _flat((DOC / "configuration.md").read_text(encoding="utf-8"))
    assert (
        "The factory's own test runs check a headless run again afterwards"
    ) in config
    assert (
        "Nothing checks a run of yours again, headless or interactive."
    ) in config
    arch = _flat((DOC / "architecture.md").read_text(encoding="utf-8"))
    assert (
        "the factory's own test runs check a headless run again afterwards"
    ) in arch
    assert (
        "Nothing checks a run of yours again, headless or interactive."
    ) in arch

