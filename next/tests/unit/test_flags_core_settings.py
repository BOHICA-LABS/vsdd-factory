"""The ``[flags]`` keys: the loader's tables, the states, the readers
(plan flags-core section 7, S1 to S8).

A test named ``test_s<#>_`` proves the row numbered ``#`` in the plan's
section 7. Breaks are applied to a scratch copy of the tree; each test here
fails on its break by asserting the behaviour the break removes. A refusal
test first runs the same input accepted.
"""

from __future__ import annotations

import json

import pytest

from .flags_project import make_project, vsdd
from vsdd import config
from vsdd import policy
from vsdd.flags import settings as ST

ARTIFACTS = policy.load("artifacts")


def loads(text: str) -> config.Config:
    return config.loads("schema = 1\n" + text)


def no_flags() -> config.Config:
    return config.loads("schema = 1\n")


class TestS1ThePathTable:
    def test_s1_no_section_off_with_defaults(self):
        cfg = no_flags()
        flags = cfg.data["flags"]
        assert flags["state"] == "off"
        assert flags["person"] == {} and flags["repo"] == {}
        assert flags["approved"] == {}  # approved as written: nothing written
        assert flags["overrides"] == []
        values = flags["values"]
        assert values["enabled"] is None
        assert values["require"] == "high-risk"
        assert len(values) == len(ST.KEYS) - 1  # every key but repo
        assert ST.state(cfg.data["flags"]) == "off"
        # plain JSON throughout: the data survives a round trip (plan 3.3)
        import json

        assert json.loads(json.dumps(flags)) == flags

    def test_s1_written_approved_kept_as_written(self):
        cfg = loads("[flags]\nenabled = true\n[flags.approved]\nrunbook = \"r.md\"\n")
        flags = cfg.data["flags"]
        assert flags["approved"] == {"runbook": "r.md"}
        # with a repository named, the approved repo map rides when written
        cfg = loads(
            '[project]\nlayout = "hub"\n[[repo]]\nname = "acme"\npath = "acme"\nurl = "u"\n'
            '[flags.approved.repo.acme]\nrunbook = "r.md"\n'
        )
        assert cfg.data["flags"]["approved"] == {"repo": {"acme": {"runbook": "r.md"}}}
        import json

        assert json.loads(json.dumps(cfg.data["flags"])) == cfg.data["flags"]

    def test_s1_config_command_prints_the_six_keys(self, tmp_path):
        root = make_project(tmp_path)
        code, out, err = vsdd(root, "config", "--json")
        assert code == 0, out + err
        payload = json.loads(out)
        flags = payload["config"]["flags"]
        assert set(flags) == {"state", "person", "approved", "repo", "values", "overrides"}
        assert flags["state"] == "off"
        assert flags["values"]["require"] == "high-risk"

    def test_s1_enabled_true_requested_then_on(self):
        cfg = loads("[flags]\nenabled = true\n")
        assert cfg.data["flags"]["state"] == "requested"
        cfg = loads('[flags]\nenabled = true\n[flags.approved]\ndecision = "ADR-001"\n')
        assert cfg.data["flags"]["state"] == "on"


class TestS2TheThreeStates:
    def test_s2_matrix_by_hand(self):
        # (person's enabled, approved enabled, decision) -> state (plan D3)
        cases = [
            (None, None, None, "off"),
            (False, None, None, "off"),
            (True, None, None, "requested"),
            (True, False, None, "requested"),
            (None, True, None, "requested"),
            (None, True, "ADR-001", "on"),
            (None, False, "ADR-001", "off"),
            (True, False, "ADR-001", "on"),
            (False, True, "ADR-001", "off"),
        ]
        for person, approved, decision, wanted in cases:
            lines = ["[flags]"]
            if person is not None:
                lines.append(f"enabled = {str(person).lower()}")
            if approved is not None or decision is not None:
                lines.append("[flags.approved]")
                if approved is not None:
                    lines.append(f"enabled = {str(approved).lower()}")
                if decision is not None:
                    lines.append(f'decision = "{decision}"')
            cfg = loads("\n".join(lines) + "\n")
            assert cfg.data["flags"]["state"] == wanted, (person, approved, decision)


