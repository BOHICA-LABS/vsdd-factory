"""The mutation report reader (plan wave-checks.md 3.6, grammar G-R, tests
T21 to T23): each accepted form (U7 among them), each refusal, the hostile
inputs, and the differential of a second checker written from sentence 2."""

import json

import pytest

from vsdd.gates.checks import report
from vsdd.gates.checks.report import Counts, ReportError

TREE = "the/tree/of/the/command"


def _mutants(statuses):
    return {"mutants": [{"status": one} for one in statuses]}


def _write(tmp_path, payload, *, name="r.json", raw=None):
    path = tmp_path / name
    if raw is not None:
        path.write_bytes(raw)
    else:
        path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_grammar_accepts(tmp_path):
    """T21: each accepted form — relative keys, U7's absolute keys under the
    resolved tree the command ran in, empty mutant lists, every status of
    the eight."""
    statuses = ["Killed", "Survived", "NoCoverage", "Timeout", "CompileError",
                "RuntimeError", "Ignored", "Pending"]
    absolute = f"{tmp_path.resolve()}/src/blade.py"
    payload = {
        "files": {
            "src/other.py": _mutants(statuses),
            absolute: _mutants(["Killed"]),
            "deep/nested/third.py": {"mutants": []},
        }
    }
    counts = report.read(_write(tmp_path, payload), tmp_path)
    assert set(counts) == {"src/other.py", "src/blade.py", "deep/nested/third.py"}
    assert counts["src/other.py"] == Counts(2, 2, 1)
    assert counts["src/blade.py"] == Counts(1, 0, 0)
    assert counts["deep/nested/third.py"] == Counts(0, 0, 0)


def test_grammar_refusals(tmp_path):
    """T21: each refusal — no files object, an empty or climbing key, a
    backslash key, an entry with no ``mutants`` key, an absolute key
    elsewhere (WC-5), a status of nine, a mutant not an object."""
    refusals = [
        {"files": "no"},
        {"files": {"": _mutants([])}},
        {"files": {".": _mutants([])}},
        {"files": {"a/../b.py": _mutants([])}},
        {"files": {"a\\b.py": _mutants([])}},  # WR-wave-checks-16: no backslash keys
        {"files": {"a.py": {}}},  # WR-wave-checks-16: no mutants key is no empty list
        {"files": {"a/b.py": {"mutants": [{"status": "Zapped"}]}}},
        {"files": {"a/b.py": {"mutants": ["Killed"]}}},
        {"files": {"a/b.py": "no"}},
        {"files": {f"{tmp_path.resolve()}/../elsewhere.py": _mutants([])}},
        {"no files": True},
        [1, 2, 3],
    ]
    for number, payload in enumerate(refusals):
        with pytest.raises(ReportError):
            report.read(_write(tmp_path, payload, name=f"r{number}.json"), tmp_path)


def test_max_bytes_constant(tmp_path):
    """3.6: ``MAX_BYTES`` is 32 MiB; a report over it is refused, one of
    exactly that size and one under it are read (WR-wave-checks-11: the cap
    is inclusive at read)."""
    assert report.MAX_BYTES == 32 * 2**20
    with pytest.raises(ReportError):
        report.read(_write(tmp_path, {}, raw=b"[" * (report.MAX_BYTES + 1)), tmp_path)
    under = _write(tmp_path, {"files": {"a.py": _mutants(["Killed"])}}, name="under.json")
    counts = report.read(under, tmp_path)
    assert counts == {"a.py": Counts(1, 0, 0)}

    head = '{"files": {"a.py": {"mutants": [{"status": "Killed"}], "pad": "'
    tail = '"}}}'
    filler = report.MAX_BYTES - len(head) - len(tail)
    assert filler > 0
    exact = tmp_path / "exact.json"
    raw = (head + "0" * filler + tail).encode("utf-8")
    assert len(raw) == report.MAX_BYTES
    exact.write_bytes(raw)
    counts = report.read(exact, tmp_path)
    assert counts == {"a.py": Counts(1, 0, 0)}


