"""The close-out round co-final-product-273's own test: the refusal of the
real ``bin/vsdd cycle close`` in the window between the person's ``descope``
and the next feature survey names the remedy that works there
(fix-feature-dead-end-C2-3).

Measured on the base 5aa55fb92 through the real command (2026-12-07, the
probe red there before the fix): the close with no version answered exit 2
with ``feature-1 is open; give the released version: vsdd cycle close
--cycle <id> --version <version>`` — a remedy that cannot work in the
window, the typed version being refused with ``no approved release decision
for feature-1; the release checkpoint is the authority`` (exit 1). The
window's refusal now names the feature survey, and the answers outside the
window keep the base's bytes: the version remedy where no rejected
``blocked.feature`` decision stands, and the typed close's exit 1.

The further pass co-final-product-273-r2 holds the window to its window
(2026-12-08, measured through the real command on the round's own worlds):
where a story of the cycle is merged — alone, beside a blocked one, after
the survey and its checkpoint, with the release decision approved — the
close with no version names the version again, word for word the base's
sentence, the cycle going on to its release; and the guards the predicate
reads beside the decision — the route's and the kind's — are held through
the real command (co-final-product-273-C1-2). The pass's second fix round
takes the window's edge in further: a first story open with a second
merged is a merged world already (the condition read over every story),
and at a hub the predicate does not hold at all — the survey there refuses
the member's story worktree and closes nothing — so the close answers the
version remedy, word for word the base's (fix-feature-dead-end-C2-3's hub
half).

The third form co-final-product-273-r3 makes the sentence name the cycle's
own change request (2026-12-08, measured through the real commands in the
world the product itself makes): `/vsdd-factory:feature <request>`, the
request the cycle record names — the one command that works in the
two-cycle state a hotfix cycle opened beside an open cycle stands in
(ORCH-1592), where the bare command the first sentence named answers ``no
request to take`` and closes nothing. Each test here takes the command
from the refusal it has just read — the words after the last ``: `` — and
types it as the workflow does, `--request-uri` with the request
percent-encoded, a session; a configuration that does not load answers the
base's sentence, inside the window and outside it
(co-final-product-273-r2-C2-1).
"""

from __future__ import annotations

import json
import os
import pty
import subprocess
from pathlib import Path

from tests.design import design_path
from tests.tree import ROOT

from . import test_fix_feature_dead_end as fde

BIN_VSDD = ROOT / "plugins" / "vsdd-factory" / "bin" / "vsdd"

REMEDY = (
    "the descope is settled; the feature survey takes the stories out "
    "and closes the cycle, or names what still stands in its way: "
    "/vsdd-factory:feature"
)

COMMAND = "/vsdd-factory:feature"

VERSION_REMEDY = (
    "give the released version: vsdd cycle close --cycle <id> "
    "--version <version>"
)


def _survey_remedy(root: Path, cid: str) -> str:
    """The window's sentence whole: the cycle's own request behind the
    command, read from the cycle record of the world and not typed, so that
    a request taken out of the product's sentence turns these tests red."""
    from vsdd.state.cycles import cycle_read

    request = str((cycle_read(root, cid) or {}).get("request", ""))
    return f"{REMEDY} {request}"


def _person_world(tmp_path: Path, name: str):
    """The fast-route feature cycle whose ``blocked.feature`` decision the
    person has settled ``descope`` — the window's own world."""
    root, cid = fde._world(tmp_path / name, "trivial")
    fde._block(root, cid, choice="descope")
    return root, cid


def _person_environment(root: Path) -> dict:
    """The person's own terminal shape: a scratch ``HOME`` outside the
    project, no caller marker (person only), no bytecode under the plugin."""
    environment = os.environ.copy()
    environment["HOME"] = str(root.parent / "scratch-home")
    Path(environment["HOME"]).mkdir(parents=True, exist_ok=True)
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    environment.pop("VSDD_CALLER", None)
    environment.pop("VSDD_FACTORY_HOOKS", None)
    environment.pop("VSDD_EVENTS_DIR", None)
    return environment


def _person_close(root: Path, cid: str, *extra: str) -> subprocess.CompletedProcess:
    """One real ``bin/vsdd cycle close`` as the person types it, a terminal
    on standard input (person only)."""
    master, slave = pty.openpty()
    try:
        return subprocess.run(
            [str(BIN_VSDD), "-C", str(root), "cycle", "close", "--cycle", cid,
             *extra],
            capture_output=True, text=True,
            env=_person_environment(root), timeout=300, cwd=str(root),
            stdin=slave)
    finally:
        os.close(master)
        os.close(slave)


def test_the_close_in_the_descope_window_names_the_feature_survey(tmp_path):
    """Through the real binary: the window's close with no version refuses
    with the survey remedy — never the version remedy, whose command cannot
    close the cycle there. Red on the base, which named the version."""
    root, cid = _person_world(tmp_path, "window")

    refused = _person_close(root, cid, "--json")
    assert refused.returncode == 2, (refused.stdout, refused.stderr)
    assert _survey_remedy(root, cid) in refused.stdout, (
        refused.stdout, refused.stderr)
    assert "give the released version" not in refused.stdout, refused.stdout

    plain = _person_close(root, cid)
    assert plain.returncode == 2, (plain.stdout, plain.stderr)
    assert _survey_remedy(root, cid) in plain.stderr, (
        plain.stdout, plain.stderr)


def test_the_close_beside_the_window_keeps_the_base_answers(tmp_path):
    """The answers beside the window are the base's, byte for byte: the
    typed close in the window keeps exit 1 with the release checkpoint's
    word, and a cycle whose ``blocked.feature`` decision is not rejected
    keeps the version remedy."""
    root, cid = _person_world(tmp_path / "typed", "window-typed")
    typed = _person_close(root, cid, "--version", "1.1.0", "--json")
    assert typed.returncode == 1, (typed.stdout, typed.stderr)
    answer = json.loads(typed.stdout)
    assert answer["state"] == "refused", answer
    assert answer["error"] == (
        "no approved release decision for feature-1; "
        "the release checkpoint is the authority"), answer

    root2, cid2 = fde._world(tmp_path / "open", "trivial")
    fde._block(root2, cid2)  # the decision open: outside the window
    outside = _person_close(root2, cid2, "--json")
    assert outside.returncode == 2, (outside.stdout, outside.stderr)
    assert "give the released version" in outside.stdout, outside.stdout
    assert "/vsdd-factory:feature" not in outside.stdout, outside.stdout


# ------------------------------------------------- the window is the window ---
#
# The merged worlds (the report's m2-*): a story of the cycle is merged, the
# cycle goes on to its release, the survey closes nothing there — the close
# with no version answers the version remedy, word for word the base's
# sentence (co-final-product-273-r2, ruling (W2); red first, each having
# named the survey on the round's own mark).


def _merged_blocked_world(tmp_path: Path, name: str, *, after_survey: bool,
                          approved: bool = False):
    """The merged world of the report's m2-* plays: S-9.01 delivered (its
    closure holds a merged_sha), S-9.02 blocked and open, the person's
    ``descope`` settled; where named, one feature survey ran and its run was
    ended by its checkpoint as a session ends it; where named, the release
    decision was approved after that."""
    root, cid = fde._world(tmp_path / name, "trivial", merged=True)
    fde._block(root, cid, choice="descope")
    fde._second_story(root, cid, fde.SECOND_STORY)
    if after_survey or approved:
        _survey_code, survey, _survey_err = fde._survey(root)
        assert survey.get("ok") is True, survey
        run_id = str(survey.get("run_id", ""))
        _ck_code, checkpoint, _ck_err = fde._cli(
            root, "checkpoint", "feature", "--run", run_id, "--json")
        assert checkpoint.get("ok") is True, checkpoint
    if approved:
        from .test_cycles_close import _release_approved

        _release_approved(root, cid)
    return root, cid


def _assert_version_remedy(process):
    """The close refused with the version remedy, word for word the base's
    sentence, the survey nowhere named."""
    assert process.returncode == 2, (process.stdout, process.stderr)
    text = process.stdout + process.stderr
    assert VERSION_REMEDY in text, (process.stdout, process.stderr)
    assert "/vsdd-factory:feature" not in text, (process.stdout, process.stderr)


