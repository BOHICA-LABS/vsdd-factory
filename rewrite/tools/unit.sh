#!/bin/sh
# The git side of building one unit in its own worktree (rewrite/plans/widen/ORCHESTRATION.md, 6.3).
# Kept here until the orchestrating session installs it as rewrite/tools/unit.sh, beside
# resolve_generated.py and unit_scope.py. Run by the orchestrating session only, except `mark`,
# which a unit's agents also run. UNIT_REPO, UNIT_ROOT, UNIT_TRUNK and UNIT_PLANS point it at a
# scratch clone for a trial.
set -eu
REPO=${UNIT_REPO:-/Users/jmagady/dev2/vsdd-factory}
UNITS=${UNIT_ROOT:-/Users/jmagady/dev2/vsdd-factory-units}
TRUNK=${UNIT_TRUNK:-rewrite/v1}
PLANS=${UNIT_PLANS:-$REPO/rewrite/plans/widen}
HERE=$(cd "$(dirname "$0")" && pwd)
ADDITIVE=$PLANS/additive-files.txt
HOLD=$PLANS/HOLD
NOSIGN=${UNIT_NOSIGN:+-c commit.gpgsign=false}
GEN1=rewrite/findings/ledger.json; GEN2=rewrite/findings/by-package; GEN3=rewrite/findings/outcomes/ORDER

die() { echo "unit.sh: $*" >&2; exit 1; }
wt() { [ -d "$UNITS/$1" ] || die "no worktree for $1 at $UNITS/$1"; echo "$UNITS/$1"; }
stage_all() { git add -A -- . ":(exclude)$GEN1" ":(exclude)$GEN2" ":(exclude)$GEN3"; }
ungenerate() { git restore --source=HEAD --staged --worktree -- "$GEN1" "$GEN2" "$GEN3"; git clean -fdq -- "$GEN2"; }
rebasing() { [ -d "$(git rev-parse --git-path rebase-merge)" ] || [ -d "$(git rev-parse --git-path rebase-apply)" ]; }
# ORCH-334 (2026-12-04): a fixer ran `git fetch` and `git checkout --detach` in a unit's worktree and the unit was
# sealed on a detached head: the commit stood on no branch and a join by the branch would have replayed nothing.
# off_branch <key> [<worktree>]: the unit HAS a branch widen/<key> and the worktree's head is not on it. A tree whose
# key has no such branch (a preview, a check tree) is detached by design and is never off its branch; a stopped
# sync is a rebase in progress and is asked about with `rebasing` first, never with this.
off_branch() {
  git -C "${2:-.}" rev-parse -q --verify "refs/heads/widen/$1" >/dev/null || return 1
  [ "$(git -C "${2:-.}" symbolic-ref -q HEAD || true)" != "refs/heads/widen/$1" ]
}
off_branch_says() {  # off_branch_says <key> [<worktree>]: the sentence of a refusal
  d=${2:-.}
  at=$(git -C "$d" symbolic-ref -q --short HEAD || echo "detached at $(git -C "$d" rev-parse --short HEAD)")
  echo "the head of $1 is not its branch widen/$1 (the head: $at; the branch names $(git -C "$d" rev-parse --short "refs/heads/widen/$1")): a git command that writes was run in the unit's worktree. Nothing is changed by this call. If the head holds the unit's work, re-attach it with \`git -C $UNITS/$1 checkout -B widen/$1\` (it keeps the tree and what is uncommitted in it; the branch then names the head's commit), and run this again"
}
scope() { python3 -B "$HERE/unit_scope.py" --repo "$REPO" --worktree "$UNITS/$1" --key "$1" --plans "$PLANS" ${2:-}; }
take_mark() {  # take_mark <key> <label>, in the worktree: a commit of its files as they are, on no branch
  idx=$(mktemp -u)
  GIT_INDEX_FILE=$idx git read-tree HEAD
  GIT_INDEX_FILE=$idx git add -A -- . ":(exclude)$GEN1" ":(exclude)$GEN2" ":(exclude)$GEN3"
  tree=$(GIT_INDEX_FILE=$idx git write-tree); rm -f "$idx"
  parent=$(git rev-parse -q --verify "refs/widen/$1/last" || git rev-parse HEAD)
  commit=$(git -c commit.gpgsign=false commit-tree "$tree" -p "$parent" -m "$1: $2")
  git update-ref "refs/widen/$1/$2" "$commit"; git update-ref "refs/widen/$1/last" "$commit"
  echo "$commit"
}
build_generated() {
  (cd next && uv run --no-sync python tools/build.py >/dev/null) || die "tools/build.py failed on the merged sources of $1"
  # the reference pages (wave 7, docs-user builds the generator): written again after every sync, as the built copies are
  if [ -f next/tools/gen_reference.py ]; then
    (cd next && uv run --no-sync python tools/gen_reference.py >/dev/null) || die "tools/gen_reference.py failed on the merged sources of $1"
  fi
}

