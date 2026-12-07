"""The cross test with the driver (wave-7/ORDER.md 6.4, row proof-drivers;
plan proof-brown.md 4.2): for each name of ``BC.RUNS`` the real ``run.py``
plays the shipped script behind the stand-in world ``W``, and ``BC.judge``
returns 3.1's keys with the check ``record`` ok and ``run`` its number.

The driver's exit is never asserted (ORDER.md 10.7: a ``--until`` stop
before any workflow was launched exits 1 with ``origin``
``not_applicable``): what the consumer owes is that the record the driver
leaves is a brownfield record the checks can read. The world holds no
entries, so every scripted session answers ``error_no_world`` and the
driver stops soon after the build -- loudly, with a record.

Skips, naming ``proof-drivers``, only while ``EP/record.py`` is no file;
once it is, a record that lacks ``commit`` (N3), ``turns`` (N4) or
``checks`` (N2) fails, naming the row.

The digests: the judge's ``record`` check holds the script the record names
against ``BC.SCRIPT_DIGESTS``, the table the sealed unit
``fix-proof-request-effects`` was read from (ORCH-751, rulings (J2) and
(J3)). ``t::the_scripts_are_the_ones_the_table_seals`` is the tie: real
where the tree's scripts are that unit's, shape-alone where they are not,
never skipped -- and where they are, (J7.7)'s join branch holds besides:
every row of (J7.1) names an effect of a form the judge knows.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from tests.e2e.proofs import brown_checks as BC

CMD = ["uv", "run", "--no-sync", "python", "-B", "tests/e2e/proofs/run.py"]

pytest.importorskip("tests.e2e.proofs.record",
                    reason="proof-drivers: tests/e2e/proofs/record.py is not built")


def _run(next_dir: Path, argv: list[str], env: dict) -> subprocess.CompletedProcess:
    environment = dict(os.environ)
    environment.update(env)
    environment.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    return subprocess.run(CMD + argv, cwd=next_dir, capture_output=True, text=True,
                          env=environment, timeout=600)


def _scripts_match_the_table() -> tuple[bool, dict[str, tuple[str, str]]]:
    """Whether every script file of the tree's ``tests/e2e/proofs/scripts``
    hashes to its table entry; when one does not, the proof's names with the
    digest read and the digest the table seals."""
    import hashlib

    troubles: dict[str, tuple[str, str]] = {}
    for proof in sorted(BC.RUNS):
        path = (Path(BC.NEXT) / "tests" / "e2e" / "proofs" / "scripts"
                / f"{proof}.toml")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != BC.SCRIPT_DIGESTS[proof]:
            troubles[proof] = (digest, BC.SCRIPT_DIGESTS[proof])
    return not troubles, troubles


def _every_row_names_a_known_form() -> None:
    """(J7.7)'s join branch of the (J3) seam case: where the tree's scripts
    name effects -- the scripts the table was read from -- every row of
    (J7.1) names an effect of a form the judge's ``_known_form`` accepts."""
    import tomllib

    for proof in sorted(BC.RUNS):
        data = tomllib.loads((Path(BC.NEXT) / "tests" / "e2e" / "proofs" / "scripts"
                              / f"{proof}.toml").read_text(encoding="utf-8"))
        for phase in data.get("phase") or []:
            for row in phase.get("open") or []:
                if not isinstance(row, dict) or not (
                        BC._typed_request(row) or BC._import_row(row)):
                    continue
                effect = row.get("effect")
                assert isinstance(effect, dict) and BC._known_form(effect), \
                    (proof, row.get("id"), effect)


def test_the_scripts_are_the_ones_the_table_seals():
    """The tie of ruling (J3). Where the tree's brown-bare.toml holds
    ORCH-745's second request (the text ``label(0`` -- the tree holds the
    script side's unit, whose scripts the table was read from), the sha256
    of every script file of the tree's tests/e2e/proofs/scripts equals the
    table's entry, each named in the failure. Where it does not -- this
    tree, an early cut holding the scripts as proof-drivers' first build
    left them -- the table's shape alone is asserted. Never a skip: a skip
    would hide the tie at the join; a script that changes after this round
    turns the join branch red, and the round that changes a script moves
    the table."""
    hold, troubles = _scripts_match_the_table()
    assert set(BC.SCRIPT_DIGESTS) == set(BC.RUNS)
    for proof, digest in BC.SCRIPT_DIGESTS.items():
        assert len(digest) == 64, (proof, digest)
        assert all(letter in "0123456789abcdef" for letter in digest), (proof, digest)
    if hold:
        assert troubles == {}, troubles
        _every_row_names_a_known_form()
        return
    bare = (Path(BC.NEXT) / "tests" / "e2e" / "proofs" / "scripts"
            / "brown-bare.toml").read_text(encoding="utf-8")
    # the early-cut branch is taken only where the tree holds no ORCH-745
    # second request; at the join the branch above holds instead
    assert "label(0" not in bare, troubles


