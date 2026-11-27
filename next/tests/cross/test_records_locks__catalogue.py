"""The catalogue unit against the real records-locks functions (promise P2,
wave-1/ORDER.md; RESOLUTIONS-state.md section 3).

First runs on a stack that holds seam 1, ``records-locks`` and
``catalogue``: the promise's functions exist there and the real stores write
the records. A story with a delivery closure lists ``done`` also when its
frontmatter names another cycle; an ADR in the ``accepted`` of an approved
``spec`` decision lists ``accepted``; ``vsdd new contract`` refuses while the
specification is locked and stamps inside a live amendment run.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from ..unit._repo import make_project
from ..unit.test_catalogue_validate import SAMPLES

PY_DIR = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py"


def run(root: Path, *args: str):
    env = dict(os.environ, PYTHONPATH=str(PY_DIR) + os.pathsep + os.environ.get("PYTHONPATH", ""))
    proc = subprocess.run(
        [sys.executable, "-B", "-c",
         "from vsdd.cli.dispatch import main; import sys; sys.exit(main(sys.argv[1:]))",
         "-C", str(root), *args],
        capture_output=True,
        text=True,
        env=env,
    )
    return proc.returncode, proc.stdout, proc.stderr


def plant(root: Path, rel: str, text) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def open_cycle(root: Path, name: str) -> None:
    """Register the cycle the records of this test run in: the store's
    readers (`decisions_list`, `story_done`) enumerate registered cycles, so
    a record written into a bare cycle directory is invisible to them. The
    promise's "in any cycle" holds over the cycles that exist."""
    from vsdd.state.cycles import cycle_write
    from vsdd.state.store import now

    cycle_write(
        root,
        {
            "id": name,
            "kind": "product",
            "title": "Cross cycle",
            "route": "standard",
            "opened": now(),
            "baseline": "",
            "request": "brief",
        },
    )


def test_a_delivery_closure_says_done(tmp_path):
    root = make_project(tmp_path)
    plant(root, *SAMPLES["contract"])
    plant(root, *SAMPLES["story"])
    from vsdd.state.cycles import closure_update

    def deliver(record: dict) -> None:
        record["state"] = "done"
        record["delivery"] = {"merged_sha": "abc1234567890"}

    # the closure lives in cycle c-other; the story's frontmatter names c1:
    # the read is over every cycle, never the story's own cycle only
    open_cycle(root, "c-other")
    closure_update(root, "c-other", "story", "S-7.01", deliver)
    code, out, err = run(root, "list", "story", "--json")
    assert code == 0, err
    payload = json.loads(out)
    assert payload["rows"][0]["status"] == "done", payload


def test_an_accepted_adr_lists_accepted(tmp_path):
    root = make_project(tmp_path)
    plant(root, *SAMPLES["adr"])
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.digests import spec_digest

    digest, _files = spec_digest(root)
    open_cycle(root, "c1")
    decision_open(
        root, cycle="c1", kind="spec", packet="# Approval", accepted=["ADR-001"], digest=digest
    )
    settle_decision(root, "spec@c1", "approve", [], "", "sess")
    code, out, err = run(root, "list", "adr", "--json")
    assert code == 0, err
    payload = json.loads(out)
    assert payload["rows"][0]["status"] == "accepted", payload


def test_new_contract_refuses_while_locked(tmp_path):
    root = make_project(tmp_path)
    plant(root, *SAMPLES["subsystem"])
    plant(root, *SAMPLES["domain-spec"])
    from vsdd.state import decisions

    locked = getattr(decisions, "spec_locked", None)
    assert locked is not None, "records-locks must provide decisions.spec_locked"
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.digests import spec_digest

    open_cycle(root, "c1")
    decision_open(root, cycle="c1", kind="spec", packet="# Approval", digest=spec_digest(root)[0])
    settle_decision(root, "spec@c1", "approve", [], "", "sess")
    # the latest spec decision is approved and no amendment run is live
    # (promise P2): a contract under .factory/specs/ is refused with the
    # lock refusal, and the brief is not
    code, out, err = run(root, "new", "contract", "2.03", "title=Locked", "subsystem=SS-01",
                         "capability=CAP-001", "origin=new")
    assert code == 2, (out, err)
    assert "locked" in err and "amendment" in err, err
    code, out, err = run(root, "new", "brief", "title=The brief")
    assert code == 0, err  # the brief apart
    # a live amendment run unlocks the specification set: the contract stamps.
    # The run opens through the survey's one call (locks.run_begin), which
    # joins the run record with a lock entry — D8's amendment_live needs a
    # lock entry that is not stale, and a bare run record (runs.run_open)
    # writes none (a widening finding: the contract stayed refused).
    from vsdd.state import locks

    opened = locks.run_begin(
        root,
        scope=locks.lock_scope(root),
        workflow="amend",
        subject="",
        session="sess-amend",
        cycle="c1",
        amendment=True,
    )
    assert opened["ok"] is True, opened
    code, out, err = run(root, "new", "contract", "2.03", "title=Amending", "subsystem=SS-01",
                         "capability=CAP-001", "origin=new")
    assert code == 0, err
    # and a path outside .factory/specs/ never meets the lock
    code, out, err = run(root, "new", "analysis", "codebase/auth", "title=Auth")
    assert code == 0, err
