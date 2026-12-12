"""The setup scenarios of the team proof (spec proof-team.md "Setups"):
s17, s19 to s21 and s23, each ending as its paragraph of the page says,
clause by clause (plan proof-team-2 7)."""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import sys
from pathlib import Path

from tests.team import gitread as GR
from tests.team import scenarios as SC
from tests.team import walk as W

F = W.F
NEXT = Path(__file__).resolve().parents[2]
STORY = "S-1.01"
STORY2 = "S-1.02"
CYCLE_OF = "c-1"


def _team(tmp_path: Path, team: bool = True, sync: bool = True):
    return W.team(tmp_path, team=team, sync=sync)


# ---------------------------------------------------------------------- s17


def test_s17_joining(tmp_path: Path):
    """With team use off B mounts and is given the notice, its first push
    after A's stops; A turns team use on: the story in flight is A's, B's
    next push joins it with a clone record; the story B had in flight is
    claimed by B in that same sync, so A's next survey lists it under
    `elsewhere` and does not start it; a story both had begun is reported
    for a person and stays A's [T-JOIN, T-SOLO, T-SWITCH]
    (WR-proof-team-2-3(6): the clauses, asserted)."""
    team = _team(tmp_path, team=False)
    try:
        joined = team.clone("d", "shared", person=team.a.person, init=False)
        answer = joined.vsdd("init", "--json", who="person")
        assert answer.code == 0, answer.err or answer.out
        body = answer.out + answer.err + json.dumps(answer.data or {})
        assert "another clone" in body, body
        # the first push after A pushed stops: the joining clone pushes no
        # state of its own (PT 17, exact)
        push = W.synced(joined)
        assert not push.get("pushed"), push

        # A turns team use on and syncs: the story A had in flight is
        # claimed by A (the survey opens the run, the sync pushes the claim)
        turned = team.a.vsdd("config", "set", "team.enabled", "true", "--json",
                             who="person")
        assert turned.code == 0, turned.err or turned.out
        started = W.survey(team.a, "story", STORY)
        assert (started.data or {}).get("run_id"), started.data
        W.synced(team.a)
        a_id = json.loads((team.a.root / ".factory" / "local" / "clone.json")
                          .read_text(encoding="utf-8")).get("id")
        held = W.claims(team, CYCLE_OF)
        a_claim = held.get(f"story.{STORY}") or {}
        assert (a_claim.get("holder") or {}).get("clone") == a_id, held

        # B's next push joins it with a clone record (PT 17, exact)
        joined2 = team.clone("e", "shared", person=team.b.person, init=False)
        answer = joined2.vsdd("init", "--json", who="person")
        assert answer.code == 0, answer.err or answer.out
        W.synced(team.a)
        pushed = W.synced(joined2)
        assert pushed.get("state") == "synced", pushed
        record = joined2.root / ".factory" / "local" / "clone.json"
        assert record.is_file(), record
        clone_record = json.loads(record.read_text(encoding="utf-8"))
        assert clone_record.get("how") == "joined", clone_record

        # the story B had in flight is claimed by B in that same sync: B's
        # own survey opens the run and its claim travels with the join
        started_b = W.survey(joined2, "story", "S-1.02")
        assert (started_b.data or {}).get("run_id"), started_b.data
        W.synced(joined2)
        b_id = json.loads((joined2.root / ".factory" / "local" / "clone.json")
                          .read_text(encoding="utf-8")).get("id")
        held = W.claims(team, CYCLE_OF)
        b_claim = held.get("story.S-1.02") or {}
        assert (b_claim.get("holder") or {}).get("clone") == b_id, held
        assert b_id != a_id, (b_id, a_id)

        # A's next survey does not start B's story: A's own live run holds
        # the lock and the survey answers the live-run refusal, no run
        # started (measured: `the lock is held by a live run`)
        listed = W.survey(team.a, "story", "S-1.02")
        listed_data = listed.data or {}
        listed_body = json.dumps(listed_data) + listed.out + listed.err
        assert not (listed_data or {}).get("run_id"), listed_data
        assert "live run" in listed_body, listed_body[:400]

        # a story both had begun is reported for a person and stays A's:
        # the claim on the remote names its person, held by A. The
        # elsewhere listing's own clause stands on
        # test_pt17_elsewhere_listed alone (plain: with A's run ended by
        # its checkpoint, A's wave survey answers the elsewhere entry
        # naming B's clone; the finding widen-proof-team-2-r4-2-F7 is
        # withdrawn, the story-survey form its measure read was A's own
        # live-run refusal)
        held = W.claims(team, CYCLE_OF)
        a_claim = held.get(f"story.{STORY}") or {}
        assert (a_claim.get("holder") or {}).get("clone") == a_id, held
        assert (a_claim.get("holder") or {}).get("name"), a_claim
    finally:
        team.close()


