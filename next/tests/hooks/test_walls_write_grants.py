"""The grant grammar of ``paths.write_grants`` (plan 3.1): every shipped row
parses, each field of the parsed grant reads back from its text, and a grant
outside the grammar is ``PolicyInvalid``."""

from __future__ import annotations

import pytest
from vsdd.hooks import paths
from vsdd.hooks.policy import PolicyInvalid, tables


def test_shipped_grants_parse():
    """Every row of the shipped wall table parses; each grant's fields agree
    with its text."""
    walls = tables().walls
    seen = 0
    for name, row in walls.items():
        if not isinstance(row, dict) or name in ("callers", "reveals"):
            continue
        for grant in paths.write_grants({"name": name, "write": row.get("write", [])}):
            assert grant.text, (name, grant)
            if grant.create:
                assert ":create" in grant.text, (name, grant.text)
            if grant.marker:
                assert grant.marker in ("frozen", "before-red"), (name, grant.text)
                assert f":{grant.marker}" in grant.text, (name, grant.text)
            if grant.method:
                assert grant.text.endswith("@" + grant.method), (name, grant.text)
            seen += 1
    assert seen > 0


def test_shipped_suffixes_are_read():
    """The suffixed grants of the shipped table parse to their parts."""
    devops = _row("vsdd-factory:devops")
    grants = {grant.cls: grant for grant in paths.write_grants(devops)}
    source = grants["source"]
    assert source.create and source.method == "repo-setup" and source.marker == ""
    tests = grants["tests"]
    assert tests.create and tests.method == "repo-setup"
    test_writer = _row("vsdd-factory:test-writer")
    frozen = {grant.cls: grant for grant in paths.write_grants(test_writer)}
    assert frozen["tests"].marker == "frozen" and not frozen["tests"].create
    main = _row("main")
    names = {grant.cls for grant in paths.write_grants(main)}
    assert "project" in names


def _row(name):
    row = dict(tables().walls[name])
    row["name"] = name
    return row


def test_empty_write_list():
    """A row without ``write``, and one with an empty list, grant nothing."""
    assert paths.write_grants({"name": "x"}) == ()
    assert paths.write_grants({"name": "x", "write": []}) == ()


def test_malformed_grant():
    """A grant outside the grammar, an unknown class, and a write list that
    is not a list of strings are ``PolicyInvalid``. The silent widenings of
    finding WR-walls-write-9 refuse too: an ``@`` naming no method, a
    method outside the grammar, and a suffix on a class the spec does not
    bind it to."""
    for bad in (
        {"name": "x", "write": ["source:bogus"]},
        {"name": "x", "write": ["source:wrong@suffix"]},
        {"name": "x", "write": ["nowhere"]},
        {"name": "x", "write": [123]},
        {"name": "x", "write": "source"},
        {"name": "x", "write": [":create"]},
        {"name": "x", "write": ["_product"]},
        {"name": "x", "write": ["source@"]},
        {"name": "x", "write": ["source:create@"]},
        {"name": "x", "write": ["source@a@b"]},
        {"name": "x", "write": ["source:create@REPO"]},
        {"name": "x", "write": ["docs:frozen"]},
        {"name": "x", "write": ["tests:before-red"]},
        {"name": "x", "write": ["source:frozen"]},
    ):
        with pytest.raises(PolicyInvalid):
            paths.write_grants(bad)


def test_unknown_suffix_breaks():
    """The break the plan names: ``:nonsense`` must not be read as a plain
    grant for the class."""
    with pytest.raises(PolicyInvalid):
        paths.write_grants({"name": "x", "write": ["source:nonsense"]})
    grants = paths.write_grants({"name": "x", "write": ["source"]})
    assert grants[0].cls == "source" and not grants[0].create
    assert grants[0].marker == "" and grants[0].method == ""
