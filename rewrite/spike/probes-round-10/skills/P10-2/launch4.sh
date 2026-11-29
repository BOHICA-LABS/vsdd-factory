#!/bin/bash
# Probe P10-2, leg r4: as launch.sh, with four stand-in servers under the names the platform gives a plugin's own servers.
# usage: launch.sh LEG BUDGET [PROJECT DIRECTORY NAME, default project] [PLUGIN DIRECTORY NAME, default plugin]
# Strips every variable a running Claude Code session exported to this shell (names recorded, never a value);
# CLAUDE_CONFIG_DIR and a person's sign-in or provider variables stay, as tests/e2e/probe.py keeps them.
set -u
S="$(cd "$(dirname "$0")" && pwd)"
LEG="$1"; BUDGET="$2"; PROJECT="${3:-project}"; PLUGIN="${4:-plugin}"
UNSET_ARGS=()
for v in $(env | awk -F= '/^(CLAUDECODE$|CLAUDE_)/ {print $1}' | sort); do
  case "$v" in
    CLAUDE_CONFIG_DIR|CLAUDE_CODE_OAUTH_TOKEN|CLAUDE_CODE_USE_*) continue ;;
    CLAUDE_CODE_SKIP_*_AUTH) continue ;;
  esac
  UNSET_ARGS+=("-u" "$v"); echo "$v" >> "$S/logs/$LEG-envnames.txt"
done
for v in $(env | awk -F= '/^VSDD_/ {print $1}'); do UNSET_ARGS+=("-u" "$v"); done
mkdir -p "$S/hooks/$LEG"
cd "$S/$PROJECT" || exit 9
date '+started %H:%M:%S' > "$S/logs/$LEG-times.txt"
env ${UNSET_ARGS[@]+"${UNSET_ARGS[@]}"} \
  CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 \
  VSDD_FACTORY_HOOKS_CAPTURE="$S/hooks/$LEG" VSDD_FACTORY_HOOKS_DEBUG=1 \
  PATH="$S/$PLUGIN/bin:$PATH" \
  claude -p "$(cat "$S/prompt.txt")" \
  --plugin-dir "$S/$PLUGIN" --permission-mode default \
  --allowedTools "Agent Read Write Edit Glob Grep WebSearch WebFetch mcp__plugin_vsdd-factory_perplexity__perplexity_search mcp__plugin_vsdd-factory_perplexity__perplexity_ask mcp__plugin_vsdd-factory_perplexity__perplexity_research mcp__plugin_vsdd-factory_perplexity__perplexity_reason mcp__plugin_vsdd-factory_tavily__tavily_search mcp__plugin_vsdd-factory_tavily__tavily_extract mcp__plugin_vsdd-factory_tavily__tavily_crawl mcp__plugin_vsdd-factory_tavily__tavily_map mcp__plugin_vsdd-factory_tavily__tavily_research mcp__plugin_vsdd-factory_context7__resolve-library-id mcp__plugin_vsdd-factory_context7__query-docs" \
  --settings '{"sandbox":{"enabled":false}}' \
  --setting-sources project,local --strict-mcp-config --mcp-config "$S/mcp4.json" \
  --model sonnet --effort medium --max-budget-usd "$BUDGET" \
  --output-format json < /dev/null \
  > "$S/logs/$LEG-result.json" 2> "$S/logs/$LEG-stderr.txt"
echo "$?" > "$S/logs/$LEG-rc.txt"
date '+ended %H:%M:%S' >> "$S/logs/$LEG-times.txt"
echo "LEG $LEG done rc=$(cat "$S/logs/$LEG-rc.txt")"
