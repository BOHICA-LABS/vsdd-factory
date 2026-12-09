"""Round co-final-product-283's own tests: the close-out's entries
ORCH-1444 and ORCH-1452 at the seams the landed pins do not hold, as the
check of 2026-12-08 bounds them.

ORCH-1444's cells are measured against the bound its ruling sets — the
cells that move are exactly the recipe's hubs whose planned class holds a
member's file; a hub whose members are folders of the hub's own tree and
a single project stand as they stood (the landed pins of
test_orch_1345_hub_planned_tests_class.py and
test_co_final_product_71_round.py hold them), and a nested repository
that is no member's classes nothing still. The plain match of the globs
as written gates every file, a member's included: a planned glob that
names no file waits whoever else claims the files it would name.
ORCH-1452's reading is put right: a backslash in a `[paths]` glob is a
character of a folder's name, matched literally, so the folder named
``a\\b`` is of the class its glob names and the status's fix line and the
packet's note stay the plain sentences that name what a person can
do."""

from __future__ import annotations

import subprocess
import tomllib

import pytest

from . import survey_plan_project as spp
from . import survey_upkeep_project as sup
from ._repo import set_keys
from .test_co_final_product_71_round import (
    _OrderedListing,
    _WALK_CASES,
    _classes_a_file_oracle,
    _loaded_factory,
    MEMBER_CLAUSE,
    PLACEHOLDER_NOTE,
)
from .test_fix_toolchain_source_catch_all import WHOLE as WHOLE_BODY
from .test_packet_sections_units import _write_toolchain


def _source_of(root) -> object:
    data = tomllib.loads(
        (root / ".factory" / "factory.toml").read_text(encoding="utf-8"))
    return (data.get("paths") or {}).get("source", "<absent>")


def _recipe_hub(tmp_path, name):
    """The hub as the proof's recipe builds it (two members, each a
    repository of its own under the hub, the landed builder of that
    shape), the members' tracked trees laid: tally in api, report in
    web."""
    from tests.unit import hub_project

    root = hub_project.make_hub(
        tmp_path / name,
        members=(("api", "repos/api"), ("web", "repos/web")))
    api, web = root / "repos" / "api", root / "repos" / "web"
    assert (api / ".git").exists() and (web / ".git").exists()
    (api / "tally").mkdir()
    (api / "tally" / "summary.py").write_text("VALUE = 1\n", encoding="utf-8")
    (web / "report").mkdir()
    (web / "report" / "render.py").write_text("VALUE = 2\n", encoding="utf-8")
    hub_project._git(api, "add", "-A")
    hub_project._git(api, "commit", "-qm", "tally")
    hub_project._git(web, "add", "-A")
    hub_project._git(web, "commit", "-qm", "report")
    return root


def test_the_walk_enters_the_member_for_a_stem_outside_it(tmp_path):
    """ORCH-1444, the descent half of the walk: the planned glob names only
    a member's file, by its hub-relative path, and its literal stem stands
    outside every member (`repos`, which holds no `.git`) — the walk
    crosses the member's folder because a `[[repo]]` entry names it and
    the member's tree is read: the plan reads pending (the hold-back
    answers through the members, whose own `[paths]` claim their files)
    and the application writes the line. On the base the walk pruned every
    member folder and the plan read current with the waited sentence;
    under the break that takes the descent out it reads current again."""
    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    root = _recipe_hub(tmp_path, "descent")
    _write_toolchain(root, WHOLE_BODY + 'source = ["repos/**/summary.py"]\n')
    spp.approve_spec(root, standing=True)

    plan = toolchain_plan(root)
    assert plan["state"] == "pending", plan
    assert not plan.get("waited"), plan
    applied = toolchain_apply(root)
    assert applied["state"] == "applied", applied
    assert _source_of(root) == ["repos/**/summary.py"], _source_of(root)


def test_a_nested_repository_that_is_no_member_classes_nothing(tmp_path):
    """ORCH-1444, the bound: the cells that move are the recipe's hubs
    whose planned class holds a member's tracked file — and nothing else.
    A nested repository inside a member, one that no `[[repo]]` entry
    names, classes nothing as before: the planned line naming only it
    waits, the catch-all stands, and the status's fix line is the
    standing one."""
    from vsdd.state.status_readiness import checks
    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    root = _recipe_hub(tmp_path, "nested")
    vendor = root / "repos" / "api" / "vendor" / "thing"
    vendor.mkdir(parents=True)
    (vendor / "tool.py").write_text("X = 1\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(vendor)], check=True,
                   capture_output=True, text=True)

    _write_toolchain(
        root, WHOLE_BODY + 'source = ["repos/api/vendor/thing/**"]\n')
    spp.approve_spec(root, standing=True)

    applied = toolchain_apply(root)
    assert applied["state"] == "applied", applied
    assert _source_of(root) == ["**"], "the catch-all must stand"
    # with every other line applied, the held-back source line alone keeps
    # the plan reading current with the waited sentence
    plan = toolchain_plan(root)
    assert plan["state"] == "current", plan
    assert plan.get("waited"), plan
    rows = [row for row in checks(root, None, None)
            if row.get("code") == "readiness_source_waits"]
    assert len(rows) == 1, rows
    # at a hub the fix carries the member's clause (ORCH-1602); the pin
    # holds the imported literal, never the product's constant
    assert rows[0]["fix"] == (
        "a regular file the planned globs name that no class above "
        "claims, read as the walls read it, makes the next survey apply "
        "the line; a file in a nested repository that no [[repo]] entry "
        "names, behind a link, or under .git or .factory is of no class"
        + MEMBER_CLAUSE), rows[0]


