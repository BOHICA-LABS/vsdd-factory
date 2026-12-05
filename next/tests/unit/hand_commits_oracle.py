"""The differential oracle of the hand-commit listing (plan
widen/wave-6/hand-commits-1.md 5.4 (1), T7): 40 seeded histories, each a
mix of a ``--no-ff`` delivery, a squash, a hand commit, a hand merge, a
release commit and an ``unreviewed`` adoption, on real repositories. As it
makes each commit the oracle notes whether a record holds it;
:func:`vsdd.state.handcommits.listing` must name exactly the others —
judged by git itself, never by a second listing.
"""

from __future__ import annotations

import random
import subprocess
from pathlib import Path

from . import hand_commits_project as hp

CYCLE = "c-1"
AUTHORS = (
    ("Bob Field", "bob@example.test"),
    ("Ada Quarry", "ada@example.test"),
    ("Zoé Lemaître", "zoe@example.test"),
)

#: The six kinds every history holds once, in an order that varies by seed.
KINDS = ("delivery", "squash", "hand", "hand_merge", "release", "unreviewed")


def seeded_history(seed: int, tmp_root: Path) -> tuple:
    """History number ``seed`` on its own repository under ``tmp_root``:
    ``(history, start, recorded)``, where ``start`` is the closed wave's
    round the listing measures from and ``recorded`` the set of ids a
    record holds."""
    history = hp.make(tmp_root / f"h{seed:02d}", cycle=CYCLE,
                      name=f"hist{seed:02d}")
    recorded: set = set()
    start = history.head
    for index, kind in enumerate(_order(seed)):
        author = AUTHORS[(seed + index) % len(AUTHORS)]
        if kind == "delivery":
            side = _side(history, seed, index)
            hp.commit(history, {f"work{index}.txt": "x\n"},
                      f"the story's work {index}", author=author, repo=side)
            merged = hp.merge(history, _branch(seed, index),
                              f"merge S-{seed}.{index}", author=author)
            hp.delivery(history, f"S-{seed}.{index:02d}", merged_sha=merged,
                        landed=[merged], base=start)
            recorded.add(merged)
        elif kind == "squash":
            sha = hp.commit(history, {f"squash{index}.txt": "x\n"},
                            f"a squash delivery {index}", author=author)
            hp.delivery(history, f"S-{seed}.{index:02d}", merged_sha=sha,
                        landed=[sha], base=start)
            recorded.add(sha)
        elif kind == "hand":
            sha = hp.commit(history, {f"hand{index}.txt": "x\n"},
                            f"a teammate's commit {index}", author=author)
            _ = sha  # in no record
        elif kind == "hand_merge":
            side = _side(history, seed, index)
            hp.commit(history, {f"side{index}a.txt": "a\n"},
                      f"side one {index}", author=author, repo=side)
            hp.commit(history, {f"side{index}b.txt": "b\n"},
                      f"side two {index}", author=author, repo=side)
            hp.merge(history, _branch(seed, index),
                     f"a hand merge {index}", author=author)
        elif kind == "release":
            sha = hp.commit(history, {f"release{index}.txt": "x\n"},
                            f"a release commit {index}", author=author)
            back = hp.commit(history, {f"back{index}.txt": "x\n"},
                             f"the recorded merge back {index}", author=author)
            hp.release(history, commit=sha, landed=[
                {"branch": "develop", "commit": sha, "pr": ""},
                {"branch": "develop", "commit": back, "pr": ""},
            ])
            recorded.add(sha)
            recorded.add(back)
        else:  # unreviewed: the adoption records nothing; what it put on
            # the branch is listed again (T7: an unreviewed adoption, 1)
            side = _side(history, seed, index)
            landed = hp.commit(history, {f"unrev{index}.txt": "x\n"},
                               f"the outside work {index}", author=author,
                               repo=side)
            merged = hp.merge(history, _branch(seed, index),
                              f"merged outside {index}", author=author)
            hp.delivery(history, f"S-{seed}.{index:02d}", merged_sha=merged,
                        merged_by={"person": author[0], "clone": "l1",
                                   "how": "unreviewed"},
                        landed=[merged], base=start)
            _ = landed  # in no record: the whole delivery is unreviewed
    hp.close_wave(history, "w1", sha=start)
    return history, start, recorded


def expected_hand(history, start: str, recorded: set) -> set:
    """The ids the listing must name: the range's first-parent commits that
    are in no record, judged by git itself."""
    log = subprocess.run(
        ["git", "log", "--first-parent", "--format=%H", f"{start}..{history.head}"],
        cwd=history.root, capture_output=True, text=True, check=True,
    ).stdout.split()
    return {one for one in log if one not in recorded}


def _order(seed: int) -> list:
    """The history's kinds, drawn from the seed: the six kinds once each,
    then a random number of extra hand commits and hand merges, all in a
    random order — every seed a history of its own, no two seeds rotations
    of one shape."""
    rng = random.Random(seed * 613 + 7)
    kinds = list(KINDS)
    for _extra in range(rng.randrange(0, 4)):
        kinds.append(rng.choice(("hand", "hand_merge")))
    rng.shuffle(kinds)
    return kinds


def _branch(seed: int, index: int) -> str:
    return f"side-{seed}-{index}"


def _side(history, seed: int, index: int) -> Path:
    """A side branch of one story, as the delivery's worktree stands: a
    plain linked worktree of the sample."""
    side = history.root.parent / f"wt-{seed}-{index}"
    subprocess.run(["git", "worktree", "add", "-q", str(side), "-b",
                    _branch(seed, index), "HEAD"], cwd=history.root,
                   capture_output=True, text=True, check=True)
    return side
