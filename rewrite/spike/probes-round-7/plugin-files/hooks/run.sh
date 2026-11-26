#!/bin/sh
# Round-7 probe hook. Fails loudly when uv is missing (exit 2 = non-blocking
# failure, visible in the platform's hook error), so a silent hookless run
# cannot be mistaken for a proven negative.
if ! command -v uv >/dev/null 2>&1; then
  echo "p7: uv is not installed, so the probe hook cannot run. Install uv and retry." >&2
  exit 2
fi
exec uv run --quiet --script "${CLAUDE_PLUGIN_ROOT}/hooks/runner.py"