def test_a_planned_glob_that_names_no_file_waits_at_the_hub(tmp_path):
    """ORCH-1444, the check's part 1: the plain match of the globs as
    written is the gate of every file, a member's included. At the recipe's
    hub a planned glob that names no file — `repos/api/tally/*.rs` and
    `**/*.rs` alike, no `.rs` file existing — waits, whatever the members'
    own `[paths]` claim: under the second reader (the member's view alone,
    the gate dropped for a member's file) the line was applied over the
    catch-all and left the plan's spent glob standing (measured on the
    pass-1 mark 2026-12-08: both worlds pending, applied). After the
    application the plan reads current with the waited sentence and the
    catch-all stands."""
    import json as _json

    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    for name, globs in (("star-rs", ["repos/api/tally/*.rs"]),
                        ("any-rs", ["**/*.rs"])):
        root = _recipe_hub(tmp_path / "prefilter", name)
        _write_toolchain(
            root, WHOLE_BODY + 'source = %s\n' % _json.dumps(globs))
        spp.approve_spec(root, standing=True)

        applied = toolchain_apply(root)
        assert applied["state"] == "applied", applied
        assert _source_of(root) == ["**"], _source_of(root)
        plan = toolchain_plan(root)
        assert plan["state"] == "current", plan
        # at a hub the waited sentence carries the member's clause
        # (ORCH-1602); the pin holds the imported literal, never the
        # product's constant
        assert plan.get("waited") == [
            PLACEHOLDER_NOTE + MEMBER_CLAUSE], plan


def test_the_status_fix_and_the_note_name_what_a_person_can_do(tmp_path):
    """ORCH-1452, the readers turned the reading's way: a backslash in a
    glob is a character of a folder's name, matched literally, so the
    folder named ``a\\b`` holding a regular file is of the class its glob
    names — the line applies and no waited row stands. Where the line
    truly waits (a world holding only ``a/b/x.py``, which the glob as
    written does not name) the status's fix line and the held-back row's
    note are the plain sentences, which name what a person can do and
    nothing that cannot come about (ORCH-1444)."""
    import json as _json

    from vsdd.state.status_readiness import checks
    from vsdd.state.toolchain import _WAITS_NOTE, planned_lines
    from vsdd.state.toolchain import toolchain_plan

    backslash = sup.make(tmp_path / "k34-status")
    set_keys(backslash, "paths", source=["**"])
    (backslash / "a\\b").mkdir()
    (backslash / "a\\b" / "x.py").write_text("X = 1\n", encoding="utf-8")
    _write_toolchain(
        backslash, "[paths]\nsource = %s\n" % _json.dumps(["a\\b/**"]))
    spp.approve_spec(backslash, standing=True)

    plan = toolchain_plan(backslash)
    assert plan["state"] == "pending", plan
    assert not plan.get("waited"), plan

    plain = sup.make(tmp_path / "plain-status")
    set_keys(plain, "paths", source=["**"])
    (plain / "a" / "b").mkdir(parents=True)
    (plain / "a" / "b" / "x.py").write_text("X = 1\n", encoding="utf-8")
    _write_toolchain(
        plain, "[paths]\nsource = %s\n" % _json.dumps(["a\\b/**"]))
    spp.approve_spec(plain, standing=True)
    plan = toolchain_plan(plain)
    assert plan["state"] == "current", plan
    assert plan.get("waited"), plan
    rows = [row for row in checks(plain, None, None)
            if row.get("code") == "readiness_source_waits"]
    assert len(rows) == 1, rows
    # at a single project the fix carries no word of a member (ORCH-1602)
    assert rows[0]["fix"] == (
        "a regular file the planned globs name that no class above "
        "claims, read as the walls read it, makes the next survey apply "
        "the line; a file in a nested repository that no [[repo]] entry "
        "names, behind a link, or under .git or .factory is of no class"
    ), rows[0]
    held = [row for row in planned_lines(plain)["lines"]
            if row.get("table") == "paths" and row.get("key") == "source"]
    assert len(held) == 1, held
    assert held[0]["note"] == _WAITS_NOTE, held


