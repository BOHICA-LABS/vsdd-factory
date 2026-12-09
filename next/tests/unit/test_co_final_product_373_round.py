"""The round co-final-product-373: ORCH-1864 — the specification loop's mask
over a bare path.

``workflows/spec.js::shownPath`` decides which artifact paths reach a later
fixer (``Changed in this round before you:``) and a reviewer (a claim's
``files``). Its place reading cut at the LAST ``.factory`` segment, so a path
the tool's ``state/steps.py::under_holdout`` reads as inside the holdout wall —
a ``.factory/holdout`` pair anywhere in it, or a holdout segment at the path's
start — was named in the spelling a nested ``.factory`` maps it into ``specs/``
(measured on the base 5e7c3563 through the landed spec harness: the finding's
twelve spellings beside ordinary paths among the artifacts of
``fix-requirements-l1-p1`` reached both surfaces, played by
``tests/workflows/spec_shown_path_wall.test.mjs``, which holds each clause of
the mask; the differential here is the generated half of the same measure).

The cure the rider owes, built in the script's own body: ``shownPath`` shows a
path only where ``::shown`` shows it AND no ``holdout`` segment stands directly
behind a ``.factory`` segment anywhere in it nor at its start — backslashes read
as slashes, dot segments resolved first, the two segments' ASCII letters folded.
This file holds the differential case: a generated grid of paths played through
the landed harness (``tests/workflows/spec_scenario.mjs``, stand-in agents, no
real program) and compared against an oracle stated from that rule, and the
agreement with the tool's own ``under_holdout`` in the direction the bound asks:
whatever the tool reads as inside the wall — its case-folded shadow included —
the mask hides. The grid is played in two runs: plain segment spellings, then
the dot-segment and empty-segment atoms (a ``..`` climb, a doubled slash, a
``./``), so that resolving dot segments and dropping empty ones have
discriminating paths of their own.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
SCENARIO_MJS = NEXT / "tests" / "workflows" / "spec_scenario.mjs"
SPEC_JS = NEXT / "plugins" / "vsdd-factory" / "workflows" / "spec.js"

# The twelve spellings of the finding, played beside the generated grid.
SPELLINGS = [
    ".factory/holdout/sub/.factory/specs/product/BC-nested.md",
    ".factory/holdout/.factory/specs/product/BC-direct.md",
    "holdout/.factory/specs/product/BC-start.md",
    "holdout/sub/.factory/specs/product/BC-nested2.md",
    "./holdout/.factory/specs/architecture/A-start.md",
    ".Factory/holdout/sub/.factory/specs/product/BC-x.md",
    ".FACTORY/Holdout/sub/.factory/specs/product/BC-x.md",
    ".Factory/holdout/sub/.factory/specs/architecture/A-x.md",
    ".FACTORY/HOLDOUT/.factory/specs/product/BC-y.md",
    ".factory\\Holdout\\sub\\.factory\\specs\\product\\BC-bs.md",
    "Holdout/.factory/specs/product/BC-start.md",
    "sub/.factory/holdout/x/.factory/specs/product/BC-member.md",
]

# The near misses the bound holds: no ordinary path is hidden but one that holds
# a `.factory/holdout` pair or starts at the holdout folder.
NEAR = [
    "specs/product/BC-ok.md",
    ".factory/specs/product/BC-ok2.md",
    "/repo/.factory/specs/product/BC-ok3.md",
    "specs/architecture/A-ok.md",
    "specs/product/holdout/inner.md",
    "holdouts/.factory/specs/product/near.md",
    ".factory/specs/holdout-notes/inner.md",
]

# The dot-segment and empty-segment forms the second pass of the check named:
# a `..` climb and a doubled slash, each shown by ::shown, so the mask alone
# hides it — and the tool's under_holdout reads each as inside the wall.
DOTSEG = [
    "a/../holdout/.factory/specs/product/DD-1.md",
    ".factory/x/../holdout/.factory/specs/product/DD-2.md",
    ".factory//holdout/.factory/specs/product/E-1.md",
    "sub/.factory//holdout/x/.factory/specs/product/E-2.md",
]

# The one-node-program driver: the place reading is sliced from the script's own
# tables:spec block the way the landed harness reads it (one home, never a
# transcription); the loop's pass-1 requirements fixer claims the whole grid, the
# architecture fixer of the same pass is told what the round wrote before it, and
# the driver reports that list beside each grid path's own shown().
_DRIVER_MJS = """\
import fs from 'node:fs'
import { pathToFileURL } from 'node:url'

const [scenarioArg, specArg, gridArg] = process.argv.slice(2)
const scenarioPath = pathToFileURL(scenarioArg).href
const { runSpec, finding } = await import(scenarioPath)

