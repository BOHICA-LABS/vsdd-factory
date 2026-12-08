"""The suite's git starts no background maintenance (ORCH-1283, round
fix-hosted-18).

The pushed trunk's hosted run 47898631409 ended red on one macOS leg by a
race the product has no part in: a test that lists a git directory before
and after the product's call raced with ``git maintenance run --auto`` --
the background maintenance git runs detached behind a commit. Its lock file
``objects/maintenance.lock`` stood for an instant after the seed commit and
was gone by the time the product had answered, so the two listings differed
by one name and nothing of the product had written there.

The suite's session gitconfig (``next/tests/conftest.py``) therefore turns
git's automatic maintenance and automatic garbage collection off for every
git child of the run. In this git's own manual (2.43.0), ``maintenance.auto``
gates the ``git maintenance run --auto`` that a commit and a fetch run
behind their normal work; ``receive.autogc`` runs ``git gc --auto`` on the
receiving side of a push; and ``gc.auto 0`` disables automatic packing and
every other heuristic ``git gc --auto`` would otherwise use -- the keys
written in the session file stop the work itself, not only its detaching.
``gc.autoDetach false`` and ``maintenance.autoDetach false`` stand beside
them so that, where such a task would still run, it runs before the command
returns and not behind a test's back; the second of the two is not named in
the 2.43.0 manual and stops nothing by itself here.

Two tests hold the arrangement, each certain and neither hopeful of luck:
the first reads the git trace of a seed commit run the way the failed test
runs it, under the test process's own environment, and holds that the
commit records no maintenance or garbage-collection child. Before it
believes a 'no start' it holds two things, each against one way the empty
list could be the test's own blindness: that the trace records the commit
itself (``trace: built-in: git commit``) -- the guard against a trace that
records nothing -- and that the same git, in a second scratch repository,
forced by ``-c maintenance.auto=true`` and traced to a file of its own,
leaves a start the parser reads -- the control against a git whose trace
spells its child lines in a form the parser does not read. The second test
reads the session file itself the way a git child reads it (``git config
--file``) and holds every key with its value.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

#: The keys the session gitconfig must hold (ORCH-1283), each with the
#: value a git child of the run must read from it.
KEYS = (
    ("maintenance.auto", "false"),
    ("maintenance.autoDetach", "false"),
    ("gc.auto", "0"),
    ("gc.autoDetach", "false"),
    ("receive.autogc", "false"),
)


def _maintenance_starts(trace: Path) -> list[str]:
    """The background-maintenance children a git trace recorded: the
    ``run_command`` lines that start ``git maintenance run --auto`` or
    ``git gc --auto`` behind the command that was traced. The ordinary
    children of the command (an upload-pack of a fetch, a pack-objects of
    a push) are passed over; only the starts git's own configuration keys
    govern are named."""
    found: list[str] = []
    for line in trace.read_text(encoding="utf-8", errors="replace").splitlines():
        _head, _sep, tail = line.partition("trace: run_command: ")
        child = tail.strip()
        if not child:
            continue
        if "git maintenance run --auto" in child or child.startswith("git gc --auto"):
            found.append(child)
    return found


def test_a_seed_commit_starts_no_background_maintenance(tmp_path):
    """The seed commit the split-race test runs -- ``git commit -q
    --allow-empty -m seed`` under the test process's own environment, with
    the session gitconfig at ``GIT_CONFIG_GLOBAL`` -- is traced by its own
    git, and the trace holds no maintenance and no garbage-collection
    child. On the tree before the round the trace records ``git maintenance
    run --auto`` behind the commit: the detached start whose
    ``objects/maintenance.lock`` made the listing comparisons of the suite
    differ by one name on the hosted run.

    The test first holds that the trace recorded the commit at all
    (``trace: built-in: git commit``): an empty or misdirected trace is a
    measured nothing, not a pass. It then holds that the same git, in a
    second scratch repository under the same environment, forced by
    ``-c maintenance.auto=true`` and traced to a file of its own, leaves a
    start ``_maintenance_starts`` reads. The guard covers a git whose trace
    records nothing of the command; the control covers a git whose trace
    spells its child lines in a form the parser does not read; neither lets
    'no record' stand for 'no start'."""
    control_repo = tmp_path / "control"
    control_repo.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(control_repo)],
                   check=True, capture_output=True)
    control_trace = tmp_path / "control-commit.trace"
    control_env = dict(os.environ, GIT_TRACE=str(control_trace))
    # the forced commit runs under the session's autoDetach keys, so the
    # maintenance work it starts runs before the command returns and leaves
    # no background process behind
    subprocess.run(
        ["git", "-c", "maintenance.auto=true", "commit", "-q",
         "--allow-empty", "-m", "control"],
        cwd=str(control_repo), env=control_env, check=True, capture_output=True)
    forced = _maintenance_starts(control_trace)
    assert forced, (
        "the positive control found no maintenance start the parser reads "
        "even where one was forced by -c maintenance.auto=true: this git's "
        "trace shows no start in a spelling _maintenance_starts reads, so "
        "the empty list measured below would be the parser's deafness and "
        "not the session gitconfig's silence -- extend _maintenance_starts "
        "to the spellings this git's trace writes"
    )
    repo = tmp_path / "seeded"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)],
                   check=True, capture_output=True)
    trace = tmp_path / "seed-commit.trace"
    env = dict(os.environ, GIT_TRACE=str(trace))
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "seed"],
                   cwd=str(repo), env=env, check=True, capture_output=True)
    recorded = trace.read_text(encoding="utf-8", errors="replace")
    assert "trace: built-in: git commit" in recorded, (
        "the trace the test reads holds no line for the seed commit itself "
        "('trace: built-in: git commit'): git recorded nothing of the "
        "command here, so the absence of maintenance starts below measures "
        "nothing -- point GIT_TRACE at the file this test reads and let "
        "that git record the commit ('no record' is no evidence of 'no "
        "start')"
    )
    started = _maintenance_starts(trace)
    assert not started, (
        "the seed commit started git's own background maintenance although "
        "the session gitconfig turns it off (ORCH-1283): "
        + "; ".join(started)
        + ". A detached objects/maintenance.lock inside a scratch "
        "repository's .git is what made a test's before-and-after listing "
        "of that directory differ by one name; read the session gitconfig "
        "in next/tests/conftest.py."
    )


def test_the_session_gitconfig_holds_the_maintenance_keys():
    """The session file ``GIT_CONFIG_GLOBAL`` names -- the file
    ``next/tests/conftest.py`` writes before any test runs -- holds every
    key of the round with its value, read the way a git child of the run
    reads it, so a later edit that drops one from the file's literal turns
    this test red."""
    named = os.environ.get("GIT_CONFIG_GLOBAL")
    assert named, (
        "GIT_CONFIG_GLOBAL is not set: this test reads the session "
        "gitconfig that next/tests/conftest.py writes, and stands under "
        "that conftest"
    )
    conf = Path(named)
    assert conf.exists(), f"the session gitconfig {conf} is not on the disk"
    for key, value in KEYS:
        read = subprocess.run(
            ["git", "config", "--file", str(conf), "--get", key],
            capture_output=True, text=True, check=False)
        got = read.stdout.strip()
        assert read.returncode == 0 and got == value, (
            f"the session gitconfig {conf} does not hold {key} = {value} "
            f"(ORCH-1283): git config --file answers exit "
            f"{read.returncode}, {got!r}"
        )
