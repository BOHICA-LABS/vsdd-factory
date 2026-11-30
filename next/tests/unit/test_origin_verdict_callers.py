"""The verdict's way out (3.4): the marker's ``origin`` written, read back,
typed by the shipped schema; the schema's enum tied to the code's states."""

from __future__ import annotations

import json

import pytest

from vsdd.hooks import caller as hook_caller
from vsdd.hooks import origin as OR
from vsdd.state import callers as state_callers

SESSION = "00000000-0000-4000-8000-000000000001"


class _StandIn:
    """A context of the four fields the writer read before this unit (the
    four-field stand-in of the promise): no ``origin`` attribute at all."""

    def __init__(self, session):
        self.session_id = session
        self.agent_id = "ag-1"
        self.agent_type = "builder"
        self.cwd = "/repo"


def _verdict(state="shipped"):
    return {
        "state": state,
        "run": "wf_r-1",
        "workflow": "story",
        "digest": "9f" * 32,
        "keys": ["args", "name"],
        "name": "vsdd-factory:story",
    }


def test_reader(tmp_path):
    """3.4 through the real writer and reader: the marker holds ``origin``
    exactly when the context's verdict is not ``None``, and the reader
    answers it under the key; a marker without one reads ``None``."""
    root = tmp_path / "one"
    root.mkdir(parents=True)

    context = _StandIn(SESSION)
    context.origin = _verdict()
    key = "aaaa0000aaaa0000aaaa0000aaaa0001"
    hook_caller.write_marker(context, key, root)
    answer = state_callers.caller(key, project=root)
    assert answer["origin"] == _verdict()

    # A marker without a verdict: origin None.
    plain = _StandIn("00000000-0000-4000-8000-000000000002")
    key2 = "aaaa0000aaaa0000aaaa0000aaaa0002"
    hook_caller.write_marker(plain, key2, root)
    answer = state_callers.caller(key2, project=root)
    assert answer["origin"] is None

    # A stand-in of four fields: written, no origin key, still valid.
    third = _StandIn("00000000-0000-4000-8000-000000000003")
    key3 = "aaaa0000aaaa0000aaaa0000aaaa0003"
    hook_caller.write_marker(third, key3, root)
    answer = state_callers.caller(key3, project=root)
    assert answer["origin"] is None
    assert answer["session_id"] == "00000000-0000-4000-8000-000000000003"

    # A malformed origin on disk: the reader answers None, never a raise.
    key4 = "aaaa0000aaaa0000aaaa0000aaaa0004"
    marker = {
        "v": 1,
        "key": key4,
        "session_id": "00000000-0000-4000-8000-000000000004",
        "agent_id": "ag-1",
        "agent_type": "builder",
        "cwd": "/repo",
        "ts": "2026-11-24T09:31:12.512Z",
        "origin": "shipped",  # a string, not the object
    }
    path = hook_caller.marker_path(root, key4)
    path.write_text(json.dumps(marker), encoding="utf-8")
    answer = state_callers.caller(key4, project=root)
    assert answer["origin"] is None

    # A key missing or extra: None, the object must be exactly the six keys.
    verdict = _verdict()
    for broken in (
        {k: v for k, v in verdict.items() if k != "state"},
        dict(verdict, extra=1),
        dict(verdict, keys="args"),
        dict(verdict, keys=[1, 2]),
        dict(verdict, run=3),
    ):
        marker["origin"] = broken
        path.write_text(json.dumps(marker), encoding="utf-8")
        answer = state_callers.caller(key4, project=root)
        assert answer["origin"] is None, broken


def test_schema_tie():
    """The shipped marker schema's ``enum`` of ``state`` is ``STATES`` and
    ``shipped``, no other; the required keys of the property are the verdict's
    six; and the reader's field list is the verdict's own — one spelling, not
    three (WR-origin-verdict-8)."""
    shipped = (
        pytest.importorskip("json").loads(
            (hook_caller.MARKER_SCHEMA).read_text(encoding="utf-8")
        )
    )
    origin = shipped["properties"]["origin"]
    assert set(origin["required"]) == {"state", "run", "workflow", "digest", "keys", "name"}
    assert set(origin["properties"]["state"]["enum"]) == set(OR.STATES) | {OR.SHIPPED}
    assert origin["additionalProperties"] is False
    # The object is required-complete: every key of the verdict is named.
    assert set(origin["properties"]) == set(origin["required"])

    # The reader's list is the verdict's: tied to OR.verdict, not retyped.
    from vsdd.state import callers as state_callers

    assert tuple(state_callers._ORIGIN_FIELDS) == tuple(OR.verdict(OR.SHIPPED))
    assert set(origin["required"]) == set(state_callers._ORIGIN_FIELDS)

    # And the workflow-launch schema holds the third shape (D5).
    schema = json.loads(
        (hook_caller.PLUGIN_ROOT / "schemas" / "workflow-launch.schema.json").read_text("utf-8")
    )
    shapes = schema["oneOf"]
    began = [shape for shape in shapes if "began" in shape["properties"]]
    assert len(began) == 1
    assert began[0]["properties"]["began"]["enum"] == ["clear"]


def test_stand_in(tmp_path):
    """The promise to the callers: a four-field stand-in of the context is
    written whole, the schema still passes it, and the reader answers with
    ``origin`` ``None`` — a maker of markers needs no change."""
    from vsdd.schema import validate
    from vsdd.state.store import schema_of

    root = tmp_path / "proj"
    root.mkdir(parents=True)
    context = _StandIn(SESSION)
    key = "bbbb0000bbbb0000bbbb0000bbbb0001"
    hook_caller.write_marker(context, key, root)
    path = hook_caller.marker_path(root, key)
    marker = json.loads(path.read_text(encoding="utf-8"))
    assert "origin" not in marker
    assert validate(marker, schema_of("caller-marker")) == []
