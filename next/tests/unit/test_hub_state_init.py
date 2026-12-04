"""``vsdd init --hub`` (plan widen/wave-4/hub-state.md 3.3; the ``i`` rows
of section 7): the fresh write, the paste block on a ready project, the
refusals and their remedies, and the exclude lines."""

from __future__ import annotations


from tests.unit.hub_project import make_hub, vsdd
from tests.unit._repo import set_keys
from tests.unit.story_ready import run_vsdd as _run_vsdd


def test_i_init(tmp_path):
    hub = make_hub(tmp_path)
    text = (hub / ".factory" / "factory.toml").read_text(encoding="utf-8")
    assert 'layout = "hub"' in text
    assert 'name = "api"' in text and 'path = "repos/web é"' in text
    code, out, _err = vsdd(hub, "init", "--json")
    data = _data(out)
    assert code == 0
    assert data["hub"] == {}  # every reply carries hub; a plain init's is empty


def test_i_keys(tmp_path):
    """Row 2 of 1.4: on a ready project nothing is written; the block is
    the text to paste (D1), and the second hub run converges."""
    hub = make_hub(tmp_path)
    before = (hub / ".factory" / "factory.toml").read_text(encoding="utf-8")
    code, out, _err = vsdd(
        hub, "init", "--hub", "--member", "api=repos/api", "--member",
        "web=repos/web é", "--json",
    )
    data = _data(out)
    assert code == 0
    assert data["hub"]["written"] is False
    assert 'layout = "hub"' in data["hub"]["block"]
    assert 'name = "api"' in data["hub"]["block"]
    after = (hub / ".factory" / "factory.toml").read_text(encoding="utf-8")
    assert after == before  # nothing written


def test_i_exclude(tmp_path):
    """The exclude lines: the members' paths are in .git/info/exclude."""
    hub = make_hub(tmp_path)
    exclude = (hub / ".git" / "info" / "exclude").read_text(encoding="utf-8")
    assert "repos/api" in exclude
    assert "repos/web" in exclude


def test_i_refused(tmp_path):
    """Row 15 and 3.3's refusal table: each refusal is exit 2 with its text,
    and nothing is written (no state branch, no .factory)."""
    import subprocess

    hub = tmp_path / "hub"
    hub.mkdir()
    subprocess.run(["git", "init", "-b", "main", str(hub)], check=True,
                   capture_output=True)
    from tests.unit.hub_project import clone_member

    clone_member(tmp_path, hub, "api", "repos/api")

    def nothing_written() -> None:
        # a refused init writes nothing: no .factory, no state branch
        assert not (hub / ".factory").exists()
        done = subprocess.run(
            ["git", "-C", str(hub), "for-each-ref", "refs/heads/"],
            capture_output=True, text=True, check=True,
        )
        assert "factory-artifacts" not in done.stdout, done.stdout

    # --member without --hub
    code, out, err = vsdd(hub, "init", "--member", "api=repos/api", "--json")
    assert code == 2
    assert "--member needs --hub" in _error(out, err)
    nothing_written()

    # a name outside the grammar (M5), given twice
    code, out, err = vsdd(
        hub, "init", "--hub", "--member", "A b=repos/api", "--json")
    assert code == 2
    assert "is not a member name" in _error(out, err)
    code, out, err = vsdd(
        hub, "init", "--hub", "--member", "api=repos/api",
        "--member", "api=repos/api", "--json",
    )
    assert code == 2
    assert "twice" in _error(out, err)

    # a path outside the root (M5's bad_path text, with its remedy)
    code, out, err = vsdd(
        hub, "init", "--hub", "--member", "api=../elsewhere", "--json")
    assert code == 2
    assert "not a relative path inside the project" in _error(out, err)
    assert "then run init again" in _error(out, err)
    nothing_written()

    # an absolute path, and a symlink that leaves the root (WR-hub-state-7)
    outside = tmp_path / "outside-repo"
    subprocess.run(["git", "init", "-q", "-b", "main", str(outside)],
                   check=True, capture_output=True)
    code, out, err = vsdd(
        hub, "init", "--hub", "--member", f"api={outside}", "--json")
    assert code == 2
    assert "not a relative path" in _error(out, err)
    link = hub / "out-link"
    link.symlink_to(outside)
    code, out, err = vsdd(
        hub, "init", "--hub", "--member", "api=out-link", "--json")
    assert code == 2
    assert "escapes the project" in _error(out, err) or "not a relative path" in _error(out, err)
    nothing_written()

    # a directory with no .git
    (hub / "plain").mkdir()
    code, out, err = vsdd(hub, "init", "--hub", "--member", "api=plain", "--json")
    assert code == 2
    assert "not a member repository" in _error(out, err)

    # no remote (M7), with the remedy it names
    naked = hub / "repos/naked"
    naked.mkdir(parents=True)
    import subprocess

    subprocess.run(["git", "init", "-b", "main", str(naked)], check=True,
                   capture_output=True)
    code, out, err = vsdd(
        hub, "init", "--hub", "--member", "nkd=repos/naked", "--json")
    assert code == 2
    text = _error(out, err)
    assert "has no remote" in text and "remote add origin" in text


