"""ORCH-1034, the round co-final-product-207 (close-out, second pass): the
sync's combine ended in an internal error where a change arrived for a path
at which this clone holds a symbolic link whose target lies outside its
state directory -- ``the combine failed unexpectedly: AttributeError("'
Project' object has no attribute 'config'")`` -- and every later sync of
that clone failed the same way until the link was removed by hand.

The ruling of the orchestrating session (06:26 on 2026-12-07): a state path
is classed by the place it stands at -- never through a link's resolved
form; ``hooks/paths.py`` does not move. The second pass anchors the entry
under the resolved root (a root spelled through a symlinked folder, as
``vsdd -C <alias>`` hands it, classes the same places) and asks every
component of the path below ``.factory`` with ``lstat`` (a link at an
ancestor folder stands between the root and the leaf). Measured on the base
82a5a5f7 (U/.check/co-final-product-118-report keeps the plays these worlds
mirror, n01 to n08): a clone comes to hold such a link by hand committed in
its own mount, or by taking one a publisher clone pushed to the bare -- the
shapes n02 (the record replaces the link), n03 (the removal arrives) and
n06 (the remote's link changes, then the record is put back) all end
``synced``, the way out by hand restores the record, and every world
without a link answers as it answers on the base (the classifier equals
``classes_of`` for a link-free state tree, leg for leg).

Each world here is a real pair made as ``tests/unit/_team_sync.pair`` makes
one; a link is made by hand in the test's own world alone and nothing
leaves the test's temporary directory. No test starts a session and no
assertion of a landed test is weakened: ``test_team_sync_combine.py`` and
``test_fix_sync_local_arrive.py`` are run whole beside this file, unchanged.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from tests.unit._team_sync import pair
from tests.unit.test_team_claims_take import _mounted
from vsdd.state.decisions import decision_open
from vsdd.state.digests import spec_digest
from vsdd.state.sync import sync
from vsdd.state.sync_combine import _classifier, class_write_mode

BRANCH = "factory-artifacts"
REL = "cycles/_standing/decisions/spec.json"
HANDLER = "Factory Test 9"


def _sh(cwd, *args, check=True):
    done = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True)
    if check and done.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} in {cwd}: {done.stderr.strip()}")
    return done.stdout


def _held(mount: Path) -> str:
    """How the mount holds the record path: the link's text or 'file'."""
    path = mount / REL
    if path.is_symlink():
        return "link -> " + os.readlink(path)
    if path.exists():
        return "file"
    return "absent"


