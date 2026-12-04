"""The loader's key list is the one list (findings AU-S2-03, AU-T2-13,
AU-T2-15, P3SEAM-06, SL1-47, SL1-49, AU-P2-03): the five tests of the plan
plus the config command."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest

from vsdd.config import ConfigError, leaf, loads, SPECS

from ._repo import make_project


def test_new_keys():
    """T1: the ten keys of P3COV-04 and P3OPS-11, and the loader's defaults
    for ``delivery.mode`` and ``delivery.ci``; the survey's limits keep
    their twelve names."""
    cfg = loads("schema = 1\n")
    for key in (
        "fidelity",
        "fuzz",
        "coverage",
        "integration",
        "lint_report",
        "format_report",
        "scan_report",
    ):
        assert cfg.get("commands", key) == "", key
    assert cfg.get("limits", "fuzz_seconds") == 300
    assert cfg.get("coverage") == {"min": {}}
    assert cfg.get("perf", "regression_pct") == 10
    assert cfg.get("delivery", "mode") == "pr"
    assert cfg.get("delivery", "ci") == "required"
    assert set(cfg.prelude_limits()) == {
        "agents",
        "story_agents",
        "stories_per_run",
        "attempts",
        "delivery_rounds",
        "gate_minutes",
        "ci_minutes",
        "passes",
        "rounds",
        "spikes_per_step",
        "spikes_per_run",
        "spike_minutes",
    }


def test_threshold_examples():
    """T2: the plan's worked examples, from D8 and 3.1."""
    ok = loads("schema = 1\n[limits]\nfuzz_seconds = 1\n[perf]\nregression_pct = 1\n")
    assert ok.get("limits", "fuzz_seconds") == 1
    assert ok.get("perf", "regression_pct") == 1
    for text in ("[limits]\nfuzz_seconds = 0\n", "[perf]\nregression_pct = 0\n"):
        with pytest.raises(ConfigError):
            loads("schema = 1\n" + text)
    # coverage.min: empty stays empty; 0 and 1 pass; out of range is refused;
    # an unnamed criticality is refused.
    assert loads("schema = 1\n").get("coverage", "min") == {}
    filled = loads("schema = 1\n[coverage.min]\ncritical = 0\nhigh = 1\n")
    assert filled.get("coverage", "min") == {"critical": 0, "high": 1}
    for value in ("1.01", "-0.1"):
        with pytest.raises(ConfigError):
            loads(f"schema = 1\n[coverage.min]\ncritical = {value}\n")
    with pytest.raises(ConfigError):
        loads("schema = 1\n[coverage.min]\nurgent = 0.5\n")
    # A fuzz command that is not empty holds {seconds}; "" and one that does
    # pass; unchanged-vs-set is the command test's (T17).
    assert loads('schema = 1\n[commands]\nfuzz = ""\n').get("commands", "fuzz") == ""
    kept = loads('schema = 1\n[commands]\nfuzz = "f {seconds}"\n')
    assert kept.get("commands", "fuzz") == "f {seconds}"


def test_fuzz_needs_seconds():
    """T3: D8's hole, in ``[commands]``, a component and a repo: a fuzz
    command without ``{seconds}`` never loads."""
    with pytest.raises(ConfigError):
        loads('schema = 1\n[commands]\nfuzz = "f"\n')
    ok = loads('schema = 1\n[commands]\nfuzz = "f {seconds}"\n')
    assert ok.get("commands", "fuzz") == "f {seconds}"
    component = 'schema = 1\n[[component]]\nname = "web"\npaths = []\n[component.commands]\nfuzz = "f"\n'
    with pytest.raises(ConfigError):
        loads(component)
    ok_component = loads(
        'schema = 1\n[[component]]\nname = "web"\npaths = []\n'
        '[component.commands]\nfuzz = "f {seconds}"\n'
    )
    assert ok_component.get("component")[0]["commands"]["fuzz"] == "f {seconds}"
    head = 'schema = 1\n[project]\nlayout = "hub"\n[[repo]]\nname = "a"\npath = "p"\nurl = "u"\n'
    with pytest.raises(ConfigError):
        loads(head + '[repo.commands]\nfuzz = "f"\n')
    ok_repo = loads(head + '[repo.commands]\nfuzz = "f {seconds}"\n')
    assert ok_repo.get("repo")[0]["commands"]["fuzz"] == "f {seconds}"


