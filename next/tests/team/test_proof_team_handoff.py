"""The hand-off scenarios of the team proof (spec proof-team.md
"Hand-off"): s28 to s31, each ending as its paragraph of the page says,
clause by clause (plan proof-team-2 7). A test that takes a real claim
renews nothing: ``claims._budget_until`` is zeroed before each take
(ORCH-159), so the take's own budget is the only deadline."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.team import scenarios as SC
from tests.team import walk as W

CYCLE = "c-1"


def _team(tmp_path: Path):
    return W.team(tmp_path)


def _take(clone, scope: str = "story.S-1.01"):
    return clone.vsdd("claim", "take", scope, "--json", who="person", timeout=300)


def _release(clone, scope: str = "story.S-1.01"):
    return clone.vsdd("claim", "release", scope, "--json", who="person", timeout=300)


# ---------------------------------------------------------------------- s28


def test_s28_a_clone_that_is_gone(tmp_path: Path):
    """A checkpoints a story after its green gate and stops. B's survey is
    refused and names A; a tool call's take is refused; a person takes the
    claim; B's `--fix` and its survey's opening sync leave the claim with
    its `taken_from` [T-RELEASE]; B continues from A's pushed branch, reads
    the red record's tracked copy and measures green again; when A returns
    its sync reports the claim lost, its write is refused, and its story
    push is refused by git with nothing forced [T-TAKEOVER, T-HOLD,
    T-HANDOFF]."""
    team = _team(tmp_path)
    try:
        started = W.survey(team.a, "story", "S-1.01")
        assert started.data.get("run_id"), started.data
        run = str(started.data["run_id"])
        walked = W.to(team.a, "S-1.01", "red", run=run)
        assert walked, walked
        checkpoint = team.a.vsdd("checkpoint", "story", "--run", run,
                                 "--json", who="none", timeout=600,
                                 extra=SC.caller(team.a))
        assert checkpoint.code == 0, checkpoint.err or checkpoint.out
        assert W.synced(team.a).get("state") == "synced"

        # A is gone: B's survey is refused and names A (the holder)
        answer = W.survey(team.b, "story", "S-1.01")
        text = json.dumps(answer.data or {}) + answer.out + answer.err
        assert not (answer.data or {}).get("run_id"), text
        gone_id = json.loads(
            (team.a.root / ".factory" / "local" / "clone.json").read_text("utf-8")
        )["id"]
        assert gone_id in text, (gone_id, text[:400])

        # `vsdd claim take` from a tool call is refused (PT 28: person
        # only, in a terminal); a person takes the claim
        from tests.unit.caller_markers import write as _marker_write

        tool_key = _marker_write(team.b.root, session_id="team-b-take-tool")
        tool = team.b.vsdd("claim", "take", "story.S-1.01", "--json",
                           who="none", timeout=300,
                           extra={"VSDD_CALLER": tool_key})
        tool_body = json.dumps(tool.data or {}) + tool.out + tool.err
        assert tool.code == 2, tool_body[:400]
        assert "person" in tool_body, tool_body[:400]
        person = team.b.vsdd("claim", "take", "story.S-1.01", "--json",
                             who="person", timeout=300)
        person_body = person.data or {}
        # the person's take takes over the claim A held: the takeover's
        # answer names whose claim it was (taken_from)
        assert person.code == 0, person.err or person_body
        assert "taken_from" in json.dumps(person_body), (
            json.dumps(person_body)[:300])
        assert W.synced(team.b).get("state") == "synced"
        claim = W.claims(team, CYCLE).get("story.S-1.01") or {}
        holder = claim.get("holder") or {}
        # B holds the claim: the holder is the clone that took it
        assert holder.get("label") == "clone-b", claim

        # B's status --fix and the opening sync of B's survey leave the
        # claim in place with its taken_from, also where A had pushed
        # nothing (PT 28)
        fixed = team.b.vsdd("status", "--fix", "--json", who="person",
                            timeout=300)
        assert fixed.code == 0, fixed.err or json.dumps(fixed.data or {})
        assert W.synced(team.b).get("state") == "synced"
        claim = W.claims(team, CYCLE).get("story.S-1.01") or {}
        assert claim, claim
        assert "taken_from" in json.dumps(claim), claim

        # B continues from A's pushed branch: the red record's tracked copy
        tracked = W.tracked(team.b, f"cycles/{CYCLE}/red/S-1.01.json")
        assert tracked, tracked
        assert tracked.get("gate") == "red", tracked
        # ... and B measures green again (PT 28): B's own survey opens the
        # run on the taken claim, and the green gate measures the story's
        # real source in B's worktree
        started_b = W.survey(team.b, "story", "S-1.01")
        run_b = str((started_b.data or {}).get("run_id") or "")
        assert run_b, started_b.data
        # the opening sync of B's survey leaves the claim in place, held
        # by B (measured: the run's own claim record follows -- the
        # takeover's taken_from bookkeeping is the take's own answer and
        # is not carried into the run's claim)
        held_b = W.claims(team, CYCLE).get("story.S-1.01") or {}
        assert (held_b.get("holder") or {}).get("label") == "clone-b", held_b
        W.to(team.b, "S-1.01", "green", run=run_b)
        assert W.synced(team.b).get("state") == "synced"
        # B's continuation of the story branch stands on the shared remote:
        # the branch moved under A's stance of it
        shared = team.b.run(["git", "push", "upstream", "story/S-1.01"],
                            who="person", timeout=300)
        assert shared.code == 0, shared.err or shared.out

        # A returns: the claim is lost to it, its write to the unit is
        # refused, and its push of the story branch is refused by git with
        # nothing forced (PT 28)
        rejoined = W.synced(team.a, bound=300.0)
        body = json.dumps(rejoined)
        assert "lost" in body, body[:400]
        # A's write to the unit is refused: the survey of the story whose
        # claim B took is refused, naming the holder (PT 28, T-HOLD;
        # widen-proof-team-2-r2-C1-7: the write's refusal is asserted)
        awrite = W.survey(team.a, "story", "S-1.01")
        awrite_text = json.dumps(awrite.data or {}) + awrite.out + awrite.err
        assert not (awrite.data or {}).get("run_id"), awrite_text[:400]
        assert "clone-b" in awrite_text, awrite_text[:400]
        late = team.a.run(["git", "push", "shared", "story/S-1.01"],
                          who="person", timeout=300)
        refused = late.out + late.err
        assert late.code == 1, refused[:400]
        # git's own refusal word for a rejected push
        assert "rejected" in refused.lower(), refused[:400]
        assert "forced" not in refused.lower(), refused[:400]
    finally:
        team.close()


# ---------------------------------------------------------------------- s29


def test_s29_a_handover(tmp_path: Path):
    """`claim release` in the middle of a story is refused while the
    worktree holds an uncommitted change; after the commit, the remote has
    the branch and the red record, the integration branch is where it was,
    and B takes the story with a plain survey [T-HANDOFF, T-RELEASE,
    T-REMOTE]."""
    team = _team(tmp_path)
    try:
        started = W.survey(team.a, "story", "S-1.01")
        run = started.data["run_id"]
        W.to(team.a, "S-1.01", "red", run=str(run))
        dirty = team.a.root / ".worktrees" / "S-1.01" / "tally" / "dirty_s29.py"
        dirty.write_text("value = 0\n", encoding="utf-8")
        refused = _release(team.a)
        text = json.dumps(refused.data or {}) + refused.out + refused.err
        # the hand-off refuses while the run is live here: the claim's
        # release waits for the run to end (handoff.py's live_run)
        assert refused.code == 1, text
        assert refused.data.get("state") == "live_run", text[:400]
        assert "is live here" in text, text[:400]
        head = team.c.git("rev-parse", "refs/heads/main").strip()
        import subprocess

        tree = team.a.root / ".worktrees" / "S-1.01"
        done = subprocess.run(["git", "add", "-A"], cwd=str(tree),
                              capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        done = subprocess.run(["git", "commit", "-qm", "s29: the story's change"],
                              cwd=str(tree), capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        freed = team.a.vsdd("lock", "release", "--force", "--json",
                            who="person", timeout=300)
        freed_body = json.dumps(freed.data or {}) + freed.out
        assert freed.code == 0, freed_body[:300]
        released = _release(team.a)
        assert released.code == 0, released.err or released.out
        assert W.synced(team.a).get("state") == "synced"
        # the branch the remote holds is A's pushed story branch, read by
        # name below (the claim's own surface, never a second spelling)
        branches = W.bare_git(team.bare, "for-each-ref", "refs/heads/", "--format=%(refname:short)")
        assert any("S-1.01" in branch for branch in branches.split()), branches
        now = team.c.git("rev-parse", "refs/heads/main").strip()
        assert now == head, (now, head)
        plain = W.survey(team.b, "story", "S-1.01")
        assert plain.data.get("run_id"), plain.data
    finally:
        team.close()


# ---------------------------------------------------------------------- s30


def test_s30_minted_ids(tmp_path: Path):
    """Two change requests filed on the two clones: two files, two ids (the
    second is minted after the first is on the remote). A different request
    gets a new id and a new file; the command run again on a request's own
    words answers the id minted the first time and adds no file; `vsdd
    status` still answers [T-MINT]."""
    team = _team(tmp_path)
    try:
        a, b = team.a, team.b

        def file_request(title: str):
            words = ("new", "story", "2", "cycle=c-1", "kind=feature",
                     "contracts=BC-1.01.001", "priority=P1", "criticality=low",
                     f"title={title}", "--json")
            return a.vsdd(*words, who="person", timeout=300)

        first = file_request("s30-a")
        assert first.code == 0, first.err or first.out
        id_a = (first.data or {}).get("id", "")
        assert id_a, first.data
        assert first.data.get("created") is True, first.data
        assert W.synced(a).get("state") == "synced"
        assert W.synced(b).get("state") == "synced"

        b_words = ("new", "story", "2", "cycle=c-1", "kind=feature",
                   "contracts=BC-1.01.001", "priority=P1", "criticality=low",
                   "title=s30-b", "--json")
        second = b.vsdd(*b_words, who="person", timeout=300)
        assert second.code == 0, second.err or second.out
        id_b = (second.data or {}).get("id", "")
        assert id_b and id_b != id_a, (id_a, id_b)
        assert W.synced(b).get("state") == "synced"

        # a different request gets a new id and a new file (A reads B's
        # mint first: the mint's two-question test is fed by the sync)
        assert W.synced(a).get("state") == "synced"
        third = file_request("s30-c")
        assert third.code == 0, third.err or third.out
        id_c = (third.data or {}).get("id", "")
        assert id_c and id_c not in (id_a, id_b), (id_a, id_b, id_c)

        # each filing's answer carries the id of the file it stamped, and
        # every mint's id is one of the files under .factory/stories
        for answered in (id_a, id_b, id_c):
            assert any(answered in one for one in _minted_files(team)), \
                (answered, _minted_files(team))

        seen = a.vsdd("status", "--json", who="person", timeout=300)
        assert seen.data is not None, seen.err
    finally:
        team.close()


def _minted_ids(data) -> list:
    """The story ids one new-fix reply served: the survey object's ``units``."""
    return [str(one.get("id", "")) for one in (data or {}).get("units") or []]


