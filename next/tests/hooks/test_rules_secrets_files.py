"""The secrets rule's file judgments (plan widen wave 2 rules-secrets.md 7,
T1 to T4): the rows of ``SECRET_FILES`` as samples, the spec's template
suffixes, the unexpected paths of 5.1 and the configured ``secret_globs``
(D3, D13). Every case goes through ``hook_main.run`` with ``entries=`` this
row and asserts ``secrets/<code>`` on a block."""

from __future__ import annotations

import os
import shlex

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd import config as vsdd_config
from vsdd.hooks import registry
from vsdd.rules import secrets as sec

ROW = next(row for row in registry.RULES if row.id == "secrets")

#: The planted secret of the whole unit's tests (plan 7).
SECRET_VALUE = "vsdd-live-value-42"

#: One sample path, and one near miss, per row of SECRET_FILES (T1): the row
#: matches the sample and not the near miss. A ``home`` sample sits below the
#: test's home, an ``abs`` sample is judged as typed.
SAMPLES = {
    "name": {
        ".env": (".env", ".envx"),
        ".envrc": (".envrc", ".envrcx"),
        ".env.*": (".env.local", ".envir"),
        ".mcp.json": (".mcp.json", ".mcp.jsonx"),
        "*.pem": ("server.pem", "server.pex"),
        "*.key": ("server.key", "server.ke"),
    },
    "abs": {"/proc/1/environ": ("/proc/1/environ", "/proc/1/environx")},
    "home": {
        ".aws/**": (".aws/credentials", ".awsx/credentials"),
        ".ssh/**": (".ssh/id_rsa", ".sshx/id_rsa"),
        ".netrc": (".netrc", ".netrcx"),
        ".docker/config.json": (".docker/config.json", ".dockerx/config.json"),
        ".config/gh/**": (".config/gh/hosts.yml", ".configx/gh/hosts.yml"),
        ".npmrc": (".npmrc", ".npmrcx"),
        ".claude/.credentials.json": (
            ".claude/.credentials.json",
            ".claudex/.credentials.json",
        ),
        ".claude.json": (".claude.json", ".claude.jsonx"),
        ".git-credentials": (".git-credentials", ".git-credentialsx"),
        ".config/git/credentials": (
            ".config/git/credentials",
            ".configx/git/credentials",
        ),
        ".cargo/credentials.toml": (".cargo/credentials.toml", ".cargox/credentials.toml"),
        ".cargo/credentials": (".cargo/credentials", ".cargox/credentials"),
        ".pypirc": (".pypirc", ".pypircx"),
        ".gem/credentials": (".gem/credentials", ".gemx/credentials"),
        ".kube/config": (".kube/config", ".kubex/config"),
        ".config/gcloud/**": (
            ".config/gcloud/credentials.db",
            ".configx/gcloud/credentials.db",
        ),
        ".azure/**": (".azure/accessTokens.json", ".azurex/accessTokens.json"),
        ".terraform.d/credentials.tfrc.json": (
            ".terraform.d/credentials.tfrc.json",
            ".terraform.dx/credentials.tfrc.json",
        ),
        ".gnupg/**": (".gnupg/secring.gpg", ".gnupgx/secring.gpg"),
    },
}


