"""The round co-final-product-468's cure pass (Way (a) on USER row 189,
closed): the measure's own cells mended first ((P0)), the three corners of
co-final-product-451 cured by (P1), (P2) and (P3) with their cells moved to
``test_co_final_product_451_round.py`` beside the landed cells whose world
they share ((P4)(b)), and ORCH-2375's cell kept here — the narrowness of the
clearing at the close, held where the clearing now stands
(``cycles.py::cycle_close``).

What the measure pass's first planting had wrong, mended here: the
never-committed records stand on the path the story's covers reach,
``cycles/<cycle>/units/story.<subject>.json``, so
``claims.bound_covering`` answers the story's scope for them and the
lost-claim exclusion applies; what HEAD holds is read from HEAD's tree
(``git ls-tree -r --name-only HEAD``), not from the files the last commit
changed; and the corner cells stand on the landed builders with the world's
assertions outside the corner's own line. No expected-failure mark stays:
the corners are cured, and their cells measure them green.

The untrue sentences of the earlier record
(``rewrite/findings/outcomes/co-final-product-468.json``) are named in this
pass's outcome file, not edited there.

Logging goes to the file named by ``CFP468_OUT`` when the environment names
one (the queue's TMPDIR is wiped at the line's end).
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from tests.team.harness import make_team
from tests.unit import story_ready

__all__: list[str] = []


def _project(directory):
    return story_ready.make_project(directory, cycle="product-0")


def _entries_of(root: Path, cycle: str) -> list[dict]:
    from vsdd.state.claims_sync import flush_row
    return [dict(item) for item in flush_row(root).get("lost", [])
            if item.get("cycle") == cycle]


def _porcelain(team, unit: str) -> str:
    out = team.run(["git", "-C", ".factory", "status", "--porcelain", "--",
                    unit], who="none", timeout=120)
    return f"{out.out}\n{out.err}".strip()


def _head_tree(team) -> list[str]:
    """The paths HEAD's tree holds — the tree itself, not the files the
    last commit changed."""
    out = team.run(["git", "-C", ".factory", "ls-tree", "-r", "--name-only",
                    "HEAD"], who="none", timeout=120)
    return f"{out.out}\n{out.err}".split()


def _log(env_name: str, payload: dict) -> None:
    target = os.environ.get(env_name, "")
    if not target:
        return
    path = Path(target)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, default=str, sort_keys=True) + "\n")


def W_tracked(made, rel: str):
    """The remote's reading of one path (the team walk's own)."""
    from tests.team import walk as W
    return W.tracked(made.bare, rel) is not None


# ---------------------------------------------------------------------------
# ORCH-2375: the narrowness of the clearing at the close, held where the
# clearing now stands (cycles.py::cycle_close, the ruling (P2)). Green on
# the product as cured; red where the filter of
# claims_sync.forget_lost_cycle is taken out in a copy of the tree.
# ---------------------------------------------------------------------------
def test_orch_2375_the_close_clearing_keeps_another_cycle_loss(tmp_path):
    from vsdd.state.claims_sync import write_flush_row
    from vsdd.state.cycles import cycle_close
    from vsdd.state.store import write_record

    made = make_team(Path(tmp_path) / "team", project=_project, team=True)
    try:
        root = made.a.root
        records = {}
        for scope, cycle, subject in (("story.S-1", "product-0", "S-1"),
                                      ("story.S-2", "product-1", "S-2")):
            unit_rel = f"cycles/{cycle}/units/story.{subject}.json"
            unit_path = Path(root) / ".factory" / unit_rel
            unit_path.parent.mkdir(parents=True, exist_ok=True)
            write_record(unit_path, {"schema": 1, "workflow": "story",
                                     "subject": subject, "cycle": cycle,
                                     "state": "open", "stages": {}},
                         cap=4000, schema="closure-record")
            records[unit_rel] = {"scope": scope, "cycle": cycle,
                                 "commit": "", "by": "Hand", "holder": "",
                                 "at": ""}
        first = "cycles/product-0/units/story.S-1.json"
        second = "cycles/product-1/units/story.S-2.json"
        write_flush_row(root, lambda row: row.update(
            {"lost": list(records.values())}))
        cycle_close(root, "product-0", version="1.2.0")
        head = _head_tree(made.a)
        _log("CFP468_OUT", {"orch-2375 close of product-0": {
            "closed cycle's entries": _entries_of(root, "product-0"),
            "other cycle's entries": _entries_of(root, "product-1"),
            "HEAD holds the closed record": first in head,
            "other record tracked": W_tracked(made, second),
            "other record in the mount": _porcelain(made.a, second),
        }})
        assert not _entries_of(root, "product-0"), "the close cleared no entry"
        # (P1)(c): the lost list is cleared where the loss is over and
        # nowhere else — the loss of product-1 stands and its entry stays.
        assert _entries_of(root, "product-1"), (
            "the close of product-0 forgot the loss of another cycle")
        assert _porcelain(made.a, second).startswith("??"), (
            "the other cycle's record is no longer held back",
            _porcelain(made.a, second))
        assert first in head, "the closed cycle's record is not in HEAD's tree"
    finally:
        made.close()