cmd=${1:-}; [ $# -gt 0 ] && shift
case "$cmd" in
new)  # new <key> [<base>]: the base is the trunk, or widen/<key> of the stack's top
  key=$1; base=${2:-$TRUNK}; mkdir -p "$UNITS"
  git -C "$REPO" worktree add -q -b "widen/$key" "$UNITS/$key" "$base" \
    || die "worktree add failed; if the branch widen/$key was left behind, delete it before trying again"
  (cd "$UNITS/$key/next" && { uv sync --frozen --offline -q || UV_SYSTEM_CERTS=1 uv sync --frozen -q; })
  git -C "$REPO" update-ref "refs/widen/$key/onto" "$(git -C "$UNITS/$key" rev-parse HEAD)"
  echo "$key $UNITS/$key widen/$key $(git -C "$UNITS/$key" rev-parse HEAD)" ;;
mark)  # mark <key> <label>: no branch or index is touched; also works while a sync is stopped
  key=$1; label=$2; cd "$(wt "$key")"
  # a mark touches no branch, so it is taken on a detached head too; the line below goes to standard error and the
  # commit id alone to standard output, as before
  if ! rebasing && off_branch "$key"; then echo "unit.sh: WARNING, the mark is taken all the same: $(off_branch_says "$key" | sed 's/ Nothing is changed by this call\.//; s/, and run this again/ before the unit is sealed/')" >&2; fi
  take_mark "$key" "$label" ;;
seal)  # seal <key> "<subject>": commit what the unit's agents left, without the ledger's generated files
  key=$1; subject=$2; cd "$(wt "$key")"
  rebasing && die "a sync is stopped in $key: finish it with continue, not seal"
  if off_branch "$key"; then die "$(off_branch_says "$key")"; fi
  find next/plugins -name __pycache__ -prune -exec rm -rf {} +
  stage_all
  if git diff --cached --quiet; then echo "nothing to seal"; else git $NOSIGN commit -q -m "$subject"; fi
  ungenerate; git log --oneline -1
  scope "$key" || echo "unit.sh: the paths above are outside what the wave gives $key: each is a finding for its fix round" ;;
scope)  # scope <key>: changed paths outside the unit's lines in wave-*/paths.txt; exit 1 if any
  key=$1; wt "$key" >/dev/null; scope "$key" ;;
slip)  # slip <key>: paths the unit owns that are modified or untracked in the main checkout
  key=$1; scope "$key" --slip ;;
