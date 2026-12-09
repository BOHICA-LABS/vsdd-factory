"""The close-out round co-final-product-367 (ORCH-1679, with ORCH-1678):
the hub's joined release diff read through the one reader and the one text
rule.

``gates/hubgate.py::_member_diff`` composed the hub release answer's
``diff_patch`` with git's plain words (``git diff --src-prefix=a/<name>/
--dst-prefix=b/<name>/ <base> <sha>`` through ``state/gitrun.py::git``), so
git's attributes shaped what the release review reads. Measured on the
round's base (commit ac90f078, git 2.43.0) in five kept worlds, on both trees
of co-final-product-307 alike (``U/.check/co-final-product-307-report/``):
under a committed ``*.txt binary`` and under the member's
``.git/info/attributes`` the member's diff reads ``Binary files a/api/a.txt
and b/api/a.txt differ`` and none of the changed line; where a textconv
driver's view hides a case-only change the member's diff is empty — the
release review of a hub is handed a patch from which a member's change is
missing, while the member's own gates ran on the true tree. The mark reads
the member's diff through ``gates/diffpatch.py::read_patch`` — the two
prefixes in every argv form, git's own words and the ``--text
--no-textconv`` words — and turns the bytes into text with
``gates/diffpatch.py::patch_text``, the writers' one text rule.

Measured on the round's base (M-a, the text reader): a member's diff that is
no UTF-8 comes back as ``gitrun.git``'s surrogateescape decoding — the
``\\xe9`` byte as the lone surrogate ``\\udce9`` — and a git fault as
``None``; both are kept. Measured through the real commands (M-b, the pair's
patch id, point (3) of the ruling): two different changes a textconv view
hides whole (``apple`` -> ``Apple`` -> ``APPLE``, blobs ``4c479de``,
``05ceae9``, ``793b438``, a ``diff=casefold`` driver lowercasing both views)
each answer the empty id from ``state/gate_evidence.py::patch_id`` — and the
consumers all refuse an empty id: ``state/verdicts.py::_covers`` (the same
commit, or a non-empty patch id in common), ``delivery/governed.py::
_approved_for`` (an empty patch id answers nothing) and
``state/unit_outcome.py``'s ``if mark:``. Nothing is built on it in this
round: the id is measured, not changed, and no line of
``state/gate_evidence.py`` or of the delivery moves.
"""

from __future__ import annotations

import errno
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from vsdd.gates import hubgate
from vsdd.state import gitrun


def _git(tree, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(tree), *args], check=True,
                          capture_output=True, text=True)
    return done.stdout.strip()


def _commit_all(tree, message: str) -> str:
    _git(tree, "add", "-A")
    _git(tree, "-c", "user.name=t", "-c", "user.email=t@t",
         "commit", "-qm", message)
    return _git(tree, "rev-parse", "HEAD")


def _member_world(tmp_path, name: str):
    """A member repository of one, named as the hub names it; its stored
    bytes are its own (no end-of-line conversion at checkin)."""
    world = tmp_path / name
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    subprocess.run(["git", "-C", str(world), "config", "core.autocrlf",
                    "false"], check=True)
    return world


def _one(base: str, head: str) -> dict:
    """A member's measurement answer: passed, with the range named."""
    return {"ok": True, "passed": True, "sha": head, "failures": [],
            "repo": "api", "base": base, "metrics": {}, "findings": []}


def _blob(seed: int, size: int, nul_at: int = 0) -> bytes:
    """A pseudo-random blob of ``size`` bytes without a NUL byte, but for
    the one at ``nul_at`` — the probe's builder, so a world's bytes are the
    same on every tree."""
    import random

    r = random.Random(seed)
    body = bytearray(r.getrandbits(8) for _ in range(size))
    for i in range(len(body)):
        if body[i] == 0:
            body[i] = 1
    body[nul_at] = 0
    return bytes(body)


def _member_diff_of(site, one: dict) -> str:
    answer = hubgate.joined_release([site], [one], "the hub's head")
    return answer["diff_patch"]


