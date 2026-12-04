"""``vsdd env start`` and D8 (plan section 7, ``env``): which flags the
product runs with, and the line the product log names."""

from __future__ import annotations

import json
from pathlib import Path

from tests.unit import flags_story_project as world


def _config(root):
    from vsdd.config import load

    return load(root / ".factory" / "factory.toml")


def test_story(tmp_path):
    """D8: a story subject runs its own flag, on."""
    root, _run = world.make_project(tmp_path)
    more, line = _product_env(root, world.STORY)
    assert json.loads(more[world.OVERRIDE_ENV]) == {world.KEY: True}
    assert line.startswith("# vsdd flags: on checkout_v2")


def test_wave(tmp_path):
    """D8: any other subject turns every finished flag on; an unfinished one
    is left, with its why."""
    root, _run = world.make_project(tmp_path)
    more, line = _product_env(root, "W-01")
    # the sample's flag is finished only when every story behind it is
    # delivered: the admitted story is not, so the override is empty and
    # the flag is left
    import json

    assert json.loads(more.get(world.OVERRIDE_ENV, "{}")) == {}
    assert "left" in line and "checkout_v2" in line, line


def test_off(tmp_path):
    """Not on: the empty override and no line."""
    root, _run = world.make_project(tmp_path, flags=False)
    more, line = _product_env(root, world.STORY)
    assert more == {} and line == ""


def test_unmeasured(tmp_path):
    """A subject that is no story behind a flag: the D8 wave world runs, the
    unfished flag is left, and the line says why. And a flag record that
    does not parse is no crash: no flag goes on, the line says why (5.1,
    WR-flags-story-8)."""
    root, _run = world.make_project(tmp_path)
    more, line = _product_env(root, "S-nothere")
    override = world.OVERRIDE_ENV
    assert override not in more or json.loads(more[override]) == {}
    assert "left" in line and "checkout_v2" in line, line
    # a record that does not parse
    kind_dir = root / ".factory" / "stories" / "flags"
    (kind_dir / "broken.md").write_text("---\nthis is not: [closed\n", encoding="utf-8")
    more, line = _product_env(root, "W-01")
    assert json.loads(more.get(world.OVERRIDE_ENV, "{}")) == {}, (more, line)
    assert "left all" in line, line
    # a story subject keeps its own flag: it is said by the story file, not
    # by the records the broken file poisons
    more, line = _product_env(root, world.STORY)
    assert json.loads(more.get(world.OVERRIDE_ENV, "{}")) == {world.KEY: True}, (more, line)
    assert "# vsdd flags: on checkout_v2" in line, line


