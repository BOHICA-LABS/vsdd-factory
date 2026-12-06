"""The round co-final-product-31's own case: the walls' judged-as-typed limit
said where a user reads (findings widen-agents-reviewers-r4-C1-1 and
widen-agents-reviewers-r5-C1-2; the named limit of 1.0, ORCH-34).

The limit was measured on the round's base (d1413e4a, 2026-12-06) through the
real launcher (``py/launch.sh hook gate``) as ``vsdd-factory:holdout-evaluator``,
cwd the project root, in a planted project with ``docs/lnk2`` a symlink to a
directory outside it: Bash ``cat docs/lnk2/../x.txt`` was allowed (exit 0) and
bash printed the outside file, whose direct ``cat`` was blocked
class_denied; ``cat {x,src/lib.rs}`` was allowed and printed ``src/lib.rs``,
whose direct ``cat src/lib.rs`` was blocked class_denied; and the Read tool on
the same climb paths was blocked class_denied at the physical form, which the
Bash wall never judges (``_collect_text`` appends the one
``os.path.abspath`` form). What the page owes is the paragraph beside
'Holdout scenarios' of ``docs/concepts.md``; a break of this case removes it
(``tests/unit/co_final_product_31_breaks.json``). This file reads only its own
tree and climbs no path above ``next/``."""

from __future__ import annotations

import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]

#: The clauses the two findings owe, as the paragraph spells them.
CLAUSES = (
    "The read walls judge a shell command by the words it types,"
    " not by the file the shell finally opens.",
    "A word that climbs with `..` out of a symbolic link,",
    "or a brace word such as `{a,b}`, is judged as typed,",
    " so it can reach a file the agent's wall denies.",
    "The walls guard against a careless read; they are not a sandbox.",
)


def _section_after_holdout_scenarios() -> str:
    """The page from the ``Holdout scenarios`` heading to the next heading:
    the one place the limit's sentences are owed."""
    text = (NEXT / "docs" / "concepts.md").read_text(encoding="utf-8")
    start = text.index("## Holdout scenarios")
    rest = text[start + len("## Holdout scenarios"):]
    end = rest.find("\n## ")
    return rest[:end] if end >= 0 else rest


class TestTheWallsLimitSaidToAUser(unittest.TestCase):
    """The judged-as-typed limit of the read walls, where a user reads it."""

    def test_holdout_scenarios_says_what_the_walls_judge(self):
        section = " ".join(_section_after_holdout_scenarios().split())
        for clause in CLAUSES:
            self.assertIn(clause, section)


if __name__ == "__main__":
    unittest.main()
