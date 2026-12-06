"""The slice findings of the delivery (plan delivery-pr.md 6; ``tx``):
P3REQ-03's ``ci_required``, S4R-delivery-15's conflict files, S4R-delivery-C1-2's
event once, and E2RUN-5's event for a delivery with no session."""

from __future__ import annotations

import subprocess

import pytest

from tests.doubles.gh import control
from tests.unit import delivery_fixtures as fx
from tests.unit import delivery_pr_fixtures as fp
from tests.unit import _repo
from vsdd.delivery import checks


def _closure_with_merge(world, cycle: str, story: str, merged: str) -> None:
    from vsdd.state.cycles import closure_update

    def mutate(record):
        delivery = record.setdefault("delivery", {})
        delivery["merged_sha"] = merged

    closure_update(world, cycle, "story", story, mutate)


def _frontmatter_set(root, story: str, key: str, value: str) -> None:
    """Set or add a frontmatter key of the story file, adding the key when it
    is absent."""
    path = root / ".factory" / "stories" / "E-9" / f"{story}.md"
    lines = path.read_text(encoding="utf-8").splitlines()
    out = []
    done = False
    for line in lines:
        if line.startswith(f"{key}:"):
            out.append(f"{key}: {value}")
            done = True
        else:
            out.append(line)
    if not done:
        closer = out.index("---", 1)
        out.insert(closer, f"{key}: {value}")
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


def test_ci_required(tmp_path, monkeypatch):
    """D9 by hand (P3REQ-03, P11): required; none with nothing delivered; a
    delivered ``ci`` chore; one not delivered; a chore of another method; a
    feature; an unreadable story file."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    story = world.story

    config = _config(world.root)
    assert checks.ci_required(world.root, config) is True  # delivery.ci = required

    _repo.set_keys(world.root, "delivery", ci="none")
    config = _config(world.root)
    assert checks.ci_required(world.root, config) is False  # nothing delivered

    # a chore with impl_method ci that no delivery has finished: false until
    # one has a merged delivery (D9's rule counts delivered stories)
    fx.set_kind(world.root, story, "chore")
    _frontmatter_set(world.root, story, "impl_method", "ci")
    assert checks.ci_required(world.root, config) is False

    # a delivered story of any cycle: the fixture's feature, not a ci chore.
    # The merge below delivers this ci chore too, so the method goes back
    _closure_with_merge(world.root, world.cycle, story, "a" * 40)
    _frontmatter_set(world.root, story, "impl_method", "repo-setup")
    assert checks.ci_required(world.root, config) is False

    # a chore with impl_method ci: ci_required is true
    _frontmatter_set(world.root, story, "impl_method", "ci")
    assert checks.ci_required(world.root, config) is True

    # a chore of another method
    _frontmatter_set(world.root, story, "impl_method", "repo-setup")
    assert checks.ci_required(world.root, config) is False

    # back to a ci chore, the story file gone: it counts as one
    _frontmatter_set(world.root, story, "impl_method", "ci")
    story_file = world.root / ".factory" / "stories" / "E-9" / f"{story}.md"
    keep = story_file.read_text(encoding="utf-8")
    story_file.unlink()
    try:
        assert checks.ci_required(world.root, config) is True
    finally:
        story_file.write_text(keep, encoding="utf-8")


def _config(root):
    from vsdd.config import load

    return load(root / ".factory" / "factory.toml")


def test_conflict_files(tmp_path, monkeypatch):
    """S4R-delivery-15: the conflict names the files of the merge the tool
    made and threw away, never the branch's head now."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    fx.commit_on_target(world.root, "src/module.py", "\ntarget change\n", "target side")
    _git(world, "push", "-q", "up", "develop")
    # hand_commits stands, so the rebase form is not tried: the merge form
    # brings the target in and conflicts
    subprocess.run(["git", "commit", "--allow-empty", "-qm", "another"], cwd=world.tree,
                   check=True)
    from vsdd.state.cycles import closure_update

    closure_update(world.root, world.cycle, "story", world.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"hand_commits": [{"commit": "a" * 40, "author": "Te Ammate <t@example.com>"}]}))
    fp.red_by_patch(monkeypatch)
    control.set_checks(world.state_dir, {"1": [fp.one_check("pass")]})

    out = fp.work(world.root, run=world.run)
    assert out["state"] == "conflict", out["error"]
    assert "src/module.py" in out["changed_files"]


