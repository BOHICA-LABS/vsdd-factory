"""The project builder the flags-core tests start from (plan flags-core 2,
"Test support"): a record's and a story's text, one delivered story, and the
launcher as a child. No fixture file: everything is written into the scratch
project the test made with :func:`tests.unit.state_fixtures.make_project`.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from .state_fixtures import CYCLE, make_project as _make_project

BIN = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "bin" / "vsdd"

#: One flag record's text: the key is its stem's path (plan D5), the fields
#: the row's frontmatter types.
TEXT_RECORD = (
    "---\nid: \"{key}\"\ntitle: {title}\nstatus: active\ntype: boolean\n"
    "default: \"false\"\norigin: {origin}\nstory: \"{story}\"\nlifetime: temporary\n"
    "remove_when: \"after:{story}\"\n---\n\nWhat the flag controls.\n"
)

#: One story's text, with the four keys of package F1.
TEXT_STORY = (
    "---\nid: \"{sid}\"\ntitle: Story\nstatus: draft\ncycle: c1\nkind: feature\n"
    "priority: P0\ncriticality: high\ncontracts: []\nflag: {flag}\n"
    "flag_change: \"{flag_change}\"\n"
    "---\n\n## Acceptance criteria\n\n### AC-1 ()\n\nIt holds.\n"
)

#: A tidy key every reader agrees on.
KEY = "checkout-v2"


def make_project(tmp_path, *, remote: bool = False) -> Path:
    """A scratch project with one open cycle, as every record store test."""
    return _make_project(tmp_path, remote=remote)


def write_record(root: Path, key: str = KEY, *, origin: str = "new", story: str = "S-7.01",
                 title: str = "New checkout") -> str:
    """Plant one flag record at its stem; the project-relative path."""
    from vsdd.state.artifacts import percent_stem

    rel = f".factory/stories/flags/{percent_stem(key)}.md"
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        TEXT_RECORD.format(key=key, title=title, origin=origin, story=story), encoding="utf-8"
    )
    return rel


def write_story(root: Path, sid: str = "S-7.01", *, flag: str = KEY,
                flag_change: str = "") -> str:
    """Plant one story naming ``flag``; the project-relative path."""
    rel = f".factory/stories/E-7/{sid}.md"
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        TEXT_STORY.format(sid=sid, flag=flag, flag_change=flag_change), encoding="utf-8"
    )
    return rel


def deliver(root: Path, story: str, cycle: str = CYCLE) -> dict:
    """Close the story's delivery the way the tool records it: a closure
    record with ``delivery.merged_sha`` (the fact ``story_done`` reads)."""
    from vsdd.state.cycles import closure_update

    def mutate(record: dict) -> None:
        record.setdefault("delivery", {})["merged_sha"] = "0" * 40

    return closure_update(root, cycle, "story", story, mutate)


def vsdd(root: Path, *args: str):
    """One ``bin/vsdd -C <root>`` call as a child, the ordinary use of the
    tool: ``(code, out, err)``."""
    proc = subprocess.run(
        [str(BIN), "-C", str(root), *args],
        capture_output=True,
        text=True,
        timeout=120,
    )
    return proc.returncode, proc.stdout, proc.stderr