def test_a_merged_story_alone_names_the_version(tmp_path):
    """One merged story with the decision rejected: the close with no
    version answers the version remedy — the cycle goes on to its release,
    the survey closes nothing here. Red on the round's mark, which named the
    survey."""
    root, cid = fde._world(tmp_path / "merged-alone", "trivial", merged=True)
    fde._block(root, cid, choice="descope")

    answered = _person_close(root, cid, "--json")
    _assert_version_remedy(answered)
    plain = _person_close(root, cid)
    _assert_version_remedy(plain)


def test_a_merged_and_a_blocked_story_names_the_version_before_the_survey(
        tmp_path):
    """One merged and one blocked story, no survey yet: still the version
    remedy through the real command. Red on the mark's survey remedy."""
    root, cid = _merged_blocked_world(tmp_path, "merged-before", after_survey=False)

    answered = _person_close(root, cid, "--json")
    _assert_version_remedy(answered)


def test_a_merged_and_a_blocked_story_names_the_version_after_the_surveys_checkpoint(
        tmp_path):
    """One merged and one blocked story, one feature survey run and its
    checkpoint ended: the survey took the blocked story out and closed
    nothing — the close with no version answers the version remedy. Red on
    the mark, which named the survey again after the survey."""
    root, cid = _merged_blocked_world(tmp_path, "merged-after", after_survey=True)

    answered = _person_close(root, cid, "--json")
    _assert_version_remedy(answered)


def test_with_the_release_approved_the_version_closes_and_no_version_names_it(
        tmp_path):
    """The release decision approved and the lock released: the close with
    no version answers the version remedy — the cycle went on to its
    release, its merged story keeping it open — and the close typed with a
    version closes, exit 0, the version stored. Red on the mark, whose
    no-version close named the survey while the base's remedy worked."""
    root, cid = _merged_blocked_world(tmp_path, "merged-approved",
                                      after_survey=True, approved=True)

    refused = _person_close(root, cid, "--json")
    _assert_version_remedy(refused)

    typed = _person_close(root, cid, "--version", "1.1.0", "--json")
    assert typed.returncode == 0, (typed.stdout, typed.stderr)
    answer = json.loads(typed.stdout)
    assert answer["version"] == "1.1.0", answer


def test_a_merged_second_story_names_the_version(tmp_path):
    """The merged condition read over every story: the first story by path
    open, the second delivered — one merged story takes the cycle on to its
    release, so the close with no version answers the version remedy. Red
    with the predicate reading the first story alone (the row's break),
    which would name the survey where the survey closes nothing."""
    root, cid = fde._world(tmp_path / "merged-second", "trivial")
    fde._second_story(root, cid, fde.SECOND_STORY)
    fde.sbp.deliver(root, cid, fde.SECOND_STORY)
    fde._block(root, cid, choice="descope")

    answered = _person_close(root, cid, "--json")
    _assert_version_remedy(answered)
    plain = _person_close(root, cid)
    _assert_version_remedy(plain)


# --------------------------------------------- the guards beside the decision ---
#
# co-final-product-273-C1-2: the route guard and the kind guard of
# ``cycles.feature_survey_pending``, held through the real command. Each red
# by its row of the round's own table of breaks.


def test_a_standard_route_names_the_version(tmp_path):
    """The route guard from its other side: a cycle on the standard route
    whose ``blocked.feature`` decision is stored rejected answers the
    version remedy — the survey takes no story out on a standard route. Red
    with the guard out (the row's break), which would name the survey."""
    root, cid = fde._world(tmp_path / "standard", "standard")
    fde._block(root, cid, choice="descope")

    answered = _person_close(root, cid, "--json")
    _assert_version_remedy(answered)


def _hotfix_kind_world(tmp_path: Path, name: str, routed: bool):
    """The window's cycle of kind ``hotfix`` — the story admitted and open
    (with no story closure at all the empty story list would hold
    _descoped_feature and the close would close with no version, the
    unrouted case), the person's ``descope`` settled — unrouted, or on the
    hotfix route."""
    from vsdd.state.cycles import cycle_close, cycle_open, cycle_read, \
        cycle_write
    from vsdd.state.requests import request_new
    from .story_ready import make_project as make_story_project

    root = make_story_project(tmp_path / name)
    cycle_close(root, "c-1", version="1.0.0")
    req = request_new(root, title="The hotfix", body="A change request\n")
    record = cycle_open(root, kind="hotfix", title="The hotfix",
                        request=str(req["id"]))
    cid = str(record["id"])
    if routed:
        written = dict(cycle_read(root, cid))
        written["route"] = "hotfix"
        cycle_write(root, written)
    fde.sbp.admit(root, cid, fde.STORY)
    fde._block(root, cid, choice="descope")
    return root, cid


def test_a_hotfix_kind_cycle_in_the_window_names_the_survey(tmp_path):
    """The kind guard through the command: a cycle of kind ``hotfix`` in the
    window — unrouted, and on the hotfix route — answers the survey remedy,
    whose survey_begin opens the kind. Red with the kind narrowed to
    ``feature`` alone (the row's break), which would answer the version."""
    for routed in (False, True):
        root, cid = _hotfix_kind_world(tmp_path, f"hotfix-{routed}", routed)

        answered = _person_close(root, cid, "--json")
        assert answered.returncode == 2, (answered.stdout, answered.stderr)
        assert _survey_remedy(root, cid) in answered.stdout, (
            answered.stdout, answered.stderr)
        assert "give the released version" not in answered.stdout, answered.stdout
        plain = _person_close(root, cid)
        assert plain.returncode == 2, (plain.stdout, plain.stderr)
        assert _survey_remedy(root, cid) in plain.stderr, (
            plain.stdout, plain.stderr)


# ----------------------------------------------------------------- the hub ---
#
# fix-feature-dead-end-C2-3's second branch, the ruling's (W5): at a hub the
# survey the sentence names closes nothing — it refuses the member's real
# story worktree (ORCH-850's false sentence) and refuses again on the
# origin — so the predicate does not hold at a hub and the close answers
# the base's sentence, through the real command. Measured on the mark
# (2026-12-08): the close named the survey there, and the survey refused
# with `the worktree at <root>/.worktrees/S-1.01 is not the story's work on
# story/S-1.01: nothing is touched`.


def test_at_a_hub_the_close_answers_the_version(tmp_path):
    """The hub world: a feature cycle of the hub on route trivial whose
    member story ``S-1.01`` (repo: api) stands admitted, the person's
    ``descope`` settled on blocked.feature — the close with no version
    answers the version remedy, plain and --json, the survey there closing
    nothing it can be asked to close. Red on the mark, which named the
    survey."""
    from tests.unit.hub_project import SESSION, make_hub
    from vsdd.state import hub as SH
    from vsdd.state import locks
    from vsdd.state.admission import admit
    from vsdd.state.commits import flush
    from vsdd.state.cycles import cycle_close, cycle_open, cycle_read, \
        cycle_write
    from vsdd.state.requests import request_new

    hub = make_hub(tmp_path / "hub")
    # the hub's baseline record, closed before the member feature cycle
    # opens (the store opens one cycle of a class alone): the hub world's
    # red must hang on the hub guard alone, never on the baseline
    # condition the window asks beside it (ORCH-1592)
    cycle_open(hub, kind="product", title="The base", request="brief",
               id="c-base")
    cycle_close(hub, "c-base", version="1.0.0")
    req = request_new(hub, title="The member change", body="A change request\n")
    record = cycle_open(hub, kind="feature", title="The member change",
                        request=str(req["id"]))
    cid = str(record["id"])
    written = dict(cycle_read(hub, cid))
    written["route"] = "trivial"
    cycle_write(hub, written)
    story = "S-1.01"
    path = hub / ".factory" / "stories" / "E-1" / f"{story}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(
            [
                "---",
                f"id: {story}",
                "title: Member story",
                "status: draft",
                f"cycle: {cid}",
                "kind: fix",
                "priority: P1",
                "criticality: medium",
                "contracts: [BC-1.00.001]",
                "demo: false",
                "repo: api",
                "---",
                "",
                "## Acceptance criteria",
                "",
                "### AC-1 (BC-1.00.001)",
                "",
                "The member story holds.",
                "",
            ]
        ),
        encoding="utf-8",
    )
    flushed = flush(hub, "the hub story file")
    assert flushed["state"] in ("committed", "clean"), flushed
    site = SH.unit_site(hub, "story", story)
    begun = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="story", subject=story,
        session=SESSION, cycle=cid, repository=site.name, stories=[story],
    )
    admit(hub, cycle=cid, story=story, run=begun["run"]["id"],
          admitted_by=SESSION)
    tree = hub / ".worktrees" / story
    (tree / "work.md").write_text("work\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(tree), "add", "-A"], check=True,
                   capture_output=True, text=True)
    subprocess.run(
        ["git", "-C", str(tree), "-c", "user.email=factory@example.test",
         "-c", "user.name=Factory Test", "commit", "-qm", "the story's work"],
        check=True, capture_output=True, text=True,
    )
    locks.lock_release(hub, run=begun["run"]["id"])
    fde._block(hub, cid, choice="descope")

    answered = _person_close(hub, cid, "--json")
    _assert_version_remedy(answered)
    plain = _person_close(hub, cid)
    _assert_version_remedy(plain)


