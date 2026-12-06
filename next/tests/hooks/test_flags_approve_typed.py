"""F-APPROVE typed (plan widen/wave-5/flags-approve.md 1.4, 3.1): the
``ft::typed`` row — through the decisions rule, the typed settle carries
``flags=`` and ``until=``, each refusal's block names the code and the
message, and nothing is written. A refusal test first runs its input
accepted."""

from __future__ import annotations

import datetime as _dt
import json
from pathlib import Path

from tests.hooks.runner_helpers import run_hook
from tests.hooks.test_runner import base_env
from tests.unit import flags_lifecycle_project as FL
from vsdd.hooks.model import RuleEntry

ROW = RuleEntry(
    id="decisions",
    on=(("UserPromptExpansion", ()),),
    kind="gate",
    fail="closed",
    locked=True,
    summary="fixture row for the typed flags-approve tests",
)

TAG = "decisions/"

TODAY = _dt.datetime.now(_dt.timezone.utc).date()


def day(offset: int) -> str:
    return (TODAY + _dt.timedelta(days=offset)).isoformat()


def call(root, args: str):
    payload = {
        "hook_event_name": "UserPromptExpansion",
        "session_id": "sess-flags-approve",
        "agent_type": "",
        "agent_id": "",
        "cwd": str(root),
        "permission_mode": "default",
        "expansion_type": "slash_command",
        "command_name": "vsdd-factory:decide",
        "command_args": args,
        "prompt": f"/vsdd-factory:decide {args}".strip(),
    }
    code, out, err = run_hook(payload, "gate", entries=(ROW,),
                              env=base_env(Path(root)))
    rendered = json.loads(out) if out.strip() else None
    return code, err, rendered


def test_typed(tmp_path):
    """ft::typed — 3.1's table, typed: the settled inputs pass, each refusal
    is the block with the code and the message, and a refusal writes
    nothing."""
    root = FL.project(tmp_path)
    # settled: the needed approval carries flags=
    code, err, rendered = call(root, "spec approve flags=named")
    assert code == 0, err
    assert rendered is not None
    record = FL_settled(root, "spec")
    assert record["values"] == {"flags": "named"}, record

    # the merge removal: reject until= a day after today
    FL.removal_decision(root, FL.KEY, cycle="m-2")
    code, err, rendered = call(root, "merge.flag-%s@m-2 reject until=%s"
                               % (FL.KEY, day(1)))
    assert code == 0, err
    record = FL_settled(root, "merge.flag-%s@m-2" % FL.KEY)
    assert record["values"] == {"until": day(1)}, record

    # the refusals: the block, the code, the message, nothing written
    FL.spec_decision(root, accepted=["ADR-007"])
    FL.removal_decision(root, FL.KEY, cycle="m-3")
    refusals = (
        ("spec approve", "flags_needed",
         "spec confirms the flag system of ADR-007"),
        ("spec approve flags=other", "flags_needed",
         "`spec approve flags=named`"),
        ("spec approve flags=decline", "flags_needed",
         "`spec approve flags=named`"),
        ("spec approve flags=decline -- the team declines", "flags_needed",
         "`spec approve flags=named`"),
        ("merge.flag-%s@m-3 reject until=%s" % (FL.KEY, day(0)),
         "until_needed", "rejecting a flag's removal needs a day after"),
        ("merge.S-1.01 reject until=%s" % day(1), "until_unasked",
         "`until` is for a flag's removal"),
    )
    FL.plain_merge(root)
    for args, wanted, fragment in refusals:
        code, err, rendered = call(root, args)
        assert code == 10, (args, err)
        assert TAG + wanted in err, (args, err)
        assert fragment in err, (args, err)
        assert "vsdd decide" in err or TAG in err, (args, err)
    # nothing was written by any refusal: the records still open
    assert _status(root, "spec") == "open"
    assert _status(root, "merge.S-1.01") == "open"
    assert _status(root, "merge.flag-%s@m-3" % FL.KEY) == "open"

    # settled typed, also on the source named: a decline with words where
    # the source is existing carries the note
    FL.write_toolchain(root, FL.toolchain_text(source="existing"))
    FL.spec_decision(root, accepted=["ADR-007"])
    # a decline without words on the existing source: the block asks for
    # the note, and nothing is written
    code, err, rendered = call(root, "spec approve flags=decline")
    assert code == 10, err
    assert TAG + "note_required" in err, err
    assert "`spec approve flags=decline -- <why>`" in err, err
    assert _status(root, "spec") == "open"
    code, err, rendered = call(root, "spec approve flags=decline -- the "
                               "existing reads stay")
    assert code == 0, err
    settled = FL_settled(root, "spec")
    assert settled["values"] == {"flags": "decline"}, settled
    assert settled["note"] == "the existing reads stay", settled

    # a plain approve typed where nothing confirms: settled, no values
    FL.write_toolchain(root, FL.toolchain_text(enabled=False))
    FL.spec_decision(root, accepted=[])
    code, err, rendered = call(root, "spec approve")
    assert code == 0, err
    assert FL_settled(root, "spec")["values"] == {}


def _status(root, qualified: str) -> str:
    from vsdd.state.decisions import decision_read

    return decision_read(root, qualified)["status"]


def FL_settled(root, qualified: str) -> dict:
    from vsdd.state.decisions import decision_read

    return decision_read(root, qualified)