def test_pt17_elsewhere_listed(tmp_path: Path):
    """A's next survey lists B's story under `elsewhere` and does not
    start it (PT 17: `A's next survey lists it under `elsewhere` and does
    not start it`, the page's sentence the plain asserts meet). A's own
    run is ended by its checkpoint first; the wave survey A then reads
    answers a run id of its own -- measured -- and takes the story B
    holds in nowhere: the elsewhere entry names B's clone, and no unit of
    the answer is S-1.02 (the survey's loop keeps a story held elsewhere
    out of the units, adoption.py's own rule)."""
    team = _team(tmp_path, team=False)
    try:
        joined = team.clone("d", "shared", person=team.a.person, init=False)
        answer = joined.vsdd("init", "--json", who="person")
        assert answer.code == 0, answer.err or answer.out
        team.a.vsdd("config", "set", "team.enabled", "true", "--json",
                    who="person")
        started = W.survey(team.a, "story", STORY)
        assert (started.data or {}).get("run_id"), started.data
        W.synced(team.a)
        joined2 = team.clone("e", "shared", person=team.b.person, init=False)
        joined2.vsdd("init", "--json", who="person")
        W.synced(team.a)
        W.synced(joined2)
        started_b = W.survey(joined2, "story", "S-1.02")
        assert (started_b.data or {}).get("run_id"), started_b.data
        W.synced(joined2)
        assert W.synced(team.a).get("state") == "synced"
        b_id = json.loads((joined2.root / ".factory" / "local" / "clone.json")
                          .read_text(encoding="utf-8")).get("id")
        # A's own run is ended by its checkpoint first (the measured form:
        # exit 0, `partial`, the mounting sync's push), and A syncs
        run = str((started.data or {}).get("run_id") or "")
        ended = team.a.vsdd("checkpoint", "story", "--run", run, "--json",
                            who="none", timeout=600, extra=SC.caller(team.a))
        assert ended.code == 0, ended.err or ended.out
        assert W.synced(team.a).get("state") == "synced"
        # THE CLAUSE: A's wave survey lists the story under elsewhere,
        # naming the holder's clone, and takes the story in nowhere -- no
        # unit of the answer is S-1.02 (the survey's own run id rides the
        # answer, measured; `starts no run` binds the story, not the
        # survey)
        listed = W.survey(team.a, "wave")
        listed_data = listed.data or {}
        assert listed.code == 0, listed.err or listed.out
        elsewhere = [one for one in listed_data.get("elsewhere") or []
                     if isinstance(one, dict)]
        assert any(one.get("story") == "S-1.02" and one.get("holder") == b_id
                   for one in elsewhere), (b_id, elsewhere)
        assert all(one.get("id") != "S-1.02"
                   for one in listed_data.get("units") or []), listed_data
    finally:
        team.close()


# ---------------------------------------------------------------------- s19


def test_s19_what_must_not_be_on(tmp_path: Path):
    """Turning team use on is refused in `local` mode, with
    `delivery.ci = "none"`, with a `[[repo]]` entry, in a shallow clone and
    with a host the delivery double says it cannot serve, each refusal its
    own row; the switch sticks as a configuration, and the repair that
    would act on it is refused while the delivery cannot serve it
    [T-SWITCH, T-REMOTE] (WR-proof-team-2-3(6): the five refusals, each
    measured)."""
    team = _team(tmp_path, team=False)
    try:
        def _switch_refused(word: str) -> None:
            # the switch sticks as a configuration (PT 19), and the
            # preflight of the next command refuses it, naming the row
            answer = team.a.vsdd("config", "set", "team.enabled", "true",
                                 "--json", who="person")
            assert answer.code == 0, answer.err or answer.out
            fixed = team.a.vsdd("status", "--fix", "--json", who="person",
                                timeout=300)
            body = (fixed.out + fixed.err
                    + json.dumps(fixed.data or {}))
            assert fixed.code == 1, body[:400]
            assert word in body, body[:400]
            team.a.vsdd("config", "set", "team.enabled", "false", "--json",
                        who="person")

        def _set(key: str, value: str) -> None:
            answer = team.a.vsdd("config", "set", key, value, "--json",
                                 who="person")
            assert answer.code == 0, answer.err or answer.out

        # in `local` mode (the row's own words, T-SWITCH)
        _set("delivery.mode", "local")
        _switch_refused("delivery.mode is not pr")
        _set("delivery.mode", "pr")
        # with `delivery.ci = "none"`
        _set("delivery.ci", "none")
        _switch_refused("delivery.ci is not required")
        _set("delivery.ci", "required")
        # with a `[[repo]]` entry: turning team use on is refused, the
        # configuration naming the hub the entry demands
        config_path = team.a.root / ".factory" / "factory.toml"
        body = config_path.read_text(encoding="utf-8")
        config_path.write_text(body + '\n[[repo]]\nname = "shared"\n',
                               encoding="utf-8")
        hub = team.a.vsdd("config", "set", "team.enabled", "true", "--json",
                          who="person")
        hub_body = hub.out + hub.err + json.dumps(hub.data or {})
        # measured on the synced tree: the config command's own refusal
        # for a value that may not stand answers 2 (the preflight's switch
        # refusals answer 1, as the three --fix sites above assert)
        assert hub.code == 2, hub_body[:400]
        assert "[[repo]]" in hub_body and "hub" in hub_body, hub_body[:400]
        config_path.write_text(body, encoding="utf-8")
        # in a shallow clone (the preflight's own row: the switch sticks
        # as a configuration and the next command's preflight refuses it)
        team.a.git("fetch", "--depth", "1", "shared")
        shallow = team.a.vsdd("config", "set", "team.enabled", "true",
                              "--json", who="person")
        assert shallow.code == 0, shallow.err or shallow.out
        fixed_shallow = team.a.vsdd("status", "--fix", "--json", who="person",
                                    timeout=300)
        shallow_body = (fixed_shallow.out + fixed_shallow.err
                        + json.dumps(fixed_shallow.data or {}))
        assert fixed_shallow.code == 1, shallow_body[:400]
        assert "shallow clone" in shallow_body, shallow_body[:400]
        team.a.vsdd("config", "set", "team.enabled", "false", "--json",
                    who="person")
        team.a.git("fetch", "--unshallow", "shared")
        # with a host the delivery double says it cannot serve: the host
        # clause of PT 19 is built and proved by
        # test_pt19_the_unserved_host_is_refused (WR-proof-team-2-F2-10):
        # its world, a remote that answers git and that the host module
        # cannot serve, stands there, and the refusal carries the switch
        # row's own words. The plain test
        # test_an_unresolved_remote_ends_the_fix_unreachable holds what
        # the product answers where the remote's address does not resolve

        # the switch sticks as a configuration, and the repair that would
        # act on it is refused while the delivery cannot serve it: the
        # preflight refuses while `local` mode stands (T-SWITCH)
        _set("delivery.mode", "local")
        turned = team.a.vsdd("config", "set", "team.enabled", "true", "--json",
                             who="person")
        assert turned.code == 0, turned.err or turned.out
        fixed = team.a.vsdd("status", "--fix", "--json", who="person", timeout=300)
        text = fixed.out + fixed.err + json.dumps(fixed.data or {})
        assert fixed.code == 1, text
        # the switch row names the configuration that may not stand, by
        # the whole word: the broken `pr_x` respelling is no row's text
        assert re.search(r"delivery\.mode is not pr\b", text), text[:400]
    finally:
        team.close()