def test_planned_class_inside_a_members_git_or_state_folder_waits(tmp_path):
    """co-final-product-283-C2-1, the cell (V3) forbids, taken back: at the
    recipe's hub a planned source class inside a member's ``.git`` or
    ``.factory`` classes no file of the project. A start whose path below
    the project's root holds a part named ``.git`` or ``.factory`` is
    pruned, inside a member that is a repository of its own as everywhere;
    the member's read lifts only the nested-worktree reason of the prune
    (ORCH-1444), never the name. Each planned glob here names a file only
    the member's own catch-all claims, so the line waits: after the
    application the catch-all stands, the plan reads current with the
    waited sentence, and the status prints readiness_source_waits. Red on
    the round's mark cf3fce9b: there all three worlds were applied (the
    plan read pending, ``[paths].source`` ended as the planned glob, and
    no waited row stood — measured through toolchain_plan,
    toolchain_apply and the status's checks)."""
    import json as _json

    from vsdd.state.status_readiness import checks
    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    worlds = (
        ("git-star", "repos/api/.git/**", None),
        ("git-head", "repos/api/.git/HEAD", None),
        ("factory-star", "repos/api/.factory/**",
         "repos/api/.factory/notes.md"),
    )
    for name, glob_, plant in worlds:
        root = _recipe_hub(tmp_path / "inside-names", name)
        if plant is not None:
            whole = root / plant
            whole.parent.mkdir(parents=True, exist_ok=True)
            whole.write_text("notes\n", encoding="utf-8")
        _write_toolchain(
            root, WHOLE_BODY + "source = %s\n" % _json.dumps([glob_]))
        spp.approve_spec(root, standing=True)

        plan = toolchain_plan(root)
        assert plan["state"] == "pending", (name, plan)
        applied = toolchain_apply(root)
        assert applied["state"] == "applied", (name, applied)
        assert _source_of(root) == ["**"], (name, _source_of(root))
        after = toolchain_plan(root)
        assert after["state"] == "current", (name, after)
        # at a hub the waited sentence carries the member's clause
        # (ORCH-1602); both pins hold the imported literal, never the
        # product's constant
        assert after.get("waited") == [
            PLACEHOLDER_NOTE + MEMBER_CLAUSE], (name, after)
        rows = [row for row in checks(root, None, None)
                if row.get("code") == "readiness_source_waits"]
        assert len(rows) == 1, (name, rows)
        assert rows[0]["fix"] == (
            "a regular file the planned globs name that no class above "
            "claims, read as the walls read it, makes the next survey "
            "apply the line; a file in a nested repository that no "
            "[[repo]] entry names, behind a link, or under .git or "
            ".factory is of no class" + MEMBER_CLAUSE), (name, rows[0])


_WALK_TREE = (
    ("tests", "test_a.py"), ("tally", "pkg", "x.py"),
    ("nest", "n.txt"), ("nest", "deep", "n.txt"),
    ("holder", "linked", "l.txt"), ("across", "f.py"),
    ("across", "sub", "f.py"),
)


def _plant_the_walk_tree(root, locked):
    """The tree of the differential's case, planted under ``root``: the
    files of the class, folders that hold a ``.git`` of their own (a
    folder's and a linked worktree's file), links to walk past and — where
    the case asks it — the folder that cannot be read. The planting, the
    locked seats and the fixed listing order mirror
    test_co_final_product_71_round.py::test_the_walk_answers_as_the_classes_
    of_the_project_do, whose case list this differential plays."""
    for parts in _WALK_TREE:
        path = root.joinpath(*parts)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("X = 1\n", encoding="utf-8")
    (root / "nest" / ".git").mkdir(parents=True, exist_ok=True)
    (root / "holder" / "linked" / ".git").parent.mkdir(
        parents=True, exist_ok=True)
    (root / "holder" / "linked" / ".git").write_text("gitdir: elsewhere\n",
                                                     encoding="utf-8")
    (root / "links").mkdir(exist_ok=True)
    (root / "links" / "l").symlink_to(root / "across",
                                      target_is_directory=True)
    (root / "links" / "f.py").symlink_to(root / "across" / "f.py")
    locked_dir = None
    if locked == "beside":
        locked_dir = root / "tally" / "locked"
        locked_dir.mkdir(parents=True)
    elif locked == "elsewhere":
        locked_dir = root / "out" / "locked"
        locked_dir.mkdir(parents=True)
    if locked_dir is not None:
        locked_dir.chmod(0)
    return locked_dir


def _restore_locked(locked_dir):
    import stat

    if locked_dir is not None:
        locked_dir.chmod(stat.S_IRWXU)


