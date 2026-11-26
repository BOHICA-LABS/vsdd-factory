#!/bin/bash
# Batch 5a: P9-9 (four EXECPATH contexts) and P9-10 (attribution pair set).
set -u
S="~/.vsdd-probes/round-9-session.Dj8xfI"
RUN="$S/scripts/run-leg.sh"
names="$S/scripts/names15.txt"

# ---- P9-9: person-like launch (the 15 names removed), no sandbox ----
SANDBOX_OFF='{"sandbox":{"enabled":false}}'
# p9a: the session's own Bash child
bash "$RUN" p9a "$S/project" p9a "$names" "Bash" "$SANDBOX_OFF" 0.15
# p9c: a workflow step's Bash child
cat > "$S/prompts/p9c.txt" <<'EOF'
/p9:envdump2
EOF
bash "$RUN" p9c "$S/project" p9c "$names" "Workflow Agent Bash Read Write Edit Glob Grep" "$SANDBOX_OFF" 0.25
# p9d: a sandboxed call, then an npm install and its lifecycle child
cat > "$S/prompts/p9d.txt" <<'EOF'
Do exactly three things.
1. In this directory, run exactly one Bash command, exactly: bash probe2.sh p9d-sandboxed
2. Run exactly one Bash command, exactly: npm install ./npmpkg --no-audit --no-fund --loglevel=error --cache ./npmcache
3. Run exactly one Bash command, exactly: echo NPM-DONE
Reply with the commands' stdout verbatim, and nothing else.
EOF
bash "$RUN" p9d "$S/project" p9d "$names" "Bash" '{"sandbox":{"enabled":true}}' 0.25
echo "batch5a done" >> "$S/queue.log"