def test_a_committed_binary_attribute_hides_no_member_line(tmp_path):
    """World a_txt_binary_committed: a committed ``*.txt binary`` in the
    member's own tree — the release review's patch shows the member's
    changed line, git's one ``Binary files`` line nowhere in it, where the
    base read ``Binary files a/api/a.txt and b/api/a.txt differ`` and none
    of the change."""
    world = _member_world(tmp_path, "api")
    (world / ".gitattributes").write_text("*.txt binary\n", encoding="utf-8")
    (world / "a.txt").write_text("one\ntwo\n", encoding="utf-8")
    base = _commit_all(world, "the seed")
    (world / "a.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    head = _commit_all(world, "the story")

    patch = _member_diff_of(SimpleNamespace(git=world), _one(base, head))

    assert "+three" in patch  # the member's change, in the release review
    assert "Binary files" not in patch
    assert "diff --git a/api/a.txt b/api/a.txt" in patch  # the member's prefixes


def test_info_attributes_hide_no_member_line(tmp_path):
    """World a_info: the attribute stands in the member's
    ``.git/info/attributes`` — no commit carries it — and the member's
    changed line stands in the release review's patch all the same."""
    world = _member_world(tmp_path, "api")
    (world / "a.txt").write_text("one\ntwo\n", encoding="utf-8")
    base = _commit_all(world, "the seed")
    (world / ".git" / "info").mkdir(parents=True, exist_ok=True)
    (world / ".git" / "info" / "attributes").write_text("*.txt binary\n",
                                                        encoding="utf-8")
    (world / "a.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    head = _commit_all(world, "the story")

    patch = _member_diff_of(SimpleNamespace(git=world), _one(base, head))

    assert "+three" in patch
    assert "Binary files" not in patch


def test_a_hiding_textconv_leaves_no_member_change_unreviewed(tmp_path):
    """World a_textconv_case: a driver in the member's own config whose
    view hides a case-only change — on the base the member's diff, and so
    the joined release patch, was EMPTY, the change invisible to the
    release review while the member's own gates ran on the true tree. The
    mark's joined patch holds the file's true lines."""
    world = _member_world(tmp_path, "api")
    lower = tmp_path / "lower.sh"
    lower.write_text("#!/bin/sh\ntr A-Z a-z <\"$1\"\n", encoding="utf-8")
    lower.chmod(0o755)
    (world / "a.txt").write_text("Apple\nBanana\n", encoding="utf-8")
    (world / ".gitattributes").write_text("a.txt diff=lower\n", encoding="utf-8")
    base = _commit_all(world, "the seed")
    _git(world, "config", "diff.lower.textconv", str(lower))
    (world / "a.txt").write_text("APPLE\nBanana\n", encoding="utf-8")
    head = _commit_all(world, "the story")

    patch = _member_diff_of(SimpleNamespace(git=world), _one(base, head))

    assert patch != ""  # the change is not folded away whole
    assert "-Apple" in patch and "+APPLE" in patch  # the true lines, not the view


def test_a_world_without_an_attribute_moves_not_a_byte(tmp_path):
    """The bound, on the worlds without an attribute: a text change and a
    true NUL file beside it answer word for word what the plain reading
    answered on the base — a text world the plain diff whole, a NUL file
    git's one ``Binary files`` line with no content beside it."""
    world = _member_world(tmp_path, "api")
    (world / "a.txt").write_text("one\ntwo\n", encoding="utf-8")
    (world / "icon.png").write_bytes(_blob(7, 10_240))
    base = _commit_all(world, "the seed")
    (world / "a.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    (world / "icon.png").write_bytes(_blob(8, 10_240))
    head = _commit_all(world, "the story")

    patch = _member_diff_of(SimpleNamespace(git=world), _one(base, head))

    plain = gitrun.git(world, "diff", "--src-prefix=a/api/",
                       "--dst-prefix=b/api/", base, head)
    assert patch == plain  # no attribute: not a byte moves
    assert "Binary files a/api/icon.png and b/api/icon.png differ" in patch
    assert "+three" in patch
    assert "\x00" not in patch  # and no NUL file's content stands in it


def test_a_members_diff_that_is_not_utf8_and_a_git_fault(tmp_path):
    """M-a, measured and kept: a member's diff that is no UTF-8 joins the
    release answer as ``gitrun.git``'s surrogateescape decoding gave it on
    the base, and a member whose diff cannot be read costs the patch
    nothing — ``None``, the base's answer."""
    world = _member_world(tmp_path, "api")
    (world / "legacy.txt").write_bytes(b"caf\xe9 du matin\n" * 4)
    base = _commit_all(world, "the seed")
    (world / "legacy.txt").write_bytes(b"caf\xe9 du soir\n" * 4)
    head = _commit_all(world, "the story")

    site = SimpleNamespace(git=world)
    patch = _member_diff_of(site, _one(base, head))
    expected = gitrun.git(world, "diff", "--src-prefix=a/api/",
                          "--dst-prefix=b/api/", base, head)
    assert "\udce9" in patch  # the byte came through the surrogateescape
    assert patch == expected  # and the text is the base's, byte for byte

    assert hubgate._member_diff(site, _one(base, "0" * 40), "api") is None
    answer = hubgate.joined_release([site], [_one(base, "0" * 40)],
                                    "the hub's head")
    assert answer["diff_patch"] == ""  # a fault answers "" in the join, as before


def test_the_hubs_patch_takes_the_writers_text_rule(tmp_path):
    """The one text rule: the hub's joined diff carries the text reader's
    own rule on the member's bytes — every ``\\r\\n`` and every lone
    ``\\r`` a ``\\n``, one final newline off — what ``gitrun.git``'s text
    read gives and what ``patch_text`` makes of the reader's bytes. On the
    base the joined patch held it only because the text reader's newline
    translation stood in; the reader's bytes themselves keep the carriage
    returns, and a writer that skips the rule hands them on."""
    world = _member_world(tmp_path, "api")
    (world / "win.txt").write_bytes(b"one\r\ntwo\r\n")
    base = _commit_all(world, "the seed")
    (world / "win.txt").write_bytes(b"one\r\ntwo\r\nthree\r\n")
    head = _commit_all(world, "the story")

    patch = _member_diff_of(SimpleNamespace(git=world), _one(base, head))
    raw = gitrun.git_bytes(world, "diff", "--src-prefix=a/api/",
                           "--dst-prefix=b/api/", base, head)
    plain = gitrun.git(world, "diff", "--src-prefix=a/api/",
                       "--dst-prefix=b/api/", base, head)
    assert b"\r\n" in raw  # the reader's bytes really hold a CRLF line
    assert "\r" not in patch  # the writers' rule translated every one away
    assert patch == plain  # the text reader's own rule, the one home, kept


def _crossing_counter(monkeypatch):
    """A stand-in ``gitrun.git_bytes`` that keeps the byte count of every
    ``--text`` reading it serves — the measure of what crosses the pipe."""
    counter = {"total": 0}
    real = gitrun.git_bytes

    def counting(tree, *args, **kwargs):
        out = real(tree, *args, **kwargs)
        if "--text" in args:
            counter["total"] += len(out)
        return out

    monkeypatch.setattr(gitrun, "git_bytes", counting)
    return counter


NUL_NAMES = ["été.bin", "terms and conditions.pdf", 'say "hi".bin']


def test_quoted_and_spaced_nul_names_stand_once_and_move_not_a_byte(
        monkeypatch, tmp_path):
    """C1-1, the path read: modified NUL-bearing files whose names git
    quotes (``été.bin`` under the default ``core.quotePath``; a name with
    a double quote, ``say "hi".bin``) or that holds `` and `` — beside a
    text change, no attribute anywhere. The patch stands once per file
    through the gate writer, the hand writer and the hub's joined diff —
    where the greedy split of the ``Binary files`` line read ``a/terms and
    conditions.pdf and b/terms`` for a path and folded a quoted name's
    escapes in, the pathspec excluded nothing and every such section
    stood twice (the base's 274 bytes as 443, two ``Binary files`` lines
    for one file) — and the ``--text`` capture stays under
    ``8 * NUL_PROBE_BYTES``."""
    from vsdd.gates.diffpatch import NUL_PROBE_BYTES, patch_text, write_patch
    from vsdd.state.handcommits import _write_patch

    world = _member_world(tmp_path, "api")
    (world / "a.txt").write_text("one\ntwo\n", encoding="utf-8")
    for number, name in enumerate(NUL_NAMES):
        (world / name).write_bytes(_blob(40 + number, 30_000))
    base = _commit_all(world, "the seed")
    (world / "a.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    for number, name in enumerate(NUL_NAMES):
        (world / name).write_bytes(_blob(45 + number, 30_000))
    head = _commit_all(world, "the story")

    site = SimpleNamespace(git=world)
    plain_raw = gitrun.git_bytes(world, "diff", "--no-color", "--no-ext-diff",
                                 base, head)
    expected = patch_text(plain_raw)
    counter = _crossing_counter(monkeypatch)

    data = write_patch(world, "probe", base, head, tree=world)
    got = Path(data).read_bytes()
    assert got == expected  # the base's bytes, one section per file
    assert got.count(b"diff --git ") == 4
    assert got.count(b"Binary files ") == 3  # one per NUL file, standing once

    hand = Path(_write_patch(world, head, "S-9.01")).read_bytes()
    # the hand writer, the same rule: its file carries the four head lines
    # (commit, author, date, subject) before the diff
    assert hand.split(b"\n", 4)[4] == expected + b"\n"

    patch = _member_diff_of(site, _one(base, head))
    hub_raw = gitrun.git_bytes(world, "diff", "--no-color", "--no-ext-diff",
                               "--src-prefix=a/api/", "--dst-prefix=b/api/",
                               base, head)
    assert patch == patch_text(hub_raw).decode("utf-8", "surrogateescape")
    assert patch.count("diff --git ") == 4
    assert patch.count("Binary files ") == 3

    assert counter["total"] < 8 * NUL_PROBE_BYTES


def test_the_excluded_section_stands_in_gits_order(monkeypatch, tmp_path):
    """C1-1, the place: a.txt under a hiding textconv, b.bin a NUL file,
    c.txt a text change. Git's own words carry b.bin and c.txt only, the
    ``--text`` reading carries a.txt where the filter hid it — and the
    excluded b.bin stands between them, before the first ``--text``
    section whose path git orders after its own: placed by the count of
    the sections paired before it, the mark answered b.bin, a.txt, c.txt
    where git answers a.txt, b.bin, c.txt."""
    world = _member_world(tmp_path, "api")
    lower = tmp_path / "lower.sh"
    lower.write_text("#!/bin/sh\ntr A-Z a-z <\"$1\"\n", encoding="utf-8")
    lower.chmod(0o755)
    (world / "a.txt").write_text("Apple\nBanana\n", encoding="utf-8")
    (world / ".gitattributes").write_text("a.txt diff=lower\n", encoding="utf-8")
    (world / "b.bin").write_bytes(_blob(50, 20_000))
    (world / "c.txt").write_text("one\ntwo\n", encoding="utf-8")
    base = _commit_all(world, "the seed")
    _git(world, "config", "diff.lower.textconv", str(lower))
    (world / "a.txt").write_text("APPLE\nBanana\n", encoding="utf-8")
    (world / "b.bin").write_bytes(_blob(51, 20_000))
    (world / "c.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    head = _commit_all(world, "the story")

    _crossing_counter(monkeypatch)
    patch = _member_diff_of(SimpleNamespace(git=world), _one(base, head))

    at_a = patch.index("diff --git a/api/a.txt")
    at_b = patch.index("Binary files a/api/b.bin")
    at_c = patch.index("diff --git a/api/c.txt")
    assert at_a < at_b < at_c  # git's own order
    assert "-Apple" in patch and "+APPLE" in patch  # the filter's hidden lines
    assert "\x00" not in patch  # no NUL file's content folded in


def test_a_pathspec_that_excludes_nothing_adds_no_second_section(
        monkeypatch, tmp_path):
    """C1-1, the pairing: a modified NUL file beside a text change, the
    ``--text`` reading asked with every path again (a pathspec that
    excludes nothing — here by a stand-in on the exclusion, as the quoted
    and spaced names did when their paths were misread), and the further
    ``--no-textconv`` reading answering nothing, so the pairing is the
    one door: the ``--text`` section whose header equals the excluded
    section's pairs with it, which stands once — the read is paid and no
    second section stands, where the pairing dropped leaves the fold
    unpaired and the release answer empty."""
    from vsdd.gates import diffpatch

    world = _member_world(tmp_path, "api")
    (world / "a.txt").write_text("one\ntwo\n", encoding="utf-8")
    (world / "b.bin").write_bytes(_blob(52, 20_000))
    base = _commit_all(world, "the seed")
    (world / "a.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    (world / "b.bin").write_bytes(_blob(53, 20_000))
    head = _commit_all(world, "the story")

    monkeypatch.setattr(diffpatch, "_without_binary_paths",
                        lambda text_argv, sections: tuple(text_argv))
    real = gitrun.git_bytes

    def dispatched(tree, *args, **kwargs):
        if "--text" in args:
            return real(tree, *args, **kwargs)  # the fold, asked with every path
        if "--no-textconv" in args:
            return b""  # the further reading answers nothing at all
        return real(tree, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git_bytes", dispatched)

    patch = _member_diff_of(SimpleNamespace(git=world), _one(base, head))

    assert patch.count("Binary files ") == 1  # the excluded one, standing once
    assert "\x00" not in patch
    assert "+three" in patch


def test_a_members_non_utf8_crlf_diff_keeps_gits_carriage_returns(tmp_path):
    """C1-3, recorded and pinned: a member's diff that is no UTF-8 and
    holds CRLF lines keeps git's carriage returns — the reader's bytes do,
    and the writers' text rule keeps them where the diff does not decode
    as UTF-8 (patch_text's raw branch), where the base's text read
    translated every one away (190 characters without a CR, the mark's
    194 with). The surrogateescape decoding is what it was."""
    world = _member_world(tmp_path, "api")
    (world / "legacy.txt").write_bytes(b"caf\xe9 du matin\r\n" * 4)
    base = _commit_all(world, "the seed")
    (world / "legacy.txt").write_bytes(b"caf\xe9 du soir\r\n" * 4)
    head = _commit_all(world, "the story")

    patch = _member_diff_of(SimpleNamespace(git=world), _one(base, head))

    assert "\udce9" in patch  # the byte as the lone surrogate, as before
    assert "\r\n" in patch  # git's carriage returns kept
    raw = gitrun.git_bytes(world, "diff", "--src-prefix=a/api/",
                           "--dst-prefix=b/api/", base, head)
    assert patch == raw[:-1].decode("utf-8", "surrogateescape")


def test_a_disagreeing_member_reading_costs_the_patch_not_the_union(monkeypatch):
    """C1-3: :func:`gates.diffpatch.read_patch` raises
    :exc:`ValueError` where its readings disagree, and the hub's rule is
    that one member's unreadable diff costs the patch, never the union of
    the metrics — ``_member_diff`` answers ``None`` for it as for a git
    fault, and the joined release answer keeps the metrics' union with
    ``diff_patch`` ``""``, where the uncaught error emptied the whole
    answer."""
    plain = (b"diff --git a/g b/g\nindex 5555555..6666666 100644\n"
             b"--- a/g\n+++ b/g\n@@ -1 +1 @@\n-old\n+new\n")
    forced = (b"diff --git a/f b/f\nindex 3333333..4444444 100644\n"
              b"raw\x00\n")

    def dispatched(tree, *args):
        if "--text" in args:
            return forced
        if "--no-textconv" in args:
            return b""  # the further reading answers nothing at all
        return plain

    def blobish(oid: str):
        return b"\x00" if oid[:1] == "3" else b"text"

    monkeypatch.setattr(gitrun, "git_bytes", dispatched)
    from vsdd.state import gitrun as _gitrun_module
    child, _opened = _batch_serving(blobish)
    monkeypatch.setattr(_gitrun_module, "cat_file_batch", child)

    site = SimpleNamespace(git="a tree")
    one = {"ok": True, "passed": True, "sha": "the head", "failures": [],
           "repo": "api", "base": "the base", "findings": [],
           "metrics": {"required": ["alpha"], "needs": {"beta": True}}}

    answer = hubgate.joined_release([site], [one], "the hub's head")

    assert answer["diff_patch"] == ""  # the patch is what the fault costs
    assert answer["metrics"]["required"] == ["alpha"]  # the union is kept
    assert answer["metrics"]["needs"] == {"beta": True}


def _batch_serving(answer):
    """A stand-in ``gitrun.cat_file_batch`` opener whose every blob query
    is answered with ``answer(oid)`` — the shape of the 307 round's
    ``_batch_serves``, local so this file plants no cross-file state."""
    class Child:
        def __init__(self, serve):
            self.serve = serve
            self.oid = ""
            self.body = b""
            self.missing = False
            self.mark = 0

        def write(self, data):
            self.oid = data.decode("ascii", "replace").strip()

        def flush(self):
            pass

        def close(self):
            body = self.serve(self.oid)
            self.missing = body is None
            self.body = b"" if body is None else body

        def readline(self):
            if self.missing:
                return self.oid.encode("ascii") + b" missing\n"
            return (self.oid.encode("ascii") + b" blob "
                    + str(len(self.body)).encode() + b"\n")

        def read(self, n=-1):
            rest = self.body[self.mark:]
            take = rest if n < 0 else rest[:n]
            self.mark += len(take)
            return take

        def wait(self):
            return 0

        stdin = property(lambda self: self)
        stdout = property(lambda self: self)

    opened = []

    def open_child(tree):
        child = Child(answer)
        opened.append(child)
        return child

    return open_child, opened


def _bases_patch(world, base: str, head: str, hub: bool = False) -> bytes:
    """The base's patch bytes for the range — git's own words for the
    range, the writers' text rule applied — with the member's prefixes
    where the hub's joined diff is the measure."""
    from vsdd.gates.diffpatch import patch_text

    argv = ["diff", "--no-color", "--no-ext-diff"]
    if hub:
        argv += ["--src-prefix=a/api/", "--dst-prefix=b/api/"]
    return patch_text(gitrun.git_bytes(world, *argv, base, head))


def _submodule_world(tmp_path, seed: int):
    """The world c_submodule_diff_binary of the 307 report's probe: a
    submodule whose own store holds the changed NUL file, the
    repository's own ``diff.submodule=diff``, no attribute anywhere."""
    world = _member_world(tmp_path, "api")
    sub = world / "sub"
    sub.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(sub)], check=True)
    (sub / "x.bin").write_bytes(_blob(seed, 3_000))
    _commit_all(sub, "the sub's seed")
    _git(world, "config", "diff.submodule", "diff")
    base = _commit_all(world, "the seed")
    (sub / "x.bin").write_bytes(_blob(seed + 1, 3_000))
    _commit_all(sub, "the sub's story")
    (world / "a.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    head = _commit_all(world, "the story")
    return world, base, head


def test_a_submodules_own_binary_keeps_the_bases_bytes(tmp_path):
    """ORCH-1922 (T2, N2): a submodule whose own store holds the changed
    NUL file, ``diff.submodule=diff`` in the repository's own config, no
    attribute — the gitlink's section is one ``Binary files`` line whose
    ``index`` line names blobs of the submodule's store, which the
    repository's cat-file answers ``missing`` for. At the exclusion's own
    seat that answer means *not excluded*: the ``--text`` reading is asked
    for the path as the base asked it and the pairing decides as on the
    base, where `since` raised ``git cat-file: object ... not found``
    where the base wrote — the hub's joined patch empty, every member's
    diff dropped, the gate's evidence unwritable. The base's bytes through
    the gate writer, the hand writer's parent branch and the hub."""
    from vsdd.gates.diffpatch import write_patch
    from vsdd.state.handcommits import _write_patch

    world, base, head = _submodule_world(tmp_path, 70)

    data = Path(write_patch(world, "probe", base, head, tree=world)).read_bytes()
    assert data == _bases_patch(world, base, head)
    assert b"Binary files a/sub/x.bin and b/sub/x.bin differ" in data

    parent = _git(world, "rev-parse", "HEAD~1")
    hand = Path(_write_patch(world, head, "S-9.01")).read_bytes()
    assert hand.split(b"\n", 4)[4] == _bases_patch(world, parent, head) + b"\n"

    patch = _member_diff_of(SimpleNamespace(git=world), _one(base, head))
    assert patch == _bases_patch(world, base, head, hub=True).decode(
        "utf-8", "surrogateescape")
    assert "Binary files a/api/sub/x.bin and b/api/sub/x.bin differ" in patch


def _order_world(tmp_path, name: str, orderfile: bool, rename: bool,
                 symlink: bool, cr: bool):
    """An order world: a changed NUL file beside changed text files, the
    order git answers theirs and `since` answered by the printed paths."""
    world = _member_world(tmp_path, name)
    (world / "a.bin").write_bytes(_blob(72, 20_000))
    (world / "z.txt").write_text("one\ntwo\n", encoding="utf-8")
    if rename:
        (world / "été.txt").write_text("the text\n", encoding="utf-8")
    if symlink:
        (world / "typ.bin").write_bytes(_blob(74, 3_000))
    if cr:
        (world / "w\r.txt").write_bytes(b"one\ntwo\n")
    base = _commit_all(world, "the seed")
    if orderfile:
        order = tmp_path / ("order-" + name)
        order.write_text("z.txt\na.bin\n", encoding="utf-8")
        _git(world, "config", "diff.orderFile", str(order))
    return world, base


def _the_order_is_gits_own(tmp_path, orderfile: bool, rename: bool,
                           symlink: bool, cr: bool) -> None:
    """The three writers answer the base's bytes for one order world: the
    order is git's own, read once from one ``git diff --raw -z`` of the
    range, never taken from the paths the headers print."""
    from vsdd.gates.diffpatch import write_patch
    from vsdd.state.handcommits import _write_patch

    world, base = _order_world(tmp_path, "api", orderfile, rename, symlink,
                               cr)
    if rename:
        _git(world, "mv", "été.txt", "e.txt")
    if symlink:
        _git(world, "rm", "-q", "typ.bin")
        (world / "typ.bin").symlink_to("somewhere.typ")
    (world / "a.bin").write_bytes(_blob(73, 20_000))
    (world / "z.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    if cr:
        (world / "w\r.txt").write_bytes(b"one\ntwo\nthree\n")
    head = _commit_all(world, "the story")

    data = Path(write_patch(world, "probe", base, head, tree=world)).read_bytes()
    assert data == _bases_patch(world, base, head)

    parent = _git(world, "rev-parse", "HEAD~1")
    hand = Path(_write_patch(world, head, "S-9.01")).read_bytes()
    assert hand.split(b"\n", 4)[4] == _bases_patch(world, parent, head) + b"\n"

    patch = _member_diff_of(SimpleNamespace(git=world), _one(base, head))
    assert patch == _bases_patch(world, base, head, hub=True).decode(
        "utf-8", "surrogateescape")
    if symlink:
        assert patch.index("typ.bin") < patch.index("z.txt")
        assert patch.count("deleted file mode") == 1


def test_diff_order_file_keeps_gits_order(tmp_path):
    """C1-1 (T1, N1), the order file: ``diff.orderFile`` names z.txt first
    beside a modified NUL a.bin — the mark answered a.bin, z.txt, its
    places compared by the paths the headers printed, where git answers
    z.txt first. The order is git's own, and the base's bytes stand
    through the gate writer, the hand writer's parent branch and the
    hub."""
    _the_order_is_gits_own(tmp_path, orderfile=True,
                           rename=False, symlink=False, cr=False)


def test_a_quoted_rename_keeps_gits_order(tmp_path):
    """C1-1 (T1, N1), the rename: ``été.txt`` renamed to ``e.txt`` beside a
    modified NUL a.bin and z.txt — the rename's mixed quoted and unquoted
    header parsed to no path, so the mark compared an empty word and
    answered rename, a.bin, z.txt where git answers a.bin, rename, z.txt.
    The order is git's own, and the base's bytes stand through the three
    writers."""
    _the_order_is_gits_own(tmp_path, orderfile=False,
                           rename=True, symlink=False, cr=False)


def test_a_nul_file_replaced_by_a_symlink_keeps_gits_order(tmp_path):
    """C1-1 (T1, N1), the replacement: a NUL typ.bin replaced by a symlink
    beside z.txt — the deleted section excluded and the symlink's plain
    section surplus, both put behind the text neighbour by the printed
    paths, where git answers del, symlink, z.txt. The order is git's own,
    and the base's bytes stand through the three writers."""
    _the_order_is_gits_own(tmp_path, orderfile=False,
                           rename=False, symlink=True, cr=False)


def test_a_name_holding_a_carriage_return_keeps_gits_order(tmp_path):
    """C1-1 (T1, N1), the byte read: a changed NUL file beside a changed
    text file whose name holds a carriage return — the ``--raw -z``
    listing is read through the bytes reader and split on NUL as bytes,
    where the text reader's folding would answer one order on this tree
    and another on the joined tree. The base's bytes stand through the
    three writers."""
    _the_order_is_gits_own(tmp_path, orderfile=False,
                           rename=False, symlink=False, cr=True)


def test_the_equal_sides_rule_names_the_folders_path(tmp_path):
    """C1-1 (T6): a modified NUL file ``x b/y.bin`` beside a text change of
    a top-level ``y.bin`` under a committed ``y.bin binary`` — the
    unquoted header's split is git's equal-sides rule, whose loss leaves
    the rfind fallback answering the top-level name: ``y.bin`` is excluded
    where its ``--text`` fold should stand, and the patch holds two
    ``Binary files`` lines and no ``+two`` (209 bytes) where the base's
    217 carry the changed line. The base's bytes through the gate writer,
    the hand writer's parent branch and the hub."""
    from vsdd.gates.diffpatch import write_patch
    from vsdd.state.handcommits import _write_patch

    world = _member_world(tmp_path, "api")
    folder = world / "x b"
    folder.mkdir()
    (folder / "y.bin").write_bytes(_blob(75, 20_000))
    (world / "y.bin").write_text("one\n", encoding="utf-8")
    (world / ".gitattributes").write_text("y.bin binary\n", encoding="utf-8")
    base = _commit_all(world, "the seed")
    (folder / "y.bin").write_bytes(_blob(76, 20_000))
    (world / "y.bin").write_text("one\ntwo\n", encoding="utf-8")
    head = _commit_all(world, "the story")

    data = Path(write_patch(world, "probe", base, head, tree=world)).read_bytes()
    # the base's bytes, assembled the way the base's writer read them: the
    # NUL file keeps git's own words, the attribute-blinded neighbour its
    # true --text lines, the writers' one text rule over the whole
    from vsdd.gates.diffpatch import _sections, patch_text

    def assembled(*extra):
        plain_secs = _sections(gitrun.git_bytes(
            world, "diff", "--no-color", "--no-ext-diff", *extra, base, head))[1]
        text_secs = _sections(gitrun.git_bytes(
            world, "diff", "--no-color", "--no-ext-diff", "--text",
            "--no-textconv", *extra, base, head))[1]
        return patch_text(plain_secs[0] + text_secs[1])

    expected = assembled()

    assert data == expected
    assert b"+two" in data
    assert data.count(b"Binary files ") == 1

    hand = Path(_write_patch(world, head, "S-9.01")).read_bytes()
    assert hand.split(b"\n", 4)[4] == expected + b"\n"

    patch = _member_diff_of(SimpleNamespace(git=world), _one(base, head))
    assert patch == assembled("--src-prefix=a/api/",
                              "--dst-prefix=b/api/").decode(
        "utf-8", "surrogateescape")
    assert "+two" in patch


def _one_point_two_thousand_oneliners(prefix: bytes, count: int = 1_200):
    """``count`` one-line binary sections of long paths, and the plain
    reading they stand in."""
    sections = []
    for number in range(count):
        name = "%s%05d-%s.bin" % (prefix.decode(), number, "x" * 88)
        sections.append(
            ("diff --git a/%(n)s b/%(n)s\nindex 1111111..2222222 100644\n"
             "Binary files a/%(n)s and b/%(n)s differ\n" % {"n": name})
            .encode())
    return sections


def test_the_blob_probes_cost_two_children_a_call(monkeypatch):
    """ORCH-1924 (T8, N5): 1,200 changed binary paths — the blobs' sizes by
    one ``git cat-file --batch-check`` child and the small blobs through
    one ``--batch`` child a call, a child of its own only for a blob above
    :data:`BATCH_HEAD_BYTES`, where the reader started a cat-file child a
    blob (about 4 ms a path; the hub's member diff 4.7 s). A counted
    stand-in on the two openers: a handful of children start, and the
    patch is the readings' own."""
    from vsdd.gates import diffpatch

    opened = {"check": 0, "batch": 0}

    class Child:
        def __init__(self, kind):
            opened[kind] += 1
            self.oid = ""

        def write(self, data):
            self.oid = data.decode("ascii").strip()

        def flush(self):
            pass

        def close(self):
            pass

        def readline(self):
            return ("%s blob 4\n" % self.oid).encode()

        def read(self, n=-1):
            return b"\x00ab\n"[:n]

        def wait(self):
            return 0

        stdin = property(lambda self: self)
        stdout = property(lambda self: self)

    def batch_check(tree):
        return Child("check")

    def batch(tree):
        return Child("batch")

    monkeypatch.setattr(diffpatch, "_batch_check_child", batch_check)
    monkeypatch.setattr(gitrun, "cat_file_batch", batch)
    sections = _one_point_two_thousand_oneliners(b"f", 1_200)
    plain = b"".join(sections)
    monkeypatch.setattr(gitrun, "git_bytes", lambda tree, *args, **kw: plain)

    merged = diffpatch.read_patch(
        "tree", ("diff", "--no-color", "--no-ext-diff", "a", "b"),
        ("diff", "--no-color", "--no-ext-diff", "--text", "--no-textconv",
         "a", "b"))

    assert opened["check"] == 1  # one batch-check child a call
    assert opened["batch"] == 1  # one --batch child for the small blobs
    assert merged == plain  # the sections stand as git's own words


def test_the_pathspecs_stop_at_the_argument_bound(monkeypatch):
    """ORCH-1923 (T3, N3): 22,000 changed NUL files — the pathspecs the
    exclusion names stop while their bytes fit
    :data:`PATHSPEC_ARGV_BYTES`, each with its terminator and a pointer's
    eight, where naming every path ended the writers and the hub by
    ``OSError: [Errno 7] Argument list too long: 'git'``, no
    :class:`state.gitrun.GitError` any caller wrapped. A counting stand-in
    on the runner keeps the --text call's argv under the bound, and the
    sections beyond it are read as on the base."""
    from vsdd.gates import diffpatch

    sections = _one_point_two_thousand_oneliners(b"f", 22_000)
    plain = b"".join(sections)
    measured = []

    def counting(tree, *args, **kwargs):
        measured.append(args)
        return plain

    monkeypatch.setattr(gitrun, "git_bytes", counting)

    class Child:
        def __init__(self, kind):
            self.kind = kind
            self.oid = ""

        def write(self, data):
            self.oid = data.decode("ascii").strip()

        def flush(self):
            pass

        def close(self):
            pass

        def readline(self):
            return ("%s blob 4\n" % self.oid).encode()

        def read(self, n=-1):
            return b"\x00ab\n"[:n]

        def wait(self):
            return 0

        stdin = property(lambda self: self)
        stdout = property(lambda self: self)

    monkeypatch.setattr(diffpatch, "_batch_check_child", Child)
    monkeypatch.setattr(gitrun, "cat_file_batch", Child)

    merged = diffpatch.read_patch(
        "tree", ("diff", "--no-color", "--no-ext-diff", "a", "b"),
        ("diff", "--no-color", "--no-ext-diff", "--text", "--no-textconv",
         "a", "b"))

    assert merged == plain  # the sections beyond the bound read as on the base
    assert measured, "the --text reading was asked"
    the_argv = measured[-1]
    after = the_argv[the_argv.index("--") + 1:]
    weighed = sum(len(str(one).encode("utf-8", "surrogateescape")) + 1 + 8
                  for one in after)
    assert weighed <= 262_144  # the absolute bound, not the module's constant
    assert weighed <= diffpatch.PATHSPEC_ARGV_BYTES
    assert diffpatch.PATHSPEC_ARGV_BYTES <= 262_144  # the constant is held


def test_the_pathspecs_at_the_bounds_edge_answer_the_bases_bytes(
        monkeypatch, tmp_path):
    """ORCH-1923 (T3, N3), the real world at the bound's edge: 1,800
    changed NUL files whose pathspecs almost fill
    :data:`PATHSPEC_ARGV_BYTES` — the exclusion names every one, the spawn
    stays under the system's argument limit, and the base's bytes stand."""
    from vsdd.gates import diffpatch
    from vsdd.gates.diffpatch import write_patch

    world = _member_world(tmp_path, "api")
    for number in range(1_800):
        name = "folder-%04d-%s.bin" % (number, "x" * 88)
        (world / name).write_bytes(_blob(80 + number % 40, 64))
    (world / "a.txt").write_text("one\ntwo\n", encoding="utf-8")
    base = _commit_all(world, "the seed")
    for number in range(1_800):
        name = "folder-%04d-%s.bin" % (number, "x" * 88)
        (world / name).write_bytes(_blob(90 + number % 40, 64))
    (world / "a.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    head = _commit_all(world, "the story")

    measured = []
    real = gitrun.git_bytes

    def weighing(tree, *args, **kwargs):
        if "--text" in args:
            measured.append(args)
        return real(tree, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git_bytes", weighing)

    data = Path(write_patch(world, "probe", base, head, tree=world)).read_bytes()

    assert data == _bases_patch(world, base, head)
    assert data.count(b"Binary files ") == 1_800
    assert b"\x00" not in data
    assert measured
    the_argv = measured[-1]
    after = the_argv[the_argv.index("--") + 1:]
    weighed = sum(len(str(one).encode("utf-8", "surrogateescape")) + 1 + 8
                  for one in after)
    assert weighed <= diffpatch.PATHSPEC_ARGV_BYTES
    assert len(after) == 1_800  # every path named, the bound unfilled


def test_round_369s_argv_forms_read_the_order_worlds(tmp_path):
    """co-final-product-367-r2-C1-1: round co-final-product-369's argv
    forms — the range argv opens with ``-c key=value`` configuration
    words — through :func:`read_patch`: the order reading keeps every
    configuration word ahead of the subcommand word and puts ``--raw -z``
    after it, where the mark's ``git -c --raw -z ...`` raised
    :class:`state.gitrun.GitError` in every world that leaves a free
    excluded section. A changed NUL file beside a text change, the
    ``diff.orderFile`` world and the NUL-replaced-by-symlink world each
    answer git's own words for the range."""
    from vsdd.gates.diffpatch import read_patch

    words = ("diff", "--no-color", "--no-ext-diff", "--no-renames",
             "--full-index", "--unified=3", "--diff-algorithm=myers",
             "--indent-heuristic", "--inter-hunk-context=0",
             "--src-prefix=a/", "--dst-prefix=b/", "--no-textconv")

    def configured(orderfile):
        config = ("-c", "core.quotePath=true",
                  "-c", "diff.suppressBlankEmpty=false",
                  "-c", "diff.submodule=short",
                  "-c", "diff.orderFile=" + str(orderfile))
        return config

    # a changed NUL file beside a text change
    world = _member_world(tmp_path, "api-369")
    (world / "a.bin").write_bytes(_blob(72, 20_000))
    (world / "z.txt").write_text("one\ntwo\n", encoding="utf-8")
    base = _commit_all(world, "the seed")
    (world / "a.bin").write_bytes(_blob(73, 20_000))
    (world / "z.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    head = _commit_all(world, "the story")
    base_argv = configured("/dev/null") + words + (base, head)
    raw = read_patch(world, base_argv, base_argv + ("--text",))
    assert raw == gitrun.git_bytes(world, *base_argv)  # git's own words
    assert b"Binary files a/a.bin and b/a.bin differ" in raw
    assert b"\x00" not in raw

    # the diff.orderFile world, the order file live in the -c words
    world = _member_world(tmp_path, "api-369-order")
    order = tmp_path / "order-369"
    order.write_text("z.txt\na.bin\n", encoding="utf-8")
    (world / "a.bin").write_bytes(_blob(74, 20_000))
    (world / "z.txt").write_text("one\ntwo\n", encoding="utf-8")
    base = _commit_all(world, "the seed")
    (world / "a.bin").write_bytes(_blob(75, 20_000))
    (world / "z.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    head = _commit_all(world, "the story")
    base_argv = configured(order) + words + (base, head)
    raw = read_patch(world, base_argv, base_argv + ("--text",))
    assert raw == gitrun.git_bytes(world, *base_argv)
    assert raw.index(b"diff --git a/z.txt") < raw.index(b"Binary files ")

    # the NUL file replaced by a symlink
    world = _member_world(tmp_path, "api-369-symlink")
    (world / "typ.bin").write_bytes(_blob(76, 3_000))
    (world / "z.txt").write_text("one\ntwo\n", encoding="utf-8")
    base = _commit_all(world, "the seed")
    (world / "typ.bin").unlink()
    (world / "typ.bin").symlink_to("somewhere.typ")
    (world / "z.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    head = _commit_all(world, "the story")
    base_argv = configured("/dev/null") + words + (base, head)
    raw = read_patch(world, base_argv, base_argv + ("--text",))
    assert raw == gitrun.git_bytes(world, *base_argv)
    assert b"deleted file mode 100644" in raw  # the NUL file's own section
    assert b"+somewhere.typ" in raw


def test_a_symlink_replaced_by_a_nul_file_keeps_gits_order(tmp_path):
    """co-final-product-367-C1-1, the reverse replacement: ``typ.bin`` a
    symlink in the seed and a 3,000-byte NUL file in the story, beside
    ``z.txt`` — git's own reading answers ``deleted file mode 120000``
    then ``new file mode 100644``, the new-file section excluded by its
    pathspec and the deleted section surplus, and the pair stands in the
    plain reading's own order (the free excluded section stood before the
    surplus plain section whatever the plain reading's order was). Alone
    and with ``a.txt`` changed before it: the base's bytes through the
    gate writer, the hand writer's parent branch and the hub."""
    from vsdd.gates.diffpatch import write_patch
    from vsdd.state.handcommits import _write_patch

    for with_a in (False, True):
        world = _member_world(tmp_path, "api-sym-%d" % with_a)
        (world / "typ.bin").symlink_to("somewhere.typ")
        if with_a:
            (world / "a.txt").write_text("one\ntwo\n", encoding="utf-8")
        (world / "z.txt").write_text("one\ntwo\n", encoding="utf-8")
        base = _commit_all(world, "the seed")
        (world / "typ.bin").unlink()
        (world / "typ.bin").write_bytes(_blob(78, 3_000))
        if with_a:
            (world / "a.txt").write_text("one\ntwo\nthree\n",
                                         encoding="utf-8")
        (world / "z.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
        head = _commit_all(world, "the story")

        data = Path(write_patch(world, "probe", base, head,
                                tree=world)).read_bytes()
        assert data == _bases_patch(world, base, head)
        deleted = data.index(b"deleted file mode 120000")
        added = data.index(b"new file mode 100644")
        assert deleted < added  # the plain reading's own order

        parent = _git(world, "rev-parse", "HEAD~1")
        hand = Path(_write_patch(world, head, "S-9.01")).read_bytes()
        assert hand.split(b"\n", 4)[4] == _bases_patch(
            world, parent, head) + b"\n"

        patch = _member_diff_of(SimpleNamespace(git=world), _one(base, head))
        assert patch == _bases_patch(world, base, head, hub=True).decode(
            "utf-8", "surrogateescape")
        assert patch.index("deleted file mode 120000") < patch.index(
            "new file mode 100644")


def test_a_renamed_file_beside_a_nul_file_keeps_gits_order(tmp_path):
    """co-final-product-367-C1-1, the rename's place: ``b.txt`` renamed to
    ``c.txt`` beside a changed NUL ``m.bin`` and ``z.txt`` — the excluded
    ``m.bin`` stands between the rename and ``z.txt``, as git orders them
    (the free section took its place by the plain reading's pairing, not
    by the listing's key for a rename), the base's bytes through the gate
    writer, the hand writer's parent branch and the hub; and the listing
    keys the rename by its destination, which the plain pairing rests on
    where a hidden file needs the listing."""
    from vsdd.gates.diffpatch import _raw_order, write_patch
    from vsdd.state.handcommits import _write_patch

    world = _member_world(tmp_path, "api-rename")
    (world / "b.txt").write_text("one\ntwo\n", encoding="utf-8")
    (world / "m.bin").write_bytes(_blob(80, 20_000))
    (world / "z.txt").write_text("one\ntwo\n", encoding="utf-8")
    base = _commit_all(world, "the seed")
    _git(world, "mv", "b.txt", "c.txt")
    (world / "c.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    (world / "m.bin").write_bytes(_blob(81, 20_000))
    (world / "z.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    head = _commit_all(world, "the story")

    order = _raw_order(world, ("diff", "--no-color", "--no-ext-diff",
                               base, head))
    assert order[b"c.txt"] == 0  # the destination names the section
    assert b"b.txt" not in order

    data = Path(write_patch(world, "probe", base, head,
                            tree=world)).read_bytes()
    assert data == _bases_patch(world, base, head)
    assert data.index(b"diff --git a/b.txt b/c.txt") < data.index(
        b"Binary files ")

    parent = _git(world, "rev-parse", "HEAD~1")
    hand = Path(_write_patch(world, head, "S-9.01")).read_bytes()
    assert hand.split(b"\n", 4)[4] == _bases_patch(world, parent, head) + b"\n"

    patch = _member_diff_of(SimpleNamespace(git=world), _one(base, head))
    assert patch == _bases_patch(world, base, head, hub=True).decode(
        "utf-8", "surrogateescape")


def test_a_quoted_renamed_file_keeps_gits_order(tmp_path):
    """co-final-product-367-r2-C1-2: the mixed quoted and unquoted rename
    header (``diff --git "a/\\303\\251t\\303\\251.txt" b/0.txt``) —
    ``_printed_path`` answers nothing for it, and a ``--text`` section
    keyed through the printed paths lost its place, so the free excluded
    NUL file ``a.bin`` stood before the rename where git answers rename,
    ``a.bin``, ``z.txt``. The ``--text`` section takes the place of the
    plain section it pairs with by header line, no header parsed: the
    base's bytes through the gate writer, the hand writer's parent branch
    and the hub, with and without the renamed file's own content
    change."""
    from vsdd.gates.diffpatch import write_patch
    from vsdd.state.handcommits import _write_patch

    for changed in (False, True):
        world = _member_world(tmp_path, "api-quoteren-%d" % changed)
        (world / "été.txt").write_text("the text\n", encoding="utf-8")
        (world / "a.bin").write_bytes(_blob(82, 20_000))
        (world / "z.txt").write_text("one\ntwo\n", encoding="utf-8")
        base = _commit_all(world, "the seed")
        _git(world, "mv", "été.txt", "0.txt")
        if changed:
            (world / "0.txt").write_text("the other text\n", encoding="utf-8")
        (world / "a.bin").write_bytes(_blob(83, 20_000))
        (world / "z.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
        head = _commit_all(world, "the story")

        data = Path(write_patch(world, "probe", base, head,
                                tree=world)).read_bytes()
        assert data == _bases_patch(world, base, head)
        assert data.index(b"diff --git ") < data.index(b"Binary files ")

        parent = _git(world, "rev-parse", "HEAD~1")
        hand = Path(_write_patch(world, head, "S-9.01")).read_bytes()
        assert hand.split(b"\n", 4)[4] == _bases_patch(
            world, parent, head) + b"\n"

        patch = _member_diff_of(SimpleNamespace(git=world), _one(base, head))
        assert patch == _bases_patch(world, base, head, hub=True).decode(
            "utf-8", "surrogateescape")


def test_a_start_fault_of_a_git_child_leaves_the_reader_a_git_error(
        monkeypatch):
    """ORCH-1923 (N3), the start fault: a git child the system cannot
    start — ``OSError: [Errno 7] Argument list too long`` raised where
    ``state.gitrun._run`` calls ``subprocess.run`` — leaves
    :func:`read_patch` as the module's own
    :class:`state.gitrun.GitError`, which every caller already wraps, and
    the hub's ``_member_diff`` answers ``None`` for it, where the
    unwrapped ``OSError`` ended the writers and the hub gate by a
    traceback."""
    from vsdd.gates.diffpatch import read_patch

    def refuse(*args, **kwargs):
        raise OSError(errno.E2BIG, "Argument list too long")

    monkeypatch.setattr(subprocess, "run", refuse)

    with pytest.raises(gitrun.GitError):
        read_patch("a tree",
                   ("diff", "--no-color", "--no-ext-diff", "a", "b"),
                   ("diff", "--no-color", "--no-ext-diff", "--text",
                    "--no-textconv", "a", "b"))
    assert hubgate._member_diff(
        SimpleNamespace(git="a tree"), _one("the base", "the head"),
        "api") is None


def test_the_bounded_read_takes_the_blobs_above_the_bound(monkeypatch,
                                                         tmp_path):
    """ORCH-1924, the bound: a blob above :data:`BATCH_HEAD_BYTES` is not
    drained through the one ``--batch`` prefetch child — the sizes'
    batch-check answers its size, and the blob is read by a bounded child
    of its own, at most :data:`NUL_PROBE_BYTES` of its body pulled —
    where the bound dropped drained every blob whole through the batch
    child (the constant's own comment: 2.47 s and 630 MiB for the
    100 MiB world) and the prefetch call dropped read a child a blob.
    Counted stand-ins on the two openers: the small blobs' drain in one
    ``--batch`` child, each large blob's bounded read in its own."""
    from vsdd.gates import diffpatch
    from vsdd.gates.diffpatch import write_patch

    world = _member_world(tmp_path, "api-bound")
    (world / "small.bin").write_bytes(_blob(84, 9_000))
    (world / "large.bin").write_bytes(_blob(85, diffpatch.BATCH_HEAD_BYTES + 1))
    (world / "a.txt").write_text("one\ntwo\n", encoding="utf-8")
    base = _commit_all(world, "the seed")
    (world / "small.bin").write_bytes(_blob(86, 9_000))
    (world / "large.bin").write_bytes(_blob(87, diffpatch.BATCH_HEAD_BYTES + 1))
    (world / "a.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    head = _commit_all(world, "the story")

    sizes = {}
    for name in ("small.bin", "large.bin"):
        for commit in (base, head):
            sizes[_git(world, "rev-parse", "%s:%s" % (commit, name))] = (
                9_000 if name == "small.bin"
                else diffpatch.BATCH_HEAD_BYTES + 1)

    def whole(oid: str) -> str:
        return next(one for one in sizes if one.startswith(oid))

    class Check:
        def __init__(self):
            self.oid = ""

        def write(self, data):
            self.oid = data.decode("ascii").strip()

        def flush(self):
            pass

        def close(self):
            pass

        def readline(self):
            return ("%s blob %d\n" % (self.oid, sizes[whole(self.oid)])
                    ).encode()

        def wait(self):
            return 0

        stdin = property(lambda self: self)
        stdout = property(lambda self: self)

    invocations: list = []

    class Batch:
        def __init__(self):
            self.oid = ""
            self.seen = 0
            self.size = 0
            self.requests: list = []
            invocations.append(self)

        def write(self, data):
            if self.seen:
                self.requests.append((self.oid, self.seen))
            self.oid = data.decode("ascii").strip()
            self.seen = 0
            self.size = sizes[whole(self.oid)]

        def flush(self):
            pass

        def close(self):
            if self.seen:
                self.requests.append((self.oid, self.seen))
                self.seen = 0  # the second close of the same handle: no record

        def readline(self):
            return ("%s blob %d\n" % (self.oid, self.size)).encode()

        def read(self, n=-1):
            take = min(n, self.size + 1 - self.seen)  # the body, then the blank line
            out = bytearray(take)
            if self.seen == 0 and take:
                out[0:1] = b"\x00"  # the blob's own NUL, in its head
            self.seen += take
            return bytes(out)

        def wait(self):
            return 0

        stdin = property(lambda self: self)
        stdout = property(lambda self: self)

    monkeypatch.setattr(diffpatch, "_batch_check_child", lambda tree: Check())
    monkeypatch.setattr(gitrun, "cat_file_batch", lambda tree: Batch())

    data = Path(write_patch(world, "probe", base, head,
                            tree=world)).read_bytes()
    assert data == _bases_patch(world, base, head)

    multi = [invocation for invocation in invocations
             if len(invocation.requests) > 1]
    assert len(multi) == 1  # one --batch child a call carried the small ids
    assert len(invocations) == 2  # the large blob's own bounded child beside it
    for invocation in invocations:
        for oid, pulled in invocation.requests:
            if sizes[whole(oid)] > diffpatch.BATCH_HEAD_BYTES:
                assert pulled <= diffpatch.NUL_PROBE_BYTES  # bounded, not drained
            else:
                assert pulled == sizes[whole(oid)] + 1  # drained whole


def test_the_prefetch_keeps_only_the_head_of_each_body(monkeypatch):
    """co-final-product-367-r2-C1-3: the ``--batch`` prefetch drains every
    small blob whole to keep the child's stream aligned, and keeps only
    the first :data:`NUL_PROBE_BYTES` bytes of each body — the rest of
    the drain is read in bounded chunks and dropped, where keeping every
    whole body held the changed binary files' count times their size
    (the mark's read peaked at 389 MiB where `since` held 8,000 bytes a
    blob). A stand-in serves 1 MiB bodies for many ids: every head kept
    is at most :data:`NUL_PROBE_BYTES` long, and every body is
    drained."""
    from vsdd.gates import diffpatch

    count = 64
    body_size = 1_048_576
    idents = ["%06x" % number for number in range(count)]
    drained: list = []

    class Child:
        def __init__(self):
            self.oid = ""
            self.seen = 0

        def write(self, data):
            if self.seen:
                drained.append((self.oid, self.seen))
            self.oid = data.decode("ascii").strip()
            self.seen = 0

        def flush(self):
            pass

        def close(self):
            if self.seen:
                drained.append((self.oid, self.seen))
                self.seen = 0  # the second close of the handle: no record

        def readline(self):
            return ("%s blob %d\n" % (self.oid, body_size)).encode()

        def read(self, n=-1):
            take = min(n, body_size + 1 - self.seen)
            out = bytearray(take)
            if self.seen == 0 and take:
                out[0:1] = b"\x00"
            self.seen += take
            return bytes(out)

        def wait(self):
            return 0

        stdin = property(lambda self: self)
        stdout = property(lambda self: self)

    monkeypatch.setattr(gitrun, "cat_file_batch", lambda tree: Child())

    heads = diffpatch._blob_heads("tree", idents)

    assert sorted(heads) == sorted(idents)  # every id answered, in order
    assert drained == [(ident, body_size + 1) for ident in idents]
    assert all(len(head) <= diffpatch.NUL_PROBE_BYTES
               for head in heads.values())
    assert all(head[:1] == b"\x00" for head in heads.values())  # the blob's own head