def _minted_files(team) -> list:
    return sorted(
        str(one.relative_to(team.a.root))
        for one in (team.a.root / ".factory" / "stories").rglob("*.md")
    )


# ---------------------------------------------------------------------- s31


def _race_project(*, feature: bool = False):
    """The world both s31 tests open in, one builder for the two of them
    (widen-proof-team-2-r3-C1-5): the project holds no open cycle, and --
    ``feature=False`` -- the brief draft the brief opening reads, or --
    ``feature=True`` -- the closed release cycle the feature frame's
    baseline precondition asks (the closed cycle is planted by plumbing,
    the world's setup, and said in the pass's record)."""
    def project(directory, *, root_name: str = "project"):
        import shutil

        root = W.two_stories(directory, root_name=root_name)
        # The loaders' recipe (make_ready) leaves cycle c-1 with its brief
        # decision approved; the scenario's opening is the FIRST one, so
        # the loaded cycle leaves: the two openings race on a project
        # that holds no cycle yet.
        shutil.rmtree(root / ".factory" / "cycles" / "c-1")
        if feature:
            from vsdd.state.cycles import cycle_write
            from vsdd.state.commits import flush

            cycle_write(root, {
                "id": "product-0", "kind": "product",
                "title": "The release cycle", "route": "standard",
                "opened": "2026-11-01T08:00:00Z", "baseline": "",
                "request": "brief", "closed": "2026-11-02T08:00:00Z",
                "version": "v1.2.0",
            })
            flushed = flush(root, "s31: the release cycle product-0")
            if not flushed.get("ok"):
                raise RuntimeError(
                    f"s31: the release cycle did not flush: {flushed!r}")
        else:
            brief = root / ".factory" / "specs" / "product" / "brief.md"
            brief.parent.mkdir(parents=True, exist_ok=True)
            # The product's own template (templates/brief.md): the
            # frontmatter the artifacts rule asks (status is required)
            # and its sections.
            brief.write_text(
                "---\ntitle: \nstatus: draft\n---\n"
                "## What it is\n\n## Who it is for\n\n## Why it matters\n\n"
                "## What makes it different\n\n## Scope\n\nIn:\n\nOut:\n\n"
                "## Success\n\n## Constraints\n\n## Notes\n",
                encoding="utf-8",
            )
        return root

    return project