@pytest.mark.parametrize("proof", sorted(BC.RUNS))
def test_the_driver_leaves_a_record_the_checks_read(tmp_path, proof):
    """``DRV <proof> --dir D --claude W`` leaves a record; ``BC.judge``
    returns the eight keys (`not_shown` among them, ORCH-457), ``record``
    ok and ``run`` the proof's number."""
    from tests.unit.proof_drivers_world import write_wrapper

    next_dir = Path(BC.NEXT)
    home = tmp_path / "home"
    home.mkdir()
    world = tmp_path / "world.json"
    world.write_text('{"entries": [], "taken": []}', encoding="utf-8")
    wrapper = write_wrapper(tmp_path)
    run_dir = tmp_path / "run"
    env = {"PROOF_WORLD": str(world), "CLAUDE_CONFIG_DIR": str(home)}
    done = _run(next_dir, [proof, "--dir", str(run_dir), "--until", "condition=ready",
                           "--claude", str(wrapper), "--claude-home", str(home)], env)
    assert "Traceback" not in done.stderr, done.stderr[-800:]
    report = BC.judge(run_dir)
    assert set(report) == {"proof", "run", "commit", "tier", "ok", "failed",
                           "checks", "not_shown"}
    assert report["not_shown"], "the run's report names what it does not show"
    assert report["proof"] == proof
    assert report["run"] == BC.RUNS[proof]
    record = _record_ok(report)
    assert record["counted"] is True
    assert record["group"] == "brown"
    # N3 holds through the real builder: the commit is the 40 hex it signed
    assert len(report["commit"]) == 40


def _record_ok(report: dict) -> dict:
    """The record check, read against the tie of (J3): ok where the tree's
    scripts are the ones the table was read from -- the join's case. On an
    early cut, whose scripts moved since the table was sealed, the driver's
    record names its own script and the check fails naming both digests --
    the judge is stricter, never looser."""
    found = [one for one in report["checks"] if one["name"] == "record"]
    assert found, [one["name"] for one in report["checks"]]
    hold, troubles = _scripts_match_the_table()
    if hold:
        assert found[0]["ok"] is True, found[0]["text"]
    else:
        assert found[0]["ok"] is False, found[0]["text"]
        assert "not the tree's own script" in found[0]["text"], found[0]["text"]
        actual, expected = troubles[report["proof"]]
        assert actual in found[0]["text"], (actual, found[0]["text"])
        assert expected in found[0]["text"], (expected, found[0]["text"])
    return found[0]


def test_the_record_rows_fail_by_name(tmp_path):
    """Once record.py stands, a record lacking N3's commit, N4's turns or
    N2's checks fails naming the row (the cross test's loud half)."""
    from tests.e2e.proofs import record as RC

    ns = tmp_path / "rows"
    ns.mkdir()
    kwargs = dict(
        proof="brown-ingest", recipe="brownfield",
        script={"path": "s", "sha256": "x" * 64},
        project={"recipe": "brownfield", "directory": str(ns), "members": []},
        tier="cheap", claude_version="2.1.334", total_usd=1.0,
        state="done", stop={"reason": ""}, phase="feature", turns=[], snapshots=0,
        origin={"state": "passed", "reason": ""},
        checks=[{"name": "fix_red_reads_junit", "group": "brown", "ok": True,
                 "text": "read", "counted": True}],
        totals={}, kept=0, watch_faults=[], commit="0" * 40, dirty=False,
    )

    def commit(turns=None, checks=None, **override):
        record = RC.build(**{**kwargs, "turns": list(turns or []), "checks": list(checks or []),
                             **override})
        RC.write_atomically(ns, record)
        (ns / "run.json").write_text('{"attempts": []}', encoding="utf-8")
        return record

    # N3: a commit that is not 40 hex fails the record check by name
    commit(**{"commit": "not-hex"})
    record_check = [one for one in BC.judge(ns)["checks"] if one["name"] == "record"][0]
    assert record_check["ok"] is False and "commit" in record_check["text"]

    # N4: no turns of act commit -- the mark's reader says so by name
    commit()
    said = BC.judge(ns)
    mark_check = [one for one in said["checks"] if one["name"] == "new_lint_fails"][0]
    assert mark_check["text"].startswith("not measurable:")
    assert "act commit" in mark_check["text"]

    # N2: the record's checks row gone -- driver_ok cannot measure
    commit(turns=[{"n": 1, "act": "commit", "snapshot": 1, "attempt": None}])
    stripped = RC.read(ns)
    stripped.pop("checks")
    RC.write_atomically(ns, stripped)
    said = BC.judge(ns)
    verdict = [one for one in said["checks"] if one["name"] == "driver_ok"][0]
    assert verdict["text"].startswith("not measurable:")


def test_the_join_branch_of_record_ok(tmp_path, monkeypatch):
    """Where the scripts match the table -- stood in for on an early cut,
    real at the join -- a record naming the tree's own script with the
    table's digest reads `record` ok: the join's branch of ``_record_ok``
    is taken and the driver's record passes as it did before the table."""
    from tests.e2e.proofs import record as RC

    monkeypatch.setitem(globals(), "_scripts_match_the_table", lambda: (True, {}))
    proof = "brown-ingest"
    ns = tmp_path / "join"
    ns.mkdir()
    script = {"path": str(Path(BC.NEXT) / "tests" / "e2e" / "proofs" / "scripts"
                          / f"{proof}.toml"), "sha256": BC.SCRIPT_DIGESTS[proof]}
    RC.write_atomically(ns, RC.build(
        proof=proof, recipe="brownfield", script=script,
        project={"recipe": "brownfield", "directory": str(ns), "members": []},
        tier="cheap", claude_version="2.1.334", total_usd=1.0, state="done",
        stop={"reason": ""}, phase="feature", turns=[], snapshots=0,
        origin={"state": "passed", "reason": ""}, checks=[], totals={}, kept=0,
        watch_faults=[], commit="0" * 40, dirty=False))
    (ns / "run.json").write_text("{}", encoding="utf-8")
    _record_ok(BC.judge(ns))
