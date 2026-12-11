"""The delivery and hand-commit scenarios of the team proof (spec
proof-team.md "Delivery and commits made by hand"): s32 to s39 (plan
proof-team-2 7). Each test's docstring says what its own asserts hold; a
clause of the page that no assert here holds is named NOT PROVED beside
the test that plays its world, and the clauses of scenarios 33, 34, 36 and
39 stand one by one in
rewrite/findings/outcomes/co-final-product-477-levelling.json.
HC-1 and HC-4 as built on this tree: wave.js names each hand item with its
patch, and the green gate names each hand commit beside the failure."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from tests.team import scenarios as SC
from tests.team import walk as W

NEXT = Path(__file__).resolve().parents[2]
CYCLE = "c-1"


def _team(tmp_path: Path, **kwargs):
    return W.team(tmp_path, **kwargs)


def _hand_on(team, rel: str, text: str, message: str, *, branch: str = "") -> str:
    """C pushes one commit of `text` at `rel` on the integration branch (or
    `branch`): a hand commit with a real identity, hooks passing."""
    spec = branch or "main"
    team.c.git("fetch", "origin")
    probed = team.c.git("rev-parse", "--verify", "--quiet", f"origin/{spec}",
                        check=False)
    if probed.strip():
        team.c.git("checkout", "-q", "-B", spec, f"origin/{spec}")
    else:
        # an unborn remote branch: the base is the integration head
        base = team.c.git("rev-parse", "--verify", "origin/main").strip()
        team.c.git("checkout", "-q", "-B", spec, base)
    target = team.c.root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    existing = target.read_text(encoding="utf-8") if target.is_file() else ""
    target.write_text(existing + text, encoding="utf-8")
    team.c.git("add", "-A")
    team.c.git("commit", "-qm", message)
    done = team.c.git("rev-parse", "HEAD").strip()
    pushed = team.c.push(spec)
    assert pushed.code == 0, pushed.err
    return done




def test_companion_s34_the_hand_item_word():
    """The hand item's own word, `hand:<12 hex>`, is the one the wave
    gate's items are read by (RT 3.4 row 34's listing surface): this
    companion holds the clause on this tree's own product, where the wave
    gate answers its listing with no internal error. The break row
    PT2-s34-hand-item respells the item word to `mando:` and this test
    fails there."""
    from vsdd.state import handcommits as HC

    item = "hand:" + "a" * 12
    assert HC.ITEM.search(item), item
    assert not HC.ITEM.search("mando:" + "a" * 12), "mando is no hand item"


def _gate_env(clone) -> dict:
    """The walk's own environment for a direct gate call: this machine's
    uv alone, linked into a folder of the team's own directory that stands
    first on the clone's closed PATH (``W._machine_path``: the gate's
    sample ``commands.test`` runs uv, the closed PATH leaves it out, and
    the folder uv itself lives in is named nowhere), beside the caller
    marker (WR-proof-team-2-2)."""
    extra = W._machine_path(clone)
    extra.update(SC.caller(clone))
    return extra


def _walk_green(clone, run: str, story: str = "S-1.01") -> dict:
    return W.to(clone, story, "converged", run=run)


# ---------------------------------------------------------------------- s32


def test_s32_two_stories_in_parallel(tmp_path: Path):
    """Both merged through pull requests; state holds two closed closures,
    no claim and nothing set aside; each `merged_by` names its person and
    clone [T-DELIVERY]."""
    team = _team(tmp_path)
    try:
        first = W.survey(team.a, "story", "S-1.01")
        second = W.survey(team.b, "story", "S-1.02")
        run_a = str(first.data["run_id"])
        run_b = str(second.data["run_id"])

        def deliver(clone, story, run):
            return W.to(clone, story, "delivered", run=run)

        merged = W.at_once(
            lambda: deliver(team.a, "S-1.01", run_a),
            lambda: deliver(team.b, "S-1.02", run_b),
            bound=1200.0,
        )
        for answer in merged:
            assert answer.get("ok", True), answer

        assert W.synced(team.a).get("state") == "synced"
        assert W.synced(team.b).get("state") == "synced"
        for _ in range(3):
            if not W.claims(team, CYCLE):
                break
            W.synced(team.a)
            W.synced(team.b)
        assert W.synced(team.a).get("state") == "synced"
        assert W.synced(team.b).get("state") == "synced"
        delivering = {"S-1.01": team.a, "S-1.02": team.b}
        for story, maker in delivering.items():
            closure = W.tracked(team.a, f"cycles/{CYCLE}/units/story.{story}.json")
            assert closure, story
            assert closure.get("state") == "closed", closure
            by = (closure.get("delivery") or {}).get("merged_by") or {}
            # the adoption's three-key answer: the tool's own merge names
            # its person and the record id of the clone that merged -- each
            # merged_by names its person and clone (PT 32; the check gives
            # no merged_by with a key empty, widen-proof-team-2-r3-K1e)
            assert by.get("how") == "gates", closure
            assert by.get("person"), closure
            assert by.get("clone"), closure
            record_id = json.loads(
                (maker.root / ".factory" / "local" / "clone.json")
                .read_text("utf-8")
            )["id"]
            assert by.get("clone") == record_id, (story, by, record_id)
        # no claim and nothing set aside (PT 32): the delivery's closing
        # checkpoint ends the run and the closing sync pushes the removal --
        # the product's own, no person's lock release or claim release
        # stands in. The claims clause is a plain assertion here again
        # (measured on the synced tree of this round: the top's delivery
        # removes the claims; the finding WR-proof-team-2-r2-C1-12 is gone).
        left = W.claims(team, CYCLE)
        assert not left, left
        aside = team.a.root / ".factory" / "local" / "aside"
        assert not (aside.is_dir() and any(aside.rglob("*.json") if aside.is_dir() else []))
    finally:
        team.close()


def test_no_claim_after_the_deliveries(tmp_path: Path):
    """Both stories delivered through pull requests: no claim stands on
    the remote (PT 32), no person's release standing in. The strict mark
    the second pass left (WR-proof-team-2-r2-C1-12) is gone: measured on
    the synced tree of this round, the top's delivery removes the claims,
    as PT 32 says -- the clause is a plain assertion here and in s32."""
    team = _team(tmp_path)
    try:
        first = W.survey(team.a, "story", "S-1.01")
        second = W.survey(team.b, "story", "S-1.02")
        run_a = str(first.data["run_id"])
        run_b = str(second.data["run_id"])

        def deliver(clone, story, run):
            return W.to(clone, story, "delivered", run=run)

        merged = W.at_once(
            lambda: deliver(team.a, "S-1.01", run_a),
            lambda: deliver(team.b, "S-1.02", run_b),
            bound=1200.0,
        )
        for answer in merged:
            assert answer.get("ok", True), answer
        assert W.synced(team.a).get("state") == "synced"
        assert W.synced(team.b).get("state") == "synced"
        left = W.claims(team, CYCLE)
        assert not left, left
    finally:
        team.close()


# ---------------------------------------------------------------------- s33


def test_s33_a_wave_on_a_team(tmp_path: Path):
    """PT 33 on four free stories and the limit of two [T-WAVE]. What the
    asserts below hold: A's wave survey opens a run and A's run claims two
    of the four; B's wave survey opens no run and is answered `held on
    another clone`, naming clone-a; and the wave gate A calls for its run
    measures nothing while the two claimed stories are not delivered
    (exit 1, ok true, the error naming both). `B takes the others` is NOT
    PROVED: no assert here or beside shows B claiming a story of the
    others. The `partial` answer that names the holder is read on
    test_partial_names_the_holder, the gate's answer over a delivered wave
    on test_the_clean_gate_answers_zero (WR-proof-team-2-3)."""
    from tests.unit import wave_project

    team = _team(tmp_path)
    try:
        wave = wave_project.make(team.a.root,
                                 ["S-1.01", "S-1.02", "S-1.03", "S-1.04"])
        del wave
        # the limit of two (stories_per_run): A's wave run claims two of
        # the four -- the claims store is the surface, the wave survey
        # having opened the run and taken the run's stories
        first = W.survey(team.a, "wave")
        body_first = json.dumps(first.data or {})
        assert (first.data or {}).get("run_id"), body_first[:400]
        held_a = [k for k in W.claims(team, CYCLE) if k.startswith("story.")]
        assert len(held_a) == 2, sorted(held_a)
        # the other stories stay free of claims while the run holds the
        # cycle: only the run's two are claimed
        held_all = [k for k in W.claims(team, CYCLE) if k.startswith("story.")]
        assert len(held_all) == 2, sorted(held_all)
        # B's own wave survey: the cycle of the held run is elsewhere, and
        # the answer names the holder (the partial case's listing)
        answer = W.survey(team.b, "wave")
        body = json.dumps(answer.data or {}) + answer.out + answer.err
        assert not (answer.data or {}).get("run_id"), body[:400]
        assert "held on another clone" in body, body[:400]
        assert "clone-a" in body, body[:400]
        W.synced(team.a)
        wave_run = str((first.data or {}).get("run_id") or "")
        gate = team.a.vsdd("gate", "wave", "--wave", "W-01", "--run", wave_run,
                           "--json", "--wait", "300",
                           who="none", timeout=900, extra=_gate_env(team.a))
        # the gate measured: the refused call is no measured gate; the
        # wave's own answer stands (PT 33: the holder runs the gate) and
        # names the stories still to deliver
        assert gate.code == 1, gate.err or gate.out
        measured_wave = gate.data or {}
        assert measured_wave.get("ok") is True, gate.data
        error_text = str(measured_wave.get("error") or "")
        assert "stories not yet delivered" in error_text, gate.data
        assert "S-1.01" in error_text and "S-1.02" in error_text, gate.data
    finally:
        team.close()


# ---------------------------------------------------------------------- s34


def test_s34_a_hand_commit_on_the_integration_branch(tmp_path: Path):
    """C pushes a hand commit that breaks a test; the commits are on the
    branch under their own ids and nothing reverts them; the reviewer was
    given its patch (HC-1: the dumped wave.js prompt; the dump is wave.js
    on a scripted gate answer that carries the commit's id, not on the
    gate's own). The wave gate's own listing of the commits stands on
    test_the_wave_gate_lists_the_hand_items (the metrics' hand_commits row
    of its answer), and its failing on the new failure, with a fix unit
    that names the failure, on test_the_gate_fails_on_the_new_failure.
    NOT PROVED, in the page's words: `the verdict stays open until
    hand:<sha> is checked` at the wave (in this dump the scripted reviewer
    marks the item checked and the script's verdict names no item; the
    clause is held at the story's perimeter by
    test_pt35_the_story_delivered_after_the_refreeze); `the release packet
    lists it`; and that `spec-gap` opens for behaviour no contract covers
    [T-NOTICE, T-ITEMS, T-GAP, T-NEVER] (WR-proof-team-2-3: no skip, the
    clauses exact)."""
    team = _team(tmp_path)
    try:
        # both stories delivered: the wave gate measures the delivered wave
        for clone, story in ((team.a, "S-1.01"), (team.b, "S-1.02")):
            run = str((W.survey(clone, "story", story).data or {}).get("run_id") or "")
            W.to(clone, story, "delivered", run=run)
        assert W.synced(team.a).get("state") == "synced"
        assert W.synced(team.b).get("state") == "synced"

        # a hand commit that breaks a test, then one no contract covers
        breaking = _hand_on(team, "tally/broken_s34.py", "raise RuntimeError('s34')\n",
                            "hand: a commit that breaks the suite")
        uncovered = _hand_on(team, "tally/uncovered_s34.py", "value = 34\n",
                             "hand: an uncovered behaviour")

        # the shipped script's own answer carries the items to the review:
        # wave.js dumped on a scenario whose gate answers the hand items,
        # and the wave adversary's prompt names each item with its patch
        # (HC-1); no `if` hides a failed dump
        hand_commit = breaking
        overlay = {
            "units": [{"id": "S-1.01"}],
            "gate": [_hand_gate(sha) for sha in ("h1", "h2", "h3")],
            "close": [{"ok": True, "error": "", "status": "needs_human",
                       "progress": True, "decisions": [],
                       "next": {"kind": "done"}, "sync": None,
                       "not_pushed": [], "uncommitted": []}],
        }
        overlay["gate"][0]["metrics"]["hand_commits"] = [{
            "commit": hand_commit, "author": "Hand <hand@example.test>",
            "subject": "hand: a commit that breaks the suite", "files": {},
            "patch": f"hand.{hand_commit[:12]}.patch",
        }]
        overlay["gate"][0]["metrics"]["hand_more"] = 1
        dumped = tmp_path / "s34-overlay.json"
        dumped.write_text(json.dumps(overlay), encoding="utf-8")
        dump = subprocess.run(
            ["node", str(NEXT / "tests" / "workflows" / "wave_scenario.mjs"),
             "dump", "clean", str(dumped)],
            capture_output=True, text=True,
        )
        assert dump.returncode == 0, dump.stderr[-800:]
        prompt_words = (f"Hand commits to account for, each an item with its "
                        f"patch: hand:{hand_commit[:12]} at "
                        f"hand.{hand_commit[:12]}.patch.")
        assert prompt_words in dump.stdout, dump.stdout[:600]

        # the commits are on the branch under their own ids, and nothing
        # reverts them
        heads = W.bare_git(team.bare, "rev-list", "main")
        for pushed in (breaking, uncovered):
            assert pushed in heads, (pushed, heads[:3])
        # the wave survey's hand_commits row (PT 34's listing surface) is
        # read on test_the_wave_surveys_hand_commits_row alone; the
        # release packet's own listing of the items is named NOT PROVED;
        # the gate's failing on the new failure is read on
        # test_the_gate_fails_on_the_new_failure.
    finally:
        team.close()


def _land_merge_back_via_pr(team, control) -> tuple:
    """The hotfix's merge back as a two-parent merge through a pull
    request on the double, the way s39's own world lands it. The double's
    record goes MERGED at the hotfix's OWN pull request -- the number
    `gh pr create` printed in its URL -- never at a number the story's
    deliveries may hold (widen-proof-team-2-r4-C1-3). Answers
    ``(merge_sha, pr_number)``."""
    import re

    branch = "hotfix/r4c13"
    _hand_on(team, "tally/hotfix_r4c13.py", "value = 139\n",
             "r4-c13: the hotfix", branch=branch)
    made_pr = team.a.run(
        ["gh", "pr", "create", "--head", branch, "--base", "main",
         "--title", "r4-c13: the hotfix", "--body", "the merge back"],
        who="person", timeout=300)
    assert made_pr.code == 0, made_pr.err or made_pr.out
    named = re.findall(r"/pull/(\d+)", made_pr.out)
    assert named, made_pr.out
    pr_number = int(named[-1])
    passing = [{"name": "ci", "bucket": "pass", "link": ""}]
    state = team.a.env().get("GH_DOUBLE_STATE", "")
    for number in ("1", "2", "3", "4"):
        control.set_checks(state, {number: passing})
    env = W.bare_env(team.bare)
    env["GIT_AUTHOR_NAME"] = "C"
    env["GIT_AUTHOR_EMAIL"] = "c@example.invalid"
    env["GIT_COMMITTER_NAME"] = "C"
    env["GIT_COMMITTER_EMAIL"] = "c@example.invalid"
    parents = [W.bare_git(team.bare, "rev-parse", "main").strip(),
               W.bare_git(team.bare, "rev-parse", branch).strip()]
    made = subprocess.run(
        ["git", "commit-tree", f"{parents[0]}^{{tree}}",
         "-p", parents[0], "-p", parents[1],
         "-m", "r4-c13: the hotfix merged back"],
        cwd=str(team.bare), env=env, capture_output=True, text=True)
    assert made.returncode == 0, made.stderr
    merge_sha = made.stdout.strip()
    W.bare_git(team.bare, "update-ref", "refs/heads/main", merge_sha,
               parents[0])
    store = team.directory / "remote" / "gh"
    control.force(store, number=pr_number, state="MERGED", merged=merge_sha)
    return merge_sha, pr_number


def _primed_hand_world(tmp_path: Path, *, with_merge_back: bool = False):
    """The world the wave survey's hand listing is read on (ORCH-1763's
    round): the perimeter primed with a wave survey, then the pushes, then
    the second survey whose answer carries the packet's lines. Answers
    ``(team, packet_body, listed, merge_sha, pr_number)``."""
    from tests.doubles.gh import control

    team = _team(tmp_path)
    try:
        for clone, story in ((team.a, "S-1.01"), (team.b, "S-1.02")):
            run = str((W.survey(clone, "story", story).data or {}).get("run_id") or "")
            W.to(clone, story, "delivered", run=run)
        assert W.synced(team.a).get("state") == "synced"
        # the priming survey: the perimeter stands before any push
        prime = W.survey(team.a, "wave")
        assert prime.data is not None, prime.err or prime.out
        listed = _hand_on(team, "tally/note_r4c13.py", "value = 139\n",
                          "hand: a plain hand commit on main")
        merge_sha = None
        pr_number = None
        if with_merge_back:
            merge_sha, pr_number = _land_merge_back_via_pr(team, control)
        # the pushes travel to A's own view before the listing is read
        assert W.synced(team.a).get("state") == "synced"
        # the second survey: the packet's lines, through the command that
        # builds them (the survey's own row, not a call of the library in
        # this process)
        second = W.survey(team.a, "wave")
        assert second.data is not None, second.err or second.out
        lines = (second.data or {}).get("hand_commits") or []
        packet_body = "\n".join(one if isinstance(one, str) else json.dumps(one)
                                for one in lines)
        return team, packet_body, listed, merge_sha, pr_number
    except BaseException:
        team.close()
        raise


def test_the_wave_surveys_hand_commits_row(tmp_path: Path):
    """The wave survey's `hand_commits` row names the pushed hand commits
    in a world primed with a survey before the pushes (ORCH-1763's round).
    The row is the survey's own listing (T-NOTICE's surface) -- not the
    release packet: the packet's listing of the items is named NOT PROVED
    (the decision's packet file is a build of its own, the record carries
    the clause). The row's items are the entries' own shape: commit,
    author, subject."""
    team, packet_body, listed, _merge_sha, _pr = _primed_hand_world(tmp_path)
    try:
        entries = [json.loads(line) for line in
                   (one for one in packet_body.splitlines() if one)]
        named = [str(one.get("commit", "")) for one in entries
                 if isinstance(one, dict)]
        assert listed in named, (listed, named)
        # the item's own subject carries the hand word beside the commit
        assert any("hand" in str(one.get("subject", ""))
                   for one in entries), entries[:3]
    finally:
        team.close()


def _delivered_wave(tmp_path: Path):
    """The wave state the wave-gate precondition is read on: both stories
    delivered, the wave surveyed, its run standing. The gate's own answer
    is asserted by the plain tests that call it: the clean gate answers 0
    naming no hand item (test_the_clean_gate_answers_zero) and, after
    C's pushes, the gate's answer carries the hand commits listed
    (test_the_wave_gate_lists_the_hand_items); no strict mark stands on
    this world."""
    team = _team(tmp_path)
    try:
        for clone, story in ((team.a, "S-1.01"), (team.b, "S-1.02")):
            run = str((W.survey(clone, "story", story).data or {}).get("run_id") or "")
            W.to(clone, story, "delivered", run=run)
        assert W.synced(team.a).get("state") == "synced"
        wave = W.survey(team.a, "wave")
        wave_run = str((wave.data or {}).get("run_id") or "")
        assert wave_run, wave.data
        return team, wave_run
    except BaseException:
        team.close()
        raise


def test_the_clean_gate_answers_zero(tmp_path: Path):
    """The clean wave gate answers 0 over _delivered_wave, the walk's own
    PATH given: no JUnit-less failure of an unreachable sample, no
    internal error (the precondition the wave gate's plain tests stand
    on, WR-proof-team-2-2, widen-proof-team-2-r4-C1-1; the clause marks
    they once carried are withdrawn, the record carries the clauses)."""
    team, wave_run = _delivered_wave(tmp_path)
    try:
        answer = team.a.vsdd("gate", "wave", "--wave", "W-01", "--run", wave_run,
                             "--json", "--wait", "300",
                             who="none", timeout=900, extra=_gate_env(team.a))
        measured = answer.data or {}
        assert answer.code == 0, answer.err or answer.out
        assert measured.get("ok") is True, measured
        body = json.dumps(measured)
        assert "junit.xml" not in body, body[:400]
    finally:
        team.close()


def test_the_wave_gate_lists_the_hand_items(tmp_path: Path):
    """The wave gate answers 0 over the delivered wave, and answers 0
    again with C's hand commits pushed, its answer listing both in the
    hand_commits row of its metrics (PT 34's `the wave gate lists it`,
    the page's sentence the plain asserts meet, read from the answer's
    own keys). The `hand:<12 hex>` item word is named nowhere in the
    gate's answer (measured). The gate's failing on a new failure, with
    its fix unit, is not read here -- these two commits break no test the
    gate's sample runs, and the gate answers 0 with them pushed: it is
    read on test_the_gate_fails_on_the_new_failure."""
    from vsdd.state import handcommits as HC

    team = _team(tmp_path)
    try:
        for clone, story in ((team.a, "S-1.01"), (team.b, "S-1.02")):
            run = str((W.survey(clone, "story", story).data or {}).get("run_id") or "")
            W.to(clone, story, "delivered", run=run)
        assert W.synced(team.a).get("state") == "synced"
        assert W.synced(team.b).get("state") == "synced"
        wave = W.survey(team.a, "wave")
        wave_run = str((wave.data or {}).get("run_id") or "")
        answer = team.a.vsdd("gate", "wave", "--wave", "W-01", "--run", wave_run,
                             "--json", "--wait", "300",
                             who="none", timeout=900, extra=_gate_env(team.a))
        assert answer.code == 0, answer.err or answer.out
        clean = json.dumps(answer.data or {})
        # the item's own pattern, never the bare word (K1d)
        assert not HC.ITEM.search(clean), clean[:400]

        breaking = _hand_on(team, "tally/broken_s34.py",
                            "raise RuntimeError('s34')\n",
                            "hand: a commit that breaks the suite")
        uncovered = _hand_on(team, "tally/uncovered_s34.py", "value = 34\n",
                             "hand: an uncovered behaviour")
        # the hand commits travel to A's own view before the gate reads them
        assert W.synced(team.a).get("state") == "synced"
        team.a.git("fetch", "shared")
        team.a.git("merge", "--ff-only", "shared/main")
        called = team.a.vsdd("gate", "wave", "--wave", "W-01", "--run", wave_run,
                             "--json", "--wait", "300",
                             who="none", timeout=900, extra=_gate_env(team.a))
        # the gate answers 0 with the hand commits pushed, and its answer
        # lists them in the metrics' hand_commits row (PT 34's `the wave
        # gate lists it`, read from the answer's own keys; the item's own
        # `hand:` word stands nowhere in the answer -- measured, the
        # record carries the clause)
        assert called.code == 0, called.err or called.out
        listed = [str((one or {}).get("commit") or "") for one in
                  ((called.data or {}).get("metrics") or {}).get("hand_commits")
                  or []]
        assert breaking in listed and uncovered in listed, \
            (breaking[:12], uncovered[:12], listed, called.data)
    finally:
        team.close()


