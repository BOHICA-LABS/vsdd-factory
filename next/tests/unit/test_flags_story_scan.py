"""The scans (plan section 7, ``scan``): marked lines by hand (D5), the read
and bypass and settings scans over the sample, and 5.1's answers."""

from __future__ import annotations

import subprocess

import pytest

from tests.unit import flags_story_project as world
from vsdd.flags import story_checks as SCK


@pytest.fixture(scope="module")
def proj(tmp_path_factory):
    root, run = world.make_project(tmp_path_factory.mktemp("scan"))
    world.red_world(root)  # the story's first commit: the read and the states
    return root


def _git(tree, *args):
    done = subprocess.run(["git", *args], cwd=tree, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout


def _config(root):
    from vsdd.config import load

    return load(root / ".factory" / "factory.toml")


def test_marked(proj):
    tree = world.worktree_of(proj)
    head = _git(tree, "rev-parse", "HEAD").strip()
    (tree / "src" / "marked.py").write_text(
        f"# {SCK.MARKER} the reason stands\nvalue = 1\n", encoding="utf-8"
    )
    (tree / "tests" / "test_marked.py").write_text(
        f"#{SCK.MARKER} tests are no source\n", encoding="utf-8"
    )
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "marked")
    new_head = _git(tree, "rev-parse", "HEAD").strip()
    marked = SCK.marked_lines(tree, head, new_head, _config(proj))
    assert "src/marked.py:1" in marked  # the line itself, text after the marker
    assert "src/marked.py:2" in marked  # the line before carries it
    assert all(not name.startswith("tests/") for name in marked)
    # the plain marked line without a reason is no marker (D5: text after it)
    (tree / "src" / "bare.py").write_text(f"# {SCK.MARKER}\nx = 1\n", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "bare")
    newest = _git(tree, "rev-parse", "HEAD").strip()
    marked = SCK.marked_lines(tree, new_head, newest, _config(proj))
    assert "src/bare.py:1" not in marked
    _git(tree, "reset", "-q", "--hard", head)


def test_reads_and_bypasses(tmp_path):
    """Reads and bypasses over the story world's added lines: the interface
    read on the story's own commit."""
    import subprocess

    root, _run = world.make_project(tmp_path)
    world.red_world(root)
    tree = world.worktree_of(root)
    config = _config(root)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=tree, capture_output=True,
                          text=True).stdout.strip()
    added = SCK.added_lines(tree, head + "~1", head)  # the story commit's own lines
    found = SCK.reads(tree, config, added=added)
    assert any(item.key == world.KEY for item in found.items), [
        (item.path, item.key) for item in found.items
    ]
    bypassed = SCK.bypasses(tree, config, added=added)
    assert all(item.fallback is None for item in bypassed.items)
    settings = SCK.settings(tree, config, added=added)
    assert any(item.key == world.KEY for item in settings.items)
    del head


def test_added_only(tmp_path):
    """With ``added``, only the matches on the added lines come back."""
    import json

    from vsdd.flags import scanner as SC

    (tmp_path / "a.py").write_text(
        'X = enabled("checkout_v2")\nY = enabled("other_key")\n', encoding="utf-8"
    )
    patterns = (r'enabled\("(?P<key>[a-z0-9_]+)"',)  # texts: scan() wires them to the worker
    found = SC.scan(tmp_path, ["a.py"], patterns, added={"a.py": {1}})
    keys = {match.groups.get("key") for match in found.matches if match.added}
    assert keys == {"checkout_v2"}, json.dumps(found.matches and [m.groups for m in found.matches])
    every = {match.groups.get("key") for match in
             SC.scan(tmp_path, ["a.py"], patterns).matches}
    assert every == {"checkout_v2", "other_key"}


def test_unmeasured_and_odd_names(proj):
    """5.1: an unreadable file is a problem named — no silent pass — and odd
    names — spaces, accents, brackets in test names — are scanned and named
    as they stand (WR-flags-story-13)."""
    import os

    config = _config(proj)
    tree = world.worktree_of(proj)
    # a source file the scanner cannot read: the problem is named. The file
    # is tracked (the scan walks the tracked sources), locked, and the
    # commit is reset after
    head0 = _git(tree, "rev-parse", "HEAD").strip()
    locked = tree / "src" / "locked.py"
    locked.write_text('x = enabled("checkout_v2")\n', encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "a locked file")
    os.chmod(locked, 0o000)
    try:
        found = SCK.reads(tree, config, added={})
        assert any("cannot measure" in one and "locked.py" in one
                   for one in found.problems), found.problems
    finally:
        os.chmod(locked, 0o644)
        _git(tree, "reset", "-q", "--hard", head0)
    # a key outside every map is no problem and no match
    found = SCK.reads(tree, config, added={"gone/nope.py": {3}})
    assert found.problems == [], found.problems
    # the odd names: a file with a space and an accent, a test name with
    # brackets, scanned and carried whole
    head = _git(tree, "rev-parse", "HEAD").strip()
    (tree / "src/sp ace").mkdir(exist_ok=True)
    (tree / "src/sp ace/é.py").write_text('x = enabled("checkout_v2")\n', encoding="utf-8")
    (tree / "tests/test_odd_é[b].py").write_text(
        "def test_weird__flag_off_checkout_v2_[é]():\n    assert True\n",
        encoding="utf-8",
    )
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "odd names")
    new_head = _git(tree, "rev-parse", "HEAD").strip()
    added = SCK.added_lines(tree, head, new_head)
    read = SCK.reads(tree, config, added=added)
    assert any(item.path == "src/sp ace/é.py" and item.key == "checkout_v2"
               for item in read.items), read.items
    assert not read.problems, read.problems
    named = SCK.settings(tree, config, added=added)
    assert any("é" in item.path for item in named.items), named.items
    _git(tree, "reset", "-q", "--hard", head)


