"""The tie (ORCH-54's ruling, part 4): ONE test holds the label the shipped
prelude writes and the label the spike-bounds rule reads to one form, so the
two sides cannot drift again. The label is the one the real ``runSpike`` in
``workflow-lib/prelude.js`` builds for a step's spike, taken by running a
toy workflow in the workflow harness (node); the reader is the rule's own
:func:`vsdd.rules.spike_bounds.read_label`. Break either side's form alone
and this test fails; the break table
``next/tests/hooks/spike_label_breaks.json`` measures exactly that."""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

from vsdd.rules.spike_bounds import read_label

NEXT = Path(__file__).resolve().parents[2]
HARNESS = NEXT / "tests" / "workflows" / "harness.mjs"

#: The step key the toy build step's spike is served for: the toy's workflow
#: name, its subject and the first attempt.
STEP_KEY = "toy-build/S-1.01/build.1"

# The label is taken the way the platform takes it: the toy workflow runs in
# the harness (the real prelude, markers and all), a step asks for a spike,
# and the spike-runner call's label and prompt are the run's answer. Copied
# from tests/workflows/universal.test.mjs's spike-wrapper test, minus the
# assertions this file makes on the Python side.
PROGRAM = r"""
import path from 'node:path'
const harness = await import(process.argv[2])
const runWorkflow = harness.runWorkflow
const minimal = harness.minimal
const surveyConfig = harness.surveyConfig
const TOYS = path.join(path.dirname(process.argv[2]), 'toys')
// The survey (a relay) is answered like universal.test.mjs's okStub: ok, the
// run and directories named, the canned config, no units.
const surveyAnswer = (prompt, opts) => {
  const v = minimal(opts.schema)
  if (v && typeof v === 'object') {
    if ('ok' in v) v.ok = true
    if (Array.isArray(v.units)) v.units = []
    if (v.config) v.config = surveyConfig()
    if ('run_id' in v) v.run_id = v.run_id || 'r1'
    if ('project_dir' in v) v.project_dir = v.project_dir || '/proj'
    if ('plugin_root' in v) v.plugin_root = v.plugin_root || '/plugin'
  }
  return v
}
const promptMethod = (prompt) => {
  const m = /^Method: (\S+)\./m.exec(prompt)
  return m ? m[1] : 'm'
}
const DONE_GATE = (subject) => ({ ok: true, gate: 'green', subject, passed: true, sha: 'h1', evidence: 'e', failures: [] })
const buildAttempt = (prompt, opts) => {
  const v = minimal(opts.schema)
  Object.assign(v, {
    step: { run: 'r1', workflow: 'toy-build', name: opts.label.includes('#1') ? 'build' : 'build-retry1', subject: 'S-1.01', attempt: 1, method: promptMethod(prompt) },
    status: 'done',
    head: 'h1',
    gates: [DONE_GATE('S-1.01')],
    data: {},
  })
  return v
}
const buildFirst = (prompt, opts) => {
  if (opts.label.includes('· build #')) {
    const v = buildAttempt(prompt, opts)
    v.status = 'needs_spike'
    v.spike_request = { question: 'which serializer?', why_blocking: 'undocumented format', kind: 'experiment' }
    v.gates = []
    return v
  }
  return buildAttempt(prompt, opts)
}
const run = await runWorkflow('toy-build', {
  args: { request: 'r' },
  agents: {
    'S-1.01 · build #1': buildFirst,
    'S-1.01 · build-retry1 #1': buildAttempt,
    'vsdd-factory:spike-runner': () => ({
      ledger_id: 'SP-001', question: 'which serializer?', verdict: 'confirmed',
      answer: 'csv', method: 'probe', evidence: ['e'], confidence: 0.9, cached: false,
    }),
    'vsdd-factory:clerk': surveyAnswer,
    '*': (p, o) => {
      const v = minimal(o.schema)
      if (v && typeof v === 'object' && 'ok' in v) v.ok = true
      return v
    },
  },
  workflows: { 'vsdd-factory:story': path.join(TOYS, 'toy-story.js') },
})
if (run.error) {
  console.error('the toy run failed: ' + String(run.error))
  process.exit(3)
}
const call = run.calls.find((c) => c.agentType === 'vsdd-factory:spike-runner')
if (!call) {
  console.error('the toy run served no spike')
  process.exit(4)
}
process.stdout.write('TIE ' + JSON.stringify({ label: call.label, prompt: call.prompt }) + '\n')
"""


@pytest.fixture(scope="module")
def spike_call() -> dict:
    """The label and prompt of the spike call the real prelude builds, in
    one toy run of the workflow harness."""
    with tempfile.TemporaryDirectory(prefix="spike-label-tie-") as scratch:
        program = Path(scratch) / "tie.mjs"
        program.write_text(PROGRAM, encoding="utf-8")
        done = subprocess.run(
            ["node", str(program), str(HARNESS)],
            cwd=str(NEXT),
            capture_output=True,
            text=True,
            timeout=300,
        )
    if done.returncode != 0:
        raise AssertionError(
            f"the harness run exited {done.returncode}: {done.stderr[-800:]}"
        )
    lines = [line for line in done.stdout.splitlines() if line.startswith("TIE ")]
    assert len(lines) == 1, done.stdout
    return json.loads(lines[0][4:])


def _first_run(prompt: str) -> tuple[str, str]:
    """The ``(run, step)`` the prompt's ``First run:`` line carries — the
    same line the method file tells the runner to type."""
    line = next(
        line for line in prompt.splitlines() if line.startswith("First run: ")
    )
    run_match = re.search(r"--run (\S+)", line)
    step_match = re.search(r"--step (\S+)", line)
    assert run_match and step_match, line
    return run_match.group(1), step_match.group(1)


def test_the_prelude_label_is_what_the_rule_reads(spike_call: dict):
    """The reader takes the same run and step key from the real label as the
    prompt's ``First run:`` line gives the runner: one form, two sides."""
    label = spike_call["label"]
    assert label.startswith("spike "), label
    read = read_label(label)
    assert read is not None, label
    from_label_run, from_label_step = read
    from_prompt_run, from_prompt_step = _first_run(spike_call["prompt"])
    assert from_label_run == from_prompt_run
    assert from_label_step == from_prompt_step == STEP_KEY


def test_the_reader_refuses_neither_side_alone(spike_call: dict):
    """The reader's pattern and the writer's form still agree on the shape:
    the label is the step form over a key, not over a question, and the named
    form is no step label."""
    assert re.fullmatch(r"spike \d+ \S+: \S+", spike_call["label"]), spike_call["label"]
    assert read_label("spike open probe") is None
    assert read_label(f"spike 1 r-1: why does {STEP_KEY} hold") is None