def _world(tmp: Path, change: str, inside: bool, b_via: Path | None = None) -> dict:
    """One world: a real pair; the record opened, published and taken; the
    hand-made held link in clone B's mount, committed there with raw git the
    way an earlier whole flush leaves a held link standing; then the
    change -- the record restored (its text really changed, so an arrival
    reaches B's combine), removed or pointed elsewhere -- and every sync's
    answer, kept under the leg's name. B's own syncs are spelled through
    ``b_via`` (an alias of ``tmp`` the caller made) when one is given, the
    spelling ``vsdd -C <alias>`` hands a real call."""
    ns = pair(tmp)
    _mounted(ns.clone)
    b = (b_via / "clone-b") if b_via is not None else ns.clone
    legs: dict = {}
    legs["a_switch"] = sync(ns.origin, "sync")
    digest, files = spec_digest(ns.origin)
    decision_open(ns.origin, cycle="_standing", kind="spec", packet="# Spec\n",
                  digest=digest, files=files)
    legs["a_publish"] = sync(ns.origin, "sync")
    legs["b_take"] = sync(b, "sync")
    record_text = (ns.origin / ".factory" / REL).read_text(encoding="utf-8")
    assert legs["b_take"]["state"] == "synced", legs["b_take"]

    # The link's outside target stands and parses (no link of the world
    # dangles but the relative one a deliberate inside link names): the
    # target lies outside every state directory, under the world's own tmp.
    if inside:
        target = "alpha.json"
    else:
        elsewhere = tmp / "elsewhere"
        elsewhere.mkdir(parents=True, exist_ok=True)
        (elsewhere / "alpha.json").write_text(
            "{\n  \"id\": \"alpha\"\n}\n", encoding="utf-8")
        target = str(elsewhere / "alpha.json")

    # The hand-made link at the record's place in B's mount alone: relative
    # text when ``inside`` (its target stays inside the state directory),
    # the publishing machine's absolute path otherwise -- the case the
    # finding names, whose resolved form lies outside B's state directory.
    mount = ns.clone / ".factory"
    place = mount / REL
    place.parent.mkdir(parents=True, exist_ok=True)
    place.unlink(missing_ok=True)
    os.symlink(target, str(place))
    _sh(mount, "add", "-A")
    _sh(mount, "-c", f"user.name={HANDLER}", "-c", f"user.email={HANDLER}@example.test",
        "commit", "-m", "hand: the held link stands in the mount")
    hand_commit = _sh(mount, "rev-parse", "HEAD").strip()
    assert _held(mount).startswith("link -> "), _held(mount)

    if change == "restore":
        (ns.origin / ".factory" / REL).unlink()
        (ns.origin / ".factory" / REL).write_text(record_text + "\n", encoding="utf-8")
    elif change == "remove":
        (ns.origin / ".factory" / REL).unlink()
    legs["a_change"] = sync(ns.origin, "sync")
    legs["b_final"] = sync(b, "sync")
    legs["b_again"] = sync(b, "sync")

    # The way out by hand (the finding's n08 remedy): the held-link commit
    # undone, B's link removed, the record written back from the remote's
    # copy -- the remedy the push refusal itself names -- and every later
    # sync of every clone answers synced with the record standing.
    if change == "restore":
        _sh(mount, "reset", "-q", f"{hand_commit}^")
        place.unlink()
        place.write_text(_sh(mount, "show", f"refs/remotes/upstream/{BRANCH}:{REL}"),
                         encoding="utf-8")
        legs["b_way_out"] = sync(b, "sync")
        legs["a_way_out"] = sync(ns.origin, "sync")
        legs["b_held_after_way_out"] = _held(mount)
        legs["a_held_after_way_out"] = _held(ns.origin / ".factory")
    return legs


def _opened(tmp: Path):
    """The opening legs of a published-link world: a real pair; the record
    opened, published and taken; the link's outside target written."""
    ns = pair(tmp)
    _mounted(ns.clone)
    answers: dict = {}
    answers["a_switch"] = sync(ns.origin, "sync")
    digest, files = spec_digest(ns.origin)
    decision_open(ns.origin, cycle="_standing", kind="spec", packet="# Spec\n",
                  digest=digest, files=files)
    answers["a_publish"] = sync(ns.origin, "sync")
    answers["b_take"] = sync(ns.clone, "sync")
    record_text = (ns.origin / ".factory" / REL).read_text(encoding="utf-8")
    assert answers["b_take"]["state"] == "synced", answers["b_take"]
    elsewhere = tmp / "elsewhere"
    elsewhere.mkdir(parents=True, exist_ok=True)
    (elsewhere / "alpha.json").write_text("{\n  \"id\": \"alpha\"\n}\n", encoding="utf-8")
    return ns, record_text, elsewhere


def _publisher(tmp: Path, bare: Path, name: str):
    """A publisher clone of the bare: raw git only, its own branch of the
    state tree checked out, ready to commit at the record's place."""
    pub = tmp / name
    _sh(tmp, "clone", str(bare), str(pub))
    _sh(pub, "config", "user.name", HANDLER)
    _sh(pub, "config", "user.email", f"{HANDLER}@example.test")
    _sh(pub, "fetch", "origin", f"+refs/heads/{BRANCH}:refs/heads/{BRANCH}")
    _sh(pub, "checkout", "-q", BRANCH)
    return pub


def _take_raw(clone: Path, remote: str, head: str):
    """A clone takes a published head with raw git: the mount fast-forwards
    onto it and the clone record's remote head is set to it, exactly what a
    successful sync leaves behind."""
    mount = clone / ".factory"
    _sh(mount, "fetch", remote, f"+refs/heads/{BRANCH}:refs/remotes/{remote}/{BRANCH}")
    _sh(mount, "merge", "--ff-only", f"refs/remotes/{remote}/{BRANCH}")
    record_path = mount / "local" / "clone.json"
    record = json.loads(record_path.read_text(encoding="utf-8"))
    record["sync"]["remote_head"] = head
    record_path.write_text(json.dumps(record, separators=(",", ":")), encoding="utf-8")


