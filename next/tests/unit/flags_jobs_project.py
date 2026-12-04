"""The flags-jobs sample (plan widen/wave-4/flags-jobs.md section 2, "Test
support"): a project with the flag tables on, a delivered story, and a
:class:`vsdd.gates.treejob.Scope` for one gate — the one builder of the
``test_flags_jobs_*`` tests. Built on ``story_ready``,
``flags_story_project.product``, ``wave_project`` and ``flags_project``.

One planted file is ``src/sp ace/é.py`` and one record key is
``Legacy Flag é``, so the odd names are measured as they are.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from . import flags_story_project, story_ready
from .flags_project import KEY as DEFAULT_KEY

#: The key with the odd name the caps and odd-names tests measure.
LEGACY_KEY = "Legacy Flag é"

#: The file with the odd name, planted whole.
ODD_FILE = "src/sp ace/é.py"

ODD_BODY = '''"""A source file with an odd name, read by the odd key."""

from flagwire import enabled


def legacy():
    return enabled("Legacy Flag é")
'''

WIRE_BODY = '''"""A keyed read of the legacy flag."""

from flagwire import enabled


def plain():
    return enabled("checkout_v2")
'''

BYPASS_BODY = '''"""A bypass outside the interface."""

OVERRIDES["legacy_fallback"] = True
'''

MARKER_BODY = '''"""A bypass with the marker on its own line."""

# The door stays open for the launcher:
OVERRIDES["marked_one"] = True

OVERRIDES["unmarked_one"] = True
'''

DEFS_BODY = '''checkout_v2 = "false"
'''

EPIC_DEFS_BODY = '''legacy = "true"
'''

RUNBOOK_BODY = '''# The runbook

## Kill switch

Turn the flag off in the admin panel.

## Verify a rollback

Open the landing page and read the banner.
'''


def tree(tmp_path, *, gate: str = "wave", files=None, records=None, stories=None,
         flags=True, extra_flags=None, no_sources=False) -> "Tree":
    """A root with flags on, a delivered story and a scope for ``gate``.

    ``files`` are planted under the root and committed (a path with a space
    is one); ``records`` are flag records, key to frontmatter overrides;
    ``stories`` are story ids whose delivery closure is written, making the
    flags they own live. ``flags`` off gives the off world. ``no_sources``
    plants nothing: a tree with no tracked source file, for 5.1's first row.
    """
    tmp = Path(tmp_path)
    root = story_ready.make_project(tmp, product=flags_story_project.product)
    _set_commands(root)
    if flags:
        write_tables(root, extra=extra_flags or {})
    planted = {} if no_sources else {
        ODD_FILE: ODD_BODY, "src/plain.py": WIRE_BODY,
        "lib/bypass.py": BYPASS_BODY, "defs/flags.toml": DEFS_BODY,
        "docs/runbook.md": RUNBOOK_BODY}
    planted.update(files or {})
    head = commit_files(root, planted)
    delivered = []
    for story in (stories if stories is not None else ["S-9.01"]):
        deliver(root, story)
        delivered.append(story)
    for key, frontmatter in (records or {}).items():
        write_record(root, key, **frontmatter)
    scope = make_scope(root, gate=gate, head=head)
    return Tree(root=root, scope=scope, head=head, delivered=delivered,
                planted=planted)


class Tree:
    """What a test measures: the root, the scope, the planted files."""

    def __init__(self, *, root, scope, head, delivered, planted):
        self.root = root
        self.scope = scope
        self.head = head
        self.delivered = delivered
        self.planted = planted

    def commit(self, files: dict) -> str:
        head = commit_files(self.root, files)
        self.scope.head = head
        self.head = head
        return head

    def reload(self, gate: str = "") -> None:
        self.scope = make_scope(self.root, gate=gate or self.scope.gate,
                                head=self.head)


def _set_commands(root) -> None:
    from ._repo import set_keys

    set_keys(root, "commands", build="", lint="", ui_check="", docs_check="",
             format_check="")


def write_tables(root, *, extra: dict | None = None) -> None:
    """The ``[flags]`` tables, on, with patterns that match the planted
    files: the read of the interface, the bypass, the definitions."""
    from ._repo import set_keys

    set_keys(
        root,
        "paths",
        source=["tally/**", "tools/**", "src/**", "lib/**"],
        tests=["tests/**"],
    )
    set_keys(
        root,
        "flags",
        enabled=True,
        key_env=["TALLY_SOURCE_KEY"],
        key_patterns=[r"TALLY_[A-Z_]+"],
        override_env=flags_story_project.OVERRIDE_ENV,
    )
    approved = {
        "enabled": True,
        "decision": "ADR-001",
        "source": "named",
        "standard": "none",
        "interface": ["src/**"],
        "read_patterns": [r'enabled(?:\("(?P<key>[^"]+)"|_int\(\d+\))'],
        "bypass_patterns": [r'OVERRIDES\[(?P<key>[^]]+)\]'],
        "test_patterns": [r"flag_(?:on|off|default)_(?P<key>[a-z0-9_]+)"],
        "definitions": ["defs/flags.toml"],
        "definition_patterns": [r"(?P<key>[A-Za-z0-9_]+) *= *(?P<value>.+)"],
        "runbook": "docs/runbook.md",
        "removal": "human",
    }
    approved.update(extra or {})
    _set_approved(root, approved)


def _set_approved(root, approved: dict) -> None:
    import json

    from vsdd.project import CONFIG_NAME

    path = Path(root) / ".factory" / CONFIG_NAME
    text = path.read_text(encoding="utf-8")
    lines = ["[flags.approved]"]
    for key, value in approved.items():
        lines.append(f"{key} = {json.dumps(value)}")
    path.write_text(text + "\n" + "\n".join(lines) + "\n", encoding="utf-8")


def write_record(root, key: str = DEFAULT_KEY, **frontmatter) -> str:
    """The flag record ``key`` with any frontmatter the row types: the
    fields the tests give win over the template's. Answers the path."""
    from vsdd.state.artifacts import percent_stem

    fields = {
        "id": f'"{key}"',
        "title": f'"Flag {key}"',
        "status": "active",
        "type": "boolean",
        "default": '"false"',
        "origin": '"new"',
        "story": '"S-9.01"',
        "lifetime": "temporary",
    }
    fields.update(frontmatter)
    lines = ["---"]
    for name, value in fields.items():
        text = str(value)
        if not (text.startswith('"') or text.startswith("'")):
            text = f'"{text}"'
        lines.append(f"{name}: {text}")
    lines += ["---", "", f"# {key}", "", "What the flag controls.", ""]
    rel = f".factory/stories/flags/{percent_stem(key)}.md"
    path = Path(root) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return rel


