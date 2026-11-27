"""The shipped assets: exactly the 27 paths, everything parsable, every
``.factory/`` path one of the three homes, and every pin a pin (W10)."""

from __future__ import annotations

import json
import re

import pytest
import yaml

from .test_export_support import PLUGIN
from vsdd.export.engine import ASSET_PATHS

ASSETS = PLUGIN / "assets"


def test_exact_set():
    """Exactly the 27 paths of the plan, and each one a file on disk."""
    on_disk = sorted(
        str(path.relative_to(PLUGIN)) for path in ASSETS.rglob("*") if path.is_file()
    )
    assert sorted(ASSET_PATHS) == on_disk
    assert len(on_disk) == 27
    for relative in ASSET_PATHS:
        assert (PLUGIN / relative).is_file(), relative
        assert ".gitkeep" not in relative


def test_parse_and_caps():
    """Every YAML and JSON asset parses; the caps the assets sit under are
    the registry's rows, compared against, never recounted as literals
    (WR-export-15)."""
    for relative in ASSET_PATHS:
        path = PLUGIN / relative
        text = path.read_text(encoding="utf-8")
        if path.suffix in (".yaml", ".yml"):
            parsed = yaml.safe_load(text)
            assert isinstance(parsed, (dict, list)), relative
        if path.suffix == ".json":
            assert isinstance(json.loads(text), dict), relative
    from vsdd.gates.gate_demo import SCRIPT_CAP
    from vsdd.policy import load as load_policy

    row = load_policy("artifacts")["design-system"]
    cap = int(row["max_bytes"])
    assert row["glob"] == ".factory/specs/ux/design-system/**"
    # The cap is not a literal to recount but a ceiling an asset sits under:
    # every design-system file fits the registry's cap, and AC.tape sits
    # under the demo tape's own cap, gate_demo.SCRIPT_CAP.
    for relative in ASSET_PATHS:
        if relative.startswith("assets/design-system/"):
            size = (PLUGIN / relative).stat().st_size
            assert size <= cap, (relative, size)
        if relative.endswith("AC.tape"):
            size = (PLUGIN / relative).stat().st_size
            assert size <= SCRIPT_CAP, (relative, size)


def test_state_paths_known():
    """Every `.factory/` path in an asset begins with one of the three homes;
    nothing is pinned `@latest`; every non-actions `uses` is a 40-hex pin."""
    homes = (
        ".factory/specs/ux/design-system/",
        ".factory/demo/",
        ".factory/local/media/",
    )
    for relative in ASSET_PATHS:
        text = (PLUGIN / relative).read_text(encoding="utf-8")
        for match in re.finditer(r"\.factory/[A-Za-z0-9_.{}*/-]*", text):
            found = match.group(0)
            assert found.startswith(homes), (relative, found)
        if relative.endswith("demo-ci.yml"):
            for line in text.splitlines():
                if "uses:" in line and "@latest" in line:
                    raise AssertionError(f"@latest in {relative}: {line}")
                uses = re.search(r"uses:\s*(\S+)@(\S+)", line)
                if uses:
                    action, pin = uses.groups()
                    if not action.startswith("actions/"):
                        assert re.fullmatch(r"[0-9a-f]{40}", pin), (relative, line)


def test_component_registry_starts_the_design_system():
    """The registry the starter ships points at the ux design-system home."""
    text = (ASSETS / "design-system" / "components" / "component-registry.yaml").read_text(
        encoding="utf-8"
    )
    assert ".factory/specs/ux/design-system/components/" in text
    assert 'generated_by: "vsdd-factory starter"' in text
    assert "MCP" not in text


def test_justfile_recipes_match_the_command_keys():
    """Every `commands.<key>` the justfile names is a `[commands]` key of the
    public configuration, read from the loader itself, not from a literal
    list here (WR-export-15)."""
    from vsdd import config as config_module

    text = (ASSETS / "scaffold" / "justfile").read_text(encoding="utf-8")
    named = config_module.loads("schema = 1\n").data["commands"]
    spoken = re.findall(r"commands\.([A-Za-z0-9_]+)", text)
    assert spoken, "the justfile names no command key"
    for key in spoken:
        assert key in named, (key, sorted(named))
    assert "@latest" not in text
    assert ".factory/" not in text  # the asset carries no .factory/ path


def test_css_cap_has_no_fallback(monkeypatch):
    """A registry without the design-system row is a broken policy: the cap
    is refused, naming the row, never assumed at a default of bytes
    (WR-export-15). The Refuse is what `export pdf --css` answers, exit 2."""
    import vsdd.policy as policy_module

    from vsdd.cli import cmd_export
    from vsdd.cli.dispatch import Refuse

    monkeypatch.setattr(policy_module, "load", lambda name: {"design-system": {}})
    with pytest.raises(Refuse) as caught:
        cmd_export._css_cap()
    assert "policy/artifacts.toml" in str(caught.value)


def test_stderr_scan_reads_the_whole_stream(tmp_path, monkeypatch):
    """The engine's whole standard error is scanned for a NOT_SET_UP phrase —
    only its last 2,000 characters carry into the detail, so a phrase above
    the tail is still the set-up remedy (WR-export-15)."""
    from .test_export_support import doubles
    from vsdd.cli.dispatch import Refuse
    from vsdd.export import engine

    double_dir = doubles(tmp_path / "doubles")
    for name, value in {
        "DOUBLE_STATE": str(tmp_path / "state"),
        "DOUBLE_LOG": str(tmp_path / "log"),
    }.items():
        monkeypatch.setenv(name, value)

    def deliver(mode: str, target):
        monkeypatch.setenv("DOUBLE_MODE", mode)

        def build(private):
            return [
                str(double_dir / "npx"),
                "--no",
                "--",
                "pin",
                "pdf",
                "x",
                str(private / "out.pdf"),
            ]

        return engine.deliver(
            build,
            source=tmp_path / "in.md",
            target=target,
            fmt="pdf",
            engine="pin@test",
            setup_kind="pdf",
        )

    # The phrase lands past the 2,000-character tail: the set-up remedy, 2.
    with pytest.raises(Refuse) as caught:
        deliver("late_not_setup", tmp_path / "r.pdf")
    assert "not set up on this machine" in str(caught.value)
    # A tail pushed back by filler still carries into the detail — here with
    # no phrase in the stream at all.
    result, code = deliver("stderr_tail", tmp_path / "r2.pdf")
    assert code == 1 and result["reason"] == "engine_failed"
    assert "filler line 259" in result["detail"], result["detail"]
    assert "filler line 0" not in result["detail"]