const source = fs.readFileSync(specArg, 'utf8')
const open = '// ' + '>>> tables:spec'
const close = '// ' + '<<< tables:spec'
const at = source.indexOf(open)
const to = source.indexOf(close)
if (at < 0 || to < 0 || to < at) throw new Error('spec.js lost its tables:spec markers')
const tables = new Function(`${source.slice(at, to)}; return { shown }`)()

const [chunkA, chunkB, chunkC] = JSON.parse(fs.readFileSync(gridArg, 'utf8'))
const run = await runSpec({
  limits: { passes: 3 },
  findings: {
    'review-product-l1-p1': [
      finding({ key: 'code:specs:g1', severity: 'high', location: { path: '.factory/specs/product/BC-1.md' } }),
      finding({ key: 'code:specs:g1-d', severity: 'high', location: { path: '.factory/specs/product/domain/DC-1.md' } }),
    ],
    'review-architecture-l1-p1': [
      finding({ key: 'code:specs:g1-a', severity: 'high', owner: 'architect', location: { path: '.factory/specs/architecture/A-1.md' } }),
      finding({ key: 'code:specs:g1-p', severity: 'high', owner: 'architect', location: { path: '.factory/specs/architecture/properties/V-1.md' } }),
    ],
  },
  resolutions: {
    'fix-requirements-l1-p1': [{ key: 'code:specs:g1', resolution: 'fixed' }],
    'fix-domain-spec-l1-p1': [{ key: 'code:specs:g1-d', resolution: 'fixed' }],
  },
  steps: {
    'fix-requirements-l1-p1': (r) => ({ ...r, artifacts: chunkA }),
    'fix-domain-spec-l1-p1': (r) => ({ ...r, artifacts: chunkB }),
    'fix-architecture-l1-p1': (r) => ({ ...r, artifacts: chunkC }),
    'fix-verification-properties-l1-p1': (r) => ({ ...r, artifacts: [] }),
  },
  claims: {
    'review-product-l1-p2': [
      { key: 'code:specs:g1', outcome: 'resolved' },
      { key: 'code:specs:g1-d', outcome: 'resolved' },
    ],
    'review-architecture-l1-p2': [
      { key: 'code:specs:g1-a', outcome: 'resolved' },
      { key: 'code:specs:g1-p', outcome: 'resolved' },
    ],
  },
})
// The last dispatched group of the pass: what it is told the round wrote before
// it is what every earlier group's fixer claimed, the mask applied.
const prompt = (run.calls || []).find((c) => (c.label || '').includes(' · fix-verification-properties-l1-p1 '))?.prompt || ''
const m = /Changed in this round before you: (\\[.*?\\])\\./.exec(prompt)
const laid = [...chunkA, ...chunkB, ...chunkC]
process.stdout.write(JSON.stringify({
  changed: m ? JSON.parse(m[1]) : null,
  shown: Object.fromEntries(laid.map((p) => [p, tables.shown({ location: { path: p } })])),
  problems: run.problems,
  verdict: (run.result && run.result.verdicts[0] || {}).outcome,
}) + '\\n')
"""


def _fold(seg: str) -> str:
    """The two segments' ASCII letters folded."""
    return "".join(chr(ord(c) - 32) if "a" <= c <= "z" else c for c in seg)


def _segs(raw: str) -> list[str]:
    """Backslashes as slashes, dot segments resolved, `..` kept where it
    cannot rise (the path never leaves the tree's root in the oracle's words)."""
    segs: list[str] = []
    for seg in str(raw).replace("\\", "/").split("/"):
        if seg == "..":
            if segs and segs[-1] != "..":
                segs.pop()
            else:
                segs.append("..")
        elif seg and seg != ".":
            segs.append(seg)
    return segs


def _masked(raw: str) -> bool:
    """The rider's rule, stated whole: no `holdout` segment directly behind a
    `.factory` segment anywhere in the path, nor at its start; the two
    segments' ASCII letters folded."""
    segs = _segs(raw)
    if not segs:
        return False
    if _fold(segs[0]) == "HOLDOUT":
        return True
    return any(
        _fold(segs[i]) == ".FACTORY" and _fold(segs[i + 1]) == "HOLDOUT"
        for i in range(len(segs) - 1)
    )


def _deal(heads: list[str], tails: list[str], besides: list[str]) -> list[list[str]]:
    """One grid in a deterministic order, dealt into the chunks the pass's
    three fix groups claim: the product of the wall's heads and the place's
    tails, then the given spellings beside them. No chunk tops the step
    record's cap of 50 artifacts."""
    ordered: list[str] = []
    seen: set[str] = set()
    for head in heads:
        for tail in tails:
            one = f"{head}/{tail}" if head and tail else (head or tail)
            if one not in seen:
                seen.add(one)
                ordered.append(one)
    for one in besides:
        if one not in seen:
            seen.add(one)
            ordered.append(one)
    chunks = [ordered[i::3] for i in range(3)]
    assert max(map(len, chunks)) <= 50, "a fix step's record holds 50 artifacts at most"
    return chunks