def test_the_combine_ends_in_no_internal_error_over_a_held_link(tmp_path):
    """Outside link or inside link, every leg answers alike and none names
    the internal error: the place the entry stands at classes it (ORCH-1034;
    on the base the outside remove world answers ``failed`` with the
    AttributeError, and every later sync repeats it)."""
    for change in ("restore", "remove"):
        inside = _world(tmp_path / f"{change}-inside", change, inside=True)
        outside = _world(tmp_path / f"{change}-outside", change, inside=False)
        for legs in (inside, outside):
            for leg, answer in legs.items():
                if isinstance(answer, dict):
                    assert "AttributeError" not in (answer.get("error") or ""), \
                        (change, leg, answer)
                    assert "combine failed unexpectedly" not in (answer.get("error") or ""), \
                        (change, leg, answer)
        for leg, answer in outside.items():
            twin = inside[leg]
            if isinstance(answer, dict) and isinstance(twin, dict):
                assert answer["state"] == twin["state"], (change, leg, answer, twin)
                assert answer["ok"] == twin["ok"], (change, leg, answer, twin)


def test_a_hand_committed_link_is_refused_at_the_push_never_taken(tmp_path):
    """What a clone with a hand-committed link answers when an arrival for
    the linked place really reaches its combine: the combine classes the
    place and takes the record (on the base the combine itself ends in the
    AttributeError), and the push guard then refuses to publish the
    hand-committed link in the pushed span -- the refusal repeats on every
    later sync, and clone A's own change answers synced."""
    legs = _world(tmp_path / "held", "restore", inside=False)
    assert legs["a_change"]["state"] == "synced", legs["a_change"]
    assert legs["b_final"]["state"] == "refused", legs["b_final"]
    assert "push refused" in legs["b_final"]["error"], legs["b_final"]
    assert legs["b_again"]["state"] == "refused", legs["b_again"]
    assert "push refused" in legs["b_again"]["error"], legs["b_again"]


def test_the_way_out_by_hand_leaves_every_clone_the_restored_record(tmp_path):
    """The way out by hand ends with every clone holding the restored
    record (ORCH-936's last step): the reset, the link's removal and the
    remote's copy put the record back, and the sync answers synced. The
    link of this world is hand-committed in clone B alone and never
    published -- the push guard's refusal of that hand commit is what calls
    for the way out; a link both clones hold over the state branch, made by
    a publisher clone and taken by raw git, is the published world, pinned
    by the table-driven test below."""
    legs = _world(tmp_path / "way-out", "restore", inside=False)
    assert legs["b_way_out"]["state"] == "synced", legs["b_way_out"]
    assert legs["a_way_out"]["state"] == "synced", legs["a_way_out"]
    assert legs["b_held_after_way_out"] == "file", legs["b_held_after_way_out"]
    assert legs["a_held_after_way_out"] == "file", legs["a_held_after_way_out"]
    assert json.loads((tmp_path / "way-out" / "clone-b" / ".factory" / REL)
                      .read_text(encoding="utf-8"))["id"]


def test_b_syncs_through_an_alias_spelling_answer_as_the_real_ones(tmp_path):
    """B's syncs spelled through a symlinked folder -- ``vsdd -C <alias>``
    hands a root spelled so (cli/dispatch.py resolves no symlink) -- answer
    leg for leg what the real spelling answers, inside and outside link;
    the anchored entry is what the classifier classes (on the base the
    alias spelling repeats the AttributeError)."""
    for change in ("restore", "remove"):
        for inside in (True, False):
            key = f"{change}-{str(inside).lower()}"
            real = _world(tmp_path / f"{key}-real", change, inside=inside)
            alias = tmp_path / f"{key}-alias"
            os.symlink(tmp_path / f"{key}-alias-world", alias)
            spelled = _world(tmp_path / f"{key}-alias-world", change,
                             inside=inside, b_via=alias)
            for leg, answer in spelled.items():
                if not isinstance(answer, dict):
                    continue
                assert "AttributeError" not in (answer.get("error") or ""), \
                    (key, leg, answer)
                twin = real[leg]
                if isinstance(twin, dict):
                    assert answer["state"] == twin["state"], (key, leg, answer, twin)
                    assert answer["ok"] == twin["ok"], (key, leg, answer, twin)
                    if "pulled" in twin:
                        assert answer["pulled"] == twin["pulled"], (key, leg, answer, twin)
                    if "pushed" in twin:
                        assert answer["pushed"] == twin["pushed"], (key, leg, answer, twin)


