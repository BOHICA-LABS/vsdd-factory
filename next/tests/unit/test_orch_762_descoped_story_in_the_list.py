"""What the list says of a descoped story (ORCH-762, the reading round: the
orchestrating session's V1 ruling of 2026-12-07 18:07): three worlds, each
built through the product's own commands, measured at the surfaces the rider
names — ``vsdd list story`` (plain and ``--json``) and the status row of each
contract the story lists (`vsdd list contract`) — and pinned as measured, not
as right. No line of ``state/catalogue.py`` moves in this round; the product
line is the orchestrating session's to rule.

The three worlds of the ruling: (w1) a descoped story with no recorded merge,
after its cycle closed; (w2) a descoped story whose merge is recorded, cycle
closed; (w3) a descoped story whose cycle is still open. Measured on the base
67243256, 2026-12-08 (UTC), twice: through the tree's own ``bin/vsdd`` in a
play project, and through these tests' in-process dispatcher runs.

The descope in every world is the real route the landed d01 of
test_fix_descoped_contract_readers.py walks: a blocked decision opened, the
decision answered ``descope`` at the person's terminal shape, and the wave
survey that takes the story out — the mark the product's own descope writes,
never a hand-written record. Two fixture stand-ins remain, named here: the
delivery of w2 is recorded by ``survey_build_project.deliver`` (the landed
tests' way), taken after the descope because the wave survey does not visit a
delivered story's descope row (measured); and the cycle's closed mark is
``survey_build_project.close_cycle``, the store-level stand-in for the
person-only ``vsdd cycle close``.

Cells measured on the base (each docstring states its own):

  w1  list story: S-9.01 ``in-progress``, S-9.02 ``done``
      list contract: BC-1.00.001 ``approved`` (the computed approval of the
      approved specification set; the file's written status is ``draft``)
  w2  list story: S-9.01 ``done`` (a recorded merge wins, ORCH-921's world)
      list contract: BC-1.00.001 ``implemented``
  w3  list story: S-9.01 ``in-progress`` — the same cell as w1 with the cycle
      open: the row holds in a live cycle too
      list contract: BC-1.00.001 ``approved``

So the list says ``in-progress`` of a descoped story with no recorded merge
whether its cycle closed or not: the story no run will ever take. Measured
beside the pinned surfaces, not pinned here: ``vsdd status``'s Stories block
reads the closure's ``position`` (`ready`) for the same story in w3, and in
w1 (cycle closed) the block is empty; ``vsdd coverage`` names the contract
``descoped with its story S-9.01`` in w1 — ORCH-726's landed answer, pinned
there by tests d01 to d09.

The pass co-final-product-253-r2 (the orchestrating session's ruling (L0) to
(L5) of 20:41 on 2026-12-07) adds the one story row ``descoped`` to
``catalogue._status_rows``, between the ``done`` row and the ``in-progress``
row: the same three worlds now pin the row's cells — w1 and w3 read
``descoped`` (plain, ``--json`` and the target row of ``vsdd refs``), w2
reads ``done`` as before, and no other cell moves. The base's reading
(``in-progress``) stays in the per-world cells above, kept as measured.

The pass co-final-product-253-r2-2 (the confirm round's C1-1) adds the
table's own test — exactly one ``descoped`` row, of the story kind alone,
between the story ``done`` and ``in-progress`` rows — and a fourth world: a
descoped story whose delivery is recorded in a hotfix cycle, which reads
``done`` because ``story_done`` counts a merge in any cycle's closure while
``_story_descoped`` reads the story's own cycle alone. The two break rows
B2 and B3 of ``co_final_product_253_breaks.json`` hold the two parts.
"""

from __future__ import annotations

import json
from pathlib import Path

from tests.unit import story_progress, story_ready
from tests.unit import survey_build_project as sbp
from tests.unit.survey_plan_project import approve_spec

STORY = story_progress.STORY          # S-9.01: lists BC-1.00.001, cites it in AC-1
OTHER = "S-9.02"
CYCLE = sbp.CYCLE
C1 = "BC-1.00.001"
WAVE = "W-01"


def _env(root):
    return {"HOME": str(Path(root).parent), "VSDD_CALLER": story_ready.write_caller(root)}


def _call(root, *args, as_json=True):
    code, out, err = story_ready.run_vsdd(root, *args, *(["--json"] if as_json else []),
                                          environ=_env(root))
    if not as_json:
        return code, out, err
    return code, json.loads(out) if out.strip() else {}, err


def _story_rows(root):
    """The measured cells of `vsdd list story`, plain and --json."""
    code, text, _err = _call(root, "list", "story", as_json=False)
    assert code == 0
    _code, data, _err = _call(root, "list", "story")
    assert _code == 0, data  # the --json run's own code (C1-1), not the plain run's
    return (text.splitlines(),
            [(row["id"], row["status"]) for row in data["rows"]])


