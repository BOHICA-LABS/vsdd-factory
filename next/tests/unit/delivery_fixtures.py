"""The delivery sample: one evidences story, ready to deliver (plan
delivery.md section 7; step-4 ORDER.md section 5, rule 5).

Built on ``story_ready`` (real init, real survey). The story's change is
really committed in the story worktree; red, green, demo and the converged
verdict are written through the stores alone — no suite runs. ``work()`` is
called in process with :func:`job_context`; the kill and race tests replace
the no-op ``vsdd.delivery.local._point``.
"""

from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace

from ._repo import set_keys
from . import story_ready

STORY = "S-9.01"
CYCLE = "c-1"

REVIEW = "review-story-diff"
ADVERSARY = "vsdd-factory:adversary"

FINDING = {
    "key": "code:a",
    "title": "t",
    "severity": "high",
    "category": "code",
    "scope": "unit",
    "owner": "implementer",
    "location": {"path": "src/module.py", "line_start": 1, "line_end": 2},
    "spec_ref": "BC-1.00.001",
    "repro": "",
    "observed": "o",
    "expected": "e",
}

STORY_CHANGE = "# a story change\n"


def deliverable(tmp_path, *, kind="feature", demo=False, strategy="squash", red=None,
                story: str = STORY) -> SimpleNamespace:
    """A project whose story is admitted, evidenced and ready to deliver:
    ``root``, ``run``, ``story``, ``tree``, ``base``, ``head``, ``cycle``."""
    root = story_ready.make_project(tmp_path, story=story, cycle=CYCLE)
    set_kind(root, story, kind)
    set_demo_flag(root, story, demo)
    set_keys(root, "delivery", mode="local", merge_strategy=strategy)
    set_keys(root, "commands", build="", lint="", format_check="", ui_check="", docs_check="",
             test_report="junit:report.xml")
    run = run_survey(root, story)
    tree = story_tree(root, story)
    base = base_of(root, story)
    head = commit_story_change(root, story)
    evidence_at(root, story, kind=kind, red=red, demo=demo, head=head, base=base, tree=tree)
    return SimpleNamespace(
        root=root, run=run, story=story, tree=tree, base=base, head=head, cycle=CYCLE,
    )


def set_kind(root, story: str, kind: str) -> None:
    """Rewrite the story file's ``kind``; admission reads it."""
    _set_frontmatter(root, story, "kind", kind)


def set_demo_flag(root, story: str, value: bool) -> None:
    """Rewrite the story file's ``demo`` flag: a recording is required."""
    _set_frontmatter(root, story, "demo", "true" if value else "false")


def _set_frontmatter(root, story: str, key: str, value) -> None:
    epic = f"E-{story[2:].split('.', 1)[0]}" if story.startswith("S-") else "E-1"
    rel = root / ".factory" / "stories" / epic / f"{story}.md"
    text = rel.read_text(encoding="utf-8")
    lines = [
        f"{key}: {value}" if line.startswith(f"{key}:") else line
        for line in text.splitlines()
    ]
    rel.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_survey(root, story: str) -> str:
    """The real survey: opens the run and admits the story. Returns the run."""
    key = story_ready.write_caller(root)
    code, out, err = story_ready.run_vsdd(
        root, "survey", "story", "--subject", story, "--json",
        # HOME sits above the project: the root walk stops below home.
        environ={"HOME": str(Path(root).parent), "VSDD_CALLER": key},
    )
    if code != 0:
        raise AssertionError(f"the survey failed ({code}): {err} {out}")
    run = json.loads(out).get("run_id", "")
    if not run:
        raise AssertionError(f"the survey opened no run: {out}")
    return run


def story_tree(root, story: str = STORY) -> Path:
    return Path(root) / ".worktrees" / story


def base_of(root, story: str = STORY) -> str:
    from vsdd.state.cycles import closure_find

    closure = closure_find(root, "story", story)
    return str((closure.get("delivery") or {}).get("base", ""))


def commit_story_change(root, story: str = STORY, *, rename_from: str = "") -> str:
    """Commit the story's own change in the story worktree; returns the head.
    With ``rename_from``, that file is renamed instead of a second file added."""
    tree = story_tree(root, story)
    module = tree / "src" / "module.py"
    module.write_text(module.read_text(encoding="utf-8") + STORY_CHANGE, encoding="utf-8")
    if rename_from:
        _git(tree, "mv", rename_from, "src/renamed_module.py")
    else:
        extra = tree / "src" / "extra.py"
        extra.write_text("value = 42\n", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "the story's change")
    return _git(tree, "rev-parse", "HEAD").strip()


_GREEN_REPORT = (
    '<?xml version="1.0"?>\n'
    '<testsuite name="delivery" tests="1">\n'
    '  <testcase classname="t" name="t1"/>\n'
    '</testsuite>\n'
)


