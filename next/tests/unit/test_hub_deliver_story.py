"""``story deliver`` and ``story new-fix`` at a hub (plan widen/wave-5
hub-deliver.md 3.1; RESOLUTIONS-hub.md P8, T1, T4).

Ordinary use runs through ``bin/vsdd`` on ``U/hub_run_project.py``; these
tests hold the interfaces at their seams: the site a delivery runs in
(D6), the member a fix story is served for (M11), the member the git calls
run at, and the hub's own repository, which no ref of a member's moves
(F3, RESOLUTIONS-hub.md T5).
"""

from pathlib import Path

from tests.unit.hub_run_project import make, release_hub

import pytest


def _single(tmp_path) -> Path:
    """A single project beside the hub: the suite's own builder."""
    from tests.unit.story_ready import make_project

    return make_project(tmp_path / "single")


def _write_story(hub: Path, story: str, name: str, cycle: str, repo: str = None) -> None:
    """A story file of ``hub``, its ``repo`` frontmatter ``repo`` (a value
    beside the members is an unknown entry at a hub)."""
    body = [
        "---",
        f"id: {story}",
        'title: "A story of the hub"',
        "status: draft",
        f"cycle: {cycle}",
        "kind: feature",
    ]
    if repo is not None:
        body.append(f"repo: {repo}")
    body += ["priority: P1", "criticality: medium", "contracts: []", "---", "", "holds."]
    from vsdd.state.artifacts import path_for

    hit = path_for(story)
    assert hit is not None, story
    path = hub / hit[1]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(body) + "\n", encoding="utf-8")


def test_local_delivery_takes_the_member_site(tmp_path):
    """D6: the site of a member's story is the member's — the git calls run
    there, the configuration is the member's view, the state stays at the
    hub. A story of no member, and every story of a single project, is
    ``None``: the root, as today (WR-hub-deliver-2)."""
    from vsdd.delivery import deliver

    hub = make(tmp_path)
    _write_story(hub, "S-1.01", "api-story", "c-1", repo="api")
    home = deliver.home_of(hub, "S-1.01")
    assert not isinstance(home, dict)
    assert home.name == "api"
    assert Path(home.git) == Path(hub) / "repos" / "api"
    assert home.config is not None
    # the hub level is None: a call without a member is the single
    # project's call, word for word (WR-hub-deliver-2)
    assert deliver.home_of(hub, "W-1") is None
    single = _single(tmp_path)
    assert deliver.home_of(single, "S-9.01") is None


def test_story_of_no_member_is_refused_with_its_text(tmp_path):
    """M2's ``story_repo``: a story that names no member is the refusal
    answer with the HubError's text, no traceback, nothing run."""
    from vsdd.delivery import deliver

    hub = make(tmp_path)
    _write_story(hub, "S-1.01", "no-repo", "c-1")
    answer = deliver.home_of(hub, "S-1.01")
    assert isinstance(answer, dict)
    assert answer["ok"] is False
    assert "S-1.01 names no member" in answer["error"]
    assert answer["state"] == "refused"
    # an unknown entry answers its own text
    _write_story(hub, "S-2.01", "other", "c-1", repo="ghost")
    answer = deliver.home_of(hub, "S-2.01")
    assert isinstance(answer, dict)
    assert "ghost" in answer["error"]


def test_newfix_repo_of_names_the_member(tmp_path):
    """3.1: ``_repo_of`` — the run's ``repository`` first, then the first
    segment of the finding's path; ``None`` serves nothing (M11); a single
    project is ``""``."""
    from vsdd.delivery.newfix import _repo_of
    from vsdd.state.runs import run_require

    hub = make(tmp_path)
    run_id = make.__module__  # silence; the real run comes from the store
    from tests.unit.hub_run_project import run_id_of

    run_id = run_id_of(hub)
    record = run_require(hub, run_id)
    member_finding = {"key": "k1", "location": {"path": "api/src/x.py"}}
    assert _repo_of(hub, record, member_finding) == "api"
    other_finding = {"key": "k2", "location": {"path": "web/f.py"}}
    assert _repo_of(hub, {}, other_finding) == "web"
    stranger = {"key": "k3", "location": {"path": "nowhere/f.py"}}
    assert _repo_of(hub, {}, stranger) is None  # M11: not served
    # a run that names a member governs over the path
    record["repository"] = "web"
    assert _repo_of(hub, record, member_finding) == "web"
    # a single project: "" — the base's writer, no repo line
    single = _single(tmp_path)
    assert _repo_of(single, {}, member_finding) == ""


def test_member_missing_serves_the_huberror_line(tmp_path, monkeypatch):
    """d::member_missing: a finding whose member is named but not cloned
    gives the line ``finding <key>: <HubError's text>``, nothing admitted,
    no traceback."""
    from vsdd.delivery import newfix

    hub = make(tmp_path)
    _write_story(hub, "S-1.01", "api-story", "c-1", repo="api")
    finding = {"key": "H:x:1", "severity": "medium", "category": "holdout",
               "location": {"path": "repos/ghost/x.py"},
               "spec_ref": "F-PROBE"}

    def repo_of(root, record, finding):
        return "ghost"  # an entry of the configuration, never cloned

    monkeypatch.setattr(newfix, "_repo_of", repo_of)
    from tests.unit.hub_run_project import run_id_of

    run_id = run_id_of(hub)  # fix_units serves against a real run
    # the ghost entry is no [[repo]] entry: admission answers unknown_repo
    units, lines, _limited = newfix._serve(
        hub, "c-1", run_id, "test", [finding])
    assert units == []
    # the tree's line form of hub-run's fix_units (the plan sketched
    # ``finding <key>: <text>``; the built line is louder, with the key
    # and the HubError's text)
    assert lines and "H:x:1" in lines[0] and "cannot be served" in lines[0]
    assert "ghost" in lines[0]


