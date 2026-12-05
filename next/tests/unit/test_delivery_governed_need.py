"""The measured need of a delivery (plan widen/wave-3/delivery-governed.md
3.1 to 3.3, D1 to D3, 5.1; tests ``gn``). Every wait or refusal is first run
to ``merged`` with its reason absent — the deliverable fixture is that run.
"""

from __future__ import annotations


import pytest

from tests.unit import delivery_governed_fixtures as gf
from tests.unit import delivery_fixtures as fx
from tests.unit import story_progress
from tests.unit._repo import set_keys

STORY = fx.STORY
CYCLE = fx.CYCLE


def _schema_problems(out: dict) -> list:
    from vsdd.schema import validate
    from vsdd.state.store import _registry, schema_of

    return validate(out, schema_of("delivery-data"), _registry())


def _closure_keys(root, story: str = STORY) -> dict:
    delivery = (fx.closure_of(root, story).get("delivery") or {})
    return delivery


# ----------------------------------------------------------------- gn::worked ---


def test_worked_the_hand_table(tmp_path):
    """The table of plan section 7, by hand from D15's sentence and the
    ``merge`` row of decision-kinds.toml."""
    # 1: merge = auto, source and tests only -> merged
    ns = fx.deliverable(tmp_path)
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "merged"

    # 2: merge = human; approved for this patch; one more commit
    ns = fx.deliverable(tmp_path / "w2")
    set_keys(ns.root, "delivery", merge="human")
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "awaiting_merge" and out["ok"] and out["needs_person"] == "configured"
    assert out["error"] == ""
    assert 'delivery.merge = "human"' in out["detail"]
    record = _closure_keys(ns.root)
    assert record["state"] == "awaiting_merge" and record["patch_id"]
    mark = record["patch_id"]
    gf.decide_merge(ns.root, STORY, digest=mark)
    fx.refresh(ns.root, STORY)
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "merged"

    # one more commit after the wait: the approval of the old patch answers
    # nothing, and the detail says so
    ns = fx.deliverable(tmp_path / "w2b")
    set_keys(ns.root, "delivery", merge="human")
    assert fx.work(ns.root, run=ns.run)["state"] == "awaiting_merge"
    old = _closure_keys(ns.root)["patch_id"]
    fx.commit_story_change(ns.root, STORY)
    fx.refresh(ns.root, STORY)
    gf.decide_merge(ns.root, STORY, digest=old)
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "awaiting_merge"  # the approval was of the last patch
    assert "approved for another patch" in out["detail"]

    # 3: a protected path each; a protected file deleted
    ns = fx.deliverable(tmp_path / "w3")
    gf.worktree_write(ns.root, ".github/workflows/ci.yml", "ci: x\n")
    fx.refresh(ns.root, STORY)
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "awaiting_merge" and out["needs_person"] == "protected_path"
    assert "protected path .github/workflows/ci.yml" in out["detail"]

    ns = fx.deliverable(tmp_path / "w3b")
    tree = fx.story_tree(ns.root, STORY)
    (tree / "CHANGELOG.md").write_text("# changed\n", encoding="utf-8")
    fx._git(tree, "add", "-A")
    fx._git(tree, "commit", "-qm", "the changelog")
    fx.refresh(ns.root, STORY)
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "awaiting_merge" and out["needs_person"] == "protected_path"

    ns = fx.deliverable(tmp_path / "w3c")
    gf.worktree_write(ns.root, ".env.production", "X=1\n")
    fx.refresh(ns.root, STORY)
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "awaiting_merge" and out["needs_person"] == "protected_path"

    # 4: requests>=2.31 added: unlisted; listed so; listed *; listed >=2.30
    ns = fx.deliverable(tmp_path / "w4")
    gf.worktree_write(ns.root, "requirements.txt", "requests>=2.31\n")
    fx.refresh(ns.root, STORY)
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "awaiting_merge" and out["needs_person"] == "dependency"
    assert "dependency pypi:requests >=2.31" in out["detail"]
    record = _closure_keys(ns.root)
    assert record["dependencies"] == ["pypi:requests >=2.31"]

    ns = fx.deliverable(tmp_path / "w4b")
    gf.dependencies_toml(ns.root, [{"ecosystem": "pypi", "name": "requests",
                                    "version": ">=2.31"}])
    gf.worktree_write(ns.root, "requirements.txt", "requests>=2.31\n")
    fx.refresh(ns.root, STORY)
    assert fx.work(ns.root, run=ns.run)["state"] == "merged"

    ns = fx.deliverable(tmp_path / "w4c")
    gf.dependencies_toml(ns.root, [{"ecosystem": "pypi", "name": "requests",
                                    "version": "*"}])
    gf.worktree_write(ns.root, "requirements.txt", "requests>=2.31\n")
    fx.refresh(ns.root, STORY)
    assert fx.work(ns.root, run=ns.run)["state"] == "merged"

    ns = fx.deliverable(tmp_path / "w4d")
    gf.dependencies_toml(ns.root, [{"ecosystem": "pypi", "name": "requests",
                                    "version": ">=2.30"}])
    gf.worktree_write(ns.root, "requirements.txt", "requests>=2.31\n")
    fx.refresh(ns.root, STORY)
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "awaiting_merge"  # beyond is equality of text (D5)

    # 5: the entry in an approved merge record; settled after, before, equal
    ns = fx.deliverable(tmp_path / "w5")
    from vsdd.state.decisions import decision_open, settle_decision

    decision_open(ns.root, cycle=CYCLE, kind="spec", packet="# s")
    settle_decision(ns.root, f"spec@{CYCLE}", "approve", [], "", story_progress.SESSION,
                    now="2000-01-01T00:00:00Z")
    decision_open(ns.root, cycle=CYCLE, kind="merge", subject=STORY,
                  dependencies=["pypi:requests >=2.31"], packet="# m")
    settle_decision(ns.root, f"merge.{STORY}@{CYCLE}", "approve", [], "",
                    story_progress.SESSION, now="2000-01-01T00:00:05Z")
    gf.worktree_write(ns.root, "requirements.txt", "requests>=2.31\n")
    fx.refresh(ns.root, STORY)
    assert fx.work(ns.root, run=ns.run)["state"] == "merged"

    # before the newest approved spec: the entry is not read (row 5's before)
    # opened before the approval: the spec then in force is the empty link
    # (T-ORDER: the merge carries the link of the spec in force at its open)
    ns = fx.deliverable(tmp_path / "w5b")
    decision_open(ns.root, cycle=CYCLE, kind="spec", packet="# s")
    decision_open(ns.root, cycle=CYCLE, kind="merge", subject=STORY,
                  dependencies=["pypi:early >=1.0"], packet="# m")
    settle_decision(ns.root, f"merge.{STORY}@{CYCLE}", "approve", [], "",
                    story_progress.SESSION, now="2000-01-01T00:00:00Z")
    settle_decision(ns.root, f"spec@{CYCLE}", "approve", [], "", story_progress.SESSION,
                    now="2000-01-01T00:00:05Z")
    gf.worktree_write(ns.root, "requirements.txt", "early>=1.0\n")
    fx.refresh(ns.root, STORY)
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "awaiting_merge", out
    assert "dependency pypi:early >=1.0" in out["detail"]

    # settled in the same second as the spec, which approved it: not read
    # (the merge opened before the approval carries the empty link; D33-7: M3)
    ns = fx.deliverable(tmp_path / "w5c")
    decision_open(ns.root, cycle=CYCLE, kind="spec", packet="# s")
    decision_open(ns.root, cycle=CYCLE, kind="merge", subject=STORY,
                  dependencies=["pypi:same-second >=1.0"], packet="# m")
    settle_decision(ns.root, f"merge.{STORY}@{CYCLE}", "approve", [], "",
                    story_progress.SESSION, now="2000-01-01T00:00:05Z")
    settle_decision(ns.root, f"spec@{CYCLE}", "approve", [], "", story_progress.SESSION,
                    now="2000-01-01T00:00:05Z")
    gf.worktree_write(ns.root, "requirements.txt", "same-second>=1.0\n")
    fx.refresh(ns.root, STORY)
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "awaiting_merge", out
    assert "dependency pypi:same-second >=1.0" in out["detail"]

    # 6: dependency_changes = auto; a removal; uv.lock alone; a script added
    ns = fx.deliverable(tmp_path / "w6")
    set_keys(ns.root, "delivery", dependency_changes="auto")
    gf.worktree_write(ns.root, "requirements.txt", "requests>=2.31\n")
    fx.refresh(ns.root, STORY)
    assert fx.work(ns.root, run=ns.run)["state"] == "merged"

    ns = fx.deliverable(tmp_path / "w6b")
    gf.worktree_write(ns.root, "requirements.txt", "somepackage>=1\n")
    fx.refresh(ns.root, STORY)
    gf.worktree_write(ns.root, "requirements.txt", "")
    fx.refresh(ns.root, STORY)
    assert fx.work(ns.root, run=ns.run)["state"] == "merged"  # a removal is no change

    ns = fx.deliverable(tmp_path / "w6c")
    set_keys(ns.root, "paths", manifests=["uv.lock"])
    gf.worktree_write(ns.root, "uv.lock", "lock = 1\n")
    fx.refresh(ns.root, STORY)
    assert fx.work(ns.root, run=ns.run)["state"] == "merged"  # a lock file is skipped

    ns = fx.deliverable(tmp_path / "w6d")
    gf.worktree_write(ns.root, "package.json",
                      '{"scripts": {"build": "tsc"}, "name": "x"}')
    fx.refresh(ns.root, STORY)
    assert fx.work(ns.root, run=ns.run)["state"] == "merged"  # scripts passes unread

    # 7: overrides added to package.json: waits, not read
    ns = fx.deliverable(tmp_path / "w7")
    gf.worktree_write(ns.root, "package.json", '{"overrides": {"react": "1.0"}}')
    fx.refresh(ns.root, STORY)
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "awaiting_merge"
    assert "package.json is not read as a manifest" in out["detail"]

    # 8: a protected path and an unlisted entry; approved, the entry in the
    # record: waits, protected_path, both named; merged
    ns = fx.deliverable(tmp_path / "w8")
    gf.worktree_write(ns.root, ".github/workflows/ci.yml", "ci: x\n")
    gf.worktree_write(ns.root, "requirements.txt", "requests>=2.31\n")
    fx.refresh(ns.root, STORY)
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "awaiting_merge" and out["needs_person"] == "protected_path"
    assert "protected path .github/workflows/ci.yml" in out["detail"]
    assert "dependency pypi:requests >=2.31" in out["detail"]
    gf.decide_merge(ns.root, STORY, digest=_closure_keys(ns.root)["patch_id"],
                    dependencies=["pypi:requests >=2.31"])
    fx.refresh(ns.root, STORY)
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "merged", out

    # a wheel line is outside the requirements grammar: the story waits
    ns = fx.deliverable(tmp_path / "wheel")
    gf.worktree_write(ns.root, "requirements.txt", "requests>=2.31\n")
    fx.refresh(ns.root, STORY)
    gf.worktree_write(ns.root, "requirements.txt",
                      "requests>=2.31\n./vendor/x.whl\n")
    fx.refresh(ns.root, STORY)
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "awaiting_merge", out
    assert "requirements.txt is not read as a manifest" in out["detail"]

    # 9: 0, 1, 20, 21 new entries
    counts = [(0, 0), (1, 1), (20, 20), (21, 20)]
    for index, (entries, listed) in enumerate(counts):
        ns = fx.deliverable(tmp_path / f"w9{index}")
        if entries:
            text = "\n".join(f"dep{i}==1.0" for i in range(entries))
            gf.worktree_write(ns.root, "requirements.txt", text + "\n")
        fx.refresh(ns.root, STORY)
        out = fx.work(ns.root, run=ns.run)
        record = _closure_keys(ns.root)
        if entries == 0:
            assert out["state"] == "merged"
            continue
        assert out["state"] == "awaiting_merge", (entries, out)
        assert len(record["dependencies"]) == listed, entries
        if entries == 21:
            assert out["state"] == "awaiting_merge"  # the change is bound (D1)


