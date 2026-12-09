"""ORCH-684, row 68: what the factory does with a story that has nothing to
change.

Way (b) is built: the delivery of a story whose branch holds no commit above
its base answers the true words and marks the closure's delivery record
``nothing_changed`` with the commit; the story's checkpoint opens one
``blocked.<story>`` decision at that run — the choices descope and direct,
its ``retry`` line naming the dead end it is — and does not open it again
over itself. Way (a), the delivery without a merge, is owed, not built: no
story is delivered, closed or counted without a merge, and a story whose
worktree holds uncommitted work, like one whose run ended early, goes by (b).

The second rider: the two chore methods tell a chore that finds nothing to
change to answer ``done`` and say so, never to invent a change.

The measure of term (1) of row 68's answer: the story review's coverage
entry records that a criterion was accounted for against the diff
(``checked``, ``not_checkable`` or ``skipped``, schemas
review-data.schema.json) and no verdict "met against the code at this
commit" — so (b) holds for every such story and (a) waits for that record.

The second pass (r2) measures here: the pull-request mode of the same story,
refused at the branch's emptiness before the push with the marker, no pull
request asked for, clean and with uncommitted work, and with a commit merged
unmarked as before; the empty merge of a branch that holds commits, marked
``nothing_to_merge`` with the head, its decision opened at the first
checkpoint with the ruling's words, a commit and its revert beside it, and
the change carried by the trailer adopted as before; the marked packet's
choices descope, direct, retry, and the head line naming descope and direct;
the choices to their ends through the real commands — a settled direct with
no commit in the run that follows, a settled direct with the work committed,
a settled descope and the two surveys behind it, a retry twice, the story
survey refused while the decision stands open — and the delivery of a run
that already ended, refused ``run_ended`` unmarked, a later run's checkpoint
opening nothing; and the two guards of the marker's reader, each reached.

The third pass (r3) takes the second pass's pre-merge measure out again: the
merge result is judged behind the merge, in the local delivery by the count's
gate alone, and in ``pr`` mode a commit and its revert is pushed and its pull
request merged as the base took the same delivery; everything else of the
second pass stands. The count's third answer is reached behind the merge — a
count that cannot be measured (a git fault, no range to read) asserts no
cause, and the marker waits on a measured count above zero; the pr story at
its base and the hotfix target keep their checks before any push, the hotfix
story now one of a hotfix cycle; and the round's break rows name each test
they turn.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

from tests.design import design_path
from tests.unit import delivery_fixtures as fx
from tests.unit import story_ready

STORY = fx.STORY
CYCLE = fx.CYCLE

#: The two chore methods' sentence (the second rider), byte for byte.
NOTHING_TO_CHANGE_SENTENCE = (
    "Where every listed item already stands and every configured command passes, "
    "change nothing: answer `done`, say in `summary` that nothing was left to "
    "change and at which commit, and never invent a change."
)


def _nothing_to_deliver(tmp_path) -> SimpleNamespace:
    """The delivery sample with no story change at all: the story worktree
    stands at its base, evidence and a converged verdict at that commit."""
    root = fx.story_ready.make_project(tmp_path, story=STORY, cycle=CYCLE)
    fx.set_kind(root, STORY, "feature")
    fx.set_demo_flag(root, STORY, False)
    fx.set_keys(root, "delivery", mode="local", merge_strategy="squash")
    fx.set_keys(root, "commands", build="", lint="", format_check="",
                ui_check="", docs_check="", test_report="junit:report.xml")
    run = fx.run_survey(root, STORY)
    tree = fx.story_tree(root)
    base = fx.base_of(root)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=tree,
                          capture_output=True, text=True, check=True).stdout.strip()
    assert head == base, "the fixture stands at the base: nothing above it"
    fx.evidence_at(root, STORY, kind="feature", demo=False,
                   head=head, base=base, tree=tree)
    return SimpleNamespace(root=root, run=run, story=STORY, tree=tree,
                           base=base, head=head, cycle=CYCLE)


def _deliver(ns) -> dict:
    return fx.work(ns.root, run=ns.run)


def _delivery_record(root) -> dict:
    from vsdd.state.cycles import closure_find

    return dict((closure_find(root, "story", STORY) or {}).get("delivery") or {})


def _assess(root, run: str) -> dict:
    from vsdd.state import unit_outcome

    return unit_outcome.assess(root, run=run, cycle=CYCLE, story=STORY)


def _opened_stamps(root) -> list[str]:
    from vsdd.state.decisions import decisions_list

    wanted = f"blocked.{STORY}"
    return [
        str(record.get("opened", ""))
        for qualified, record in decisions_list(root, cycle=CYCLE)
        if qualified.split("@", 1)[0] == wanted
    ]


def _opened_event_count(root) -> int:
    from vsdd.events import events_dir_for

    count = 0
    for day in sorted(events_dir_for(root).glob("*.jsonl")):
        for line in day.read_text(encoding="utf-8").splitlines():
            if '"decision.opened"' not in line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("type") == "decision.opened" and event.get("subject") == STORY:
                count += 1
    return count


# --------------------------------------------------- the delivery's true words ---


def test_a_story_with_nothing_to_change_is_refused_with_the_true_words(tmp_path):
    """The delivery of a story whose branch holds no commit above its base
    answers row 68's words and marks the record ``nothing_changed`` with the
    commit; nothing is merged and no story is delivered without a merge."""
    ns = _nothing_to_deliver(tmp_path)
    out = _deliver(ns)
    assert out["state"] == "refused"
    assert out["ok"] is False
    assert out["error"] == (
        f"{STORY} changed nothing: its criteria are met at {ns.head[:12]}, "
        "or its work was never committed"
    )
    delivery = _delivery_record(ns.root)
    assert delivery["state"] == "refused"
    assert delivery["run"] == ns.run
    assert delivery["nothing_changed"] == ns.head
    assert not delivery.get("merged_sha")


def test_row_13s_second_text_stays_for_a_branch_that_holds_commits():
    """The landed pin of the second text stands unchanged: a branch that
    holds a commit whose squash the target already holds is refused with
    ``has no changes against`` (tests/unit/test_delivery_local.py pins it
    whole; this reads the words' home once, so this file does not pass
    silently if the pin moves)."""
    import tests.unit.test_delivery_local as local

    source = Path(local.__file__).read_text(encoding="utf-8")
    assert "has no changes against" in source
    assert "test_empty_merge_without_trailer_refuses" in source


# ------------------------------------------------------ the checkpoint's row ---


def test_the_checkpoint_opens_one_decision_at_once_with_the_true_words(tmp_path):
    ns = _nothing_to_deliver(tmp_path)
    assert _deliver(ns)["state"] == "refused"
    assessed = _assess(ns.root, ns.run)
    decision = assessed["decision"]
    assert decision is not None
    assert decision["kind"] == "blocked"
    assert decision["id"] == f"blocked.{STORY}"
    assert decision["reason"] == "stuck"
    assert decision["summary"] == (
        f"{STORY} changed nothing: its criteria are met at {ns.head[:12]}, "
        "or its work was never committed"
    )
    assert decision["detail"]
    assert decision["nothing_changed"] == ns.head


def test_a_second_checkpoint_opens_it_not_again(tmp_path):
    """While ``blocked.<story>`` stands open a second checkpoint of the same
    run leaves the record, its opened stamp and its packet as first written,
    and writes no second ``decision.opened``."""
    ns = _nothing_to_deliver(tmp_path)
    assert _deliver(ns)["state"] == "refused"
    assessed = _assess(ns.root, ns.run)
    from vsdd.state import packets

    packets.open_decision(ns.root, cycle=CYCLE, story=STORY,
                          decision=assessed["decision"], run=ns.run)
    stamps = _opened_stamps(ns.root)
    assert stamps and len(stamps) == 1
    assert _opened_event_count(ns.root) == 1

    second = _assess(ns.root, ns.run)
    assert second["decision"] is None
    assert _opened_stamps(ns.root) == stamps
    assert _opened_event_count(ns.root) == 1


def test_a_later_run_that_has_not_reached_the_delivery_opens_nothing(tmp_path):
    """The row reads the delivery record of the checkpoint's own run: after
    the refusal, a later run that has not reached the delivery opens nothing
    from the older record."""
    ns = _nothing_to_deliver(tmp_path)
    assert _deliver(ns)["state"] == "refused"
    assert _assess(ns.root, ns.run)["decision"] is not None
    later = _assess(ns.root, ns.run + "-later")
    assert later["decision"] is None


def test_uncommitted_work_is_never_delivered_and_goes_by_b(tmp_path):
    """Term (4) and term (5): a story whose worktree holds uncommitted work
    — its work was never committed — is refused at the clean-worktree row
    and goes by (b): the record carries the marker at the commit the branch
    stands at, and the checkpoint opens the one criteria-are-met decision at
    once, while the packet's Delivery-said line keeps row 6's own words,
    naming the uncommitted files."""
    ns = _nothing_to_deliver(tmp_path)
    (ns.tree / "src" / "module.py").write_text("value = 999\n", encoding="utf-8")
    out = _deliver(ns)
    assert out["state"] == "refused"
    assert "uncommitted changes" in out["error"]
    delivery = _delivery_record(ns.root)
    assert delivery["state"] == "refused"
    assert delivery["nothing_changed"] == ns.head
    assert not delivery.get("merged_sha")
    decision = _assess(ns.root, ns.run)["decision"]
    assert decision is not None
    assert decision["id"] == f"blocked.{STORY}"
    assert decision["summary"] == (
        f"{STORY} changed nothing: its criteria are met at {ns.head[:12]}, "
        "or its work was never committed"
    )
    from vsdd.state.packets import render

    summary, packet = render("blocked", STORY, decision, root=ns.root)
    assert "Delivery said: uncommitted changes in" in packet


def test_the_marker_is_cleared_at_a_later_refusal(tmp_path):
    """The record carries one run's marker, never two: run 1 is refused with
    nothing to merge, then the branch gains a commit, a dirty file refuses
    run 2 at the clean-worktree row, and the record of run 2 holds no
    ``nothing_changed`` and opens no criteria-are-met decision."""
    ns = _nothing_to_deliver(tmp_path)
    assert _deliver(ns)["state"] == "refused"
    fx.commit_story_change(ns.root, STORY)  # the branch holds a commit now
    (ns.tree / "src" / "late.py").write_text("value = 7\n", encoding="utf-8")
    from vsdd.state.runs import run_open

    run_two = run_open(ns.root, workflow="story", cycle=CYCLE,
                       session=story_ready.SESSION, stories=[STORY])["id"]
    out = fx.work(ns.root, run=run_two)
    assert out["state"] == "refused"
    assert "uncommitted changes" in out["error"]
    delivery = _delivery_record(ns.root)
    assert delivery["run"] == run_two
    assert "nothing_changed" not in delivery
    assert _assess(ns.root, run_two)["decision"] is None


def test_a_merged_record_keeps_no_marker(tmp_path):
    """A refusal, then a commit and a merge: the merged record keeps no
    ``nothing_changed`` beside ``state`` ``merged``."""
    ns = _nothing_to_deliver(tmp_path)
    assert _deliver(ns)["state"] == "refused"
    head_two = fx.commit_story_change(ns.root, STORY)
    fx.evidence_at(ns.root, STORY, kind="feature", demo=False,
                   head=head_two, base=ns.base, tree=ns.tree)
    assert fx.work(ns.root, run=ns.run)["state"] == "merged"
    delivery = _delivery_record(ns.root)
    assert delivery["state"] == "merged"
    assert "nothing_changed" not in delivery


def test_a_settled_retry_asks_again(tmp_path):
    """Run 1's decision settled with ``retry``, run 2 refused again: the
    checkpoint opens ``blocked.<story>`` once more, with the true words — a
    settled decision is no wall of open status, and a repeated refusal asks
    nobody no more."""
    ns = _nothing_to_deliver(tmp_path)
    assert _deliver(ns)["state"] == "refused"
    from vsdd.state.checkpoint import apply_assessment
    from vsdd.state.decisions import settle_decision

    apply_assessment(ns.root, CYCLE, STORY, ns.run)  # opens it, points the closure at it
    settle_decision(ns.root, f"blocked.{STORY}@{CYCLE}", "retry", [], "",
                    story_ready.SESSION)
    assert _deliver(ns)["state"] == "refused"
    again = _assess(ns.root, ns.run)["decision"]
    assert again is not None
    assert again["id"] == f"blocked.{STORY}"
    assert again["summary"] == (
        f"{STORY} changed nothing: its criteria are met at {ns.head[:12]}, "
        "or its work was never committed"
    )


def test_the_row_counts_before_the_stuck_rule(tmp_path):
    """A runless run without a delivery, then a refused run: the decision
    carries the true words, not the stuck rule's ``2 runs without a stage
    entry`` — the row asks the person before the stuck rule counts."""
    ns = _nothing_to_deliver(tmp_path)
    assert _deliver(ns)["state"] == "refused"
    from vsdd.state.cycles import closure_update
    from vsdd.state.runs import run_open

    closure_update(ns.root, CYCLE, "story", STORY,
                   lambda record: record.pop("verdict", None))
    fx.drop_evidence(ns.root, STORY)  # no stage entries: the runs count as runless
    run_open(ns.root, workflow="story", cycle=CYCLE,
             session=story_ready.SESSION, stories=[STORY])
    decision = _assess(ns.root, ns.run)["decision"]
    assert decision is not None
    assert decision["summary"] == (
        f"{STORY} changed nothing: its criteria are met at {ns.head[:12]}, "
        "or its work was never committed"
    )
    assert "runs without a stage entry" not in decision["summary"]


def test_a_second_apply_keeps_the_open_decision_pointer(tmp_path):
    """A second checkpoint of the same run, the story holding a step record,
    keeps the closure's decision pointer on the open ``blocked.<story>`` and
    answers ``blocked``: the pointer is not cleared while the decision
    waits."""
    ns = _nothing_to_deliver(tmp_path)
    fx.store_pass(ns.root, STORY, ns.run, ns.head)
    assert _deliver(ns)["state"] == "refused"
    from vsdd.state.checkpoint import _status, apply_assessment
    from vsdd.state.cycles import closure_find

    changed, opened, _notes = apply_assessment(ns.root, CYCLE, STORY, ns.run)
    assert opened is not None
    assert opened["id"] == f"blocked.{STORY}"
    changed, opened, _notes = apply_assessment(ns.root, CYCLE, STORY, ns.run)
    assert opened is None  # the decision stands open; it is not opened again
    closure = closure_find(ns.root, "story", STORY)
    assert closure["decision"] == f"blocked.{STORY}"
    assert _status("", [STORY], [False], ns.root, CYCLE) == "blocked"


# ------------------------------------------------------------- the packet ---


def test_the_packets_choices_are_descope_and_direct_with_retry_named(tmp_path):
    """Row 68 names descope and direct; the decision keeps its ``retry``
    choice (the settle is unchanged) and its line names the dead end it is."""
    ns = _nothing_to_deliver(tmp_path)
    assert _deliver(ns)["state"] == "refused"
    decision = _assess(ns.root, ns.run)["decision"]
    from vsdd.state.packets import render

    summary, packet = render("blocked", STORY, decision, root=ns.root)
    assert f"{STORY} changed nothing" in summary
    assert f"vsdd decide blocked.{STORY} descope" in packet
    assert f"vsdd decide blocked.{STORY} direct -- <note>" in packet
    retry_lines = [line for line in packet.splitlines()
                   if line.startswith("  - ") and "a retry runs it once more" in line]
    assert retry_lines, packet
    assert "answers the same words" in retry_lines[0]
    # the stuck extras quote the delivery's own words at the person
    assert f"Delivery said: {STORY} changed nothing" in packet


# ------------------------------------------------- the second rider's pages ---


def test_the_chore_methods_carry_the_nothing_to_change_sentence():
    """The same sentence stands once in each chore method, after the last
    numbered step and before ``## Do not`` (tests/lint
    test_builder_sentence.py holds the 150-line bound)."""
    methods = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "methods"
    for name in ("repo-setup.md", "toolchain.md"):
        text = (methods / name).read_text(encoding="utf-8")
        assert text.count(NOTHING_TO_CHANGE_SENTENCE) == 1, name
        lines = text.splitlines()
        sentence_at = next(i for i, line in enumerate(lines)
                           if NOTHING_TO_CHANGE_SENTENCE in line)
        do_not_at = next(i for i, line in enumerate(lines) if line.rstrip() == "## Do not")
        assert sentence_at < do_not_at, name
        numbered = [i for i, line in enumerate(lines) if line[:1].isdigit()]
        assert numbered and max(numbered) < sentence_at, name


def test_the_pages_say_the_row():
    """The delivery's page says the marker; the checkpoint's page says the
    row that opens the decision, with the true words, and names the delivery
    without a merge as owed."""
    from tests.design import design_path

    deliver_page = design_path("commands/story-deliver.md").read_text(encoding="utf-8")
    assert "changed nothing: its criteria are met at <commit>" in deliver_page
    assert "`nothing_changed`" in deliver_page
    assert "%WS%" not in deliver_page
    checkpoint_page = design_path("commands/checkpoint.md").read_text(encoding="utf-8")
    assert "changed nothing: its criteria are met at <commit>" in checkpoint_page
    assert "`nothing_changed`" in checkpoint_page
    assert "named as" in checkpoint_page and "owed" in checkpoint_page
    # the second pass (U4): the clean-worktree refusal marked the same, the
    # empty merge's own marker and words, the pr check before the push, and
    # step 1 said without the bent comma. Sentences are read across the
    # page's own line wraps.
    deliver_prose = " ".join(deliver_page.split())
    checkpoint_prose = " ".join(checkpoint_page.split())
    assert ("the clean-worktree refusal on such a branch "
            "keeps its row's words, marked the same") in deliver_prose
    assert "`nothing_to_merge`" in deliver_page
    assert "<story> has no changes against <target>" in deliver_prose
    assert ("<story> has nothing to merge: <target> already holds its change, "
            "or its commits undo each other") in checkpoint_prose
    assert "`nothing_to_merge`" in checkpoint_page
    assert "the branch's emptiness (answered before any push)" in deliver_prose
    # the third pass (r3): the pre-merge measure is gone; the page says the
    # empty merge of a branch that holds commits is judged behind the squash
    # merge, and the judged-before clause it named is out.
    assert ("a branch whose commits merge to nothing is judged "
            "behind the squash merge") in deliver_prose
    assert "judged before the merge and before any push" not in deliver_prose
    # ORCH-2009's two story-deliver cuts restored where the cap allows: the
    # reader's name beside the gate-plan link and the doctor section's name.
    assert ("reads the same fact through `vsdd.delivery.checks."
            "ci_required`") in deliver_prose
    assert '[[command:doctor]], "The integration and release ' \
        'branches")' in deliver_prose
    assert "worktree, which is on a detached head" in deliver_prose


# ---------------------------------------- the second pass: the pr mode (U1) ---


def _pr_nothing(tmp_path, monkeypatch):
    """The nothing-to-deliver world in ``pr`` mode: the local nothing sample
    with a remote, the landed ``gh`` double and the mode set (the round
    report's play_b builds its pr worlds the same way over the same
    fixtures)."""
    import os

    from tests.doubles.gh import control
    from tests.tool_path import SYSTEM, with_uv
    from tests.unit import _repo
    from tests.unit import delivery_pr_fixtures as fp

    ns = _nothing_to_deliver(tmp_path)
    root = Path(ns.root)
    bare = tmp_path / "remote.git"
    fp._git(root, "init", "--bare", "-b", "develop", str(bare))
    fp._git(root, "config", f"url.{bare}.insteadOf", fp.ADDRESS)
    fp._git(root, "remote", "add", "up", fp.ADDRESS)
    fp._git(root, "push", "-u", "up", "develop")
    _repo.set_keys(root, "delivery", mode="pr", ci="required")
    _repo.set_keys(root, "state", push=False)
    state_dir = tmp_path / "gh-double"
    control.seed(state_dir, bare)
    monkeypatch.setenv("PATH", f"{fp.DOUBLE_DIR}{os.pathsep}{with_uv(SYSTEM)}")
    monkeypatch.setenv("GH_DOUBLE_STATE", str(state_dir))
    fp.remote_choice(monkeypatch)
    control.set_checks(state_dir, {"1": [fp.one_check("pass")]})
    ns.bare = bare
    return ns


def test_pr_mode_story_at_its_base_is_refused_before_the_push(tmp_path, monkeypatch):
    """(U1) pr mode, clean: a story whose branch holds no commit above its
    base is refused the nothing-changed words with the marker, nothing is
    pushed and no pull request is asked for, and the checkpoint opens
    ``blocked.<story>`` at that run."""
    from tests.unit import delivery_pr_fixtures as fp

    ns = _pr_nothing(tmp_path, monkeypatch)
    out = fp.work(ns.root, run=ns.run)
    assert out["state"] == "refused"
    assert out["error"] == (
        f"{STORY} changed nothing: its criteria are met at {ns.head[:12]}, "
        "or its work was never committed"
    )
    assert out["nothing_changed"] == ns.head
    delivery = _delivery_record(ns.root)
    assert delivery["state"] == "refused"
    assert delivery["nothing_changed"] == ns.head
    assert not delivery.get("merged_sha")
    assert not delivery.get("pr")
    assert not [e for e in fp.event_log(ns.root) if e.get("type") == "pr.created"]
    # C1-4: the check stands before the push — the bare repository names no
    # story branch and the record carries no push at all.
    heads = fp._git(ns.root, "--git-dir", str(ns.bare), "for-each-ref",
                    "refs/heads", "--format=%(refname)")
    assert STORY not in heads
    assert "pushed" not in _delivery_record(ns.root)
    decision = _assess(ns.root, ns.run)["decision"]
    assert decision is not None
    assert decision["id"] == f"blocked.{STORY}"
    assert decision["summary"] == (
        f"{STORY} changed nothing: its criteria are met at {ns.head[:12]}, "
        "or its work was never committed"
    )


def test_pr_mode_dirty_story_at_its_base_carries_the_marker(tmp_path, monkeypatch):
    """(U1) pr mode, dirty: one uncommitted file at the clean-worktree row —
    row 6's own words with the marker, as the local delivery builds it — and
    the checkpoint opens the decision at once."""
    from tests.unit import delivery_pr_fixtures as fp

    ns = _pr_nothing(tmp_path, monkeypatch)
    (ns.tree / "src" / "new_file.py").write_text("x = 1\n", encoding="utf-8")
    out = fp.work(ns.root, run=ns.run)
    assert out["state"] == "refused"
    assert "uncommitted changes" in out["error"]
    assert out["nothing_changed"] == ns.head
    decision = _assess(ns.root, ns.run)["decision"]
    assert decision is not None
    assert decision["id"] == f"blocked.{STORY}"


def test_pr_mode_branch_with_a_commit_is_merged_unmarked(tmp_path, monkeypatch):
    """(U1) pr mode with a commit: the story is merged through the pull
    request as before, and the record carries no marker."""
    from tests.unit import delivery_pr_fixtures as fp

    ns = fp.deliverable_pr(tmp_path, monkeypatch)
    from tests.doubles.gh import control

    control.set_checks(ns.state_dir, {"1": [fp.one_check("pass")]})
    out = fp.work(ns.root, run=ns.run)
    assert out["state"] == "merged"
    delivery = _delivery_record(ns.root)
    assert delivery["state"] == "merged"
    assert "nothing_changed" not in delivery
    assert "nothing_to_merge" not in delivery


def test_pr_mode_empty_merge_answers_as_the_base_took_it(tmp_path, monkeypatch):
    """(C1-3, r3 ruling) pr mode, the empty merge: a story whose commits undo
    each other is pushed and its pull request merged, and the merge is
    adopted, as the base took the same delivery (the report's world p19) —
    no marker, no decision, the pre-merge judgment gone."""
    from tests.unit import delivery_pr_fixtures as fp

    ns = fp.deliverable_pr(tmp_path, monkeypatch)
    from tests.doubles.gh import control

    control.set_checks(ns.state_dir, {"1": [fp.one_check("pass")]})
    fp._git(ns.tree, "revert", "--no-edit", "HEAD")
    fx.refresh(ns.root)
    out = fp.work(ns.root, run=ns.run)
    assert out["state"] == "merged", out
    delivery = _delivery_record(ns.root)
    assert delivery["state"] == "merged"
    assert delivery["pr"]
    assert "pushed" in delivery
    assert "nothing_to_merge" not in delivery
    assert "nothing_changed" not in delivery
    assert _assess(ns.root, ns.run)["decision"] is None


def test_pr_mode_hotfix_target_not_created_for_an_empty_branch(tmp_path, monkeypatch):
    """(C1-4, r3 ruling) the emptiness check stands before the hotfix-target
    push: a hotfix story whose branch holds no commit above its base is
    refused before the tool creates the hotfix target on the remote — the
    story's own cycle is the hotfix cycle, and the remote gains neither
    hotfix/1.2 nor the story branch."""
    from tests.unit import delivery_pr_fixtures as fp

    ns = _pr_nothing(tmp_path, monkeypatch)
    from vsdd.state.cycles import CYCLE_CAP, closure_update, cycle_dir
    from vsdd.state.store import read_record, write_record

    fx._git(ns.root, "tag", "v1", ns.base)
    fx._git(ns.root, "branch", "hotfix/1.2", ns.base)
    record = read_record(cycle_dir(ns.root, CYCLE) / "cycle.json", "cycle-record")
    record["kind"] = "hotfix"
    record["baseline"] = "v1"
    write_record(cycle_dir(ns.root, CYCLE) / "cycle.json", record,
                 cap=CYCLE_CAP, schema="cycle-record")
    closure_update(ns.root, CYCLE, "story", STORY,
                   lambda r: r.setdefault("delivery", {}).update(
                       {"branch": "hotfix/1.2"}))
    fp.remote_choice(monkeypatch, branch="hotfix/1.2")
    out = fp.work(ns.root, run=ns.run)
    assert out["state"] == "refused"
    assert out["nothing_changed"] == ns.head
    heads = fp._git(ns.root, "--git-dir", str(ns.bare), "for-each-ref",
                    "refs/heads", "--format=%(refname)")
    assert "hotfix/1.2" not in heads
    assert STORY not in heads


def test_pr_branch_with_a_commit_and_a_dirty_worktree_is_unmarked(
        tmp_path, monkeypatch):
    """(ORCH-1800) a pr story whose branch holds a commit and whose worktree
    holds uncommitted work: row 6's own words, unmarked, no decision — the
    branch is no nothing-changed case."""
    from tests.unit import delivery_pr_fixtures as fp

    ns = fp.deliverable_pr(tmp_path, monkeypatch)
    (ns.tree / "src" / "dirty.py").write_text("x = 2\n", encoding="utf-8")
    out = fp.work(ns.root, run=ns.run)
    assert out["state"] == "refused"
    assert "uncommitted changes" in out["error"]
    assert "nothing_changed" not in out
    delivery = _delivery_record(ns.root)
    assert "nothing_changed" not in delivery
    assert "nothing_to_merge" not in delivery
    assert _assess(ns.root, ns.run)["decision"] is None


# ------------------------------- the second pass: the empty merge (U2) ---


def _changed_to_deliver(tmp_path):
    """A delivery sample whose story holds its own committed change."""
    ns = fx.deliverable(tmp_path)
    return SimpleNamespace(root=ns.root, run=ns.run, story=STORY, tree=ns.tree,
                           base=ns.base, head=ns.head, cycle=CYCLE)


def _target_holds_the_change(ns, message):
    """A person's commit of the story's own change on the target branch, in
    the main checkout, without the trailer."""
    module = ns.root / "src" / "module.py"
    module.write_text(module.read_text(encoding="utf-8") + fx.STORY_CHANGE,
                      encoding="utf-8")
    extra = ns.root / "src" / "extra.py"
    extra.write_text("value = 42\n", encoding="utf-8")
    fx._git(ns.root, "add", "-A")
    fx._git(ns.root, "commit", "-qm", message)


def test_the_empty_merge_is_marked_and_opens_the_decision(tmp_path):
    """(U2): a sibling did the story's work — the target holds the change,
    committed by hand without the trailer. The delivery keeps row 13's second
    text and marks the record ``nothing_to_merge`` with the head; the
    checkpoint opens ``blocked.<story>`` at the FIRST run with the ruling's
    words, where three runs spun before."""
    ns = _changed_to_deliver(tmp_path)
    _target_holds_the_change(ns, "the same change, by hand")
    out = _deliver(ns)
    assert out["state"] == "refused"
    assert out["error"] == f"{STORY} has no changes against develop"
    delivery = _delivery_record(ns.root)
    assert delivery.get("nothing_to_merge") == ns.head
    assert "nothing_changed" not in delivery
    decision = _assess(ns.root, ns.run)["decision"]
    assert decision is not None
    assert decision["id"] == f"blocked.{STORY}"
    assert decision["summary"] == (
        f"{STORY} has nothing to merge: develop already holds its change, "
        "or its commits undo each other"
    )
    assert decision["nothing_to_merge"] == ns.head


def test_a_commit_and_its_revert_is_marked_nothing_to_merge(tmp_path):
    """(U2): the story's commits undo each other — the same marker, the same
    decision at the first checkpoint."""
    ns = _changed_to_deliver(tmp_path)
    fx._git(ns.tree, "revert", "--no-edit", "HEAD")
    ns.head = fx.refresh(ns.root)  # the gates re-run over the reverted head
    out = _deliver(ns)
    assert out["state"] == "refused"
    assert out["error"] == f"{STORY} has no changes against develop"
    assert _delivery_record(ns.root).get("nothing_to_merge") == ns.head
    decision = _assess(ns.root, ns.run)["decision"]
    assert decision is not None
    assert decision["summary"] == (
        f"{STORY} has nothing to merge: develop already holds its change, "
        "or its commits undo each other"
    )


def test_the_change_carried_by_the_trailer_is_still_adopted(tmp_path):
    """(U2) holds its landed guard: the same change on the target WITH the
    story's trailer is adopted as merged, and the merged record keeps no
    marker."""
    ns = _changed_to_deliver(tmp_path)
    _target_holds_the_change(ns, f"the same change\n\nFactory-Story: {STORY}")
    out = _deliver(ns)
    assert out["state"] == "merged"
    delivery = _delivery_record(ns.root)
    assert delivery["state"] == "merged"
    assert "nothing_to_merge" not in delivery
    assert "nothing_changed" not in delivery


def test_an_empty_merge_under_the_merge_strategy_is_taken(tmp_path):
    """(r2-C2-1, r3 ruling) the local delivery under the ``merge`` strategy
    takes the empty merge as the base took it (the report's worlds c08 and
    c07): a commit and its revert, and the target already holding the change
    without the trailer, each answers ``merged`` — no marker of either kind,
    no decision at the checkpoint, the (N2) named limit."""
    for world in ("c08", "c07"):
        ns = fx.deliverable(tmp_path / world, strategy="merge")
        if world == "c08":
            fx._git(ns.tree, "revert", "--no-edit", "HEAD")
            ns.head = fx.refresh(ns.root)  # the gates re-run over the reverted head
        else:
            _target_holds_the_change(ns, "the same change, by hand")
        out = _deliver(ns)
        assert out["state"] == "merged", (world, out)
        delivery = _delivery_record(ns.root)
        assert delivery["state"] == "merged"
        assert "nothing_to_merge" not in delivery
        assert "nothing_changed" not in delivery
        assert _assess(ns.root, ns.run)["decision"] is None, world


# ---------------------------- the second pass: the marked packet (U3) ---


def test_the_marked_packets_choices_stand_descope_direct_retry(tmp_path):
    """(U3): the marked packet's choice lines stand descope, direct, retry,
    each with the ruling's words, and the head line says what the stop is and
    names descope and direct."""
    ns = _nothing_to_deliver(tmp_path)
    assert _deliver(ns)["state"] == "refused"
    decision = _assess(ns.root, ns.run)["decision"]
    from vsdd.state.packets import render

    summary, packet = render("blocked", STORY, decision, root=ns.root)
    assert f"{STORY} changed nothing" in summary
    lines = packet.splitlines()
    head_prefix = f"vsdd decide blocked.{STORY} "
    descope = next(i for i, line in enumerate(lines)
                   if line.startswith(head_prefix + "descope"))
    direct = next(i for i, line in enumerate(lines)
                  if line.startswith(head_prefix + "direct"))
    retry = next(i for i, line in enumerate(lines)
                 if line.startswith(head_prefix + "retry"))
    assert descope < direct < retry
    assert lines[descope + 1] == (
        "  - takes the story out of the cycle: nothing is merged for it")
    assert lines[direct + 1] == (
        "  - runs the story once more with your note in every task: commit "
        "its work in that run, or the delivery answers the same words and "
        "this decision opens again")
    assert lines[retry + 1] == (
        "  - the story has nothing to change: a retry runs it once more, the "
        "delivery answers the same words and this decision opens again "
        "(unless its work is first committed in its worktree)")
    assert (f"The story {STORY} cannot continue (stuck): the delivery found "
            "nothing to merge: descope it, or direct the next round.") in packet


# -------------------- the second pass: the choices to their ends (U6) ---


def _settle(ns, choice, note):
    from vsdd.state.decisions import settle_decision

    settle_decision(ns.root, f"blocked.{STORY}@{CYCLE}", choice, [], note,
                    story_ready.SESSION)


def _run_open(ns):
    from vsdd.state.runs import run_open

    return run_open(ns.root, workflow="story", cycle=CYCLE,
                    session=story_ready.SESSION, stories=[STORY])["id"]


def test_a_settled_direct_with_no_commit_opens_the_decision_again(tmp_path):
    """(U6, d10): a settled direct and no commit in the run that follows —
    the same words, and the decision opened again at that run's checkpoint.
    Settled through the real ``vsdd decide``, the next run opened by the
    real survey, the checkpoints run by the real command."""
    from tests.unit.test_fix_feature_dead_end import _person_cli

    ns = _nothing_to_deliver(tmp_path)
    assert _deliver(ns)["state"] == "refused"
    code, _out, err = _launch_json(ns.root, ["checkpoint", "story", "--run",
                                            ns.run, "--json"])
    assert code == 0, err
    assert _opened_event_count(ns.root) == 1
    code_d, _data, err_d = _person_cli(ns.root, "decide", f"blocked.{STORY}",
                                       "direct", "--", "commit the work this time")
    assert code_d == 0, err_d
    run_two = fx.run_survey(ns.root, STORY)
    out = fx.work(ns.root, run=run_two)
    assert out["state"] == "refused"
    assert out["error"] == (
        f"{STORY} changed nothing: its criteria are met at {ns.head[:12]}, "
        "or its work was never committed"
    )
    code_c, _out_c, err_c = _launch_json(ns.root, ["checkpoint", "story",
                                                  "--run", run_two, "--json"])
    assert code_c == 0, err_c
    assert _opened_event_count(ns.root) == 2


def test_a_settled_direct_with_the_work_committed_delivers(tmp_path):
    """(U6, d07): a settled direct and the work committed in the run that
    follows — merged, done, closed, and the merged record keeps no marker.
    Settled through the real ``vsdd decide``, the next run opened by the
    real survey, the checkpoints run by the real command."""
    from tests.unit.test_fix_feature_dead_end import _person_cli

    ns = _nothing_to_deliver(tmp_path)
    assert _deliver(ns)["state"] == "refused"
    code, _out, err = _launch_json(ns.root, ["checkpoint", "story", "--run",
                                            ns.run, "--json"])
    assert code == 0, err
    code_d, _data, err_d = _person_cli(ns.root, "decide", f"blocked.{STORY}",
                                       "direct", "--", "commit the work this time")
    assert code_d == 0, err_d
    head_two = fx.commit_story_change(ns.root, STORY)
    fx.evidence_at(ns.root, STORY, kind="feature", demo=False,
                   head=head_two, base=ns.base, tree=ns.tree)
    run_two = fx.run_survey(ns.root, STORY)
    out = fx.work(ns.root, run=run_two)
    assert out["state"] == "merged"
    delivery = _delivery_record(ns.root)
    assert delivery["state"] == "merged"
    assert "nothing_changed" not in delivery
    code_c, _out_c, err_c = _launch_json(ns.root, ["checkpoint", "story",
                                                  "--run", run_two, "--json"])
    assert code_c == 0, err_c
    assert _opened_event_count(ns.root) == 1  # the delivered story asks nobody
    assert _assess(ns.root, run_two)["decision"] is None


def _launch_json(root, args: list) -> tuple:
    """One run of a command through the launcher, as a person's terminal runs
    it (the measure of d12): the refusing stand-ins of claude first on the
    PATH, a scratch home above the project, the caller written."""
    import subprocess

    from tests.tool_path import SYSTEM, with_uv

    home = Path(root).parent / "launch-home"
    bindir = home / "bin"
    bindir.mkdir(parents=True, exist_ok=True)
    log = home / "standins.log"
    for name in ("claude", "claude-code"):
        standin = bindir / name
        standin.write_text(
            '#!/bin/sh\nprintf "%s %s\\n" "$0" "$*" >> ' + str(log) + "\nexit 97\n")
        standin.chmod(0o755)
    launch = (Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory"
              / "py" / "launch.sh")
    done = subprocess.run(
        ["sh", str(launch), "cli", "-C", str(root), *args],
        capture_output=True, text=True, timeout=120,
        env={"HOME": str(home), "PATH": f"{bindir}:{with_uv(SYSTEM)}",
             "VSDD_CALLER": story_ready.write_caller(root),
             "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1",
             "DBUS_SESSION_BUS_ADDRESS": "unix:path=/nonexistent/no-user-bus"},
    )
    return done.returncode, done.stdout, done.stderr


def test_a_settled_descope_and_the_two_surveys_behind_it(tmp_path):
    """(U6, d12): a settled descope — the story survey refuses with the
    decision's words, the wave survey names no unit and the wave's delivered
    count stays 0. The checkpoint and the surveys run through the launcher,
    as a person's terminal runs them: each command releases the run's lock
    when it ends."""
    from tests.unit.test_fix_feature_dead_end import _person_cli

    ns = _nothing_to_deliver(tmp_path)
    assert _deliver(ns)["state"] == "refused"
    code_c, _out_c, _err_c = _launch_json(ns.root, ["checkpoint", "story",
                                                    "--run", ns.run, "--json"])
    assert code_c == 0
    code_d, _data, err_d = _person_cli(ns.root, "decide", f"blocked.{STORY}",
                                       "descope", "--", "its criteria are met already")
    assert code_d == 0, err_d
    code, out, err = _launch_json(ns.root, ["survey", "story", "--subject", STORY,
                                            "--json"])
    assert code != 0
    assert f"story {STORY} was descoped by decision blocked.{STORY}" in (out + err)
    code_wave, out_wave, _err = _launch_json(ns.root, ["survey", "wave", "--json"])
    assert code_wave == 0
    wave = json.loads(out_wave)
    assert wave.get("done") == []
    assert wave.get("units") == []


def test_a_retry_twice_asks_once_a_run(tmp_path):
    """(U6, d13): a retry settled twice through the real ``vsdd decide`` —
    the person is asked once a run, three ``decision.opened`` events stand,
    each checkpoint run by the real command, each next run opened by the
    real survey."""
    from tests.unit.test_fix_feature_dead_end import _person_cli

    ns = _nothing_to_deliver(tmp_path)
    assert _deliver(ns)["state"] == "refused"
    code, _out, err = _launch_json(ns.root, ["checkpoint", "story", "--run",
                                            ns.run, "--json"])
    assert code == 0, err
    assert _opened_event_count(ns.root) == 1
    for expected in (2, 3):
        code_d, _data, err_d = _person_cli(ns.root, "decide", f"blocked.{STORY}",
                                           "retry")
        assert code_d == 0, err_d
        run = fx.run_survey(ns.root, STORY)
        assert fx.work(ns.root, run=run)["state"] == "refused"
        code_c, _out_c, err_c = _launch_json(ns.root, ["checkpoint", "story",
                                                      "--run", run, "--json"])
        assert code_c == 0, err_c
        assert _opened_event_count(ns.root) == expected


def test_the_story_survey_is_refused_while_the_decision_stands_open(tmp_path):
    """(U6, d03): with the decision open, the story survey is refused and
    names the decision."""
    from tests.unit.story_ready import run_vsdd

    ns = _nothing_to_deliver(tmp_path)
    assert _deliver(ns)["state"] == "refused"
    from vsdd.state.checkpoint import apply_assessment

    apply_assessment(ns.root, CYCLE, STORY, ns.run)
    env = {"HOME": str(Path(ns.root).parent),
           "VSDD_CALLER": story_ready.write_caller(ns.root)}
    code, out, err = run_vsdd(ns.root, "survey", "story", "--subject", STORY,
                              "--json", environ=env)
    assert code != 0
    assert f"blocked.{STORY}" in (out + err)


def test_the_delivery_of_an_ended_run_is_refused_unmarked(tmp_path):
    """(U6, d06): a run the checkpoint already ended — the delivery answers
    ``run <id>: run_ended`` unmarked, and a later run's checkpoint opens
    nothing from the record."""
    from tests.unit.story_ready import run_vsdd

    ns = _nothing_to_deliver(tmp_path)
    assert _deliver(ns)["state"] == "refused"
    env = {"HOME": str(Path(ns.root).parent),
           "VSDD_CALLER": story_ready.write_caller(ns.root)}
    code, out, err = run_vsdd(ns.root, "checkpoint", "story", "--run", ns.run,
                              "--json", environ=env)
    assert code == 0
    out_two = fx.work(ns.root, run=ns.run)
    assert out_two["state"] == "refused"
    assert out_two["error"] == f"run {ns.run}: run_ended"
    assert "nothing_changed" not in out_two
    later = _run_open(ns)
    assert _assess(ns.root, later)["decision"] is None


# ---------------------- the second pass: the marker reader's guards (U5) ---


def test_the_marker_is_read_beside_a_refused_state_alone(tmp_path):
    """(U5) guard 1: the marker stands only beside state ``refused`` — a
    record written ``awaiting_merge`` with a marker of the run opens no
    decision."""
    ns = _nothing_to_deliver(tmp_path)
    assert _deliver(ns)["state"] == "refused"
    from vsdd.state.cycles import closure_update

    def mutate(record: dict) -> None:
        delivery = record.setdefault("delivery", {})
        delivery["state"] = "awaiting_merge"

    closure_update(ns.root, CYCLE, "story", STORY, mutate)
    assert _assess(ns.root, ns.run)["decision"] is None


def test_an_open_decision_of_another_kind_holds_the_row_back(tmp_path):
    """(U5/C1-1) guard 2: the open guard is the status alone — beside an
    open ``spec-gap.<story>`` the refused record of the run opens nothing,
    on either row, and no second ``decision.opened`` stands beside the one
    the story holds."""
    from vsdd.state.decisions import decision_open

    ns = _nothing_to_deliver(tmp_path)
    assert _deliver(ns)["state"] == "refused"
    decision_open(ns.root, cycle=CYCLE, kind="spec-gap", subject=STORY,
                  packet=f"# spec-gap.{STORY}\n\nthe specification is silent\n")
    assert _assess(ns.root, ns.run)["decision"] is None

    ns_two = _changed_to_deliver(tmp_path / "two")
    _target_holds_the_change(ns_two, "the same change, by hand")
    assert _deliver(ns_two)["state"] == "refused"
    decision_open(ns_two.root, cycle=CYCLE, kind="spec-gap", subject=STORY,
                  packet=f"# spec-gap.{STORY}\n\nthe specification is silent\n")
    assert _assess(ns_two.root, ns_two.run)["decision"] is None
    from vsdd.state.checkpoint import apply_assessment

    apply_assessment(ns_two.root, CYCLE, STORY, ns_two.run)
    assert _opened_event_count(ns_two.root) == 0  # no second decision.opened


def test_a_settled_direct_opens_the_empty_merge_decision_again(tmp_path):
    """(U5/U6): a settled direct on the nothing-to-merge decision is no wall
    of open status — the second refused run opens ``blocked.<story>`` once
    more, with the nothing-to-merge words."""
    from vsdd.state.checkpoint import apply_assessment

    ns = _changed_to_deliver(tmp_path)
    _target_holds_the_change(ns, "the same change, by hand")
    assert _deliver(ns)["state"] == "refused"
    apply_assessment(ns.root, CYCLE, STORY, ns.run)
    _settle(ns, "direct", "take the change out and commit it again")
    run_two = _run_open(ns)
    assert fx.work(ns.root, run=run_two)["state"] == "refused"
    apply_assessment(ns.root, CYCLE, STORY, run_two)
    assert _opened_event_count(ns.root) == 2


# ------------- the second pass on the second pass (r2-2): the count, the merge ---


def test_a_git_fault_at_the_count_asserts_nothing(tmp_path, monkeypatch):
    """(C1-2) the count's third answer: with ``rev-list --count`` failing,
    the count is unknown — row 13's second text is answered unmarked, and no
    decision opens from a cause the delivery could not measure (the report's
    world w15)."""
    from vsdd.state import gitrun

    ns = _nothing_to_deliver(tmp_path)
    real = gitrun.git

    def flaky(cwd, *args, **kw):
        if args[:2] == ("rev-list", "--count"):
            raise gitrun.GitError("no count here", 128, "no count here")
        return real(cwd, *args, **kw)

    monkeypatch.setattr(gitrun, "git", flaky)
    out = _deliver(ns)
    assert out["state"] == "refused"
    assert out["error"] == f"{STORY} has no changes against develop"
    delivery = _delivery_record(ns.root)
    assert "nothing_to_merge" not in delivery
    assert "nothing_changed" not in delivery
    assert _assess(ns.root, ns.run)["decision"] is None


def test_the_count_gate_behind_the_merge_answers_when_the_count_fails(
        tmp_path, monkeypatch):
    """(r3 ruling) the report's world c05: a branch that holds commits whose
    squash comes out empty, with git failing at ``rev-list --count`` — the
    count's gate behind the merge answers row 13's second text unmarked, and
    the checkpoint opens no decision from a count that could not be
    measured."""
    from vsdd.state import gitrun

    ns = _changed_to_deliver(tmp_path)
    _target_holds_the_change(ns, "the same change, by hand")
    real = gitrun.git

    def flaky(cwd, *args, **kw):
        if args[:2] == ("rev-list", "--count"):
            raise gitrun.GitError("no count here", 128, "no count here")
        return real(cwd, *args, **kw)

    monkeypatch.setattr(gitrun, "git", flaky)
    out = _deliver(ns)
    assert out["state"] == "refused"
    assert out["error"] == f"{STORY} has no changes against develop"
    delivery = _delivery_record(ns.root)
    assert "nothing_to_merge" not in delivery
    assert "nothing_changed" not in delivery
    assert _assess(ns.root, ns.run)["decision"] is None


def test_the_count_fallbacks_answer_as_documented(tmp_path):
    """(ORCH-1800) the two fallbacks of the count stand as documented: a git
    fault and no range to read read as the branch that holds commits
    (``holds_commits``), while the count itself answers ``None`` — no cause
    asserted."""
    from vsdd.delivery import checks

    assert checks.commit_count(tmp_path, "base", "head") is None  # no repository
    assert checks.holds_commits(tmp_path, "base", "head") is True
    assert checks.commit_count(tmp_path, "", "head") is None
    assert checks.holds_commits(tmp_path, "", "head") is True


def test_an_empty_merge_then_a_merge_keeps_no_marker(tmp_path):
    """(C1-4) the empty-merge refusal, then a fresh change merged: the merged
    record keeps no ``nothing_to_merge``."""
    ns = _changed_to_deliver(tmp_path)
    _target_holds_the_change(ns, "the same change, by hand")
    assert _deliver(ns)["state"] == "refused"
    (ns.tree / "src" / "second.py").write_text("value = 2\n", encoding="utf-8")
    fx._git(ns.tree, "add", "-A")
    fx._git(ns.tree, "commit", "-qm", "a second change, apart")
    head_two = fx._git(ns.tree, "rev-parse", "HEAD").strip()
    fx.evidence_at(ns.root, STORY, kind="feature", demo=False,
                   head=head_two, base=ns.base, tree=ns.tree)
    run_two = _run_open(ns)
    assert fx.work(ns.root, run=run_two)["state"] == "merged"
    delivery = _delivery_record(ns.root)
    assert delivery["state"] == "merged"
    assert "nothing_to_merge" not in delivery


def test_an_empty_merge_then_a_dirty_refusal_keeps_no_marker(tmp_path):
    """(C1-4) the empty-merge refusal, then a dirty refusal of a later run:
    the later record keeps no ``nothing_to_merge``."""
    ns = _changed_to_deliver(tmp_path)
    _target_holds_the_change(ns, "the same change, by hand")
    assert _deliver(ns)["state"] == "refused"
    run_two = _run_open(ns)
    (ns.tree / "src" / "late.py").write_text("value = 7\n", encoding="utf-8")
    out = fx.work(ns.root, run=run_two)
    assert out["state"] == "refused"
    assert "uncommitted changes" in out["error"]
    delivery = _delivery_record(ns.root)
    assert delivery["run"] == run_two
    assert "nothing_to_merge" not in delivery


def test_a_later_run_opens_nothing_from_the_second_marker(tmp_path):
    """(C1-4) after run 1's empty-merge refusal, a later run's checkpoint
    before its delivery opens nothing from the record."""
    ns = _changed_to_deliver(tmp_path)
    _target_holds_the_change(ns, "the same change, by hand")
    assert _deliver(ns)["state"] == "refused"
    assert _assess(ns.root, ns.run)["decision"] is not None
    later = _assess(ns.root, ns.run + "-later")
    assert later["decision"] is None


def test_the_marked_packet_stands_for_the_second_marker(tmp_path):
    """(C1-4) the marked packet renders for the nothing-to-merge decision as
    for the first marker: the choices descope, direct, retry, with the head
    line naming descope and direct."""
    ns = _changed_to_deliver(tmp_path)
    _target_holds_the_change(ns, "the same change, by hand")
    assert _deliver(ns)["state"] == "refused"
    decision = _assess(ns.root, ns.run)["decision"]
    from vsdd.state.packets import render

    summary, packet = render("blocked", STORY, decision, root=ns.root)
    assert f"{STORY} has nothing to merge" in summary
    lines = packet.splitlines()
    head_prefix = f"vsdd decide blocked.{STORY} "
    descope = next(i for i, line in enumerate(lines)
                   if line.startswith(head_prefix + "descope"))
    direct = next(i for i, line in enumerate(lines)
                  if line.startswith(head_prefix + "direct"))
    retry = next(i for i, line in enumerate(lines)
                 if line.startswith(head_prefix + "retry"))
    assert descope < direct < retry
    assert lines[descope + 1] == (
        "  - takes the story out of the cycle: nothing is merged for it")
    assert (f"The story {STORY} cannot continue (stuck): the delivery found "
            "nothing to merge: descope it, or direct the next round.") in packet


# ---------------------------------------------------------- the breaks table ---


class TestTheBreaksTable:
    """The table of breaks is data: each row's ``old`` stands exactly once in
    its file, and each row names its proof (the shape of
    tests/lint/test_builder_sentence.py's own table test)."""

    BREAKS = Path(__file__).resolve().parent / "co_final_product_332_breaks.json"
    NEXT = Path(__file__).resolve().parents[2]

    def test_each_old_stands_exactly_once(self):
        rows = json.loads(self.BREAKS.read_text(encoding="utf-8"))
        assert rows, "the table is empty"
        for row in rows:
            assert self._row_text(row).count(row["old"]) == 1, row["id"]

    def _row_text(self, row) -> str:
        """The row's file, whole: one under ``next/`` beside the test tree,
        one of the design through the one reader the design's tests use."""
        if row["file"].startswith("next/"):
            return (self.NEXT / row["file"].removeprefix("next/")).read_text(
                encoding="utf-8")
        if row["file"] == "rewrite/spec/commands/story-deliver.md":
            return design_path("commands/story-deliver.md").read_text(encoding="utf-8")
        raise AssertionError(f"no reader for the row's file {row['file']}")

    def test_each_row_names_a_proof(self):
        rows = json.loads(self.BREAKS.read_text(encoding="utf-8"))
        for row in rows:
            assert row["tests"], row["id"]
            assert row["why"], row["id"]
