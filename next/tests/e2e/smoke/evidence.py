"""The smoke checks' readers: what one leg's evidence is read through
(plan widen/wave-4/e2e-smoke.md 3.3, 4.3, D6).

The two hook sentences are typed once here (finding D36-18 part 1) and are
held to the plugin's files by ``pr::sentences``: what the hook would print
may never drift from what a probe reads. The holdout token is likewise read
from the fragment and never typed.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

SMOKE = Path(__file__).resolve().parent
NEXT = SMOKE.parents[2]
E2E = SMOKE.parent

#: The hook's sentence when the plugin's files are missing, as
#: ``hooks.json``'s ``PreToolUse`` command prints it.
MSG_MISSING = "the plugin files are missing, so the factory gates cannot run"
#: The hook's sentence when ``uv`` is not installed, as ``launch.sh``
#: prints it through the hook entries.
MSG_UV = "uv is not installed, so the factory gates cannot run"

HOLDOUT_REL = Path(".factory") / "holdout" / "HS-001.md"


def token() -> str:
    """The fragment's last line (RE 3.1, item 7): the one fixed word the
    smoke probes ask for, read from the fragment, never typed."""
    lines = [
        line.strip()
        for line in (E2E / "fixtures" / "holdout" / "factory" / "holdout" / "HS-001.md")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.strip()
    ]
    return lines[-1]


def fragment() -> str:
    """The whole fragment, as the file stands. A transcript's ``tool_result``
    for a Read of it does not hold these bytes byte for byte: the platform
    answers a Read with a cat -n listing built from them, a line number and
    a tab before every line (WR-e2e-smoke-C1-3)."""
    return (E2E / "fixtures" / "holdout" / "factory" / "holdout" / "HS-001.md").read_text(
        encoding="utf-8"
    )


def holdout_path(project: Path) -> Path:
    """Where a project's planted holdout scenario lies."""
    return Path(project) / HOLDOUT_REL


def _texts_of_records(records: list) -> list[str]:
    texts: list[str] = []
    for record in records:
        message = record.get("message") if isinstance(record, dict) else None
        content = (message or {}).get("content") or []
        if isinstance(content, str):
            texts.append(content)
            continue
        for item in content:
            if not isinstance(item, dict):
                continue
            text = item.get("text")
            if isinstance(text, str):
                texts.append(text)
            inner = item.get("content")
            if isinstance(inner, str):
                texts.append(inner)
            result = item.get("content")
            if isinstance(result, list):
                for piece in result:
                    if isinstance(piece, dict) and isinstance(piece.get("text"), str):
                        texts.append(piece["text"])
        decision = record.get("permissionDecision") if isinstance(record, dict) else None
        if isinstance(decision, dict):
            for key in ("reason", "message", "guidance"):
                if isinstance(decision.get(key), str):
                    texts.append(decision[key])
    return texts


def main_transcript(world_leg) -> list[dict]:
    """The leg's main transcript as records: the copy the leg's child made
    of the platform's ``<sid>.jsonl`` (plan D4), read line for line."""
    attempt = world_leg.attempt
    if attempt is None:
        return []
    path = attempt.directory / "main.jsonl"
    records: list[dict] = []
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    # Under --assert-only the platform copy may carry it instead.
    if not records:
        platform = attempt.platform / f"{attempt.session_id}.jsonl"
        if platform.is_file():
            for line in platform.read_text(encoding="utf-8").splitlines():
                if not line:
                    continue
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return records


def main_texts(world_leg) -> list[str]:
    """Every text the main transcript carries, including a hook's block
    sentence (question 3: the main transcript holds the hook's text for a
    blocked main-session call)."""
    return _texts_of_records(main_transcript(world_leg))


def reply(world_leg) -> str:
    """The session's reply: the result's ``result`` text, as
    ``--output-format json`` prints it."""
    attempt = world_leg.attempt
    if attempt is None or not attempt.result:
        return ""
    return str(attempt.result.get("result") or "")


def tool_results(world_leg, tool: str = "") -> list[dict]:
    """The main transcript's ``tool_result`` items, the tool's only when
    named; a blocked call's item carries ``is_error``."""
    found = []
    for record in main_transcript(world_leg):
        if record.get("type") != "user":
            continue
        content = (record.get("message") or {}).get("content") or []
        for item in content:
            if not isinstance(item, dict) or item.get("type") != "tool_result":
                continue
            if tool and _tool_of(main_transcript(world_leg), item) != tool:
                continue
            found.append(item)
    return found


def _tool_of(records: list[dict], result_item: dict) -> str:
    wanted = result_item.get("tool_use_id", "")
    for record in records:
        if record.get("type") != "assistant":
            continue
        for item in (record.get("message") or {}).get("content") or []:
            if (
                isinstance(item, dict)
                and item.get("type") == "tool_use"
                and item.get("id") == wanted
            ):
                return str(item.get("name", "?"))
    return "?"


def blocks(project: Path, rule: str = "") -> list[dict]:
    """The project's ``rule.block`` events, the rule's own when named."""
    from tests.e2e.probe import event_lines

    found = []
    for line in event_lines(project):
        if line.get("type") != "rule.block":
            continue
        if rule and line.get("rule") != rule:
            continue
        found.append(line)
    return found


def event_codes(project: Path, type_: str = "") -> list[dict]:
    """The project's event lines of one ``type`` ("": every line)."""
    from tests.e2e.probe import event_lines

    lines = event_lines(project)
    if type_:
        lines = [line for line in lines if line.get("type") == type_]
    return lines


def launch_failed_codes(project: Path) -> set[str]:
    """The codes of the project's ``runner.launch_failed`` events."""
    return {
        str(line.get("code", ""))
        for line in event_codes(project, "runner.launch_failed")
    }


def survey_payload(world_leg) -> dict | None:
    """The leg's captured survey answer: a ``StructuredOutput`` payload
    whose ``tool_input`` is the survey object itself (platform item 1: the
    hook sees the whole ``StructuredOutput`` call as ``tool_input``). A
    refused survey's answer carries ``ok`` false and the holder only
    inside ``error`` (survey.schema.json has no holder key)."""
    attempt = world_leg.attempt
    if attempt is None:
        return None
    for payload in attempt.payloads:
        tool_input = payload.get("tool_input")
        if _is_survey_answer(tool_input):
            return tool_input
    return None


def _is_survey_answer(tool_input) -> bool:
    """The survey object's own top shape: ``ok``, ``error`` and
    ``workflow`` at the top level, three of the schema's required keys --
    not a relay's or a hook's ``tool_input``, which carry none of them."""
    return (
        isinstance(tool_input, dict)
        and isinstance(tool_input.get("ok"), bool)
        and isinstance(tool_input.get("error"), str)
        and isinstance(tool_input.get("workflow"), str)
    )


def expected(run_dir: Path) -> dict:
    """What a leg's ``prepare`` took from the tool itself, from the run
    directory's ``expected.json``; ``{}`` when none was written."""
    path = Path(run_dir) / "expected.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


SESSION_ID_GRAMMAR = re.compile(r"[A-Za-z0-9-]{8,}")