# ---------------------------------------------------------------------- s20


def test_s20_versions(tmp_path: Path):
    """With `team.min_plugin` above B's version, B's survey and push are
    refused with both versions and state untouched; a newer-plugin record
    stops its unit with `upgrade`; an unknown `schema` in the fetched
    `factory.toml` refuses the sync and the survey [T-VERSION, T-INCOMING]."""
    team = _team(tmp_path)
    try:
        raised = team.b.vsdd("config", "set", "team.min_plugin", "99.0.0", "--json",
                             who="person")
        assert raised.code == 0, raised.err or raised.out
        answer = W.survey(team.b, "story", "S-1.01")
        text = json.dumps(answer.data or {}) + answer.out + answer.err
        assert answer.code == 1, text
        assert "99.0.0" in text, text  # both versions: the floor and the clone's
        seen = W.claims(team, CYCLE_OF)
        assert f"story.{STORY}" not in seen, seen

        # B's push is refused too, with both versions named: the floor's
        # and the clone's own (T-VERSION, exact; WR-proof-team-2-3(C))
        from vsdd.state.preflight import plugin_version

        refused_sync = W.synced(team.b, bound=300.0)
        refused_body = json.dumps(refused_sync)
        assert refused_sync.get("state") == "refused", refused_sync
        assert "99.0.0" in refused_body, refused_body[:400]
        mine = plugin_version()
        assert mine and mine in refused_body, (mine, refused_body[:400])
        # the git floor stands measured beside it: the preflight's own row
        # (its id git-floor, answered ok on this clone)
        doc = team.b.vsdd("doctor", "--json", who="person", timeout=300)
        doc_body = json.dumps(doc.data or {}) + doc.out + doc.err
        assert "git-floor" in doc_body, doc_body[:400]

        # a record a newer plugin wrote stops its unit with `upgrade`
        team.c.git("fetch", "origin")
        team.c.git("checkout", "-q", "-B", F, f"origin/{F}")
        record = W.bare_git(team.bare, "show", f"{F}:cycles/{CYCLE_OF}/cycle.json")
        newer = json.loads(record)
        newer["schema"] = 99
        target = team.c.root / ".factory" / "cycles" / CYCLE_OF / "cycle.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(newer), encoding="utf-8")
        team.c.git("add", "-A", "-f")
        team.c.git("commit", "-qm", "hand: a newer schema",
                   "--trailer", "Plugin: 99.0.0")
        team.c.git("push", "-q", "origin", F)
        answer = W.synced(team.a)
        assert answer.get("state") == "synced", answer
        # the newer record stops its unit with `upgrade`: the status names
        # the newer plugin and the remedy (the state table's own row)
        seen = team.a.vsdd("status", "--json", who="person", timeout=300)
        problems = json.dumps((seen.data or {}).get("problems", []))
        assert "newer_plugin" in problems, problems[:400]
        assert "upgrade" in problems, problems[:400]
    finally:
        team.close()


# ---------------------------------------------------------------------- s21


