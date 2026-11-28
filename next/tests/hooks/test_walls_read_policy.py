"""The wall table's read-side shape (plan wave-1 walls-read.md 7, T1 to T3).

The helpers are ``U/test_policy.py``'s: the same pinned constants, so a
drift here and there is one drift."""

from __future__ import annotations

from vsdd.hooks import reads
from vsdd.hooks.policy import tables
from tests.unit.test_policy import WALLS

_CLASSES = tables().classes

_CALLER_KEYS = ("read_deny", "read_allow", "dispatch")


def test_read_keys_shape():
    """T1: every row has ``read_deny``; it, ``read_allow`` and ``dispatch``
    are lists of strings (5.1's row shape; break: a scratch row without
    ``read_deny``)."""
    for name, row in WALLS.items():
        if name in ("callers", "reveals"):
            continue
        assert isinstance(row, dict), name
        for key in _CALLER_KEYS:
            if key == "read_deny" or key in row:
                value = row.get(key)
                assert isinstance(value, list), (name, key)
                assert all(isinstance(item, str) for item in value), (name, key)


def test_read_allow_is_nested():
    """T2: each class a row's ``read_allow`` names lies in a class the row
    denies (D4's precondition; break: ``read_allow = ["demo"]`` on main)."""
    for name, row in WALLS.items():
        if name in ("callers", "reveals"):
            continue
        for allowed in row.get("read_allow", []):
            assert any(
                reads.contains(denied, allowed, _CLASSES)
                for denied in row.get("read_deny", [])
            ), (name, allowed)


def test_dispatch_and_conventions():
    """T3: ``dispatch`` holds ``*`` or names of listed rows; and the
    ``L2-c2-2`` entry pins ``list project-conventions`` to ``guidance``."""
    for name, row in WALLS.items():
        if name in ("callers", "reveals"):
            continue
        for member in row.get("dispatch", []):
            assert member == "*" or member in WALLS, (name, member)
    reveals = WALLS["reveals"]
    assert reveals["list project-conventions"] == ["guidance"]