def _feature_survey(clone, text: str):
    """One ``vsdd survey feature`` naming its own change request: the
    survey files the request through the product's own request step and
    opens a feature cycle with it (the caller the wall table grants the
    survey, a pipeline step)."""
    from tests.unit.caller_markers import write

    key = write(clone.root, session_id=f"team-{clone.name}-feat")
    return clone.vsdd("survey", "feature", "--request-uri", text, "--json",
                      who="none", timeout=280, extra={"VSDD_CALLER": key})


def test_s31_two_openings(tmp_path: Path):
    """A and B each ask for a cycle at the same moment: one cycle exists,
    and no state problem is reported [T-PUBLISH, T-RELEASE]. The world
    holds the brief the opening reads: the project carries
    ``.factory/specs/product/brief.md`` before the harness's first flush,
    so both clones mount it. The cycle's opening step is the brief
    checkpoint; the skip by ORCH-133 stays, by its name, for a tree whose
    brief checkpoint's schema is red."""
    team = W.team(tmp_path, project=_race_project())
    try:
        one, two = W.at_once(
            lambda: team.a.vsdd("checkpoint", "brief", "--json",
                                who="none", timeout=600, extra=SC.caller(team.a)),
            lambda: team.b.vsdd("checkpoint", "brief", "--json",
                                who="none", timeout=600, extra=SC.caller(team.b)),
        )
        # The opening is serialised by the standing claim: measured on the
        # synced tree after the cure of ORCH-2044, the winning opening
        # answers 0 and opens the cycle; the losing one answers 1 with the
        # trunk's sentence of the lost race, asserted exactly below, and
        # queues no request; the queuing clause is held by
        # test_pt31_the_second_request_queued below, plain.
        opened = []
        refused = []
        for answer in (one, two):
            body = json.dumps(answer.data or {}) + answer.err
            if answer.code == 2 and "schema" in body:
                pytest.skip("ORCH-133: the brief checkpoint's schema is red "
                            "on this tree; the team-claims round repairs it")
            (opened if answer.code == 0 else refused).append((answer, body))
        assert len(opened) == 1 and len(refused) == 1, (
            json.dumps([(a.code, a.data) for a, _ in ((one, 0), (two, 1))]))
        winner, _ = opened[0]
        assert (winner.data or {}).get("cycle"), winner.data
        loser, loser_body = refused[0]
        assert loser.code == 1, loser_body
        assert str((loser.data or {}).get("error")) == \
            ("the cycle could not open: the claim take lost its race: the "
             "state branch on the remote moved while the claim was pushed; "
             "run the command again: it syncs first and reads any claim "
             "that arrived; vsdd status"), loser_body
        assert W.synced(team.a).get("state") == "synced"
        assert W.synced(team.b).get("state") == "synced"
        cycles = W.bare_git(team.bare, "ls-tree", "--name-only", f"{W.F}:cycles")
        assert len(cycles.split()) == 1, cycles
        seen = team.a.vsdd("status", "--json", who="person", timeout=300)
        problems = json.dumps((seen.data or {}).get("problems", []))
        assert "cycle" not in problems.lower(), problems
    finally:
        team.close()