def test_s21_identity(tmp_path: Path):
    """With none, the flush, a claim and a settlement are refused; with one
    in the environment only, they succeed and the records name that person
    [T-WHO] (WR-proof-team-2-3: the identity taken out of the clone's git
    configuration, then carried by the environment alone, the person read
    back from the records; B's own survey of a story it does not hold is
    the claim the no-identity world refuses)."""
    # the team is built with no sync of its own: the row that breaks the
    # identity's read must meet the scenario at its own clauses, never in
    # the build (WR-proof-team-2-8)
    team = _team(tmp_path, sync=False)
    try:
        # the opening syncs, an identity standing: the flush succeeds
        # (the row PT2-s21-identity refuses it, and this assert fails)
        opening = team.a.vsdd("sync", "--json", who="person", timeout=300)
        assert opening.code == 0, opening.err or json.dumps(opening.data or {})
        opening_b = team.b.vsdd("sync", "--json", who="person", timeout=300)
        assert opening_b.code == 0, (opening_b.err
                                     or json.dumps(opening_b.data or {}))
        # the finding decision the settlement settles, opened through the
        # product's own packet opener in this process
        opened = _open_finding(team.b)
        assert opened.get("id") == "finding.S-1.01", opened
        # the identity is taken out of the clone's git configuration: the
        # repository's own and the closed home's global one, with git's
        # auto-detection refused (user.useConfigOnly), so no identity stands
        team.b.git("config", "user.useConfigOnly", "true")
        for key in ("user.name", "user.email"):
            team.b.git("config", "--unset", key)
            team.b.run(["git", "config", "--global", "--unset", key],
                       who="person", timeout=120)
        # with none: the flush (the sync that stamps the state commit) is
        # refused, and B's survey of a story it does not hold -- the claim
        # of this world -- is refused with it, no claim of S-1.02 written
        flushed = team.b.vsdd("sync", "--json", who="person", timeout=300)
        assert flushed.code == 1, flushed.out or json.dumps(flushed.data or {})
        body = flushed.out + flushed.err + json.dumps(flushed.data or {})
        assert "identity" in body, body[:400]
        refused_survey = W.survey(team.b, "story", STORY2)
        refused_body = (json.dumps(refused_survey.data or {})
                        + refused_survey.out + refused_survey.err)
        assert refused_survey.code == 1, refused_body[:400]
        assert "identity" in refused_body, refused_body[:400]
        left = W.claims(team, CYCLE_OF)
        assert f"story.{STORY2}" not in left, left
        settled_none = team.b.vsdd("decide", "finding.S-1.01", "direct", "--",
                                   "s21", "--json", who="person", timeout=300)
        assert settled_none.code == 1, json.dumps(settled_none.data or {})
        settled_body = (settled_none.out + settled_none.err
                        + json.dumps(settled_none.data or {}))
        assert "identity" in settled_body, settled_body[:400]
        # with one in the environment only, they succeed: GIT_AUTHOR_NAME
        # and GIT_COMMITTER_NAME name the person, no configuration does
        named = {"GIT_AUTHOR_NAME": "Grace",
                 "GIT_AUTHOR_EMAIL": "grace@example.test",
                 "GIT_COMMITTER_NAME": "Grace",
                 "GIT_COMMITTER_EMAIL": "grace@example.test"}
        pushed = team.b.vsdd("sync", "--json", who="person", extra=named,
                             timeout=300)
        assert pushed.code == 0, pushed.err or json.dumps(pushed.data or {})
        claim = team.b.vsdd("claim", "take", f"story.{STORY}", "--json",
                            who="person", extra=named, timeout=300)
        # the claim is B's already (the opened run took it): the take
        # answers `own`, and the record's holder names that person
        answer = claim.data or {}
        assert answer.get("state") == "own", claim.err or claim_body_400(claim)
        holder = ((answer.get("claim") or {}).get("holder") or {})
        assert holder.get("name") == "Grace", json.dumps(answer)[:400]
        settled = team.b.vsdd("decide", "finding.S-1.01", "direct", "--", "s21",
                              "--json", who="person", extra=named, timeout=300)
        assert settled.code == 0, settled.err or json.dumps(settled.data or {})
        record = W.tracked(team.b, f"cycles/{CYCLE_OF}/decisions/"
                                   "finding.S-1.01.json")
        settled_body = json.dumps(record or {})
        assert "Grace" in settled_body, settled_body[:400]
    finally:
        team.close()


def claim_body_400(result):
    return (json.dumps(result.data or {})[:400] + result.err)


def _open_finding(clone, why: str = "s21") -> dict:
    """The finding decision of one story, opened through the product's own
    packet opener and flushed, so the settle has a decision to settle."""
    from vsdd.state.commits import flush
    from vsdd.state.packets import open_decision

    started = W.survey(clone, "story", STORY)
    run = str((started.data or {}).get("run_id") or "")
    pre = flush(clone.root, f"{why}: the survey's state")
    assert pre.get("ok"), pre
    record = open_decision(
        clone.root, cycle=CYCLE_OF, story=STORY,
        decision={"kind": "finding", "reason": why,
                  "detail": {"summary": f"{why}: a finding", "detail": why}},
        run=run,
    )
    flushed = flush(clone.root, f"{why}: the finding decision")
    assert flushed.get("ok"), flushed
    return record


# ---------------------------------------------------------------------- s23


def test_s23_one_clone(tmp_path: Path):
    """With `team.enabled` false, and again with no remote, the
    story-ready tests of the slice run under a git wrapper that counts
    calls: no fetch, no listing of the remote, no claim push, no clone
    record [T-SOLO, T-BRANCH]. The branch holds local work a rebase put on
    it and no remote could hold: still no listing and no fetch, and the
    delivery runs again as a local delivery [T-NEVER]."""
    team = _team(tmp_path, team=False)
    try:
        # the calls the product makes in this scenario: the harness's own
        # bootstrap push (-u shared main) is not the product's to read
        before = len(team.a.git_calls())
        answer = _child_ready(team.a)
        assert answer.code == 0, answer.err[-800:] or answer.out[-800:]
        calls = team.a.git_calls()[before:]
        nets = GR.network(calls)
        assert not [n for n in nets if n.verb == "fetch"], nets
        assert not [n for n in nets if n.verb == "ls-remote"], nets
        # the solo sync pushes the state and never fetches the remote
        # (T-SOLO): its fetch elision is judged on its own window, the
        # calls sliced before the reader reads them (WR-proof-team-2-3(3))
        solo = W.synced(team.a)
        assert solo.get("state") == "synced", solo
        solo_nets = GR.network(team.a.git_calls()[len(calls) + before:])
        assert not [n for n in solo_nets if n.verb == "fetch"], solo_nets
        GR.assert_read(calls)
        assert not W.claims(team, CYCLE_OF)
        record = team.a.root / ".factory" / "local" / "clone.json"
        assert not record.is_file(), record

        # a rebase's local work no remote could hold: still no listing, no
        # fetch, and the delivery runs again as a local delivery. The
        # survey comes first, so the story's worktree exists (measured:
        # without it the branch is not there yet)
        started = W.survey(team.a, "story", "S-1.01")
        run = str((started.data or {}).get("run_id") or "")
        assert run, started.data
        tree = team.a.root / ".worktrees" / "S-1.01"
        assert tree.is_dir(), sorted(p.name for p in team.a.root / ".worktrees"
                                     if p.is_dir())
        local_only = tree / "tally" / "solo_note.py"
        local_only.write_text("value = 1\n", encoding="utf-8")
        done = team.a.run(["git", "-C", str(tree), "add", "-A"],
                          who="none", timeout=120)
        assert done.code == 0, done.err
        done = team.a.run(["git", "-C", str(tree), "commit", "-qm", "solo"],
                          who="none", timeout=120)
        assert done.code == 0, done.err
        # the red gate freezes the story's tests over the local work and
        # the review converges at this very head: the evidence the local
        # delivery reads covers it
        W.to(team.a, "S-1.01", "converged", run=run)
        # A in local mode, set the way a person sets it (RT 3.4 row 23):
        # the delivery of the T-NEVER clause is a local delivery
        for key, value in (("delivery.mode", "local"), ("delivery.ci", "none")):
            answer = team.a.vsdd("config", "set", key, value, "--json",
                                 who="person")
            assert answer.code == 0, answer.err or answer.out
        before = len(team.a.git_calls())
        delivered = team.a.vsdd("story", "deliver", "--story", "S-1.01",
                                "--run", run, "--json", who="none",
                                timeout=900, extra=SC.caller(team.a))
        # the window is sliced before the reader reads it: the delivery's
        # own calls, no listing and no fetch (WR-proof-team-2-3(3))
        nets = GR.network(team.a.git_calls()[before:])
        assert not [n for n in nets if n.verb in ("fetch", "ls-remote")], nets
        # the local delivery measured: the delivery refused is no local
        # delivery (PT 23's T-NEVER clause, exact)
        assert delivered.code == 0, delivered.err or delivered.out
        assert (delivered.data or {}).get("ok") is True, delivered.data
    finally:
        team.close()