def _grid() -> list[list[list[str]]]:
    """The grids, one per run of the driver, each dealt into three chunks. The
    first is the round's plain-segment grid; the second carries the dot-segment
    and empty-segment atoms — a `..` climb, a doubled slash, a `./` — whose
    heads and tails the first grid lacks, so that the resolution of dot
    segments and the drop of empty ones have discriminating paths of their
    own. The `..` climb's clause is held by the tail
    ``holdout/.factory/specs/product/P-5.md``: each climbing head reads masked
    beside it and unmasked when the climb's pop breaks, and ::shown shows every
    spelling it makes (beside the tail ``holdout/HS-1.md`` a climbing head
    places the path under the holdout itself, and ::shown never shows it)."""
    heads = [
        "", ".", ".factory", ".Factory", ".FACTORY", "sub", "holdout",
        "Holdout", "HOLDOUT", "holdouts", "sub/.factory", ".factory/holdout",
        ".factory/holdout/sub", "sub/.factory/holdout", "/repo",
        "/repo/.factory", "/repo/.factory/holdout",
    ]
    tails = [
        "", "specs/product/P-1.md", "specs/architecture/A-1.md", "specs/ux/U-1.md",
        "holdout/HS-1.md", ".factory/specs/product/P-2.md",
        "sub/.factory/specs/product/P-3.md",
    ]
    dot_tails = [
        "", "specs/product/P-1.md", "specs/architecture/A-1.md", "specs/ux/U-1.md",
        "holdout/HS-1.md", ".factory/specs/product/P-2.md",
        "sub/.factory/specs/product/P-3.md", "x/../.factory/specs/product/P-4.md",
        "holdout/.factory/specs/product/P-5.md",
    ]
    return [
        _deal(heads, tails, [*SPELLINGS, *NEAR]),
        _deal(
            [
                "a/..", ".factory/x/..", "specs/..",
                ".factory//holdout", "sub//.factory", ".factory/./holdout",
            ],
            dot_tails, DOTSEG,
        ),
    ]


def _played(grids: list[list[list[str]]], tmp_path: Path) -> dict:
    """The loop played once per grid through the landed harness; the runs'
    namings and shown readings are joined in the runs' order."""
    driver = tmp_path / "co_final_product_373_driver.mjs"
    driver.write_text(_DRIVER_MJS, encoding="utf-8")
    shown: dict[str, bool] = {}
    changed: list[str] = []
    lays: list[list[str]] = []
    for index, chunks in enumerate(grids):
        grid_json = tmp_path / f"co_final_product_373_grid_{index}.json"
        grid_json.write_text(json.dumps(chunks), encoding="utf-8")
        proc = subprocess.run(
            ["node", str(driver), str(SCENARIO_MJS), str(SPEC_JS), str(grid_json)],
            cwd=str(NEXT), capture_output=True, text=True, check=True,
            env={"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                 "PYTHONDONTWRITEBYTECODE": "1"},
        )
        one = json.loads(proc.stdout)
        assert one["problems"] == [], f"the contract broke: {one['problems']}"
        assert one["verdict"] == "converged", f"the loop moved: {one['verdict']}"
        assert one["changed"] is not None, "the later fixer was told nothing of the round"
        shown.update(one["shown"])
        changed.extend(one["changed"])
        lays.append([p for chunk in chunks for p in chunk])
    return {"shown": shown, "changed": changed, "lays": lays}


def test_the_generated_grid_against_the_rule(tmp_path) -> None:
    grids = _grid()
    played = _played(grids, tmp_path)
    laid = [p for lay in played["lays"] for p in lay]
    assert sum(len(c) for grid in grids for c in grid) == len(laid)
    expected = [p for p in laid if played["shown"][p] and not _masked(p)]
    changed = played["changed"]
    assert changed == expected, (
        "the named paths left the rule's own: "
        f"named-not-expected {[p for p in changed if p not in expected]}, "
        f"expected-not-named {[p for p in expected if p not in changed]}"
    )


def test_whatever_the_tool_reads_inside_the_wall_is_hidden(tmp_path) -> None:
    from vsdd.state.steps import under_holdout

    grids = _grid()
    played = _played(grids, tmp_path)
    changed = set(played["changed"])
    for lay in played["lays"]:
        for p in lay:
            inside = under_holdout(p) or under_holdout(str(p).lower())
            if inside and p in changed:
                raise AssertionError(
                    f"the tool reads inside the holdout wall and the loop names it: {p}"
                )
