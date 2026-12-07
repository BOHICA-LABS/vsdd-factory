"""The cross test with ``proof-drivers`` (plan 4.2): the real ``DRV`` plays
the script ``green`` behind the stand-in world (N7) up to ``open=brief``,
and ``GC.judge`` reads the record it leaves.

It skips only while ``EP/record.py`` is no file (RC 3.1); on a tree where
that file stands, a record that lacks ``commit`` (N3), ``turns`` (N4) or
``checks`` (N2) fails, naming the row. No session here is real: the
platform is the stand-in behind the ``sh`` wrapper.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from tests.e2e.proofs import record as RC
from tests.e2e.proofs import run as run_module
from tests.e2e.proofs import green_checks as GC

CMD = ["uv", "run", "--no-sync", "python", "-B", "tests/e2e/proofs/run.py"]

SUCCESS = {"subtype": "success", "is_error": False, "num_turns": 2,
           "total_cost_usd": 0.1}

#: The world: the script `green`'s opening rows to `open=brief` (N9 b).
WORLD = [
    {"match": "/vsdd-factory:setup",
     "acts": [{"init": ["--auto-allow", "extended"]}], "result": SUCCESS},
    {"match": "extended", "acts": [], "result": SUCCESS},
    {"match": "No to each of the four offers.", "acts": [], "result": SUCCESS},
    {"match": "/vsdd-factory:brief notes/tally.md",
     "acts": [{"open": {"kind": "brief", "cycle": "c-1",
                        "packet": "# The brief", "settle": False}}],
     "result": SUCCESS},
    {"match": "The notes answer every section; finish the brief.",
     "acts": [], "result": SUCCESS},
]

#: 3.1's keys, every one on every path of the judge (ORCH-446 adds
#: `not_shown`).
KEYS = {"proof", "ok", "failed", "commit", "tier", "limits", "sessions",
        "checks", "figures", "not_shown"}


@pytest.fixture()
def next_tree():
    return Path(run_module.NEXT)


def test_the_drivers_record_is_judged(tmp_path, next_tree):
    if not (Path(run_module.PROOFS) / "record.py").is_file():
        pytest.skip("proof-drivers: EP/record.py is no file yet (RP 3.1)")
    from tests.unit.proof_drivers_world import write_wrapper

    world = tmp_path / "world.json"
    world.write_text(json.dumps({"entries": WORLD, "taken": []}), encoding="utf-8")
    wrapper = write_wrapper(tmp_path)
    home = tmp_path / "home"
    home.mkdir()
    run_dir = tmp_path / "run"
    environment = dict(os.environ)
    environment.update({"PROOF_WORLD": str(world), "CLAUDE_CONFIG_DIR": str(home),
                        "PYTHONDONTWRITEBYTECODE": "1"})
    done = subprocess.run(
        CMD + ["green", "--dir", str(run_dir), "--claude", str(wrapper),
               "--claude-home", str(home), "--until", "open=brief"],
        cwd=next_tree, capture_output=True, text=True, env=environment, timeout=600,
    )
    # A driver refusal is a failure of its own, not a bare FileNotFoundError:
    # the record must be there, and the driver's output is the message.
    assert (run_dir / "proof.json").is_file(), done.stdout + done.stderr
    # A `--until` stop before any workflow was launched may exit 1 (O7 10.7):
    # the cross test asserts the check `record` and never the driver's exit.
    record = RC.read(run_dir)
    for row, key in (("commit", "commit (N3)"), ("turns", "turns (N4)"),
                     ("checks", "checks (N2)")):
        assert key.split(" ")[0] in record, f"the record lacks {key}"
    assert len(str(record.get("commit", ""))) == 40, "N3: the record's commit"
    report = GC.judge(run_dir)
    assert set(report) == KEYS, "3.1's keys on the judged report"
    assert by_name(report)["record"]["ok"], by_name(report)["record"]["text"]
    assert report["commit"] == record["commit"]
    assert report["tier"] == record["tier"]


def by_name(report: dict) -> dict:
    return {row["name"]: row for row in report["checks"]}


def test_the_scripts_digest_is_the_judges_constant(next_tree):
    """ORCH-751's tie, real at the join: the tree's green.toml is the script
    the judge's constant was read from -- the sentence `effect = { file = ... }`
    on the feature row, one the early cut of the script lacks -- so the
    file's sha256 equals the constant. A round that changes a script turns
    this red and moves the digest."""
    data = (next_tree / "tests" / "e2e" / "proofs" / "scripts"
            / GC.SCRIPT_NAME).read_bytes()
    assert GC.SCRIPT_NAME == "green.toml"
    assert "effect = { file = " in data.decode("utf-8")
    import hashlib

    assert hashlib.sha256(data).hexdigest() == GC.SCRIPT_SHA256


def test_feature_request_prefix_is_the_loaders():
    """C1-3's tie beside the digest tie: the judge's FEATURE_REQUEST is the
    loader's FEATURE_PREFIX, one definition and not two. The judge reads
    the constant through ``getattr(SC, "FEATURE_PREFIX", FEATURE_REQUEST)``
    -- the local copy stands only for an older loader's tree."""
    from tests.e2e.proofs import script as SC

    assert GC.FEATURE_REQUEST == SC.FEATURE_PREFIX