def make_world(tmp_path, config="schema = 1\n"):
    # the project under a directory with a space and an accent (plan 7): no
    # test of the unit passes an unquoted path through a shell (WR-rules-
    # secrets-10)
    root = helpers.make_project(tmp_path / "spécs dir")
    (root / ".env").write_text(f"VSDD_TEST_API_KEY={SECRET_VALUE}\n", encoding="utf-8")
    (root / ".env.example").write_text("VSDD_TEST_API_KEY=\n", encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir(exist_ok=True)
    (root / ".factory" / "factory.toml").write_text(config, encoding="utf-8")
    return root, home


def run_rule(home, root, tool_name, tool_input):
    """One call of the rule's row: the tool and its input, the project at
    ``root``, the home at ``home``."""
    payload = helpers.payload("PreToolUse/rules-secrets-read.json")
    payload["cwd"] = str(root)
    payload["tool_name"] = tool_name
    payload["tool_input"] = tool_input
    env = base_env(root)
    env["HOME"] = str(home)
    env["VSDD_TEST_API_KEY"] = SECRET_VALUE
    return helpers.run_hook(payload, "gate", entries=(ROW,), env=env)


def _sample_path(root, home, anchor, relative):
    if anchor == "home":
        return home / relative
    if anchor == "abs":
        return relative
    return root / relative


def test_t1_every_secret_files_row_has_a_sample(tmp_path):
    """Each row of SECRET_FILES: a Read and a cat of its sample block, and a
    near miss that the row does not match passes. The samples cover every
    row (WR-rules-secrets-13, part 1)."""
    covered = {
        glob for anchor, rows in SAMPLES.items() for glob in rows
    }
    covered.discard("/proc/1/environ")  # the abs row's sample: one instance
    covered.add("/proc/*/environ")  # the row the sample stands for
    assert covered == {glob for _anchor, glob in sec.SECRET_FILES}, covered
    root, home = make_world(tmp_path)
    for anchor, row_samples in SAMPLES.items():
        for glob, (sample, near) in row_samples.items():
            path = _sample_path(root, home, anchor, sample)
            code, _out, err = run_rule(home, root, "Read", {"file_path": str(path)})
            assert code == 10, (anchor, glob, sample, err)
            assert "secrets/env_file_read_direct" in err, (glob, err)
            code, _out, err = run_rule(
                home, root, "Bash", {"command": f"cat {shlex.quote(str(path))}"}
            )
            assert code == 10, (anchor, glob, sample, err)
            assert "secrets/env_file_read_shell" in err, (glob, err)
            near_path = _sample_path(root, home, anchor, near)
            code, _out, err = run_rule(home, root, "Read", {"file_path": str(near_path)})
            assert code == 0, (anchor, glob, near, err)


def test_t1_break_removed_row(tmp_path, monkeypatch):
    """Break: deleting the row ``.kube/config`` from SECRET_FILES lets its
    sample pass (T1's break, against the live module)."""
    trimmed = tuple(row for row in sec.SECRET_FILES if row != ("home", ".kube/config"))
    monkeypatch.setattr(sec, "SECRET_FILES", trimmed)
    root, home = make_world(tmp_path)
    code, _out, err = run_rule(
        home, root, "Read", {"file_path": str(home / ".kube" / "config")}
    )
    assert code == 0, err


def test_t2_template_suffixes_and_near_names(tmp_path):
    """From the spec: .env, .env.local and .env.example.local block;
    .env.example, .env.local.sample and .environment pass."""
    root, home = make_world(tmp_path)
    for name in (".env", ".env.local", ".env.example.local"):
        (root / name).write_text("x=1\n", encoding="utf-8")
        code, _out, err = run_rule(home, root, "Read", {"file_path": str(root / name)})
        assert code == 10, (name, err)
        assert "secrets/env_file_read_direct" in err, (name, err)
    for name in (".env.example", ".env.local.sample", ".environment"):
        (root / name).write_text("x=1\n", encoding="utf-8")
        code, _out, err = run_rule(home, root, "Read", {"file_path": str(root / name)})
        assert code == 0, (name, err)


def test_t3_unexpected_paths(tmp_path):
    """5.1 rows 5 and 6: an empty HOME reads home rows at any depth; a link
    to a secret file blocks by its resolved form; a path with a space, an
    accent or ``[`` is judged; ``.ENV`` blocks by its casefolded name; a
    Grep at ``~/.ssh`` blocks."""
    root, home = make_world(tmp_path)
    # 5.1 row 5: HOME empty and expanduser gives nothing
    payload = helpers.payload("PreToolUse/rules-secrets-read.json")
    payload["cwd"] = str(root)
    payload["tool_input"] = {
        "file_path": str(tmp_path / "elsewhere" / ".ssh" / "id_rsa")
    }
    env = base_env(root)
    env["HOME"] = ""
    code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=env)
    assert code == 10, err
    assert "secrets/env_file_read_direct" in err, err
    # a link to a secret file: blocked by its resolved form
    link = root / "link-to-env"
    os.symlink(root / ".env", link)
    code, _out, err = run_rule(home, root, "Read", {"file_path": str(link)})
    assert code == 10, err
    # and when the literal name would pass: the link resolves to the secret
    link2 = root / "link-example"
    os.symlink(root / ".env", link2)
    (root / ".env").rename(root / ".env.held")
    code, _out, err = run_rule(home, root, "Read", {"file_path": str(link2)})
    assert code == 10, err
    (root / ".env.held").rename(root / ".env")
    # a path with a space and an accent
    fancy = root / "spécs dir"
    fancy.mkdir(exist_ok=True)
    (fancy / ".env").write_text("x=1\n", encoding="utf-8")
    code, _out, err = run_rule(
        home, root, "Read", {"file_path": str(fancy / ".env")}
    )
    assert code == 10, err
    # a path with brackets
    bracketed = root / "br[acket]"
    bracketed.mkdir(exist_ok=True)
    (bracketed / ".env").write_text("x=1\n", encoding="utf-8")
    code, _out, err = run_rule(
        home, root, "Read", {"file_path": str(bracketed / ".env")}
    )
    assert code == 10, err
    # .ENV: names are compared without case
    upper = root / ".ENV"
    upper.write_text("x=1\n", encoding="utf-8")
    code, _out, err = run_rule(home, root, "Read", {"file_path": str(upper)})
    assert code == 10, err
    # a Grep whose path is the .ssh directory (an existing directory)
    (home / ".ssh").mkdir()
    (home / ".ssh" / "id_rsa").write_text("key\n", encoding="utf-8")
    code, _out, err = run_rule(
        home, root, "Grep", {"pattern": "key", "path": str(home / ".ssh")}
    )
    assert code == 10, err
    assert "secrets/env_file_read_direct" in err, err


