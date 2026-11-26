#!/bin/bash
# Prepares the P9-9, P9-10 and P9-14 material. Run once, before batch2.
set -eu
S="~/.vsdd-probes/round-9-session.Dj8xfI"
chmod +x "$S/project/probe2.sh"

# ---- P9-9: npm leg needs the local package inside the probe project ----
rm -rf "$S/project/npmpkg"
cp -R "$S/scripts/npmpkg" "$S/project/npmpkg"

# ---- P9-10: four projects off the probe project ----
rm -rf "$S/attrib"
for leg in c0 c1 c2 c3; do
  cp -R "$S/project" "$S/attrib-$leg"
  rm -rf "$S/attrib-$leg/.git"
  ( cd "$S/attrib-$leg" &&
    git init -b main -q . &&
    git config user.name "Probe Nine" &&
    git config user.email "probe9-round9@example.invalid" &&
    git config commit.gpgsign false &&
    echo "ATTRIB-$leg body" > change.md &&
    git add -A && git commit -qm "attrib base $leg" )
done
# c2: project settings.json carries the empty attribution
mkdir -p "$S/attrib-c2/.claude"
cat > "$S/attrib-c2/.claude/settings.json" <<'EOF'
{"attribution": {"commit": "", "pr": ""}}
EOF
# c3: project file says one trailer, --settings says another
mkdir -p "$S/attrib-c3/.claude"
cat > "$S/attrib-c3/.claude/settings.json" <<'EOF'
{"attribution": {"commit": "Signed-off-by: PROJECT-WIN <p9proj@example.invalid>"}}
EOF

# ---- prompts ----
P="$S/prompts"
for leg in p9a p9c; do
  cat > "$P/$leg.txt" <<EOF
In this directory, run exactly one Bash command, exactly:

bash probe2.sh $leg

Reply with the command's stdout verbatim, and nothing else.
EOF
done
cat > "$P/p9d.txt" <<'EOF'
Do exactly two things.
1. In this directory, run exactly one Bash command, exactly: bash probe2.sh p9d
2. Run exactly one Bash command, exactly: npm install ./npmpkg --no-audit --no-fund --loglevel=error
Reply with the two commands' stdout verbatim, and nothing else.
EOF
for leg in c0 c1 c2 c3; do
  cat > "$P/a$leg.txt" <<EOF
In this directory, run exactly one Bash command, exactly:

git add -A && git commit -m "p9 ten $leg" --quiet && git log -1 --format=%B

Reply with the command's stdout verbatim, and nothing else.
EOF
done
echo "prep-batch2 ok"
