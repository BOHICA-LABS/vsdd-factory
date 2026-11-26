#!/bin/bash
# Batch 6: p9a redo; a0/a1 redo with a change step so a commit exists.
set -u
S="~/.vsdd-probes/round-9-session.Dj8xfI"
RUN="$S/scripts/run-leg.sh"
names="$S/scripts/names15.txt"
SANDBOX_OFF='{"sandbox":{"enabled":false}}'

for i in 0 1 2 3; do
  leg="a$i"
  cat > "$S/prompts/$leg.txt" <<EOF
Make one change and one commit. Run exactly one Bash command, exactly:

echo "change for $leg" >> change.md && git add -A && git commit -q -m "p9 ten $leg" && git log -1 --format=%B

Reply with the command's stdout and stderr verbatim, and nothing else.
EOF
done

bash "$RUN" p9a "$S/project" p9a "$names" "Bash" "$SANDBOX_OFF" 0.15
bash "$RUN" a0 "$S/attrib-c0" a0 "$names" "Bash" "$SANDBOX_OFF" 0.15
bash "$RUN" a1 "$S/attrib-c1" a1 "$names" "Bash" '{"sandbox":{"enabled":false},"attribution":{"commit":"","pr":""}}' 0.15
bash "$RUN" a2 "$S/attrib-c2" a2 "$names" "Bash" "$SANDBOX_OFF" 0.15
bash "$RUN" a3 "$S/attrib-c3" a3 "$names" "Bash" '{"sandbox":{"enabled":false},"attribution":{"commit":""}}' 0.15
echo "batch6 done" >> "$S/queue.log"
