"""F-DEFINITION at the green gate (plan section 7, ``def``): the entries at
base and head (D6), the value comparison, d1 to d3 and d5."""

from __future__ import annotations

import subprocess
from pathlib import Path

from tests.unit import flags_story_project as world
from vsdd.flags import story_checks as SCK


def _config(root):
    from vsdd.config import load

    return load(root / ".factory" / "factory.toml")


def _git(tree, *args):
    done = subprocess.run(["git", *args], cwd=tree, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def test_entries_and_compare(tmp_path):
    root, _run = world.make_project(tmp_path)
    tree = world.worktree_of(root)
    config = _config(root)
    entries = SCK.entries(tree, config)
    assert "checkout_v2" in entries.by_key, entries.by_key
    entry = entries.by_key["checkout_v2"][0]
    assert entry.path == "src/flagdefs.py"
    assert SCK.normal(entry.value) == SCK.normal("False")
    assert SCK.normal('"False"') == SCK.normal("false")
    assert SCK.normal("1") != SCK.normal("false")


def test_reports(tmp_path):
    """The four keys that may be empty: with no patterns, each definitions
    file is one entry keyed by its stem, and the gate reports ``definition
    value not measured`` in ``unmeasured`` (WR-flags-story-10). Beside them
    the reports of F-DEFINITION and F-DEFAULT stand in ``unmeasured``:
    ``definitions not validated`` and ``fallback not measured at <n> reads``
    (WR-flags-story-13)."""
    root, _run = world.make_project(tmp_path)
    from tests.unit._repo import set_keys

    set_keys(root, "flags", definition_patterns="")
    world.write_flag_record(root, "flagdefs")
    from vsdd.config import load

    config = load(root / ".factory" / "factory.toml")
    entries = SCK.entries(world.worktree_of(root), config)
    assert entries.by_key, entries
    assert any(key in entries.by_key for key in ("flagdefs",))
    gate = _gate_of(root, config, base_back=0)
    gate.static()
    assert "definition value not measured: flagdefs" in (gate._unmeasured_list or []), \
        gate._unmeasured_list
    # a definitions file changed and no check configured: the report stands
    world.commit_story(root, {"src/flagdefs.py": "# remarked\n"}, "a remark")
    gate = _gate_of(root, config, base_back=1)
    gate.static()
    assert "definitions not validated" in (gate._unmeasured_list or []), \
        gate._unmeasured_list
    # an added read whose pattern captures no default: the fallback report
    root2, _run = world.make_project(tmp_path / "fb")
    world.red_world(root2)
    config2 = _config(root2)
    gate2 = _gate_of(root2, config2, base_back=1)
    gate2.static()
    unmeasured = gate2._unmeasured_list or []
    assert any(one.startswith("fallback not measured at ") for one in unmeasured), \
        unmeasured


def test_shifted_entry(tmp_path):
    """WR-flags-story-19: an entry that only shifted its line is unchanged;
    the base tree is named for the gate's job key (WR-flags-story-14)."""
    root, _run = world.make_project(tmp_path)
    world.red_world(root)
    tree = world.worktree_of(root)
    world.commit_story(root, {"src/flagdefs.py": '# a comment\n\ncheckout_v2 = False\n'},
                       "the entry shifted")
    config = _config(root)
    from vsdd.state import worktrees

    base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=tree, capture_output=True,
                          text=True).stdout.strip()
    gate = _gate_of(root, config, base_back=1)
    gate.job_key = "j1"
    names = []

    def base_tree(name):
        names.append(name)
        return worktrees.detached(root, base, name)

    gate._base_tree = base_tree
    lines = gate.static()
    assert names == ["flagdefs-j1"], names
    assert not any("changed, and the story neither" in one for one in lines), lines
    # two gates of one head name two trees (WR-flags-story-14)
    other = _gate_of(root, config, base_back=1)
    other.job_key = "j2"
    other._base_tree = base_tree
    other.static()
    assert names == ["flagdefs-j1", "flagdefs-j2"], names
    # a key the story neither owns nor names: its entry only shifts its
    # line, and no complaint stands — the shapes decide, not the lines
    # (WR-flags-story-19, the row def-shift-compared-with-lines)
    shelf = Path(world.write_flag_record(root, "shelf_flag"))
    shelf.write_text(shelf.read_text(encoding="utf-8").replace(
        f"story: {world.STORY}", "story: S-elsewhere"), encoding="utf-8")
    world.commit_story(root, {"src/flagdefs.py":
                              '# a comment\n\nshelf_flag = False\ncheckout_v2 = False\n'},
                       "a second entry")
    world.commit_story(root, {"src/flagdefs.py":
                              '# a comment\n\n# moved\n\nshelf_flag = False\n'
                              'checkout_v2 = False\n'},
                       "the second entry shifted")
    base_shelf = subprocess.run(["git", "rev-parse", "HEAD~1"], cwd=tree,
                                capture_output=True, text=True).stdout.strip()
    gate = _gate_of(root, config, base_back=1)
    gate._base_tree = lambda name: worktrees.detached(root, base_shelf, name)
    lines = gate.static()
    assert not any("the entry of shelf_flag changed" in one for one in lines), lines
    # a changed value is refused as before (def::compare's ground): d3, the
    # owner's entry no longer serving the record's default
    world.commit_story(root, {"src/flagdefs.py": '# a comment\n\ncheckout_v2 = True\n'},
                       "the entry changed")
    gate = _gate_of(root, config, base_back=2)
    lines = gate.static()
    assert any("serves True, not the default" in one for one in lines), lines


