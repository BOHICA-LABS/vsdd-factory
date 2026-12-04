"""The tests of the round linux-reds (launch/linux-reds.json, 2026-12-03).

Each entry of the round took its changed test's closing check into a
helper; this module holds that helper's own test, held on any machine, so
the break of the entry is measured here and not only on the machine whose
conditions the round's reds answered. Entry one (ORCH-176, the variant
differential's closing loop), entry two (ORCH-177, the chain builder's
swept cut), entry three (ORCH-178, the merge guard's story-worktree row,
whose two outcomes are told by a helper) and entry four (ORCH-179, the
real-curl test's port span). What only another machine can show — the
eight variant placements weighed, and the first outcome of the merge
guard's row on a git that moves develop through the link — stays with the
round's own test files.
"""

from __future__ import annotations

import inspect
import subprocess
import sys

import pytest

from tests.hooks.test_walls_read_rule import (
    VARIANT_CLOSED_AT_PLACEMENTS,
    _closed_rows_hold,
    _walked_chains,
)
from tests.unit import test_jobs_rest_ready


def test_closed_rows_hold_skips_unweighed_and_checks_weighed():
    """The variant differential's closing check (finding ORCH-176): with no
    placement weighed it raises nothing — the labels are passed over
    instead of indexed, which is the KeyError this round repairs — and
    with one placement weighed a listed row that was refused while rg
    printed nothing is held; a row git of the machine does not close, so
    to speak, raises. A break that takes the label filter out of the
    helper fails the no-placement call."""
    _closed_rows_hold({}, {}, "factory-project")

    # one placement weighed: every listed row of that label is generated
    # there, as the real place_globs holds them
    label = VARIANT_CLOSED_AT_PLACEMENTS[0][1][0]
    rows = [glob_field.replace("factory-project", "factory-project")
            for glob_field, labels in VARIANT_CLOSED_AT_PLACEMENTS
            if label in labels]
    place_globs = {label: rows}
    weighed = {(label, named): (True, False) for named in rows}
    _closed_rows_hold(place_globs, weighed, "factory-project")
    for violating_name in rows:
        violating = {(label, named): (True, False) for named in rows}
        violating[(label, violating_name)] = (False, True)
        with pytest.raises(AssertionError):
            _closed_rows_hold(place_globs, violating, "factory-project")


def test_walked_chains_swept_cut_matches_whole():
    """The chain builder of the main differential reads a cut the sweep
    supplies by its whole match (finding ORCH-177): a suffix tail that only
    begins with a component the path repeats cuts nothing off, so the
    chains of a printed line under a spelling whose first component stands
    in it twice are the chains of the same line under a spelling without
    the repeat — the empty chain alone, what the plain spelling's run
    yields. Measured beside the real rg pipeline on 2026-12-03: the plain
    root and a root that repeats ``tmp`` gave the same 39 globs under the
    fix, and 66 under the base, the difference the run's own trunk. A
    break that reads a swept cut by its common prefix brings the trunk
    back and fails here."""
    def suffix_cuts(spelling):
        parts = tuple(part for part in spelling.split("/") if part)
        return [parts[k:] for k in range(len(parts) + 1)]

    repeated = "/tmp/wf/tmp/f1/factory-project"
    plain = "/tmp/wf/other/f1/factory-project"
    chains_repeated = _walked_chains(
        [repeated + "/.factory/holdout.rs:1:attacker"],
        "", repeated, suffix_cuts(repeated),
    )
    chains_plain = _walked_chains(
        [plain + "/.factory/holdout.rs:1:attacker"],
        "", plain, suffix_cuts(plain),
    )
    assert chains_repeated == chains_plain == [()]