def test_an_arrival_over_a_published_link_is_taken_synced(tmp_path):
    """A link the base publishes is one both clones hold: a publisher clone
    of the bare pushes the link commit, each clone takes it with raw git and
    its sync record's remote head is set to it. Over that published link
    the n02 shape (the record replaces the link) and the n03 shape (the
    removal arrives) answer synced, and the n06 shape answers as the
    report's mark answers -- the changed link refused, the record put back
    on the state branch by hand, and every later sync of every clone
    synced. On the base the n02 and n03 combine ends in the AttributeError
    instead."""
    tmp = tmp_path / "published"
    ns, record_text, elsewhere = _opened(tmp)
    pub = _publisher(tmp, ns.bare, "pub")
    (pub / REL).unlink(missing_ok=True)
    os.symlink(str(elsewhere / "alpha.json"), str(pub / REL))
    _sh(pub, "add", "-A")
    _sh(pub, "commit", "-qm", "publisher: the held link stands in the state branch")
    link_commit = _sh(pub, "rev-parse", "HEAD").strip()
    _sh(pub, "push", "-q", "origin", f"HEAD:refs/heads/{BRANCH}")
    _take_raw(ns.origin, "shared", link_commit)
    _take_raw(ns.clone, "upstream", link_commit)
    assert _held(ns.origin / ".factory").startswith("link -> ")
    assert _held(ns.clone / ".factory").startswith("link -> ")

    # n02: clone A puts the regular record back and publishes it; B takes
    # the record over its published link, and the later sync answers synced.
    (ns.origin / ".factory" / REL).unlink()
    (ns.origin / ".factory" / REL).write_text(record_text, encoding="utf-8")
    n02_a = sync(ns.origin, "sync")
    assert n02_a["state"] == "synced", n02_a
    n02_b = sync(ns.clone, "sync")
    assert n02_b["state"] == "synced", n02_b
    assert n02_b.get("pulled", 0) >= 1, n02_b
    assert _held(ns.clone / ".factory") == "file", _held(ns.clone / ".factory")
    assert sync(ns.clone, "sync")["state"] == "synced"

    # n03: the link's removal arrives; B takes it.
    (ns.origin / ".factory" / REL).unlink()
    n03_a = sync(ns.origin, "sync")
    assert n03_a["state"] == "synced", n03_a
    n03_b = sync(ns.clone, "sync")
    assert n03_b["state"] == "synced", n03_b
    assert not (ns.clone / ".factory" / REL).exists()

    # n06: the remote's link changes -- refused with the arriving link's
    # own words -- then the record is put back on the state branch by hand
    # and every clone takes it, synced.
    _sh(pub, "fetch", "-q", "origin")
    _sh(pub, "reset", "-q", "--hard", f"origin/{BRANCH}")
    (elsewhere / "beta.json").write_text("{\n  \"id\": \"beta\"\n}\n", encoding="utf-8")
    os.symlink(str(elsewhere / "beta.json"), str(pub / REL))
    _sh(pub, "add", "-A")
    _sh(pub, "commit", "-qm", "publisher: the link's text changes")
    _sh(pub, "push", "-q", "origin", f"HEAD:refs/heads/{BRANCH}")
    n06_b = sync(ns.clone, "sync")
    assert n06_b["state"] == "refused", n06_b
    assert "symbolic link arrives from upstream" in n06_b["error"], n06_b
    n06_a = sync(ns.origin, "sync")
    assert n06_a["state"] == "refused", n06_a
    assert "symbolic link arrives from shared" in n06_a["error"], n06_a
    _sh(pub, "fetch", "-q", "origin")
    _sh(pub, "reset", "-q", "--hard", f"origin/{BRANCH}")
    (pub / REL).unlink()
    (pub / REL).write_text(record_text, encoding="utf-8")
    _sh(pub, "add", "-A")
    _sh(pub, "commit", "-qm", "publisher: the record put back by hand")
    _sh(pub, "push", "-q", "origin", f"HEAD:refs/heads/{BRANCH}")
    n06_b_back = sync(ns.clone, "sync")
    assert n06_b_back["state"] == "synced", n06_b_back
    assert n06_b_back.get("pulled", 0) == 2, n06_b_back
    n06_a_back = sync(ns.origin, "sync")
    assert n06_a_back["state"] == "synced", n06_a_back
    assert n06_a_back.get("pulled", 0) == 2, n06_a_back
    assert _held(ns.origin / ".factory") == "file", _held(ns.origin / ".factory")
    assert _held(ns.clone / ".factory") == "file", _held(ns.clone / ".factory")
    assert sync(ns.clone, "sync")["state"] == "synced"
    assert sync(ns.origin, "sync")["state"] == "synced"


