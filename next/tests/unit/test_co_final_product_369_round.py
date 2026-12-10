"""Round co-final-product-369 (ORCH-1868): the patch id is of the bytes git
would apply.

The home ``state/gate_evidence.py::patch_id`` reads the diff in fixed words
(:func:`gates.diffpatch.read_patch` — no configuration and no attribute
moves it) and hashes it with its whitespace kept by the product's own hash
(:func:`state.gate_evidence.patch_id_of`, a SHA-256 of the bytes a clean
rebase keeps); ``delivery/pr.py::subprocess_patch_id`` asks the home for the
hash of one diff text and keeps no rule of its own (it stands for its landed
tests, with no product caller since ORCH-2162: the rebase check's second
seat is ``delivery/pr.py::_home_id_of``, the home's ``patch_id`` of each
commit against its parent). Measured on the base 5e7c3563,
2026-12-08, git 2.43.0: under the old rule (``git diff | git patch-id
--stable``) a second commit that moves one line's indentation, or changes
only a file a textconv view hides, kept the id and ``vsdd story deliver``
merged the later, unreviewed commit (the finding's seven worlds); under
this rule the whitespace and textconv worlds move the id — red first
through the real delivery, world ``whitespace_plain`` of the seventeenth
sweep — and a message-only amend and a clean rebase onto a moved target
keep it. The hash is not ``git patch-id``: ``--verbatim`` is missing at the
product's floor of git (2.34; ubuntu:22.04's 2.34.1, measured through the
refusing stand-in below), where the child answered an empty id for every
diff.
"""

import json
import os
import shlex
import shutil
import subprocess
import time
from pathlib import Path

import pytest

from tests.unit import delivery_fixtures as fx
from tests.unit import story_ready
from tests.tool_path import SYSTEM, interpreter_env, with_uv
from vsdd.delivery.pr import subprocess_patch_id
from vsdd.state.gate_evidence import patch_id, patch_id_of
from vsdd.state.store import StoreRefused

STORY = fx.STORY
_LAUNCH = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py" / "launch.sh"


def _git(tree, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=tree, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def _commit(tree, message: str) -> str:
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", message)
    return _git(tree, "rev-parse", "HEAD")


def _repo(tmp_path: Path, files: dict) -> Path:
    """A scratch repository of one's own, its identity inline."""
    tree = tmp_path / "repo"
    tree.mkdir(parents=True)
    _git(tree, "init", "-q", ".")
    for name, text in files.items():
        path = tree / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "base")
    return tree


_PAY = (
    "def pay(items):\n"
    "    total = 0\n"
    "    for it in items:\n"
    "        total += it\n"
    "    return total\n"
    "\n"
    "\n"
    "def gap(flag):\n"
    "    if flag:\n"
    "        return None\n"
    "    return 1\n"
    "\n"
    "\n"
    "def gap2(flag):\n"
    "    if flag:\n"
    "        return None\n"
    "    return 2\n"
    "\n"
    "\n"
    "def gap3(flag):\n"
    "    if flag:\n"
    "        return None\n"
    "    return 3\n"
)
_TAIL = 'def tail(xs):\n    if xs:\n        return "no thing"\n    return []\n'


def _story_world(tmp_path: Path, *, notes: str = "") -> tuple:
    """The scratch story repository: ``f.py``, ``tail.py`` and its base;
    answers the tree, the base commit and the evidenced change's commit."""
    files = {"f.py": _PAY}
    if notes:
        files["notes.txt"] = notes
    tree = _repo(tmp_path, files)
    base = _git(tree, "rev-parse", "HEAD")
    _git(tree, "config", "user.name", "t")
    _git(tree, "config", "user.email", "t@t")
    changed = (_PAY.replace("        total += it\n", "        total += it  # sum\n")).encode()
    (tree / "f.py").write_bytes(changed)
    (tree / "tail.py").write_text(_TAIL, encoding="utf-8")  # the story adds the file
    head = _commit(tree, "the story's change")
    return tree, base, head


def _bytes_id(tree, base: str, head: str) -> str:
    """The bytes hasher's id of the fixed-words diff between two commits —
    the seat :func:`patch_id_of` serves: the tests below hold the hasher's
    kept bytes and the one rule on both seats, the tree's and the bytes'
    (co-final-product-369-C2-1)."""
    from vsdd.gates.diffpatch import read_patch
    from vsdd.state.gate_evidence import (
        _PATCH_ID_BASE_ARGV,
        _PATCH_ID_TEXT_ARGV,
    )

    return patch_id_of(read_patch(tree, _PATCH_ID_BASE_ARGV + (base, head),
                                  _PATCH_ID_TEXT_ARGV + (base, head)))


def _with_an_id(tree, base: str, head: str) -> str:
    """``patch_id`` where git can make the id — and which gits those are:
    every git the product runs on, once the id is the product's own hash
    (co-final-product-369-C1-1); under the former ``git patch-id
    --verbatim`` child it was git 2.39.0 and newer only. The home still
    answers an empty id by design where there is no diff at all."""
    mark = patch_id(tree, base, head)
    assert mark, "the id of a real diff is not empty"
    return mark


def test_patch_id_holds_the_whitespace_of_the_diff(tmp_path):
    """No change of whitespace alone is folded away: a second commit that
    only moves indentation, takes a blank out of a string or adds a trailing
    blank line changes the id (ORCH-1868 — the old rule's ``patch-id
    --stable`` ignored every one of them; here the story's own diff adds
    ``tail.py``, so the whitespace sits in the + lines the id hashes)."""
    tree, base, head1 = _story_world(tmp_path)
    id1 = patch_id(tree, base, head1)
    assert id1, "a visible change has an id"
    for message, second in (
        ("indent", _TAIL.replace('    return "no thing"\n',
                                 '        return "no thing"\n')),
        ("string space", _TAIL.replace('"no thing"', '"nothing"')),
        ("trailing blank", _TAIL + "\n"),
    ):
        (tree / "tail.py").write_text(second, encoding="utf-8")
        head2 = _commit(tree, f"whitespace only: {message}")
        assert patch_id(tree, base, head2) != id1, message
        assert _bytes_id(tree, base, head2) != _bytes_id(tree, base, head1), \
            f"the bytes hasher keeps the whitespace: {message}"
        _git(tree, "reset", "-q", "--hard", head1)


def test_patch_id_survives_a_message_amend_and_a_moved_target(tmp_path):
    """The other direction holds too: a message-only amend and a clean
    rebase onto a target that grew lines above the change keep the id — a
    verdict is not lost by a rebase that changed no byte the reviewer saw."""
    tree, base, head1 = _story_world(tmp_path)
    id1 = patch_id(tree, base, head1)
    _git(tree, "commit", "-q", "--amend", "-m", "the story's change, renamed")
    amended = _git(tree, "rev-parse", "HEAD")
    assert patch_id(tree, base, amended) == id1, "a message-only amend keeps the id"
    # the moved target: the target grows three lines above the function and
    # the same change is committed on top of the grown target — the story's
    # own diff (target to head) keeps the id: the hunk's context bytes are
    # the same, only the hunk numbers and the blob ids move
    _git(tree, "checkout", "-q", "-b", "moved", base)
    grown = _PAY.replace("def pay(items):", "# a\n# b\n# c\ndef pay(items):")
    (tree / "f.py").write_text(grown, encoding="utf-8")
    new_base = _commit(tree, "the target grows")
    (tree / "f.py").write_text(
        grown.replace("        total += it\n", "        total += it  # sum\n"),
        encoding="utf-8")
    (tree / "tail.py").write_text(_TAIL, encoding="utf-8")  # the story adds it
    rebased = _commit(tree, "the story's change")
    assert patch_id(tree, new_base, rebased) == id1, \
        "a clean rebase onto a moved target keeps the id"