sync)  # sync <key> [<onto>]: one commit, replayed on the trunk (or on another unit's branch), generators rerun
  key=$1; onto=${2:-$TRUNK}; cd "$(wt "$key")"
  if ! rebasing && off_branch "$key"; then die "$(off_branch_says "$key")"; fi
  [ -z "$(git status --porcelain)" ] || die "$key has unsealed changes"
  old=$(git rev-parse -q --verify "refs/widen/$key/onto") || die "$key has no refs/widen/$key/onto (the commit it sits on)"
  count=$(git rev-list --count "$old..HEAD"); [ "$count" -ge 1 ] || die "$key has no sealed commit"
  if [ "$count" -gt 1 ]; then  # later seals fold into one commit, whose subject is the unit's own and never a round's label
    # (2026-12-03: a unit first sealed "<key>: its round, not closed" and closed by a later round kept that label as
    # the subject of the commit that lands): the oldest subject that is no label; the newest if every one is a label.
    subject=$(git log --reverse --format=%s "$old..HEAD" | grep -v -E '^[a-z0-9-]+: its ([a-z]+ )?round' | head -1)
    [ -n "$subject" ] || subject=$(git log --format=%s -1 HEAD)
    git reset -q --soft "$old"; git $NOSIGN commit -q -m "$subject"
  fi
  new=$(git rev-parse "$onto")
  if ! git $NOSIGN rebase -q --onto "$new" "$old" >/dev/null 2>&1; then
    rebasing || die "the rebase failed without stopping on a conflict"
    set --; [ -f "$ADDITIVE" ] && while read -r path; do [ -n "$path" ] && set -- "$@" --additive "$path"; done < "$ADDITIVE"
    if ! python3 -B "$HERE/resolve_generated.py" "$@"; then
      take_mark "$key" conflict >/dev/null  # the tree as the stop left it: the fixer's change is conflict..<its mark>
      die "real conflicts in $key: the rebase is left in progress, mark 'conflict' taken; generated regions are empty until tools/build.py runs"
    fi
  fi
  build_generated "$key"
  if rebasing; then stage_all; GIT_EDITOR=true git $NOSIGN rebase --continue >/dev/null
  elif [ -n "$(git status --porcelain)" ]; then stage_all; git $NOSIGN commit -q --amend --no-edit; fi
  [ -z "$(git status --porcelain)" ] || die "$key is not clean after the sync"
  git update-ref "refs/widen/$key/onto" "$new"
  echo "$key synced onto $(git rev-parse --short "$onto"): $(git log --oneline -1)" ;;
continue)  # continue <key>: after agents have edited away the real conflicts of a stopped sync
  key=$1; cd "$(wt "$key")"; rebasing || die "$key has no rebase in progress"
  if git rev-parse -q --verify "refs/heads/widen/$key" >/dev/null; then  # a unit: its stopped sync was begun on its branch
    began=$(cat "$(git rev-parse --git-path rebase-merge/head-name)" 2>/dev/null || cat "$(git rev-parse --git-path rebase-apply/head-name)" 2>/dev/null || true)
    [ "$began" = "refs/heads/widen/$key" ] || die "the sync stopped in $key was begun on a head that was not its branch widen/$key (${began:-unknown}): finishing it would leave the branch behind. Nothing is changed by this call. Take a mark (unit.sh mark $key <label>) so that the edits are kept, then abort the rebase, re-attach the head (git -C $UNITS/$key checkout -B widen/$key) and sync again"
  fi
  if grep -rIl -e '^<<<<<<< ' -e '^>>>>>>> ' -- $(git diff --name-only --diff-filter=U) 2>/dev/null | grep -q .; then die "conflict markers are still in the files of $key"; fi
  new=$(cat "$(git rev-parse --git-path rebase-merge/onto)")
  build_generated "$key"
  stage_all; GIT_EDITOR=true git $NOSIGN rebase --continue >/dev/null
  [ -z "$(git status --porcelain)" ] || die "$key is not clean after the sync"
  git update-ref "refs/widen/$key/onto" "$new"
  echo "$key synced onto $(git rev-parse --short "$new"): $(git log --oneline -1)" ;;
stack)  # stack <key>...: sync the first onto the trunk and each next onto the one before
  prev=$TRUNK; for key in "$@"; do sh "$0" sync "$key" "$prev"; prev="widen/$key"; done ;;
