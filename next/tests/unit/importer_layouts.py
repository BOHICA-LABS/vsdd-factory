"""Test support for the importer and its consumers (plan 3.6).

Eight layouts in the shapes of the real pre-1.0 projects (Q3: directory and
key names only; nothing real is committed). ``LEGACY`` builds each as
``{path: text}``; ``EXPECTED`` is the hand-written expectation of
``build_plan`` per layout; :func:`legacy_project` materialises a layout as
a mounted state branch; :func:`run_import` runs the real command. No
fixture file: a layout is a table in code.
"""

from __future__ import annotations

import json
from pathlib import Path

from vsdd.cli import dispatch
from vsdd.state.gitrun import git as run_git
from vsdd.state.gitrun import git

__all__ = ["EXPECTED", "LAYOUTS", "LAYOUT_NAMES", "legacy_project", "run_import"]

_NOW = "2026-11-29T10:00:00"


def _contract_body(title, extra_sections=""):
    sections = [
        "## Description", "does things",
        "## Preconditions", "- signed in",
        "## Postconditions", "- session exists",
        "## Invariants", "- one session",
        "## Edge Cases", "- expired token",
        "## Canonical Test Vectors", "- vector-1",
    ]
    if extra_sections:
        sections += ["", extra_sections]
    return "\n".join(["", f"# {title}", ""] + sections) + "\n"


def _old_contract(ident, title, *, status="active", capability="CAP-001"):
    return (
        "---\n"
        f"id: {ident}\n"
        f"title: {title}\n"
        f"status: {status}\n"
        "subsystem: SS-01\n"
        f"capability: {capability}\n"
        "---\n" + _contract_body(title)
    )


def _story(ident, title, *, status="in-progress", epic="2", contracts=(), body=None):
    lines = ["document_type: story", f"story_id: {ident}", f"status: {status}"]
    if contracts:
        lines.append("behavioral_contracts: [" + ", ".join(contracts) + "]")
    text = body or (f"\n# Story {ident}: {title}\n\n## Acceptance Criteria\n\n- works\n")
    return "---\n" + "\n".join(lines) + "\n---\n" + text


def _vp(ident, title, *, lock="", status="draft", method="kani"):
    lines = [f"id: {ident}", f"title: {title}", f"status: {status}",
             "bcs: [BC-1.02.003]", f"proof_method: {method}"]
    if lock:
        lines.append(f"verification_lock: {lock}")
    return "---\n" + "\n".join(lines) + "\n---\n\n# " + title + "\n\n## Statement\n\nholds\n"


_REGISTER = (
    "# technical debt\n"
    "\n## Debt Items\n\n"
    "| ID | Title | Severity | Source |\n|---|---|---|---|\n"
    "| TD-1 | slow io | high | profiling |\n"
    "| TD-2 | old lint | low | review |\n"
    "\n## Resolution History\n\n| Closed |\n|---|\n| TD-2 |\n"
)

_SKELETON = {
    "STATE.md": "# pre-1.0 state\n",
    "specs/product-brief.md": "---\ntitle: the brief\n---\n# Product brief\n",
    "specs/prd.md": "---\ntitle: the prd\n---\n# Requirements\n\n## Behavioral Contracts Index\n\n- BC-1.02.003\n",
    "specs/architecture.md": "---\ntitle: architecture\n---\n# Architecture\n",
    "specs/architecture/SS-01.md": "---\nid: SS-01\ntitle: Core\nstatus: active\n---\n# Core\n",
    "specs/behavioral-contracts/auth/BC-1.02.003.md": _old_contract("BC-1.02.003", "Login"),
    "specs/architecture/decisions/ADR-001.md": (
        "---\nid: ADR-001\ntitle: Tokens\nstatus: Accepted\n---\n# ADR-001: Tokens\n"
    ),
    "specs/verification-properties/VP-001.md": _vp("VP-001", "tokens rotate", lock="true"),
    "specs/verification-properties/VP-002.md": _vp("VP-002", "sessions bind", status="withdrawn"),
    "stories/E-2/S-2.01.md": _story("S-2.01", "fast login", contracts=["BC-1.02.003"]),
    "stories/E-2/S-AUTH-9.md": _story("S-AUTH-9", "odd id", contracts=["BC-1.02.003"]),
    "tech-debt-register.md": _REGISTER,
    "misc/notes.md": "# notes\n",
    "stories/E-2/INDEX.md": "# index\n",
    "old-logs/2026-08.txt": "burst log\n",
}