def test_the_hubs_own_repository_holds_no_member_ref(tmp_path):
    """F3 (RESOLUTIONS-hub.md T5): the hub's own repository knows no commit
    of a member; a member's head is read in the member's directory."""
    from vsdd.state import gitrun
    from vsdd.state.hub import hub_heads, site

    hub, _run = release_hub(tmp_path)
    members = hub_heads(hub)
    assert set(members) == {"api", "web"}
    for name, head in members.items():
        assert len(head) == 40
        with pytest.raises(gitrun.GitError):
            # the hub's own repository answers for no member's commit (F3)
            gitrun.git(hub, "cat-file", "-e", head)
    # the member's own directory answers for it
    from vsdd.state import gitrun as g

    assert g.git(site(hub, "api").git, "cat-file", "-e", members["api"]) == ""


def test_newfix_serves_a_fix_story_of_the_member(tmp_path):
    """d::newfix (row 1): ``story new-fix --verify`` at a hub serves the fix
    story the finding's member names — its frontmatter carries
    ``repo: api`` after ``kind:``, and admission takes it."""
    from vsdd.delivery import newfix
    from tests.unit.hub_run_project import run_id_of

    hub, cycle = release_hub(tmp_path)
    finding = {"key": "H:api-x:1", "severity": "medium", "category": "holdout",
               "location": {"path": "api/src/x.py"}, "spec_ref": "F-PROBE"}
    units, lines, _limited = newfix._serve(hub, cycle, run_id_of(hub), "test",
                                           [finding])
    assert lines == [], lines
    assert units, "no fix story served"
    story_id = str(units[0].get("id", "") or "")
    assert story_id, units
    # the story's frontmatter: kind: fix, repo: api after it
    from vsdd.state.artifacts import load_artifact

    front = load_artifact(hub, story_id).frontmatter
    assert str(front.get("repo", "")) == "api", front
    assert str(front.get("kind", "")) == "fix"


def test_cleanup_story_of_a_member_carries_its_repo(tmp_path):
    """d::cleanup_repo (row 1, ``new-fix --maintain`` for a due flag of
    ``web``): the cleanup story holds ``repo: web`` after ``kind:`` —
    admission takes it; in a single project it has no such line."""
    from vsdd.flags import lifecycle as LC

    hub, _run_id = release_hub(tmp_path)
    finding = {"key": "H:x:1", "severity": "medium"}
    story_id = LC._write_cleanup(hub, cycle="c-1", run="r-1", key="checkout-v3",
                                 finding=finding, repo="web")
    from vsdd.state.artifacts import path_for

    hit = path_for(story_id)
    text = (hub / hit[1]).read_text(encoding="utf-8")
    assert "kind: fix\nrepo: web" in text, text
    # a single project: no repo line
    single = _single(tmp_path)
    lone_id = LC._write_cleanup(single, cycle="c-1", run="r-1",
                                key="checkout-v3", finding=finding)
    hit = path_for(lone_id)
    lone_text = (single / hit[1]).read_text(encoding="utf-8")
    assert "kind: fix" in lone_text
    assert "repo:" not in lone_text.replace("repositories", ""), lone_text


def _member_view_override(hub: Path, name: str, table: str, line: str) -> None:
    """One override line in the member's ``[[repo]]`` entry, replacing the
    entry's line of that table, or inserted into the entry when it carries
    none: the view the site's configuration reads (``SH.view`` lays the
    entry's tables over the hub's)."""
    config = hub / ".factory" / "factory.toml"
    lines = config.read_text(encoding="utf-8").splitlines(keepends=True)
    out: list[str] = []
    in_entry = False
    replaced = False
    for row in lines:
        if row.startswith("[[repo]]"):
            if in_entry and not replaced and name:
                out.append(line + "\n")
                replaced = True
            in_entry = False
        if row.strip() == f'name = "{name}"':
            in_entry = True
        if in_entry and row.strip().startswith(f"{table} ="):
            out.append(line + "\n")  # the entry's own line of the table
            in_entry = False
            replaced = True
            continue
        out.append(row)
    if in_entry and not replaced:
        out.append(line + "\n")
        replaced = True
    assert replaced, f"no entry {name} in {config}"
    config.write_text("".join(out), encoding="utf-8")


def test_pr_mode_of_a_member_runs_in_the_members_home(tmp_path):
    """d::pr (row 1): a member whose view delivers by ``pr`` runs the pr
    sequence in the member's own home — the member's remotes are the ones
    the rows read, the hub's own repository is never asked (D6, P4a)."""
    from tests.unit.hub_run_project import _git
    from vsdd.delivery import pr as pr_mod
    from vsdd.state.hub import site

    hub = make(tmp_path)
    _write_story(hub, "S-1.01", "web-story", "c-1", repo="web")
    member = site(hub, "web")
    _git(member.git, "checkout", "-qB", member.branch)
    _member_view_override(
        hub, "web", "delivery", 'delivery = { mode = "pr", ci = "none" }')
    # the member's checkout carries its own remote (the fixture's origin);
    # the hub's own repository carries none
    home = _home_of(hub, "S-1.01")
    assert home is not None
    from vsdd.delivery import checks

    assert checks.delivery_mode(home.config) == "pr"  # the member's view
    # the remote the pr rows read is the member's: with the home, origin;
    # without it, the hub's own repository answers nothing (P4a's read)
    assert pr_mod.chosen_remote_name(hub, member.branch, home=member) == "origin"
    assert pr_mod.chosen_remote_name(hub, member.branch) == ""