def test_t4_configured_globs(tmp_path):
    """D3's three anchors, and the absent key: no configured glob blocks."""
    hold = tmp_path / "abs_hold"
    hold.mkdir()
    (hold / "k.txt").write_text("x\n", encoding="utf-8")
    root, home = make_world(
        tmp_path,
        config=(
            "schema = 1\n"
            "[hooks.rules.secrets]\n"
            'secret_globs = ["~/inc/**", ' + f'"{hold}/**"' + ', "cfg/**"]\n'
        ),
    )
    (root / "cfg").mkdir()
    (root / "cfg" / "k.txt").write_text("x\n", encoding="utf-8")
    (home / "inc").mkdir()
    (home / "inc" / "k.txt").write_text("x\n", encoding="utf-8")
    (root / "inc").mkdir()
    (root / "inc" / "k.txt").write_text("x\n", encoding="utf-8")
    # ~/ anchor: below home, not below the root
    code, _out, err = run_rule(
        home, root, "Read", {"file_path": str(home / "inc" / "k.txt")}
    )
    assert code == 10, err
    assert "secrets/env_file_read_direct" in err, err
    code, _out, err = run_rule(
        home, root, "Read", {"file_path": str(root / "inc" / "k.txt")}
    )
    assert code == 0, err
    # the / anchor: the whole path
    code, _out, err = run_rule(
        home, root, "Read", {"file_path": str(hold / "k.txt")}
    )
    assert code == 10, err
    # the bare anchor: below the governing root
    code, _out, err = run_rule(
        home, root, "Read", {"file_path": str(root / "cfg" / "k.txt")}
    )
    assert code == 10, err
    # the key absent
    plain_root, plain_home = make_world(tmp_path / "plain")
    code, _out, err = run_rule(
        plain_home,
        plain_root,
        "Read",
        {"file_path": str(plain_root / "cfg" / "k.txt")},
    )
    assert code == 0, err
    # the key is registered as the rule's own (AU-P2-18 part 3)
    own = vsdd_config._HOOK_RULE_OWN_KEYS.get("secrets")
    assert own and own[0][0] == "secret_globs"