def _published_link_world(root: Path, inside: bool, b_alias: Path | None):
    """One fresh published-link world: a real pair; the record opened,
    published and taken; a publisher clone of the bare pushes the held link,
    and each clone takes it with raw git and its sync record's remote head
    is set to it -- the report's kept play. Answers the pair, the publisher
    clone, the record's text and the root B's syncs are spelled through."""
    ns = pair(root)
    _mounted(ns.clone)
    answers: dict = {}
    answers["a_switch"] = sync(ns.origin, "sync")
    digest, files = spec_digest(ns.origin)
    decision_open(ns.origin, cycle="_standing", kind="spec", packet="# Spec\n",
                  digest=digest, files=files)
    answers["a_publish"] = sync(ns.origin, "sync")
    answers["b_take"] = sync(ns.clone, "sync")
    record_text = (ns.origin / ".factory" / REL).read_text(encoding="utf-8")
    assert answers["b_take"]["state"] == "synced", answers["b_take"]

    pub = _publisher(root, ns.bare, "pub")
    (pub / REL).unlink(missing_ok=True)
    (pub / REL).parent.mkdir(parents=True, exist_ok=True)
    if inside:
        # Relative text: the published link stays inside every state
        # directory, the twin of the outside link the finding names.
        target = "alpha.json"
    else:
        elsewhere = root / "elsewhere"
        elsewhere.mkdir(parents=True, exist_ok=True)
        (elsewhere / "alpha.json").write_text("{\n  \"id\": \"alpha\"\n}\n", encoding="utf-8")
        target = str(elsewhere / "alpha.json")
    os.symlink(target, str(pub / REL))
    _sh(pub, "add", "-A")
    _sh(pub, "commit", "-qm", "publisher: the held link stands in the state branch")
    link_commit = _sh(pub, "rev-parse", "HEAD").strip()
    _sh(pub, "push", "-q", "origin", f"HEAD:refs/heads/{BRANCH}")
    _take_raw(ns.origin, "shared", link_commit)
    _take_raw(ns.clone, "upstream", link_commit)
    assert _held(ns.origin / ".factory").startswith("link -> ")
    assert _held(ns.clone / ".factory").startswith("link -> ")
    b = (b_alias / "clone-b") if b_alias is not None else ns.clone
    return ns, pub, record_text, b


