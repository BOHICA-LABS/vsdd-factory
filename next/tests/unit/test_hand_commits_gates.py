"""The gates' listing of hand commits (T-NOTICE; plan
widen/wave-6/hand-commits.md 1.4's rows, 3.3, H1, H2, H9)."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.unit import hub_run_project
from tests.unit import release_cmd_project as rcp
from tests.unit import survey_build_project as sbp
from tests.unit import wave_project
from tests.unit.gate_project import STORY, run_gate
from tests.unit.survey_plan_project import caller_key
from tests.unit.test_gate_green import green_ready
from vsdd.schema import validate
from vsdd.state.store import _registry, schema_of

KEYS = dict(test=f"{sys.executable} tools/junit_runner.py",
            test_report="junit:build/junit.xml")

HAND_LINE = "hand commits in "


class _Sentinel(Exception):
    """The refusal callable's raise, aimed at no test."""


def _vsdd(root, *args: str, key: str | None = None):
    return sbp.vsdd(root, *args, key=key or caller_key(root))


def _git(root, *args: str, author=("Bob Field", "bob@example.test")) -> str:
    done = subprocess.run(
        ["git", "-C", str(root), "-c", f"user.name={author[0]}",
         "-c", f"user.email={author[1]}", *args],
        capture_output=True, text=True, check=True,
    )
    return done.stdout.strip()


def _ready(tmp_path, *, name="proj", remote=True):
    """The wave project with its story delivered and the check commands set;
    with an upstream on the target branch, and a teammate's commit above the
    delivered head."""
    ns = wave_project.make(tmp_path, [STORY], name=name)
    story_file = next((ns.root / ".factory" / "stories").glob(f"*/{STORY}.md"))
    story_file.write_text(story_file.read_text().replace("criticality: medium",
                                                         "criticality: high"))
    wave_project.deliver(ns, STORY, {"tally/blade.py": "x = 1\n"})
    wave_project.set_keys(ns.root, "commands", build="true", lint="true", **KEYS)
    if remote:
        bare = Path(tmp_path) / "bare.git"
        _git(ns.root, "init", "-q", "--bare", str(bare))
        _git(ns.root, "--git-dir", str(bare), "symbolic-ref", "HEAD",
             "refs/heads/develop")
        _git(ns.root, "push", "-q", str(bare), "develop")
        _git(ns.root, "remote", "add", "origin", str(bare))
        _git(ns.root, "config", "branch.develop.remote", "origin")
        _git(ns.root, "fetch", "origin")
        _git(ns.root, "commit", "-qm", "a teammate's commit", "--allow-empty")
        ns.hand = _git(ns.root, "rev-parse", "HEAD")
    return ns


def _wave_gate(ns, *extra: str, run: str | None = None):
    code, out, err = _vsdd(ns.root, "gate", "wave", "--wave", ns.wave,
                           "--run", run or ns.run, "--wait", "120", "--json",
                           *extra)
    return code, (json.loads(out) if out.strip() else {}), err


def _entry(answer) -> dict:
    return (answer["metrics"]["hand_commits"] or [{}])[0]


def _validated(answer, name="gate-result"):
    problems = validate(answer, schema_of(name), _registry())
    assert not problems, problems


# ------------------------------------------------------------------ hg::wave


def test_wave_lists_the_teammates_commit(tmp_path):
    """Row 2, local: the measured answer carries the teammate's commit with
    its patch, and the answer is the schemas' shape."""
    ns = _ready(tmp_path)
    code, answer, err = _wave_gate(ns)
    assert code == 0, (answer, err)
    assert answer["ok"] is True
    _validated(answer)
    _validated(answer, "wave-gate-data")
    rows = answer["metrics"]["hand_commits"]
    assert [one["commit"] for one in rows] == [ns.hand]
    entry = _entry(answer)
    assert set(entry) == {"commit", "author", "subject", "files", "patch"}
    assert entry["author"] == "Bob Field <bob@example.test>"
    assert entry["subject"] == "a teammate's commit"
    patch = Path(entry["patch"])
    assert patch.exists() and patch.name == f"hand.{ns.hand[:12]}.patch"
    assert patch.parent.name == ns.wave, "the patch beside the subject's evidence"
    assert answer["metrics"]["hand_start"]
    assert answer["metrics"]["hand_more"] == 0


def test_patch(tmp_path):
    """Row 2: the patch beside the evidence holds the commit, the author and
    the change (RT T5's shape)."""
    ns = _ready(tmp_path)
    (ns.root / "notes" / "hand.txt").parent.mkdir(exist_ok=True)
    (ns.root / "notes" / "hand.txt").write_text("by hand\n", encoding="utf-8")
    _git(ns.root, "add", "notes/hand.txt")
    _git(ns.root, "commit", "-qm", "a teammate's change")
    ns.hand = _git(ns.root, "rev-parse", "HEAD")
    code, answer, err = _wave_gate(ns)
    assert code == 0, (answer, err)
    assert [one["commit"] for one in answer["metrics"]["hand_commits"]][-1] == ns.hand
    entry = [one for one in answer["metrics"]["hand_commits"]
             if one["commit"] == ns.hand][0]
    text = Path(entry["patch"]).read_text(encoding="utf-8")
    assert text.startswith(f"commit {ns.hand}")
    assert "author Bob Field <bob@example.test>" in text
    assert "+by hand" in text


def test_wave_failed_result_names_the_commit(tmp_path):
    """Row 2: a failed gate names the hand commits in range beside the
    failures (RT T6's line), after the gate's own first failure."""
    ns = _ready(tmp_path)
    wave_project.set_keys(ns.root, "commands", lint="exit 1")
    code, answer, err = _wave_gate(ns)
    assert code == 1, (answer, err)
    assert answer["ok"] is True and answer["passed"] is False
    failures = answer["failures"]
    assert not failures[0].startswith(HAND_LINE), failures
    lines = [one for one in failures if one.startswith(HAND_LINE)]
    assert len(lines) == 1 and ns.hand[:12] in lines[0]


def test_wave_before_limits_the_start(tmp_path):
    """H1: the listing's ``before`` is the wave. W-00 still open while the
    later W-01 stands closed: the gate's listing starts at the baseline —
    W-01's closed round does not cut W-00's range (and the gate refuses a
    closed wave, so a wave never sees its own closure)."""
    ns = _ready(tmp_path)
    from tests.unit import hand_commits_project as hp
    from tests.unit import survey_build_project as sbp

    sbp.plan_waves(ns.root, {"W-00": [STORY], "W-01": [STORY]}, cycle=ns.cycle)
    first = ns.hand
    _git(ns.root, "commit", "-qm", "the closed wave's round", "--allow-empty")
    round_one = _git(ns.root, "rev-parse", "develop")
    hp.close_wave(ns, "W-01", sha=round_one)
    _git(ns.root, "commit", "-qm", "a teammate's commit", "--allow-empty")
    ns.hand = _git(ns.root, "rev-parse", "HEAD")

    ns.wave = "W-00"
    from vsdd.state import runs

    run = runs.run_open(ns.root, workflow="wave", cycle=ns.cycle,
                        session="sess-wave", subject="W-00")["id"]
    code, answer, err = _wave_gate(ns, run=run)
    assert code == 0, (answer, err)
    rows = answer["metrics"]["hand_commits"]
    # the range starts at the baseline: the closed wave's round is inside it
    assert [one["commit"] for one in rows] == [first, round_one, ns.hand], rows


def test_off(tmp_path):
    """Row 3: with no remote the answer carries the three keys with ``[]``,
    ``""`` and 0 — and no patch file is written."""
    ns = _ready(tmp_path, remote=False)
    code, answer, err = _wave_gate(ns)
    assert code == 0, (answer, err)
    assert answer["metrics"]["hand_commits"] == []
    assert answer["metrics"]["hand_start"] == ""
    assert answer["metrics"]["hand_more"] == 0
    hand = ns.root / ".factory" / "local" / "evidence" / "_hand"
    assert not (hand / "refused.json").exists()
    patches = (ns.root / ".factory" / "local" / "evidence" / ns.wave).glob(
        "hand.*.patch")
    assert not list(patches)


def test_wave_served_answer_keeps_the_keys(tmp_path):
    """Rows 2 and 3, served: a second call at the head is served, and the
    served answer carries the keys as they were measured."""
    ns = _ready(tmp_path)
    first_code, first, err = _wave_gate(ns)
    assert first_code == 0, (first, err)
    second_code, second, err = _wave_gate(ns)
    assert second_code == 0, (second, err)
    _validated(second)
    assert ([one["commit"] for one in second["metrics"]["hand_commits"]]
            == [ns.hand])


# -------------------------------------------------------------- hg::rewritten