# ------------------------------------------------- the sentence's command ---
#
# co-final-product-273-r3 (ORCH-1592, rulings (X2) and (X3)): the sentence
# names `/vsdd-factory:feature <request>`, the change request the cycle
# record names, and the command it names, typed as named, does what the
# sentence promises. The world the product itself makes — a hotfix cycle
# opened by the real critical survey beside an open product cycle — is the
# state where the bare command the first sentence named answered ``no
# request to take`` and closed nothing (measured on the r2 mark,
# 2026-12-08, through the real bin/vsdd).


def _session_environment(root: Path) -> dict:
    """The workflow's caller shape: a session's marker beside the person's
    terminal shape."""
    from .state_fixtures import caller_marker

    environment = _person_environment(root)
    environment["VSDD_CALLER"] = caller_marker(root, "sess-cofp273")
    return environment


def _typed_survey(root: Path, command: str) -> subprocess.CompletedProcess:
    """The command the refusal names, typed as the workflow types it:
    `vsdd survey feature --request-uri <the request, percent-encoded as the
    prelude's enc()> --json`, a session, through the real bin/vsdd."""
    from .survey_plan_project import encode

    assert command.startswith(COMMAND + " "), command
    return subprocess.run(
        [str(BIN_VSDD), "-C", str(root), "survey", "feature",
         "--request-uri", encode(command[len(COMMAND) + 1:]), "--json"],
        capture_output=True, text=True, env=_session_environment(root),
        timeout=300, cwd=str(root), stdin=subprocess.DEVNULL)


def _command_from_refusal(text: str) -> str:
    """The command the close's refusal names: the words after the last
    ': ' — `/vsdd-factory:feature <request>` — read from the refusal just
    received, never a constant of the test."""
    words = text.rsplit(": ", 1)[1].strip()
    assert words.startswith(COMMAND + " "), (text, words)
    return words


def _close_then_type(root: Path, cid: str) -> subprocess.CompletedProcess:
    """The close with no version, then the command its refusal names, typed
    as named: the pair of answers the sentence binds together."""
    refused = _person_close(root, cid, "--json")
    assert refused.returncode == 2, (refused.stdout, refused.stderr)
    answer = json.loads(refused.stdout)
    command = _command_from_refusal(str(answer["error"]))
    return _typed_survey(root, command)


def _open_the_hotfix_by_the_survey(root: Path) -> str:
    """The product's own opening: the real `vsdd survey feature --severity
    critical --request-uri <text>` in a session, the play of
    tests/unit/test_survey_upkeep_hotfix.py::test_open."""
    from vsdd.state import locks
    from .survey_upkeep_project import spp, vsdd as sup_vsdd

    code, out, err = sup_vsdd(
        root, "survey", "feature", "--severity", "critical",
        "--request-uri", spp.encode("the sign endpoint leaks memory"),
        "--json", key=spp.caller_key(root))
    assert code == 0, (code, out, err)
    data = json.loads(out)
    hot = str(data["cycle"])
    run = str(data.get("run_id", ""))
    if run:
        locks.lock_release(root, run=run)
    return hot


def _two_cycle_world(tmp_path: Path, name: str):
    """A hotfix cycle opened beside an open product cycle — the state the
    product itself makes (a released project with its product cycle open,
    then the critical survey) — a story admitted to the hotfix cycle, the
    person's ``descope`` settled on its blocked.feature decision."""
    from .survey_upkeep_project import make as make_released_project

    root = make_released_project(tmp_path / name)
    hot = _open_the_hotfix_by_the_survey(root)
    fde._second_story(root, hot, fde.SECOND_STORY)
    fde._block(root, hot, choice="descope")
    return root, hot


def test_the_command_the_close_names_closes_the_two_cycle_world(tmp_path):
    """Red first through the real commands in the product-made world: the
    close with no version, plain and --json, exit 2; the command the
    sentence names, taken from the refusal just read and typed as named,
    takes the story out and the cycle closes with no version — the close
    then answers exit 0, state finished, version empty. On the r2 mark the
    same typed command answered ``no request to take``: the bare command
    closed nothing there."""
    root, hot = _two_cycle_world(tmp_path, "two-cycles")

    refused = _person_close(root, hot, "--json")
    assert refused.returncode == 2, (refused.stdout, refused.stderr)
    answer = json.loads(refused.stdout)
    command = _command_from_refusal(str(answer["error"]))
    plain = _person_close(root, hot)
    assert plain.returncode == 2, (plain.stdout, plain.stderr)
    assert _command_from_refusal(plain.stderr) == command, plain.stderr

    typed = _typed_survey(root, command)
    assert typed.returncode == 1, (typed.stdout, typed.stderr)
    typed_answer = json.loads(typed.stdout)
    assert "descoped" in str(typed_answer.get("error", "")), typed_answer
    closure = fde.closure_read(root, hot, "story", fde.SECOND_STORY) or {}
    assert closure.get("descoped") == f"blocked.feature@{hot}", closure
    record = fde.cycle_read(root, hot) or {}
    assert record.get("closed"), record
    assert record.get("version", None) == "", record

    finished = _person_close(root, hot, "--json")
    assert finished.returncode == 0, (finished.stdout, finished.stderr)
    finished_answer = json.loads(finished.stdout)
    assert finished_answer["state"] == "finished", finished_answer
    assert finished_answer["version"] == "", finished_answer


def test_in_every_window_world_the_command_does_what_the_sentence_promises(
        tmp_path):
    """The principle held by the tests, one world of each: a single cycle on
    a fast route, a cycle of kind ``hotfix`` alone, the kept worktree, the
    hotfix beside the open product cycle. The command taken from the
    refusal just read — the words after the last ``: ``, never a constant —
    closes the cycle with no version, or, in the kept-worktree world,
    answers the survey's own refusal that names the tree in the way and
    nothing closes."""
    # a single cycle on a fast route
    root, cid = _person_world(tmp_path / "single-fast", "trivial")
    typed = _close_then_type(root, cid)
    assert typed.returncode == 1, (typed.stdout, typed.stderr)
    assert "descoped" in str(json.loads(typed.stdout).get("error", "")), typed
    record = fde.cycle_read(root, cid) or {}
    assert record.get("closed") and record.get("version", None) == "", record

    # a cycle of kind hotfix alone
    root, cid = _hotfix_kind_world(tmp_path / "hotfix-alone",
                                   "hotfix-alone", routed=True)
    typed = _close_then_type(root, cid)
    assert typed.returncode == 1, (typed.stdout, typed.stderr)
    assert "descoped" in str(json.loads(typed.stdout).get("error", "")), typed
    record = fde.cycle_read(root, cid) or {}
    assert record.get("closed") and record.get("version", None) == "", record

    # the kept worktree: the survey's refusal names the tree, nothing closed
    root, cid = fde._world(tmp_path / "kept", "trivial")
    fde._keep_story_worktree_elsewhere(root)
    fde._block(root, cid, choice="descope")
    typed = _close_then_type(root, cid)
    assert typed.returncode == 1, (typed.stdout, typed.stderr)
    assert "is not the story's work" in str(
        json.loads(typed.stdout).get("error", "")), typed
    record = fde.cycle_read(root, cid) or {}
    assert not record.get("closed"), record
    closure = fde.closure_read(root, cid, "story", fde.STORY) or {}
    assert closure.get("state") == "open", closure

    # the hotfix beside the open product cycle
    root, cid = _two_cycle_world(tmp_path / "beside", "beside")
    typed = _close_then_type(root, cid)
    assert typed.returncode == 1, (typed.stdout, typed.stderr)
    assert "descoped" in str(json.loads(typed.stdout).get("error", "")), typed
    record = fde.cycle_read(root, cid) or {}
    assert record.get("closed") and record.get("version", None) == "", record


