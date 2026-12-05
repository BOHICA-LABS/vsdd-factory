"""The hub head of ORCH-207 and ORCH-208 (the round fix-hub-head;
RESOLUTIONS-hub.md P1): the hub-level survey answers the members alone —
every `[[repo]]` entry's integration branch head, never the hub's own
repository, never a checkout's `HEAD` — and the `verify` close at a hub
counts its verdict at that one string and writes it as the release
decision's digest.

Every expected string here is computed by hand from `git rev-parse` (and
`ls-remote` where a member's target head reads its remote), never through
the function under test. Every commit a test makes runs through the hub
fixture's own git helper, which carries the identity explicitly (ORCH-433);
no test reads the machine's git configuration.
"""

from __future__ import annotations

import hashlib
import json
import subprocess

from tests.unit.hub_project import SESSION, _git, make_hub, vsdd
from tests.unit.story_ready import write_caller


def _data(out: str) -> dict:
    return json.loads(out)


#: The members the fixture builds: name, path under the hub, and the
#: integration branch the entry's own configuration view sets (the fixture
#: pins every member's integration to `main`).
_FIXTURE_MEMBERS = (("api", "repos/api", "main"), ("web", "repos/web é", "main"))


def _rev_parse(directory, ref: str) -> str:
    out = subprocess.run(
        ["git", "-C", str(directory), "rev-parse", ref],
        check=True, capture_output=True, text=True,
    )
    return out.stdout.strip()


def _members_string(hub) -> str:
    """P1's string by hand: the SHA-1 of the sorted `<name> <head>` lines of
    the members' integration branches, computed here from `git rev-parse`
    run in each member's directory. The hub's own repository is not in the
    set. With no member the lines are empty and the hash is of the empty
    text."""
    lines = []
    for name, rel, branch in _FIXTURE_MEMBERS:
        lines.append(f"{name} {_rev_parse(hub / rel, branch)}")
    return hashlib.sha1("\n".join(sorted(lines)).encode("utf-8")).hexdigest()


def _wave_closed(hub, tmp) -> None:
    """The verify arrangement at the hub (the wave closed, verify_ready
    met): the landed helper of test_hub_state_frames, reused unchanged."""
    from tests.unit.test_hub_state_frames import _wave_closed_for_verify

    _wave_closed_for_verify(hub, tmp)


def test_hub_level_surveys_answer_the_members_string(tmp_path):
    """ORCH-207 (a): the `head` of `survey multi` and of `survey spike
    --repo api` at the hub level is the members' string, by hand."""
    hub = make_hub(tmp_path)
    key = write_caller(hub, session_id=SESSION)
    expected = _members_string(hub)
    code, out, _err = vsdd(hub, "survey", "multi", "--json", key=key, tmp=tmp_path)
    assert code == 0, out
    assert _data(out)["head"] == expected
    code, out, _err = vsdd(hub, "survey", "spike", "--repo", "api", "--json",
                           key=key, tmp=tmp_path)
    assert code == 0, out
    assert _data(out)["head"] == expected


def test_hub_level_verify_survey_answers_the_members_string(tmp_path):
    """ORCH-207 (a): the `head` of `survey verify` at the hub level is the
    members' string too."""
    hub = make_hub(tmp_path)
    key = write_caller(hub, session_id=SESSION)
    _wave_closed(hub, tmp_path)
    expected = _members_string(hub)
    code, out, _err = vsdd(hub, "survey", "verify", "--json", key=key, tmp=tmp_path)
    assert code == 0, out
    assert _data(out)["head"] == expected