def test_leaf_table(monkeypatch):
    """T4: the keys of D1, to their table, name and kind — or ``None`` for
    everything that is no scalar key. ``team.enabled`` is a leaf exactly
    when ``SPECS`` has ``team``."""
    cases = {
        "limits.gate_minutes": (("limits",), "gate_minutes", "int1"),
        "limits.fuzz_seconds": (("limits",), "fuzz_seconds", "int1"),
        "commands.build": (("commands",), "build", "str"),
        "commands.fuzz": (("commands",), "fuzz", "str"),
        "commands.lint_report": (("commands",), "lint_report", "str"),
        "delivery.mode": (("delivery",), "mode", "str"),
        "holdout.mean_min": (("holdout",), "mean_min", "unit_ratio"),
        "evidence.wave_demo": (("evidence",), "wave_demo", "bool"),
        "maintain.sweeps": (("maintain",), "sweeps", "str_list"),
        "state.push": (("state",), "push", "bool"),
        "notify.channel": (("notify",), "channel", "str"),
        "hooks.main_session_wall": (("hooks",), "main_session_wall", "bool"),
        "spikes.per_step": (("spikes",), "per_step", "int0"),
        "release.changelog": (("release",), "changelog", "str"),
        "convergence.passes": (("convergence",), "passes", "int1"),
        "stops.plan": (("stops",), "plan", "str"),
        "hooks.rules.tests-first.strength": (
            ("hooks", "rules", "tests-first"),
            "strength",
            "strength",
        ),
        "hooks.rules.bash-git.attribution": (
            ("hooks", "rules", "bash-git"),
            "attribution",
            "strength",
        ),
        "hooks.rules.secrets.secret_globs": (
            ("hooks", "rules", "secrets"),
            "secret_globs",
            "str_list",
        ),
        "hooks.rules.auto-allow.scope": (("hooks", "rules", "auto-allow"), "scope", "str"),
        "caps.waived": (("caps",), "waived", "str_list"),
        "caps.story": (("caps",), "story", "int"),
        "commands.env.SCCACHE_DIR": (("commands", "env"), "SCCACHE_DIR", "str"),
        "perf.regression_pct": (("perf",), "regression_pct", "int1"),
        # flags-plan (FC-6): a person's flags key is a leaf, a proposal's
        # key is not
        "flags.require": (("flags",), "require", "str"),
        "flags.enabled": (("flags",), "enabled", "bool"),
        "flags.decision": None,
        # Not scalar keys: the schema key, tables, handled composites, keys
        # of sections other units add, malformed spellings.
        "schema": None,
        "limits": None,
        "hooks.rules": None,
        "mutation.kill_rate": None,
        "release.version_files": None,
        "coverage.min": None,
        "repo.name": None,
        "flags.approved.enabled": None,
        "hooks.rules.x!.strength": None,
        "hooks.rules.bash-git.nokey": None,
        "hooks.rules.auto-allow.strength": None,
        "commands.env.1X": None,
        "": None,
        "a..b": None,
        "with space": None,
        "é": None,
        "*": None,
        "x" * 600: None,
    }
    for key, want in cases.items():
        got = leaf(key)
        if want is None:
            assert got is None, key
        else:
            assert got.key == key and (got.table, got.name, got.kind) == want, key
    # team.enabled is a leaf exactly when SPECS has team (resolution P7):
    # the row is real on this tree, and the other half is proven by taking
    # it away for the length of one assertion — monkeypatch, never a bare
    # ``del``, which would drop the loader's row for the rest of the
    # process (finding STACK-team-core-1).
    saved = SPECS["team"]
    got = leaf("team.enabled")
    assert got is not None and (got.table, got.name, got.kind) == (
        ("team",),
        "enabled",
        "bool",
    ), got
    with monkeypatch.context() as removal:
        removal.delitem(SPECS, "team", raising=False)
        assert leaf("team.enabled") is None
    assert SPECS["team"] is saved  # the row is back, the same object it was