def test_t4_invalid_configuration_raw_read(tmp_path):
    """D13: with the configuration invalid the globs are read from the file
    as it stands; a file that is not TOML has none in force. The invalid
    file parses as TOML — the fault is an unknown section, which sets
    ``project.config_error`` (WR-rules-secrets-8) — and the file it holds
    ``secret_globs`` in is read raw; the read file matches no built-in row."""
    not_toml = tmp_path / "not-toml"
    not_toml.mkdir()
    root, home = make_world(
        not_toml,
        config=(
            "schema = 1\n"
            "this is not TOML {{{\n"
            "[hooks.rules.secrets]\n"
            'secret_globs = ["gen/**"]\n'
        ),
    )
    (root / "gen").mkdir()
    (root / "gen" / "a.bin").write_text("x\n", encoding="utf-8")
    code, _out, err = run_rule(
        home, root, "Read", {"file_path": str(root / "gen" / "a.bin")}
    )
    assert code == 0, err  # not TOML: the built-in list alone

    damaged = tmp_path / "damaged"
    damaged.mkdir()
    root2, home2 = make_world(
        damaged,
        config=(
            "schema = 1\n"
            "[hooks.rules.secrets]\n"
            "secret_globs = [\"gen/**\"]\n"
            "[jobs]\n"
            "retention_days = \"many\"\n"  # an unknown section: valid TOML
        ),
    )
    (root2 / "gen").mkdir()
    (root2 / "gen" / "a.bin").write_text("x\n", encoding="utf-8")
    code, _out, err = run_rule(
        home2, root2, "Read", {"file_path": str(root2 / "gen" / "a.bin")}
    )
    assert code == 10, err  # the raw read stands in (D13)
    assert "secrets/env_file_read_direct" in err, err


def test_t4_faulty_rule_table_builtins_alone(tmp_path):
    """A rule table whose secret_globs is not a list: the built-in list
    alone."""
    root, home = make_world(
        tmp_path, config="schema = 1\n[hooks.rules.secrets]\nsecret_globs = 5\n"
    )
    (root / "gen").mkdir()
    (root / "gen" / "a.txt").write_text("x\n", encoding="utf-8")
    code, _out, err = run_rule(
        home, root, "Read", {"file_path": str(root / "gen" / "a.txt")}
    )
    assert code == 0, err
    code, _out, err = run_rule(home, root, "Read", {"file_path": str(root / ".env")})
    assert code == 10, err


def test_t4_relative_grep_path_at_the_call_cwd(tmp_path):
    """A relative Grep path is judged against the call's cwd, not the hook
    process's (WR-rules-secrets-18 part 6): a path under a configured glob
    blocks, though the same relative word beside the process's own cwd names
    no secret. Judging only the raw value leaves the call unblocked."""
    root, home = make_world(
        tmp_path,
        config='schema = 1\n[hooks.rules.secrets]\nsecret_globs = ["gen/**"]\n',
    )
    (root / "gen").mkdir()
    (root / "gen" / "a.bin").write_text("x\n", encoding="utf-8")
    # sanity: the relative word beside this process's cwd names no secret
    process_cwd = os.getcwd()
    assert not os.path.exists(os.path.join(process_cwd, "gen", "a.bin")), process_cwd
    code, _out, err = run_rule(
        home, root, "Grep", {"pattern": "x", "path": "gen/a.bin"}
    )
    assert code == 10, err
    assert "secrets/env_file_read_direct" in err, err