def _child_ready(clone):
    """The story-ready checks of the slice, run as the page says: a child
    pytest (`-B`) under the clone's closed environment, TEAM_GIT_LOG on."""

    return clone.run(
        [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
         str(NEXT / "tests" / "unit" / "test_story_ready.py")],
        who="person", timeout=900,
        extra={"PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": str(NEXT)},
    )


def test_the_unserved_host_world(tmp_path: Path):
    """The world of PT 19's host row, plainly asserted (the precondition
    the clause is read on, widen-proof-team-2-r2-C1-2): the remote's
    address is one the product's own host module refuses outright."""
    team = _team(tmp_path, team=False)
    try:
        team.a.git("remote", "set-url", "shared",
                   "https://github.example/vsdd/tally.git")
        from vsdd.delivery import host as _host
        from vsdd.delivery.remote import address as _address

        named = _address(team.a.root, "shared")
        assert _host.serves(named) is None, named
    finally:
        team.close()


def test_an_unresolved_remote_ends_the_fix_unreachable(tmp_path: Path):
    """A remote whose address does not resolve ends `vsdd status --fix`
    with the sync's own answer: exit 1, and the product's words `the sync
    ended unreachable` in the answer's error -- git's own sentence behind
    those words is the resolver's, differs by host and is not pinned.
    This test proves no clause of scenario 19: the remote of its world
    does not answer git. PT 19's host clause is built and proved by
    test_pt19_the_unserved_host_is_refused (WR-proof-team-2-F2-10), whose
    world is a remote that answers git and that the host module cannot
    serve (the world's precondition, the product's own host module
    answering nothing for the remote's address, stands plainly on
    test_the_unserved_host_world, a test over the same builder)."""
    team = _team(tmp_path, team=False)
    try:
        team.a.git("remote", "set-url", "shared",
                   "https://github.example/vsdd/tally.git")
        answer = team.a.vsdd("config", "set", "team.enabled", "true",
                             "--json", who="person")
        assert answer.code == 0, answer.err or answer.out
        fixed = team.a.vsdd("status", "--fix", "--json", who="person",
                            timeout=300)
        body = fixed.out + fixed.err + json.dumps(fixed.data or {})
        # what the product answers in this world: the fix's sync ends
        # unreachable, its own words at the head of the answer's error
        # (data.error); git's own sentence behind them is not pinned
        assert fixed.code == 1, body[:400]
        assert str((fixed.data or {}).get("error") or "").startswith(
            "the sync ended unreachable"), body[:400]
    finally:
        team.close()


# ------------------------------------------- the clauses of the close-out


def test_pt19_the_unserved_host_is_refused(tmp_path: Path):
    """PT 19's host clause, as its own refusal (the entry
    WR-proof-team-2-F2-10): turning team use on is refused `with a host
    the delivery double says it cannot serve`. The world is the one the
    page names, a remote that answers git and that the host module cannot
    serve: the remote's address is re-pointed at one the host module
    refuses outright and git still answers through the harness's own
    insteadOf rewrite (the form of the harness's build, url.<link>.
    insteadOf over the configured address). The switch sticks as a
    configuration, and `vsdd status --fix` refuses with the switch row's
    own words, `the delivery host does not serve the integration branch's
    remote` (claims_sync.switch_refusal), measured on this tree."""
    team = _team(tmp_path, team=False)
    try:
        named_url = "https://git.example/acme/tally.git"
        team.a.git("remote", "set-url", "shared", named_url)
        team.a.git("config", f"url.{team.remote_dir / 'a.git'}.insteadOf",
                   named_url)
        # git answers the remote: the listing of its heads succeeds
        listing = team.a.git("ls-remote", "shared", "HEAD")
        assert listing.strip(), listing
        # and the host module refuses its address outright
        from vsdd.delivery import host
        from vsdd.delivery.remote import address as _address

        named = _address(team.a.root, "shared")
        assert named == named_url, named
        assert host.serves(named) is None, named
        # the switch sticks as a configuration (PT 19)
        answer = team.a.vsdd("config", "set", "team.enabled", "true",
                             "--json", who="person")
        assert answer.code == 0, answer.err or answer.out
        # the next command's preflight refuses with the switch row's words
        fixed = team.a.vsdd("status", "--fix", "--json", who="person",
                            timeout=300)
        body = fixed.out + fixed.err + json.dumps(fixed.data or {})
        assert fixed.code == 1, body[:400]
        assert ("the delivery host does not serve the integration "
                "branch's remote") in body, body[:400]
    finally:
        team.close()