def test_no_git_at_hub_the_proofs_are_the_members(tmp_path):
    """d::no_git_at_hub (5.3): delivery's proofs are the single project's,
    read in the member's home — the hub's own repository answers for no
    member's branch, so a proof taken there would refuse (D6)."""
    from tests.unit.hub_run_project import _git
    from vsdd.delivery import deliver, local
    from vsdd.state.hub import site

    hub, cycle = release_hub(tmp_path)
    member = site(hub, "api")
    _git(member.git, "checkout", "-qB", member.branch)
    story = "S-1.01"
    # the trailer proof: a commit that carries the trailer, read at the
    # member's home, answers; the hub's own repository knows no such
    # commit — which is why the home rides with every proof
    # (WR-hub-deliver-8)
    (_git(member.git, "worktree", "list", "--porcelain"))  # the repo stands
    _git(member.git, "commit", "-q", "--allow-empty",
         "-m", f"filled\n\n{local.TRAILER}: {story}")
    head = _git(member.git, "rev-parse", "HEAD").stdout.strip()
    assert local.carries_trailer(hub, head, story, home=member.git)
    assert not local.carries_trailer(hub, head, story, home=hub)
    # and the work function of the hub level is None: no member, no home
    assert deliver.home_of(hub, "W-1") is None
    del cycle


def test_refusals_name_their_remedy(tmp_path):
    """d::remedies (3.6): every refusal this unit answers carries its
    remedy line, as typed."""
    from vsdd.delivery import deliver

    hub = make(tmp_path)
    _write_story(hub, "S-1.01", "api-story", "c-1", repo="ghost")
    answer = deliver.home_of(hub, "S-1.01")
    assert isinstance(answer, dict)
    # M6's remedy: the entry the story names is added, or the story's repo
    # is corrected to a member of the configuration
    assert "no [[repo]] entry" in answer["error"], answer["error"]
    _write_story(hub, "S-2.01", "web-story", "c-1", repo="web")
    # the M2 refusal's remedy: the story's frontmatter names a member
    _write_story(hub, "S-3.01", "no-repo", "c-1")
    none_home = deliver.home_of(hub, "S-3.01")
    assert isinstance(none_home, dict)
    assert "names no member" in none_home["error"], none_home["error"]


def _home_of(root, story):
    from vsdd.delivery import deliver

    home = deliver.home_of(root, story)
    assert not isinstance(home, dict), home
    return home


def test_conflict_files_read_the_members_history(tmp_path):
    """WR-hub-deliver-1, WR-hub-deliver-8: ``conflict_files`` takes the
    member's site — the one home form of the package — and reads the
    member's history: the hub's own repository answers for no member's
    commits (F3)."""
    from tests.unit.hub_run_project import _git
    from vsdd.delivery import deliver
    from vsdd.state.hub import site

    hub, cycle = release_hub(tmp_path)
    del cycle
    member = site(hub, "api")
    old = _git(member.git, "rev-parse", "HEAD~1").stdout.strip()
    head = _git(member.git, "rev-parse", "HEAD").stdout.strip()
    spec = {"head": head, "target": "main", "worktree": str(member.git)}
    files = deliver.conflict_files(hub, spec, "", old, home=member)
    assert "delivered.txt" in files, files


# ------------------------------------------------- the plan-7 paths (WR-hub-deliver-12) ---



def _rev(git_at, *args):
    import subprocess

    done = subprocess.run(["git", *args], cwd=str(git_at), capture_output=True,
                          text=True, check=True)
    return done.stdout.strip()


def _admitted(hub, tmp_path, story="S-5.01", member="api"):
    """A really admitted story of ``member``: the plan places it, the survey
    admits it, its worktree holds one commit of work ahead of the target."""
    from tests.unit import story_ready
    from tests.e2e.fixtures.load import make_ready

    story_ready.set_keys(hub, "commands", test="python -m pytest -q",
                         test_report="report.xml")
    make_ready(hub, cycle="c-1", title="Sample cycle",
               waves={"w1": [story]}, session=story_ready.SESSION, flush=False)
    story_ready._story_file(hub, story, cycle="c-1")
    sf = hub / ".factory/stories/E-5" / f"{story}.md"
    sf.write_text(sf.read_text(encoding="utf-8").replace(
        "priority: P1", f"repo: {member}\npriority: P1"), encoding="utf-8")
    from vsdd.state.commits import flush

    settled = flush(hub, "story ready")
    assert settled["state"] == "committed", settled
    key = story_ready.write_caller(hub)
    code, out, err = story_ready.run_vsdd(
        hub, "survey", "story", "--subject", story, "--json",
        environ={"HOME": str(tmp_path.parent), "VSDD_CALLER": key})
    assert code == 0, (out, err)
    import json

    run_id = str(json.loads(out).get("run_id", ""))
    from vsdd.delivery import checks

    spec, refusal = checks.admission(hub, run_id, story)
    assert refusal is None, refusal
    tree = Path(spec["worktree"])
    (tree / "story-work.txt").write_text("the story's work\n", encoding="utf-8")
    _rev(tree, "add", "story-work.txt")
    _rev(tree, "commit", "-qm", f"{story}: work")
    spec["head"] = _rev(tree, "rev-parse", "HEAD")
    return spec, run_id


def _evidenced(hub, spec, story="S-5.01"):
    """The records the red, green and demo gates read, at the hub root."""
    from tests.unit import delivery_fixtures as fx

    fx.evidence_at(hub, story, kind="feature", demo=False, head=spec["head"],
                   base=spec["base"], tree=Path(spec["worktree"]))