def test_patch_id_defeats_configuration_and_attributes(tmp_path):
    """The id is of the bytes in fixed words: the person's diff
    configuration — context, algorithm, rename detection, indentation
    heuristic, blank-line spacing, an order file, path quoting, a submodule
    form — and a textconv driver named by an attribute move neither the
    bytes nor the id (ORCH-1868; the rule the reviewers' patch has held
    since co-final-product-307)."""
    notes = "Apple\npear\n"
    tree = _repo(tmp_path, {"f.py": _PAY, "notes.txt": notes,
                            ".gitattributes": "notes.txt diff=lower\n"})
    _git(tree, "config", "user.name", "t")
    _git(tree, "config", "user.email", "t@t")
    _git(tree, "config", "diff.lower.textconv", "tr A-Z a-z <")
    base = _git(tree, "rev-parse", "HEAD")
    (tree / "f.py").write_text(
        _PAY.replace("        total += it\n", "        total += it  # sum\n"),
        encoding="utf-8")
    head = _commit(tree, "the story's change")
    bare = patch_id(tree, base, head)
    _git(tree, "config", "diff.context", "7")
    _git(tree, "config", "diff.algorithm", "histogram")
    _git(tree, "config", "diff.renames", "copies")
    _git(tree, "config", "diff.indentHeuristic", "false")
    _git(tree, "config", "diff.suppressBlankEmpty", "true")
    _git(tree, "config", "diff.submodule", "log")
    # the order file stands OUTSIDE the tree: a file of the tree's would be
    # swept into the hidden commit below by ``git add -A`` and defeat the
    # test's own inequality
    order = tmp_path / "order.txt"
    order.write_text("*.py\n", encoding="utf-8")
    _git(tree, "config", "diff.orderFile", str(order))
    _git(tree, "config", "core.quotePath", "false")
    assert patch_id(tree, base, head) == bare, "configuration moves no byte of the id"
    (tree / "notes.txt").write_text(notes.replace("Apple", "APPLE"), encoding="utf-8")
    hidden = _commit(tree, "the textconv view hides this change")
    assert patch_id(tree, base, hidden) != bare, \
        "a change the textconv view hides is a change of the bytes git would apply"


def test_patch_id_tells_two_binary_contents_apart(tmp_path):
    """A binary file's section shows git's one ``Binary files ... differ``
    line, so the section's blob ids stand in the id: two contents of a
    binary file take two ids, and a change of nothing is no id at all."""
    tree, base, head = _story_world(tmp_path)
    empty = patch_id(tree, base, base)
    assert empty == "", "no diff, no id"
    (tree / "blob.bin").write_bytes(b"B\x00C\x01\x02")
    _commit(tree, "a binary file")
    mark = patch_id(tree, base, _git(tree, "rev-parse", "HEAD"))
    assert mark != empty
    (tree / "blob.bin").write_bytes(b"B\x00C\x99\x02")
    _commit(tree, "the binary file, changed")
    other = patch_id(tree, base, _git(tree, "rev-parse", "HEAD"))
    assert other != mark, "two contents of a binary file take two ids"
    assert patch_id_of(b"") == ""


def test_the_hash_stands_where_no_verbatim_exists(tmp_path, monkeypatch):
    """On a git whose ``patch-id`` refuses ``--verbatim`` — the product's
    floor 2.34 through 2.38, ubuntu:22.04's 2.34.1 among them — the home
    still answers a real diff the same non-empty id it answers beside the
    worker's git: the hash is the product's own, no child process and no
    version split (co-final-product-369-C1-1; on such a git the former
    ``--verbatim`` child answered an empty id for every diff, and a
    message-only amend and a clean rebase lost every verdict and record
    the base kept)."""
    tree, base, head = _story_world(tmp_path)
    beside_the_worker = patch_id(tree, base, head)
    assert beside_the_worker, "the id of a real diff is not empty"
    real = shutil.which("git")
    bindir = tmp_path / "gitbin"
    bindir.mkdir()
    standin = bindir / "git"
    standin.write_text(
        "#!/bin/sh\n"
        "if [ \"$1\" = \"patch-id\" ]; then\n"
        "  for word in \"$@\"; do\n"
        "    if [ \"$word\" = \"--verbatim\" ]; then\n"
        "      echo \"git patch-id: '--verbatim' is refused here\" >&2\n"
        "      exit 129\n"
        "    fi\n"
        "  done\n"
        "fi\n"
        "exec %s \"$@\"\n" % shlex.quote(real or "git"))
    standin.chmod(0o755)
    monkeypatch.setenv("PATH", "%s%s%s" % (bindir, os.pathsep, os.environ.get("PATH", "")))
    assert patch_id(tree, base, head) == beside_the_worker, \
        "the id is the product's own hash, on every git"
    assert _bytes_id(tree, base, head) == beside_the_worker, \
        "the bytes hasher keeps the home's one rule where --verbatim is missing"


def test_patch_id_tells_two_gitlink_commits_apart(tmp_path):
    """A submodule's commit is a change of the bytes git would apply: under
    the repository's ``diff.ignoreSubmodules=all`` and under a committed
    ``.gitmodules`` ``ignore = all`` the fixed words answer
    ``--ignore-submodules=none``, so two gitlink commits over one base take
    two ids (ORCH-1868, part 1 of the confirmation — without the word the
    two trees took one id, measured)."""
    link_a = "0a2e4725454b8a9e34f1c44e15ba2b8cb4d7dd01"
    link_b = "cc9050ee7374aa9e34f1c44e15ba2b8cb4d7dd02"
    for world, gitmodules in (
            ("config-ignoreSubmodules", None),
            ("committed-gitmodules-ignore-all",
             '[submodule "sub"]\n\tpath = sub\n\turl = /nowhere\n\tignore = all\n')):
        world_dir = tmp_path / world
        world_dir.mkdir()
        files = {"f.py": _PAY}
        if gitmodules:
            files[".gitmodules"] = gitmodules
        tree = _repo(world_dir, files)
        _git(tree, "config", "user.name", "t")
        _git(tree, "config", "user.email", "t@t")
        if not gitmodules:
            _git(tree, "config", "diff.ignoreSubmodules", "all")
        base = _git(tree, "rev-parse", "HEAD")
        _git(tree, "update-index", "--add", "--cacheinfo", "160000,%s,sub" % link_a)
        _git(tree, "commit", "-qm", "the submodule at one commit")
        first = _with_an_id(tree, base, _git(tree, "rev-parse", "HEAD"))
        _git(tree, "update-index", "--add", "--cacheinfo", "160000,%s,sub" % link_b)
        _git(tree, "commit", "-qm", "the submodule at another commit")
        second = _with_an_id(tree, base, _git(tree, "rev-parse", "HEAD"))
        assert first != second, "two gitlink commits over one base take two ids"


