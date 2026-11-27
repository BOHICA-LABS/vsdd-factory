"""The ``vsdd obs`` commands (plan 7.2, T9, T10, T11, T12 and T8's
``obs_cli`` half).

Nothing here runs a real docker: the double answers, and every command runs
in process on the double's ``PATH``. The owner table of 5.2 is walked cell
by cell in T10; the kill points of 5.2 in T11.
"""

from __future__ import annotations

import io
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from vsdd.cli import dispatch
from vsdd.observe import stack

from .test_observe_support import (
    apply_environ,
    double_argv,
    double_log,
    make_environ,
    tool_dir,
)

@pytest.fixture
def obs(tmp_path, monkeypatch):
    """A home under tmp_path, the double's whole PATH, and the double's
    knobs on the environment the command child will inherit."""
    tool = tool_dir(tmp_path, docker=True)
    env = make_environ(tmp_path, tool=tool)
    log = double_log(tmp_path)
    env["DOUBLE_LOG"] = str(log)
    env["DOUBLE_LS"] = str(tmp_path / "ls.json")
    env["DOUBLE_PS"] = str(tmp_path / "ps.txt")
    (tmp_path / "ls.json").write_text("[]", encoding="utf-8")
    apply_environ(monkeypatch, env)
    return tmp_path, env, log


def project(tmp_path, name="proj", config="[branches]\nmain = \"develop\"\n"):
    root = tmp_path / name
    (root / ".factory").mkdir(parents=True, exist_ok=True)
    (root / ".factory" / "factory.toml").write_text(config, encoding="utf-8")
    return root


def run(env, *argv, stdin_tty=True, cwd="."):
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(list(argv), cwd=cwd, environ=env, stdout=out, stderr=err,
                         stdin_tty=stdin_tty)
    return code, out.getvalue(), err.getvalue()


def run_json(env, *argv, **kw):
    code, out, err = run(env, *argv, "--json", **kw)
    return code, (json.loads(out) if out else None), err


def registries(tmp_path):
    return stack.registry_path(stack.cfg_dir(str(tmp_path)))


def dict_without(mapping, key):
    gone = dict(mapping)
    gone.pop(key, None)
    return gone


# --------------------------------------------------------------------- T9 ---

