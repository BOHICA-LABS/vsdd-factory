#!/bin/bash
# mkpathprompt.sh <leg>: prompt for one PATH-probe leg
S="~/.vsdd-probes/round-9-session.Dj8xfI"
mkdir -p "$S/prompts"
cat > "$S/prompts/$1.txt" <<EOF
In this directory, run exactly one Bash command, exactly:

bash probe.sh $1

Then reply with the command's stdout verbatim, and nothing else.
EOF