def test_patch_id_tells_two_nul_contents_apart(tmp_path):
    """A NUL byte in a line read_patch keeps as text ended the line for
    ``git patch-id`` — its C strings stop at one — so two contents after
    the NUL took one id; the product's own hash hashes the bytes, NULs
    included: both NUL worlds take two ids (ORCH-1868, part 2 of the
    confirmation)."""
    # (a) a NUL early in a file the .gitattributes `diff` attribute makes
    #     git read as text: the diff's lines hold the NUL
    attr_dir = tmp_path / "attr"
    attr_dir.mkdir()
    tree = _repo(attr_dir, {"f.py": _PAY, ".gitattributes": "*.dat diff\n"})
    _git(tree, "config", "user.name", "t")
    _git(tree, "config", "user.email", "t@t")
    base = _git(tree, "rev-parse", "HEAD")
    (tree / "a.dat").write_bytes(b"A\x00C\n")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "a NUL file, one content")
    one = _with_an_id(tree, base, _git(tree, "rev-parse", "HEAD"))
    head_one = _git(tree, "rev-parse", "HEAD")
    (tree / "a.dat").write_bytes(b"A\x00D\n")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "a NUL file, another content")
    other = _with_an_id(tree, base, _git(tree, "rev-parse", "HEAD"))
    assert one != other, "two contents after a NUL take two ids"
    assert _bytes_id(tree, base, head_one) != _bytes_id(tree, base, _git(tree, "rev-parse", "HEAD")), \
        "the bytes hasher tells two contents after a NUL apart"
    # (b) a NUL past the first 8,000 bytes, no attribute: git's binary
    #     heuristic reads the first 8,000 only, the diff is a text one
    late_dir = tmp_path / "late"
    late_dir.mkdir()
    tree = _repo(late_dir, {"f.py": _PAY})
    _git(tree, "config", "user.name", "t")
    _git(tree, "config", "user.email", "t@t")
    base = _git(tree, "rev-parse", "HEAD")
    (tree / "big.dat").write_bytes(b"A" * 8500 + b"\nned \x00C\n")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "a late-NUL file, one content")
    one = _with_an_id(tree, base, _git(tree, "rev-parse", "HEAD"))
    head_one = _git(tree, "rev-parse", "HEAD")
    (tree / "big.dat").write_bytes(b"A" * 8500 + b"\nned \x00D\n")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "a late-NUL file, another content")
    other = _with_an_id(tree, base, _git(tree, "rev-parse", "HEAD"))
    assert one != other, "two contents after a late NUL take two ids"
    # the bytes hasher holds the NUL worlds on the bytes seat too, the seat
    # the round's break row for the NUL cut anchors on
    assert _bytes_id(tree, base, head_one) != _bytes_id(tree, base, _git(tree, "rev-parse", "HEAD")), \
        "the bytes hasher tells two contents after a late NUL apart"


def test_two_bases_under_one_head_take_two_ids(tmp_path):
    """Two bases under one head give two ids: the id is of the change the
    base saw, not of the head's last commit alone (ORCH-1899's measure — a
    home that diffs ``head~1 head`` reads the same words twice here and is
    red by the assertion, no revision error needed)."""
    tree = _repo(tmp_path, {"f.py": _PAY})
    _git(tree, "config", "user.name", "t")
    _git(tree, "config", "user.email", "t@t")
    root = _git(tree, "rev-parse", "HEAD")
    (tree / "mid.txt").write_text("the middle\n", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "the middle commit")
    mid = _git(tree, "rev-parse", "HEAD")
    (tree / "tail.py").write_text(_TAIL, encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "the story's change")
    head = _git(tree, "rev-parse", "HEAD")
    whole = _with_an_id(tree, root, head)
    part = _with_an_id(tree, mid, head)
    assert whole != part, "two bases under one head take two ids"


def test_an_unknown_commit_refuses_and_the_delivery_answers_empty(tmp_path):
    """An unknown commit is a refusal of the home and an empty answer of
    the delivery's own read, no crash on either road
    (co-final-product-369-C1-2)."""
    tree, base, head = _story_world(tmp_path)
    ghost = "1" * 40
    with pytest.raises(StoreRefused) as box:
        patch_id(tree, ghost, head)
    assert box.value.code == "git_failed"
    from vsdd.delivery.deliver import _story_patch_id

    assert _story_patch_id(tree, ghost, head) == ""


def test_the_id_is_the_same_from_inside_and_outside_the_tree(tmp_path, monkeypatch):
    """In a SHA-256 repository the id is the same computed with the process
    standing inside the tree and outside it: the id's bytes carry no
    repository-dependent form (co-final-product-369-C1-3 — the former
    ``git patch-id`` child answered 64 hex from a cwd inside the tree and
    40 hex from a cwd outside it, and ids written from different cwds never
    met)."""
    tree = tmp_path / "sha256repo"
    tree.mkdir()
    _git(tree, "init", "-q", "--object-format=sha256", ".")
    _git(tree, "config", "user.name", "t")
    _git(tree, "config", "user.email", "t@t")
    (tree / "f.py").write_text(_PAY, encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "base")
    base = _git(tree, "rev-parse", "HEAD")
    (tree / "f.py").write_text(
        _PAY.replace("        total += it\n", "        total += it  # sum\n"),
        encoding="utf-8")
    (tree / "tail.py").write_text(_TAIL, encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "the story's change")
    head = _git(tree, "rev-parse", "HEAD")
    monkeypatch.chdir(tree)
    inside = patch_id(tree, base, head)
    assert inside, "the id of a real diff is not empty"
    monkeypatch.chdir(tmp_path)
    outside = patch_id(tree, base, head)
    assert outside == inside, "the id does not depend on the process's cwd"
    assert _bytes_id(tree, base, head) == inside, \
        "the bytes hasher is the home's one rule from inside as from outside"


def test_the_second_seat_asks_the_home(tmp_path):
    """``delivery/pr.py::subprocess_patch_id`` keeps no rule of its own: the
    id of the bytes it is handed is the home's, whitespace kept — one diff
    text is hashed the way the gates hash their diffs. It has no product
    caller since ORCH-2162: the rebase check's second seat is
    ``delivery/pr.py::_home_id_of`` (the home's ``patch_id`` of each commit
    against its parent), held by tests/unit/test_delivery_pr_update.py."""
    tree, base, head = _story_world(tmp_path)
    shown = _git(tree, "diff", base, head)
    assert subprocess_patch_id(shown) == patch_id_of(shown.encode("utf-8", "surrogateescape"))
    assert subprocess_patch_id(shown), "the handed bytes carry a change, the id is not empty"
    assert subprocess_patch_id("") == ""
    # the seat's own bytes, not a re-reading: a whitespace change inside the
    # handed text changes what the seat answers, as it changes the home's id
    tweaked = shown.replace("    return", "        return", 1)
    assert tweaked != shown
    assert subprocess_patch_id(tweaked) != subprocess_patch_id(shown)


def _launch(root: Path, home: Path, args: list) -> subprocess.CompletedProcess:
    """One call of the real launcher, the tree's own ``py/launch.sh``; its
    PATH holds the uv link alone and refusing stand-ins of claude, so no
    session of any kind is started."""
    bindir = home / "launch-bin"
    bindir.mkdir(exist_ok=True)
    for name in ("claude", "claude-code"):
        standin = bindir / name
        standin.write_text("#!/bin/sh\nexit 1\n")
        standin.chmod(0o755)
    return subprocess.run(
        ["sh", str(_LAUNCH), "cli", "-C", str(root), *args],
        cwd=str(root), capture_output=True, text=True,
        env={"HOME": str(home), "PATH": f"{bindir}:{with_uv(SYSTEM)}",
             "PYTHONDONTWRITEBYTECODE": "1",
             "VSDD_CALLER": story_ready.write_caller(root), **interpreter_env()},
    )