def test_a_commit_in_the_hubs_own_repository_moves_nothing(tmp_path):
    """ORCH-207 (b): a commit in the hub's own repository — no member moved
    — leaves the hub-level `head` the members' string."""
    hub = make_hub(tmp_path)
    key = write_caller(hub, session_id=SESSION)
    before = _members_string(hub)
    (hub / "NOTE.md").write_text("a note\n", encoding="utf-8")
    _git(hub, "add", "-A")
    _git(hub, "commit", "-qm", "a note in the hub's own repository")
    code, out, _err = vsdd(hub, "survey", "multi", "--json", key=key, tmp=tmp_path)
    assert code == 0, out
    assert _data(out)["head"] == before


def test_a_commit_on_a_members_integration_branch_moves_it(tmp_path):
    """ORCH-207 (c): a commit on a member's integration branch moves the
    hub-level `head` to the string of the moved members."""
    hub = make_hub(tmp_path)
    key = write_caller(hub, session_id=SESSION)
    before = _members_string(hub)
    code, out, _err = vsdd(hub, "survey", "multi", "--json", key=key, tmp=tmp_path)
    assert code == 0, out
    assert _data(out)["head"] == before
    (hub / "repos/api/api.md").write_text("move\n", encoding="utf-8")
    _git(hub / "repos/api", "add", "-A")
    _git(hub / "repos/api", "commit", "-qm", "api moves")
    after = _members_string(hub)
    assert after != before
    code, out, _err = vsdd(hub, "survey", "multi", "--json", key=key, tmp=tmp_path)
    assert code == 0, out
    assert _data(out)["head"] == after


def test_a_member_on_another_branch_measures_at_its_integration_head(tmp_path):
    """ORCH-207 (d): a member checked out on another branch with a commit
    there does not move the hub-level `head`, and the verify close's commit
    (`_target`) is the same string the survey answers — no computing of its
    own beside the one function."""
    from vsdd.state.surveys.verify import _target

    hub = make_hub(tmp_path)
    key = write_caller(hub, session_id=SESSION)
    expected = _members_string(hub)
    _git(hub / "repos/web é", "checkout", "-qb", "elsewhere")
    (hub / "repos/web é/else.md").write_text("else\n", encoding="utf-8")
    _git(hub / "repos/web é", "add", "-A")
    _git(hub / "repos/web é", "commit", "-qm", "web on another branch")
    code, out, _err = vsdd(hub, "survey", "multi", "--json", key=key, tmp=tmp_path)
    assert code == 0, out
    assert _data(out)["head"] == expected
    branch, commit = _target(hub, "c-1")
    assert branch == "develop"
    assert commit == expected


def test_a_member_frame_keeps_the_members_target_head(tmp_path):
    """ORCH-207 (e): a member frame's survey keeps the member's own target
    head — the remote head of the member's integration branch (its delivery
    mode is `pr`), computed by hand from `ls-remote`."""
    hub = make_hub(tmp_path)
    key = write_caller(hub, session_id=SESSION)
    api = hub / "repos/api"
    listed = subprocess.run(
        ["git", "-C", str(api), "ls-remote", "origin", "refs/heads/main"],
        check=True, capture_output=True, text=True,
    )
    member_head = listed.stdout.split()[0]
    hub_level = _members_string(hub)
    code, out, _err = vsdd(hub, "survey", "maintain", "--repo", "api", "--json",
                           key=key, tmp=tmp_path)
    assert code == 0, out
    data = _data(out)
    assert data["project_dir"] == str(api)
    assert data["head"] == member_head
    assert data["head"] != hub_level


def test_the_members_lines_are_sorted_before_they_are_hashed(tmp_path):
    """fix-hub-head-C1-2: the `<name> <head>` lines are sorted before they
    are hashed. This fixture's configuration lists web before api, so the
    string of the file's order differs from the sorted string P1 names — a
    join that forgets `sorted` moves the hub head with every test green."""
    hub = make_hub(tmp_path, members=(("web", "repos/web é"), ("api", "repos/api")))
    key = write_caller(hub, session_id=SESSION)
    web = _rev_parse(hub / "repos/web é", "main")
    api = _rev_parse(hub / "repos/api", "main")
    sorted_hash = hashlib.sha1(f"api {api}\nweb {web}".encode("utf-8")).hexdigest()
    file_order = hashlib.sha1(f"web {web}\napi {api}".encode("utf-8")).hexdigest()
    assert sorted_hash != file_order
    code, out, _err = vsdd(hub, "survey", "multi", "--json", key=key, tmp=tmp_path)
    assert code == 0, out
    assert _data(out)["head"] == sorted_hash


