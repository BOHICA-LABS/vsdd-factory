"""The shipped configuration schema against the loader, both ways (T6 to
T11), and the flags nodes the resolution P8 promises to ``flags-core``.

``samples`` is the table of the open-map keys and stricter values this
unit's own sections need; the flags samples are ``flags-core``'s (its own
module holds them), and the cross tests of ``team-core`` and ``flags-core``
call ``PAR.problems`` with them.
"""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

import pytest

from vsdd import config
from vsdd.config import SPECS, ConfigError, loads
from vsdd.schema import load_registry, validate

from . import config_schema_parity as PAR
from ._repo import make_project

PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory"
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "schemas" / "config"


@pytest.fixture(autouse=True)
def _team_row_is_the_same_object():
    """Every test leaves ``SPECS['team']`` the object it found (finding
    STACK-team-core-1): a test that stands its own row in does it through
    ``monkeypatch``, which puts the original back — a bare ``del`` would
    drop the loader's ``[team]`` row for the rest of the process on a tree
    that has it, and replacing it would feed the loader other values."""
    saved = SPECS.get("team")
    yield
    assert SPECS.get("team") is saved


def samples() -> dict:
    """Values the loader takes where it is stricter than the schema's
    subset, and the open-map keys the walker cannot name without one."""
    return {
        "commands.fuzz": "f {seconds}",
        "caps.story": 20000,
        "hooks.rules.zz-rule.strength": "advise",
    }


def _registry():
    return load_registry(PLUGIN / "schemas")


def _validate_rendered(instance, registry, schema) -> str:
    return "\n".join(str(error) for error in validate(instance, schema, registry))


def test_schema_loads():
    """T6: ``load_registry`` takes the schema; each invalid fixture gives its
    sidecar's line; the root properties are exactly the loader's sections."""
    registry = _registry()
    schema = registry["config.schema.json"]
    expected_top = {
        "schema",
        "team",
        "flags",
        *SPECS,
        *"caps component reference repo discover".split(),
    }
    assert set(schema["properties"]) == expected_top
    for path in sorted(FIXTURES.glob("invalid_*.json")):
        instance = json.loads(path.read_text(encoding="utf-8"))
        rendered = _validate_rendered(instance, registry, schema)
        assert rendered, path.name
        expected = (path.parent / (path.stem + ".expect.txt")).read_text(encoding="utf-8").strip()
        assert expected in rendered, (path.name, rendered)
    for path in sorted(FIXTURES.glob("valid_*.json")):
        instance = json.loads(path.read_text(encoding="utf-8"))
        rendered = _validate_rendered(instance, registry, schema)
        assert not rendered, (path.name, rendered)


def test_rows_are_properties():
    """T7: P1 over every loaded section; a property removed or added is a
    disagreement the helper names."""
    schema = PAR._schema()
    sections = list(SPECS)
    assert PAR._row_problems(sections, schema, {}) == []
    schema["properties"]["commands"]["properties"]["zz_notes"] = {"type": "string"}
    problems = PAR._row_problems(sections, schema, {})
    assert any("commands.zz_notes" in problem for problem in problems)
    del schema["properties"]["commands"]["properties"]["build"]
    problems = PAR._row_problems(sections, schema, {})
    assert any("commands.build" in problem for problem in problems)


def test_problems_measures_only_the_asked_sections():
    """P2 walks the asked sections alone (review WR-config-set-2): after
    ``problems(['perf'])`` every measured path is the root's ``schema`` or
    the section's own — the asked-section skip cannot fall out unheard."""
    assert PAR.problems(["perf"]) == []
    measured = set(PAR.MEASURED)
    assert "perf.regression_pct" in measured, measured
    assert all(path == "schema" or path.startswith("perf") for path in measured), sorted(measured)


