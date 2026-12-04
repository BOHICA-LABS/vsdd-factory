"""The misc rows (plan widen/wave-4/hub-state.md 3.9; the ``k`` rows of
section 7 and the edges of 5.1): the named spike of a run's member,
``cycle close``, the ``[[repo]]`` toolchain table, and
``fix-team-core-C1-3``: ``state_remotes`` reads the exit of
``show-ref --verify --quiet``."""

from __future__ import annotations

import pytest

from tests.unit.hub_project import make_hub


def test_k_state_remotes(tmp_path):
    """fix-team-core-C1-3 as WR-hub-state-11 measures it: git exits other
    than 0 or 1 are a GitError with git's line (F5: 128 for a bare
    ``editor`` line, asserted unconditionally); ``vsdd init`` exits 2 with
    git's line."""
    hub = make_hub(tmp_path)
    from vsdd.state.gitrun import GitError
    from vsdd.state.mount import state_remotes

    held = state_remotes(hub)
    assert held == []  # the hub's own state branch is not on any remote yet
    # a remote, so the ref probe runs at all
    import subprocess

    subprocess.run(
        ["git", "-C", str(hub), "remote", "add", "origin",
         str(tmp_path / "seed-api.git")],
        check=True, capture_output=True,
    )
    # unmount first: the broken config makes every git call exit 128
    removed = subprocess.run(
        ["git", "-C", str(hub), "worktree", "remove", "--force",
         str(hub / ".factory")],
        capture_output=True, text=True,
    )
    assert removed.returncode == 0, (removed.stderr, removed.stdout)
    # F5: a bare `editor` line makes git's ref probe exit 128, whatever it
    # reads (the break "read stdout"): a GitError, unconditionally
    (hub / ".git" / "config").write_text(
        (hub / ".git" / "config").read_text(encoding="utf-8")
        + "[core]\n\teditor\n",
        encoding="utf-8",
    )
    with pytest.raises(GitError) as err:
        state_remotes(hub)
    assert "editor" in err.value.stderr or "fatal" in err.value.stderr
    # init answers exit 2 with git's line: unmounted, init reads the remotes
    from tests.unit.story_ready import run_vsdd

    code, out, err_text = run_vsdd(hub, "init", "--json", environ={"HOME": str(tmp_path)})
    assert code == 2, (out, err_text)



def _approve_spec(root) -> None:
    """The specification approved over the digest that holds the toolchain
    file (the toolchain's own gate, D9)."""
    from tests.unit.test_cycles_support import write_state
    from vsdd.state import decisions, digests

    digest, files = digests.spec_digest(root)
    decisions.decision_open(
        root, cycle="_standing", kind="spec",
        packet="The spec.", digest=digest, files=files,
    )
    decisions.settle_decision(root, "spec", "approve", [], "", None)
    _ = write_state


def test_k_toolchain(tmp_path):
    """3.9: a `[[repo]]` table of toolchain.toml fills that entry's unset
    keys, measured as the top level is."""
    hub = make_hub(tmp_path)
    from tests.unit.test_cycles_support import write_state

    # `make_hub` ran `init --hub`: the layout is set and factory.toml keeps
    # its `[[repo]]` blocks, which the placement reads as text.
    write_state(
        hub, "specs/architecture/toolchain.toml",
        "[commands]\ntest = \"python -m pytest -q\"\n\n"
        '[[repo]]\nname = "api"\n[repo.commands]\nlint = "make lint"\n',
    )
    _approve_spec(hub)
    from vsdd.state import toolchain as TC

    plan = TC.toolchain_plan(hub)
    assert plan["state"] == "pending", plan
    assert any(item.get("repo") == "api" and item["key"] == "lint"
               for item in plan["lines"])
    applied = TC.toolchain_apply(hub)
    assert applied["state"] == "applied", applied
    from vsdd.config import load
    from vsdd.hub import member_entry

    config = load(hub / ".factory" / "factory.toml")
    entry = member_entry(config, "api")
    assert entry["commands"]["lint"] == "make lint"

    # WR-hub-state-18: the entry's region extends over [repo.*]
    # sub-tables — an unset key under an existing sub-table is placed
    # there, and no second declaration of the section is appended (the
    # break: the region ends at the first `[` and the placement appends an
    # inline table beside it)
    from vsdd.state.toolchain import _entry_candidate

    factory_text = (
        'schema = 1\n[[repo]]\nname = "api"\npath = "repos/api"\n'
        '[repo.commands]\ntest = ""\n[repo.commands.env]\nSPECS = ""\n'
    )
    placed = _entry_candidate(factory_text, [
        {"name": "api", "items": [
            {"table": "commands", "key": "test", "value": "pytest -q"},
            {"table": "commands.env", "key": "SPECS", "value": "1"},
        ]},
    ])
    assert 'test = "pytest -q"' in placed
    assert 'SPECS = "1"' in placed
    assert placed.count("[repo.commands]") == 1, placed
    assert "commands = {" not in placed, placed
    # the unset line itself is replaced in place, not left behind beside a
    # fresh inline table (the break appends and keeps it)
    assert 'test = ""' not in placed, placed

    # the inline-table form of an entry: the planned key lands in the
    # entry's own inline `commands` table, never beside it as a new line
    inline_text = (
        'schema = 1\n[[repo]]\nname = "api"\npath = "repos/api"\n'
        'commands = { test = "" }\n'
    )
    placed = _entry_candidate(inline_text, [
        {"name": "api", "items": [
            {"table": "commands", "key": "test", "value": "pytest -q"},
        ]},
    ])
    assert placed.count("commands = {") == 1, placed
    assert 'test = "pytest -q"' in placed, placed
    assert 'test = ""' not in placed, placed

    # WR-hub-state-18: when the measurement fails, the refusal names the
    # entry's planned keys — `[[repo]] api: [commands] lint` — never the
    # bare clause. Break: _by_hand returns the bare clause.
    from vsdd.state.toolchain import _Refused, _measure

    with pytest.raises(_Refused) as excinfo:
        _measure(
            '[[repo]]\nname = "api"\n',
            {"repo": [{"name": "api"}]},
            '[[repo]]\nname = "wrong entry"\n',
            [{"repo": "api", "table": "commands", "key": "lint",
              "value": "make lint"}],
        )
    assert "[[repo]] api: [commands] lint" in excinfo.value.message, (
        excinfo.value.message
    )


