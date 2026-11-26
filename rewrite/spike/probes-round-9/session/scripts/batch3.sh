#!/bin/bash
# Batch 3: faithful replication of the E2RUN-2 measurement, then the P9-16 b/c legs.
set -u
S="~/.vsdd-probes/round-9-session.Dj8xfI"
RUN="$S/scripts/run-leg.sh"

# real plugin copies: as-is and hooks-stripped
rm -rf "$S/realplugin" "$S/realplugin-nohooks"
cp -R ~/dev2/vsdd-factory/next/plugins/vsdd-factory "$S/realplugin"
cp -R "$S/realplugin" "$S/realplugin-nohooks"
rm -rf "$S/realplugin-nohooks/hooks"

mkdir -p "$S/prompts"
# rx: replicate the driver: --settings sandbox false, effort medium, VSDD_* env,
# the story allowed-tools, and a vsdd lookup + env-name census by bare name.
cat > "$S/prompts/rxp.txt" <<'EOF'
In this directory, run exactly one Bash command, exactly:

bash probe3.sh $1

Reply with the command's stdout verbatim, and nothing else.
EOF
for leg in rx1 rx2 rx3; do
  sed "s/\$1/$leg/" "$S/prompts/rxp.txt" > "$S/prompts/$leg.txt"
done

HS="$S/logs/rx1-hookcap"; mkdir -p "$HS"
EXTRA_RX=(VSDD_TEST_TIER=sonnet:low VSDD_FACTORY_HOOKS_CAPTURE="$HS" VSDD_FACTORY_HOOKS_DEBUG=1)

# rx1: real plugin as-is, driver env and flags, FULL inheritance
bash "$RUN" rx1 "$S/project" rx1 NONE "Workflow Agent Bash Read Write Edit Glob Grep" \
  '{"sandbox":{"enabled":false}}' 0.30 "$S/realplugin" "${EXTRA_RX[@]}"
# rx2: same but hooks stripped from the plugin copy
bash "$RUN" rx2 "$S/project" rx2 NONE "Workflow Agent Bash Read Write Edit Glob Grep" \
  '{"sandbox":{"enabled":false}}' 0.30 "$S/realplugin-nohooks" "${EXTRA_RX[@]}"
# rx3: p9 plugin, driver flags (sandbox settings, effort medium), full inheritance
bash "$RUN" rx3 "$S/project" rx3 NONE "Workflow Agent Bash Read Write Edit Glob Grep" \
  '{"sandbox":{"enabled":false}}' 0.30
echo "batch3 done" >> "$S/queue.log"
