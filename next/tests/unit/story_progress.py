"""Builds story progress with real records on ``story_ready.py``'s sample
(plan survey-2.md section 2; step-4 ORDER.md section 5, rule 5).

Everything here goes through the stores — ``evidence_write``,
``store_step``, ``settle_decision``, ``closure_update`` and git — never
hand-written record JSON. ``fake_gate`` and ``fake_verdict`` replace the
gate registry lookup and the verdict's tool entry points under
``monkeypatch``; the real-gate tests use G2's ``gate_project.py`` instead.
"""

from __future__ import annotations

from vsdd.state.cycles import closure_update
from vsdd.state.gate_evidence import evidence_write
from vsdd.state.steps import store_step
from vsdd.state.store import git as run_git
from vsdd.state.worktrees import story_path

STORY = "S-9.01"
CYCLE = "c-1"

SESSION = "sess-progress-01"


def head(root, story: str = STORY) -> str:
    """The story worktree's head."""
    return run_git(story_path(root, story), "rev-parse", "HEAD")


def commit(root, files: dict[str, str], message: str, story: str = STORY) -> str:
    """Write files (paths relative to the worktree) and commit them on the
    story branch; returns the new head."""
    tree = story_path(root, story)
    for relative, text in files.items():
        path = tree / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    run_git(tree, "add", "-A")
    run_git(tree, "commit", "-qm", message)
    return run_git(tree, "rev-parse", "HEAD")


def evidence(
    root,
    gate: str,
    sha: str | None = None,
    *,
    passed: bool = True,
    story: str = STORY,
    flaky: list[str] | None = None,
    patch_id: str | None = None,
) -> dict:
    """One evidence record at ``sha`` (the worktree's head without one),
    written through ``evidence_write``."""
    sha = sha or head(root, story)
    record = {"gate": gate, "subject": story, "sha": sha, "passed": passed}
    if flaky is not None:
        record["flaky"] = list(flaky)
    if patch_id is not None:
        record["patch_id"] = patch_id
    if gate == "red" and passed:
        record["frozen"] = [{"file": "tests/test_x.py", "sha": "f" * 64}]
        record["tests"] = ["tests/test_x.py::test_x"]
        record["criteria"] = {"AC-1": ["tests/test_x.py::test_x"]}
    if gate == "red" and not passed:
        record["refreeze"] = False
    return evidence_write(root, record, log=f"the {gate} run\n")


def step(
    root,
    run_id: str,
    name: str,
    *,
    status: str = "done",
    summary: str = "the step ran",
    attempt: int = 1,
    method: str = "fix-findings",
    story: str = STORY,
    gates: list[dict] | None = None,
    blocked: dict | None = None,
    data: dict | None = None,
    loop_no: int | None = None,
    pass_no: int | None = None,
    artifacts: list[str] | None = None,
    agent_type: str = "vsdd-factory:implementer",
    head_sha: str | None = None,
) -> dict:
    """One step record through ``store_step`` — a live run only."""
    identity = {
        "run": run_id,
        "workflow": "story",
        "name": name,
        "subject": story,
        "attempt": attempt,
        "method": method,
    }
    if loop_no is not None:
        identity["loop"] = loop_no
    if pass_no is not None:
        identity["pass"] = pass_no
    result = {
        "step": identity,
        "status": status,
        "summary": summary,
        "head": head_sha if head_sha is not None else head(root, story),
        "data": data if data is not None else {},
    }
    if gates is not None:
        result["gates"] = gates
    if blocked is not None:
        result["blocked"] = blocked
    if artifacts is not None:
        result["artifacts"] = list(artifacts)
    return store_step(root, result, agent_type, result["head"])


def gate_entry(gate: str, sha: str, *, passed: bool = True, **extra) -> dict:
    """One ``gate`` entry as a step result carries it (schema gate-result)."""
    entry = {
        "ok": passed,
        "gate": gate,
        "subject": STORY,
        "passed": passed,
        "sha": sha,
        "evidence": "",
        "failures": [],
    }
    entry.update(extra)
    return entry


def decision_open(root, kind: str, *, cycle: str = CYCLE, story: str = STORY,
                  reason: str = "", packet: str = "") -> dict:
    """Open a decision of ``kind`` on the story, through the store."""
    from vsdd.state.decisions import decision_open as _open

    return _open(
        root,
        cycle=cycle,
        kind=kind,
        subject=story,
        reason=reason,
        packet=packet or f"# The {kind} of {story}",
    )


def decide(
    root,
    ident: str,
    choice: str,
    values=(),
    note: str = "",
    *,
    cycle: str = CYCLE,
    session: str = SESSION,
) -> dict:
    """Settle one decision through ``settle_decision``."""
    from vsdd.state.decisions import settle_decision

    return settle_decision(root, ident, choice, values, note, session)


def delivery(
    root,
    story: str = STORY,
    *,
    state: str,
    sha: str = "",
    run: str = "",
    detail: str = "",
    needs_person: str = "",
    cycle: str = CYCLE,
    merged: bool = False,
) -> dict:
    """G4a's closure fields: the last delivery ``state`` with its ``run``,
    ``detail`` and ``needs_person``; ``merged`` writes ``merged_sha`` too."""
    fields = {"state": state, "detail": detail, "needs_person": needs_person,
              "run": run, "at": _stamp(), "head": sha}

    def mutate(record: dict) -> None:
        record["delivery"] = {**(record.get("delivery") or {}), **fields}
        if merged:
            record["delivery"]["merged_sha"] = sha

    return closure_update(root, cycle, "story", story, mutate)


def _stamp() -> str:
    from vsdd.state.store import now

    return now()


# ------------------------------------------------------------------ fakes ---


def fake_gate(monkeypatch, **gates) -> None:
    """Replace ``gate_evidence.registered_gate``: ``gate=name`` keywords map a
    gate name to its measuring function (``None`` leaves it unregistered).
    The re-measure looks the function up through the module, so the patch
    holds."""
    from vsdd.state import gate_evidence

    monkeypatch.setattr(gate_evidence, "registered_gate", lambda name: gates.get(name))


def fake_verdict(monkeypatch, verdict: dict | None = None, summary: dict | None = None) -> None:
    """Replace ``story_unit.tool_verdict`` together with ``verdicts.summary``
    (called through its module) under ``monkeypatch``."""
    from vsdd.state import story_unit, verdicts

    computed = verdict if verdict is not None else {}
    monkeypatch.setattr(story_unit, "tool_verdict", lambda root, story: dict(computed))
    closure = summary  # None keeps the real lookup out of the way only when given
    if closure is not None:
        monkeypatch.setattr(verdicts, "summary", lambda project, subject: closure)
