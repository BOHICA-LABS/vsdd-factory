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
- the loader's ``[paths]`` seat (the round below): this round wrote the
  predicate and left the loader as it was, pinning that a ``factory.toml``
  with an absolute glob loads. That pin is turned over by the later round
  co-final-product-71, by the orchestrating session's ruling of 08:15 on
  2026-12-06 (ORCH-847, way (x)): the loader refuses such a file whole, and
  reads a leading ``./`` away (ORCH-915 (ii)).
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


@pytest.mark.parametrize("value", ABSOLUTE_MATRIX + RELATIVE_MATRIX
                         + ("../above/**",))
def test_factory_toml_with_each_paths_value_loads(tmp_path, value):
    """The loader pin of fix-toolchain-source-catch-all-C2-1, as turned over
    by co-final-product-71 (ORCH-847, way (x); ORCH-915 (i), (ii)): on this
    round's base every matrix value loaded as typed; now the absolute
    shapes and the ``..`` segment refuse the file whole at the load, the
    remaining relative shapes load, and a leading ``./`` loads read away to
    the plain form. OLD (this round's pin): every value loaded and
    ``config.get`` answered ``[value]`` as typed, ``../above/**`` and
    ``./tally/**`` included. NEW: the refusal for the absolute shapes and
    for ``../above/**``; the plain form for ``./tally/**``."""
    from vsdd.config import ConfigError, load

    path = tmp_path / "factory.toml"
    # literal (single-quoted) TOML strings: a backslash inside a basic
    # string would be an escape, and the matrix holds backslash roots
    path.write_text(
        f"schema = 1\n[paths]\ntests = ['{value}']\nharness = ['{value}']\n",
        encoding="utf-8",
    )
    if value in ("./tally/**",):
        config = load(path)
        assert config.get("paths", "tests") == ["tally/**"]
        assert config.get("paths", "harness") == ["tally/**"]
        return
    if value in RELATIVE_MATRIX:
        config = load(path)
        assert config.get("paths", "tests") == [value]
        assert config.get("paths", "harness") == [value]
        return
    with pytest.raises(ConfigError) as refuse:
        load(path)
    assert "[paths].tests" in str(refuse.value), refuse
    assert value not in str(refuse.value), refuse
