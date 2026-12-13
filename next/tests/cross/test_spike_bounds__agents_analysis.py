"""X1: the spike-bounds rule against the runner the agents-analysis unit
ships (promise P27, wave-2/ORDER.md section 6; need N2 of the unit plan).

The promise: the runner's opening is exactly, in this order, a Read of the
plugin's ``methods/spike.md``, a Write of
``/tmp/vsdd-spike-question-<six letters>.json``, and
``vsdd spike open --question-file <path> --json`` as the whole command of
its Bash call -- and the rule passes exactly these before an entry is open,
so a project Read or a Bash heredoc write is refused. The names are the two
``/tmp`` names the method pins (platform item 80: the sandboxed child's
``TMPDIR`` differs, so D7 names ``/tmp``); the hook is asked about them
literally, which writes nothing, and the runner's real files live under the
test's own directory. The calls of the ``spike`` method's steps 1 to 4, in
that order through ``run_hook`` and the dispatcher, end ``recorded``.

Skips, decided by what the provider provides, while ``spike-bounds`` is not
on the stack: the rule's row is absent from the shipped registry.
"""

from __future__ import annotations

import json
import random
import re
import shlex
import string
import uuid

import pytest

from tests.hooks import runner_helpers
from tests.unit._repo import make_project
from tests.unit.story_ready import SESSION
from vsdd.cli import dispatch
from vsdd.hooks import registry

_spike_bounds_row = next((entry for entry in registry.RULES if entry.id == "spike-bounds"), None)
pytestmark = pytest.mark.skipif(
    _spike_bounds_row is None,
    reason="spike-bounds is not on the stack: its rule row is absent from the "
    "shipped registry (promise P27, need N2 of widen/wave-2/agents-analysis.md)",
)

METHOD_FILE = runner_helpers.PLUGIN / "methods" / "spike.md"

PROJECT_READ = "src/greeting.py"


def _tmp_names() -> tuple[str, str]:
    """The two /tmp names the method's steps pin, read from methods/spike.md
    with their slots unfilled: the question's ``<six letters>`` and the
    finding's ``<project>-<ledger id>``."""
    text = METHOD_FILE.read_text(encoding="utf-8")
    question = re.search(r"/tmp/vsdd-spike-question-<six letters>\.json", text)
    finding = re.search(r"/tmp/vsdd-spike-finding-<project>-<ledger id>\.json", text)
    assert question and finding, "methods/spike.md no longer pins the two /tmp names of D7"
    return question.group(0), finding.group(0)


def _method_span(prefix: str) -> str:
    """The one backticked command span of methods/spike.md that starts with
    ``prefix`` -- the opening of step 1 and the record command of step 4, as
    the method gives them, read and not restated (WR-agents-analysis-5)."""
    text = METHOD_FILE.read_text(encoding="utf-8")
    spans = [span for span in re.findall(r"`([^`]+)`", text) if span.startswith(prefix)]
    assert len(spans) == 1, f"methods/spike.md holds {len(spans)} `{prefix}...` command spans"
    return spans[0]


def _payload(root, tool, tool_input):
    return {
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "session_id": SESSION,
        "agent_id": "runner-x1",
        "agent_type": "vsdd-factory:spike-runner",
        "cwd": str(root),
        "permission_mode": "default",
        "tool_input": tool_input,
    }


def _ask(root, tool, tool_input):
    # the runner is inert without a root in the environment (main.py's
    # _root_usable): point it at the project the payload's cwd names
    env = {"VSDD_FACTORY_ROOT": str(root), "VSDD_EVENTS_DIR": str(root / "events")}
    code, _out, err = runner_helpers.run_hook(
        _payload(root, tool, tool_input), "gate", entries=(_spike_bounds_row,), env=env
    )
    return code, err


def _allowed(root, tool, tool_input):
    code, err = _ask(root, tool, tool_input)
    assert code == 0, (tool, tool_input, err)


def _refused(root, tool, tool_input):
    code, err = _ask(root, tool, tool_input)
    assert code == 10, (tool, tool_input, err)


def _marker(root) -> str:
    """One caller marker of the runner, where the hook runner writes them."""
    key = uuid.uuid4().hex
    value = {
        "v": 1,
        "key": key,
        "session_id": SESSION,
        "agent_id": "runner-x1",
        "agent_type": "vsdd-factory:spike-runner",
        "cwd": str(root),
        "ts": "2026-11-28T00:00:00.000Z",
    }
    path = root / ".factory" / "local" / "hooks" / "calls" / f"{key}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")
    return key


def _vsdd(root, command: str, caller_key: str):
    """One ``vsdd`` call -- the command exactly as the method writes it,
    through the dispatcher; returns (code, reply)."""
    import io

    argv = shlex.split(command)
    assert argv[0] == "vsdd", argv
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), *argv[1:]],
        stdout=out,
        stderr=err,
        stdin_tty=True,
        environ={"HOME": str(root.parent), "VSDD_CALLER": caller_key},
    )
    text = out.getvalue().strip()
    return code, (json.loads(text) if text else {})