def test_cannot_measure(obs):
    """T9: 5.1 g, h, k — no docker, no HOME, broken compose, a failed or
    ungrammatical ls, a bad ps line, nothing to mount; then register and up
    do work."""
    tmp_path, env, log = obs

    # no docker on the child's PATH: assert the lookup is really empty first
    bare = make_environ(tmp_path, tool=tool_dir(tmp_path / "nodocker", docker=False))
    assert shutil.which("docker", path=bare["PATH"]) is None
    code, payload, err = run_json(bare, "obs", "up")
    assert code == 2 and payload["ok"] is False and "docker" in payload["error"]

    # HOME unset — and HOME empty is the same refusal (WR-observe-9: the
    # message, not the exit code alone)
    for homeless in (dict_without(env, "HOME"), dict(env, HOME="")):
        code, payload, err = run_json(homeless, "obs", "up")
        assert code == 2 and "HOME is not set" in payload["error"], (homeless.get("HOME"), err)

    # compose version fails, and the answer says so
    vexited = dict(env, DOUBLE_VEXIT="9")
    code, payload, err = run_json(vexited, "obs", "up")
    assert code == 2 and "compose version" in payload["error"] and "9" in payload["error"]

    # 5.1 g: every one of the five VSDD_OBS_*_PORT variables is checked
    # before anything is written and any mutating call is made
    # (WR-observe-3); the refusal names the variable
    registry = stack.registry_path(stack.cfg_dir(str(tmp_path)))
    registry.parent.mkdir(parents=True, exist_ok=True)
    before = b"untouched"
    registry.write_bytes(before)
    for name, _default in stack.PORT_VARIABLES:
        code, payload, err = run_json(dict(env, **{name: "abc"}), "obs", "up")
        assert code == 2 and name in payload["error"], (name, err)
        code, payload, err = run_json(dict(env, **{name: "70000"}), "obs", "up")
        assert code == 2 and name in payload["error"], (name, err)
    assert registry.read_bytes() == before
    assert not any(parts[-2:] == ["up", "-d"] for parts in double_argv(log))

    # the same guard stands before every command (WR-observe-3): down,
    # reset, status and logs refuse with the variable named, the registry
    # and the settings stay untouched, and the double logs no call at all
    ports_root = project(tmp_path, "portsproj")
    settings = ports_root / ".claude" / "settings.local.json"
    settings.parent.mkdir(parents=True, exist_ok=True)
    settings.write_text(json.dumps({"env": {}}), encoding="utf-8")
    calls_before_ports = len(double_argv(log))
    for name, _default in stack.PORT_VARIABLES:
        for argv in (
            ("obs", "down"),
            ("obs", "reset"),
            ("obs", "status"),
            ("obs", "logs"),
            ("-C", str(ports_root), "obs", "telemetry"),
        ):
            code, payload, err = run_json(dict(env, **{name: "abc"}), *argv, "--json")
            assert code == 2 and name in payload["error"], (argv, name, err)
    assert registry.read_bytes() == before
    assert json.loads(settings.read_text(encoding="utf-8")) == {"env": {}}
    assert len(double_argv(log)) == calls_before_ports

    # docker compose ls fails, and the answer says so (not a quiet "absent")
    lexit = dict(env, DOUBLE_EXIT="3")
    code, payload, err = run_json(lexit, "obs", "up")
    assert code == 2 and "ls" in payload["error"], (payload, err)

    # ls outside the grammar: the listing's content is no JSON array
    (tmp_path / "ls.json").write_text("not-json", encoding="utf-8")
    code, payload, err = run_json(env, "obs", "up")
    assert code == 2 and "ls" in payload["error"]
    (tmp_path / "ls.json").write_text("[]", encoding="utf-8")

    # ps -q line outside [0-9a-f]{12,64}
    Path(env["DOUBLE_PS"]).write_text("zzz\n", encoding="utf-8")
    code, payload, err = run_json(env, "obs", "status")
    assert code == 2
    Path(env["DOUBLE_PS"]).write_text("abcdef1234567890abcdef123456\n", encoding="utf-8")

    # k: nothing to mount — M3, then register and up work
    code, payload, err = run_json(env, "obs", "up")
    assert code == 2 and payload["error"] == stack.M3_NO_PROJECT
    outside = project(tmp_path, "elsewhere")
    code, payload, err = run_json(env, "obs", "register", str(outside))
    assert code == 0 and payload["added"] is True
    code, payload, err = run_json(env, "obs", "up")
    assert code == 0 and payload["ok"] is True
    argvs = double_argv(log)
    assert ["compose", "version"] in argvs  # the double logs its arguments
    assert any(parts[-2:] == ["up", "-d"] for parts in argvs)


def test_name_clash(obs, monkeypatch):
    """5.1 k: two entries with one safe_name name both."""
    tmp_path, env, log = obs
    one = project(tmp_path, "one")
    two = project(tmp_path, "two")
    registries(tmp_path).parent.mkdir(parents=True, exist_ok=True)
    registries(tmp_path).write_text(f"{one}\n{two}\n", encoding="utf-8")
    monkeypatch.setattr(stack, "safe_name", lambda root: "clash")
    code, payload, err = run_json(env, "obs", "up")
    assert code == 2
    assert "clash" in payload["error"] and str(one) in payload["error"] and str(two) in payload["error"]


# -------------------------------------------------------------------- T10 ---