def _break_configuration(root: Path) -> None:
    """A ``.factory/factory.toml`` that is no TOML: the configuration the
    close cannot load."""
    path = root / ".factory" / "factory.toml"
    path.write_text(
        path.read_text(encoding="utf-8") + "\n[this is not toml\n",
        encoding="utf-8")


def test_a_configuration_that_does_not_load_answers_the_base_outside(
        tmp_path):
    """Outside the window (the decision open): the close with no version
    answers the base's sentence even with a configuration that does not
    load — the close outside the window reads no configuration, the hub
    guard asked last (co-final-product-273-r2-C2-1). Red on the r2 mark,
    which answered the configuration's own error."""
    root, cid = fde._world(tmp_path / "cfg-outside", "trivial")
    fde._block(root, cid)  # the decision open: outside the window
    _break_configuration(root)

    answered = _person_close(root, cid, "--json")
    _assert_version_remedy(answered)
    plain = _person_close(root, cid)
    _assert_version_remedy(plain)


def test_a_configuration_that_does_not_load_answers_the_base_inside(tmp_path):
    """Inside the window (the descope settled): still the base's sentence, a
    configuration that does not load leaving the window closed
    (co-final-product-273-r2-C2-1). Red on the r2 mark, which answered the
    configuration's own error in the version sentence's place."""
    root, cid = _person_world(tmp_path / "cfg-inside", "trivial")
    _break_configuration(root)

    answered = _person_close(root, cid, "--json")
    _assert_version_remedy(answered)
    plain = _person_close(root, cid)
    _assert_version_remedy(plain)


def test_the_workflow_passes_the_request_percent_encoded():
    """The command the sentence names as the workflow runs it: the feature
    script passes its main argument ``request`` to the survey
    percent-encoded, `--request-uri ${enc(a.request)}`. No landed test held
    that line of the script; this assertion reads the script for it."""
    script = ROOT / "plugins" / "vsdd-factory" / "workflows" / "feature.js"
    lines = script.read_text(encoding="utf-8").splitlines()
    assert any(
        "parts.push(`--request-uri ${enc(a.request)}`)" in one
        for one in lines), [one for one in lines if "--request-uri" in one]


# ------------------------------------------------ the survey's own baseline ---
#
# ORCH-1592's cell (the third form's check): the survey the sentence names
# runs behind the ``baseline_exists`` precondition, so a project with no
# baseline answers the base's version sentence — the survey typed as named
# refuses ``baseline_exists`` there and closes nothing.


def test_a_hotfix_beside_an_unreleased_cycle_answers_the_base(tmp_path):
    """The world a helper builds (a story-ready project with its product
    cycle c-1 still open, then ``survey_build_project.open_hotfix`` beside
    it): the product's own hotfix opening reserves an id only from a
    released version, so no product-made project stands here, and where
    the project holds no baseline the close answers the base's version
    sentence, plain and --json, exit 2 — the survey typed as named refuses
    ``baseline_exists`` (measured on the r2 mark, 2026-12-08). Red first:
    without the baseline condition the close named the survey here."""
    from .story_ready import make_project as make_story_project
    from .survey_build_project import open_hotfix

    root = make_story_project(tmp_path / "unreleased")
    hot = open_hotfix(root)
    fde._second_story(root, hot, fde.SECOND_STORY)
    fde._block(root, hot, choice="descope")

    answered = _person_close(root, hot, "--json")
    _assert_version_remedy(answered)
    plain = _person_close(root, hot)
    _assert_version_remedy(plain)


def test_the_request_is_read_from_the_cycle_record(tmp_path):
    """Two open cycles, each with its own active change request
    (feature-1 with CR-001, hotfix-1.2.1 with CR-002): the close names the
    request the HOTFIX record names, never the store's first active one,
    and the command taken from the refusal closes the hotfix cycle with no
    version while feature-1 stays open. Red with the predicate reading the
    store's first active change request (the row's break): in every
    one-cycle world the two readings agree (the check's break, 45 passed
    there)."""
    from .survey_build_project import open_hotfix
    from vsdd.state.cycles import cycle_read

    root, cid = fde._world(tmp_path / "two-active", "trivial")
    hot = open_hotfix(root)
    fde._second_story(root, hot, fde.SECOND_STORY)
    fde._block(root, hot, choice="descope")

    request = str((cycle_read(root, hot) or {}).get("request", ""))
    assert request == "CR-002", request

    refused = _person_close(root, hot, "--json")
    assert refused.returncode == 2, (refused.stdout, refused.stderr)
    command = _command_from_refusal(str(json.loads(refused.stdout)["error"]))
    assert command.endswith(request), (command, request)

    typed = _typed_survey(root, command)
    assert typed.returncode == 1, (typed.stdout, typed.stderr)
    assert "descoped" in str(json.loads(typed.stdout).get("error", "")), typed
    hot_record = cycle_read(root, hot) or {}
    assert hot_record.get("closed") and hot_record.get("version", "") == "", hot_record
    feature_record = cycle_read(root, cid) or {}
    assert not feature_record.get("closed"), feature_record


def test_a_record_whose_request_is_no_id_answers_the_base(tmp_path):
    """The window world with the cycle record's ``request`` rewritten to a
    text that is no change request's id (the cycle-record schema allows any
    string; the product's own ``cycle_open`` stores an id, so a record
    written by hand is the one way here): the predicate does not hold and
    the close answers the version sentence, plain and --json, exit 2, the
    survey nowhere named. Red with the fullmatch guard out (the row's
    break), which would name the survey."""
    from vsdd.state.cycles import cycle_write

    root, cid = _person_world(tmp_path / "no-id", "trivial")
    record = dict(fde.cycle_read(root, cid) or {})
    record["request"] = "the change"
    cycle_write(root, record)

    answered = _person_close(root, cid, "--json")
    _assert_version_remedy(answered)
    plain = _person_close(root, cid)
    _assert_version_remedy(plain)


def test_outside_the_window_the_configuration_is_never_read(
        tmp_path, monkeypatch):
    """The hub guard is asked last, so a close outside the window (the
    decision open) reads no configuration (co-final-product-273-r2-C2-1's
    order): the close runs in-process with ``cycles._hub_reading`` set to
    raise, and the version sentence is asserted. Red with the hub guard
    moved before the window's own conditions (the row's break), which asks
    it here and explodes."""
    import vsdd.state.cycles as cycles_module

    def _boom(_project):
        raise AssertionError("the hub guard was asked outside the window")

    monkeypatch.setattr(cycles_module, "_hub_reading", _boom)
    root, cid = fde._world(tmp_path / "order", "trivial")
    fde._block(root, cid)  # the decision open: outside the window

    code, data, err = fde._person_cli(root, "cycle", "close", "--cycle", cid,
                                      "--json")
    assert code == 2, (code, data, err)
    assert VERSION_REMEDY in str(data.get("error", "")), (data, err)


def test_the_pages_last_paragraph_carries_the_single_project_condition():
    """The page's last paragraph (`Three refusals carry a remedy`) words the
    window's remedy with the single-project condition and the request
    behind the command, as the window's own sentence does
    (co-final-product-273-r2-C2-2, r3-C1-5). Read through ``design_path``;
    no row of breaks anchors on the paragraph."""
    page = design_path("commands/cycle-close.md").read_text(encoding="utf-8")
    paragraph = page.split("Three refusals carry a remedy", 1)[1]
    assert "in a single project" in paragraph, paragraph
    assert "/vsdd-factory:feature <request>" in paragraph, paragraph