def test_i_remedies(tmp_path):
    """Row 15: team use on in the clone is M10, its remedy typed."""
    hub = make_hub(tmp_path)
    set_keys(hub, "team", enabled=True)
    code, out, err = vsdd(
        hub, "init", "--hub", "--member", "api=repos/api", "--json")
    assert code == 2
    text = _error(out, err)
    assert "team use is on" in text
    assert "vsdd config set team.enabled false" in text
    # the remedy runs as typed: team off, init succeeds
    set_keys(hub, "team", enabled=False)
    code, out, err = vsdd(
        hub, "init", "--hub", "--member", "api=repos/api", "--json")
    assert code == 0, (out, err)


def test_i_init_single_hub_field(tmp_path):
    """The plain init's reply carries ``hub`` as the empty object."""
    from tests.unit._repo import make_project

    root = make_project(tmp_path)
    code, out, _err = _run_vsdd(root, "init", "--json",
                                environ={"HOME": str(root)})
    assert code == 0
    assert _data(out)["hub"] == {}


def _data(out: str) -> dict:
    import json

    return json.loads(out)


def _error(out: str, err: str) -> str:
    import json

    try:
        return json.loads(out).get("error", "") or err
    except Exception:
        return out + err


def test_i_join_refuses_local_paths_on_the_state_branch(tmp_path):
    """fix-sync-local-arrive-C1-4: a clone made after a hand commit of
    ``local/`` paths on the state branch is refused at the join with
    T-LOCAL, the path named with the arrival's clause (``is tracked under
    .factory/local/, which never leaves the clone``, widen-hub-state-r2-C1-3),
    and nothing is mounted; after the remote is repaired with a commit that
    removes the path, init joins and the join's sync answers ``synced``.
    Break: the join's judge dropped."""
    import subprocess

    from tests.unit._fresh_repo import F, cli
    from tests.unit._team_repo import IDENTITY_EMAIL, IDENTITY_NAME, team
    from vsdd.state import clone as clone_store
    from vsdd.state.gitrun import git

    built = team(tmp_path, enabled=True)

    # the hand commit: local/ enters the state branch on the remote
    local = built.origin / ".factory" / "local"
    local.mkdir()
    (local / "clone.json").write_text('{"id": "another-clone"}',
                                      encoding="utf-8")
    (local / "x").write_text("x", encoding="utf-8")
    # by hand: the state branch's .gitignore reads `local/`, so a by-hand
    # commit forces the paths in spite of it
    git(built.origin / ".factory", "add", "-A", "-f")
    git(built.origin / ".factory", "commit", "-qm", "local paths, by hand")
    git(built.origin / ".factory", "push", "-q", "origin", F)

    # a fresh clone of the repaired-now-broken remote: the join refuses
    third = tmp_path / "third"
    subprocess.run(["git", "clone", "-q", "-o", "origin", built.url,
                    str(third)], check=True, capture_output=True)
    git(third, "config", "user.email", IDENTITY_EMAIL)
    git(third, "config", "user.name", IDENTITY_NAME)
    code, data, err = cli(third, "init", "--auto-allow", "off",
                          tty=False, caller="agent-test")
    assert code == 2, (data, err)
    text = str(data) + err
    assert "T-LOCAL" in text, text
    assert (
        "local/clone.json is tracked under .factory/local/, "
        "which never leaves the clone"
    ) in text, text
    assert not (third / ".factory").exists(), "nothing is mounted"

    # the remote repaired: a commit on it removes the path, the join takes
    # it, and the join's sync answers synced
    git(built.origin / ".factory", "rm", "-rq", "local")
    git(built.origin / ".factory", "commit", "-qm", "the remote repaired")
    git(built.origin / ".factory", "push", "-q", "origin", F)
    git(third, "fetch", "-q", "origin")
    code, data, err = cli(third, "init", "--auto-allow", "off",
                          tty=False, caller="agent-test")
    assert code == 0, (data, err)
    record = clone_store.clone_read(third)
    assert record is not None and record["how"] == "joined", record
    code, data, err = cli(third, "sync", "--json", tty=False,
                          caller="agent-test")
    assert code == 0, (data, err)
    assert data.get("state") == "synced", data