def _rewritten(ns) -> str:
    """Develop rebuilt beside the listing's start: the start — the commit
    the wave ``W-00`` covered, which its closure records — is no longer an
    ancestor of the head, while the story's base still is."""
    from tests.unit import hand_commits_project as hp

    sbp.plan_waves(ns.root, {"W-00": [STORY], "W-01": [STORY]},
                   cycle=ns.cycle)
    start = _git(ns.root, "rev-parse", "develop")
    hp.close_wave(ns, "W-00", sha=start)
    parent = _git(ns.root, "rev-parse", f"{start}^")
    _git(ns.root, "checkout", "-q", "-B", "develop", parent)
    _git(ns.root, "commit", "-qm", "a replacing commit", "--allow-empty")
    return _git(ns.root, "rev-parse", "develop")


def test_rewritten_refuses_and_the_checkpoint_opens_blocked(tmp_path):
    """The No row: a rewritten range refuses with M-REWRITTEN, exit 1, no
    job and empty metrics; the remedy is the message's, and retried with
    the same run the gate measures and the note it wrote is withdrawn —
    the run's checkpoint opens no blocked decision (3.3; the control with
    no refusal ever noted answers ``partial``). A refusal no remedy has
    answered opens ``blocked`` with the reason ``environment`` (RT P3)."""
    ns = _ready(tmp_path)
    _rewritten(ns)
    from vsdd.state import runs

    wave_run = runs.run_open(ns.root, workflow="wave", cycle=ns.cycle,
                             session="sess-wave", subject=ns.wave)["id"]
    code, answer, err = _wave_gate(ns, run=wave_run)
    assert code == 1, (answer, err)
    assert answer["ok"] is False and answer["passed"] is False
    assert answer["metrics"] == {}
    assert answer["error"].startswith("history_rewritten:"), answer["error"]
    assert "history_rewritten:" in answer["failures"][0]
    refused = ns.root / ".factory" / "local" / "evidence" / "_hand" / "refused.json"
    assert refused.exists()
    record = json.loads(refused.read_text(encoding="utf-8"))
    assert record["run"] == wave_run and record["workflow"] == "wave"

    # The remedy: merge the start on the branch, retried with the same run
    # the message names — the gate measures, and the note it wrote is
    # withdrawn: the checkpoint opens no blocked decision.
    start = _start_of(answer["error"])
    _git(ns.root, "merge", "-q", "-m", "the start restored", start)
    _git(ns.root, "push", "-q", "origin", "develop")
    remedy_code, remedy, rerr = _wave_gate(ns, run=wave_run)
    assert remedy_code == 0, (remedy, rerr)
    assert remedy["ok"] is True and remedy["metrics"]["hand_commits"]
    checkpoint_code, out, cerr = _vsdd(ns.root, "checkpoint", "wave", "--run",
                                       wave_run, "--json")
    assert checkpoint_code == 0, (out, cerr)
    reassessed = json.loads(out)
    assert reassessed["status"] == "partial", reassessed
    assert not [one for one in reassessed["decisions"]
                if str(one.get("id", "")).startswith("blocked.")], reassessed

    # A refusal no remedy has answered opens the blocked decision (RT P3):
    # rewritten again, a fresh run's checkpoint answers ``blocked``.
    parent = _git(ns.root, "rev-parse", f"{start}^")
    _git(ns.root, "checkout", "-q", "-B", "develop", parent)
    _git(ns.root, "commit", "-qm", "a replacing commit again", "--allow-empty")
    second_run = runs.run_open(ns.root, workflow="wave", cycle=ns.cycle,
                               session="sess-wave", subject=ns.wave)["id"]
    code, answer, err = _wave_gate(ns, run=second_run)
    assert code == 1, (answer, err)
    assert answer["error"].startswith("history_rewritten:"), answer["error"]
    checkpoint_code, out, cerr = _vsdd(ns.root, "checkpoint", "wave", "--run",
                                       second_run, "--json")
    assert checkpoint_code == 0, (out, cerr)
    assessed = json.loads(out)
    assert assessed["status"] == "blocked", assessed
    assert assessed["decisions"][0]["id"] == "blocked.W-01"
    from vsdd.state.decisions import decisions_list

    recorded = [record for qualified, record
                in decisions_list(ns.root, cycle=ns.cycle)
                if qualified.startswith("blocked.")]
    assert any("environment" in json.dumps(record) for record in recorded), recorded


def _start_of(error: str) -> str:
    ids = [word for word in error.split() if len(word) == 40
           and all(c in "0123456789abcdef" for c in word)]
    assert ids, error
    return ids[0]


def test_shallow_and_remedies_run_the_fetch_remedy(tmp_path):
    """The No row: a shallow clone answers M-SHALLOW, whose remedy is
    ``git fetch --unshallow``; run, the gate measures (``hg::remedies``)."""
    from vsdd.state.cycles import closure_update

    src = _ready(tmp_path)
    delivered = _git(src.root, "rev-parse", "develop~1")

    def store_base(record):
        record.setdefault("delivery", {})["base"] = delivered

    closure_update(src.root, src.cycle, "wave", src.wave, store_base)
    shallow = tmp_path / "shallow copy"
    _git(tmp_path, "clone", "-q", "--depth", "2", "--no-local",
         str(src.root), str(shallow), author=("a", "a@a"))
    shutil.copytree(src.root / ".factory", shallow / ".factory",
                    dirs_exist_ok=True)
    shallow_ns = SimpleNamespaceLike(shallow, src)
    code, answer, err = _wave_gate(shallow_ns)
    assert code == 1, (answer, err)
    assert answer["error"].startswith("history_unmeasured:"), answer["error"]
    assert "git fetch --unshallow" in answer["error"]
    assert answer["metrics"] == {}

    _git(shallow, "fetch", "--unshallow", "origin")
    remedy_code, remedy, rerr = _wave_gate(shallow_ns)
    assert remedy_code == 0, (remedy, rerr)
    assert remedy["ok"] is True
    assert [one["commit"] for one in remedy["metrics"]["hand_commits"]] == [
        src.hand]


class SimpleNamespaceLike:
    """The bits of a wave project the gate call reads, aimed at a copy."""

    def __init__(self, root, src):
        self.root = root
        self.wave = src.wave
        self.run = src.run
        self.cycle = src.cycle


# ---------------------------------------------------------------- hg::schema


def test_schema_wave_and_wave_gate_data_hold_the_answer(tmp_path):
    """Rows 2 and 3 against the schemas (``hg::schema``): the measured
    answer validates against gate-result and wave-gate-data alike, and the
    three keys stand in ``metrics`` whatever the range holds."""
    ns = _ready(tmp_path)
    code, answer, err = _wave_gate(ns)
    assert code == 0, (answer, err)
    _validated(answer)
    _validated(answer, "wave-gate-data")
    for key in ("hand_commits", "hand_start", "hand_more"):
        assert key in answer["metrics"], answer["metrics"]


# ------------------------------------------------------- the line at the cap


def test_hand_stamp_inserts_the_line_inside_one_cap():
    """H1's stamp at the cap (3.3): a result whose failures were capped —
    24 lines to 19 plus ``and 5 more`` — keeps the hand line second and
    one tail line: the line is not lost, and no ``and <n> more`` stands
    twice or is counted as a failure of its own."""
    from vsdd.gates import gate_wave as GW
    from vsdd.gates import gatelib

    capped = gatelib.capped_failures([f"failure {n}" for n in range(24)])
    assert capped[-1] == "and 5 more"
    hand = GW.HandListing(state="listed", error="", start="a" * 40,
                          head="b" * 40,
                          entries=({"commit": "c" * 40, "author": "Bob <b>"},),
                          more=0)
    output = {"ok": True, "passed": False, "failures": list(capped),
              "metrics": {}}
    GW.hand_stamp(hand, output)
    lines = output["failures"]
    assert len(lines) <= 20
    assert lines[1].startswith("hand commits in ")
    assert sum(one.startswith("hand commits in ") for one in lines) == 1
    assert sum(one.startswith("and ") for one in lines) == 1
    assert lines[-1] == "and 6 more", lines


# -------------------------------------------------------- hg::release (row 2)


def _align_delivered_heads(ns):
    """The fixture's stand-in delivery ids ("merged-1") become the real ids
    the store writes at a real delivery, so the range is measured."""
    from vsdd.state.cycles import closure_update

    def align(record):
        delivery = record.setdefault("delivery", {})
        head_now = str(delivery.get("head", "") or "")
        assert head_now, "the fixture's delivery records its head"
        delivery["merged_sha"] = head_now
        delivery["base"] = head_now

    closure_update(ns.root, ns.cycle, "story", rcp.STORY, align)