def test_the_window_holds_on_an_ingest_baseline(tmp_path):
    """The baseline condition's other half (co-final-product-273-r3-C2-1):
    a project whose baseline is an ingest — its one closed cycle holds no
    version — stands in the window as a released one does. The close names
    the survey with the cycle's own request, plain and --json, exit 2, and
    the command taken from the refusal closes the cycle with no version
    (measured through the real bin/vsdd on the pass's mark, 2026-12-08).
    Red with the condition reading the last release alone (the row's
    break), which answers the version sentence here."""
    from vsdd.state.cycles import cycle_open, cycle_read, cycle_write
    from vsdd.state.requests import request_new
    from vsdd.state.surveys.feature import _last_release, baseline_of
    from .story_ready import make_project as make_story_project
    from .survey_build_project import close_cycle
    from .test_fix_feature_baseline_resurvey import _standing_ingest

    root = make_story_project(tmp_path / "ingest")
    close_cycle(root, "c-1")
    _standing_ingest(root)
    req = request_new(root, title="The change", body="A change request\n")
    record = cycle_open(root, kind="feature", title="The change",
                        request=str(req["id"]))
    cid = str(record["id"])
    written = dict(cycle_read(root, cid))
    written["route"] = "trivial"
    cycle_write(root, written)
    fde.sbp.admit(root, cid, fde.STORY)
    fde._block(root, cid, choice="descope")
    assert baseline_of(root) == "ingest", baseline_of(root)
    assert _last_release(root) == ("", ""), _last_release(root)

    refused = _person_close(root, cid, "--json")
    assert refused.returncode == 2, (refused.stdout, refused.stderr)
    assert _survey_remedy(root, cid) in refused.stdout, (
        refused.stdout, refused.stderr)
    plain = _person_close(root, cid)
    assert plain.returncode == 2, (plain.stdout, plain.stderr)
    assert _survey_remedy(root, cid) in plain.stderr, (
        plain.stdout, plain.stderr)

    typed = _close_then_type(root, cid)
    assert typed.returncode == 1, (typed.stdout, typed.stderr)
    assert "descoped" in str(json.loads(typed.stdout).get("error", "")), typed
    closed = cycle_read(root, cid) or {}
    assert closed.get("closed") and closed.get("version", None) == "", closed


# ------------------------------------ every baseline the survey can stand on ---
#
# The further form of the repair of co-final-product-273-r3-C2-1 (2026-12-08,
# after the independent reviewer's first look): two breaks of the reviewer's
# left this file green while the close answered the version sentence, whose
# typed command is refused, in a world the product makes: the condition
# reading the newest closed cycle's version alone (a released project whose
# newest closed cycle the survey closed with no version), and the condition
# leaving the import out. The window is held here through the real command
# on every kind of baseline ``surveys.feature.baseline_of`` answers that is
# not the newest closed cycle's own version: each standing kind, in the shape
# an import or an ingest leaves — no closed cycle at all — and a release
# that lies between two cycles closed with no version.


def _standing_baseline(root: Path, kind: str) -> None:
    """The standing baseline of ``kind``, ``import`` or ``ingest``, written as
    test_fix_feature_baseline_resurvey._standing_ingest writes the ingest —
    the toolchain's flags table included, which the import of
    tests/cross/test_baseline__survey_plan.py does not write — and as
    tests/cross/test_baseline__survey_plan.py builds the import for the
    rest: the standing ``spec`` decision approved, the baseline gate's
    record, the standing closure closed."""
    from vsdd.config import load
    from vsdd.gates.baseline import create
    from vsdd.state.cycles import STANDING, closure_update
    from vsdd.state.worktrees import target_head
    from tests.unit.flags_plan_project import TOOLCHAIN_REL
    from . import survey_plan_project
    from .state_fixtures import spec_file

    spec_file(root, TOOLCHAIN_REL, "[flags]\ndetected = false\n")
    survey_plan_project.approve_spec(root, standing=True)
    _branch, head = target_head(root, load(root / ".factory" / "factory.toml"))
    create(root, kind, head=head)
    closure_update(
        root, STANDING, kind, "",
        lambda record: record.update(
            {"state": "closed", "closed": "2026-11-20T08:00:00Z"}))


def _window_cycle(root: Path, story: str) -> str:
    """A feature cycle of its own change request on the trivial route, the
    story's file written and the story admitted, the person's ``descope``
    settled: the window, opened by the store's own functions."""
    from vsdd.state.cycles import cycle_open, cycle_read, cycle_write
    from vsdd.state.requests import request_new

    request = request_new(root, title="The change", body="A change request\n")
    record = cycle_open(root, kind="feature", title="The change",
                        request=str(request["id"]))
    cid = str(record["id"])
    written = dict(cycle_read(root, cid))
    written["route"] = "trivial"
    cycle_write(root, written)
    fde._second_story(root, cid, story)
    fde._block(root, cid, choice="descope")
    return cid


def _assert_the_window_and_its_command(root: Path, cid: str) -> None:
    """What the window promises, through the real command: the close with no
    version refuses at exit 2 naming the survey with the cycle's own
    request, --json and plain, and the command taken from that refusal,
    typed as the workflow types it, closes the cycle with no version."""
    refused = _person_close(root, cid, "--json")
    assert refused.returncode == 2, (refused.stdout, refused.stderr)
    assert _survey_remedy(root, cid) in refused.stdout, (
        refused.stdout, refused.stderr)
    plain = _person_close(root, cid)
    assert plain.returncode == 2, (plain.stdout, plain.stderr)
    assert _survey_remedy(root, cid) in plain.stderr, (
        plain.stdout, plain.stderr)

    typed = _close_then_type(root, cid)
    assert typed.returncode == 1, (typed.stdout, typed.stderr)
    assert "descoped" in str(json.loads(typed.stdout).get("error", "")), typed
    closed = fde.cycle_read(root, cid) or {}
    assert closed.get("closed") and closed.get("version", None) == "", closed


def _standing_window(tmp_path: Path, kind: str):
    """A project that holds no cycle record but the one opened here — the
    shape an import or an ingest leaves; the landed builder's own cycle
    folder is removed by its ``with_cycle=False`` — with the standing
    baseline of ``kind`` and one feature cycle in the window. The three
    readings the close's condition could be narrowed to are asserted of the
    world itself: no closed cycle stands, no release, and ``baseline_of``
    answers the standing kind."""
    from vsdd.state.surveys.feature import (
        _closed_newest, _last_release, baseline_of)
    from . import survey_plan_project

    root = survey_plan_project.make(tmp_path / kind, brief=False,
                                    with_cycle=False)
    _standing_baseline(root, kind)
    cid = _window_cycle(root, fde.STORY)
    assert _closed_newest(root) == [], _closed_newest(root)
    assert _last_release(root) == ("", ""), _last_release(root)
    assert baseline_of(root) == kind, baseline_of(root)
    return root, cid


def test_the_window_holds_on_a_standing_import_with_no_closed_cycle(tmp_path):
    """An imported project: the standing ``import`` baseline, no cycle
    closed, no release. The close names the survey with the cycle's own
    request, plain and --json, exit 2, and the command taken from the
    refusal closes the cycle with no version (measured through the real
    bin/vsdd on the repair's first mark, 2026-12-08). Red with the
    condition counting a release and an ingest alone, and red with the
    condition asking for a closed cycle before the baseline (the rows'
    breaks), each of which answers the version sentence here."""
    root, cid = _standing_window(tmp_path, "import")
    _assert_the_window_and_its_command(root, cid)


def test_the_window_holds_on_a_standing_ingest_with_no_closed_cycle(tmp_path):
    """An ingested project in the same shape: the standing ``ingest``
    baseline, no cycle closed, no release. The first form's ingest world
    holds one cycle closed with no version beside the baseline; here none
    stands. Red with the condition counting a release and an import alone,
    and red with the condition asking for a closed cycle before the
    baseline (the rows' breaks)."""
    root, cid = _standing_window(tmp_path, "ingest")
    _assert_the_window_and_its_command(root, cid)


