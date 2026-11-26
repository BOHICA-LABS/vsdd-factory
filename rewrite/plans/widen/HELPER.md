# The widening: the helper

The git side of `ORCHESTRATION.md` is three files: `unit.sh`, `resolve_generated.py` and
`unit_scope.py`. They are in `rewrite/plans/widen/proto/` as they ran end to end in a scratch clone
(below); the orchestrating session installs them in `rewrite/tools/` (`ORDER.md` 9.1). The
orchestrating session runs every command; a unit's agents run `mark` and nothing else. R is the main
checkout, U the units root, as in `ORCHESTRATION.md`.

| Command | What it does |
|---|---|
| `new <key> [<base>]` | `git -C R worktree add -b widen/<key> U/<key> <base>`, the base being the trunk or `widen/<top>`; `uv sync --frozen --offline` in `next/`; records the base as `refs/widen/<key>/onto` |
| `mark <key> <label>` | With a temporary index: the worktree's files, but the three ledger paths, as a commit on the previous mark or HEAD, under `refs/widen/<key>/<label>` and `/last`; prints it. No branch or index is touched, and it works in a stopped replay |
| `seal <key> "<subject>"` | Deletes `__pycache__` under `next/plugins`; commits all but the three ledger paths and restores those; prints `OUTSIDE <path>` for each changed path beyond the unit's lines in `wave-*/paths.txt` |
| `scope <key>`, `slip <key>` | That listing alone, exit 1 if there is one; and `SLIP <path>` for each path the unit owns that is modified or untracked in R |
| `sync <key> [<onto>]`, `stack <key>...` | Refuses a dirty tree; folds the seals into one commit; `git rebase --onto`; on a conflict `resolve_generated.py`, and if any is left, the mark `conflict` and a stop; else `tools/build.py`, folded in; moves `onto`. `stack` syncs the first key on the trunk and each next on the one before |
| `continue <key>` | After agents edited a stopped replay: refuses while markers remain, then finishes as `sync` does |
| `check <key> quick\|full` | The commands of `ORCHESTRATION.md` section 3, each one's output in a file under `U/.check/<key>/`; exit 1 on any red. `full` needs a sealed tree, adds pytest (without the latency test; a failed test is run again alone, and one that then passes is listed in `flaky.txt`, not red) and the spec lint; when green it records the commit as `refs/widen/<key>/checked` |
| `land <key>` | Refuses while `HOLD` exists; unless R is on the trunk; unless the worktree is clean; unless `checked` names the commit that would land; unless that commit sits on the trunk's tip with one commit a level; unless every level's changed files are within its wave's paths. Then `git -C R merge --ff-only widen/<key>` |
| `order <file>...` | Appends the names not yet in `outcomes/ORDER`, in the order given; `findings.py build` |
| `drop <key>`, `list` | Removes the worktree, the branch, `refs/widen/<key>/*` and the check's output; one line a unit worktree: head, `onto`, ahead and behind the trunk, dirt, `checked`, a replay in progress, marks, or `MISSING-ON-DISK` |
| `discard <key>` | Gives up a unit that has not landed (a probe, a unit to be cut again): the same removals as `drop`, by force, so its commits and marks are lost. Refuses a unit that has landed. Added by the orchestrating session after probe P2; a branch with marks only sits on its base and counts as not landed (seen in probe P1) |

`UNIT_REPO`, `UNIT_ROOT`, `UNIT_TRUNK` and `UNIT_PLANS` point the helper at another repository, for a
trial. `UNIT_NOSIGN=1` makes its commits unsigned, if probe P2 shows a signed commit cannot be made
unattended. `paths.txt` is read from R, not from the worktree, so an edit sanctioned after a unit was
cut is honoured; its format is at the head of `unit_scope.py`.

`resolve_generated.py` clears what is mechanical in a stopped rebase and stages it: a wholly generated
file (`hooks.json`) takes the trunk's copy; a file with generated regions is merged with the regions
emptied in all three versions; a file on the additive list keeps both sides' rows whole, the trunk's
first, when both sides only added. Anything else it leaves and lists.

## What was tried

Three trials, each in `git clone --depth 1` of this repository in a temporary directory (git 2.50.1,
uv 0.12.23, node 24), with `UNIT_REPO` and `UNIT_ROOT` pointing there.

- **The planner's and the reviewer's, at `db0d655c`:** a mark; a stray `findings.py build` and a
  `__pycache__` kept out by `seal`; a stack with an additive conflict; land, `order`, drop; two units
  that each added a roster row, a registry row and a toy workflow line conflicted in 7 files, all
  cleared by the resolver, with `build.py --check` clean; a real conflict in `tools/build.py` and a
  schema stopped the replay and was continued after a hand resolution; a snapshot commit made after a
  landing reverted the landed unit (`ORCHESTRATION.md` 5.1). The full check of a fresh worktree took
  15 minutes 41 seconds under a load average of 160 to 380 and failed one test that passed alone.
- **The integrator's, at `0f52e854`, with the helper as it is in `proto/`:** `check quick` green at the
  base (30 of 30 checks); `seal` and `scope` named a stray file, and were silent once it was gone; a
  full check holding a test that fails only in a full run went green and listed it in `flaky.txt`; a
  red full check exited 1 and wrote no `checked`, and a full check of an unsealed tree was refused;
  `land` refused, each in turn, under the hold, without a green full check of the commit, with two
  commits on a level, with a dirty worktree, with the main checkout on another branch, for a unit not
  on the trunk's tip, and for a stack with a level out of scope; an additive conflict in the hook
  registry kept both units' rows; a real conflict stopped with the mark `conflict`, and
  `git diff conflict fix-1` held the hand resolution alone, where the mark before the replay showed
  the unit below as well; `continue`; `stack` of two; a unit cut from the stack's top held both
  levels; `land` of a stack moved the trunk to the checked commit; `slip`; `drop`.
- **Not run:** the real full suite through `check full` (the trial units narrowed pytest to a toy
  directory); anything from a Sonnet step; anything under U. Probes P1 to P4 cover these.