def deliver(root, story: str = "S-9.01", cycle: str = "c-1") -> dict:
    """The story's delivery closure: the fact ``RC.state`` reads."""
    from . import flags_project

    return flags_project.deliver(root, story, cycle=cycle)


def close_cycle(root, cycle: str = "c-1", version: str = "1.2.0") -> dict:
    """Close a cycle with a version: the fact ``story_released`` reads (D6)."""
    from vsdd.state.cycles import cycle_close

    return cycle_close(root, cycle, version=version)


def _standin_remove_when(text: str) -> tuple:
    from vsdd.state.artifacts import ArtifactError

    for mark, kind in (("date:", "date"), ("after:", "after")):
        if text.startswith(mark):
            value = text[len(mark):].strip()
            if value:
                return kind, value
    raise ArtifactError(f"unreadable remove_when: {text!r}")


def _standin_required_empty(config, keys) -> list:
    """The promised form: ``required_empty(config, keys) -> list[str]``, the
    empty keys in the order given (WR-flags-jobs-C1-1)."""
    from vsdd.flags import settings as ST, story_checks as SCK

    return [key for key in keys
            if not ST.value(SCK._flags_data(config), key)]


@pytest.fixture
def pc_standin(monkeypatch):
    """The module flags-plan promises (wave-4 ORDER.md 6.4), written once
    for every test file of this unit (WR-flags-jobs-14): ``remove_when``
    and ``required_empty`` from their promised forms. ``OWED AT THE
    MEETING WITH flags-plan``: a short round removes the stand-in when
    ``vsdd/flags/plan_checks.py`` is on the tree."""
    import sys
    import types

    from vsdd.state.artifacts import ArtifactError

    module = types.ModuleType("vsdd.flags.plan_checks")
    module.remove_when = _standin_remove_when
    module.required_empty = _standin_required_empty
    module.ArtifactError = ArtifactError
    monkeypatch.setitem(sys.modules, "vsdd.flags.plan_checks", module)
    return module


def commit_files(root, files: dict) -> str:
    """Plant ``files`` under the root, commit them, and answer the head."""
    for name, body in files.items():
        path = Path(root) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "-c", "user.email=t@x", "-c", "user.name=t", "commit", "-m", "planted")
    return _git(root, "rev-parse", "HEAD").strip()


def make_scope(root, *, gate: str = "wave", head: str = "", key: str = "flagsjobs00"):
    """A :class:`treejob.Scope` for ``gate`` over the root at ``head``, the
    subject and cycle each gate's job really gives it."""
    from vsdd.config import load
    from vsdd.gates.treejob import Scope

    root = Path(root)
    if not head:
        head = _git(root, "rev-parse", "HEAD").strip()
    subject = {"wave": "W-01", "release": "c-1", "sweep": "sweep"}.get(gate, gate)
    return Scope(
        root=root,
        gate=gate,
        subject=subject,
        cycle="c-1" if gate in ("wave", "release") else "",
        base=head,
        head=head,
        tree=root,
        config=load(root / ".factory" / "factory.toml"),
        stories=[],
        key=key,
    )


def _git(tree, *args) -> str:
    done = subprocess.run(["git", *args], cwd=tree, capture_output=True, text=True)
    if done.returncode != 0:
        raise AssertionError(f"git {args} failed: {done.stderr}")
    return done.stdout
