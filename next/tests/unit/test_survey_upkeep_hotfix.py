"""The hotfix opening (plan widen/wave-3/survey-upkeep.md 3.1, D3, D41
answer 3; the 1.4 rows 9, the hf tests of section 7)."""

from __future__ import annotations

import json

import pytest

from . import survey_upkeep_project as sup

from vsdd.state.cycles import cycle_read
from vsdd.state.gitrun import git
from vsdd.state.worktrees import branch_exists, hotfix_branch


def _survey_critical(root, key):
    return sup.vsdd(
        root, "survey", "feature", "--severity", "critical",
        "--request-uri", sup.spp.encode("the sign endpoint leaks memory"),
        "--json", key=key,
    )


def test_versions():
    """D3 by hand: the last dot-separated part, all digits, raised by one."""
    from vsdd.state.surveys.feature import hotfix_version

    assert hotfix_version("1.2.0") == "1.2.1"
    assert hotfix_version("1.2.9") == "1.2.10"
    assert hotfix_version("1.2") == "1.3"
    assert hotfix_version("v1.2.0") == "1.2.1"  # the stored tag spelling reads
    with pytest.raises(ValueError):
        hotfix_version("1.2.0-rc1")
    with pytest.raises(ValueError):
        hotfix_version("")


def test_open(tmp_path):
    """Row 9: the critical request beside the open cycle opens the hotfix
    cycle at the tag and the branch ``hotfix/<v>`` at the tag's commit —
    which is not the integration head: a commit is made after the release
    (WR-survey-upkeep-10)."""
    root = sup.make(tmp_path)
    (root / "POST-RELEASE.md").write_text("after the release\n",
                                          encoding="utf-8")
    git(root, "add", "POST-RELEASE.md")
    git(root, "commit", "-q", "-m", "after the release")
    key = sup.spp.caller_key(root)
    code, out, err = _survey_critical(root, key)
    assert code == 0, out or err
    data = json.loads(out)
    cycle_id = str(data["cycle"])
    assert cycle_id == "hotfix-1.2.1", data
    record = cycle_read(root, cycle_id)
    assert record["kind"] == "hotfix"
    assert record["baseline"] == "v1.2.0"
    assert hotfix_branch(cycle_id) == "hotfix/1.2.1"
    assert branch_exists(root, "hotfix/1.2.1")
    tag_commit = git(root, "rev-parse", "refs/tags/v1.2.0^{commit}").strip()
    branch_head = git(root, "rev-parse", "refs/heads/hotfix/1.2.1").strip()
    assert branch_head == tag_commit
    assert branch_head != sup.sb.head_of(root)  # not the integration head
    # the request is the cycle's, active
    assert str(record.get("request", "")).startswith("CR-")


def test_no_release_when_version_spells_no_number(tmp_path):
    """5.1: a released version that does not end in digits — M9, nothing
    opened (WR-survey-upkeep-11)."""
    root = sup.sb.make(tmp_path)
    sup.released(root, version="1.2.0-rc1", tag="v1.2.0-rc1")
    key = sup.spp.caller_key(root)
    code, out, err = _survey_critical(root, key)
    data = json.loads(out)
    assert code == 1, data
    assert "no released version to cut a hotfix from" in data["error"]
    from vsdd.state.cycles import cycles_open
    from vsdd.state.requests import requests_queued

    assert len(requests_queued(root)) == 1
    assert not [c for c in cycles_open(root) if c.get("kind") == "hotfix"]


def test_open_beside_a_live_product_run(tmp_path):
    """WR-survey-upkeep-2 (3.1, SB 3.1): the opening's run and lock are in
    the hotfix's scope — a live product run holding the project's scope
    does not refuse the critical survey, and the lock the opening takes
    names the hotfix branch. A reserved ``hotfix-<v>`` id with no record
    of it yet opens beside the live product run too: its opening reads the
    hotfix branch's scope, never the project's scope the live run holds —
    an opening that reads the project's scope is refused (row
    su-hf-project-lock-scope)."""
    root = sup.make(tmp_path)
    import types

    from vsdd.state.locks import lock_entries, lock_scope, run_begin
    from vsdd.state.surveys import Stop
    from vsdd.state.surveys import steps as survey_steps

    begun = run_begin(root, scope=lock_scope(root), workflow="story",
                      subject="product-work", session="sess-product",
                      cycle="c-1")
    assert begun.get("ok"), begun
    # the base's own scope read, with no site row to build the scopes: the
    # reserved id has no cycle record yet, the run and the lock come first
    # (5.2's write order), so the hotfix-prefix arm decides
    opener = types.SimpleNamespace(
        root=root, cycle="hotfix-1.2.1", subject="hotfix-opening",
        site=None, scopes=(),
        marker={"session_id": "sess-hotfix-open"},
        amendment=False, request_id="",
        frame=types.SimpleNamespace(lock=True, workflow="feature"),
        run_id="", errors=[],
    )
    try:
        survey_steps.survey_begin(opener)
    except Stop as stop:
        pytest.fail("the opening read the project's scope: " + stop.error)
    opener_scopes = [str(entry.get("scope", "")) for entry in lock_entries(root)
                     if entry.get("run", "") == opener.run_id]
    assert opener_scopes, opener_scopes
    assert any("hotfix/1.2.1" in scope for scope in opener_scopes), opener_scopes
    assert not any("develop" in scope for scope in opener_scopes), opener_scopes
    survey_steps.release_quietly(opener)
    key = sup.spp.caller_key(root)
    code, out, err = _survey_critical(root, key)
    assert code == 0, out or err
    data = json.loads(out)
    assert str(data["cycle"]) == "hotfix-1.2.1", data
    scopes = [str(entry.get("scope", "")) for entry in lock_entries(root)]
    assert any("hotfix/1.2.1" in scope for scope in scopes), scopes
    assert any("hotfix/" not in scope for scope in scopes), scopes


