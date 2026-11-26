#!/bin/bash
# Batch 4: rx3 redo, spot singles, the subagent census and the workflow leg.
set -u
S="~/.vsdd-probes/round-9-session.Dj8xfI"
RUN="$S/scripts/run-leg.sh"
MK="$S/scripts/mkpathprompt.sh"
sets_dir="$S/scripts/sets"

# rx3 redo (no stray dash argument)
bash "$RUN" rx3 "$S/project" rx3 NONE "Workflow Agent Bash Read Write Edit Glob Grep" \
  '{"sandbox":{"enabled":false}}' 0.30

# spot singles: one representative variable removed per leg
for n in CLAUDECODE CLAUDE_CODE_SESSION_ID CLAUDE_CODE_MESSAGING_SOCKET CLAUDE_CODE_EXECPATH; do
  id="one-$n"
  echo "$n" > "$sets_dir/$id.txt"
  "$MK" "$id"
  bash "$RUN" "$id" "$S/project" "$id" "$sets_dir/$id.txt" "Bash" - 0.12
done

# subagent census and workflow leg (both with full inheritance)
cat > "$S/prompts/agenv.txt" <<'EOF'
Do exactly two things.
1. In this directory, run exactly one Bash command, exactly: bash probe.sh agenv-main
2. Use the Agent tool exactly once, dispatching agent type p9:worker with exactly this task: "In this directory, run exactly one Bash command, exactly: bash probe.sh agenv-subagent - then return its stdout verbatim."
Reply with both stdouts verbatim, and nothing else.
EOF
bash "$RUN" agenv "$S/project" agenv NONE "Bash, Agent" - 0.20

cat > "$S/prompts/wfleg.txt" <<'EOF'
/p9:envdump
EOF
bash "$RUN" wfleg "$S/project" wfleg NONE "Workflow Agent Bash Read Write Edit Glob Grep" - 0.25
echo "batch4 done" >> "$S/queue.log"