def test_hook_rule_keys_closed_per_rule():
    cfg = loads(
        "schema = 1\n"
        '[hooks.rules.bash-git]\nattribution = "block"\n'
        '[hooks.rules.secrets]\nsecret_globs = ["*.pem"]\n'
        '[hooks.rules.read-walls]\nstrength = "advise"\n'
    )
    rules = cfg.hook_rules()
    assert rules["bash-git"] == {"attribution": "block"}
    assert rules["secrets"] == {"secret_globs": ["*.pem"]}
    # A locked rule ignores strength: the setting is reported, not applied.
    assert "read-walls" in cfg.hook_problems
    # The three strengths load under a tunable rule.
    for strength in ("block", "advise", "off"):
        tuned = loads(f'schema = 1\n[hooks.rules.tests-first]\nstrength = "{strength}"\n')
        assert "tests-first" not in tuned.hook_problems, strength
    bad = loads('schema = 1\n[hooks.rules.tests-first]\nstrength = "blok"\n')
    assert "tests-first" in bad.hook_problems
    # An unknown key under a rule costs that rule its settings only; so does
    # a value of the wrong kind (T5: attribution is a strength, not a bool).
    faulty = loads(
        "schema = 1\n"
        '[hooks.rules.bash-git]\nattribution = true\nwrong_key = 1\n'
        '[hooks.rules.purity-advice]\npure_paths = ["src/**"]\n'
    )
    assert "bash-git" in faulty.hook_problems
    assert "purity-advice" in faulty.hook_rules()
    assert faulty.hook_rules()["purity-advice"] == {"pure_paths": ["src/**"]}
    assert faulty.hook_rules().get("bash-git") is None
    # Each fault stands alone: a boolean attribution, and a misspelled
    # strength, each cost their rule its settings by themselves.
    alone_bool = loads('schema = 1\n[hooks.rules.bash-git]\nattribution = true\n')
    assert "bash-git" in alone_bool.hook_problems
    assert alone_bool.hook_rules().get("bash-git") is None
    alone_typo = loads('schema = 1\n[hooks.rules.tests-first]\nstrength = "blok"\n')
    assert "tests-first" in alone_typo.hook_problems
    assert alone_typo.hook_rules().get("tests-first") is None
    # The two keys are bash-git's and bash-destructive's own: under any
    # other rule they are that rule's unknown keys (the fixture
    # attribution-under-another-rule; finding AU-T2-13).
    misplaced = loads(
        "schema = 1\n"
        '[hooks.rules.tests-first]\nattribution = "advise"\nallow_pr_close = true\n'
    )
    assert "tests-first" in misplaced.hook_problems
    assert misplaced.hook_rules().get("tests-first") is None


def test_key_table_parity():
    """config.SPECS is the one key list (decision 5): the shipped sample is
    an instance of it. Every key it carries is in SPECS, every section it
    carries is a SPECS section, and it loads clean."""
    sample = (
        Path(__file__).resolve().parents[2]
        / "tests" / "e2e" / "sample-project" / ".factory" / "factory.toml"
    )
    text = sample.read_text(encoding="utf-8")
    raw = tomllib.loads(text)
    loads(text)  # an unknown key or wrong type would raise here
    for section, incoming in raw.items():
        if section in ("schema", "caps", "discover"):
            continue
        assert section in SPECS, section
        for key, value in incoming.items():
            if isinstance(value, dict):  # a composite like [commands.env]
                continue
            assert key in SPECS[section], f"{section}.{key} is not in SPECS"
    # Loading fills every SPECS key, whichever of them the file carries: the
    # loader's defaults are the strict ones and nothing is left undefined.
    cfg = loads(text)
    for section, keys in SPECS.items():
        for key in keys:
            if section == "hooks" and key == "rules":
                continue
            assert key in cfg.data[section], f"{section}.{key} is unfilled"


def test_prelude_limits_equal_prelude_keys():
    """The limits the survey returns come from SPECS alone (AU-P2-03,
    AU-S2-09): names in prelude_limits, defaults from SPECS."""
    cfg = loads("schema = 1\n")
    limits = cfg.prelude_limits()
    assert limits["agents"] == SPECS["limits"]["agents_per_run"][0]
    assert limits["story_agents"] == SPECS["limits"]["agents_per_story"][0]
    assert limits["stories_per_run"] == SPECS["limits"]["stories_per_wave_run"][0]
    assert limits["attempts"] == SPECS["limits"]["step_attempts"][0]
    assert limits["delivery_rounds"] == SPECS["limits"]["delivery_rounds"][0]
    assert limits["gate_minutes"] == SPECS["limits"]["gate_minutes"][0]
    assert limits["ci_minutes"] == SPECS["delivery"]["ci_wait_minutes"][0]
    assert limits["passes"] == SPECS["convergence"]["passes"][0]
    assert limits["rounds"] == SPECS["convergence"]["rounds"][0]
    assert limits["spikes_per_step"] == SPECS["spikes"]["per_step"][0]
    assert limits["spikes_per_run"] == SPECS["spikes"]["per_run"][0]
    assert limits["spike_minutes"] == SPECS["spikes"]["minutes"][0]


