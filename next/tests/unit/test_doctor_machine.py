"""The machine rows on stand-ins (plan doctor.md 7, ``tm:tools``,
``tm:claude``, ``tm:attribution``). Every tool is a ``sh`` stand-in on the
test's ``PATH``; the real tools never run against a host.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.unit import _doctor_support as sup
from vsdd.doctor import checks_machine, proc

GOOD_UV = """#!/bin/sh
if [ "$1" = "--version" ]; then
  echo "uv 0.12.23"
else
  echo "$HOME/.cache/uv/pythons/cpython-3.12.1"
fi
"""

BAD_UV = "#!/bin/sh\nexit 1\n"

SLOW_UV = "#!/bin/sh\nsleep 5\n"

GIBBERISH_CLAUDE = "#!/bin/sh\necho 'yellow submarine'\n"

GOOD_CLAUDE = "#!/bin/sh\necho '2.1.332 (Claude Code)'\n"

GH_LOGGED_IN = "#!/bin/sh\nprintf 'HTTP/2.0 200\\n\\n{\"login\": \"octo\"}\\n'\n"

NODE_BOTH = ("#!/bin/sh\nif [ \"$1\" = \"--version\" ]; then echo v23.5.0; "
             "else echo 20.11.1; fi\n")


def stand_for(home, **scripts):
    return sup.standins(home, **scripts)


@pytest.fixture
def home(tmp_path):
    out = sup.make_home(tmp_path)
    sup.standins(out, uv=GOOD_UV, claude=GOOD_CLAUDE, gh=GH_LOGGED_IN, node=NODE_BOTH,
                 npx=NODE_BOTH, docker="#!/bin/sh\ntrue\n")
    return out


def row_env(home, root=None, path=None, **environ):
    if path is not None:
        environ["PATH"] = path
    return sup.env_of(root, home=home, environ=environ)


# ------------------------------------------------------------------- tools ---

def test_uv_and_python_ok_on_standins(home):
    lines = {one.id: one for one in checks_machine.uv(row_env(home))}
    assert lines["machine.uv"].status == "ok"
    lines = {one.id: one for one in checks_machine.python(row_env(home))}
    assert lines["machine.python"].status == "ok"
    assert "cpython-3.12.1" in lines["machine.python"].summary


def test_uv_gone_failing_slow_garbled(home, tmp_path, monkeypatch):
    alone = stand_for(tmp_path)
    env = row_env(home, path=alone)
    assert checks_machine.uv(env)[0].status == "unmeasured"
    assert checks_machine.python(env)[0].status == "unmeasured"

    stand_for(tmp_path, uv=BAD_UV)
    env = row_env(home, path=alone)
    assert checks_machine.uv(env)[0].status == "unmeasured"
    broken = checks_machine.python(env)[0]
    assert broken.status == "fail"
    assert "uv python install 3.12" in broken.summary

    stand_for(tmp_path, uv=SLOW_UV)
    monkeypatch.setattr(proc, "CHILD_TIMEOUT", 0.5)
    env = row_env(home, path=alone + ":/bin")
    assert checks_machine.uv(env)[0].status == "unmeasured"
    assert checks_machine.python(env)[0].status == "unmeasured"

    slow = stand_for(tmp_path, uv="#!/bin/sh\nsleep 1\necho 2.1.331\n")
    monkeypatch.setattr(proc, "CHILD_TIMEOUT", 0.2)
    env = row_env(home, path=slow + ":/bin")
    assert checks_machine.uv(env)[0].status == "unmeasured"


def test_python_row_probes_with_the_launchers_own_cache(home, monkeypatch):
    """WR-doctor-11: machine.python asks uv with a probe cache of the
    launcher's own under XDG_CACHE_HOME, so the person's cache state is
    never read as a missing interpreter — the person's UV_CACHE_DIR is
    replaced, not passed through."""
    seen = {}
    real_run = proc.run

    def spy(argv, *, environ, cwd=None, timeout=proc.CHILD_TIMEOUT):
        seen.update(environ)
        return real_run(argv, environ=environ, cwd=cwd, timeout=timeout)

    monkeypatch.setattr(proc, "run", spy)
    checks_machine.python(row_env(home, UV_CACHE_DIR=str(home / "person" / "cache")))
    expected = str(Path(home) / ".cache" / "vsdd-factory" / "probe-cache")
    assert seen.get("UV_CACHE_DIR") == expected, seen.get("UV_CACHE_DIR")


def test_git_ok_and_failing(home, tmp_path, monkeypatch):
    lines = checks_machine.git_floor(row_env(home))
    assert lines[0].status == "ok" and "git version" in lines[0].summary
    failing = sup.standins(tmp_path, git="#!/bin/sh\nexit 5\n")
    # gitrun reads the process environment, not the row's
    monkeypatch.setenv("PATH", failing)
    lines = checks_machine.git_floor(row_env(home, path=failing))
    assert lines[0].status == "fail"


def test_host_tool_found_login_missing_and_slow(home, tmp_path):
    lines = checks_machine.host_tool(row_env(home))
    assert lines[0].status == "ok"
    assert "gh" in lines[0].summary  # the tool's own name, from the host module

    # a project whose delivery.mode is pr (the schema's default): an absent
    # tool fails (WR-doctor-6)
    pr_root = tmp_path / "pr-proj"
    (pr_root / ".factory").mkdir(parents=True)
    (pr_root / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    alone = stand_for(tmp_path)
    env = row_env(home, root=pr_root, path=alone)
    assert checks_machine.host_tool(env)[0].status == "fail"

    # with no configuration there is no delivery mode: warn, not fail
    env = row_env(home, path=alone)
    assert checks_machine.host_tool(env)[0].status == "warn"

    logged_out = stand_for(tmp_path, gh="#!/bin/sh\nexit 4\n")
    env = row_env(home, root=pr_root, path=logged_out)
    assert checks_machine.host_tool(env)[0].status == "fail"
    assert "auth login" in checks_machine.host_tool(env)[0].fix

    failing = stand_for(tmp_path, gh="#!/bin/sh\nexit 7\n")
    env = row_env(home, root=pr_root, path=failing)
    assert checks_machine.host_tool(env)[0].status == "unmeasured"

    garbled = stand_for(tmp_path,
                        gh="#!/bin/sh\nprintf 'HTTP/2.0 200\\n\\nnot json\\n'\n")
    env = row_env(home, root=pr_root, path=garbled)
    assert checks_machine.host_tool(env)[0].status == "unmeasured"


def test_no_configuration_anywhere_keeps_the_exit_at_zero(tmp_path):
    """WR-doctor-6: outside a project (no configuration) a missing host tool
    is a warn and the run exits 0; the pr default would fail and exit 1."""
    home = sup.make_home(tmp_path)
    sup.standins(home)  # no gh stand-in: the tool is missing
    plain = tmp_path / "plain"
    plain.mkdir()
    code, out, _err = sup.doctor(plain, "doctor", "--json", home=home, tty=True)
    built = json.loads(out)
    assert sup.statuses_of(built, "machine.host-tool") == ["warn"]
    assert code == 0


def test_claude_version_is_promised_on_checks_machine():
    """WR-doctor-1: plan 3.3's name lives on ``checks_machine`` (origin-
    manifest's row calls it there); removing it raises AttributeError."""
    answer = checks_machine.claude_version({"CLAUDE_CODE_EXECPATH": "/x/2.1.331",
                                            "PATH": ""})
    assert answer["version"] == "2.1.331"
    assert answer["source"] == "session"


