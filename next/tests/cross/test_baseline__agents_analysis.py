"""X2: ``gate ingest``'s citation count against the citation form the
agents-analysis unit ships (promise P28, wave-2/ORDER.md section 6; need N3
of the unit plan).

A source file counts as cited when an analysis file of the scope holds the
form of D4 -- ``<path>:<line>`` or ``<path>:<first>-<last>`` in one pair of
backticks, the path relative to the codebase root exactly as
``git ls-files -z`` gives it, never in git's quoted form. The gate runs
inside a live run of the ``ingest`` workflow -- an unknown run is
``not_attempted`` (ok false) -- which the test opens on the fixture project
(the sample with its ``develop`` integration branch) and passes by id. The
fixture's source set is exactly three files, the ones the detected
``paths.source = ['src/**']`` then matches. The test writes the analysis
file as method C3 says and holds the gate's answer to exactly the two cited
files, one of whose names carries a space and a non-ASCII letter: cited 2,
total 3, one uncited -- ``src/silent.py`` -- and git's quoted form counts
nowhere.

Skips, decided by what the provider provides, while ``baseline`` is not on
the stack: no module has registered the ``ingest`` gate.
"""

from __future__ import annotations

import subprocess

import pytest

from tests.unit._repo import make_project
from vsdd.state.gate_evidence import registered_gate
from vsdd.state.runs import run_open

SCOPE = "codebase"
CITED = ("src/greeting.py", "src/port alg naïve.py")
UNCITED = "src/silent.py"
ANALYSIS = """{scope}/narrow.md"""

# C3's fixture: the pass is the method's word (D3), the keys are the row's.
FRONTMATTER = "---\ntitle: Narrow pass\npass: deepen\n---\n\n"

BODY = (
    "# Narrow pass\n\n"
    "The greeting module answers at `src/greeting.py:1-3`.\n"
    "The ported module answers at `src/port alg naïve.py:2`.\n"
)

# git's quoted form of the spaced, accented name, as a decoded value holds
# it: one backslash per octal group. A gate that counts the quoted form
# leaks this needle into its answer's decoded strings.
QUOTED_NEEDLE = "port alg na\\303\\257ve"


def _strings(value):
    """Every string in the answer, decoded -- never the JSON dump, whose
    escaping doubles every backslash and hides the quoted form."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from _strings(key)
            yield from _strings(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _strings(item)


def _metric(answer, key):
    """The gate's metric ``key``: at the top or under ``metrics``."""
    spots = [answer, answer.get("metrics") or {}]
    for spot in spots:
        if isinstance(spot, dict) and key in spot:
            return spot[key]
    raise AssertionError(f"the gate answer names no {key}: {answer!r}")


@pytest.fixture(scope="module")
def ingested():
    fn = registered_gate("ingest")
    if fn is None:
        pytest.skip(
            "baseline is not on the stack: no module has registered the "
            "ingest gate (promise P28, need N3 of widen/wave-2/agents-analysis.md)"
        )
    return fn


def _commit(root, *args):
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


def test_x2_the_two_cited_files_count(tmp_path, ingested):
    """A file written as C3 says counts its two cited files, one named with
    a space and a non-ASCII letter; git's quoted form is never the counter."""
    root = make_project(tmp_path)
    for name in (*CITED, UNCITED):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# sample\nprint('hi')\n", encoding="utf-8")
        _commit(root, "add", name)
    # The fixture's source set becomes exactly the three files: the sample's
    # own module leaves the index (it stays on disk), so the detected
    # `paths.source = ['src/**']` matches three.
    _commit(root, "rm", "--cached", "src/module.py")
    _commit(root, "-c", "user.name=A", "-c", "user.email=a@example.org", "commit", "-m", "three source files")

    analysis = root / ".factory" / "analysis" / ANALYSIS.format(scope=SCOPE)
    analysis.parent.mkdir(parents=True, exist_ok=True)
    analysis.write_text(FRONTMATTER + BODY, encoding="utf-8")

    # The run the gate measures in: the `ingest` workflow's own run, live on
    # this project, by id -- an unknown run is `not_attempted`.
    run_id = run_open(root, workflow="ingest", cycle="_standing", session="x2-coverage")["id"]
    # The gate is a job command (SP/topics/long-commands.md): the clerk's call
    # waits for the worker and answers the result (baseline.md 3.4, "pending,
    # then the result"). A wait of 0 answers the pending object alone --
    # {"ok": true, "state": "pending"} -- which names no metric, so the drive
    # is the clerk's: one call that blocks on the job (WR-agents-analysis-4).
    answer = ingested(root, "", run_id, wait=540, retry="")
    assert answer.get("state") != "pending", answer
    assert answer.get("ok") is True, answer
    texts = list(_strings(answer))
    # The names the answer strings carry are the ones it did not count; the
    # cited files' names ride the counters alone (metrics.cited, metrics.total).
    assert any(UNCITED in s for s in texts), (UNCITED, answer)
    # The counts are the gate's own: two of the three source files are cited.
    assert _metric(answer, "cited") == 2, answer
    assert _metric(answer, "total") == 3, answer
    assert _metric(answer, "uncited_total") == 1, answer
    assert _metric(answer, "uncited") == [UNCITED], answer
    # git's quoted form of the spaced, accented name is never what counts:
    # measured on the decoded values, not on the dump of them.
    assert not any(QUOTED_NEEDLE in s for s in texts), (QUOTED_NEEDLE, answer)