def test_open_local_mode_no_remote_trace(tmp_path):
    """D41 answer 3, the opening's side: on a project whose remote is a bare
    repository, the opening pushes nothing and notes nothing about the
    remote — the remote has no ``hotfix/<v>`` after the opening, and
    ``config.notes`` carries no line that names one."""
    root = sup.make(tmp_path)
    from vsdd.state.gitrun import git

    git(root, "clone", "--bare", "--no-hardlinks", str(root), str(tmp_path / "up.git"))
    git(root, "remote", "add", "origin", str(tmp_path / "up.git"))
    git(root, "config", "branch.develop.remote", "origin")
    key = sup.spp.caller_key(root)
    code, out, err = _survey_critical(root, key)
    assert code == 0, out or err
    data = json.loads(out)
    assert str(data["cycle"]).startswith("hotfix-")
    heads = git(root, "ls-remote", "--heads", "origin").strip()
    assert "hotfix/" not in heads
    notes = "\n".join(
        str(note) for note in (data.get("config") or {}).get("notes") or []
    )
    assert "remote" not in notes.lower()


def test_no_release_queues_m9(tmp_path):
    """5.1: no released version — M9, nothing opened, the request queued."""
    root = sup.sb.make(tmp_path)  # no released cycle
    key = sup.spp.caller_key(root)
    code, out, err = _survey_critical(root, key)
    data = json.loads(out)
    assert code == 1, data
    assert "no released version to cut a hotfix from" in data["error"]
    assert "/vsdd-factory:feature" in data["error"]
    from vsdd.state.requests import requests_queued

    assert len(requests_queued(root)) == 1
    from vsdd.state.cycles import cycles_open

    assert not [c for c in cycles_open(root) if c.get("kind") == "hotfix"]


def test_remedy_of_m9_opens_when_a_release_stands(tmp_path):
    """M9's remedy run as printed: the survey again with the queued request
    and a release on disk opens the hotfix cycle."""
    root = sup.sb.make(tmp_path)
    key = sup.spp.caller_key(root)
    code, out, _err = _survey_critical(root, key)
    assert code == 1
    data = json.loads(out)
    ident = str(data["config"]["frame"]["queued"])
    sup.released(root)  # the person releases; the remedy runs again
    code, out, err = sup.vsdd(
        root, "survey", "feature", "--severity", "critical",
        "--subject", ident, "--json", key=key,
    )
    assert code == 0, out or err
    data = json.loads(out)
    assert str(data["cycle"]) == "hotfix-1.2.1"
    from vsdd.state.requests import requests_list

    active = [row for row in requests_list(root, status="active")]
    assert len(active) == 1 and active[0]["id"] == ident


def test_non_critical_beside_open_cycle_queues(tmp_path):
    """Without the critical severity the request queues, as at the base."""
    root = sup.make(tmp_path)
    key = sup.spp.caller_key(root)
    code, out, _err = sup.vsdd(
        root, "survey", "feature",
        "--request-uri", sup.spp.encode("a calm enhancement"), "--json", key=key,
    )
    data = json.loads(out)
    assert code == 1
    assert data["error"].startswith("queued:")
    assert not str(data["cycle"]).startswith("hotfix-")


def test_open_falls_back_to_the_tag_format(tmp_path):
    """Row 9 with the release closure's ``tag`` absent (C1-2): the tag is
    ``release.tag_format`` with the version set in — ``rel-1.2.0`` — and
    the branch stands at that tag's commit."""
    root = sup.make(tmp_path)
    from vsdd.state.cycles import closure_update

    closure_update(root, sup.RELEASE_CYCLE, "release", "",
                   lambda record: record.pop("tag", None))
    from tests.unit._repo import set_keys

    set_keys(root, "release", tag_format="rel-{version}")
    sup.sb.tag_at_head(root, "rel-1.2.0")
    key = sup.spp.caller_key(root)
    code, out, err = _survey_critical(root, key)
    assert code == 0, out or err
    data = json.loads(out)
    cycle_id = str(data["cycle"])
    assert cycle_id == "hotfix-1.2.1", data
    record = cycle_read(root, cycle_id)
    assert record["kind"] == "hotfix"
    assert record["baseline"] == "rel-1.2.0", record
    tag_commit = git(root, "rev-parse", "refs/tags/rel-1.2.0^{commit}").strip()
    branch_head = git(root, "rev-parse", "refs/heads/hotfix/1.2.1").strip()
    assert branch_head == tag_commit
