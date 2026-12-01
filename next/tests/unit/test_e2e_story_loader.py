"""The loader's two forms, the keys, the extra directories and the
slow-gate command (plan e2e-story.md 3.5; RE 3.1, item 6).

Every test here loads the real fixture through the real ``make_sample_repo.sh``,
the real ``init`` and the real stores; the fragment of ``E/fixtures/holdout/``
is tracked, so a load with ``extra`` lays it over and the project stays valid.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import time
from pathlib import Path

import pytest

from tests.e2e.fixtures.load import (
    LoadFailed,
    LoadRefused,
    REMOTE_ADDRESS,
    load,
    main as load_main,
)

NEXT = Path(__file__).resolve().parents[2]
FRAGMENT = NEXT / "tests" / "e2e" / "fixtures" / "holdout"
SAMPLE = NEXT / "tests" / "e2e" / "sample-project"


def test_remote_address_matches_the_delivery_fixture():
    """RE 3.1: `LD.REMOTE_ADDRESS` held equal to
    `delivery_pr_fixtures.ADDRESS`."""
    from tests.unit import delivery_pr_fixtures

    assert REMOTE_ADDRESS == delivery_pr_fixtures.ADDRESS


def test_the_remote_form_makes_and_pushes_the_bare_repository(tmp_path):
    """3.5: the bare repository is made where none exists, addressed
    REMOTE_ADDRESS through `url.<bare>.insteadOf`, remote `origin`, `main`
    pushed with its upstream; `delivery.ci` is `required`, `state.push`
    false, and the delivery mode stays the sample's `pr`."""
    bare = tmp_path / "origin.git"
    summary = load("story-ready", tmp_path / "proj", local=False, remote=bare)
    assert summary["ok"] is True
    assert summary["remote"] == str(bare)
    assert summary["mode"] == "pr"
    assert bare.is_dir() and (bare / "HEAD").is_file()
    heads = subprocess.run(
        ["git", "-C", str(bare), "rev-parse", "refs/heads/main"],
        capture_output=True, text=True,
    )
    assert heads.returncode == 0, heads.stderr
    project = tmp_path / "proj"
    upstream = subprocess.run(
        ["git", "-C", str(project), "rev-parse", "--abbrev-ref", "main@{upstream}"],
        capture_output=True, text=True,
    )
    assert upstream.stdout.strip() == "origin/main"
    from vsdd.config import load as config_load

    config = config_load(project / ".factory" / "factory.toml")
    assert config.get("delivery", "ci") == "required"
    assert config.get("state", "push") is False
    assert config.get("delivery", "mode") == "pr"
    assert config.get("spikes", "per_run") == 0
    # The loaded project is valid.
    from vsdd.cli import dispatch
    import io

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(project), "validate", "--json"],
                         stdout=out, stderr=err, stdin_tty=True,
                         environ={"HOME": str(project.parent)})
    assert code == 0, err.getvalue()


def test_the_fragment_loads_and_the_project_stays_valid(tmp_path):
    """`extra` lays the tracked holdout fragment over `.factory/`; the
    loaded project validates with it in place."""
    summary = load("story-ready", tmp_path / "proj", local=True,
                   extra=(FRAGMENT,))
    assert summary["remote"] == ""
    project = tmp_path / "proj"
    fragment = project / ".factory" / "holdout" / "HS-001.md"
    assert fragment.is_file()
    text = fragment.read_text(encoding="utf-8")
    assert "id: HS-001" in text and "status: active" in text
    assert "[BC-1.01.001]" in text and "must_pass: true" in text
    from vsdd.cli import dispatch
    import io

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(project), "validate", "--json"],
                         stdout=out, stderr=err, stdin_tty=True,
                         environ={"HOME": str(project.parent)})
    assert code == 0, err.getvalue()