def test_clauses_rows(tmp_path):
    """d2, d3, d4 and d5 each by its own line (WR-flags-story-13): a change
    outside every entry in a story that names no flag; the owner's changed
    value; the enable story's entry still serving the default; a failing
    definitions check."""
    import sys

    # d2: a flagless story whose diff touches a definitions file outside
    # every entry
    root, _run = world.make_project(tmp_path / "d2", flags=False)
    world.write_flag_tables(root)
    world.write_flag_record(root)
    world._flush(root)
    world.commit_story(root, {"src/flagdefs.py": "# a remark, outside every entry\n"},
                       "a comment, no entry")
    gate = _gate_of(root, _config(root), base_back=1)
    gate.job_key = "d2"
    from vsdd.state import worktrees

    base_commit = subprocess.run(["git", "rev-parse", "HEAD~1"],
                                 cwd=world.worktree_of(root), capture_output=True,
                                 text=True).stdout.strip()

    def base_tree(name):
        return worktrees.detached(root, base_commit, name)

    gate._base_tree = base_tree
    text = "\n".join(gate.static())
    assert "F-DEFINITION: src/flagdefs.py:1 changes a definitions file outside every entry" \
        in text, text
    # d5: a failing definitions check. The key is read through the approved
    # table, so it is written there (ST.value's order: person, approved)
    import tomllib

    from tests.unit._repo import _dump

    config_path = root / ".factory" / "factory.toml"
    data = tomllib.loads(config_path.read_text(encoding="utf-8"))
    data["flags"]["approved"]["definitions_check"] = (
        f"{sys.executable} -c \"import sys; sys.exit(3)\"")
    config_path.write_text("\n".join(_dump(data)) + "\n", encoding="utf-8")
    world.commit_story(root, {"src/flagdefs.py": "# another remark\n"},
                       "a remark, the check failing")
    gate = _gate_of(root, _config(root), base_back=1)
    lines = gate.static()
    assert any("F-DEFINITION: the definitions check failed (exit 3)" in one
               for one in lines), lines
    # d4: the enable story's entry still serving the default
    root4, _run = world.make_project(tmp_path / "d4")
    world.give_story_flag(root4, world.STORY, world.KEY, change="enable")
    world._flush(root4)
    world.commit_story(root4, {"src/flagdefs.py": "checkout_v2 = False\n# served as before\n"},
                       "a remark beside the entry")
    gate4 = _gate_of(root4, _config(root4), base_back=1)
    lines = gate4.static()
    assert any("still serves the default, and the story turns the flag on" in one
               for one in lines), lines
    # d3 by its own words: the owner's entry serving another value
    root3, _run = world.make_project(tmp_path / "d3")
    world.red_world(root3)
    world.commit_story(root3, {"src/flagdefs.py": "checkout_v2 = True\n"},
                       "the entry changed under the owner")
    gate3 = _gate_of(root3, _config(root3), base_back=1)
    lines = gate3.static()
    assert any("serves True, not the default" in one for one in lines), lines