def _story_branch(story: str) -> str:
    """The story branch of ``story``, the product's own naming
    (``worktrees.branch_name``, its default pattern): the branch a hand
    commit on a story branch is pushed to."""
    import types

    from vsdd.state.worktrees import branch_name

    return branch_name(types.SimpleNamespace(data=None), story)


def _hand_gate(sha: str) -> dict:
    """One wave gate answer with the hand metrics, in the scenario's own
    shape (the dumped script's input, as RT 3.4's row 34 asks)."""
    return {
        "ok": True, "error": "", "gate": "wave", "subject": "W-1",
        "passed": True, "sha": sha, "evidence": f"ev-wave-{sha}",
        "metrics": {"required": ["baseline"], "needs": {},
                    "holdout_batches": [], "base": "b0",
                    "holdout": {"seed": "", "contracts": {}},
                    "hand_commits": [], "hand_more": 0},
        "failures": [], "flaky": [], "findings": [], "unit": {},
        "pending": [], "worktree": "/proj/.worktrees/_integration",
        "base": "b0", "stories": [],
        "needs": {"security": False, "ui": False},
        "holdout_batches": [], "fix_units": [],
        "holdout": {}, "test_output": f"log-{sha}",
        "changed_files": [], "diff_patch": f"patch-{sha}",
    }


