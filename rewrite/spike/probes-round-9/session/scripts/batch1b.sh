#!/bin/bash
# Batch 1b: rerun of the legs the empty-array bug killed.
set -u
S="~/.vsdd-probes/round-9-session.Dj8xfI"
RUN="$S/scripts/run-leg.sh"
MK="$S/scripts/mkpathprompt.sh"

"$MK" g0
bash "$RUN" g0 "$S/project" g0 NONE "Bash" - 0.15

mkdir -p "$S/p92/p9round9-sessgp"
cat > "$S/prompts/p92a.txt" <<'EOF'
Do exactly two things. 1. Use the Write tool to create the file /tmp/p9round9-sessgp/note.md containing exactly the single line SANDNOTE-P9-OK. 2. Run exactly one Bash command, exactly: cat /tmp/p9round9-sessgp/note.md; echo "TMPDIR=$TMPDIR"; ls -la /tmp/p9round9-sessgp 2>&1
Then reply with the Bash command's stdout verbatim, and nothing else.
EOF
cp "$S/prompts/p92a.txt" "$S/prompts/p92b.txt"
bash "$RUN" p92a "$S/project" p92a NONE "Bash, Write" '{"sandbox":{"enabled":true}}' 0.20
bash "$RUN" p92b "$S/project" p92b NONE "Bash, Write" '{"sandbox":{"enabled":false}}' 0.20
echo "batch1b done" >> "$S/queue.log"