def test_the_window_holds_on_a_release_between_cycles_closed_with_no_version(
        tmp_path):
    """A released project whose newest and whose oldest closed cycle hold no
    version: c-1 closed with no version long ago, then a cycle the landed
    helper writes as released at 1.0.0 (a record with a version, not a
    release the gate approved), then a first feature cycle closed with no
    version by the command the close's refusal names, then a second feature
    cycle in the window.
    ``baseline_of`` answers the release that lies between — the newest
    closed cycle WITH a version — so the window holds both times: the close
    names the survey with the cycle's request and the command taken from
    the refusal closes it with no version. Red with the condition reading
    the oldest closed cycle's version alone (the first window answers the
    version sentence) and red with it reading the newest one's alone (the
    second does): the rows' breaks."""
    from vsdd.state.surveys.feature import _closed_newest, baseline_of
    from . import survey_plan_project
    from .story_ready import make_project as make_story_project
    from .survey_build_project import close_cycle

    root = make_story_project(tmp_path / "between")
    close_cycle(root, "c-1")  # closed in 2000, no version
    survey_plan_project.release_baseline(root, "1.0.0")  # closed 2026-11-02
    first = _window_cycle(root, fde.STORY)
    # the first window: the release is the newest closed cycle, the oldest
    # one holds no version; its command closes the cycle now, no version
    _assert_the_window_and_its_command(root, first)

    cid = _window_cycle(root, fde.SECOND_STORY)
    closed = _closed_newest(root)
    assert [str(one.get("id", "")) for one in closed] == [
        first, "product-0", "c-1"], closed
    assert [str(one.get("version", "") or "") for one in closed] == [
        "", "1.0.0", ""], closed
    assert baseline_of(root) == "1.0.0", baseline_of(root)
    _assert_the_window_and_its_command(root, cid)


def test_a_hotfix_window_beside_an_open_cycle_names_the_survey_on_a_buried_release(
        tmp_path):
    """The baseline reading held where the cure still asks it (the check's
    break co-final-product-362-C1-1): a hotfix opened beside an open
    feature cycle, on a release that lies between cycles closed with no
    version — c-1 closed with no version, product-0 released at 1.0.0, a
    first feature cycle closed with no version by the command its refusal
    names, a second feature cycle open beside the hotfix. Two cycles stand
    open, so the survey of the hotfix asks ``baseline_exists`` and the
    baseline is asked here: the close names the survey with the hotfix's
    own request, plain and --json, exit 2, and the command taken from the
    refusal closes the hotfix with no version while the feature cycle stays
    open — ``baseline_of`` answers the buried release. Red with the
    newest-closed-cycle or the oldest-closed-cycle narrowing laid with the
    cure kept (the rows' breaks): the narrowing answers no baseline here,
    and the close falls back to the version sentence, whose typed command
    is refused (ORCH-1592's dead end)."""
    from vsdd.state.cycles import cycles_open, cycle_open, cycle_read, \
        cycle_write
    from vsdd.state.requests import request_new
    from vsdd.state.surveys.feature import baseline_of
    from . import survey_plan_project
    from .story_ready import make_project as make_story_project
    from .survey_build_project import close_cycle, open_hotfix

    root = make_story_project(tmp_path / "hotfix-between")
    close_cycle(root, "c-1")  # closed in 2000, no version
    survey_plan_project.release_baseline(root, "1.0.0")
    first = _window_cycle(root, fde.STORY)
    _assert_the_window_and_its_command(root, first)  # feature-1: closed, ''

    request = request_new(root, title="The second change",
                          body="A change request\n")
    record = cycle_open(root, kind="feature", title="The second change",
                        request=str(request["id"]))
    cid = str(record["id"])
    written = dict(cycle_read(root, cid))
    written["route"] = "trivial"
    cycle_write(root, written)

    hot = open_hotfix(root)
    fde._second_story(root, hot, fde.SECOND_STORY)
    fde._block(root, hot, choice="descope")

    open_ids = sorted(str(one.get("id", "")) for one in cycles_open(root))
    assert open_ids == sorted([cid, hot]), open_ids
    assert baseline_of(root) == "1.0.0", baseline_of(root)

    refused = _person_close(root, hot, "--json")
    assert refused.returncode == 2, (refused.stdout, refused.stderr)
    assert _survey_remedy(root, hot) in refused.stdout, (
        refused.stdout, refused.stderr)
    plain = _person_close(root, hot)
    assert plain.returncode == 2, (plain.stdout, plain.stderr)
    assert _survey_remedy(root, hot) in plain.stderr, (
        plain.stdout, plain.stderr)

    answer = json.loads(refused.stdout)
    command = _command_from_refusal(str(answer["error"]))
    typed = _typed_survey(root, command)
    assert typed.returncode == 1, (typed.stdout, typed.stderr)
    assert "descoped" in str(json.loads(typed.stdout).get("error", "")), typed
    hot_record = cycle_read(root, hot) or {}
    assert hot_record.get("closed") and hot_record.get("version", "") == "", hot_record
    feature_record = cycle_read(root, cid) or {}
    assert not feature_record.get("closed"), feature_record


def test_a_single_open_hotfix_cycle_without_a_baseline_answers_the_base(tmp_path):
    """The kind conjunct of the cure's ``own_open`` held (the check's break
    co-final-product-362-C1-1, part (2)): a helper-made window whose one
    open cycle is the hotfix — c-1 closed with no version, the hotfix
    opened beside nothing, a story admitted, the descope settled — and no
    baseline at all. The survey of an open hotfix cycle asks
    ``baseline_exists`` (only the frame's one open feature cycle asks
    ``cycle_open`` in its place), so the close keeps the base's version
    sentence, plain and --json, exit 2, and the survey typed with the
    hotfix's own request answers ``baseline_exists`` and closes nothing.
    Red with the kind conjunct widened to ``in ("feature", "hotfix")``
    (the row's break): there the close names the survey here, whose typed
    answer is the refusal — the forbidden direction."""
    from vsdd.state.cycles import cycles_open, cycle_read
    from vsdd.state.surveys.feature import baseline_of
    from .story_ready import make_project as make_story_project
    from .survey_build_project import close_cycle, open_hotfix

    root = make_story_project(tmp_path / "hotfix-no-baseline")
    close_cycle(root, "c-1")
    hot = open_hotfix(root)
    fde._second_story(root, hot, fde.SECOND_STORY)
    fde._block(root, hot, choice="descope")

    open_pairs = [(str(one.get("id", "")), str(one.get("kind", "")))
                  for one in cycles_open(root)]
    assert open_pairs == [(hot, "hotfix")], open_pairs
    assert baseline_of(root) == "", baseline_of(root)

    _assert_version_remedy(_person_close(root, hot, "--json"))
    _assert_version_remedy(_person_close(root, hot))

    request = str((cycle_read(root, hot) or {}).get("request", ""))
    typed = _typed_survey(root, f"{COMMAND} {request}")
    assert typed.returncode == 1, (typed.stdout, typed.stderr)
    assert "baseline_exists" in str(
        json.loads(typed.stdout).get("error", "")), typed
    record = cycle_read(root, hot) or {}
    assert not record.get("closed"), record


# ------------------------------- the standing spec gone stale (ORCH-1753) ---
#
# The window's world ORCH-1753 measured: a standing ingest or import
# baseline whose standing ``spec`` decision reads ``stale`` (the cycle's own
# evolve, or a person's hand with a contract file) reads ``baseline_of`` empty,
# and the close with no version answered the version sentence, whose typed
# command is refused, while the survey typed with the cycle's own request
# closes the cycle. The cure's ruling (way (a)): the baseline is asked only
# where the survey itself asks ``baseline_exists`` — not for the frame's one
# open feature cycle, whose survey asks ``cycle_open`` (ORCH-198).


def _stale_standing_world(tmp_path: Path, kind: str, *, closed: bool):
    """The window on a standing baseline whose standing ``spec`` decision
    reads ``stale``, in the closed-cycle shape (a cycle closed with no
    version beside the baseline, the shape story_ready leaves) and in the
    no-closed-cycle shape (the shape an import or an ingest leaves); ``kind``
    the standing baseline's kind. The world's own readings are asserted
    here: the standing decision stale, ``baseline_of`` empty, and the
    window's cycle the frame's one open cycle."""
    from vsdd.state.cycles import cycles_open
    from vsdd.state.decisions import decision_status
    from vsdd.state.surveys.feature import baseline_of
    from . import survey_plan_project
    from .story_ready import make_project as make_story_project
    from .survey_build_project import close_cycle
    from .test_fix_feature_baseline_resurvey import (
        _evolve_specification, _seed_specification)

    shape = f"{kind}-{'closed' if closed else 'nocycle'}"
    if closed:
        root = make_story_project(tmp_path / shape)
        close_cycle(root, "c-1")
    else:
        root = survey_plan_project.make(tmp_path / shape, brief=False,
                                        with_cycle=False)
    _seed_specification(root)
    _standing_baseline(root, kind)
    cid = _window_cycle(root, fde.STORY)
    _evolve_specification(root)
    assert decision_status(root, "spec@_standing") == "stale", (
        decision_status(root, "spec@_standing"))
    assert baseline_of(root) == "", baseline_of(root)
    open_cycles = cycles_open(root)
    assert [(str(one.get("id", "")), str(one.get("kind", "")))
            for one in open_cycles] == [(cid, "feature")], open_cycles
    return root, cid