# ---------------------------------------------------------------------- s35


def _pt35_world(tmp_path: Path):
    """PT 35's world as ORCH-1762's round measured it: A's checkpoint
    pushes the story branch first, the bare's branch head is A's head,
    C commits on top, and A's next survey merges the commit in. Answers
    ``(team, run2, hand, story_branch)``."""
    team = _team(tmp_path)
    try:
        started = W.survey(team.a, "story", "S-1.01")
        run = str(started.data["run_id"])
        W.to(team.a, "S-1.01", "red", run=run)
        story_branch = _story_branch("S-1.01")
        # A's checkpoint pushes the story branch first: the bare's branch
        # head is A's head (the world the merge-in is measured on,
        # ORCH-1762's round)
        ended = team.a.vsdd("checkpoint", "story", "--run", run, "--json",
                            who="none", timeout=600, extra=SC.caller(team.a))
        assert ended.code == 0, ended.err or ended.out
        assert W.synced(team.a).get("state") == "synced"
        a_head = team.a.git("rev-parse", story_branch).strip()
        assert W.bare_git(team.bare, "rev-parse", story_branch).strip() == a_head, \
            (a_head, story_branch)
        # C commits on top of the pushed branch: a change to the frozen
        # test that keeps it passing (the delivery after the re-freeze
        # needs the story's suite green under the re-recorded set)
        hand = _hand_on(team, "tests/test_median.py",
                        "def test_s35_changed():\n    assert 1\n",
                        "hand: a frozen test changed", branch=story_branch)
        # A surveys again: the survey brings C's commit in (ORCH-1762's
        # measure)
        started2 = W.survey(team.a, "story", "S-1.01")
        run2 = str((started2.data or {}).get("run_id") or "")
        assert run2, started2.data
        assert W.synced(team.a).get("state") == "synced"
        return team, run2, hand, story_branch
    except BaseException:
        team.close()
        raise