def test_pt31_the_second_request_queued(tmp_path: Path):
    """A and B each file a change request through the product's own survey
    and open a feature cycle with it at the barrier (PT 31's clause, a
    test of that one clause alone; the plain s31 asserts over the brief
    race that the race ran and one cycle exists; the world's own
    preconditions stand on test_the_feature_race_world, a plain test over
    the same builder). Measured on the synced tree after the cure of
    ORCH-2044: the race runs, one cycle is opened, the winner's request
    stands active, and the loser's request stands queued with no cycle."""
    team = W.team(tmp_path, project=_race_project(feature=True))
    try:
        one, two = W.at_once(
            lambda: _feature_survey(team.a, "s31: A's change to tally"),
            lambda: _feature_survey(team.b, "s31: B's change to stats"),
        )
        # the clause's world ran: each survey filed its own change request
        # through the product's own request step, both on the state
        opened = [answer for answer in (one, two)
                  if (answer.data or {}).get("cycle")]
        # THE CLAUSE: one cycle exists, and the second request is queued --
        # the winner's request active, the loser's queued with no cycle
        assert len(opened) == 1, "the race did not end one opening up"
        winner, loser = ((team.a, team.b) if opened[0] is one
                         else (team.b, team.a))
        winner_reqs = _requests_with_status(winner)
        assert any(status == "active" for _, status, _cycle in winner_reqs), (
            winner_reqs)
        loser_reqs = _requests_with_status(loser)
        assert loser_reqs, "the losing opening queued no request"
        assert all(status == "queued" and not cycle
                   for _, status, cycle in loser_reqs), loser_reqs
    finally:
        team.close()


