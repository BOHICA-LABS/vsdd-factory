"""The builders' sentence of ORCH-424's ruling (2026-12-04, point 3): one
bullet, byte for byte the same in every method that commits, as the last
bullet of its ``## Do not`` list.

A method that commits carries the git sentence (the one source:
``tests/lint/test_method_command_spelling.py``, whose ``GIT_SENTENCE`` this
module imports and whose first clause names the carriers — a later round
changes that sentence's verbs, never this one). The bullet teaches the three
things the real rehearsal's builders reached for and the rule rightly refuses
(no row for a plain `mkdir`, `rm`, `mv` or `cp` in 1.0; the interpreter
one-liners stay refused): a folder is made by writing a file into it, a
quick check is a test run by the configured command, and a scratch file goes
under the temporary directory. The claims are held true against the real
rules by the hook test ``tests/hooks/test_builder_sentence_permits.py``;
this module holds the bullet where the methods carry it.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from tests.lint.test_method_command_spelling import GIT_SENTENCE
from vsdd.rules import auto_allow

#: The tree's own root — the folder that holds tests/, plugins/ and tools/ —
#: as the staging lint asks (ORCH-452): no path of this module is built from
#: the file's own place that climbs above the root, and no path joins a part
#: named ``next``; a table row that names ``next/<rest>`` loses the leading
#: part (the row keeps it for the repository-relative form of the tool).
NEXT = Path(__file__).resolve().parents[2]
METHODS = NEXT / "plugins" / "vsdd-factory" / "methods"
BREAKS = Path(__file__).resolve().parent / "fix_builder_sentence_breaks.json"

#: The bullet, byte for byte as it stands in every committing method: this
#: constant is its one home.
BULLET = (
    "- Make a folder with `mkdir`, check something with an interpreter one-liner "
    "(`python -c`, `node -e`), or leave a scratch file in the worktree: a folder is "
    "made by writing a file into it, a quick check is a test run by the configured "
    "command, and a scratch file goes under the temporary directory."
)

#: A method keeps its whole text within this length (ORCH-312's discipline
#: for the methods).
LINE_CEILING = 150


def shipped_methods() -> dict[str, str]:
    """Every method file's text, by name: the walk the lint holds."""
    return {
        path.name: path.read_text(encoding="utf-8")
        for path in sorted(METHODS.glob("*.md"))
    }


#: The carriers are read by the git sentence's FIRST clause, as the entry's
#: (c) orders (the one source, never spelled again here: a later round
#: changes that sentence's verbs, and the clause survives it).
CARRIER = GIT_SENTENCE.split(";")[0]


def builders(texts: dict[str, str]) -> dict[str, str]:
    """The committing methods: the carriers of the git sentence's first
    clause."""
    return {name: text for name, text in texts.items() if CARRIER in text}


def do_not_bullets(text: str) -> list[str]:
    """The ``- `` lines of the method's ``## Do not`` section, in order."""
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line.rstrip() == "## Do not")
    section: list[str] = []
    for line in lines[start + 1:]:
        if line.startswith("## "):
            break
        section.append(line)
    return [line for line in section if line.startswith("- ")]


def test_every_builder_carries_the_bullet_as_the_last_bullet():
    """Every committing method carries the bullet exactly once, as the last
    bullet of `## Do not`: the line above the bullet is a `- ` line of the
    list, so a paragraph that follows the list stays below the bullet."""
    for name, text in builders(shipped_methods()).items():
        assert text.count(BULLET) == 1, f"{name}: the bullet is not there once"
        bullets = do_not_bullets(text)
        assert bullets, f"{name}: `## Do not` holds no bullet"
        assert bullets[-1] == BULLET, f"{name}: the bullet is not the last bullet"
        lines = text.splitlines()
        above = lines[lines.index(BULLET) - 1]
        assert above.startswith("- "), (name, above)


def test_the_bullet_stands_in_no_other_method():
    """A method that does not commit carries no bullet: demo.md and docs.md
    carry the command sentence and no git sentence — not builders."""
    for name, text in shipped_methods().items():
        if CARRIER not in text:
            assert BULLET not in text, f"{name}: carries the bullet untaught"


def test_the_bullet_names_no_verb_of_the_git_table():
    """The bullet's backticked spans name no verb of the rule's git table and
    no span starts with `git`: the walker of
    tests/lint/test_agents_support_files.py reads such a span as a call, and
    fix-git-write-rows owns the git rows."""
    spans = re.findall(r"`([^`]+)`", BULLET)
    assert spans, "the bullet lost its backticked words"
    for span in spans:
        assert not span.strip().lower().startswith("git"), span
        first = span.split()[0] if span.split() else span
        assert first not in set(auto_allow.GIT), (span, sorted(auto_allow.GIT))


def test_the_walk_is_not_empty():
    """The walk reads the builders by their sentence, never by a pinned
    count: 20 on the base (c579b2eb, 2026-12-04) — a later unit may grow the
    set, never shrink it. demo.md and docs.md stay outside it."""
    builders_found = list(builders(shipped_methods()))
    assert builders_found
    for name in ("tdd.md", "repo-setup.md", "failing-tests.md"):
        assert name in builders_found, builders_found
    for name in ("demo.md", "docs.md"):
        assert name not in builders_found


def test_every_method_stays_within_its_length():
    """The one added line keeps every method within the ceiling."""
    for name, text in shipped_methods().items():
        assert len(text.splitlines()) <= LINE_CEILING, name


class TestTheBreaksTable:
    """The table of breaks is data: each row's ``old`` stands exactly once in
    its file, so the breaks tool can apply it, and each row names its proof."""

    def test_each_old_stands_exactly_once(self):
        rows = json.loads(BREAKS.read_text(encoding="utf-8"))
        assert len(rows) >= 5
        for row in rows:
            text = (NEXT / row["file"].removeprefix("next/")).read_text(
                encoding="utf-8")
            assert text.count(row["old"]) == 1, row["id"]

    def test_each_row_names_a_proof(self):
        rows = json.loads(BREAKS.read_text(encoding="utf-8"))
        for row in rows:
            assert row["tests"], row["id"]
            assert row["why"], row["id"]
