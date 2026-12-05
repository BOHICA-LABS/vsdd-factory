"""The last close-out product round's own tests (co-final-product-3).

Two entries live here: the story-ready oracle's two guarded calls, a raising
delivered median is a `miss:` line and never a crash (WR-flags-duties-C1-2),
and the control-character refusal of a survey standing before the frames, so
a built workflow is refused too (preview-sb-C1-2). The team-records legs of
the round live beside their file (tests/hooks/test_team_records_callers.py),
their breaks in tests/unit/team_records_breaks.json.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
ORACLE = NEXT / "tests" / "e2e" / "fixtures" / "story-ready" / "oracle.py"

_GENERATOR_RAISER = '''"""A median that refuses a generator."""


def median(values):
    if hasattr(values, "__next__"):
        raise TypeError("median refuses a generator")
    items = sorted(values)
    if not items:
        raise ValueError("median() requires at least one value")
    middle = len(items) // 2
    if len(items) % 2:
        return items[middle]
    return (items[middle - 1] + items[middle]) / 2
'''

_LIST_RAISER = '''"""A median that refuses the four-value list."""


def median(values):
    if isinstance(values, list) and len(values) == 4 and sorted(values) == [1, 2, 3, 4]:
        raise TypeError("median refuses the four-value list")
    items = sorted(values)
    if not items:
        raise ValueError("median() requires at least one value")
    middle = len(items) // 2
    if len(items) % 2:
        return items[middle]
    return (items[middle - 1] + items[middle]) / 2
'''


def _raising_checkout(target: Path, stats: str) -> Path:
    """A sample checkout whose delivered median raises TypeError midway."""
    root = target
    shutil.copytree(NEXT / "tests" / "e2e" / "sample-project", root)
    (root / ".gitignore").touch(exist_ok=True)
    (root / "tally" / "stats.py").write_text(stats, encoding="utf-8")
    (root / "tally" / "__init__.py").write_text(
        '"""tally, with a median of one temper."""\n\n'
        'from .stats import median\n\n__all__ = ["median"]\n',
        encoding="utf-8",
    )
    return root


def _run_oracle(root: Path) -> tuple[int, str, str]:
    done = subprocess.run(
        [sys.executable, "-B", str(ORACLE)],
        cwd=root,
        capture_output=True,
        text=True,
        env=dict(os.environ, UV_OFFLINE="1", PYTHONDONTWRITEBYTECODE="1"),
    )
    return done.returncode, done.stdout, done.stderr


def test_the_story_ready_oracle_reports_a_raising_median_as_a_miss(tmp_path):
    """A delivered median that raises is a `miss:` line that names the
    exception, never a crash without a verdict (WR-flags-duties-C1-2): one
    delivery raises TypeError on a generator, one raises on the list call;
    each gives exit 1, its guarded check's `miss:` line, and no traceback on
    standard error."""
    cases = (
        ("generator", _GENERATOR_RAISER, "a generator is accepted, median((g)) == 2.5"),
        ("list", _LIST_RAISER, "a list passed in is unchanged"),
    )
    for name, stats, line in cases:
        code, out, err = _run_oracle(_raising_checkout(tmp_path / name, stats))
        assert code == 1, (name, out, err)
        misses = [one for one in out.splitlines()
                  if one.startswith("miss:") and f"{line}: raised TypeError" in one]
        assert misses, (name, out, err)
        assert "Traceback" not in err, (name, err)


def test_a_control_character_in_the_path_refuses_every_frame(tmp_path):
    """The control-character refusal stands before the frames
    (preview-sb-C1-2): through the tool's entry, in a story-ready project
    copied under a directory whose name holds a tab, ``survey story --subject
    S-9.01 --json`` and one more frame, ``survey wave --json``, each exit 2
    naming U+0009, and no run opens — no .factory/local/runs directory and no
    .factory/local/lock.json."""
    from tests.unit import story_ready

    root = story_ready.make_project(tmp_path / "ok")
    tab = tmp_path / "tab\there" / "proj"
    tab.parent.mkdir(parents=True)
    shutil.copytree(root, tab)
    key = story_ready.write_caller(tab)
    for args in (("survey", "story", "--subject", "S-9.01", "--json"),
                 ("survey", "wave", "--json")):
        code, out, err = story_ready.run_vsdd(
            tab, *args, environ={"HOME": str(tmp_path), "VSDD_CALLER": key})
        assert code == 2, (args, out, err)
        assert "U+0009" in err, (args, err)
        assert not (tab / ".factory" / "local" / "runs").exists(), args
        assert not (tab / ".factory" / "local" / "lock.json").exists(), args