def _released(tmp_path):
    """The real ``vsdd release`` published on a remote, the delivery heads
    aligned, and a teammate's commit above the release's landing."""
    ns = rcp.make(tmp_path, remote=True)
    # the test command writes the report the gate reads, and commits
    # nothing: the approved head stays fresh
    from tests.unit.wave_project import set_keys

    report_writer = (
        "import os, xml.etree.ElementTree as ET; "
        "os.makedirs('build', exist_ok=True); "
        "ET.ElementTree(ET.Element('testsuite', {'tests': '1', "
        "'failures': '0'})).write('build/junit.xml')"
    )
    set_keys(ns.root, "commands", build="true", lint="true",
             test=f"{sys.executable} -c \"{report_writer}\"",
             test_report="junit:build/junit.xml")
    code, out, err = _vsdd(ns.root, "release", "--run", ns.run,
                           "--wait", "120", "--json")
    assert code == 0, (out, err)
    answer = json.loads(out)
    assert answer["ok"] and answer["state"] == "published", answer
    _align_delivered_heads(ns)
    _git(ns.root, "commit", "-qm", "a teammate's commit", "--allow-empty")
    ns.hand = _git(ns.root, "rev-parse", "HEAD")
    return ns


def _release_gate(ns, run, *extra: str):
    code, out, err = _vsdd(ns.root, "gate", "release", "--run", run,
                           "--only", "baseline", "--wait", "120", "--json",
                           *extra)
    return code, (json.loads(out) if out.strip() else {}), err


def test_release_lists_the_teammates_commit(tmp_path):
    """hg::release, row 2: the release's own commits are records, and the
    teammate's commit above the landing is the one listed entry, its patch
    beside the cycle's evidence."""
    ns = _released(tmp_path)
    gate_run = rcp.open_run(ns.root, ns.cycle)
    code, answer, err = _release_gate(ns, gate_run)
    assert code == 0, (answer, err)
    _validated(answer, "gate-result")
    rows = answer["metrics"]["hand_commits"]
    assert [one["commit"] for one in rows] == [ns.hand], rows
    entry = rows[0]
    assert entry["author"] == "Bob Field <bob@example.test>"
    assert entry["subject"] == "a teammate's commit"
    patch = Path(entry["patch"])
    assert patch.exists() and patch.name == f"hand.{ns.hand[:12]}.patch"
    assert patch.parent.name == ns.cycle
    assert answer["metrics"]["hand_start"]
    assert answer["metrics"]["hand_more"] == 0


def test_release_failed_result_names_the_commit(tmp_path):
    """hg::release, row 2: a failed release gate names the hand commits
    beside the failures, after the gate's own first failure (RT T6)."""
    ns = _released(tmp_path)
    from tests.unit.wave_project import set_keys

    set_keys(ns.root, "commands", lint="exit 1")
    gate_run = rcp.open_run(ns.root, ns.cycle)
    code, answer, err = _release_gate(ns, gate_run)
    assert code == 1, (answer, err)
    assert answer["ok"] is True and answer["passed"] is False, answer
    failures = answer["failures"]
    assert not failures[0].startswith("hand commits in "), failures
    lines = [one for one in failures if one.startswith("hand commits in ")]
    assert len(lines) == 1 and ns.hand[:12] in lines[0], failures


def test_release_rewritten_refuses_and_the_checkpoint_opens_blocked(tmp_path):
    """hg::release, the No row: a rewritten range refuses with M-REWRITTEN,
    exit 1 and empty metrics; the remedy — retried with the same run —
    measures and withdraws the note, and the verify checkpoint opens no
    blocked decision (3.3). A refusal no remedy has answered opens
    ``blocked`` with ``environment`` (RT P3)."""
    ns = _released(tmp_path)
    # a closed wave above the delivery base: the release range's start is
    # the wave's covered head, one commit above the base the gate checks
    from tests.unit import hand_commits_project as hp
    from tests.unit import survey_build_project as sbp

    _git(ns.root, "commit", "-qm", "the wave's covered head",
         "--allow-empty")
    covered = _git(ns.root, "rev-parse", "develop")
    sbp.plan_waves(ns.root, {"W-00": [rcp.STORY]}, cycle=ns.cycle)
    hp.close_wave(ns, "W-00", sha=covered)

    # the shipped verify runs the release gate inside its own run, whose
    # checkpoint answers (verify.js: gate release --run RUN.id). The frame
    # holds ONE run: the stuck rule of the landed verify frame counts a
    # frame's runs without a stage entry, and the refusal's withdrawal is
    # read at the checkpoint of the same run the refusal was noted for.
    refused_run = rcp.open_run(ns.root, ns.cycle, workflow="verify")
    code, answer, err = _release_gate(ns, refused_run)
    assert code == 0, (answer, err)
    start = answer["metrics"]["hand_start"]
    assert start == covered, answer["metrics"]
    # the branch is rebuilt beside the range's start: the head stays a
    # descendant of the base the gate checks first, and the start is no
    # ancestor of it any more
    parent = _git(ns.root, "rev-parse", f"{start}^")
    _git(ns.root, "checkout", "-q", "-B", "develop", parent)
    _git(ns.root, "commit", "-qm", "a replacing commit", "--allow-empty")

    code, answer, err = _release_gate(ns, refused_run)
    assert code == 1, (answer, err)
    assert answer["ok"] is False and answer["passed"] is False
    assert answer["metrics"] == {}
    assert answer["error"].startswith("history_rewritten:"), answer["error"]
    refused = ns.root / ".factory" / "local" / "evidence" / "_hand" / "refused.json"
    record = json.loads(refused.read_text(encoding="utf-8"))
    assert record["run"] == refused_run and record["workflow"] == "release"

    # The remedy, retried with the same run: the gate measures and the
    # noted refusal is withdrawn — the checkpoint opens nothing blocked.
    start = _start_of(answer["error"])
    _git(ns.root, "merge", "-q", "-m", "the start restored", start)
    _git(ns.root, "checkout", "-q", "develop")
    remedy_code, remedy, rerr = _release_gate(ns, refused_run)
    assert remedy_code == 0, (remedy, rerr)
    assert remedy["ok"] is True and remedy["metrics"]["hand_commits"]
    checkpoint_code, out, cerr = _vsdd(ns.root, "checkpoint", "verify",
                                       "--run", refused_run, "--json")
    assert checkpoint_code in (0, 1), (out, cerr)
    reassessed = json.loads(out)
    assert reassessed["status"] == "partial", reassessed
    assert not [one for one in reassessed["decisions"]
                if str(one.get("id", "")).startswith("blocked.")], reassessed

    # A refusal no remedy has answered opens the blocked decision (RT P3):
    # rewritten again, a fresh run's checkpoint answers ``blocked``. The
    # stuck rule of the landed verify frame is not this test's row: the
    # limits keep the frame's run count out of its reach, so the refusal's
    # own row answers.
    from tests.unit.wave_project import set_keys

    set_keys(ns.root, "limits", failed_runs_before_stuck=99)
    parent = _git(ns.root, "rev-parse", f"{start}^")
    _git(ns.root, "checkout", "-q", "-B", "develop", parent)
    _git(ns.root, "commit", "-qm", "a replacing commit again", "--allow-empty")
    second_run = rcp.open_run(ns.root, ns.cycle, workflow="verify")
    code, answer, err = _release_gate(ns, second_run)
    assert code == 1, (answer, err)
    code, answer, err = _release_gate(ns, second_run)
    assert code == 1, (answer, err)
    assert answer["error"].startswith("history_rewritten:"), answer["error"]
    checkpoint_code, out, cerr = _vsdd(ns.root, "checkpoint", "verify",
                                       "--run", second_run, "--json")
    assert checkpoint_code == 0, (out, cerr)
    assessed = json.loads(out)
    assert assessed["status"] == "blocked", assessed
    assert any(str(one.get("id", "")).startswith("blocked.")
               for one in assessed["decisions"]), assessed
    from vsdd.state.decisions import decisions_list

    recorded = [one for qualified, one in decisions_list(ns.root, cycle=ns.cycle)
                if qualified.startswith("blocked.")]
    assert any("environment" in json.dumps(one) for one in recorded), recorded


# ------------------------------------------------------ the hub member's git


