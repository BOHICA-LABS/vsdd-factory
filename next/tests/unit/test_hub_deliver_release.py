"""``vsdd release`` at a hub (plan widen/wave-5 hub-deliver.md 3.2;
RESOLUTIONS-hub.md P2 to P4, P11): one job, the members with a delivered
story in dependency order, the top level last, the approval bound to the
one hub head, the refusals.

Ordinary use runs through ``bin/vsdd`` on ``U/hub_run_project.py``; a job
is awaited with ``--wait 120``."""

from __future__ import annotations

import json

import pytest

from tests.unit.hub_run_project import _release_run, release_hub, vsdd


def _release(hub, run_id, tmp):
    return vsdd(hub, "release", "--run", run_id, "--wait", "120", "--json",
                tmp=tmp, key="release")


def _prepared(tmp_path, *, broken: str = "", members=None, extra_stories=()):
    """The hub of ``release_hub``, with a run of its cycle opened beside it
    by the caller (the pair of RESOLUTIONS-hub.md P11, WR-hub-deliver-9)."""
    hub, cycle = release_hub(tmp_path, broken=broken, members=members,
                             extra_stories=extra_stories)
    return hub, cycle, _release_run(hub, cycle)


def _closure(hub, cycle):
    from vsdd.state.cycles import closure_read

    return closure_read(hub, cycle, "release") or {}


def test_hub_releases_the_members_in_order(tmp_path):
    """Row 2 (r::hub): one job; each member its own change log; the top
    level written once, after the last member; the five keys of row 11."""
    hub, cycle, run_id = _prepared(tmp_path)
    del cycle
    from vsdd.state.hub import hub_heads

    pre = hub_heads(hub)
    code, out, err = _release(hub, run_id, tmp_path)
    assert code == 0, (out, err)
    answer = json.loads(out)
    assert set(answer) >= {"ok", "error", "state", "version", "tag"}
    assert answer["ok"] is True, answer
    assert answer["state"] == "published", answer
    # the words: each member's, `<name>-<value>` joined by one space (P3)
    assert "api-" in answer["version"] and "web-" in answer["version"]
    assert answer["version"].count(" ") == 1
    # the order a dependency gives (ORCH-1577): web's delivered story names
    # api's in its ``depends_on``, so api's word stands first
    assert answer["version"].split("-", 1)[0] == "api", answer
    assert answer["tag"].split("-", 1)[0] == "api", answer
    closure = _closure(hub, "c-1")
    release = closure.get("release") or {}
    # each member's keys under release.repos.<name>, done written by its
    # last part; the top level after the last member (P3)
    repos = release.get("repos") or {}
    assert set(repos) == {"api", "web"}
    for name in ("api", "web"):
        done = repos[name].get("done") or {}
        assert done.get("version") and done.get("tag"), (name, repos)
    assert release.get("version") == answer["version"]
    assert release.get("tag") == answer["tag"]
    heads = release.get("heads") or {}
    assert set(heads) == {"api", "web"}, release
    assert heads == pre  # the heads of the approval's one read (P2)
    # again: the members done are passed by measurement, the answer published
    code, out, err = _release(hub, run_id, tmp_path)
    assert code == 0, (out, err)
    again = json.loads(out)
    assert again["ok"] is True and again["state"] == "published", again


def test_the_members_are_released_in_the_order_their_stories_depend_on(tmp_path):
    """ORCH-1577, through a real hub release: the members' order follows the
    ``depends_on`` of their delivered stories, not the order of the story
    closures. api's delivered story is closed first and is made to depend on
    web's (web's own dependency on api's, the fixture's, is lifted, so the
    order the release gives is that dependency's alone): web is released
    first — the answer's ``version`` and ``tag`` words and the members'
    ``done`` under ``release.repos`` give the second member first. The
    released members are the base's: only their order moved."""
    hub, cycle, run_id = _prepared(tmp_path)
    from vsdd.gates import release as RL
    from vsdd.state.artifacts import path_for

    for story, member, added in (("S-1.01", "api", "depends_on: [S-2.01]"),
                                 ("S-2.01", "web", "")):
        hit = path_for(story)
        assert hit is not None, story
        path = hub / hit[1]
        text = path.read_text(encoding="utf-8")
        if added:
            text = text.replace(f"repo: {member}", f"repo: {member}\n{added}", 1)
        else:
            text = text.replace("depends_on: [S-1.01]\n", "", 1)
        path.write_text(text, encoding="utf-8")
    assert RL.hub_members(hub, cycle) == ["web", "api"], RL.hub_members(hub, cycle)
    code, out, err = _release(hub, run_id, tmp_path)
    assert code == 0, (out, err)
    answer = json.loads(out)
    assert answer["ok"] is True and answer["state"] == "published", answer
    # the second member first: web's word, then api's
    words = answer["version"].split()
    assert [word.split("-", 1)[0] for word in words] == ["web", "api"], answer
    words = answer["tag"].split()
    assert [word.split("-", 1)[0] for word in words] == ["web", "api"], answer
    release = _closure(hub, cycle).get("release") or {}
    repos = release.get("repos") or {}
    # the set of the members released is the base's, both done: only the
    # order moved
    assert set(repos) == {"api", "web"}, release
    assert list(repos) == ["web", "api"], release
    for name in ("api", "web"):
        done = repos[name].get("done") or {}
        assert done.get("version") and done.get("tag"), (name, repos)


