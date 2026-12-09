"""The close-out round co-final-product-422: ORCH-1406, the delivery's
trailer reader. ``local.carries_trailer`` took any line of a commit message
that equals ``Factory-Story: <story>``, not a trailer: a line quoted in the
middle of a body, with words after it and no trailer block, counted, though
``commands/story-deliver.md`` adopts a commit "whose trailer names the
story". The reader asks git for the message's trailers
(``%(trailers:key=Factory-Story,valueonly,separator=%x00)%x00``, read as
bytes) and, since the r2 pass, takes a commit only where a value git prints
is the story's id whole, byte for byte — no cut at a line end, no strip:
git itself trims a value of blanks, tabs and line ends and prints the rest
of the value whole.

What moved against the base 64fc3564, measured through the real launcher in
scratch projects and on git 2.43 directly (the raw ``%(trailers)`` output,
byte for byte), with git's release notes placing the format's pick by key
and its values alone in 2.22.0 (2.15.0 brought ``unfold`` and ``only``),
both under the product's floor 2.34.1:

Newly refused — a value that is not the id whole names no story, and the
delivery says the story has no changes against its target: a line of the
body with words after it, the subject's line alone, a line glued under a
prose paragraph, a line of a body paragraph before a signed-off block, a
value that holds the id and more (a character or words behind it, a folded
continuation).

Newly taken — git's own reading of trailerhood: no blank behind the colon,
a lower-case or upper-case key, two blanks or a tab before the value, a
blank before the colon, the value folded onto the next line.

In plain words: the trailer on a line of its own in the message's last
paragraph, ``Factory-Story: <id>``, and nothing behind the id.
"""

from __future__ import annotations

import subprocess

import pytest

from tests.unit import delivery_fixtures as fx

STORY = fx.STORY
BRANCH = f"story/{STORY}"
HUB_STORY = "S-5.01"  # the hub builders' own story (tests/unit/test_hub_deliver_story.py)


def _kill(monkeypatch, at: str) -> None:
    """The next ``_point(<at>)`` raises once; the recovery call goes through."""
    from vsdd.delivery import local

    state = {"fired": False}

    def raise_at(name):
        if name == at and not state["fired"]:
            state["fired"] = True
            raise RuntimeError(f"killed at {name}")

    monkeypatch.setattr(local, "_point", raise_at)


def _descope(root, cycle: str, story: str) -> None:
    """The three fields of a descope, as the play's ``mark3`` wrote them."""
    from vsdd.state.cycles import closure_update

    def mutate(record: dict) -> None:
        record["state"] = "closed"
        record["closed"] = "2026-12-09T12:00:00Z"
        record["descoped"] = f"blocked.{story}@{cycle}"

    closure_update(root, cycle, "story", story, mutate)


def _rev(git_at, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=str(git_at), capture_output=True,
                          text=True, check=True)
    return done.stdout.strip()


def _commit_message_on_target(root, message: str, *, extra=True) -> str:
    """The story's own change, committed on the target by hand with
    ``message`` (tests/unit/test_delivery_local.py's world): the target
    holds the change, so the delivery's merge leaves nothing to commit and
    D5's second route answers."""
    module = root / "src" / "module.py"
    module.write_text(module.read_text(encoding="utf-8") + fx.STORY_CHANGE,
                      encoding="utf-8")
    if extra:
        (root / "src" / "extra.py").write_text("value = 42\n", encoding="utf-8")
    fx._git(root, "add", "-A")
    fx._git(root, "commit", "-qm", message)
    return fx.target_head(root)


# ----------------------------------------------------------- the reader ---