class TestS3TablesAndKeys:
    def test_s3_each_key_in_its_table_or_tables(self):
        person_only = {"require": '"high-risk"'}
        both = {
            "enabled": "true",
            "interface": '["src/**"]',
            "read_patterns": '["(?P<key>a+)"]',
            "bypass_patterns": '["a+"]',
            "test_patterns": '["(?P<key>a+)"]',
            "definition_patterns": '["(?P<key>a+)"]',
            "definitions": '["defs/**"]',
            "definitions_check": '""',
            "runbook": '""',
            "key_env": '["FLAG_KEY"]',
            "key_patterns": '["a+"]',
            "override_env": '"FLAG_VALUE"',
            "kill_switch_seconds": "30",
            "removal": '"human"',
        }
        proposal_only = {
            "detected": "true",
            "declined": '"no"',
            "source": '"existing"',
            "decision": '"ADR-001"',
            "standard": '"openfeature"',
            "contracts": '{ fallback = "BC-1.00.001" }',
        }
        # every key of [flags] accepted, each proposal-only key refused there
        section = "[flags]\n" + "\n".join(f"{k} = {v}" for k, v in {**person_only, **both}.items())
        cfg = loads(section + "\n")
        assert cfg.data["flags"]["person"]
        for key, value in proposal_only.items():
            with pytest.raises(config.ConfigError, match=r"is the survey's|unknown key"):
                loads(f"[flags]\n{key} = {value}\n")
        # every key but require in [flags.approved]; require refused there
        approved = "[flags.approved]\n" + "\n".join(
            f"{k} = {v}" for k, v in {**both, **proposal_only}.items()
        )
        cfg = loads(approved + "\n")
        assert cfg.data["flags"]["approved"]["decision"] == "ADR-001"
        with pytest.raises(config.ConfigError, match="person's key"):
            loads("[flags.approved]\nrequire = \"high-risk\"\n")
        # an unknown key is refused, in either table
        with pytest.raises(config.ConfigError, match="unknown key"):
            loads("[flags]\nsnooze = 1\n")
        with pytest.raises(config.ConfigError, match="unknown key"):
            loads("[flags.approved]\nsnooze = 1\n")

    def test_s3_remedies_are_named(self):
        with pytest.raises(config.ConfigError) as excinfo:
            loads("[flags]\ndetected = true\n")
        assert "is the survey's, in [flags.approved]" in str(excinfo.value)
        assert "remove the line" in str(excinfo.value)
        with pytest.raises(config.ConfigError) as excinfo:
            loads("[flags.approved]\nrequire = \"high-risk\"\n")
        assert "write it in [flags]" in str(excinfo.value)

    def test_s3_vsdd_config_exits_2(self, tmp_path):
        root = make_project(tmp_path)
        (root / ".factory/factory.toml").write_text(
            "schema = 1\n\n[flags]\ndetected = true\n", encoding="utf-8"
        )
        code, out, err = vsdd(root, "config")
        assert code == 2, out + err
        assert "is the survey's" in err


