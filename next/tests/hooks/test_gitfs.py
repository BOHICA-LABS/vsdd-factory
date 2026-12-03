"""Git facts from files, and the one-subprocess helper (plan 7,
test_gitfs.py)."""

from __future__ import annotations

import itertools
import os
import random
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.hooks import runner_helpers as helpers
from vsdd.hooks import gitfs
from vsdd.hooks.model import Ctx


def git(command: str, cwd) -> None:
    subprocess.run(command, shell=True, cwd=str(cwd), check=True, capture_output=True)


@pytest.fixture()
def repo(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    git("git init -q -b main .", root)
    (root / "file.txt").write_text("one\n")
    git("git add .", root)
    git("git -c user.email=t@t -c user.name=T commit -qm one", root)
    return root


def test_branch_and_head_in_a_main_checkout(repo):
    assert gitfs.branch(repo) == "main"
    sha = gitfs.head_sha(repo)
    assert sha is not None and len(sha) == 40

    git("git checkout -qb story/S-1.02", repo)
    assert gitfs.branch(repo) == "story/S-1.02"
    assert gitfs.head_sha(repo) == sha  # the same commit, read from files


def test_branch_in_a_linked_worktree(repo, tmp_path):
    git("git worktree add -q -b story/S-9.01 wt", repo)
    worktree = repo / "wt"
    assert gitfs.branch(worktree) == "story/S-9.01"
    assert gitfs.branch(worktree / "sub" / "deep" if (worktree / "sub").exists() else worktree) == "story/S-9.01"
    assert gitfs.worktree_root(worktree) == worktree

    # Detached head reads as the commit:
    git("git checkout -q --detach", worktree)
    sha = gitfs.head_sha(worktree)
    assert gitfs.branch(worktree) == sha
    assert gitfs.head_sha(worktree) == sha


def test_head_sha_on_an_attached_branch_in_a_worktree(repo):
    """The story-worktree case: a linked worktree with a branch checked out
    resolves its head through the common directory, loose and packed."""
    import subprocess

    git("git worktree add -q -b story/S-9.01 wt", repo)
    worktree = repo / "wt"
    rev = lambda: subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=str(worktree), capture_output=True, text=True, check=True
    ).stdout.strip()
    expected = rev()
    assert gitfs.head_sha(worktree) == expected  # the branch is resolved, not None

    (worktree / "two.txt").write_text("two\n")
    git("git add .", worktree)
    git("git -c user.email=t@t -c user.name=T commit -qm two", worktree)
    assert gitfs.head_sha(worktree) == rev()  # the worktree's own newer commit

    # The branch is packed into the shared packed-refs; the common directory
    # answers, and a peeled annotated-tag line never masquerades as the head.
    git("git tag -a -m heavy heavy-topic", worktree)
    git("git pack-refs --all", repo)
    assert gitfs.head_sha(worktree) == rev()


def test_nearest_worktree_root(repo, tmp_path):
    git("git worktree add -q -b story/S-9.01 wt", repo)
    nested = repo / "wt" / "deep"
    nested.mkdir()
    assert gitfs.worktree_root(nested) == repo / "wt"
    assert gitfs.worktree_root(tmp_path / "nowhere") is None
    assert gitfs.branch(tmp_path / "nowhere") is None
    assert gitfs.head_sha(tmp_path / "nowhere") is None


def test_second_git_call_in_one_rule_raises(tmp_path):
    project = helpers.make_project(tmp_path)
    ctx = Ctx(helpers.payload("PreToolUse/bash-main.json") | {"cwd": str(project)},
              {"VSDD_FACTORY_ROOT": str(project), "HOME": os.environ["HOME"]},
              "gate", str(project))
    ctx.git_budget_reset()
    gitfs.git(ctx, ("status",), project)
    with pytest.raises(RuntimeError):
        gitfs.git(ctx, ("log",), project)


# --- the one resolver against git's own (the finding widen-rules-order-r4-C2-3) ------


def _git_answers(place) -> dict:
    """What git itself says of a place: its toplevel, its absolute git
    directory and its branch, in one call."""
    out = subprocess.run(
        ["git", "-C", str(place), "rev-parse", "--show-toplevel",
         "--absolute-git-dir", "--abbrev-ref", "HEAD"],
        check=True, capture_output=True, text=True, timeout=60,
    )
    toplevel, gitdir, ref = out.stdout.strip().splitlines()
    return {"toplevel": Path(toplevel), "git_dir": Path(gitdir), "branch": ref}


def _resolver_answers(place) -> dict:
    """What the hook's one resolver says of the same place."""
    root = gitfs.worktree_root(place)
    return {
        "toplevel": root,
        "git_dir": gitfs.git_dir(root),
        "branch": gitfs.branch(place),
    }


def _compare_with_git(places):
    for place in places:
        wanted = _git_answers(place)
        got = _resolver_answers(place)
        assert got["toplevel"] == wanted["toplevel"], (place, got, wanted)
        assert got["git_dir"] == wanted["git_dir"], (place, got, wanted)
        assert got["branch"] == wanted["branch"], (place, got, wanted)


def _plant_invalid_dot_git(place, flavour: str) -> None:
    """An invalid ``.git`` directory at ``place``, of one of three flavours:
    empty; HEAD only; HEAD with a rebase-merge beside it."""
    dot = place / ".git"
    dot.mkdir()
    if flavour in ("head", "head-rebase"):
        (dot / "HEAD").write_text("ref: refs/heads/topic\n", encoding="utf-8")
    if flavour == "head-rebase":
        state = dot / "rebase-merge"
        state.mkdir()
        (state / "head-name").write_text("refs/heads/topic\n", encoding="utf-8")


def test_resolver_agrees_with_git_over_every_layout(repo, tmp_path):
    """The differential (the finding widen-rules-order-r4-C2-3): over the main
    checkout, a linked worktree whose ``.git`` names its git directory
    absolutely and one whose names it relatively (git >= 2.48's
    ``worktree.useRelativePaths``), a submodule, and a subdirectory of each,
    with and without an invalid ``.git`` directory at the subdirectory
    (empty; HEAD only; HEAD with rebase-merge), the resolver's root, git
    directory and branch are what ``git -C <place> rev-parse --show-toplevel
    --absolute-git-dir --abbrev-ref HEAD`` prints. Break: ``worktree_root``
    and ``git_dir`` take the first ``.git`` again — the invalid rows disagree
    with git, and the outright git directory of the invalid rows is read."""
    git("git worktree add -q -b story/S-9.01 wt-abs", repo)
    git("git -c worktree.useRelativePaths=true worktree add -q -b "
        "story/S-9.02 wt-rel", repo)
    places = [repo, repo / "wt-abs", repo / "wt-rel"]
    for place in places:
        (place / "src").mkdir(parents=True, exist_ok=True)
        (place / "src" / "deep").mkdir(parents=True, exist_ok=True)

    # A submodule, when this git makes one in a scratch repository: its
    # ``.git`` names the superproject's ``modules/`` directory, which holds
    # the objects and the refs the submodule's own HEAD points into.
    sibling = tmp_path / "sibling"
    sibling.mkdir()
    git("git init -q -b main .", sibling)
    (sibling / "s.txt").write_text("s\n")
    git("git add .", sibling)
    git("git -c user.email=t@t -c user.name=t commit -qm s", sibling)
    added = subprocess.run(
        ["git", "-c", "protocol.file.allow=always", "-c", "user.email=t@t",
         "-c", "user.name=t", "submodule", "add", "-q", str(sibling),
         "mods/sub"],
        cwd=str(repo), capture_output=True, text=True)
    assert added.returncode == 0, added.stderr
    if added.returncode == 0:
        sub = repo / "mods" / "sub"
        (sub / "src" / "deep").mkdir(parents=True, exist_ok=True)
        places.extend([sub, sub / "src", sub / "src" / "deep"])

    # Every place, plainly: the resolver agrees with git.
    _compare_with_git(places)

    # An invalid .git at each subdirectory: walked past, as git's discovery
    # walks past it, and never accepted as the git directory.
    for holder in (repo, repo / "wt-abs", repo / "wt-rel", repo / "mods" / "sub"):
        for flavour in ("empty", "head", "head-rebase"):
            _plant_invalid_dot_git(holder / "src", flavour)
            _compare_with_git([holder / "src", holder / "src" / "deep"])
            assert gitfs.git_dir(holder / "src") is None
            assert gitfs.is_git_directory(holder / "src" / ".git") is False
            shutil.rmtree(holder / "src" / ".git")
        _compare_with_git([holder / "src"])

    # Taken back down, every git-accepted layout reads as it did before the
    # validation: the differential holds for the layouts git accepts.
    _compare_with_git(places)