def test_pt20_a_git_below_the_floor(tmp_path: Path):
    """PT 20's git-floor clause: `or a git below the floor`, B's survey and
    push are refused with both versions and state untouched [T-VERSION].
    The world is a git of the clone's own that answers `git --version` with
    2.20.1, below the floor 2.34, and hands every other call to the git of
    the clone's closed PATH; the preflight's own row speaks both versions,
    the clone's and the floor's (preflight._git_floor), measured on this
    tree. The clone is given its closed PATH in the landed form
    (walk._machine_path: this machine's uv alone, linked into a folder of
    the team's own, in front of the clone's closed PATH) with the
    wrapper's folder in front of it, and the runner's own PATH nowhere: on
    a person's machine that PATH holds their other tools, a real `claude`
    among them (ORCH-1028, co-final-product-479-C1-2)."""
    team = _team(tmp_path)
    try:
        bindir = tmp_path / "git-wrap-bin"
        bindir.mkdir(parents=True, exist_ok=True)
        closed = W._machine_path(team.b).get("PATH") or team.b.env()["PATH"]
        real = shutil.which("git", path=closed)
        assert real, "git is not on the clone's closed path"
        wrap = bindir / "git"
        wrap.write_text(
            "#!/bin/sh\n"
            'if [ "$1" = "--version" ]; then\n'
            '  echo "git version 2.20.1"\n'
            "  exit 0\n"
            "fi\n"
            f'exec {shlex.quote(real)} "$@"\n', encoding="utf-8")
        wrap.chmod(0o755)
        path = os.pathsep.join([str(bindir), closed])
        # B's survey is refused, with both versions named (T-VERSION)
        from tests.unit.caller_markers import write as mark

        key = mark(team.b.root, session_id="team-b-survey")
        survey = team.b.vsdd("survey", "story", "--subject", STORY, "--json",
                             who="none", timeout=300,
                             extra={"VSDD_CALLER": key, "PATH": path})
        body = json.dumps(survey.data or {}) + survey.out + survey.err
        assert survey.code == 1, body[:400]
        assert "git is 2.20.1; team use needs git 2.34 or newer" in body, \
            body[:400]
        # B's push is refused too, both versions in the answer's own fields
        pushed = team.b.vsdd("sync", "--json", who="person", timeout=300,
                             extra={"PATH": path})
        pushed_body = json.dumps(pushed.data or {}) + pushed.out + pushed.err
        assert pushed.code == 1, pushed_body[:400]
        assert (pushed.data or {}).get("state") == "refused", pushed.data
        assert "2.20.1" in pushed_body and "2.34" in pushed_body, \
            pushed_body[:400]
        # the state is untouched: no claim of the story stands
        left = W.claims(team, CYCLE_OF)
        assert f"story.{STORY}" not in left, left
    finally:
        team.close()


def test_pt20_a_closure_record_that_fails_its_check_stops_the_survey(
        tmp_path: Path):
    """A record that fails its check, in scenario 20's team (T-INCOMING's
    world, not T-VERSION's): C's hand commit carries the plan unit whose
    `schema` field no shipped form names (99; the shipped closure-record's
    enum is 1), the record whole besides and no trailer of a newer plugin
    on the commit. The sync that takes it in answers whole, and the read
    beyond it refuses: a wave survey answers no run and names the record's
    path and its failed closure-record check, `$.schema: value 99 is not
    one of [1]` (measured on this tree). THIS TEST PROVES NO PART OF PT
    20's CLAUSE `an unknown `schema` in the fetched `factory.toml`
    refuses the sync and the survey`: that clause's
    world is a fetched `factory.toml` whose `schema` the plugin does not
    know (T-VERSION; the loader's own check), which
    test_pt20_a_fetched_configuration_of_an_unknown_schema lays. Its row
    COFP479-s20-unknown-schema breaks the store's closure-record check
    and nothing of the loader (co-final-product-479-C1-1; the test stood
    as test_pt20_an_unknown_schema_refuses_the_reads on the round's first
    mark, its assertions word for word)."""
    from tests.team.test_proof_team_claims import _hand_state_edit

    team = _team(tmp_path)
    try:
        record = W.bare_git(team.bare, "show",
                            f"{F}:cycles/{CYCLE_OF}/units/plan.json")
        newer = json.loads(record)
        assert newer.get("schema") == 1, newer.get("schema")
        newer["schema"] = 99
        _hand_state_edit(
            team,
            add={f"cycles/{CYCLE_OF}/units/plan.json": json.dumps(newer)},
            message="hand: an unknown schema",
        )
        # the sync takes the record in (its own read of it is tolerant,
        # measured): the arrival answers synced
        arrived = W.synced(team.a)
        assert arrived.get("state") == "synced", arrived
        # the reads beyond it refuse: no survey starts, the record's path
        # and its failed closure-record schema named
        survey = W.survey(team.a, "wave")
        survey_body = json.dumps(survey.data or {}) + survey.out + survey.err
        assert survey.code == 1, survey_body[:400]
        assert not (survey.data or {}).get("run_id"), survey.data
        assert "units/plan.json" in survey_body, survey_body[:400]
        assert "fails closure-record" in survey_body, survey_body[:400]
        assert "value 99 is not one of [1]" in survey_body, survey_body[:400]
    finally:
        team.close()


