"""The `flag` kind, the policy rows and the story keys they carry
(plan flags-core section 7, G1 to G7).

A test named ``test_g<#>_`` proves the row numbered ``#`` in the plan's
section 7. Breaks are applied to a scratch copy of the tree; each test here
fails on its break by asserting the behaviour the break removes. A refusal
test first runs the same input accepted.
"""

from __future__ import annotations

import json

from .flags_project import KEY, deliver, make_project, vsdd, write_record, write_story
from vsdd import policy
from vsdd.policy import POLICY_DIR
from vsdd.state import catalogue

ARTIFACTS = policy.load("artifacts")
CLASSES = policy.load("classes")
WALLS = policy.load("walls")


class TestG1RegistryRow:
    row = ARTIFACTS["flag"]

    def test_g1_cells_member_for_member(self):
        assert self.row["glob"] == ".factory/stories/flags/*.md"
        assert self.row["id"] == r"^\S(.*\S)?$"
        assert self.row["stem"] == "percent"
        assert self.row["max_bytes"] == 2000
        assert self.row["template"] == "flag.md"
        assert self.row["lock"] == "removed"
        frontmatter = self.row["frontmatter"]
        assert set(frontmatter) == {
            "id", "title", "status", "type", "default", "origin", "story",
            "lifetime", "remove_when", "permanent_because", "default_because", "repo",
        }
        assert frontmatter["status"] == ["active", "dropped"]
        assert frontmatter["type"] == ["boolean", "string", "number", "structure", "unknown"]
        assert frontmatter["origin"] == ["new", "inherited"]
        assert frontmatter["lifetime"] == ["temporary", "permanent", "unknown"]
        assert frontmatter["story"] == "ref:story?"
        assert frontmatter["repo"] == "str?"
        # every cell, member for member (twelve of twelve)
        assert frontmatter["id"] == "str"
        assert frontmatter["title"] == "str"
        assert frontmatter["default"] == "str?"
        assert frontmatter["remove_when"] == "str?"
        assert frontmatter["permanent_because"] == "str?"
        assert frontmatter["default_because"] == "str?"

    def test_g1_the_header_documents_stem_and_removed(self):
        # the raw header of the shipped table names every cell the [flag]
        # row carries: the stem column and the lock value "removed"
        # (WR-flags-core-C2-1)
        text = (POLICY_DIR / "artifacts.toml").read_text(encoding="utf-8")
        header = text.split("\n[", 1)[0]
        assert 'stem (the scheme that encodes the id into the file name, "percent"' in header
        assert "percent_stem" in header
        assert '"removed" =' in header
        assert "the flag record's computed state" in header

    def test_g1_an_unknown_stem_scheme_is_a_registry_error(self):
        # plan 3.2: an unknown `stem` cell is a RegistryError naming the row
        import pytest

        from vsdd.state import artifacts as A

        # accepted first: the shipped row compiles, stem and all
        A._compile_kind("flag", dict(self.row))
        with pytest.raises(A.RegistryError, match="unknown stem scheme 'nope'"):
            A._compile_kind("flag-nope", {"glob": ".factory/stories/flags/*.md", "stem": "nope"})

    def test_g1_reveals_entry_and_list_exit_zero(self, tmp_path):
        assert WALLS["reveals"]["list flag"] == ["stories"]
        root = make_project(tmp_path)
        write_record(root)
        write_story(root)
        deliver(root, "S-7.01")
        code, out, err = vsdd(root, "list", "flag", "--json")
        assert code == 0, out + err
        payload = json.loads(out)
        rows = payload["rows"]
        assert [row["id"] for row in rows] == [KEY]
        assert rows[0]["status"] == "live"


class TestG2StoryKeys:
    def test_g2_four_keys_pinned(self):
        frontmatter = ARTIFACTS["story"]["frontmatter"]
        # no length pin: the frontmatter grows by a later unit's keys (the
        # importer's aliases make it 24); the four cells of F1 are pinned
        assert frontmatter["flag"] == "str?"
        assert frontmatter["flag_exempt"] == "str?"
        assert frontmatter["flag_irreversible"] == "str?"
        assert frontmatter["flag_change"] == ["enable", "remove", "withdraw", ""]