def test_worked_row_9b_bound_but_listed_waits(tmp_path):
    """Row 9b (D1, WR-delivery-governed-9): 21 entries the approved list
    holds with ``*`` wait all the same — a bound change is a person's,
    whoever lists it. The break is ``bound = False``."""
    ns = fx.deliverable(tmp_path / "w9b")
    gf.dependencies_toml(ns.root, [
        {"ecosystem": "pypi", "name": f"dep{i}", "version": "*"} for i in range(21)
    ])
    gf.worktree_write(ns.root, "requirements.txt",
                      "".join(f"dep{i}==1.0\n" for i in range(21)))
    fx.refresh(ns.root, STORY)
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "awaiting_merge", out
    assert out["needs_person"] == "dependency"
    assert "dependency pypi:dep0 ==1.0" in out["detail"]
    record = _closure_keys(ns.root)
    assert len(record["dependencies"]) == 20  # the listed texts, capped


def test_two_unlisted_entries_one_reason(tmp_path):
    """3.6 (WR-delivery-governed-16): two unlisted entries are one reason
    with the entry texts joined by `, ` — never a reason each."""
    ns = fx.deliverable(tmp_path)
    gf.worktree_write(ns.root, "requirements.txt", "alpha>=1\nzeta>=2\n")
    fx.refresh(ns.root, STORY)
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "awaiting_merge" and out["needs_person"] == "dependency"
    assert "dependency pypi:alpha >=1, pypi:zeta >=2" in out["detail"]
    assert out["detail"].count("dependency ") == 1


