"""Test support for the governed delivery (plan
widen/wave-3/delivery-governed.md, section 7).

Built on :mod:`tests.unit.delivery_fixtures` and, for ``pr`` mode, on
``delivery_pr_fixtures.deliverable_pr``; decisions are opened and settled
through ``decisions.decision_open`` and ``story_progress.decide``; the
stand-ins of VR's ``rebuilt``, of N9's ``sweep_data`` and of 9.7's remote
live here, never in product code. One project holds ``pkg é/package.json``.
Fixtures are tracked; a fixture that needs the hotfix cycle closes the
product cycle and opens the hotfix cycle D3 names — the id
``hotfix-<version>`` the branch is read from (WR-survey-build-C1-1) — and
the story's closure and run join it, through the store's own
``write_record``, as ``cycle_open`` and ``run_open`` would.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from . import delivery_fixtures as fx
from . import _repo, story_progress

STORY = fx.STORY
CYCLE = fx.CYCLE

#: The release tag and hotfix branch of the hotfix worlds.
TAG = "v1.2.0"
HOTFIX_BRANCH = "hotfix/1.2.1"
#: D3's hotfix cycle id: the branch is read from the id, never guessed
#: (WR-survey-build-C1-1).
HOTFIX_CYCLE = "hotfix-1.2.1"


def _git(root, *args: str, check: bool = True) -> str:
    done = subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True)
    if check and done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {done.stderr}")
    return done.stdout


def set_merge(root, value: str) -> None:
    _repo.set_keys(root, "delivery", merge=value)


def set_protected(root, *globs: str) -> None:
    _repo.set_keys(root, "delivery", protected_paths=list(globs))


def set_dependency_changes(root, value: str) -> None:
    _repo.set_keys(root, "delivery", dependency_changes=value)


def worktree_write(root, rel: str, text: str, story: str = STORY) -> str:
    """A story change on the story branch: ``rel`` written and committed.
    Returns the new head."""
    tree = fx.story_tree(root, story)
    path = tree / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", f"the story changes {rel}")
    return _git(tree, "rev-parse", "HEAD")


def dependencies_toml(root, rows: list) -> Path:
    """The approved list, written at the policy's own path (one home)."""
    from vsdd.policy import load

    path = Path(root) / load("artifacts")["dependencies"]["glob"]
    path.parent.mkdir(parents=True, exist_ok=True)
    lines: list = []
    for row in rows:
        lines.append("[[dependency]]")
        lines.append(f'ecosystem = "{row["ecosystem"]}"')
        lines.append(f'name = "{row["name"]}"')
        lines.append(f'version = "{row["version"]}"')
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def decide_merge(root, story: str = STORY, choice: str = "approve", *,
                 cycle: str = CYCLE, digest: str = "", dependencies=(),
                 session: str = story_progress.SESSION) -> dict:
    """Open and settle ``merge.<story>`` the way the survey's checkpoint and
    ``vsdd state decide`` do, with the patch id as its digest."""
    from vsdd.state.decisions import decision_open, settle_decision

    decision_open(
        root, cycle=cycle, kind="merge", subject=story, digest=digest,
        dependencies=list(dependencies),
        packet=f"# The merge of {story}",
    )
    return settle_decision(root, f"merge.{story}@{cycle}", choice, [], "", session)


def closure_delivery(root, story: str = STORY) -> dict:
    return (fx.closure_of(root, story).get("delivery") or {})


def patch_of(root, story: str = STORY) -> str:
    from vsdd.state.gate_evidence import patch_id

    tree = fx.story_tree(root, story)
    return patch_id(tree, fx.base_of(root, story), _head(tree))


def _head(tree) -> str:
    return _git(tree, "rev-parse", "HEAD").strip()


# --------------------------------------------------------------- the hotfix ---


def hotfix_world(tmp_path, monkeypatch, *, tag: str = TAG):
    """A ``pr``-mode project whose cycle is a hotfix cycle: the tag at the
    delivered commit, the local ``hotfix/<v>`` at the tag, the closure's
    target the hotfix branch. The hotfix cycle is the one D3 names — its id
    ``hotfix-<version>``, the cycle the branch is read from
    (WR-survey-build-C1-1) — and the story's closure and run join it, so the
    delivery's readings answer from one cycle. The bare remote carries a
    ``hooks/update`` that appends ``<ref> <old> <new>`` to a log and refuses
    a ref the test names. ``delivery.ci = "none"``: the double holds no
    checks, and a wait of ``ci_wait_minutes`` is no part of the hotfix
    proofs (D7)."""
    import tests.unit.delivery_pr_fixtures as fp

    ns = fp.deliverable_pr(tmp_path, monkeypatch, ci="none")
    _tag(ns.root, tag)
    _git(ns.root, "branch", HOTFIX_BRANCH, tag)
    _set_hotfix_cycle(ns.root, tag)
    _follow(ns.root, STORY, ns.run)
    _install_refusal_hook(ns.bare, ns.state_dir)
    fp.remote_choice(monkeypatch, branch=HOTFIX_BRANCH)
    return ns