def test_k_spike(tmp_path, monkeypatch):
    """3.9, WR-hub-state-19: a named spike under a member's run is cut in
    that member's repository; a run of no member is `repo_needed`; a quick
    spike under a hub-level run is not refused — the hub repository takes
    it. The break: refusing the quick spike, or refusing before the caller
    is established."""
    hub = make_hub(tmp_path)
    from vsdd.config import load
    from vsdd.hooks import admissions as admissions_lib
    from vsdd.state.spikes import SpikeRefused, spike_open

    # one asker type paired for the marker, read on the real module (E9)
    monkeypatch.setattr(
        admissions_lib, "asker_types",
        lambda project, *, session_id, agent_id: ["vsdd-factory:implementer"],
    )
    config = load(hub / ".factory" / "factory.toml")
    marker = {"agent_id": "a-one", "session_id": "hub-spike", "cwd": str(hub)}

    # a run whose repository is api: the named spike is cut in api, its base
    # the api member's head — made a tag of the hub, the one git both know
    import subprocess

    api_head = subprocess.run(
        ["git", "-C", str(hub / "repos" / "api"), "rev-parse", "HEAD"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    subprocess.run(
        ["git", "-C", str(hub), "fetch", "-q", str(hub / "repos" / "api"), "main"],
        check=True, capture_output=True,
    )
    subprocess.run(
        ["git", "-C", str(hub), "update-ref", "refs/tags/api-base", api_head],
        check=True, capture_output=True,
    )
    api_run = _begin_run(hub, "spike", "s", repository="api")
    spike_open(
        hub, run_id=api_run, step="", question_file={"question": "why?"},
        name="probe-api", ref="api-base", asker_type="", config=config,
        marker=marker,
    )
    assert "spike/probe-api" in _branch_at(hub / "repos" / "api")
    assert "spike/probe-api" not in _branch_at(hub)

    # a hub-level run of no member: repo_needed for a name
    top_run = _begin_run(hub, "spike", "s", repository="")
    with pytest.raises(SpikeRefused) as excinfo:
        spike_open(
            hub, run_id=top_run, step="", question_file=None, name="probe-top",
            ref="HEAD", asker_type="", config=config, marker=marker,
        )
    assert excinfo.value.code == "repo_needed"

    # the quick spike under the same hub-level run: no repo_needed (any
    # later refusal is the asker's business, never the member's)
    try:
        spike_open(
            hub, run_id=top_run, step="", question_file={"question": "why?"},
            name="", ref="HEAD", asker_type="", config=config, marker=marker,
        )
    except SpikeRefused as exc:
        assert exc.code != "repo_needed", exc


def _begin_run(hub, workflow: str, subject: str, *, repository: str) -> str:
    from vsdd.state.locks import run_begin

    begun = run_begin(
        hub, scope=f"{repository or 'hub'}:spike", workflow=workflow,
        subject=subject, session="hub-spike", cycle="_standing",
        repository=repository,
    )
    return begun["run"]["id"]


def _branch_at(root) -> str:
    import subprocess

    done = subprocess.run(
        ["git", "branch", "--list", "spike/*"], cwd=root,
        capture_output=True, text=True, check=True,
    )
    return done.stdout


def test_stage_refused_outside_multi(tmp_path):
    """WR-hub-state-21: `--stage` is refused for a frame whose options lack
    it, never ignored."""
    hub = make_hub(tmp_path)
    from tests.unit.story_ready import write_caller
    from tests.unit.hub_project import vsdd as _vsdd

    key = write_caller(hub, session_id="hub-stage")
    code, out, _err = _vsdd(hub, "survey", "wave", "--repo", "api",
                            "--stage", "collect", "--json", key=key,
                            tmp=tmp_path)
    assert code == 2
    text = _json(out).get("error", "")
    assert "--stage is not an option of survey wave" in text, out


def test_k_cycle(tmp_path):
    """Row 12: `cycle close` at a hub runs as in a single project (3.9)."""
    hub = make_hub(tmp_path)
    from tests.unit.story_ready import run_vsdd

    code, out, _err = run_vsdd(hub, "cycle", "close", "--json",
                               environ={"HOME": str(tmp_path)})
    data = _json(out)
    # no open cycle: the refusal is the base's own, not a hub refusal
    assert "hub" not in data.get("error", "").lower() or "each member" not in data.get("error", "")


def test_k_make_removes_its_own_base():
    """widen-hub-state-r2-C1-1: ``make()`` called without a path makes the
    base for itself and ``World.__exit__`` removes it — after the ``with``
    block the base folder is gone, not left under /tmp."""
    from pathlib import Path

    from tests.unit.hub_project import make

    with make() as world:
        base = Path(world.root).parent
        assert (base / "hub").exists()
        assert (base / "single").exists()
    assert not base.exists()


def _json(out: str) -> dict:
    import json

    return json.loads(out)