def test_reader_takes_a_trailer_not_any_line_of_the_message(tmp_path):
    """ORCH-1406: ``carries_trailer`` reads the message's trailers as git
    reads them, and takes a commit only where a value git prints is the
    story's id whole, byte for byte — not any line that equals the
    trailer's text. The body line with words after it and no trailer block
    is no naming, and a value that holds the story's id and more — a
    character behind or before it, a folded continuation — is not the id
    either; of the rows refused below the base answered ``True`` of the
    body line, the subject's line alone, the line glued under prose, the
    value_* rows and a VT, FF or folded continuation behind the id (its
    str.splitlines() read each such line or piece as a line of its own),
    and ``False`` of every other, the no-break-space, U+3000, U+001F and
    lower-key rows among them (measured on 64fc3564, 2026-12-09, with
    the same worlds)."""
    from vsdd.delivery import local

    repo = tmp_path / "repo"
    repo.mkdir()
    fx._git(repo, "init", "-q", "-b", "develop")
    fx._git(repo, "config", "user.email", "factory@example.test")
    fx._git(repo, "config", "user.name", "Factory Test")
    (repo / "f.txt").write_text("v = 1\n", encoding="utf-8")
    fx._git(repo, "add", "-A")
    fx._git(repo, "commit", "-qm", "seed")

    adopted = [  # a trailer proper names the story
        ("proper_D6", f"{STORY}: Sample story\n\nFactory-Story: {STORY}\n"),
        ("beside_other_trailers", "Sub\n\nReviewed-by: R <r@x.io>\n"
                                  f"Factory-Story: {STORY}\n"),
        ("git_trims_the_value", f"Sub\n\nFactory-Story:  {STORY}\n"),
        ("git_reads_the_trailer_without_the_blank",
         f"Sub\n\nFactory-Story:{STORY}\n"),
        # a blank before the colon and a folded value are git's trailers too
        ("blank_before_colon", f"Sub\n\nFactory-Story : {STORY}\n"),
        ("folded_value", f"Sub\n\nFactory-Story:\n {STORY}\n"),
    ]
    refused = [  # no trailer of the story's: git finds none
        ("body_line_words_after", "Sub\n\nsome words quoting it:\n"
                                  f"Factory-Story: {STORY}\nand words after it\n"),
        ("other_story_id", "Sub\n\nFactory-Story: S-7.99\n"),
        ("id_begins_with_storys", f"Sub\n\nFactory-Story: {STORY}-extra\n"),
        ("leading_blank", f"Sub\n\n Factory-Story: {STORY}\n"),
        # the key's space is inside it, so the key is not the story's
        ("space_inside_the_key", f"Sub\n\nFactory Story : {STORY}\n"),
        ("longer_key", f"Sub\n\nFactory-Stories: {STORY}\n"),
        ("no_trailer_at_all", "Sub\n\nplain prose, no trailer\n"),
        # git finds no trailer where the message gives the reader no
        # git-generated trailer block
        ("subject_only_trailer", f"Factory-Story: {STORY}\n"),
        ("trailer_glued_under_prose", f"Sub\n\nprose\nFactory-Story: {STORY}\n"),
        # a value that holds the story's id and more is not the id: git
        # prints such a value whole (one row per separator the former
        # str.splitlines() cut at)
        ("value_vt", f"Sub\n\nFactory-Story: {STORY}\x0bjunk\n"),
        ("value_ff", f"Sub\n\nFactory-Story: {STORY}\x0cjunk\n"),
        ("value_fs", f"Sub\n\nFactory-Story: {STORY}\x1cjunk\n"),
        ("value_gs", f"Sub\n\nFactory-Story: {STORY}\x1djunk\n"),
        ("value_rs", f"Sub\n\nFactory-Story: {STORY}\x1ejunk\n"),
        ("value_nel", f"Sub\n\nFactory-Story: {STORY}\x85junk\n"),
        ("value_ls", f"Sub\n\nFactory-Story: {STORY}\u2028junk\n"),
        ("value_ps", f"Sub\n\nFactory-Story: {STORY}\u2029junk\n"),
        ("value_cr", f"Sub\n\nFactory-Story: {STORY}\rjunk\n"),
        # a character git does not trim stays in the value (git trims
        # blanks, tabs and line ends alone): the id with it behind or
        # before it is not the id whole, and the r2 reader takes a value
        # only whole, byte for byte (`since`'s str.strip() took all nine
        # of these; the base took vt_behind, ff_behind and
        # folded_continuation_behind — its str.splitlines() cut them off,
        # ruled in by (Q1) — and refused the other six)
        ("trail_nbsp_behind", f"Sub\n\nFactory-Story: {STORY}\xa0\n"),
        ("nbsp_before_id", f"Sub\n\nFactory-Story: \xa0{STORY}\n"),
        ("ideo_3000_behind", f"Sub\n\nFactory-Story: {STORY}\u3000\n"),
        ("us_1f_behind", f"Sub\n\nFactory-Story: {STORY}\x1f\n"),
        ("vt_behind", f"Sub\n\nFactory-Story: {STORY}\x0b\n"),
        ("ff_behind", f"Sub\n\nFactory-Story: {STORY}\x0c\n"),
        ("folded_continuation_behind",
         f"Sub\n\nFactory-Story: {STORY}\n and a folded continuation\n"),
        # the key's case is git's to fold: the value reads the same
        ("lower_key_nbsp", f"Sub\n\nfactory-story: {STORY}\xa0\n"),
        ("lower_key_folded",
         f"Sub\n\nfactory-story: {STORY}\n and a folded continuation\n"),
    ]
    for label, message in adopted + refused:
        fx._git(repo, "commit", "-q", "--allow-empty", "-m", message)
        sha = fx.target_head(repo)
        want = label in {name for name, _ in adopted}
        assert local.carries_trailer(repo, sha, STORY) is want, label
    # the format's trailing %x00 leaves one empty last piece once the
    # closing line end is taken off; an empty id names no story (r2-2
    # C1-2: the guard `bool(story) and` in the reader's return)
    assert local.carries_trailer(repo, sha, "") is False