def test_paths_against_the_loader():
    """T8: P2, every path outside OWNER_SAMPLED: the valid document loads
    with no hook problem, and wrong types and unknown siblings are refused.
    Every listed path outside PENDING and the skipped owners is measured —
    a path the valid document cannot carry is a problem, never silence
    (review WR-config-set-2)."""
    assert PAR.problems(samples=samples()) == []
    # Without samples the owner-sampled paths are skipped; it still holds.
    assert PAR.problems() == []
    _assert_measured()


def _assert_measured() -> None:
    """The paths just measured are the listed paths outside the skips."""
    schema = PAR._schema()
    omitted = {dotted for dotted, refused in PAR._still_pending().items() if refused}
    listed = [
        ".".join(path)
        for path in PAR._paths_of(schema)
        if not PAR._prefix_pending(path, omitted)
        and not (PAR._owner_sampled(path))
    ]
    assert sorted(PAR.MEASURED) == sorted(set(listed)), (
        sorted(set(listed) - set(PAR.MEASURED)),
        sorted(set(PAR.MEASURED) - set(listed)),
    )


def test_kinds_add_a_row(monkeypatch):
    """A ``kinds`` row teaches the helper a kind the built-in table lacks
    (review WR-config-set-2): with ``team``'s promised rows typed by the
    new kind, P1 agrees through it; indexing the built-in table first
    would raise KeyError instead."""
    schema = PAR._schema()
    semver_node = {"type": "string", "pattern": "^v"}
    schema["properties"]["team"]["properties"]["min_plugin"] = dict(semver_node)
    monkeypatch.setitem(
        SPECS, "team", {"enabled": (False, config.BOOL), "min_plugin": ("v1", "semver")}
    )
    problems = PAR._row_problems(["team"], schema, {"semver": dict(semver_node)})
    assert problems == [], problems
    # The row is used as given: a wrong node in the schema is reported.
    bad = dict(semver_node)
    bad["type"] = "integer"
    schema["properties"]["team"]["properties"]["min_plugin"] = bad
    problems = PAR._row_problems(["team"], schema, {"semver": dict(semver_node)})
    assert problems, "a wrong node passed unnoticed"


def test_pending_does_not_read_problems_state(monkeypatch):
    """``pending()`` builds from its own argument: the answer is the same
    before and after ``problems(samples=...)`` ran, and inside it the
    samples are the ones its own argument gave — never a module leftover of
    a ``problems`` call (review WR-config-set-2). Every promised row has
    landed, so the test manufactures the pending posture it guards: a
    section the loader refuses as unknown, the team row removed as
    STACK-team-core-1 removes it."""
    with monkeypatch.context() as removal:
        removal.delitem(SPECS, "team", raising=False)
        before = PAR.pending()
        assert before, "this test assumes something is still pending"
        PAR.problems(samples=samples())
        assert PAR.pending() == before
        # Its own argument, not a module leftover, decides: watch the samples
        # pending() hands its document builder. They must be its own, {} here —
        # not the samples() of the problems() call above.
        seen: dict = {}
        real_still_pending = PAR._still_pending

        def recording_still_pending():
            seen["samples"] = dict(PAR._SAMPLES)
            return real_still_pending()

        monkeypatch.setattr(PAR, "_still_pending", recording_still_pending)
        PAR.pending()
        assert seen["samples"] == {}, seen["samples"]
        assert PAR.pending(samples=samples()) == before
    assert set(PAR.pending()) <= {"team", "flags", "repo.flags"}


def test_type_refusal_is_not_pending(monkeypatch):
    """A refusal of the value's type is not an unknown-path refusal: with
    ``team``'s promised rows in the loader, a mistyped sample leaves
    ``team`` out of ``pending()`` — any ConfigError counting as pending
    would list it (review WR-config-set-2)."""
    monkeypatch.setitem(
        SPECS, "team", {"enabled": (False, config.BOOL), "min_plugin": ("", config.STR)}
    )
    listed = PAR.pending(samples={"team.min_plugin": 5})
    assert "team" not in listed, listed