_SUBSYSTEM_DIRS = {
    "STATE.md": "# pre-1.0\n",
    "specs/architecture/SS-01.md": "---\nid: SS-01\ntitle: Core\n---\n# Core\n",
    "specs/architecture/SS-02.md": "---\nid: SS-02\ntitle: Edge\n---\n# Edge\n",
    "specs/behavioral-contracts/core/BC-1.02.003.md": _old_contract("BC-1.02.003", "Core login"),
    "specs/behavioral-contracts/edge/BC-2.01.001.md": (
        "---\nid: BC-2.01.001\ntitle: Edge login\nstatus: draft\nsubsystem: SS-02\ncapability: CAP-001\n---\n"
        + _contract_body("Edge login")
    ),
}

_PLANNING_ONLY = {
    "STATE.md": "# planning only\n",
    "specs/product-brief.md": "---\ntitle: the brief\n---\n# Brief\n",
    "specs/prd.md": "---\ntitle: the prd\n---\n# Requirements\n",
    "specs/prd-supplements/nfr-catalog.md": "---\ntitle: nfrs\n---\n# NFRs\n",
    "specs/prd-supplements/error-taxonomy.md": "---\ntitle: errors\n---\n# Errors\n",
    "specs/prd-supplements/interface-definitions.md": "---\ntitle: interfaces\n---\n# Interfaces\n",
    "specs/domain-spec/entities.md": "---\ntitle: entities\n---\n# Entities\n",
}

_PHASES = {
    "STATE.md": "# phases\n",
    "phase-0-ingestion/overview.md": "---\ntitle: ingestion\n---\n# Ingestion\n",
    "phase-0-ingestion/deep/notes.md": "---\ntitle: deep notes\n---\n# Notes\n",
    "phase-0-ingesting/deep/notes.md": "---\ntitle: deep notes\n---\n# Notes\n",
    "semport/legacy-http/client.md": "---\ntitle: http client\n---\n# Client\n",
    "design-system/buttons.md": "# buttons\n",
    "design-system/colors.json": '{"blue": "#00f"}\n',
}

_FLAT_SLUGS = {
    "STATE.md": "# flat\n",
    "specs/architecture/SS-01.md": "---\nid: SS-01\ntitle: Core\n---\n# Core\n",
    "specs/behavioral-contracts/BC-1.02.003-login-flow.md": _old_contract("BC-1.02.003", "Login"),
    "specs/behavioral-contracts/BC-2.03.007-hardening.md": (
        "---\nid: BC-2.03.007\ntitle: Hardening\nstatus: deprecated\nsubsystem: SS-01\ncapability: CAP-001\n---\n"
        + _contract_body("Hardening")
    ),
}

_UPPER_VP = {
    "STATE.md": "# upper\n",
    "specs/architecture/SS-01.md": "---\nid: SS-01\ntitle: Core\n---\n# Core\n",
    "specs/verification-properties/vp-004.md": _vp("VP-004", "lowercase stem", lock="true"),
    "specs/verification-properties/VP-005.md": _vp("VP-005", "proptest", method="proptest"),
}

_OVER_BYTES = 9000
_LARGE_CONTRACT = (
    "---\nid: BC-1.02.003\ntitle: Large\nstatus: active\nsubsystem: SS-01\ncapability: CAP-001\n---\n"
    "# Large\n\n## Description\n\n" + ("lorem ipsum dolor\n" * 900)[:_OVER_BYTES] +
    "\n## Preconditions\n- a\n\n## Postconditions\n- b\n\n## Invariants\n- c\n\n"
    "## Edge Cases\n- d\n\n## Canonical Test Vectors\n- e\n"
)
_LARGE = {
    "STATE.md": "# large\n",
    "specs/architecture/SS-01.md": "---\nid: SS-01\ntitle: Core\n---\n# Core\n",
    "specs/behavioral-contracts/big/BC-1.02.003.md": _LARGE_CONTRACT,
    "specs/behavioral-contracts/big/BC-1.02.004-big title é.md": (
        _old_contract("BC-1.02.004", "Big é").replace("cap 8 000", "")
    ),
    "stories/E-7/S-7.01.md": _story("S-7.01", "large story", contracts=["BC-1.02.003"]),
}