# --- the seeded differential (the finding widen-rules-order-r5-C1-1) -----------------


#: The seed and the size of the drawing: every byte string is drawn from the
#: structured grammar of the finding — a prefix, a gap, a body and a tail —
#: by ``random.Random(_DIFFERENTIAL_SEED)``, so the run is the same every
#: time. Three hundred drawn strings beside the fixed rows, one nested
#: repository each, run in well under thirty seconds at the machine of the
#: round (the drawn rows git walks past cost no ``git`` process at all, and
#: the accepted ones cost two).
_DIFFERENTIAL_SEED = 20261130
_DIFFERENTIAL_SIZE = 300

#: The prefixes of the grammar: a ``ref:`` symref, no prefix at all, or a
#: hexadecimal id of 64, 40 or 39 digits (39 is one short of git's read).
_PREFIX_WIDTHS = (-1, 0, 64, 40, 39)
_HEX_DIGITS = b"0123456789abcdef"

#: The gap between prefix and body, 0 to 260 bytes of it: the whitespace git
#: skips after ``ref:`` (space, tab, newline, carriage return), the two
#: whitespace-byte neighbours it does not skip (vertical tab, form feed),
#: and U+00A0 as its UTF-8 bytes. Git's four come nine in ten, so the drawn
#: gap is mostly the bytes git's own reader skips.
_GAP_UNITS = (b" ", b"\t", b"\n", b"\r")
_STRAY_GAP_UNITS = (b"\x0b", b"\x0c", b"\xc2\xa0")

#: The body: a born branch, the root's own branch, ``refs/`` alone, a
#: one-letter name.
_BODIES = (b"refs/heads/topic", b"refs/heads/develop", b"refs/", b"x")

#: The tail: the newline the workflows write, a NUL with junk behind it (a C
#: string ends there), a lone byte above 127, the vertical tab and the form
#: feed git's ref reader does not trim, and a stray letter.
_TAILS = (b"", b"\n", b"\x00junk", b"\xff", b"\x0b", b"\x0c", b"x")


def _drawn_head_strings() -> list[bytes]:
    """:data:`_DIFFERENTIAL_SIZE` byte strings of the grammar: a prefix (a
    ``ref:``, nothing, or 64, 40 or 39 hex digits), a gap of 0 to 260 bytes
    drawn from :data:`_GAP_UNITS` at nine in ten and
    :data:`_STRAY_GAP_UNITS` otherwise, a body from :data:`_BODIES` and a
    tail from :data:`_TAILS`, all from the seeded randomness."""
    rng = random.Random(_DIFFERENTIAL_SEED)
    strings = []
    for _ in range(_DIFFERENTIAL_SIZE):
        width = rng.choice(_PREFIX_WIDTHS)
        if width < 0:
            prefix = b"ref:"
        elif width == 0:
            prefix = b""
        else:
            prefix = bytes(rng.choice(_HEX_DIGITS) for _ in range(width))
        gap = bytearray()
        target = rng.randrange(261)
        while len(gap) < target:
            units = _GAP_UNITS if rng.random() < 0.9 else _STRAY_GAP_UNITS
            gap += rng.choice(units)
        strings.append(
            prefix + bytes(gap) + rng.choice(_BODIES) + rng.choice(_TAILS)
        )
    return strings


#: The spellings measured by hand at the mark, as fixed rows beside the
#: drawing — the deviances of the round's confirmation among them: the
#: whitespace after ``ref:`` (git skips only space, tab, newline and carriage
#: return, and trims only those off the tail), the object id followed by text
#: or by an unwelcome byte (git reads a fixed width, then end, one of those
#: four or a NUL), the id with leading whitespace or behind a newline (git
#: reads from the first byte), widths 38, 40, 64 and 80, the id in upper
#: case, the name that is not UTF-8 (git takes the directory; only the
#: verdict reads bytes), the name cut at the NUL, the unborn ``ref:`` alone,
#: and the gaps of 236 to 260 spaces that push ``refs/`` past the verdict's
#: 255-byte window while the whole-file name stays intact (the finding
#: widen-rules-order-r6-C1-1).
_FIXED_ROWS = (
    ("normal", b"ref: refs/heads/topic\n"),
    ("ref_nospace", b"ref:refs/heads/topic\n"),
    ("ref_tab", b"ref:\trefs/heads/topic\n"),
    ("ref_spaces", b"ref:   refs/heads/topic\n"),
    ("ref_crlf", b"ref:\r\n refs/heads/topic\n"),
    ("ref_vtab", b"ref:\x0brefs/heads/topic\n"),
    ("ref_nbsp", b"ref:\xc2\xa0refs/heads/topic\n"),
    ("ref_0x1c", b"ref:\x1crefs/heads/topic\n"),
    ("ref_formfeed", b"ref:\x0crefs/heads/topic\n"),
    ("name_not_utf8", b"ref: refs/heads/t\xffpic\n"),
    ("name_nul_junk", b"ref: refs/heads/topic\x00junk\n"),
    ("name_nul_nonutf8", b"ref: refs/heads/develop\x00\xff\n"),
    ("name_vtab_tail", b"ref: refs/heads/topic\x0b\n"),
    ("name_ff_tail", b"ref: refs/heads/topic\x0c\n"),
    ("sha_upper", b"%shaup%\n"),
    ("sha_trailing", b"%sha%trailing\n"),
    ("sha_then_a", b"%sha%a\n"),
    ("sha_then_text", b"%sha% trailing\n"),
    ("sha_lead_space", b" %sha%\n"),
    ("sha_after_newline", b"\n%sha%\n"),
    ("sha_plain", b"%sha%\n"),
    ("sha_38", b"%sha38%\n"),
    ("sha_64", b"%sha64%\n"),
    ("sha_80", b"%sha80%\n"),
    ("sha_then_vtab", b"%sha%\x0b\n"),
    ("sha_then_ff", b"%sha%\x0c\n"),
    ("sha_then_nul", b"%sha%\x00junk\n"),
    ("ref_only", b"ref:\n"),
    ("empty", b""),
    ("gap_of_260_spaces", b"ref:" + b" " * 260 + b"refs/heads/topic\n"),
    ("gap_of_247_spaces", b"ref:" + b" " * 247 + b"refs/heads/topic\n"),
    ("gap_of_246_spaces", b"ref:" + b" " * 246 + b"refs/heads/topic\n"),
    ("gap_of_240_spaces", b"ref:" + b" " * 240 + b"refs/heads/topic\n"),
    ("gap_of_236_spaces", b"ref:" + b" " * 236 + b"refs/heads/topic\n"),
)


def _git_discovery(place) -> tuple[Path, Path]:
    """What the installed git discovers at a place: its toplevel and its
    absolute git directory, one call, which never fails while a repository
    is discoverable above."""
    out = subprocess.run(
        ["git", "-C", str(place), "rev-parse", "--show-toplevel",
         "--absolute-git-dir"],
        check=True, capture_output=True, text=True, timeout=60,
    )
    toplevel, gitdir = out.stdout.strip().splitlines()
    return Path(toplevel), Path(gitdir)