def test_a_hub_without_members_answers_the_empty_hash(tmp_path):
    """ORCH-207 (f): no member, the SHA-1 of the empty text — through the
    real `survey multi --json` (the fixture makes such a hub, and the
    survey answers it)."""
    hub = make_hub(tmp_path, members=())
    key = write_caller(hub, session_id=SESSION)
    code, out, _err = vsdd(hub, "survey", "multi", "--json", key=key, tmp=tmp_path)
    assert code == 0, out
    assert _data(out)["head"] == hashlib.sha1(b"").hexdigest()


def _verify_arrangement(monkeypatch, hub, verdict_head: str) -> None:
    """The close's gate parts patched to no gate state, as
    test_survey_build_frames.py's no-gate case patches them (the release
    gate's hub reading is hub-gates' and hub-run's, not this round's), and
    a converged verify verdict standing at the head given."""
    from vsdd.state import verdicts as verdicts_mod
    from vsdd.state.surveys import verify as verify_frame

    monkeypatch.setattr(verify_frame, "_standing",
                        lambda root_, cycle_, head_="": {
                            "ok": False, "error": "the release gate does not "
                                                  "stand",
                            "cycle": cycle_, "sha": head_, "base": "",
                            "route": "standard", "required": (), "checks": {},
                            "out_of_date": [], "complete": False, "proven": [],
                            "flaky": [],
                        }, raising=False)
    monkeypatch.setattr(verify_frame, "_gate_required", lambda route: (),
                        raising=False)

    def verdict(*args, **kwargs):
        return {"perimeter": "release", "subject": kwargs.get("subject", ""),
                "head": verdict_head, "passes": 1, "rounds_used": 1,
                "outcome": "converged", "reason": "clean", "blocking": [],
                "advisory": [], "deferred": [], "dismissed": [],
                "coverage_missing": []}

    monkeypatch.setattr(verdicts_mod, "verdict", verdict)


def _close_ctx(hub, cycle: str = "c-1"):
    from types import SimpleNamespace

    return SimpleNamespace(root=hub, cycle=cycle, subject="",
                           texts={}, measured={}, hold=[], errors=[])


def test_the_verify_close_counts_at_the_hub_head(tmp_path, monkeypatch):
    """ORCH-208 (g): the close's commit is the hub-level survey's `head`;
    the decision the close opens carries it as the digest; a commit in the
    hub's own repository moves neither."""
    from vsdd.state.surveys.verify import close_detail, close_rule

    hub = make_hub(tmp_path)
    write_caller(hub, session_id=SESSION)
    _wave_closed(hub, tmp_path)
    expected = _members_string(hub)
    _verify_arrangement(monkeypatch, hub, expected)
    ctx = _close_ctx(hub)
    assert close_rule(ctx) is True, ctx.hold
    assert ctx.texts["commit"] == expected
    assert ctx.texts["ref"] == "refs/heads/develop"
    assert close_detail(ctx)["digest"] == expected
    (hub / "NOTE.md").write_text("a note\n", encoding="utf-8")
    _git(hub, "add", "-A")
    _git(hub, "commit", "-qm", "a note in the hub's own repository")
    ctx = _close_ctx(hub)
    assert close_rule(ctx) is True, ctx.hold
    assert ctx.texts["commit"] == expected
    assert close_detail(ctx)["digest"] == expected