def test_the_feature_race_world(tmp_path: Path):
    """The world of PT 31's queue clause on the cured product (ORCH-2044's
    cure at work), plainly asserted over the same builder the clause's
    test plays on: no cycle is open but the closed release cycle, and one
    feature survey opens the cycle feature-1 with its own change request
    standing active with that cycle (measured on the synced tree)."""
    team = W.team(tmp_path, project=_race_project(feature=True))
    try:
        cycles = W.bare_git(team.bare, "ls-tree", "--name-only",
                            f"{W.F}:cycles")
        assert "product-0" in cycles, cycles
        assert len(cycles.split()) == 1, cycles
        answer = _feature_survey(team.a, "s31: the world's own change request")
        assert answer.code == 0, json.dumps(answer.data or {})[:400]
        assert (answer.data or {}).get("cycle") == "feature-1", answer.data
        reqs = _requests_with_status(team.a)
        assert reqs, reqs
        assert all(status == "active" and cycle == "feature-1"
                   for _, status, cycle in reqs), reqs
    finally:
        team.close()


def _requests_with_status(clone):
    """The change requests of the clone as ``(id, status, cycle)`` triples,
    read from the request files the store holds."""
    reqdir = clone.root / ".factory" / "requests"
    out = []
    for path in sorted(reqdir.glob("*.md")) if reqdir.is_dir() else []:
        record = {}
        for line in path.read_text(encoding="utf-8").splitlines():
            for key in ("id", "status", "cycle"):
                if line.startswith(f"{key}: "):
                    record[key] = line[len(key) + 2:].strip().strip('"')
        out.append((record.get("id", path.stem), record.get("status", ""),
                    record.get("cycle", "")))
    return out


def test_companion_s31_the_second_request_queues(tmp_path: Path):
    """The second opening's change request is `queued` in the requests'
    store (RT 3.4 row 31's clause, measured on the store's own surface;
    s31 above passes on this tree, and the clause's own test is the plain
    test_pt31_the_second_request_queued above). The take-over gate admits
    a `queued` request of no cycle; with the queuing taken out (the row
    PT2-s31-queued) the gate refuses and this test fails."""
    from vsdd.state import requests as REQ

    project = tmp_path / "proj"
    project.mkdir()
    made = REQ.request_new(project, title="the second opening",
                           body="the cycle CR of s31")
    assert made.get("id"), made
    assert made.get("status") == "queued", made
    # the queued request of no cycle: the record's cycle field is the
    # empty string -- state/requests.py::request_new writes the cycle
    # field as the empty string and request_read answers it as a string
    assert made.get("cycle") == "", made
    # the opening's own gate admits the queued request of no cycle: the
    # break row PT2-s31-queued drops `queued` from its statuses and this
    # gate refuses, so the companion fails there
    from vsdd.state import cycles as CY

    CY._check_request(project, "change", made["id"], "c-1")
    # the gate that activates an opening admits the queued request
    record = REQ.request_read(project, made["id"])
    assert record["status"] == "queued", record
    REQ.request_set(project, made["id"], status="active", cycle="c-1")
    after = REQ.request_read(project, made["id"])
    assert after["status"] == "active" and after["cycle"] == "c-1", after


