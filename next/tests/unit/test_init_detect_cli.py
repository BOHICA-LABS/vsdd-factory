"""The ``init`` command line as the other units consume it (plan 7, the
``l:`` tests): l:keys, l:launcher, l:hub."""

from __future__ import annotations

import json
import os
import shlex
import subprocess

from vsdd.config import load

from ._fresh_repo import LAUNCHER, cli, repo, state_branch, tenv, tool  # noqa: F401 - fixtures ride along

#: The fixtures pytest resolves by name; named here so the import reads as
#: used and the test parameters do not read as redefinitions.
_FIXTURES = (tenv,)

CONFIG = ('schema = 1\n\n[paths]\nsource = ["src/**"]\n'
          'docs = ["README.md"]\n\n[commands]\nrun = "x {port}"\n')

#: The key set of 3.1, with the type of each value.
OBJECT_KEYS = {
    "state": str,
    "root": str,
    "config": str,
    "renamed": str,
    "created": bool,
    "mounted": bool,
    "detected": dict,
    "undetected": list,
    "next": list,
    "remote_branches": list,
    "trials": list,
    "checks": list,
    "unclassed": list,
    "leftovers": list,
    "unclassed_count": int,
    "leftovers_count": int,
}


def test_keys(tmp_path):
    """l:keys: the key set, the types and the exit code on each path that
    prints an object; the refused path prints the dispatcher's error form."""
    # Created.
    root = repo(tmp_path, "created")
    code, data, err = cli(root, "init")
    assert (code, data["state"]) == (0, "ready"), err
    for key, kind in OBJECT_KEYS.items():
        assert key in data, key
        assert isinstance(data[key], kind), (key, type(data[key]))
    assert data["created"] is True and data["mounted"] is True
    assert {c["id"] for c in data["checks"]} == {
        "test-report", "run-port", "path-classes", "trial-leftovers",
    }
    assert data["unclassed_count"] == len(data["unclassed"])
    assert data["leftovers_count"] == len(data["leftovers"])
    assert isinstance(data["detected"], dict) and data["detected"]
    assert all(isinstance(t, dict) for t in data["trials"])

    # Nothing to do (ready again): created and mounted false.
    code, data, err = cli(root, "init")
    assert (code, data["state"]) == (0, "ready"), err
    assert data["created"] is False and data["mounted"] is False

    # Mounted an existing branch: checks from the mounted file, no trials.
    root = repo(tmp_path, "mounted", files={"src/a.py": "v = 1\n"})
    state_branch(root, {"factory.toml": CONFIG, "notes.json": "{}", ".gitignore": "local/\n"})
    code, data, err = cli(root, "init")
    assert (code, data["state"]) == (0, "ready"), err
    assert data["created"] is False and data["mounted"] is True
    assert data["detected"] == {} and data["trials"] == []
    assert {c["id"] for c in data["checks"]} == {
        "test-report", "run-port", "path-classes", "trial-leftovers",
    }
    port = next(c for c in data["checks"] if c["id"] == "run-port")
    assert port["status"] == "ok"  # measured on the mounted file
    assert data["unclassed"] == [] and data["unclassed_count"] == 0

    # Legacy: exit 1, next as today, four checks unmeasured, lists empty.
    root = repo(tmp_path, "legacy")
    state = root / ".factory"
    state.mkdir()
    (state / "STATE.md").write_text("# old\n", encoding="utf-8")
    code, data, err = cli(root, "init")
    assert (code, data["state"]) == (1, "legacy"), err
    assert any("import" in step for step in data["next"])
    for key, kind in OBJECT_KEYS.items():
        assert key in data, key
        assert isinstance(data[key], kind), (key, type(data[key]))
    assert [c["id"] for c in data["checks"]] == [
        "test-report", "run-port", "path-classes", "trial-leftovers",
    ]
    assert all(c["status"] == "unmeasured" and c["message"] for c in data["checks"])
    assert data["unclassed"] == [] and data["leftovers"] == []
    assert data["unclassed_count"] == 0 and data["leftovers_count"] == 0
    assert data["trials"] == []

    # Partial: exit 1, the repair named.
    root = repo(tmp_path, "partial")
    state = root / ".factory"
    state.mkdir()
    (state / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    code, data, err = cli(root, "init")
    assert code == 1 and data["state"] == "partial"
    assert any("status --fix" in step for step in data["next"])
    assert all(c["status"] == "unmeasured" for c in data["checks"])

    # The --fresh create path (the finding on the unwalked path): the same
    # key set, with renamed filled and remote_branches a list.
    root = repo(tmp_path, "freshkeys", files={"src/a.py": "v = 1\n"})
    state_branch(root, {"factory.toml": CONFIG, "notes.json": "{}", ".gitignore": "local/\n"})
    code, data, err = cli(root, "init", "--fresh")
    assert (code, data["state"]) == (0, "ready"), err
    for key, kind in OBJECT_KEYS.items():
        assert key in data, key
        assert isinstance(data[key], kind), (key, type(data[key]))
    assert data["created"] is True and data["renamed"] == "factory-artifacts-rc"
    assert data["remote_branches"] == []  # no remote in this project
    assert data["trials"] == []  # no toolchain marker, no trial

    # Refused: exit 2, and with --json the dispatcher's error object alone.
    root = repo(tmp_path, "refused")
    code, data, err = cli(root, "init", "--fresh", "--json", caller="vsdd-factory:implementer")
    assert code == 2
    assert set(data) == {"ok", "error"} and data["ok"] is False


def test_launcher_writes_detected_commands_the_loader_reads(tmp_path, tenv):
    """l:launcher: through P/bin/vsdd with a stand-in cargo, the detected
    commands are written into [commands] and the loader reads them back."""
    root = repo(tmp_path, "cargoproj", files={
        "Cargo.toml": "[package]\nname = 'x'\nversion = '0.1.0'\n",
    })
    ran = tmp_path / "cargo-ran.txt"
    tool(tenv, "cargo", f'echo "$@" >> {shlex.quote(str(ran))}\nexit 0')
    proc = subprocess.run(
        [str(LAUNCHER), "-C", str(root), "init", "--json"],
        capture_output=True, text=True,
        env={"PATH": f"{tenv}:{os.environ.get('PATH', '')}", "HOME": str(tmp_path)},
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert (payload["ok"], payload["state"]) == (True, "ready")
    # The trial ran the stand-in.
    assert ran.exists()
    # The file loads, and build sits in [commands] — not outside any section.
    config = load(root / ".factory" / "factory.toml")
    assert config.command("build") == "cargo build --workspace"
    assert config.command("run") == ""
    assert (root / ".factory" / "factory.toml").is_file()


def test_hub_is_refused_until_hub_state(tmp_path):
    """l:hub, the built answer (hub-state built `init --hub`): a fresh
    project takes `--hub` and answers a hub with no members; `--member`
    without `--hub` stays the usage error (hub-state's i::refused holds the
    rest)."""
    root = repo(tmp_path, "hub0")
    code, data, err = cli(root, "init", "--hub")
    assert code == 0, (data, err)
    assert 'layout = "hub"' in (root / ".factory" / "factory.toml").read_text(
        encoding="utf-8"
    )
    code, data, err = cli(root, "init", "--member", "x=repos/x")
    assert code == 2
    assert "--member needs --hub" in err


def test_init_warns_when_the_report_names_no_file(tmp_path):
    """WR-doctor-F1-4: a configured, readable test report that names no
    file is named in the reply's next steps — `record file="<path>" in the
    test report` — because the gate's red record cannot say which file a
    failed case is in. The break: the warning dropped."""
    root = repo(tmp_path, "warn-report")
    code, data, err = cli(root, "init")
    assert code == 0, (data, err)
    from tests.unit._repo import set_keys

    set_keys(root, "commands", test="true", test_report="junit:report.xml")
    (root / "report.xml").write_text(
        '<?xml version="1.0"?>\n<testsuite name="s">\n'
        '<testcase name="t1" classname="tests.mod" />\n</testsuite>\n',
        encoding="utf-8",
    )
    code, data, err = cli(root, "init")
    assert code == 0, (data, err)
    assert any(
        'record file="<path>" in the test report' in line
        for line in data.get("next", [])
    ), data.get("next")
