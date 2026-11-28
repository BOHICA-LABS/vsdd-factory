"""The cross test over config-set and team-core (resolution RS P7, promise
P9): the shipped configuration schema's ``team`` node and the loader's row
agree, and ``vsdd config set team.enabled true`` works on a file the real
``vsdd init`` wrote (the command the join notice N1 names).

Read against the promise — ``PAR.problems(["team"]) == []``, ``"team"`` not
in ``PAR.pending()``, ``config.leaf("team.enabled")`` a leaf — and first run
when config-set and team-core stand on one stack: ``PAR`` is
``tests.unit.config_schema_parity`` (config-set's), the ``config set``
command its ``cmd_config_set``. Both are imported inside the test bodies, so
this file collects before they land."""

from __future__ import annotations

import io
import json
import tomllib
from pathlib import Path

from tests.unit._repo import make_project
from vsdd.cli import dispatch
from vsdd.config import ConfigError, loads


def _cli(root, *args, tty=True):
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), *args],
        stdout=out,
        stderr=err,
        stdin_tty=tty,
        environ={"HOME": str(root.parent)},
    )
    return code, (json.loads(out.getvalue()) if out.getvalue().strip() else {}), err.getvalue()


VALID_TEAM = "schema = 1\n[team]\nenabled = true\nmin_plugin = '1.0.0'\n"
VALID_ENABLED_ONLY = "schema = 1\n[team]\nenabled = false\n"
VALID_MIN_PLUGIN_ONLY = "schema = 1\n[team]\nmin_plugin = '0.9.0'\n"
VALID_EMPTY_SECTION = "schema = 1\n[team]\n"
INVALID_UNKNOWN_KEY = "schema = 1\n[team]\nwho = 'x'\n"
INVALID_WRONG_TYPE = "schema = 1\n[team]\nenabled = 'yes'\n"


def test_the_team_node_is_par_with_the_loader():
    from tests.unit import config_schema_parity as PAR

    assert PAR.problems(["team"]) == []
    assert "team" not in PAR.pending()


def test_team_enabled_is_a_leaf():
    from vsdd.config import leaf

    assert leaf("team.enabled")  # a leaf of the key table: set can reach it


def _shipped_team_node():
    """The ``team`` node of the shipped configuration schema."""
    path = (
        Path(__file__).resolve().parents[2]
        / "plugins"
        / "vsdd-factory"
        / "schemas"
        / "config.schema.json"
    )
    schema = json.loads(path.read_text(encoding="utf-8"))
    return schema["properties"]["team"]


def test_six_texts_valid_for_schema_and_loader_or_neither():
    from tests.unit import config_schema_parity as PAR
    from vsdd.schema import validate

    node = _shipped_team_node()
    assert PAR.problems(["team"]) == []
    for text in (VALID_TEAM, VALID_ENABLED_ONLY, VALID_MIN_PLUGIN_ONLY, VALID_EMPTY_SECTION):
        table = tomllib.loads(text)["team"]
        assert validate(table, node) == [], text  # the schema node takes it
        loads(text)  # and so does the loader
    for text in (INVALID_UNKNOWN_KEY, INVALID_WRONG_TYPE):
        table = tomllib.loads(text)["team"]
        assert validate(table, node) != [], text  # the schema node refuses it
        try:
            loads(text)
        except ConfigError:
            pass  # and so does the loader
        else:  # pragma: no cover - the loader row would have drifted
            raise AssertionError(f"the loader takes what the check refuses: {text!r}")


def test_n1_command_sets_enabled_on_a_file_init_wrote(tmp_path):
    root = make_project(tmp_path)
    code, data, err = _cli(root, "config", "set", "team.enabled", "true")
    assert code == 0, err
    cfg = loads((root / ".factory" / "factory.toml").read_text(encoding="utf-8"))
    assert cfg.data["team"]["enabled"] is True
    code, data, err = _cli(root, "config", "--json")
    assert code == 0, err
    assert data["config"]["team"]["enabled"] is True
