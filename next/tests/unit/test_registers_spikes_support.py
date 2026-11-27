"""The builders of the registers-spikes tests (plan section 2, ``sup``).

Everything stands the real machinery up: ``U/_repo.make_project`` (the real
``init``), the real run and step stores, real caller markers checked against
the shipped ``caller-marker`` schema, and — for every test but the cross
test — the registry row that ``catalogue`` promises (P4), stood in by
:func:`promised_registry` against the compiled row. The stand-in ends with
its test (``sup::registry_restored``). No file fixtures.
"""

from __future__ import annotations

import json
import re
import uuid
from pathlib import Path

import pytest

from tests.hooks.runner_helpers import PLUGIN
from vsdd.cli import dispatch
from vsdd.schema import load_registry, validate

REGISTRY = load_registry(PLUGIN / "schemas")

#: The base compiled row: ``verdict`` is required — its cell holds the five
#: values and no empty one. The promise P4 adds ``""``, which makes it optional.
BASE_VERDICT = ["confirmed", "refuted", "answered", "inconclusive", "refused"]

_PROMISED_VERDICT = [*BASE_VERDICT, ""]


@pytest.fixture
def promised_registry():
    """The compiled ``[spike-ledger-entry]`` row with the promise P4 stood in:
    ``verdict`` gains a last value ``""`` — which makes the key optional — and
    the row's ``id`` cell is ``^SP-(\\d{3,})$``. Identity then derives from
    the cell and the kind's own glob, which the base's ``expected_rel`` cannot
    yet do for a glob whose wildcard sits in the file segment — the row's
    mechanics are ``catalogue``'s to land. Restored after the test."""
    from vsdd.state import artifacts

    registry_obj = artifacts.registry()
    kind = registry_obj.kinds["spike-ledger-entry"]
    saved = (dict(kind.fm_spec), kind.id_re, kind.dir_cell)
    kind.fm_spec = {**kind.fm_spec, "verdict": _PROMISED_VERDICT}
    kind.id_re = re.compile(r"^SP-(\d{3,})$")
    original_required = artifacts._required_key_missing
    original_identity = artifacts._check_identity

    def optional_when_empty_cell(kind_, key: str) -> bool:
        cell = (kind_.fm_spec or {}).get(key)
        if isinstance(cell, list):
            return "" not in cell
        return original_required(kind_, key)

    def identity_from_cell_and_glob(kind_, rel, frontmatter):
        if kind_.name != "spike-ledger-entry":
            return original_identity(kind_, rel, frontmatter)
        ident = frontmatter.get("id")
        if ident is None:
            return []
        if kind_.id_re is None or kind_.id_re.fullmatch(str(ident)):
            return []
        return [
            artifacts.Problem(
                rel,
                "id_mismatch",
                f"{ident!r} does not match the {kind_.name} identifier pattern "
                f"{kind_.id_re.pattern!r}",
                "error",
            )
        ]

    artifacts._required_key_missing = optional_when_empty_cell
    artifacts._check_identity = identity_from_cell_and_glob
    yield registry_obj
    kind.fm_spec, kind.id_re, kind.dir_cell = saved
    artifacts._required_key_missing = original_required
    artifacts._check_identity = original_identity


def test_marker_schema(tmp_path):
    """Markers written by ``sup.marker`` have the shipped shape (HD13)."""
    from tests.unit._repo import make_project

    root = make_project(tmp_path)
    key = marker(root, agent_id="a-support", agent_type="vsdd-factory:spike-runner")
    path = root / ".factory" / "local" / "hooks" / "calls" / f"{key}.json"
    errors = validate(
        json.loads(path.read_text()), REGISTRY["caller-marker.schema.json"], REGISTRY
    )
    assert not errors, errors


def test_registry_restored(promised_registry):
    """During the test the compiled row carries the promise (the empty
    verdict), against the base row captured at import."""
    kind = promised_registry.kinds["spike-ledger-entry"]
    assert kind.fm_spec["verdict"] == _PROMISED_VERDICT
    assert BASE_VERDICT[-1] != ""
    assert kind.id_re.fullmatch("SP-1000")