def test_a_hub_of_three_releases_the_ring_together_and_the_member_behind_it_last(tmp_path):
    """ORCH-1577's ruling, a real hub release of three members: api's second
    delivered story stands on api's own first (a story of the member itself
    is no waiting), api's first stands on docs's, and web and docs stand on
    each other — one ring of web and docs. The ring is released together, in
    the closures' order, and api, whose story waits on docs's, follows it:
    web, docs, api in the answer's ``version`` and ``tag`` words and in the
    ``done`` stamps under ``release.repos``, where the mark e3dcfacd and the
    base release api first."""
    hub, cycle, run_id = _prepared(
        tmp_path,
        members=((1, "api"), (2, "web"), (3, "docs")),
        extra_stories=(("S-1.02", "api", ["S-1.01"]),))
    from vsdd.state.artifacts import path_for

    # the world's ties: api's first story on docs's, web's on docs's, docs's
    # on web's (web's dependency on api's, the fixture's, is lifted)
    for story, member_name, added, lifted in (
            ("S-1.01", "api", "depends_on: [S-3.01]", ""),
            ("S-2.01", "web", "depends_on: [S-3.01]", "depends_on: [S-1.01]\n"),
            ("S-3.01", "docs", "depends_on: [S-2.01]", "")):
        hit = path_for(story)
        assert hit is not None, story
        path = hub / hit[1]
        text = path.read_text(encoding="utf-8")
        if lifted:
            text = text.replace(lifted, "", 1)
        if added:
            text = text.replace(f"repo: {member_name}",
                                f"repo: {member_name}\n{added}", 1)
        path.write_text(text, encoding="utf-8")
    from vsdd.gates import release as RL

    assert RL.hub_members(hub, cycle) == ["web", "docs", "api"], \
        RL.hub_members(hub, cycle)
    code, out, err = _release(hub, run_id, tmp_path)
    assert code == 0, (out, err)
    answer = json.loads(out)
    assert answer["ok"] is True and answer["state"] == "published", answer
    words = answer["version"].split()
    assert [word.split("-", 1)[0] for word in words] == ["web", "docs", "api"], \
        answer
    words = answer["tag"].split()
    assert [word.split("-", 1)[0] for word in words] == ["web", "docs", "api"], \
        answer
    release = _closure(hub, cycle).get("release") or {}
    repos = release.get("repos") or {}
    assert list(repos) == ["web", "docs", "api"], release
    for name in ("api", "web", "docs"):
        done = repos[name].get("done") or {}
        assert done.get("version") and done.get("tag"), (name, repos)


def test_a_failing_member_ends_the_call_top_level_absent(tmp_path):
    """Row 2 (r::partial): ``broken="web"`` — ``ok`` false, ``error`` names
    the member, the top level is absent; mended, the release publishes."""
    hub, cycle, run_id = _prepared(tmp_path, broken="web")
    code, out, err = _release(hub, run_id, tmp_path)
    assert code == 1, (out, err)
    answer = json.loads(out)
    assert answer["ok"] is False
    assert answer["error"].startswith("web:"), answer
    release = _closure(hub, "c-1").get("release") or {}
    assert not release.get("version"), release
    # mended: the member's publish works again, the release completes
    # (the entry's release table stands in the hub's configuration alone)
    place = hub / ".factory" / "factory.toml"
    place.write_text(place.read_text(encoding="utf-8").replace(
        "release = { publish = [\"false\"] }\n", ""))
    code, out, err = _release(hub, run_id, tmp_path)
    assert code == 0, (out, err)
    mended = json.loads(out)
    assert mended["ok"] is True and mended["state"] == "published", mended
    release = _closure(hub, "c-1").get("release") or {}
    assert release.get("version") == mended["version"]


def test_a_member_branch_moved_since_the_approval_is_refused(tmp_path):
    """Row 2 (r::approval, P2.3): a member's branch moved after the
    approval and no new approval — M-APPROVE's ``stale`` text, nothing
    written."""
    hub, cycle, run_id = _prepared(tmp_path)
    del cycle
    from tests.unit.hub_run_project import _git

    from vsdd.state.hub import site

    member = site(hub, "web")
    _git(member.git, "checkout", "-qB", member.branch)
    (member.git / "moved.txt").write_text("moved\n", encoding="utf-8")
    _git(member.git, "add", "moved.txt")
    _git(member.git, "commit", "-qm", "web: moved after the approval")
    code, out, err = _release(hub, run_id, tmp_path)
    assert code == 1, (out, err)
    answer = json.loads(out)
    assert answer["ok"] is False
    # the members' refusals are measured before the first part (P4): one
    # read, one hub head — web's move staled it, the first member's approval
    # is refused with M-APPROVE's text, nothing written
    assert "stale" in answer["error"], answer
    release = _closure(hub, "c-1").get("release") or {}
    assert not (release.get("repos") or {}).get("web", {}).get("approved")


def test_repo_is_refused_at_a_hub(tmp_path):
    """Row 2 (r::refused): ``release --repo`` is no option of the command
    (the limit of commands/release.md): a usage error, exit 2."""
    hub, cycle, run_id = _prepared(tmp_path)
    del cycle
    code, out, err = vsdd(hub, "release", "--run", run_id, "--repo", "api",
                          "--json", tmp=tmp_path, key="release-repo")
    assert code == 2, (out, err)


def test_a_hotfix_cycle_at_a_hub_is_refused(tmp_path):
    """The limit (1.3, RH P4): a hotfix cycle at a hub answers exit 1 with
    the line spelled in commands/release.md."""
    hub, cycle = release_hub(tmp_path)
    del cycle
    from tests.unit.hub_run_project import SESSION
    from vsdd.state.cycles import cycle_open
    from vsdd.state.requests import request_new
    from vsdd.state.runs import run_open as store_run_open

    queued = request_new(hub, title="the hotfix request", body="A change request\n")
    cycle_open(hub, kind="hotfix", title="the hub hotfix",
               request=queued.get("id", ""), id="hotfix-0.1.1")
    # the run record alone: a fresh release run of the hotfix cycle (the
    # opening of the cycle itself is HR-8's refusal, hub-run's)
    record = store_run_open(hub, workflow="release", cycle="hotfix-0.1.1",
                            session=SESSION, subject="")
    code, out, err = _release(hub, str(record["id"]), tmp_path)
    assert code == 1, (out, err)
    answer = json.loads(out)
    assert answer["ok"] is False
    assert "a hotfix cycle at a hub is not built in this release" in answer["error"]


def test_release_hub_answers_the_pair_and_opens_no_run(tmp_path):
    """WR-hub-deliver-9: ``release_hub`` answers ``(root, cycle)`` — the
    root of the hub and the cycle the approval was written for — and opens
    no run: the caller opens its own, as ``wf-release``'s cross test does."""
    from pathlib import Path

    hub, cycle = release_hub(tmp_path)
    assert isinstance(hub, Path) and (hub / "repos").is_dir()
    assert cycle == "c-1"
    # the caller opens the run of its own beside the fixture (P11)
    run_id = _release_run(hub, cycle)
    assert run_id
    code, out, err = _release(hub, run_id, tmp_path)
    assert code == 0, (out, err)