def test_owner_table(obs):
    """T10: every cell of 5.2's second table, in process."""
    tmp_path, env, log = obs

    # absent: down runs nothing and says so; reset without a record is M2
    code, payload, err = run_json(env, "obs", "down")
    assert code == 0
    assert {"owner": payload["owner"], "compose_exit": payload["compose_exit"]} == {
        "owner": "absent", "compose_exit": None
    }
    code, payload, err = run_json(env, "obs", "reset")
    assert code == 2 and payload["error"] == stack.M2_NO_RECORD

    # absent: up runs and records
    here = project(tmp_path, "watched")
    code, payload, err = run_json(env, "obs", "up", cwd=str(here))
    assert code == 0 and payload["owner"] == "absent" and payload["compose_exit"] == 0
    record = stack.read_record(stack.cfg_dir(str(tmp_path)))
    listed = json.loads(Path(env["DOUBLE_LS"]).read_text(encoding="utf-8"))
    assert record["config_files"] == listed[0]["ConfigFiles"].split(",")
    assert record["previous"] == []
    # now the listing says ours: down runs, reset runs
    code, payload, err = run_json(env, "obs", "down")
    assert code == 0 and payload["owner"] == "ours" and payload["compose_exit"] == 0

    # a listed project with an empty ConfigFiles owns nothing (WR-observe-2:
    # D11's ours needs a non-empty listed string; an empty previous, which
    # every first up leaves, owns nothing either): down and reset are M1,
    # and the double runs no down for either
    (tmp_path / "ls.json").write_text(
        json.dumps([{"Name": "observability", "Status": "running", "ConfigFiles": ""}]),
        encoding="utf-8",
    )
    before_blanks = len(double_argv(log))
    m1_blank = stack.M1_FOREIGN.format(files="unknown files")
    code, payload, err = run_json(env, "obs", "down")
    assert code == 2 and payload["error"] == m1_blank, (payload, err)
    # the double logs its own arguments, so every line is "compose ..." and
    # a filter on the first word cannot see a down (WR-observe-2): no line
    # of either run's share holds the word at all
    after_down = len(double_argv(log))
    down_cell = double_argv(log)[before_blanks:after_down]
    assert down_cell, "the double saw nothing for down"
    assert not any("down" in parts for parts in down_cell), down_cell
    code, payload, err = run_json(env, "obs", "reset")
    assert code == 2 and payload["error"] == m1_blank, (payload, err)
    reset_cell = double_argv(log)[after_down:]
    assert reset_cell, "the double saw nothing for reset"
    assert not any("down" in parts for parts in reset_cell), reset_cell

    # absent with a record: reset runs (the record is ahead of the stack)
    (tmp_path / "ls.json").write_text("[]", encoding="utf-8")
    code, payload, err = run_json(env, "obs", "reset")
    assert code == 0 and payload["owner"] == "absent" and payload["compose_exit"] == 0

    # foreign: M1 on up, down, reset; status and logs run
    (tmp_path / "ls.json").write_text(
        json.dumps([{"Name": "observability", "Status": "running",
                     "ConfigFiles": "/legacy/factory/docker-compose.yml"}]), encoding="utf-8"
    )
    stack.record_path(stack.cfg_dir(str(tmp_path))).unlink()
    m1 = stack.M1_FOREIGN.format(files="/legacy/factory/docker-compose.yml")
    code, payload, err = run_json(env, "obs", "up")
    assert code == 2 and payload["error"] == m1
    code, _, err = run(env, "obs", "up")
    assert m1 in err
    code, payload, err = run_json(env, "obs", "down")
    assert code == 2 and payload["error"] == m1
    code, payload, err = run_json(env, "obs", "reset")
    assert code == 2 and payload["error"] == m1
    Path(env["DOUBLE_PS"]).write_text("abcdef1234567890abcdef12\n", encoding="utf-8")
    code, payload, err = run_json(env, "obs", "status")
    assert code == 0 and payload["owner"] == "foreign" and payload["running"] == 1  # runs

    # foreign: --adopt with a person runs and records
    code, payload, err = run_json(env, "obs", "up", "--adopt", cwd=str(here))
    assert code == 0 and payload["compose_exit"] == 0
    assert stack.read_record(stack.cfg_dir(str(tmp_path)))["config_files"][0].endswith(
        "docker-compose.yml"
    )


def test_adopt_is_person_only(obs):
    """D13: --adopt is refused for a caller and for a non-terminal stdin,
    before docker is looked for: nothing reaches the double."""
    tmp_path, env, log = obs
    before = len(double_argv(log)) if log.exists() else 0
    caller_env = dict(env, VSDD_CALLER="vsdd-factory:clerk")
    code, payload, err = run_json(caller_env, "obs", "up", "--adopt")
    assert code == 2 and "person" in payload["error"]
    code, payload, err = run_json(env, "obs", "up", "--adopt", stdin_tty=False)
    assert code == 2 and "person" in payload["error"]
    after = len(double_argv(log)) if log.exists() else 0
    assert after == before  # the refusal came first
    # and the plain up of a tool call measures fine: no person check there
    code, payload, err = run_json(caller_env, "obs", "up")
    assert code == 2  # M3: nothing registered — but docker ran


