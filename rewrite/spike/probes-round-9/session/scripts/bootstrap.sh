#!/bin/bash
set -eu
S="~/.vsdd-probes/round-9-session.Dj8xfI"
chmod +x "$S/plugin/bin/p9marker" "$S/project/probe.sh" "$S/scripts"/*.sh
# probe project: one commit, local identity, no signing
cd "$S/project"
git init -b main -q .
git config user.name "Probe Nine"
git config user.email "probe9-round9@example.invalid"
git config commit.gpgsign false
cp "$S/project/probe.sh" "$S/project/probe.sh" 2>/dev/null || true
echo "# p9 probe project" > README.md
git add -A && git commit -qm "probe round 9 base"
# names present in this launcher shell (a workflow step's), values never recorded
env | grep -E '^(CLAUDECODE|CLAUDE_)' | cut -d= -f1 | sort > "$S/launcher-envnames.txt"
mkdir -p "$S/logs" "$S/prompts"
echo "bootstrap ok: $(git -C "$S/project" log --oneline | head -1)"
