"""ORCH-1797: the shipped policy table is parsed once a process, keyed by
the table file's own bytes, and every caller of ``vsdd.policy.load`` is
handed its own copy of the kept table — where
``rules.artifacts.story_method_problems`` reads it for every story file a
flush judges.

Measured on the base (2ccef32f, 2026-12-08): one whole-tree
``check_paths`` over 8 story files made 8 ``vsdd.policy.load`` calls and 8
real ``tomllib`` parses of ``artifacts.toml`` — one parse a story file. The
bound here is a count, never a clock: at most one parse of a shipped table
while one flush judges several story files, the loader still consulted for
every one of them, a rewritten table read anew, and every answer the kept
parse gives equal to a fresh read of the same file.

The first independent check re-opened the cure's own two defects, and the
tests here hold both shut:

- a caller's write into the dict one ``load`` returned never reaches the
  next load (on the return-by-reference mark it landed in the kept parse
  and outlived the block: the landed ``request_row`` fixture then compiled
  every later registry without ``decision``/``spike``, and 17 ordered
  tests went red);
- a same-size rewrite is read anew (the size-and-mtime key of the first
  mark answered stale 79 of 200 times on this disk: coarse timestamps)."""

from __future__ import annotations

import os
import tomllib
from pathlib import Path

import pytest

from tests.unit import wave_project
from tests.unit.gate_project import STORY
from vsdd import policy as P
from vsdd.config import load as load_config
from vsdd.config import loads as load_config_text
from vsdd.rules import artifacts as RA
from vsdd.state import artifacts as SA

SECOND = "S-9.02"
#: The new story files written beside the wave's own three (the measure's
#: own count on the base: eight in the tree, eight parses before the fix).
EXTRA_STORIES = 5


class _CountingToml:
    """A stand-in for the ``tomllib`` module inside ``vsdd.policy`` that
    counts the real parses and passes nothing else through."""

    def __init__(self, inner):
        self._inner = inner
        self.parses = 0

    def load(self, handle):
        self.parses += 1
        return self._inner.load(handle)

    def loads(self, text):
        self.parses += 1
        return self._inner.loads(text)


def test_one_flush_parses_the_table_at_most_once(tmp_path):
    """One whole-tree check over several story files parses a shipped table
    no more often than there are shipped tables in all (three), where the
    base parsed once a story file, and consults the loader for every story
    file. The bound counts every parse together: it does not tell one table
    parsed three times from three tables parsed once each."""
    ns = wave_project.make(
        tmp_path / "w", [STORY, SECOND, "S-9.03"],
        deps={SECOND: [STORY], "S-9.03": [STORY]},
    )
    for i in range(EXTRA_STORIES):
        wave_project._story_file(
            ns.root, f"S-{10 + i // 99}.{i % 99 + 1:02d}", cycle=ns.cycle, deps=[STORY, SECOND]
        )
    loads: list[str] = []
    original_load = P.load

    def counting_load(name):
        loads.append(name)
        return original_load(name)

    proxy = _CountingToml(P.tomllib)
    P.load = counting_load
    P.tomllib = proxy
    P._PARSED.clear()
    SA.registry.cache_clear()
    try:
        cfg = load_config(ns.root / ".factory" / "factory.toml")
        problems = SA.check_paths(ns.root, config=cfg, references=False)
    finally:
        P.load = original_load
        P.tomllib = proxy._inner
        P._PARSED.clear()
        SA.registry.cache_clear()

    assert problems == [], "the well-formed stories answer clean"
    stories = 3 + EXTRA_STORIES
    assert loads.count("artifacts") >= stories, (
        "the story check consults the loader for every story file: "
        f"{loads.count('artifacts')} loads for {stories} stories"
    )
    assert proxy.parses >= 1, "the flush parsed at least the artifacts table"
    assert proxy.parses <= len(P.TABLES), (
        f"the shipped tables were parsed {proxy.parses} times for {stories} "
        "story files in one flush; each is kept against its file's own bytes"
    )


def test_a_rewritten_table_is_read_anew(monkeypatch, tmp_path):
    """A kept parse never answers for a file that has changed: the kept
    entry is keyed by the table file's path and its own bytes, so a table a
    test or a person rewrites is read anew."""
    table = tmp_path / "artifacts.toml"
    table.write_bytes(b"[demo-evidence]\nmax_bytes = 10\n")
    monkeypatch.setattr(P, "POLICY_DIR", tmp_path)

    first = P.load("artifacts")
    assert first["demo-evidence"]["max_bytes"] == 10

    table.write_bytes(b"[demo-evidence]\nmax_bytes = 999\n")
    second = P.load("artifacts")
    assert second["demo-evidence"]["max_bytes"] == 999, (
        "the loader kept the first parse beyond the file's change"
    )