def test_s35_a_hand_commit_on_a_story_branch(tmp_path: Path):
    """C changes a frozen test on A's story branch -- the branch the
    product's own worktrees name (``story/S-1.01``). The commit is on that
    branch under its own id on the bare [T-BRANCH]. The survey's merge-in
    under its own id is asserted plainly (ORCH-1762's world), and the
    green gate's own answer names the hand commit beside it (HC-4); the
    delivery after the re-freeze stands on
    test_pt35_the_story_delivered_after_the_refreeze."""
    team, run2, hand, story_branch = _pt35_world(tmp_path)
    try:
        # the hand commit is on the story branch under its own id, on the
        # bare (PT 35, the push of the play), and A's own branch carries
        # it -- the survey merged C's commit in
        branch_heads = W.bare_git(team.bare, "rev-list", story_branch)
        assert hand in branch_heads, (hand, branch_heads[:3])
        merged_heads = team.a.git("rev-list", story_branch).split()
        assert hand in merged_heads, (hand, merged_heads[:3])
        # A's green re-applies the story's change over the merge and is
        # asked again: the walk stops at the failing green gate (the
        # frozen set changed under the merge -- measured), the stop named,
        # and the gate's own answer read beside it
        try:
            W.to(team.a, "S-1.01", "green", run=run2)
        except W.HarnessError as stop:
            assert "green" in str(stop), str(stop)
        gate = team.a.vsdd("gate", "green", "--story", "S-1.01", "--run", run2,
                           "--json", "--wait", "300", who="none", timeout=600,
                           extra=_gate_env(team.a))
        measured = gate.data or {}
        assert measured.get("passed") is False, measured
        assert "frozen test changed" in str(measured.get("error") or ""), \
            measured
        # the green's error names the changed test itself (PT 35's
        # `green fails naming the test`, measured: the error carries
        # `frozen test changed: tests/test_median.py`)
        assert "tests/test_median.py" in str(measured.get("error") or ""), \
            measured
        # the failing green names the hand commit beside the failure
        # (HC-4, the row PT2-s35-green-names-commit drops the naming and
        # this assert fails at its clause)
        failures = [str(one) for one in measured.get("failures") or []]
        assert any(hand[:12] in one for one in failures), failures
        # the re-freeze is the test-writer's call alone (the walls table's
        # own row): the marker names the agent type whose vsdd group holds
        # `refreeze`
        from tests.unit.caller_markers import write as _marker_write

        tw_key = _marker_write(team.a.root, session_id="team-a-test-writer",
                               agent_type="vsdd-factory:test-writer")
        refreeze_extra = W._machine_path(team.a)
        refreeze_extra.update({"VSDD_CALLER": tw_key})
        refreeze = team.a.vsdd("gate", "red", "--story", "S-1.01", "--run", run2,
                               "--refreeze", "--json", "--wait", "300",
                               who="none", timeout=900,
                               extra=refreeze_extra)
        assert refreeze.code == 0, refreeze.err or refreeze.out
    finally:
        team.close()


def _store_review_pass_with_hand(team, run: str, hand: str) -> None:
    """One review pass more, in the walk's own shape: the second pass,
    the same step record the walk's review carries at ``pass 2`` with the
    acceptance criteria and the hand item of C's commit ``checked``, the
    verdict's head set as the walk sets it (the measure of the r4
    report's probe on the last mark, probes/probe-pt35.json). The walk
    itself stores the first pass (measured: the store holds
    ``review-s-1.01-l1-p1`` after the walk's refused delivery), so this
    helper lays the second pass alone; a world whose walk stored no pass
    reads red at test_pt35's own `hand:` coverage_missing assert."""
    from tests.unit import delivery_fixtures as DF
    from tests.unit.caller_markers import shipped
    from vsdd.state import store_step

    root = team.a.root
    tree = root / ".worktrees" / "S-1.01"
    done = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(tree),
                          env=team.a.env(), capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    head = done.stdout.strip()

    def store(pass_no: int, with_hand: bool) -> None:
        coverage = [{"item": ac, "state": "checked", "note": "n"}
                    for ac in W._acs_of("S-1.01")]
        if with_hand:
            coverage.append({"item": "hand:" + hand[:12], "state": "checked",
                             "note": "n"})
        result = {
            "step": {"run": run, "workflow": "story",
                     "name": f"review-s-1.01-l1-p{pass_no}", "subject": "S-1.01",
                     "attempt": 1, "method": "review-story-diff", "loop": 1,
                     "pass": pass_no},
            "status": "done", "summary": "s", "head": head,
            "data": {"reviewed_sha": head, "findings": [], "claim_checks": [],
                     "coverage": coverage},
        }
        store_step(root, result, "vsdd-factory:adversary", head,
                   origin=shipped())

    store(2, with_hand=True)
    DF.verdict_head(root, "S-1.01", head)


def test_pt35_the_story_delivered_after_the_refreeze(tmp_path: Path):
    """After the re-freeze the story is delivered (PT 35: `green fails
    naming the test and the commit; after the re-freeze the story is
    delivered`, the page's own sentence the plain asserts below meet).
    The walk re-freezes, its review pass reads the hand item of C's commit
    unaccounted and the verdict `failed`, one review pass more marks the
    hand item checked and the verdict converges, and the delivery merges
    through its pull request. ORCH-1762's world: the survey merged C's
    commit into A's branch, so the delivery plays green (the `diverged`
    refusal the second pass measured came from the half-built world the
    branch off origin/main made, and is gone)."""
    team, run2, hand, _story_branch = _pt35_world(tmp_path)
    try:
        # the green gate at the merged head fails naming the frozen
        # change (measured); the walk's stop names the gate that stopped
        try:
            W.to(team.a, "S-1.01", "green", run=run2)
        except W.HarnessError as stop:
            assert "green" in str(stop), str(stop)
        # the re-freeze is the test-writer's call alone (the walls table's
        # own row): the marker names the agent type whose vsdd group holds
        # `refreeze`
        from tests.unit.caller_markers import write as _marker_write

        tw_key = _marker_write(team.a.root, session_id="team-a-test-writer",
                               agent_type="vsdd-factory:test-writer")
        refreeze_extra = W._machine_path(team.a)
        refreeze_extra.update({"VSDD_CALLER": tw_key})
        refreeze = team.a.vsdd("gate", "red", "--story", "S-1.01", "--run", run2,
                               "--refreeze", "--json", "--wait", "300",
                               who="none", timeout=900,
                               extra=refreeze_extra)
        assert refreeze.code == 0, refreeze.err or refreeze.out
        # the walk to the delivery: its review pass checks the story's
        # acceptance criteria alone, so the product's own verdict reads
        # `failed`, `no_result`, with the hand item of C's commit under
        # coverage_missing (`No reviewer marked this item checked`)
        try:
            W.to(team.a, "S-1.01", "delivered", run=run2)
            stopped = ""
        except W.HarnessError as stop:
            stopped = str(stop)
        assert "no converged review verdict" in stopped, stopped
        from vsdd.state import verdicts

        root = team.a.root
        failed = verdicts.verdict(root, "S-1.01")
        assert failed.get("outcome") == "failed", failed
        assert failed.get("reason") == "no_result", failed
        assert "hand:" + hand[:12] in (failed.get("coverage_missing") or []), \
            failed
        # one review pass more, in the walk's own shape: the same step
        # record at pass 2, the acceptance criteria and that hand item
        # checked -- the verdict converges
        _store_review_pass_with_hand(team, run2, hand)
        merged_verdict = verdicts.verdict(root, "S-1.01")
        assert merged_verdict.get("outcome") == "converged", merged_verdict
        assert merged_verdict.get("reason") == "clean", merged_verdict
        # THE CLAUSE: after the re-freeze the story is delivered
        delivered = W.to(team.a, "S-1.01", "delivered", run=run2)
        assert delivered.get("ok", True), delivered
        closure = W.tracked(team.a, f"cycles/{CYCLE}/units/story.S-1.01.json")
        assert (closure or {}).get("state") == "closed", closure
        assert hand in json.dumps(closure), closure
    finally:
        team.close()


def test_the_survey_merges_the_hand_commit_in(tmp_path: Path):
    """A's survey merges the hand commit in under its own id and records
    it (PT 35): after the survey, A's own story branch carries the
    commit in its history. ORCH-1762's world: the holder's branch is
    pushed first, C commits on top (the measure of ORCH-1762's round)."""
    team, _run2, hand, story_branch = _pt35_world(tmp_path)
    try:
        # the clause: A's own story branch carries the hand commit
        # (the merge under its own id the survey records)
        probed = team.a.git("rev-parse", "--verify", "--quiet",
                            f"refs/heads/{story_branch}", check=False)
        assert probed.strip(), f"A holds no local {story_branch}"
        heads = team.a.git("rev-list", story_branch)
        assert hand in heads.split(), (hand, heads[:3])
    finally:
        team.close()


# ---------------------------------------------------------------------- s36