def _tag(root, tag: str) -> str:
    _git(root, "tag", "-a", tag, "-m", "the release", "HEAD")
    return _git(root, "rev-parse", f"{tag}^{{commit}}").strip()


def _set_hotfix_cycle(root, tag: str, cycle: str = HOTFIX_CYCLE) -> None:
    """Close the product cycle and open ``cycle`` — the id D3 gives a hotfix
    cycle, ``hotfix-<version>`` — from the product cycle's record, through
    the store's own ``write_record``, as ``cycle_open`` and ``cycle_close``
    would."""
    from vsdd.state.cycles import CYCLE_CAP, cycle_dir
    from vsdd.state.store import read_record, write_record

    record = read_record(cycle_dir(root, CYCLE) / "cycle.json", "cycle-record")
    hotfix = dict(record)
    hotfix["id"] = cycle
    hotfix["kind"] = "hotfix"
    hotfix["baseline"] = tag
    record["closed"] = "2000-01-01T00:00:00Z"
    write_record(cycle_dir(root, CYCLE) / "cycle.json", record,
                 cap=CYCLE_CAP, schema="cycle-record")
    write_record(cycle_dir(root, cycle) / "cycle.json", hotfix,
                 cap=CYCLE_CAP, schema="cycle-record")


def _follow(root, story: str, run: str, cycle: str = HOTFIX_CYCLE) -> None:
    """Move the story's closure and the run into the hotfix cycle: the
    closure record copied with its ``cycle`` cell set and the hotfix branch
    as the delivery's target, the run's ``cycle`` cell rewritten — through
    the store's own ``write_record``, as ``closure_update`` and
    ``run_open`` would. The closed product cycle keeps its stale copy,
    which no reader of an open cycle sees."""
    from vsdd.state.cycles import CLOSURE_CAP, closure_path
    from vsdd.state.runs import RUN_CAP, run_path, run_read
    from vsdd.state.store import read_record, write_record

    closure = read_record(closure_path(root, CYCLE, "story", story),
                          "closure-record")
    closure["cycle"] = cycle
    closure.setdefault("delivery", {}).update({"branch": HOTFIX_BRANCH})
    write_record(closure_path(root, cycle, "story", story), closure,
                 cap=CLOSURE_CAP, schema="closure-record")
    record = run_read(root, run)
    record["cycle"] = cycle
    write_record(run_path(root, run), record, cap=RUN_CAP, schema="run-record")


def set_cycle_kind(root, kind: str, cycle: str = CYCLE) -> None:
    """Retag the cycle's ``kind`` cell through the store, as ``cycle_open``
    would have written it. The default is the product cycle: the hotfix
    world's hotfix cycle is named explicitly."""
    from vsdd.state.cycles import CYCLE_CAP, cycle_dir
    from vsdd.state.store import read_record, write_record

    path = cycle_dir(root, cycle) / "cycle.json"
    record = read_record(path, "cycle-record")
    record["kind"] = kind
    write_record(path, record, cap=CYCLE_CAP, schema="cycle-record")


def close_cycle(root, cycle: str = CYCLE) -> None:
    """Mark the cycle closed, through the store: no open cycle remains."""
    from vsdd.state.cycles import CYCLE_CAP, cycle_dir
    from vsdd.state.store import read_record, write_record

    path = cycle_dir(root, cycle) / "cycle.json"
    record = read_record(path, "cycle-record")
    record["closed"] = "2000-01-01T00:00:00Z"
    write_record(path, record, cap=CYCLE_CAP, schema="cycle-record")


def story_file(root, ident: str) -> Path:
    """The artifact file of one story id, wherever the registry's epic
    directory holds it."""
    hits = list((Path(root) / ".factory" / "stories").rglob(f"{ident}.md"))
    if not hits:
        raise AssertionError(f"no story file for {ident}")
    return hits[0]


def _install_refusal_hook(bare, state_dir) -> Path:
    log = Path(state_dir) / "push-log.txt"
    hook = Path(bare) / "hooks" / "update"
    hook.write_text(
        "#!/bin/sh\n"
        f"echo \"$1 $2 $3\" >> {log}\n"
        'if [ -f "$(dirname "$0")/REFUSE" ]; then\n'
        '    echo "$1" | grep -q "$(cat "$(dirname "$0")/REFUSE")" && exit 1\n'
        "fi\n"
        "exit 0\n",
        encoding="utf-8",
    )
    hook.chmod(0o755)
    (Path(bare) / "hooks" / "REFUSE").unlink(missing_ok=True)
    return log