def test_a_same_size_rewrite_is_read_anew(monkeypatch, tmp_path):
    """A rewrite that leaves the table file's size and its time of change
    untouched is still read anew: the kept entry is keyed by the file's own
    bytes, so the guard never holds by size alone (the first mark's
    size-and-mtime key answered stale 79 of 200 same-size rewrites)."""
    table = tmp_path / "artifacts.toml"
    table.write_bytes(b"[demo-evidence]\nmax_bytes = 10\n")
    monkeypatch.setattr(P, "POLICY_DIR", tmp_path)

    first = P.load("artifacts")
    assert first["demo-evidence"]["max_bytes"] == 10

    was = table.stat()
    table.write_bytes(b"[demo-evidence]\nmax_bytes = 20\n")
    os.utime(table, ns=(was.st_atime_ns, was.st_mtime_ns))

    second = P.load("artifacts")
    assert second["demo-evidence"]["max_bytes"] == 20, (
        "the loader answered a same-size rewrite from its kept parse"
    )


REQUEST_REL = ".factory/requests/CR-001.md"
#: A valid request of the shipped ``change-request`` kind that carries the
#: D3 keys ``decision`` and ``spike`` — the keys the landed ``request_row``
#: fixture writes around.
REQUEST_TEXT = (
    "---\n"
    'id: "CR-001"\n'
    "title: More ingest\n"
    "status: queued\n"
    "received: 2026-11-25\n"
    'cycle: ""\n'
    "amendment: false\n"
    "decision: settle the format\n"
    "spike: whether it scales\n"
    "---\n"
    "\n"
    "The request as given.\n"
)


def test_a_caller_write_into_its_load_poisons_no_reader():
    """A caller's write into the dict one ``load`` returned never reaches
    the next load nor any later reader: every caller gets its own copy of
    the kept table, as it got its own parse before the round (the mark that
    returned the kept dict itself refused every request that carried
    ``decision:`` or ``spike:`` after the landed ``request_row`` fixture
    had run: 17 ordered tests red)."""
    table = P.load("artifacts")
    row = dict(table["change-request"])
    row["frontmatter"] = {
        key: value
        for key, value in row["frontmatter"].items()
        if key not in ("decision", "spike")
    }
    table["change-request"] = row

    after = P.load("artifacts")["change-request"]["frontmatter"]
    assert "decision" in after, (
        "a caller's write into its own load reached the next load"
    )
    assert "spike" in after

    SA.registry.cache_clear()
    try:
        problems = SA.check_text(REQUEST_REL, REQUEST_TEXT, config=load_config_text("schema = 1\n"))
    finally:
        SA.registry.cache_clear()
    assert problems == [], (
        "a request carrying decision:/spike: is refused after another "
        f"caller wrote into its own load: {problems}"
    )


def test_the_kept_parse_answers_as_a_fresh_read():
    """Every shipped table the loader hands out equals an independent read
    of the same file: the kept parse moves no answer."""
    for name in P.TABLES:
        path = Path(P.POLICY_DIR) / f"{name}.toml"
        with path.open("rb") as handle:
            fresh = tomllib.load(handle)
        assert P.load(name) == fresh, name


def test_the_story_check_answers_alike_from_the_kept_parse():
    """Two story checks in a row — the second from the kept parse — answer
    with the same problems, and the refusal keeps its code and sentence."""
    text = "\n".join(
        [
            "---",
            'id: "S-9.02"',
            "title: Ingest one",
            "status: draft",
            "cycle: c-1",
            "kind: feature",
            "priority: P0",
            "criticality: high",
            "contracts: [BC-1.00.001]",
            "impl_method: direct",
            "---",
            "",
            "## Acceptance criteria",
            "",
            "### AC-1 (BC-1.00.001)",
            "",
            "It ingests.",
        ]
    )
    rel = ".factory/stories/E-9/S-9.02.md"
    first = RA.story_method_problems(rel, text)
    second = RA.story_method_problems(rel, text)
    assert first, "an invented method is refused, as on the base"
    assert [(p.code, p.severity, p.message) for p in first] == [
        (p.code, p.severity, p.message) for p in second
    ]
    assert first[0].code == "frontmatter_invalid"


def test_an_unknown_table_name_still_raises_keyerror():
    """The loader's one refusal stands: an unknown name raises KeyError."""
    with pytest.raises(KeyError):
        P.load("no-such-table")
