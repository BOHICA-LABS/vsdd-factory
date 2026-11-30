"""The generated differential of WR-prelude-C2-2 (change of approach): composed
loops with walled findings run through the prelude's ``converge()`` — by the
conformance runner's own driver, in batch mode — and through
:data:`convergence.replay`, compared verdict for verdict and trace for trace.

The grid composes 96 loops: the walled finding's position among the review's
findings (none, first, last, only), the cap (1, the loop born at the cap, and
2, one pass below it), a fixer that disputes every key or none, the arbiter's
rulings (none, ``not_defect`` on every key, ``defect`` on every key) and the
next review's outcome (ok and clean, or failed). One Node batch run for all of
them; a wall of the batch run is well under a minute.
"""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import time

from vsdd.state import convergence

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.resolve().parent.parent


def _finding(key: str, category: str, path: str) -> dict:
    return {
        "key": key,
        "title": "t",
        "severity": "high",
        "category": category,
        "scope": "unit",
        "owner": "product-owner" if category == "holdout" else "implementer",
        "location": {"path": path},
        "spec_ref": "BC-1",
        "repro": "",
        "observed": "o",
        "expected": "e",
    }


_WALLED = _finding("holdout:w", "holdout", ".factory/holdout/S-9.01/x.md")
_PLAIN = _finding("code:a", "code", "x.py")

#: The walled finding's position among the review's findings.
_POSITIONS = {
    "none": [_PLAIN],
    "first": [_WALLED, _PLAIN],
    "last": [_PLAIN, _WALLED],
    "only": [_WALLED],
}


def _composed_cases() -> list[dict]:
    import itertools

    cases = []
    index = 0
    for position, cap, disputed, ruling, nxt in itertools.product(
        ("none", "first", "last", "only"),
        (1, 2),
        (False, True),
        ("none", "not_defect", "defect"),
        ("ok", "failed"),
    ):
        findings = [json.loads(json.dumps(f)) for f in _POSITIONS[position]]
        keys = [f["key"] for f in findings]
        resolutions = [
            {"key": key, "resolution": "disputed", "commit": "", "note": "n"} for key in keys
        ]
        rulings = [{"key": key, "ruling": ruling, "reason": "r"} for key in keys]
        clean = {
            "ok": True,
            "head": "h1",
            "findings": [],
            # Resolve every claim either pass may carry: a superset is harmless.
            "claim_checks": [{"key": key, "outcome": "resolved"} for key in keys],
            "coverage_missing": [],
        }
        review = {
            "ok": True,
            "head": "h1",
            "findings": [json.loads(json.dumps(f)) for f in findings],
            "claim_checks": [],
            "coverage_missing": [],
        }
        passes = [
            {
                "review": review,
                "fix": {
                    "ok": True,
                    "resolutions": resolutions if disputed else [],
                },
            },
            {
                "review": json.loads(json.dumps(review)),
                "fix": {"ok": True, "resolutions": []},
            },
            {"review": clean if nxt == "ok" else {"ok": False}},
        ]
        # The script runs the next review only while its while-condition holds:
        # a loop born at the cap (cap 1) ends after the second pass — its one
        # arbitration speaks before any fixer disputed anything, so nothing is
        # dismissed there. At cap 2 the arbitration can empty the open list:
        # where the one plain finding was disputed and is ruled not_defect, the
        # script returns converged at pass 2, and the records end there too.
        early_return = position == "none" and disputed and ruling == "not_defect"
        limit = 2 if (cap == 1 or early_return) else 3
        passes = passes[:limit]
        cases.append(
            {
                "name": f"w-{index:03d}-{position}-cap{cap}-"
                + ("disp" if disputed else "plain")
                + f"-{ruling}-{nxt}",
                "kind": "loop",
                "input": {
                    "perimeter": "story",
                    "subject": "S-9.01",
                    "cap": cap,
                    "used": 0,
                    "waived": [],
                    "arbiter": True,
                    "arbitration": {"rulings": rulings},
                    "passes": passes,
                },
                "expect": {"trace": []},
            }
        )
        index += 1
    return cases


def test_walled_replay_differential():
    """Every composed loop agrees, verdict and trace, between the prelude's
    ``converge()`` and the tool's ``replay``."""
    cases = _composed_cases()
    started = time.monotonic()
    directory = pathlib.Path(tempfile.mkdtemp(prefix="walled-differential-"))
    cases_path = directory / "cases.json"
    out_path = directory / "out.json"
    try:
        cases_path.write_text(json.dumps(cases), encoding="utf-8")
        environment = dict(
            os.environ, CONFORMANCE_CASES=str(cases_path), CONFORMANCE_OUT=str(out_path)
        )
        proc = subprocess.run(
            ["node", "--test", str(HERE / "conformance.test.mjs")],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=60,
            env=environment,
        )
        assert proc.returncode == 0, f"the Node batch failed:\n{proc.stdout}\n{proc.stderr}"
        theirs = json.loads(out_path.read_text(encoding="utf-8"))
    finally:
        shutil.rmtree(directory, ignore_errors=True)
    elapsed = time.monotonic() - started
    assert len(theirs) == len(cases)
    for case in cases:
        trace: list = []
        verdict = convergence.replay(case["input"], trace)
        got = theirs[case["name"]]
        assert got["verdict"] == verdict, case["name"]
        assert got["trace"] == trace, case["name"]
    print(f"\n{len(cases)} composed loops in {elapsed:.1f}s")
    assert elapsed < 60, "the differential must stay under a minute"
