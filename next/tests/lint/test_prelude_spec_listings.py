"""Every code listing of the prelude in the spec is the prelude's own text
(widen-prelude-r3-C1-2, widen-prelude-r3-C2-2, widen-prelude-r4-C1-2): for
every page ``topics/prelude*.md``, each listing that opens a function must
equal, line for line, the same stretch of ``workflow-lib/prelude.js`` — from
the ``function`` line to the next line that is ``}``. The set of listings is
generated from the pages and keyed on the function name the opener declares,
so an opener that drifts from the prelude's own is compared and fails instead
of dropping out of the set, and at least nine are compared so the comparison
cannot shrink silently. Standard library only; run from ``next/``."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]


def _load_local(name: str, relative: str):
    spec = importlib.util.spec_from_file_location(name, NEXT / relative)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


_shipped_lint = _load_local("vsdd_shipped_lint_sl", "tests/lint/shipped_lint.py")

#: A line of a spec page that opens a function: the marker the listing is read
#: from, and the function name it declares (widen-prelude-r4-C1-2).
_OPENER = re.compile(r"^(?:async )?function (?P<name>[A-Za-z_$][\w$]*)\(")

#: Fewer listings than this means the pages or the finder lost one.
AT_LEAST = 9


def _listing(text: str, marker: str) -> list[str]:
    """The lines from ``marker`` to the next line that is ``}``, both ends in."""
    lines = text.split("\n")
    for index, line in enumerate(lines):
        if line.startswith(marker):
            taken = [line]
            for following in lines[index + 1:]:
                taken.append(following)
                if following == "}":
                    return taken
    return []


def _pages() -> list[Path]:
    """topics/prelude*.md, read only through ``design_path`` (CI-F2)."""
    return sorted(_shipped_lint._check.design_path("topics").glob("prelude*.md"))


def _listed_functions() -> list[tuple[str, str, str]]:
    """(page name, function name, opener line) for every page line that opens
    a function: the generated set the two-row table once listed by hand. The
    name is the key, so an opener that drifted from the prelude's own stays in
    the set and fails the comparison instead of leaving it silently."""
    found: list[tuple[str, str, str]] = []
    for page in _pages():
        seen: set[str] = set()
        for line in page.read_text(encoding="utf-8").split("\n"):
            match = _OPENER.match(line)
            if match and match.group("name") not in seen:
                seen.add(match.group("name"))
                found.append((page.name, match.group("name"), line))
    return found


def _prelude_opener(prelude: str, name: str) -> str:
    """The prelude's own line that declares ``name``, or '' when it is gone."""
    for line in prelude.split("\n"):
        if re.match(rf"^(?:async )?function {re.escape(name)}\(", line):
            return line
    return ""


def test_spec_listings_are_the_preludes_text():
    """Each listing is the prelude's own stretch, character for character."""
    prelude = (NEXT / "workflow-lib" / "prelude.js").read_text(encoding="utf-8")
    listings = _listed_functions()
    assert len(listings) >= AT_LEAST, (
        f"only {len(listings)} listings were compared (want at least {AT_LEAST}): "
        + ", ".join(f"{page}: {name}" for page, name, _ in listings)
    )
    for page, name, opener in listings:
        text = _shipped_lint._check.design_path(f"topics/{page}").read_text(encoding="utf-8")
        listing = _listing(text, opener)
        assert listing, f"{page}: no listing opens at {opener!r}"
        marker = _prelude_opener(prelude, name)
        assert marker, f"{page}: the prelude lost {name}"
        assert listing == _listing(prelude, marker), (
            f"{page}: the listing of {name} is not the prelude's text"
        )


def test_the_prelude_holds_the_listed_functions():
    """The reverse direction: the prelude still declares every function the
    pages list, so the comparison above cannot pass vacuously."""
    prelude = (NEXT / "workflow-lib" / "prelude.js").read_text(encoding="utf-8")
    listings = _listed_functions()
    assert len(listings) >= AT_LEAST, (
        f"only {len(listings)} listings were enumerated (want at least {AT_LEAST})"
    )
    for page, name, _ in listings:
        assert _prelude_opener(prelude, name), f"{page}: the prelude lost {name}"