def _git_abbrev(place) -> str | None:
    """The branch name git abbreviates at a place, ``None`` when the head
    resolves to nothing; a detached head is abbreviated to ``HEAD``."""
    asked = subprocess.run(
        ["git", "-C", str(place), "rev-parse", "--abbrev-ref", "HEAD"],
        capture_output=True, text=True, timeout=60,
    )
    return asked.stdout.strip() if asked.returncode == 0 else None


def _git_head(place) -> str | None:
    """The commit git's ``rev-parse HEAD`` prints at a place, ``None`` when
    the head resolves to nothing."""
    head = subprocess.run(
        ["git", "-C", str(place), "rev-parse", "HEAD"],
        capture_output=True, text=True, timeout=60,
    )
    return head.stdout.strip() if head.returncode == 0 else None


def _git_answer(place) -> tuple[Path, Path, str | None, str | None]:
    toplevel, gitdir = _git_discovery(place)
    return toplevel, gitdir, _git_abbrev(place), _git_head(place)


def _nest_a_repository(repo: Path, data: bytes, sha: str,
                       *, commondir: bool = False) -> Path:
    """A git directory at ``repo/src``, for the seed's bytes: empty
    ``objects/`` and ``refs/``, a ``refs/heads/topic`` and a
    ``refs/heads/develop`` of the root's commit, and the ``HEAD`` itself.
    Neither git's answers here nor the reader's read the commit object."""
    src = repo / "src"
    dot = src / ".git"
    shutil.rmtree(dot, ignore_errors=True)
    (dot / "objects").mkdir(parents=True)
    (dot / "refs" / "heads").mkdir(parents=True)
    for name in ("topic", "develop"):
        (dot / "refs" / "heads" / name).write_text(sha + "\n", encoding="utf-8")
    if commondir:
        (src / "gone").mkdir()
        (dot / "commondir").write_text("../gone\n", encoding="utf-8")
    (dot / "HEAD").write_bytes(data)
    return src


def _git_symbolic(place) -> str | None:
    """The short name git's ``symbolic-ref -q --short HEAD`` prints at a
    place, ``None`` when the head is no symbolic ref to git."""
    asked = subprocess.run(
        ["git", "-C", str(place), "symbolic-ref", "-q", "--short", "HEAD"],
        capture_output=True, timeout=60,
    )
    if asked.returncode != 0:
        return None
    return asked.stdout.decode("utf-8", "surrogateescape").strip()


#: The bytes of a drawn name's conservative centre: letters, digits, the
#: dash, the dot, the slash and the underscore — a subset of what git's own
#: check accepts, so the written-form assertion below never leans on the
#: checker it would hold to account.
_PLAIN_NAME_BYTES = frozenset(
    bytes([byte]) for byte in
    b"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-._/"
)

#: Lower-case hexadecimal digits, as git writes an id.
_OCTET_SET = frozenset(b"0123456789abcdef")


def _in_written_form(data: bytes) -> bool:
    """Whether the bytes stand in the shape git itself writes — a ``ref:
    refs/heads/<name>`` and one newline over the plain name bytes, or a
    lower-case hexadecimal id of 40 or 64 and one newline. Deliberately
    narrower than the reader's whole law, so the assertion that every such
    row is answered cannot circle the reader it proves."""
    if not data.endswith(b"\n"):
        return False
    body = data[:-1]
    if len(body) in (40, 64) and all(byte in _OCTET_SET for byte in body):
        return True
    if body.startswith(b"ref: refs/heads/"):
        name = body[len(b"ref: refs/heads/"):]
        return bool(name) and all(bytes([byte]) in _PLAIN_NAME_BYTES
                                  for byte in name)
    return False


def _link_arm(repo: Path, sha: str) -> int:
    """The drawn link arm: a symlinked ``HEAD`` whose targets are drawn from
    the finding's component soup, planted in a fresh nested repository each
    time. The name is never answered through a link — unreadable wherever
    git reads through ``core.preferSymlinkRefs`` — and the count of links is
    returned for the measure."""
    rng = random.Random(_DIFFERENTIAL_SEED + 1)
    components = (b"heads", b"topic", b"develop", b"", b"..", b"x.lock",
                  b"x.", b".x", b"a@{b", b"a b", b"a~b")
    links = 0
    for _index in range(60):
        target = b"refs/" + b"/".join(
            rng.choice(components) for _ in range(rng.randrange(0, 4)))
        src = _nest_a_repository(repo, b"ref: refs/heads/topic\n", sha)
        head = src / ".git" / "HEAD"
        head.unlink()
        head.symlink_to(target.decode("latin-1"))
        assert gitfs.head_name(src / ".git") is None, target
        assert gitfs.branch(src) is None, target
        assert gitfs.head_sha(src) is None, target
        links += 1
    return links


def _chain_arm(repo: Path, sha: str) -> int:
    """The drawn chain arm: 1 to 6 loose symrefs ending at ``topic``, whose
    loose file holds the id. Up to three intermediates git follows and
    answers ``topic``, where the hook answers unreadable, for the branch it
    names has a symbolic ref for its loose file; a longer chain git's own
    depth of five symbolic hops gives up on, and there the hook's
    unreadable agrees with git's silence. The count of chains is returned
    for the measure."""
    for depth in range(1, 7):
        src = _nest_a_repository(repo, b"ref: refs/heads/k0\n", sha)
        refs = src / ".git" / "refs" / "heads"
        for level in range(depth):
            target = b"refs/heads/k%d" % (level + 1) \
                if level + 1 < depth else b"refs/heads/topic"
            (refs / ("k%d" % level)).write_bytes(b"ref: " + target + b"\n")
        assert gitfs.head_name(src / ".git") is None, depth
        assert gitfs.branch(src) is None, depth
        assert gitfs.head_sha(src) is None, depth
        if depth <= 3:
            assert _git_symbolic(src) == "topic", (depth, _git_symbolic(src))
        else:
            assert _git_symbolic(src) is None, (depth, _git_symbolic(src))
    return 6


