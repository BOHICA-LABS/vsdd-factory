"""Walled findings: the store keeps them, the public verdict hides them, a
waiver may name a walled key, and the key hashes as UTF-8 (plan widen wave-2
verdicts-rest.md 3.3, row 5; 5.1)."""

from __future__ import annotations

import hashlib
import subprocess

from vsdd.state import runs, verdicts

from . import story_ready, verdicts_rest_fixtures as support

SUBJECT = "S-9.01"

WALLED = {
    "key": "holdout/HS-001.md#3: two readings",
    "title": "Ambiguous clause",
    "severity": "high",
    "category": "code",
    "scope": "unit",
    "owner": "product-owner",
    "location": {"path": ".factory/holdout/HS-001.md", "line_start": 3, "line_end": 4},
    "spec_ref": "BC-1.00.001",
    "repro": "vsdd gate wave",
    "observed": "Two readings.",
    "expected": "One.",
}
PLAIN = {
    "key": "code:n", "title": "t", "severity": "low", "category": "code",
    "scope": "unit", "owner": "implementer",
    "location": {"path": "src/module.py", "line_start": 1, "line_end": 2},
    "spec_ref": "BC-1.00.001", "repro": "", "observed": "o", "expected": "e",
}


def _git(root, *args: str) -> str:
    proc = subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True)
    return proc.stdout.strip()


def _commit(tree, message="work"):
    (tree / "work.txt").write_text(f"{message}\n", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", message)
    return _git(tree, "rev-parse", "HEAD")


def _ready(tmp_path):
    root = story_ready.make_project(tmp_path)
    base = _git(root, "rev-parse", "develop")
    tree = root / ".worktrees" / SUBJECT
    subprocess.run(
        ["git", "-C", str(root), "worktree", "add", "-b", f"story/{SUBJECT}", str(tree), base],
        check=True, capture_output=True,
    )
    run = runs.run_open(root, workflow="story", cycle="c-1", session="sess", subject=SUBJECT)
    return root, tree, run["id"]


def test_store(tmp_path):
    """Row 5: ``store_step`` takes a walled finding whole — the scenario
    reviewer's, and one located under the wall — where the base refused
    ``walled_not_built``."""
    root, tree, run = _ready(tmp_path)
    head = _commit(tree)
    stored = support.store_pass(
        root, run, head, SUBJECT, method="review-story-diff",
        agent_type="vsdd-factory:scenario-reviewer", findings=[dict(WALLED)],
    )
    assert stored["data"]["findings"] == [WALLED]
    located = support.store_pass(
        root, run, head, SUBJECT, name="review-a-l1-p2", pass_=2,
        findings=[dict(WALLED, key="located", location={"path": "holdout/x.md"})],
    )
    assert located["data"]["findings"][0]["location"]["path"] == "holdout/x.md"
    rebuilt = verdicts.rebuilt(root, SUBJECT)
    assert set(rebuilt["walled"]) == {"holdout/HS-001.md#3: two readings", "located"}


def test_hidden(tmp_path):
    """The public verdict replaces each walled finding with its walled key,
    severity and the mark; the tool's verdict keeps the full form."""
    root, tree, run = _ready(tmp_path)
    head = _commit(tree)
    support.store_pass(root, run, head, SUBJECT, findings=[dict(WALLED), dict(PLAIN)])
    public = verdicts.public_verdict(root, SUBJECT)
    digest = hashlib.sha256(WALLED["key"].encode("utf-8")).hexdigest()[:12]
    assert public["blocking"] == [{"key": f"walled:{digest}", "severity": "high", "walled": True}]
    assert public["advisory"] == [PLAIN]
    full = verdicts.verdict(root, SUBJECT)
    assert WALLED in full["blocking"]


def test_waiver(tmp_path):
    """A waiver may name a walled key, and keys sharing one are waived
    together: the expanded waived list frees the finding (R1)."""
    root, tree, run = _ready(tmp_path)
    head = _commit(tree)
    support.store_pass(
        root, run, head, SUBJECT, method="review-story-diff",
        agent_type="vsdd-factory:adversary", findings=[dict(WALLED)],
    )
    waived = [verdicts.walled_key(WALLED["key"])]
    rebuilt = verdicts.rebuild(
        verdicts._records(root, SUBJECT), subject=SUBJECT, cap=3, waived=waived,
        acs=["AC-1"], changed=lambda a, b: None,
    )
    assert rebuilt["verdict"]["outcome"] == "converged"
    assert [entry["key"] for entry in rebuilt["verdict"]["advisory"]] == [WALLED["key"]]


def test_key_utf8(tmp_path):
    """A finding key with a non-ASCII character hashes as UTF-8 (5.1)."""
    key = "holdout/HS-é.md#1: clé"
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()[:12]
    assert verdicts.walled_key(key) == f"walled:{digest}"
    assert verdicts.is_walled("vsdd-factory:scenario-reviewer", {"key": key}) is True
    assert (
        verdicts.is_walled(
            "vsdd-factory:implementer", {"key": key, "location": {"path": ".factory/holdout/x"}}
        )
        is True
    )
    assert (
        verdicts.is_walled(
            "vsdd-factory:implementer", {"key": key, "location": {"path": "src/x.py"}}
        )
        is False
    )
    assert verdicts.is_walled("vsdd-factory:implementer", {"key": ""}) is False