def test_listing_reads_the_site_git_at_a_member(tmp_path):
    """H2 at a hub member: the listing and the entry read the git of
    ``git_at`` — the member's own repository — while the records stay at
    the root; without it, the root's git cannot place the member's commits
    and the listing is the review's unmeasured answer."""
    from vsdd.state import handcommits as HC

    ns = _ready(tmp_path)
    mate = Path(tmp_path) / "mate"
    _git(tmp_path, "clone", "-q", str(ns.root), str(mate))
    (mate / "mate.txt").write_text("written by the mate\n", encoding="utf-8")
    _git(mate, "add", "mate.txt")
    _git(mate, "commit", "-qm", "a member's commit")
    hand = _git(mate, "rev-parse", "HEAD")

    listed = HC.listing(ns.root, ns.cycle, branch="develop", head=hand,
                        git_at=mate)
    assert listed.state == "listed", listed.error
    # _ready's own teammate commit stands first, the member's commit last
    assert ([one["commit"] for one in listed.commits]
            == [ns.hand, hand]), listed.commits
    read = HC.entry(ns.root, hand, evidence=ns.cycle, git_at=mate)
    assert read["subject"] == "a member's commit"
    assert Path(read["patch"]).exists()

    blind = HC.listing(ns.root, ns.cycle, branch="develop", head=hand)
    assert blind.state == "unmeasured", blind.state


def test_hand_of_passes_the_members_git(tmp_path, monkeypatch):
    """Both gates pass ``site.git`` of the member as ``git_at``: the spies
    around the library see the member's repository, and a single project
    passes none."""
    from vsdd.gates import gate_wave as GW
    from vsdd.state import handcommits as HC

    ns = _ready(tmp_path)
    listings, entries = [], []
    real_listing, real_entry = HC.listing, HC.entry

    def listing_spy(root, cycle, *, branch, head, before="", evidence="",
                    git_at=None, member=""):
        listings.append(git_at)
        return real_listing(root, cycle, branch=branch, head=head,
                            before=before, evidence=evidence, git_at=git_at,
                            member=member)

    def entry_spy(root, commit, *, evidence="", git_at=None):
        entries.append(git_at)
        return real_entry(root, commit, evidence=evidence, git_at=git_at)

    monkeypatch.setattr(HC, "listing", listing_spy)
    monkeypatch.setattr(HC, "entry", entry_spy)
    mate = Path(tmp_path) / "mate"
    _git(tmp_path, "clone", "-q", str(ns.root), str(mate))

    class _Sentinel(Exception):
        pass

    hand = GW.hand_of(ns.root, ns.run, cycle=ns.cycle, branch="develop",
                      head=_git(ns.root, "rev-parse", "HEAD"),
                      before=ns.wave, evidence=ns.wave, workflow="wave",
                      subject=ns.wave, refusal=lambda s, e: _Sentinel(s, e),
                      git_at=mate)
    assert hand.state == "listed", hand.error
    assert listings == [mate] and entries == [mate]

    seen_clear = GW.hand_of(ns.root, ns.run, cycle=ns.cycle, branch="develop",
                            head=_git(ns.root, "rev-parse", "HEAD"),
                            before=ns.wave, evidence=ns.wave,
                            workflow="wave", subject=ns.wave,
                            refusal=lambda s, e: _Sentinel(s, e),
                            git_at=None)
    assert seen_clear.state == "listed"
    assert listings[-1] is None and entries[-1] is None


def test_hand_source_at_a_hub_presents_no_items(tmp_path):
    """T-ITEMS at a hub: no member's items are presented — the callable
    answers ``([], "")`` for every head (HC-6). The hub wave is one whose
    closure and target branch would give the items: read without the hub's
    branch, ``review_items`` answers them, so the empty answer is the hub
    branch's own."""
    from tests.unit import hub_run_project
    from vsdd.state import verdicts as VD

    hub = hub_run_project.make(tmp_path)
    from vsdd.state import handcommits as HC

    assert HC.at_hub(hub), "the fixture builds a hub"

    # the target branch on a remote, with a hand commit above the wave w0's
    # done round: the range the wave w1's items are read from is not empty
    bare = Path(tmp_path) / "hub.git"
    _git(hub, "init", "-q", "--bare", str(bare))
    _git(hub, "--git-dir", str(bare), "symbolic-ref", "HEAD",
         "refs/heads/develop")
    _git(hub, "push", "-q", str(bare), "develop")
    _git(hub, "remote", "add", "origin", str(bare))
    _git(hub, "config", "branch.develop.remote", "origin")
    _git(hub, "fetch", "origin")
    base = _git(hub, "rev-parse", "develop")
    _git(hub, "commit", "-qm", "a hub hand commit", "--allow-empty")
    head = _git(hub, "rev-parse", "develop")

    from tests.unit import survey_build_project as sbp
    from vsdd.state.cycles import closure_update

    sbp.plan_waves(hub, {"w0": ["S-1.01"], "w1": ["S-1.01"]}, cycle="c-1")

    def round_one(record, _base=base):
        record.setdefault("stages", {})["gate-r1"] = {
            "state": "done", "sha": _base, "round": 1, "at": ""}
        record["state"] = "closed"

    closure_update(hub, "c-1", "wave", "w0", round_one)
    closure_update(hub, "c-1", "wave", "w1", lambda record: record)

    direct, why = HC.review_items(hub, "wave", "w1", head)
    assert direct == [HC.item(head)], (direct, why)

    hand = VD._hand_source(hub, "wave", "w1", row="wave")
    assert hand(base) == ([], "")
    assert hand(head) == ([], "")


_REPORT_WRITER = (
    "import os, xml.etree.ElementTree as ET; "
    "os.makedirs('build', exist_ok=True); "
    "ET.ElementTree(ET.Element('testsuite', {'tests': '1', "
    "'failures': '0'})).write('build/junit.xml')"
)


def _member_commands(hub, member: str) -> None:
    """The check commands into the member's ``[[repo]]`` entry: the entry's
    override tables replace the hub's sections whole (D2), so the member's
    view carries its own commands. The test command is self-contained: the
    member's tree holds no tools of the hub's."""
    config = hub / ".factory" / "factory.toml"
    lines = config.read_text(encoding="utf-8").splitlines(keepends=True)
    out: list[str] = []
    in_entry = False
    for line in lines:
        if line.startswith("[[repo]]"):
            in_entry = False
        if line.strip() == f'name = "{member}"':
            in_entry = True
        out.append(line)
        if in_entry and line.strip().startswith("path ="):
            out.append('commands = { build = "true", lint = "true", '
                       f'test = "{sys.executable} -c \\"{_REPORT_WRITER}\\"", '
                       'test_report = "junit:build/junit.xml" }\n')
            in_entry = False
    config.write_text("".join(out), encoding="utf-8")


def _hub_member_ready(tmp_path, member: str = "api"):
    """The release hub with the member's branch on its bare remote as the
    upstream and a teammate's hand commit above the delivered head; the
    member's entry carries the check commands the gates refuse without.
    Answers ``(hub, run, member_root, hand)`` — the hub release run, whose
    scope lock the gate calls reuse (a second hub-level run cannot begin
    beside the release run's)."""
    hub, run = hub_run_project.release_hub(tmp_path)
    mroot = hub / "repos" / member
    _member_commands(hub, member)
    from vsdd.state.hub import site as hub_site

    branch = hub_site(hub, member).branch
    _git(mroot, "push", "-q", "origin", branch)
    _git(mroot, "config", f"branch.{branch}.remote", "origin")
    _git(mroot, "fetch", "origin")
    delivered = _git(mroot, "rev-parse", branch)
    _git(mroot, "commit", "-qm", "a member's hand commit", "--allow-empty")
    hand = _git(mroot, "rev-parse", "HEAD")

    # the delivered head becomes the range's start: the story closure's
    # delivery.base, so the teammate's commit is inside what the gates
    # measure. The stories of the other member name no base (their range is
    # their member's to measure).
    from vsdd.state.cycles import closure_update

    story = "S-1.01" if member == "api" else "S-2.01"

    def set_base(record, _base=delivered):
        delivery = record.setdefault("delivery", {})
        delivery["base"] = _base

    closure_update(hub, "c-1", "story", story, set_base)
    # a hub-level run of the gates' own: --run is a run record's id, and
    # the parts' answers are recorded under its cycle (the sync round's
    # repair: the sealed form handed the cycle, which the landed
    # run_require refuses as no run)
    run = hub_run_project.run_id_of(hub)
    return hub, run, mroot, hand


