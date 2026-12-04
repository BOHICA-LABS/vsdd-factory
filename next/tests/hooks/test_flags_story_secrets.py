"""The secrets rule reading ``flags.key_env`` (plan section 7, ``sec``; D12):
a key variable named is refused before the walk, the corpus entry passes and
is refused with the tables, and an invalid configuration reads no file."""

from __future__ import annotations

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.hooks import registry

ROW = next(row for row in registry.RULES if row.id == "secrets")

TABLES = """
schema = 1

[flags]
enabled = true
key_env = ["API_KEY"]
override_env = "TALLY_FLAG_VALUES"

[flags.approved]
enabled = true
decision = "ADR-001"
source = "named"
"""


def make_world(tmp_path, config=None):
    root = helpers.make_project(tmp_path)
    if config is not None:
        (root / ".factory" / "factory.toml").write_text(config, encoding="utf-8")
    return root


def run_rule(root, command):
    """One Bash call of the rule's row: the exit code, 10 when the rule
    blocks (the runner's verdict, as the landed secrets tests read it)."""
    payload = helpers.payload("PreToolUse/rules-secrets-bash.json")
    payload["cwd"] = str(root)
    payload["tool_input"] = {"command": command}
    payload.pop("agent_type", None)
    payload.pop("agent_id", None)
    code, out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=base_env(root))
    return code, out, err


def test_named(tmp_path):
    """R3: a Bash command naming a key variable is refused, any caller; the
    ``${N:+set}`` probe passes."""
    root = make_world(tmp_path, TABLES)
    code, out, err = run_rule(root, 'echo "$API_KEY"')
    assert code == 10, (out, err)
    assert "flag_key_named" in err, err
    assert "API_KEY" in err
    assert "${API_KEY:+set}" in err
    assert run_rule(root, '[ -n "${API_KEY:+set}" ] && echo set')[0] == 0
    assert run_rule(root, 'echo "$room_count"')[0] == 0


def test_remedy(tmp_path):
    """O6 (WR-flags-story-13): the refused block carries the remedy — the
    ``${API_KEY:+set}`` probe — and the probe itself passes: a clerk who
    follows the refusal's text is let through (plan section 7, ``sec``)."""
    root = make_world(tmp_path, TABLES)
    code, out, err = run_rule(root, 'echo "$API_KEY"')
    assert code == 10, (out, err)
    assert "flag_key_named" in err, err
    assert "${API_KEY:+set}" in err, err
    assert "[ -n \"${API_KEY:+set}\" ] && echo set" in err, err
    assert run_rule(root, '[ -n "${API_KEY:+set}" ] && echo set')[0] == 0


def test_config(tmp_path):
    """D12: with the configuration invalid but the file TOML, the names are
    read by tomllib from `flags.key_env` as it stands; a file that is not
    TOML has none in force."""
    invalid = TABLES.replace("[flags.approved]", 'require = "bogus"\n\n[flags.approved]')
    root = make_world(tmp_path, invalid)
    code, out, err = run_rule(root, 'echo "$API_KEY"')
    assert code == 10, (out, err)
    assert "flag_key_named" in err
    empty = "schema = 1\n[project]\nname = 'x'\n"
    root = make_world(tmp_path, empty)
    assert run_rule(root, 'test -n "$room_count"')[0] == 0


def test_not_toml(tmp_path):
    """A file that is not TOML: no names in force (D12). A name that is no
    secret-shaped variable passes with the key tables unread; the shaped one
    is the base rule's own business, whichever the tables say."""
    root = make_world(tmp_path, TABLES.replace("API_KEY", "flag_src_key")
                      + "this is not toml [[[" )
    assert run_rule(root, 'test -n "$flag_src_key"')[0] == 0


def test_corpus(tmp_path):
    """O6 (WR-flags-story-13): the whole ordinary-commands corpus runs
    through the rule with the flags on, and the one entry that names a key
    variable is refused — ``rules-secrets-bracket-api-key-set`` (the plan's
    ``rules-secrets-6``) — every other entry passing."""
    from tests.hooks.test_ordinary_commands import corpus

    root = make_world(tmp_path, TABLES)
    entries = corpus(root=str(root))
    assert entries, "the corpus is empty"
    blocked = []
    for entry in entries:
        code, out, err = run_rule(root, entry["command"])
        if code != 0:
            blocked.append((entry["name"], code, err))
    assert [one[0] for one in blocked] == ["rules-secrets-bracket-api-key-set"], blocked
    assert run_rule(root, "[ -n \"$API_KEY\" ] && echo set")[0] == 10
    assert run_rule(root, "grep -c foo app.log")[0] == 0