def test_a_pr_member_refuses_before_any_part(tmp_path):
    """WR-hub-deliver-11 (RH P4): a member whose view delivers by ``pr``
    with ``release.github_release`` true refuses before any part is
    written — no member is released with no page and no refusal."""
    hub, cycle, run_id = _prepared(tmp_path)
    del cycle
    from tests.unit.hub_run_project import _git
    from vsdd.state.hub import site

    member = site(hub, "web")
    _git(member.git, "checkout", "-qB", member.branch)
    text = (hub / ".factory" / "factory.toml").read_text(encoding="utf-8")
    # web's view delivers by pr and asks for the page the tool cannot make
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    in_web = False
    for row in lines:
        if row.startswith("[[repo]]"):
            in_web = False
        if row.strip() == 'name = "web"':
            in_web = True
        if in_web and row.strip().startswith("delivery ="):
            out.append('release = { github_release = true }\n')
            out.append('delivery = { mode = "pr", ci = "none" }\n')
            in_web = False
            continue
        out.append(row)
    (hub / ".factory" / "factory.toml").write_text("".join(out))
    code, out2, err = _release(hub, run_id, tmp_path)
    assert code == 1, (out2, err)
    answer = json.loads(out2)
    assert answer["ok"] is False, answer
    assert answer["error"].startswith("web:"), answer
    assert "release.github_release is true" in answer["error"], answer
    # nothing of the parts was written: no member's approved stands and
    # the top level is absent (the heads are the approval's own write, P2)
    release = _closure(hub, "c-1").get("release") or {}
    assert not (release.get("repos") or {}), release
    assert not release.get("version"), release


def test_the_approval_holds_p2_3s_cases(tmp_path):
    """r::approval, P2.3's cases by hand (WR-hub-deliver-7): carried after a
    kill (2); fresh after a new verify and approval (4); a stored ``revise``
    refused (5); a member not cloned refused (6)."""
    from tests.unit.hub_run_project import SESSION, _git
    from vsdd.gates import release as RL
    from vsdd.state.cycles import closure_read, closure_update
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.hub import head_of, hub_heads, site

    hub, cycle = release_hub(tmp_path)
    # case 1's fresh read: api's approval is measured first and writes
    # release.heads once, over both members (P2.2 c)
    approval = RL.approval(hub, cycle, repo="api")
    assert approval.ok, approval
    release_table = closure_read(hub, cycle, "release") or {}
    heads = dict((release_table.get("release") or {}).get("heads") or {})
    assert set(heads) == {"api", "web"}, release_table
    # case 2: api's parts are done (its approved stands), api's branch moved
    # with the record, web not begun: web goes on by carried
    def mark_api(record):
        repos = record.setdefault("release", {}).setdefault("repos", {})
        repos.setdefault("api", {})["approved"] = heads["api"]

    closure_update(hub, cycle, "release", "", mark_api)
    member = site(hub, "api")
    _git(member.git, "commit", "-q", "--allow-empty", "-m", "api: a kill landed")
    approval = RL.approval(hub, cycle, repo="web")
    assert approval.ok and approval.commit == heads["web"], approval
    # case 3 (the carried form): web's branch moved since the stored head,
    # no new approval — M-APPROVE's stale, nothing written
    _git(site(hub, "web").git, "commit", "-q", "--allow-empty", "-m",
         "web: moved under the release")
    approval = RL.approval(hub, cycle, repo="web")
    assert not approval.ok and "stale" in approval.error, approval
    assert dict((closure_read(hub, cycle, "release") or {}).get("release", {})
                .get("heads") or {}) == heads
    # case 4: a new verify and approval — the digest is the hub head now;
    # web's own branch moved with it: fresh answers the new head and
    # rewrites release.heads
    _git(site(hub, "web").git, "commit", "-q", "--allow-empty", "-m", "web: moved")
    digest_input = head_of(hub_heads(hub))
    decision_open(hub, cycle=cycle, kind="release", packet="release",
                  ref=f"refs/heads/{site(hub, 'api').branch}",
                  digest=digest_input, reason="the hub release, approved again")
    settle_decision(hub, "release", "approve", {}, "release the hub", SESSION)
    approval = RL.approval(hub, cycle, repo="web")
    assert approval.ok, approval
    new_heads = dict((closure_read(hub, cycle, "release")
                      or {}).get("release", {}).get("heads") or {})
    assert new_heads["web"] == approval.commit != heads["web"], (new_heads, approval)
    # case 6: web not cloned: stale, refused
    import shutil
    from pathlib import Path as _Path

    web_dir = _Path(site(hub, "web").git)
    away = tmp_path / "web-away"
    shutil.move(str(web_dir), str(away))
    approval = RL.approval(hub, cycle, repo="web")
    assert not approval.ok and "stale" in approval.error, approval
    shutil.move(str(away), str(web_dir))
    # case 5: the decision stored revise: refused, nothing written — a
    # new verify writes a new digest, whose decision is revised
    _git(site(hub, "web").git, "commit", "-q", "--allow-empty", "-m",
         "web: moved once more")
    digest_input = head_of(hub_heads(hub))
    decision_open(hub, cycle=cycle, kind="release", packet="release",
                  ref=f"refs/heads/{site(hub, 'api').branch}",
                  digest=digest_input, reason="the hub release, reopened")
    settle_decision(hub, "release", "hold", {}, "the hub release: hold",
                    SESSION)
    approval = RL.approval(hub, cycle, repo="web")
    assert not approval.ok and "revise" in approval.error, approval


def test_a_cycle_with_no_delivered_story_names_the_remedy(tmp_path):
    """WR-hub-deliver-21 (M11's remedy): ``no member has a delivered story
    in this cycle`` names the remedy, and the test runs its first act — a
    delivered story of the cycle, which the release then releases."""
    from vsdd.state.cycles import cycle_close, cycle_open

    hub, cycle = release_hub(tmp_path)
    # the product cycle closes with its release; the next opens with the
    # brief (D4's request rule)
    cycle_close(hub, cycle, version="1.0.0")
    cycle_open(hub, kind="product", title="the empty cycle",
               request="brief", id="c-2")
    from tests.unit.hub_run_project import SESSION, _release_run as _open

    run_id = str(_open(hub, "c-2"))
    del SESSION
    code, out, err = _release(hub, run_id, tmp_path)
    assert code == 1, (out, err)
    answer = json.loads(out)
    assert "no member has a delivered story in this cycle" in answer["error"], answer
    assert "deliver a story" in answer["error"], answer


