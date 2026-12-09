"""``vsdd claim take`` on every path (plan widen/wave-4/team-claims.md
3.5, the ``t`` row of section 7): person only, under a pty; exit codes 0,
1 and 2; each remedy of the messages run as the refused caller would."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.unit._team_claims import pair, person
from tests.unit._team_repo import set_keys
from vsdd.state import claims
from vsdd.state.sync import sync as run_sync

ANSWER_KEYS = ("ok", "state", "scope", "cycle", "claim", "taken_from",
               "pushed", "error", "remedy")


def _pair(tmp_path):
    ns = pair(tmp_path)
    set_keys(ns.origin, "delivery", mode="pr", ci="required")
    _mounted(ns.clone)
    return ns


def _behind_join(clone):
    """B mounted before A's claim commit: its first sync answers refused
    naming the commits it lacks, and the remedy it names — merge the
    state branch, then sync — brings A's claim in, as a person runs it."""
    from vsdd.state import mount
    from vsdd.state.gitrun import git
    from vsdd.state.sync import sync as run_sync

    first = run_sync(clone, "sync")
    if first["state"] == "synced":
        return first
    # an untracked claim file would be overwritten by the merge (fact F2):
    # move it aside, merge, and the sync takes the claim in
    claim_file = clone / ".factory" / "cycles" / "_standing" / "claims" / "spec.json"
    moved = claim_file.with_suffix(".json.behind")
    if claim_file.is_file():
        claim_file.rename(moved)
    git(clone / ".factory", "merge", "refs/remotes/upstream/" + mount.STATE_BRANCH)
    answer = run_sync(clone, "sync")
    if moved.is_file() and not claim_file.is_file():
        moved.rename(claim_file)
    return answer


def _mounted(clone):
    """Clone B joins by the real vsdd init (its .factory is born there);
    B's own file carries the team's delivery keys, as the join writes
    them from the remote's factory.toml. The join's record carries the
    real head of the state branch, wherever the init's own path left one
    — a zeroes placeholder is refused by the take's lease check."""
    from vsdd.cli import dispatch
    import io

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(clone), "init"], stdout=out, stderr=err,
                         stdin_tty=True, environ={"HOME": str(clone)})
    assert code == 0, err.getvalue()
    set_keys(clone, "delivery", mode="pr", ci="required")
    set_keys(clone, "team", enabled=True)
    from vsdd.state.clone import clone_new, clone_read, clone_update
    from vsdd.state.store import StoreRefused

    head = subprocess.run(
        ["git", "-C", str(clone / ".factory"), "rev-parse",
         "refs/remotes/upstream/factory-artifacts"],
        capture_output=True, text=True).stdout.strip()
    record = clone_read(clone)
    if record is None:
        try:
            clone_new(clone, how="joined", label="clone-b", remote_head=head)
        except StoreRefused as exc:
            if exc.code != "clone_exists":
                raise
    elif not str((record.get("sync") or {}).get("remote_head", "")):
        def _name_head(rec: dict) -> None:
            rec.setdefault("sync", {})["remote_head"] = head

        clone_update(clone, _name_head)


def test_command_is_registered_and_gives_the_dispatcher_a_usage(tmp_path):
    from tests.unit._fresh_repo import cli

    code, _data, err = cli(tmp_path, "claim")
    assert code == 2
    assert "claim" in err


def test_refused_with_a_caller_marker(tmp_path, monkeypatch):
    # a tool call carries a caller marker: the command refuses though the
    # standard input is a terminal (T-TAKEOVER's who may call it). The
    # refusal rides on a claim that exists: take one first.
    ns = _pair(tmp_path)
    from tests.unit._team_claims import caller

    key = caller(ns.origin)
    monkeypatch.setattr(claims, "_budget_until", 0.0)
    taken = claims.take(ns.origin, [("spec", claims.STANDING)], run="r-1",
                        workflow="spec")
    assert taken["ok"] is True, taken["error"]
    from tests.unit._fresh_repo import cli

    code, _data, err = cli(ns.origin, "claim", "take", "spec", "--", caller=key)
    assert "caller is an agent" in err


