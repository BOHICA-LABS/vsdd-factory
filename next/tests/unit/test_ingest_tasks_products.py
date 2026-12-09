"""ORCH-129, ORCH-135, ORCH-136: the ingest's tasks know where their inputs are.

The facts, red at this round's base (commit 1062fe915d64, the sealed tree
of the round fix-ingest-verify) for the sentences and the constant:

- the synthesize batch's ``contracts`` row keeps its inventory sentence and
  carries, after it, the product spec directory sentence and the module map
  sentence with the subsystem rule, in the source words the script is
  written in;
- the ``synthesize`` step's task keeps its own words and carries the
  product spec directory sentence and the recovered contracts sentence;
- the constant ``PRODUCT`` is the root the rows [contract], [domain-spec]
  and [supplement] of the shipped policy table share (their globs open with
  ``.factory/specs/product/contracts/``, ``/domain/`` and
  ``/supplements/``), and the [module-map] glob is ``ARCH`` plus
  ``/modules.toml``;
- the shared head ``open`` names no product directory: the sentence is the
  two rows', not every task's (the analyzer's chains, the architect and the
  security reviewer write nothing under the product directory).

Measured at the base on 2026-12-02 with the unit's own scenario runner (the
scenario ``clean``, a first ingest whose stub project is /proj): the
contracts task ended at its inventory sentence and the domain task at
"after an ingest.". The ordering of the batch's rows is held by the node
suite (ingest.test.mjs, ``syn::product_dirs``); the breaks of this round
live beside it, in ingest_tasks_breaks.json.

Standard library only."""

from __future__ import annotations

import pytest
import re
import tomllib
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
SCRIPT = NEXT / "plugins" / "vsdd-factory" / "workflows" / "ingest.js"
POLICY = NEXT / "plugins" / "vsdd-factory" / "py" / "vsdd" / "policy" / "artifacts.toml"

# The sentences in the script's source words: ``${PRODUCT}`` and ``${ARCH}``
# are the script's own constants, as the rows spell them.
PRODUCT_SENTENCE = "Product spec directory: ${PRODUCT}."
MODULE_MAP_SENTENCE = (
    "Module map: ${ARCH}/modules.toml; a contract's subsystem is the one it"
    " gives the contract's module in the map."
)
CONTRACTS_SENTENCE = "Recovered contracts: ${PRODUCT}/contracts."
# The contracts row names its inventory through the script's own twin since
# co-final-product-298 (ORCH-1474: a member's run at a hub reads the member's
# inventory): the row's source words are the first constant, and what they
# name where the run has no member (a single project, a hub-level run) is the
# second, the words the row was written in before, read from the twins'
# own lines by ``_no_member_file``.
INVENTORY_SENTENCE = "Inventory: ${memberFile('inventory')}."
INVENTORY_SENTENCE_NO_MEMBER = "Inventory: ${DIR}/inventory.md."
DOMAIN_WORDS = "Write the product domain specification of the codebase, after an ingest."


def _own_region() -> str:
    """The script's own text, below the closing stamped-prelude marker."""
    text = SCRIPT.read_text(encoding="utf-8")
    # Assembled, not quoted: the build's guard names a file a stamped marker
    # is quoted in outside the stamping scope (tools/build.py, step 6).
    marker = "// <<< stamped" + ":prelude"
    at = text.find(marker)
    assert at != -1, "the script carries no closing stamped-prelude marker"
    return text[at:]


def _constant(name: str) -> str:
    """The value of a ``const`` string in the script's own region."""
    match = re.search(rf"^const {name} = '([^']+)'", _own_region(), re.M)
    assert match, f"the script names no constant {name}"
    return match.group(1)


def _row_block(rows_text: str, opener: str) -> str:
    """One batch row's task text, from its opening to the row's real close.

    As the script writes every row of a batch, the row closes with the
    ``],`` that ends a line and is followed by the next row's opening
    bracket or by the batch's closing bracket; a ``],`` inside a task text
    (a pair in mid-line, as the toolchain sentence's ``[flags], the``)
    never ends a row. The bound: a ``],`` at a line's end inside a
    template literal that spans lines, followed by a line opening with
    ``['`` or ``]``, would end the row there; the script writes each task
    line as its own literal joined by `` +``, so no task line ends in the
    pair. And a close the scan skips (spaces trailing it, a comment line
    between rows) puts the next row's opener inside the block: the assert
    below refuses such a block, so a skipped close is red and not a false
    pass.
    """
    at = rows_text.find(opener)
    assert at != -1, f"the synthesize batch has no row {opener!r}"
    block = _row_to_the_close(rows_text, at, opener)
    later = [
        line for line in block.split("\n")[1:]
        if line.lstrip(" \t").startswith("['")
    ]
    assert not later, (
        f"the block of the row {opener!r} holds a second row's opener:"
        " the row's close was skipped"
    )
    return block