# -------------------------------------------------------------------- T11 ---

def test_kills(obs, monkeypatch):
    """T11: every write of ``up`` may die; the next ``up`` heals, and still
    reaches ``DC up -d``; leftover .tmp files go; a held lock is ``busy``."""
    tmp_path, env, log = obs
    here = project(tmp_path, "watched")
    cfg = stack.cfg_dir(str(tmp_path))

    real_write = stack.write_via_tmp
    # attempt k kills the k-th of the three writes of up (the registry, the
    # override, the record), however many actual writes it takes to reach it
    targets = ["watched-factories", "docker-compose.override.yml", "stack.json"]
    state = {"n": 0}

    def flaky(path, data):
        if state["n"] < len(targets) and Path(path).name == targets[state["n"]]:
            state["n"] += 1
            raise OSError("killed")
        return real_write(path, data)

    monkeypatch.setattr(stack, "write_via_tmp", flaky)
    for _ in range(len(targets)):
        code, payload, err = run_json(env, "obs", "up", cwd=str(here))
        assert code == 2, (state["n"], err)  # died mid-flight
    # every kill struck at or before the record: no killed up ran compose
    assert json.loads(Path(env["DOUBLE_LS"]).read_text(encoding="utf-8")) == []
    code, payload, err = run_json(env, "obs", "up", cwd=str(here))
    assert code == 0  # healed
    argvs = double_argv(log)
    assert any(parts[-2:] == ["up", "-d"] for parts in argvs)
    monkeypatch.setattr(stack, "write_via_tmp", real_write)

    # a record ahead of the stack: the next owner is ours by previous
    record = stack.read_record(cfg)
    listing = [{"Name": "observability", "Status": "running",
                "ConfigFiles": ",".join(record["previous"] or record["config_files"])}]
    (tmp_path / "ls.json").write_text(json.dumps(listing), encoding="utf-8")
    code, payload, err = run_json(env, "obs", "down")
    assert code == 0 and payload["owner"] == "ours"

    # a leftover .tmp of the package's own shape goes on the next up
    leftover = stack.ovr_path(cfg).parent / ".docker-compose.override.yml.9999.fe01.tmp"
    leftover.write_text("junk", encoding="utf-8")
    code, _, _ = run_json(env, "obs", "up", cwd=str(here))
    assert code == 0 and not leftover.exists()

    # a held lock gives busy
    monkeypatch.setattr(stack, "_LOCK_WAIT", 0.2)
    with stack.obs_lock(cfg):
        code, payload, err = run_json(env, "obs", "up", cwd=str(here))
        assert code == 2 and "held by another vsdd obs" in payload["error"]