@pytest.mark.parametrize(
    "case,globs,seat,locked,expected",
    _WALK_CASES,
    ids=[one[0] for one in _WALK_CASES],
)
def test_the_member_walk_answers_as_the_single_walk_does(
    tmp_path, monkeypatch, case, globs, seat, locked, expected
):
    """co-final-product-283-C2-1, the class and not the case: every case of
    test_co_final_product_71_round.py::test_the_walk_answers_as_the_classes_
    of_the_project_do (its own case list, imported, never copied) is played
    at a single project's root and again laid inside a member that is a
    repository of its own, the planned glob prefixed by the member's path
    — the same answer in every case, but for the nested-worktree prune at
    the member's own root: the one ``.git``-holder whose prune the
    member's read lifts (a start under the member's root is pruned there
    as a root's own descent never is, and rescued where a ``[[repo]]``
    entry names the member), named here. The member's view mirrors the
    case's own classes (``[repo.paths]`` carries the source catch-all and
    the tests class of the seat), so the seat of the claiming class maps
    whole; the exception is none other: a start inside a nested ``.git``
    or state folder, a link, a linked worktree and an unreadable folder
    answer as at a single project."""
    import os

    from tests.unit._repo import make_project, set_keys
    from vsdd.state.toolchain import _classes_a_file

    if locked != "none" and hasattr(os, "geteuid") and os.geteuid() == 0:
        pytest.skip("an unreadable folder cannot be arranged as root")

    real_scandir = os.scandir

    def ordered(path):
        with real_scandir(path) as listed:
            listed_entries = list(listed)
        listed_entries.sort(key=lambda one: one.name == "locked")
        return _OrderedListing(listed_entries)

    planned = {"source": list(globs), "tests": ["tests/**"]}

    # at a single project's root: the case as the round of
    # co-final-product-71-C2-1 plays it, the oracle beside the walk
    single = sup.make(tmp_path / "single")
    keys = {"source": ["**"]}
    if seat == "loaded":
        keys["tests"] = ["tests/**"]
    set_keys(single, "paths", **keys)
    locked_dir = _plant_the_walk_tree(single, locked)
    data = _loaded_factory(single)
    if seat == "planned":
        data = dict(data, paths={
            key: value for key, value in (data.get("paths") or {}).items()
            if key != "tests"})
    try:
        if locked_dir is not None:
            monkeypatch.setattr(os, "scandir", ordered)
        answer = _classes_a_file(single, list(globs), data, planned)
        oracle = _classes_a_file_oracle(single, globs, data, planned)
    finally:
        monkeypatch.undo()
        _restore_locked(locked_dir)
    assert answer == oracle == expected, (case, answer, oracle, expected)

    # laid inside a member that is a repository of its own: the same tree
    # under ``api/``, the member a git repository, a hand-written [[repo]]
    # entry whose own [repo.paths] mirror the case's classes
    member_root = make_project(tmp_path / "member")
    member_keys = {"source": ["**"]}
    if seat == "loaded":
        member_keys["tests"] = ["tests/**"]
    set_keys(member_root, "paths", **member_keys)
    set_keys(member_root, "project", layout="hub")
    factory = member_root / ".factory" / "factory.toml"
    factory.write_text(
        factory.read_text(encoding="utf-8")
        + '[[repo]]\nname = "api"\npath = "api"\nurl = "u"\n'
        + '[repo.paths]\nsource = ["**"]\ntests = ["tests/**"]\n',
        encoding="utf-8",
    )
    member = member_root / "api"
    member.mkdir()
    subprocess.run(["git", "init", "-q", str(member)],
                   check=True, capture_output=True, text=True)
    member_locked = _plant_the_walk_tree(member, locked)
    prefixed = ["api/" + one for one in globs]
    planned_member = {"source": prefixed, "tests": ["tests/**"]}
    data_member = _loaded_factory(member_root)
    if seat == "planned":
        data_member = dict(data_member, paths={
            key: value
            for key, value in (data_member.get("paths") or {}).items()
            if key != "tests"})
    try:
        if member_locked is not None:
            monkeypatch.setattr(os, "scandir", ordered)
        answer_member = _classes_a_file(
            member_root, list(prefixed), data_member, planned_member)
    finally:
        monkeypatch.undo()
        _restore_locked(member_locked)
    assert answer_member == expected, (
        case, answer_member, expected,
        "the member world answers otherwise: only the nested-worktree "
        "prune at the member's own root may differ, and the member's read "
        "lifts it")