def test_wave_worlds(tmp_path, monkeypatch):
    """D8 by hand (WR-flags-story-13): the worlds A to F — A a finished
    flag, B a live flag whose story is not delivered and not descoped, C a
    ``pending`` token, D a permanent flag, E an inherited flag of unknown
    type, F a descoped story: only A (and, in F's world, the descoped
    story's flag) runs on."""
    root, _run = world.make_project(tmp_path)
    tree = world.worktree_of(root)
    # A, without a patch: a flag no story is behind (inherited, so live)
    standalone = Path(world.write_flag_record(root, "standalone"))
    standalone.write_text(standalone.read_text(encoding="utf-8").replace(
        "origin: new", "origin: inherited"), encoding="utf-8")
    forever = Path(world.write_flag_record(root, "forever"))
    forever.write_text(forever.read_text(encoding="utf-8").replace(
        "lifetime: temporary", "lifetime: permanent"), encoding="utf-8")
    murky = Path(world.write_flag_record(root, "murky"))
    murky.write_text(murky.read_text(encoding="utf-8").replace(
        "status: active", "status: dropped"), encoding="utf-8")
    # E: an inherited flag whose type no record states
    misty = Path(world.write_flag_record(root, "misty"))
    misty.write_text(misty.read_text(encoding="utf-8").replace(
        "origin: new", "origin: inherited").replace("type: boolean\n", ""),
        encoding="utf-8")
    # C: a live flag whose tests hold its pending token
    pended = Path(world.write_flag_record(root, "pended"))
    pended.write_text(pended.read_text(encoding="utf-8").replace(
        "origin: new", "origin: inherited"), encoding="utf-8")
    world.commit_story(root, {"tests/test_pended_flags.py":
                              "def test_moved__flag_pending_pended():\n    assert True\n"},
                      "a pending token for pended")
    from vsdd.flags.story_checks import product_env

    config = _config(root)
    # B (WR-flags-story-12): a live flag whose behind story is not delivered
    # and not descoped. The world's flag is inherited, so its computed state
    # is live although its owning story is not delivered: the undelivered
    # story is what holds it back, not the record being planned. The
    # records read from the disk, so no flush is needed
    record_path = Path(world.write_flag_record(root, world.KEY))
    record_path.write_text(record_path.read_text(encoding="utf-8").replace(
        "origin: new", "origin: inherited"), encoding="utf-8")
    more, line = product_env(root, config, "W-01", tree)
    override = json.loads(more.get(world.OVERRIDE_ENV, "{}"))
    assert "checkout_v2" not in override and "standalone" in override, (override, line)
    for why in ("checkout_v2 (story S-9.01 not delivered)",
                "pended (pending token in", "forever (lifetime permanent)",
                "murky (dropped)", "misty (type unknown)"):
        assert why in line, line
    # A: a flag whose behind story is delivered runs on
    # F: a descoped story is no hold-up
    from vsdd.state import decisions, story_unit

    monkeypatch.setattr(decisions, "story_done", lambda project, story: True)
    more, line = product_env(root, config, "W-01", tree)
    override = json.loads(more[world.OVERRIDE_ENV])
    assert override.get("checkout_v2") is True, (override, line)
    monkeypatch.setattr(decisions, "story_done", lambda project, story: False)
    monkeypatch.setattr(story_unit, "unit_decisions",
                        lambda *arguments, **keywords: {"blocking": {"status": "rejected"}})
    # the world record is live through the patch, and the world story behind
    # it, not delivered but descoped, no longer holds the flag back
    from vsdd.flags import records as records_mod

    monkeypatch.setattr(records_mod, "state", lambda project, frontmatter, **kw: "live")
    more, line = product_env(root, config, "W-01", tree)
    override = json.loads(more[world.OVERRIDE_ENV])
    assert override.get("checkout_v2") is True, (override, line)


def test_ports_free(tmp_path, monkeypatch):
    """env::ports_free (WR-flags-story-C1-4): the flags side is read before
    the port is claimed — a fault there leaves the ``ports.lock`` free, so a
    second start in the same process claims its port at once."""
    from tests.unit.test_cmd_env import RUN, run_main
    from vsdd.flags.story_checks import product_env
    from vsdd.gates import env as env_module
    from vsdd.gates.jobs import stop_products

    root, _run = world.make_project(tmp_path)
    world.red_world(root)
    set_keys(root, "commands", run=RUN)
    monkeypatch.setattr(env_module, "SETTLE_SECONDS", 0.3)
    monkeypatch.setattr(env_module, "READY_SECONDS", 0.0)
    monkeypatch.setattr(env_module, "probe_tool", lambda: None)
    real = product_env
    raised = {"once": False}

    def faulty(*args, **kwargs):
        if not raised["once"]:
            raised["once"] = True
            raise RuntimeError("the flags side cannot read")
        return real(*args, **kwargs)

    monkeypatch.setattr("vsdd.flags.story_checks.product_env", faulty)
    try:
        try:
            run_main(
                ["-C", str(root), "env", "start", "--subject", world.STORY, "--json"],
                environ={"HOME": str(tmp_path.parent), "VSDD_CALLER": _caller(root)},
            )
        except RuntimeError:
            pass  # the fault surfaced, however the dispatcher leaves it
        # the ports lock is free: the second start claims a port at once
        code, out, err = run_main(
            ["-C", str(root), "env", "start", "--subject", world.STORY, "--json"],
            environ={"HOME": str(tmp_path.parent), "VSDD_CALLER": _caller(root)},
        )
        assert code == 0, (out, err)
        payload = json.loads(out)
        assert payload.get("ok") is True, payload
        assert "ports.lock stayed held" not in json.dumps(payload), payload
    finally:
        stop_products(root, grace=1.5)