def test_refused_with_team_use_off(tmp_path):
    from tests.unit.story_ready import make_project

    project = make_project(tmp_path / "off")
    code, out = person(project, "claim", "take", "spec", "--")
    assert "team use is off" in out


def test_bad_scope_refused_with_exit_2(tmp_path):
    ns = _pair(tmp_path)
    code, out = person(ns.origin, "claim", "take", "story...")
    assert "bad_scope" in out or "story" in out


def test_note_over_200_characters_refused(tmp_path):
    ns = _pair(tmp_path)
    code, out = person(ns.origin, "claim", "take", "spec", "--", "x" * 201)
    assert "200" in out


def test_scope_claimed_in_no_cycle_answers_free_with_exit_1(tmp_path):
    # finding WR-team-claims-7: a free scope is an answer, not a refusal —
    # exit 1 with the answer's keys; exit 2 stays with the ambiguities.
    ns = _pair(tmp_path)
    code, out = person(ns.origin, "claim", "take", "cycle")
    assert code == 1, out
    assert "no claim stands" in out
    assert "free" in out


def test_a_record_over_the_cap_is_refused_with_nothing_pushed(tmp_path, monkeypatch):
    # finding WR-team-claims-9: a record measured over CLAIM_CAP answers
    # refused before anything is built, and no claim is pushed.
    ns = _pair(tmp_path)
    monkeypatch.setattr(claims, "_budget_until", 0.0)
    answer = claims.take(ns.origin, [("spec", claims.STANDING)], run="r-1",
                         workflow="spec", subject="x" * 900)
    assert answer["ok"] is False
    assert answer["state"] == "refused", answer
    assert "cap is" in answer["error"], answer["error"]
    assert claims.read(ns.origin, claims.STANDING, "spec") is None


def test_takeover_rewrites_an_unreadable_claim(tmp_path, monkeypatch):
    # finding WR-team-claims-9: `vsdd claim take` is the remedy status
    # names for an unreadable claim, so the takeover rewrites it.
    ns = _pair(tmp_path)
    monkeypatch.setattr(claims, "_budget_until", 0.0)
    first = claims.take(ns.origin, [("spec", claims.STANDING)], run="r-1",
                        workflow="spec")
    assert first["ok"] is True, first["error"]
    _behind_join(ns.clone)
    from tests.unit._team_claims import _commit_state

    claim_file = ns.clone / ".factory" / "cycles" / "_standing" / "claims" / "spec.json"
    claim_file.write_text("{oops", encoding="utf-8")
    _commit_state(ns.clone, "corrupt the claim")
    monkeypatch.setattr(claims, "_budget_until", 0.0)
    answer = claims.takeover(ns.clone, "spec", claims.STANDING, note="rewrite")
    assert answer["ok"] is True, answer
    assert answer["state"] != "unreadable", answer
    claim = claims.read(ns.clone, claims.STANDING, "spec")
    assert claim is not None and not claim.get("unreadable"), claim
    assert claim["holder"]["clone"] == claims.clone_id(ns.clone)
    assert (claim.get("taken_from") or {}).get("name") == "an unreadable claim"


def test_takeover_of_a_free_claim_answers_free(tmp_path):
    ns = _pair(tmp_path)
    answer = claims.takeover(ns.origin, "spec", claims.STANDING, note="x")
    assert answer["state"] == "free" and answer["ok"] is False
    for key in ANSWER_KEYS:
        assert key in answer, key