def test_hub_member_gates_list_the_members_commit(tmp_path):
    """H1 and H2 at a hub member (the widening's F2): ``gate wave --repo``
    and ``gate release --repo`` read the member's own repository — the
    teammate's hand commit is listed with its patch beside the evidence at
    the hub. A blind git_at (the hub's own repository, where the member's
    commits are unknown) leaves both gates unmeasured (break rows
    hc2-git-at-gone-gw and hc2-git-at-gone-gr)."""
    hub, run, mroot, hand = _hub_member_ready(tmp_path, "api")
    from tests.unit import survey_build_project as sbp

    sbp.plan_waves(hub, {"W-01": ["S-1.01", "S-2.01"]}, cycle="c-1")

    code, out, err = _vsdd(hub, "gate", "wave", "--wave", "W-01",
                           "--run", run, "--repo", "api",
                           "--wait", "120", "--json")
    assert code == 0, (out, err)
    wave_answer = json.loads(out)
    _validated(wave_answer)
    rows = wave_answer["metrics"]["hand_commits"]
    assert [one["commit"] for one in rows] == [hand], rows
    patch = Path(rows[0]["patch"])
    assert patch.exists() and patch.name == f"hand.{hand[:12]}.patch"
    assert patch.parent.name == "W-01.api", "beside the member part's evidence"
    assert patch.resolve().is_relative_to(hub.resolve()), "the records at the hub"

    code, out, err = _vsdd(hub, "gate", "release", "--run", run,
                           "--repo", "api", "--only", "baseline",
                           "--wait", "120", "--json")
    assert code == 0, (out, err)
    release_answer = json.loads(out)
    _validated(release_answer, "gate-result")
    rows = release_answer["metrics"]["hand_commits"]
    assert [one["commit"] for one in rows] == [hand], rows
    patch = Path(rows[0]["patch"])
    assert patch.exists() and patch.parent.name == "c-1.api", \
        "beside the part's evidence the ruling names"


def test_hub_member_parts_list_none_elsewhere_and_refuse_rewritten(tmp_path):
    """The part is the subject (the sync round's ruling, R1): at the hub
    member without a hand commit both gates' parts list none, and a
    rewritten range at one member is refused for that part alone and noted
    under the part's own subject — ``c-1.api`` for the release gate,
    ``W-01.api`` for the wave gate's — while the other member's subject
    names no note."""
    hub, run, mroot, hand = _hub_member_ready(tmp_path, "api")
    from tests.unit import survey_build_project as sbp

    sbp.plan_waves(hub, {"W-01": ["S-1.01", "S-2.01"]}, cycle="c-1")

    # the member without a hand commit: the web part's range holds no
    # unrecorded commit, and both gates list none for it
    _member_commands(hub, "web")
    from vsdd.state.hub import site as hub_site

    web = hub_site(hub, "web").git
    wbranch = hub_site(hub, "web").branch
    _git(web, "push", "-q", "origin", wbranch)
    _git(web, "config", f"branch.{wbranch}.remote", "origin")
    _git(web, "fetch", "origin")

    code, out, err = _vsdd(hub, "gate", "wave", "--wave", "W-01",
                           "--run", run, "--repo", "web",
                           "--wait", "120", "--json")
    assert code == 0, (out, err)
    wave_answer = json.loads(out)
    _validated(wave_answer)
    assert wave_answer["metrics"]["hand_commits"] == [], wave_answer["metrics"]

    code, out, err = _vsdd(hub, "gate", "release", "--run", run,
                           "--repo", "web", "--only", "baseline",
                           "--wait", "120", "--json")
    assert code == 0, (out, err)
    release_answer = json.loads(out)
    _validated(release_answer, "gate-result")
    assert release_answer["metrics"]["hand_commits"] == [], \
        release_answer["metrics"]

    # the api member's covered wave head above the hand commit, with the
    # wave W-00 planned and closed before W-01: the listing's start is the
    # covered head, and the member's branch rebuilt beside it stays a
    # descendant of the base the gate checks first (the unit's own
    # rewritten shape, at the member)
    from tests.unit import hand_commits_project as hp
    from types import SimpleNamespace
    from vsdd.state import handcommits as HC

    sbp.plan_waves(hub, {"W-00": ["S-1.01", "S-2.01"],
                         "W-01": ["S-1.01", "S-2.01"]}, cycle="c-1")
    _git(mroot, "commit", "-qm", "the wave's covered head", "--allow-empty")
    covered = _git(mroot, "rev-parse", "HEAD")
    # the member's start is the part's own closure (ORCH-1069 (2)): the
    # covered head the member's next part reads is W-00's part round, not
    # the hub-level W-00 a member's reader no longer consults
    hp.close_wave(SimpleNamespace(root=hub, cycle="c-1"), "W-00", sha=covered)
    hp.close_wave(SimpleNamespace(root=hub, cycle="c-1"), "W-00.api",
                  sha=covered)

    branch = hub_site(hub, "api").branch
    below = _git(mroot, "rev-parse", f"{covered}^")
    _git(mroot, "checkout", "-q", "-B", branch, below)
    _git(mroot, "commit", "-qm", "a replacing commit", "--allow-empty")

    code, out, err = _vsdd(hub, "gate", "release", "--run", run,
                           "--repo", "api", "--only", "baseline",
                           "--wait", "120", "--json")
    assert code == 1, (out, err)
    release_refused = json.loads(out)
    assert release_refused["ok"] is False and release_refused["passed"] is False
    assert release_refused["metrics"] == {}, release_refused["metrics"]
    assert release_refused["error"].startswith("history_rewritten:"), \
        release_refused["error"]
    assert HC.refused(hub, run, subject="c-1.api"), \
        "noted under the release part's subject"
    assert HC.refused(hub, run, subject="c-1.web") == ""

    code, out, err = _vsdd(hub, "gate", "wave", "--wave", "W-01",
                           "--run", run, "--repo", "api",
                           "--wait", "120", "--json")
    assert code == 1, (out, err)
    wave_refused = json.loads(out)
    assert wave_refused["error"].startswith("history_rewritten:"), \
        wave_refused["error"]
    assert HC.refused(hub, run, subject="W-01.api"), \
        "noted under the wave part's subject"


def test_hub_member_two_story_bases_measure_at_the_member(tmp_path):
    """ORCH-1069 (1): the ancestry of a member's story bases is read in the
    member's own repository, where those bases are commits — at the hub's
    root neither exists, and a member whose two delivered stories name
    different bases was refused ``history_unmeasured`` for no fault of its
    own. The two bases lie on one line here (the second story's base is
    above the first story's base), so both gates measure from the first
    story's base and list the hand commit and the second story's base."""
    hub, run, mroot, hand = _hub_member_ready(tmp_path, "api")
    from tests.unit import hub_run_project as hrp
    from tests.unit import survey_build_project as sbp
    from vsdd.state.cycles import closure_update

    sbp.plan_waves(hub, {"W-01": ["S-1.01", "S-2.01"]}, cycle="c-1")
    _git(mroot, "commit", "-qm", "the second story's base", "--allow-empty")
    base2 = _git(mroot, "rev-parse", "HEAD")
    _git(mroot, "commit", "-qm", "the second story's landing", "--allow-empty")
    merged = _git(mroot, "rev-parse", "HEAD")
    hrp.write_cycle_story(hub, "S-1.02", "high", "api")

    def delivered(record: dict) -> None:
        record["state"] = "closed"
        record["delivery"] = {"state": "merged", "merged_sha": merged,
                              "head": merged, "base": base2}

    closure_update(hub, "c-1", "story", "S-1.02", delivered)
    # a dropped story of the member, its closure naming a base of its own:
    # it counts for no base (the shared reader's dropped clause, the one
    # filter of the cycle's stories)
    hrp.write_cycle_story(hub, "S-1.03", "high", "api")
    dropped = (hub / ".factory" / "stories" / "E-1" / "S-1.03.md")
    dropped.write_text(dropped.read_text(encoding="utf-8").replace(
        "status: draft", "status: dropped"), encoding="utf-8")

    def dropped_base(record: dict) -> None:
        record["state"] = "closed"
        record["delivery"] = {"base": "b" * 40}

    closure_update(hub, "c-1", "story", "S-1.03", dropped_base)
    first_base = _git(mroot, "rev-parse", f"{hand}^")

    code, out, err = _vsdd(hub, "gate", "wave", "--wave", "W-01",
                           "--run", run, "--repo", "api",
                           "--wait", "120", "--json")
    assert code == 0, (out, err)
    wave_answer = json.loads(out)
    rows = wave_answer["metrics"]["hand_commits"]
    assert [one["commit"] for one in rows] == [hand, base2], rows
    assert wave_answer["metrics"]["hand_start"] == first_base

    code, out, err = _vsdd(hub, "gate", "release", "--run", run,
                           "--repo", "api", "--only", "baseline",
                           "--wait", "120", "--json")
    assert code == 0, (out, err)
    release_answer = json.loads(out)
    rows = release_answer["metrics"]["hand_commits"]
    assert [one["commit"] for one in rows] == [hand, base2], rows
    assert release_answer["metrics"]["hand_start"] == first_base