def test_wave_start_unmeasured(tmp_path, monkeypatch):
    """C1-4, O4 through ``vsdd env start`` (WR-flags-story-12): a wave
    subject whose flag record does not parse still starts the product —
    no flag on, the log line saying why — while the flags side is read
    outside the ports lock."""
    from tests.unit.test_cmd_env import RUN, run_main
    from vsdd.gates import env as env_module
    from vsdd.gates.jobs import store_of, stop_products

    root, _run = world.make_project(tmp_path)
    world.red_world(root)
    set_keys(root, "commands", run=RUN)
    kind_dir = root / ".factory" / "stories" / "flags"
    (kind_dir / "broken.md").write_text("---\nthis is not: [closed\n", encoding="utf-8")
    # the broken record stands uncommitted: the flush would refuse it, and
    # the flags side reads it from the disk it lies on
    monkeypatch.setattr(env_module, "SETTLE_SECONDS", 0.3)
    monkeypatch.setattr(env_module, "READY_SECONDS", 0.0)
    monkeypatch.setattr(env_module, "probe_tool", lambda: None)
    import subprocess as _sp

    head = _sp.run(["git", "rev-parse", "HEAD"], cwd=str(root), capture_output=True,
                   text=True).stdout.strip()
    try:
        code, out, err = run_main(
            ["-C", str(root), "env", "start", "--subject", "W-01", "--head", head, "--json"],
            environ={"HOME": str(tmp_path.parent), "VSDD_CALLER": _caller(root)},
        )
        assert code == 0, (out, err)
        payload = json.loads(out)
        assert payload.get("ok") is True, payload
        logs = sorted(store_of(root).glob("*.log"))
        assert logs, "no product log was written"
        text = logs[-1].read_text(encoding="utf-8", errors="replace")
        assert "# vsdd flags: on none;" in text, text
        assert "left all" in text, text
    finally:
        stop_products(root, grace=1.5)


def test_log_line(tmp_path, monkeypatch):
    """O4/env::log_line: the line the flags side answers is in the product's
    log, ahead of the product's own output."""
    from tests.unit.test_cmd_env import RUN, run_main
    from vsdd.gates import env as env_module
    from vsdd.gates.jobs import store_of, stop_products

    root, _run = world.make_project(tmp_path)
    world.red_world(root)
    set_keys(root, "commands", run=RUN)
    monkeypatch.setattr(env_module, "SETTLE_SECONDS", 0.3)
    monkeypatch.setattr(env_module, "READY_SECONDS", 0.0)
    monkeypatch.setattr(env_module, "probe_tool", lambda: None)
    try:
        code, out, err = run_main(
            ["-C", str(root), "env", "start", "--subject", world.STORY, "--json"],
            environ={"HOME": str(tmp_path.parent), "VSDD_CALLER": _caller(root)},
        )
        assert code == 0, (out, err)
        payload = json.loads(out)
        assert payload.get("ok") is True, payload
        logs = sorted(store_of(root).glob("*.log"))
        assert logs, "no product log was written"
        text = logs[-1].read_text(encoding="utf-8", errors="replace")
        assert "# vsdd flags: on checkout_v2" in text, text
    finally:
        stop_products(root, grace=1.5)


def _caller(root):
    from tests.unit.gate_project import IMPLEMENTER, _write_caller
    from tests.unit import story_ready

    return _write_caller(root, IMPLEMENTER, story_ready.SESSION)


def set_keys(root, section, **values):
    from tests.unit._repo import set_keys as _set

    _set(root, section, **values)


def _product_env(root, subject):
    from vsdd.flags.story_checks import product_env

    return product_env(root, _config(root), subject, world.worktree_of(root))