# -------------------------------------------- the delivery's two routes ---


def test_persons_body_line_is_refused_a_trailer_proper_is_adopted(tmp_path):
    """D5's second route, a person's commit on the target: a body line that
    quotes the trailer is no naming — the delivery refuses, nothing is
    adopted (the base answered ``merged`` with the person's commit); the
    same commit with the trailer proper is adopted as it sits."""
    # the body line: refused
    ns = fx.deliverable(tmp_path / "body")
    person = _commit_message_on_target(
        ns.root,
        "the same change, by hand\n\nsome words quoting it:\n"
        f"Factory-Story: {STORY}\nand words after it\n")
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "refused", out
    assert out["error"] == f"{STORY} has no changes against develop", out
    assert fx.target_head(ns.root) == person  # nothing was adopted or merged

    # the trailer proper: adopted
    ns2 = fx.deliverable(tmp_path / "proper")
    person2 = _commit_message_on_target(
        ns2.root, f"{STORY}: Sample story\n\nFactory-Story: {STORY}\n")
    out2 = fx.work(ns2.root, run=ns2.run)
    assert out2["state"] == "merged", out2
    assert out2["merged_sha"] == person2  # adopted, no second merge
    assert fx.target_head(ns2.root) == person2

    # the trailer whose value is the id and a no-break space behind it:
    # not the id whole — refused, nothing adopted (r2; on `since` the
    # strip reader answered merged with the person's commit)
    ns3 = fx.deliverable(tmp_path / "trail-nbsp")
    person3 = _commit_message_on_target(
        ns3.root, f"Sub\n\nFactory-Story: {STORY}\xa0\n")
    out3 = fx.work(ns3.root, run=ns3.run)
    assert out3["state"] == "refused", out3
    assert out3["error"] == f"{STORY} has no changes against develop", out3
    assert fx.target_head(ns3.root) == person3  # the target stands


def test_hub_members_body_line_is_no_adoption_the_standing_merge_is(
        tmp_path, monkeypatch):
    """At a hub member the reader runs where the commits were listed
    (ORCH-1279), and it reads trailers: a person's commit on the member's
    own branch whose body quotes the trailer line is no naming — the
    standing merge that carries the trailer proper is adopted (the base
    adopted the person's commit: its reader took the body line)."""
    from tests.unit import test_hub_deliver_story as th
    from tests.unit.hub_run_project import release_hub
    from vsdd.delivery import deliver, local
    from vsdd.state.hub import site

    hub, cycle = release_hub(tmp_path)
    spec, run_id = th._admitted(hub, tmp_path)
    th._evidenced(hub, spec)
    th._work_ns(monkeypatch, hub)
    member = site(hub, "api")
    target_branch = spec["target"]

    _kill(monkeypatch, "moved")
    with pytest.raises(RuntimeError):
        deliver.work(fx.job_context(hub, HUB_STORY, run_id))
    standing = _rev(member.git, "rev-parse", f"refs/heads/{target_branch}")

    # a person's commit on the member's own branch: a body line that quotes
    # the trailer, with words after it and no trailer block
    tree = _rev(member.git, "rev-parse", f"{standing}^{{tree}}")
    person = _rev(member.git, "-c", "user.name=A Person", "-c",
                  "user.email=person@example.test", "commit-tree", tree,
                  "-p", standing,
                  "-m", "a person's aside\n\nsome words quoting it:\n"
                        f"Factory-Story: {HUB_STORY}\nand words after it\n")
    _rev(member.git, "update-ref", f"refs/heads/{target_branch}", person)

    local.drop_intent(hub, HUB_STORY)
    _descope(hub, spec["cycle"], HUB_STORY)

    out = deliver.work(fx.job_context(hub, HUB_STORY, run_id))
    assert out["ok"] is True, out
    assert out["state"] == "merged", out
    assert out["merged_sha"] == standing, out  # the standing merge, not the body line
    now = _rev(member.git, "rev-parse", f"refs/heads/{target_branch}")
    assert now == person  # the target never moves back (S4R-delivery-1)
    assert fx.closure_of(hub, HUB_STORY)["delivery"]["state"] == "merged"
