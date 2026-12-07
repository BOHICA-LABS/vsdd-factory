"""The member at a hub's wave close and gate jobs (ORCH-791, ORCH-792).

``wave.py``'s close rule read the run's member from ``ctx.site`` alone, and
no row of the checkpoint sets the site: at ``vsdd checkpoint wave`` the
member was the empty string, so the hub's own integration worktree was
asked (WorktreeError ``hub``) and the open units were counted over every
member. The rule now names the member where the frame has one — the site's
name where a survey set it, else the member part of the subject
``W-NN.<repo>`` — and passes it to ``cycle_units`` and to
``_integration_head``. The two ``worktrees.detached`` calls of the gates
(the own tree of a check's commands and the benchmark reference's base
tree) now name the member their scope holds.

The bound (USER row 89): no verdict, no gate line, no decision kind and no
key of any answer changes; in a plain single project every byte of every
survey, gate and checkpoint answer is the base's, held here by playing the
base's own two functions against the fixed ones.

Measured on the base b2e87baa (2026-12-06): a member's wave checkpoint
after the last passed round exits 1 with ``the wave checkpoint could not
finish: the integration worktree of a hub names a member: integration_path
takes the member's repo``; with web's story of the same wave open it exits
0 with ``status`` ``partial``; a member's wave gate with
``commands.mutation`` answers ``the job crashed: WorktreeError: delivery at
a hub is not built in this release``.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

from tests.unit.hub_project import caller, make_hub, vsdd
from tests.unit.test_hub_gates import _deliver, _member_head

API_IDENTITY = ["-c", "user.email=factory@example.test",
                "-c", "user.name=Factory Test"]

# The base's own two functions (b2e87baa), kept as text: the single
# project's play is run against them (ORCH-791 case 7).
BASE_WAVE_RULES = '''
def close_rule(ctx) -> bool:
    """The base's close rule, word for word (b2e87baa)."""
    from .. import verdicts
    from ...gates.gate_wave import review_rounds
    from .units import cycle_units
    from . import held

    if held(ctx):
        return False
    repo = str(getattr(getattr(ctx, "site", None), "name", "") or "")
    if cycle_units(ctx.root, ctx.cycle, "wave", ctx.subject, repo=repo):
        return False
    rounds = review_rounds(ctx.root, ctx.subject)
    if not rounds or not rounds[-1].get("passed"):
        return False
    head = str(rounds[-1].get("sha", "") or "")
    if not head or head != _integration_head(ctx.root):
        return False
    verdict = verdicts.verdict(ctx.root, ctx.subject, workflow="wave")
    if verdict.get("outcome") != "converged":
        return False
    if str(verdict.get("head", "") or "") != head:
        return False
    ctx.measured["wave_verdict"] = verdicts.summary(ctx.root, ctx.subject,
                                                    workflow="wave")
    return True


def _integration_head(root) -> str:
    from .. import worktrees
    from ..gitrun import GitError

    tree = worktrees.integration_path(root)
    if not (tree / ".git").exists():
        return ""
    try:
        return worktrees.head(tree)
    except (worktrees.WorktreeError, GitError, OSError):
        return ""