def test_protected_paths_default_follows_release():
    cfg = loads("schema = 1\n")
    base = cfg.get("delivery", "protected_paths")
    assert base == [".github/**", ".env*", "CODEOWNERS", "CHANGELOG.md"]
    raised = loads(
        "schema = 1\n"
        '[release]\nchangelog = "RELEASES.md"\n'
        '[[release.version_files]]\npath = "src/version.py"\n'
    )
    assert raised.get("delivery", "protected_paths") == [
        ".github/**",
        ".env*",
        "CODEOWNERS",
        "RELEASES.md",
        "src/version.py",
    ]
    # A file that sets protected_paths is taken as written.
    explicit = loads(
        "schema = 1\n[delivery]\nprotected_paths = [\"custom/**\"]\n"
    )
    assert explicit.get("delivery", "protected_paths") == ["custom/**"]


def test_hook_fault_scope():
    # A fault under [hooks] itself is a ConfigError; a fault under a rule is
    # that rule's problem only (SL1-47, decision 6).
    with pytest.raises(ConfigError):
        loads('schema = 1\n[hooks]\nmain_session_wall = "yes-please"\n')
    with pytest.raises(ConfigError):
        loads("schema = 1\n[hooks]\nunknow_key = 1\n")
    # A non-table rule costs that rule its settings, not the file.
    soft = loads('schema = 1\n[hooks.rules]\nsecrets = "not-a-table"\n')
    assert set(soft.hook_problems) == {"secrets"}
    surviving = loads(
        "schema = 1\n"
        "[hooks.rules.bash-git]\nstrength = \"advise\"\n"
        "[hooks.rules.secrets]\nsecret_globs = \"oops\"\n"
    )
    assert surviving.hook_rules()["bash-git"] == {"strength": "advise"}
    assert set(surviving.hook_problems) == {"secrets"}


def test_raised_cap_applies_and_waived_skips():
    from vsdd.state import artifacts

    registry = artifacts.registry()
    kind = registry.kinds["story"]
    # 19 lines of 900 characters: over the 16,000-byte story cap, but every
    # body line inside the 1,000-character line rule.
    base = "\n".join("x" * 900 for _ in range(19))
    text = (
        "---\nid: S-9.01\ntitle: Big\nstatus: draft\ncycle: C-1\nkind: feature\n"
        "priority: P1\ncriticality: high\ncontracts: [BC-2.03.007]\n---\n\n"
        "## Acceptance criteria\n\n### AC-1 (BC-2.03.007)\n\n" + base + "\n"
    )
    config = loads("schema = 1\n")
    problems = [
        p.code
        for p in artifacts.check_text(
            ".factory/stories/E-9/S-9.01.md", text, config=config
        )
    ]
    assert "size_cap" in problems
    # The raised cap is the validated value: at most twice the default.
    raised = loads("schema = 1\n[caps]\nstory = 32000\n")
    problems = [
        p.code
        for p in artifacts.check_text(
            ".factory/stories/E-9/S-9.01.md", text, config=raised
        )
    ]
    assert "size_cap" not in problems
    # A waived file skips the cap check altogether.
    waived = loads(
        'schema = 1\n[caps]\nwaived = [".factory/stories/E-9/S-9.01.md"]\n'
    )
    problems = [
        p.code
        for p in artifacts.check_text(
            ".factory/stories/E-9/S-9.01.md", text, config=waived
        )
    ]
    assert "size_cap" not in problems


def test_config_command_prints_merged_data(tmp_path):
    from vsdd.cli import dispatch
    import io
    import json

    root = make_project(tmp_path / "cfg")
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), "config", "--json"],
        stdout=out,
        stderr=err,
        stdin_tty=True,
    )
    assert code == 0, err.getvalue()
    payload = json.loads(out.getvalue())
    assert payload["ok"] is True
    assert payload["config"]["schema"] == 1
    assert payload["hook_problems"] == {}
    assert payload["config"]["project"]["name"] == root.name