class TestG3ToolchainCap:
    def test_g3_toolchain_cap_widened(self):
        row = ARTIFACTS["toolchain"]
        assert row["max_bytes"] == 12000
        assert "[flags]" in row["frontmatter"]

    def test_g3_toolchain_sizes_and_caps_raise(self, tmp_path):
        from vsdd import config
        from vsdd.state import artifacts

        rel = ".factory/specs/architecture/toolchain.toml"
        plain = config.loads("schema = 1\n")
        text = ("# " + "x" * 997 + "\n") * 12  # twelve lines of 1,000 bytes
        assert len(text.encode()) == 12000
        assert artifacts.check_text(rel, text, config=plain) == []
        problems = artifacts.check_text(rel, text + "# y\n", config=plain)
        assert any(problem.code == "size_cap" for problem in problems)
        raised = config.loads("schema = 1\n[caps]\ntoolchain = 24000\n")
        assert artifacts.check_text(rel, text + "# y\n", config=raised) == []
        over_raised = text + ("# " + "y" * 997 + "\n") * 13  # past 24,000
        problems = artifacts.check_text(rel, over_raised, config=raised)
        assert any(problem.code == "size_cap" for problem in problems)


class TestG4WriterTexts:
    def test_g4_deferred_item_writer_carries_checkpoint(self):
        writer = ARTIFACTS["deferred-item"]["writer"]
        assert "vsdd checkpoint" in writer
        assert "flag-<stem>.md" in writer
        # the plan's section 2 cell, word for word at both ends: S6's
        # opening, and the plan's closing after the semicolon; the round-2
        # rewording fails the start here (WR-flags-core-C2-1)
        assert writer.startswith(
            "The main session through the defer skill, which only a person can invoke"
        )
        assert writer.endswith("; vsdd checkpoint, `flag-<stem>.md` for each live temporary flag")

    def test_g4_class_writer_texts(self):
        assert "[flags.approved]" in CLASSES["config"]["writer"]
        assert "no key of [flags]" in CLASSES["config"]["writer"]
        assert "the survey, for inherited flag records" in CLASSES["stories"]["writer"]
        assert "vsdd checkpoint" in CLASSES["deferred"]["writer"]

    def test_g4_a_flag_deferral_validates(self, tmp_path):
        root = make_project(tmp_path)
        rel = ".factory/deferred/flag-checkout.v2.md"
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "---\ntitle: Remove flag checkout-v2\ntarget: unscheduled\nsource: \"\"\n"
            "severity: \"\"\ndecided: 2026-11-29\n---\n\nDeferred until the flag is off.\n",
            encoding="utf-8",
        )
        code, out, err = vsdd(root, "validate", "--json")
        assert code == 0, out + err
        assert json.loads(out)["ok"] is True


class TestG5Skeleton:
    def test_g5_skeletons_agree(self):
        assert catalogue.skeleton_problems() == []


class TestG6StoryValidation:
    def test_g6_a_story_with_the_keys_validates_and_commits(self, tmp_path):
        from vsdd.state.commits import flush

        root = make_project(tmp_path)
        write_story(root)
        write_record(root)
        code, out, err = vsdd(root, "validate", "--json")
        assert code == 0, out + err
        assert json.loads(out)["ok"] is True
        result = flush(root, "test")
        assert result["state"] == "committed", result

    def test_g6_flag_change_accepts_its_words_and_refuses_others(self, tmp_path):
        root = make_project(tmp_path)
        for index, change in enumerate(("enable", "remove", "withdraw"), start=2):
            story = write_story(root, f"S-7.0{index}", flag=KEY, flag_change=change)
            code, out, err = vsdd(root, "validate")
            assert code == 0, (story, out + err)
        write_story(root, "S-7.05", flag=KEY, flag_change="on")
        code, out, err = vsdd(root, "validate")
        assert code == 1, out + err


class TestG7NewFlag:
    def test_g7_new_stamps_a_tidy_key(self, tmp_path):
        root = make_project(tmp_path)
        code, out, err = vsdd(
            root, "new", "flag", "checkout-v2",
            "title=x", "type=boolean", "origin=new", "lifetime=temporary",
        )
        assert code == 0, out + err
        stamped = root / out.strip()
        assert stamped.is_file()
        code, out, err = vsdd(root, "validate")
        assert code == 0, out + err  # the stamped file validates

    def test_g7_new_refuses_an_untidy_key_writing_nothing(self, tmp_path):
        root = make_project(tmp_path)
        values = ("title=x", "type=boolean", "origin=new", "lifetime=temporary")
        # the same input with a tidy key is accepted first
        code, out, err = vsdd(root, "new", "flag", "a-b", *values)
        assert code == 0, out + err
        code, out, err = vsdd(root, "new", "flag", "A B", *values)
        assert code == 2, out + err
        # nothing was written for the refused key: the directory holds the
        # tidy twin's record alone
        flags_dir = root / ".factory/stories/flags"
        assert sorted(path.name for path in flags_dir.iterdir()) == ["a-b.md"]
        assert not (root / ".factory/stories/flags/A B.md").exists()
        assert not (root / ".factory/stories/flags/%41%20B.md").exists()
