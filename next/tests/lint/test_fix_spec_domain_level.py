"""ORCH-739 (fix-spec-domain-level): the specification brings its domain
files level with what its later stages decided before the review reads them.

In eleven of thirteen greenfield legs the specification's review found a
domain statement that "still" called a decided point open, undecided or
provisional -- 34 findings, the largest single class of the census (148 in
all), four of them blocking -- because the domain analysis is written first,
the contracts and the requirements then decide its open points, and nothing
brings the domain files level. The round adds two sentences of method text
and nothing else:

- ``methods/requirements.md`` step 3 (the line that begins ``3. One contract
  a behaviour:``): after the contracts are written the product-owner closes
  the brief's decided points in the domain files in the same step, and again
  when a feasibility issue revises a contract -- the ruling of the
  orchestrating session of 2026-12-05 folds the feasibility round into the
  one sentence, so step 4 needs none.
- ``methods/domain-spec.md`` step 3 (the line that begins ``3. When the task
  gives findings:``): a stale-statement finding is fixed for every item of
  the domain files that calls the decided point open, not the cited one
  alone.

The round measured, on its base 35cd0690f5ebc063735228bfe6bc57c234e70432
(2026-12-05), that a requirements step may write the domain files: the
product-owner's agent file says "You write product specification files and
holdout scenarios only (enforced)"; the enforcing table
``py/vsdd/policy/walls.toml`` grants the row
``["vsdd-factory:product-owner"]`` the classes ``spec-product`` and
``holdout``; ``py/vsdd/policy/classes.toml`` gives ``spec-product`` the glob
``.factory/specs/product/**`` with ``write = "tools"``; and the domain
section files go under ``domain/`` of the product spec directory
(``methods/domain-spec.md`` step 1), which the product's own glob semantics
(``vsdd.globs.glob_regex``: ``**`` spans directories) holds. The last test
below reads those shipped tables and holds that measured fact by name, never
retyped.

Red first: the two sentence cases were written and run red on the base
(35cd0690), before the method change; the steps-4/5 pin case was green there
(the steps stand in the base already). Sizes measured on the base:
``methods/requirements.md`` 32 lines, 6,856 bytes; ``methods/domain-spec.md``
26 lines, 5,286 bytes. The landed lints that read the two methods and hold
their caps are ``tests/lint/test_agents_product_files.py`` (the flag methods
within 120 lines; the fixed-place and item-form sentences) and L-SIZE's
256-KiB file cap of ``shipped_lint.py`` -- the added sentences move the files
by hundreds of bytes against caps of lines 120 and bytes 262,144, so no
shortening was asked.
"""

from __future__ import annotations

from pathlib import Path

from vsdd import policy
from vsdd.globs import glob_regex

PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory"
METHODS = PLUGIN / "methods"

#: The two sentences, word for word as the round's ruling states them.
REQ_SENTENCE = (
    "A point of the brief that this step's contracts, the requirements or a "
    "supplement now decide is closed in the domain files in the same step, "
    "and again when a feasibility issue revises a contract: Grep `domain/` "
    "for the point's words; each item that calls it open, undecided or "
    "provisional says what was decided and cites the contract. They are your "
    "role's files."
)
DOM_SENTENCE = (
    "A finding that a statement is stale against a decision is fixed for "
    "every item of the domain files that calls the decided point open, not "
    "for the cited one alone."
)

#: Steps 4 and 5 of the requirements method, byte for byte as the round's
#: base (35cd0690) holds them: fix-plan-cover-claim's round is at work in
#: step 5, so the pin tells a collision loudly instead of by accident.
REQ_STEP_FOUR = (
    "4. Per feasibility issue: revise the contract, or say in `summary` why "
    "the contract stands."
)
REQ_STEP_FIVE = (
    "5. When the task gives findings: per blocking finding read the cited "
    "file and clause, then change the artifact or dispute the finding with "
    "evidence; advisory findings where cheap. One `resolutions` entry a key: "
    "`fixed` (`commit` stays empty) or `disputed` with the evidence in "
    "`note`. A missing key reads as fixed. A fix that is another role's file "
    "is `disputed`, naming the role."
)


def _text(name: str) -> str:
    return (METHODS / name).read_text(encoding="utf-8")


