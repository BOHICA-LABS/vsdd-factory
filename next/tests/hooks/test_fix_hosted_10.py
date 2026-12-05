"""The guard's walk survives a directory it cannot scan (ORCH-544).

The autouse fixture ``origin_refused_asserted`` of ``tests/conftest.py``
reads every event log under a test's own temp folder at its teardown. One
landed test, ``tests/hooks/test_paths_unlistable.py::
test_existing_chain_past_the_path_limit``, builds a directory chain past
the system's path limit under its temp folder: pathlib's recursive glob of
Python 3.11 raises ``OSError`` ``ENAMETOOLONG`` at the scan of such a
directory, and the pathlib of 3.12 and later passes the directory over.
The walk inside ``_refusal_event_files`` states what it does with a
directory it cannot scan, and this file holds the walk from both sides.

The three probes replay the real chain in a child ``pytest``, the way
``tests/unit/test_fix_origin_riders.py`` plays its probes, with one
difference the round demands: the child's ``--basetemp`` stands under a
folder of ``tmp_path_factory`` -- never under this test's own ``tmp_path``,
which the same guard reads at its teardown, and never the shared default
-- so the chain the child builds is removed with the session's temp folder
and the guard finds nothing here. The probes hold the real answers on the
real suite: the guard still fails a test whose project holds an unasserted
refusal beside the chain and names the file, the chain alone answers no
fault, and the marked twin asserts its refusal and answers nothing.

Tests A, B and C call the helper of the suite's own loaded conftest in
this process: the ``tests.conftest`` module object pytest itself imported
and registered as the suite's conftest plugin (no second copy of the file
is loaded); test A asserts that registration on the plugin manager of the
run, an assertion that can fail, not a binding lifted from the import. A
stands in the floor Python's raising glob, B makes the scan of one named
directory of the walk raise and reads the project twice, in ascending and
in descending listing order, and C holds the answer equal to the old glob
line's on a tree both walks can read, its sort held against a directory
listing handed back in reverse name order.
"""

import errno
import json
import os
import subprocess
import sys
from pathlib import Path

from tests.conftest import _refusal_event_files
from tests.hooks.runner_helpers import PLUGIN

#: The one line an event log of the refusal class holds, written the way
#: the guard's own probe writes it.
REFUSAL_LINE = json.dumps({"type": "origin.refused"}) + "\n"

#: A line of another event type, which no assertion owes anything about.
OTHER_LINE = json.dumps({"type": "event.other"}) + "\n"

#: A line that names origin.refused inside a string of another event type,
#: which the guard's own line test and type test let past.
DISGUISED_LINE = (
    json.dumps({"type": "event.other", "note": "origin.refused flew by"}) + "\n"
)

_CHAIN_PROBE = '''\
import json
import os
import pytest


{decoration}def test_chain_past_the_path_limit(tmp_path):
    root = tmp_path / "factory-project"
    root.mkdir()
{plant}    limit = os.pathconf(str(root), "PC_PATH_MAX")
    chain = root
    fd = os.open(root, os.O_RDONLY)
    try:
        for _ in range(100):
            if len(str(chain)) > limit:
                break
            os.mkdir("d" * 200, dir_fd=fd)
            chain = chain / ("d" * 200)
            deeper = os.open("d" * 200, os.O_RDONLY, dir_fd=fd)
            os.close(fd)
            fd = deeper
    finally:
        os.close(fd)
    assert len(str(chain)) > limit, "the chain built here is under the limit"
'''

_CHAIN_PLANT = (
    "    events = tmp_path / 'p' / '.factory' / 'local' / 'events'\n"
    "    events.mkdir(parents=True)\n"
    "    (events / 'x.jsonl').write_text(\n"
    "        json.dumps({'type': 'origin.refused'}) + chr(10),\n"
    "        encoding='utf-8')\n"
)