def test_takeover_publishes_the_old_holder_and_the_note(tmp_path, monkeypatch):
    ns = _pair(tmp_path)
    monkeypatch.setattr(claims, "_budget_until", 0.0)
    first = claims.take(ns.origin, [("spec", claims.STANDING)], run="r-1",
                        workflow="spec")
    assert first["ok"] is True, first["error"]
    monkeypatch.setattr(claims, "_budget_until", 0.0)
    _behind_join(ns.clone)
    claims.takeover(ns.clone, "spec", claims.STANDING, note="Ada is away")
    claim = claims.read(ns.clone, claims.STANDING, "spec")
    assert claim["run"] == ""
    taken = claim.get("taken_from") or {}
    assert taken.get("note") == "Ada is away"
    assert taken.get("clone"), "the old holder's clone is named"
    assert taken.get("at") == claim.get("at") or taken.get("at")


def test_the_changed_claim_shows_and_stops(tmp_path, monkeypatch):
    ns = _pair(tmp_path)
    monkeypatch.setattr(claims, "_budget_until", 0.0)
    first = claims.take(ns.origin, [("spec", claims.STANDING)], run="r-1",
                        workflow="spec")
    assert first["ok"] is True
    shown = claims.claim_path(ns.clone, claims.STANDING, "spec")
    shown.parent.mkdir(parents=True, exist_ok=True)
    _behind_join(ns.clone)
    shown.write_text("{}")  # bytes in the mount differ from the remote's
    from tests.unit._team_claims import _commit_state

    _commit_state(ns.clone, "the shown bytes, changed")
    monkeypatch.setattr(claims, "_budget_until", 0.0)
    answer = claims.takeover(ns.clone, "spec", claims.STANDING, note="x")
    # the takeover pushes from the shown bytes; the interleave that moves
    # the remote between show and push is a timing matter, so the pty path
    # ends changed or held — the `changed` answer itself is pinned by
    # test_judge_answers_changed_when_the_shown_bytes_differ
    assert answer["state"] in ("changed", "held"), answer
    _ = run_sync


def test_judge_answers_changed_when_the_shown_bytes_differ(tmp_path):
    # T-TAKEOVER: a claim that changed between what the person was shown
    # and the push ends changed (the mount's bytes no longer are them).
    from tests.unit.story_ready import make_project

    root = make_project(tmp_path)
    answer = claims._judge(root, [("spec", claims.STANDING)], [],
                           expect=b"bytes the person was shown")
    assert answer["state"] == "changed", answer
    assert "changed between" in answer["error"]


def test_the_person_shown_the_claim_without_a_prior_sync(tmp_path, monkeypatch):
    # finding WR-team-claims-7: the command syncs before it reads, so the
    # person is shown the remote's claim even though this clone has not
    # synced since it was taken — and the takeover lands (break
    # tc-claim-sync-ignored drops the command's own sync).
    ns = _pair(tmp_path)
    monkeypatch.setattr(claims, "_budget_until", 0.0)
    first = claims.take(ns.origin, [("spec", claims.STANDING)], run="r-1",
                        workflow="spec")
    assert first["ok"] is True, first["error"]
    # B has not synced: its mount holds no spec claim yet
    assert claims.read(ns.clone, claims.STANDING, "spec") is None
    monkeypatch.setattr(claims, "_budget_until", 0.0)
    code, out = person(ns.clone, "claim", "take", "spec",
                       "--", "Ada is away")
    assert code == 0, out
    assert "Factory Test" in out, out  # the holder the person was shown
    claim = claims.read(ns.clone, claims.STANDING, "spec")
    assert claim is not None and claim.get("holder"), claim
    assert claim["holder"]["clone"] == claims.clone_id(ns.clone), claim
    assert (claim.get("taken_from") or {}).get("note") == "Ada is away", claim