def test_docker_and_node(home, tmp_path):
    assert checks_machine.docker(row_env(home))[0].status == "ok"
    assert checks_machine.node(row_env(home))[0].status == "ok"
    alone = stand_for(tmp_path)
    docker_line = checks_machine.docker(row_env(home, path=alone))[0]
    node_line = checks_machine.node(row_env(home, path=alone))[0]
    assert docker_line.status == "warn" and docker_line.fix
    assert node_line.status == "warn" and node_line.fix


def test_node_fix_carries_the_engine_floor(home, tmp_path):
    """WR-doctor-12: the remedy names the floor the export engine measures,
    not a copied number."""
    old = stand_for(tmp_path, node="#!/bin/sh\necho v20.11.1\n",
                    npx="#!/bin/sh\necho 20.11.1\n")
    line = checks_machine.node(row_env(home, path=old))[0]
    assert line.status == "warn"
    assert "22.13.0" in line.fix


def test_msg_py_floor_unreadable_names_the_diagnostic(tmp_path):
    """WR-doctor-11: when launch.sh is unreadable the floor message is a
    diagnostic naming the file, never a near-copy of the remedy text."""
    line = checks_machine._msg_py_floor(tmp_path)  # no py/launch.sh below
    assert "could not be read" in line
    assert "launch.sh" in line
    assert "uv python install 3.12" not in line


# ------------------------------------------------------------------ claude ---

def test_claude_floor_edges(home):
    counter = [0]

    def line_for(execpath, claude_script=GOOD_CLAUDE):
        counter[0] += 1
        scripts = {} if claude_script is None else {"claude": claude_script}
        alone = stand_for(home / f"edge{counter[0]}", **scripts)
        env = row_env(home, path=alone,
                      CLAUDE_CODE_EXECPATH=execpath or "")
        return checks_machine.claude_floor(env)[0]

    assert line_for("/sessions/2.1.330").status == "fail"
    assert line_for("/sessions/2.1.4").status == "fail"
    assert line_for("/sessions/2.1.331").status == "ok"
    assert line_for("/sessions/2.2.0").status == "ok"
    assert line_for("/sessions/2.1", claude_script=None).status == "unmeasured"
    assert line_for("").status == "ok"  # the PATH source answers 2.1.332
    gone = stand_for(home / "edge")
    env = row_env(home, path=gone)
    assert checks_machine.claude_floor(env)[0].status == "unmeasured"