def _chain_probe(folder: Path, marked: bool, planted: bool) -> Path:
    """One probe test that builds the chain past the path limit under its
    own ``tmp_path``, exactly as
    ``test_existing_chain_past_the_path_limit`` does, beside -- where
    ``planted`` says so -- a reachable event log that holds an unasserted
    ``origin.refused`` line."""
    decoration = "@pytest.mark.origin_refused\n" if marked else ""
    folder.mkdir(parents=True, exist_ok=True)
    probe = folder / "test_probe.py"
    probe.write_text(
        _CHAIN_PROBE.format(
            decoration=decoration,
            plant=_CHAIN_PLANT if planted else "",
        ),
        encoding="utf-8",
    )
    return probe


def _run_child(probe: Path, folder: Path) -> tuple[int, str]:
    """One run of ``pytest`` over the probe from the tree's root, the
    suite's own ``tests.conftest`` loaded as the plugin (the probe lies
    outside the package). The child's temp stands under ``folder``, which
    the caller made with ``tmp_path_factory.mktemp``: no chain and no event
    log of the child is ever written under this test's own ``tmp_path``."""
    next_root = Path(__file__).resolve().parents[2]
    home = folder / "home"
    home.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
         "-p", "tests.conftest", "--basetemp", str(folder / "child"),
         str(probe)],
        cwd=next_root, capture_output=True, text=True, timeout=300,
        env={"HOME": str(home), "PATH": os.environ["PATH"],
             "PYTHONDONTWRITEBYTECODE": "1",
             "PYTHONPATH": str(Path(PLUGIN) / "py")})
    return proc.returncode, proc.stdout


class _OrderedEntries:
    """The entries of one directory, handed back in the order the caller
    chose: a stand-in of ``os.scandir``'s answer, iterable and usable as a
    context manager, the way ``os.walk`` takes it."""

    def __init__(self, entries) -> None:
        self.entries = entries
        self.rest = iter(entries)

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def __iter__(self):
        return iter(self.entries)

    def __next__(self):
        return next(self.rest)


def _scan_in_order(real_scandir, raising_dir, reverse):
    """A stand-in of ``os.scandir`` (which ``os.walk`` looks up on the
    ``os`` module) that raises ``OSError`` ``ENAMETOOLONG`` for the one
    named directory and hands every other directory's entries back sorted
    by name, ascending, or descending when ``reverse`` holds: the listing
    order of the walk under the stand-in is the test's to choose, not the
    filesystem's luck."""
    def stand_in(path="."):
        if raising_dir is not None and os.fspath(path) == str(raising_dir):
            raise OSError(errno.ENAMETOOLONG, os.strerror(errno.ENAMETOOLONG))
        entries = list(real_scandir(path))
        entries.sort(key=lambda entry: entry.name, reverse=reverse)
        return _OrderedEntries(entries)
    return stand_in


# --- the real chain, played in a child pytest ------------------------------------


def test_the_chain_beside_a_refusal_log_is_passed_over(tmp_path_factory):
    """Probe (a), the round's own answer to ORCH-544: a test whose temp
    project holds the chain past the path limit AND a reachable event log
    with an unasserted ``origin.refused`` line is failed by the guard at its
    teardown -- ``1 passed`` and ``1 error`` -- with the guard's sentence
    and the reachable file's relative path in the output, and with neither
    ``File name too long`` nor ``OSError`` anywhere: the walk passes the
    directory it cannot scan over, on the floor Python too."""
    folder = tmp_path_factory.mktemp("fh10-probe-a")
    probe = _chain_probe(folder, marked=False, planted=True)
    code, out = _run_child(probe, folder)
    assert code != 0, out
    assert "1 passed" in out and "1 error" in out, out
    assert "origin.refused event" in out, out
    assert "p/.factory/local/events/x.jsonl" in out, out
    assert "File name too long" not in out, out
    assert "OSError" not in out, out