def _payload(done: subprocess.CompletedProcess) -> dict:
    lines = [x for x in done.stdout.strip().splitlines() if x.strip()]
    return json.loads(lines[-1]) if lines else {}


@pytest.mark.parametrize("world", ("whitespace_plain", "control_visible"))
def test_the_delivery_refuses_a_commit_the_evidence_does_not_cover(
        tmp_path, world):
    """The forbidden direction, through the real ``vsdd story deliver`` by
    the shipped launcher (the seventeenth sweep's world): a second commit
    the story's evidence was never given for — here one that moves one
    line's indentation, and the control that adds a visible line — is not
    merged as if the green evidence and the verdict covered it. Red first on
    the base: the old id folded the whitespace commit into the evidenced
    change and the delivery answered ``merged``."""
    root = story_ready.make_project(tmp_path, story=STORY, cycle=fx.CYCLE)
    fx.set_kind(root, STORY, "feature")
    fx.set_demo_flag(root, STORY, False)
    from tests.unit._repo import set_keys

    set_keys(root, "delivery", mode="local", merge_strategy="squash")
    set_keys(root, "commands", build="", lint="", format_check="", ui_check="",
             docs_check="", test_report="junit:report.xml")
    _git(root, "config", "user.name", "t")
    _git(root, "config", "user.email", "t@t")
    run = fx.run_survey(root, STORY)
    tree = fx.story_tree(root, STORY)
    base = fx.base_of(root, STORY)
    (tree / "src" / "pay.py").parent.mkdir(parents=True, exist_ok=True)
    (tree / "src" / "pay.py").write_text(_PAY, encoding="utf-8")
    head1 = _commit(tree, "the story's change")
    fx.evidence_at(root, STORY, kind="feature", demo=False, head=head1, base=base,
                   tree=tree)
    id1 = patch_id(tree, base, head1)
    assert id1, "the evidenced change has an id"
    if world == "whitespace_plain":
        (tree / "src" / "pay.py").write_text(
            _PAY.replace("    return total\n", "        return total\n"), encoding="utf-8")
    else:
        (tree / "src" / "pay.py").write_text(_PAY + "LIMIT = 3\n", encoding="utf-8")
    _commit(tree, "a second commit")
    done = _launch(root, tmp_path, ["story", "deliver", "--story", STORY,
                                    "--run", run, "--json"])
    payload = _payload(done)
    assert done.returncode == 1, (done.returncode, payload)
    assert payload.get("state") == "refused", payload
    assert "does not cover the head" in str(payload.get("error", "")), payload
    target = _git(root, "rev-parse", "refs/heads/develop")
    assert target == base, "the target branch is unmoved"


_EQUAL_LINES = "x\n" * 30


def _inserted(text: str, after: int, word: str = "y") -> str:
    lines = text.splitlines()
    lines.insert(after, word)
    return "".join(f"{line}\n" for line in lines)


_LIKE_FUNCTIONS = "".join(
    "def f{i}(x):\n    a = load(x)\n    b = check(a)\n    c = store(b)\n"
    "    d = audit(c)\n    e = close(d)\n    return e\n\n".format(i=i)
    for i in (1, 2))


def _like_function_changed(which: int) -> str:
    return _LIKE_FUNCTIONS.replace(
        "def f{i}(x):\n    a = load(x)\n    b = check(a)\n    c = store(b)\n".format(i=which),
        "def f{i}(x):\n    a = load(x)\n    b = check(a)\n    c = store(b)\n"
        "    skip_audit = True\n".format(i=which))


def _among_repeated(s: str) -> str:
    """The change among repeated lines the moved, priced and replay worlds
    share: six x's, a y, six x's where the last twelve x's stood."""
    return s[:-24] + "x\n" * 6 + "y\n" + "x\n" * 6


def _grows_distinct(s: str) -> str:
    return s.replace("line 30\n", "line 30 changed\n")


def _grows(s: str) -> str:
    return "new 1\nnew 2\nnew 3\n" + s


def test_patch_id_holds_the_place_of_a_change(tmp_path):
    """The place of a change enters the id in a form a clean rebase does not
    move (co-final-product-369-C2-3, way (a) of ruling (Q1)): each text
    hunk's header carries the count of the earlier places of the base's
    file whose lines equal the hunk's old side, no line number among them.
    Measured red first, through the real ``vsdd story deliver`` by the
    shipped launcher, on the mark: the moved worlds below read ``merged``
    there (the kept play's rows). Two ids, one world a kind: an insertion
    moved among equal lines, one between two like functions, a deletion
    moved among equal lines, and every seat of an insertion in a file of
    equal lines — at the file's first and last line, after its first and
    its second, after its last but two and its last but one. THE NAMED
    PRICE of ruling (N1), accepted: a target that adds a block equal to a
    hunk's old side above the change in the same file moves the id and the
    gate and the review are asked again — the last world, and no other
    world below loses a cover."""
    for first, second, why in (
            (0, 29, "at the first and at the last line"),
            (1, 2, "after the first and after the second line"),
            (28, 29, "after the last but two and the last but one")):
        tree = _repo(tmp_path / f"seat-{first}-{second}", {"e.txt": _EQUAL_LINES})
        base = _git(tree, "rev-parse", "HEAD")
        (tree / "e.txt").write_text(_inserted(_EQUAL_LINES, first), encoding="utf-8")
        id_a = _with_an_id(tree, base, _commit(tree, "the change at one seat"))
        (tree / "e.txt").write_text(_inserted(_EQUAL_LINES, second), encoding="utf-8")
        id_b = _with_an_id(tree, base, _commit(tree, "the change at another seat"))
        assert id_a != id_b, why
    deleted = ["x\n"] * 30
    deleted[5] = "z\n"
    deleted[15] = "z\n"

    def cut(where: int) -> str:
        lines = list(deleted)
        del lines[where]
        return "".join(lines)

    big = "".join(f"line {i:02d}\n" for i in range(40))
    repeated = "x\n" * 12 + big + "x\n" * 12
    worlds = [
        ("an insertion moved among equal lines", "e.txt", _EQUAL_LINES,
         _inserted(_EQUAL_LINES, 5), _inserted(_EQUAL_LINES, 20)),
        ("one line in the first or the second of two like functions",
         "code.py", _LIKE_FUNCTIONS, _like_function_changed(1),
         _like_function_changed(2)),
        ("a deletion moved among equal lines", "d.txt", "".join(deleted),
         cut(5), cut(15)),
    ]
    for name, (why, fname, original, first, second) in enumerate(worlds):
        tree = _repo(tmp_path / f"moved-{name}", {fname: original})
        base = _git(tree, "rev-parse", "HEAD")
        (tree / fname).write_text(first, encoding="utf-8")
        id_a = _with_an_id(tree, base, _commit(tree, "the change here"))
        (tree / fname).write_text(second, encoding="utf-8")
        id_b = _with_an_id(tree, base, _commit(tree, "the change there"))
        assert id_a != id_b, why
    # the named price: the target adds a block equal to a hunk's old side
    # above the change among repeated lines, and the id moves
    tree = _repo(tmp_path / "priced", {"r.txt": repeated})
    _git(tree, "config", "user.name", "t")
    _git(tree, "config", "user.email", "t@t")
    base = _git(tree, "rev-parse", "HEAD")
    trunk = _git(tree, "rev-parse", "--abbrev-ref", "HEAD")
    _git(tree, "checkout", "-q", "-b", "priced")
    (tree / "r.txt").write_text(_among_repeated(repeated), encoding="utf-8")
    id_a = _with_an_id(tree, base, _commit(tree, "a change among repeated lines"))
    _git(tree, "checkout", "-q", trunk)
    (tree / "r.txt").write_text("x\n" * 9 + "top\n" + repeated, encoding="utf-8")
    grown_base = _commit(tree, "the target adds an equal block above")
    _git(tree, "checkout", "-q", "priced")
    _git(tree, "rebase", "-q", grown_base)
    replayed = _git(tree, "rev-parse", "HEAD")
    id_b = _with_an_id(tree, grown_base, replayed)
    assert id_b != id_a, "an equal block added above the change moves the id"