# --------------------------------------------------------------- the paths ---


def test_path_table(tmp_path, monkeypatch):
    """3.1 and 3.2 on each path, against the schemas."""
    ns = fx.deliverable(tmp_path)
    set_keys(ns.root, "delivery", merge="human")
    out = fx.work(ns.root, run=ns.run)
    assert not _schema_problems(out), _schema_problems(out)
    delivery = _closure_keys(ns.root)
    for key in ("state", "needs_person", "detail", "run", "at", "head", "patch_id",
                "dependencies", "pr"):
        assert key in delivery, key
    assert delivery["needs_person"] == "configured"
    assert delivery["pr"] == ""

    # the merged path's closure keys stand (3.2's consumed reading)
    gf.decide_merge(ns.root, STORY, digest=_closure_keys(ns.root)["patch_id"])
    fx.refresh(ns.root, STORY)
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "merged"
    assert not _schema_problems(out)

    # the refused path: a descoped story
    ns = fx.deliverable(tmp_path / "descoped")
    gf.decide_merge(ns.root, STORY, choice="reject")
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "refused" and not out["ok"]
    assert not _schema_problems(out)
    assert out["needs_person"] == ""  # 3.7: no refused answer carries needs_person


# ------------------------------------------------------------ refusals, waits ---


def test_rejected_descopes(tmp_path):
    """11b: the story's ``merge`` decision stored rejected."""
    ns = fx.deliverable(tmp_path)
    gf.decide_merge(ns.root, STORY, choice="reject")
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "refused"
    assert out["error"] == f"{STORY} was descoped by decision merge.{STORY}: it is not delivered"