def test_differential_head_bytes_against_git(repo):
    """The seeded differential of the readers against the installed git: three
    hundred ``HEAD`` byte strings drawn from the structured grammar (a
    ``ref:`` or hexadecimal prefix, a gap of 0 to 260 bytes of the
    whitespace kinds, git's four at nine in ten, a ref name or ``refs/`` or
    ``x``, and a tail of the newline, a NUL with junk, a byte above 127, the
    vertical tab, the form feed, a stray letter or nothing), with seed
    ``20261130``, and the fixed rows measured by hand — each written into a
    nested repository at ``src``. The resolver's ``worktree_root`` and
    ``git_dir`` are held to what ``git rev-parse --show-toplevel
    --absolute-git-dir`` answers, as the sixth round left them; the *name*
    is judged one sided (the ruling on the finding
    widen-rules-order-r5-C1-1): unreadable is always right, and a branch or
    detached answer is held to what git answers at that place — the branch
    to the short name of git's symbolic ref, the detached id to the commit
    git resolves. Every row in the written form must be answered; the link
    arm plants a symlinked ``HEAD`` of drawn targets and the chain arm a run
    of 1 to 6 loose symrefs ending at topic, where the answer is unreadable
    while git reads through. The rows that point a ``commondir`` at a
    directory without objects and refs are walked past by both. Breaks: a
    branch answered for a name that ends in ``.lock`` (git answers nothing
    there); an answer given through a link; the name check narrowed to
    ASCII, after which a UTF-8 name is retreated from."""
    git("git branch develop", repo)
    drawn = _drawn_head_strings()
    sha = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True, timeout=60,
    ).stdout.strip()
    filled = [(name, data.replace(b"%shaup%", sha.upper().encode())
               .replace(b"%sha80%", (sha * 2).encode()[:80])
               .replace(b"%sha64%", (sha * 2).encode()[:64])
               .replace(b"%sha38%", sha.encode()[:38])
               .replace(b"%sha%", sha.encode()))
              for name, data in _FIXED_ROWS]

    # the answers git gives of the root itself, which every walked-past row
    # walks to: discovery there is the same for every such row, so they are
    # read once and not per row (the run is held under thirty seconds)
    outer_branch, outer_commit = _git_abbrev(repo), _git_head(repo)
    assert outer_branch is not None and outer_commit is not None

    accepted = walked = answered = unreadable = detached = 0
    for name, data in [("fixed:" + n, d) for n, d in filled] + [
        ("drawn-%d" % i, d) for i, d in enumerate(drawn)
    ]:
        src = _nest_a_repository(repo, data, sha)
        toplevel, gitdir = _git_discovery(src)
        root = gitfs.worktree_root(src)
        assert root == toplevel, (name, data)
        # the git directory is compared at the resolved root: the resolver
        # answers None for the candidate's own invalid .git, never a walk
        # through it (the finding widen-rules-order-r4-C2-3)
        assert gitfs.git_dir(root) == gitdir, (name, data)
        if toplevel == src.resolve():
            accepted += 1
            # the name is judged one sided (the ruling on the finding
            # widen-rules-order-r5-C1-1): unreadable is always right; a
            # branch or detached answer is held to git's own answer at the
            # place, and head_sha to the commit git resolves
            answer = gitfs.head_name(gitdir)
            branch_answer = gitfs.branch(src)
            commit = _git_head(src)
            if _in_written_form(data):
                assert answer is not None, ("the written form is answered",
                                            name, data)
            if answer is None:
                unreadable += 1
                assert branch_answer is None, (name, data)
            else:
                kind, value = answer
                answered += 1
                short = _git_symbolic(src)
                if short is not None:
                    assert (kind, value) == ("branch", short), (name, data)
                elif commit is not None:
                    assert (kind, value) == ("detached", commit), (name, data)
                else:
                    # a 64-digit head resolves in a sha-256 repository only
                    assert (kind, len(value)) == ("detached", 64), (name, data)
                if commit is not None:
                    assert gitfs.head_sha(src) == commit, (name, data)
            # git abbreviates a detached head to the word HEAD: when the
            # reader answered detached, the branch is held to the commit —
            # git's own resolution — and counted; a verdict of git's that
            # the reader retreated from (an id followed by more bytes, an
            # upper-case id) counts through its retreat
            if commit is not None and gitfs.read_head(
                    src / ".git" / "HEAD")[0] == "oid":
                detached += 1
                if answer is not None:
                    assert (kind, value) == ("detached", commit), (name, data)
                    assert gitfs.branch(src) == commit, (name, data)
        else:
            walked += 1
            assert gitfs.head_sha(src) == outer_commit, (name, data)
            assert gitfs.branch(src) == outer_branch, (name, data)
    # the drawing has to have crossed both verdicts, and to have held an
    # answer, a retreat and a detached id, or it measures nothing
    assert accepted > 0 and walked > 0, (accepted, walked)
    assert answered > 0 and unreadable > 0 and detached > 0, (
        answered, unreadable, detached)
    print("differential rows: %d accepted, %d answered, %d unreadable"
          % (accepted, answered, unreadable))

    # the commondir row: a directory with its own objects/ and refs/ beside
    # a commondir naming a directory without them is walked past by git; the
    # resolver takes the candidate — a relative climb other than ../.. is no
    # form git writes, the ruling judges the place's branch unreadable, a
    # guarded one, rather than walk past and read an outer worktree's branch
    # for it — and answers no branch and no id
    src = _nest_a_repository(
        repo, b"ref: refs/heads/topic\n", sha, commondir=True)
    toplevel, gitdir, branch, commit = _git_answer(src)
    assert toplevel == repo  # git walks past src
    assert gitfs.worktree_root(src) == src  # the resolver stops there
    assert gitfs.git_dir(src) == src / ".git"
    assert gitfs.head_name(src / ".git") is None
    assert gitfs.branch(src) is None
    assert gitfs.head_sha(src) is None

    # the arms: a link as HEAD with drawn targets, and a branch that is a
    # symbolic ref, 1 to 6 levels of it (the ruling's (B) rows)
    links = _link_arm(repo, sha)
    chains = _chain_arm(repo, sha)
    print("arms: %d links, %d chains" % (links, chains))

    # the detached rows: the verdict's value for a detached head is the id,
    # the first 40 or 64 hexadecimal bytes, lower-case, not the file's whole
    # text (the finding's part (4)); head_sha reads the id when the bytes
    # are lower-case, as git writes them, and is unreadable when they are
    # upper-case, which git never writes
    for _, data in filled:
        if not data.startswith(b"ref:") and len(data) >= 40 and all(
            byte in b"0123456789abcdefABCDEF" for byte in data[:40]
        ):
            src = _nest_a_repository(repo, data, sha)
            parsed = gitfs.read_head(src / ".git" / "HEAD")
            assert parsed is not None, data
            kind, value = parsed
            assert kind == "oid", (data, parsed)
            assert value.startswith(sha[:10]), (data, value)
            assert len(value) in (40, 64), (data, value)
            assert value == value.lower(), (data, value)
            # head_sha answers the id when the file is exactly the id and
            # one newline, the form git writes; an id followed by more
            # bytes, and an upper-case id, is not a form git writes:
            # unreadable
            if len(data) in (41, 65) and data[:40] == data[:40].lower():
                assert gitfs.head_sha(src) == value, (data, value)
            else:
                assert gitfs.head_sha(src) is None, (data, value)

    # a symlink HEAD: a target under refs/ is a git directory for both —
    # even ``refs/`` itself, whose name git cannot resolve — and the name is
    # never answered through a link: the reader answers unreadable where git
    # reads through ``core.preferSymlinkRefs`` (the ruling; the break "an
    # answer given through a link")
    src = _nest_a_repository(repo, b"ref: refs/heads/topic\n", sha)
    head = src / ".git" / "HEAD"
    head.unlink()
    head.symlink_to("refs/heads/topic")
    assert gitfs.is_git_directory(src / ".git") is True
    toplevel, gitdir, branch, commit = _git_answer(src)
    assert gitfs.worktree_root(src) == toplevel
    assert gitfs.git_dir(src) == gitdir
    assert gitfs.branch(src) is None
    assert gitfs.head_sha(src) is None
    assert gitfs.head_name(src / ".git") is None
    head.unlink()
    head.symlink_to("refs/")
    assert gitfs.is_git_directory(src / ".git") is True
    toplevel, gitdir, branch, commit = _git_answer(src)
    assert gitfs.worktree_root(src) == toplevel
    assert gitfs.git_dir(src) == gitdir
    assert gitfs.head_name(src / ".git") is None
    head.unlink()
    head.symlink_to("refs/heads/ghost")
    assert gitfs.is_git_directory(src / ".git") is True
    assert gitfs.worktree_root(src) == src
    assert gitfs.git_dir(src) == src / ".git"
    head.unlink()
    head.symlink_to("somewhere/else")
    assert gitfs.is_git_directory(src / ".git") is False
    refused = subprocess.run(
        ["git", "-C", str(src), "rev-parse", "--show-toplevel"],
        capture_output=True, text=True, timeout=60,
    )
    assert Path(refused.stdout.strip()) != src


# --- the forms git writes are always read (the ruling on
# --- widen-rules-order-r5-C1-1, property A of the round) -------------------------


def _drawn_checked_names(count: int) -> list[str]:
    """``count`` branch names drawn from all the printable ASCII plus UTF-8
    letters, kept when ``git check-ref-format --branch`` accepts them — so
    the drawing covers the punctuation git's own check rules on, the
    closing bracket among them (the finding widen-rules-order-r7-C1-1)."""
    rng = random.Random(_DIFFERENTIAL_SEED + 2)
    alphabet = ("".join(chr(code) for code in range(0x20, 0x7F))
                + "äöüïéèáñßøæÅÄÖÜÉË文八字Ждф"
                "热议")
    kept: list[str] = []
    for _attempt in range(3000):
        if len(kept) >= count:
            break
        name = "/".join(
            "".join(rng.choice(alphabet) for _ in range(rng.randrange(1, 9)))
            for _ in range(rng.randrange(1, 4))
        )
        asked = subprocess.run(
            ["git", "check-ref-format", "--branch", name],
            capture_output=True, timeout=60,
        )
        if asked.returncode == 0 and name not in kept:
            kept.append(name)
    return kept