def test_the_chain_alone_answers_clean(tmp_path_factory):
    """Probe (b): the chain past the path limit alone, no event log -- the
    child answers ``1 passed`` with no error: the guard's walk passes the
    directory it cannot scan over, on the floor Python too."""
    folder = tmp_path_factory.mktemp("fh10-probe-b")
    probe = _chain_probe(folder, marked=False, planted=False)
    code, out = _run_child(probe, folder)
    assert code == 0, out
    assert "1 passed" in out and "1 error" not in out, out


def test_the_chain_beside_a_marked_refusal_answers_nothing(tmp_path_factory):
    """Probe (c): the chain beside the event log, the test marked
    ``@pytest.mark.origin_refused`` because it asserts the refusal -- the
    child answers ``1 passed`` with no error, the guard answering nothing
    for a test that says it asserts what it met."""
    folder = tmp_path_factory.mktemp("fh10-probe-c")
    probe = _chain_probe(folder, marked=True, planted=True)
    code, out = _run_child(probe, folder)
    assert code == 0, out
    assert "1 passed" in out and "1 error" not in out, out


# --- the walk, held on every Python -----------------------------------------------


def test_a_the_helper_survives_an_rglob_that_raises(
    monkeypatch, request, tmp_path_factory
):
    """Test A, the floor Python's glob stood in for wherever this runs:
    ``pathlib.Path.rglob`` itself raises ``ENAMETOOLONG``, as Python 3.11's
    does at a directory past the limit, and the helper still answers the
    one relative path of the refusal log it read and raises nothing (the
    walk does not go by ``rglob`` any more). The module whose helper is
    called is asserted to be the conftest plugin pytest itself registered,
    asked on the plugin manager of this run -- not by an identity between
    the import and itself, which cannot fail. Red on the old line on every
    Python, which called ``rglob`` (ORCH-544)."""
    module = sys.modules.get("tests.conftest")
    assert module is not None, "the suite's conftest is not loaded"
    assert any(
        plugin is module for plugin in request.config.pluginmanager.get_plugins()
    ), "the loaded tests.conftest is not the conftest plugin pytest registered"
    project = tmp_path_factory.mktemp("fh10-A") / "proj"
    events = project / "p" / ".factory" / "local" / "events"
    events.mkdir(parents=True)
    (events / "x.jsonl").write_text(REFUSAL_LINE, encoding="utf-8")
    logs = project / "logs"
    logs.mkdir()
    (logs / "other.jsonl").write_text(OTHER_LINE, encoding="utf-8")

    def raising_rglob(*args, **kwargs):
        raise OSError(errno.ENAMETOOLONG, os.strerror(errno.ENAMETOOLONG))

    monkeypatch.setattr(Path, "rglob", raising_rglob)
    seen = _refusal_event_files(project)
    assert seen == ["p/.factory/local/events/x.jsonl"], seen


def test_b_a_directory_whose_scan_raises_is_passed_over(monkeypatch, tmp_path_factory):
    """Test B: the scan of one named directory of the project raises
    ``ENAMETOOLONG`` out of ``os.scandir`` (which ``os.walk`` looks up on
    the ``os`` module) and every other directory is handed to the real
    function. The project is read twice through the stand-in, once with
    every directory's entries in ascending name order and once in
    descending order, the directory whose scan raises faulting on both
    passes, so the answer is held against the listing order and not
    against the filesystem's luck: in both answers the refusal log at the
    project's top and the one in the sibling directory that scans are
    answered, sorted, the directory whose scan raises is passed over with
    what lies below it, and nothing rises (ORCH-544, its first
    confirmation)."""
    project = tmp_path_factory.mktemp("fh10-B") / "proj"
    beta = project / "beta"
    beta.mkdir(parents=True)
    (beta / "ev.jsonl").write_text(REFUSAL_LINE, encoding="utf-8")
    (project / "top.jsonl").write_text(REFUSAL_LINE, encoding="utf-8")
    broke = project / "broke"
    broke.mkdir()
    (broke / "buried.jsonl").write_text(REFUSAL_LINE, encoding="utf-8")

    real_scandir = os.scandir

    expected = ["beta/ev.jsonl", "top.jsonl"]
    monkeypatch.setattr(os, "scandir", _scan_in_order(real_scandir, broke, False))
    ascending = _refusal_event_files(project)
    assert ascending == expected, ascending
    monkeypatch.setattr(os, "scandir", _scan_in_order(real_scandir, broke, True))
    descending = _refusal_event_files(project)
    assert descending == expected, descending