def test_the_stem_ends_above_a_backslash_part_below_a_literal_part(tmp_path):
    """ORCH-1603, the row orch-1452-stem-stops-at-a-backslash-part's world
    of its own, no longer the 71 table's row
    orch-1344-k34-backslash-not-read's world twice: a part that holds a
    backslash BELOW a literal part — the planned glob ``src/a\\b.py`` with
    the file ``src/a\\b.py`` standing (the round's report world s12). The
    stem ends above the part that holds the backslash, the walk starts at
    ``src``, and the literal pre-filter finds the file the way the walls
    do: the line applies (it waited on the base, where the backslash was
    read as a separator and the stem reached ``src/a``, which does not
    exist)."""
    import json as _json

    from tests.unit._repo import set_keys
    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    root = sup.make(tmp_path / "s12")
    set_keys(root, "paths", source=["**"])
    (root / "src").mkdir(exist_ok=True)
    (root / "src" / "a\\b.py").write_text("X = 1\n", encoding="utf-8")
    _write_toolchain(
        root, "[paths]\nsource = %s\n" % _json.dumps(["src/a\\b.py"]))
    spp.approve_spec(root, standing=True)

    plan = toolchain_plan(root)
    assert plan["state"] == "pending", plan
    assert not plan.get("waited"), plan
    applied = toolchain_apply(root)
    assert applied["state"] == "applied", applied
    assert _source_of(root) == ["src/a\\b.py"], _source_of(root)


def test_an_entry_the_hubs_own_reading_refuses_names_no_member(tmp_path):
    """The bound of ORCH-1444, held at the report of the third pass
    (2026-12-08): an entry the hub's own reading refuses is no member of
    the walk. A story worktree of a member, under the member's
    ``.worktrees``, is named by a ``[[repo]]`` entry;
    ``vsdd.hub.member_dir`` refuses a member path inside a tool
    directory, so ``_member_folders`` leaves the entry out and the
    worktree stays a nested worktree that is no member's. Two planned
    globs, one a world: a stem inside the refused entry's folder (the
    start's rescue asks the members) and a stem above it (the descent
    asks them). Each waits: the catch-all stands, the plan reads current
    with the waited sentence, and the status prints
    readiness_source_waits. With the refusal passed over in
    ``_member_folders`` both lines were applied on the pass's mark
    dfe24dfa while the four test files of the unit's line read 345
    passed (the report's measure)."""
    import json as _json

    from tests.unit import hub_project
    from vsdd.state.status_readiness import checks
    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    worlds = (
        ("inside", "repos/api/.worktrees/S-1.01/tally/**"),
        ("above", "repos/api/.worktrees/**"),
    )
    for name, glob_ in worlds:
        root = _recipe_hub(tmp_path / "refused-entry", name)
        api = root / "repos" / "api"
        (api / ".worktrees").mkdir()
        hub_project._git(api, "worktree", "add", "-q", "-b", "s1",
                         str(api / ".worktrees" / "S-1.01"))
        story = api / ".worktrees" / "S-1.01"
        assert (story / "tally" / "summary.py").is_file(), name
        factory = root / ".factory" / "factory.toml"
        factory.write_text(
            factory.read_text(encoding="utf-8")
            + '\n[[repo]]\nname = "story"\n'
            + 'path = "repos/api/.worktrees/S-1.01"\nurl = "u"\n'
            + '[repo.paths]\nsource = ["**"]\n',
            encoding="utf-8",
        )
        _write_toolchain(
            root, WHOLE_BODY + "source = %s\n" % _json.dumps([glob_]))
        spp.approve_spec(root, standing=True)

        plan = toolchain_plan(root)
        assert plan["state"] == "pending", (name, plan)
        applied = toolchain_apply(root)
        assert applied["state"] == "applied", (name, applied)
        assert _source_of(root) == ["**"], (name, _source_of(root))
        after = toolchain_plan(root)
        assert after["state"] == "current", (name, after)
        assert after.get("waited") == [
            PLACEHOLDER_NOTE + MEMBER_CLAUSE], (name, after)
        rows = [row for row in checks(root, None, None)
                if row.get("code") == "readiness_source_waits"]
        assert len(rows) == 1, (name, rows)


