"""The two schemas of the job layer (plan jobs-rest.md 3.4, 7).

``schema::every_record`` holds every record the job layer writes to
``job-record``; ``schema::env_results`` holds every row of the result table
of section 3.1 to ``env-result``; ``schema::ties`` holds the schemas to the
constants of the code, so neither can drift alone.
"""

from __future__ import annotations

import pytest

from vsdd.gates import env
from vsdd.gates.jobs import (
    JobSpec,
    _job_record,
    _minimal_record,
    _new_nonce,
    _now,
    job_key,
)
from vsdd.schema import is_valid, validate
from vsdd.state.store import schema_of


@pytest.fixture
def root(tmp_path):
    return tmp_path / "any-project"


def _spec(root, **kwargs) -> JobSpec:
    kwargs.setdefault("command", "gate red")
    kwargs.setdefault("subject", "S-9.01")
    kwargs.setdefault("args", {"command": "echo ok", "cwd": str(root)})
    return JobSpec(commit="", work="vsdd.gates.jobs:run_shell", error_shape={}, **kwargs)


def _product(root, **overrides) -> dict:
    from pathlib import Path

    key = overrides.pop("key", job_key("env", "demo-1", ""))
    record = env._product_record("demo-1", None, 28100, Path(root) / "wt", "", "run", key)
    record.update(overrides)
    return record


def test_every_record(root):
    """Every record the layer writes validates: queued, running and done jobs,
    the minimal record in all its derivations, and a product starting without
    and with its pid, and running."""
    schema = schema_of("job-record")
    key = job_key("gate red", "S-9.01", "")
    queued = _job_record(key, _spec(root), _new_nonce(), 1, 600)
    running = dict(queued, state="running", started=_now(), pid=4321,
                   command_pgid=4321, command_started=_now())
    done = dict(running, state="done", finished=_now(), collected=True)
    shed = dict(done)
    for optional in ("args", "error_shape"):
        shed.pop(optional)
    workerless = dict(done, command_started=None)
    minimal = _minimal_record(done, "done")
    degenerate = {"v": 1, "key": None, "kind": None, "state": "running",
                  "nonce": None, "collected": False, "starts": 1}
    starting = _product(root)
    forked = _product(root, pid=4321)
    live = _product(root, pid=4321, state="running")
    for record, name in (
        (queued, "queued"),
        (running, "running"),
        (done, "done"),
        (shed, "done after the writer shed args and error_shape"),
        (workerless, "done before a command began"),
        (minimal, "minimal"),
        (degenerate, "minimal of a lost derivation"),
        (starting, "product starting before the fork"),
        (forked, "product starting with its pid"),
        (live, "product running"),
    ):
        assert is_valid(record, schema), f"the {name} record does not validate: {record}"


def test_every_record_break(root):
    """The break of schema::every_record: a product record grown by a key no
    builder writes is refused, so a writer and its schema move together."""
    schema = schema_of("job-record")
    grown = _product(root)
    grown["collected"] = True  # a key only the job builder writes
    assert validate(grown, schema), "a key the product builder never writes passed the schema"


def test_env_results(root):
    """Each row of the 3.1 table by keys, types and exit, against env-result."""
    key = job_key("env", "demo-1", "")
    log_path = root / ".factory" / "local" / "jobs" / f"{key}.log"
    running = _product(root, pid=4321, state="running")
    answered, code = env._answer(running, True, log_path)
    assert code == 0
    assert set(answered) == {"ok", "url", "port", "pid", "ready", "log"}
    assert answered["ok"] is True and answered["ready"] is True
    assert isinstance(answered["port"], int) and isinstance(answered["pid"], int)
    unmeasured, code = env._answer(running, False, log_path)
    assert code == 0 and unmeasured["ready"] is False
    assert is_valid(unmeasured, schema_of("env-result"))
    for error in (
        f"the worktree {root} does not exist",
        "commands.run is empty: set it in factory.toml",
        "no port is free in 28100-28199",
        "the run command exited with 3 on three ports; log tail: ",
        "another start is choosing a port; ports.lock stayed held",
        "the product record would be 99999 bytes, over the 3872-byte limit "
        "(the 4000-byte cap less 128 bytes kept for later writes)",
        "another start of this subject is still settling",
        f"the product lock stays held: {log_path} is held by a process the tool did not record",
    ):
        refused, code = env._refusal(error, log_path)
        assert code == 1
        assert set(refused) == {"ok", "error", "log"}
        assert refused["ok"] is False and refused["error"] == error
        assert is_valid(refused, schema_of("env-result")), refused


def test_ties():
    """The schemas' port range, states and key length are the code's (3.4)."""
    key = job_key("gate red", "S-9.01", "")
    record = _job_record(key, _spec(""), _new_nonce(), 1, 600)
    product = _product("")
    schema = schema_of("job-record")
    for branch in schema["anyOf"]:
        port = branch["properties"].get("port")
        if port:
            assert port["minimum"] == env._PORT_LOW
            assert port["maximum"] == env._PORT_HIGH
    for branch in schema_of("env-result")["anyOf"]:
        port = branch["properties"].get("port")
        if port:
            assert port["minimum"] == env._PORT_LOW
            assert port["maximum"] == env._PORT_HIGH
    states = set()
    for branch in schema["anyOf"]:
        states |= set(branch["properties"]["state"]["enum"])
    assert states == {"queued", "running", "done", "starting"}, states
    assert len(record["nonce"]) == 16 == len(record["key"]) == len(product["key"])
    key_lengths = {
        branch["properties"]["key"].get("maxLength")
        for branch in schema["anyOf"]
        if isinstance(branch["properties"].get("key"), dict)
        and branch["properties"]["key"].get("maxLength")
    }
    assert key_lengths == {16}, key_lengths
    # The minimal branch's kind is an enum of the two kinds and null (3.4,
    # WR-jobs-rest-14): a minimal record typed as any string fails it.
    posted = {"v": 1, "key": None, "kind": "posted", "state": "running",
              "nonce": None, "collected": False, "starts": 1}
    assert not is_valid(posted, schema), "a minimal record of any kind validated"


def test_missing_schema_raises_not_refuses(root, monkeypatch):
    """A schema registry that is missing or broken raises, so a live product
    is never turned into refusal 8 by a registry fault, and the answer
    builder's translation names the schema (WR-jobs-rest-11)."""
    import vsdd.state.store as store_module
    from vsdd.state.store import StoreError

    def broken(name):
        raise StoreError("no_schema", f"no shipped schema named {name!r}")

    monkeypatch.setattr(store_module, "schema_of", broken)
    store = root / ".factory" / "local" / "jobs"
    store.mkdir(parents=True, exist_ok=True)
    key = job_key("env", "demo-1", "")
    (store / f"{key}.json").write_text("{}", encoding="utf-8")
    with pytest.raises(StoreError):
        env._record(store, key)
    with pytest.raises(ValueError, match="env-result"):
        env._validated({"ok": True}, store / f"{key}.log")
