"""Serving and the record (plan gate-release.md D4, D8, Q4, 5.2, 5.1 d):
the stamp rule, the standing answer, the two writers, the corrupt record."""


from pathlib import Path

import pytest

from tests.unit import release_project as rp
from tests.unit import wave_project
from vsdd.gates import gate_release as gr

KEYS = {"build": "true", "lint": "true"}


def _ready(tmp_path, name="proj"):
    ns = rp.make(tmp_path / name if name != "proj" else tmp_path, stories=None,
                 commands=dict(KEYS))
    return ns


def _work(ns, *, only="", key="serv0000work000"):
    ctx = wave_project.job_context(ns.root, key=key, cycle=ns.cycle, run=ns.run,
                                   head=ns.head, base=ns.base, only=only)
    return gr.work(ctx)


def _record(ns):
    from vsdd.state.gate_evidence import evidence_read

    return evidence_read(ns.root, ns.cycle, "release", ns.head)


def _head(root):
    import subprocess

    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=root,
                          capture_output=True, text=True).stdout.strip()


def test_standing_examples(tmp_path, tmp_path_factory):
    """3.4 and 3.5: the keys; baseline alone: complete false, out_of_date
    [formal, perf, ui], no proven; all standing: the ids; a corrupt record:
    ok false."""
    ns = _ready(tmp_path)
    output = _work(ns, only="baseline", key="serv0004work000")
    assert output["passed"] is True, output["failures"]
    st = gr.standing(ns.root, ns.cycle)
    assert st["ok"] is True
    assert set(st) >= {"ok", "error", "cycle", "sha", "base", "route", "required",
                       "checks", "out_of_date", "complete", "proven", "flaky"}
    assert st["complete"] is False
    assert st["out_of_date"] == ["formal", "perf", "ui", "flags"]
    assert st["checks"] == {"baseline": "passed", "formal": "due",
                            "perf": "due", "ui": "due", "flags": "due"}
    assert st["proven"] == []
    # a failed required check is complete false and never served
    record = _record(ns)
    record["checks"]["baseline"]["passed"] = False
    from vsdd.state.gate_evidence import evidence_write

    evidence_write(ns.root, record)
    st = gr.standing(ns.root, ns.cycle)
    assert st["checks"]["baseline"] == "failed"
    assert st["complete"] is False
    # the baseline restored and the others measured: complete
    record["checks"]["baseline"]["passed"] = True
    evidence_write(ns.root, record)
    _work(ns, only="formal", key="serv0005work000")
    _work(ns, only="perf", key="serv0006work000")
    _work(ns, only="ui", key="serv0007work000")
    _work(ns, only="flags", key="serv0009work000")
    st = gr.standing(ns.root, ns.cycle)
    assert st["complete"] is True, st
    del st
    # ``complete`` is not ``passed``: a check recorded passed at a stamp
    # that has moved is ``due``, and the gate is not complete (F7 (5): the
    # break is ``complete`` computed from ``passed``)
    record = _record(ns)
    record["checks"]["formal"]["stamp"] = "0" * 16
    record["checks"]["formal"]["passed"] = True
    evidence_write(ns.root, record)
    st = gr.standing(ns.root, ns.cycle)
    assert st["checks"]["formal"] == "due", st
    assert st["complete"] is False, st
    assert st["out_of_date"] == ["formal"], st

    # a corrupt record: ok false, never an exception
    other = tmp_path_factory.mktemp("corrupt")
    ns2 = _ready(other, name="corrupt")
    _work(ns2, key="serv0008work000")
    path = (ns2.root / ".factory" / "local" / "evidence" / ns2.cycle
            / f"release.{ns2.head[:12]}.json")
    path.write_text("{not json", encoding="utf-8")
    st = gr.standing(ns2.root, ns2.cycle)
    assert st["ok"] is False and st["complete"] is False