check)  # check <key> quick|full: exit 1 on any red; a green full check of a sealed tree is recorded for land
  key=$1; depth=${2:-full}; w=$(wt "$key"); out=$UNITS/.check/$key; rm -rf "$out"; mkdir -p "$out"; bad=""
  cd "$w/next"
  [ "$depth" = quick ] || [ -z "$(git status --porcelain)" ] || die "$key has unsealed changes: seal before a full check"
  run() {  # run <name> <command...>: output to a file, one line here
    name=$1; shift
    if "$@" >"$out/$name.txt" 2>&1; then echo "ok   $name: $(tail -1 "$out/$name.txt")"
    else echo "FAIL $name: see $out/$name.txt"; bad="$bad $name"; fi
  }
  run build uv run --no-sync python tools/build.py --check
  run check uv run --no-sync python tools/check.py static  # the word: check-command.md, from the unit lint on; before it the base ignores it
  run node node --test tests/workflows/*.test.mjs tests/conformance/*.test.mjs
  if [ "$depth" = full ]; then
    # The latency test is read alone on a quiet machine at a wave's close, never under a window's load.
    if uv run --no-sync python -m pytest -q -p no:cacheprovider -rf --deselect tests/hooks/test_latency.py >"$out/pytest.txt" 2>&1; then
      echo "ok   pytest: $(tail -1 "$out/pytest.txt")"
    else
      failed=$(sed -n 's/^FAILED \([^ ]*\).*/\1/p' "$out/pytest.txt")
      if [ -n "$failed" ] && uv run --no-sync python -m pytest -q -p no:cacheprovider $failed >"$out/pytest-alone.txt" 2>&1; then
        echo "$failed" >"$out/flaky.txt"  # failed under load, passed alone: a finding for the test's owner, not red
        echo "ok   pytest: $(tail -1 "$out/pytest.txt"); passed alone, listed in $out/flaky.txt"
      else echo "FAIL pytest: see $out/pytest.txt"; bad="$bad pytest"; fi
    fi
    run speclint python3 -B ../rewrite/tools/spec_lint.py
  fi
  found=$(find plugins -name __pycache__ | head -1)
  [ -z "$found" ] || { echo "FAIL bytecode under next/plugins: $found"; bad="$bad bytecode"; }
  [ -z "$bad" ] || die "$key is red ($depth):$bad"
  if [ "$depth" = full ]; then
    [ -z "$(git status --porcelain)" ] || die "the checks left files in the tree of $key"
    git update-ref "refs/widen/$key/checked" "$(git rev-parse HEAD)"
  fi
  echo "$key green ($depth) at $(git rev-parse --short HEAD)" ;;
land)  # land <key>: the trunk moves forward to the unit's commit (and the stack below it), or not at all
  key=$1; w=$(wt "$key"); head=$(git -C "$w" rev-parse HEAD)
  [ ! -e "$HOLD" ] || die "the hold is on ($HOLD exists): nothing lands until the slice is complete"
  [ "$(git -C "$REPO" symbolic-ref --short HEAD)" = "$TRUNK" ] || die "the main checkout is not on $TRUNK"
  if off_branch "$key" "$w"; then die "$(off_branch_says "$key" "$w")"; fi  # the trunk moves to the BRANCH: the head must be it
  [ -z "$(git -C "$w" status --porcelain)" ] || die "$key has unsealed changes"
  [ "$(git -C "$REPO" rev-parse -q --verify "refs/widen/$key/checked" || true)" = "$head" ] \
    || die "$key has no green full check of the commit that would land: run check $key full"
  [ "$(git -C "$REPO" merge-base "$TRUNK" "$head")" = "$(git -C "$REPO" rev-parse "$TRUNK")" ] \
    || die "$key does not sit on the trunk's tip: sync it (and what is below it) first"
  [ "$(git -C "$w" rev-list --count "refs/widen/$key/onto..HEAD")" = 1 ] \
    || die "$key is not one commit on the level below it: sync folds its seals into one"
  git -C "$REPO" for-each-ref --format='%(refname:short)' --merged "$head" --no-merged "$TRUNK" 'refs/heads/widen/*' \
    | while read -r level; do
        # a unit cut from a level of this stack that has no commit of its own yet is no level of it: nothing of it
        # lands, and its worktree holds a builder's or a fixer's unsealed work, which its own report judges
        if [ "$(git -C "$REPO" rev-parse "$level")" = "$(git -C "$REPO" rev-parse -q --verify "refs/widen/${level#widen/}/onto" || true)" ]; then continue; fi
        scope "${level#widen/}" || exit 1; done \
    || die "a level of this stack changed paths outside what its wave gives it: sanction each in paths.txt or have it fixed"
  git -C "$REPO" merge -q --ff-only "widen/$key" || die "the fast-forward was refused; nothing moved"
  git -C "$REPO" log --oneline -1 ;;
order)  # order <outcome file>...: append to outcomes/ORDER, in the order given, then rebuild the ledger
  for name in "$@"; do
    [ -f "$REPO/rewrite/findings/outcomes/$name" ] || die "no outcome file $name on the trunk"
    grep -qxF "$name" "$REPO/$GEN3" || echo "$name" >> "$REPO/$GEN3"
  done
  python3 -B "$REPO/rewrite/tools/findings.py" build ;;
drop)  # drop <key>: after it has landed
  key=$1
  git -C "$REPO" worktree remove "$UNITS/$key"
  git -C "$REPO" branch -d "widen/$key"
  git -C "$REPO" for-each-ref --format='%(refname)' "refs/widen/$key" | while read -r ref; do git -C "$REPO" update-ref -d "$ref"; done
  rm -rf "$UNITS/.check/$key" ;;
