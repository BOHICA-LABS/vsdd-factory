"""The two commands through the real launcher (plan
widen/wave-3/delivery-governed.md 1.4 rows 2, 3, 6; tests ``gc``):
``vsdd story deliver`` and ``vsdd story new-fix`` by ``py/launch.sh cli``.
The launcher is a subprocess of its own, so the paths it proves are the
record-driven ones: a fix story that a record admits (the run's sweep step),
a verdict that names none, and the wait and merge of a governed delivery.
"""

from __future__ import annotations

import json
from pathlib import Path

from tests.tool_path import with_uv
from tests.unit import delivery_governed_fixtures as gf
from tests.unit import delivery_fixtures as fx
from tests.unit import story_ready
from tests.unit._repo import set_keys

STORY = fx.STORY
LAUNCH = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py" / "launch.sh"

ENV = {"HOME": "", "PATH": with_uv("/usr/bin:/bin:/usr/local:/usr/local/bin:/opt/homebrew/bin")}


def _launch(root, *argv: str) -> tuple:
    # HOME sits above the project, so find-root's walk from -C reaches it;
    # the uv cache goes to a scratch folder (ORCH-19), never the person's
    home = Path(str(root)).parent
    cache = Path(str(root)) / ".factory" / "local" / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    env = {"HOME": str(home), "PATH": ENV["PATH"], "XDG_CACHE_HOME": str(cache)}
    # A run command carries a fresh marker per call (the fence's form F2).
    env["VSDD_CALLER"] = story_ready.write_caller(Path(str(root)))
    done = subprocess_run(argv, root, env)
    return done, env


def subprocess_run(argv, root, env):
    import subprocess

    return subprocess.run(
        ["sh", str(LAUNCH), "cli", "-C", str(root), *argv],
        cwd=str(root), capture_output=True, text=True, env=env,
    )


def test_launcher_delivers_a_wait_and_a_merge(tmp_path):
    """1.4 rows 2 and 3 through the launcher: the wait answers
    ``awaiting_merge``, exit 0, every key of ``delivery-data``; the
    approval merges."""
    ns = fx.deliverable(tmp_path)
    set_keys(ns.root, "delivery", merge="human")
    done, _env = _launch(ns.root, "story", "deliver", "--story", STORY,
                         "--run", ns.run, "--json")
    assert done.returncode == 0, done.stderr
    out = json.loads(done.stdout.strip().splitlines()[-1])
    assert out["state"] == "awaiting_merge" and out["ok"]
    assert out["needs_person"] == "configured"
    record = fx.closure_of(ns.root, STORY)["delivery"]
    gf.decide_merge(ns.root, STORY, digest=record["patch_id"])
    fx.refresh(ns.root, STORY)
    done, _env = _launch(ns.root, "story", "deliver", "--story", STORY,
                         "--run", ns.run, "--json")
    assert done.returncode == 0, done.stderr
    out = json.loads(done.stdout.strip().splitlines()[-1])
    assert out["state"] == "merged"


def test_launcher_new_fix_relays_the_survey(tmp_path):
    """1.4 row 6 through the launcher: ``vsdd story new-fix`` prints the
    survey object with ``units`` riding in it, on every answer; an unknown
    run is refused, exit 1; a usage defect exits 2. The scenarios hold
    whatever the sweep source answers (WR-delivery-governed-6): the served
    and refused answers of the sources are nf's, in process."""
    ns = story_ready.make_project(tmp_path)
    gf.set_cycle_kind(ns, "maintenance")
    run = gf.make_run(ns, workflow="maintain", cycle="")

    # a run the store does not know: ok false, exit 1, the survey object
    # whole all the same
    done, _env = _launch(ns, "story", "new-fix", "--maintain",
                         "--run", "r-unknown", "--json")
    assert done.returncode == 1, done.stderr
    out = json.loads(done.stdout.strip().splitlines()[-1])
    assert out["ok"] is False and "r-unknown" in out["error"]
    for key in ("ok", "error", "run_id", "workflow", "subject", "cycle", "project_dir",
                "plugin_root", "units"):
        assert key in out, key

    # a usage defect: no mode, exit 2
    done, _env = _launch(ns, "story", "new-fix", "--run", run, "--json")
    assert done.returncode == 2, done.stderr

    # a real W-01 verdict, written through the wave closure's round store as
    # test_verdicts_rest_perim.py builds one: the launcher serves the
    # blocking finding as a unit (1.4 row 6, WR-delivery-governed-6)
    from pathlib import Path

    from vsdd.state.cycles import closure_update

    # the maintain run holds the project's lock scope, so the wave run
    # carries its own
    wave_run = gf.make_run(ns, workflow="wave", subject="W-01", scope="test-cmd-wave")
    finding = gf.finding("wave:1:code:a")
    finding["expected"] = "the proof of wave:1:code:a passes"

    def mutate(record: dict) -> None:
        record["stages"]["gate-r1"] = {
            "state": "failed", "run": wave_run, "round": 1, "sha": "0" * 40,
            "findings": [finding], "needs": {}, "batches": 0,
            "holdout": {"seed": "", "contracts": {}},
        }

    closure_update(ns, fx.CYCLE, "wave", "W-01", mutate)
    done, _env = _launch(ns, "story", "new-fix", "--wave", "W-01", "--round", "2",
                         "--run", wave_run, "--json")
    assert done.returncode == 0, done.stderr
    out = json.loads(done.stdout.strip().splitlines()[-1])
    assert out["ok"] is True and out["error"] == "", out
    for key in ("ok", "error", "run_id", "workflow", "subject", "cycle", "project_dir",
                "plugin_root", "units"):
        assert key in out, key
    assert out["workflow"] == "wave" and out["subject"] == "W-01"
    assert out["run_id"] == wave_run and out["cycle"] == fx.CYCLE
    assert len(out["units"]) == 1, out
    assert out["units"][0]["fixes"] == ["wave:1:code:a"]
    assert out["units"][0]["kind"] == "fix"
    written = list((Path(ns) / ".factory" / "stories" / "E-0").glob("*.md"))
    assert len(written) == 1, written