def test_the_hub_limit_sums_each_members_view(tmp_path):
    """WR-hub-deliver-18: the limit is ``limits.gate_minutes`` plus, for
    each member whose view delivers by ``pr``, that view's
    ``ci_wait_minutes`` twice, of the run's cycle. The worked example of
    commands/release.md: web's view waits 10, api delivers local — 80
    minutes, not the hub's 30 twice (120)."""
    from vsdd.gates.cmd_release import _limit_of

    hub, cycle = release_hub(tmp_path)
    text = (hub / ".factory" / "factory.toml").read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    in_web = False
    for row in lines:
        if row.startswith("[[repo]]"):
            in_web = False
        if row.strip() == 'name = "web"':
            in_web = True
        if in_web and row.strip().startswith("delivery ="):
            out.append('delivery = { mode = "pr", ci_wait_minutes = 10 }\n')
            in_web = False
            continue
        out.append(row)
    (hub / ".factory" / "factory.toml").write_text("".join(out))
    from vsdd.config import load

    config = load(hub / ".factory" / "factory.toml")
    seconds = _limit_of(hub, config, cycle)
    assert seconds == (60 + 2 * 10) * 60, seconds


def test_a_kill_in_a_member_publishes_again(tmp_path, monkeypatch):
    """WR-hub-deliver-3: the release killed at a member's ``approved`` write
    runs again and publishes — both members' ``done`` and the top level.
    The member's published guard is the member's ``done``, written by its
    last part, not the object the part itself fills."""
    from tests.unit import delivery_fixtures as fx
    from tests.unit.hub_run_project import SESSION
    from vsdd.gates import release as RL

    hub, cycle = release_hub(tmp_path)
    run_id = _release_run(hub, cycle)

    def boom(name, _gap={"hit": False}):
        if name == "approved" and not _gap["hit"]:
            _gap["hit"] = True
            raise KeyboardInterrupt("killed at approved")

    RL._point.replace(boom)
    ctx = fx.job_context(hub, "", run_id, session=SESSION)
    ctx.args = {"run": run_id, "cycle": cycle, "session": SESSION}
    with pytest.raises(KeyboardInterrupt):
        RL.work(ctx)
    RL._point.replace(lambda name: None)
    again = fx.job_context(hub, "", run_id, session=SESSION)
    again.args = {"run": run_id, "cycle": cycle, "session": SESSION}
    answer = RL.work(again)
    assert answer["ok"] is True, answer
    assert answer["state"] == "published", answer
    release = _closure(hub, cycle).get("release") or {}
    repos = release.get("repos") or {}
    assert set(repos) == {"api", "web"}, release
    for name in ("api", "web"):
        done = repos[name].get("done") or {}
        assert done.get("version") and done.get("tag"), (name, repos)
    # the resumed member re-made its part's writes: the release commit stands
    assert repos["api"].get("commit"), repos
    assert release.get("version") == answer["version"]
    assert release.get("tag") == answer["tag"]


def test_a_member_without_a_delivered_story_is_not_released(tmp_path):
    """P4: the members released are those with a delivered story — web's
    story sits admitted, not delivered: web is not released, the top level
    carries api's word alone."""
    from tests.unit.hub_run_project import _git
    from vsdd.state.hub import site

    hub, cycle = release_hub(tmp_path)
    run_id = _release_run(hub, cycle)
    # web's delivered closure is withdrawn: its story stays admitted
    from vsdd.state.cycles import closure_update

    def unmerge(record):
        delivery = record.get("delivery") or {}
        delivery.pop("merged_sha", None)
        record["state"] = "open"

    closure_update(hub, cycle, "story", "S-2.01", unmerge)
    member = site(hub, "web")
    _git(member.git, "checkout", "-qB", member.branch)
    code, out, err = _release(hub, run_id, tmp_path)
    assert code == 0, (out, err)
    answer = json.loads(out)
    assert answer["ok"] is True, answer
    assert "web-" not in answer["version"], answer
    release = _closure(hub, "c-1").get("release") or {}
    assert set(release.get("repos") or {}) == {"api"}, release


def test_a_member_whose_only_story_was_descoped_is_not_released(tmp_path):
    """co-final-product-267-C2-2 (the red first of (Q3), a real release at a
    hub of two members): api's story delivered, web's only story of the
    cycle descoped the way the survey's descope leaves it — the closure
    closed with the mark and no delivery. The release releases api alone,
    as on the base: web gets no ``done``, no tag and no change log of its
    own, and api's change log names no delivered story of web's. Without
    the descoped guard of ``release._delivered`` the closed descope counts
    as delivered and web is released and tagged."""
    hub, cycle = release_hub(tmp_path)
    run_id = _release_run(hub, cycle)
    from vsdd.state.cycles import closure_update

    def descope(record):
        record.pop("delivery", None)
        record["state"] = "closed"
        record["closed"] = "2026-12-07T22:00:00Z"
        record["descoped"] = f"blocked.S-2.01@{cycle}"

    closure_update(hub, cycle, "story", "S-2.01", descope)
    from tests.unit.hub_run_project import _git
    from vsdd.gates import release as RL
    from vsdd.state.hub import site

    assert RL.hub_members(hub, cycle) == ["api"], RL.hub_members(hub, cycle)
    code, out, err = _release(hub, run_id, tmp_path)
    assert code == 0, (out, err)
    answer = json.loads(out)
    assert answer["ok"] is True and answer["state"] == "published", answer
    assert "web-" not in answer["version"], answer
    assert "web-" not in answer["tag"], answer
    release = _closure(hub, cycle).get("release") or {}
    assert set(release.get("repos") or {}) == {"api"}, release
    web = site(hub, "web")
    assert _git(web.git, "tag").stdout.strip() == "", _git(web.git, "tag").stdout
    assert not (web.git / "CHANGELOG.md").exists()
    # the member with a delivered story is released as on the base
    api_log = site(hub, "api").git / "CHANGELOG.md"
    assert api_log.exists(), api_log
    assert "- The delivered story (S-1.01)" in api_log.read_text(encoding="utf-8")
    assert "S-2.01" not in api_log.read_text(encoding="utf-8")