def test_paths(obs):
    """T12: 3.3's table — keys, exits, the exact argv, docker's output off
    stdout."""
    tmp_path, env, log = obs
    here = project(tmp_path, "watched")

    code, payload, _ = run_json(env, "obs", "up", cwd=str(here))
    assert code == 0
    for key, kind in [("registered", bool), ("projects", list), ("override", str),
                      ("owner", str), ("compose_exit", int)]:
        assert key in payload and isinstance(payload[key], kind), key
    assert payload["registered"] is True and payload["projects"] == [
        {"path": str(here), "name": payload["projects"][0]["name"], "state": "mounted"}
    ]

    Path(env["DOUBLE_PS"]).write_text("abcdef1234567890abcdef12\n", encoding="utf-8")
    code, payload, _ = run_json(env, "obs", "status")
    assert code == 0 and payload["running"] == 1 and payload["owner"] == "ours"

    code, payload, _ = run_json(env, "obs", "logs")
    assert code == 0 and payload["lines"] >= 0 and payload["compose_exit"] == 0

    code, payload, _ = run_json(env, "obs", "dashboard")
    assert code == 0 and payload["url"] == "http://localhost:3000"
    code, out, _ = run(env, "obs", "dashboard")
    assert out.strip() == "http://localhost:3000"

    code, payload, _ = run_json(env, "obs", "register", cwd=str(here))
    assert code == 0 and payload["path"] == str(here)  # inside a project: registers it

    code, payload, _ = run_json(env, "obs", "list")
    assert code == 0 and payload["registry"].endswith("watched-factories")
    assert payload["projects"][0]["state"] == "mounted"

    code, payload, _ = run_json(env, "obs", "down")
    assert code == 0 and payload["compose_exit"] == 0

    code, payload, _ = run_json(env, "obs", "reset")
    assert code == 0 and payload["compose_exit"] == 0

    # the exact argv of every compose call the double saw
    argvs = double_argv(log)
    flattened = [" ".join(parts) for parts in argvs]
    assert "compose version" in flattened
    assert any(" ls -a --format json" in line for line in flattened)
    assert any(" up -d" in line for line in flattened)
    assert any(" down -v" in line for line in flattened)
    up_line = next(line for line in flattened if line.endswith(" up -d"))
    assert "-p observability" in up_line and "-f" in up_line
    logs_line = next(line for line in flattened if " logs " in line)
    assert "--tail 50 otel-collector grafana" in logs_line
    psq_line = next(line for line in flattened if " ps -q" in line)
    assert "--status running" in psq_line


def test_docker_output_off_stdout(obs):
    """Docker's own chatter lands on descriptor 2; stdout carries only the
    command's answer. In process the child's descriptors belong to the test
    process, so this row runs the real ``bin/vsdd`` once."""
    import subprocess as sp

    tmp_path, env, log = obs
    here = project(tmp_path, "watched")
    bin_vsdd = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "bin" / "vsdd"
    completed = sp.run(
        ["sh", str(bin_vsdd), "-C", str(here), "obs", "up"],
        capture_output=True, text=True, env=env, timeout=120,
    )
    assert completed.returncode == 0, completed.stderr
    # the double's own stdout rides descriptor 2; stdout carries the reply only
    assert "starting the observability stack" not in completed.stdout
    assert "starting the observability stack" in completed.stderr
    assert '"ok"' not in completed.stderr


# ---------------------------------------------------------- the fixer round ---

def test_previous_is_carried_across_two_ups(obs):
    """WR-observe-9 (T11's 'no previous'): the second ``up`` carries the
    first ``up``'s list into ``previous``, and a listing of ``previous``
    counts as ``ours``."""
    tmp_path, env, log = obs
    here = project(tmp_path, "watched")
    code, payload, err = run_json(env, "obs", "up", cwd=str(here))
    assert code == 0, err
    first = stack.read_record(stack.cfg_dir(str(tmp_path)))["config_files"]
    code, payload, err = run_json(env, "obs", "up", cwd=str(here))
    assert code == 0, err
    record = stack.read_record(stack.cfg_dir(str(tmp_path)))
    assert record["previous"] == first
    assert record["config_files"] == first  # the same files ran again
    # a stack still listed with the previous files is ours
    (tmp_path / "ls.json").write_text(
        json.dumps([{"Name": "observability", "Status": "running",
                     "ConfigFiles": ",".join(record["previous"])}]),
        encoding="utf-8",
    )
    code, payload, err = run_json(env, "obs", "down")
    assert code == 0 and payload["owner"] == "ours", (payload, err)


def test_compose_failure_is_exit_one_with_keys(obs):
    """3.3's exit-1 rows (WR-observe-9): a nonzero compose run is exit 1 with
    every key of the answer present — the double's per-subcommand knobs make
    each row reachable."""
    tmp_path, env, log = obs
    here = project(tmp_path, "watched")
    code, payload, err = run_json(env, "obs", "up", cwd=str(here))
    assert code == 0, err
    code, payload, err = run_json(dict(env, DOUBLE_UP_EXIT="3"), "obs", "up", cwd=str(here))
    assert code == 1 and payload["ok"] is False and payload["compose_exit"] == 3
    for key in ("registered", "projects", "override", "owner", "compose_exit"):
        assert key in payload, key
    code, payload, err = run_json(dict(env, DOUBLE_DOWN_EXIT="4"), "obs", "down")
    assert code == 1 and payload["compose_exit"] == 4 and "owner" in payload
    code, payload, err = run_json(dict(env, DOUBLE_DOWN_EXIT="5"), "obs", "reset", cwd=str(here))
    assert code == 1 and payload["compose_exit"] == 5 and "owner" in payload
    code, payload, err = run_json(dict(env, DOUBLE_LOGS_EXIT="7"), "obs", "logs")
    assert code == 1 and payload["compose_exit"] == 7 and "lines" in payload