def _contract_status(root, ident=C1):
    """The measured status row of one contract, plain and --json."""
    code, text, _err = _call(root, "list", "contract", as_json=False)
    assert code == 0
    _code, data, _err = _call(root, "list", "contract")
    assert _code == 0, data  # the --json run's own code (C1-1), not the plain run's
    found = [row for row in data["rows"] if row["id"] == ident]
    assert len(found) == 1, data["rows"]
    lines = [line for line in text.splitlines() if line.startswith(f"{ident}  ")]
    assert len(lines) == 1, text
    return lines[0], found[0]["status"]


def _world(tmp_path, name, *, merged, close):
    """The world's project: one contract in the approved specification set,
    two admitted stories, OTHER delivered, STORY descoped the real route;
    then the merge recorded and the cycle closed as the world asks."""
    from tests.unit.story_ready import _story_file

    root = sbp.make(Path(tmp_path) / name)
    _contract_file(root)
    approve_spec(root, CYCLE)
    from vsdd.state.commits import flush

    assert flush(root, "the contract, in the approved specification")["ok"]
    sbp.plan_waves(root, {WAVE: [STORY, OTHER]})
    sbp.admit(root)
    # A second story of the cycle, delivered: the finding's world has
    # delivered stories beside the descoped one.
    _story_file(root, OTHER, cycle=CYCLE)
    sbp.admit(root, CYCLE, OTHER)
    _edit(root, OTHER, "contracts: [BC-1.00.001]", "contracts: []")
    _edit(root, OTHER, "### AC-1 (BC-1.00.001)", "### AC-1")
    sbp.deliver(root, CYCLE, OTHER, merged_sha=sbp.head_of(root))
    _real_descope(root, STORY)
    if merged:
        # The delivery recorded the landed tests' way, after the descope:
        # the real wave survey does not visit a delivered story's descope
        # row (measured), and the closure then holds both the mark and
        # `delivery.merged_sha` — ORCH-921's world, a merged delivery wins.
        sbp.deliver(root, CYCLE, STORY, merged_sha=sbp.head_of(root))
    if close:
        sbp.close_cycle(root)  # the store-level stand-in for `vsdd cycle close`
    return root


def _contract_file(root, ident=C1):
    """A contract file the registry commits; the landed d01's own file. The
    status row the finding read (`approved`) is the computed one — the
    contract sits in the approved specification set — the written status
    stays `draft`."""
    rel = f".factory/specs/product/contracts/1.00/{ident}.md"
    body = (
        f"---\nid: {ident}\ntitle: The contract\nstatus: draft\n"
        "subsystem: SS-01\ncapability: CAP-001\norigin: new\n---\n\n"
        "## Behavior\n\nThe behaviour is specified.\n\n"
        "## Preconditions\n\nOne is present.\n\n"
        "## Postconditions\n\nFresh.\n\n"
        "## Invariants\n\nAlways.\n\n"
        "## Edge cases\n\nTwo at once.\n\n"
        "## Test vectors\n\nOne vector.\n"
    )
    path = Path(root) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")


def _edit(root, story, old, new):
    path = next((root / ".factory" / "stories").glob(f"*/{story}.md"))
    text = path.read_text(encoding="utf-8")
    assert old in text, (story, old)
    path.write_text(text.replace(old, new), encoding="utf-8")


def _real_descope(root, story):
    """The person's route (the landed d01): open the blocked decision with
    its packet, answer `descope` at the terminal shape, and let the wave
    survey take the story out; the descope mark is the product's own."""
    story_progress.decision_open(root, "blocked", cycle=CYCLE, story=story, reason="stuck",
                                 packet=f"# blocked.{story}\n\nno honest red\n")
    code, _out, _err = story_ready.run_vsdd(
        root, "decide", f"blocked.{story}", "descope", "--",
        "the behaviour stands on the base",
        environ={"HOME": str(Path(root).parent)},  # the person's own terminal shape
    )
    assert code == 0
    code_wave, survey, err = story_ready.run_vsdd(root, "survey", "wave", "--json",
                                                  environ=_env(root))
    assert code_wave == 0, (survey, err)
    from vsdd.state.cycles import closure_read

    record = closure_read(root, CYCLE, "story", story)
    assert record and record.get("descoped") == f"blocked.{story}@{CYCLE}", record
    assert record.get("state") == "closed", record


# ------------------------------------------------------------------ worlds ---


def test_w1_descoped_no_merge_cycle_closed_the_list_says_descoped(tmp_path):
    """After the cycle closed, the descoped story with no recorded merge
    reads `descoped` in `vsdd list story`, plain and --json, and its
    contract's row reads `approved` (ORCH-762; the base 67243256 measured
    `in-progress` here, 2026-12-08; the pass's row pins `descoped`)."""
    root = _world(tmp_path, "w1", merged=False, close=True)
    text, rows = _story_rows(root)
    assert rows == [("S-9.01", "descoped"), ("S-9.02", "done")], rows
    assert text == ["S-9.01  descoped  Sample story",
                    "S-9.02  done  Sample story"], text
    line, status = _contract_status(root)
    assert status == "approved", status
    assert line == "BC-1.00.001  approved  The contract", line
    # The target row of `vsdd refs` moves with the list (catalogue.links
    # computes the status of every target, the story itself included).
    _code, refs, _err = _call(root, "refs", STORY)
    target = [one for one in refs["targets"] if one["id"] == STORY]
    assert len(target) == 1, refs["targets"]
    assert target[0]["status"] == "descoped", target[0]