class TestS4ValuesAndRanges:
    def test_s4_choices_types_and_ranges(self):
        # require: its four and a fifth
        for value in ST.REQUIRE:
            loads(f'[flags]\nrequire = "{value}"\n')
        with pytest.raises(config.ConfigError, match="must be one of"):
            loads('[flags]\nrequire = "sometimes"\n')
        # seconds 0 and -1
        loads("[flags.approved]\nkill_switch_seconds = 0\n")
        with pytest.raises(config.ConfigError, match="at least 0"):
            loads("[flags.approved]\nkill_switch_seconds = -1\n")
        # wrong types, one a kind
        with pytest.raises(config.ConfigError, match="must be"):
            loads("[flags]\nenabled = \"yes\"\n")
        with pytest.raises(config.ConfigError, match="must be"):
            loads("[flags.approved]\nsource = \"borrowed\"\n")
        with pytest.raises(config.ConfigError, match="no environment name"):
            loads('[flags]\nkey_env = ["not a name"]\n')
        # D31-3 (6): the four empty keys are valid when empty, and `on` with them
        cfg = loads(
            '[flags]\nenabled = true\n[flags.approved]\ndecision = "ADR-001"\n'
            "key_env = []\nkey_patterns = []\ndefinition_patterns = []\n"
            'definitions_check = ""\n'
        )
        assert cfg.data["flags"]["state"] == "on"
        # a table that is no table
        with pytest.raises(config.ConfigError, match="must be a table"):
            loads("[flags]\nenabled = 1\napproved = 3\n")

    def test_s4_an_environment_name_is_checked(self):
        loads('[flags.approved]\noverride_env = "FLAG_VALUES"\n')
        with pytest.raises(config.ConfigError, match="no environment name"):
            loads('[flags.approved]\noverride_env = "not a name"\n')

    def test_s4_the_adr_decision_matches_the_id_cell(self):
        # the id cell of [adr] is the shape of a decision record id
        loads('[flags.approved]\ndecision = "ADR-001"\n')
        with pytest.raises(config.ConfigError, match="no decision record id"):
            loads('[flags.approved]\ndecision = "nope"\n')

    def test_s4_contracts_holds_only_its_four_names(self):
        loads(
            "[flags.approved]\ncontracts = { fallback = \"B\", startup = \"B\", "
            "kill_switch = \"B\", offline = \"B\" }\n"
        )
        with pytest.raises(config.ConfigError, match="unknown contract"):
            loads('[flags.approved]\ncontracts = { other = "B" }\n')

    def test_s4_str_and_list_kinds_are_typed(self):
        # a str key refuses a non-string
        with pytest.raises(config.ConfigError, match="must be a string"):
            loads("[flags]\nrunbook = 3\n")
        # a list key refuses a non-list, accepted as a list first
        loads('[flags]\ninterface = ["src/**"]\n')
        with pytest.raises(config.ConfigError, match="must be a list"):
            loads('[flags]\ninterface = "src/**"\n')


class TestS3CheckDirect:
    def test_s3_check_takes_an_approved_table_with_its_repo_subtable(self):
        # the survey's F-CHOICE calls check on a proposal's table as written,
        # repo subtable and all; the repository keys go through the same
        # REPO_KEYS loop parse runs
        cleaned = ST.check(
            {"repo": {"acme": {"runbook": "r.md"}}}, "approved", "[flags.approved]"
        )
        assert cleaned["repo"] == {"acme": {"runbook": "r.md"}}
        with pytest.raises(config.ConfigError, match="unknown key"):
            ST.check({"repo": {"acme": {"enabled": True}}}, "approved", "[flags.approved]")
        # a strayed repo key in [flags] stays the survey's-key refusal
        with pytest.raises(config.ConfigError, match="is the survey's"):
            ST.check({"repo": {}}, "person", "[flags]")


class TestS5Patterns:
    def test_s5_the_three_exceptions_are_refused(self):
        for text, reason in (("(", "does not compile"), ("a{99999999999}", "does not compile")):
            with pytest.raises(config.ConfigError, match=reason):
                loads(f'[flags]\nbypass_patterns = ["{text}"]\n')
        nested = "(" * 2000 + "a" + ")" * 2000  # RecursionError past re's depth
        with pytest.raises(config.ConfigError, match="does not compile"):
            loads(f'[flags]\nread_patterns = ["{nested}"]\n')
        # a read, test or definition pattern has the group `key`
        with pytest.raises(config.ConfigError) as excinfo:
            loads('[flags]\nread_patterns = ["a+"]\n')
        assert "no named group `key`" in str(excinfo.value)
        assert "write (?P<key>...)" in str(excinfo.value)
        with pytest.raises(config.ConfigError):
            loads('[flags]\ntest_patterns = ["a+"]\n')
        with pytest.raises(config.ConfigError):
            loads('[flags.approved]\ndefinition_patterns = ["a+"]\n')
        # a bypass or key pattern needs no group
        loads('[flags]\nbypass_patterns = ["a+"]\nkey_patterns = ["a+"]\n')

    def test_s5_never_off_on_an_invalid_value(self, tmp_path):
        root = make_project(tmp_path)
        (root / ".factory/factory.toml").write_text(
            'schema = 1\n\n[flags]\nenabled = true\nread_patterns = ["a+"]\n',
            encoding="utf-8",
        )
        code, out, err = vsdd(root, "config")
        assert code == 2, out + err
        assert "no named group" in err
        # a valid project answers, and it is not off
        (root / ".factory/factory.toml").write_text(
            'schema = 1\n\n[flags]\nenabled = true\nread_patterns = ["(?P<key>a+)"]\n',
            encoding="utf-8",
        )
        code, out, err = vsdd(root, "config", "--json")
        assert code == 0, out + err
        data = json.loads(out)
        flags = data["config"]["flags"]
        assert flags["state"] == "requested"