def _git_run(args: list, cwd) -> None:
    subprocess.run(["git", *args], cwd=str(cwd), check=True,
                   capture_output=True, timeout=60)


def _assert_written_form(place, expected: str) -> None:
    """The place's ``HEAD`` is in a form git writes and the reader answers
    the branch git names there: never unreadable (property A)."""
    gitdir = gitfs.git_dir(place)
    assert gitdir is not None, (place, expected)
    answer = gitfs.head_name(gitdir)
    assert answer is not None, (place, expected)
    kind, value = answer
    assert (kind, value) == ("branch", expected), (place, expected, answer)
    assert gitfs.branch(place) == expected, (place, expected)
    short = _git_symbolic(place)
    assert short == expected, (place, expected, short)


def _assert_detached_form(place) -> None:
    gitdir = gitfs.git_dir(place)
    answer = gitfs.head_name(gitdir)
    assert answer is not None and answer[0] == "detached", (place, answer)
    rev = subprocess.run(
        ["git", "-C", str(place), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True, timeout=60,
    ).stdout.strip()
    assert answer[1] == rev, (place, answer, rev)
    assert gitfs.branch(place) == rev, (place, rev)
    assert gitfs.head_sha(place) == rev, (place, rev)


def test_forms_git_writes_are_always_read(tmp_path):
    """Over drawn branch names, in scratch repositories the installed git
    makes itself: after ``git init -b``, after a first commit, after ``git
    pack-refs --all``, detached, in a linked worktree on another drawn name,
    and after ``git symbolic-ref HEAD`` to a drawn name of an unborn branch,
    the reader answers a branch equal to ``git symbolic-ref -q --short
    HEAD`` — or detached where git has no symbolic head — and never
    unreadable. Break: the name check narrowed to ASCII, after which a
    UTF-8 name fails."""
    names = _drawn_checked_names(60)
    assert len(names) >= 60, len(names)
    assert any(any(ord(c) > 127 for c in name) for name in names), names
    kept = len(names)
    for index, name in enumerate(names):
        other = names[(index + 1) % kept]
        third = names[(index + 2) % kept]
        base = tmp_path / ("r%d" % index)
        base.mkdir()
        _git_run(["init", "-q", "-b", name, "."], base)
        _assert_written_form(base, name)
        (base / "f.txt").write_text("x\n", encoding="utf-8")
        _git_run(["add", "."], base)
        _git_run(["-c", "user.email=t@t", "-c", "user.name=T",
                  "commit", "-qm", "one"], base)
        _assert_written_form(base, name)
        _git_run(["pack-refs", "--all"], base)
        _assert_written_form(base, name)
        _git_run(["checkout", "-q", "--detach"], base)
        _assert_detached_form(base)
        _git_run(["worktree", "add", "-q", "-b", other, "wt"], base)
        _assert_written_form(base / "wt", other)
        _git_run(["symbolic-ref", "HEAD", "refs/heads/" + third], base)
        _assert_written_form(base, third)
    print("%d drawn names kept by git check-ref-format --branch, six states "
          "each" % kept)


def test_names_git_refuses_are_never_answered(repo):
    """The refusal list's direct rows, planted as the whole ``HEAD`` with the
    loose branch file of the name planted beside them, the better to hold
    the name check and not the loose file's absence: the names git cannot
    resolve, git answers nothing at these (``git rev-parse HEAD`` fails,
    measured at 2.50.1 for the ``.lock`` and trailing-dot rows in the
    round's scratch repositories), and the hook answers unreadable. Breaks:
    the ``.lock`` rule dropped from the name check, after which a branch is
    answered for a name that ends in ``.lock``; the ``..`` rule dropped, for
    ``a..b``; the ``@{`` rule dropped, for ``a@{b``."""
    sha = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True, timeout=60,
    ).stdout.strip()
    rows = (
        (b"ref: refs/heads/topic.lock\n", "topic.lock"),
        (b"ref: refs/heads/topic.\n", "topic."),
        (b"ref: refs/heads/.topic\n", ".topic"),
        (b"ref: refs/heads//topic\n", None),  # refs/heads/topic is planted
        (b"ref: refs/heads/topic~x\n", "topic~x"),
        (b"ref: refs/heads/a..b\n", "a..b"),
        (b"ref: refs/heads/a@{b\n", "a@{b"),
    )
    for data, loose_name in rows:
        src = _nest_a_repository(repo, data, sha)
        if loose_name is not None:
            loose = src / ".git" / "refs" / "heads" / loose_name
            loose.parent.mkdir(parents=True, exist_ok=True)
            loose.write_text(sha + "\n", encoding="utf-8")
        answer = gitfs.head_name(src / ".git")
        assert answer is None, (data, answer)
        assert gitfs.branch(src) is None, (data,)
        assert gitfs.head_sha(src) is None, (data,)
        assert _git_head(src) is None, (data,)


def test_head_tail_newline_variants_answer_none(repo):
    """A ``HEAD`` whose symref's tail is not exactly one newline is a form
    git writes nowhere: the rows with no newline at all, a carriage return
    and newline, and a second newline — each a tail git's own ref reader
    reads as the same branch, so the differential is one-sided and only the
    reader's refusals hold it — answer no name and no branch (the finding
    fix-git-forms-C1-3). Break: the tail stripped with ``rstrip``, under
    which every row answers ``topic``."""
    rows = (
        ("no-newline", b"ref: refs/heads/topic"),
        ("crlf", b"ref: refs/heads/topic\r\n"),
        ("two-newlines", b"ref: refs/heads/topic\n\n"),
    )
    sha = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True, timeout=60,
    ).stdout.strip()
    for name, data in rows:
        src = _nest_a_repository(repo, data, sha)
        assert gitfs.head_name(src / ".git") is None, (name, data)
        assert gitfs.branch(src) is None, (name, data)
        assert gitfs.head_sha(src) is None, (name, data)


def test_a_linked_worktrees_private_refs_are_not_read(repo):
    """A linked worktree's own git directory may carry a ``refs/heads`` file
    and a ``packed-refs`` of its own; git reads a branch's ref from the
    common directory only (refs/files-backend.c ``files_ref_path``), and the
    reader answers what git answers there — nothing while the common file is
    a symbolic ref, whatever the private files hold, and the common id where
    the common file is one. The private files are planted with a *second*
    commit's id, one that differs from the common file's, so that an answer
    read from the private store cannot masquerade as git's (the finding
    widen-rules-order-r5-C1-1). Break: the private directory sought before
    the common one, after which the private id is answered where git answers
    the common one."""
    git("git branch develop", repo)
    git("git worktree add -q -b story/S-9.01 wt", repo)
    worktree = repo / "wt"
    private = gitfs.git_dir(worktree)
    assert private is not None
    sha = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "develop"],
        check=True, capture_output=True, text=True, timeout=60,
    ).stdout.strip()
    # a second commit, on no branch: an id that differs from the common one
    second = subprocess.run(
        ["git", "-C", str(repo), "commit-tree", "HEAD^{tree}", "-m", "second"],
        check=True, capture_output=True, text=True, timeout=60,
    ).stdout.strip()
    assert second != sha and len(second) == 40
    git("git symbolic-ref refs/heads/story/S-9.01 refs/heads/develop", repo)
    assert _git_abbrev(worktree) == "develop"

    # the private loose file, an id: never read for the answer
    private_ref = private / "refs" / "heads" / "story" / "S-9.01"
    private_ref.parent.mkdir(parents=True, exist_ok=True)
    private_ref.write_text(second + "\n", encoding="utf-8")
    assert gitfs.head_name(private) is None
    assert gitfs.branch(worktree) is None
    assert gitfs.head_sha(worktree) is None

    # the private loose file, a symbolic ref, and a private packed-refs:
    # never read for the answer either
    private_ref.write_bytes(b"ref: refs/heads/topic\n")
    assert gitfs.head_name(private) is None
    private_ref.unlink()
    (private / "packed-refs").write_bytes(
        ("# pack-refs with: peeled fully-peeled sorted \n"
         + second + " refs/heads/story/S-9.01\n").encode("utf-8"))
    assert gitfs.head_name(private) is None
    assert gitfs.head_sha(worktree) is None

    # with the common file an id again — the form git writes — the answer
    # equals git's own, the common one and not the private id beside it
    # (written as bytes: an update-ref would dereference the symbolic ref
    # and move develop instead)
    (repo / ".git" / "refs" / "heads" / "story" / "S-9.01").write_text(
        sha + "\n", encoding="utf-8")
    assert _git_abbrev(worktree) == "story/S-9.01"
    assert gitfs.head_name(private) == ("branch", "story/S-9.01")
    assert gitfs.branch(worktree) == "story/S-9.01"
    assert gitfs.head_sha(worktree) == _git_head(worktree) == sha != second