_IN_FLIGHT = {
    "STATE.md": "# in flight\n",
    "specs/architecture/SS-01.md": "---\nid: SS-01\ntitle: Core\n---\n# Core\n",
    "stories/E-3/epic.md": "---\ndocument_type: epic\nid: E-3\nepic_id: E-3\ntitle: Checkout\ncycle: old-cycle\nstatus: open\n---\n# E-3: Checkout\n",
    "stories/E-3/S-3.01.md": _story("S-3.01", "cart", status="merged", contracts=["BC-1.02.003"]),
    "stories/E-3/S-3.02.md": _story("S-3.02", "pay", contracts=["BC-1.02.003"]),
    "holdout-scenarios/HS-004.md": (
        "---\nid: HS-004\ntitle: cart empty\nstatus: active\nbehavioral_contracts: [BC-1.02.003]\n---\n# HS-004: cart empty\n"
    ),
    "holdout-scenarios/wave-scenarios/HS-009.md": (
        "---\ntitle: wave nine\nbehavioral_contracts: [BC-1.02.003]\n---\n# wave nine\n"
    ),
    "research/2026-08-14-caching.md": "---\ntitle: caching\nkind: technical\n---\n# Caching\n",
    "specs/research/knowledges-queues.md": "---\ntitle: queues\ndate: 2026-09-01\n---\n# Queues\n",
    "research/undated.md": "---\ntitle: undated\n---\n# Undated\n",
}

LAYOUT_NAMES = (
    "skeleton", "subsystem-dirs", "planning-only", "phases",
    "flat-slugs", "upper-vp", "large", "in-flight",
)

_LAYOUTS = {
    "skeleton": _SKELETON,
    "subsystem-dirs": _SUBSYSTEM_DIRS,
    "planning-only": _PLANNING_ONLY,
    "phases": _PHASES,
    "flat-slugs": _FLAT_SLUGS,
    "upper-vp": _UPPER_VP,
    "large": _LARGE,
    "in-flight": _IN_FLIGHT,
}


#: All eight layouts as a mapping: {name: {path: text}} (plan 3.6,
#: WR-importer-3: the promised mapping, not a function).
LAYOUTS = {name: dict(paths) for name, paths in _LAYOUTS.items()}


#: The hand-written expectation per layout: the new paths'ids and statuses,
#: the identity lists, the leftovers. Pinned by P1 (plan 7).
EXPECTED = {
    "skeleton": {
        "paths": [
            ".factory/deferred/td-1.md",
            ".factory/specs/architecture/SS-01.md",
            ".factory/specs/architecture/decisions/ADR-001.md",
            ".factory/specs/architecture/properties/VP-001.md",
            ".factory/specs/architecture/properties/VP-002.md",
            ".factory/specs/product/brief.md",
            ".factory/specs/architecture/overview.md",
            ".factory/specs/product/contracts/1.02/BC-1.02.003.md",
            ".factory/specs/product/prd.md",
            ".factory/stories/E-2/S-2.01.md",
            ".factory/stories/E-3/S-3.01.md",
        ],
        "accepted": ["ADR-001"],
        "proven": ["VP-001"],
        "contracts": ["BC-1.02.003"],
        # D6: no epic_id names an epic, so the story numbers into the first
        # epic above all in use; the old directory E-2 decides nothing
        # (WR-importer-7: the D6 directory rule is dropped).
        "renamed": [{"old": "S-AUTH-9", "new": "S-3.01"}],
        "left_out": [],
        "not_imported": ["STATE.md", "misc/notes.md", "old-logs/2026-08.txt",
                         "stories/E-2/INDEX.md", "tech-debt-register.md"],
    },
    "subsystem-dirs": {
        "paths": [
            ".factory/specs/architecture/SS-01.md",
            ".factory/specs/architecture/SS-02.md",
            ".factory/specs/product/contracts/1.02/BC-1.02.003.md",
            ".factory/specs/product/contracts/2.01/BC-2.01.001.md",
        ],
        "contracts": ["BC-1.02.003", "BC-2.01.001"],
        "left_out": [],
    },
    "planning-only": {
        "paths": [
            ".factory/specs/product/brief.md",
            ".factory/specs/product/domain/entities.md",
            ".factory/specs/product/prd.md",
            ".factory/specs/product/supplements/errors.md",
            ".factory/specs/product/supplements/interfaces.md",
            ".factory/specs/product/supplements/nfr.md",
        ],
        "left_out": [],
    },
    "phases": {
        "paths": [
            ".factory/analysis/codebase/notes.md",
            ".factory/analysis/codebase/overview.md",
            ".factory/analysis/legacy-http/client.md",
            ".factory/specs/ux/design-system/buttons.md",
            ".factory/specs/ux/design-system/colors.json",
        ],
        "left_out": [],
    },
    "flat-slugs": {
        "paths": [
            ".factory/specs/architecture/SS-01.md",
            ".factory/specs/product/contracts/1.02/BC-1.02.003.md",
            ".factory/specs/product/contracts/2.03/BC-2.03.007.md",
        ],
        "contracts": ["BC-1.02.003"],
        "left_out": [],
    },
    "upper-vp": {
        "paths": [
            ".factory/specs/architecture/SS-01.md",
            ".factory/specs/architecture/properties/VP-004.md",
            ".factory/specs/architecture/properties/VP-005.md",
        ],
        "proven": ["VP-004"],
        "left_out": [],
    },
    "large": {
        "paths": [
            ".factory/specs/architecture/SS-01.md",
            ".factory/specs/product/contracts/1.02/BC-1.02.003.md",
            ".factory/specs/product/contracts/1.02/BC-1.02.004.md",
            ".factory/stories/E-7/S-7.01.md",
        ],
        "waived": [".factory/specs/product/contracts/1.02/BC-1.02.003.md"],
        "left_out": [],
    },
    "in-flight": {
        "paths": [
            ".factory/specs/architecture/SS-01.md",
            ".factory/holdout/HS-004.md",
            ".factory/holdout/HS-001.md",
            ".factory/research/2026-08-14-caching.md",
            ".factory/research/2026-09-01-knowledges-queues.md",
            ".factory/stories/E-3/epic.md",
            ".factory/stories/E-3/S-3.01.md",
            ".factory/stories/E-3/S-3.02.md",
        ],
        "done": ["S-3.01"],
        "requests": 1,
        "left_out": ["research/undated.md"],
    },
}