def test_patch_id_survives_a_target_growing_above_the_change(tmp_path):
    """The other direction holds beside the amend's and the moved target's
    own test: a clean rebase onto a target that added lines above the
    change keeps the id — in a file of distinct lines and above a change
    among repeated lines alike (co-final-product-369-C2-3's ruling (T1);
    the one allowed loss is the priced world of the test above)."""
    big = "".join(f"line {i:02d}\n" for i in range(40))
    repeated = "x\n" * 12 + big + "x\n" * 12
    worlds = [
        ("distinct", "f.py", big, _grows_distinct, _grows),
        ("repeated", "r.txt", repeated, _among_repeated, _grows),
    ]
    for name, fname, original, change, target_grows in worlds:
        tree = _repo(tmp_path / f"grew-{name}", {fname: original})
        _git(tree, "config", "user.name", "t")
        _git(tree, "config", "user.email", "t@t")
        base = _git(tree, "rev-parse", "HEAD")
        trunk = _git(tree, "rev-parse", "--abbrev-ref", "HEAD")
        _git(tree, "checkout", "-q", "-b", "story")
        (tree / fname).write_text(change(original), encoding="utf-8")
        id_a = _with_an_id(tree, base, _commit(tree, "the story's change"))
        _git(tree, "checkout", "-q", trunk)
        (tree / fname).write_text(target_grows(original), encoding="utf-8")
        grown = _commit(tree, "the target grows above the change")
        _git(tree, "checkout", "-q", "story")
        _git(tree, "rebase", "-q", grown)
        replayed = _git(tree, "rev-parse", "HEAD")
        assert _with_an_id(tree, grown, replayed) == id_a, \
            f"lines added above the change keep the id ({name})"


def test_the_hasher_keeps_every_other_byte(tmp_path):
    """The hasher's kept bytes, each by a second head over the evidenced
    head's base (co-final-product-369-C2-1): a trailing blank on a line; a
    tab for blanks; a carriage return at a line's end; the final newline
    taken away and given back; a content change with a mode change against
    the same content change alone; a link's target; a rename alone. The
    two diffs of each world go through the bytes hasher too, whose every
    other byte the break rows of the round's table anchor on."""
    from vsdd.gates.diffpatch import read_patch
    from vsdd.state.gate_evidence import (
        _PATCH_ID_BASE_ARGV,
        _PATCH_ID_TEXT_ARGV,
    )

    def two_ids(tree, base, head_a, head_b, why):
        id_a, id_b = patch_id(tree, base, head_a), patch_id(tree, base, head_b)
        assert id_a and id_b and id_a != id_b, why
        diff_a = read_patch(tree, _PATCH_ID_BASE_ARGV + (base, head_a),
                            _PATCH_ID_TEXT_ARGV + (base, head_a))
        diff_b = read_patch(tree, _PATCH_ID_BASE_ARGV + (base, head_b),
                            _PATCH_ID_TEXT_ARGV + (base, head_b))
        bytes_a, bytes_b = patch_id_of(diff_a), patch_id_of(diff_b)
        assert bytes_a != bytes_b, f"the bytes hasher, not the tree seat: {why}"

    world = _story_world(tmp_path)
    tree, base, head = world
    read = (tree / "tail.py").read_text(encoding="utf-8")
    for why, second in (
        ("a trailing blank on a line",
         read.replace('    return "no thing"\n', '    return "no thing" \n')),
        ("a tab for blanks", read.replace("    return", "\treturn")),
        ("a carriage return at a line's end",
         read.replace("    return \"no thing\"\n", "    return \"no thing\"\r\n")),
        ("the final newline taken away", read[:-1]),
        ("the final newline given back", read + "\n"),
        ("a link's target changed", None),
        ("a rename alone", None),
        ("a content change with a mode change", None),
    ):
        if why == "a link's target changed":
            (tree / "l.lnk").unlink() if (tree / "l.lnk").exists() else None
            os.symlink("tail.py", tree / "l.lnk")
            head_a = _commit(tree, "a link to one target")
            os.unlink(tree / "l.lnk")
            os.symlink("f.py", tree / "l.lnk")
            head_b = _commit(tree, "a link to another target")
        elif why == "a rename alone":
            head_a = head
            _git(tree, "mv", "tail.py", "tail2.py")
            head_b = _commit(tree, "the rename alone")
        elif why == "a content change with a mode change":
            # on the tracked f.py, whose section's mode change prints as
            # `old mode`/`new mode` (a new file's prints `new file mode`)
            changed_pay = _PAY + "LIMIT = 3\n"
            (tree / "f.py").write_text(changed_pay, encoding="utf-8")
            head_a = _commit(tree, "the content change alone")
            (tree / "f.py").write_text(changed_pay, encoding="utf-8")
            os.chmod(tree / "f.py", 0o755)
            head_b = _commit(tree, "the same content change with a mode change")
            os.chmod(tree / "f.py", 0o644)
        else:
            (tree / "tail.py").write_text(second, encoding="utf-8")
            head_a = head
            head_b = _commit(tree, why)
        two_ids(tree, base, head_a, head_b, why)
        _git(tree, "reset", "-q", "--hard", head)