class TestS6WhoseValueWins:
    def test_s6_the_three_levels(self):
        cfg = loads(
            '[flags]\nremoval = "auto"\n[flags.approved]\nremoval = "human"\n'
            'runbook = "approved.md"\n'
        )
        flags = cfg.data["flags"]
        assert ST.value(flags, "removal") == "auto"  # the person's wins
        assert ST.value(flags, "runbook") == "approved.md"  # the approved table's
        assert ST.value(flags, "interface") == []  # the default, a plain JSON list
        assert ST.overrides(flags) == ["removal"]  # the person's keys but require, sorted
        # require is a person's key alone
        cfg = loads('[flags]\nrequire = "all"\n')
        flags = cfg.data["flags"]
        assert ST.value(flags, "require") == "all"
        assert "require" not in ST.overrides(flags)

    def test_s6_the_repositorys_three_levels(self):
        cfg = loads(
            '[project]\nlayout = "hub"\n'
            "[[repo]]\nname = \"acme\"\npath = \"acme\"\nurl = \"u\"\n"
            "[repo.flags]\ninterface = [\"acme/**\"]\n"
            '[flags.approved]\nremoval = "human"\n[flags.approved.repo.acme]\n'
            'runbook = "acme.md"\n'
        )
        flags = cfg.data["flags"]
        assert ST.value(flags, "interface", repo="acme") == ["acme/**"]  # the entry's own
        assert ST.value(flags, "runbook", repo="acme") == "acme.md"  # the approved repo's
        assert ST.value(flags, "runbook") == ""  # the project's
        assert ST.value(flags, "interface", repo="other") == []
        assert ST.overrides(flags) == ["repo.acme.interface"]

    def test_s6_compiled_gives_patterns(self):
        cfg = loads('[flags]\nread_patterns = ["(?P<key>a+)b", "(?P<key>c)"]\n')
        flags = cfg.data["flags"]
        compiled = ST.compiled(flags, "read_patterns")
        assert len(compiled) == 2
        match = compiled[0].search("xaab")
        assert match is not None and match.group("key") == "aa"
        assert ST.compiled(flags, "runbook") == ()
        with pytest.raises(config.ConfigError, match="does not compile"):
            ST.compiled({"person": {}, "approved": {"read_patterns": ["("]}}, "read_patterns")