def test_undecided_waits_again(tmp_path):
    """1.3: undecided, the next delivery waits again."""
    ns = fx.deliverable(tmp_path)
    set_keys(ns.root, "delivery", merge="human")
    assert fx.work(ns.root, run=ns.run)["state"] == "awaiting_merge"
    fx.refresh(ns.root, STORY)
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "awaiting_merge" and out["ok"]


def test_unlisted_never_an_empty_list(tmp_path):
    """11a, 5.1 (gn::unlisted): a file list git cannot give is 11a, never an
    empty list."""
    from vsdd.delivery import governed

    ns = fx.deliverable(tmp_path)
    config = ns and __import__("vsdd.config", fromlist=["load"]).load(
        ns.root / ".factory" / "factory.toml")
    need = governed.measure(ns.root, config, story=STORY, cycle=CYCLE,
                            tree=ns.tree, base=ns.base, head="0" * 40,
                            against="refs/heads/develop", target="develop")
    assert need.refusal is not None
    assert "cannot be listed" in need.refusal["error"]
    assert "bad object" in need.refusal["error"]  # git's last line is quoted
    assert need.refusal["state"] == "refused" and need.refusal["ok"] is False


def test_unlisted_quotes_the_merge_base_failure(tmp_path):
    """11a (WR-delivery-governed-16): a head of unrelated history — no
    merge-base — quotes the merge-base command as the cause: the error ends
    with ``git merge-base <a> <b>``, never with ``:``. The break is
    ``last = ""`` in ``_unlisted``, which the diff's success hides in the
    bad-object case of ``test_unlisted_never_an_empty_list``."""
    import subprocess

    from vsdd.delivery import governed

    ns = fx.deliverable(tmp_path)
    env = {"HOME": str(tmp_path), "PATH": "/usr/bin:/bin",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t",
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t"}
    empty_tree = subprocess.run(["git", "-C", str(ns.root), "mktree"],
                                capture_output=True, text=True, check=True, env=env,
                                input="").stdout.strip()
    orphan = subprocess.run(
        ["git", "-C", str(ns.root), "commit-tree", empty_tree, "-m", "elsewhere"],
        capture_output=True, text=True, check=True, env=env,
        input="x\n").stdout.strip()
    config = __import__("vsdd.config", fromlist=["load"]).load(
        ns.root / ".factory" / "factory.toml")
    need = governed.measure(ns.root, config, story=STORY, cycle=CYCLE,
                            tree=ns.tree, base=ns.base, head=orphan,
                            against="refs/heads/develop", target="develop")
    assert need.refusal is not None
    resolved = subprocess.run(["git", "-C", str(ns.root), "rev-parse",
                               "refs/heads/develop"],
                              capture_output=True, text=True, check=True).stdout.strip()
    error = need.refusal["error"]
    assert error.endswith(f"git merge-base {resolved} {orphan}"), error


def test_corrupt_leaves_through_the_job_layer(tmp_path):
    """5.1 (gn::corrupt): a corrupt decision record is StoreCorrupt, the job
    layer's ``""`` row."""
    from vsdd.state.store import StoreCorrupt

    ns = fx.deliverable(tmp_path)
    gf.decide_merge(ns.root, STORY)
    from vsdd.state.decisions import _decision_path

    path = _decision_path(ns.root, CYCLE, f"merge.{STORY}")
    path.write_text("{ not json", encoding="utf-8")
    with pytest.raises(StoreCorrupt):
        fx.work(ns.root, run=ns.run)


def test_no_patch_id_answers_nothing(tmp_path):
    """D2, 5.1 (gn::no_patch_id): an empty patch id answers nothing — a
    bound need waits although a decision holds an empty digest."""
    from vsdd.delivery import governed

    ns = fx.deliverable(tmp_path)
    gf.decide_merge(ns.root, STORY, digest="")
    config = __import__("vsdd.config", fromlist=["load"]).load(
        ns.root / ".factory" / "factory.toml")
    set_keys(ns.root, "delivery", merge="human")
    config = __import__("vsdd.config", fromlist=["load"]).load(
        ns.root / ".factory" / "factory.toml")
    need = governed.measure(ns.root, config, story=STORY, cycle=CYCLE,
                            tree=ns.tree, base="", head=ns.head,
                            against="refs/heads/develop", target="develop")
    assert need.waits
    assert need.patch_id == ""


def test_hotfix_local_merges_onto_the_hotfix_branch_only(tmp_path):
    """1.4 row 5: local mode delivers to the hotfix branch and moves no
    other branch."""
    ns = fx.deliverable(tmp_path)
    _git = __import__("subprocess")
    from tests.unit import delivery_governed_fixtures as hooks

    develop_before = fx.target_head(ns.root)
    _tag_commit = _git.run(["git", "-C", str(ns.root), "rev-parse", "HEAD"],
                           capture_output=True, text=True).stdout.strip()
    _git.run(["git", "-C", str(ns.root), "tag", "v1.2.0", _tag_commit], check=True,
             capture_output=True, text=True)
    _git.run(["git", "-C", str(ns.root), "branch", "hotfix/1.2.1", _tag_commit], check=True,
             capture_output=True, text=True)
    hooks._set_hotfix_cycle(ns.root, "v1.2.0")
    # The story it delivers is a story of the hotfix cycle the fixture
    # opens (widen-survey-build-r4-C1-1, as test_hotfix_push_creates_
    # the_branch_once arranges its story): _follow moves the closure and
    # the run into that cycle, with the hotfix branch as the delivery's
    # target — the closed product cycle keeps its stale copy.
    hooks._follow(ns.root, STORY, ns.run)
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "merged"
    hotfix = _git.run(["git", "-C", str(ns.root), "rev-parse", "refs/heads/hotfix/1.2.1"],
                      capture_output=True, text=True).stdout.strip()
    assert hotfix != _tag_commit
    assert fx.target_head(ns.root) == develop_before  # develop moved not


def test_integration_is_ours_before_the_reset(tmp_path):
    """WB-gate-wave-6: a foreign worktree at ``.worktrees/_integration`` is
    refused with the gate's remedy line, never reset."""
    ns = fx.deliverable(tmp_path)
    from tests.unit.delivery_governed_fixtures import _git

    _git(ns.root, "worktree", "add", ".worktrees/_integration", "-b", "someones-branch")
    marker = ns.root / ".worktrees" / "_integration" / "someone-elses.txt"
    marker.write_text("hands off\n", encoding="utf-8")
    head = _git(ns.root, "rev-parse", "refs/heads/someones-branch").strip()
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "refused"
    assert ".worktrees/_integration is not the tool's worktree" in out["error"]
    assert _git(ns.root, "rev-parse", "refs/heads/someones-branch").strip() == head
    assert marker.read_text(encoding="utf-8") == "hands off\n"  # never reset


# ------------------------------------------------------------ the break guards ---


def test_changed_files_that_cannot_be_listed_are_never_no_files(monkeypatch, tmp_path):
    """The 11a guard: when git cannot list the changed files, the measure
    refuses — a restored ``... or []`` would read it as no file and merge."""
    from vsdd.delivery import governed
    from vsdd.state import verdicts

    ns = fx.deliverable(tmp_path)
    config = __import__("vsdd.config", fromlist=["load"]).load(
        ns.root / ".factory" / "factory.toml")

    def unusable(*args, **kw):
        return None

    monkeypatch.setattr(verdicts, "changed_files", unusable)
    need = governed.measure(ns.root, config, story=STORY, cycle=CYCLE,
                            tree=ns.tree, base=ns.base, head=ns.head,
                            against="refs/heads/develop", target="develop")
    assert need.refusal is not None
    assert "cannot be listed" in need.refusal["error"]


def test_an_open_merge_record_approves_nothing(tmp_path):
    """D4's guard: only ``approved`` merge decisions feed the list — an open
    one with dependencies approves nothing."""
    from vsdd.delivery import dependencies
    from vsdd.state.decisions import decision_open

    ns = fx.deliverable(tmp_path)
    decision_open(ns.root, cycle=CYCLE, kind="merge", subject=STORY,
                  dependencies=["pypi:open-door >=1.0"], packet="# m")
    approved = dependencies.approved(ns.root)
    assert not any(one.name == "open-door" for one in approved.entries)


def test_protected_file_deleted_waits(tmp_path):
    """Plan section 7, row 3's deletion: a protected file the story deletes
    is a changed file all the same (F3), and the wait names it."""
    ns = fx.deliverable(tmp_path)
    tree = fx.story_tree(ns.root, STORY)
    listed = [one for one in fx._git(
        tree, "ls-tree", "-z", "-r", "--name-only", "HEAD").split("\0") if one]
    victim = listed[0]
    gf.set_protected(ns.root, victim)
    (tree / victim).unlink()
    fx._git(tree, "add", "-A")
    fx._git(tree, "commit", "-qm", "the protected file deleted")
    fx.refresh(ns.root, STORY)
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "awaiting_merge", out
    assert out["needs_person"] == "protected_path"
    assert f"protected path {victim}" in out["detail"]