def test_refusals_name_their_case(obs, monkeypatch):
    """WR-observe-9 (5.1 g, h): every refusal asserts its message, so a
    removed guard falls through to another refusal or an internal error and
    fails here. ``ls`` over its 30 s is one of them."""
    tmp_path, env, log = obs
    real_run = stack.subprocess.run

    def slow_ls(argv, **kwargs):
        if "ls" in argv:
            raise subprocess.TimeoutExpired(argv, 30.0)
        return real_run(argv, **kwargs)

    monkeypatch.setattr(stack.subprocess, "run", slow_ls)
    code, payload, err = run_json(env, "obs", "up")
    assert code == 2 and "did not finish in 30s" in payload["error"], (payload, err)

    # `obs telemetry` outside an initialised project is refused by the
    # dispatcher's needs check, with its own message (O8; break: needs='none'
    # dies on a None root). The message names the case; no internal error
    # leaks (WR-observe-9).
    plain = tmp_path / "plain-dir"
    plain.mkdir()
    code, payload, err = run_json(env, "-C", str(plain), "obs", "telemetry", "--json")
    assert code == 2 and payload["ok"] is False, (payload, err)
    assert "not an initialised vsdd-factory project" in payload["error"], (payload, err)
    assert "internal error" not in payload["error"], (payload, err)


def test_logs_tail_refuses_negative(obs):
    """WR-observe-14: ``--tail`` is a non-negative integer; a negative one is
    a usage refusal."""
    tmp_path, env, log = obs
    code, payload, err = run_json(env, "obs", "logs", "--tail", "-5", "--json")
    assert code == 2 and payload["ok"] is False and payload["error"], (payload, err)


def test_dashboard_honours_grafana_port(obs):
    """WR-observe-9 (5.1 g): the dashboard answers with the asked port — and
    every port variable is checked, not only Grafana's."""
    tmp_path, env, log = obs
    code, payload, err = run_json(dict(env, VSDD_OBS_GRAFANA_PORT="8080"), "obs", "dashboard", "--json")
    assert code == 0 and payload["url"] == "http://localhost:8080", (payload, err)
    code, payload, err = run_json(dict(env, VSDD_OBS_LOKI_PORT="abc"), "obs", "dashboard", "--json")
    assert code == 2 and "VSDD_OBS_LOKI_PORT" in payload["error"], (payload, err)


def test_up_mounts_and_status_runs_plain_ps(obs):
    """WR-observe-9 (D9, 3.3): ``up`` creates each mounted entry's events
    directory, and ``status`` runs the plain ``ps`` beside ``ps -q``."""
    tmp_path, env, log = obs
    root = tmp_path / "freshmount"
    (root / ".factory").mkdir(parents=True)
    (root / ".factory" / "factory.toml").write_text('[branches]\nmain = "main"\n', encoding="utf-8")
    assert not (root / ".factory" / "local" / "events").exists()
    code, payload, err = run_json(env, "obs", "up", cwd=str(root))
    assert code == 0, err
    assert (root / ".factory" / "local" / "events").is_dir()
    # a second up says registered again, and status's ps argv is the plain one
    code, payload, err = run_json(env, "obs", "up", cwd=str(root))
    assert code == 0 and payload["registered"] is True, (payload, err)
    Path(env["DOUBLE_PS"]).write_text("abcdef1234567890abcdef12\n", encoding="utf-8")
    code, payload, err = run_json(env, "obs", "status")
    assert code == 0 and payload["running"] == 1, (payload, err)
    flattened = [" ".join(parts) for parts in double_argv(log)]
    assert any(line.split()[-1] == "ps" and "-q" not in line for line in flattened), flattened