def _written_sections(root) -> dict:
    """The sections and keys ``init`` actually writes, parsed back."""
    raw = tomllib.loads((root / ".factory" / "factory.toml").read_text(encoding="utf-8"))
    raw.pop("schema", None)
    if "hooks" in raw:
        raw["hooks"].pop("rules", None)  # the --auto-allow scope, a composite
    return raw


def test_init_writes_exactly_the_specs_keys(tmp_path):
    """The rendered factory.toml is an instance of SPECS (decision 5): init
    states no key or default a second time (findings S3R-state-core-1,
    AU-S2-03, AU-T2-13). Every fixed section carries exactly the keys of its
    SPECS row, so a key dropped from the renderer, an added hand-typed one or
    a written protected_paths all fail here."""
    root = make_project(tmp_path / "parity")
    written = _written_sections(root)
    written_sections = set(written)
    expected = set(SPECS)  # [project] closes the file, every section present
    assert written_sections == expected, sorted(written_sections ^ expected)
    # delivery.protected_paths is the loader's computation from [release];
    # a written copy would freeze the AU-T2-15 fix at init time.
    assert "protected_paths" not in written["delivery"]
    # hooks.rules is a composite the loader fills; init writes only leaves.
    assert set(written["hooks"]) == {"main_session_wall", "log_retention_days"}
    # Every fixed section's written keys equal its SPECS row minus the two
    # composites: a section key init forgets to write shows here.
    for section, keys in SPECS.items():
        expected_keys = set(keys) - {"protected_paths", "rules"}
        assert set(written[section]) == expected_keys, (
            section,
            sorted(set(written[section]) ^ expected_keys),
        )


def test_init_undetected_values_equal_specs_defaults(tmp_path):
    """Every key detection has no answer for carries the SPECS default."""
    import io
    import json
    import subprocess

    from vsdd.cli import dispatch

    root = tmp_path / "defaults"
    root.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    subprocess.run(
        ["git", "config", "user.email", "t@e.st"], cwd=root, check=True, capture_output=True
    )
    subprocess.run(
        ["git", "config", "user.name", "T"], cwd=root, check=True, capture_output=True
    )
    (root / "README.md").write_text("# t\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
    subprocess.run(
        ["git", "commit", "-qm", "x"], cwd=root, check=True, capture_output=True
    )
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), "init", "--json"], stdout=out, stderr=err, stdin_tty=True
    )
    assert code == 0, err.getvalue()
    payload = json.loads(out.getvalue())
    undetected = payload["undetected"]
    assert undetected  # commands are undetected at slice depth
    written = _written_sections(root)
    for dotted in undetected:
        section, key = dotted.split(".", 1)
        assert written[section][key] == SPECS[section][key][0], dotted
    # Every key init did not detect carries the SPECS default, and every key
    # it detected carries the detected value: a default restated by hand
    # (say agents_per_run = 999) or a dropped key fails here (finding
    # S3R-state-core-1).
    detected = payload["detected"]
    for section, keys in SPECS.items():
        for key in keys:
            if section == "hooks" and key == "rules":
                continue  # the composite the loader fills
            if key == "protected_paths":
                continue  # never written: the loader derives it from [release]
            dotted = f"{section}.{key}"
            if dotted in detected:
                assert written[section][key] == detected[dotted], dotted
            else:
                assert written[section][key] == SPECS[section][key][0], dotted
    # A detected key carries the detected value, not the default: no remote
    # means mode local (detected), while a wholly undetected commands table
    # holds the loader's empty strings.
    assert written["delivery"]["mode"] == "local"  # no remote: detected, stricter
    assert written["commands"] == {key: "" for key in SPECS["commands"]}


def test_editing_release_changelog_moves_protected_paths(tmp_path):
    """Editing release.changelog moves the computed protected_paths: init
    writes no frozen copy (finding AU-T2-15, through a real init'd project)."""
    from vsdd.config import load

    root = make_project(tmp_path / "pp")
    loader = load(root / ".factory" / "factory.toml")
    assert "CHANGELOG.md" in loader.get("delivery", "protected_paths")
    from ._repo import set_keys

    set_keys(root, "release", changelog="RELEASES.md")
    edited = load(root / ".factory" / "factory.toml")
    protected = edited.get("delivery", "protected_paths")
    assert "RELEASES.md" in protected
    assert "CHANGELOG.md" not in protected