def set_refusal(bare, needle: str) -> None:
    """Make the hook refuse every ref whose name holds ``needle``."""
    (Path(bare) / "hooks" / "REFUSE").write_text(needle, encoding="utf-8")


def clear_refusal(bare) -> None:
    (Path(bare) / "hooks" / "REFUSE").unlink(missing_ok=True)


def push_log(state_dir) -> list:
    path = Path(state_dir) / "push-log.txt"
    if not path.is_file():
        return []
    return [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def remote_has(bare, ref: str) -> bool:
    done = subprocess.run(
        ["git", "ls-remote", "--exit-code", "--heads", str(bare), ref],
        capture_output=True, text=True,
    )
    return done.returncode == 0


def remote_head_of(bare, ref: str) -> str:
    done = subprocess.run(
        ["git", "ls-remote", "--heads", str(bare), ref],
        capture_output=True, text=True, check=True,
    )
    return done.stdout.split()[0] if done.stdout.strip() else ""


# ------------------------------------------------- the stand-ins of the seams ---


def rebuilt_with(monkeypatch, *, blocking, problems=None, workflow="story"):
    """Stand in verdicts.rebuilt for the wave and verify sources (N4): the
    one attribute of the real module, the rest of it real."""
    from vsdd.state import verdicts

    pristine = getattr(verdicts.rebuilt, "_pristine", None) or verdicts.rebuilt

    def rebuilt(project, subject, *, workflow=workflow):
        return {
            "verdict": {
                "perimeter": workflow, "subject": subject, "head": "0" * 40, "passes": 1,
                "outcome": "failed", "reason": "opened", "rounds_used": 1,
                "blocking": list(blocking), "advisory": [], "deferred": [],
                "dismissed": [], "coverage_missing": [],
            },
            "loops": [], "skipped": [], "chain": False, "passes_used": 1,
            "walled": [], "problems": list(problems or ()),
        }

    rebuilt._pristine = pristine
    monkeypatch.setattr(verdicts, "rebuilt", rebuilt)


def sweep_data_with(monkeypatch, entries):
    """Stand in N9's ``sweep_data`` on the seam newfix reads
    (``newfix._sweep_data``), built to the promise's shape: each entry
    ``{sweep, findings, fixable, run, sha, truncated}``."""
    from vsdd.delivery import newfix

    def sweep_data(project, run):
        return [dict(one) for one in entries]

    monkeypatch.setattr(newfix, "_sweep_data", lambda: sweep_data)


FINDING = dict(fx.FINDING)


def finding(key: str, *, owner: str = "implementer", severity: str = "high",
            category: str = "code", expected: str = "") -> dict:
    return {
        "key": key, "title": f"the defect {key}", "severity": severity,
        "category": category, "scope": "unit", "owner": owner,
        "location": {"path": "src/module.py", "line_start": 1, "line_end": 2},
        "spec_ref": "BC-1.00.001", "repro": "", "observed": "o",
        "expected": expected or f"the proof of {key} passes",
    }


# ------------------------------------------------------------- new-fix runs ---


def make_run(root, *, workflow: str, subject: str = "", cycle: str = CYCLE,
             session: str = story_progress.SESSION, scope: str = "") -> str:
    """A live run of one workflow that holds its lock, as the survey's one
    call joins them (``locks.run_begin``)."""
    from vsdd.state import locks

    begun = locks.run_begin(root, scope=scope or locks.lock_scope(root), workflow=workflow,
                            subject=subject, session=session, cycle=cycle)
    if not begun.get("ok"):
        raise AssertionError(f"run_begin did not take the lock: {begun}")
    run = begun.get("run")
    return str(run["id"] if isinstance(run, dict) else run)


def store_sweep_step(root, run: str, name: str, sweep: str, findings: list,
                     fixable: list, *, status: str = "done") -> dict:
    """One maintain sweep step record whose data is a ``sweep-data`` object,
    through ``store_step`` (ORDER.md rule 5)."""
    from vsdd.state import store_step

    result = {
        "step": {"run": run, "workflow": "maintain", "name": name, "subject": "",
                 "attempt": 1, "method": "sweep", "loop": 1, "pass": 1},
        "status": status,
        "summary": "s",
        "head": "0" * 40,
        "data": {"sweep": sweep, "findings": list(findings), "fixable": list(fixable)},
    }
    return store_step(root, result, "vsdd-factory:clerk", result["head"])