def test_develop_moved_or_detached_names_both_states(tmp_path):
    """The helper of the merge guard's story-worktree row answers both
    outcomes the row states, each built here by hand in a scratch
    repository: the commit moved develop, and the commit went to a
    detached HEAD while develop stood — the second what git 2.43.0 writes
    into a worktree whose HEAD is the planted link, measured 2026-12-03,
    and the shape any git gives a plain-file HEAD. No git version is asked
    for and none is named in an assertion. A break that drops the second
    outcome from the helper fails the detached build here."""
    from tests.hooks.test_merge_guard import _develop_moved_or_detached

    def scratch(name):
        repo = tmp_path / name
        repo.mkdir(parents=True)
        subprocess.run(["git", "init", "-q", "-b", "develop", "."],
                       cwd=str(repo), check=True, capture_output=True)
        commit(repo, "base")
        return repo

    def commit(repo, message):
        subprocess.run(
            ["git", "-C", str(repo), "-c", "user.email=t@t", "-c",
             "user.name=T", "commit", "--allow-empty", "-qm", message],
            check=True, capture_output=True,
        )

    def develop_sha(repo):
        out = subprocess.run(["git", "-C", str(repo), "rev-parse", "develop"],
                             check=True, capture_output=True, text=True)
        return out.stdout.strip()

    # the first outcome: develop carries the new commit
    moved = scratch("moved")
    base = develop_sha(moved)
    commit(moved, "next")
    assert _develop_moved_or_detached(moved, moved / ".git", base) == "moved"

    # the second outcome: develop stands, HEAD a plain file holding the
    # new commit's id
    detached = scratch("detached")
    base = develop_sha(detached)
    (detached / ".git" / "HEAD").write_bytes(base.encode() + b"\n")
    commit(detached, "next")
    assert _develop_moved_or_detached(detached, detached / ".git", base) == "detached"

    # neither outcome: develop stands and HEAD keeps the form git writes
    quiet = scratch("quiet")
    base = develop_sha(quiet)
    assert _develop_moved_or_detached(quiet, quiet / ".git", base) == ""


def test_real_curl_takes_a_span_of_its_own():
    """test_real_curl runs in a port span of its own (finding ORCH-179):
    the source derives both ends of the module's range from the locked
    span of ``_free_span_low``, not from the product's default lowest
    port, and the span is exclusive to one line on the machine: a second
    taker of the same span's lock file is refused while the first holds
    it, which is what two lines of the suite that run the test at the same
    moment on one machine must meet. The span stays inside 28130 to 28199
    -- the range the shipped ``env-result`` schema answers on, its
    ``port`` bounded to 28100 to 28199, measured 2026-12-03: a start on a
    port outside the product's own range fails the answer's validation at
    the start's own check. A break that drops the flock lets this test's
    subprocess take the same span, and the exclusivity assertion fails; a
    break that drops the span from test_real_curl fails the source
    assertions here."""
    source = inspect.getsource(test_jobs_rest_ready.test_real_curl)
    assert "_free_span_low()" in source, source
    assert 'setattr(env, "_PORT_LOW", port)' in source, source
    assert 'setattr(env, "_PORT_HIGH", port + 2)' in source, source
    try:
        low = test_jobs_rest_ready._free_span_low()
        assert 28130 <= low and low + 2 <= 28199, low
        # A second taker of the same span's lock is refused while it is held.
        lock = str(test_jobs_rest_ready.SPAN_LOCK_DIR
                   / f"real-curl-span-{low}.lock")
        probe = subprocess.run(
            [sys.executable, "-c",
             "import fcntl, sys\n"
             "door = open(sys.argv[1], 'a')\n"
             "try:\n"
             "    fcntl.flock(door, fcntl.LOCK_EX | fcntl.LOCK_NB)\n"
             "except OSError:\n"
             "    raise SystemExit(0)  # refused: the span is held\n"
             "raise SystemExit(1)  # taken: the holder's lock is missing\n",
             lock],
            capture_output=True, text=True, timeout=60)
        assert probe.returncode == 0, (
            f"the span {low} was not refused to a second taker "
            f"(exit {probe.returncode}): {probe.stderr}")
        taken = [low]
        for _ in range(8):
            other = test_jobs_rest_ready._free_span_low()
            assert 28130 <= other and other + 2 <= 28199, other
            assert other not in taken, taken  # a held span is passed over
            taken.append(other)
    finally:
        while test_jobs_rest_ready.HELD_SPANS:
            test_jobs_rest_ready.HELD_SPANS.pop().close()