def test_a_member_descoped_with_a_whole_unmerged_delivery_is_not_released(tmp_path):
    """ORCH-1576, beside ``test_a_member_whose_only_story_was_descoped_``:
    web's only story is descoped the way the survey's descope leaves a story
    whose pull request stood open — the closure closed with the mark, its
    delivery holding every key a shipped writer leaves but ``merged_sha``
    (the fourteen of ``test_co_final_product_267_round``'s
    ``test_a_descoped_story_whose_pull_request_stood_open_``, each of the
    shipped states ``awaiting_merge`` and ``merged``, the mark as
    ``blocked.<story>@<cycle>`` and as ``merge.<story>@<cycle>``). A guard
    that reads any of those keys as a recorded merge releases, tags and
    gives a change log to a member that shipped nothing; the release answers
    api alone, as on the base."""
    from tests.unit.hub_run_project import _git
    from vsdd.delivery import checks, governed
    from vsdd.gates import release as RL
    from vsdd.state.cycles import closure_update
    from vsdd.state.hub import site

    link = "https://example.invalid/acme/tally/pull/13"
    states = (governed.AWAITING_MERGE, checks.MERGED)
    assert len(set(states)) == 2
    for state in states:
        for mark_kind in ("blocked", "merge"):
            world = tmp_path / f"{state}-{mark_kind}"
            hub, cycle = release_hub(world)
            run_id = _release_run(hub, cycle)
            # the whole shape the shipped writers leave in a delivery that
            # was not merged: fourteen keys, all truthy, no merged_sha
            whole = {"state": state, "pr": link, "head": "e" * 40,
                     "pushed": "e" * 40, "patch_id": "f" * 40,
                     "dependencies": ["pyproject.toml: requests==2.32.0"],
                     "detail": "the pull request waits for its checks",
                     "needs_person": "configured", "run": "run-1",
                     "at": "2026-12-08T01:00:00Z", "branch": "vsdd/c-1/S-2.01",
                     "base": "0abc123",
                     "rebased": {"from": "d" * 40, "to": "e" * 40, "built": True},
                     "hand_commits": [{"commit": "c" * 40, "author": "A Person"}]}
            assert len(whole) == 14 and all(whole.values())
            assert "merged_sha" not in whole
            mark = f"{mark_kind}.S-2.01@{cycle}"

            def descope(record, _keys=whole, _mark=mark):
                # the delivery record replaced, not updated: the fixture's
                # merge (its merged_sha) is gone — the record is exactly the
                # fourteen keys the shipped writers leave without a merge
                record["delivery"] = dict(_keys)
                record["state"] = "closed"
                record["closed"] = "2026-12-08T01:00:00Z"
                record["descoped"] = _mark

            closure_update(hub, cycle, "story", "S-2.01", descope)
            assert RL.hub_members(hub, cycle) == ["api"], (
                state, mark_kind, RL.hub_members(hub, cycle))
            code, out, err = _release(hub, run_id, tmp_path)
            assert code == 0, (state, mark_kind, out, err)
            answer = json.loads(out)
            assert answer["ok"] is True and answer["state"] == "published", (
                state, mark_kind, answer)
            assert "web-" not in answer["version"], (state, mark_kind, answer)
            assert "web-" not in answer["tag"], (state, mark_kind, answer)
            release = _closure(hub, cycle).get("release") or {}
            assert set(release.get("repos") or {}) == {"api"}, (
                state, mark_kind, release)
            web = site(hub, "web")
            assert _git(web.git, "tag").stdout.strip() == ""
            assert not (web.git / "CHANGELOG.md").exists()
            # the member with a delivered story is released as on the base
            api_log = site(hub, "api").git / "CHANGELOG.md"
            assert api_log.exists(), api_log
            assert "- The delivered story (S-1.01)" in api_log.read_text(
                encoding="utf-8")
            assert "S-2.01" not in api_log.read_text(encoding="utf-8")


def test_with_every_members_story_descoped_the_remedy_is_answered(tmp_path):
    """co-final-product-267-C2-2's second form: with every member's story of
    the cycle descoped, no member has a delivered story — the release
    answers the remedy with exit 1 and writes no tag and no change log
    anywhere."""
    hub, cycle = release_hub(tmp_path)
    run_id = _release_run(hub, cycle)
    from vsdd.state.cycles import closure_update

    for story in ("S-1.01", "S-2.01"):
        def descope(record, _story=story):
            record.pop("delivery", None)
            record["state"] = "closed"
            record["closed"] = "2026-12-07T22:00:00Z"
            record["descoped"] = f"blocked.{_story}@{cycle}"

        closure_update(hub, cycle, "story", story, descope)
    code, out, err = _release(hub, run_id, tmp_path)
    assert code == 1, (out, err)
    answer = json.loads(out)
    assert answer["ok"] is False, answer
    assert "no member has a delivered story in this cycle" in answer["error"], answer
    assert "deliver a story" in answer["error"], answer
    from tests.unit.hub_run_project import _git
    from vsdd.state.hub import site

    for name in ("api", "web"):
        member = site(hub, name)
        assert _git(member.git, "tag").stdout.strip() == ""
        assert not (member.git / "CHANGELOG.md").exists()
    release = _closure(hub, cycle).get("release") or {}
    assert not release.get("version"), release
    assert not (release.get("repos") or {}), release


def test_the_remedy_runs_the_second_release(tmp_path):
    """WR-hub-deliver-21: the remedy of the no-delivered-story answer is
    run as typed — a story of the cycle delivered at a member, and the
    release again publishes."""
    from tests.unit.hub_run_project import _release_run
    from vsdd.state.cycles import cycle_close, cycle_open
    from vsdd.state.hub import site

    hub, cycle = release_hub(tmp_path)
    cycle_close(hub, cycle, version="1.0.0")
    cycle_open(hub, kind="product", title="the empty cycle",
               request="brief", id="c-2")
    from tests.unit.hub_run_project import SESSION, _git as _hp_git
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.hub import head_of, hub_heads

    run_id = _release_run(hub, "c-2")
    code, out, err = _release(hub, run_id, tmp_path)
    assert code == 1, (out, err)
    answer = json.loads(out)
    assert "no member has a delivered story in this cycle" in answer["error"], answer
    assert "deliver a story" in answer["error"], answer
    # the remedy: a story of the cycle delivered at api (a delivered
    # closure whose work is the member's), approved at the head it moved to
    story = "S-6.01"
    _write_delivered(hub, story, "api", "c-2")
    _hp_git(site(hub, "api").git, "checkout", "-qB", site(hub, "api").branch)
    decision_open(hub, cycle="c-2", kind="release", packet="release",
                  ref=f"refs/heads/{site(hub, 'api').branch}",
                  digest=head_of(hub_heads(hub)), reason="the hub release of c-2")
    settle_decision(hub, "release", "approve", {}, "release the hub", SESSION)
    code, out, err = _release(hub, run_id, tmp_path)
    assert code == 0, (out, err)
    mended = json.loads(out)
    assert mended["ok"] is True and mended["state"] == "published", mended
    assert "api-" in mended["version"], mended