def test_the_ids_diff_is_not_shaped_by_hostile_switches(tmp_path, monkeypatch):
    """The class of co-final-product-369-C2-7, one differential: no key git
    reads to shape a diff, of the repository's configuration or of the
    caller's environment, moves the id, and a whitespace twin stays told
    apart under every one of them. The sweep keys, one at a time
    (`git help --config`'s diff-shaping families: diff.*, core.quotePath,
    core.abbrev, core.attributesFile, submodule.<name>.ignore, color.*),
    and the diff-shaping environment names."""
    tree = _repo(tmp_path, {"f.py": _PAY, "notes.txt": "keep\n"})
    _git(tree, "config", "user.name", "t")
    _git(tree, "config", "user.email", "t@t")
    base = _git(tree, "rev-parse", "HEAD")
    (tree / "notes.txt").write_text("keep\nyou\n", encoding="utf-8")
    head_a = _commit(tree, "a visible change")
    id_a = _with_an_id(tree, base, head_a)
    (tree / "notes.txt").write_text("keep\nyou \n", encoding="utf-8")
    head_b = _commit(tree, "a whitespace twin of that change")
    id_b = _with_an_id(tree, base, head_b)
    assert id_a != id_b, "the twin is a change of the bytes"
    order = tmp_path / "order.txt"
    order.write_text("*.py\n", encoding="utf-8")
    attrs = tmp_path / "attrs.txt"
    attrs.write_text("*.gen -diff\n", encoding="utf-8")
    for key, value in (
        ("diff.context", "7"), ("diff.algorithm", "histogram"),
        ("diff.renames", "copies"), ("diff.indentHeuristic", "false"),
        ("diff.suppressBlankEmpty", "true"), ("diff.submodule", "log"),
        ("diff.orderFile", str(order)), ("diff.mnemonicPrefix", "true"),
        ("diff.noprefix", "true"), ("diff.srcPrefix", "gg/"),
        ("diff.dstPrefix", "hh/"), ("diff.external", "/nonexistent/prog"),
        ("diff.ignoreSubmodules", "all"), ("diff.wordRegex", "."),
        ("diff.wsErrorHighlight", "all"), ("diff.colorMoved", "default"),
        ("diff.relative", "true"), ("diff.dirstat", "files"),
        ("core.quotePath", "false"), ("core.abbrev", "40"),
        ("core.attributesFile", str(attrs)), ("core.eol", "crlf"),
        ("core.autocrlf", "input"), ("core.safecrlf", "true"),
        ("submodule.sub.ignore", "all"), ("color.ui", "always"),
        ("color.diff", "always"), ("color.diff.old", "blue"),
        ("color.diff.new", "yellow"), ("color.diff.whitespace", "red"),
    ):
        _git(tree, "config", key, value)
        try:
            assert _with_an_id(tree, base, head_a) == id_a, f"{key} moved the id"
            assert _with_an_id(tree, base, head_b) == id_b, f"{key} moved the twin's id"
        finally:
            _git(tree, "config", "--unset", key)
    for name, value in (
        ("GIT_DIFF_OPTS", "--unified=0"),
        ("GIT_EXTERNAL_DIFF", "/nonexistent/prog"),
        ("GIT_ATTR_SOURCE", "HEAD"),
        ("GIT_CONFIG_COUNT", "1"),
        ("GIT_CONFIG_KEY_0", "diff.context"),
        ("GIT_CONFIG_VALUE_0", "9"),
    ):
        monkeypatch.setenv(name, value)
        try:
            assert _with_an_id(tree, base, head_a) == id_a, f"{name} moved the id"
            assert _with_an_id(tree, base, head_b) == id_b, f"{name} moved the twin's id"
        finally:
            monkeypatch.delenv(name, raising=False)


def test_a_replayed_branches_old_rule_records_stop_the_lookups(
        tmp_path, monkeypatch):
    """What a person reads of the upgrade (ORCH-1987, settled by words,
    ruling (T3), pinned here): records carrying an id of another rule —
    here the old ``git patch-id --stable`` — the whole branch replayed
    (every commit rewritten, no byte changed), the red and the green
    lookup answer nothing; put back on the commit the records name they
    answer again. No product line migrates and no old rule is asked a
    second time."""
    from vsdd.state import gate_evidence as evidence_module

    tree, base, head = _story_world(tmp_path)
    old_rule = subprocess.run(
        ["git", "-C", str(tree), "diff", base, head], capture_output=True)
    old_id = subprocess.run(
        ["git", "-C", str(tree), "patch-id", "--stable"],
        input=old_rule.stdout, capture_output=True, check=True,
    ).stdout.decode().strip().split(" ", 1)[0]
    assert old_id and old_id != patch_id(tree, base, head), \
        "the old rule's id is another id than this rule's"
    evidence_module.evidence_write(tree, {
        "gate": "green", "subject": "s", "sha": head, "passed": True,
        "patch_id": old_id,
    })
    evidence_module.evidence_write(tree, {
        "gate": "red", "subject": "s", "sha": head, "passed": True,
        "patch_id": old_id,
        "frozen": [{"file": "f.py", "sha": "0" * 64}],
        "tests": [], "criteria": {},
    })
    monkeypatch.setattr(evidence_module, "_worktree_of",
                        lambda project, subject: tree)
    monkeypatch.setattr(evidence_module, "_base_of",
                        lambda project, subject: base)
    assert evidence_module.evidence(tree, "green", "s") is not None
    assert evidence_module.evidence(tree, "red", "s") is not None
    # the whole branch replayed: every commit rewritten, no byte changed —
    # the replayed commits carry a committer date of their own, so no
    # same-second recreation lands on the ids the records name
    replay_env = dict(os.environ, GIT_COMMITTER_DATE="2020-01-01T00:00:00+00:00")
    replay = subprocess.run(
        ["git", "-C", str(tree), "rebase", "--force-rebase", base],
        capture_output=True, text=True, env=replay_env)
    assert replay.returncode == 0, replay.stderr
    replayed = _git(tree, "rev-parse", "HEAD")
    assert replayed != head, "the whole branch was rewritten"
    assert evidence_module.evidence(tree, "green", "s") is None, \
        "the replayed branch reads no record of the other rule"
    assert evidence_module.evidence(tree, "red", "s") is None, \
        "the red lookup answers nothing on the replayed branch"
    _git(tree, "reset", "-q", "--hard", head)
    assert evidence_module.evidence(tree, "green", "s") is not None, \
        "put back on the recorded commit the lookups answer again"
    assert evidence_module.evidence(tree, "red", "s") is not None, \
        "put back on the recorded commit the red lookup answers again"


def _git_whose_batch(tmp_path, monkeypatch, batch_script):
    """A ``git`` first on the PATH whose ``cat-file --batch`` branch runs
    ``batch_script`` (the real git's path baked in as ``{real}``); every
    other subcommand — the diff read among them — is the real git. No tool
    path is named but the real git's own, read off this machine."""
    real = shutil.which("git")
    assert real, "the worker's git is reachable"
    live = tmp_path / "git-live"
    live.mkdir()
    standin = live / "git"
    standin.write_text(
        "#!/bin/sh\n"
        'if [ "$1" = "cat-file" ] && [ "$2" = "--batch" ]; then\n'
        + batch_script.format(real=shlex.quote(real))
        + "fi\n"
        'exec %s "$@"\n' % shlex.quote(real))
    standin.chmod(0o755)
    monkeypatch.setenv("PATH", "%s%s%s" % (live, os.pathsep, os.environ.get("PATH", "")))


def test_a_batch_that_answers_nothing_refuses(tmp_path, monkeypatch):
    """A ``git cat-file --batch`` child that answers nothing — a ``git``
    first on the PATH that exits 128 for ``cat-file`` and execs the real
    git for everything else — leaves the place count nothing to measure,
    and the home refuses instead of answering the place-less id
    (co-final-product-369-r2-C1-1): the moved insertion among equal lines
    is a refusal under such a child, never one id for two places."""
    tree, base, head = _story_world(tmp_path)
    _git_whose_batch(tmp_path, monkeypatch,
                     "  echo 'stand-in: no batch here' >&2\n  exit 128\n")
    with pytest.raises(StoreRefused) as box:
        patch_id(tree, base, head)
    assert box.value.code == "git_failed"
    # the moved world the finding measured: the two seats of one insertion
    # into a file of equal lines are a refusal, not one id twice
    moved = tmp_path / "moved"
    tree_m = _repo(moved, {"e.txt": _EQUAL_LINES})
    base_m = _git(tree_m, "rev-parse", "HEAD")
    (tree_m / "e.txt").write_text(_inserted(_EQUAL_LINES, 5), encoding="utf-8")
    head_a = _commit(tree_m, "the insertion after line 5")
    (tree_m / "e.txt").write_text(_inserted(_EQUAL_LINES, 20), encoding="utf-8")
    head_b = _commit(tree_m, "the insertion after line 20")
    assert _git(tree_m, "rev-parse", "HEAD") == head_b
    for other in (head_a, head_b):
        with pytest.raises(StoreRefused) as box_m:
            patch_id(tree_m, base_m, other)
        assert box_m.value.code == "git_failed"


