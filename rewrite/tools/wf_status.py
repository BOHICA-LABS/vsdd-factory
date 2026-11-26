#!/usr/bin/env python3
"""Says which step each background workflow of the orchestrating session is on.

Usage: python3 rewrite/tools/wf_status.py <run id>:<name> [...]
A run id is the `wf_...` id a Workflow launch prints. Reads the journals the platform keeps for the
session that launched them; standard library only. A run whose journal shows no step running has
finished or was lost: its result, if it finished, is in the notification and in its output file.
"""
import json
import os
import sys
import time

BASE = os.path.expanduser(
    os.environ.get('WF_SESSION_DIR')
    or '~/.claude/projects/-Users-jmagady-dev2-vsdd-factory/f468fc16-2190-4e04-8bbb-50654bb31906/subagents/workflows'
)


def main() -> int:
    for pair in sys.argv[1:]:
        run, _, name = pair.partition(':')
        folder = os.path.join(BASE, run)
        journal = os.path.join(folder, 'journal.jsonl')
        if not os.path.exists(journal):
            print(f'{name or run:18s} no journal at {folder}')
            continue
        started, done = [], set()
        for line in open(journal, encoding='utf-8'):
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if record.get('type') == 'started':
                started.append((record.get('agentId'), record.get('label')))
            elif record.get('type') == 'result':
                done.add(record.get('agentId'))
        running = [(a, l) for a, l in started if a not in done]
        newest = 0.0
        for agent, _label in running:
            path = os.path.join(folder, f'agent-{agent}.jsonl')
            if os.path.exists(path):
                newest = max(newest, os.path.getmtime(path))
        age = f'{int((time.time() - newest) / 60)} min ago' if newest else 'no transcript'
        labels = ', '.join(sorted({l for _a, l in running})) or 'nothing (finished, or lost)'
        print(f'{name or run:18s} steps done {len(done):2d}; running: {labels[:110]} (last write {age})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