'''


def _set(hub, tmp, key, value) -> None:
    code, out, err = vsdd(hub, "config", "set", key, value, tmp=tmp)
    assert code == 0, (out, err)


def _wave_world(tmp_path, *, members=("api",)):
    """A hub with every member's story admitted into W-01 and the story
    runs' locks released, the way the fork's play builds one. The stories
    stay undelivered; a case delivers the member's it gates."""
    from tests.unit.hub_project import admitted_story
    from vsdd.state import locks
    from vsdd.state.cycles import closure_update

    hub = make_hub(tmp_path)
    home = tmp_path / "home"
    _set(hub, home, "commands.test", "echo '<testsuite/>' > report.xml")
    _set(hub, home, "commands.test_report", "junit:report.xml")
    stories = []
    for index, member in enumerate(members, start=1):
        story = f"S-{index}.01"
        run = admitted_story(hub, home, story=story, repo=member)
        stories.append(story)
        locks.lock_release(hub, run=run, reason="test")
    closure_update(hub, "c-1", "plan", "",
                   lambda r: r.setdefault("waves", {}).update(
                       {"W-01": stories}))
    return hub, stories


def _stand_wave_verdict(monkeypatch, subject, head):
    """A converged verdict at ``head``, stood the way the single project's
    close tests stand one (survey_build_project.stand_verdict)."""
    from tests.unit import survey_build_project as sbp
    from vsdd.state import verdicts as verdicts_mod

    verdict = {"perimeter": "wave", "subject": subject, "head": head,
               "passes": 1, "rounds_used": 1, "outcome": "converged",
               "reason": "clean", "blocking": [], "advisory": [],
               "deferred": [], "dismissed": [], "coverage_missing": []}
    real_verdict = verdicts_mod.verdict
    sbp.stand_verdict(
        monkeypatch,
        lambda project, what, workflow="story", **kw: verdict
        if workflow == "wave" else real_verdict(project, what,
                                                workflow=workflow, **kw))
    form = dict(verdict, patch_id="", advisory=0, dismissed=0, waived=0)
    real_summary = verdicts_mod.summary
    monkeypatch.setattr(verdicts_mod, "summary",
                        lambda project, what, workflow="story": form
                        if workflow == "wave" else real_summary(
                            project, what, workflow=workflow), raising=False)


def _survey_wave(hub, tmp_path, member):
    code, out, err = vsdd(hub, "survey", "wave", "--repo", member, "--json",
                          key=caller(hub), tmp=tmp_path / "home")
    assert code == 0, (out, err)
    return json.loads(out)


def _checkpoint_wave(hub, tmp_path, run, subject):
    code, out, err = vsdd(hub, "checkpoint", "wave", "--run", run,
                          "--subject", subject, "--json", key=caller(hub),
                          tmp=tmp_path / "home")
    return code, (json.loads(out) if out.strip() else {}), err


def _gate_passes(hub, run, member="api"):
    from vsdd.gates import gate_wave

    result = gate_wave.measure(hub, "W-01", run, repo=member, wait=180)
    assert result["ok"] is True, result
    assert result["passed"] is True, result
    return result


def _member_wave_run(hub, tmp_path, member="api"):
    """The survey's run of the member's part: subject ``W-01.<member>``."""
    answer = _survey_wave(hub, tmp_path, member)
    assert answer["subject"] == f"W-01.{member}", answer
    return answer["run_id"]


def _prepared(hub, tmp_path, monkeypatch, *, verdict_head=None, story="S-1.01"):
    """Survey, deliver, gate passed: the world past the round, with a
    converged verdict stood at the round's head unless ``verdict_head``
    is ``None``."""
    run = _member_wave_run(hub, tmp_path)
    head = _deliver(hub, story, "api")
    _gate_passes(hub, run)
    if verdict_head is not None:
        _stand_wave_verdict(monkeypatch, "W-01.api", verdict_head(head))
    return run, head


# ---------------------------------------------------------------- ORCH-791 ---

def test_member_wave_closes_after_passed_round_and_verdict(tmp_path,
                                                           monkeypatch):
    """ORCH-791 case 1 (red on the base with the integration_path hub
    error): the member's round passed at the member's integration head, a
    converged verdict stood there, no unit open — the checkpoint exits 0
    with ``status`` ``done`` and the closure of W-01.api carries the
    verdict."""
    from vsdd.state.cycles import closure_find

    hub, _stories = _wave_world(tmp_path, members=("api",))
    run, head = _prepared(hub, tmp_path, monkeypatch,
                          verdict_head=lambda own: own)
    code, data, err = _checkpoint_wave(hub, tmp_path, run, "W-01.api")
    assert code == 0, (data, err)
    assert data["ok"] is True, data
    assert data["status"] == "done", data
    closure = closure_find(hub, "wave", "W-01.api") or {}
    assert closure.get("state") == "closed", closure
    stood = closure.get("verdict") or {}
    assert stood.get("outcome") == "converged", closure
    assert stood.get("head") == head, closure


def test_checkpoint_after_passed_round_without_verdict_closes_nothing(
        tmp_path, monkeypatch):
    """ORCH-791 case 2 (red on the base, which exited 1): after the passed
    round with no verdict stood the checkpoint exits 0, answers ``partial``
    and closes nothing."""
    from vsdd.state.cycles import closure_find

    hub, _stories = _wave_world(tmp_path, members=("api",))
    run, _head = _prepared(hub, tmp_path, monkeypatch, verdict_head=None)
    code, data, err = _checkpoint_wave(hub, tmp_path, run, "W-01.api")
    assert code == 0, (data, err)
    assert data["ok"] is True, data
    assert data["status"] == "partial", data
    closure = closure_find(hub, "wave", "W-01.api") or {}
    assert closure.get("state") != "closed", closure


def test_another_members_open_story_does_not_hold_the_close(tmp_path,
                                                            monkeypatch):
    """ORCH-791 case 3 (red on the base, which answered ``partial``): web's
    story of W-01 admitted and open beside api's delivered one — api's part
    closes: the open units are the run's member's only (hub-state 3.6)."""
    from vsdd.state.cycles import closure_find
    from vsdd.state.surveys.units import cycle_units

    hub, _stories = _wave_world(tmp_path, members=("api", "web"))
    run, head = _prepared(hub, tmp_path, monkeypatch,
                          verdict_head=lambda own: own)
    code, data, err = _checkpoint_wave(hub, tmp_path, run, "W-01.api")
    assert code == 0, (data, err)
    assert data["status"] == "done", data
    closure = closure_find(hub, "wave", "W-01.api") or {}
    assert closure.get("state") == "closed", closure
    assert closure.get("verdict", {}).get("head") == head, closure
    # web's own part of the wave stays open beside it
    web_closure = closure_find(hub, "wave", "W-01.web") or {}
    assert web_closure.get("state") != "closed", web_closure
    # the filter the close reads with, measured on the base and after:
    # the member's open units only
    assert cycle_units(hub, "c-1", "wave", "W-01.api", repo="api") == []
    assert cycle_units(hub, "c-1", "wave", "W-01.api", repo="") == ["S-2.01"]


def test_members_own_open_story_holds_its_close(tmp_path, monkeypatch):
    """ORCH-791 case 4 (guard, green on the base too): the member's own
    story, its delivery taken back after the round passed, keeps the wave
    open: the open-unit check stands (the member filter is case 3's)."""
    from vsdd.state.cycles import closure_find, closure_update

    hub, _stories = _wave_world(tmp_path, members=("api",))
    run, _head = _prepared(hub, tmp_path, monkeypatch, verdict_head=None)
    closure_update(hub, "c-1", "story", "S-1.01",
                   lambda record: record.pop("delivery", None))
    _stand_wave_verdict(monkeypatch, "W-01.api", _member_head(hub, "api"))
    code, data, err = _checkpoint_wave(hub, tmp_path, run, "W-01.api")
    assert code == 0, (data, err)
    assert data["status"] in ("partial", "blocked"), data
    closure = closure_find(hub, "wave", "W-01.api") or {}
    assert closure.get("state") != "closed", closure


def test_round_at_another_head_leaves_the_wave_open(tmp_path, monkeypatch):
    """ORCH-791 case 5 (the guard of the landed row c1-2-wave-head, at a
    hub): a member commit after the round moves the member's integration
    head; a round at another commit than the integration head leaves the
    wave open."""
    from vsdd.state.cycles import closure_find

    hub, _stories = _wave_world(tmp_path, members=("api",))
    run, _head = _prepared(hub, tmp_path, monkeypatch, verdict_head=None)
    integrated = hub / ".worktrees" / "_integration" / "api"
    subprocess.run(
        ["git", *API_IDENTITY, "commit", "--allow-empty", "-qm", "advance"],
        cwd=str(integrated), check=True, capture_output=True, text=True)
    _stand_wave_verdict(monkeypatch, "W-01.api", _member_head(hub, "api"))
    code, data, err = _checkpoint_wave(hub, tmp_path, run, "W-01.api")
    assert code == 0, (data, err)
    assert data["status"] == "partial", data
    closure = closure_find(hub, "wave", "W-01.api") or {}
    assert closure.get("state") != "closed", closure


def test_verdict_at_another_head_leaves_the_wave_open(tmp_path, monkeypatch):
    """ORCH-791 case 6 (guard): a converged verdict stood at another head
    than the round's leaves the wave open."""
    from vsdd.state.cycles import closure_find

    hub, _stories = _wave_world(tmp_path, members=("api",))
    run, _head = _prepared(hub, tmp_path, monkeypatch, verdict_head=None)
    _stand_wave_verdict(monkeypatch, "W-01.api", "0" * 40)
    code, data, err = _checkpoint_wave(hub, tmp_path, run, "W-01.api")
    assert code == 0, (data, err)
    assert data["status"] == "partial", data
    closure = closure_find(hub, "wave", "W-01.api") or {}
    assert closure.get("state") != "closed", closure


def _cut_member_entry(hub, name) -> None:
    """Cut the member's ``[[repo]]`` stanza out of the hub's configuration:
    the run's subject then names a member the configuration no longer
    holds."""
    config = hub / ".factory" / "factory.toml"
    lines = config.read_text(encoding="utf-8").splitlines(keepends=True)
    kept: list[str] = []
    index = 0
    dropped = False
    while index < len(lines):
        if (lines[index].strip() == "[[repo]]" and index + 1 < len(lines)
                and lines[index + 1].strip() == f'name = "{name}"'):
            dropped = True
            index += 2
            while index < len(lines) and not lines[index].startswith("["):
                index += 1
            continue
        kept.append(lines[index])
        index += 1
    assert dropped, "".join(lines)
    config.write_text("".join(kept), encoding="utf-8")


def test_checkpoint_of_a_member_the_configuration_lost(tmp_path, monkeypatch):
    """ORCH-791 ruling (c), the departure recorded in the outcome: where
    the run's subject names a member the configuration no longer holds, the
    checkpoint answers the true sentence — and ORCH-851's words name the
    run's subject and the member and say what to do, ``the member api of
    this run's subject W-01.api is no [[repo]] entry of the hub's
    factory.toml: put its entry back and run the wave again`` (the
    departure's words had named ``--repo api``, an option the call never
    typed; the base's words said the call named no member while the run's
    own did).
    Held in both shapes: the member alone, and with another member's story
    of the wave open beside it (where the base answered ``partial`` and
    closed nothing)."""
    for label, members in (("alone", ("api",)), ("beside", ("api", "web"))):
        hub, _stories = _wave_world(tmp_path / label, members=members)
        run, _head = _prepared(hub, tmp_path / label, monkeypatch,
                              verdict_head=lambda own: own)
        _cut_member_entry(hub, "api")
        code, data, err = _checkpoint_wave(hub, tmp_path / label, run,
                                           "W-01.api")
        assert code == 1, (label, data, err)
        assert data["ok"] is False, (label, data)
        expected = ("the wave checkpoint could not finish: the member api"
                    " of this run's subject W-01.api is no [[repo]] entry"
                    " of the hub's factory.toml: put its entry back and"
                    " run the wave again")
        assert expected in str(data.get("error")), (label, data)
        assert "the integration worktree of a hub names a member" \
            not in str(data.get("error")), (label, data)


def test_the_lost_members_remedy_runs_the_wave_again(tmp_path, monkeypatch):
    """ORCH-941: the refusal's remedy, played as the sentence says it,
    through the real checkpoint. The refused checkpoint has ended its own
    run already (the run record's ``ended`` stamp, the lock gone), so the
    remedy is the entry put back and the wave run again: the entry put
    back, the member's wave surveyed again — a new run — its gate passed,
    and the new run's checkpoint answers ``done``."""
    from vsdd.state.cycles import closure_find

    hub, _stories = _wave_world(tmp_path, members=("api",))
    run, _head = _prepared(hub, tmp_path, monkeypatch,
                           verdict_head=lambda own: own)
    config = hub / ".factory" / "factory.toml"
    kept = config.read_text(encoding="utf-8")
    _cut_member_entry(hub, "api")
    code, data, err = _checkpoint_wave(hub, tmp_path, run, "W-01.api")
    assert code == 1, (data, err)
    assert "put its entry back and run the wave again" \
        in str(data.get("error")), data
    # the refusal ended its own run: no lock stands over it any more, and
    # the run record carries its `ended` stamp
    lock_path = hub / ".factory" / "local" / "lock.json"
    assert not lock_path.exists() or all(
        entry.get("run") != run
        for entry in json.loads(lock_path.read_text(encoding="utf-8"))
        .get("locks", [])), lock_path
    from vsdd.state.runs import run_read
    assert (run_read(hub, run) or {}).get("ended"), run_read(hub, run)
    # the remedy: the entry put back
    config.write_text(kept, encoding="utf-8")
    # ... the member's wave surveyed again — a new run
    new_run = _member_wave_run(hub, tmp_path)
    assert new_run and new_run != run, (run, new_run)
    # ... its gate passed
    _gate_passes(hub, new_run)
    # ... and the new run's checkpoint answers done
    code, data, err = _checkpoint_wave(hub, tmp_path, new_run, "W-01.api")
    assert code == 0, (data, err)
    assert data["ok"] is True, data
    assert data["status"] == "done", data
    closure = closure_find(hub, "wave", "W-01.api") or {}
    assert closure.get("state") == "closed", closure


def _stampless(payload):
    """A comparable form: the time stamps evened out."""
    import re

    text = json.dumps(payload, sort_keys=True, indent=1)
    return re.sub(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z?",
                  "<stamp>", text)


def test_single_project_answers_are_the_bases(tmp_path, monkeypatch):
    """ORCH-791 case 7: the same closing play in a plain single project,
    run once on the fixed rule and once on the base's two functions put
    back (their source kept above) — the checkpoint's whole answer and the
    closure record are equal but the stamps."""
    import vsdd.state.surveys.wave as wave_mod
    from tests.unit import story_progress
    from tests.unit import survey_build_project as sbp
    from tests.unit.survey_plan_project import caller_key
    from vsdd.state.cycles import closure_read

    story = story_progress.STORY
    cycle = story_progress.CYCLE

    def play(variant):
        root = sbp.make(tmp_path / variant)
        sbp.plan_waves(root, {"w1": [story]})
        sbp.admit(root, cycle, story)
        head = sbp.head_of(root)
        sbp.integration_tree(root, head)
        rounds = [{"run": "r-1", "round": 1, "sha": head, "passed": True,
                   "findings": [], "needs": {}, "batches": 1, "holdout": {},
                   "proven": []}]
        from vsdd.gates import gate_wave
        monkeypatch.setattr(gate_wave, "review_rounds",
                            lambda project, subject: list(rounds),
                            raising=False)
        _stand_wave_verdict(monkeypatch, "w1", head)
        sbp.deliver(root, cycle, story)
        code, out, err = sbp.vsdd(root, "survey", "wave", "--json",
                                  key=caller_key(root))
        assert code == 0, (out, err)
        answer = json.loads(out)
        code, out, err = sbp.vsdd(root, "checkpoint", "wave", "--run",
                                  answer["run_id"], "--json",
                                  key=caller_key(root))
        assert code == 0, (out, err)
        checked = json.loads(out)
        closure = closure_read(root, cycle, "wave", "w1") or {}
        return checked, closure

    fixed_answer, fixed_closure = play("fixed")

    played: list = []
    space = dict(vars(wave_mod))
    exec(compile(BASE_WAVE_RULES, "<base-wave-rules>", "exec"), space)
    real_close = space["close_rule"]

    def counted(ctx):
        played.append(True)
        return real_close(ctx)

    monkeypatch.setattr(wave_mod, "close_rule", counted)
    base_answer, base_closure = play("base")
    assert played, "the base's close rule was not exercised"

    assert _stampless(fixed_answer) == _stampless(base_answer), (
        fixed_answer, base_answer)
    # the closure records: the verdict's head is each project's own commit
    assert fixed_closure.get("state") == "closed", fixed_closure
    assert base_closure.get("state") == "closed", base_closure
    fixed_verdict, base_verdict = (dict(fixed_closure.get("verdict") or {}),
                                   dict(base_closure.get("verdict") or {}))
    for record in (fixed_verdict, base_verdict):
        record.pop("head", None)
    assert fixed_verdict == base_verdict, (fixed_verdict, base_verdict)


def test_close_rule_names_the_site_where_a_survey_set_one(monkeypatch):
    """ORCH-791 clause 4 (the break 'the site's name no longer preferred'):
    where a survey set the site, the close rule asks the open units with
    the site's name, not the subject's member part."""
    import vsdd.state.surveys as surveys_pkg
    from vsdd.state.surveys import units as units_mod
    from vsdd.state.surveys import wave as wave_mod

    asked: list = []

    def fake_units(root, cycle, workflow, subject, repo=""):
        asked.append(repo)
        return ["S-9.99"]  # one open unit: the close stands down here

    monkeypatch.setattr(surveys_pkg, "held", lambda ctx: False, raising=False)
    monkeypatch.setattr(units_mod, "cycle_units", fake_units)
    ctx = SimpleNamespace(root="/irrelevant", cycle="c-1",
                          subject="W-01.web", hold=[],
                          site=SimpleNamespace(name="api"), measured={},
                          errors=[])
    assert wave_mod.close_rule(ctx) is False
    assert asked == ["api"], asked


# ---------------------------------------------------------------- ORCH-792 ---

def test_mutation_own_tree_belongs_to_the_member(tmp_path, monkeypatch):
    """ORCH-792 (red on the base with ``the job crashed: WorktreeError``):
    a member's wave gate with a due mutation check makes the check's own
    tree under the member, the command runs in a worktree of the member's
    repository, and the tree is gone afterwards."""
    from tests.unit.wave_checks_project import write_modules
    from vsdd.gates import gate_wave

    hub, _stories = _wave_world(tmp_path, members=("api",))
    run = _member_wave_run(hub, tmp_path)
    write_modules(hub, [{"name": "tally", "paths": ["tally/*"],
                         "criticality": "medium"}])
    home = tmp_path / "home"
    _set(hub, home, "commands.mutation",
         "git rev-parse --show-toplevel; cat .git; echo '{}' > {report}")
    _set(hub, home, "commands.bench", "echo '[]' > {report}")
    _deliver(hub, "S-1.01", "api")
    result = gate_wave.measure(hub, "W-01", run, repo="api", wait=180)
    assert result["ok"] is True, result
    text = str(result.get("error"))
    assert "job crashed" not in text, text
    outs = list((hub / ".factory" / "local" / "tmp").glob("*.mutation.out"))
    assert len(outs) == 1, outs
    lines = outs[0].read_text(encoding="utf-8").splitlines()
    assert len(lines) >= 2, lines
    toplevel, gitdir = lines[0], lines[1]
    assert toplevel.startswith(str(hub)), (toplevel, hub)
    assert "repos/api/.git" in gitdir, gitdir
    leftovers = list((hub / ".worktrees").glob("*_tmp-*"))
    assert not leftovers, leftovers


def test_benchmark_reference_at_a_member(tmp_path):
    """ORCH-792's second call, played on the reference the release gate
    primes (gate_release.py:976): ``perf.reference`` with a member's scope
    at a hub measures the base in a tree of the member's repository. Red on
    the base: the helper refused the hub outright."""
    from fractions import Fraction
    from types import SimpleNamespace

    from vsdd.config import load
    from vsdd.gates import treejob
    from vsdd.gates.checks import perf

    hub, _stories = _wave_world(tmp_path, members=("api",))
    _set(hub, tmp_path / "home", "commands.bench",
         "echo '[{\"name\": \"fast\", \"value\": 100.0}]' > {report}")
    member = hub / "repos" / "api"
    base = subprocess.run(["git", "-C", str(member), "rev-parse", "HEAD"],
                          capture_output=True, text=True, check=True)
    seen: list = []

    class Ctx:
        root = hub

        def run(self, command, cwd, output):
            done = subprocess.run(command, shell=True, cwd=str(cwd),
                                  stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL)
            pointer = Path(cwd) / ".git"
            seen.append(pointer.read_text(encoding="utf-8")
                        if pointer.is_file() else "")
            return SimpleNamespace(returncode=done.returncode, seconds=0.0)

    scope = treejob.Scope(root=hub, gate="release", subject="c-1",
                          cycle="c-1", base=base.stdout.strip(),
                          head=base.stdout.strip(), tree=member,
                          config=load(hub / ".factory" / "factory.toml"),
                          stories=[], key="perf0050tests0000", repo="api")
    values = perf.reference(Ctx(), scope)
    assert values == {"fast": Fraction(100, 1)}, values
    assert seen and "repos/api/.git" in seen[0], seen