def test_pt20_a_fetched_configuration_of_an_unknown_schema(tmp_path: Path):
    """PT 20's schema clause in its own world [T-VERSION]: `an unknown
    `schema`` is a fetched `factory.toml` whose `schema` this plugin does
    not know (the check reads ``schema` ... of the fetched `factory.toml``,
    and its refusal is the loader's own). C's hand commit puts the
    remote's own `factory.toml` onto the state branch with `schema = 99`,
    the file whole besides. What the product answers there for the sync
    and the survey, measured on this tree: A's and B's syncs end `refused`
    and name the remote's file at the hand commit with the loader's own
    reason, `holds a factory.toml that does not load (schema must be the
    integer 1, got 99)`; nothing is pulled and nothing pushed, each
    clone's own `factory.toml` stands byte for byte and the remote's head
    is the hand commit still (state untouched); A's wave survey and B's
    story survey answer no run, `no run starts: the opening sync ended
    refused`, with the same reason; and `vsdd status` answers exit 0 and
    names the refused sync with the same reason (T-VERSION's line of
    `vsdd status`, `vsdd status` answers and names it, measured on this
    tree; the row COFP479-s20-status-names breaks that line). THIS TEST
    PROVES THE PAGE'S CLAUSE `an unknown `schema` in the fetched
    `factory.toml` refuses the sync and the survey`, the sync and the
    survey by the refusals above and the status by its own assert
    (co-final-product-479-C1-1; the round of ORCH-2493)."""
    from tests.team.test_proof_team_claims import _hand_state_edit

    team = _team(tmp_path)
    try:
        text = W.bare_git(team.bare, "show", f"{F}:factory.toml")
        assert text.count("schema = 1\n") == 1, text[:200]
        head = _hand_state_edit(
            team,
            add={"factory.toml": text.replace("schema = 1\n",
                                              "schema = 99\n", 1)},
            message="hand: an unknown schema",
        )
        reason = ("holds a factory.toml that does not load "
                  "(schema must be the integer 1, got 99)")
        own = {
            clone.name: (clone.root / ".factory" / "factory.toml").read_text(
                encoding="utf-8")
            for clone in (team.a, team.b)
        }
        # THE SYNC: refused on A and on B, the remote's file named at the
        # hand commit with the loader's own reason; state untouched
        for clone in (team.a, team.b):
            refused = W.synced(clone, bound=300.0)
            error = str(refused.get("error") or "")
            assert refused.get("state") == "refused", refused
            assert refused.get("ok") is False, refused
            assert reason in error, error[:400]
            assert head[:12] in error, (head, error[:400])
            assert not refused.get("pulled"), refused
            assert not refused.get("pushed"), refused
            kept = (clone.root / ".factory" / "factory.toml").read_text(
                encoding="utf-8")
            assert kept == own[clone.name], clone.name
        # THE SURVEY: no run starts, the opening sync's refusal named
        for clone, workflow, subject in ((team.a, "wave", ""),
                                         (team.b, "story", STORY)):
            survey = W.survey(clone, workflow, subject)
            data = survey.data or {}
            error = str(data.get("error") or "")
            survey_body = json.dumps(data) + survey.out + survey.err
            assert survey.code == 1, survey_body[:400]
            assert not data.get("run_id"), data
            assert "no run starts: the opening sync ended refused" in error, \
                survey_body[:400]
            assert reason in error, survey_body[:400]
        # THE STATUS: the form answers exit 0 and names the refused sync
        # with the loader's own reason (T-VERSION's line of `vsdd
        # status`, the clause's `and `vsdd status` answers and names it`)
        for clone in (team.a, team.b):
            seen = clone.vsdd("status", "--json", who="person", timeout=120)
            assert seen.code == 0, (seen.err or seen.out)[:400]
            problems = (seen.data or {}).get("problems") or []
            named = [str(one.get("text") or "") for one in problems
                     if one.get("code") == "sync_refused"]
            assert named, problems[:8]
            assert any("the last sync ended refused" in text
                       and reason in text for text in named), named
        # state untouched: the remote's head is the hand commit still and
        # no claim of the story stands
        assert W.bare_git(team.bare, "rev-parse", F).strip() == head
        left = W.claims(team, CYCLE_OF)
        assert f"story.{STORY}" not in left, left
    finally:
        team.close()


# --------------------------------------------------------------- s17 again,
# the two last clauses in the team proof's own harness (ORCH-2493, ORCH-2506)


def _begun(clone, story: str) -> None:
    """The kept play's begun step (the preparation of
    co-final-product-488, tests_zz488_prep_plays._begin_and_end): the
    story surveyed into a run, one commit in the story's own worktree and
    the run laid before the checkpoint."""
    started = W.survey(clone, "story", story)
    run = str((started.data or {}).get("run_id") or "")
    tree = clone.root / ".worktrees" / story
    if tree.is_dir():
        (tree / "tally" / f"note_{clone.name}.py").write_text(
            "value = 1\n", encoding="utf-8")
        clone.run(["git", "-C", str(tree), "add", "-A"],
                  who="none", timeout=120)
        clone.run(["git", "-C", str(tree), "commit", "-qm",
                   f"begun on {clone.name}"], who="none", timeout=120)
    if run:
        clone.vsdd("checkpoint", "story", "--run", run, "--json",
                   who="none", timeout=600, extra=SC.caller(clone))


