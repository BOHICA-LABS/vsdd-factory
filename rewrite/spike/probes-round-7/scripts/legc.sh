#!/bin/bash
# Round-7 leg C: git worktree add under the Bash sandbox, one variant per repo.
S=/Users/jmagady/.vsdd-probes/round-7.JcdxM2
for v in c0 c1 c2 c3 c4; do
  case $v in
    c0) EXTRA='{"sandbox":{"enabled":true}}';;
    c1) EXTRA='{"sandbox":{"enabled":true},"permissions":{"allow":["Bash(git worktree add:*)","Bash(git -C .wt/x commit:*)","Bash(mkdir -p .git/worktrees/manual-probe)"]}}';;
    c2) EXTRA='{"sandbox":{"enabled":true,"excludedCommands":["git"]}}';;
    c3) EXTRA='{"sandbox":{"enabled":true,"excludedCommands":["sh","bash"]}}';;
    c4) EXTRA='NONE';;
  esac
  echo "$v: settings=$EXTRA" >> "$S/logs/legc.log"
  "$S/scripts/run-leg.sh" "legc-$v" "$S/projc-$v" "$S/prompts/legc.txt" "$EXTRA" sonnet low 1
  echo "$v rc=$(cat "$S/logs/legc-$v-rc.txt" 2>/dev/null)" >> "$S/logs/legc.log"
done