def test_hub_member_closed_part_limits_the_next_parts_start(tmp_path):
    """ORCH-1069 (2): the start reads the part's own wave closures
    (``W-01.api``), never the hub's. With the member's part of W-01 closed
    at ``C`` above the hand commit, the member's part of W-02 measures from
    ``C`` and lists nothing; a branch rebuilt below ``C`` is refused
    ``history_rewritten`` and the note stands under ``W-02.api``."""
    hub, run, mroot, hand = _hub_member_ready(tmp_path, "api")
    from tests.unit import hand_commits_project as hp
    from tests.unit import survey_build_project as sbp
    from types import SimpleNamespace
    from vsdd.state import handcommits as HC
    from vsdd.state.hub import site as hub_site

    sbp.plan_waves(hub, {"W-01": ["S-1.01", "S-2.01"],
                         "W-02": ["S-1.01", "S-2.01"]}, cycle="c-1")
    _git(mroot, "commit", "-qm", "the first part's covered head",
         "--allow-empty")
    covered = _git(mroot, "rev-parse", "HEAD")
    # the hub-level round of W-01 stands at the delivered head (a hub-level
    # checkpoint of the wave); the member's own part advanced beyond it —
    # the part's closure is the start the member's next part reads
    delivered = _git(mroot, "rev-parse", f"{hand}^")
    hp.close_wave(SimpleNamespace(root=hub, cycle="c-1"), "W-01",
                  sha=delivered)
    hp.close_wave(SimpleNamespace(root=hub, cycle="c-1"), "W-01.api",
                  sha=covered)

    code, out, err = _vsdd(hub, "gate", "wave", "--wave", "W-02",
                           "--run", run, "--repo", "api",
                           "--wait", "120", "--json")
    assert code == 0, json.loads(out).get("error") if out.strip() else err
    answer = json.loads(out)
    assert answer["metrics"]["hand_start"] == covered, answer["metrics"]
    assert answer["metrics"]["hand_commits"] == [], answer["metrics"]

    # the branch rebuilt below the part's start: refused for the part, and
    # the note stands under the part's own subject
    branch = hub_site(hub, "api").branch
    below = _git(mroot, "rev-parse", f"{covered}^")
    _git(mroot, "checkout", "-q", "-B", branch, below)
    _git(mroot, "commit", "-qm", "a replacing commit", "--allow-empty")

    code, out, err = _vsdd(hub, "gate", "wave", "--wave", "W-02",
                           "--run", run, "--repo", "api",
                           "--wait", "120", "--json")
    assert code == 1, (out, err)
    refusal = json.loads(out)
    assert refusal["error"].startswith("history_rewritten:"), refusal["error"]
    assert HC.refused(hub, run, subject="W-02.api"), "noted under W-02.api"


def test_hub_member_baseline_limits_the_start(tmp_path):
    """ORCH-1069 (3): at a member's part the baseline is the member's own
    record (workflow ``ingest``, subject ``<repo>``) — the part measures
    from the member baseline's head, and a hub-level record of another head
    is not read. The member baseline's head stands a commit above the
    stories' base here, so the gates measure from that commit between and
    list the hand commit alone; with the member's record unread (break row
    hcr5-baseline-unread) the start falls back to the stories' base and the
    commit between is listed too. A hub-level record whose head the
    member's repository does not know is read by neither."""
    hub, run, mroot, hand = _hub_member_ready(tmp_path, "api")
    from tests.unit import survey_build_project as sbp
    from vsdd.gates import baseline as BL
    from vsdd.state.cycles import cycle_read, cycle_write

    sbp.plan_waves(hub, {"W-01": ["S-1.01", "S-2.01"]}, cycle="c-1")
    # a commit of the member's own, between the stories' base and the hand
    # commit: the branch is rebuilt with the member's landing below the
    # teammate's empty hand commit
    from vsdd.state.hub import site as hub_site

    branch = hub_site(hub, "api").branch
    delivered = _git(mroot, "rev-parse", f"{hand}^")
    _git(mroot, "checkout", "-q", "-B", branch, delivered)
    _git(mroot, "commit", "-qm", "the member's own landing", "--allow-empty")
    between = _git(mroot, "rev-parse", "HEAD")
    _git(mroot, "commit", "-qm", "a member's hand commit", "--allow-empty")
    hand = _git(mroot, "rev-parse", "HEAD")
    BL.create(hub, "ingest", head=between, replace=True, repo="api")
    BL.create(hub, "ingest", head="c" * 40, replace=True)
    record = cycle_read(hub, "c-1")
    record["baseline"] = "ingest"
    cycle_write(hub, record)

    for argv in (("gate", "wave", "--wave", "W-01", "--run", run,
                  "--repo", "api", "--wait", "120", "--json"),
                 ("gate", "release", "--run", run, "--repo", "api",
                  "--only", "baseline", "--wait", "120", "--json")):
        code, out, err = _vsdd(hub, *argv)
        assert code == 0, (out, err)
        answer = json.loads(out)
        rows = answer["metrics"]["hand_commits"]
        assert [one["commit"] for one in rows] == [hand], rows
        assert answer["metrics"]["hand_start"] == between


def test_hub_member_child_run_gates_without_repo(tmp_path):
    """ORCH-1069 (6): a member's part gated with NO ``--repo`` — the run's
    ``repository`` names the member, as ``survey_begin``'s child runs carry
    it — measures as its ``--repo`` twin: the same rows and the same
    hand_start. The member handed the listing is the part's site's name,
    not the command line's (break row hcr5-member-cli-repo): with the
    command line's ``--repo`` (empty here) the part reads the hub's own
    records and git again — both members' story bases, neither comparable
    in the hub's repository — and is refused ``history_unmeasured``."""
    hub, run, mroot, hand = _hub_member_ready(tmp_path, "api")
    from tests.unit import hub_run_project as hrp
    from vsdd.state import locks
    from vsdd.state.cycles import closure_update
    from vsdd.state.hub import scopes, site as hub_site

    # the ordinary hub: the other member's story records a base of its own,
    # a commit of the web repository
    web_base = _git(hub_site(hub, "web").git, "rev-parse", "HEAD")

    def set_web_base(record, _base=web_base):
        record.setdefault("delivery", {})["base"] = _base

    closure_update(hub, "c-1", "story", "S-2.01", set_web_base)
    sbp.plan_waves(hub, {"W-01": ["S-1.01", "S-2.01"]}, cycle="c-1")

    # a child run under the hub-level run's scope, begun as survey_begin
    # begins one: the run's record names the member it measures
    scope = scopes(hub, hub_site(hub, ""))[0]
    begun = locks.run_begin(
        hub, scope=scope, workflow="wave", subject="W-01.api",
        session=hrp.SESSION, cycle="c-1", repository="api", parent=run)
    assert begun.get("ok"), begun
    child = str(begun["run"]["id"])

    code, out, err = _vsdd(hub, "gate", "wave", "--wave", "W-01",
                           "--run", child, "--wait", "120", "--json")
    assert code == 0, json.loads(out).get("error", "") if out.strip() else err
    free = json.loads(out)
    _validated(free)
    rows = free["metrics"]["hand_commits"]
    assert [one["commit"] for one in rows] == [hand], rows
    assert free["metrics"]["hand_start"] == _git(mroot, "rev-parse",
                                                 f"{hand}^"), rows

    # the twin: the same part asked with the member's name answers alike
    code, out, err = _vsdd(hub, "gate", "wave", "--wave", "W-01",
                           "--run", child, "--repo", "api",
                           "--wait", "120", "--json")
    assert code == 0, (out, err)
    twin = json.loads(out)
    assert [one["commit"] for one in twin["metrics"]["hand_commits"]] == \
        [one["commit"] for one in rows], rows
    assert twin["metrics"]["hand_start"] == free["metrics"]["hand_start"]