def _write_delivered(hub, story, name, cycle):
    """A story of ``cycle`` whose closure holds the delivered fact, its work
    committed on the member's target."""
    from tests.unit.hub_run_project import _git
    from vsdd.state.hub import site

    member = site(hub, name)
    _git(member.git, "checkout", "-qB", member.branch)
    _git(member.git, "config", "user.email", "deliv@example.test")
    _git(member.git, "config", "user.name", "Delivery")
    target = member.git / f"delivered-{story}.txt"
    target.write_text(f"the delivered work of {story}\n", encoding="utf-8")
    _git(member.git, "add", f"delivered-{story}.txt")
    _git(member.git, "commit", "-qm", f"{story}: the delivered work")
    head = _git(member.git, "rev-parse", "HEAD").stdout.strip()
    from vsdd.state.artifacts import path_for

    hit = path_for(story)
    assert hit is not None, story
    rel = hub / hit[1]
    rel.parent.mkdir(parents=True, exist_ok=True)
    rel.write_text("\n".join([
        "---",
        f"id: {story}",
        'title: "The delivered story"',
        "status: draft",
        f"cycle: {cycle}",
        "kind: feature",
        f"repo: {name}",
        "priority: P1",
        "criticality: medium",
        "contracts: []",
        f'source: "wb-{story}"',
        "---",
        "",
        "holds.",
    ]), encoding="utf-8")

    def mutate(record):
        delivery = record.setdefault("delivery", {})
        delivery.update({"state": "merged", "merged_sha": head, "head": head})
        record["state"] = "closed"

    from vsdd.state.cycles import closure_update

    closure_update(hub, cycle, "story", story, mutate)


def test_a_members_branch_gone_answers_joined_not_a_raise(tmp_path):
    """ORCH-606: with a member's integration branch gone the joined release
    gate answers the fault as the joined answer's own line — state joined,
    passed false, the member named, exit 1 through the command — never a
    raise the dispatcher prints as an internal error."""
    hub, cycle, run_id = _prepared(tmp_path)
    del cycle
    from tests.unit.hub_run_project import _git
    from vsdd.state.hub import site

    member = site(hub, "web")
    _git(member.git, "checkout", "-qb", "elsewhere")
    _git(member.git, "branch", "-D", member.branch)
    code, out, err = vsdd(hub, "gate", "release", "--run", run_id,
                          "--wait", "120", "--json",
                          tmp=tmp_path, key="gate-release-606")
    assert code == 1, (out, err)
    answer = json.loads(out)
    assert answer.get("state") == "joined", answer
    assert answer.get("passed") is False, answer
    assert answer.get("ok") is False, answer
    assert "web" in answer.get("error", ""), answer
    assert any("web" in line for line in answer.get("failures") or ()), answer
    assert answer.get("sha", "") == "", answer
    assert answer.get("evidence", "") == "", answer


def test_the_survey_refuses_a_hotfix_cycle_at_a_hub(tmp_path):
    """WB-hub-deliver-5 (HR-8): with a hotfix cycle open at a hub, the real
    survey's walk answers the refusal line and serves no wave, verify or
    release for the cycle."""
    hub, cycle = release_hub(tmp_path)
    del cycle
    from vsdd.state.cycles import cycle_open
    from vsdd.state.requests import request_new

    queued = request_new(hub, title="the hotfix request",
                         body="A change request\n")
    cycle_open(hub, kind="hotfix", title="the hub hotfix",
               request=queued.get("id", ""), id="hotfix-0.1.1")
    code, out, err = vsdd(hub, "status", "--json", tmp=tmp_path,
                          key="status-hotfix")
    assert code == 0, (out, err)
    answer = json.loads(out)
    nxt = answer.get("next") or {}
    assert nxt.get("kind") == "human", nxt
    assert "a hotfix cycle at a hub is not built in this release" in \
        str((nxt.get("args") or {}).get("reason", "")), nxt


def test_a_product_cycle_routed_hotfix_walks_at_a_hub(tmp_path):
    """widen-hub-deliver-r1-C1-2: the walk's hub refusal matches the kind
    alone, as the release command's does — a cycle of kind ``product`` whose
    route is the critical-fix ``hotfix`` route is no wedge at a hub."""
    hub, cycle = release_hub(tmp_path)
    del cycle
    from vsdd.state.cycles import cycle_read, cycle_write

    record = cycle_read(hub, "c-1")
    record["route"] = "hotfix"
    cycle_write(hub, record)
    code, out, err = vsdd(hub, "status", "--json", tmp=tmp_path,
                          key="status-route-hotfix")
    assert code == 0, (out, err)
    nxt = (json.loads(out).get("next") or {})
    reason = str((nxt.get("args") or {}).get("reason", ""))
    assert "a hotfix cycle at a hub is not built in this release" not in reason, nxt


def test_the_hotfix_opening_at_a_hub_queues_the_request(tmp_path):
    """WB-hub-deliver-5 (HR-8): at a hub the M5 opening answers the base's
    M5 and queues the critical request — no hotfix cycle is built that the
    release command then refuses."""
    hub, cycle = release_hub(tmp_path)
    del cycle
    from vsdd.state.cycles import cycle_close, cycle_open, cycles_open
    from tests.unit import survey_plan_project as spp

    # a released version beside the open cycle: in a single project the
    # opening would reserve hotfix-1.2.1 from it (the closed cycle is of the
    # hotfix class, so the open product cycle's clash check passes it)
    from vsdd.state.requests import request_new

    cr = request_new(hub, title="the urgent repair", body="A change request\n")
    cycle_open(hub, kind="hotfix", title="the earlier release",
               request=str(cr["id"]), id="c-0")
    cycle_close(hub, "c-0", version="1.2.0")
    code, out, err = vsdd(hub, "survey", "feature", "--severity", "critical",
                          "--request-uri", spp.encode("the sign endpoint leaks"),
                          "--json", tmp=tmp_path, key="survey-hub-hotfix")
    assert code == 1, (out, err)
    answer = json.loads(out)
    assert answer.get("ok") is False, answer
    assert "a hotfix cycle at a hub is not built in this release" in \
        answer.get("error", ""), answer
    ident = (answer.get("config") or {}).get("frame", {}).get("queued", "")
    assert ident.startswith("CR-"), answer
    # no hotfix cycle was built, and the request stays queued
    opened = [one for one in cycles_open(hub)
              if str(one.get("kind", "")) == "hotfix"]
    assert opened == [], answer
    from vsdd.state.requests import requests_queued

    queued = requests_queued(hub)
    assert [one["id"] for one in queued] == [ident], queued


