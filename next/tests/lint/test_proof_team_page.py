"""The lint of the team proof's page (plan proof-team-1 2, 7; RT row
WG7-teamproof-16): ``scenarios.CHECKS`` is the page's brackets and holds
every check of the four tables; the scenarios with a test are the eight of
tree ``T0``, each once, while the part 2 file is absent and 1 to 44 once it
stands; and nothing a person reads names team use before the proof has
passed (decision D33, the withheld page and passage).

The design is read through ``check.py``'s ``design_path``, loaded by path
once, as ``test_lint_homes.py`` loads it: the one handle, in today's layout
and after cutover step X3."""

from __future__ import annotations

import importlib.util
import re
import tomllib
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]

_ck_spec = importlib.util.spec_from_file_location("vsdd_check_proof_team", NEXT / "tools" / "check.py")
CK = importlib.util.module_from_spec(_ck_spec)
assert _ck_spec.loader is not None
_ck_spec.loader.exec_module(CK)

_TABLES = ("sync-checks", "team-checks", "work-claim-checks", "team-delivery-checks",
           "team-branch-checks", "team-delivery-more-checks", "sync-fresh-checks")

_TEAM = NEXT / "tests" / "team"


def _page() -> str:
    return CK.design_path("packaging/proof-team.md").read_text(encoding="utf-8")


def _brackets_of_the_page() -> dict:
    """The brackets of each numbered scenario of the page, in its order."""
    text = _page()
    items = re.findall(r"^(\d+)\. \*(.*?)\*\s*(.*?)(?=^\d+\. |\Z)", text, re.M | re.S)
    brackets: "dict[int, list[str]]" = {}
    for number, title, body in items:
        found = re.findall(r"\[((?:T-[A-Z0-9]+)(?:,\s*T-[A-Z0-9]+)*)\]", f"{title} {body}")
        flat: "list[str]" = []
        for one in found:
            for token in one.split(","):
                token = token.strip()
                if token not in flat:
                    flat.append(token)
        brackets[int(number)] = flat
    return brackets


def _table_ids() -> set:
    ids = set()
    for name in _TABLES:
        table = tomllib.loads(CK.design_path(f"tables/{name}.toml").read_text(encoding="utf-8"))
        ids |= set(table)
    return ids


def _tested_scenarios() -> "list[tuple[str, int]]":
    """The (file, scenario) pairs the proof's test files test: a function
    ``test_s<number>`` in one of the proof's own test files."""
    import tests.team.scenarios as scenarios

    files = [scenarios.TESTED_FILES["part1"], *scenarios.TESTED_FILES["groups"]]
    tested: "list[tuple[str, int]]" = []
    for name in files:
        path = _TEAM / name
        if not path.is_file():
            continue
        for match in re.finditer(r"^def (test_s(\d+))", path.read_text(encoding="utf-8"), re.M):
            tested.append((name, int(match.group(2))))
    return tested


class TestBrackets:
    def test_checks_is_the_pages_brackets(self):
        import tests.team.scenarios as scenarios

        page = _brackets_of_the_page()
        assert set(page) == set(range(1, 45)), "the page holds scenarios 1 to 44"
        assert scenarios.CHECKS == page, (
            "scenarios.CHECKS is the page's brackets, scenario by scenario"
        )

    def test_checks_hold_every_check_of_the_four_tables(self):
        import tests.team.scenarios as scenarios

        named = {check for row in scenarios.CHECKS.values() for check in row}
        tables = _table_ids()
        assert named <= tables, f"not checks of the tables: {sorted(named - tables)}"
        assert tables <= named, f"no scenario runs: {sorted(tables - named)}"


class TestComplete:
    def test_the_scenarios_with_a_test(self):
        import tests.team.scenarios as scenarios

        tested = [number for _file, number in _tested_scenarios()]
        if (_TEAM / "test_proof_team_delivery.py").is_file():
            expected = list(range(1, 45))
        else:
            expected = sorted(n for n, tree in scenarios.TREE.items() if tree == scenarios.T0)
        assert sorted(tested) == expected, (
            f"the scenarios with a test are {expected}, found {sorted(tested)}"
        )
        assert len(tested) == len(set(tested)), "a scenario tested twice"


class TestWithheld:
    def test_team_use_withheld_until_the_proof_passes(self):
        """Decision D33: nothing a person reads names ``[team]`` before the
        proof has passed. While ``tests/team/PASSED`` is absent, the setup
        skill offers no team use and no team page stands; once it stands,
        part 3's passage and the page are the offered forms."""
        passed = (_TEAM / "PASSED").is_file()
        if passed:
            return
        skill = NEXT / "plugins" / "vsdd-factory" / "skills" / "setup" / "SKILL.md"
        text = skill.read_text(encoding="utf-8")
        for token in ("[team]", "team.enabled", "config set team"):
            assert token not in text, (
                f"the setup skill names {token} while the team proof has not "
                "passed: wait for tests/team/PASSED (decision D33)"
            )
        page = NEXT / "docs" / "team.md"
        assert not page.exists(), (
            "docs/team.md stands while the team proof has not passed: it waits "
            "for tests/team/PASSED (decision D33)"
        )
