#!/bin/bash
# Batch 1: the P9-16 controls and first split, plus the P9-2 pair.
set -u
S="~/.vsdd-probes/round-9-session.Dj8xfI"
RUN="$S/scripts/run-leg.sh"
MK="$S/scripts/mkpathprompt.sh"

sets_dir="$S/scripts/sets"
mkdir -p "$sets_dir" "$S/logs"

# H1 = first 8 names, H2 = last 7 (see names15.txt)
head -8  "$S/scripts/names15.txt" > "$sets_dir/H1.txt"
tail -7  "$S/scripts/names15.txt" > "$sets_dir/H2.txt"

# --- P9-16 controls ---
"$MK" g0
bash "$RUN" g0 "$S/project" g0 NONE "Bash" - 0.15

"$MK" g1
bash "$RUN" g1 "$S/project" g1 "$S/scripts/names15.txt" "Bash" - 0.15

# --- first split ---
"$MK" hA
bash "$RUN" hA "$S/project" hA "$sets_dir/H1.txt" "Bash" - 0.15

"$MK" hB
bash "$RUN" hB "$S/project" hB "$sets_dir/H2.txt" "Bash" - 0.15

# --- P9-2 pair: sandbox on then its unsandboxed control ---
mkdir -p "$S/p92/p9round9-sessgp"
cat > "$S/prompts/p92a.txt" <<'EOF'
Do exactly two things. 1. Use the Write tool to create the file /tmp/p9round9-sessgp/note.md containing exactly the single line SANDNOTE-P9-OK. 2. Run exactly one Bash command, exactly: cat /tmp/p9round9-sessgp/note.md; echo "TMPDIR=$TMPDIR"; ls -la /tmp/p9round9-sessgp 2>&1
Then reply with the Bash command's stdout verbatim, and nothing else.
EOF
cp "$S/prompts/p92a.txt" "$S/prompts/p92b.txt"
bash "$RUN" p92a "$S/project" p92a NONE "Bash, Write" '{"sandbox":{"enabled":true}}' 0.20
bash "$RUN" p92b "$S/project" p92b NONE "Bash, Write" '{"sandbox":{"enabled":false}}' 0.20
echo "batch1 done" >> "$S/queue.log"