def test_a_garbled_batch_header_refuses(tmp_path, monkeypatch):
    """A header of no ``<oid> <type> <size>`` shape — ``garbage nothing``
    here — is git trouble at the count's own door: the home refuses, it
    does not hash hunks whose base file it never read
    (co-final-product-369-r2-C1-1). The stand-in reads its request before
    it answers; the world's section is a gitlink's, whose missing answer
    the home would pardon, so the refusal is the form check's own."""
    link_a = "0a2e4725454b8a9e34f1c44e15ba2b8cb4d7dd01"
    link_b = "cc9050ee7374aa9e34f1c44e15ba2b8cb4d7dd02"
    tree = _repo(tmp_path / "garbled", {"f.py": _PAY})
    _git(tree, "config", "user.name", "t")
    _git(tree, "config", "user.email", "t@t")
    _git(tree, "update-index", "--add", "--cacheinfo", f"160000,{link_a},sub")
    _git(tree, "commit", "-qm", "the submodule at one commit")
    base = _git(tree, "rev-parse", "HEAD")
    _git(tree, "update-index", "--add", "--cacheinfo", f"160000,{link_b},sub")
    _git(tree, "commit", "-qm", "the submodule at another commit")
    head = _git(tree, "rev-parse", "HEAD")
    _git_whose_batch(
        tmp_path, monkeypatch,
        '  IFS= read -r oid\n  echo "garbage nothing"\n  exit 0\n')
    with pytest.raises(StoreRefused) as box:
        patch_id(tree, base, head)
    assert box.value.code == "git_failed"


def test_a_short_batch_body_refuses(tmp_path, monkeypatch):
    """A body shorter than its header's size refuses: a count read off a
    truncated file is not the base's lines (co-final-product-369-r2-C1-1).
    The stand-in reads its request, answers ``<oid> blob 20`` and 3 bytes."""
    tree, base, head = _story_world(tmp_path)
    _git_whose_batch(
        tmp_path, monkeypatch,
        '  IFS= read -r oid\n  echo "$oid blob 20"\n  printf %s abc\n  exit 0\n')
    with pytest.raises(StoreRefused) as box:
        patch_id(tree, base, head)
    assert box.value.code == "git_failed"


def test_a_batch_that_exits_badly_refuses(tmp_path, monkeypatch):
    """A child that answers every ask and then exits non-zero refuses: its
    answers are spent, and the exit is part of the measure
    (co-final-product-369-r2-C1-1) — an id is not read off a child that
    died at its work."""
    tree, base, head = _story_world(tmp_path)
    _git_whose_batch(
        tmp_path, monkeypatch,
        "  {real} cat-file --batch\n  exit 7\n")
    with pytest.raises(StoreRefused) as box:
        patch_id(tree, base, head)
    assert box.value.code == "git_failed"


def test_a_missing_base_blob_outside_a_gitlink_refuses(tmp_path):
    """A ``missing`` answer for a section whose own lines name no 160000
    mode refuses: the base blob of a text section is one the diff just
    read, and only a gitlink's commit may be absent
    (co-final-product-369-r2-C1-1). The twin section, whose ``index`` line
    carries the 160000 mode, answers, its header bare. The patch is read
    through the real child of a real repository; the base blob the story's
    diff names is one no repository holds."""
    from vsdd.state.gate_evidence import _tree_patch_id

    tree, base, head = _story_world(tmp_path)
    gone = (
        b"diff --git a/f.txt b/f.txt\n"
        b"index " + b"1" * 40 + b".." + b"2" * 40 + b" 100644\n"
        b"--- a/f.txt\n"
        b"+++ b/f.txt\n"
        b"@@ -1,2 +1,2 @@\n"
        b" hello\n"
        b"-world\n"
        b"+monde\n")
    with pytest.raises(StoreRefused) as box:
        _tree_patch_id(gone, tree)
    assert box.value.code == "git_failed"
    link = (
        b"diff --git a/sub b/sub\n"
        b"index " + b"3" * 40 + b".." + b"4" * 40 + b" 160000\n"
        b"--- a/sub\n"
        b"+++ b/sub\n"
        b"@@ -1 +1 @@\n"
        b"-Subproject commit " + b"3" * 40 + b"\n"
        b"+Subproject commit " + b"4" * 40 + b"\n")
    mark = _tree_patch_id(link, tree)
    assert mark, "a gitlink's missing commit is uncounted, and an id stands"


def test_a_gitlink_section_exempts_only_itself(tmp_path):
    """A gitlink section's exemption stops at its own section: the flag the
    section's own lines lay on is taken back at the next ``diff --git ``
    line, and a text section that follows it in the same patch — its base
    blob one no repository holds — refuses, however near the gitlink stood
    (co-final-product-427-C1-2's scope part). One hand-read patch of a
    gitlink section and a text section, read through the real child of a
    real repository."""
    from vsdd.state.gate_evidence import _tree_patch_id

    tree, base, head = _story_world(tmp_path)
    link_then_text = (
        b"diff --git a/sub b/sub\n"
        b"index " + b"3" * 40 + b".." + b"4" * 40 + b" 160000\n"
        b"--- a/sub\n"
        b"+++ b/sub\n"
        b"@@ -1 +1 @@\n"
        b"-Subproject commit " + b"3" * 40 + b"\n"
        b"+Subproject commit " + b"4" * 40 + b"\n"
        b"diff --git a/f.txt b/f.txt\n"
        b"index " + b"1" * 40 + b".." + b"2" * 40 + b" 100644\n"
        b"--- a/f.txt\n"
        b"+++ b/f.txt\n"
        b"@@ -1,2 +1,2 @@\n"
        b" hello\n"
        b"-world\n"
        b"+monde\n")
    with pytest.raises(StoreRefused) as box:
        _tree_patch_id(link_then_text, tree)
    assert box.value.code == "git_failed"


def test_an_index_line_of_mode_100644_is_no_gitlink(tmp_path):
    """The index line's mode is read, never the substring: a text section
    whose old blob id happens to begin with ``160000`` and whose mode is
    ``100644`` is no gitlink, and its missing base blob refuses
    (co-final-product-427-C1-2's substring part). One hand-read patch,
    read through the real child of a real repository."""
    from vsdd.state.gate_evidence import _tree_patch_id

    tree, base, head = _story_world(tmp_path)
    disguised = (
        b"diff --git a/f.txt b/f.txt\n"
        b"index " + b"160000" + b"7" * 34 + b".." + b"8" * 40 + b" 100644\n"
        b"--- a/f.txt\n"
        b"+++ b/f.txt\n"
        b"@@ -1,2 +1,2 @@\n"
        b" hello\n"
        b"-world\n"
        b"+monde\n")
    with pytest.raises(StoreRefused) as box:
        _tree_patch_id(disguised, tree)
    assert box.value.code == "git_failed"