def test_x1_opening_calls_in_order_end_recorded(tmp_path):
    """The opening triple passes in order before any entry exists, exactly
    these: a project Read and a Bash heredoc write are refused, and the
    method's steps 1 to 4 end with the entry recorded."""
    root = make_project(tmp_path)

    # The dispatch the asker made; spike-bounds records the admission the
    # question-file entrance reads the asker from. The asker is an
    # implementer: a product-owner may read holdout, and `spike open`
    # refuses such an asker walled_not_built until the walled spike is built.
    dispatch_payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Agent",
        "session_id": SESSION,
        "agent_id": "asker-x1",
        "agent_type": "vsdd-factory:implementer",
        "cwd": str(root),
        "permission_mode": "default",
        "tool_input": {
            "prompt": "Settle one question.",
            "subagent_type": "vsdd-factory:spike-runner",
        },
    }
    code, _out, err = runner_helpers.run_hook(
        dispatch_payload, "gate", entries=(_spike_bounds_row,),
        env={"VSDD_FACTORY_ROOT": str(root), "VSDD_EVENTS_DIR": str(root / "events")},
    )
    assert code == 0, err

    # The opening, in the order the method's steps 1 and 2 give it. The
    # names are the method's own /tmp names, read from it; the hook's
    # decision on them writes nothing.
    _allowed(root, "Read", {"file_path": str(METHOD_FILE)})
    question_template, finding_template = _tmp_names()
    open_template = _method_span("vsdd spike open --question-file")
    record_template = _method_span("vsdd spike record --id")
    letters = "".join(random.choices(string.ascii_lowercase, k=6))
    question_tmp = question_template.replace("<six letters>", letters)
    _allowed(root, "Write", {"file_path": question_tmp})

    # Exactly these: before the entry is open, a Read of the project and a
    # Bash heredoc write are refused.
    _refused(root, "Read", {"file_path": str(root / PROJECT_READ)})
    heredoc = f"cat > {shlex.quote(str(tmp_path / 'notes.txt'))} <<EOF\nhello\nEOF"
    _refused(root, "Bash", {"command": heredoc})

    # The real question file lives under the test's own directory; the open
    # command points at it, quoted for a path that may hold a space.
    question = tmp_path / "question.json"
    question.write_text(
        json.dumps({
            "question": "Does the parser accept a BOM in the middle of a file?",
            "why_blocking": "The ingest format guarantee depends on it.",
            "kind": "experiment",
        }),
        encoding="utf-8",
    )
    # Step 1's command as the method writes it, its slot filled as the runner
    # fills it: asked of the hook and then run, for real.
    open_command = open_template.replace("<that path>", shlex.quote(str(question)))
    assert "<" not in open_command, open_command
    _allowed(root, "Bash", {"command": open_command})

    code, reply = _vsdd(root, open_command, caller_key=_marker(root))
    assert code == 0, reply
    assert reply["state"] == "opened", reply
    ledger_id = reply["ledger_id"]

    # Steps 3 and 4: the finding is written -- the method's /tmp name to the
    # hook, the runner's real file under the test's directory -- and the
    # record command is asked of the hook and then run, for real.
    finding_tmp = reply["finding_file"]
    assert re.fullmatch(
        re.escape(finding_template).replace(re.escape("<project>"), "[0-9a-f]{8}")
        .replace(re.escape("<ledger id>"), re.escape(ledger_id)),
        finding_tmp,
    ), finding_tmp
    assert "<" not in finding_tmp, finding_tmp
    _allowed(root, "Write", {"file_path": finding_tmp})
    finding = tmp_path / "finding.json"
    finding.write_text(
        json.dumps({
            "ledger_id": ledger_id,
            "question": "Does the parser accept a BOM in the middle of a file?",
            "verdict": "answered",
            "answer": "It does; the reader strips it before the first line is split.",
            "method": "fed a BOM to the shipped parser and read the tree",
            "evidence": ["parser.py, the _strip_bom branch"],
            "confidence": 0.9,
            "cached": False,
            "artifacts": [],
            "follow_up": "",
        }),
        encoding="utf-8",
    )
    # Step 4's command as the method writes it -- no --json there -- asked of
    # the hook as read, then run, for real.
    record_command = record_template.replace("<ledger id>", ledger_id).replace(
        "<path>", shlex.quote(str(finding))
    )
    assert "<" not in record_command, record_command
    _allowed(root, "Bash", {"command": record_command})
    code, reply = _vsdd(root, record_command, caller_key=_marker(root))
    assert code == 0, reply
    assert reply["state"] == "recorded", reply