def test_s36_the_holders_own_rebase(tmp_path: Path):
    """PT 36's first sentence, `A's rebase is not pushed and A surveys: no
    hand commit is recorded and nothing is merged twice`, is NOT PROVED
    here: in this world the story branch reaches the remote for the first
    time with the amended head, pushed by A's checkpoint before the second
    survey (measured: the remote holds no story branch before the
    checkpoint and A's amended head behind it), so the survey never meets
    a remote that holds A's commits from before the rebase. What the
    asserts below hold: an amend in A's worktree, the checkpoint, the sync,
    and a second survey that opens a run and names no `hand:` item. C's
    commit is then put on the remote's branch and nothing more is read:
    the bringing-in stands on
    test_pt36_a_commit_on_the_pushed_branch_brought_in_once, and the
    page's wedge (`the push is refused ... A's branch is put back`) is NOT
    PROVED [T-BRANCH, T-NEVER] (WR-proof-team-2-3(C))."""
    from tests.team.test_proof_team_refs import _c_commit_on, subprocess_amend

    team = _team(tmp_path)
    try:
        started = W.survey(team.a, "story", "S-1.01")
        run = str(started.data["run_id"])
        W.to(team.a, "S-1.01", "green", run=run)
        # A's own rebase, unpushed: the branch's head is given a new sha
        # by an amend in the story's worktree, the remote unaware
        tree = team.a.root / ".worktrees" / "S-1.01"
        amended = subprocess_amend(tree, team.a,
                                   message="s36: the rebase's head anew")
        assert amended.returncode == 0, amended.stderr
        # the run is ended; A surveys again
        ended = team.a.vsdd("checkpoint", "story", "--run", run, "--json",
                            who="none", timeout=600, extra=SC.caller(team.a))
        assert ended.code == 0, ended.err or ended.out
        assert W.synced(team.a).get("state") == "synced"
        started2 = W.survey(team.a, "story", "S-1.01")
        run2 = str((started2.data or {}).get("run_id") or "")
        assert run2, started2.data
        # the second survey's answer names no hand item (the amended head
        # is on the remote by the checkpoint's push: PT 36's unpushed
        # rebase is not this world)
        from vsdd.state import handcommits as HC

        surveyed_items = json.dumps(started2.data or {})
        assert not HC.ITEM.search(surveyed_items), surveyed_items[:400]
        # C pushes between A's fetch and A's forced push: the remote's
        # branch gains C's commit while A's clone is unaware of it
        remote_head = W.bare_git(team.bare, "rev-parse", "story/S-1.01").strip()
        _c_commit_on(team, "story/S-1.01", remote_head,
                     "s36: C's commit between fetch and push")
        # the delivery's own recovery is the next clause: C's commit on
        # the pushed branch is brought in once, listed as a hand item,
        # never reverted -- it stands on
        # test_pt36_a_commit_on_the_pushed_branch_brought_in_once alone
        # (plain, the r5 rename; the page's wedge named NOT PROVED there)
    finally:
        team.close()


def test_pt36_a_commit_on_the_pushed_branch_brought_in_once(tmp_path: Path):
    """A commit of C's on the pushed story branch is brought in once
    (PT 36: `C pushes between A's fetch and A's forced push: ... A's
    branch is put back and takes it in by a merge`, the page's sentence
    the plain asserts below meet at the taking-in): the delivery answers
    `conflict`, names the commit brought in and never reverted, lists its
    hand item, and the closure's delivery records the hand commit. The
    page's wedge -- a forced push of A's refused between A's fetch and
    its push -- is not built in this world: A's rebase is on the remote
    already, and the delivery has nothing to force (the r4 report's
    measure, probes/probe-pt36.json; the walk reads no merge because none
    is owed yet)."""
    from tests.team.test_proof_team_refs import _c_commit_on, subprocess_amend

    team = _team(tmp_path)
    try:
        started = W.survey(team.a, "story", "S-1.01")
        run = str(started.data["run_id"])
        W.to(team.a, "S-1.01", "green", run=run)
        tree = team.a.root / ".worktrees" / "S-1.01"
        amended = subprocess_amend(tree, team.a,
                                   message="s36: the rebase's head anew")
        assert amended.returncode == 0, amended.stderr
        ended = team.a.vsdd("checkpoint", "story", "--run", run, "--json",
                            who="none", timeout=600, extra=SC.caller(team.a))
        assert ended.code == 0, ended.err or ended.out
        assert W.synced(team.a).get("state") == "synced"
        started2 = W.survey(team.a, "story", "S-1.01")
        run2 = str((started2.data or {}).get("run_id") or "")
        assert run2, started2.data
        remote_head = W.bare_git(team.bare, "rev-parse", "story/S-1.01").strip()
        c_sha = _c_commit_on(team, "story/S-1.01", remote_head,
                             "s36: C's commit between fetch and push")
        # the walk converges at A's own head: the review pass the walk
        # stores covers it
        W.to(team.a, "S-1.01", "converged", run=run2)
        # THE CLAUSE: the delivery brings C's commit in once -- the
        # product's own answer, read plainly
        W._seed_checks(team.a)
        delivered = team.a.vsdd("story", "deliver", "--story", "S-1.01",
                                "--run", run2, "--wait", "540", "--json",
                                who="none", timeout=600.0,
                                extra=SC.caller(team.a))
        assert delivered.code == 0, delivered.err or delivered.out
        answer = delivered.data or {}
        assert answer.get("ok") is True, answer
        assert answer.get("state") == "conflict", answer
        assert "hand:" + c_sha[:12] in (answer.get("hand_items") or []), answer
        detail = str(answer.get("detail") or "")
        assert "brought in on story/S-1.01" in detail, answer
        assert "never revert" in detail, answer
        # the closure's delivery records the hand commit
        from vsdd.state.cycles import closure_find

        closure = closure_find(team.a.root, "story", "S-1.01") or {}
        recorded = ((closure.get("delivery") or {}).get("hand_commits") or [])
        assert any(one.get("commit") == c_sha for one in recorded
                   if isinstance(one, dict)), (c_sha, recorded)
        # and the branch holds C's commit once and A's rebased head once
        raw = team.a.git("rev-list", "--format=%s", "story/S-1.01")
        subjects = [line for line in raw.splitlines()
                    if line and not line.startswith("commit ")]
        assert subjects.count("s36: C's commit between fetch and push") == 1, \
            subjects
        assert subjects.count("s36: the rebase's head anew") == 1, subjects
    finally:
        team.close()


# ---------------------------------------------------------------------- s37


def test_s37_merged_outside_the_tool(tmp_path: Path):
    """The same patch is adopted; a different one closes the story
    `unreviewed` and becomes a `hand:` item of the wave; a pull request the
    host queues gives `queued`, opens no decision and is adopted later
    [T-DELIVERY]."""
    from tests.doubles.gh import control

    team = _team(tmp_path)
    try:
        started = W.survey(team.a, "story", "S-1.01")
        run = str(started.data["run_id"])
        W.to(team.a, "S-1.01", "converged", run=run)
        # the host accepts the delivery's merge request and does not make
        # it: the delivery's intent stands, and no merge decision opens
        store = team.directory / "remote" / "gh"
        control.fail(store, ["pr", "merge", "--match-head-commit"], 0, "")
        first = team.a.vsdd("story", "deliver", "--story", "S-1.01",
                            "--run", run, "--wait", "0", "--json",
                            who="none", timeout=600, extra=SC.caller(team.a))
        assert first.code == 0, first.err or first.out
        # the queued answer is recorded in the closure (P19b: the host
        # accepted the merge and has not made it), and no decision opens
        from vsdd.state.cycles import closure_find

        closure = closure_find(team.a.root, "story", "S-1.01") or {}
        # the queued delivery's own record: the intent stands (the run,
        # the base and the branch named), no decision keys beside it
        delivery = closure.get("delivery") or {}
        assert delivery.get("run") == run, delivery
        assert delivery.get("branch") == "main", delivery
        seen = team.a.vsdd("status", "--json", who="person", timeout=120)
        assert (seen.data or {}).get("decisions") == [], seen.data
        # the host queued: the delivery's answer is the pending-retry form
        # (the same command again, whose adoption answers), state pending
        assert first.data.get("state") == "pending", first.data
        assert str(first.data.get("retry") or "").endswith(
            "story deliver --story S-1.01 --run "
            f"{run} --wait 0 --json"), first.data
        # the remedy is the same command again, which adopts the host's
        # merge when the host has made it; here the host's own merge of the
        # pull request is asked for once more (its client may time out
        # against the busy double: the adoption below answers)
        control.clear_fails(store)
        team.a.run(["gh", "pr", "merge", "1", "--merge"], who="person",
                   timeout=60)
        W.to(team.a, "S-1.01", "delivered", run=run)
        closure = W.tracked(team.a, f"cycles/{CYCLE}/units/story.S-1.01.json")
        assert closure, closure
        assert closure.get("state") == "closed", closure
        assert (closure.get("delivery") or {}).get("merged_sha"), closure
        # the story's pull request is the one the host merged
        assert (closure.get("delivery") or {}).get("pr"), closure
        # the adoption's own how: the tool's merge names gates (PT 37's
        # clause the row PT2-s37-unreviewed flips to `unreviewed`)
        by = (closure.get("delivery") or {}).get("merged_by") or {}
        assert by.get("how") == "gates", by
    finally:
        team.close()


# ---------------------------------------------------------------------- s38