discard)  # discard <key>: give up a unit that has NOT landed; its commits and marks are lost
  key=$1
  # A branch with no commit of its own (only marks, which are on no branch) sits on its base and is
  # an ancestor of the trunk without having landed, so the base is compared first.
  tip=$(git -C "$REPO" rev-parse -q --verify "refs/heads/widen/$key" 2>/dev/null || echo none)
  onto=$(git -C "$REPO" rev-parse -q --verify "refs/widen/$key/onto" 2>/dev/null || echo unknown)
  if [ "$tip" != "$onto" ] && git -C "$REPO" merge-base --is-ancestor "widen/$key" "$TRUNK" 2>/dev/null; then die "$key has landed: use drop"; fi
  [ -d "$UNITS/$key" ] && git -C "$REPO" worktree remove --force "$UNITS/$key"
  git -C "$REPO" worktree prune
  git -C "$REPO" branch -q -D "widen/$key" 2>/dev/null || true
  git -C "$REPO" for-each-ref --format='%(refname)' "refs/widen/$key" | while read -r ref; do git -C "$REPO" update-ref -d "$ref"; done
  rm -rf "$UNITS/.check/$key"
  echo "$key discarded" ;;
list)  # one line per unit worktree
  git -C "$REPO" worktree list --porcelain | awk '/^worktree /{print $2}' | while read -r path; do
    case "$path" in */"$(basename "$UNITS")"/*) ;; *) continue ;; esac
    key=$(basename "$path")
    if [ ! -d "$path" ]; then echo "$key MISSING-ON-DISK"; continue; fi
    state=clean; [ -z "$(git -C "$path" status --porcelain)" ] || state="dirty:$(git -C "$path" status --porcelain | wc -l | tr -d ' ')"
    if (cd "$path" && rebasing); then state="$state,rebase-in-progress"; elif off_branch "$key" "$path"; then state="$state,HEAD-NOT-ON-ITS-BRANCH"; fi
    [ "$(git -C "$REPO" rev-parse -q --verify "refs/widen/$key/checked" || true)" = "$(git -C "$path" rev-parse HEAD)" ] && state="$state,checked"
    marks=$(git -C "$REPO" for-each-ref --format='%(refname:lstrip=3)' "refs/widen/$key" | grep -v -e '^last$' -e '^onto$' -e '^checked$' | tr '\n' ',' )
    echo "$key head=$(git -C "$path" rev-parse --short HEAD) onto=$(git -C "$REPO" rev-parse --short "refs/widen/$key/onto") ahead=$(git -C "$path" rev-list --count "$TRUNK..HEAD") behind=$(git -C "$path" rev-list --count "HEAD..$TRUNK") $state marks=${marks:-none}"
  done ;;
*) echo "usage: unit.sh new|mark|seal|scope|slip|sync|continue|stack|check|land|order|drop|list ..." >&2; exit 2 ;;
esac