def test_unreadable_lookup_refuses_every_command(obs):
    """5.2's Unreadable row, every cell (WR-observe-10): a listing outside
    the grammar is exit 2 for ``down``, ``reset``, ``status`` — and ``logs``."""
    tmp_path, env, log = obs
    here = project(tmp_path, "watched")
    code, payload, err = run_json(env, "obs", "up", cwd=str(here))
    assert code == 0, err
    (tmp_path / "ls.json").write_text("not-json", encoding="utf-8")
    for argv in (["obs", "down"], ["obs", "reset"], ["obs", "status"], ["obs", "logs"]):
        code, payload, err = run_json(env, *argv, "--json")
        assert code == 2 and "ls" in payload["error"], (argv, payload, err)


def test_telemetry(obs):
    """T8's CLI half (plan 7.2, WR-observe-9): M4's answer carries KEY, FOUND
    and FILE at exit 1 and writes nothing; ``--replace`` writes; ``--off``
    keeps a differing value."""
    tmp_path, env, log = obs
    root = project(tmp_path, "telt")
    settings = root / ".claude" / "settings.local.json"
    settings.parent.mkdir(parents=True, exist_ok=True)
    original = json.dumps({"env": {"OTHER": "x", "OTEL_METRICS_EXPORTER": "console"}}, indent=2)
    settings.write_text(original, encoding="utf-8")
    # the conflict: M4, exit 1, bytes unchanged
    code, payload, err = run_json(env, "-C", str(root), "obs", "telemetry", "--json")
    assert code == 1, (payload, err)
    assert payload["conflicts"] == [{"key": "OTEL_METRICS_EXPORTER", "found": "console"}]
    code, out, err = run(env, "-C", str(root), "obs", "telemetry")
    assert out.strip() == stack.M4_TEMPLATE.format(
        KEY="OTEL_METRICS_EXPORTER", FOUND="console", FILE=settings
    ), out
    assert settings.read_text(encoding="utf-8") == original
    # --replace writes the five keys and keeps the rest
    code, payload, err = run_json(env, "-C", str(root), "obs", "telemetry", "--replace", "--json")
    assert code == 0 and len(payload["changed"]) == 5, (payload, err)
    document = json.loads(settings.read_text(encoding="utf-8"))
    assert document["env"]["OTHER"] == "x"
    assert document["env"]["OTEL_METRICS_EXPORTER"] == "otlp"
    # --off removes ours and keeps a differing value
    document["env"]["OTEL_LOGS_EXPORTER"] = "elsewhere"
    settings.write_text(json.dumps(document, indent=2), encoding="utf-8")
    code, payload, err = run_json(env, "-C", str(root), "obs", "telemetry", "--off", "--json")
    assert code == 0, (payload, err)
    now = json.loads(settings.read_text(encoding="utf-8"))["env"]
    assert now["OTEL_LOGS_EXPORTER"] == "elsewhere"
    assert "OTEL_METRICS_EXPORTER" not in now


def test_held_lock_stops_up_before_the_stack_runs(obs, monkeypatch):
    """WR-observe-15 (5.2): the lock covers the first read, so a held lock
    stops ``up``, ``down`` and ``reset`` after ``compose version`` and
    before the owner lookup: only ``compose version`` reaches the double —
    no ``ls`` — and nothing of the record is written."""
    tmp_path, env, log = obs
    here = project(tmp_path, "watched")
    monkeypatch.setattr(stack, "_LOCK_WAIT", 0.2)
    with stack.obs_lock(stack.cfg_dir(str(tmp_path))):
        for argv in (["obs", "up"], ["obs", "down"], ["obs", "reset"]):
            code, payload, err = run_json(env, *argv, cwd=str(here))
            assert code == 2 and "held by another vsdd obs" in payload["error"], (argv, payload, err)
    flattened = [" ".join(parts) for parts in double_argv(log)]
    assert flattened, "the double saw nothing at all"
    assert all(line == "compose version" for line in flattened), flattened
    assert not stack.registry_path(stack.cfg_dir(str(tmp_path))).exists()