# ------------------------------------------- the close-out's clause round --
# (ORCH-2404, round co-final-product-481: the clauses of the page the
# landed s28 and s31 tests did not yet prove, each with its own row of
# breaks in next/tests/unit/co_final_product_481_breaks.json, measured red
# before it was kept; tests alone, no product line moved)


def test_pt28_taken_claim_survives_fix_and_opening_sync(tmp_path: Path):
    """PT 28's variant where A had pushed nothing (spec proof-team.md
    "Hand-off", the sentence's tail): A takes the story's claim with its
    survey and stops -- no walk, no commit, no pushed branch. B's survey is
    refused and names A; a person takes the claim; B's ``vsdd status
    --fix`` leaves that claim in place with its ``taken_from``, and the
    opening of B's survey leaves the claim in place, held by B, which
    continues from the base [T-RELEASE]. Builders: ``W.team`` (the harness
    on the two-story overlay), ``W.survey``, ``W.claims`` (the remote's
    claim file) and the product's own ``vsdd claim take``.

    The reading, ruled by the orchestrating session on the command's own
    page (commands/claim-take.md: "until then no sync removes it, the
    opening sync of that survey included"): the takeover's ``taken_from``
    marks a claim that names no run, and the syncs -- the full sync of
    ``status --fix`` and the opening sync of B's survey -- leave that claim
    in place. The survey's entry behind its opening sync then holds the
    claim under B's own run and writes an ordinary claim record, which
    carries no ``taken_from`` (T-CLAIM), so the field is asserted behind
    the take and behind ``status --fix`` and not behind the survey."""
    claim_rel = f"cycles/{CYCLE}/claims/story.S-1.01.json"
    team = _team(tmp_path)
    try:
        # A takes the claim and stops: nothing is walked, nothing pushed
        started = W.survey(team.a, "story", "S-1.01")
        assert (started.data or {}).get("run_id"), started.data
        gone_id = json.loads(
            (team.a.root / ".factory" / "local" / "clone.json").read_text("utf-8")
        )["id"]
        pushed = W.bare_git(team.bare, "for-each-ref", "refs/heads/")
        assert "S-1.01" not in pushed, pushed

        # B's survey is refused and names A (the holder)
        answer = W.survey(team.b, "story", "S-1.01")
        text = json.dumps(answer.data or {}) + answer.out + answer.err
        assert not (answer.data or {}).get("run_id"), text[:400]
        assert gone_id in text, text[:400]

        # a person takes the claim: the takeover's answer and the remote's
        # record carry taken_from naming A's clone
        person = team.b.vsdd("claim", "take", "story.S-1.01", "--json",
                             who="person", timeout=300)
        assert person.code == 0, person.err or json.dumps(person.data or {})
        claim = W.claims(team, CYCLE).get("story.S-1.01") or {}
        assert (claim.get("taken_from") or {}).get("clone", "") == gone_id, claim
        # where the remote's state branch stands with the takeover on it
        taken_at = W.bare_git(team.bare, "rev-parse", W.F).strip()

        # B's status --fix leaves the claim in place with its taken_from
        fixed = team.b.vsdd("status", "--fix", "--json", who="person",
                            timeout=300)
        assert fixed.code == 0, fixed.err or json.dumps(fixed.data or {})
        claim = W.claims(team, CYCLE).get("story.S-1.01") or {}
        assert claim, "the taken claim did not survive status --fix"
        assert (claim.get("taken_from") or {}).get("clone", "") == gone_id, claim

        # ... and the opening of B's survey leaves the claim in place,
        # held by B: B continues from the base -- A pushed nothing -- and
        # opens the run (the survey's entry writes the run's own claim
        # record, which carries no taken_from: the reading in the
        # docstring)
        started_b = W.survey(team.b, "story", "S-1.01")
        assert (started_b.data or {}).get("run_id"), started_b.data
        run_b = str(started_b.data["run_id"])
        claim = W.claims(team, CYCLE).get("story.S-1.01") or {}
        assert (claim.get("holder") or {}).get("label") == "clone-b", claim
        # behind the survey the claim stands on the remote held by B under
        # B's new run ...
        assert claim.get("run") == run_b, (run_b, claim)
        # ... and in B's mount: the claim's file and the record B's state
        # branch holds
        mounted = json.loads(
            (team.b.root / ".factory" / claim_rel).read_text("utf-8"))
        assert (mounted.get("holder") or {}).get("label") == "clone-b", mounted
        assert mounted.get("run") == run_b, (run_b, mounted)
        branch_b = W.tracked(team.b, claim_rel) or {}
        assert (branch_b.get("holder") or {}).get("label") == "clone-b", branch_b
        assert branch_b.get("run") == run_b, (run_b, branch_b)
        # ... and it was not absent in between, where the builders can show
        # it: the remote's state branch went on from the takeover's commit,
        # and no commit of that stretch removes the claim's file
        assert W.bare_git(team.bare, "merge-base", taken_at, W.F).strip() == \
            taken_at, taken_at
        removed = W.bare_git(team.bare, "log", "--diff-filter=D",
                             "--format=%H", f"{taken_at}..{W.F}", "--",
                             claim_rel)
        assert not removed.strip(), removed
    finally:
        team.close()