def test_the_error_arms_of_the_hubs_own_reading_leave_the_line_waiting(
    tmp_path, monkeypatch
):
    """The arms of the hold-back's refusal (ORCH-1719, the close-out's
    round of 2026-12-08): ``_member_folders`` passes over an entry the
    hub's own reading cannot answer through four arms — ``HubError``,
    ``RuntimeError``, ``OSError`` and ``ValueError``. The ``HubError``
    arm is held by
    ``test_an_entry_the_hubs_own_reading_refuses_names_no_member``; the
    three remaining arms are entered here: ``vsdd.hub.member_dir`` stands
    in to raise ``RuntimeError``, ``OSError`` and ``ValueError`` in turn
    for the recipe hub's entries, ``_member_folders`` answers no member
    each time, and the planned line that names a member's file waits, as
    at a hub with no member that is a repository: the plan reads current
    with the waited sentence, the application leaves the catch-all
    standing, and the status prints one readiness_source_waits row. With
    the arm narrowed to ``except HubError:`` the stand-in's error left
    ``_member_folders`` and this test was red; on the repair's mark
    6ca144b7 the unit's four test files read 346 passed under the
    narrowed arm (the report's measure e1) — no test of theirs entered
    the arms."""
    import vsdd.hub

    from vsdd.state.status_readiness import checks
    from vsdd.state.toolchain import (
        _member_folders,
        toolchain_apply,
        toolchain_plan,
    )

    for name, error in (("runtime", RuntimeError), ("os", OSError),
                        ("value", ValueError)):
        root = _recipe_hub(tmp_path / "error-arms", name)

        def refusing(root, entry, error=error):
            raise error("the hub's own reading refuses the entry")

        monkeypatch.setattr(vsdd.hub, "member_dir", refusing)
        try:
            assert _member_folders(
                root, _loaded_factory(root)) == frozenset(), name

            _write_toolchain(
                root, WHOLE_BODY + 'source = ["repos/**/summary.py"]\n')
            spp.approve_spec(root, standing=True)

            plan = toolchain_plan(root)
            assert plan["state"] == "pending", (name, plan)
            applied = toolchain_apply(root)
            assert applied["state"] == "applied", (name, applied)
            assert _source_of(root) == ["**"], (name, _source_of(root))
            after = toolchain_plan(root)
            assert after["state"] == "current", (name, after)
            assert after.get("waited") == [
                PLACEHOLDER_NOTE + MEMBER_CLAUSE], (name, after)
            rows = [row for row in checks(root, None, None)
                    if row.get("code") == "readiness_source_waits"]
            assert len(rows) == 1, (name, rows)
        finally:
            monkeypatch.undo()


def _a_repository(folder, relative="lib/z.py"):
    """A repository of its own at ``folder`` that holds one file; no
    ``[[repo]]`` entry names it unless the world adds one."""
    (folder / relative).parent.mkdir(parents=True, exist_ok=True)
    (folder / relative).write_text("Z = 1\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(folder)], check=True,
                   capture_output=True, text=True)


def _an_entry(root, name, path):
    """One more ``[[repo]]`` entry of the hub, its own ``[paths]`` naming
    every file of it ``source``."""
    import json as _json

    factory = root / ".factory" / "factory.toml"
    factory.write_text(
        factory.read_text(encoding="utf-8")
        + "\n[[repo]]\nname = %s\npath = %s\n" % (
            _json.dumps(name), _json.dumps(path))
        + 'url = "u"\n[repo.paths]\nsource = ["**"]\n',
        encoding="utf-8",
    )


def _behind_a_link_entry(root):
    # the entry `repos/alias` is a link to the repository `repos/hidden`
    _a_repository(root / "repos" / "hidden")
    (root / "repos" / "alias").symlink_to("hidden")
    _an_entry(root, "lnk", "repos/alias")


def _behind_a_link_among_the_parts(root):
    # the entry `repos/al/extra` reaches `repos/extra`: `al` links to `.`
    _a_repository(root / "repos" / "extra")
    (root / "repos" / "al").symlink_to(".")
    _an_entry(root, "extra", "repos/al/extra")


def _behind_a_link_to_a_folder(root):
    # the entry `repos/ln/kept` reaches `repos/store/kept`: `ln` -> `store`
    _a_repository(root / "repos" / "store" / "kept")
    (root / "repos" / "ln").symlink_to("store")
    _an_entry(root, "kept", "repos/ln/kept")


def _behind_a_link_back_to_itself(root):
    # the entry `repos/extra/back` is a link inside the repository to the
    # repository itself: its raw path is the repository's and one part more
    _a_repository(root / "repos" / "extra")
    (root / "repos" / "extra" / "back").symlink_to(".")
    _an_entry(root, "back", "repos/extra/back")


def _behind_a_link_under_its_names_in_another_order(root):
    # the entry `repos/kept/pair` reaches `repos/pair/kept`: the same names
    (root / "repos" / "kept").mkdir()
    _a_repository(root / "repos" / "pair" / "kept")
    (root / "repos" / "kept" / "pair").symlink_to("../pair/kept")
    _an_entry(root, "swapped", "repos/kept/pair")


def _behind_a_link_in_another_case(root):
    # the entry `repos/HIDDEN` is a link to the repository `repos/hidden`:
    # the raw paths differ by case alone, and a file system that folds
    # case cannot hold the two names side by side
    _a_repository(root / "repos" / "hidden")
    if (root / "repos" / "HIDDEN").exists():
        pytest.skip("this file system folds case: the two names are one")
    (root / "repos" / "HIDDEN").symlink_to("hidden")
    _an_entry(root, "lnk", "repos/HIDDEN")


def _a_members_last_name_inside_a_member(root):
    # a nested repository `repos/web/lib/api`: `api` is a member's last name
    _a_repository(root / "repos" / "web" / "lib" / "api", "f.py")


def _below_a_folder_an_entry_names(root):
    # the entry `repos/group` names the plain folder above the repository
    _a_repository(root / "repos" / "group" / "inner")
    _an_entry(root, "group", "repos/group")