def test_the_joined_ingest_answers_a_members_branch_gone(tmp_path):
    """ORCH-606: with a member's integration branch gone, the joined ingest
    answer carries the fault as its own line — state joined, passed false,
    the member named, no evidence record and no relay written at a head
    nobody read — never a raise."""
    hub, cycle = release_hub(tmp_path)
    del cycle
    from tests.unit.hub_run_project import _git, SESSION
    from vsdd.state import hub as SH
    from vsdd.state import locks
    from vsdd.state.hub import site

    member = site(hub, "web")
    _git(member.git, "checkout", "-qb", "elsewhere")
    _git(member.git, "branch", "-D", member.branch)
    ingest_run = locks.run_begin(
        hub, scope=SH.scopes(hub, SH.site(hub, ""))[0], workflow="ingest",
        subject="", session=SESSION, cycle="c-1", repository="", stories=[],
    )["run"]["id"]
    code, out, err = vsdd(hub, "gate", "ingest", "--run", ingest_run,
                          "--wait", "120", "--json", tmp=tmp_path,
                          key="gate-ingest-606")
    assert code == 1, (out, err)
    answer = json.loads(out)
    assert answer.get("state") == "joined", answer
    assert answer.get("passed") is False, answer
    assert answer.get("ok") is False, answer
    assert any("web" in line for line in answer.get("failures") or ()), answer
    assert answer.get("evidence", "") == "", answer
    from vsdd.state.gate_evidence import _evidence_records

    relays = [one for one in _evidence_records(hub, "ingest", "ingest")]
    # the joined answer wrote no relay: a standing relay is a member's own,
    # at that member's head, never at the empty head nobody read
    assert all(str(one.get("sha", "x")) != "" for one in relays), relays


def _a_pr_members_remote(hub, name, tmp_path):
    """The member's one remote re-pointed at a bare repository: the github
    address configured, the transport rewritten to the bare (D3's fact).
    The member keeps its one remote, so the branch's remote is unambiguous;
    the hub's own root holds no remote."""
    from tests.unit.hub_run_project import _git
    from vsdd.state.hub import site

    member = site(hub, name)
    bare = tmp_path / f"{name}-remote.git"
    _git(member.git, "init", "--bare", "-b", member.branch, str(bare))
    address = f"https://github.com/acme/hub-{name}.git"
    _git(member.git, "config", f"url.{bare}.insteadOf", address)
    _git(member.git, "remote", "set-url", "origin", address)
    _git(member.git, "push", "-q", "-u", "origin", member.branch)
    return bare, address