def _shape_legs(root: Path, shape: str, inside: bool, b_alias: Path | None) -> dict:
    """One shape of the report played from a fresh published world of its
    own: the legs' answers under the leg's name. n02 -- the record replaces
    the published link; n03 -- the removal arrives while both clones hold
    the published link; n06 -- the link's text changes while both hold the
    old link, then the record is put back on the state branch by hand."""
    ns, pub, record_text, b = _published_link_world(root, inside, b_alias)
    legs: dict = {}
    if shape == "n02":
        (ns.origin / ".factory" / REL).unlink()
        (ns.origin / ".factory" / REL).write_text(record_text, encoding="utf-8")
        legs["a_change"] = sync(ns.origin, "sync")
        legs["b_final"] = sync(b, "sync")
        legs["b_later"] = sync(b, "sync")
        legs["b_holds"] = _held(ns.clone / ".factory")
    elif shape == "n03":
        (ns.origin / ".factory" / REL).unlink()
        legs["a_change"] = sync(ns.origin, "sync")
        legs["b_final"] = sync(b, "sync")
        legs["b_later"] = sync(b, "sync")
        legs["b_holds"] = _held(ns.clone / ".factory")
    elif shape == "n06":
        _sh(pub, "fetch", "-q", "origin")
        _sh(pub, "reset", "-q", "--hard", f"origin/{BRANCH}")
        (pub / REL).unlink(missing_ok=True)
        if inside:
            changed = "beta.json"
        else:
            elsewhere = root / "elsewhere"
            (elsewhere / "beta.json").write_text(
                "{\n  \"id\": \"beta\"\n}\n", encoding="utf-8")
            changed = str(elsewhere / "beta.json")
        os.symlink(changed, str(pub / REL))
        _sh(pub, "add", "-A")
        _sh(pub, "commit", "-qm", "publisher: the link's text changes")
        _sh(pub, "push", "-q", "origin", f"HEAD:refs/heads/{BRANCH}")
        legs["b_change"] = sync(b, "sync")
        _sh(pub, "fetch", "-q", "origin")
        _sh(pub, "reset", "-q", "--hard", f"origin/{BRANCH}")
        (pub / REL).unlink(missing_ok=True)
        (pub / REL).write_text(record_text, encoding="utf-8")
        _sh(pub, "add", "-A")
        _sh(pub, "commit", "-qm", "publisher: the record put back by hand")
        _sh(pub, "push", "-q", "origin", f"HEAD:refs/heads/{BRANCH}")
        legs["b_final"] = sync(b, "sync")
        legs["a_final"] = sync(ns.origin, "sync")
        legs["b_later"] = sync(b, "sync")
        legs["b_holds"] = _held(ns.clone / ".factory")
    else:
        raise AssertionError(f"no such shape: {shape}")
    return legs


def _pin_shape(shape: str, legs: dict) -> None:
    """What the report's kept play answers for one shape; every later sync
    of the clone answers synced."""
    if shape == "n02":
        assert legs["a_change"]["state"] == "synced", legs["a_change"]
        assert legs["b_final"]["state"] == "synced", legs["b_final"]
        assert legs["b_final"].get("pulled", 0) >= 1, legs["b_final"]
        assert legs["b_holds"] == "file", legs["b_holds"]
    elif shape == "n03":
        assert legs["a_change"]["state"] == "synced", legs["a_change"]
        assert legs["b_final"]["state"] == "synced", legs["b_final"]
        assert legs["b_holds"] == "absent", legs["b_holds"]
    else:
        assert legs["b_change"]["state"] == "refused", legs["b_change"]
        assert "symbolic link arrives from upstream" in (legs["b_change"].get("error") or ""), \
            legs["b_change"]
        assert legs["b_final"]["state"] == "synced", legs["b_final"]
        assert legs["b_final"].get("pulled", 0) == 2, legs["b_final"]
        assert legs["a_final"]["state"] == "synced", legs["a_final"]
        assert legs["a_final"].get("pulled", 0) == 2, legs["a_final"]
        assert legs["b_holds"] == "file", legs["b_holds"]
    assert legs["b_later"]["state"] == "synced", legs["b_later"]