def _an_entrys_path_at_the_end_of_the_folders(root):
    # a nested repository `repos/web/vendor/repos/api` inside the member
    # web: no entry is added, the member's own entry `repos/api` is the
    # one that agrees — the repository's path ends with the entry's whole
    # raw path
    _a_repository(root / "repos" / "web" / "vendor" / "repos" / "api", "f.py")


def _an_entrys_path_at_the_front_of_the_repository(root):
    # the entry `self/repos/hidden` reaches the repository `repos/hidden`:
    # `self` links to `.` at the root, so the entry has one part more at
    # its beginning, and the entry's raw path ends with the repository's
    # path
    _a_repository(root / "repos" / "hidden")
    (root / "self").symlink_to(".")
    _an_entry(root, "self", "self/repos/hidden")


def _first_part_alone_differs(root):
    # the entry `lk/extra` reaches the repository `repos/extra`: `lk`
    # links to `repos`, so the two paths differ in their first part alone
    _a_repository(root / "repos" / "extra")
    (root / "lk").symlink_to("repos")
    _an_entry(root, "aliased", "lk/extra")


# name -> (the world's builder, the repository no entry names by its raw
# path, the planned glob as written, a file of that repository the glob
# names, the entry's raw path that agrees with the repository's only in
# part)
_PARTLY_NAMED = {
    "link_entry_stem_inside": (
        _behind_a_link_entry, "repos/hidden",
        "repos/hidden/lib/**", "lib/z.py", "repos/alias"),
    "link_entry_stem_above": (
        _behind_a_link_entry, "repos/hidden",
        "repos/hid*/lib/**", "lib/z.py", "repos/alias"),
    "link_among_the_parts_stem_inside": (
        _behind_a_link_among_the_parts, "repos/extra",
        "repos/extra/lib/**", "lib/z.py", "repos/al/extra"),
    "link_among_the_parts_stem_above": (
        _behind_a_link_among_the_parts, "repos/extra",
        "repos/ext*/lib/**", "lib/z.py", "repos/al/extra"),
    "link_to_a_folder_stem_inside": (
        _behind_a_link_to_a_folder, "repos/store/kept",
        "repos/store/kept/lib/**", "lib/z.py", "repos/ln/kept"),
    "link_to_a_folder_stem_above": (
        _behind_a_link_to_a_folder, "repos/store/kept",
        "repos/store/**", "lib/z.py", "repos/ln/kept"),
    "link_back_to_itself_stem_inside": (
        _behind_a_link_back_to_itself, "repos/extra",
        "repos/extra/lib/**", "lib/z.py", "repos/extra/back"),
    "link_back_to_itself_stem_above": (
        _behind_a_link_back_to_itself, "repos/extra",
        "repos/ext*/lib/**", "lib/z.py", "repos/extra/back"),
    "names_in_another_order_stem_inside": (
        _behind_a_link_under_its_names_in_another_order, "repos/pair/kept",
        "repos/pair/kept/lib/**", "lib/z.py", "repos/kept/pair"),
    "names_in_another_order_stem_above": (
        _behind_a_link_under_its_names_in_another_order, "repos/pair/kept",
        "repos/pair/**", "lib/z.py", "repos/kept/pair"),
    "another_case_stem_inside": (
        _behind_a_link_in_another_case, "repos/hidden",
        "repos/hidden/lib/**", "lib/z.py", "repos/HIDDEN"),
    "another_case_stem_above": (
        _behind_a_link_in_another_case, "repos/hidden",
        "repos/hid*/lib/**", "lib/z.py", "repos/HIDDEN"),
    "members_last_name_stem_inside": (
        _a_members_last_name_inside_a_member, "repos/web/lib/api",
        "repos/web/lib/api/**", "f.py", "repos/api"),
    "members_last_name_stem_above": (
        _a_members_last_name_inside_a_member, "repos/web/lib/api",
        "repos/web/lib/**", "f.py", "repos/api"),
    "below_an_entrys_folder_stem_inside": (
        _below_a_folder_an_entry_names, "repos/group/inner",
        "repos/group/inner/lib/**", "lib/z.py", "repos/group"),
    "below_an_entrys_folder_stem_above": (
        _below_a_folder_an_entry_names, "repos/group/inner",
        "repos/group/**", "lib/z.py", "repos/group"),
    "entry_at_the_end_of_the_folder_stem_inside": (
        _an_entrys_path_at_the_end_of_the_folders,
        "repos/web/vendor/repos/api",
        "repos/web/vendor/repos/api/**", "f.py", "repos/api"),
    "entry_at_the_end_of_the_folder_stem_above": (
        _an_entrys_path_at_the_end_of_the_folders,
        "repos/web/vendor/repos/api",
        "repos/web/vendor/**", "f.py", "repos/api"),
    "entry_at_the_front_of_the_repository_stem_inside": (
        _an_entrys_path_at_the_front_of_the_repository, "repos/hidden",
        "repos/hidden/lib/**", "lib/z.py", "self/repos/hidden"),
    "entry_at_the_front_of_the_repository_stem_above": (
        _an_entrys_path_at_the_front_of_the_repository, "repos/hidden",
        "repos/hid*/lib/**", "lib/z.py", "self/repos/hidden"),
    "first_part_alone_differs_stem_inside": (
        _first_part_alone_differs, "repos/extra",
        "repos/extra/lib/**", "lib/z.py", "lk/extra"),
    "first_part_alone_differs_stem_above": (
        _first_part_alone_differs, "repos/extra",
        "repos/ext*/lib/**", "lib/z.py", "lk/extra"),
}


