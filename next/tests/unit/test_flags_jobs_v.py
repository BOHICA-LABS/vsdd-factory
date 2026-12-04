"""The flags of a started product in its job record (plan 3.6; D31-9
parts 4 and 5; tests v::*): the record's `flags` key, the schema fixtures,
and the base's refusals unchanged."""

import json

from tests.unit import flags_jobs_project as F
from vsdd.flags import tree_checks as TC

from vsdd.schema import load_registry, validate
from pathlib import Path

# the unit's one fixture module and the env-start fixtures, registered as
# plugins, never imported by hand (WR-flags-jobs-15, WR-flags-jobs-12); the
# env-start fixtures come from their support module, never from the test
# module ``test_env_head_flow``: a test module named here gives its fixtures
# only where it was not collected first
pytest_plugins = ["tests.unit.flags_jobs_project", "tests.unit.env_head_fixtures"]

KEY = "checkout_v2"


def _config(root):
    from vsdd.config import load

    return load(root / ".factory" / "factory.toml")


def test_record(tmp_path):
    """v::record — a story subject with `flag`: the override turns that
    flag on, and the record's `on` are the override's true keys."""
    t = F.tree(tmp_path, records={KEY: {"story": "S-9.01"}},
               stories=["S-9.01"])
    record = TC.product_record(t.root, _config(t.root), "S-9.01", t.root)
    assert record == {"flags": {"on": [KEY], "on_n": 1}}, record


def test_off_same(tmp_path):
    """v::off_same — flags off: `{}`, so the base's keys stand unchanged;
    `config` None: `{}`."""
    t = F.tree(tmp_path, flags=False)
    record = TC.product_record(t.root, _config(t.root), "S-9.01", t.root)
    assert record == {}
    assert TC.product_record(t.root, None, "S-9.01", t.root) == {}
    # a subject that is no story: every live, temporary, boolean flag that
    # is finished is on (D8's rule)
    t2 = F.tree(tmp_path / "nonstory", records={KEY: {"story": "S-9.01"}},
                stories=["S-9.01"])
    record = TC.product_record(t2.root, _config(t2.root), "maintain", t2.root)
    assert record["flags"]["on"] == [KEY] and record["flags"]["on_n"] == 1


def test_cap(tmp_path, monkeypatch):
    """v::cap — eleven keys on: `on` keeps 8, `on_n` counts 11; a name over
    100 characters is cut; the key after the bar is the base's refusal."""
    import json as _json

    import vsdd.flags.story_checks as SCK

    t2 = F.tree(tmp_path / "cap")
    override = {f"key_{i:02d}": True for i in range(10)}
    override["k" * 130] = True
    override_name = "TALLY_FLAG_VALUES"
    env = {override_name: _json.dumps(override)}

    def many(project, config, subject, tree):
        return env, "# vsdd flags: on many"

    monkeypatch.setattr(SCK, "product_env", many)
    record = TC.product_record(t2.root, _config(t2.root), "S-9.01", t2.root)
    flags = record["flags"]
    assert flags["on_n"] == 11
    assert len(flags["on"]) == 8
    assert all(len(one) <= 100 for one in flags["on"])


def test_schema():
    """v::schema — the fixtures: `valid_product-flags` validates;
    `invalid_product-flags-on` (no `on`) fails the product branch; the
    `on` items are strings of at most 100."""
    here = Path(__file__).resolve().parent
    schemas = here.parents[1] / "plugins" / "vsdd-factory" / "schemas"
    registry = load_registry(schemas)
    schema = registry["job-record.schema.json"]
    valid = json.loads(
        (here / "fixtures/schemas/job-record/valid_product-flags.json").read_text())
    assert validate(valid, schema, registry) == []
    invalid = json.loads(
        (here / "fixtures/schemas/job-record/invalid_product-flags-on.json").read_text())
    assert validate(invalid, schema, registry)
    over = json.loads(json.dumps(valid))
    over["flags"]["on"] = ["k" * 101]
    assert validate(over, schema, registry)
    over["flags"] = {"on": [f"k{i}" for i in range(9)], "on_n": 9}
    assert validate(over, schema, registry)