def evidence_at(root, story: str, *, kind="feature", red=None, demo=False, head: str,
                base: str, tree) -> None:
    """Write the red, green, demo evidence and the converged verdict at
    ``head`` through the stores alone (plan section 7). The green record
    carries the report copy a real green run writes beside it."""
    from vsdd.state.gate_evidence import evidence_write, patch_id
    from vsdd.state.story_unit import kind_has_red_gate
    from vsdd.state.cycles import closure_update

    mark = patch_id(tree, base, head)
    wanted_red = kind_has_red_gate(kind) if red is None else bool(red)
    if wanted_red:
        evidence_write(root, {
            "gate": "red", "subject": story, "sha": head, "passed": True,
            "frozen": [], "tests": [], "criteria": {},
        })
    report = Path(root) / ".factory" / "local" / "tmp" / "delivery-report.xml"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(_GREEN_REPORT, encoding="utf-8")
    evidence_write(
        root, {
            "gate": "green", "subject": story, "sha": head, "passed": True, "patch_id": mark,
        },
        report=report,
    )
    if not demo:
        evidence_write(root, {
            "gate": "demo", "subject": story, "sha": head, "passed": True, "patch_id": mark,
        })

    def set_verdict(record: dict) -> None:
        record["verdict"] = {
            "perimeter": "story", "head": head, "patch_id": mark, "passes": 1,
            "rounds_used": 1, "outcome": "converged",
        }

    closure_update(root, CYCLE, "story", story, set_verdict)


def refresh(root, story: str = STORY, *, kind="feature", demo=False) -> str:
    """Re-run the evidence half at the story's current head (a repair, a
    rename, an amended message re-run the gates). Returns the head."""
    tree = story_tree(root, story)
    head = _git(tree, "rev-parse", "HEAD").strip()
    evidence_at(root, story, kind=kind, demo=demo, head=head,
                base=base_of(root, story), tree=tree)
    return head


def verdict_head(root, story: str = STORY, commit: str | None = None) -> None:
    """Point the closure's converged verdict at ``commit`` (the head unless
    given), keeping the verdict converged."""
    from vsdd.state.cycles import closure_update
    from vsdd.state.gate_evidence import patch_id

    tree = story_tree(root, story)
    head = commit or _git(tree, "rev-parse", "HEAD").strip()
    mark = patch_id(tree, base_of(root, story), head)

    def set_verdict(record: dict) -> None:
        verdict = dict(record.get("verdict") or {})
        verdict.update({"head": head, "patch_id": mark, "outcome": "converged"})
        record["verdict"] = verdict

    closure_update(root, CYCLE, "story", story, set_verdict)


def set_verdict_outcome(root, story: str, outcome: str, reason: str = "") -> None:
    """Overwrite the closure verdict's outcome (a refusal's precondition)."""
    from vsdd.state.cycles import closure_update

    def mutate(record: dict) -> None:
        verdict = dict(record.get("verdict") or {})
        verdict.update({"outcome": outcome, "reason": reason})
        record["verdict"] = verdict

    closure_update(root, CYCLE, "story", story, mutate)


def store_pass(root, story: str, run: str, head: str, *, findings=(), name="review-a-l1-p1",
               agent_type: str = ADVERSARY, attempt: int = 1) -> dict:
    """One review pass record, through ``store_step`` (ORDER.md rule 5)."""
    from vsdd.state import store_step

    result = {
        "step": {
            "run": run,
            "workflow": "story",
            "name": name,
            "subject": story,
            "attempt": attempt,
            "method": REVIEW,
            "loop": 1,
            "pass": 1,
        },
        "status": "done",
        "summary": "s",
        "head": head,
        "data": {
            "reviewed_sha": head,
            "findings": list(findings),
            "claim_checks": [],
            "coverage": [{"item": "AC-1", "state": "checked", "note": "n"}],
        },
    }
    return store_step(root, result, agent_type, head)


def drop_evidence(root, story: str = STORY) -> None:
    """Forget every evidence record of the story (the gates re-run after)."""
    import shutil

    shutil.rmtree(Path(root) / ".factory" / "local" / "evidence" / story, ignore_errors=True)


def drop_intent(root, story: str = STORY) -> None:
    from vsdd.delivery.local import drop_intent as _drop

    _drop(root, story)


def intent_left(root, story: str = STORY) -> bool:
    return (Path(root) / ".factory" / "local" / "delivery" / f"{story}.json").exists()


def job_context(root, story: str = STORY, run: str = "", *, session: str = story_ready.SESSION,
                seconds: float = 600.0):
    """A real ``JobContext``, built by hand (plan section 7)."""
    from vsdd.config import load
    from vsdd.gates.jobs import JobContext

    root = Path(root)
    log = root / ".factory" / "local" / "jobs" / "delivery-test.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.touch()
    return JobContext(
        root=root,
        key="delivertest",
        args={"story": story, "run": run, "session": session},
        config=load(root / ".factory" / "factory.toml"),
        log=log,
        deadline=time.monotonic() + seconds,
        guard={},
    )


def work(root, *, story: str = STORY, run: str = "", session: str = story_ready.SESSION) -> dict:
    """One in-process run of the delivery work function."""
    from vsdd.delivery import deliver

    return deliver.work(job_context(root, story, run, session=session))


def commit_on_target(root, rel: str, text: str, message: str) -> str:
    """A person's commit on the target branch, in the main checkout."""
    path = Path(root) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = path.read_text(encoding="utf-8") if path.is_file() else ""
    path.write_text(existing + text, encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", message)
    return _git(root, "rev-parse", "HEAD").strip()


def closure_of(root, story: str = STORY) -> dict:
    from vsdd.state.cycles import closure_find

    return closure_find(root, "story", story) or {}


def target_head(root) -> str:
    return _git(root, "rev-parse", "refs/heads/develop").strip()


def _git(tree, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=tree, capture_output=True, text=True)
    if done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {done.stderr}")
    return done.stdout
