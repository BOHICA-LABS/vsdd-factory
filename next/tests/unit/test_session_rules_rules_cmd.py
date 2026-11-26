"""``vsdd rules`` (plan 3.3): the row order and strength forms, the problems
list agreeing with the session-start notice, and the refusals."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from tests.unit._repo import make_project

PY = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py"


def vsdd(*args, cwd, env=None):
    environment = {"HOME": str(Path.home())}
    environment.update(env or {})
    return subprocess.run(
        [sys.executable, "-B", str(PY / "cli.py", ), *args],
        cwd=str(cwd), capture_output=True, text=True, env=environment, timeout=120,
    )


def test_paths(tmp_path):
    """3.3: one object per row in row order, the strengths of the base rows,
    ``scope:`` for ``auto-allow`` with a fixture row, exit 2 on a broken
    configuration."""
    project = make_project(tmp_path)
    result = vsdd("rules", "--json", cwd=project)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["ok"] is True
    rows = data["rules"]
    from vsdd.hooks import registry

    assert [row["id"] for row in rows] == [entry.id for entry in registry.RULES]
    by_id = {row["id"]: row for row in rows}
    assert by_id["tests-first"]["strength"] == "block"
    assert by_id["step-results"]["strength"] == "locked"
    assert by_id["compaction"]["strength"] == "fixed"  # tunable=False, not locked
    assert by_id["lifecycle-log"]["strength"] == "fixed"
    assert by_id["purity-advice"]["strength"] == "block"
    assert by_id["compaction"]["events"] == ["PreCompact"]
    assert by_id["lifecycle-log"]["events"] == ["SubagentStart", "SubagentStop", "SessionEnd"]
    assert by_id["purity-advice"]["tools"] == ["Edit", "Write", "MultiEdit"]
    assert all(row["summary"] for row in rows)
    # A freshly initialised project configures the ids of the wave's other
    # gate, whose row is not on this base yet; no other problem stands:
    from vsdd.hooks import registry as _registry

    registered = {entry.id for entry in _registry.RULES}
    unexpected = [
        line for line in data["problems"]
        if not line.startswith("unknown rule ") or line[len("unknown rule "):] in registered
    ]
    assert unexpected == []

    # A relaxed and an off rule, as the project configured them:
    (project / ".factory" / "factory.toml").write_text(
        "schema = 1\n"
        "[hooks.rules.purity-advice]\nstrength = \"advise\"\n"
        "[hooks.rules.tests-first]\nstrength = \"off\"\n",
        encoding="utf-8",
    )
    data = json.loads(vsdd("rules", "--json", cwd=project).stdout)
    by_id = {row["id"]: row for row in data["rules"]}
    assert by_id["purity-advice"]["strength"] == "advise"
    assert by_id["tests-first"]["strength"] == "off"
    assert by_id["compaction"]["strength"] == "fixed"  # a strength cannot be set

    # A configuration that does not parse: exit 2. (A strength the loader
    # dislikes is a problem, announced with the defaults in force — not a
    # refusal.)
    (project / ".factory" / "factory.toml").write_text(
        "schema = 1\n[hooks.rules.purity-advice]\nstrength = \n",
        encoding="utf-8",
    )
    assert vsdd("rules", cwd=project).returncode == 2

    # No project: exit 2.
    assert vsdd("rules", cwd=tmp_path).returncode == 2


def test_scope_strength():
    """``scope:<off|core|extended>`` for the ``auto-allow`` row (3.3): its
    configured scope, and the loader's ``off`` default when none is set
    (WR-review 5.5: the scope strength was untested). A strength set beside
    the scope changes nothing."""
    from vsdd.cli.cmd_rules import _strength
    from vsdd.hooks.model import RuleEntry

    row = RuleEntry(id="auto-allow", on=(("PreToolUse", ("Bash",)),), kind="gate",
                    fail="open")
    assert _strength(row, {"scope": "core"}) == "scope:core"
    assert _strength(row, {"scope": "extended"}) == "scope:extended"
    assert _strength(row, {}) == "scope:off"
    assert _strength(row, {"strength": "advise"}) == "scope:off"
    assert _strength(row, {"strength": "advise", "scope": "core"}) == "scope:core"


def test_scope_default_ties_to_loader(tmp_path):
    """The loader's own default is what an empty ``[hooks.rules.auto-allow]``
    table answers, and it is what ``DEFAULT_SCOPE`` holds: the name in
    ``hooks.model`` and the loader's spelling cannot drift apart (WR-review
    13; break: change DEFAULT_SCOPE and this fails). The loader reads no name
    of the hooks' yet — the config unit exposes the public pair first, so the
    tie is held by this test until then."""
    project = make_project(tmp_path)
    (project / ".factory" / "factory.toml").write_text(
        "schema = 1\n[hooks.rules.auto-allow]\n", encoding="utf-8"
    )
    from vsdd import config as vsdd_config
    from vsdd.hooks.model import DEFAULT_SCOPE

    loaded = vsdd_config.load(project / ".factory" / "factory.toml")
    table = loaded.hook_rules()["auto-allow"]
    assert table["scope"] == DEFAULT_SCOPE
    assert DEFAULT_SCOPE == "off"  # the loader's default, spelled once more here



def test_agree(tmp_path):
    """The session-start notice and ``vsdd rules`` name the same faulty rule
    ids: the loader's problems, an unknown rule, a strength on a rule that
    cannot be relaxed."""
    project = make_project(tmp_path)
    (project / ".factory" / "factory.toml").write_text(
        "schema = 1\n"
        "[hooks.rules]\n"
        "no-such-rule = { strength = \"off\" }\n"
        "[hooks.rules.compaction]\nstrength = \"advise\"\n",
        encoding="utf-8",
    )
    data = json.loads(vsdd("rules", "--json", cwd=project).stdout)
    problems = data["problems"]
    assert any("unknown rule no-such-rule" in line for line in problems)
    assert any("[compaction] takes no strength" in line for line in problems)

    from tests.hooks.test_runner import base_env
    from tests.hooks import runner_helpers as helpers

    code, out, err = helpers.run_hook(
        {"hook_event_name": "SessionStart", "session_id": "s", "cwd": str(project)},
        "brief", env=base_env(project, {"VSDD_EVENTS_DIR": str(project / "ev")}))
    assert code == 0
    assert "no-such-rule" in out
    assert "compaction" in out
    # The ids the notice names are the ids the problems name:
    for rule_id in ("no-such-rule", "compaction"):
        assert any(rule_id in line for line in problems)