class TestS7RequiresFlag:
    def test_s7_the_table_by_hand(self):
        marked = {"never": ST.requires_flag("marked", kind="feature", criticality="critical",
                                            product_exists=True)}
        assert marked == {"never": False}
        rows = [
            ("high-risk", "feature", "critical", True, True),
            ("high-risk", "feature", "high", True, True),
            ("high-risk", "feature", "medium", True, False),
            ("high-risk", "feature", "critical", False, False),
            ("high-risk", "fix", "critical", True, False),
            ("existing", "feature", "low", True, True),
            ("existing", "feature", "low", False, False),
            ("all", "feature", "low", False, True),
            ("all", "docs", "low", False, False),
            ("all", "port", "critical", True, True),
        ]
        for require, kind, criticality, product, wanted in rows:
            got = ST.requires_flag(require, kind=kind, criticality=criticality,
                                   product_exists=product)
            assert got is wanted, (require, kind, criticality, product)
        with pytest.raises(ValueError):
            ST.requires_flag("sometimes", kind="feature", criticality="high", product_exists=True)

    def test_s7_the_policy_tie(self):
        # requires_flag's two tables tie to the policy rows: the kinds it
        # calls risky are story kinds with a red gate (both states must be
        # evidenced), and the criticalities it reads are the story row's
        criticalities = ARTIFACTS["story"]["frontmatter"]["criticality"]
        assert isinstance(criticalities, list) and criticalities
        # the values the tie reads ship in the row: a rename there is a
        # change this test sees, not one it absorbs (WR-flags-core-4)
        assert {"critical", "high"} <= set(criticalities)
        kinds = _story_kinds()
        red = {kind for kind, row in kinds.items() if row["red_gate"]}
        assert {"feature", "port"} <= red  # the require table's kinds, red-gated
        for kind in red:
            # 'all' asks a flag of every red-gated kind and of no other
            assert ST.requires_flag(
                "all", kind=kind, criticality="low", product_exists=False
            ) is (kind in ("feature", "port"))
        for value in criticalities:
            # high-risk's risky criticalities are the story row's own values
            assert ST.requires_flag(
                "high-risk", kind="feature", criticality=value, product_exists=True
            ) is (value in ("critical", "high"))


class TestS8Repositories:
    def test_s8_a_hub_passes_and_strangers_are_refused(self):
        cfg = loads(
            '[project]\nlayout = "hub"\n'
            "[[repo]]\nname = \"acme\"\npath = \"acme\"\nurl = \"u\"\n"
            "[repo.flags]\ninterface = [\"acme/**\"]\nrunbook = \"acme.md\"\n"
        )
        flags = cfg.data["flags"]
        assert flags["repo"]["acme"]["interface"] == ["acme/**"]
        assert flags["repo"]["acme"]["runbook"] == "acme.md"
        # a ninth key is refused
        with pytest.raises(config.ConfigError, match="unknown key"):
            loads(
                '[project]\nlayout = "hub"\n'
                "[[repo]]\nname = \"acme\"\npath = \"acme\"\nurl = \"u\"\n"
                "[repo.flags]\nenabled = true\n"
            )
        # the approved repo table for an undeclared name is refused
        with pytest.raises(config.ConfigError, match="no repository of that name"):
            loads('[flags.approved.repo.nowhere]\ninterface = []\n')

    def test_s8_repo_tables_pass_through_the_loader(self, tmp_path):
        root = make_project(tmp_path)
        (root / ".factory/factory.toml").write_text(
            'schema = 1\n\n[project]\nlayout = "hub"\n'
            '[[repo]]\nname = "acme"\npath = "acme"\nurl = "u"\n'
            "[repo.flags]\ninterface = [\"acme/**\"]\n",
            encoding="utf-8",
        )
        code, out, err = vsdd(root, "config", "--json")
        assert code == 0, out + err
        data = json.loads(out)
        flags = data["config"]["flags"]
        assert flags["repo"]["acme"]["interface"] == ["acme/**"]


class TestFreshDefaults:
    def test_two_loads_share_no_default_object(self):
        # the shipped default of a list kind projects as a fresh list each
        # load (WR-flags-core-C1-1): no load's append reaches the next, and
        # the shipped tuple is never handed out
        first = no_flags().data["flags"]["values"]["interface"]
        second = no_flags().data["flags"]["values"]["interface"]
        assert first == [] and second == []
        assert first is not second
        first.append("src/flags/**")
        again = no_flags().data["flags"]["values"]["interface"]
        assert again == []
        # the default in the table itself is immutable
        assert ST._BY_NAME["interface"].default == ()
        assert ST._BY_NAME["key_env"].default == ()

    def test_every_key_is_hashable(self):
        # a frozen key with a list field raises TypeError on hash(); the
        # tuple defaults keep every row hashable (WR-flags-core-C1-1)
        assert len({key for key in ST.KEYS}) == len(ST.KEYS)
        for key in ST.KEYS:
            hash(key)


def _story_kinds() -> dict:
    from vsdd.policy import load as load_policy

    rows = load_policy("artifacts").get("story-kind", [])
    if isinstance(rows, dict):
        rows = [rows]
    return {row["id"]: row for row in rows}