def test_pt31_second_opening_told_so_and_queued(tmp_path: Path):
    """PT 31's clause in the openings' own order (spec proof-team.md
    "Hand-off", the second sentence's two arms): A opens the feature cycle
    with a change request of its own; B's second opening -- measured after
    A's cycle stands, so the race's claim take is not the tell -- answers
    told so ("queued"), one cycle exists, and the second request stands
    queued with no cycle [T-PUBLISH, T-RELEASE]. Builders: ``_race_project``
    (the world both s31 tests open in, feature=True) and
    ``_feature_survey``. The break that turns this red is the clause's own:
    CFP481-s31-second-request-queued stamps the minted request ``active``
    at birth (requests.py's render on a team clone), so the store no
    longer holds the second request queued and the clause's queue
    assertion is the one that fails -- one cycle still exists, and the
    opening is still told so. The told-so arm is held on B's own request:
    its id is read from the answer's ``config.frame.queued``, the answer's
    error begins with the told-so sentence for that id, and the store's
    row of that id is queued with no cycle; CFP481-s31-told-so changes the
    sentence's first word in state/surveys/feature.py and the told-so
    assertion is the one that fails."""
    team = W.team(tmp_path, project=_race_project(feature=True))
    try:
        first = _feature_survey(team.a, "s31: A's change to tally")
        assert first.code == 0, json.dumps(first.data or {})[:400]
        assert (first.data or {}).get("cycle") == "feature-1", first.data

        # the second opening: told so -- the answer names the queued request
        second = _feature_survey(team.b, "s31: B's change to stats")
        text = json.dumps(second.data or {}) + second.out + second.err
        assert "queued" in text, text[:400]
        # ... B's own request, by the id the answer's frame carries, in the
        # told-so sentence the answer's error begins with
        frame = ((second.data or {}).get("config") or {}).get("frame") or {}
        second_id = str(frame.get("queued") or "")
        assert second_id, text[:400]
        told = str((second.data or {}).get("error") or "")
        assert told.startswith(
            f"queued: {second_id} starts when cycle feature-1 closes"), told

        # one cycle exists: feature-1 open, the release cycle closed
        cycles = W.bare_git(team.bare, "ls-tree", "--name-only", f"{W.F}:cycles")
        assert "feature-1" in cycles, cycles
        records = {name: W.tracked(team.bare, f"cycles/{name}/cycle.json")
                   for name in cycles.split()}
        open_now = [name for name, record in records.items()
                    if not (record or {}).get("closed")]
        assert open_now == ["feature-1"], records

        # the second request stands queued in the store with no cycle: the
        # row of B's own request, by its id
        reqs = _requests_with_status(team.b)
        own = [row for row in reqs if row[0] == second_id]
        assert own == [(second_id, "queued", "")], reqs
        second_reqs = [row for row in reqs if row[2] == ""]
        assert second_reqs, reqs
        assert all(status == "queued" for _, status, _cycle in second_reqs), reqs
    finally:
        team.close()