def test_a_member_part_lists_as_a_single_project_does(tmp_path):
    """ORCH-1069's differential: the same history — a delivered head with a
    teammate's commit above it — laid out as a single project and as a hub
    member gives the same listing: the start at the delivered head, the one
    entry named, its author and subject, nothing more. The wave gate runs
    in both layouts; the member part's release gate answers the same
    shape."""
    single = _ready(tmp_path / "single")
    hub, run, mroot, hand = _hub_member_ready(tmp_path / "hub", "api")
    from tests.unit import survey_build_project as sbp
    from vsdd.state.cycles import closure_update
    from vsdd.state.hub import site as hub_site

    # the two worlds' histories aligned: the delivered head is the hand
    # commit's parent, and both stories' delivery.base names it
    def set_base(record, _root=single.root, _hand=single.hand) -> None:
        record.setdefault("delivery", {})["base"] = _git(
            _root, "rev-parse", f"{_hand}^")

    closure_update(single.root, single.cycle, "story", STORY, set_base)
    sbp.plan_waves(hub, {"W-01": ["S-1.01", "S-2.01"]}, cycle="c-1")

    def shape(world_hand, world_root, answer) -> dict:
        rows = answer["metrics"]["hand_commits"]
        return {
            "ok": answer["ok"],
            "start": answer["metrics"]["hand_start"] ==
                     _git(world_root, "rev-parse", f"{world_hand}^"),
            "authors": [one["author"] for one in rows],
            "identity": [one["commit"] == world_hand for one in rows],
            "more": answer["metrics"]["hand_more"],
        }

    code, answer, err = _wave_gate(single)
    assert code == 0, (answer, err)
    single_wave = shape(single.hand, single.root, answer)

    code, out, err = _vsdd(hub, "gate", "wave", "--wave", "W-01",
                           "--run", run, "--repo", "api",
                           "--wait", "120", "--json")
    assert code == 0, (out, err)
    hub_wave = shape(hand, hub_site(hub, "api").git, json.loads(out))
    assert single_wave == hub_wave, (single_wave, hub_wave)
    assert single_wave == {"ok": True, "start": True, "more": 0,
                           "identity": [True],
                           "authors": ["Bob Field <bob@example.test>"]}

    code, out, err = _vsdd(hub, "gate", "release", "--run", run,
                           "--repo", "api", "--only", "baseline",
                           "--wait", "120", "--json")
    assert code == 0, (out, err)
    hub_release = shape(hand, hub_site(hub, "api").git, json.loads(out))
    assert hub_release == hub_wave, (hub_release, hub_wave)


def test_refusal_of_one_part_stands_while_another_measures(tmp_path):
    """One run gates subject after subject (a hub's parts under one run,
    D4, RT P3): a refusal noted for one part stands while another part of
    the run measures — the withdrawal is the subject's own — and the run's
    checkpoint opens the blocked decision for the refused part."""
    ns = _ready(tmp_path)
    from vsdd.gates import gate_wave as GW
    from vsdd.state import handcommits as HC
    from vsdd.state import runs

    run = runs.run_open(ns.root, workflow="wave", cycle=ns.cycle,
                        session="sess-wave", subject=ns.wave)["id"]
    note = "history_rewritten: develop at abc no longer holds def"
    HC.refuse(ns.root, run, "wave", f"{ns.wave}.api", note)
    assert HC.refused(ns.root, run, subject=f"{ns.wave}.api") == note

    # the web part's own call measures, and its withdrawal touches nothing
    # of the api part's: once the subject's listing measures, only the
    # record of that subject is emptied (3.3).
    head = _git(ns.root, "rev-parse", "HEAD")
    listing = GW.hand_of(ns.root, run, cycle=ns.cycle, branch="develop",
                         head=head, before=ns.wave, evidence=ns.wave,
                         workflow="wave", subject=f"{ns.wave}.web",
                         refusal=lambda s, e: _Sentinel(s, e))
    assert listing.state == "listed", listing.error
    assert HC.refused(ns.root, run) == note, "the api part's note stands"
    assert HC.refused(ns.root, run, subject=f"{ns.wave}.api") == note
    assert HC.refused(ns.root, run, subject=f"{ns.wave}.web") == ""

    code, out, cerr = _vsdd(ns.root, "checkpoint", "wave", "--run", run,
                            "--json")
    assert code == 0, (out, cerr)
    assessed = json.loads(out)
    assert assessed["status"] == "blocked", assessed
    assert assessed["decisions"][0]["id"] == f"blocked.{ns.wave}", assessed
    assert "history_rewritten" in json.dumps(assessed), assessed


# ---------------------------------------------------------- hg::release_real


def test_release_real_commits_are_recorded(tmp_path):
    """Row 6: a real ``vsdd release``, then the real survey; the release's
    own commits are in the records, and no gate's range lists them."""
    ns = rcp.make(tmp_path)
    code, out, err = _vsdd(ns.root, "release", "--run", ns.run,
                           "--wait", "120", "--json")
    assert code == 0, (out, err)
    answer = json.loads(out)
    assert answer["ok"] and answer["state"] == "published", answer
    head = _git(ns.root, "rev-parse", "develop")

    bare = Path(tmp_path) / "late bare.git"
    _git(ns.root, "init", "-q", "--bare", str(bare))
    _git(ns.root, "--git-dir", str(bare), "symbolic-ref", "HEAD",
         "refs/heads/develop")
    _git(ns.root, "push", "-q", str(bare), "develop")
    _git(ns.root, "remote", "add", "origin", str(bare))
    _git(ns.root, "config", "branch.develop.remote", "origin")
    _git(ns.root, "fetch", "origin")

    _align_delivered_heads(ns)

    # the real survey story over the released cycle: the T-NOTICE row
    # measures the target branch and writes the notice (the fixture's own
    # stand-in records stay as they were written)
    code, sout, serr = _vsdd(ns.root, "survey", "story", "--subject",
                             rcp.STORY, "--json")
    assert code == 0, (sout, serr)

    from vsdd.state import handcommits as HC

    notice = HC.noticed(ns.root)
    assert notice, "the survey's T-NOTICE row wrote the notice"
    assert notice["state"] == "listed", notice
    assert notice["cycle"] == ns.cycle and notice["count"] == 0, notice
    assert notice["head"] == head, notice

    listed = HC.listing(ns.root, ns.cycle, branch="develop", head=head,
                        evidence=ns.cycle)
    assert listed.state == "listed", listed.error
    assert listed.commits == (), listed.commits
    # the range was not empty: the release's own commits are in it, and
    # the records of the release took them out
    direct = _git(ns.root, "log", "--first-parent", "--oneline",
                  f"{listed.start}..{head}")
    assert direct.strip(), "the range holds the release's own commits"
    record = rcp.release_of(ns.root)
    assert record["commit"], "the release closure records the landing"

    # The release gate's own measured answer carries the keys (H2, promise 4).
    from tests.unit.release_cmd_project import open_run
    from tests.unit.wave_project import set_keys

    set_keys(ns.root, "commands", build="true", lint="true",
             test=f"{sys.executable} -c 'pass'", test_report="junit:build/junit.xml")
    gate_run = open_run(ns.root, ns.cycle)
    gate_code, gout, gerr = _vsdd(ns.root, "gate", "release", "--run",
                                  gate_run, "--only", "baseline",
                                  "--wait", "120", "--json")
    assert gate_code in (0, 1), (gout, gerr)
    gate_answer = json.loads(gout) if gout.strip() else {}
    assert gate_answer["ok"] is True, gate_answer
    assert gate_answer["metrics"]["hand_commits"] == []
    assert len(gate_answer["metrics"]["hand_start"]) == 40
    assert gate_answer["metrics"]["hand_more"] == 0


def test_changelog_row(tmp_path):
    """H5: the change log's ``hand`` row stands after the flags row in
    ``RF.SECTIONS`` (a row table later units add rows to, the wave's rule
    E11 — the whole listing is not pinned), it resolves to
    ``HC.changelog``, and a cycle whose story closure holds hand commits
    lists each as ``- <subject> (<12>, by hand)``."""
    import importlib

    from vsdd.gates import release_files as RF

    names = [row.name for row in RF.SECTIONS]
    assert "hand" in names, names
    assert names.index("hand") > names.index("flags"), names
    row = RF.SECTIONS[names.index("hand")]
    module_part, _, name = row.work.partition(":")
    fn = getattr(importlib.import_module(module_part), name)
    assert callable(fn) and "handcommits" in row.work

    ns = rcp.make(tmp_path)
    bare = Path(tmp_path) / "bare.git"
    _git(ns.root, "init", "-q", "--bare", str(bare))
    _git(ns.root, "--git-dir", str(bare), "symbolic-ref", "HEAD",
         "refs/heads/develop")
    _git(ns.root, "push", "-q", str(bare), "develop")
    _git(ns.root, "remote", "add", "origin", str(bare))
    _git(ns.root, "config", "branch.develop.remote", "origin")
    _git(ns.root, "fetch", "origin")

    delivery_head = _git(ns.root, "rev-parse", "HEAD")
    _git(ns.root, "commit", "-qm", "a hand commit", "--allow-empty")
    commit = _git(ns.root, "rev-parse", "HEAD")

    def mutate(record):
        delivery = record.setdefault("delivery", {})
        delivery["base"] = delivery_head
        if not HC_ITEM_OK(delivery.get("merged_sha")):
            delivery["merged_sha"] = str(delivery.get("head", "") or delivery_head)
        delivery["hand_commits"] = [
            {"commit": commit, "author": "Bob Field <bob@example.test>"}
        ]

    from vsdd.state.cycles import closure_update

    closure_update(ns.root, ns.cycle, "story", rcp.STORY, mutate)
    approved = rcp.approve(ns.root, ns.cycle, commit=commit)
    assert approved == commit
    lines = fn(ns.root, ns.cycle)
    assert lines == [f"- a hand commit ({commit[:12]}, by hand)"], lines


