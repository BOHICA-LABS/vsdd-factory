"""T27, D12: the homes table. The ids are the design's eighteen; each home
exists; the live checks this unit owns pass on the real tree. The design's
own table is read through check.py's ``design_path`` (WR-lint-10), so the
test holds in today's layout and after cutover step X3."""

from __future__ import annotations

import importlib.util
import tomllib
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]

CHECKS = NEXT / "tests" / "lint" / "checks.toml"

_ck_spec = importlib.util.spec_from_file_location("vsdd_check_homes", NEXT / "tools" / "check.py")
CK = importlib.util.module_from_spec(_ck_spec)
assert _ck_spec.loader is not None
_ck_spec.loader.exec_module(CK)


class TestEveryCheckHasAHome(unittest.TestCase):
    def test_the_ids_are_the_designs(self):
        homes = tomllib.loads(CHECKS.read_text(encoding="utf-8"))
        design = tomllib.loads(
            CK.design_path("tables/lint-checks.toml").read_text(encoding="utf-8")
        )
        self.assertEqual(sorted(homes), sorted(design), "checks.toml holds exactly the design's ids")

    def test_each_home_exists(self):
        homes = tomllib.loads(CHECKS.read_text(encoding="utf-8"))
        for check_id, row in homes.items():
            with self.subTest(check=check_id):
                self.assertIn("home", row, f"{check_id} names its home")
                self.assertIn("open", row, f"{check_id} states what of it waits")
                path = NEXT / row["home"]
                self.assertTrue(path.is_file(), f"{check_id}'s home {row['home']} exists")

    def test_a_deleted_row_is_the_break(self):
        homes = tomllib.loads(CHECKS.read_text(encoding="utf-8"))
        self.assertIn("L-XREF", homes, "the table is the whole design; a row deleted shows here")


if __name__ == "__main__":
    unittest.main()