def test_each_published_shape_from_a_fresh_world_answers_as_the_report_kept(tmp_path):
    """The published shapes, each from a fresh published world of its own
    (a publisher clone pushes the link, both clones take it with raw git
    and record the remote head): the n02, n03 and n06 shapes answer what
    the report's kept play answers -- synced for n02 and n03, for n06 the
    changed link refused and then the record back ``synced`` with
    ``pulled=2`` -- and every later sync of the clone answers synced. For
    an outside and an inside link and for the real and the alias spelling
    of B, the outside world equals the inside world leg for leg (state, ok,
    pulled, pushed). On the base classifier (break row
    ``orch-1034-place-classing-disabled``) the outside worlds end in the
    AttributeError instead and the leg-for-leg equality fails."""
    for shape in ("n02", "n03", "n06"):
        for spelling in ("real", "alias"):
            inside_alias = outside_alias = None
            inside_root = tmp_path / f"{shape}-inside-{spelling}-world"
            outside_root = tmp_path / f"{shape}-outside-{spelling}-world"
            if spelling == "alias":
                inside_alias = tmp_path / f"{shape}-inside-{spelling}-alias"
                outside_alias = tmp_path / f"{shape}-outside-{spelling}-alias"
                os.symlink(inside_root, inside_alias)
                os.symlink(outside_root, outside_alias)
            inside = _shape_legs(inside_root, shape, True, inside_alias)
            outside = _shape_legs(outside_root, shape, False, outside_alias)
            _pin_shape(shape, inside)
            _pin_shape(shape, outside)
            for leg, answer in outside.items():
                twin = inside[leg]
                if not isinstance(answer, dict) or not isinstance(twin, dict):
                    continue
                assert answer["state"] == twin["state"], (shape, spelling, leg, answer, twin)
                assert answer["ok"] == twin["ok"], (shape, spelling, leg, answer, twin)
                if "pulled" in answer:
                    assert answer["pulled"] == twin["pulled"], \
                        (shape, spelling, leg, answer, twin)
                if "pushed" in answer:
                    assert answer["pushed"] == twin["pushed"], \
                        (shape, spelling, leg, answer, twin)


def test_a_held_link_at_a_text_place_answers_diverged_ruled(tmp_path):
    """The ruling of the orchestrating session on the report's six
    text-place worlds (ruling-way-a of the co-final-product-207 join,
    12:59 on 2026-12-07, (a)): ``a link inside the state directory, held by
    hand at a text place and pointing at a tool-written record, answers
    diverged once the other clone changes that place''. Played through the
    real sync for a relative and an absolute target -- the place's class
    decides, never the link's resolved form -- and for the real and the
    alias spelling of B: ``diverged`` with nothing taken, and clone A's
    later sync answers synced."""
    for relative in (True, False):
        for spelling in ("real", "alias"):
            root = tmp_path / f"text-place-{'rel' if relative else 'abs'}-{spelling}-world"
            ns = pair(root)
            _mounted(ns.clone)
            answers: dict = {}
            answers["a_switch"] = sync(ns.origin, "sync")
            digest, files = spec_digest(ns.origin)
            decision_open(ns.origin, cycle="_standing", kind="spec", packet="# Spec\n",
                          digest=digest, files=files)
            answers["a_publish"] = sync(ns.origin, "sync")
            answers["b_take"] = sync(ns.clone, "sync")
            assert answers["b_take"]["state"] == "synced", answers["b_take"]

            # The text place stands and is published; B takes the text.
            place = ns.origin / ".factory" / "notes" / "readme.txt"
            place.parent.mkdir(parents=True, exist_ok=True)
            place.write_text("written on the origin\n", encoding="utf-8")
            assert sync(ns.origin, "sync")["state"] == "synced"
            assert sync(ns.clone, "sync")["state"] == "synced"

            # B holds the link at the text place by hand, pointing at the
            # tool-written record; committed in B's mount alone.
            target = "../cycles/_standing/decisions/spec.json" if relative \
                else str(ns.origin / ".factory" / REL)
            bmount = ns.clone / ".factory"
            blink = bmount / "notes" / "readme.txt"
            blink.unlink()
            os.symlink(target, str(blink))
            _sh(bmount, "add", "-A")
            _sh(bmount, "-c", f"user.name={HANDLER}",
                "-c", f"user.email={HANDLER}@example.test",
                "commit", "-m", "hand: the link stands at the text place")
            assert blink.is_symlink() and os.readlink(blink) == target

            # A changes the text place and publishes; B's sync answers the
            # ruling's word.
            place.write_text("changed on the origin\n", encoding="utf-8")
            assert sync(ns.origin, "sync")["state"] == "synced"
            alias = None
            if spelling == "alias":
                alias = tmp_path / f"text-place-{'rel' if relative else 'abs'}-{spelling}-alias"
                os.symlink(root, alias)
            b = (alias / "clone-b") if alias is not None else ns.clone
            answer = sync(b, "sync")
            assert answer["state"] == "diverged", answer
            assert answer["ok"] is False, answer
            assert answer.get("pulled", 0) == 0, answer
            assert "a path both sides changed does not combine" in (answer.get("error") or ""), \
                answer
            assert sync(ns.origin, "sync")["state"] == "synced"