def _old_expression(project: Path) -> list:
    """The old line of the guard, with its reading: what
    ``sorted(project.rglob("*.jsonl"))`` answered on a tree, read the way
    the guard reads a log."""
    old: list = []
    for path in sorted(project.rglob("*.jsonl")):
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for line in lines:
            if "origin.refused" not in line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("type") == "origin.refused":
                old.append(str(path.relative_to(project)))
                break
    return old


def test_c_the_answer_is_the_old_line_answer_sorted_without_luck(
    monkeypatch, tmp_path_factory
):
    """Test C, on a tree both walks can read: refusal logs at depth one and
    depth three, a ``.hidden.jsonl`` that holds a refusal, a directory
    named ``dir.jsonl`` holding a refusal log of its own, a ``notes.json``
    and an ``x.jsonl.txt`` holding the same line unmatched, a link to a
    directory that holds a refusal log unfollowed, a log with no JSON on
    its refusal line and one with the words inside another event type,
    neither counted. The helper's answer is the list written out by hand
    and the old line's answer; and the sort is held without luck -- the
    same tree read once more with every directory's entries handed back in
    reverse name order answers the same sorted list (ORCH-544). The link's
    directory stands outside the project, the link its only way in: both
    walks answer the link unfollowed, and the comparison says something."""
    holder = tmp_path_factory.mktemp("fh10-C")
    project = holder / "proj"
    one = project / "lvl1"
    one.mkdir(parents=True)
    (one / "one.jsonl").write_text(REFUSAL_LINE, encoding="utf-8")
    (one / ".hidden.jsonl").write_text(REFUSAL_LINE, encoding="utf-8")
    three = one / "l2" / "l3"
    three.mkdir(parents=True)
    (three / "three.jsonl").write_text(REFUSAL_LINE, encoding="utf-8")
    dir_named = project / "dir.jsonl"
    dir_named.mkdir()
    (dir_named / "inner.jsonl").write_text(REFUSAL_LINE, encoding="utf-8")
    (project / "notes.json").write_text(REFUSAL_LINE, encoding="utf-8")
    (project / "x.jsonl.txt").write_text(REFUSAL_LINE, encoding="utf-8")
    realdir = holder / "outside-realdir"
    realdir.mkdir()
    (realdir / "gone.jsonl").write_text(REFUSAL_LINE, encoding="utf-8")
    (project / "lnk").symlink_to("../outside-realdir")
    bad = project / "bad"
    bad.mkdir()
    (bad / "broken.jsonl").write_text("{not json origin.refused <<", encoding="utf-8")
    mixed = project / "mixed"
    mixed.mkdir()
    (mixed / "wrap.jsonl").write_text(DISGUISED_LINE, encoding="utf-8")

    expected = [
        "dir.jsonl/inner.jsonl",
        "lvl1/.hidden.jsonl",
        "lvl1/l2/l3/three.jsonl",
        "lvl1/one.jsonl",
    ]
    seen = _refusal_event_files(project)
    assert seen == expected, seen
    assert seen == _old_expression(project), seen

    real_scandir = os.scandir

    def backwards_scandir(path="."):
        return _OrderedEntries(list(reversed(list(real_scandir(path)))))

    monkeypatch.setattr(os, "scandir", backwards_scandir)
    assert _refusal_event_files(project) == expected, expected
