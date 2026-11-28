#!/bin/bash
# Every check on the main checkout, each one's output in its own file; a summary line per check.
OUT=/Users/jmagady/dev2/vsdd-factory-units/.check/main
R=/Users/jmagady/dev2/vsdd-factory
cd "$R/next" || exit 2
mkdir -p "$OUT"
echo "start $(date '+%H:%M:%S') load $(uptime | sed 's/.*averages: //')" > "$OUT/summary.txt"
run() { name=$1; shift; "$@" > "$OUT/$name.txt" 2>&1; code=$?; echo "$name exit=$code $(tail -1 "$OUT/$name.txt" | cut -c1-200)" >> "$OUT/summary.txt"; }
run build_check uv run --no-sync python -B tools/build.py --check
run check uv run --no-sync python -B tools/check.py
run node_workflows sh -c 'node --test tests/workflows/*.test.mjs'
run node_conformance node --test tests/conformance/conformance.test.mjs
run pytest uv run --no-sync python -B -m pytest -q -p no:cacheprovider -rf --deselect tests/hooks/test_latency.py
run latency uv run --no-sync python -B -m pytest -q -p no:cacheprovider tests/hooks/test_latency.py
cd "$R" || exit 2
run spec_lint python3 -B rewrite/tools/spec_lint.py
run coverage python3 -B rewrite/tools/sections.py coverage
run next_yml python3 -B rewrite/tools/gen_next_yml.py --check
run next_yml_tests python3 -B rewrite/tools/test_gen_next_yml.py
echo "pycache under plugins: $(find "$R/next/plugins" -name __pycache__ | wc -l | tr -d ' ')" >> "$OUT/summary.txt"
echo "end $(date '+%H:%M:%S') load $(uptime | sed 's/.*averages: //')" >> "$OUT/summary.txt"