def test_packed_refs_carriage_return_rows_answer_none(repo):
    """A ``packed-refs`` is read on newlines only and only when it ends with
    one: the rows a lone carriage return breaks — ``<id> refs/heads/zz\\r\\n``
    and ``<id> refs/heads/zz\\rjunk\\n``, which git ignores the ref as
    broken over (``git rev-parse HEAD`` answers nothing), and unterminated
    last lines — ``<id> refs/heads/zz\\r`` and, with neither a final newline
    nor a carriage return in the tail, ``<header>\\n<id> refs/heads/mm\\n<id>
    refs/heads/zz`` — which git dies over ('unterminated line in
    .git/packed-refs', asserted) — give the branch no id (the ruling on the
    finding widen-rules-order-r5-C1-1). Breaks: ``splitlines`` restored,
    which cuts at the carriage return too and answers the id; the
    final-newline check dropped, under which the unterminated last line is
    chopped or kept and its id answered."""
    sha = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True, timeout=60,
    ).stdout.strip()
    header = b"# pack-refs with: peeled fully-peeled sorted \n"
    rows = (
        ("crlf", header + sha.encode() + b" refs/heads/zz\r\n"),
        ("crjunk", header + sha.encode() + b" refs/heads/zz\rjunk\n"),
        ("unterminated", header + sha.encode() + b" refs/heads/zz\r"),
    )
    for name, packed in rows:
        src = _nest_a_repository(repo, b"ref: refs/heads/zz\n", sha)
        (src / ".git" / "refs" / "heads" / "topic").unlink()
        (src / ".git" / "packed-refs").write_bytes(packed)
        assert gitfs.head_sha(src) is None, (name, packed)
        assert _git_head(src) is None, (name, packed)

    # an unterminated last line with no carriage return in it either: git
    # dies over the file, and the reader answers no id
    src = _nest_a_repository(repo, b"ref: refs/heads/zz\n", sha)
    (src / ".git" / "refs" / "heads" / "topic").unlink()
    packed = header + sha.encode() + b" refs/heads/mm\n" + sha.encode() + \
        b" refs/heads/zz"
    (src / ".git" / "packed-refs").write_bytes(packed)
    assert gitfs.head_sha(src) is None, packed
    died = subprocess.run(
        ["git", "-C", str(src), "rev-parse", "HEAD"],
        capture_output=True, text=True, timeout=60,
    )
    assert died.returncode == 128, (died.returncode, died.stderr)
    assert "unterminated line in .git/packed-refs" in died.stderr, died.stderr


def test_packed_refs_whole_file_in_the_written_form(repo):
    """A ``packed-refs`` answers an id only when the whole file is in the
    form git writes: the header line, when one stands first, exactly git's
    own; records of one id and one space and the full ref name, the names
    strictly ascending — a name written twice is answered by git with
    whichever duplicate its binary search lands on, in these rows the first
    of the two, and the reader refuses the file rather than choose; an
    upper-case id is not a form git writes, though git reads one
    (measured, and asserted here for the differential). Breaks: the
    ascending check dropped, under which a duplicate's id is
    answered; the id lowered, under which the upper-case row answers."""
    sha = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True, timeout=60,
    ).stdout.strip()
    second = subprocess.run(
        ["git", "-C", str(repo), "commit-tree", "HEAD^{tree}", "-m", "second"],
        check=True, capture_output=True, text=True, timeout=60,
    ).stdout.strip()
    assert second != sha and len(second) == 40
    header = b"# pack-refs with: peeled fully-peeled sorted \n"

    # the branch's name twice, with the header and without: no id at all
    for name, packed in (
        ("with-header", header + sha.encode() + b" refs/heads/mm\n"
         + second.encode() + b" refs/heads/zz\n"
         + sha.encode() + b" refs/heads/zz\n"),
        ("without-header", sha.encode() + b" refs/heads/mm\n"
         + second.encode() + b" refs/heads/zz\n"
         + sha.encode() + b" refs/heads/zz\n"),
    ):
        src = _nest_a_repository(repo, b"ref: refs/heads/zz\n", sha)
        (src / ".git" / "refs" / "heads" / "topic").unlink()
        (src / ".git" / "packed-refs").write_bytes(packed)
        assert gitfs.head_sha(src) is None, (name, packed)
        # git answers whichever duplicate its binary search lands on — here
        # the first zz record, not the file's last line
        assert _git_head(src) == second, (name,)

    # an upper-case id: git reads it and prints it lower-cased; the reader
    # answers no id, for git writes none
    src = _nest_a_repository(repo, b"ref: refs/heads/zz\n", sha)
    (src / ".git" / "refs" / "heads" / "topic").unlink()
    (src / ".git" / "packed-refs").write_bytes(
        header + b"A" + sha.encode()[1:].upper() + b" refs/heads/zz\n")
    assert gitfs.head_sha(src) is None
    git_answered = subprocess.run(
        ["git", "-C", str(src), "rev-parse", "HEAD"],
        capture_output=True, text=True, timeout=60,
    )
    assert git_answered.returncode == 0, git_answered.stderr
    assert git_answered.stdout.strip() == \
        ("A" + sha[1:].upper()).lower(), git_answered.stdout


def test_peel_behind_any_record_and_only_there(repo):
    """A peeled ``^<id>`` line is taken directly behind any record line,
    whatever the record's ref name, and behind nothing else: git 2.50.1's
    ``pack-refs --all`` peels every record whose object is an annotated tag
    — with ``refs/original/refs/tags/v1`` of the tag beside it, the file git
    itself writes carries a peel behind the ``refs/original`` record, and
    ``head_sha`` answers git's own id over that file (the finding
    fix-git-forms-C2-2; measured, where the base cfc488da answered the id and
    the round's ``_packed_id`` answered none). A ``^`` line directly behind
    the header, two ``^`` lines in a row, and a peel of no id are no form
    git writes and answer no id, whatever a lookup over their bytes answers
    (measured). Breaks: the ``refs/tags`` condition restored, under which
    the measured file answers no id; the peel id unchecked in the writer,
    under which the no-id peel answers."""
    sha = _git_head(repo)
    assert sha is not None
    subprocess.run(["git", "-C", str(repo), "tag", "-a", "v1", "-m", "v1"],
                   check=True, capture_output=True, timeout=60)
    tag_id = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "v1"],
        check=True, capture_output=True, text=True, timeout=60,
    ).stdout.strip()
    subprocess.run(
        ["git", "-C", str(repo), "update-ref",
         "refs/original/refs/tags/v1", tag_id],
        check=True, capture_output=True, timeout=60,
    )
    subprocess.run(["git", "-C", str(repo), "pack-refs", "--all"],
                   check=True, capture_output=True, timeout=60)
    packed = (repo / ".git" / "packed-refs").read_bytes()
    original = tag_id.encode() + b" refs/original/refs/tags/v1\n"
    at = packed.find(original)
    assert at >= 0, packed  # git peeled the refs/original record too
    assert packed[at + len(original):].startswith(b"^" + sha.encode()), packed

    # git's own file, planted wholesale, answers git's own id
    src = _nest_a_repository(repo, b"ref: refs/heads/main\n", sha)
    shutil.rmtree(src / ".git" / "refs" / "heads")
    (src / ".git" / "packed-refs").write_bytes(packed)
    assert gitfs.head_sha(src) == _git_head(src) == sha, packed

    # a ^ behind the header, a second ^ behind a ^, and a peel of no id:
    # no form git writes, so the reader refuses the file whatever a lookup
    # over its bytes would answer
    for name, rows in (
        ("peel-after-header",
         b"^" + sha.encode() + b"\n"
         + sha.encode() + b" refs/heads/zz\n"),
        ("peel-twice",
         sha.encode() + b" refs/heads/zz\n"
         + b"^" + sha.encode() + b"\n^" + sha.encode() + b"\n"),
        ("peel-not-an-id",
         sha.encode() + b" refs/heads/zz\n^not-an-id\n"),
    ):
        src = _nest_a_repository(repo, b"ref: refs/heads/zz\n", sha)
        shutil.rmtree(src / ".git" / "refs" / "heads")
        (src / ".git" / "packed-refs").write_bytes(
            b"# pack-refs with: peeled fully-peeled sorted \n" + rows)
        assert gitfs.head_sha(src) is None, (name,)