def _row_to_the_close(rows_text: str, at: int, opener: str) -> str:
    """The scan for the row's close; the close's rule is stated in _row_block."""
    scan = at
    while True:
        at_pair = rows_text.find("],", scan)
        assert at_pair != -1, f"the row {opener!r} never closes"
        scan = at_pair + 2
        if rows_text[at_pair + 2:at_pair + 3] != "\n":
            continue  # the pair stands inside a task text, not at a line's end
        follower = rows_text[at_pair + 3:].lstrip(" \t")
        if follower.startswith("['") or follower.startswith("]"):
            return rows_text[at:at_pair]


def _no_member_file(base: str) -> str:
    """The path ``memberFile(base)`` names where the run has no member.

    Read from the script's two twins in its own region, in the source words
    they are written in: ``memberBase`` has a member's arm and a no-member
    arm, and ``memberFile`` lays ``memberBase(base)`` under the analysis
    directory. The answer is ``memberFile``'s template with the no-member
    arm in the place of the call and ``base`` in the place of the
    parameter: for ``inventory`` the file the contracts row named before
    the twins stood. This file reads the twins' source words; it does not
    read which runs take the no-member arm. What a run really prints is
    the node suite's: ingest.test.mjs ``syn::product_dirs`` holds a single
    project's contracts prompt, and ingest_member_run.test.mjs holds a
    hub-level run's (``open::hub``) and a member's run's (its
    ``open::member`` tests: the member's run names its own file).
    """
    text = _own_region()
    twin = re.search(
        r"^  const memberBase = \(base\) => runMember \? `([^`]*)` : `([^`]*)`$",
        text, re.M)
    assert twin, "the script names no memberBase with a member's and a no-member arm"
    path = re.search(r"^  const memberFile = \(base\) => `([^`]*)`$", text, re.M)
    assert path, "the script names no memberFile"
    call = "${memberBase(base)}"
    assert path.group(1).count(call) == 1, (
        "memberFile does not lay memberBase(base) under the directory once")
    assert twin.group(2).count("${base}") == 1, (
        "memberBase's no-member arm does not name the base once")
    return path.group(1).replace(call, twin.group(2).replace("${base}", base))


def _synthesize_step() -> str:
    """The synthesize step's block, from its guard to its stop."""
    text = _own_region()
    at = text.find("if (!done.has('synthesize')) {")
    assert at != -1, "the script has no synthesize step"
    end = text.find("const stop = stopOf(r, 'domain specification'", at)
    assert end != -1, "the synthesize step never reaches its stop"
    return text[at:end]


def _fix_step() -> str:
    """The review's fix step, from its step-opener to its options.

    One fix task serves the three owners of D8; the sentences it carries
    for the product-owner stand behind the condition that names its
    method (``recover-contracts``), the owner whose fixer reads the
    contracts' inputs.
    """
    text = _own_region()
    at = text.find("`fix-${agent}-l1-p${pass}`")
    assert at != -1, "the script has no review fix step"
    end = text.find("method: FIXERS[agent], data: S_FIX_DATA", at)
    assert end != -1, "the review fix step never reaches its options"
    return text[at:end]


def _open_head() -> str:
    """The shared head every task opens with."""
    text = _own_region()
    at = text.find("const open = [")
    assert at != -1, "the script has no shared open head"
    end = text.find("].filter(Boolean)", at)
    assert end != -1, "the shared open head never closes"
    return text[at:end]


MADE_BATCH = """\
    const batch = [
      ['first', 'agent-one', 'method-one',
        open + `First task holds [flags], the flag settings a first-pair reader ` +
        `may mistake for a close, and holds [x], ['y'] in mid-line. ` +
        `Last sentence of the first row.`],
      ['loose', 'agent-three', 'method-three',
        open + `Third task: a close the line's own spaces follow.`],\x20\x20
      ['second', 'agent-two', 'method-two',
        open + `Second task: the batch's tail.`],
    ]
"""


def test_row_block_finds_the_rows_real_close() -> None:
    """The reader ends a row at its real close, not at a pair in its text.

    On a made batch, not the shipped script: the first row's task text
    holds ``[flags], the`` and a second mid-line pair followed by a
    row-like opener (``[x], ['y']``), which only the line-end rule
    rejects, so the block must reach the row's last sentence and hold
    nothing of the second row, and the last row's block must end before
    the batch's close. The middle row's close carries trailing spaces, spelled
    as ``\x20\x20`` escapes so no whitespace fixer trims them away: the
    scan passes that close by, and the reader's own assert names the
    second row's opener it then finds in the block, so a skipped close is
    red and not a false pass.
    """
    first = _row_block(MADE_BATCH, "['first', 'agent-one', 'method-one',")
    assert "[flags], the" in first, "the first row lost its own task text"
    assert "['y'] in mid-line" in first, "the first row lost its second mid-line pair"
    assert "Last sentence of the first row." in first, "the row ends inside its task text"
    assert "Second task" not in first, "the first row swallowed the second row"
    with pytest.raises(AssertionError, match="second row's opener"):
        _row_block(MADE_BATCH, "['loose', 'agent-three', 'method-three',")
    last = _row_block(MADE_BATCH, "['second', 'agent-two', 'method-two',")
    assert "Second task: the batch's tail." in last, "the last row lost its own task text"
    assert "'first'" not in last, "the last row took the first row in"
    assert "    ]" not in last, "the last row ran past the batch's close"