def marker(root, *, agent_id, agent_type="vsdd-factory:spike-runner", cwd=None,
           session_id="sess-support") -> str:
    """One caller marker, written where the hook runner writes them."""
    key = uuid.uuid4().hex  # 32 hex characters, the schema's minimum length
    value = {
        "v": 1,
        "key": key,
        "session_id": session_id,
        "agent_id": agent_id,
        "agent_type": agent_type,
        "cwd": str(cwd) if cwd else str(root),
        "ts": "2026-11-26T00:00:00.000Z",
    }
    path = root / ".factory" / "local" / "hooks" / "calls" / f"{key}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")
    return key


def spike_request(question: str, **extra) -> dict:
    """A ``spike-request`` object (decision D10)."""
    value = {"question": question, "why_blocking": "the step cannot go on", "kind": "experiment"}
    value.update(extra)
    return value


def finding(question: str, verdict: str = "confirmed", answer: str = "it holds", **extra) -> dict:
    """A complete ``spike-finding``."""
    value = {
        "ledger_id": extra.pop("ledger_id", ""),
        "question": question,
        "verdict": verdict,
        "answer": answer,
        "method": "read the source",
        "evidence": ["one line of evidence"],
        "confidence": 0.9,
        "cached": False,
    }
    value.update(extra)
    return value


def needs_spike_step(root, run_id: str, key: str, question: str,
                     agent_type: str = "vsdd-factory:implementer", agent_id: str = "") -> dict:
    """The hook-written ``needs_spike`` record of the asking step, through the
    real step store."""
    from vsdd.state import steps

    workflow, subject, rest = key.split("/", 2)
    name, _, attempt = rest.rpartition(".")
    result = {
        "step": {
            "run": run_id,
            "workflow": workflow,
            "subject": subject,
            "name": name,
            "attempt": int(attempt),
            "method": "implement",
        },
        "status": "needs_spike",
        "summary": "needs an experiment",
        "head": "",
        "data": {},
        "spike_request": spike_request(question),
    }
    return steps.store_step(root, result, agent_type, "", agent_id=agent_id)


def open_run(root, *, workflow: str = "spike", request: str = "", parent: str = "") -> dict:
    """A live run record, through the real run store."""
    from vsdd.state import runs

    return runs.run_open(
        root, workflow=workflow, cycle="", session="sess-support", request=request, parent=parent
    )


def spike(root, *argv: str, environ: dict | None = None):
    """One ``vsdd spike`` call through the dispatcher; returns (code, object).

    ``HOME`` stays above the project root: the root walk stops at ``$HOME``
    without testing it, so ``HOME`` at the root would find no project."""
    import io

    home = Path(root).parent
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), *argv],
        stdout=out,
        stderr=err,
        stdin_tty=True,
        environ={"HOME": str(home), **(environ or {})},
    )
    printed = out.getvalue()
    value = json.loads(printed) if printed.strip() else {}
    return code, value


def marker_for(root, agent_id: str = "a-runner", cwd=None, agent_type="vsdd-factory:spike-runner"):
    """Write a marker and return the ``VSDD_CALLER`` environment."""
    key = marker(root, agent_id=agent_id, agent_type=agent_type, cwd=cwd)
    return {"VSDD_CALLER": key}


def prepare(root, question: str = "Does the fold hold?", *, key: str = "story/S-9.01/implement.1",
            agent_type: str = "vsdd-factory:implementer", parent: str = ""):
    """A run and its ``needs_spike`` step record: the step-asked opening."""
    run = open_run(root, parent=parent)
    needs_spike_step(root, run["id"], key, question, agent_type=agent_type)
    return run["id"], key


def open_step(root, question: str = "Does the fold hold?", *, agent_id: str = "a-runner",
              key: str = "story/S-9.01/implement.1",
              agent_type: str = "vsdd-factory:implementer", parent: str = "", extra_env=None):
    """The ordinary use O1: a runner opens a step-asked spike."""
    run_id, _ = prepare(root, question, key=key, agent_type=agent_type, parent=parent)
    env = marker_for(root, agent_id=agent_id, cwd=root)
    code, reply = spike(
        root, "spike", "open", "--run", run_id, "--step", key, "--json",
        environ={**env, **(extra_env or {})},
    )
    return code, reply, run_id


def write_entry(root, entry) -> None:
    """One ledger entry, written the way the tool writes it."""
    from vsdd.state import spikes as spikes_lib
    from vsdd.state.store import write_via_tmp

    path = root / ".factory" / "spikes" / f"{entry['id']}.md"
    write_via_tmp(path, spikes_lib.render_entry(entry).encode("utf-8"))