def test_pending_paths(monkeypatch):
    """T9: ``pending()`` lies within PENDING, and the loader refuses the
    sections still without a row as unknown. Once ``SPECS`` has the
    promised rows of ``team``, its problems are empty and it is not
    pending; a mistyped row is a disagreement. The ``flags`` section is
    loaded by flags-core's hunk, so its legs below measure the loader's
    answer where the test once proved the refusal."""
    assert set(PAR.pending()) <= {"team", "flags", "repo.flags"}
    flags = loads("schema = 1\n[flags]\nenabled = true\n")
    assert flags.data["flags"]["person"]["enabled"] is True
    hub = loads(
        'schema = 1\n[project]\nlayout = "hub"\n'
        '[[repo]]\nname = "a"\npath = "p"\nurl = "u"\n'
        '[repo.flags]\ninterface = []\n'
    )
    assert hub.data["flags"]["repo"]["a"]["interface"] == []
    monkeypatch.setitem(
        SPECS, "team", {"enabled": (False, config.BOOL), "min_plugin": ("", config.STR)}
    )
    assert PAR.problems(["team"]) == []
    assert "team" not in PAR.pending()
    SPECS["team"]["min_plugin"] = (1, config.INT)  # the stand-in's own member
    assert PAR.problems(["team"]) != []
    # Out of the stand-in the loader knows no ``[team]`` of its own again,
    # and refuses the section as unknown — the leg the test proved before
    # the row landed, for the length of this context alone: the row stands
    # in until monkeypatch puts the real one back (STACK-team-core-1).
    with monkeypatch.context() as removal:
        removal.delitem(SPECS, "team", raising=False)
        with pytest.raises(ConfigError):
            loads("schema = 1\n[team]\nenabled = true\n")
        assert "team" in PAR.pending()


def test_copies_equal():
    """T10: the five overrides of ``[[repo]]``, ``component.commands`` and
    both repo-flags nodes are copies their origins hold. The proposal-side
    repo node sits under ``flags.approved`` — a proposal row is written
    there, never under the person's ``[flags]`` (resolution P8, review
    WR-config-set-1)."""
    schema = PAR._schema()
    props = schema["properties"]
    repo_item = props["repo"]["items"]["properties"]
    for override in ("branches", "commands", "paths", "release", "delivery"):
        assert repo_item[override] == props[override], override
    commands_without_env = {
        key: value for key, value in props["commands"]["properties"].items() if key != "env"
    }
    assert props["component"]["items"]["properties"]["commands"] == {
        "type": "object",
        "properties": commands_without_env,
        "additionalProperties": False,
    }
    # The eight repository keys, typed by their [flags] rows (resolution P8:
    # "typed as their [flags] rows"): the names from the schema's own
    # [[repo]] flags node, the nodes from the person's [flags] section
    # (reviews WR-config-set-10 and WR-config-set-C1-1). Retyping a row in
    # both repo-flags copies fails both comparisons here; comparing the
    # copies with each other alone would not.
    repo_props = repo_item["flags"]["properties"]
    typed_from_flags_rows = {key: props["flags"]["properties"][key] for key in repo_props}
    repo_flags = {
        "type": "object",
        "properties": typed_from_flags_rows,
        "additionalProperties": False,
    }
    assert "repo" not in props["flags"]["properties"]
    approved = props["flags"]["properties"]["approved"]["properties"]
    assert approved["repo"]["additionalProperties"] == repo_flags
    assert repo_item["flags"] == repo_flags


def test_written_files_validate(tmp_path):
    """T11: the file the real ``init`` writes, and the sample project's,
    validate against the schema."""
    registry = _registry()
    schema = registry["config.schema.json"]
    root = make_project(tmp_path / "validated")
    text = (root / ".factory" / "factory.toml").read_text(encoding="utf-8")
    rendered = _validate_rendered(tomllib.loads(text), registry, schema)
    assert not rendered, rendered

    sample = (
        Path(__file__).resolve().parents[2]
        / "tests" / "e2e" / "sample-project" / ".factory" / "factory.toml"
    )
    rendered = _validate_rendered(
        tomllib.loads(sample.read_text(encoding="utf-8")), registry, schema
    )
    assert not rendered, rendered