def test_the_window_holds_when_the_standing_spec_reads_stale_beside_a_closed_cycle(
        tmp_path):
    """The stale world beside a closed cycle (ORCH-1753, ingest and import
    alike: one cycle closed with no version by a helper, the standing spec
    decision stale under the baseline): the close names the survey with the
    cycle's own request, plain and --json, exit 2, and the command taken
    from the refusal closes the cycle with no version. Red first (measured
    on the mark, 2026-12-08): with the baseline question asked of the one
    open feature cycle, the close answered the version sentence here, whose
    typed command is refused."""
    for kind in ("ingest", "import"):
        root, cid = _stale_standing_world(tmp_path, kind, closed=True)
        _assert_the_window_and_its_command(root, cid)


def test_the_window_holds_when_the_standing_spec_reads_stale_with_no_closed_cycle(
        tmp_path):
    """The stale world in the shape an import or an ingest leaves — no
    closed cycle at all (ORCH-1753, ingest and import alike). The close
    names the survey and the command taken from the refusal closes the
    cycle with no version. Red first, as the closed-cycle shape is."""
    for kind in ("ingest", "import"):
        root, cid = _stale_standing_world(tmp_path, kind, closed=False)
        _assert_the_window_and_its_command(root, cid)


def test_a_second_cycle_open_beside_keeps_the_version_sentence(tmp_path):
    """The boundary the cure keeps (the reviewer's too-broad reason, made
    exact): a no-baseline world of two open cycles — a hotfix the helper
    opened beside the window's feature cycle, c-1 closed with no version
    beside both. Two cycles stand open, so the survey of the window's cycle
    asks ``baseline_exists``, not ``cycle_open``: the close keeps the base's
    version sentence, plain and --json, exit 2, and the survey typed with
    the cycle's own request answers ``baseline_exists`` and closes nothing —
    the version sentence names the base's own answer here. Green on the
    mark and after the cure: a pin on the kept boundary."""
    from vsdd.state.cycles import cycles_open, cycle_read
    from vsdd.state.surveys.feature import baseline_of
    from .story_ready import make_project as make_story_project
    from .survey_build_project import close_cycle, open_hotfix

    root = make_story_project(tmp_path / "two-open")
    close_cycle(root, "c-1")
    cid = _window_cycle(root, fde.STORY)
    hot = open_hotfix(root)
    open_ids = sorted(str(one.get("id", "")) for one in cycles_open(root))
    assert open_ids == sorted([cid, hot]), open_ids
    assert baseline_of(root) == "", baseline_of(root)

    _assert_version_remedy(_person_close(root, cid, "--json"))
    _assert_version_remedy(_person_close(root, cid))
    typed = _typed_survey(root, f"{COMMAND} "
                                 f"{str((cycle_read(root, cid) or {})['request'])}")
    assert typed.returncode == 1, (typed.stdout, typed.stderr)
    assert "baseline_exists" in str(json.loads(typed.stdout).get("error", "")), typed
    record = cycle_read(root, cid) or {}
    assert not record.get("closed"), record


# ----------------------------------------- the predicate, guard by guard ---
#
# The class walked for the further form (one break a branch of the
# predicate, of the refusal and of what ``baseline_of`` reads; the table of
# breaks by outcome stands with the repair's record): four more breaks left
# the round's files green while an answer moved in a world the product
# makes. Each guard is held here from the side no test held it from,
# through the real command.


def test_the_window_holds_on_the_bugfix_route(tmp_path):
    """The third fast route: a feature cycle on the ``bugfix`` route in the
    window stands as the trivial and the hotfix route do (each held by a
    test above) — the close names the survey with the request and the
    command taken from the refusal closes the cycle with no version. Red
    with the route guard leaving ``bugfix`` out (the row's break), which
    answers the version sentence here."""
    root, cid = fde._world(tmp_path / "bugfix", "bugfix")
    fde._block(root, cid, choice="descope")
    _assert_the_window_and_its_command(root, cid)


def test_a_cycle_with_no_blocked_decision_answers_the_base(tmp_path):
    """Outside the window, before any decision: a fast-route feature cycle
    that holds no ``blocked.feature`` decision at all. The store refuses
    the read of a decision that is not there and the predicate answers
    empty: the close with no version says the base's version sentence,
    plain and --json, exit 2. Red with the store's refusal no longer caught
    (the row's break), which answers the factory's internal error in the
    sentence's place, exit 2."""
    root, cid = fde._world(tmp_path / "no-decision", "trivial")

    answered = _person_close(root, cid, "--json")
    _assert_version_remedy(answered)
    plain = _person_close(root, cid)
    _assert_version_remedy(plain)


def test_a_blocked_decision_settled_otherwise_answers_the_base(tmp_path):
    """The window is the ``descope`` alone: a ``blocked.feature`` decision
    the person settled ``retry`` (stored ``approved``) or ``direct``
    (stored ``revise``) leaves the cycle at work, and the close with no
    version says the base's version sentence, plain and --json, exit 2 —
    never `the descope is settled`. Red with a decision stored ``approved``
    counted, and red with one stored ``revise`` counted (the rows'
    breaks)."""
    from vsdd.state.decisions import decision_read, settle_decision

    for choice, note, stored in (("retry", "", "approved"),
                                 ("direct", "write it again", "revise")):
        root, cid = fde._world(tmp_path / choice, "trivial")
        fde._block(root, cid)
        settle_decision(root, f"blocked.feature@{cid}", choice, [], note,
                        fde.PERSON)
        record = decision_read(root, f"blocked.feature@{cid}")
        assert str(record.get("status", "")) == stored, record

        answered = _person_close(root, cid, "--json")
        _assert_version_remedy(answered)
        plain = _person_close(root, cid)
        _assert_version_remedy(plain)


# --------------------------------- what the cure's own question still asks ---
#
# ORCH-1880, the tests round behind co-final-product-362: after ORCH-1753's
# cure the baseline is asked only where the window's cycle is not the
# frame's one open feature cycle (a second cycle open beside it, or a
# hotfix) — and what is still asked there is held by its own worlds: the
# window on a standing import, on a standing ingest, and on a release with
# no cycle closed before it, and the store fault of the cure's own read of
# the open cycles (the `except StoreError` arm). Each world measured on the
# base through the real bin/vsdd (2026-12-08); each red by its rows of the
# round's table, laid with the cure kept.


def _window_beside_open_cycle(tmp_path: Path, kind: str):
    """The window beside a second open cycle, on the standing baseline of
    ``kind``, in the shape an import or an ingest leaves: no closed cycle,
    no release, a feature cycle in the window and a hotfix cycle open
    beside it. The world asserted of itself: two cycles open,
    ``baseline_of`` answers the kind."""
    from vsdd.state.cycles import cycles_open
    from vsdd.state.surveys.feature import (
        _closed_newest, _last_release, baseline_of)
    from . import survey_plan_project
    from .survey_build_project import open_hotfix

    root = survey_plan_project.make(tmp_path / kind, brief=False,
                                    with_cycle=False)
    _standing_baseline(root, kind)
    cid = _window_cycle(root, fde.STORY)
    hot = open_hotfix(root)
    open_pairs = sorted((str(one.get("id", "")), str(one.get("kind", "")))
                        for one in cycles_open(root))
    assert open_pairs == sorted([(cid, "feature"), (hot, "hotfix")]), open_pairs
    assert _closed_newest(root) == [], _closed_newest(root)
    assert _last_release(root) == ("", ""), _last_release(root)
    assert baseline_of(root) == kind, baseline_of(root)
    return root, cid