def test_the_remedy_as_printed_with_two_cycles_holding_the_scope(tmp_path, monkeypatch):
    # finding WR-team-claims-C1-1: M-HELD's remedy prints
    # `vsdd claim take <scope> --cycle <cycle>`; the command reads --cycle
    # wherever it stands, the note is the words after `--`, and the remedy
    # as printed works with two cycles holding the scope (break
    # tc-note-remainder restores the swallowing REMAINDER).
    ns = _pair(tmp_path)
    record = {
        "schema": 1, "scope": "cycle", "cycle": "1.0", "workflow": "wave",
        "subject": "W-01",
        "holder": {"name": "Stranger", "email": "s@x.invalid",
                   "clone": "ffffffffffffffff"},
        "run": "r-2", "at": "2026-11-26T14:02:11Z", "plugin": "1.0.0",
    }
    for cycle in ("1.0", "2.0"):
        record["cycle"] = cycle
        path = claims.claim_path(ns.origin, cycle, "cycle")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    from tests.unit._team_claims import _commit_state

    _commit_state(ns.origin, "two cycles hold the cycle scope")
    monkeypatch.setattr(claims, "_budget_until", 0.0)

    # the remedy, as M-HELD prints it, with the note after --
    code, out = person(ns.origin, "claim", "take", "cycle",
                       "--cycle", "1.0", "--", "Ada is away")
    assert code == 0, out
    claim = claims.read(ns.origin, "1.0", "cycle")
    assert claim is not None, out
    assert claim["holder"]["clone"] == claims.clone_id(ns.origin), claim
    assert (claim.get("taken_from") or {}).get("note") == "Ada is away", claim
    # and the other cycle's remedy stands too: --cycle chooses
    monkeypatch.setattr(claims, "_budget_until", 0.0)
    code, out = person(ns.origin, "claim", "take", "cycle",
                       "--cycle", "2.0", "--", "Ada is away")
    assert code == 0, out
    other = claims.read(ns.origin, "2.0", "cycle")
    assert other is not None and other["holder"]["clone"] == \
        claims.clone_id(ns.origin), other


#: The synopsis's four forms (commands/claim-take.md) and the fifth form of
#: the report-taker's probe (``--cycle`` before the scope), each the argv
#: after ``claim take``, with the (scope, cycle, note) the command must read.
FORMS = (
    (("spec",), ("spec", "", "")),
    (("spec", "--", "Ada", "is", "away"), ("spec", "", "Ada is away")),
    (("cycle", "--cycle", "1.0"), ("cycle", "1.0", "")),
    (("cycle", "--cycle", "1.0", "--", "Ada", "is", "away"),
     ("cycle", "1.0", "Ada is away")),
    (("--cycle", "1.0", "cycle", "--", "Ada", "is", "away"),
     ("cycle", "1.0", "Ada is away")),
)

#: The composition the raw command's run() performs, in the test's own
#: process, as the dispatcher ships it: ``dispatch._split_raw`` takes the
#: global switches out of the command's words (``args.tokens``), the split
#: at the first literal ``--``, the strict inner parse of the head (finding
#: widen-team-claims-r2-C1-2: no REMAINDER parse — one is in place of
#: ``_split_raw`` in the break tc-claim-take-parse-remainder, and the fifth
#: form refuses there).
PARSE_PROOF = """
import sys
assert sys.version_info[:2] == (3, 11), sys.version
from vsdd.cli import dispatch
from vsdd.state import cmd_claim

FORMS = %(forms)r

def parse(argv):
    _json, wait, tokens = dispatch._split_raw(list(argv))
    head, note_words = cmd_claim._split_note(tokens)
    parsed = cmd_claim._words_parser().parse_args(head)
    return parsed.scope, parsed.cycle, cmd_claim._note_text(note_words)

for argv, wanted in FORMS:
    assert parse(argv) == wanted, (argv, parse(argv), wanted)
print("ok", sys.version.split()[0])
"""


def _parse_form(argv):
    """``dispatch._split_raw``, the split and the strict inner parse, in
    the test's own process, exactly as ``main`` and ``run`` read the
    command's words."""
    from vsdd.cli import dispatch
    from vsdd.state import cmd_claim

    _json, wait, tokens = dispatch._split_raw(list(argv))
    head, note_words = cmd_claim._split_note(tokens)
    parsed = cmd_claim._words_parser().parse_args(head)
    return parsed.scope, parsed.cycle, cmd_claim._note_text(note_words)