def _work_ns(monkeypatch, hub):
    """The one seam the tests stand in: the governed measure (the gates'
    runtime, staged fully by the evidence fixture in a single project)."""
    from types import SimpleNamespace
    from vsdd.delivery import governed

    monkeypatch.setattr(governed, "measure",
                        lambda *a, **k: SimpleNamespace(refusal=None, waits=[]))


def test_local_delivery_of_a_member_merges_in_the_member(tmp_path, monkeypatch):
    """d::local (row 1, plan 7): ``deliver.work`` of a story of ``api`` at a
    hub merges in ``api`` — the member's target grows the merge commit; the
    hub's own repository holds no ref of it (F3)."""
    from vsdd.delivery import deliver
    from vsdd.state.hub import site

    hub, cycle = release_hub(tmp_path)
    spec, run_id = _admitted(hub, tmp_path)
    member = site(hub, "api")
    target_branch = spec["target"]
    _evidenced(hub, spec)
    _work_ns(monkeypatch, hub)
    from tests.unit import delivery_fixtures as fx

    old = _rev(member.git, "rev-parse", f"refs/heads/{target_branch}")
    out = deliver.work(fx.job_context(hub, "S-5.01", run_id))
    assert out["ok"] is True, out
    assert out["state"] == "merged", out
    # the member's target moved to the merge; the hub's own repository
    # answers for none of it
    new = _rev(member.git, "rev-parse", f"refs/heads/{target_branch}")
    assert new == out["merged_sha"] != old
    assert "story-work.txt" in _rev(member.git, "show", "--name-only",
                                    "--format=", new), new
    import subprocess

    hub_heads_out = subprocess.run(
        ["git", "for-each-ref", "refs/heads"], cwd=str(hub),
        capture_output=True, text=True).stdout
    assert "S-5.01" not in hub_heads_out


