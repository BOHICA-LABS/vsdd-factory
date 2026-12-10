"""The round co-final-product-454: ORCH-2260's naming, at unit weight.

The played two-cycle world is the played test of
tests/unit/test_co_final_product_434_round.py
(test_two_open_cycles_the_line_names_the_cycle_the_step_takes); what stands
here is the check's own word: with two cycles open the verify step carries
the hotfix's id in ``args.cycle`` (routes.second_cycle, Row 5), the check
names that cycle's decision alone, and its step spells the verifier's own
argument word ``cycle=<id>`` — the slash workflow's arguments are
``key=value`` words and any other word is refused before its first step
(workflows/verify.js parseArgs; rewrite/spec/workflows/verify.md,
"Any other word is refused") — for the bare command takes the open cycle
that is no hotfix (surveys.pick_cycle). The stop of the round's first
confirm, measured on mark 3b7da6ac and again on the base 160da15c through
the shipped verifier (tests/workflows/verify_scenario.mjs::runVerify): the
line's former ``--cycle <id>`` spelling ends the run failed before any
step, its accepted twin ``cycle=<id>`` runs. Measured on the base
160da15c, 2026-12-10.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

from tests.unit import survey_build_project as sbp
from tests.unit.story_progress import CYCLE
from tests.unit.test_co_final_product_434_round import CODE, _git

HOTFIX = "hotfix-1.2.1"


def _two_stale_cycles(tmp_path):
    """Two open cycles, each with a release decision that reads stale: the
    product cycle c-1 (the decision bound to a branch of its own) and the
    hotfix (opened through the store's real doors, the landed builder's
    shape, its decision bound to the hotfix branch); one commit lands, and
    both refs move with it."""
    from vsdd.state.decisions import decision_open, decision_status

    root = sbp.make(tmp_path)
    head = _git(root, "rev-parse", "HEAD")
    _git(root, "branch", "release-line", head)
    _git(root, "branch", "hotfix/1.2.1", head)
    hotfix = sbp.open_hotfix(root)
    assert hotfix == HOTFIX
    decision_open(root, cycle=CYCLE, kind="release", digest=head,
                  ref="refs/heads/release-line", packet="# release\n")
    decision_open(root, cycle=hotfix, kind="release", digest=head,
                  ref="refs/heads/hotfix/1.2.1", packet="# release\n")
    _git(root, "-c", "user.email=t@example.invalid", "-c", "user.name=T",
         "commit", "-q", "--allow-empty", "-m", "one more")
    newer = _git(root, "rev-parse", "HEAD")
    _git(root, "branch", "-f", "release-line", newer)
    _git(root, "branch", "-f", "hotfix/1.2.1", newer)
    assert decision_status(root, f"release@{CYCLE}") == "stale"
    assert decision_status(root, f"release@{hotfix}") == "stale"
    return root


def _named_step_words(root, obj):
    """The check's one problem line for ``obj`` and the words its step puts
    after ``run /vsdd-factory:verify`` — the step as a session would type
    it."""
    from vsdd.state.status_checks import checks

    found = [p for p in checks(root, obj, None) if p["code"] == CODE]
    assert len(found) == 1, found
    text = found[0]["text"]
    marker = "run /vsdd-factory:verify"
    cut = text.rindex(marker) + len(marker)
    return found, text[cut:].strip()


def test_the_line_names_the_cycle_the_steps_args_name(tmp_path):
    root = _two_stale_cycles(tmp_path)
    obj = {"condition": "ready", "problems": [], "locks": [], "cycle": {},
           "next": {"kind": "workflow", "command": "verify",
                    "args": {"cycle": HOTFIX}}}
    found, _words = _named_step_words(root, obj)
    # the step takes the hotfix: its decision's line alone, the step named
    # with the verifier's own argument word, which the bare command would
    # not take
    assert found[0]["text"].endswith(
        f"run /vsdd-factory:verify cycle={HOTFIX}"), found
    assert found[0]["fix"] == (
        f"run /vsdd-factory:verify cycle={HOTFIX}: it verifies the cycle "
        "again and opens the release decision anew at what the ref names")


def test_a_step_that_names_no_cycle_names_every_decision(tmp_path):
    from vsdd.state.status_checks import checks

    root = _two_stale_cycles(tmp_path)
    obj = {"condition": "ready", "problems": [], "locks": [], "cycle": {},
           "next": {"kind": "workflow", "command": "verify", "args": {}}}
    found = [p for p in checks(root, obj, None) if p["code"] == CODE]
    # the words of the base: a step with no cycle of its own names the
    # stale decision of every open cycle, bare
    assert [p["text"].endswith("run /vsdd-factory:verify")
            for p in found] == [True, True], found
    assert all("cycle=" not in p["text"] for p in found), found
    assert all("cycle=" not in p["fix"] for p in found), found


def test_the_line_typed_runs_through_the_shipped_verifier(
        tmp_path, monkeypatch):
    """The bound of the round, at the argument door: the words the line
    puts after ``/vsdd-factory:verify``, typed as printed, run through the
    shipped verifier's own argument check; the former ``--cycle`` spelling
    is refused there, so this test is red without the product's ``cycle=``
    word. The frame is the landed pytest-to-node harness of
    test_co_final_product_270_round.py: the shipped
    tests/workflows/verify_scenario.mjs drives workflows/verify.js with
    stubs; no session of any kind is started."""
    root = _two_stale_cycles(tmp_path)
    obj = {"condition": "ready", "problems": [], "locks": [], "cycle": {},
           "next": {"kind": "workflow", "command": "verify",
                    "args": {"cycle": HOTFIX}}}
    _found, words = _named_step_words(root, obj)
    # the line's step is one word of the verifier's own named form
    assert words == f"cycle={HOTFIX}", words

    node = shutil.which("node")
    if not node:
        raise AssertionError("node is not on PATH; the node harness cannot "
                             "run")
    next_dir = Path(__file__).resolve().parents[2]

    def _typed(step_words):
        script = tmp_path / "typed_line.mjs"
        script.write_text(
            "import { pathToFileURL } from 'node:url'\n"
            "const NEXT = '__NEXT__'\n"
            "const WORDS = __WORDS__\n"
            "const scenario = await import(pathToFileURL(NEXT +\n"
            "    '/tests/workflows/verify_scenario.mjs').href)\n"
            "const run = await scenario.runVerify({ args: WORDS })\n"
            "process.stdout.write(JSON.stringify({ status:\n"
            "  run.result.status, summary: run.result.summary,\n"
            "  refused: String(run.result.summary || '')\n"
            "    .includes('is not an argument') }))\n"
            .replace("__NEXT__", str(next_dir))
            .replace("__WORDS__", json.dumps(step_words)),
            encoding="utf-8")
        proc = subprocess.run([node, str(script)], cwd=next_dir,
                              capture_output=True, text=True, timeout=120,
                              stdin=subprocess.DEVNULL,
                              env={**os.environ, "HOME": str(tmp_path)})
        assert proc.returncode == 0, (
            f"the node harness failed:\n{proc.stdout}\n{proc.stderr}")
        return json.loads(proc.stdout)

    typed = _typed(words)
    # the line typed as printed is not refused at the argument door: it
    # reads its cycle and runs (the stub scenario answers needs_human)
    assert typed["refused"] is False, typed
    assert typed["status"] != "failed", typed
    # the spelling the line formerly printed is refused whole, the stop's
    # own mechanism (the spec's "Any other word is refused")
    old = _typed(f"--cycle {HOTFIX}")
    assert old["refused"] is True, old
    assert old["status"] == "failed", old