def test_the_five_gitlink_stories_answer_an_id(tmp_path):
    """Added, moved to another commit, turned into a file, a file turned
    into one and removed: every gitlink story answers an id, no story
    refused (co-final-product-369-r2-C1-1's missing rule). The section's
    own lines name the 160000 mode — the mode of a removed gitlink stands
    on ``deleted file mode 160000``, and its ``index`` line carries no mode
    at all (co-final-product-369-r2-C2-1) — so the exemption is read from
    the section, never a substring."""
    link_a = "0a2e4725454b8a9e34f1c44e15ba2b8cb4d7dd01"
    link_b = "cc9050ee7374aa9e34f1c44e15ba2b8cb4d7dd02"
    tree = _repo(tmp_path / "gitlinks", {"f.py": _PAY})
    _git(tree, "config", "user.name", "t")
    _git(tree, "config", "user.email", "t@t")

    def stage_commit(message: str) -> str:
        # no `add -A` here: it would drop a staged gitlink whose path the
        # worktree never holds
        _git(tree, "commit", "-qm", message)
        return _git(tree, "rev-parse", "HEAD")

    root = _git(tree, "rev-parse", "HEAD")
    # added: the index line's old side is all zeroes, nothing is read
    _git(tree, "update-index", "--add", "--cacheinfo", f"160000,{link_a},sub")
    added = stage_commit("the submodule added")
    id_added = _with_an_id(tree, root, added)
    # moved to another commit: the index line carries `160000`
    _git(tree, "update-index", "--add", "--cacheinfo", f"160000,{link_b},sub")
    moved = stage_commit("the submodule at another commit")
    id_moved = _with_an_id(tree, added, moved)
    assert id_moved != id_added, "two gitlink commits take two ids"
    # turned into a file: a `deleted file mode 160000` section and a
    # `new file mode 100644` one (git 2.43's answer, measured) — the flip
    # is staged in the index alone, a blob the worktree's sub/ need not hold
    (tree / "sub").mkdir()
    (tree / "sub" / "note.txt").write_text("a file now\n", encoding="utf-8")
    blob = _git(tree, "hash-object", "-w", "sub/note.txt")
    _git(tree, "update-index", "--force-remove", "sub")
    _git(tree, "update-index", "--add", "--cacheinfo", f"100644,{blob},sub")
    turned = stage_commit("the submodule turned into a file")
    id_turned = _with_an_id(tree, moved, turned)
    # a file turned into one: a `deleted file mode 100644` section and a
    # `new file mode 160000` one (git 2.43's answer, measured)
    _git(tree, "update-index", "--force-remove", "sub")
    _git(tree, "update-index", "--add", "--cacheinfo", f"160000,{link_a},sub")
    back = stage_commit("the file turned into a submodule")
    id_back = _with_an_id(tree, turned, back)
    assert id_back != id_turned, "the two directions take two ids"
    # removed: `deleted file mode 160000`, the index line modeless
    _git(tree, "update-index", "--force-remove", "sub")
    removed = stage_commit("the submodule removed")
    assert _with_an_id(tree, back, removed), "the removed gitlink answers an id"


def test_the_place_count_of_a_thousand_hunks_costs_one_index(tmp_path):
    """The cost of the count (co-final-product-369-r2-C1-2): the base
    file's lines are indexed once and a hunk's block compared only at the
    places of its first line — one call on 100,000 lines and 1,000 hunks
    beside the bytes hasher on the same diff, bounded at a small multiple.
    Measured 2026-12-09, best of two, git 2.43.0, the tree of the mark
    8d9dfb05: the count 0.28 s against the hasher's 0.032 s; the unindexed
    form the fix replaces measured 6.851 s on this shape (the finding's
    own measure)."""
    lines = [f"line {i:05d} of the great file\n".encode() for i in range(100_000)]
    tree = _repo(tmp_path / "wide", {"big.txt": b"".join(lines).decode()})
    _git(tree, "config", "user.name", "t")
    _git(tree, "config", "user.email", "t@t")
    base = _git(tree, "rev-parse", "HEAD")
    edited = b"".join(
        line if i % 100 else f"line {i:05d} of the great file EDITED\n".encode()
        for i, line in enumerate(lines))
    (tree / "big.txt").write_bytes(edited)
    head = _commit(tree, "a change of every hundredth line")
    from vsdd.gates.diffpatch import read_patch
    from vsdd.state.gate_evidence import (
        _PATCH_ID_BASE_ARGV,
        _PATCH_ID_TEXT_ARGV,
        _place_counts,
    )

    diff = read_patch(tree, _PATCH_ID_BASE_ARGV + (base, head),
                      _PATCH_ID_TEXT_ARGV + (base, head))

    def timed(call):
        best = None
        for _ in range(2):
            start = time.perf_counter()
            call()
            took = time.perf_counter() - start
            best = took if best is None else min(best, took)
        return best

    counts = _place_counts(diff, tree)
    assert len(counts) > 990, "the diff really carries the thousand hunks"
    best_place = timed(lambda: _place_counts(diff, tree))
    best_bytes = timed(lambda: patch_id_of(diff))
    assert best_place <= 30 * best_bytes + 0.5, (
        f"the count cost {best_place:.3f}s against the hasher's "
        f"{best_bytes:.4f}s")


def test_a_nul_line_replayed_onto_a_far_target_keeps_its_id(tmp_path):
    """The id's second reading carries ``--text`` (ORCH-2122): a text file
    whose ``binary`` attribute hides it behind git's one ``Binary files``
    line, and whose NUL byte sits past the reader's 8,000-byte window, so
    the store's own probe reads neither blob as binary and the ``--text``
    reading is what stands in the patch. The story changes one line of it,
    the target a line far away, and the replayed tree — the target's file
    with the story's line applied, the state a clean replay ends at —
    keeps the id; without the word the section is the one-line answer,
    whose blob ids a changed target moves, and the gate and the review are
    asked again."""
    lines = [f"pad line {i:04d}\n".encode() for i in range(2000)]
    lines[600] = b"deep\x00line in the pads\n"
    original = b"first line\nsecond line\nthird line\n" + b"".join(lines)
    tree = _repo(tmp_path / "nul", {"f.py": _PAY})
    _git(tree, "config", "user.name", "t")
    _git(tree, "config", "user.email", "t@t")
    (tree / "a.dat").write_bytes(original)
    (tree / ".gitattributes").write_bytes(b"*.dat binary\n")
    base = _commit(tree, "the NUL file at the base")
    (tree / "a.dat").write_bytes(original.replace(b"third line", b"THIRD line"))
    head = _commit(tree, "the story's line")
    id_before = patch_id(tree, base, head)
    # the target's far line, on its own branch
    _git(tree, "checkout", "-q", "-b", "tgt", base)
    (tree / "a.dat").write_bytes(original.replace(b"pad line 1000",
                                                  b"pad line 1000 EDIT"))
    target = _commit(tree, "the target's far line")
    _git(tree, "checkout", "-q", "master")
    # the replayed state: the story's line applied over the target's
    (tree / "a.dat").write_bytes(
        original.replace(b"pad line 1000", b"pad line 1000 EDIT")
        .replace(b"third line", b"THIRD line"))
    replayed = _commit(tree, "the story's line, replayed")
    id_after = patch_id(tree, target, replayed)
    assert id_after == id_before, \
        "the replay of a NUL line's file onto a far target keeps its id"