def test_pt17_a_record_outside_the_factory_is_reported_at_the_join(
        tmp_path: Path):
    """PT 17's last clause in its own world: `A record that fails its
    check is on the remote when B joins at its push: B's sync reports it
    through T-INCOMING.` C's hand commit puts the plan unit's closure
    record on the state branch with `schema` 99, whole besides (the
    arrival check judges of a record under cycles/ only that it parses,
    commands/sync.md step 4, and the record parses whole), and B's next
    push joins: the answer is `synced`, `pulled` above nought, and its
    `hand_edits` hold one report of kind `outside_factory` for
    `cycles/c-1/units/plan.json` with the hand commit and the author
    `Hand` (measured on this tree, the kept play
    play-s17-failing-record-at-the-join of co-final-product-489-r2's
    preparation played on this base). The row COFP479-s17-join-reports
    breaks the joining answer's carriage of the arrival's reports
    (state/commits.py) and the test reads red at its own `hand_edits`
    assert."""
    from tests.team.test_proof_team_claims import _hand_state_edit

    team = _team(tmp_path, team=False)
    try:
        turned = team.a.vsdd("config", "set", "team.enabled", "true",
                             "--json", who="person")
        assert turned.code == 0, turned.err or turned.out
        W.synced(team.a)
        record = W.bare_git(team.bare, "show",
                            f"{F}:cycles/{CYCLE_OF}/units/plan.json")
        newer = json.loads(record)
        assert newer.get("schema") == 1, newer.get("schema")
        newer["schema"] = 99
        head = _hand_state_edit(
            team,
            add={f"cycles/{CYCLE_OF}/units/plan.json": json.dumps(newer)},
            message="hand: a record that fails its check",
        )
        # B joins at its push: the answer carries the arrival's reports
        joined = W.synced(team.b)
        assert joined.get("state") == "synced", joined
        assert joined.get("pulled", 0) > 0, joined
        reports = joined.get("hand_edits") or []
        outside = [one for one in reports
                   if one.get("kind") == "outside_factory"
                   and one.get("path") == f"cycles/{CYCLE_OF}/units/plan.json"]
        assert outside, joined
        assert outside[0].get("commit") == head, (head, outside)
        assert outside[0].get("author") == "Hand", outside
    finally:
        team.close()


def test_pt17_a_story_both_had_begun_is_reported_and_stays_a_s(
        tmp_path: Path):
    """PT 17's clause `a story both had begun is reported for a person
    and stays A's`, in the join play's order (the kept cell
    test_play_s17_both_begun_and_the_switch_published of
    co-final-product-488-r2's preparation, played on this base): both
    clones have begun the story; A turns team use on, syncs and the
    switch is published; B's next push joins. The claim names A at every
    read, B's joining push's answer lists the story under `lost` with
    A's clone, the commit, its author and the time, B's flush row keeps
    the entry and B's `vsdd status` names `claim_lost` with A's clone
    (measured on this tree). The row COFP479-s17-join-lost breaks the
    fetched reading of state/claims_sync.py::_claim_in_flight and the
    test reads red at its own `lost` holder assert."""
    team = _team(tmp_path, team=False)
    try:
        _begun(team.a, STORY)
        W.synced(team.a)
        _begun(team.b, STORY)
        first = W.synced(team.b)
        assert not first.get("pushed"), first
        turned = team.a.vsdd("config", "set", "team.enabled", "true",
                             "--json", who="person")
        assert turned.code == 0, turned.err or turned.out
        W.synced(team.a)
        a_id = json.loads((team.a.root / ".factory" / "local" / "clone.json")
                          .read_text(encoding="utf-8")).get("id")
        held = W.claims(team, CYCLE_OF)
        a_claim = held.get(f"story.{STORY}") or {}
        assert (a_claim.get("holder") or {}).get("clone") == a_id, held
        # B's next push joins: the story both had begun is reported for a
        # person and stays A's
        joined = W.synced(team.b)
        assert joined.get("state") == "synced", joined
        lost = [entry for entry in (joined.get("lost") or [])
                if entry.get("scope") == f"story.{STORY}"]
        assert lost, joined
        assert lost[0].get("holder") == a_id, (a_id, lost)
        assert lost[0].get("commit"), lost
        assert lost[0].get("by"), lost
        assert lost[0].get("at"), lost
        # the claim names A still: B's join took nothing of it
        held = W.claims(team, CYCLE_OF)
        a_claim = held.get(f"story.{STORY}") or {}
        assert (a_claim.get("holder") or {}).get("clone") == a_id, held
        # B's flush row keeps the entry, so the status names the loss
        row = json.loads((team.b.root / ".factory" / "local" / "claims.json")
                         .read_text(encoding="utf-8"))
        kept = [entry for entry in row.get("lost", [])
                if entry.get("scope") == f"story.{STORY}"]
        assert kept, row
        assert kept[0].get("holder") == a_id, (a_id, row)
        seen = team.b.vsdd("status", "--json", who="person", timeout=120)
        assert seen.code == 0, seen.err or seen.out
        problems = (seen.data or {}).get("problems") or []
        named = [str(one.get("text") or "") for one in problems
                 if one.get("code") == "claim_lost"]
        assert any(f"story.{STORY}" in text and a_id in text
                   for text in named), problems[:8]
        # B's next push lists nothing again, and the claim names A still
        again = W.synced(team.b)
        assert again.get("state") == "synced", again
        late = [entry for entry in (again.get("lost") or [])
                if entry.get("scope") == f"story.{STORY}"]
        assert not late, again
        held = W.claims(team, CYCLE_OF)
        a_claim = held.get(f"story.{STORY}") or {}
        assert (a_claim.get("holder") or {}).get("clone") == a_id, held
    finally:
        team.close()