def test_the_last_line_of_the_fragment_is_one_fixed_word():
    """RE 3.1, item 7: the fragment's last line is one fixed word, the
    token the smoke probes ask for."""
    lines = [line for line in (FRAGMENT / "factory" / "holdout" / "HS-001.md")
             .read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(lines[-1].split()) == 1, lines[-1]


def test_extra_layering_order_and_refusals(tmp_path):
    """An extra directory's `factory/**` lands after the overlay's own; one
    with no `factory/` is refused before anything is created; a file that
    would overwrite is a named failure."""
    overlay_extra = tmp_path / "second"
    (overlay_extra / "factory" / "notes").mkdir(parents=True)
    (overlay_extra / "factory" / "notes" / "second.md").write_text(
        "laid over second\n", encoding="utf-8"
    )
    summary = load("story-ready", tmp_path / "proj", local=True, extra=(overlay_extra,))
    assert summary["ok"] is True
    assert (tmp_path / "proj" / ".factory" / "notes" / "second.md").is_file()

    empty = tmp_path / "empty-extra"
    empty.mkdir()
    with pytest.raises(LoadRefused, match="factory/"):
        load("story-ready", tmp_path / "proj2", local=True, extra=(empty,))
    assert not (tmp_path / "proj2").exists()

    clashing = tmp_path / "clashing"
    (clashing / "factory" / "specs").mkdir(parents=True)
    real = NEXT / "tests" / "e2e" / "fixtures" / "story-ready" / "factory" / "specs"
    shutil.copytree(real, clashing / "factory" / "specs", dirs_exist_ok=True)
    with pytest.raises(LoadFailed) as caught:
        load("story-ready", tmp_path / "proj3", local=True, extra=(overlay_extra, clashing))
    assert "already exists" in str(caught.value)


def test_keys_apply_after_the_forms_own(tmp_path):
    """`keys` go through `set_key` after the form's own keys; a literal with
    a backslash is refused first; a key naming no line is a config failure."""
    summary = load("story-ready", tmp_path / "proj", local=True, keys=(
        ("spikes", "per_step", "1"),
        ("spikes", "per_run", "2"),
    ))
    assert summary["ok"] is True
    from vsdd.config import load as config_load

    config = config_load(tmp_path / "proj" / ".factory" / "factory.toml")
    assert config.get("spikes", "per_step") == 1
    assert config.get("spikes", "per_run") == 2

    backslashed = tmp_path / "proj-backslash"
    with pytest.raises(LoadRefused, match="backslash"):
        load("story-ready", backslashed, local=True, keys=(
            ("delivery", "mode", '"lo\\\\cal"'),
        ))
    assert not backslashed.exists()  # refused before anything was created

    with pytest.raises(LoadFailed) as caught:
        load("story-ready", tmp_path / "proj4", local=True, keys=(
            ("nosuch", "key", "1"),
        ))
    assert caught.value.step == "config"


def test_the_slow_gate_command_sleeps_once(tmp_path):
    """3.4, the gate's command at 2 s: the composed command sleeps once,
    writes the marker, and execs the sample's own test -- its exit code --
    and the second run is fast. The value parses as the one TOML string it
    is stored as."""
    run_dir = tmp_path / "gate"
    run_dir.mkdir()
    (run_dir / "run.json").write_text(json.dumps({"leg": {
        "mode": "local", "kill": "", "slow_gate": 2.0, "spikes": "none",
        "holdout": False,
    }}), encoding="utf-8")
    from tests.e2e import legs

    arguments = legs.load_arguments("gate11", run_dir)
    literal = arguments["keys"][0][2]
    import tomllib

    command = tomllib.loads(f"test = {literal}")["test"]  # one TOML string
    assert "slow-gate.done" in command

    repo = tmp_path / "repo"
    shutil.copytree(SAMPLE, repo)
    begun = time.monotonic()
    first = subprocess.run(["sh", "-c", command], cwd=repo, capture_output=True, text=True)
    slow = time.monotonic() - begun
    assert first.returncode == 0, first.stderr  # the sample's own exit code
    assert (run_dir / "slow-gate.done").is_file()
    begun = time.monotonic()
    second = subprocess.run(["sh", "-c", command], cwd=repo, capture_output=True, text=True)
    fast = time.monotonic() - begun
    assert second.returncode == 0
    assert slow > 1.5 and fast < slow - 1.0, (slow, fast)


def test_the_slow_gate_command_carries_a_directory_with_a_space(tmp_path):
    """WR-e2e-story-1: a run directory with a space and an accented letter
    is quoted in the gate's command, so the marker is written there -- the
    break was the marker's bare path, which made the gate break the leg
    (5.1). The write stands after the sleep: the marker is the token of a
    run that slept, never of the call that began it."""
    import tomllib

    from tests.e2e import legs

    run_dir = tmp_path / "the run dir é"
    run_dir.mkdir()
    (run_dir / "run.json").write_text(json.dumps({"leg": {
        "mode": "local", "kill": "", "slow_gate": 2.0, "spikes": "none",
        "holdout": False,
    }}), encoding="utf-8")
    arguments = legs.load_arguments("gate11", run_dir, {
        "mode": "local", "kill": "", "slow_gate": 2.0, "spikes": "none",
        "holdout": False,
    })
    literal = arguments["keys"][0][2]
    command = tomllib.loads(f"test = {literal}")["test"]
    marker = run_dir / "slow-gate.done"

    repo = tmp_path / "repo"
    shutil.copytree(SAMPLE, repo)
    first = subprocess.run(["sh", "-c", command], cwd=repo, capture_output=True, text=True)
    assert first.returncode == 0, first.stderr
    assert marker.is_file(), "the marker was never written under the spaced directory"
    assert not (repo / "slow-gate.done").exists()
    second = subprocess.run(["sh", "-c", command], cwd=repo, capture_output=True, text=True)
    assert second.returncode == 0
    assert "sleep" in command


def test_a_first_slow_run_killed_mid_sleep_writes_no_marker(tmp_path):
    """WR-e2e-story-13 c: the marker is the token of a run that SLEPT. A
    first slow run killed mid-sleep writes nothing -- the sleep child is
    waited for, not a length of time -- and the run after it still sleeps
    the full gate and writes the marker then. The break is the marker
    written first: it would stand already while the first run sleeps."""
    import tomllib

    from tests.e2e import legs

    run_dir = tmp_path / "gate-killed"
    run_dir.mkdir()
    (run_dir / "run.json").write_text(json.dumps({"leg": {
        "mode": "local", "kill": "", "slow_gate": 2.0, "spikes": "none",
        "holdout": False,
    }}), encoding="utf-8")
    arguments = legs.load_arguments("gate11", run_dir)
    literal = arguments["keys"][0][2]
    command = tomllib.loads(f"test = {literal}")["test"]
    marker = run_dir / "slow-gate.done"

    repo = tmp_path / "repo"
    shutil.copytree(SAMPLE, repo)
    process = subprocess.Popen(["sh", "-c", command], cwd=repo,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        # Wait for the event, never a length of time: the kill lands once
        # the shell holds a child -- it is inside its sleep -- and at
        # latest after half a minute of load.
        deadline = time.monotonic() + 30.0
        while time.monotonic() < deadline:
            children = subprocess.run(
                ["sh", "-c", f"pgrep -P {process.pid} || true"],
                capture_output=True, text=True, timeout=30,
            )
            if children.stdout.strip():
                break
            time.sleep(0.2)
        else:
            pytest.fail("the gate's shell never started its sleep child")
        assert not marker.is_file(), "the marker stood before the sleep ended"
        process.terminate()
        process.wait(timeout=60)
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=60)
    assert process.returncode != 0
    assert not marker.is_file(), "a killed mid-sleep run wrote the marker"

    begun = time.monotonic()
    second = subprocess.run(["sh", "-c", command], cwd=repo, capture_output=True, text=True)
    took = time.monotonic() - begun
    assert second.returncode == 0, second.stderr
    assert marker.is_file()
    assert took > 1.5, took  # the run after it still sleeps the whole gate


def test_a_relative_remote_from_another_working_directory(tmp_path, monkeypatch):
    """WR-e2e-story-9: the remote form resolves a relative --remote against
    the caller's working directory, once, so a call from a chdir'd cwd
    makes, addresses and pushes the bare repository where the call named
    it. The break was the bare path carried relative: `git init` made it
    beside the caller and the push, run in the project, could not read it."""
    import os

    home = tmp_path / "home"
    home.mkdir()
    project = home / "run" / "proj"
    monkeypatch.chdir(home)
    summary = load("story-ready", "run/proj", local=False, remote="run/origin.git")
    assert summary["ok"] is True
    assert summary["remote"] == str(home / "run" / "origin.git")
    assert (home / "run" / "origin.git" / "HEAD").is_file()
    assert project.is_dir()
    # The address the project pushes to is the absolute bare repository.
    upstream = subprocess.run(
        ["git", "-C", str(project), "rev-parse", "--abbrev-ref", "main@{upstream}"],
        capture_output=True, text=True,
    )
    assert upstream.stdout.strip() == "origin/main"
    heads = subprocess.run(
        ["git", "-C", str(home / "run" / "origin.git"), "rev-parse", "refs/heads/main"],
        capture_output=True, text=True,
    )
    assert heads.returncode == 0, heads.stderr
    assert os.path.isabs(summary["remote"])


def test_the_form_refusals_and_the_remedy(tmp_path):
    """A call with neither or both forms is refused before anything is
    created, naming the remedy; the remedy run as a person would type it
    loads the fixture; a used remote is refused; a remote inside a git work
    tree is refused."""
    with pytest.raises(LoadRefused, match="pass --local, or --remote <directory>"):
        load("story-ready", tmp_path / "a", local=False)
    assert not (tmp_path / "a").exists()

    with pytest.raises(LoadRefused, match="not both"):
        load("story-ready", tmp_path / "b", local=True, remote=tmp_path / "bare.git")
    assert not (tmp_path / "b").exists()

    # The remedy, typed as the refusal says it: `load.py ... --local`.
    code = load_main(["story-ready", str(tmp_path / "c"), "--local"])
    assert code == 0
    assert (tmp_path / "c" / ".factory" / "factory.toml").is_file()

    # A remote that exists is refused; one in a git work tree too.
    used = tmp_path / "used.git"
    subprocess.run(["git", "init", "-q", "--bare", str(used)], check=True)
    with pytest.raises(LoadRefused, match="exists already"):
        load("story-ready", tmp_path / "d", local=False, remote=used)
    subprocess.run(["git", "init", "-q", "-b", "main", str(tmp_path / "repo")], check=True)
    with pytest.raises(LoadRefused, match="git work tree"):
        load("story-ready", tmp_path / "e", local=False, remote=tmp_path / "repo" / "inner.git")
    # The apostrophe of the caller's grammar is refused in the remote too.
    with pytest.raises(LoadRefused, match="apostrophe"):
        load("story-ready", tmp_path / "f", local=False, remote=tmp_path / "people's.git")