def test_shifted_entry_on_a_story_that_names_no_flag(tmp_path):
    """WR-flags-story-19: d1 for a story that neither owns nor names the
    flag — a shifted entry is accepted, a changed value is refused — and an
    empty diff keeps no match."""
    root, _run = world.make_project(tmp_path, flags=False)
    world.write_flag_tables(root)
    world.write_flag_record(root)
    world._flush(root)
    world.commit_story(root, {"src/flagdefs.py": "# moved\n\ncheckout_v2 = False\n"},
                       "the entry shifted, the story nameless")
    gate = _gate_of(root, _config(root), base_back=1)
    gate.job_key = "jd1"

    from vsdd.state import worktrees

    base = subprocess.run(["git", "rev-parse", "HEAD~1"], cwd=world.worktree_of(root),
                          capture_output=True, text=True).stdout.strip()

    def base_tree(name):
        return worktrees.detached(root, base, name)

    gate._base_tree = base_tree
    lines = gate.static()
    assert not any("changed, and the story neither" in one for one in lines), lines
    # the value changes under the same nameless story: d1 refuses
    world.commit_story(root, {"src/flagdefs.py": "# moved\n\ncheckout_v2 = True\n"},
                       "the entry changed, the story nameless")
    gate = _gate_of(root, _config(root), base_back=1)
    gate.job_key = "jd1"
    gate._base_tree = base_tree
    lines = gate.static()
    assert any("the entry of checkout_v2 changed, and the story neither "
               "owns it nor names it" in one for one in lines), lines
    # an empty diff keeps no match: a read stands at the head, and reads
    # over an empty added map answer none of it
    world.commit_story(root, {"src/reader.py":
                              'from flagwire import enabled\n\noption = enabled("%s")\n'
                              % world.KEY},
                       "a read, for the empty diff's scan")
    tree = world.worktree_of(root)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=tree, capture_output=True,
                          text=True).stdout.strip()
    empty = SCK.added_lines(tree, head, head)
    assert empty == {}
    found = SCK.reads(tree, _config(root), added=empty)
    assert found.items == [], found.items
    assert not found.problems, found.problems


def test_removal_clauses(tmp_path):
    """d6 to d9 (WR-flags-story-13): a story that removes the flag is
    refused while a read, a test setting, the entry or a token of the flag
    stands, an ``on`` test beside (D11's exception)."""
    root, _run = world.make_project(tmp_path)
    world.red_world(root)
    world.give_story_flag(root, world.STORY, world.KEY, change="remove")
    from tests.unit.flags_story_project import _flush

    _flush(root)
    config = _config(root)
    gate = _gate_of(root, config)
    lines = gate.static()
    text = "\n".join(lines)
    assert "still reads checkout_v2" in text, text  # d6: the stub's read
    assert "still sets checkout_v2" in text, text  # d7: the flagged tests
    assert "is still there" in text, text  # d8: the entry
    assert "still carries the token" in text, text  # d9: the off tests' names


def _gate_of(root, config, *, base_back=0, change="", command=None):
    from vsdd.flags import story_checks as SCK

    tree = world.worktree_of(root)
    import subprocess as sp

    def _head():
        return sp.run(["git", "rev-parse", "HEAD"], cwd=tree, capture_output=True,
                      text=True).stdout.strip()

    head = _head()
    base = head
    for _ in range(base_back):
        base = sp.run(["git", "rev-parse", f"{base}~1"], cwd=tree, capture_output=True,
                      text=True).stdout.strip()
    spec = {
        "story": world.STORY,
        "head": head,
        "base": base,
        "cycle": "c-1",
        "worktree": tree,
        "config": config,
    }

    def run_command(name, text):
        done = sp.run(["/bin/sh", "-c", text], cwd=tree, capture_output=True, text=True)
        return done.returncode

    return SCK.Gate(root, spec, since="", suite=None, command=command or run_command,
                    base_cases=None, base_tree=None)