def test_a_member_commit_older_than_the_close_does_not_count(tmp_path, monkeypatch):
    """ORCH-208 (g): a verdict counted before a member's later commit no
    longer closes — the close's line names the mismatch — and the commit it
    is held to has moved to the members' new string."""
    from vsdd.state.surveys.verify import close_rule

    hub = make_hub(tmp_path)
    write_caller(hub, session_id=SESSION)
    _wave_closed(hub, tmp_path)
    counted = _members_string(hub)
    _verify_arrangement(monkeypatch, hub, counted)
    ctx = _close_ctx(hub)
    assert close_rule(ctx) is True, ctx.hold
    (hub / "repos/api/api.md").write_text("move\n", encoding="utf-8")
    _git(hub / "repos/api", "add", "-A")
    _git(hub / "repos/api", "commit", "-qm", "api moves after the verdict")
    fresh = _members_string(hub)
    assert fresh != counted
    ctx = _close_ctx(hub)
    assert close_rule(ctx) is False, ctx.hold
    assert any("not at the commit of" in line for line in ctx.hold), ctx.hold
    assert ctx.texts["commit"] == fresh


def test_an_unreadable_member_holds_the_close(tmp_path, monkeypatch):
    """ORCH-208 (g), the fault: a member that is not cloned is a hold line
    that names the member, and the close does not happen — not even for a
    verdict whose head is the empty string against an empty commit."""
    import shutil

    from vsdd.state.surveys.verify import close_rule

    hub = make_hub(tmp_path)
    write_caller(hub, session_id=SESSION)
    _wave_closed(hub, tmp_path)
    _verify_arrangement(monkeypatch, hub, "")
    shutil.move(str(hub / "repos/api"), str(tmp_path / "aside-api"))
    ctx = _close_ctx(hub)
    assert close_rule(ctx) is False, ctx.hold
    assert any("member api" in line for line in ctx.hold), ctx.hold


def test_a_member_without_its_integration_branch_holds_the_close(
        tmp_path, monkeypatch):
    """ORCH-208 (g), the git fault: a member present with no local
    integration branch is a hold line that names the member, the survey's
    answer carries no head made of a part of the members, and the close
    does not happen."""
    from vsdd.state.surveys.verify import close_rule

    hub = make_hub(tmp_path)
    key = write_caller(hub, session_id=SESSION)
    _wave_closed(hub, tmp_path)
    _verify_arrangement(monkeypatch, hub, "")
    _git(hub / "repos/web é", "checkout", "-q", "--detach", "HEAD")
    _git(hub / "repos/web é", "branch", "-D", "main")
    ctx = _close_ctx(hub)
    assert close_rule(ctx) is False, ctx.hold
    assert any("member web" in line for line in ctx.hold), ctx.hold
    code, out, _err = vsdd(hub, "survey", "multi", "--json", key=key, tmp=tmp_path)
    data = _data(out)
    # the answer carries no head made of a part of the members: when P1's
    # string cannot be read the head is empty — never the hub repository's
    # own, which the base answer row set before this row ran — and the
    # member's fault is the answer's note (its notes copy was taken from
    # ctx.errors before the hub row ran)
    assert data["head"] == ""
    assert any("member web" in n for n in data["config"]["notes"]), data["config"]


def test_a_single_project_targets_as_before(tmp_path):
    """ORCH-207 and ORCH-208 (h): a single project answers as on the base —
    `_target` the integration branch and its head, the survey's `head` the
    commit checked out."""
    from tests.unit._repo import make_project

    from vsdd.state.surveys.verify import _target

    root = make_project(tmp_path)
    key = write_caller(root, session_id=SESSION)
    branch, commit = _target(root, "c-1")
    assert branch == "develop"
    assert commit == _rev_parse(root, "develop")
    code, out, _err = vsdd(root, "survey", "spike", "--json", key=key, tmp=tmp_path)
    assert code == 0, out
    assert _data(out)["head"] == _rev_parse(root, "HEAD")