def legacy_project(tmp_path, layout: str = "skeleton", *, worktrees=(), dirty=()) -> Path:
    """A scratch repository whose state branch holds ``layout``, mounted at
    ``<root>/.factory``; optional story worktrees, clean or dirty."""
    root = Path(tmp_path) / "legacy"
    root.mkdir(parents=True)
    import subprocess

    subprocess.run(["git", "init", "-q", "-b", "develop", str(root)], check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "factory@example.test"], cwd=root, check=True,
                   capture_output=True)
    subprocess.run(["git", "config", "user.name", "Factory Test"], cwd=root, check=True,
                   capture_output=True)
    (root / "README.md").write_text("# scratch\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-qm", "initial"], cwd=root, check=True, capture_output=True)

    import tempfile

    with tempfile.TemporaryDirectory(prefix="vsdd-layout-") as scratch:
        env = {"GIT_INDEX_FILE": str(Path(scratch) / "index")}
        run_git(root, "read-tree", "--empty", env={**env})
        for name, text in sorted(_LAYOUTS[layout].items()):
            sha = git(root, "hash-object", "-w", "--stdin", input=text)
            run_git(root, "update-index", "--add", "--cacheinfo",
                    f"100644,{sha},{name}", env={**env})
        tree = run_git(root, "write-tree", env={**env})
    commit = git(root, "commit-tree", tree, "--no-gpg-sign", "-m", "vsdd test: legacy state")
    git(root, "update-ref", "refs/heads/factory-artifacts", commit, "")
    git(root, "worktree", "add", str(root / ".factory"), "factory-artifacts")

    for name in worktrees:
        path = root / ".worktrees" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        branch = "story/" + name.replace(" ", "-")
        git(root, "worktree", "add", "-b", branch, str(path), "develop")
        (path / "started.md").write_text("# begun\n", encoding="utf-8")
        git(path, "add", "-A")
        git(path, "commit", "-qm", "begin")
        if name in dirty:
            (path / "dirty.md").write_text("uncommitted\n", encoding="utf-8")
    return root


def run_import(root, *args, tty=True, environ_extra=None) -> tuple[int, dict]:
    """The real command in process; returns (exit code, the JSON object).

    ``--json`` is added unless the caller gave it (WR-importer-3: the
    command's plain output is an indented object whose first line is ``{``,
    which no line-wise parser survives), and stdout is read as one
    document."""
    import io

    words = list(args)
    if not any(word == "--json" for word in words):
        words.append("--json")
    out, err = io.StringIO(), io.StringIO()
    environ = {"HOME": str(root.parent)}
    if environ_extra:
        environ.update(environ_extra)
    code = dispatch.main(
        ["-C", str(root), "import", *words],
        stdout=out, stderr=err, stdin_tty=tty,
        environ=environ,
    )
    data = {}
    if out.getvalue().strip():
        try:
            data = json.loads(out.getvalue())
        except json.JSONDecodeError:
            data = {}
    if code == 2 and not data:
        data = {"error": err.getvalue()}
    return code, data
