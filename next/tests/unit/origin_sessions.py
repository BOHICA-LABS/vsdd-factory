"""The origin-verdict fixture sessions (plan section 2, test support).

Builds, from one probe leg under ``fixtures/origin/<leg>/``, a real session
folder and project on disk: the saved script copies under
``workflows/scripts/``, the step-transcript ties under
``subagents/workflows/<run>/``, the project's ``.factory`` state and the
launch record. The payloads come back with the folder's and the project's
real paths substituted for ``{folder}`` and ``{project}``.

Used by the unit's own tests; never imported by product code.
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIXTURES = HERE / "fixtures" / "origin"

LEGS = ("A", "B", "C", "E2", "E3b")


class Fixture:
    """One leg's built session: the folder, the project, the payloads."""

    def __init__(self, root: Path, leg: str):
        self.root = root
        self.leg = leg
        source = FIXTURES / leg
        folder_data = json.loads((source / "folder.json").read_text(encoding="utf-8"))
        self.session_id: str = folder_data["session_id"]
        # The session folder is the transcript path without .jsonl: a folder
        # named for the session id, the transcript file its sibling — the
        # payload's transcript_path reads <session folder>.jsonl, as the
        # platform spells it.
        self.folder = root / "session" / self.session_id
        self.project = root / "project"
        self.folder.mkdir(parents=True, exist_ok=True)
        self.project.mkdir(parents=True, exist_ok=True)
        (self.project / ".factory").mkdir(exist_ok=True)
        (self.project / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
        self.transcript = root / "session" / (self.session_id + ".jsonl")
        self.transcript.write_text("", encoding="utf-8")
        # The saved script copies, under the session folder's workflows/scripts/.
        scripts = self.folder / "workflows" / "scripts"
        for name in folder_data["scripts"]:
            scripts.mkdir(parents=True, exist_ok=True)
            text = (source / "scripts" / name).read_text(encoding="utf-8")
            (scripts / name).write_text(text, encoding="utf-8")
        # The step-transcript ties: subagents/workflows/<run>/agent-<agent>.jsonl.
        for agent, run in folder_data["agents"].items():
            run_dir = self.folder / "subagents" / "workflows" / run
            run_dir.mkdir(parents=True, exist_ok=True)
            (run_dir / f"agent-{agent}.jsonl").write_text("", encoding="utf-8")
        self.agents: dict[str, str] = dict(folder_data["agents"])
        self.script_names: list[str] = list(folder_data["scripts"])
        payloads = []
        for line in (source / "payloads.jsonl").read_text(encoding="utf-8").splitlines():
            if not line:
                continue
            payloads.append(self._subst(json.loads(line)))
        self.payloads = payloads
        self.launches = [p for p in payloads if p.get("hook_event_name") == "PostToolUse"]
        self.steps = [p for p in payloads if p.get("hook_event_name") == "PreToolUse"]

    def _subst(self, value):
        if isinstance(value, dict):
            return {key: self._subst(item) for key, item in value.items()}
        if isinstance(value, list):
            return [self._subst(item) for item in value]
        if isinstance(value, str):
            return value.replace("{folder}", str(self.folder)).replace("{project}", str(self.project))
        return value

    def script_text(self, name: str) -> str:
        """One saved copy's text, as the fixture holds it."""
        return (self.folder / "workflows" / "scripts" / name).read_text(encoding="utf-8")

    def step_payload(self, index: int) -> dict:
        """The leg's index-th step ``PreToolUse`` payload."""
        return self.steps[index]

    def launch_payload(self, index: int = 0) -> dict:
        """The leg's index-th ``Workflow`` ``PostToolUse`` payload."""
        return self.launches[index]

    def agent_dir(self, agent_id: str):
        """The step transcript of one of the leg's agents."""
        return self.folder / "subagents" / "workflows" / self.agents[agent_id] / f"agent-{agent_id}.jsonl"


def build(tmp, leg: str) -> Fixture:
    """The leg's session under ``tmp``, built fresh: ``tmp/leg/session`` is the
    session folder, ``tmp/leg/project`` the governing project."""
    root = Path(tmp) / leg
    return Fixture(root, leg)


def record(fixture: Fixture, lines: list[dict]) -> None:
    """Append lines to the fixture session's launch record, under the
    project's own state (the session's project, whatever a later ``-C``
    names)."""
    from vsdd.hooks import launches

    for line in lines:
        line = dict(line)
        line["session_id"] = fixture.session_id
        launches.append(fixture.project, fixture.session_id, line)
