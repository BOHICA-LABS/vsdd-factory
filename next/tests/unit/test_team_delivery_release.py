"""The host's release page (REL-5; plan widen/wave-6/team-delivery.md 3.6,
section 7 ``rl``): the page part over the real ``vsdd release`` in `pr` mode,
against the gh double; the blind page; the protected shared branches.

The world is ``release_cmd_project.make(tmp_path, mode="pr", remote=True)``;
the gh double of the delivery-pr fixtures answers `release create` and
`release view`."""

from __future__ import annotations

import json
import os
from pathlib import Path


from . import release_cmd_project as rcp
from .delivery_pr_fixtures import DOUBLE_DIR


def _seed_double(tmp_path, monkeypatch, ns) -> Path:
    """The gh double of the delivery-pr fixtures, over the release's bare
    repository, on this process's PATH (REL-5's page is made through it)."""
    from tests.doubles.gh import control

    state_dir = tmp_path / "gh-double"
    control.seed(state_dir, tmp_path / "remote.git")
    monkeypatch.setenv("PATH", f"{DOUBLE_DIR}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setenv("GH_DOUBLE_STATE", str(state_dir))
    return state_dir


def _double_calls(state_dir: Path) -> list:
    import json as _json

    lines = (state_dir / "log.jsonl").read_text(encoding="utf-8").splitlines()
    return [_json.loads(one)["argv"] for one in lines if one.strip()]


def test_page(tmp_path, monkeypatch):
    """Row 12 (rl::page): a default ``pr`` release creates the host's release
    page at the tag it pushed; the closure records the url the page answered,
    and a second call finds the page (5.2)."""
    ns = rcp.make(tmp_path, mode="pr", remote=True)
    state_dir = _seed_double(tmp_path, monkeypatch, ns)
    answer = rcp.work(ns.root, ns.cycle, ns.run)
    assert answer["ok"] and answer["state"] == "published", answer.get("error")
    closure = rcp.closure(ns.root)
    page = str((closure.get("release") or {}).get("page", "") or "")
    assert page.startswith("https://github.com/acme/tally/releases/tag/"), page
    assert answer["version"] in page, page
    # The kill point (5.2): a second call finds the page and creates it
    # twice no more.
    answer = rcp.work(ns.root, ns.cycle, ns.run)
    assert answer["ok"] and answer["state"] == "published", answer.get("error")
    creates = [one for one in _double_calls(state_dir)
               if one[:2] == ["release", "create"]]
    assert len(creates) == 1, creates


def test_blind(tmp_path, monkeypatch):
    """5.1 (rl::blind): a view with no url, or of another tagName, is the
    part's error, with the remedy in it; the closure records no page."""
    ns = rcp.make(tmp_path, mode="pr", remote=True)
    state_dir = _seed_double(tmp_path, monkeypatch, ns)
    from tests.doubles.gh import gh_double

    gh_double.update_state(state_dir, lambda s: {**s, "view": {"url": ""}})
    answer = rcp.work(ns.root, ns.cycle, ns.run)
    assert not answer["ok"]
    assert "release again" in answer["error"]
    closure = rcp.closure(ns.root)
    assert not (closure.get("release") or {}).get("page")

    # Another tagName is the same blindness (5.4).
    ns2 = rcp.make(tmp_path / "second", mode="pr", remote=True)
    state_dir2 = _seed_double(tmp_path / "second", monkeypatch, ns2)
    gh_double.update_state(state_dir2, lambda s: {**s, "view": {"tag_name": "v9.9.9"}})
    answer = rcp.work(ns2.root, ns2.cycle, ns2.run)
    assert not answer["ok"]
    assert "release again" in answer["error"]


def test_protected_branches_are_landed_by_pull_requests(tmp_path, monkeypatch):
    """Row 12 (39, D33-27 part 5, rl::protected): a bare repository whose
    ``update`` hook declines every direct push to a shared branch —
    ``develop`` and ``main`` alike. The hook sees every push the release
    makes, none of them is a shared branch, and each shared branch the
    release lands went through the host's ``pr merge``; the page is made."""
    ns = rcp.make(tmp_path, mode="pr", remote=True)
    state_dir = _seed_double(tmp_path, monkeypatch, ns)
    from ._team_sync import hook

    log = tmp_path / "hook.log"
    monkeypatch.setenv("TD_HOOK_LOG", str(log))
    # The ``update`` hook: one ref per call, the ref name in $1 (a
    # pre-receive that reads $1 is never run: git gives it no arguments).
    hook(tmp_path / "remote.git", "update",
         'printf "%s\\n" "$1" >> "$TD_HOOK_LOG"\n'
         'case "$1" in\n'
         '  refs/heads/develop | refs/heads/main)\n'
         '    echo "declined: $1 is a shared branch" >&2; exit 1 ;;\n'
         'esac')
    answer = rcp.work(ns.root, ns.cycle, ns.run)
    assert answer["ok"] and answer["state"] == "published", answer.get("error")
    closure = rcp.closure(ns.root)
    page = str((closure.get("release") or {}).get("page", "") or "")
    assert page.startswith("https://github.com/acme/tally/releases/tag/"), page

    # The hook ran (the tool's own release branch rode past it) and no
    # shared branch was pushed directly.
    pushes = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    assert pushes, "the update hook never ran: no push was measured"
    shared = [one for one in pushes
              if not one.startswith("refs/heads/release-")
              and not one.startswith("refs/tags/")]
    assert not shared, f"a shared branch was pushed directly: {shared}"

    # Each pull request the release opened was merged: a shared branch only
    # ever moved through the host's merge.
    creates = [one for one in _double_calls(state_dir)
               if one[:2] == ["pr", "create"]]
    merges = [one for one in _double_calls(state_dir)
              if one[:2] == ["pr", "merge"]]
    assert creates, "no pull request was opened"
    assert len(merges) == len(creates), (creates, merges)


def test_page_survives_a_kill_between_page_and_closure(tmp_path, monkeypatch):
    """5.2 (WR-team-delivery-18): the page is made and the closure write is
    killed. The second call's create answers ``already exists`` at the host
    and the view still gives the url, so the release finds the page; the
    notes file lives under the job folder, never in the system's temporary
    folder."""
    ns = rcp.make(tmp_path, mode="pr", remote=True)
    state_dir = _seed_double(tmp_path, monkeypatch, ns)
    answer = rcp.work(ns.root, ns.cycle, ns.run)
    assert answer["ok"] and answer["state"] == "published", answer.get("error")
    closure = rcp.closure(ns.root)
    url = str((closure.get("release") or {}).get("page", "") or "")
    assert url.startswith("https://github.com/acme/tally/releases/tag/"), url
    # The notes live under the job's own folder beside its other artifacts,
    # not in the system's temporary folder (no NamedTemporaryFile left):
    # the create's --notes-file names a path under the job's folder. The
    # run's own files under .factory/local/tmp are removed when the call
    # ends (WR-release-14), so the create's recorded argv is the witness.
    creates_argv = [one for one in _double_calls(state_dir)
                    if one[:2] == ["release", "create"]]
    assert creates_argv, creates_argv
    notes_paths = [a for a in creates_argv[0]
                   if "release-notes" in str(a)]
    assert notes_paths, creates_argv[0]
    notes_path = str(notes_paths[0])
    assert ".factory" in notes_path and "local" in notes_path \
        and "tmp" in notes_path, notes_path

    # The kill, replayed: the closure forgets the page, the host keeps it.
    from vsdd.state.cycles import closure_update

    def _forget(record: dict) -> None:
        record.setdefault("release", {}).pop("page", None)

    closure_update(ns.root, ns.cycle, "release", "", _forget)
    answer = rcp.work(ns.root, ns.cycle, ns.run)
    assert answer["ok"] and answer["state"] == "published", answer.get("error")
    again = str((rcp.closure(ns.root).get("release") or {}).get("page", "") or "")
    assert again == url, again
    # Two creates ran, the second against an existing release: the page was
    # found through the view, not made again.
    creates = [one for one in _double_calls(state_dir)
               if one[:2] == ["release", "create"]]
    assert len(creates) == 2, creates

    # A create whose answer carries into the error: the second create dies
    # with `already exists` and the view is blind — the HostError names both.
    from tests.doubles.gh import gh_double as _gd

    closure_update(ns.root, ns.cycle, "release", "", _forget)
    _gd.update_state(state_dir, lambda st: {**st, "view": {"tag_name": "v9.9.9"}})
    answer = rcp.work(ns.root, ns.cycle, ns.run)
    assert not answer["ok"], answer
    assert "the create said:" in answer["error"], answer
    assert "already exists" in answer["error"], answer


def test_hub_member_page_is_not_built(tmp_path, monkeypatch):
    """The join's ruling on REL-5 at a hub: the release's part ``page``
    publishes nothing for a member. The members deliver ``local`` here, so
    the page part of a member that does not run in pr mode stands down
    before it asks the host for anything, and the release closure records
    no page for any member -- with ``release.github_release`` true as with
    false. A hub member in ``pr`` mode with the knob true is refused by
    the hub's release before any part runs; that refusal is the hub's own
    work and stands."""
    from tests.unit.hub_run_project import _release_run, release_hub, vsdd

    hub, cycle = release_hub(tmp_path)
    # The knob is turned back on at the hub: a member whose view does not
    # run in pr mode skips the page part at its own head, whatever the
    # knob says.
    config = hub / ".factory" / "factory.toml"
    config.write_text(
        config.read_text(encoding="utf-8").replace(
            "github_release = false", "github_release = true"),
        encoding="utf-8")
    run_id = _release_run(hub, cycle)
    code, out, err = vsdd(hub, "release", "--run", run_id, "--wait", "120",
                          "--json", tmp=tmp_path, key="release")
    answer = json.loads(out) if out.strip() else {}
    assert code == 0 and answer.get("ok") and answer.get("state") == "published", \
        (code, err, answer)
    from vsdd.state.cycles import closure_read

    closure = closure_read(hub, cycle, "release") or {}
    release = closure.get("release") or {}
    repos = release.get("repos") or {}
    assert set(repos) == {"api", "web"}, release
    for name in ("api", "web"):
        page = str((repos[name] or {}).get("page", "") or "")
        assert page == "", (name, repos[name])