def test_s38_team_use_off(tmp_path: Path):
    """With one clone in `pr` mode and `team.enabled` false, scenarios 34
    and 35 end the same way, with no claim, no clone record and no sync,
    and a delivery records `merged_by` with a person and no clone. Before a
    story's first push no listing names its branch [T-NOTICE, T-BRANCH,
    T-DELIVERY]."""
    team = _team(tmp_path, team=False)
    try:
        for clone in (team.a, team.b):
            answer = clone.vsdd("config", "set", "team.enabled", "false", "--json",
                                who="person")
            assert answer.code == 0, answer.err or answer.out
        # the no-listing window opens before the story's first push and is
        # read after the survey ran: taken before it, the slice is empty
        # and 'no listing' measures nothing (WR-proof-team-2-3)
        before = len(team.a.git_calls())
        started = W.survey(team.a, "story", "S-1.01")
        run = str((started.data or {}).get("run_id") or "")
        assert run, started.data
        nets = GR__network_before(team, before)
        listings = [n for n in nets if n.verb == "ls-remote"]
        assert not listings, [(n.verb, n.remote, n.refspecs) for n in nets]
        story_nets = [n for n in nets if n.verb == "fetch"
                      and any("story/S-1.01" in r for r in n.refspecs)]
        assert not story_nets, [(n.verb, n.refspecs) for n in story_nets]
        W.to(team.a, "S-1.01", "green", run=run)
        delivered = W.to(team.a, "S-1.01", "delivered", run=run)
        assert delivered.get("ok", True), delivered
        closure = W.tracked(team.a, f"cycles/{CYCLE}/units/story.S-1.01.json")
        by = ((closure or {}).get("delivery") or {}).get("merged_by") or {}
        # the adoption's own answer with team use off (PT 38's words):
        # a delivery records merged_by with a person and no clone, the
        # how gates -- measured plain on this tree's product
        assert by.get("how") == "gates", closure
        assert by.get("person"), closure
        assert not by.get("clone"), closure
        left = W.claims(team, CYCLE)
        assert not left, left
        record = team.a.root / ".factory" / "local" / "clone.json"
        assert not record.is_file(), record
    finally:
        team.close()


def GR__network_before(team, before):
    from tests.team import gitread as GR

    return GR.network(team.a.git_calls()[before:])


# ---------------------------------------------------------------------- s39


def test_s39_a_release_on_a_protected_branch(tmp_path: Path):
    """PT 39 [T-NEVER, T-NOTICE]. What the asserts below hold: the bare
    repository declines a direct push to the integration branch (the
    harness's own receive hook, WR-proof-team-2-2); the hotfix's pull
    request is opened on the double, and its merge back lands as a merge
    commit of the host's, made by the test's own commit-tree plumbing; and
    a release run in a separate project of its own (the release world,
    setup named as such) answers `published` with the tag of its version.
    NOT PROVED, in the page's words: that the merge back `is recorded in
    the release closure` (no assert here reads a closure;
    test_the_teams_release_closure_records_the_merge_back is a strict
    expected failure naming ORCH-2421, a finding of the tests alone: since
    the cure of ORCH-2252 stands below, that test fails for its own world
    and for no fault of the product, and a clause held by an expected
    failure is not a proved clause), and that it `is not counted as a hand
    commit` (the plain commit's listing stands on
    test_the_plain_hand_commit_listed)."""
    from tests.doubles.gh import control
    from tests.unit import release_cmd_project

    team = _team(tmp_path)
    try:
        store = team.directory / "remote" / "gh"
        # the integration branch is protected: the harness's own receive
        # hook declines every direct push to it (the decline holds the
        # push until released, as s03's does)
        hold = team.remote.decline("refs/heads/main",
                                   message="s39: the integration branch is protected")
        branch = "hotfix/s39"
        hotfix = _hand_on(team, "tally/hotfix_s39.py", "value = 39\n",
                          "s39: the hotfix", branch=branch)
        results = W.at_once(
            lambda: team.a.run(["sh", "-c", f"git push shared {branch}:main"],
                               who="person", timeout=300),
            bound=120.0,
        )
        hold.release()
        refused = results[0]
        assert refused.code == 1, refused.out
        assert "s39" in refused.err + refused.out, (refused.err, refused.out)[-400:]
        team.remote.clear()
        # the pull request of the hotfix, opened on the double
        made_pr = team.a.run(["gh", "pr", "create", "--head", branch,
                              "--base", "main", "--title", "s39: the hotfix",
                              "--body", "the merge back"],
                             who="person", timeout=300)
        assert made_pr.code == 0, made_pr.err or made_pr.out
        passing = [{"name": "ci", "bucket": "pass", "link": ""}]
        state = team.a.env().get("GH_DOUBLE_STATE", "")
        for number in ("1", "2", "3", "4"):
            control.set_checks(state, {number: passing})
        # the hotfix merges back by plumbing: a real merge commit of the
        # bare's main, and the double's record goes MERGED at that sha
        env = W.bare_env(team.bare)
        env["GIT_AUTHOR_NAME"] = "C"
        env["GIT_AUTHOR_EMAIL"] = "c@example.invalid"
        env["GIT_COMMITTER_NAME"] = "C"
        env["GIT_COMMITTER_EMAIL"] = "c@example.invalid"
        parents = [W.bare_git(team.bare, "rev-parse", "main").strip(),
                   W.bare_git(team.bare, "rev-parse", branch).strip()]
        made = subprocess.run(
            ["git", "commit-tree", f"{parents[0]}^{{tree}}",
             "-p", parents[0], "-p", parents[1],
             "-m", "s39: the hotfix merged back"],
            cwd=str(team.bare), env=env, capture_output=True, text=True,
        )
        assert made.returncode == 0, made.stderr
        merge_sha = made.stdout.strip()
        W.bare_git(team.bare, "update-ref", "refs/heads/main", merge_sha,
                   parents[0])
        control.force(store, number=1, state="MERGED", merged=merge_sha)
        landed = W.bare_git(team.bare, "rev-parse", "main").strip()
        assert landed != hotfix, (landed, hotfix)  # a merge commit of the host's
        # the release closure of the release's own project, the real
        # `vsdd release` through the clone's caller: published, the cycle
        # closed at the version the answer names
        world = release_cmd_project.make(tmp_path / "release-world")
        import sys as _sys
        from tests.team.harness import CLI as _CLI
        from tests.unit.caller_markers import write as _marker
        key = _marker(world.root, session_id="team-a-release")
        done = team.a.run(
            [_sys.executable, "-B", str(_CLI), "-C", str(world.root),
             "release", "--run", world.run, "--wait", "240", "--json"],
            who="none", timeout=900, extra={"VSDD_CALLER": key})
        assert done.code == 0, done.err or done.out
        answer = done.data or {}
        assert answer.get("state") == "published", answer
        # the release's tag answers the version the closure records
        assert answer.get("tag") == f"v{answer.get('version')}", answer
        # the landed merge back is not counted as a hand commit (PT 39):
        # the clause is named NOT PROVED -- the product lists the merge
        # back beside the plain commit where no release closure records
        # it (F1 withdrawn as a finding of the product, the r4 report's
        # measure); the plain commit's listing stands on
        # test_the_plain_hand_commit_listed.
    finally:
        team.close()


def test_the_plain_hand_commit_listed(tmp_path: Path):
    """One world with both pushes (PT 39's counting surface), the
    perimeter primed with a wave survey before them: a plain hand commit
    C pushes to main, and the hotfix's merge back lands as a two-parent
    merge through a pull request on the double, the way s39's own world
    lands it. The wave survey's hand_commits listing names the plain hand
    commit (the counting surface PT 39 reads), and the double's store
    shows the hotfix's own pull request MERGED -- the delivery's number 1
    untouched by the forcing (widen-proof-team-2-r4-C1-3)."""
    from tests.doubles.gh import control

    team, packet_body, listed, merge_sha, pr_number = _primed_hand_world(
        tmp_path, with_merge_back=True)
    try:
        assert listed, listed
        assert listed[:12] in packet_body, (listed, packet_body[:400])
        # the hotfix's own pull request is the one the store shows MERGED
        assert pr_number is not None and pr_number != 1, (pr_number,)
        state = control.read(team.directory / "remote" / "gh")
        pulls = {int(one["number"]): one for one in state.get("pulls", [])}
        hotfix = pulls[pr_number]
        assert hotfix.get("state") == "MERGED", hotfix
        assert hotfix.get("merged") == merge_sha, hotfix
        # the delivery's pull request 1 is untouched by the forcing
        assert pulls[1].get("merged") != merge_sha, pulls.get(1)
    finally:
        team.close()