def test_pr_mode_delivery_reaches_the_member(tmp_path, monkeypatch):
    """d::pr (row 1, WR-hub-deliver-C1-1): a pr-mode delivery of a story of
    ``api`` through ``deliver.work`` — no TypeError at the call of
    ``pr.deliver``, the member keyword rides, and the fetch and push run in
    the member's repository on the host double."""
    import os
    from pathlib import Path
    from tests.unit.hub_run_project import _git
    from vsdd.delivery import pr as pr_mod
    from vsdd.state.hub import site

    hub, cycle = release_hub(tmp_path)
    # the member's view delivers by pr — written before the admission, whose
    # configuration rewrites the tables whole
    _member_view_override(hub, "api", "delivery",
                          'delivery = { mode = "pr", ci = "none" }')
    spec, run_id = _admitted(hub, tmp_path)
    member = site(hub, "api")
    # the member's own remote: a bare repository addressed through
    # url.<bare>.insteadOf (the delivery-pr fixture's form), the target and
    # story branches pushed
    bare = tmp_path / "api-remote.git"
    address = "https://github.com/acme/api.git"
    _git(hub, "init", "--bare", "-b", spec["target"], str(bare))
    _git(member.git, "config", f"url.{bare}.insteadOf", address)
    _git(member.git, "remote", "add", "up", address)
    _git(member.git, "push", "-u", "up", spec["target"])
    _git(member.git, "push", "up", spec["branch"])
    # the gh double first on PATH, seeded for the bare under its own name
    state_dir = tmp_path / "gh-double"
    from tests.doubles.gh import control

    control.seed(state_dir, bare, name="acme/api")
    monkeypatch.setenv("PATH",
                       f"{Path(__file__).resolve().parents[1] / 'doubles' / 'gh'}"
                       f"{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setenv("GH_DOUBLE_STATE", str(state_dir))
    # the recorder: pr.deliver is reached, with the member's keywords
    seen: list = []
    real_deliver = pr_mod.deliver

    def recording(ctx, root, story, run, sspec, config, retrying=False, **kw):
        seen.append(dict(kw))
        return real_deliver(ctx, root, story, run, sspec, config,
                            retrying=retrying, **kw)

    monkeypatch.setattr(pr_mod, "deliver", recording)
    _evidenced(hub, spec)
    _work_ns(monkeypatch, hub)
    from tests.unit import delivery_fixtures as fx
    from vsdd.delivery import deliver

    out = deliver.work(fx.job_context(hub, "S-5.01", run_id))
    assert out["ok"] is True, out
    assert out["state"] == "merged", out
    assert seen and seen[0].get("member") == "api", seen
    assert seen[0].get("home") and "repos/api" in str(Path(str(seen[0]["home"])))
    # the fetch and push ran in the member's repository: the bare holds the
    # story branch, the hub's own repository holds no remote of a member
    remote_heads = _rev(hub, "ls-remote", "--heads", str(bare))
    assert f"refs/heads/{spec['branch']}" in remote_heads
    import subprocess

    hub_refs = subprocess.run(["git", "for-each-ref", "refs/remotes"], cwd=str(hub),
                              capture_output=True, text=True).stdout
    assert "acme" not in hub_refs


def test_review_state_is_stale_at_an_ancestor_in_the_member(tmp_path):
    """WR-hub-deliver-8: the row-9 ancestry is read in the member — a
    converged verdict at an ancestor of the head is ``stale`` in the
    member's repository, not "not in the story's history"."""
    from tests.unit.hub_run_project import _git
    from vsdd.delivery import checks
    from vsdd.state.cycles import closure_update
    from vsdd.state.hub import site

    hub, cycle = release_hub(tmp_path)
    member = site(hub, "api")
    _git(member.git, "checkout", "-qB", member.branch)
    old = _rev(member.git, "rev-parse", "HEAD")
    _git(member.git, "commit", "-q", "--allow-empty", "-m", "api: one more")
    head = _rev(member.git, "rev-parse", "HEAD")
    _write_story(hub, "S-1.01", "api-story", cycle, repo="api")

    def converge(record):
        record["verdict"] = {"outcome": "converged", "head": old}

    closure_update(hub, cycle, "story", "S-1.01", converge)
    spec = {"head": head, "base": old, "target": member.branch,
            "worktree": str(member.git), "cycle": cycle}
    answer = checks.review_state(hub, "S-1.01", spec, home=member.git)
    assert answer["kind"] == "stale", answer
    assert answer["sha"] == old


def test_conflict_from_merge_lists_the_members_files(tmp_path):
    """WR-hub-deliver-8: the local conflict answer's file list is read in
    the member — one.txt, the story's file in the merge — not the hub
    root's empty answer."""
    from tests.unit.hub_run_project import _git
    from vsdd.delivery import deliver
    from vsdd.state.hub import site

    hub, cycle = release_hub(tmp_path)
    member = site(hub, "api")
    _git(member.git, "checkout", "-qB", member.branch)
    base = _rev(member.git, "rev-parse", "HEAD~1")
    old = _rev(member.git, "rev-parse", "HEAD")
    # the target advanced with its own change to one.txt
    _git(member.git, "checkout", "-qb", "target-of-story", old)
    (member.git / "one.txt").write_text("the target's line\n", encoding="utf-8")
    _git(member.git, "add", "one.txt")
    _git(member.git, "commit", "-qm", "the target's line")
    target_head = _rev(member.git, "rev-parse", "HEAD")
    # the story's branch, forked from the base the admission recorded: its
    # own change to one.txt
    _git(member.git, "checkout", "-qb", "story/S-1.01", base)
    (member.git / "one.txt").write_text("the story's line\n", encoding="utf-8")
    _git(member.git, "add", "one.txt")
    _git(member.git, "commit", "-qm", "S-1.01: one")
    head = _rev(member.git, "rev-parse", "HEAD")
    # the integration worktree the merge ran in, at the target's head
    integration = member.git.parent / "integration-wt"
    _git(member.git, "worktree", "add", "--detach", str(integration), target_head)
    _write_story(hub, "S-1.01", "api-story", cycle, repo="api")
    spec = {"head": head, "base": base, "target": "target-of-story",
            "worktree": str(member.git), "cycle": cycle}
    review = {"kind": "covered", "sha": head}
    from tests.unit import delivery_fixtures as fx

    ctx = fx.job_context(hub, "S-1.01", "r-1")
    answer = deliver._conflict_from_merge(
        ctx, hub, "S-1.01", spec, review, integration, target_head,
        "S-1.01: the merge", home=member)
    assert answer["state"] == "conflict", answer
    assert "one.txt" in answer["changed_files"], answer
    _git(member.git, "worktree", "remove", "--force", str(integration))


def test_serve_passes_the_member_to_both_writers(tmp_path, monkeypatch):
    """d::newfix's plumbing (WR-hub-deliver-12): ``_serve`` hands the member
    it resolved to the cleanup writer and to ``fixstories.fix_units`` — a
    call whose ``repo`` is dropped serves a story of no member."""
    from tests.unit.hub_run_project import run_id_of
    from vsdd.delivery import newfix

    hub, cycle = release_hub(tmp_path)
    # the cleanup writer's side: the finding's member is the record's, the
    # writer receives it as the repo
    captured: list = []

    def writer(root, cycle_, run_id_, finding, repo=""):
        captured.append(("writer", repo))
        return [], []

    monkeypatch.setattr(newfix, "_other_writer", writer)
    removal = {"key": "H:x:1", "severity": "medium", "spec_ref": "remove-due",
               "category": "holdout",
               "location": {"path": ".factory/stories/flags/checkout-v4.md"}}
    monkeypatch.setattr(newfix, "_repo_of", lambda root, record, finding: "web")
    newfix._serve(hub, cycle, run_id_of(hub), "test", [removal])
    assert captured == [("writer", "web")], captured
    # the base writer's side: a finding the cleanup does not serve
    monkeypatch.setattr(newfix, "_repo_of", lambda root, record, finding: "api")

    def none_writer(root, cycle_, run_id_, finding, repo=""):
        captured.append(("none", repo))
        return None

    monkeypatch.setattr(newfix, "_other_writer", none_writer)
    served: list = []

    def fix_units(root, *, cycle, run, origin, groups, criticality, kind, repo=""):
        served.append(repo)
        return [], []

    import vsdd.gates.fixstories as FS

    monkeypatch.setattr(FS, "fix_units", fix_units)
    plain = {"key": "H:y:2", "severity": "medium", "category": "holdout",
             "location": {"path": "api/src/y.py"}}
    newfix._serve(hub, cycle, run_id_of(hub), "test", [plain])
    assert served == ["api"], served


def test_cleanup_answers_a_huberror_not_a_crash(tmp_path, monkeypatch):
    """5.1 (WR-hub-deliver-12): a member that cannot be admitted is the
    line ``finding <key>: <the cause>``, never a raise out of the cleanup
    writer — the HubError is among the faults the catcher answers."""
    from tests.unit.flags_project import write_record
    from vsdd.flags import lifecycle as LC
    from vsdd.hub import HubError

    hub, cycle = release_hub(tmp_path)
    rel = write_record(hub, "checkout-v4", story="S-4.01")
    finding = {"key": "H:x:1", "spec_ref": "remove-due",
               "location": {"path": rel}}
    # web's story: the record resolves to web, whose story stands
    monkeypatch.setattr(LC, "due", lambda root, run, *, repo="": [
        {"key": "checkout-v4", "rel": rel, "finding": finding}])
    monkeypatch.setattr(LC, "cleanup_ready", lambda root, key: True)

    def refuse(*a, **k):
        raise HubError("not_present", f"{a!r}")

    import vsdd.state.admission as adm

    monkeypatch.setattr(adm, "admit", refuse)
    rows, lines = LC.cleanup(hub, cycle=cycle, run="r-1", finding=finding,
                             repo="web")
    assert rows == [], rows
    assert lines and "H:x:1" in lines[0], lines


def test_due_filters_findings_by_the_records_member(tmp_path, monkeypatch):
    """3.5 (WR-hub-deliver-5): ``due`` keeps a remove-due finding whose flag
    record names the member asked for — through the record, not the path's
    first segment (the record's path is the hub root's)."""
    from tests.unit.flags_project import write_record
    from vsdd.flags import lifecycle as LC

    hub, _cycle = release_hub(tmp_path)
    # the record's enabling story is a story of web (repo: web)
    from vsdd.state.artifacts import path_for

    hit = path_for("S-4.01")
    story_path = hub / hit[1]
    story_path.parent.mkdir(parents=True, exist_ok=True)
    story_path.write_text("\n".join([
        "---", "id: S-4.01", 'title: "A flag story of web"', "status: draft",
        "cycle: c-1", "kind: feature", "repo: web", "priority: P1",
        "criticality: medium", "contracts: []", "---", "", "holds.",
    ]) + "\n", encoding="utf-8")
    rel = write_record(hub, "checkout-v4", story="S-4.01")
    finding = {"key": "H:x:1", "spec_ref": "remove-due",
               "location": {"path": rel}}

    def sweep(root, run):
        return [{"sweep": "flags", "run": run, "sha": "", "truncated": False,
                 "fixable": ["H:x:1"], "findings": [finding]}]

    import vsdd.gates.gate_sweep as GS

    monkeypatch.setattr(GS, "sweep_data", sweep)
    assert LC.due(hub, "r-1", repo="web"), "web's own due row is lost"
    assert LC.due(hub, "r-1", repo="api") == []
    # the same through _repo_of: the member a remove-due finding is served
    # for is the record's
    from vsdd.delivery.newfix import _repo_of

    assert _repo_of(hub, {}, finding) == "web"
    assert _repo_of(hub, {"repository": "api"}, finding) == "api"


def test_close_pull_reads_the_members_remote(tmp_path, monkeypatch):
    """WR-hub-deliver-8: the pull request of a descoped story is read in the
    member's checkout — its remote, not the hub's own repository."""
    import os
    from pathlib import Path
    from tests.unit.hub_run_project import _git
    from vsdd.delivery import governed
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.hub import site

    hub, cycle = release_hub(tmp_path)
    _write_story(hub, "S-3.01", "web-story", cycle, repo="web")
    member = site(hub, "web")
    _git(member.git, "checkout", "-qB", member.branch)
    _member_view_override(hub, "web", "delivery",
                          'delivery = { mode = "pr", ci = "none" }')
    # the story is pr-delivered (a target branch recorded) and descoped
    def stage(record):
        delivery = record.setdefault("delivery", {})
        delivery.update({"branch": member.branch, "base": _rev(member.git, "rev-parse", "HEAD"),
                         "state": "descoped"})

    closure_update(hub, cycle, "story", "S-3.01", stage)
    decision_open(hub, cycle=cycle, kind="merge", packet="merge",
                  subject="S-3.01", reason="the story is descoped")
    settle_decision(hub, f"merge.S-3.01@{cycle}", "reject", {}, "the descope",
                    "sess-x")
    # the member's remote exists, the hub's own repository has none: the
    # double answers no pull request of that head, and the close answers
    # ``none`` through the member's remote
    bare = tmp_path / "web-remote.git"
    address = "https://github.com/acme/web.git"
    _git(hub, "init", "--bare", "-b", member.branch, str(bare))
    _git(member.git, "config", f"url.{bare}.insteadOf", address)
    _git(member.git, "remote", "add", "up", address)
    _git(member.git, "push", "-u", "up", member.branch)
    state_dir = tmp_path / "gh-double"
    from tests.doubles.gh import control

    control.seed(state_dir, bare, name="acme/web")
    monkeypatch.setenv("PATH",
                       f"{Path(__file__).resolve().parents[1] / 'doubles' / 'gh'}"
                       f"{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setenv("GH_DOUBLE_STATE", str(state_dir))
    answer = governed.close_pull(hub, cycle, "S-3.01")
    assert answer["ok"] is True, answer
    assert answer["state"] == "none", answer


def test_the_pr_merge_forms_read_the_member(tmp_path):
    """WR-hub-deliver-8's two seams of ``pr`` mode: the merge form's conflict
    answer and the merged answer reach the member's home — the files listed
    from the member's history, the story branch deleted there."""
    from tests.unit.hub_run_project import _git
    from vsdd.delivery import pr as pr_mod
    from vsdd.state.hub import site

    hub, cycle = release_hub(tmp_path)
    spec, run_id = _admitted(hub, tmp_path)
    member = site(hub, "api")
    base = spec["base"]
    # the target advanced with one.txt, the story carries its own
    _git(member.git, "checkout", "-qb", "target-of-story", base)
    (member.git / "one.txt").write_text("the target's line\n", encoding="utf-8")
    _git(member.git, "add", "one.txt")
    _git(member.git, "commit", "-qm", "the target's line")
    fetched = _rev(member.git, "rev-parse", "HEAD")
    _write_story(hub, "S-5.01", "the fresh story", cycle, repo="api")
    # the merge form's conflict answer: both ranges read in the member
    from vsdd.delivery import checks

    anchor = checks.merge_base_of_commits(hub, fetched, spec["head"],
                                          home=member.git)
    answer = pr_mod._conflict_answer(
        hub, "S-5.01", spec, fetched, True, "", spec["head"], "",
        anchor, home=member)
    assert answer["state"] == "conflict", answer
    assert "one.txt" in answer["changed_files"], answer
    subprocess = __import__("subprocess")
    subprocess.run(["git", "merge", "--abort"], cwd=str(member.git),
                   capture_output=True)
    # the merged answer: the record, then the cleanup in the member — the
    # story branch is deleted there, not at the hub root
    from tests.unit import delivery_fixtures as fx

    # the story worktree goes first: the cleanup deletes the branch only
    # while no worktree holds it
    subprocess.run(["git", "worktree", "remove", "--force",
                    str(Path(hub) / ".worktrees" / "S-5.01")],
                   capture_output=True)
    subprocess.run(["git", "worktree", "prune"], cwd=str(member.git),
                   capture_output=True)
    _git(member.git, "checkout", "-qB", member.branch)
    ctx = fx.job_context(hub, "S-5.01", run_id)
    answer_probe = pr_mod._merged_answer_of(
        ctx, hub, "S-5.01", run_id, cycle,
        Path(member.git), base, spec["target"], fetched, spec["head"],
        "https://github.com/acme/api/pull/1", "", home=member)
    assert answer_probe["state"] == "merged", answer_probe
    heads = _rev(member.git, "for-each-ref", "refs/heads")
    assert "story/S-5.01" not in heads, heads


def test_pr_merged_answer_deletes_the_members_branch_pattern(tmp_path):
    """WR-hub-deliver-8, one home form: a ``pr``-mode merged answer at a
    member whose view overrides ``[branches]`` deletes ``feat/<id>`` in the
    member — the branch name is the member's view's, read from the site;
    the hub's own configuration names no branch of the member."""
    from tests.unit.hub_run_project import _git
    from vsdd.delivery import pr as pr_mod
    from vsdd.state.hub import site

    hub, cycle = release_hub(tmp_path)
    spec, run_id = _admitted(hub, tmp_path)
    base = spec["base"]
    # the override stands beside the admission's own rewrite of the tables:
    # the entry lies on the loader's one `repo = [{ ... }]` line, the story
    # key joins the api entry's own branches table
    config = hub / ".factory" / "factory.toml"
    toml_text = config.read_text(encoding="utf-8")
    at = toml_text.find('name = "api"')
    assert at >= 0, toml_text
    at = toml_text.find("branches = {", at)
    close = toml_text.find("}", at)
    toml_text = toml_text[:close] + ', story = "feat/{id}"' + toml_text[close:]
    config.write_text(toml_text, encoding="utf-8")
    member = site(hub, "api")
    subprocess = __import__("subprocess")
    subprocess.run(["git", "worktree", "remove", "--force",
                    str(Path(hub) / ".worktrees" / "S-5.01")],
                   capture_output=True)
    subprocess.run(["git", "worktree", "prune"], cwd=str(member.git),
                   capture_output=True)
    # the story branch takes the member's view's name: the rename stands for
    # the admission a re-run would make under the overridden pattern
    _git(member.git, "branch", "-m", "story/S-5.01", "feat/S-5.01")
    _git(member.git, "checkout", "-qB", member.branch)
    from tests.unit import delivery_fixtures as fx

    ctx = fx.job_context(hub, "S-5.01", run_id)
    answer = pr_mod._merged_answer_of(
        ctx, hub, "S-5.01", run_id, cycle,
        Path(member.git), base, spec["target"], base, spec["head"],
        "https://github.com/acme/api/pull/1", "", home=member)
    assert answer["state"] == "merged", answer
    heads = _rev(member.git, "for-each-ref", "refs/heads")
    assert "feat/S-5.01" not in heads, heads


def test_kept_rebase_reads_the_members_history(tmp_path, monkeypatch):
    """WR-hub-deliver-8: a kept rebase at a hub runs with the member's
    ``repo`` — its detached worktree and its ancestry are read in the
    member, where the story's commits live; at the hub's own repository
    they are unknown and the form is not kept."""
    from tests.unit import delivery_fixtures as fx
    from tests.unit.hub_run_project import _git
    from vsdd.delivery import pr as pr_mod
    from vsdd.state import worktrees as WT
    from vsdd.state.cycles import closure_update
    from vsdd.state.hub import site

    hub, cycle = release_hub(tmp_path)
    member = site(hub, "api")
    _git(member.git, "checkout", "-q", member.branch)
    base = _git(member.git, "rev-parse", "HEAD").stdout.strip()
    _git(member.git, "checkout", "-qb", "story-side")
    (member.git / "kept.txt").write_text("the story's work\n", encoding="utf-8")
    _git(member.git, "add", "kept.txt")
    _git(member.git, "commit", "-qm", "S-3.01: the story's work")
    head = _git(member.git, "rev-parse", "HEAD").stdout.strip()
    _git(member.git, "checkout", "-q", member.branch)
    (member.git / "moved.txt").write_text("the target's line\n", encoding="utf-8")
    _git(member.git, "add", "moved.txt")
    _git(member.git, "commit", "-qm", "the target's line")
    fetched = _git(member.git, "rev-parse", "HEAD").stdout.strip()

    _write_story(hub, "S-1.01", "the kept story", cycle, repo="api")

    def mutate(record):
        delivery = record.setdefault("delivery", {})
        delivery.update({"pushed": head, "base": base})
        delivery.pop("hand_commits", None)

    closure_update(hub, cycle, "story", "S-1.01", mutate)
    spec = {"head": head, "base": base, "target": member.branch,
            "worktree": str(member.git), "cycle": cycle}
    ctx = fx.job_context(hub, "S-1.01", "r-1")
    # the member rides on the detached worktree's call: the rebase runs in
    # the member's repository, registered under its own (the drop of the
    # keyword is this test's break)
    seen: dict = {}
    real_detached = WT.detached

    def spying(root, commit, name, repo="", **kw):
        seen["repo"] = repo
        return real_detached(root, commit, name, repo=repo, **kw)

    monkeypatch.setattr(WT, "detached", spying)
    kept = pr_mod._rebase_kept(ctx, hub, "S-1.01", spec, member.config,
                               Path(member.git), base, head, fetched, head,
                               home=member, repo="api")
    assert seen.get("repo") == "api", seen
    assert kept is not None, kept
    rebased, h_prime = kept
    assert rebased["from"] == head and rebased["onto"] == fetched, rebased
    assert h_prime and h_prime != head, rebased


def test_updated_rebases_kept_in_the_member(tmp_path, monkeypatch):
    """WR-hub-deliver-8: the update row of the pr delivery reaches the kept
    rebase through ``pr._updated`` and threads the member there — the
    detached worktree of the rebase opens with ``repo='api'``, the product
    call's own keyword."""
    from tests.unit import delivery_fixtures as fx
    from tests.unit.hub_run_project import _git
    from vsdd.delivery import pr as pr_mod
    from vsdd.delivery import remote as remote_mod
    from vsdd.state import worktrees as WT
    from vsdd.state.cycles import closure_update
    from vsdd.state.hub import site

    hub, cycle = release_hub(tmp_path)
    member = site(hub, "api")
    _git(member.git, "checkout", "-q", member.branch)
    base = _git(member.git, "rev-parse", "HEAD").stdout.strip()
    _git(member.git, "checkout", "-qb", "story-side")
    (member.git / "kept.txt").write_text("the story's work\n", encoding="utf-8")
    _git(member.git, "add", "kept.txt")
    _git(member.git, "commit", "-qm", "S-1.01: the story's work")
    head = _git(member.git, "rev-parse", "HEAD").stdout.strip()
    _git(member.git, "checkout", "-q", member.branch)
    (member.git / "moved.txt").write_text("the target's line\n", encoding="utf-8")
    _git(member.git, "add", "moved.txt")
    _git(member.git, "commit", "-qm", "the target's line")
    fetched = _git(member.git, "rev-parse", "HEAD").stdout.strip()

    _write_story(hub, "S-1.01", "the kept story", cycle, repo="api")

    def mutate(record):
        delivery = record.setdefault("delivery", {})
        delivery.update({"pushed": head, "base": base})
        delivery.pop("hand_commits", None)

    closure_update(hub, cycle, "story", "S-1.01", mutate)
    tree = member.git.parent / "S-1.01-tree"
    _git(member.git, "worktree", "add", "-q", "--detach", str(tree), head)
    spec = {"head": head, "base": base, "target": member.branch,
            "worktree": str(tree), "cycle": cycle}
    ctx = fx.job_context(hub, "S-1.01", "r-1")

    class Pull:
        mergeable = "conflicting"

    monkeypatch.setattr(pr_mod.host, "read", lambda *a, **k: Pull())
    monkeypatch.setattr(remote_mod, "fetch", lambda *a, **k: fetched)
    monkeypatch.setattr(pr_mod, "_run_build", lambda *a, **k: "")
    monkeypatch.setattr(pr_mod, "_update_push", lambda *a, **k: None)

    seen: dict = {}
    real_detached = WT.detached

    def spying(root, commit, name, repo="", **kw):
        seen["repo"] = repo
        return real_detached(root, commit, name, repo=repo, **kw)

    monkeypatch.setattr(WT, "detached", spying)
    answer = pr_mod._updated(ctx, hub, "S-1.01", "r-1", spec, member.config,
                             object(), "api", "story/S-1.01", member.branch,
                             tree, head, base, 1, "https://pr/1",
                             home=member, member="api")
    assert seen.get("repo") == "api", seen
    assert answer is None, answer
    closure = pr_mod._closure_delivery(hub, "S-1.01")
    rebased = closure.get("rebased") or {}
    assert rebased.get("from") == head and rebased.get("onto") == fetched, closure
    assert rebased.get("built") is True, closure





def test_run_build_takes_the_members_configuration(tmp_path, monkeypatch):
    """WR-hub-deliver-8: the build a kept rebase owes runs with the member's
    own configuration — the ``config`` keyword is part of the seam."""
    from tests.unit.hub_run_project import SESSION, _git
    from vsdd.delivery import pr as pr_mod
    from vsdd.state.hub import site

    hub = make(tmp_path)
    member = site(hub, "api")
    _git(member.git, "checkout", "-qB", member.branch)
    (member.git / "build-marker.txt").write_text("marker\n", encoding="utf-8")
    tree = tmp_path / "build-tree"
    tree.mkdir()
    from tests.unit import delivery_fixtures as fx

    ctx = fx.job_context(hub, "S-9.01", "r-1", session=SESSION)
    failure = pr_mod._run_build(ctx, tree, config=member.config)
    assert failure == "", failure
    del monkeypatch