def test_branch_through_a_spaced_pointer_is_gits(repo):
    """``project.read_branch`` resolves the ``.git`` pointer through the one
    reader (:func:`gitfs.git_dir`), so a pointer of ``gitdir: <admin> \\n``
    — one trailing space, the path's own — reads the spaced administrative
    directory's branch, which is what git answers too, while a stripped
    reading answers the unspaced original's (the finding
    fix-git-forms-C2-4). Break: the pointer stripped with ``str.strip``
    again, under which the original's branch is answered."""
    from vsdd import project

    git("git worktree add -q -b story/S-9.01 wt", repo)
    git("git branch develop", repo)
    worktree = repo / "wt"
    admin = gitfs.git_dir(worktree)
    assert admin is not None
    original_pointer = (worktree / ".git").read_bytes()
    spaced = Path(str(admin) + " ")
    try:
        shutil.copytree(admin, spaced, symlinks=True,
                        ignore_dangling_symlinks=True)
        (spaced / "HEAD").write_bytes(b"ref: refs/heads/develop\n")
        (worktree / ".git").write_bytes(
            ("gitdir: " + str(admin) + " \n").encode("utf-8"))
        asked = subprocess.run(
            ["git", "-C", str(worktree), "symbolic-ref", "-q", "--short",
             "HEAD"],
            capture_output=True, text=True, timeout=60,
        )
        assert asked.returncode == 0 and asked.stdout.strip() == "develop", \
            (asked.returncode, asked.stdout, asked.stderr)
        assert gitfs.branch(worktree) == "develop"
        assert project.read_branch(worktree) == "develop"
    finally:
        (worktree / ".git").write_bytes(original_pointer)
        shutil.rmtree(spaced, ignore_errors=True)