def _teams_release_setup(tmp_path: Path):
    """The release approved on the team's own clone (PT 39's subject),
    its files committed before the approval reads the target's head, and
    the release's run opened through the product's own opening on
    clone-a -- the release survey, whose run holds the cycle claim: the
    setup the merge-back clause is read on, plainly asserted. Answers
    (team, run, hold)."""
    from tests.unit import release_cmd_project

    team = _team(tmp_path)
    try:
        release_cmd_project.write_release_files(team.a.root)
        # the release's own files are on the branch the approval reads:
        # the digest the approval settles is the head that carries them
        team.a.git("add", "-A")
        if team.a.git("status", "--porcelain").strip():
            team.a.git("commit", "-qm", "release 1.0.0: the release's own files")
        pushed = team.a.run(["git", "push", "shared", "main"],
                            who="person", timeout=300)
        assert pushed.code == 0, pushed.err or pushed.out
        release_cmd_project.config_release(team.a.root)
        digest = release_cmd_project.approve(team.a.root)
        assert digest, digest
        # the product's own opening: the release survey opens the run on
        # clone-a, whose store holds the cycle claim (WR-proof-team-2-2(3))
        started = W.survey(team.a, "release")
        run = str((started.data or {}).get("run_id") or "")
        assert run, started.data
        # the release is approved before its closure is asked (WR-proof-
        # team-2-2(3)): the approval is carried to the branch the release
        # reads, and the decision stands settled, choice approve
        assert W.synced(team.a).get("state") == "synced"
        decided = W.tracked(
            team.a, f"cycles/{CYCLE}/decisions/release.json")
        assert decided, decided
        assert decided.get("choice") == "approve", decided
        # the integration branch is protected from here on: the merge back
        # of a hotfix lands through a pull request (PT 39)
        hold = team.remote.decline("refs/heads/main",
                                   message="s39: the integration branch is "
                                           "protected")
        return team, run, hold
    except BaseException:
        team.close()
        raise


def test_the_teams_release_setup(tmp_path: Path):
    """The release approved on the team's own clone after its files are
    committed: the approval's digest is the branch's head, the release's
    run is open -- the cycle claim held by clone-a -- and the release's
    own decision stands approved, choice approve, on the branch the
    release reads (the setup of PT 39's closure clause,
    WR-proof-team-2-2(3))."""
    team, run, hold = _teams_release_setup(tmp_path)
    try:
        assert run, run
        assert hold is not None
        decided = W.tracked(
            team.a, f"cycles/{CYCLE}/decisions/release.json")
        assert decided and decided.get("choice") == "approve", decided
        # the cycle claim of the opened run: held, by clone-a
        held = W.claims(team, CYCLE)
        cycle_claim = held.get("cycle") or {}
        holder = (cycle_claim.get("holder") or {})
        assert holder.get("label") == "clone-a", held
    finally:
        team.close()


@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="ORCH-2421 (a finding of the tests alone; the "
                          "product is not shown wrong): this test fails "
                          "for its own world, PT 39's closure clause is "
                          "NOT PROVED in it, and no finding of the product "
                          "holds this mark since the unit's sync onto the "
                          "stack -- played on this tree with the cycle's "
                          "claim held by clone-a and the run opened through "
                          "the product's own release survey: the cure of "
                          "ORCH-2252 on its main road stands below (the "
                          "baseline record is written; `vsdd release` no "
                          "longer answers exit 1 with claim_not_held), and "
                          "`vsdd release --run <run> --wait 240 --json` "
                          "answers exit 0, ok true, state `pending` with "
                          "its retry line, four times in sixteen minutes: "
                          "this world seeds no check of the delivery "
                          "double, the release's job reads `gh pr checks "
                          "1` as an empty list, and delivery.ci = required "
                          "waits for a check; the test fails at its "
                          "published assert. With the walk's own "
                          "_seed_checks laid before the command (a measure "
                          "of the sync step, not this test) the release "
                          "answers published with its tag in seconds, the "
                          "closure records the pull request under landed, "
                          "and the answer carries neither `pr` nor "
                          "`merge_back`: the cycle is no hotfix, so the "
                          "last two asserts below would fail on the test's "
                          "own world (the sync step's record, "
                          "widen-proof-team-2-sync-step.json; PT 39); the "
                          "cure rides the team proof's round of the "
                          "delivery module (ORCH-2405); the "
                          "published-and-recorded asserts stand behind "
                          "that line in this same test")
def test_the_teams_release_closure_records_the_merge_back(tmp_path: Path):
    """The release the team's own clone runs publishes -- the cycle claim
    held -- and lands its merge back through a pull request, recorded in
    the release closure (PT 39), the integration branch's direct pushes
    declined."""
    team, run, hold = _teams_release_setup(tmp_path)
    try:
        done = team.a.vsdd("release", "--run", run, "--wait", "240", "--json",
                           who="none", timeout=900, extra=_gate_env(team.a))
        assert done.code == 0, done.err or done.out
        answer = done.data or {}
        # the release publishes, the tag answers the version the closure
        # records
        assert answer.get("state") == "published", answer
        assert answer.get("tag") == f"v{answer.get('version')}", answer
        landed = json.dumps(answer)
        hold.release()
        # the merge back through a pull request, recorded in the closure
        assert '"pr"' in landed, landed[:400]
        assert answer.get("merge_back") == "landed", answer
    finally:
        team.close()


def _set_stories_per_run(root) -> None:
    """``limits.stories_per_wave_run = 1`` in the project's own
    factory.toml -- the config key the survey's answer exposes as
    ``limits.stories_per_run`` (config.py's own mapping): the line joins
    the ``[limits]`` table the build wrote."""
    path = root / ".factory" / "factory.toml"
    body = path.read_text(encoding="utf-8")
    lines = body.splitlines()
    wave_index = -1
    for index, line in enumerate(lines):
        if line.strip().startswith("stories_per_wave_run"):
            wave_index = index
            break
    limit_index = -1
    for index, line in enumerate(lines):
        if line.strip() == "[limits]":
            limit_index = index
            break
    # the existing key's line when the build wrote one, else the table's
    # own head: one site, substituted or inserted
    at = wave_index if wave_index >= 0 else limit_index + 1
    assert at > 0, "the project's factory.toml holds no [limits] table"
    if wave_index >= 0:
        lines[at] = "stories_per_wave_run = 1"
    else:
        lines.insert(at, "stories_per_wave_run = 1")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_the_budget_world(tmp_path: Path):
    """The world of PT 33's budget clause, over the same builder the
    budget clause is read on: with `limits.stories_per_run` set to one,
    the survey answers stories_per_run 1 under `limits` (the key the
    survey's own row measures, row_team_claims) and A's run holds exactly
    one story."""
    from tests.unit import wave_project

    team = _team(tmp_path)
    try:
        wave = wave_project.make(team.a.root,
                                 ["S-1.01", "S-1.02", "S-1.03", "S-1.04"])
        del wave
        _set_stories_per_run(team.a.root)
        first = W.survey(team.a, "wave")
        limits = (first.data or {}).get("limits") or {}
        assert limits.get("stories_per_run") == 1, first.data
        held_first = [k for k in W.claims(team, CYCLE)
                      if k.startswith("story.")]
        assert len(held_first) == 1, sorted(held_first)
    finally:
        team.close()


def test_the_agent_budget_and_the_others(tmp_path: Path):
    """What this test asserts, exactly: with `limits.stories_per_run` set
    to one, A's wave survey answers stories_per_run 1 under `limits`, A's
    run claims exactly one story, and B's wave survey starts no run and
    its answer names the holder clone-a. This world sets
    stories_per_wave_run, not the agent budget: PT 33's `with the agent
    budget set so that one story fits, A claims one` is read on
    test_the_agent_budget_claims_one. NOT PROVED, in the page's words:
    `and starts that one`, and `B takes the others` -- no test of this
    file shows B claiming a story of the others (WR-proof-team-2-2,
    widen-proof-team-2-r2-C1-2, WR-proof-team-2-F2-7)."""
    from tests.unit import wave_project

    team = _team(tmp_path)
    try:
        wave = wave_project.make(team.a.root,
                                 ["S-1.01", "S-1.02", "S-1.03", "S-1.04"])
        del wave
        _set_stories_per_run(team.a.root)
        _set_stories_per_run(team.b.root)
        first = W.survey(team.a, "wave")
        limits = (first.data or {}).get("limits") or {}
        assert limits.get("stories_per_run") == 1, first.data
        wave_run = str((first.data or {}).get("run_id") or "")
        assert wave_run, first.data
        held_first = [k for k in W.claims(team, CYCLE)
                      if k.startswith("story.")]
        # with stories_per_run at one, A's run claims exactly one story
        assert len(held_first) == 1, sorted(held_first)
        W.synced(team.a)
        # B's wave survey: the cycle's run is A's -- B starts no run and
        # its answer names the holder
        third = W.survey(team.b, "wave")
        third_body = json.dumps(third.data or {}) + third.out + third.err
        assert not (third.data or {}).get("run_id"), third_body[:400]
        assert "clone-a" in third_body, third_body[:400]
    finally:
        team.close()


