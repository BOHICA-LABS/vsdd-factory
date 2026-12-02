"""The breaks table is honest (plan team-sync 3.8, finding WR-team-sync-12).

Every entry of ``team_sync_breaks.json`` names a file that exists, an old
text that stands in it exactly once and differs from the break's new text,
and pytest ids that name collected tests — so a later change of the code
that moves a guarded line fails here until the break is written again.
The breaks themselves are measured by the orchestrating session's tool
(``run_breaks.py``), never by this test.

The second half (finding WR-team-sync-r3-C1-1, as the orchestrating session
ruled): ``GUARDED`` is a hand list — the lines that a finding, the plan's
1.4 or the plan's 5.3 names — and the table must name each of them, so a
change of a guarded line fails here until the break is written again. The
list claims that and no more: no 'every decision branch', no 'every write'.
What a drawn break outside the list shows is a finding for the close-out,
unless a person's data rests on the line.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
NEXT = ROOT / "next"
TABLE = Path(__file__).resolve().parent / "team_sync_breaks.json"

#: Lines a person's data rests on, per file, that some entry must guard:
#: each fragment stands in the file and is part of some entry's ``old``.
GUARDED: dict[str, tuple[str, ...]] = {
    "next/plugins/vsdd-factory/py/vsdd/state/sync_combine.py": (
        # decide: the branches a finding, 1.4 or 5.3 names
        'if ours[path] == "D" and theirs[path] == "D":',
        "if ours_blob == theirs_blob:",
        'if path == "notes.json":',
        'if class_write_mode(root, path) == "code":',
        '"reason": "merge_conflict"',
        "if _must_parse(root, path) and not _record_parses(merged):",
        'plan.stage[path] = _hash_bytes(root, merged.encode("utf-8", "surrogateescape"))',
        "if in_theirs:",
        "plan.remove.append(path)  # deleted here, untouched on the remote",
        'plan.stage[f"ours:{path}"] = ours_head',
        # the aside entry names the commit it kept (r3-C1-1, ruled)
        '{"path": path, "commit": ours_head, "who": "the remote\'s"}',
        # build: the actions a finding or 5.3 names
        'git(root, "update-index", "--force-remove", "--", path, env=env)',
        "for path in plan.take:",
        'blob = git(root, "rev-parse", f"{source}:{path}")',
        'git(root, "update-index", "--add", "--cacheinfo", f"{mode},{source},{key}", env=env)',
        'git(root, "commit-tree", tree, "-p", theirs_head, "-p", ours_head, "-m", message)',
        # the mode, read in a form git 2.34 has (r3-C2-4)
        'listing = git(root, "ls-tree", "-z", source, "--", path)',
        # _merge_notes: the branches a finding names
        "if not _record_parses(theirs_text) or not _record_parses(ours_text):",
        "if theirs is None or ours is None:",
        "if marker not in theirs_keys and marker not in base_keys:",
        "theirs.append(entry)",
        # the cap cut, NOTES_KEEP read from vsdd.state.notes (r3-C2-1)
        "theirs[:] = theirs[-NOTES_KEEP:]",
    ),
    "next/plugins/vsdd-factory/py/vsdd/state/sync.py": (
        # plan 5.3's destructive actions in the local step
        "_write_aside_files(root, plan, head, listed, aside_entries)",
        "blocked = _blocked_file(root, head, combined)",
        'git(root / ".factory", "merge", "--ff-only", combined)',
        "entry_state, entry_error = _record_entries(root, aside_entries, settled, unknown)",
        # the record writes: _record_entries
        'rec.setdefault("aside", []).extend(',
        'rec.setdefault("settled", []).extend(',
        'rec.setdefault("sync", {})["unknown"] = list(unknown)',
        # the record writes: _record_outcome
        "if remote_head:",
        'sync_view["remote_head"] = remote_head',
        "if unknown_left is not None:",
        'sync_view["unknown"] = list(unknown_left)',
        "if state is not None:",
        'sync_view["state"] = state',
        # the record's at is the answer's own clock read (r4-C1-1)
        'sync_view["at"] = at if at is not None else now()',
        'sync_view["ahead"] = _ahead_count(',
        # the listed head is fetched before D1 reads it (r3-C2-2)
        'f"+refs/heads/{STATE_BRANCH}:refs/remotes/{remote}/{STATE_BRANCH}",',
        # the two record-less refusals and their telling apart (r3-C2-2)
        "        return False\n    return loaded if isinstance(loaded, dict) else False",
        "holds no factory.toml: put it back there, then vsdd sync",
        # the record writes: _settle_unknown
        "if _contains(git, root, commit, listed):",
        "settled.append(",
        "unknown.append(entry if not isinstance(entry, str) else",
        # the one home of the team-use question in the switch row (WR-18)
        "if not team_on(cfg):",
    ),
    "next/plugins/vsdd-factory/py/vsdd/state/commits.py": (
        # hunk H and the T-SOLO join's question (WR-18)
        "if team_on(data):",
        "return team_use(data)",
    ),
    "next/plugins/vsdd-factory/py/vsdd/state/sync_push.py": (
        # the push names the head it was built on (5.3, o:rewound's own
        # break, ruled in WR-team-sync-r3-C1-1)
        'f"--force-with-lease=refs/heads/{branch}:{built_on}",',
    ),
}


def test_every_entry_names_its_line_and_its_test():
    entries = json.loads(TABLE.read_text(encoding="utf-8"))
    assert isinstance(entries, list) and len(entries) >= 1
    wanted: dict[str, list[str]] = {}
    for entry in entries:
        file = ROOT / entry["file"]
        assert file.exists(), (entry["id"], entry["file"])
        text = file.read_text(encoding="utf-8")
        assert text.count(entry["old"]) == 1, (
            entry["id"], f'{entry["old"]!r} stands {text.count(entry["old"])}x in {entry["file"]}'
        )
        assert entry["old"] != entry["new"], entry["id"]
        assert entry["tests"], entry["id"]
        for test in entry["tests"]:
            assert test.startswith("tests/"), (entry["id"], test)
            wanted.setdefault(test, []).append(entry["id"])
    # every named test id names a test that exists (collected, not run)
    collected = _collected(sorted(wanted), sys.executable, os.environ.copy())
    for test, ids in sorted(wanted.items()):
        assert test in collected, (ids, test, "did not collect")


def _collected(test_ids: list[str], python: str, environment: dict[str, str]) -> set[str]:
    """The node ids pytest collects of ``test_ids``, run by ``python`` —
    the interpreter running this test, never whatever ``python`` PATH
    finds (finding WR-team-sync-r3-C1-3)."""
    out = subprocess.run(
        [python, "-B", "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider",
         *test_ids],
        cwd=NEXT, capture_output=True, text=True, env=environment,
    )
    assert out.returncode == 0, out.stdout + out.stderr
    return {line for line in out.stdout.splitlines() if line.startswith("tests/")}


def test_the_collector_survives_a_path_without_python(tmp_path):
    """WR-r3-C1-3 — the collection check names the running interpreter by
    its absolute path: it still collects when PATH holds no ``python``."""
    environment = os.environ.copy()
    environment["PATH"] = str(tmp_path / "no-python-here")
    collected = _collected(
        ["tests/unit/test_team_sync_breaks.py::test_every_entry_names_its_line_and_its_test"],
        sys.executable, environment,
    )
    assert collected, collected


def test_the_table_check_runs_green_without_python_on_PATH(tmp_path):
    """WR-r3-C1-3's own guard — the node itself runs green when PATH holds
    no ``python``: a subprocess of ``sys.executable -m pytest`` on the
    node, PATH stripped, whose failure fails here (the break reads
    'python' at the call in test_every_entry_names_its_line_and_its_test)."""
    environment = os.environ.copy()
    environment["PATH"] = str(tmp_path / "no-python-here")
    out = subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
         "tests/unit/test_team_sync_breaks.py::test_every_entry_names_its_line_and_its_test"],
        cwd=NEXT, capture_output=True, text=True, env=environment,
    )
    assert out.returncode == 0, out.stdout + out.stderr


def test_every_guarded_line_is_named_by_an_entry():
    """WR-r3-C1-1 — every line a finding, the plan's 1.4 or the plan's 5.3
    names is guarded: some entry's ``old`` carries it. ``GUARDED`` is a
    hand list and claims no more (no 'every decision branch', no 'every
    write')."""
    entries = json.loads(TABLE.read_text(encoding="utf-8"))
    by_file: dict[str, list[str]] = {}
    for entry in entries:
        by_file.setdefault(entry["file"], []).append(entry["old"])
    for file, fragments in GUARDED.items():
        text = (ROOT / file).read_text(encoding="utf-8")
        olds = by_file.get(file, [])
        for fragment in fragments:
            assert fragment in text, (file, fragment, "stands in no file")
            assert any(fragment in old for old in olds), (
                file, fragment, "no entry of the table guards it"
            )