def test_main_checkout_through_the_pointer_half(repo):
    """``project.main_checkout`` resolves the ``.git`` pointer through the
    pointer half (:func:`gitfs.pointer_dir`), so a pointer not in the form
    git writes — the no-space ``gitdir:<admin>`` among them — names no main
    checkout, which is git's own verdict too: git refuses the file outright
    ('invalid gitfile format', measured at 2.50.1). A pointer in the written
    form resolves to the main checkout (the finding fix-git-forms-C2-4).
    Break: the stripped reading restored in ``main_checkout``, under which
    the no-space pointer answers."""
    from vsdd import project

    git("git worktree add -q -b story/S-9.01 wt", repo)
    worktree = repo / "wt"
    admin = gitfs.git_dir(worktree)
    assert admin is not None
    assert project.main_checkout(worktree) == repo
    original_pointer = (worktree / ".git").read_bytes()
    admin_ns = Path(str(admin) + "-nospace")
    try:
        shutil.copytree(admin, admin_ns, symlinks=True,
                        ignore_dangling_symlinks=True)
        (worktree / ".git").write_bytes(
            ("gitdir:" + str(admin_ns) + "\n").encode("utf-8"))
        asked = subprocess.run(
            ["git", "-C", str(worktree), "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, timeout=60,
        )
        assert asked.returncode != 0, (asked.stdout, asked.stderr)
        assert "invalid gitfile format" in asked.stderr, asked.stderr
        assert project.main_checkout(worktree) is None
    finally:
        (worktree / ".git").write_bytes(original_pointer)
        shutil.rmtree(admin_ns, ignore_errors=True)


def test_worktree_main_takes_the_spaced_pointer_and_refuses_the_no_space_one(repo):
    """``project._worktree_main``, the finder's own reading of the pointer,
    takes what git follows: a spaced pointer ``gitdir: <admin> \\n`` — one
    trailing space, the path's own, with the spaced administrative directory
    at hand — gives the main checkout git answers, while the no-space pointer
    ``gitdir:<admin>`` is a form git refuses ('invalid gitfile format',
    measured) and names none. The finder reads at least what git reads, and
    the no-space pointer is not among it (the ruling on the finding
    fix-git-forms-r2-C2-1). Break: the exact prefix loosened to
    ``gitdir:`` with the target's leading spaces stripped, under which the
    no-space pointer answers."""
    from vsdd import project

    git("git worktree add -q -b story/S-9.01 wt", repo)
    worktree = repo / "wt"
    admin = gitfs.git_dir(worktree)
    assert admin is not None
    original_pointer = (worktree / ".git").read_bytes()
    spaced = Path(str(admin) + " ")
    admin_ns = Path(str(admin) + "-nospace")
    try:
        shutil.copytree(admin, spaced, symlinks=True,
                        ignore_dangling_symlinks=True)
        (worktree / ".git").write_bytes(
            ("gitdir: " + str(admin) + " \n").encode("utf-8"))
        asked = subprocess.run(
            ["git", "-C", str(worktree), "rev-parse", "--git-dir"],
            capture_output=True, text=True, timeout=60,
        )
        assert asked.returncode == 0, asked.stderr
        git_main = Path(asked.stdout.strip()).parents[2]
        answered = project._worktree_main(worktree)
        assert answered is not None, asked.stdout
        assert os.path.realpath(answered) == os.path.realpath(git_main)
    finally:
        (worktree / ".git").write_bytes(original_pointer)
        shutil.rmtree(spaced, ignore_errors=True)
    try:
        shutil.copytree(admin, admin_ns, symlinks=True,
                        ignore_dangling_symlinks=True)
        (worktree / ".git").write_bytes(
            ("gitdir:" + str(admin_ns) + "\n").encode("utf-8"))
        asked = subprocess.run(
            ["git", "-C", str(worktree), "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, timeout=60,
        )
        assert asked.returncode != 0, (asked.stdout, asked.stderr)
        assert "invalid gitfile format" in asked.stderr, asked.stderr
        assert project._worktree_main(worktree) is None
    finally:
        (worktree / ".git").write_bytes(original_pointer)
        shutil.rmtree(admin_ns, ignore_errors=True)


def assert_fatal_refusal(returncode: int, stderr: str) -> None:
    """The answer of git to a malformed ``.git`` pointer, held as the
    refusal it is and not as one version's sentence: the command fails and
    its stderr begins ``fatal:``. The recorded wordings, both at exit 128:
    git 2.43.0 (a Linux container) and 2.50.1 (Apple Git-155) answer
    ``fatal: not a git repository: ...``; git 2.56.1 on both hosted images
    answers ``fatal: gitfile does not point to a valid repository:
    <the worktree>/.git`` (read from the logs of the hosted run
    46950733850; no git of 2.56 stands on the machine this test runs on)."""
    assert returncode != 0, (returncode, stderr)
    assert stderr.lstrip().startswith("fatal:"), stderr


def test_a_pointer_with_a_nul_is_taken_and_guarded(repo):
    """A ``.git`` pointer whose path carries a NUL — a byte git never writes,
    and one it reads the file cut at, refusing the cut place — is no form
    the pointer's writer gives: the pointer half answers nothing, the
    project readers answer ``None``, and ``gitfs.git_dir`` takes the place
    for the pointer file's own sake, the guarded verdict (the finding
    fix-git-forms-C2-1). What the refusal reads varies with git's version
    (git 2.43.0 and 2.50.1: ``not a git repository``; git 2.56.1 on the
    hosted images: ``gitfile does not point to a valid repository``), so
    the test holds the refusal, not the words (ORCH-144). Break: the NUL
    refusal dropped from the writer, under which the pointer half answers
    the NUL path and the readers follow it."""
    from vsdd import project

    git("git worktree add -q -b story/S-9.01 wt", repo)
    worktree = repo / "wt"
    admin = gitfs.git_dir(worktree)
    assert admin is not None
    original_pointer = (worktree / ".git").read_bytes()
    try:
        (worktree / ".git").write_bytes(
            ("gitdir: ../m/.git/wo\x00rktrees/w1\n").encode("utf-8"))
        asked = subprocess.run(
            ["git", "-C", str(worktree), "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, timeout=60,
        )
        assert_fatal_refusal(asked.returncode, asked.stderr)
        assert gitfs.pointer_dir(worktree) is None
        assert gitfs.git_dir(worktree) == worktree / ".git"
        assert project.read_branch(worktree) is None
        assert project.main_checkout(worktree) is None
    finally:
        (worktree / ".git").write_bytes(original_pointer)


def test_git_dir_survives_a_raising_candidate_test(repo, monkeypatch):
    """A candidate whose own test raises — the ``ValueError`` of a path with
    an embedded NUL among them, an ``OSError`` of the candidate's reading —
    is answered by :func:`gitfs.git_dir` as the pointer file itself, the
    guarded verdict, and the place still stops the worktree walk: the
    exception names no git directory and never rides out to the runner (the
    finding fix-git-forms-C2-1). Break: the catching branch removed, under
    which the exception reaches the caller."""
    git("git worktree add -q -b story/S-9.01 wt", repo)
    worktree = repo / "wt"
    pointer = worktree / ".git"
    for boom in (ValueError, OSError):
        def raising(_place, _boom=boom):
            raise _boom("measured")
        monkeypatch.setattr(gitfs, "is_git_directory", raising)
        try:
            assert gitfs.git_dir(worktree) == pointer
            assert gitfs.worktree_root(worktree) == worktree
        finally:
            monkeypatch.undo()


@pytest.mark.skipif(hasattr(os, "geteuid") and os.geteuid() == 0,
                    reason="root reads a file of mode 000")
def test_an_unreadable_pointer_file_answers_none(repo):
    """A ``.git`` pointer file that cannot be read at all (mode 000): the
    readers of a branch and of the main checkout answer ``None`` — the
    ``OSError`` of the pointer half is the place's own and is passed as no
    answer, never a crash (the finding fix-git-forms-r2-C2-2). Break: the
    try around ``pointer_dir`` removed in either reader, which raises
    ``PermissionError``."""
    from vsdd import project

    git("git worktree add -q -b story/S-9.01 wt", repo)
    worktree = repo / "wt"
    pointer = worktree / ".git"
    mode = pointer.stat().st_mode
    pointer.chmod(0o000)
    try:
        assert project.read_branch(worktree) is None
        assert project.main_checkout(worktree) is None
    finally:
        pointer.chmod(mode)


def test_an_unreadable_common_dir_answers_none(repo):
    """A linked worktree whose ``commondir`` exists but cannot be read (mode
    000): the ref store is unknown, and the name ``HEAD`` carries is
    unanswered — ``head_name`` answers ``None``, which merge-guard judges a
    guarded branch (the finding widen-rules-order-r7-C1-2). Break: the
    OSError read as absence, under which the worktree's own directory
    becomes the ref store and a branch is answered where git answers
    through the common one."""
    git("git worktree add -q -b story/S-9.01 wt", repo)
    worktree = repo / "wt"
    gitdir = gitfs.git_dir(worktree)
    assert gitdir is not None
    commondir = gitdir / "commondir"
    assert commondir.read_bytes() == b"../..\n"
    commondir.chmod(0o000)
    try:
        assert gitfs.head_name(gitdir) is None
    finally:
        commondir.chmod(0o644)
    assert gitfs.head_name(gitdir) == ("branch", "story/S-9.01")
    assert _git_abbrev(worktree) == "story/S-9.01"


def test_an_unreadable_ref_store_answers_none(repo):
    """``refs/heads`` at mode 000 (an EACCES on the stat of the branch's own
    ref) leaves even a ``HEAD`` of the written form unanswered, and a
    ``packed-refs`` line that carries the ref under a first field that is no
    id answers ``None``, never the line's first field (the finding
    widen-rules-order-r5-C1-1). Breaks: an OSError other than absence read
    as ``not here``; the packed id unchecked."""
    sha = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True, timeout=60,
    ).stdout.strip()

    # refs/heads at mode 000: the stat of the branch's own ref fails
    src = _nest_a_repository(repo, b"ref: refs/heads/topic\n", sha)
    heads = src / ".git" / "refs" / "heads"
    heads.chmod(0o000)
    try:
        assert gitfs.head_name(src / ".git") is None
        assert gitfs.branch(src) is None
        assert gitfs.head_sha(src) is None
    finally:
        heads.chmod(0o755)

    # a packed-refs line whose first field is no lower-case hexadecimal id
    src = _nest_a_repository(repo, b"ref: refs/heads/topic\n", sha)
    dot = src / ".git"
    (dot / "refs" / "heads" / "topic").unlink()
    (dot / "packed-refs").write_bytes(
        b"# pack-refs with: peeled fully-peeled sorted \n"
        + b"XYZ refs/heads/topic\n")
    answer = gitfs.head_name(dot)
    assert answer is not None and answer[0] == "branch" and answer[1] == "topic"
    assert gitfs.head_sha(src) is None

    # a packed-refs that exists but cannot be read: the branch is unknown
    (dot / "packed-refs").chmod(0o000)
    try:
        assert gitfs.head_name(dot) is None
        assert gitfs.head_sha(src) is None
    finally:
        (dot / "packed-refs").chmod(0o644)


def test_refname_check_equals_gits():
    """``gitfs._refname_ok`` holds exactly what the installed git's
    ``check-ref-format`` accepts for ``refs/heads/<name>``: over every byte
    1 to 255 inside ``a<b>b``, and over a grammar of ``a . / @ { ] - .lock
    x`` up to four units — exhaustive to two, drawn to four (the finding
    widen-rules-order-r7-C1-1, whose one differing byte was ``]``, which git
    accepts and the check refused). Break: ``]`` put back into the refused
    bytes, after which the sweep and the grammar disagree with git."""
    def git_accepts(name: bytes) -> bool:
        asked = subprocess.run(
            [b"git", b"check-ref-format", b"refs/heads/" + name],
            capture_output=True, timeout=60,
        )
        return asked.returncode == 0

    def agree(name: bytes, missed: list) -> None:
        if gitfs._refname_ok(name) != git_accepts(name):
            missed.append(name)

    missed: list = []
    for code in range(1, 256):
        agree(b"a" + bytes([code]) + b"b", missed)
    assert not missed, missed

    units = (b"a", b".", b"/", b"@", b"{", b"]", b"-", b".lock", b"x")
    rng = random.Random(_DIFFERENTIAL_SEED + 3)
    names = [b"".join(mixture) for length in (1, 2)
             for mixture in itertools.product(units, repeat=length)]
    wide = list(itertools.product(units, repeat=3)) + \
        list(itertools.product(units, repeat=4))
    names += [b"".join(mixture) for mixture in rng.sample(wide, 300)]
    for name in names:
        agree(name, missed)
    assert not missed, missed
    assert gitfs._refname_ok(b"a]b") and git_accepts(b"a]b")