def _alignDelivery(ns):
    """The builder's stand-in delivery id becomes the real one, and the
    cycle's story closure records a hand commit."""
    from vsdd.state.cycles import closure_update

    delivery_head = _git(ns.root, "rev-parse", "HEAD")
    _git(ns.root, "commit", "-qm", "a hand commit", "--allow-empty")
    commit = _git(ns.root, "rev-parse", "HEAD")

    def mutate(record):
        delivery = record.setdefault("delivery", {})
        if not HC_ITEM_OK(delivery.get("merged_sha")):
            delivery["merged_sha"] = str(delivery.get("head", "") or delivery_head)
        delivery["hand_commits"] = [
            {"commit": commit, "author": "Bob Field <bob@example.test>"}
        ]

    closure_update(ns.root, ns.cycle, "story", rcp.STORY, mutate)
    return commit


def HC_ITEM_OK(value):
    import re

    return re.fullmatch(r"[0-9a-f]{40}(|[0-9a-f]{24})", str(value or ""))


def _story_branch_ready(tmp_path, *, team: bool, monkeypatch):
    """A green-ready project whose story branch is on a remote, with a
    teammate's commit that changes a frozen test above the story branch's
    pushed head; the holder's own story branch has the remote as its
    upstream, so the survey's T-BRANCH row asks (the ``runs`` cell). With
    team use on, this clone holds the story's claim (a fresh take budget,
    the clone record the take reads)."""
    from tests.unit._repo import set_keys

    root, run, env, _red = green_ready(tmp_path)
    bare = Path(tmp_path) / "bare.git"
    _git(root, "init", "-q", "--bare", str(bare))
    _git(root, "--git-dir", str(bare), "symbolic-ref", "HEAD",
         "refs/heads/develop")
    _git(root, "push", "-q", str(bare), "develop")
    _git(root, "push", "-q", str(bare), f"story/{STORY}:story/{STORY}")
    _git(root, "remote", "add", "origin", str(bare))
    _git(root, "config", "branch.develop.remote", "origin")
    _git(root, "fetch", "origin")
    _git(root, "branch", f"--set-upstream-to=origin/story/{STORY}",
         f"story/{STORY}")
    for branch in ("factory-artifacts", "factory-artifacts-rc"):
        subprocess.run(
            ["git", "-C", str(root), "push", "-q", "origin", f"{branch}:{branch}"],
            capture_output=True, text=True)
    if team:
        set_keys(root, "delivery", mode="pr", ci="required")
    set_keys(root, "team", enabled=team)
    if team:
        from vsdd.state import claims
        from vsdd.state.clone import clone_new, default_label

        monkeypatch.setattr(claims, "_budget_until", 0.0)
        developed = _git(root, "rev-parse", "origin/factory-artifacts")
        clone_new(root, how="switched", label=default_label(),
                  remote_head=developed)
        taken = claims.take(root, [(f"story.{STORY}", "c-1")], run=run,
                            workflow="story")
        assert taken.get("ok") is True, taken
    mate = Path(tmp_path) / "mate"
    _git(tmp_path, "clone", "-q", str(bare), str(mate),
         author=("Ada Quarry", "ada@example.test"))
    _git(mate, "checkout", "-q", "-b", f"story/{STORY}",
         f"origin/story/{STORY}", author=("Ada Quarry", "ada@example.test"))
    test_file = mate / "tests" / "test_blade.py"
    test_file.write_text(test_file.read_text(encoding="utf-8")
                         + "\n# a hand change to a frozen test\n",
                         encoding="utf-8")
    _git(mate, "add", "tests/test_blade.py",
         author=("Ada Quarry", "ada@example.test"))
    _git(mate, "commit", "-qm", "a hand commit on the story branch",
         author=("Ada Quarry", "ada@example.test"))
    _git(mate, "push", "-q", "origin", f"story/{STORY}",
         author=("Ada Quarry", "ada@example.test"))
    return root, run, env


def _hands_of(root, cycle: str) -> list:
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, cycle, "story", STORY) or {}
    return ((closure.get("delivery") or {}).get("hand_commits") or [])


def _survey_story(root, workflow: str, subject: str, env) -> tuple:
    """One real ``vsdd survey`` of the run's own environment: the caller
    the run's lock knows."""
    import io

    from vsdd.cli import dispatch

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), "survey", workflow, "--subject", subject, "--json"],
        stdout=out, stderr=err, stdin_tty=True, environ=env,
    )
    return code, (json.loads(out.getvalue()) if out.getvalue() else {}), err.getvalue()


@pytest.mark.parametrize("team", [True, False], ids=["team on", "team off"])
def test_green_names_the_hand_commit_beside_the_failure(tmp_path, team,
                                                        monkeypatch):
    """Row 7: after the real survey brought a frozen-test change in, the
    green gate's own failure stands first and the hand commit's line
    second; team use on and off bring the commit in alike (T-BRANCH's row
    runs the bring-in and writes ``delivery.hand_commits``)."""
    root, run, env = _story_branch_ready(tmp_path, team=team,
                                         monkeypatch=monkeypatch)
    _git(root, "fetch", "origin")
    code, survey, serr = _survey_story(root, "story", STORY, env)
    assert code == 0, (survey, serr)
    hands = _hands_of(root, "c-1")
    assert hands, "the survey's bring-in records the hand commits"
    assert len(hands) == 1 and hands[0]["author"] == "Ada Quarry <ada@example.test>"

    code, result, _err = run_gate(root, "gate", "green", "--story", STORY,
                                  "--run", run, env=env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert result["failures"][0].startswith("frozen test changed: "), result["failures"]
    assert result["failures"][1].startswith("hand commits on this branch: ")
    assert hands[0]["commit"][:12] in result["failures"][1]
    assert sum(one.startswith("hand commits on this branch: ")
               for one in result["failures"]) == 1


def test_green_without_hand_commits_gains_nothing(tmp_path):
    """Row 7: with no hand commit the result is the base's bytes; a passing
    gate gains nothing (D10)."""
    root, run, env, _red = green_ready(tmp_path / "clean")
    code, result, _err = run_gate(root, "gate", "green", "--story", STORY,
                                  "--run", run, env=env)
    assert code == 0 and result["passed"] is True
    assert not [one for one in result["failures"]
                if one.startswith("hand commits")]

    # A passing gate on a story whose closure holds a hand commit the head
    # holds gains nothing either: the failures stay the base's (D10).
    root, run, env, _red = green_ready(tmp_path / "passed", lint=None)
    worktree = root / ".worktrees" / STORY
    _git(worktree, "commit", "-qm", "a hand commit in the worktree",
         "--allow-empty")
    hand = _git(worktree, "rev-parse", "HEAD")

    def set_hand(record):
        delivery = record.setdefault("delivery", {})
        delivery["hand_commits"] = [
            {"commit": hand, "author": "Bob Field <bob@example.test>"}
        ]

    from vsdd.state.cycles import closure_update

    closure_update(root, "c-1", "story", STORY, set_hand)
    code, result, _err = run_gate(root, "gate", "green", "--story", STORY,
                                  "--run", run, env=env)
    assert code == 0 and result["passed"] is True, result["failures"]
    assert not [one for one in result["failures"]
                if one.startswith("hand commits")]

    # A gate that did not pass, on a story whose closure holds no hand
    # commit, is the gate's own failures and nothing beside them.
    root, run, env, _red = green_ready(tmp_path / "failed", lint="exit 1")
    code, result, _err = run_gate(root, "gate", "green", "--story", STORY,
                                  "--run", run, env=env)
    assert code == 1 and result["passed"] is False
    assert not [one for one in result["failures"]
                if one.startswith("hand commits")]


def test_green_unmeasurable_names_the_why(tmp_path):
    """5.1: a story whose closure cannot be loaded — two cycles hold the
    subject — gives the line ``hand commits: not measurable: <why>``; the
    result is otherwise the base's."""
    from vsdd.state.cycles import closure_update

    root, run, env, _red = green_ready(tmp_path, lint="exit 1")

    def mutate(record):
        record["state"] = "closed"

    closure_update(root, "_standing", "story", STORY, mutate)
    code, result, _err = run_gate(root, "gate", "green", "--story", STORY,
                                  "--run", run, env=env)
    assert code == 1 and result["passed"] is False, (result, _err)
    assert result["failures"][0].startswith("commands.lint failed")
    line = result["failures"][1]
    assert line.startswith("hand commits: not measurable: "), line
    assert result["failures"].count(line) == 1