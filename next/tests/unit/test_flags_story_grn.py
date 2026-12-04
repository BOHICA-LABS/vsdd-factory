"""The green gate's flags half (plan section 7, ``grn``): the gate result's
paths (3.3), the cached record's settings rule (D10) and the clauses."""

from __future__ import annotations

import subprocess
from pathlib import Path

from tests.unit import flags_story_project as world


def _config(root):
    from vsdd.config import load

    return load(root / ".factory" / "factory.toml")


def _git(tree, *args):
    done = subprocess.run(["git", *args], cwd=tree, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def test_owner_passes(tmp_path):
    """O2: a green gate behind a flag, the owning story: the result passes
    and carries the flags evidence with its key and settings, and the
    stored record's evidence cut carries none of the result's
    ``review_items`` (WR-flags-story-13: the pass is asserted, not
    accepted either way)."""
    root, run = world.make_project(tmp_path)
    world.red_world(root)
    env = world.env_with(root, "vsdd-factory:implementer")
    # the red gate first: the on test red, the rest passing
    code, result, err = world.run_gate(root, "gate", "red", "--story", world.STORY,
                                       "--run", run, env=env)
    assert result.get("passed") is True, (result, err)
    # the story's behaviour is written; the on test passes now (its own
    # context sets the flag, so the plain run passes with the source wired)
    world.commit_story(root, {"src/checkout.py": world.WIRED_SOURCE}, "the behaviour")
    code, result, err = world.run_gate(root, "gate", "green", "--story", world.STORY,
                                       "--run", run, env=env)
    assert result.get("passed") is True, (result, err)
    metrics = (result.get("metrics") or {}).get("flags") or {}
    assert metrics.get("key") == world.KEY, result
    assert metrics.get("settings")
    # the result's review items (WR-flags-story-13: the pass is asserted,
    # not accepted either way)
    items = metrics.get("review_items")
    assert isinstance(items, list) and f"flag-off:{world.KEY}" in items, metrics
    from vsdd.state.gate_evidence import evidence

    record = evidence(root, "green", world.STORY)
    assert record, "no green record was written"
    cut = (record.get("metrics") or {}).get("flags") or {}
    assert cut.get("key") == world.KEY
    assert "review_items" not in cut, cut  # 3.3: the record carries none


def test_clauses(tmp_path):
    """The every-story clauses at green (WR-flags-story-13): g1, g2, g3, i1,
    f2 and k1, with the reads observation of WR-flags-story-10 beside them."""
    root, _run = world.make_project(
        tmp_path,
        read_patterns=[r'enabled\("(?P<key>[a-z0-9_]+)"(?:,\s*(?P<default>[^)]+))?',
                       r'has_flag\((?P<key>[a-z0-9_]*)\)'],
    )
    # a dropped record for g2
    path = Path(world.write_flag_record(root, "cleanup_key"))
    path.write_text(path.read_text(encoding="utf-8").replace(
        "status: active", "status: dropped"), encoding="utf-8")
    world._flush(root)
    tree = world.worktree_of(root)
    from vsdd.flags.story_checks import MARKER

    more = "\n".join([
        'from flagwire import OVERRIDES, enabled',
        '',
        'option = enabled("ghost_key")',
        'teardown = enabled("cleanup_key")',
        'direct = OVERRIDES[checkout_v2]',
        'verbose = enabled("checkout_v2", True)',
        'trigger = TALLY_SOURCE_KEY',
        'plain = has_flag()',
        f'explained = OVERRIDES[checkout_v2]  # {MARKER} measured elsewhere',
        "",
    ])
    world.commit_story(root, {"src/more.py": more}, "the clause lines")
    spec = {
        "story": world.STORY,
        "head": _git(tree, "rev-parse", "HEAD"),
        "base": _git(tree, "rev-parse", "HEAD~1"),
        "cycle": "c-1",
        "worktree": tree,
        "config": _config(root),
    }
    gate = _gate_of(root, spec)
    lines = gate.static()
    text = "\n".join(lines)
    assert "F-REGISTERED: src/more.py:3 reads ghost_key, which has no record" in text, text
    assert "F-REGISTERED: src/more.py:4 reads cleanup_key, whose record is dropped" in text, text
    assert "F-REGISTERED: src/more.py:8 reads no key (an unkeyed read)" in text, text
    assert "F-INTERFACE: src/more.py:5 reaches around the interface" in text, text
    # the marker excuses the marked bypass beside it (WR-flags-story-4)
    assert "F-INTERFACE: src/more.py:9 reaches around the interface" not in text, text
    assert "F-DEFAULT: src/more.py:6 serves True as the fallback of checkout_v2" in text, text
    assert "F-KEY: src/more.py:7 names a key variable" in text, text
    # the reads observation (WR-flags-story-10): the added reads are counted
    assert gate._reads_metrics["added"] == 4, gate._reads_metrics
    assert gate._reads_metrics["unkeyed"] == 1
    # the owner's own reads and entries are there, so u1 and u2 stand down
    assert not any("F-USED:" in one for one in lines), lines


def test_used_clauses(tmp_path):
    """u1 and u2 (WR-flags-story-11): an owner whose added lines read another
    key, and whose flag has no entry at the head, is refused by both."""
    root, _run = world.make_project(tmp_path)
    tree = world.worktree_of(root)
    world.commit_story(root, {"src/other.py": 'option = enabled("other_key")\n'},
                       "a read of another key")
    spec = {
        "story": world.STORY,
        "head": _git(tree, "rev-parse", "HEAD"),
        "base": _git(tree, "rev-parse", "HEAD~1"),
        "cycle": "c-1",
        "worktree": tree,
        "config": _config(root),
    }
    gate = _gate_of(root, spec)
    lines = gate.static()
    text = "\n".join(lines)
    assert "F-USED: no added line reads checkout_v2" in text, text
    # u2: no definition entry at the head — the definitions file is gone
    world.commit_story(root, {"src/flagdefs.py": ""}, "the entry removed")
    spec["head"] = _git(tree, "rev-parse", "HEAD")
    gate2 = _gate_of(root, spec)
    text2 = "\n".join(gate2.static())
    assert "F-USED: no definition entry at the head has checkout_v2" in text2, text2


def test_clauses_flagless(tmp_path):
    """WR-flags-story-1: a story that names no flag keeps its gate while the
    flags are on — the every-story clauses run, F-STATES, F-ON and F-USED
    stand down, and no metrics.flags is stamped."""
    root, _run = world.make_project(tmp_path, flags=False)
    world.write_flag_tables(root)
    world.write_flag_record(root)
    world._flush(root)
    tree = world.worktree_of(root)
    story_file = root / ".factory" / "stories" / "E-9" / f"{world.STORY}.md"
    assert story_file.is_file() and "flag:" not in story_file.read_text(encoding="utf-8")
    world.commit_story(root, {"src/again.py": 'x = enabled("ghost_key")\n'},
                       "a read of an unregistered key")
    spec = {
        "story": world.STORY,
        "head": _git(tree, "rev-parse", "HEAD"),
        "base": _git(tree, "rev-parse", "HEAD~1"),
        "cycle": "c-1",
        "worktree": tree,
        "config": _config(root),
    }
    from vsdd.flags import story_checks as SCK

    gate = SCK.Gate.open(root, spec, since="", suite=None, command=None, base_cases=None,
                         base_tree=None)
    assert gate is not None, "a flagless story keeps its gate while the flags are on"
    lines = gate.static()
    assert any("F-REGISTERED: src/again.py:1 reads ghost_key" in one for one in lines), lines
    assert not any(one.startswith("F-STATES:") for one in lines), lines
    assert not any(one.startswith("F-USED:") for one in lines), lines
    assert gate.red({}, set(), [], [], []) is None
    assert gate.failures == []
    assert gate.suite() == []
    record = {"gate": "green", "subject": world.STORY, "sha": "0" * 40, "passed": True}
    metrics = {}
    gate.stamp(record, metrics)
    # WR-flags-story-C1-1: the empty scope stamps the every-story keys, and,
    # this gate not being green (gate._green unset), no review items
    flags_metrics = metrics.get("flags") or {}
    assert flags_metrics.get("key") == "", flags_metrics
    assert "review_items" not in flags_metrics, flags_metrics


def _gate_of(root, spec):
    from vsdd.flags import story_checks as SCK

    return SCK.Gate(root, spec, since="", suite=None, command=None, base_cases=None,
                    base_tree=None)


def test_state_fails(tmp_path):
    """A failing ``off`` test fails the green gate (F-STATES at green)."""
    root, run = world.make_project(tmp_path)
    world.red_world(root)
    env = world.env_with(root, "vsdd-factory:implementer")
    code, result, err = world.run_gate(root, "gate", "red", "--story", world.STORY,
                                       "--run", run, env=env)
    assert result.get("passed") is True, (result, err)
    world.commit_story(
        root,
        {"src/checkout.py": world.WIRED_SOURCE,
         "tests/test_more_flags.py": f"def test_extra__flag_off_{world.KEY}():\n"
                                     "    assert False\n"},
        "an off test that fails",
    )
    code, result, err = world.run_gate(root, "gate", "green", "--story", world.STORY,
                                       "--run", run, env=env)
    assert result.get("passed") is False, (result, err)
    failures = "\n".join(result.get("failures") or [])
    assert "flag_off" in failures, failures


def test_unreadable(tmp_path, monkeypatch):
    """5.1, WR-flags-story-9 and WR-flags-story-C1-3: a reading that cannot
    be said is no silent serve and no caller-side failure — the cached
    record is measured again, and the job's own flags gate fails the
    measurement out loud (3.3's FlagsUnmeasured row: exit 1, ok true,
    passed false). A catalogue that cannot be read, a path whose class
    cannot be read and a record that does not parse are loud failures."""
    import pytest

    from vsdd.flags.story_checks import (
        FlagsUnmeasured,
        review_items,
        scope as scope_of,
        turned_on,
    )
    from vsdd.gates.gatelib import _flag_cached
    from vsdd.state.store import StoreCorrupt

    root, _run = world.make_project(tmp_path)
    spec = {
        "story": "S-nonexistent",
        "head": "0" * 40,
        "base": "0" * 40,
        "cycle": "c-1",
        "worktree": world.worktree_of(root),
        "config": _config(root),
    }
    cached = {"passed": True, "metrics": {"flags": {"settings": "fff"}}}
    # the story file cannot be read: the cache is measured again
    assert _flag_cached(root, spec, "red", cached, "") is None
    # an unreadable catalogue: turned_on fails out loud
    from vsdd.state import catalogue

    def broken_index(project):
        raise OSError("the catalogue is gone")

    monkeypatch.setattr(catalogue, "index", broken_index)
    with pytest.raises(FlagsUnmeasured):
        turned_on(root, world.KEY)
    monkeypatch.undo()
    # a path whose class cannot be read: the range's classes say so
    from vsdd import project as project_mod

    def broken_class(path, root=None, config=None):
        raise OSError("the class cannot be read")

    monkeypatch.setattr(project_mod, "path_class", broken_class)
    tree_here = world.worktree_of(root)
    since_head = subprocess.run(["git", "rev-parse", "HEAD~1"], cwd=tree_here,
                                capture_output=True, text=True).stdout.strip()
    head_here = subprocess.run(["git", "rev-parse", "HEAD"], cwd=tree_here,
                               capture_output=True, text=True).stdout.strip()
    with pytest.raises(FlagsUnmeasured):
        review_items(root, world.STORY, since=since_head, head=head_here)
    monkeypatch.undo()
    # a flag record that does not parse: the green gate answers ok false
    # through the job layer, not a crash of the command
    kind_dir = root / ".factory" / "stories" / "flags"
    (kind_dir / "brokend.md").write_text("---\nthis is not: [closed\n", encoding="utf-8")
    with pytest.raises(StoreCorrupt):
        scope_of(root, world.STORY, _config(root))
    # the record stands uncommitted: the flush would refuse it, and the
    # gate reads it from the disk it lies on
    env = world.env_with(root, "vsdd-factory:implementer")
    code, result, err = world.run_gate(root, "gate", "green", "--story", world.STORY,
                                       "--run", _run, env=env)
    assert result.get("ok") is False, (result, err)
    # WR-flags-story-9 (2): for a story that names no flag, the static
    # clauses are the first reader of the records — a broken record still
    # fails the green gate out loud (ok false), it does not decline into a
    # reading
    plain_root, plain_run = world.make_project(tmp_path / "plain", flags=False)
    world.write_flag_tables(plain_root)
    world.write_flag_record(plain_root)
    world._flush(plain_root)
    kind_dir_plain = plain_root / ".factory" / "stories" / "flags"
    (kind_dir_plain / "broked.md").write_text("---\nthis is not: [closed\n", encoding="utf-8")
    env_plain = world.env_with(plain_root, "vsdd-factory:implementer")
    code, result, err = world.run_gate(plain_root, "gate", "green", "--story", world.STORY,
                                       "--run", plain_run, env=env_plain)
    assert result.get("ok") is False, (result, err)


def test_flagless_items(tmp_path):
    """WR-flags-story-C1-1: a story that names no flag still carries the
    every-story keys on its green result — ``not_a_flag`` from the marked
    lines, ``reads``, and this ``--since``'s ``review_items`` — through the
    gate command itself. The stored record carries no ``review_items``
    (WR-flags-story-C2-2); a second ``vsdd gate green --since`` at the same
    head is served, and its result carries this range's items (3.3)."""
    root, run = world.make_project(tmp_path, flags=False)
    world.write_flag_tables(root)
    world.write_flag_record(root)
    world._flush(root)
    # the build report and the bytecode stay out of the git status, so a
    # second gate call at one head finds a clean worktree
    world.commit_story(root, {".gitignore": "build/\n__pycache__/\n"}, "the ignores")
    story_file = root / ".factory" / "stories" / "E-9" / f"{world.STORY}.md"
    assert "flag:" not in story_file.read_text(encoding="utf-8")
    from vsdd.flags.story_checks import MARKER

    plain = (
        "import sys\n"
        "from pathlib import Path\n"
        "sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))\n"
        "\n"
        "import marked_one\n"
        "import noted\n"
        "\n"
        "\n"
        "def test_plain_progress():\n"
        "    assert marked_one.x == 1\n"
        "    assert noted.width == 1\n"
    )
    first_head = world.commit_story(
        root,
        {"src/marked_one.py": f"x = 1  # {MARKER} measured elsewhere\n",
         "src/noted.py": "width = 0\n",
         "tests/test_plain_progress.py": plain},
        "a marked line and a plain test, no flag",
    )
    env = world.env_with(root, "vsdd-factory:implementer")
    code, result, err = world.run_gate(root, "gate", "red", "--story", world.STORY,
                                       "--run", run, env=env)
    assert result.get("ok") is True, (result, err)
    # WR-flags-story-C1-1: the second commit writes the behaviour in source
    # files away from the marked one, the frozen test file standing — so
    # this range's review items and the whole range's differ
    head = world.commit_story(
        root,
        {"src/noted.py": "width = 1\n", "src/other.py": "z = 3\n"},
        "the behaviour written away from the marked line",
    )
    code, result, err = world.run_gate(root, "gate", "green", "--story", world.STORY,
                                       "--run", run, env=env)
    assert result.get("ok") is True and result.get("passed") is True, (result, err)
    flags = (result.get("metrics") or {}).get("flags") or {}
    assert flags.get("key") == "", flags
    assert "src/marked_one.py:1" in flags.get("not_a_flag", []), flags
    assert "reads" in flags and "review_items" in flags, flags
    # the stored record's cut carries no review_items (WR-flags-story-C2-2)
    from vsdd.state.gate_evidence import evidence

    stored = evidence(root, "green", world.STORY)
    cut = (stored.get("metrics") or {}).get("flags") or {}
    assert "review_items" not in cut, cut
    # a second green at the same head, this ``--since`` asked, is served:
    # its result carries this range's review items
    code, served, err = world.run_gate(root, "gate", "green", "--story", world.STORY,
                                       "--run", run, "--since", first_head, env=env)
    assert served.get("ok") is True and served.get("passed") is True, (served, err)
    served_flags = (served.get("metrics") or {}).get("flags") or {}
    from vsdd.flags.story_checks import review_items as items_of

    assert served_flags.get("review_items") == items_of(root, world.STORY,
                                                        since=first_head, head=head), served_flags
    assert "src/marked_one.py:1" in served_flags.get("not_a_flag", []), served_flags
    # the served items are this range's, not the whole range's: the marker
    # stands outside this --since's range (WR-flags-story-C1-1)
    assert flags.get("review_items"), flags
    assert served_flags.get("review_items") != flags.get("review_items"), \
        (served_flags, flags)


def test_off_unchanged(tmp_path):
    """O3: with the flags tables written but the state off, the gates run as
    at the base — no ``metrics.flags``, no flags failures."""
    root, _run = world.make_project(tmp_path, flags=False)
    env = world.env_with(root, "vsdd-factory:implementer")
    world.red_world(root)
    root, run = world.make_project(tmp_path, flags=False) if False else (root, _run)
    code, result, err = world.run_gate(root, "gate", "red", "--story", world.STORY,
                                       "--run", run, env=env)
    assert result.get("evidence"), (result, err)  # the gate measured as at the base
    assert "flags" not in (result.get("metrics") or {}), result.get("metrics")


def test_required_keys(tmp_path):
    """5.1's required-key row (WR-flags-story-10): a key F-CHOICE requires,
    standing empty, is named by the row that reads its measurements through
    it, and no such line stands while every required key is configured."""
    from tests.unit._repo import set_keys

    root, _run = world.make_project(tmp_path)
    tree = world.worktree_of(root)

    def gate_with(**keys):
        set_keys(root, "flags", **keys)
        spec = {
            "story": world.STORY,
            "head": _git(tree, "rev-parse", "HEAD"),
            "base": _git(tree, "rev-parse", "HEAD"),
            "cycle": "c-1",
            "worktree": tree,
            "config": _config(root),
        }
        return _gate_of(root, spec)

    gate = gate_with(
        read_patterns=[], bypass_patterns=[], interface=[], test_patterns=[],
        definitions=[],
    )
    text = "\n".join(gate.static())
    assert "F-REGISTERED: cannot measure: flags.read_patterns is empty" in text, text
    assert "F-INTERFACE: cannot measure: flags.bypass_patterns is empty" in text, text
    assert "F-INTERFACE: cannot measure: flags.interface is empty" in text, text
    assert "F-STATES: cannot measure: flags.test_patterns is empty" in text, text
    assert "F-DEFINITION: cannot measure: flags.definitions is empty" in text, text
    # every required key configured: no row says cannot measure
    gate = gate_with(
        read_patterns=[r'enabled\("(?P<key>[a-z0-9_]+)"'],
        bypass_patterns=[r"OVERRIDES\[(?P<key>[a-z0-9_]+)\]"],
        interface=["src/flagwire.py"],
        test_patterns=[r"flag_(?:on|off|default)_(?P<key>[a-z0-9_]+)"],
        definitions=["src/flagdefs.py"],
    )
    lines = gate.static()
    assert not any("cannot measure: flags." in one for one in lines), lines


def test_cached_stale(tmp_path):
    """D10 (WR-flags-story-C2-1, through the gate command): a cached record
    is served only with today's ``settings`` — with the flags off the
    cached result is served as built, and a change of the flags
    configuration between two calls at one head has the second call measure
    again (the report is rewritten)."""
    import os

    # not on: served as built
    root_off, run_off = world.make_project(tmp_path / "off", flags=False)
    world.commit_story(root_off, {".gitignore": "build/\n__pycache__/\n"}, "the ignores")
    world.commit_story(root_off, {"src/stub_work.py": "width = 1\n",
                                  "tests/test_stub_work.py":
                                      "def test_stub_work_red():\n    assert False\n"},
                       "a red test, no flag")
    env_off = world.env_with(root_off, "vsdd-factory:implementer")
    _code, first, err = world.run_gate(root_off, "gate", "red", "--story", world.STORY,
                                       "--run", run_off, env=env_off)
    assert first.get("passed") is True, (first, err)
    report_off = world.worktree_of(root_off) / "build" / "junit.xml"
    written = os.stat(report_off).st_mtime_ns
    _code, second, err = world.run_gate(root_off, "gate", "red", "--story", world.STORY,
                                        "--run", run_off, env=env_off)
    assert second.get("passed") is True, (second, err)
    assert "flags" not in (second.get("metrics") or {}), second.get("metrics")
    assert os.stat(report_off).st_mtime_ns == written, "the served call measured again"

    # on: the record measured before a change of the configuration is stale
    root, run = world.make_project(tmp_path / "on")
    world.commit_story(root, {".gitignore": "build/\n__pycache__/\n"}, "the ignores")
    world.red_world(root)
    env = world.env_with(root, "vsdd-factory:implementer")
    _code, first, err = world.run_gate(root, "gate", "red", "--story", world.STORY,
                                       "--run", run, env=env)
    assert first.get("passed") is True, (first, err)
    report = world.worktree_of(root) / "build" / "junit.xml"
    written = os.stat(report).st_mtime_ns
    from tests.unit._repo import set_keys

    # a legal change of the [flags] values: the stamp the record carries ages
    set_keys(root, "flags", key_env=["TALLY_SOURCE_KEY", "TALLY_SOURCE_KEY_OTHER"])
    _code, second, err = world.run_gate(root, "gate", "red", "--story", world.STORY,
                                        "--run", run, env=env)
    assert second.get("passed") is True, (second, err)
    assert os.stat(report).st_mtime_ns != written, "the stale record was served"
    assert second.get("metrics", {}).get("flags", {}).get("key") == world.KEY, second


def test_cached_served(tmp_path):
    """D10 (WR-flags-story-C2-1, 3.3, WR-flags-story-C1-1): with the flags
    on, a second call at one head is served — no job runs, the report is
    untouched — for a story behind a flag and for a story that names no
    flag, and the served result carries the record's ``metrics.flags``. At
    green the served ``review_items`` are this ``--since``'s."""
    import os

    # the story behind the flag: red twice at one head, then green twice
    root, run = world.make_project(tmp_path / "owned")
    world.commit_story(root, {".gitignore": "build/\n__pycache__/\n"}, "the ignores")
    world.red_world(root)
    env = world.env_with(root, "vsdd-factory:implementer")
    report = world.worktree_of(root) / "build" / "junit.xml"
    _code, first, err = world.run_gate(root, "gate", "red", "--story", world.STORY,
                                       "--run", run, env=env)
    assert first.get("passed") is True, (first, err)
    served_stamp = os.stat(report).st_mtime_ns
    _code, again, err = world.run_gate(root, "gate", "red", "--story", world.STORY,
                                       "--run", run, env=env)
    assert again.get("passed") is True, (again, err)
    assert os.stat(report).st_mtime_ns == served_stamp, "the second red measured again"
    assert ((again.get("metrics") or {}).get("flags") or {}).get("settings"), again

    # the behaviour written, the green gate measures, then serves twice
    world.commit_story(root, {"src/checkout.py": world.WIRED_SOURCE}, "the behaviour")
    _code, green, err = world.run_gate(root, "gate", "green", "--story", world.STORY,
                                       "--run", run, env=env)
    assert green.get("passed") is True, (green, err)
    green_flags = (green.get("metrics") or {}).get("flags") or {}
    assert green_flags.get("review_items"), green_flags
    written = os.stat(report).st_mtime_ns
    _code, whole, err = world.run_gate(root, "gate", "green", "--story", world.STORY,
                                       "--run", run, env=env)
    assert whole.get("passed") is True, (whole, err)
    assert os.stat(report).st_mtime_ns == written, "the second green measured again"
    assert (whole.get("metrics") or {}).get("flags") == green_flags, (whole, green_flags)
    # this --since's items, served
    head_since = _git(world.worktree_of(root), "rev-parse", "HEAD~1")
    _code, ranged, err = world.run_gate(root, "gate", "green", "--story", world.STORY,
                                        "--run", run, "--since", head_since, env=env)
    assert ranged.get("passed") is True, (ranged, err)
    from vsdd.flags.story_checks import review_items as items_of

    assert ((ranged.get("metrics") or {}).get("flags") or {}).get("review_items") == \
        items_of(root, world.STORY, since=head_since,
                 head=_git(world.worktree_of(root), "rev-parse", "HEAD")), ranged
    # WR-flags-story-C1-1: the world ends with a commit that touches no
    # source and no tests, so the ranged serve's items are this range's
    # alone — and differ from the whole range's the measured green carries
    world.commit_story(root, {"NOTES.md": "the story's note\n"}, "a note, no source")
    _code, noted, err = world.run_gate(root, "gate", "green", "--story", world.STORY,
                                       "--run", run, env=env)
    assert noted.get("passed") is True, (noted, err)
    note_head = _git(world.worktree_of(root), "rev-parse", "HEAD")
    note_since = _git(world.worktree_of(root), "rev-parse", "HEAD~1")
    _code, ranged_once, err = world.run_gate(root, "gate", "green", "--story", world.STORY,
                                             "--run", run, "--since", note_since, env=env)
    assert ranged_once.get("passed") is True, (ranged_once, err)
    ranged_items = ((ranged_once.get("metrics") or {}).get("flags") or {}).get("review_items")
    assert ranged_items == items_of(root, world.STORY, since=note_since, head=note_head), \
        (ranged_once, ranged_items)
    whole_items = ((noted.get("metrics") or {}).get("flags") or {}).get("review_items")
    assert ranged_items != whole_items, (ranged_items, whole_items)

    # a story that names no flag: the same two red calls at one head
    root_plain, run_plain = world.make_project(tmp_path / "plain", flags=False)
    world.write_flag_tables(root_plain)
    world.write_flag_record(root_plain)
    world._flush(root_plain)
    world.commit_story(root_plain, {".gitignore": "build/\n__pycache__/\n"}, "the ignores")
    plain = (
        "import sys\n"
        "from pathlib import Path\n"
        "sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))\n"
        "\n"
        "import noted\n"
        "\n"
        "\n"
        "def test_plain_progress():\n"
        "    assert noted.width == 1\n"
    )
    world.commit_story(root_plain, {"src/noted.py": "width = 0\n",
                                    "tests/test_plain_progress.py": plain}, "a red test")
    env_plain = world.env_with(root_plain, "vsdd-factory:implementer")
    report_plain = world.worktree_of(root_plain) / "build" / "junit.xml"
    _code, red_first, err = world.run_gate(root_plain, "gate", "red", "--story",
                                           world.STORY, "--run", run_plain, env=env_plain)
    assert red_first.get("passed") is True, (red_first, err)
    stamp_plain = os.stat(report_plain).st_mtime_ns
    _code, red_again, err = world.run_gate(root_plain, "gate", "red", "--story",
                                           world.STORY, "--run", run_plain, env=env_plain)
    assert red_again.get("passed") is True, (red_again, err)
    assert os.stat(report_plain).st_mtime_ns == stamp_plain, "the second red ran the suite"
    plain_flags = ((red_again.get("metrics") or {}).get("flags") or {})
    assert plain_flags.get("key") == "", plain_flags
    # the behaviour written, the green gate measures, then serves twice at
    # one head (WR-flags-story-C2-1's flagless half): the second green runs
    # no job — the report is untouched — and carries metrics.flags with the
    # empty key and the review items
    world.commit_story(root_plain, {"src/noted.py": "width = 1\n",
                                    "src/other.py": "z = 3\n"},
                       "the behaviour, no flag")
    _code, plain_green, err = world.run_gate(root_plain, "gate", "green", "--story",
                                             world.STORY, "--run", run_plain,
                                             env=env_plain)
    assert plain_green.get("passed") is True, (plain_green, err)
    plain_green_flags = (plain_green.get("metrics") or {}).get("flags") or {}
    assert plain_green_flags.get("key") == "", plain_green_flags
    assert "review_items" in plain_green_flags, plain_green_flags
    stamp_green = os.stat(report_plain).st_mtime_ns
    _code, green_again, err = world.run_gate(root_plain, "gate", "green", "--story",
                                             world.STORY, "--run", run_plain,
                                             env=env_plain)
    assert green_again.get("passed") is True, (green_again, err)
    assert os.stat(report_plain).st_mtime_ns == stamp_green, "the second green ran the suite"
    green_served_flags = (green_again.get("metrics") or {}).get("flags") or {}
    assert green_served_flags.get("key") == "", green_served_flags
    assert "review_items" in green_served_flags, green_served_flags