def test_a_pr_hub_release_lands_through_the_members_remote(
        tmp_path, monkeypatch):
    """widen-hub-deliver-r1-C1-1 and ORCH-505: at a hub whose members
    deliver by ``pr``, the release branch's remote is chosen in the member
    — the site built from the hub's root, never the member read as a hub —
    and the branch's fetch and the push run in the member too, so a hub
    with no remote of its own releases to the end."""
    hub, cycle, run_id = _prepared(tmp_path)
    del cycle
    import os

    from tests.doubles.gh import control
    from tests.unit.delivery_pr_fixtures import DOUBLE_DIR

    bares = {}
    for name in ("api", "web"):
        bare, _address = _a_pr_members_remote(hub, name, tmp_path)
        bares[name] = bare
    # both members deliver by pr: the hub's [delivery] stands for them
    place = hub / ".factory" / "factory.toml"
    place.write_text(place.read_text(encoding="utf-8").replace(
        'delivery = {ci = "none", mode = "local"}',
        'delivery = {ci = "none", mode = "pr"}'), encoding="utf-8")
    state_dir = tmp_path / "gh-double"
    control.seed(state_dir, bares["api"])
    monkeypatch.setenv("PATH", f"{DOUBLE_DIR}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setenv("GH_DOUBLE_STATE", str(state_dir))
    code, out, err = vsdd(hub, "release", "--run", run_id, "--wait", "120",
                          "--json", tmp=tmp_path, key="release-pr")
    assert code == 0, (out, err)
    answer = json.loads(out)
    assert answer["ok"] is True, answer
    assert "crashed" not in answer.get("error", ""), answer
    assert answer["state"] == "published", answer
    # the fetch of the target ran in the member (ORCH-505): the target's
    # remote-tracking ref is the member's own, never fetched at the hub
    from tests.unit.hub_run_project import _git
    from vsdd.state.hub import site

    member = site(hub, "api")
    fetched_ref = _git(member.git, "rev-parse",
                       "refs/remotes/origin/main").stdout.strip()
    bare_main = _git(bares["api"], "rev-parse",
                     "refs/heads/main").stdout.strip()
    assert fetched_ref == bare_main and fetched_ref, (fetched_ref, bare_main)
    hub_ref = _git(hub, "rev-parse", "-q", "--verify", "refs/remotes/origin/main",
                   check=False).stdout.strip()
    assert hub_ref == "", hub_ref


def test_branch_head_fetches_the_members_target(tmp_path):
    """ORCH-505: at a member that delivers by ``pr``, the landing branch's
    head is the remote's, fetched in the member; a fetch at the hub — where
    no remote of the member stands — measures the branch absent."""
    hub, cycle = release_hub(tmp_path)
    del cycle
    from types import SimpleNamespace

    from tests.unit.hub_run_project import _git
    from vsdd.gates import release as GR
    from vsdd.state.hub import site

    bare, _address = _a_pr_members_remote(hub, "api", tmp_path)
    # both members deliver by pr: the hub's [delivery] stands for them
    place = hub / ".factory" / "factory.toml"
    place.write_text(place.read_text(encoding="utf-8").replace(
        'delivery = {ci = "none", mode = "local"}',
        'delivery = {ci = "none", mode = "pr"}'), encoding="utf-8")
    # the bare's target moves ahead of the member's clone: only a fetch of
    # the member's own remote reads the advanced head
    scratch = tmp_path / "target-moved"
    _git(hub, "clone", "-q", str(bare), str(scratch))
    (scratch / "next.txt").write_text("advanced\n", encoding="utf-8")
    _git(scratch, "add", "next.txt")
    _git(scratch, "commit", "-qm", "the target moved")
    _git(scratch, "push", "-q", "origin", "main")
    bare_main = _git(bare, "rev-parse", "refs/heads/main").stdout.strip()

    member = site(hub, "api")
    rel = GR.Rel(ctx=SimpleNamespace(root=hub), config=member.config,
                 repo="api", git_dir=member.git)
    assert rel.runs_pr, rel.mode
    assert GR.branch_head(rel, "main") == bare_main


def test_a_members_merge_form_lands_in_the_member(tmp_path):
    """widen-hub-deliver-r1-C2-1: the local landing's merge form at a member
    moves the member's branch in the member. A member whose integration
    branch moved after the release commit is landed by a real merge —
    ``Merge release <V> into main`` — and the branch's move runs through the
    member's home: the hub root holds no branch of the target's name, a move
    read there answers stale, and the landing ends in ``keeps moving``."""
    hub, cycle, run_id = _prepared(tmp_path)
    from tests.unit import delivery_fixtures as fx
    from tests.unit.hub_run_project import SESSION, _git
    from vsdd.gates import release as RL
    from vsdd.state.hub import site

    # the precondition the landing leans on: the hub root holds no branch of
    # the target's name — the member's main lives in the member alone
    assert _git(hub, "for-each-ref", "refs/heads/main").stdout.strip() == ""
    branched: list[str] = []

    def inject(name):
        # the second ``branched`` point is web's (api is released first):
        # web's integration branch moves after its release commit stands
        if name == "branched":
            branched.append(name)
            if len(branched) == 2:
                _git(site(hub, "web").git, "commit", "-q", "--allow-empty",
                     "-m", "web: the target moved under the release")

    RL._point.replace(inject)
    try:
        ctx = fx.job_context(hub, "", run_id, session=SESSION)
        ctx.args = {"run": run_id, "cycle": cycle, "session": SESSION}
        answer = RL.work(ctx)
    finally:
        RL._point.replace(lambda name: None)
    assert branched == ["branched", "branched"], branched
    assert answer["ok"] is True, answer
    assert answer["state"] == "published", answer
    # the merge commit stands in the member: main carries the landing's own
    # merge of the release, made in the member's integration tree
    log = _git(site(hub, "web").git, "log", "--format=%s", "main").stdout
    assert any(line.startswith("Merge release") and line.endswith("into main")
               for line in log.splitlines()), log


def test_a_members_create_form_lands_in_the_member(tmp_path):
    """widen-hub-deliver-r1-C2-1 (the create form): the landing that creates
    the target branch at a member creates it in the member. A member whose
    target branch exists nowhere — the hub root holds no branch of the
    target's name — is landed by the create form: the branch stands in the
    member at the release commit, and the hub root gains no branch."""
    hub, cycle, run_id = _prepared(tmp_path)
    from tests.unit import delivery_fixtures as fx
    from tests.unit.hub_run_project import SESSION, _git
    from vsdd.gates import release as GR
    from vsdd.gates import release_land as RL
    from vsdd.state.hub import site

    member = site(hub, "api")
    ctx = fx.job_context(hub, "", run_id, session=SESSION)
    ctx.args = {"run": run_id, "cycle": cycle, "session": SESSION}
    rel = GR.Rel(ctx=ctx, config=member.config, cycle=cycle, run_id=run_id,
                 session=SESSION, repo="api", git_dir=member.git)
    assert GR.part_commit(rel).done
    # the precondition the create form leans on: no branch of the target's
    # name at the hub root — the member's stable lives in the member alone
    assert _git(hub, "for-each-ref", "refs/heads/stable").stdout.strip() == ""
    landing = RL.land(rel, "stable", title="t", create=True)
    assert landing.state == "landed", landing
    # the branch was created in the member, at the release commit
    assert _git(member.git, "rev-parse", "refs/heads/stable").stdout.strip() \
        == GR.rel_R(rel)
    # and the hub root still holds no branch of the target's name
    assert _git(hub, "for-each-ref", "refs/heads/stable").stdout.strip() == ""


def test_a_members_refused_push_is_judged_in_the_member(tmp_path):
    """co-final-product-177-C2-1: the release's two pushes ride the
    delivery-helper call with the member's home keyword, and a push that
    did not report success is judged where the remote stands — in the
    member. With the keyword dropped from either push (the rows
    ``hd-commit-push-at-the-member`` and ``hd-pr-push-at-the-member`` of
    the table of breaks) the judgement runs at the hub root, where no
    remote of that name stands: the fetch of the judgement fails there and
    the state named in ``the release branch could not be pushed (<state>)``
    reads ``unknown`` where the member reads ``arrived``."""
    hub, cycle, run_id = _prepared(tmp_path)
    from tests.unit import delivery_fixtures as fx
    from tests.unit.hub_run_project import SESSION, _git
    from vsdd.gates import release as GR
    from vsdd.gates import release_land as RL
    from vsdd.state.hub import site

    bare, _address = _a_pr_members_remote(hub, "api", tmp_path)
    # both members deliver by pr: the hub's [delivery] stands for them
    place = hub / ".factory" / "factory.toml"
    place.write_text(place.read_text(encoding="utf-8").replace(
        'delivery = {ci = "none", mode = "local"}',
        'delivery = {ci = "none", mode = "pr"}'), encoding="utf-8")
    # a teammate's clone of the bare takes the release branch first: its
    # commit is no ancestor of the release commit the member pushes, so the
    # member's push of R is refused as non-fast-forward
    mate = tmp_path / "the-mate"
    _git(hub, "clone", "-q", str(bare), str(mate))

    member = site(hub, "api")
    ctx = fx.job_context(hub, "", run_id, session=SESSION)
    ctx.args = {"run": run_id, "cycle": cycle, "session": SESSION}
    rel = GR.Rel(ctx=ctx, config=member.config, cycle=cycle, run_id=run_id,
                 session=SESSION, repo="api", git_dir=member.git)
    target = rel.branch_work
    (mate / "mate.txt").write_text("ahead of the release\n", encoding="utf-8")
    _git(mate, "add", "mate.txt")
    _git(mate, "commit", "-qm", "mate: the release branch taken")
    _git(mate, "push", "-q", "origin", f"HEAD:refs/heads/{target}")
    # the member's push of R is refused, and judged in the member: the
    # fetched head of the release branch does not contain R — arrived
    refused = GR.part_commit(rel)
    assert "could not be pushed (arrived)" in refused.error, refused
    assert "(unknown)" not in refused.error, refused
    # the member's own release branch stands at R: the part answers ok from
    # the record, and the landing's release commit is R
    ok = GR.part_commit(rel)
    assert ok.done and not ok.error, ok
    # the bare's release branch moves once more, to a commit that does not
    # contain R: the landing's push is refused and judged in the member too
    (mate / "more.txt").write_text("ahead again\n", encoding="utf-8")
    _git(mate, "add", "more.txt")
    _git(mate, "commit", "-qm", "mate: ahead once more")
    _git(mate, "push", "-q", "origin", f"HEAD:refs/heads/{target}")
    # the landing's push comes before any host call, so no gh double stands
    # in for one
    landing = RL.land(rel, "main", title="t")
    assert landing.state == "refused", landing
    assert "could not be pushed (arrived)" in landing.error, landing
    assert "(unknown)" not in landing.error, landing