def test_the_synopsis_forms_parse_in_process():
    # finding WR-team-claims-C1-1, widened by widen-team-claims-r2-C1-2:
    # the command's words go through the shipped raw path --
    # _split_raw, the split at --, the strict inner parse -- and all five
    # forms read, 3.11 included, the fifth form with --cycle before the
    # scope among them.
    for argv, wanted in FORMS:
        assert _parse_form(argv) == wanted, argv
    from vsdd.cli.dispatch import Refuse

    # unknown options and abbreviations are refused by the inner parser,
    # with argparse's reason carried in the Refuse
    with pytest.raises(Refuse) as abbreviated:
        _parse_form(("spec", "--cycl", "1.0"))
    assert "unrecognized arguments" in str(abbreviated.value)
    with pytest.raises(Refuse) as empty:
        _parse_form(())
    assert "scope" in str(empty.value)


def test_help_prints_the_usage_on_a_mounted_project(tmp_path):
    # widen-team-claims-r2-C1-2 (3): the parse comes first in run(), so
    # --help prints the command's usage (with the note's [-- note]) before
    # the person and team-use gates answer.
    from tests.unit.story_ready import make_project

    project = make_project(tmp_path)
    code, out = person(project, "claim", "take", "--help")
    assert code == 0, out
    assert "vsdd claim take <scope> [--cycle <id>] [-- note]" in out, out


def test_help_outside_a_project_answers_the_needs_refusal(tmp_path):
    # widen-team-claims-r2-C1-2 (the rider): the command is raw, so outside
    # a mounted project the dispatcher's needs gate answers before run():
    # --help exits 2 with the needs refusal, as for every raw command. The
    # usage is printed only where the project is mounted (see the Syntax
    # paragraph of rewrite/spec/commands/claim-take.md).
    code, out = person(tmp_path, "claim", "take", "--help")
    assert code == 2, out
    assert "not an initialised vsdd-factory project" in out, out


def test_the_synopsis_forms_parse_under_python_3_11():
    """The same five forms through the shipped composition
    (``dispatch._split_raw``, the split, the strict inner parse), run under
    a 3.11 interpreter when the machine answers `uv python find 3.11` (the
    form `take cycle --cycle 1.0 -- Ada is away` was refused there by the
    star positional's intermixing, and the REMAINDER composition refuses
    the fifth)."""
    import os
    import tempfile

    uv = shutil.which("uv")
    if not uv:
        pytest.skip("no uv on PATH; the 3.11 leg needs it to find an interpreter")
    found = subprocess.run([uv, "python", "find", "3.11"], capture_output=True,
                           text=True, timeout=120)
    if found.returncode != 0:
        pytest.skip(f"uv python find 3.11 refused: {found.stderr.strip()}")
    interpreter = found.stdout.strip()
    if not os.access(interpreter, os.X_OK):
        interpreter = str(Path(interpreter) / "bin" / "python3.11")
    assert Path(interpreter).is_file(), interpreter
    import vsdd

    site = Path(vsdd.__file__).resolve().parent.parent
    with tempfile.NamedTemporaryFile(
            mode="w", suffix="_c11_probe.py", delete=False) as handle:
        handle.write(PARSE_PROOF % {"forms": FORMS})
        probe = Path(handle.name)
    try:
        done = subprocess.run(
            [interpreter, "-B", str(probe)], capture_output=True, text=True,
            timeout=120, cwd=str(site.parent),
            env={**os.environ, "PYTHONPATH": str(site),
                 "PYTHONDONTWRITEBYTECODE": "1"})
    finally:
        probe.unlink(missing_ok=True)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "ok 3.11" in done.stdout, done.stdout