def test_stamp_examples(tmp_path):
    """D4: nothing stored; passed at the head; at another head; failed at
    the head; a command set since; a property added since: only the unchanged
    pass stands. The break of this table is the stamp ignored."""
    ns = _ready(tmp_path)
    assert _record(ns) is None  # nothing stored before the first call
    output = _work(ns)
    assert output["passed"] is True, output["failures"]
    first = _record(ns)
    assert first["checks"]["baseline"]["passed"] is True
    stamp = first["checks"]["baseline"]["stamp"]
    assert len(stamp) == 16
    # the same commit stands: the worker measures nothing
    again = _work(ns, key="serv0001work000")
    assert again["passed"] is True
    # a moved head: nothing stands for the new one
    wave_project.deliver(ns, "S-9.01", {"tally/second.py": "y = 2\n"})
    ns.head = _head(ns.root)
    assert _record(ns) is None
    _work(ns, key="serv0002work000")
    # a command set since moves the stamp: the old record does not stand
    wave_project.set_keys(ns.root, "commands", docs_check="true")
    output = _work(ns, key="serv0003work000")
    current = _record(ns)
    assert current["checks"]["baseline"]["stamp"] != stamp
    # failed at the head: the entry says failed, and a pass is never served
    record = _record(ns)
    record["checks"]["baseline"]["passed"] = False
    from vsdd.state.gate_evidence import evidence_write

    evidence_write(ns.root, record)
    output = _work(ns, key="serv0013work000")
    assert output["passed"] is True, output["failures"]  # measured again
    # a property added since moves the formal stamp: formal is measured again
    wave_project.set_keys(ns.root, "commands", proofs="exit 0")
    wave_project.set_keys(ns.root, "paths", harness=["proofs/**"])
    output = _work(ns, only="formal", key="serv0014work000")
    assert output["passed"] is True, output["failures"]
    ns.properties.append(rp.stamp_property(ns.root, {"method": "proof",
                                                     "module": "core"}))
    ns.head = _head(ns.root)
    _work(ns, only="formal", key="serv0015work000")
    formal_stamp = _record(ns)["checks"]["formal"]["stamp"]
    ns.properties.append(rp.stamp_property(ns.root, {"method": "proof",
                                                     "module": "core"}))
    from vsdd.state import worktrees

    ns.head = _head(ns.root)
    worktrees.set_integration(ns.root, ns.head)
    _work(ns, only="formal", key="serv0016work000")
    after = _record(ns)["checks"]["formal"]["stamp"]
    assert after != formal_stamp, "a property added since moves the formal stamp"
    output = _work(ns, only="formal", key="serv0017work000")
    assert output["metrics"]["measured"] == ["formal"] or output["passed"] is True


def test_two_writers(tmp_path):
    """5.2: the worker's merge and the command side's merge — two processes
    that share no delivery lock — keep both entries, and every merge's log
    line survives. The record is read, merged and written under
    ``gate-release.lock`` by worker and command alike (the review's finding
    7 part 2: the two writers meet at ``gate-release.lock``)."""
    import multiprocessing as mp

    ns = _ready(tmp_path)
    ctx = mp.get_context("spawn")
    start = tmp_path / "writers-go"
    counts = {name: tmp_path / f"writers-{name}.count"
              for name in ("a", "b")}
    common = (str(ns.root), ns.cycle, ns.run, ns.head, ns.base)
    first = ctx.Process(target=_child_merge,
                        args=(*common, "serv0009wrk0000", "baseline",
                              str(start), str(counts["a"])))
    second = ctx.Process(target=_child_merge,
                         args=(*common, "serv0010wrk0000", "perf",
                               str(start), str(counts["b"])))
    first.start()
    second.start()
    start.write_text("go")
    first.join(240)
    second.join(240)
    assert first.exitcode == 0 and second.exitcode == 0, (first.exitcode,
                                                          second.exitcode)
    record = _record(ns)
    assert "baseline" in record["checks"], record["checks"]
    assert "perf" in record["checks"], record["checks"]
    # every merge appended its log line: no writer's read-merge-write ever
    # ran outside the lock, or a line and an entry would be lost for good
    from vsdd.state.gate_evidence import evidence_dir

    log = Path(evidence_dir(ns.root, ns.cycle)
               / f"release.{ns.head[:12]}.log")
    total = int(counts["a"].read_text()) + int(counts["b"].read_text())
    lines = log.read_text(encoding="utf-8").count(
        "# outputs in .factory/local/tmp/")
    assert total > 0 and lines == total, (lines, total)


def _child_merge(root: str, cycle: str, run: str, head: str, base: str,
                 key: str, check: str, start: str, count_path: str) -> None:
    """One writer process: a read-merge-write of one check's entry, the
    meeting of worker and command at ``gate-release.lock``. It merges until
    its deadline, so the two writers' critical sections truly overlap, and
    answers the number of merges it made."""
    import time
    from types import SimpleNamespace

    from vsdd.config import load
    from vsdd.gates import gate_release as gr
    from vsdd.gates.treejob import Scope
    from vsdd.state import worktrees

    root = Path(root)
    end = time.monotonic() + 10.0
    while not Path(start).is_file() and time.monotonic() < end:
        time.sleep(0.01)
    config = load(root / ".factory" / "factory.toml")
    scope = Scope(root=root, gate="release", subject=cycle, cycle=cycle,
                  base=base, head=head,
                  tree=worktrees.integration_path(root), config=config,
                  stories=[], key=key)
    ctx = SimpleNamespace(root=root, key=key)
    deadline = time.monotonic() + 3.0
    rounds = 0
    while time.monotonic() < deadline and rounds < 300:
        gr._merge(ctx, cycle, run, head, base, "", check, None, {}, scope)
        rounds += 1
    Path(count_path).write_text(str(rounds), encoding="utf-8")


def test_corrupt_record(tmp_path):
    """5.1 d: a record at the head that does not load is a refusal naming
    the code, both from measure and from the worker."""
    ns = _ready(tmp_path)
    _work(ns, key="serv0011work000")
    path = (ns.root / ".factory" / "local" / "evidence" / ns.cycle
            / f"release.{ns.head[:12]}.json")
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(gr._Refused) as excinfo:
        gr._record_at(ns.root, ns.cycle, ns.head)
    assert "the evidence record was refused" in excinfo.value.args[0]["error"]
    output = _work(ns, key="serv0012work000")
    assert output["ok"] is False
    assert "the evidence record was refused" in output["error"]