def test_w2_descoped_merged_cycle_closed_the_list_says_done(tmp_path):
    """A descoped story whose merge is recorded reads `done` and its
    contract's row reads `implemented` — a merged delivery wins (ORCH-762;
    ORCH-921's world; measured on the base 67243256, 2026-12-08, as measured
    and not as right)."""
    root = _world(tmp_path, "w2", merged=True, close=True)
    text, rows = _story_rows(root)
    assert rows == [("S-9.01", "done"), ("S-9.02", "done")], rows
    assert text == ["S-9.01  done  Sample story",
                    "S-9.02  done  Sample story"], text
    line, status = _contract_status(root)
    assert status == "implemented", status
    assert line == "BC-1.00.001  implemented  The contract", line
    _code, refs, _err = _call(root, "refs", STORY)
    target = [one for one in refs["targets"] if one["id"] == STORY]
    assert len(target) == 1, refs["targets"]
    assert target[0]["status"] == "done", target[0]


def test_w3_descoped_no_merge_cycle_open_the_list_says_descoped_too(tmp_path):
    """With the cycle still open, the descoped story with no recorded merge
    reads `descoped` again — the row holds in a live cycle too — and its
    contract's row reads `approved` (ORCH-762; the base 67243256 measured
    `in-progress` here, 2026-12-08; the pass's row pins `descoped`)."""
    root = _world(tmp_path, "w3", merged=False, close=False)
    text, rows = _story_rows(root)
    assert rows == [("S-9.01", "descoped"), ("S-9.02", "done")], rows
    assert text == ["S-9.01  descoped  Sample story",
                    "S-9.02  done  Sample story"], text
    line, status = _contract_status(root)
    assert status == "approved", status
    assert line == "BC-1.00.001  approved  The contract", line
    _code, refs, _err = _call(root, "refs", STORY)
    target = [one for one in refs["targets"] if one["id"] == STORY]
    assert len(target) == 1, refs["targets"]
    assert target[0]["status"] == "descoped", target[0]


# ------------------------------------------------------- the row's own cells
# (C1-1 of the confirm round: the two parts of the row that no test guarded —
# its kinds and its place after the done row — held by a test of the table
# itself, after test_survey_upkeep_status.py's reading of the `proven` row,
# and by a fourth world whose merge is recorded in another cycle.)


def test_the_descoped_row_of_the_status_table_kinds_and_place():
    """The status table holds exactly one row named `descoped`, of the story
    kind alone, placed after the story `done` row and before the story
    `in-progress` row (the confirm round's C1-1, parts (1) and (2)). Read on
    the pass co-final-product-253-r2-2's worktree of base 67243256,
    2026-12-08 UTC: the table then held twelve rows, the story's `done`,
    `descoped` and `in-progress` rows one below the other in that order — a
    count recorded here, not asserted; the table is a later unit's to
    append to."""
    from vsdd.state.catalogue import STATUS_ROWS

    descoped = [row for row in STATUS_ROWS if row[1] == "descoped"]
    assert len(descoped) == 1, [row[1] for row in STATUS_ROWS]
    kinds, _name, predicate = descoped[0]
    assert kinds == frozenset({"story"}), kinds
    assert callable(predicate)
    story_names = [row[1] for row in STATUS_ROWS
                   if row[0] == frozenset({"story"})]
    assert {"done", "descoped", "in-progress"} <= set(story_names), story_names
    place = story_names.index
    assert place("done") < place("descoped") < place("in-progress"), story_names


def test_w1_descoped_then_hotfix_merge_recorded_the_list_says_done(tmp_path):
    """A descoped story with no recorded merge in the cycle its file names,
    whose delivery is then recorded in a hotfix cycle, reads `done` — plain,
    --json and in the target row of `vsdd refs`: story_done counts a merge
    in ANY cycle's closure, while _story_descoped reads the story's own
    cycle alone, so the `descoped` row must stand after the `done` row for
    the merged cell to say `done` (C1-1's world test; the confirm round
    measured this play through bin/vsdd on 2026-12-07, 'S-9.01  done')."""
    root = _world(tmp_path, "w1-hotfix", merged=False, close=True)
    hotfix = sbp.open_hotfix(root)
    sbp.deliver(root, hotfix, STORY, merged_sha=sbp.head_of(root))
    text, rows = _story_rows(root)
    assert rows == [("S-9.01", "done"), ("S-9.02", "done")], rows
    assert text == ["S-9.01  done  Sample story",
                    "S-9.02  done  Sample story"], text
    _code, refs, _err = _call(root, "refs", STORY)
    target = [one for one in refs["targets"] if one["id"] == STORY]
    assert len(target) == 1, refs["targets"]
    assert target[0]["status"] == "done", target[0]
