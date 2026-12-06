"""The round co-final-product-62's own pins, in its own file (the notes'
law: a product line the round changes is guarded from the round's own
file's tests and from a table of breaks of its own).

Two pins of the base's behaviour this round keeps:

- the rise of a store the check cannot read, out of the green minimum's
  readers (co-final-product-17-C1-1, ruled way (b) at 05:48 on 2026-12-06:
  the rise stands and the docstring says what the code does; the handler is
  NOT widened — a check of the green minimum that passed over a damaged
  store in silence would be weaker than its base). The break row
  ``cfp62-scoping-wide-open-handler`` in co_final_product_62_breaks.json
  holds the ruling: widening the handler is the break, the pinned rise
  turns red.
- the loader takes a ``factory.toml`` whose ``[paths]`` holds an absolute
  glob (fix-toolchain-source-catch-all-C2-1, the ruling of 07:07 on
  2026-12-06, ``PUT INTO FORM`` at 07:36: the loader's seat is NOT made in
  this round — ``config.py`` gains the predicate and nothing else). This
  pin is what the later round turns over, by its ruling.
"""

from __future__ import annotations

import pytest

from .state_fixtures import make_project
from .test_fix_toolchain_source_catch_all import ABSOLUTE_MATRIX, RELATIVE_MATRIX

__all__: list[str] = []


def test_green_minimum_rises_over_a_store_it_cannot_read(tmp_path):
    """co-final-product-17-C1-1, way (b): a cycle record that does not
    parse, and one whose bytes cannot be decoded, raise the store's corrupt
    record error — naming the file — out of ``green_minimum_refusal`` and
    ``green_minimum_absent_refusal``; they are not read as ``False``
    (co-final-product-17's store mapping is in this tree: both shapes answer
    the one corrupt-record error)."""
    from vsdd.state.store import StoreCorrupt
    from vsdd.state.toolchain import (
        green_minimum_absent_refusal,
        green_minimum_refusal,
    )

    root = make_project(tmp_path)
    cycle_json = root / ".factory" / "cycles" / "product-1" / "cycle.json"
    assert cycle_json.is_file()

    # a record that does not parse
    cycle_json.write_text("{", encoding="utf-8")
    with pytest.raises(StoreCorrupt) as unparsable:
        green_minimum_refusal(root)
    assert "cycle.json" in str(unparsable.value), unparsable

    # a record whose bytes cannot be decoded
    cycle_json.write_bytes(b'{"run": "\xff\xfe"}')
    with pytest.raises(StoreCorrupt) as undecodable:
        green_minimum_refusal(root)
    assert "cycle.json" in str(undecodable.value), undecodable

    # the absent-file's reader scopes the same way: one rise, not ``False``
    cycle_json.write_text("{", encoding="utf-8")
    with pytest.raises(StoreCorrupt):
        green_minimum_absent_refusal(root)


@pytest.mark.parametrize("value", ABSOLUTE_MATRIX + RELATIVE_MATRIX)
def test_factory_toml_with_each_paths_value_loads(tmp_path, value):
    """The loader pin of fix-toolchain-source-catch-all-C2-1: this round the
    loader does not call the predicate, so a ``factory.toml`` whose
    ``[paths]`` holds each matrix value — the absolute shapes included —
    loads exactly as on the base (the later round turns this pin over, by
    its ruling)."""
    from vsdd.config import load

    path = tmp_path / "factory.toml"
    # literal (single-quoted) TOML strings: a backslash inside a basic
    # string would be an escape, and the matrix holds backslash roots
    path.write_text(
        f"schema = 1\n[paths]\ntests = ['{value}']\nharness = ['{value}']\n",
        encoding="utf-8",
    )
    config = load(path)
    assert config.get("paths", "tests") == [value]
    assert config.get("paths", "harness") == [value]