def _step_three(name: str) -> str:
    """The one line of the method that begins ``3. ``: the step the round's
    sentence is bound to."""
    lines = [line for line in _text(name).split("\n") if line.startswith("3. ")]
    assert len(lines) == 1, (name, len(lines))
    return lines[0]


def test_requirements_step_three_levels_the_domain_files():
    """The requirements method's step 3 carries the levelling sentence,
    whole, once, and names `domain/` with the three staleness words the
    review kept finding in the domain files."""
    text = _text("requirements.md")
    assert text.count(REQ_SENTENCE) == 1, text.count(REQ_SENTENCE)
    line = _step_three("requirements.md")
    assert REQ_SENTENCE in line, line[-500:]
    assert "`domain/`" in line, line[-200:]
    # The three words the review found falsely marking decided points.
    assert "open" in line and "undecided" in line and "provisional" in line
    # The sentence is step 3's tail: the step still begins as the base does.
    assert line.startswith("3. One contract a behaviour:"), line[:60]


def test_requirements_step_three_covers_the_feasibility_revision():
    """The sentence folds the feasibility round in: a contract revised by a
    feasibility issue reopens the duty without a second sentence in step 4."""
    line = _step_three("requirements.md")
    assert (
        "and again when a feasibility issue revises a contract" in line
    ), line[-500:]


def test_requirements_step_three_names_the_citation_duty():
    """Each stale item says what was decided and cites the contract: the
    citation is what the review's findings asked for by name."""
    line = _step_three("requirements.md")
    assert "says what was decided and cites the contract" in line, line[-500:]


def test_requirements_steps_four_and_five_keep_their_base_bytes():
    """Step 4 and step 5 stand byte for byte as the base holds them: this
    round touches the step-3 line alone, and fix-plan-cover-claim is at work
    in step 5 -- a word changed there must meet the other round's hunk, not
    slip past it."""
    lines = _text("requirements.md").split("\n")
    step_lines = {line[0]: line for line in lines if line[:3] in ("4. ", "5. ")}
    assert sorted(step_lines) == ["4", "5"], sorted(step_lines)
    assert step_lines["4"] == REQ_STEP_FOUR, step_lines["4"]
    assert step_lines["5"] == REQ_STEP_FIVE, step_lines["5"]


def test_domain_spec_step_three_widens_the_stale_statement_fix():
    """The domain method's step 3 carries the widening sentence, whole, once:
    a stale statement is fixed for every item that calls the decided point
    open, which is what stops the review's second and third passes finding
    the sibling files one item a pass."""
    text = _text("domain-spec.md")
    assert text.count(DOM_SENTENCE) == 1, text.count(DOM_SENTENCE)
    line = _step_three("domain-spec.md")
    assert DOM_SENTENCE in line, line[-500:]
    assert line.startswith("3. When the task gives findings:"), line[:60]


def test_domain_spec_step_three_goes_beyond_the_cited_item():
    """The widening's load-bearing words, held apart so a break of the clause
    alone is loud: not for the cited one alone."""
    line = _step_three("domain-spec.md")
    assert "not for the cited one alone" in line, line[-500:]


def test_the_product_owner_may_write_the_domain_files():
    """The round's measure, held as data (read, never retyped): the
    product-owner's wall row grants the class the domain files live in, the
    class's glob covers ``domain/`` under the product spec directory by the
    product's own glob semantics, and the class is writable by the file
    tools. Walks are held non-empty by name, not by count."""
    walls = policy.load("walls")
    row = walls["vsdd-factory:product-owner"]
    grants = list(row["write"])
    assert grants, grants
    assert "spec-product" in grants, grants
    assert "holdout" in grants, grants
    classes = policy.load("classes")
    spec_product = classes["spec-product"]
    assert spec_product["write"] == "tools", spec_product["write"]
    globs = list(spec_product["globs"])
    assert globs, globs
    assert ".factory/specs/product/**" in globs, globs
    # The product's own glob semantics: `**` spans directories, so the
    # domain files of the product spec directory are in the class.
    for domain_file in (
        ".factory/specs/product/domain/capabilities.md",
        ".factory/specs/product/domain/assumptions.md",
    ):
        assert any(
            glob_regex(g).match(domain_file) for g in globs
        ), (domain_file, globs)


if __name__ == "__main__":
    import os
    import sys

    sys.exit(__import__("pytest").main([os.path.abspath(__file__), "-q"]))