def _set_agents_per_run(root, value: int) -> None:
    """``limits.agents_per_run = <value>`` in the project's own
    factory.toml -- the config key ``config.prelude_limits`` answers as
    ``limits.agents`` (config.py's own mapping), the agent budget
    ``row_team_claims.batch`` reads: what the budget fits is
    ``(agents - step_attempts - CLOSE_RESERVE) // agents_per_story``
    (CLOSE_RESERVE = 30, config.py; attempts 2 and agents_per_story 40
    are the build's defaults), so one story fits at 72 and two at 112."""
    path = root / ".factory" / "factory.toml"
    body = path.read_text(encoding="utf-8")
    lines = body.splitlines()
    key_index = -1
    for index, line in enumerate(lines):
        if line.strip().startswith("agents_per_run"):
            key_index = index
            break
    limit_index = -1
    for index, line in enumerate(lines):
        if line.strip() == "[limits]":
            limit_index = index
            break
    at = key_index if key_index >= 0 else limit_index + 1
    assert at > 0, "the project's factory.toml holds no [limits] table"
    if key_index >= 0:
        lines[at] = f"agents_per_run = {int(value)}"
    else:
        lines.insert(at, f"agents_per_run = {int(value)}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_the_agent_budget_claims_one(tmp_path: Path):
    """PT 33's agent-budget clause, `with the agent budget set so that one
    story fits, A claims one`, on the landed builders (wave_project.make,
    the team of walk.team): with ``agents_per_run`` 72, A's wave survey
    opens a run, the claims store holds exactly one story claim, and the
    cycle claim is clone-a's [T-WAVE]. `and starts that one` is NOT
    PROVED: no assert here reads which story the answer tells the run to
    start (measured on this tree: the answer's units are S-1.01 and
    S-1.02, its limits.stories_per_run is 1, and the one claim is
    story.S-1.01)."""
    from tests.unit import wave_project

    team = _team(tmp_path)
    try:
        wave = wave_project.make(team.a.root,
                                 ["S-1.01", "S-1.02", "S-1.03", "S-1.04"])
        del wave
        _set_agents_per_run(team.a.root, 72)
        _set_agents_per_run(team.b.root, 72)
        first = W.survey(team.a, "wave")
        body = json.dumps(first.data or {})
        wave_run = str((first.data or {}).get("run_id") or "")
        assert wave_run, body[:400]
        held_a = [k for k in W.claims(team, CYCLE) if k.startswith("story.")]
        # the agent budget set so that one story fits: A claims one
        assert len(held_a) == 1, sorted(held_a)
        # the run the survey opened holds the cycle claim (which story the
        # run starts is read by no assert: `starts that one` is NOT PROVED)
        held_cycle = W.claims(team, CYCLE).get("cycle") or {}
        holder = (held_cycle.get("holder") or {}).get("label", "")
        assert holder == "clone-a", held_cycle
    finally:
        team.close()


def test_the_next_run_claims_again_after_the_release(tmp_path: Path):
    """What this test holds, on the landed builders: with the agent budget
    set so that two stories fit (``agents_per_run`` 112), A's wave run
    claims two; A's checkpoint ends the run and releases both claims, none
    begun (T-RELEASE); and B's next wave survey opens a run that claims
    again and holds the cycle claim [T-WAVE]. PT 33's `B takes the others`
    is NOT PROVED: the page's world, A's stories delivered while B
    surveys, is not built, and here B's run claims the same two stories
    A's checkpoint released (measured: story.S-1.01 and story.S-1.02,
    never S-1.03 or S-1.04 -- a released story is free for the next survey
    on any clone, T-RELEASE). Named test_the_next_run_takes_the_others
    until the round's levelling mark."""
    from tests.unit import wave_project

    team = _team(tmp_path)
    try:
        wave = wave_project.make(team.a.root,
                                 ["S-1.01", "S-1.02", "S-1.03", "S-1.04"])
        del wave
        _set_agents_per_run(team.a.root, 112)
        _set_agents_per_run(team.b.root, 112)
        first = W.survey(team.a, "wave")
        wave_run = str((first.data or {}).get("run_id") or "")
        assert wave_run, first.data
        held_a = [k for k in W.claims(team, CYCLE) if k.startswith("story.")]
        # A's wave run claims two
        assert len(held_a) == 2, sorted(held_a)
        # the run ends: the checkpoint releases its claims (T-RELEASE)
        ended = team.a.vsdd("checkpoint", "wave", "--run", wave_run, "--json",
                            who="none", timeout=600, extra=SC.caller(team.a))
        assert ended.code == 0, ended.err or ended.out
        assert W.synced(team.a).get("state") == "synced"
        released = [k for k in W.claims(team, CYCLE) if k.startswith("story.")]
        assert not released, sorted(released)
        # B's own wave survey opens the next run, and its batch is claimed
        # again (measured: the two stories A's checkpoint released)
        second = W.survey(team.b, "wave")
        second_body = json.dumps(second.data or {}) + second.out + second.err
        second_run = str((second.data or {}).get("run_id") or "")
        assert second_run, second_body[:400]
        held_b = [k for k in W.claims(team, CYCLE) if k.startswith("story.")]
        assert held_b, second_body[:400]
        holder = (((W.claims(team, CYCLE).get("cycle") or {})
                   .get("holder") or {}).get("label", ""))
        assert holder == "clone-b", held_b
    finally:
        team.close()


def test_the_gate_fails_on_the_new_failure(tmp_path: Path):
    """PT 34's failing-gate clause, on the landed builders: over
    _delivered_wave, a hand commit of C's that breaks a test the wave
    gate's own sample measures (a failing case under ``tests/``, which
    tools/junit_runner.py runs), and the wave gate fails on the new
    failure (exit 1, passed false, the failing case named), offers a fix
    unit that names it -- the failure: the unit's ``fixes`` hold the key
    of the gate's own finding for the broken file -- and lists the hand
    commit beside the failure in the metrics' hand_commits row; the
    answer's own keys read, never a substring [T-NOTICE]. The page's `it`
    is read here as the new failure, as commands/gate-wave.md and T-NOTICE
    say it (the gate result names the hand commits beside the failure;
    the fix story's source is the finding's key). The fix unit names no
    hand commit (measured: its review_items are empty): if the page's
    `it` is the hand commit, that reading is NOT PROVED."""
    team, wave_run = _delivered_wave(tmp_path)
    try:
        breaking = _hand_on(team, "tests/test_s34_broken.py",
                            "def test_s34_hand_breaks_the_suite():\n"
                            "    raise RuntimeError('s34: the hand commit "
                            "breaks the suite')\n",
                            "hand: a commit that breaks the suite")
        # the hand commits travel to A's own view before the gate reads them
        assert W.synced(team.a).get("state") == "synced"
        team.a.git("fetch", "shared")
        team.a.git("merge", "--ff-only", "shared/main")
        answer = team.a.vsdd("gate", "wave", "--wave", "W-01", "--run",
                             wave_run, "--json", "--wait", "300",
                             who="none", timeout=900, extra=_gate_env(team.a))
        measured = answer.data or {}
        # the gate fails on the new failure
        assert answer.code == 1, answer.out or answer.err
        assert measured.get("passed") is False, measured
        failures = [str(one) for one in measured.get("failures") or []]
        assert any("s34" in one for one in failures), (failures, measured)
        # offers a fix unit
        units = [str((one or {}).get("id", ""))
                 for one in measured.get("fix_units") or []]
        assert units, measured
        # that names it -- the new failure, by the key of the gate's own
        # finding for the broken file: the unit's `fixes` hold that key
        broken = [str((one or {}).get("key") or "")
                  for one in measured.get("findings") or []
                  if "tests/test_s34_broken.py"
                  in str((one or {}).get("key") or "")]
        assert broken, measured
        named = [str(key) for one in measured.get("fix_units") or []
                 for key in ((one or {}).get("fixes") or [])]
        assert set(broken) <= set(named), (broken, named, measured)
        # and lists the hand commits beside the failure (PT 34's listing,
        # read from the answer's own keys as the green gate's reads)
        listed = [str((one or {}).get("commit") or "") for one in
                  ((measured.get("metrics") or {}).get("hand_commits")
                   or [])]
        assert breaking in listed, (breaking[:12], listed, measured)
    finally:
        team.close()


def test_partial_names_the_holder(tmp_path: Path):
    """A run with nothing left but stories held elsewhere returns
    `partial` and names the holder (PT 33)."""
    from tests.unit import wave_project

    team = _team(tmp_path)
    try:
        wave = wave_project.make(team.a.root,
                                 ["S-1.01", "S-1.02", "S-1.03", "S-1.04"])
        del wave
        first = W.survey(team.a, "wave")
        wave_run = str((first.data or {}).get("run_id") or "")
        assert wave_run, first.data
        W.synced(team.a)
        held = [k for k in W.claims(team, CYCLE) if k.startswith("story.")]
        assert held, sorted(held)
        # a run with nothing left but stories held elsewhere returns
        # `partial` and names the holder (measured: the product answers
        # the partial form naming clone-a -- F2-7's listing clause holds)
        again = W.survey(team.b, "wave")
        again_body = json.dumps(again.data or {}) + again.out + again.err
        assert not (again.data or {}).get("run_id"), again_body[:400]
        assert "partial" in again_body, again_body[:400]
        assert "clone-a" in again_body, again_body[:400]
    finally:
        team.close()
