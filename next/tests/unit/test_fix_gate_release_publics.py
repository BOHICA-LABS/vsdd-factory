"""The round fix-gate-release: the public names of the wave gate's rotation,
refusal shell, rounds trim and kept repro (WR-gate-release-F1-1, -F2-1), and
of the wave-checks thresholds (WR-gate-release-F1-2, -F2-2). No private name
of another module stands in the release's or the baseline part's imports."""

from __future__ import annotations

import inspect
from pathlib import Path


def _plugin_py() -> Path:
    return Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py" / "vsdd"


def test_gate_wave_publishes_the_public_names():
    """The gatelib pattern (``coded_command = _coded_command``): the same
    object under each spelling."""
    from vsdd.gates import gate_wave

    assert gate_wave.rotation is gate_wave._rotation
    assert gate_wave.Refused is gate_wave._Refused
    assert gate_wave.trim_rounds is gate_wave._trim_rounds
    assert gate_wave.kept_repro is gate_wave._kept_repro
    for name in ("rotation", "Refused", "trim_rounds", "kept_repro"):
        assert name in gate_wave.__all__, name


def test_release_names_no_underscore_name_of_gate_wave():
    """WR-gate-release-F1-1: the release imports the public names; a private
    name of gate_wave stands in none of its lines."""
    from vsdd.gates import gate_release

    source = inspect.getsource(gate_release)
    offenders = [token for token in source.split() if "gate_wave._" in token]
    assert offenders == [], offenders
    for line in source.splitlines():
        stripped = line.strip()
        if stripped.startswith("from .gate_wave import"):
            names = [one.strip() for one in stripped.split("import ", 1)[1].split(",")]
            private = [one for one in names if one.startswith("_")]
            assert private == [], (line, private)


def test_thresholds_public_and_used():
    """WR-gate-release-F1-2: the thresholds rule is public, and the
    baseline's part calls the public name."""
    from vsdd.gates.checks import mutation

    assert mutation.thresholds is mutation._thresholds
    assert "thresholds" in mutation.__all__

    source = (_plugin_py() / "gates" / "checks" / "baseline_part.py").read_text(
        encoding="utf-8"
    )
    offenders = [token for token in source.split() if "mutation._" in token]
    assert offenders == [], offenders
    assert "mutation.thresholds(" in source, "the part calls the public name"


def test_kept_repro_round_trip():
    """The public kept-repro keeps what the private one kept."""
    from vsdd.gates import gate_wave

    kept = gate_wave.kept_repro("r" * (gate_wave.REPRO_KEPT + 50))
    assert len(kept) == gate_wave.REPRO_KEPT
    assert kept.endswith("]")
    assert gate_wave.kept_repro("whole repro") == "whole repro"