def test_line_break_project_never_reaches_the_registry(obs):
    """WR-observe-4 (5.1 l): a project whose path holds a newline is refused
    by ``up`` and by ``register`` before the registry changes one byte."""
    tmp_path, env, log = obs
    registry = registries(tmp_path)
    registry.parent.mkdir(parents=True, exist_ok=True)
    registry.write_bytes(b"")
    weird = tmp_path / "a\nb"
    (weird / ".factory").mkdir(parents=True)
    (weird / ".factory" / "factory.toml").write_text('[branches]\nmain = "main"\n', encoding="utf-8")
    code, payload, err = run_json(env, "obs", "up", cwd=str(weird))
    assert code == 2 and "line break" in payload["error"], (payload, err)
    code, payload, err = run_json(env, "obs", "register", str(weird), "--json")
    assert code == 2 and "line break" in payload["error"], (payload, err)
    assert registry.read_bytes() == b""


def test_register_and_unregister_resolve_the_given_path(obs):
    """WR-observe-6 (D10): register refuses a PATH that does not exist; a
    relative PATH resolves against the invocation's start; unregister drops
    the entry line itself — gone or not initialised — and a gone nested path
    removes nothing."""
    tmp_path, env, log = obs
    outer = project(tmp_path, "outer")
    inner_gone = outer / "inner"  # never created
    # register of a mistyped path is a refusal, not the ancestor's registration
    code, payload, err = run_json(env, "obs", "register", str(inner_gone), "--json")
    assert code == 2 and "no such directory" in payload["error"], (payload, err)
    # a relative PATH resolves against -C, not the process's own directory
    code, payload, err = run_json(env, "-C", str(tmp_path), "obs", "register", "outer", "--json")
    assert code == 0 and payload["added"] is True and payload["path"] == str(outer), (payload, err)
    # a gone path nested in a registered project removes nothing
    code, payload, err = run_json(
        env, "-C", str(tmp_path), "obs", "unregister", "outer/inner", "--json"
    )
    assert code == 2, (payload, err)
    entries = stack.registry_entries(stack.read_registry(stack.cfg_dir(str(tmp_path))))
    assert entries == [str(outer)]
    # unregister of the project itself drops the entry
    code, payload, err = run_json(env, "obs", "unregister", str(outer), "--json")
    assert code == 0 and payload["removed"] is True and payload["path"] == str(outer)
    # an entry that is gone can still be unregistered by its literal path
    gone_entry = tmp_path / "vanished"
    stack.registry_path(stack.cfg_dir(str(tmp_path))).write_text(f"{gone_entry}\n", encoding="utf-8")
    code, payload, err = run_json(env, "obs", "unregister", str(gone_entry), "--json")
    assert code == 0 and payload["removed"] is True, (payload, err)
    entries = stack.registry_entries(stack.read_registry(stack.cfg_dir(str(tmp_path))))
    assert entries == []
    # an existing directory that is no project is a refusal, not a silence
    plain = tmp_path / "plain"
    plain.mkdir()
    code, payload, err = run_json(env, "obs", "unregister", str(plain), "--json")
    assert code == 2 and "no initialised" in payload["error"], (payload, err)


def test_unregister_matches_the_verbatim_registry_line(obs):
    """WR-observe-6 (D10): an ``unregister`` of PATH first compares the text
    itself with the registry's lines — a line that is not the normalised
    spelling of a project (a trailing slash, a relative line an old registry
    carried) is still removable by the very text that holds it."""
    tmp_path, env, log = obs
    proj = project(tmp_path, "slashy")
    registry = registries(tmp_path)
    registry.parent.mkdir(parents=True, exist_ok=True)
    registry.write_text(f"{proj}/\nrelative/entry\n", encoding="utf-8")
    # the normalising break answers removed false here and leaves the line
    code, payload, err = run_json(env, "obs", "unregister", f"{proj}/", "--json")
    assert code == 0 and payload["removed"] is True, (payload, err)
    code, payload, err = run_json(
        env, "-C", str(tmp_path), "obs", "unregister", "relative/entry", "--json"
    )
    assert code == 0 and payload["removed"] is True, (payload, err)
    assert registry.read_text(encoding="utf-8") == ""