def test_required_empty(tmp_path):
    """5.1's first row: with ``override_env`` empty, F-ON's row fails with
    ``cannot measure: flags.override_env is empty`` (WR-flags-story-10)."""
    from tests.unit._repo import set_keys

    root, _run = world.make_project(tmp_path)
    set_keys(root, "flags", override_env="")
    from vsdd.config import load

    config = load(root / ".factory" / "factory.toml")
    tree = world.worktree_of(root)
    spec = {
        "story": world.STORY,
        "head": "0" * 40,
        "base": "0" * 40,
        "cycle": "c-1",
        "worktree": tree,
        "config": config,
    }
    gate = SCK.Gate(root, spec, since="", suite=lambda override: ({}, 0), command=None,
                    base_cases=None, base_tree=None)
    lines = gate.suite()
    assert lines == ["F-ON: cannot measure: flags.override_env is empty"], lines


def test_git_fails(tmp_path):
    """5.1: a diff that cannot be read raises ``GitError``, and the readers
    answer ``FlagsUnmeasured`` naming git's line."""
    import pytest

    from vsdd.flags.story_checks import FlagsUnmeasured, review_items

    root, _run = world.make_project(tmp_path)
    with pytest.raises(FlagsUnmeasured):
        review_items(root, world.STORY, since="deadbeef" * 7, head="cafe" * 10)


def test_marked_differential(tmp_path):
    """5.4-3, WR-flags-story-13: the D5 grammar against a second reader over
    200 synthetic diffs."""
    import random

    from vsdd.flags.story_checks import MARKER

    def second_reader(raw: bytes, sources: set):
        """The grammar again, from the sentences alone: an added line of a
        source file that carries the marker with text after it, or whose
        previous added or context line does; lines counted from the hunk
        header."""
        out = []
        file = ""
        number = 0
        prev = ""
        for raw_line in raw.decode().splitlines():
            if raw_line.startswith("+++ b/"):
                file = raw_line[6:]
                number = 0
                prev = ""
            elif raw_line.startswith("@@"):
                number = int(raw_line.split("+", 1)[1].split(",", 1)[0].split(")", 1)[0]
                             .split(" ", 1)[0])
                prev = ""
            elif raw_line.startswith("+") and not raw_line.startswith("+++"):
                body = raw_line[1:]
                marked = MARKER in body and body.split(MARKER, 1)[1].strip()
                marked = marked or (MARKER in prev and prev.split(MARKER, 1)[1].strip())
                if marked and file in sources:
                    out.append(f"{file}:{number}")
                prev = body
                number += 1
            elif raw_line.startswith(" "):
                prev = raw_line[1:]
                number += 1
        return out

    rng = random.Random(20261202)
    for seed in range(200):
        lines = ["--- a/src/generated.py", "+++ b/src/generated.py",
                 "@@ -1,2 +1,3 @@"]
        sources = {"src/generated.py"}
        for index in range(rng.randint(1, 8)):
            text = rng.choice([
                f"x = {index}", f"# {MARKER} a reason", f"# {MARKER}", "# plain",
                f'y = enabled("k")  # {MARKER} here',
            ])
            sign = rng.choice(["+", " ", "-"])
            lines.append(sign + text)
        if seed % 2:
            lines.insert(0, "+++ b/tests/gen.py")
            lines.insert(0, "--- a/tests/gen.py")
        raw = ("\n".join(lines) + "\n").encode()
        got = _marked_from_diff_raw(raw, tmp_path, sources)
        want = second_reader(raw, sources)
        assert got == want, (seed, raw, got, want)


def _marked_from_diff_raw(raw, tmp_path, sources):
    """``_marked_from_diff`` with the source class pinned to ``sources``."""
    real = SCK._is_source

    def pinned(tree, path, config):
        return path in sources

    SCK._is_source = pinned
    try:
        return SCK._marked_from_diff(raw, tmp_path, {"paths": {"source": ["src/**"]}})
    finally:
        SCK._is_source = real