def test_contracts_row_names_the_product_directory_and_the_module_map() -> None:
    """The contracts row keeps its inventory sentence and names both inputs."""
    row = _row_block(_own_region(), "['contracts', 'product-owner', 'recover-contracts',")
    assert INVENTORY_SENTENCE in row, "the contracts row lost its inventory sentence"
    # Where the run has no member the sentence names the file it named
    # before the twins stood (co-final-product-298).
    assert INVENTORY_SENTENCE.replace(
        "${memberFile('inventory')}", _no_member_file("inventory")
    ) == INVENTORY_SENTENCE_NO_MEMBER, (
        "with no member the contracts row's inventory is no longer"
        " ${DIR}/inventory.md"
    )
    assert PRODUCT_SENTENCE in row, "the contracts row is named no product spec directory"
    assert MODULE_MAP_SENTENCE in row, "the contracts row is named no module map"
    # The new sentences stand after the inventory sentence, as the row's tail.
    assert row.find(INVENTORY_SENTENCE) < row.find(PRODUCT_SENTENCE), (
        "the product directory sentence must stand after the inventory sentence"
    )


def test_synthesize_step_names_the_product_directory_and_the_contracts() -> None:
    """The domain task keeps its words and names the directory and the contracts."""
    step = _synthesize_step()
    assert DOMAIN_WORDS in step, "the domain task lost its own words"
    assert PRODUCT_SENTENCE in step, "the domain task is named no product spec directory"
    assert CONTRACTS_SENTENCE in step, "the domain task is named no recovered contracts"


def test_open_head_carries_no_product_directory() -> None:
    """The shared head names no product directory: the sentence is the two rows'."""
    head = _open_head()
    assert "Product spec directory" not in head, "the shared head names the product directory"
    assert "${PRODUCT}" not in head, "the shared head interpolates the product constant"


def test_product_owner_fix_task_names_the_module_map() -> None:
    """The product-owner's fix pass is told where the module map is.

    Finding fix-flag-contracts-C2-4, red at this round's base (commit
    36b89b3eec5127290a58837f9678ee4abef08869, 2026-12-07): the review's
    fix pass runs the product-owner's ``recover-contracts`` method, which
    lists the module map among its inputs (a required input that is
    missing means ``blocked``) and whose flag condition reads the
    toolchain file in the module map's directory. The first pass's
    contracts row carries the module map sentence, so the fix task the
    same owner runs carries it too.

    Finding co-final-product-166-C1-1 (the confirmation of that round,
    2026-12-07): the sentence standing anywhere in the step's source is
    not a guard. The step is read for the method FIXERS gives the
    product-owner, and the sentence must stand in the true arm of the
    condition that routes the clause (``(FIXERS[agent] === '<method>'``,
    then newline, spaces and ``? ``` before the sentence), so a
    condition naming any other method is red as well.
    """
    fix = _fix_step()
    assert "Fix each blocking finding" in fix, "the fix task lost its own words"
    assert MODULE_MAP_SENTENCE in fix, "the product-owner's fix task is named no module map"
    match = re.search(r"const FIXERS = \{[^}]*'product-owner': '([^']+)'", _own_region())
    assert match, "the script's FIXERS map names the product-owner no method"
    method = match.group(1)
    guard = f"(FIXERS[agent] === '{method}'"
    assert guard in fix, (
        f"the fix step carries no condition on the product-owner's method {method!r}"
    )
    at_sentence = fix.find(MODULE_MAP_SENTENCE)
    between = fix[fix.find(guard) + len(guard):at_sentence]
    assert re.fullmatch(r"\n *\? ` ?", between), (
        f"the module map sentence stands outside the true arm of {guard!r}:"
        f" between them stands {between!r}"
    )


def test_product_constant_is_tied_to_the_registry() -> None:
    """PRODUCT is the root the product globs share; module-map is ARCH's file."""
    product = _constant("PRODUCT")
    arch = _constant("ARCH")
    assert product == ".factory/specs/product"
    rows = tomllib.loads(POLICY.read_text(encoding="utf-8"))
    # One glob per row may be listed, comma separated; the first carries the root.
    for kind, tail in (
        ("contract", "/contracts/"),
        ("domain-spec", "/domain/"),
        ("supplement", "/supplements/"),
    ):
        glob = rows[kind]["glob"].split(",")[0]
        assert glob.startswith(product + tail), f"[{kind}] does not open under {product}{tail}"
    assert rows["module-map"]["glob"] == arch + "/modules.toml"