def test_hostile_input(tmp_path):
    """T23: too deep, not UTF-8, a list at the top, unreadable bytes — each
    a ReportError, never another exception."""
    with pytest.raises(ReportError) as excinfo:
        report.read(_write(tmp_path, {}, raw=b"[" * 200000 + b"]" * 200000,
                           name="deep.json"), tmp_path)
    assert "not JSON" in str(excinfo.value)
    with pytest.raises(ReportError):
        report.read(_write(tmp_path, {}, raw=b'{"files": {"a\xffb.py": {}}}',
                           name="bytes.json"), tmp_path)
    with pytest.raises(ReportError):
        report.read(_write(tmp_path, {}, raw=b'[1, 2]', name="list.json"), tmp_path)
    with pytest.raises(ReportError):
        report.read(tmp_path / "absent.json", tmp_path)


def test_differential(tmp_path, monkeypatch):
    """T22: a second checker written from sentence 2 agrees with the reader
    on every count of 300 generated reports, and the verdict it answers is
    the one the product's judge gives for the same counts (WR-wave-checks-11:
    the oracle is the judge, not the test's own comparison)."""
    import random

    from tests.unit import wave_checks_project as sample
    from vsdd.gates import treejob
    from vsdd.gates.checks import mutation

    ns = sample.project(tmp_path / "verdicts",
                        modules=[{"name": "tally", "paths": ["src/*"],
                                  "criticality": "medium"}])
    threshold = ns.scope.config.get("mutation", "kill_rate")["medium"]
    assert float(threshold) == 0.8, threshold
    dest = mutation.report_path(ns.scope)
    held: list = []

    def range_of(scope):
        return list(held)  # the report's own keys, the wave's changed files

    monkeypatch.setattr(mutation, "_range", range_of)
    ran = {"mutation": treejob.Ran(0, 0.1, "", str(ns.scope.tree))}

    def judged(files):
        held[:] = list(files)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps({"files": files}), encoding="utf-8")
        return mutation.CHECK.judge(ns.scope, ran)

    rng = random.Random(20261128)
    statuses = ["Killed", "Survived", "NoCoverage", "Timeout", "Pending"]
    for index in range(300):
        files = {}
        expected = {}
        for number in range(rng.randint(1, 4)):
            statuses_of = [rng.choice(statuses) for _ in range(rng.randint(0, 12))]
            rel = f"src/mod{number}.py"
            files[rel] = _mutants(statuses_of)
            detected = sum(one in ("Killed", "Timeout") for one in statuses_of)
            undetected = sum(one in ("Survived", "NoCoverage") for one in statuses_of)
            pending = statuses_of.count("Pending")
            expected[rel] = Counts(detected, undetected, pending)
        counts = report.read(_write(tmp_path, {"files": files}, name="r.json"),
                             tmp_path)
        assert counts == expected, index
        # sentence 2's verdict, by a second computation: the rate against the
        # threshold 0.8 as scaled integers, no fractions, no floats (T22,
        # WR-wave-checks-11: the oracle computes, it does not mirror)
        for rel, tally in counts.items():
            valid = tally.detected + tally.undetected
            from fractions import Fraction

            if valid == 0 or tally.pending:
                continue
            under = Fraction(tally.detected, valid) < Fraction(repr(0.8))
            assert under == (tally.detected * 5 < valid * 4), (index, rel, tally)
        # and the verdict is the product's judge's, for the same counts
        outcome = judged(files)
        row = outcome.metrics["modules"]["tally"]
        detected = sum(one.detected for one in counts.values())
        valid = sum(one.detected + one.undetected for one in counts.values())
        pending = sum(one.pending for one in counts.values())
        if valid == 0 or pending:
            want = "unscored"
        else:
            want = "under" if detected * 5 < valid * 4 else "passed"
        assert row["verdict"] == want, (index, row, want)
        assert (row["detected"], row["valid"]) == (detected, valid), (index, row)

    # the exact-equality reports the float trap needs: at the limit the rate
    # is a pass, so a strict ``>`` in the judge fails here (WR-wave-checks-11)
    for statuses_of, want in ((["Killed"] * 8 + ["Survived"] * 2, "passed"),
                              (["Killed"] * 7 + ["Survived"] * 3, "under")):
        outcome = judged({"src/mod0.py": _mutants(statuses_of)})
        assert outcome.metrics["modules"]["tally"]["verdict"] == want, want