def test_env_statement():
    """v::record's twin (D31-9 part 4, WR-flags-jobs-12): the one statement
    of the story path stands — `_launch_locked` updates the record with
    `_flag_record` directly after the product record is built."""
    import inspect

    from vsdd.gates import env

    source = inspect.getsource(env._launch_locked)
    assert "record = _product_record(" in source
    assert "record.update(_flag_record(root, config, subject, worktree))" in source
    # the statement stands directly after the record is built
    assert source.index("record = _product_record(") \
        < source.index("record.update(_flag_record(")


def test_env_record(tmp_path, patches, finish, pc_standin):
    """v::record through the dispatcher (WR-flags-jobs-12): a real `env
    start` for a subject that is no story writes the job record whose
    `flags` key product_record built — the override's true keys."""
    from tests.unit import flags_project, state_fixtures
    from tests.unit import test_env_head_flow as flow

    root, _h1, _h2 = flow.repository(tmp_path)
    finish.append(root)
    F.write_tables(root)
    head = F.commit_files(root, {"src/flagwire.py": F.WIRE_BODY,
                                 "defs/flags.toml": F.DEFS_BODY,
                                 "docs/runbook.md": F.RUNBOOK_BODY})
    F.write_record(root, KEY, story="S-9.01")
    state_fixtures.open_cycle(root)
    flags_project.deliver(root, "S-9.01")
    code, payload = flow._start(root, "W-01", head, tmp_path)
    assert code == 0, payload
    record = flow.record_for(root, "W-01")
    assert record["flags"]["on"] == [KEY], record.get("flags")
    assert record["flags"]["on_n"] == 1


def test_env_cap(tmp_path, patches, finish, pc_standin):
    """v::cap through the dispatcher (WR-flags-jobs-12): the flags key is
    inside the record the size bar measures — a start whose record passes
    the bar only once the flags key is counted is refused as at the base,
    and the same start with flags off is taken."""
    from tests.unit import _repo, test_env_head_flow as flow
    from vsdd.gates.env import stop_products
    from vsdd.gates.jobs import RECORD_CAP, RECORD_HEADROOM

    bar = RECORD_CAP - RECORD_HEADROOM
    root, _h1, _h2 = flow.repository(tmp_path)
    finish.append(root)
    head = F.commit_files(root, {"src/flagwire.py": F.WIRE_BODY})

    # flags off, no padding: the written record's own bytes calibrate the
    # in-memory size the bar measures
    code, payload = flow._start(root, "W-00", head, tmp_path)
    assert code == 0, payload
    base = flow.record_for(root, "W-00")
    size0 = len(json.dumps(base, ensure_ascii=False, sort_keys=True)
                .encode("utf-8"))
    stop_products(root, grace=1.0)
    F.write_tables(root)
    F.write_record(root, KEY, story="S-9.01")
    from tests.unit import flags_project, state_fixtures

    state_fixtures.open_cycle(root)
    flags_project.deliver(root, "S-9.01")

    def start_with(pad: str, subject: str):
        # the padding rides a comment behind a sleep: the product stays up
        # while the record is under the bar, and the bytes are the run
        # command's own
        _repo.set_keys(root, "commands", run=f"sleep 30 {pad}")
        return flow._start(root, subject, head, tmp_path)

    pad = max(0, bar - size0 - 60)
    refused = None
    for index in range(60):
        code, payload = start_with("#" * pad, f"W-c{index}")
        if code != 0:
            if "the product record would be" in str(payload.get("error", "")):
                refused = payload
                break
        stop_products(root, grace=1.0)
        pad += 10
    assert refused is not None, "no padding brought the record over the bar"
    error = refused.get("error", "")
    assert "the product record would be" in error, error
    assert str(RECORD_CAP) in error, error
    # the same start with the flags key out of the record: under the bar,
    # the start is taken (WR-flags-jobs-12, the key after the bar)
    stop_products(root, grace=1.0)
    _repo.set_keys(root, "flags", enabled=False)
    code, payload = start_with("#" * pad, "W-off")
    assert code == 0, payload
