"""Lint of ORCH-256 and ORCH-257 over the shipped workflow scripts and the
review methods.

Held: every step whose method is a review method of the verdict module's
perimeter rows carries ``data: S_REVIEW_DATA``, so a review answer that does
not validate is refused at the step and never stored as done (a); and each of
the three review methods names the coverage entry's keys ``item``, ``state``
and ``note``, which the store's refusal holds the answer to (b). The review
methods are read from the verdict module's own rows, typed nowhere twice.
"""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

_LINT = Path(__file__).resolve().parent
_PY = Path(__file__).resolve().parents[1] / "plugins" / "vsdd-factory" / "py"
for _path in (str(_PY), str(_LINT)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

NEXT = Path(__file__).resolve().parents[2]
WORKFLOWS = NEXT / "plugins" / "vsdd-factory" / "workflows"
METHODS = NEXT / "plugins" / "vsdd-factory" / "methods"

# Measured on the shipped scripts on 2026-12-04 (commit da802282 with this
# round's fix): eight literal call sites (the two scripts' three reviewing
# steps each, plan's and ingest's one each); the wave, verify and story
# scripts dispatch their reviews through a method variable, which a literal
# line cannot see and the node scenarios hold.
FLOOR = 8


def _review_methods() -> set[str]:
    from vsdd.state import verdicts

    out: set[str] = set()
    for row in verdicts.PERIMETERS.values():
        out.update(row.methods)
    return out


class TestReviewStepsCarryTheSchema(unittest.TestCase):
    def test_every_review_step_carries_the_review_data_schema(self) -> None:
        """A line that names a review method in a step's options object also
        names ``data: S_REVIEW_DATA`` on it (ORCH-256 a)."""
        methods = _review_methods()
        self.assertGreaterEqual(len(methods), 5, methods)
        seen = 0
        for script in sorted(WORKFLOWS.glob("*.js")):
            lines = script.read_text(encoding="utf-8").splitlines()
            for number, line in enumerate(lines, 1):
                match = re.search(r"method: '([a-z-]+)'", line)
                if not match or match.group(1) not in methods:
                    continue
                seen += 1
                self.assertIn(
                    "data: S_REVIEW_DATA", line,
                    f"{script.name}:{number}: the {match.group(1)} step names no "
                    "review data schema; an answer that does not validate is "
                    "taken and stored as done (ORCH-256)")
        self.assertGreaterEqual(seen, FLOOR, "the walk over the review call sites emptied")

    def test_the_review_methods_name_the_coverage_keys(self) -> None:
        """Each of the three review methods' coverage sentence names the
        entry's keys ``item``, ``state`` and ``note`` (ORCH-256, part 2)."""
        for name in ("review-specs", "review-scenarios", "ui-review"):
            text = (METHODS / f"{name}.md").read_text(encoding="utf-8")
            sentences = [one.strip() for one in text.split(".") if "coverage` entry" in one]
            self.assertTrue(sentences, f"{name}: no coverage sentence")
            sentence = sentences[0]
            for key in ("`item`", "`state`", "`note`"):
                self.assertIn(key, sentence, f"{name}: the coverage sentence names no {key}")


if __name__ == "__main__":
    unittest.main()