def test_claude_session_source_wins_and_prints_both(home):
    alone = stand_for(home / "wins", claude=GOOD_CLAUDE)
    env = row_env(home, path=alone,
                  CLAUDE_CODE_EXECPATH="/tools/claude-code/versions/2.1.331")
    line = checks_machine.claude_floor(env)[0]
    assert line.status == "ok"
    assert "2.1.331" in line.summary and "2.1.332" in line.summary
    env = row_env(home, path=alone,
                  CLAUDE_CODE_EXECPATH="/tools/claude-code/versions/2.1.330")
    line = checks_machine.claude_floor(env)[0]
    assert line.status == "fail"  # the session's wins and it is below
    assert "2.1.330" in line.summary and "2.1.332" in line.summary


def test_claude_below_floor_names_the_update(home):
    alone = stand_for(home / "below")
    env = row_env(home, path=alone,
                  CLAUDE_CODE_EXECPATH="/x/2.1.330")
    line = checks_machine.claude_floor(env)[0]
    assert line.status == "fail"
    assert "2.1.331" in line.summary


# -------------------------------------------------------------- attribution ---

def _settings(home, name, document):
    if name == "local":
        path = home / ".claude" / "settings.local.json"
    elif name == "project":
        path = home / ".claude" / "settings.json"
    else:
        path = home / "person-claude" / "settings.json"
    if document is None:
        path.write_text("{not json", encoding="utf-8")
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def _attrib_env(home, person_dir=None):
    environ = {}
    if person_dir:
        environ["CLAUDE_CONFIG_DIR"] = str(person_dir)
    return sup.env_of(home, home=home, environ=environ)


def test_attribution_empty_objects_make_it_ok(tmp_path):
    home = sup.make_home(tmp_path)
    _settings(home, "local", {"attribution": {"commit": "", "pr": ""}})
    line = checks_machine.attribution(_attrib_env(home))[0]
    assert line.status == "ok"


def test_attribution_nonempty_commits_warn(tmp_path):
    home = sup.make_home(tmp_path)
    _settings(home, "local", {"attribution": {"commit": "Co-authored", "pr": ""}})
    line = checks_machine.attribution(_attrib_env(home))[0]
    assert line.status == "warn" and line.fix


def test_attribution_include_co_authored_false(tmp_path):
    home = sup.make_home(tmp_path)
    _settings(home, "project", {"includeCoAuthoredBy": False})
    line = checks_machine.attribution(_attrib_env(home))[0]
    assert line.status == "ok"

    home = sup.make_home(tmp_path)
    _settings(home, "project", {"includeCoAuthoredBy": True})
    assert checks_machine.attribution(_attrib_env(home))[0].status == "warn"


def test_attribution_local_file_wins_over_project(tmp_path):
    home = sup.make_home(tmp_path)
    _settings(home, "local", {"attribution": {"commit": "", "pr": ""}})
    _settings(home, "project", {"attribution": {"commit": "sign", "pr": "sign"}})
    line = checks_machine.attribution(_attrib_env(home))[0]
    assert line.status == "ok"


def test_attribution_person_file_when_the_project_is_silent(tmp_path):
    home = sup.make_home(tmp_path)
    person = home / "person-claude"
    person.mkdir()
    (person / "settings.json").write_text(
        json.dumps({"attribution": {"commit": "", "pr": ""}}), encoding="utf-8")
    line = checks_machine.attribution(_attrib_env(home, person_dir=person))[0]
    assert line.status == "ok"


def test_attribution_bad_json_unmeasured(tmp_path):
    home = sup.make_home(tmp_path)
    _settings(home, "local", None)
    line = checks_machine.attribution(_attrib_env(home))[0]
    assert line.status == "unmeasured"


def test_attribution_m8_applied_makes_it_ok(tmp_path):
    home = sup.make_home(tmp_path)
    line = checks_machine.attribution(_attrib_env(home))[0]
    assert line.status == "warn"
    # the remedy, applied: an attribution object in the project's settings
    _settings(home, "project", {"attribution": {"commit": "", "pr": ""}})
    assert checks_machine.attribution(_attrib_env(home))[0].status == "ok"


def test_attribution_lines_carry_the_not_read_sentences(tmp_path):
    """WR-doctor-13, PR9-session-3, WR-doctor-17: both attribution lines —
    ok and warn — carry the command-line sentence and the note that a model
    may still write its own 'Generated with Claude Code' line in a
    free-form commit."""
    home = sup.make_home(tmp_path / "ok")
    _settings(home, "project", {"attribution": {"commit": "", "pr": ""}})
    ok = checks_machine.attribution(_attrib_env(home))[0]
    assert ok.status == "ok"
    assert "command-line" in ok.summary
    assert "Generated with Claude Code" in ok.summary

    home = sup.make_home(tmp_path / "warn")
    warn = checks_machine.attribution(_attrib_env(home))[0]
    assert warn.status == "warn"
    assert "command-line" in warn.summary
    assert "Generated with Claude Code" in warn.summary


def test_shim_row_states(tmp_path, home):
    lines = checks_machine.shim_row(row_env(home))
    assert lines[0].status == "warn"
    from vsdd.doctor import shim as dshim

    dshim.install(dict(row_env(home).environ))
    assert checks_machine.shim_row(row_env(home))[0].status == "ok"