def _assert_the_window_holds_beside_a_second_open_cycle(
        tmp_path: Path, kind: str) -> None:
    """The shared body of the two standing-baseline worlds (ORCH-1880): the
    close with no version names the survey with the window's own request,
    plain and --json, exit 2."""
    root, cid = _window_beside_open_cycle(tmp_path, kind)

    refused = _person_close(root, cid, "--json")
    assert refused.returncode == 2, (refused.stdout, refused.stderr)
    assert _survey_remedy(root, cid) in refused.stdout, (
        refused.stdout, refused.stderr)
    assert "give the released version" not in refused.stdout, refused.stdout
    plain = _person_close(root, cid)
    assert plain.returncode == 2, (plain.stdout, plain.stderr)
    assert _survey_remedy(root, cid) in plain.stderr, (
        plain.stdout, plain.stderr)


def test_a_second_cycle_open_beside_holds_the_window_on_a_standing_import(
        tmp_path):
    """The window held where the cure still asks the baseline (ORCH-1880):
    two cycles stand open — the window's feature cycle and a hotfix beside
    it — on a standing ``import`` baseline, no closed cycle, no release.
    The close with no version names the survey with the window's own
    request, plain and --json, exit 2. Red with the last-release narrowing
    laid with the cure kept, red with the import left out of the reading,
    and red with a closed cycle asked first (the rows' breaks): the
    narrowed reading answers no baseline here and the close falls back to
    the version sentence, whose typed command is refused (ORCH-1592's dead
    end)."""
    _assert_the_window_holds_beside_a_second_open_cycle(tmp_path, "import")


def test_a_second_cycle_open_beside_holds_the_window_on_a_standing_ingest(
        tmp_path):
    """The same world on the standing ``ingest`` baseline (ORCH-1880): red
    with the last-release narrowing, red with the ingest left out of the
    reading, and red with a closed cycle asked first (the rows' breaks),
    each of which answers the version sentence here."""
    _assert_the_window_holds_beside_a_second_open_cycle(tmp_path, "ingest")


def test_the_window_holds_on_a_release_with_no_cycle_closed_before_it(
        tmp_path):
    """The third world the cure's question still asks (ORCH-1880): a
    hotfix window on a release nothing was closed before — the landed
    helper's released record ``product-0`` at 1.0.0 stands alone among the
    closed cycles, the builder's own ``c-1`` open beside the hotfix. The
    close with no version names the survey with the hotfix's own request,
    plain and --json, exit 2, ``baseline_of`` answering the release. The
    complement of the standing worlds: red with a release counted only
    where a cycle was closed before it (the table's row
    cofp273-baseline-condition-counts-a-release-only-after-a-closed-cycle-cure-kept:
    the narrowed reading answers no baseline here and the close falls back
    to the version sentence); green under the table's six other breaks of
    the baseline condition and under the store fault's row, each laid
    alone (2026-12-09): the window holds under each."""
    from vsdd.state.cycles import cycles_open
    from vsdd.state.surveys.feature import (
        _closed_newest, _last_release, baseline_of)
    from . import survey_plan_project
    from .story_ready import make_project as make_story_project
    from .survey_build_project import open_hotfix

    root = make_story_project(tmp_path / "release-first")
    survey_plan_project.release_baseline(root, "1.0.0")
    hot = open_hotfix(root)
    fde._second_story(root, hot, fde.SECOND_STORY)
    fde._block(root, hot, choice="descope")

    open_pairs = sorted((str(one.get("id", "")), str(one.get("kind", "")))
                        for one in cycles_open(root))
    assert open_pairs == [("c-1", "product"), (hot, "hotfix")], open_pairs
    closed = [(str(one.get("id", "")), str(one.get("version", "") or ""))
              for one in _closed_newest(root)]
    assert closed == [("product-0", "1.0.0")], closed
    assert baseline_of(root) == "1.0.0", baseline_of(root)
    assert _last_release(root)[0] == "1.0.0", _last_release(root)

    refused = _person_close(root, hot, "--json")
    assert refused.returncode == 2, (refused.stdout, refused.stderr)
    assert _survey_remedy(root, hot) in refused.stdout, (
        refused.stdout, refused.stderr)
    assert "give the released version" not in refused.stdout, refused.stdout
    plain = _person_close(root, hot)
    assert plain.returncode == 2, (plain.stdout, plain.stderr)
    assert _survey_remedy(root, hot) in plain.stderr, (
        plain.stdout, plain.stderr)


def _corrupt_clone_record(root: Path) -> None:
    """The clone record that does not parse: ``.factory/local/clone.json``
    holding no JSON, so the store's read of it raises
    :class:`~vsdd.state.store.StoreCorrupt` and
    :func:`vsdd.state.cycles.cycles_open` raises through its caller — the
    read the cure's own ``except StoreError`` arm answers."""
    local = root / ".factory" / "local"
    local.mkdir(parents=True, exist_ok=True)
    (local / "clone.json").write_text("{ this is not json\n", encoding="utf-8")


def _assert_the_store_read_stands_refused(root: Path) -> None:
    """The world asserted of itself: the open cycles' read raises
    ``StoreCorrupt`` — the raise the predicate's arm answers."""
    from vsdd.state.cycles import cycles_open
    from vsdd.state.store import StoreCorrupt

    try:
        cycles_open(root)
    except StoreCorrupt:
        return
    raise AssertionError("the clone record parses; the arm is not exercised")


def _window_with_corrupt_clone(tmp_path: Path, name: str, *,
                               standing: bool) -> tuple:
    """The window's world with the clone record corrupted: the closed
    product cycle of the story-ready shape, the standing ingest when
    ``standing`` is given, one feature cycle in the window, and
    ``.factory/local/clone.json`` holding no JSON."""
    from .story_ready import make_project as make_story_project
    from .survey_build_project import close_cycle
    from .test_fix_feature_baseline_resurvey import _standing_ingest

    root = make_story_project(tmp_path / name)
    close_cycle(root, "c-1")
    if standing:
        _standing_ingest(root)
    cid = _window_cycle(root, fde.STORY)
    _corrupt_clone_record(root)
    return root, cid


def test_a_corrupt_clone_keeps_the_survey_answer_on_a_standing_ingest(
        tmp_path):
    """The store fault of the cure's own read (ORCH-1880): a window on a
    standing ingest whose clone record does not parse — ``cycles_open``
    raises ``StoreCorrupt``, the arm answers ``[]``, and the close with no
    version names the survey as on the base, plain and --json, exit 2.
    Red with the arm turned into ``raise`` (the row's break): the close
    answers the store's internal error in the sentence's place."""
    root, cid = _window_with_corrupt_clone(tmp_path, "corrupt-ingest",
                                           standing=True)
    from vsdd.state.surveys.feature import baseline_of

    assert baseline_of(root) == "ingest", baseline_of(root)
    _assert_the_store_read_stands_refused(root)

    refused = _person_close(root, cid, "--json")
    assert refused.returncode == 2, (refused.stdout, refused.stderr)
    assert _survey_remedy(root, cid) in refused.stdout, (
        refused.stdout, refused.stderr)
    assert "give the released version" not in refused.stdout, refused.stdout
    plain = _person_close(root, cid)
    assert plain.returncode == 2, (plain.stdout, plain.stderr)
    assert _survey_remedy(root, cid) in plain.stderr, (
        plain.stdout, plain.stderr)


def test_a_corrupt_clone_keeps_the_version_answer_without_a_baseline(
        tmp_path):
    """The same fault where no baseline stands (ORCH-1880): the corrupt
    clone record, the window, and ``baseline_of`` empty — the arm answers
    ``[]`` and the close with no version keeps the base's version
    sentence, plain and --json, exit 2, whose typed command the release
    checkpoint refuses. Red with the arm turned into ``raise`` (the row's
    break): the close answers the store's internal error instead."""
    root, cid = _window_with_corrupt_clone(tmp_path, "corrupt-no-baseline",
                                           standing=False)
    from vsdd.state.surveys.feature import baseline_of

    assert baseline_of(root) == "", baseline_of(root)
    _assert_the_store_read_stands_refused(root)

    _assert_version_remedy(_person_close(root, cid, "--json"))
    _assert_version_remedy(_person_close(root, cid))
