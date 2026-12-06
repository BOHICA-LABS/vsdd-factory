"""The release change log with both rows on one tree (O6 6.2; the packet
row of ``hand-commits-1``, the ``flags`` row of ``flags-lifecycle`` and the
``hand`` row of ``hand-commits``): a real ``vsdd release`` writes a change
log whose hand section lists the cycle's hand commits, beside the flags
section the release already wrote. Provider of the row: this unit's H5; the
reader: ``vsdd.gates.release_files.section_lines``. Skips while the release
tooling is not on the tree; on this base it stands."""

from __future__ import annotations

from pathlib import Path
import re

from tests.unit import release_cmd_project as rcp
from tests.unit.test_hand_commits_gates import _git, _vsdd


def test_release_change_log_holds_the_hand_section(tmp_path):
    """The real release's change log names the hand commit of the cycle in
    its ``hand`` section (``- <subject> (<12>, by hand)``), and the flags
    section stands beside it (the two rows of ``RF.SECTIONS`` compose)."""
    ns = rcp.make(tmp_path)
    bare = Path(tmp_path) / "bare.git"
    _git(ns.root, "init", "-q", "--bare", str(bare))
    _git(ns.root, "--git-dir", str(bare), "symbolic-ref", "HEAD",
         "refs/heads/develop")
    _git(ns.root, "push", "-q", str(bare), "develop")
    _git(ns.root, "remote", "add", "origin", str(bare))
    _git(ns.root, "config", "branch.develop.remote", "origin")
    _git(ns.root, "fetch", "origin")

    delivery_head = _git(ns.root, "rev-parse", "HEAD")
    _git(ns.root, "commit", "-qm", "a hand commit", "--allow-empty")
    commit = _git(ns.root, "rev-parse", "HEAD")

    from vsdd.state.cycles import closure_update

    def mutate(record):
        delivery = record.setdefault("delivery", {})
        delivery["base"] = delivery_head
        if not re.fullmatch(r"[0-9a-f]{40}([0-9a-f]{24})?",
                            str(delivery.get("merged_sha", ""))):
            delivery["merged_sha"] = delivery_head
        delivery["hand_commits"] = [
            {"commit": commit, "author": "Bob Field <bob@example.test>"}
        ]

    closure_update(ns.root, ns.cycle, "story", rcp.STORY, mutate)
    rcp.approve(ns.root, ns.cycle, commit=commit)

    code, out, err = _vsdd(ns.root, "release", "--run", ns.run,
                           "--wait", "120", "--json")
    assert code == 0, (out, err)
    answer = __import__("json").loads(out)
    assert answer["ok"] and answer["state"] == "published", answer

    from vsdd.flags.lifecycle import changelog as flags_changelog
    from vsdd.gates import release_files as RF

    lines = RF.section_lines(ns.root, ns.cycle)
    hand_lines = [one for one in lines if "by hand" in one]
    assert hand_lines == [f"- a hand commit ({commit[:12]}, by hand)"], lines
    # the flags row's own answer stands in the composed lines: its maker
    # ran beside the hand one (the cycle here holds no flags)
    made = flags_changelog(ns.root, ns.cycle)
    assert made == [], made
    assert lines[-1].endswith(f"({commit[:12]}, by hand)"), lines

    # The two rows compose in the written change log: the release is not
    # short, and the version section both rows wrote into stands.
    changelog = (ns.root / rcp.CHANGELOG_MD).read_text(encoding="utf-8")
    assert f"({commit[:12]}, by hand)" in changelog, changelog
    assert "## " in changelog, changelog
