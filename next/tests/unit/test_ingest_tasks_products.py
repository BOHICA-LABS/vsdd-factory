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
INVENTORY_SENTENCE = "Inventory: ${DIR}/inventory.md."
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
    """One batch row's task text, from its opening to the row's close."""
    at = rows_text.find(opener)
    assert at != -1, f"the synthesize batch has no row {opener!r}"
    end = rows_text.find("],", at)
    assert end != -1, f"the row {opener!r} never closes"
    return rows_text[at:end]


def _synthesize_step() -> str:
    """The synthesize step's block, from its guard to its stop."""
    text = _own_region()
    at = text.find("if (!done.has('synthesize')) {")
    assert at != -1, "the script has no synthesize step"
    end = text.find("const stop = stopOf(r, 'domain specification'", at)
    assert end != -1, "the synthesize step never reaches its stop"
    return text[at:end]


def _open_head() -> str:
    """The shared head every task opens with."""
    text = _own_region()
    at = text.find("const open = [")
    assert at != -1, "the script has no shared open head"
    end = text.find("].filter(Boolean)", at)
    assert end != -1, "the shared open head never closes"
    return text[at:end]


def test_contracts_row_names_the_product_directory_and_the_module_map() -> None:
    """The contracts row keeps its inventory sentence and names both inputs."""
    row = _row_block(_own_region(), "['contracts', 'product-owner', 'recover-contracts',")
    assert INVENTORY_SENTENCE in row, "the contracts row lost its inventory sentence"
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