def test_resumed_event_carries_the_link(tmp_path, monkeypatch):
    """A kill between the merged record and the event: the resumption's
    ``pr.merged`` carries the link the record kept (5.2)."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    control.set_checks(world.state_dir, {"1": [fp.one_check("pass")]})

    from vsdd.delivery import deliver

    real = deliver._events_and_flush
    fired = {"n": 0}

    def die_after_record(ctx, root, story, branch, new, url=""):
        if fired["n"] == 0:
            fired["n"] += 1
            raise RuntimeError("killed after the record")
        return real(ctx, root, story, branch, new, url=url)

    monkeypatch.setattr(deliver, "_events_and_flush", die_after_record)
    with pytest.raises(RuntimeError):
        fp.work(world.root, run=world.run)
    out = fp.work(world.root, run=world.run)
    assert out["state"] == "merged", out["error"]
    merged = [one for one in fp.event_log(world.root) if one["type"] == "pr.merged"]
    assert len(merged) == 1
    assert merged[0]["url"] == fp.pull_link(1)


def test_trailer_event_once(tmp_path, monkeypatch):
    """S4R-delivery-C1-2: the event is written once for the link; a kill
    after the create is repaired by the adoption, which adds no second
    ``pr.created`` (and E2RUN-5: whoever calls it, one ``pr.merged``)."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    control.set_checks(world.state_dir, {"1": [fp.one_check("pass")]})

    from vsdd.delivery import pr

    def raiser(name):
        if name == "created":
            raise RuntimeError("killed after the create")

    monkeypatch.setattr(pr.local, "_point", raiser)
    with pytest.raises(RuntimeError):
        fp.work(world.root, run=world.run)
    monkeypatch.setattr(pr.local, "_point", lambda name: None)
    out = fp.work(world.root, run=world.run)
    assert out["state"] == "merged", out["error"]
    created = [one for one in fp.event_log(world.root) if one["type"] == "pr.created"]
    assert len(created) == 1
    merged = [one for one in fp.event_log(world.root) if one["type"] == "pr.merged"]
    assert len(merged) == 1
    assert merged[0]["head"] == out["merged_sha"]


