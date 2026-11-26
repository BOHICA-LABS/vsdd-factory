#!/bin/sh
if ! command -v uv >/dev/null 2>&1; then
  echo "p9s: uv is not installed, so the probe hook cannot run. Install uv and retry." >&2
  exit 2
fi
exec uv run --quiet --script "${CLAUDE_PLUGIN_ROOT}/hooks/runner.py"