def test_class_write_mode_classes_a_held_link_by_its_place(tmp_path):
    """The classifier's unit leg: a held link is classed by the place it
    stands at, and no project attribute beyond the root is asked (the base
    raised AttributeError here). Real root and alias spelling answer alike
    for an inside and an outside leaf link; an ancestor FOLDER link whose
    target lies outside the state directory is recognised (every component
    is asked with lstat, the leaf alone is not asked); and an inside link
    at an unclassed place answers the place's own class, the ruled
    departure from the base's union (C1-3)."""
    root = tmp_path / "proj"
    root.mkdir()
    _sh(root, "init", "-q", "-b", "main")
    _sh(root, "config", "user.email", "factory@example.test")
    _sh(root, "config", "user.name", "Factory Test")
    (root / "README.md").write_text("# scratch\n", encoding="utf-8")
    _sh(root, "add", "-A")
    _sh(root, "commit", "-qm", "initial")
    from tests.unit._repo import run_init

    run_init(root, "init")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "alpha.json").write_text("{\n  \"id\": \"alpha\"\n}\n", encoding="utf-8")

    # A leaf link whose target lies outside the state directory.
    dec = root / ".factory" / "cycles" / "x" / "decisions"
    dec.mkdir(parents=True, exist_ok=True)
    os.symlink(str(elsewhere / "alpha.json"), str(dec / "spec.json"))

    # A leaf link whose target lies inside the state directory.
    notes = root / ".factory" / "notes"
    notes.mkdir(parents=True, exist_ok=True)
    (notes / "readme.txt").write_text("hello\n", encoding="utf-8")
    os.symlink("../cycles/x/decisions/alpha.json", str(notes / "hashed.txt"))

    # An ancestor folder link: the leaf's own mode does not name it.
    far = elsewhere / "far"
    far.mkdir()
    (far / "kept.md").write_text("# kept\n", encoding="utf-8")
    other = root / ".factory" / "cycles" / "y"
    other.mkdir()
    os.symlink(str(far), str(other / "decisions"))

    # An inside link at an unclassed place, pointing at a decision record:
    # the place's class decides (C1-3's ruled answer).
    os.symlink("../cycles/x/decisions/alpha.json", str(notes / "pointer.txt"))

    for spelling in (root, tmp_path / "alias"):
        if spelling != root and not spelling.is_symlink():
            os.symlink(root, spelling)
        assert class_write_mode(spelling, "cycles/x/decisions/spec.json") == "code"
        assert class_write_mode(spelling, "notes/hashed.txt") == "tools"
        assert class_write_mode(spelling, "cycles/y/decisions/kept.md") == "code"
        assert class_write_mode(spelling, "notes/pointer.txt") == "tools"
        assert class_write_mode(spelling, "notes.json") == "code"


def test_the_classifier_equals_classes_of_without_a_link(tmp_path):
    """The differential leg (C1-1): for every path of a link-free pair
    world -- every file of the state tree, and spellings nothing stands at
    -- the one classifier answers what ``hooks.paths.classes_of`` answers."""
    import stat as stat_module

    from vsdd.hooks.paths import classes_of
    from vsdd.project import Project

    tmp = tmp_path / "plain"
    ns, _record_text, _elsewhere = _opened(tmp)
    state = ns.origin / ".factory"
    walked: list[str] = []
    for base, dirs, files in os.walk(state):
        dirs[:] = [d for d in dirs if d != ".git"]
        for name in dirs + files:
            full = Path(base) / name
            assert not stat_module.S_ISLNK(os.lstat(full).st_mode), full
            rel = full.relative_to(state).as_posix()
            assert _classifier(ns.origin)(rel) == classes_of(state / rel, Project(
                root=Path(os.path.realpath(ns.origin)),
                state_dir=state,
                worktree=None,
            )), rel
            walked.append(rel)
    assert walked, "the world's state tree walked empty"
    for rel in ("specs/product/brief.md", "cycles/late/decisions/spec.json",
                "notes.json", "factory.toml"):
        assert _classifier(ns.origin)(rel) == classes_of(state / rel, Project(
            root=Path(os.path.realpath(ns.origin)),
            state_dir=state,
            worktree=None,
        )), rel