@pytest.mark.parametrize("name", sorted(_PARTLY_NAMED))
def test_a_repository_no_entry_names_by_its_raw_path_waits(tmp_path, name):
    """The bound of ORCH-1444, held at the further form of the repair
    (2026-12-08, after the independent reviewer's first look): the walk
    tells a member's folder from a path by the ``[[repo]]`` entry's raw
    path, part for part. A repository of its own that no entry names by
    its raw path is no member of the walk although an entry's path
    agrees with its path in part. The entry reaches it through a link:
    the entry is a link to it under another name (``repos/alias`` to
    ``repos/hidden``), under its name in another case (``repos/HIDDEN``
    to ``repos/hidden``; skipped where the file system folds case and
    cannot hold both names), inside it and back to it
    (``repos/extra/back`` to ``.``) or under its names in another order
    (``repos/kept/pair`` to ``repos/pair/kept``); or a link stands
    among the entry's parts (``repos/al/extra`` where ``al`` links to
    ``.``, and ``repos/ln/kept`` where ``ln`` links to ``store``). Or
    no link is in it: a nested repository inside a
    member whose folder's name is another member's last name
    (``repos/web/lib/api``), and a repository below a plain folder that
    an entry names (``repos/group/inner`` under the entry
    ``repos/group``). Each is played at the recipe's hub with the
    planned glob's stem inside the repository (the start's rescue asks
    the members) and above it (the descent asks them), through the
    plan, the application and the status's checks. Each waits: the
    catch-all stands, the plan reads current with the waited sentence
    and the status prints one readiness_source_waits row; the unit's
    base holds the line back in each too (one export of the base and
    one of the mark, played). With the member folders taken as the hub
    resolves them, or a member told by its last name, by the beginning
    of an entry's path, by its names in any order or without regard to
    case, the planned line was applied in worlds of this kind on the
    repair's first form 6ca144b7 while the unit's four test files
    stayed green. The end-of-path mirrors of those differences, of the
    close-out's round of 2026-12-08 (ORCH-1784, after the independent
    reviewer's second look): a repository whose path agrees with an
    entry's raw path in its LAST parts is no member either — a nested
    repository inside a member whose path ends with the member's own
    entry's whole raw path (``repos/web/vendor/repos/api`` under the
    entry ``repos/api``), an entry with one part more at its beginning
    whose raw path ends with the repository's path (``self/repos/hidden``
    where ``self`` links to ``.``), and an entry that differs from the
    repository's path in its first part alone (``lk/extra`` where ``lk``
    links to ``repos``)."""
    import json as _json

    from vsdd.globs import glob_regex
    from vsdd.state.status_readiness import checks
    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    build, repository, glob_, relative, agrees = _PARTLY_NAMED[name]
    root = _recipe_hub(tmp_path, "partly-named")
    build(root)
    # the world is what its name says: a repository of its own stands
    # there with a file the planned glob names as written, an entry's raw
    # path agrees with its path only in part, and no entry's raw path is
    # its path
    assert (root / repository / ".git").is_dir(), name
    assert (root / repository / relative).is_file(), name
    assert glob_regex(glob_).fullmatch(repository + "/" + relative), name
    raw = [str(entry.get("path", "")) for entry
           in (_loaded_factory(root).get("repo") or [])]
    assert agrees in raw and repository not in raw, (name, raw)

    _write_toolchain(
        root, WHOLE_BODY + "source = %s\n" % _json.dumps([glob_]))
    spp.approve_spec(root, standing=True)

    plan = toolchain_plan(root)
    assert plan["state"] == "pending", (name, plan)
    applied = toolchain_apply(root)
    assert applied["state"] == "applied", (name, applied)
    assert _source_of(root) == ["**"], (name, _source_of(root))
    after = toolchain_plan(root)
    assert after["state"] == "current", (name, after)
    assert after.get("waited") == [
        PLACEHOLDER_NOTE + MEMBER_CLAUSE], (name, after)
    rows = [row for row in checks(root, None, None)
            if row.get("code") == "readiness_source_waits"]
    assert len(rows) == 1, (name, rows)