def test_no_session_writes_the_event(tmp_path, monkeypatch):
    """E2RUN-5: a delivery run with no caller marker and no session leaves
    exactly one ``pr.merged`` line naming the merged commit."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    control.set_checks(world.state_dir, {"1": [fp.one_check("pass")]})
    out = fp.work(world.root, run=world.run, session="")
    assert out["state"] == "merged", out["error"]
    merged = [one for one in fp.event_log(world.root) if one["type"] == "pr.merged"]
    assert len(merged) == 1
    assert merged[0]["head"] == out["merged_sha"]
    assert merged[0]["session_id"] == "terminal"


def test_ci_required_counts_closed_cycles(tmp_path, monkeypatch):
    """D9 (WR-delivery-pr-7): a delivered ci chore counts from every cycle —
    closed cycles and ``_standing`` too, not the open cycle alone. The
    closure is moved out of the open cycle, so each assertion holds only
    when the closed cycle it sits in is walked."""
    import json
    import shutil

    from vsdd.state.cycles import cycles_dir

    world = fp.deliverable_pr(tmp_path, monkeypatch)
    story = world.story
    _repo.set_keys(world.root, "delivery", ci="none")
    fx.set_kind(world.root, story, "chore")
    _frontmatter_set(world.root, story, "impl_method", "ci")
    _closure_with_merge(world.root, world.cycle, story, "a" * 40)
    config = _config(world.root)
    assert checks.ci_required(world.root, config) is True

    directory = cycles_dir(world.root)
    current = directory / world.cycle / "units" / f"story.{story}.json"

    def move_closure(name: str) -> None:
        """Move the closure into ``name`` alone, a closed cycle: its
        ``closed`` carries the close date, as the schema types it."""
        nonlocal current
        units = directory / name / "units"
        units.mkdir(parents=True, exist_ok=True)
        shutil.move(current, units / f"story.{story}.json")
        current = units / f"story.{story}.json"
        cycle_record = json.loads((directory / world.cycle / "cycle.json")
                                  .read_text(encoding="utf-8"))
        cycle_record["id"] = name
        cycle_record["closed"] = "2026-11-01T00:00:00Z"
        (directory / name / "cycle.json").write_text(
            json.dumps(cycle_record, sort_keys=True, indent=1), encoding="utf-8")

    # a closed cycle holds the delivered ci chore alone: a walk that skips
    # closed cycles finds nothing
    move_closure("C-2")
    assert checks.ci_required(world.root, config) is True

    # ``_standing`` alone: a walk that skips it finds nothing
    move_closure("_standing")
    assert checks.ci_required(world.root, config) is True


def test_conflict_files_hold_the_read_target(tmp_path, monkeypatch):
    """S4R-delivery-15 (b) in local mode (WR-delivery-pr-8): the conflict's
    files range against ``old``, the head the delivery read — a person's
    commit landing after the read is not listed."""
    from vsdd.delivery import local

    ns = fx.deliverable(tmp_path)
    # a person's change on the target the story also makes: the merge conflicts
    fx.commit_on_target(ns.root, "src/module.py", "\ntarget change\n", "target side")
    real_merge_in = local.merge_in
    landed = {"done": False}

    def sneaky(ctx, tree, old, story, title):
        if not landed["done"]:
            landed["done"] = True
            # a person's commit lands after ``old`` was read
            fx.commit_on_target(ns.root, "docs/late.md", "late\n", "a late commit")
        return real_merge_in(ctx, tree, old, story, title)

    monkeypatch.setattr(local, "merge_in", sneaky)
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "conflict", out["error"]
    assert "src/module.py" in out["changed_files"]
    assert "docs/late.md" not in out["changed_files"], out["changed_files"]


def test_trailer_route_event_carries_the_branch(tmp_path, monkeypatch):
    """S4R-delivery-C1-2's second route (WR-delivery-pr-8): the empty merge
    whose trailer commit carries the story's whole tree writes no intent; a
    kill before the event leaves the branch to ``delivery.branch``, which
    the resumption's ``pr.merged`` carries."""
    import subprocess

    from vsdd.delivery import deliver, local

    ns = fx.deliverable(tmp_path)
    # the target carries the story's whole tree, in a commit with the
    # trailer: the squash merge of the story is then empty
    for rel in ("src/module.py", "src/extra.py"):
        content = subprocess.run(
            ["git", "show", f"story/{ns.story}:{rel}"],
            cwd=ns.root, capture_output=True, text=True, check=True).stdout
        path = ns.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=ns.root, check=True)
    subprocess.run(["git", "commit", "-qm",
                    f"{ns.story}: the story\n\nFactory-Story: {ns.story}\n"],
                   cwd=ns.root, check=True)

    real = deliver._events_and_flush
    fired = {"n": 0}

    def die_after_record(ctx, root, story, branch, new, url=""):
        if fired["n"] == 0:
            fired["n"] += 1
            raise RuntimeError("killed after the record")
        return real(ctx, root, story, branch, new, url=url)

    monkeypatch.setattr(deliver, "_events_and_flush", die_after_record)
    with pytest.raises(RuntimeError):
        fp.work(ns.root, run=ns.run)
    # the ordinary route wrote no intent: the branch is delivery.branch's
    assert local.read_intent(ns.root, ns.story) is None
    out = fp.work(ns.root, run=ns.run)
    assert out["state"] == "merged", out["error"]
    merged = [one for one in fp.event_log(ns.root) if one["type"] == "pr.merged"]
    assert len(merged) == 1
    # the branch is the target, read from ``delivery.branch`` with no intent
    assert merged[0]["branch"] == "develop", merged[0]



def _git(world, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=world.root, capture_output=True, text=True)
    if done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)}: {done.stderr}")
    return done.stdout
