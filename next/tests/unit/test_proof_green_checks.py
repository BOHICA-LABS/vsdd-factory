"""The greenfield proof's checks on the stand-in's records (plan 7, ``gt``).

The world is a real project built through the stores, the loader and the
toolchain, plus the driver's files: ``proof.json`` through ``RC.build`` as
the tree at the cut signs it, ``run.json`` and the attempt directories
``PB.collect`` reads, the snapshots of N5's shape, the events of the real
``EventLog``, and the review records copied under ``kept/runs/``. A fault
changes one step. Nothing here starts a session, nothing is tracked, and
every check's test first shows it ok on the clean world.
"""

from __future__ import annotations

import json
import math
import os
import subprocess
from pathlib import Path

import pytest

from tests.e2e import probe as PB
from tests.e2e.proofs import green_checks as GC
from tests.e2e.proofs import record as RC
from tests.unit import story_ready as SR
from tests.unit._repo import run_init, set_keys

COMMIT = "b" * 40
DRIVE = SR.SESSION
FEATURE = "s-feature"
#: The driver's own drive after the feature command's session (ORCH-643): a
#: new session of the phase `feature`, the feature's release typed into it.
FEATURE_DRIVE = "s-feature-drive"
#: The world's toolchain: the architect's approved file, carrying the
#. commands the clean world's `factory.toml` holds by code (finding
#: WR-proof-green-1: `commands.test` and `commands.test_report` arrive with
#: the toolchain, not by hand).
TOOLCHAIN = ('[commands]\nbuild = "make"\ntest = "python -m pytest -q"\n'
             'test_report = "junit:report.xml"\n\n[commands.env]\nBUILD_MODE = "quiet"\n')
#: The toolchain of the `run_command` fault: it also lays a `[commands] run`,
#: so the product has something to start and `not_shown` is empty (ORCH-446).
TOOLCHAIN_RUN = ('[commands]\nbuild = "make"\ntest = "python -m pytest -q"\n'
                 'test_report = "junit:report.xml"\nrun = "make serve"\n\n'
                 '[commands.env]\nBUILD_MODE = "quiet"\n')
#: The toolchain of the `toolchain_extra` fault: it names one key more, so
#: that the approval covers the file the extra key is there from the start,
#: and the world drops the applied line from `factory.toml` -- the
#: application's work that never landed, which the plan still plans.
EXTRA_TOOLCHAIN = ('[commands]\nbuild = "make"\ntest = "python -m pytest -q"\n'
                   'test_report = "junit:report.xml"\nlint = "ruff check ."\n\n'
                   '[commands.env]\nBUILD_MODE = "quiet"\n')
_STORY_LINES = [
    "---",
    "id: S-9.01",
    "title: Scaffold the repository",
    "status: draft",
    "cycle: c-1",
    "kind: chore",
    "impl_method: repo-setup",
    "priority: P1",
    "criticality: medium",
    "contracts: []",
    "demo: false",
    "---",
    "",
    "## Acceptance criteria",
    "",
    "The repository scaffolds itself: the toolchain's build runs clean.",
    "",
]
#: The script's rows as the driver plays them: (row, act, prompt, session[,
#: phase]). The tail is the real shape of the feature phase (ORCH-643),
#: reduced from the first leg that played the whole script (its turns 12, 15
#: and 16, the rescue's two rows left out; the rows, acts, prompts, phases and
#: session ids as kinds, no id of the real leg): the feature command's own
#: session, which ends with its run; the driver's row `drive`, a new session;
#: the feature's release decision, a reply into that session.
ROWS = [
    ("setup", "session", "/vsdd-factory:setup", "s-setup"),
    ("extended", "reply", "extended", "s-setup"),
    ("offers", "reply", "No to each of the four offers.", "s-setup"),
    ("brief", "session", "/vsdd-factory:brief notes/tally.md", "s-brief"),
    ("finish", "reply", "The notes answer every section; finish the brief.", "s-brief"),
    ("drive-open", "session", GC.DRIVE_PROMPT, DRIVE),
    ("decide", "reply", "/vsdd-factory:decide brief approve", DRIVE),
    ("decide", "reply", "/vsdd-factory:decide spec approve", DRIVE),
    ("decide", "reply", "/vsdd-factory:decide release approve", DRIVE),
    ("feature", "session", "/vsdd-factory:feature Offer the readme intent=enhancement",
     FEATURE),
    ("drive", "session", GC.DRIVE_PROMPT, FEATURE_DRIVE, "feature"),
    ("decide", "reply", "/vsdd-factory:decide release approve", FEATURE_DRIVE, "feature"),
]
#: The wait lines the product writes into a merge decision's packet
#: (`governed.py::measure`'s detail), word for word as `gt::merge_forms_tie`
#: measures them on a real dependency change -- the leg's two: the scaffold
#: story's build backend, and a manifest's rest -- and two of a person's stops.
WAIT_DEPENDENCY = "waits for a person's merge decision: dependency pypi:setuptools >=61"
WAIT_MANIFEST = ("waits for a person's merge decision: pyproject.toml is not read as a "
                 "manifest (the rest of the manifest changed)")
WAIT_HUMAN = ("waits for a person's merge decision: delivery.merge = \"human\"; "
              "dependency pypi:setuptools >=61")
WAIT_PROTECTED = ("waits for a person's merge decision: protected path "
                  ".github/workflows/ci.yml; dependency pypi:setuptools >=61")
#: The cut line of the probe's d7 world (ORCH-707): the packet's summary cap
#: cut a head line of its own beside the whole review line, and the cut line
#: shows a protected path no whole line of the packet begins with.
MERGE_CUT_LINE = ("waits for a person's merge decision: protected path "
                  ".github/workflows/ci.yml; dependency pypi:setuptools >=6…")
#: The two merge decisions of the leg's shape (ORCH-653): each opened by the
#: product's dependency rule, typed by the driver's row `decide` between spec
#: and release, the wave launched again after each.
TWO_MERGES = [{"story": "S-9.01", "wait": WAIT_DEPENDENCY},
              {"story": "S-9.03", "wait": WAIT_MANIFEST}]
#: The keys of the judge's own reading of run.json (r9, ORCH-768): the place
#: each stands in -- the run record's own, then an attempt's -- with the keys
#: that stand there, every one of which the JSON null refuses but for
#: `exit_code` (the killed attempt's, the one null the driver may lay). A key
#: the judge's own reading gains is added here, or a key that reads the null
#: as an absence through a line of its own slips past the tie.
JUDGE_NULL_KEYS = (
    (lambda record: record, ("agent_budget", "attempts")),
    (lambda record: record["attempts"][0],
     ("n", "exit_code", "seconds", "cost_usd")),
)


def _finding(key: str, scope: str) -> dict:
    """One whole finding, as finding.schema.json requires it (ORCH-487): the
    store refuses a review result whose findings fail the schema. The keys
    the checks read -- key, scope, severity -- keep their values."""
    return {"key": key, "scope": scope, "severity": "high", "title": key,
            "category": "code", "owner": "implementer",
            "location": {"path": "src/a.py"},
            "spec_ref": "", "repro": "", "observed": "", "expected": ""}


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True)


# --------------------------------------------------------------------------
# The world.


def world(tmp_path, **faults) -> Path:
    """The run directory of a greenfield run the stand-in left behind: the
    project inside it, beside ``run.json`` and the attempts (N1)."""
    tmp = Path(tmp_path)
    run = tmp / "run"
    root = _project(run, faults)
    _waves(root, faults)
    _release(root, faults)
    _reviews(root, faults)
    _feature(root, faults)
    if faults.get("no_product"):
        # no cycle of kind product any more (5.1): the record walks out
        import shutil as _shutil

        _shutil.move(root / ".factory" / "cycles" / "c-1",
                     root / ".factory" / "c-1-held")
    _kept(root, run, faults)
    _events(root, run, faults)
    _driver_files(root, run, faults)
    if faults.get("no_state_branch"):
        (root / ".factory" / ".git").rename(root / ".factory" / ".git-hidden")
    if faults.get("root_no_factory"):
        _replace_root(root, None)
    if faults.get("root_bad_toml"):
        _replace_root(root, "{ not toml")
    if faults.get("root_factory_not_utf8"):
        # fix-green-judge-request-effect-r2-C1-3: the first commit's
        # factory.toml begins with one byte that is no UTF-8, in a comment,
        # and is otherwise the working file's text
        body = (root / ".factory" / "factory.toml").read_bytes()
        _replace_root(root, b"# \xff\n" + body)
    if faults.get("event_list"):
        victim = sorted((root / ".factory" / "local" / "events").glob("*.jsonl"))[-1]
        with open(victim, "a", encoding="utf-8") as handle:
            handle.write(json.dumps([1, 2]) + "\n")
    if faults.get("bad_factory"):
        # a factory.toml the product's loader refuses (5.1 via C1-2): the
        # checks that read the configuration answer not measurable
        path = root / ".factory" / "factory.toml"
        path.write_text(path.read_text(encoding="utf-8") + "\n[bogus]\nx = 1\n",
                        encoding="utf-8")
    return run


def _replace_root(root: Path, factory_text: str | bytes | None) -> None:
    """Make the state branch's root commit a replacement whose tree holds
    `factory_text` (or no factory.toml at all; bytes for a file no UTF-8
    reads): the 5.1 rows `git failing`
    and `a root commit with no factory.toml or no TOML`."""
    state = root / ".factory"

    def git(*args, **kw):
        return subprocess.run(["git", "-C", str(state), *args], check=True,
                              capture_output=True, text=True, **kw)

    git("config", "user.name", "gt")
    git("config", "user.email", "gt@example.invalid")
    if factory_text is None:
        tree = git("mktree", input="").stdout.strip()
    else:
        payload = factory_text if isinstance(factory_text, bytes) \
            else factory_text.encode("utf-8")
        made = subprocess.run(["git", "-C", str(state), "hash-object", "-w",
                               "--stdin"], check=True, capture_output=True,
                              input=payload)
        blob = made.stdout.decode("ascii").strip()
        tree = git("mktree", input=f"100644 blob {blob}\tfactory.toml\n").stdout.strip()
    new = git("commit-tree", tree, "-m", "root").stdout.strip()
    old = git("rev-list", "--max-parents=0", "HEAD").stdout.strip().splitlines()[0]
    git("replace", old, new)


def _project(run: Path, faults) -> Path:
    """Steps 1 and 2 of the world: the project at the scope `extended`, the
    story's frontmatter, the toolchain file, the apply, the flush. The state
    branch's first commit is the real init's template: `[paths]` with
    `docs` detected and `source` the catch-all `["**"]` (the shape of the
    kept legs' first commits, ORCH-555), but for the `detected_source` fault
    a project whose source folder existed when init ran."""
    root = run / "project"
    root.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)],
                   check=True, capture_output=True, text=True)
    _git(root, "config", "user.name", "gt")
    _git(root, "config", "user.email", "gt@example.invalid")
    (root / "README.md").write_text("# scratch\n")
    (root / "tests").mkdir()
    (root / "tests" / "test_module.py").write_text("def test_one():\n    assert True\n")
    if faults.get("detected_source"):
        (root / "src").mkdir()
        (root / "src" / "module.py").write_text("value = 1\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "sample product")
    if faults.get("scope_off"):
        run_init(root, "init")
    else:
        run_init(root, "init", "--auto-allow", "extended")
    if not faults.get("detected_source"):
        # after init, so detection finds no source folder and the first
        # commit carries the catch-all the real init writes
        (root / "src").mkdir()
        (root / "src" / "module.py").write_text("value = 1\n")
        _git(root, "add", "-A")
        _git(root, "commit", "-qm", "the source folder")
    set_keys(root, "delivery", mode="local")
    if faults.get("version_files_a"):
        # (co-final-product-396-C1-2, the ruled condition's other side): the
        # state branch's first commit already holds the person's key. The
        # run later replaces it with the detection's answer, which the
        # judge's first-commit guard refuses.
        set_keys(root, "release",
                 version_files=[{"path": "VERSION", "key": ""}])
        _git(root / ".factory", "add", "-A")
        _git(root / ".factory", "commit", "--amend", "-qm",
             "the first commit, a person's key set")
    state = root / ".factory" / "specs" / "architecture"
    if not faults.get("no_toolchain"):
        state.mkdir(parents=True, exist_ok=True)
        if faults.get("toolchain_source"):
            # ORCH-555: a toolchain that names [paths] source. The first
            # commit holds the catch-all init writes and the application
            # replaces it by code (the product's own rule), so the check
            # must read the key as a coded change holding this value.
            (state / "toolchain.toml").write_text(
                TOOLCHAIN + '[paths]\nsource = ["tally/**"]\n')
        elif faults.get("toolchain_source_catchall"):
            # the toolchain's own [paths] source is the catch-all: it
            # replaces nothing, the value equal (r4-C1-2)
            (state / "toolchain.toml").write_text(
                TOOLCHAIN + '[paths]\nsource = ["**"]\n')
        else:
            base = (EXTRA_TOOLCHAIN if faults.get("toolchain_extra")
                    else TOOLCHAIN_RUN if faults.get("run_command")
                    else TOOLCHAIN)
            if faults.get("flags_filled"):
                # widen-proof-green-r5-C1-1: the toolchain proposes a
                # [flags] table (F-CHOICE's subject); the survey's fill
                # mirrors it into factory.toml (F-FILL).
                base = base + '[flags]\ndetected = false\n'
                if faults.get("flags_declined"):
                    # part (a): the proposal carries enabled = true (with
                    # its decision and source, as the proposal's own row
                    # reads), the decision declines it, and the mirror
                    # holds false (F-FILL's answer, fill._decide_enabled,
                    # D11).
                    base = base + ('enabled = true\ndecision = "ADR-001"\n'
                                   'source = "existing"\n')
            (state / "toolchain.toml").write_text(base)
        if faults.get("manifests_named") and not faults.get("toolchain_source") \
                and not faults.get("toolchain_source_catchall"):
            # (T3, co-final-product-396-C1-2), world J1's toolchain: the
            # manifests the by-code detection reads are named before the
            # approval covers the file.
            (state / "toolchain.toml").write_text(
                (state / "toolchain.toml").read_text(encoding="utf-8")
                + '[paths]\nmanifests = ["pyproject.toml"]\n')
    from tests.e2e.fixtures.load import make_ready

    waves = {"w1": ["S-9.01", "S-9.02"]} if faults.get("two_stories") else {"w1": ["S-9.01"]}
    if faults.get("odd_story"):
        waves = {"w1": ["S-9-é1"]}
    make_ready(root, cycle="c-1", title="Sample cycle", waves=waves,
               session=SR.SESSION, flush=False)
    story_id = "S-9-é1" if faults.get("odd_story") else "S-9.01"
    story = root / ".factory" / "stories" / "E-9" / f"{story_id}.md"
    story.parent.mkdir(parents=True, exist_ok=True)
    method = "ci" if faults.get("feature_story") else "repo-setup"
    story.write_text("\n".join(_STORY_LINES)
                     .replace("id: S-9.01", f"id: {story_id}")
                     .replace("impl_method: repo-setup", f"impl_method: {method}"),
                     encoding="utf-8")
    if faults.get("no_story_file"):
        story.unlink()
    applied_ok = (not faults.get("no_toolchain")
                  and not faults.get("no_apply"))
    if applied_ok:
        from vsdd.state import toolchain as TC

        if faults.get("manifests_named"):
            # (T3, co-final-product-396-C1-2), the world J1: a manifest the
            # toolchain names standing before the application, so the key
            # is placed as the release's start would place it after a first
            # release (the application itself waits, (T4)'s wait -- no
            # released cycle stands here); the judge takes that key the
            # product set.
            (root / "pyproject.toml").write_text(
                '[project]\nname = "t"\nversion = "0.1.0"\n',
                encoding="utf-8")
            _git(root, "add", "-A")
            _git(root, "commit", "-qm", "the manifest")
        applied = TC.toolchain_apply(root)
        assert applied["state"] == "applied", applied
        if faults.get("manifests_named"):
            # (T3, co-final-product-396-C1-2): the key the product set by
            # code stands in the world the run left behind -- the
            # detection's own answer, as the run's release writes it. With
            # `version_files_a` this is the run's change against a first
            # commit that already held the person's key.
            set_keys(root, "release", version_files=[
                {"path": "pyproject.toml", "key": "project.version"}])
        if faults.get("plan_refused"):
            # A [bogus] table after the apply: toolchain_plan refuses.
            (state / "toolchain.toml").write_text(TOOLCHAIN + "[bogus]\nx = 1\n")
        if faults.get("toolchain_extra"):
            # The key the extra toolchain names, emptied in factory.toml
            # after the apply: unchanged since the first commit, which held
            # it blank too, and still planned (3.3, `the application`).
            set_keys(root, "commands", lint="")
        if faults.get("unnamed_key"):
            # A key of the four code tables the toolchain does not name, set
            # after the first commit: an agent's by-hand command (3.3, A2b).
            set_keys(root, "commands", lint="ruff check .")
        if faults.get("drop_test"):
            path = root / ".factory" / "factory.toml"
            path.write_text("\n".join(
                line for line in path.read_text(encoding="utf-8").splitlines()
                if not line.startswith("test =")), encoding="utf-8")
        if faults.get("version_files_other"):
            # (T3, co-final-product-396-C1-2): a value of the key the
            # detection does not answer -- the judge's own text, not the
            # four tables' sentence.
            set_keys(root, "release",
                     version_files=[{"path": "VERSION", "key": ""}])
        if faults.get("nothing_changed"):
            # the first commit's id in a name of its own: a call inside an
            # f-string's formatted value does not parse under Python 3.11,
            # the hosted legs' floor (widen-proof-green-r4-py311)
            first = subprocess.run(
                ["git", "-C", str(root / ".factory"), "rev-list",
                 "--max-parents=0", "HEAD"],
                capture_output=True, text=True, check=True).stdout.strip()
            shown = subprocess.run(
                ["git", "-C", str(root / ".factory"), "show", f"{first}:factory.toml"],
                capture_output=True, text=True, check=True).stdout
            (root / ".factory" / "factory.toml").write_text(shown, encoding="utf-8")
            _git(root / ".factory", "add", "-A")
            _git(root / ".factory", "commit", "-qm", "factory: restored")
    from vsdd.state.commits import flush

    result = flush(root, "story ready")
    if result["state"] == "partial":
        _git(root / ".factory", "add", "-A")
        _git(root / ".factory", "commit", "-qm", "factory: the rest")
    assert result["state"] in ("committed", "clean", "partial"), result
    if faults.get("foreign_key"):
        # A key the loader knows, outside the four code tables, blank in the
        # first commit: the person's key the check exists to catch.
        set_keys(root, "notify", command="toast")
    if faults.get("blank_test"):
        # The template's own commands.test, emptied: the toolchain plans it
        # again, and the check refuses a project with no test command.
        set_keys(root, "commands", test="")
    if faults.get("key_in_a"):
        # A key of the four tables whose value the first commit already
        # carries set: changing it is a person's edit, not the code's.
        set_keys(root, "paths", tests=["other/**"])
    if faults.get("toolchain_value"):
        set_keys(root, "commands", build="cmake")
    if faults.get("catchall_swapped"):
        # ORCH-555: the catch-all `["**"]` of the first commit replaced by
        # a value no toolchain names: by code the toolchain names it, by
        # hand nobody approved it.
        set_keys(root, "paths", source=["tally/**"])
    if faults.get("source_retitled"):
        # ORCH-555: [paths] source changed again by hand: over the
        # catch-all the toolchain's own value must hold; over a first
        # commit that carried `src/**` detected, it is a person's edit.
        set_keys(root, "paths", source=["other/**"])
    if faults.get("docs_edited"):
        # ORCH-555: a detected value of the first commit, changed by hand:
        # the catch-all exception is the class `source` alone.
        set_keys(root, "paths", docs=["CHANGELOG.md"])
    if faults.get("flags_filled"):
        # widen-proof-green-r5-C1-1: [flags.approved], the table F-FILL
        # alone writes (config/flags.md `Who writes it`,
        # tables/flag-checks.toml F-FILL), in the shape the product's
        # survey writes it (vsdd/flags/fill.py, `_block`, on the trees
        # that have it): the mirror of the approved toolchain's [flags],
        # kept equal to it, `enabled` excepted.
        approved_new = {"detected": bool(faults.get("flags_diverged"))}
        if faults.get("flags_declined"):
            # part (a): the decision declined -- `enabled` falls to false
            # against the proposal's true (fill._decide_enabled, D11).
            approved_new["enabled"] = False
        try:
            from vsdd.flags.fill import _block as _flags_block

            block = _flags_block(approved_new, "vsdd survey")
        except ImportError:  # trees without the product's fill: the hand shape
            block = ("[flags.approved]"
                     "\n# kept equal to the approved proposal by vsdd survey"
                     "\ndetected = "
                     + ("true" if approved_new["detected"] else "false")
                     + "\n")
        path = root / ".factory" / "factory.toml"
        with open(path, "a", encoding="utf-8") as handle:
            handle.write("\n" + block)
    if faults.get("flags_hand"):
        # widen-proof-green-r5-C1-1, part (2): a key of [flags] itself,
        # which factory.toml gains in the working tree. `require` is one of
        # the keys a person may write there (config/flags.md, `Who writes
        # it`); the survey's own keys the loader refuses in [flags].
        path = root / ".factory" / "factory.toml"
        with open(path, "a", encoding="utf-8") as handle:
            handle.write('\n[flags]\nrequire = "high-risk"\n')
    if faults.get("flags_person_enabled"):
        # widen-proof-green-r5-C1-1 (1): a person's key of [flags] itself,
        # factory.toml gains it in the working tree, and it holds the
        # toolchain's value -- the one world where the ruling's judge and
        # the sealed judge disagree (the ruling (V3): [flags] is a
        # person's table and no code table, so the person's edit fails
        # where the sealed judge passed it).
        path = root / ".factory" / "factory.toml"
        with open(path, "a", encoding="utf-8") as handle:
            handle.write("\n[flags]\nenabled = true\n")
    if faults.get("second_product"):
        from vsdd.state import cycles as CY

        record = dict(CY.cycle_read(root, "c-1"))
        record["id"] = "c-2"
        record["title"] = "Second product"
        record["opened"] = "2026-12-04T01:00:00+00:00"
        record["closed"] = "2026-12-04T01:30:00+00:00"
        record["version"] = "0.0.9"
        CY.cycle_write(root, record)
    return root


def _waves(root, faults) -> None:
    from vsdd.state.cycles import closure_update

    def second(record: dict) -> None:
        record["waves"]["w2"] = []

    def no_wave(record: dict) -> None:
        record["waves"] = {}

    word = no_wave if faults.get("no_wave") else second
    closure_update(root, "c-1", "plan", "", word)
    if faults.get("no_closure"):
        # 5.1 (WR-proof-green-4): no plan closure at all
        (root / ".factory" / "cycles" / "c-1" / "units" / "plan.json").unlink()


def _release(root, faults) -> None:
    from vsdd.state import digests as DG
    from vsdd.state.decisions import decision_open, settle_decision

    digest = DG.release_digest(root, "refs/heads/main")
    decision_open(root, cycle="c-1", kind="release", packet="# the release",
                  digest=digest, ref="refs/heads/main")
    if faults.get("release_open"):
        return
    settler = "s-clerk" if faults.get("other_settler") else SR.SESSION
    settle_decision(root, "release", "approve", [], "", settler)
    if faults.get("merge"):
        decision_open(root, cycle="c-1", kind="merge", packet="# the merge")
        settle_decision(root, "merge", "approve", [], "", SR.SESSION)
    for merge in faults.get("merges") or []:
        _open_merge(root, merge)
    if faults.get("plan_decision"):
        # a fourth stop of another kind beside the taken merges (ORCH-653)
        decision_open(root, cycle="c-1", kind="plan", packet="# the plan")
        settle_decision(root, "plan", "approve", [], "", SR.SESSION)
    if faults.get("bad_decision"):
        victims = sorted((root / ".factory" / "cycles" / "c-1" / "decisions")
                         .glob("*.json"))
        victims[0].write_text("{ not json", encoding="utf-8")
        _git(root / ".factory", "add", "-A")
        _git(root / ".factory", "commit", "-qm", "factory: the corrupt decision")


def _open_merge(root, merge: dict) -> None:
    """One `merge.<story>` decision opened AS THE PRODUCT OPENS IT (ORCH-653):
    through the product's own packet writer, with the detail the survey's
    checkpoint hands it (`row_units.child_stories`: the delivery's detail as
    the summary and the review), the detail one of the wait lines the
    product's measure writes (`gt::merge_forms_tie`). Settled `approve` by
    the drive session, or by `settler` (`""`: at a terminal). `bare` opens it
    through the store alone with a packet that holds no wait line (the
    standing case `merge=True`'s packet, under the story's id); `packet_gone`
    removes its packet once it is settled (r6-2, the guards of
    `_merge_reasons`)."""
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.surveys.packet import open_unit_decision

    wait = merge.get("wait", WAIT_DEPENDENCY)
    if merge.get("bare"):
        decision_open(root, cycle="c-1", kind="merge", packet="# the merge",
                      subject=merge["story"])
    else:
        open_unit_decision(root, cycle="c-1", kind="merge", unit=merge["story"],
                           detail={"summary": wait, "review": [wait]})
    settle_decision(root, f"merge.{merge['story']}", "approve", [], "",
                    merge.get("settler", SR.SESSION))
    if merge.get("packet_gone"):
        (root / ".factory" / "cycles" / "c-1" / "decisions"
         / f"merge.{merge['story']}.md").unlink()


def _merge_rows(rows: list, merges: list) -> None:
    """The driver's rows that type the merge decisions (ORCH-653), each laid
    where its `where` says -- `between` spec and release (the leg's shape),
    `before_spec` or `after_release` -- by its `row` (`decide`, the driver's
    own) and `act`, into its `into`, `typed` times; the choice typed is its
    `decision`'s `choice` (`approve` when it names none)."""
    for merge in merges:
        choice = (merge.get("decision") or {}).get("choice", "approve")
        prompt = f"/vsdd-factory:decide merge.{merge['story']} {choice}"
        spec = (merge.get("row", "decide"), merge.get("act", "reply"), prompt,
                merge.get("into", DRIVE))
        where = merge.get("where", "between")
        anchor = "spec" if where == "before_spec" else "release"
        place = next(i for i, one in enumerate(rows)
                     if one[0] == "decide" and f"decide {anchor} " in one[2]
                     and (len(one) < 5 or one[4] == "build"))
        if where == "after_release":
            place += 1
        for _time in range(merge.get("typed", 1)):
            rows.insert(place, spec)


def _reviews(root, faults) -> None:
    from vsdd.state import runs as RUNS
    from vsdd.state import steps as STEPS

    if faults.get("no_reviews"):
        return
    run = RUNS.run_open(root, workflow="wave", cycle="c-1", session=SR.SESSION)
    run_id = run["id"]

    def store(workflow: str, subject: str, name: str, method: str, findings) -> None:
        result = {
            "step": {"run": run_id, "workflow": workflow, "subject": subject,
                     "name": name, "attempt": 1, "method": method, "pass": 1},
            "status": "done", "head": "head0001",
            # review-data whole (ORCH-487): since fix-review-data the store
            # refuses a review method's `done` result whose data fails
            # schemas/review-data.schema.json.
            "data": {"reviewed_sha": "head0001", "findings": findings,
                     "claim_checks": [], "coverage": []},
            "summary": "ok",
        }
        STEPS.store_step(root, result, "reviewer", "head0001",
                         agent_id=f"a-{workflow}", origin={"state": "shipped"})

    given = faults.get("findings")
    if given is not None:
        story, wave, verify = given
    else:
        story = [_finding("code:a:b", "unit"), _finding("code:c:d", "unit")]
        wave = [_finding("code:a:b", "integration")]
        verify = [_finding("code:a:b", "system")]
    store("story", "S-9.01", "review-story-diff-l1-p1", "review-story-diff", story)
    store("wave", "w1", "review-wave-l1-p1", "review-wave", wave)
    if not faults.get("no_verify_record"):
        store("verify", "c-1", "review-system-l1-p1", "review-system", verify)


def _feature(root, faults) -> None:
    from vsdd.state import cycles as CY
    from vsdd.state import requests as REQUESTS
    from vsdd.state.surveys import feature as SF

    CY.cycle_close(root, "c-1", version="0.1.0")
    if faults.get("no_version"):
        record = dict(CY.cycle_read(root, "c-1"))
        record["version"] = ""
        CY.cycle_write(root, record)
    if not faults.get("no_tag"):
        _git(root, "tag", "v0.1.0")
    if faults.get("no_feature"):
        return
    request = REQUESTS.request_new(root, title="Offer the readme",
                                   body="Say which functions the package offers.")
    feature = CY.cycle_open(root, kind="feature", title="Offer the readme",
                            request=request["id"],
                            baseline="" if faults.get("no_baseline")
                            else SF.baseline_of(root))
    record = dict(feature)
    record["route"] = "standard" if faults.get("route_standard") else "trivial"
    if faults.get("baseline") is not None:
        record["baseline"] = faults["baseline"]
    if faults.get("early_feature"):
        record["opened"] = "2000-01-01T00:00:00+00:00"
    CY.cycle_write(root, record)
    if faults.get("tag_format"):
        set_keys(root, "release", tag_format="rel-{version}")
        _git(root, "tag", "rel-0.1.0")
    if faults.get("odd_tag"):
        set_keys(root, "release", tag_format="vé-{version}")
        _git(root, "tag", "vé-0.1.0")
    if not faults.get("no_feature_release"):
        _release_feature(root, faults, feature["id"])
    if faults.get("two_features"):
        # a second, unreleased feature cycle (ORCH-798 r2): the count of
        # the feature cycles is not one
        other = REQUESTS.request_new(root, title="A second offer",
                                     body="A second feature cycle.")
        CY.cycle_open(root, kind="feature", title="A second offer",
                      request=other["id"], baseline=SF.baseline_of(root))


#: The feature cycle's released version (ORCH-798's world): the version the
#: cycle closes with, the tag its tree holds the request's effect at.
FEATURE_VERSION = "0.1.1"
#: The address the proof's request names: the effect's value.
EFFECT_URL = "https://example.org/tally"


#: A pyproject.toml with no urls table: the released tree of the shape
#: rehearse-z-green-2's held (ORCH-798), and the tagged or the head tree of
#: the round r2's tag/head faults.
NO_URLS_PROJECT = '[project]\nname = "scratch"\nversion = "0.1.1"\n'


def _release_feature(root, faults, cycle: str) -> None:
    """The feature cycle's release (ORCH-798): the request's effect written
    into the project's pyproject.toml and committed, the cycle closed with
    the version, the tag the project's tag format makes of it -- the
    released tree feature_effect reads. Red shapes by fault, green without.
    Round r2's faults part the tag from the head: `effect_tag_without`
    brings the address to the tree only after the tag (the tagged tree
    holds no pyproject.toml, the head's tree does), `effect_head_without`
    commits the address's removal after the tag (the tag holds it, the
    head's tree does not); `effect_folder` and `effect_submodule` make the
    tagged path an object of another kind; `effect_symlink` and
    `effect_symlink_toml` make the tagged path a symbolic link
    (fix-green-judge-request-effect-C2-1); `effect_ref_shadow`,
    `effect_gitdir_file`, `effect_replace_ref`, `effect_replace_tag_object`,
    `effect_replace_tag_object_base`, `effect_replace_commit` and
    `effect_replace_tree` stand the address in a name beside the tag's own
    tree or behind a replacement (ORCH-1006,
    fix-green-judge-request-effect-r2-C1-1); `effect_conf_folder` releases
    the address as conf/x.toml under a folder, no pyproject.toml beside."""
    if faults.get("effect_tag_without"):
        pass  # the tagged tree holds no pyproject.toml at all; the head's
        # tree is given one in a commit after the tag
    elif not faults.get("effect_no_file"):
        raw = _effect_body(faults).encode("utf-8")
        if faults.get("effect_not_utf8"):
            raw = b"\xff\xfe" + raw  # a lone 0xFF byte is no UTF-8
        (root / "pyproject.toml").write_bytes(raw)
        _git(root, "add", "-A")
        _git(root, "commit", "-qm", "feature: the homepage in pyproject.toml")
    if faults.get("effect_folder"):
        (root / "pyproject.toml").unlink()
        (root / "pyproject.toml").mkdir()
        (root / "pyproject.toml" / "kept").write_text("", encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-qm", "feature: pyproject.toml is a folder")
    if faults.get("effect_submodule"):
        (root / "pyproject.toml").unlink()
        # a gitlink whose target object the repo holds -- the repo's own
        # HEAD commit -- so `git cat-file -t` answers "commit" for it
        head = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
        _git(root, "update-index", "--add", "--cacheinfo",
             f"160000,{head},pyproject.toml")
        _git(root, "commit", "-qm", "feature: pyproject.toml is a gitlink")
    if faults.get("effect_symlink"):
        # fix-green-judge-request-effect-C2-1 part (2): the released path is
        # a symbolic link to a file beside it that holds the address
        (root / "good.toml").write_text(_effect_body(faults), encoding="utf-8")
        (root / "pyproject.toml").unlink()
        (root / "pyproject.toml").symlink_to("good.toml")
        _git(root, "add", "-A")
        _git(root, "commit", "-qm", "feature: pyproject.toml is a link to good.toml")
    if faults.get("effect_symlink_toml"):
        # fix-green-judge-request-effect-C2-1 part (1): a symbolic link whose
        # target text is TOML that holds the address -- the released tree
        # holds no such file
        (root / "pyproject.toml").unlink()
        (root / "pyproject.toml").symlink_to(f'project.urls.x="{EFFECT_URL}"')
        _git(root, "add", "-A")
        _git(root, "commit", "-qm",
             "feature: pyproject.toml is a link whose target text is TOML")
    if faults.get("effect_conf_folder"):
        # fix-green-judge-request-effect-r2-C1-2: the released tree holds a
        # folder conf whose single file holds the address, and no
        # pyproject.toml -- an effect spelled `conf/` asks for the folder,
        # and a listing of the folder's contents must not be read as the
        # file
        (root / "conf").mkdir()
        (root / "conf" / "x.toml").write_text(_effect_body(faults),
                                              encoding="utf-8")
        (root / "pyproject.toml").unlink()
        _git(root, "add", "-A")
        _git(root, "commit", "-qm", "feature: the address in conf/x.toml")
    if faults.get("effect_ref_shadow") or faults.get("effect_gitdir_file") \
            or faults.get("effect_replace_ref") \
            or faults.get("effect_replace_tag_object") \
            or faults.get("effect_replace_tag_object_base") \
            or faults.get("effect_replace_commit") \
            or faults.get("effect_replace_tree"):
        # ORCH-1006's play: the tag's own tree holds no urls table, and the
        # address stands in the commit before it, whose name the shadowing
        # ref, git-directory file or replace ref carries -- the check must
        # read the tag's own tree and nothing else
        good = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
        (root / "pyproject.toml").write_text(NO_URLS_PROJECT, encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-qm", "feature: the released tree holds no urls table")
    from vsdd.state import cycles as CY

    version = "9.9.9" if faults.get("effect_wrong_version") else FEATURE_VERSION
    CY.cycle_close(root, cycle, version=version)
    if not faults.get("no_tag"):
        # the tag the honest tree holds, FEATURE_VERSION's: under the fault
        # `effect_wrong_version` the cycle closed with another version, whose
        # tag the tree holds nowhere, and feature_effect fails on it
        format_word = ("vé-{version}" if faults.get("odd_tag")
                       else "rel-{version}" if faults.get("tag_format")
                       else "v{version}")
        _git(root, "tag", format_word.replace("{version}", FEATURE_VERSION))
    if faults.get("effect_tag_without"):
        # the address reaches the head's tree alone, a commit after the tag
        (root / "pyproject.toml").write_text(_effect_body(faults), encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-qm", "feature: the homepage after the tag")
    elif faults.get("effect_head_without"):
        # a commit after the tag takes the address out of the head's tree
        (root / "pyproject.toml").write_text(NO_URLS_PROJECT, encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-qm", "feature: the head drops the homepage")
    if faults.get("effect_ref_shadow"):
        # a ref named as the tag, outside refs/tags, that names the commit
        # holding the address (ORCH-1006, the report's s13)
        _git(root, "update-ref", "refs/v0.1.1", good)
    if faults.get("effect_gitdir_file"):
        # a file named as the tag in the project's git directory, holding
        # the id of the commit that holds the address (ORCH-1006, s13b)
        gitdir = Path(subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--absolute-git-dir"],
            capture_output=True, text=True, check=True).stdout.strip())
        (gitdir / "v0.1.1").write_text(good + "\n", encoding="utf-8")
    if faults.get("effect_replace_ref"):
        # a replace ref that puts the blob holding the address in place of
        # the tagged blob (ORCH-1006 way (a), the report's s16)
        bad_blob = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "v0.1.1:pyproject.toml"],
            capture_output=True, text=True, check=True).stdout.strip()
        good_blob = subprocess.run(
            ["git", "-C", str(root), "rev-parse", f"{good}:pyproject.toml"],
            capture_output=True, text=True, check=True).stdout.strip()
        _git(root, "replace", bad_blob, good_blob)
    if faults.get("effect_replace_tag_object") \
            or faults.get("effect_replace_tag_object_base"):
        # fix-green-judge-request-effect-r2-C1-1, parts (1) and (2): the
        # tag remade annotated, and its tag object replaced by a second tag
        # object naming the commit that holds the address -- a rev-parse
        # that honours replace refs peels the replacement, not the tag's
        # own commit; under the base fault the replacement stands in the
        # home GIT_REPLACE_REF_BASE names
        _git(root, "tag", "-d", "v0.1.1")
        _git(root, "tag", "-a", "v0.1.1", "-m", "the release", "HEAD")
        own = subprocess.run(["git", "-C", str(root), "rev-parse", "v0.1.1"],
                             capture_output=True, text=True, check=True).stdout.strip()
        _git(root, "tag", "-a", "address-holder", "-m", "the address", good)
        twin = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "address-holder"],
            capture_output=True, text=True, check=True).stdout.strip()
        _git(root, "tag", "-d", "address-holder")  # the object stays; the ref goes
        if faults.get("effect_replace_tag_object_base"):
            _git(root, "update-ref", f"refs/other-replace/{own}", twin)
        else:
            _git(root, "replace", own, twin)
    if faults.get("effect_replace_commit"):
        # fix-green-judge-request-effect-r2-C1-1, part (3): a replace ref
        # putting the commit that holds the address in place of the tagged
        # commit -- the ls-tree's --no-replace-objects reads the tree the
        # tag's own commit recorded
        bad = subprocess.run(["git", "-C", str(root), "rev-parse", "v0.1.1"],
                             capture_output=True, text=True, check=True).stdout.strip()
        _git(root, "replace", bad, good)
    if faults.get("effect_replace_tree"):
        # fix-green-judge-request-effect-r2-C1-1, part (3): a replace ref
        # putting the tree that holds the address in place of the tagged
        # commit's tree
        bad_tree = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "v0.1.1^{tree}"],
            capture_output=True, text=True, check=True).stdout.strip()
        good_tree = subprocess.run(
            ["git", "-C", str(root), "rev-parse", f"{good}^{{tree}}"],
            capture_output=True, text=True, check=True).stdout.strip()
        _git(root, "replace", bad_tree, good_tree)


def _effect_body(faults) -> str:
    """The pyproject.toml the released tree holds: the effect's value under
    project.urls, another key's name (green too), or one red shape of the
    faults -- no urls table, the address under another table, another
    address, text that parses not as TOML, a urls key that holds a string
    and no table, a tool table whose value is of another kind (r2, C1-2)."""
    if faults.get("effect_no_urls_table"):
        return NO_URLS_PROJECT
    if faults.get("effect_other_table"):
        return f'[project]\nname = "scratch"\nhomepage = "{EFFECT_URL}"\n'
    if faults.get("effect_other_address"):
        return ('[project]\nname = "scratch"\n\n[project.urls]\n'
                'Homepage = "https://example.org/elsewhere"\n')
    if faults.get("effect_bad_toml"):
        return "{ not toml\n"
    if faults.get("effect_urls_string"):
        return f'[project]\nname = "scratch"\nurls = "{EFFECT_URL}"\n'
    if faults.get("effect_kind_int"):
        return '[tool.tally]\nn = 1\n'
    if faults.get("effect_kind_float"):
        return '[tool.tally]\nn = 1.0\n'
    key = faults.get("effect_key", "Homepage")
    return ('[project]\nname = "scratch"\nversion = "0.1.1"\n\n'
            f'[project.urls]\n{key} = "{EFFECT_URL}"\n')


def _kept(root: Path, run: Path, faults) -> None:
    """The watch's copy of 3.2 (N8): every local run record under ``kept/``."""
    local = root / ".factory" / "local"
    for source in sorted(local.glob("runs/**/*.json")):
        target = run / "kept" / source.relative_to(local)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())
    if faults.get("bad_step_file"):
        victim = run / "kept" / "runs" / "r-x" / "steps" / "story" / "S-9.01" / "a.1.json"
        victim.parent.mkdir(parents=True, exist_ok=True)
        victim.write_text("{ not json", encoding="utf-8")


def _events(root: Path, run: Path, faults) -> None:
    """The event lines: the three decisions, the launches, the steps."""
    if faults.get("no_events"):
        return
    from vsdd.events import EventLog

    log = EventLog(root / ".factory" / "local" / "events", DRIVE)

    def launch(workflow: str, session: str = DRIVE, resume: bool = False) -> None:
        word = faults.get("wrong_workflow", workflow)
        if word is None:
            return
        where = faults.get("launch_session", session)
        log.log("workflow.launched", workflow=word, resume=resume, run="r-1", keys={},
                agent_id="a-main", session_id=where)

    def decide(name: str, session: str = DRIVE) -> None:
        log.log("decision.recorded", decision=name, choice="approve",
                agent_id="a-main", session_id=session)

    def merges(where: str) -> None:
        # each taken merge's line, then the wave launched again in the drive
        # session (the leg's lines), or the launch its `launch` lays; a merge
        # with `last_line` has its line alone at the log's end (r6-2)
        for merge in faults.get("merges") or []:
            if merge.get("where", "between") != where or merge.get("last_line"):
                continue
            if not merge.get("no_line"):
                decide(f"merge.{merge['story']}")
            again = {"workflow": "wave", "resume": False, "session": DRIVE}
            again.update(merge.get("launch") or {})
            log.log("workflow.launched", workflow=again["workflow"],
                    resume=again["resume"], run="r-1", keys={}, agent_id="a-main",
                    session_id=again["session"])

    def step(workflow: str, subject: str, name: str, agent: str,
             session: str = DRIVE) -> None:
        log.log("step.recorded", workflow=workflow, subject=subject, name=name,
                agent_id=agent, session_id=session)

    if faults.get("early_launch"):
        # a launch before the first decision awaits no one (the driver's
        # opening rows)
        launch("story")
    decide("brief")
    launch("spec")
    merges("before_spec")
    decide("spec")
    launch("plan")
    merges("between")
    decide("release")
    if not faults.get("no_launch_after"):
        launch("release", resume=bool(faults.get("resumed")))
        merges("after_release")
        launch("wave")
        step("spec", "S-9.01", "review-specs", "a-spec")
        if not faults.get("no_story_steps"):
            step("story", "S-9-é1" if faults.get("odd_story") else "S-9.01",
                 "review-story-diff", "a-story")
        if faults.get("other_subject"):
            step("story", "S-9.02", "implement", "a-stray")
        if not faults.get("two_wave_sessions") and not faults.get("no_wave_step"):
            # the wave script gives its own steps the wave id as subject (D7);
            # a real wave's recorded steps are its reviews, named
            # review-<lens>-l<n>-p<k>, never integration-r<k> (ORCH-494)
            step("wave", "w1", "review-adversary-l1-p1", "a-wave")
            # the second wave's stories step after the first wave's first
            # recorded step: the real record's shape (ORCH-494)
            step("story", "S-9.02", "implement", "a-stray")
        else:
            log.log("workflow.launched", workflow="wave", resume=False, run="r-2",
                    keys={}, agent_id="a-main", session_id=FEATURE)
        if not faults.get("no_feature_launch"):
            launch("feature", session=FEATURE)
            step("feature", "S-9.01", "integration", "a-feature", session=FEATURE)
        # the real tail (ORCH-643): the driver's own drive launches verify,
        # the feature's release is typed into that session, and it launches
        # the release
        launch("verify", session=FEATURE_DRIVE)
        decide("release", session=FEATURE_DRIVE)
        launch("release", session=FEATURE_DRIVE)
    for merge in faults.get("merges") or []:
        if merge.get("last_line"):
            # the merge's decision.recorded line is the log's last: no launch
            # stands after it
            decide(f"merge.{merge['story']}")
    for row in faults.get("hook_events") or []:
        one = dict(row)
        log.log(one.pop("type"), **one)


def _driver_files(root: Path, run: Path, faults) -> None:
    """The record, run.json, the attempts and the snapshots (N2 to N5)."""
    rows = list(ROWS)
    if faults.get("no_drive"):
        rows = [row for row in rows if row[0] != "drive-open"]
    if faults.get("typed_spec"):
        rows.insert(8, ("decide", "session", "/vsdd-factory:spec", DRIVE))
    if faults.get("twice"):
        rows.append(("decide", "reply", "/vsdd-factory:decide spec approve", DRIVE))
    if faults.get("second_drive"):
        rows.append(("drive", "session", GC.DRIVE_PROMPT, "s-drive-2"))
    if faults.get("row_drive"):
        # a driver row `drive` in the phase BUILD (ORCH-643 splits the case):
        # the driver re-drove the product cycle in a session of its own, as
        # a rescue does -- the shape `sessions` fails; the feature phase's
        # own row `drive` stands in every world (ROWS' tail)
        place = next(i for i, row in enumerate(rows) if row[0] == "feature")
        rows.insert(place, ("drive", "session", GC.DRIVE_PROMPT, "s-redrive", "build"))
    feature_drive = next(i for i, row in enumerate(rows)
                         if row[0] == "drive" and len(row) > 4 and row[4] == "feature")
    if faults.get("feature_drive_act"):
        # the feature phase's row `drive` typed as a reply into the feature
        # session: no new session
        rows[feature_drive] = ("drive", faults["feature_drive_act"], GC.DRIVE_PROMPT,
                               FEATURE, "feature")
    if faults.get("feature_drive_prompt"):
        rows[feature_drive] = ("drive", "session", faults["feature_drive_prompt"],
                               FEATURE_DRIVE, "feature")
    for extra in range(2, int(faults.get("feature_drives", 1)) + 1):
        # the driver typed drive again in the feature phase (a scout's
        # re-drive): a new session each time
        rows.insert(feature_drive + 1, ("drive", "session", GC.DRIVE_PROMPT,
                                        f"{FEATURE_DRIVE}-{extra}", "feature"))
    if faults.get("before_drive"):
        # a turn of the feature phase that did not end of its own just before
        # the driver's drive; a terminal row, whose end `sessions` reads no
        # other way
        rows.insert(feature_drive, ("init-again", "terminal", GC.INIT_TERMINAL, "",
                                    "feature"))
    if faults.get("drive_first"):
        # the driver's drive with no turn of the feature phase before it
        rows = [row for row in rows if row[0] != "feature"]
    _merge_rows(rows, faults.get("merges") or [])
    redrive = faults.get("redrive") or {}
    if redrive:
        # ORCH-706: one or more sessions typing the drive skill by a row that
        # is not `drive`, laid after the driver's own drive of the feature
        # phase (or before the feature command), the turns numbered in order
        # (the rows' order is the turns' numbering). `phase` None lays a turn
        # with no phase key at all; `row` "drive" lays the driver's own row
        # in a phase of another name.
        spec = (redrive.get("row", "redrive"), "session",
                redrive.get("prompt", GC.DRIVE_PROMPT),
                redrive.get("session", "s-redrive"), redrive.get("phase", "feature"))
        place = next(i for i, row in enumerate(rows)
                     if row[0] == "drive" and len(row) > 4 and row[4] == "feature")
        if redrive.get("where") == "before_feature":
            place = next(i for i, row in enumerate(rows) if row[0] == "feature")
        else:
            place += 1
        for _one in range(int(redrive.get("times", 1))):
            rows.insert(place, spec)
    if faults.get("say"):
        rows.append(("say", "reply", "Going on.", DRIVE))
    if faults.get("blank_reply"):
        rows.append(("considered", "reply", "   ", DRIVE))
    if faults.get("terminal_config"):
        rows.append(("terminal", "terminal", "vsdd config set commands.lint x", ""))
    api = faults.get("api_error") or {}
    api_n = None
    if api:
        # ORCH-370's shape (ORCH-412): a session the platform ended on a
        # server error before its first model answer -- exit 1, origin
        # `unmeasured`, `api_error` -- laid where the driver plays the row
        # again (`before`), or alone at the end with no later turn of its
        # row (`lonely`). The reader faults of ORCH-445: `prompt` picks the
        # row the dead turn is laid before by its prompt, `lay_prompt` lays
        # a prompt no later turn repeats, `reply` lays the dead turn as a
        # reply into the drive session, `origin` lays another stored origin,
        # and `num_turns` with `usage` lays a mixed result.
        if api.get("lonely"):
            rows.append(("setup", "session", "/vsdd-factory:setup", "s-setup"))
            api_n = len(rows)
        else:
            want = api.get("prompt")
            place = next(i for i, row in enumerate(rows)
                         if row[0] == api.get("before", "setup")
                         and (want is None or row[2] == want))
            dead = rows[place][3]
            if not api.get("reply"):
                # the platform replays a session row in a session of its own
                # (the rehearsal's dead turn 8 ran in a7c0e84d); a dead reply
                # stays in the session it replies into
                dead = f"{dead}-dead"
            rows.insert(place, (rows[place][0],
                                "reply" if api.get("reply") else "session",
                                api.get("lay_prompt", rows[place][2]),
                                dead))
            api_n = place + 1
    book = None
    if faults.get("running_costs"):
        book = RC.Bookkeeper()
    # the release decision's turn carries the route's own snapshot (N5); the
    # LIVE release turn carries it, not the dead one the api-error fault lays
    # before it (ORCH-445). The product cycle's release is the build phase's
    # (ORCH-502-judge): the feature phase's own release turn carries the
    # feature snapshot, which the route is not read from.
    release_n = max(i for i, spec in enumerate(rows, 1)
                    if spec[0] == "decide" and "release" in spec[2]
                    and (len(spec) < 5 or spec[4] == "build"))
    feature_release_n = max((i for i, spec in enumerate(rows, 1)
                             if spec[0] == "decide" and "release" in spec[2]
                             and len(spec) > 4 and spec[4] == "feature"),
                            default=0)
    turns = []
    for n, spec in enumerate(rows, 1):
        row, act, prompt, session = spec[0], spec[1], spec[2], spec[3]
        phase = spec[4] if len(spec) > 4 else ("feature" if row == "feature" else "build")
        if faults.get("other_session") and n == 8:
            session = "s-other"
        if faults.get("drive_no_id") and row == "drive-open":
            # r2-C2-1: the platform gave the turn no session id
            session = ""
        turn = _turn(n, row, act, prompt, session, phase=phase)
        if phase is None:
            turn.pop("phase")  # ORCH-706: the turn carries no phase key at all
        for merge in faults.get("merges") or []:
            # the decision the driver recorded for a merge's typed turn, as
            # its `decision` changes it (r6-2: another kind, another choice)
            typed = turn.get("decision")
            if merge.get("decision") and isinstance(typed, dict) \
                    and typed.get("id") == f"merge.{merge['story']}":
                typed.update(merge["decision"])
        if faults.get("killed_at") == n:
            turn["killed"] = True
        if faults.get("tools_set") and prompt == GC.DRIVE_PROMPT:
            turn["tools"] = "Bash Read"
        if faults.get("denial") == n:
            turn["denials"] = 1
        if faults.get("exit_fail") == n:
            turn["exit_code"] = 1
        if faults.get("act_weird") == n:
            turn["act"] = "ssh"
        if faults.get("costs_na") == n:
            turn["cost_usd"] = "n/a"
        if n == api_n:
            turn["exit_code"] = 1
            turn["origin"] = ({"state": str(api["origin"]), "reason": "held"}
                              if api.get("origin")
                              else {"state": "unmeasured", "reason": "api_error"})
        if book is not None and act in ("session", "reply"):
            if session == DRIVE:
                # the drive session's attempts report running totals (ORCH-189)
                running = {6: 0.05, 7: 0.10, 8: 0.15, 9: 0.20}.get(n, 0.05)
                turn["cost_usd"] = book.spent(session, running)
            else:
                turn["cost_usd"] = book.spent(session, 0.05)
        if n == release_n:
            turn["snapshot"] = 2
        if n == feature_release_n:
            turn["snapshot"] = 3
        if phase == "feature" and row in ("feature", "init-again"):
            # the feature command's session ends with its run, a workflow as
            # next (ORCH-643), or waits for a person
            turn["snapshot"] = 6 if faults.get("feature_waits") else 4
        if phase == "feature" and row == "drive":
            turn["snapshot"] = 5  # the drive left the feature's release open
        if row == "init-again":
            turn.update(faults["before_drive"])
        turns.append(turn)
    _attempts(run, turns, faults, api_n)
    _snapshots(run, faults)
    _run_json(run, turns, faults)
    if book is not None:
        totals = book.totals(turns)
    else:
        honest = {turn["session_id"] for turn in turns
                  if turn.get("attempt") is not None}
        totals = {"cost_usd": round(0.05 * len(honest), 4)}
    RC.write_atomically(run, _proof(turns, faults, totals))


def _turn(n, row, act, prompt, session, *, phase="build") -> dict:
    """One turn as the driver records it; the driver's row `decide` carries
    the decision it typed (`play_decide`: id, kind, choice), a row of a
    script none."""
    decision = None
    words = prompt.split()
    if row == "decide" and len(words) >= 3 and words[0] == "/vsdd-factory:decide":
        decision = {"id": words[1], "kind": words[1].split(".", 1)[0],
                    "choice": words[2]}
    return {
        "n": n, "phase": phase, "row": row,
        "act": act, "prompt": prompt, "into": session if act == "reply" else "",
        "session_id": session, "attempt": n if act != "terminal" else None,
        "tools": "", "workflow": "", "decision": decision, "exit_code": 0,
        "killed": False, "seconds": 1.0, "cost_usd": 0.05, "agent_starts": 0,
        "denials": 0, "refused_steps": 0, "runs": [],
        "origin": {"state": "passed", "reason": "held"}, "expect": "", "snapshot": 1,
    }


def _attempts(run: Path, turns, faults, api_n=None) -> None:
    api = faults.get("api_error") or {}
    for turn in turns:
        n = turn["n"]
        if turn["act"] == "terminal":
            continue
        if faults.get("missing_attempt") == n:
            continue  # the attempt's result is absent (5.1)
        directory = run / f"attempt-{n}"
        (directory / "platform" / "workflows").mkdir(parents=True, exist_ok=True)
        result = {
            "type": "result", "subtype": "success", "is_error": False,
            "num_turns": 0 if faults.get("zero_turns") == n else 2,
            "session_id": turn["session_id"], "total_cost_usd": 0.05,
            "permission_denials": ([{"tool_name": "Bash", "tool_use_id": "tu-d",
                                     "tool_input": {"command": "ls"}}]
                                   if faults.get("denial") == n else []),
        }
        if api_n is not None and n == api_n:
            # the platform ended the session before its first model answer
            result["is_error"] = True
            result["terminal_reason"] = "api_error"
            if api.get("answered"):
                result["num_turns"] = 2
                result["modelUsage"] = [{"model": "cheap", "costUSD": 0.05}]
            else:
                result["num_turns"] = 0
                result["modelUsage"] = []
            if "num_turns" in api:
                result["num_turns"] = api["num_turns"]
            if "usage" in api:
                result["modelUsage"] = ([{"model": "cheap", "costUSD": 0.05}]
                                        if api["usage"] else [])
        real = faults.get("real_denial") or {}
        if real.get("attempt") == n:
            # the platform's real denial shape (ORCH-441): the main session's
            # result carries tool_name, tool_use_id and tool_input
            result["permission_denials"] = [
                {"tool_name": real.get("tool_name", "Bash"),
                 "tool_use_id": real.get("tool_use_id", "tu-real"),
                 "tool_input": {"command": real["command"]}}]
        if faults.get("no_denials_field") == n:
            result.pop("permission_denials")
        if faults.get("result_error") == n:
            result["is_error"] = True
        (directory / "result.json").write_text(json.dumps(result), encoding="utf-8")
    _transcripts(run, faults)


def _transcripts(run: Path, faults) -> None:
    """A refused step call of item 52, laid in the platform's own layout;
    the `refusals` fault lays one case per class of ORCH-441's reading."""
    for index, case in enumerate(faults.get("refusals") or []):
        _write_refusal(run, f"tu-{index}", case)
    wanted = faults.get("refused")
    if wanted:
        tool_use = {"type": "tool_use", "id": "tu-1", "name": "Bash",
                    "input": {"command": "ls"}}
        source = wanted.get("source", "prompt") if isinstance(wanted, dict) else "prompt"
        word = "Blocked by the hook." if source == "hook" else "requires approval"
        result_item = {"type": "tool_result", "tool_use_id": "tu-1", "is_error": True,
                       "content": word}
        lines = [
            {"type": "assistant", "message": {"content": [tool_use]}},
            {"type": "user", "message": {"content": [result_item]},
             "permissionDecision": {"decision": "reject", "source": source}},
        ]
        places = wanted["attempts"] if isinstance(wanted, dict) else [wanted]
        agent = wanted.get("agent", "a-story") if isinstance(wanted, dict) else "a-story"
        for n in places:
            path = run / f"attempt-{n}" / "platform" / "subagents" / f"agent-{agent}.jsonl"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("".join(json.dumps(one) + "\n" for one in lines),
                            encoding="utf-8")
    ghost = faults.get("no_transcript")
    if ghost:
        for n in ghost if isinstance(ghost, list) else [ghost]:
            path = run / f"attempt-{n}" / "platform" / "workflows" / "wf_ghost.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"workflowProgress":
                                        [{"agentId": "a-ghost",
                                          "agentType": "reviewer"}]}),
                            encoding="utf-8")


def _write_refusal(run: Path, tid: str, case: dict) -> None:
    """One refused step call: `tool` (Bash unless said), its `command`, the
    `source` of the refusal and the rule's `code` in the platform's own key
    `reasonCode` (ORCH-441), in the attempt and for the agent the case
    names."""
    tool_use = {"type": "tool_use", "id": tid, "name": case.get("tool", "Bash"),
                "input": {"command": case["command"]} if case.get("command") else {}}
    source = case.get("source", "prompt")
    word = "Blocked by the hook." if source == "hook" else "requires approval"
    decision = {"decision": "reject", "source": source}
    if case.get("code"):
        decision["reasonCode"] = case["code"]
    lines = [
        {"type": "assistant", "message": {"content": [tool_use]}},
        {"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": tid, "is_error": True,
             "content": word}]},
         "permissionDecision": decision},
    ]
    path = (run / f"attempt-{case.get('attempt', 7)}" / "platform" / "subagents"
            / f"agent-{case.get('agent', 'a-story')}.jsonl")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write("".join(json.dumps(one) + "\n" for one in lines))


def _snapshots(run: Path, faults) -> None:
    directory = run / "snapshots"
    directory.mkdir(parents=True, exist_ok=True)
    driver = {"state": "on", "at": None, "session": ""} if faults.get("driver_on") \
        else {"state": "off", "at": None, "session": ""}
    if faults.get("route_workflow"):
        nxt = {"kind": "workflow", "command": "wave", "args": {}}
    else:
        nxt = {"kind": "done", "command": "", "args": {}}
    cycle = {"id": "c-1", "kind": "product"} if faults.get("cycle_open") else None
    taken = [
        {"n": 1, "at": "2026-12-04T00:00:00Z", "exit": 0,
         "status": {"schema": 1, "condition": "ready",
                    "next": {"kind": "open", "command": "", "args": {}},
                    "cycle": {"id": "c-1"}, "driver": driver, "decisions": []},
         "heads": {"heads/main": COMMIT}, "fault": ""},
        {"n": 2, "at": "2026-12-04T00:01:00Z", "exit": 0,
         "status": {"schema": 1, "condition": "ready", "next": nxt, "cycle": cycle,
                    "driver": driver, "decisions": []},
         "heads": {"heads/main": COMMIT, "tags/v0.1.0": COMMIT}, "fault": ""},
        # after the feature's release, typed into the driver's own drive
        # (ORCH-643): the route done again; under the fault `feature_release`
        # the feature phase's release turn carries a route that is not done,
        # which route_done must not read (ORCH-502-judge)
        {"n": 3, "at": "2026-12-04T00:04:00Z", "exit": 0,
         "status": ({"schema": 1, "condition": "ready",
                     "next": {"kind": "open", "command": "feature", "args": {}},
                     "cycle": {"id": "c-2", "kind": "feature"}, "driver": driver,
                     "decisions": []}
                    if faults.get("feature_release") else
                    {"schema": 1, "condition": "ready",
                     "next": {"kind": "done", "command": "", "args": {}}, "cycle": None,
                     "driver": driver, "decisions": []}),
         "heads": {"heads/main": COMMIT, "tags/v0.1.0": COMMIT, "tags/v0.1.1": COMMIT},
         "fault": ""},
        # after the feature command's own session: it ended with its run, and
        # the status names the release gate (the leg's `workflow verify`)
        {"n": 4, "at": "2026-12-04T00:02:00Z", "exit": 0,
         "status": {"schema": 1, "condition": "ready",
                    "next": {"kind": "workflow", "command": "verify", "args": {}},
                    "cycle": {"id": "c-2", "kind": "feature"}, "driver": driver,
                    "decisions": []},
         "heads": {"heads/main": COMMIT, "tags/v0.1.0": COMMIT}, "fault": ""},
        # after the driver's drive of the feature phase: the release open
        {"n": 5, "at": "2026-12-04T00:03:00Z", "exit": 0,
         "status": {"schema": 1, "condition": "ready",
                    "next": {"kind": "human", "command": "",
                             "args": {"reason": "the decisions: release"}},
                    "cycle": {"id": "c-2", "kind": "feature"}, "driver": driver,
                    "decisions": [{"id": "release", "kind": "release"}]},
         "heads": {"heads/main": COMMIT, "tags/v0.1.0": COMMIT}, "fault": ""},
        # after a feature session that waits for a person (the `feature_waits`
        # fault; the leg's own feature row met a spec gap)
        {"n": 6, "at": "2026-12-04T00:02:00Z", "exit": 0,
         "status": {"schema": 1, "condition": "ready",
                    "next": {"kind": "human", "command": "",
                             "args": {"reason": "the decisions: spec-gap.feature"}},
                    "cycle": {"id": "c-2", "kind": "feature"}, "driver": driver,
                    "decisions": [{"id": "spec-gap.feature", "kind": "spec-gap"}]},
         "heads": {"heads/main": COMMIT, "tags/v0.1.0": COMMIT}, "fault": ""},
    ]
    if faults.get("status_no_next"):
        taken[1]["status"].pop("next")
    for one in taken:
        path = directory / f"{one['n']}.json"
        path.write_text(json.dumps(one), encoding="utf-8")
    if faults.get("no_snapshot"):
        (directory / "2.json").unlink()
    if faults.get("feature_snapshot_gone"):
        (directory / "4.json").unlink()


def _run_json(run: Path, turns, faults) -> None:
    record = {"tier": "cheap", "budget_usd": 60, "claude_version": "2.1.332",
              "cost_usd": round(sum(GC._number(turn.get("cost_usd")) for turn in turns), 4),
              "warnings": [],
              "attempts": [{"n": turn["n"], "exit_code": 0,
                            "killed": bool(turn.get("killed")),
                            "seconds": 1.0, "cost_usd": 0.05, "agent_starts": 0,
                            "origin": {"state": "passed", "reason": "held"}}
                           for turn in turns if turn["act"] != "terminal"]}
    (run / "run.json").write_text(json.dumps(record), encoding="utf-8")


def _script_of_the_tree() -> dict:
    """The record's `script` as the driver writes it (ORCH-751): the tree's
    own scripts/green.toml as played, hashed as it lies."""
    return RC.script_ref(Path(GC.PROOFS) / "scripts" / "green.toml")


def _proof(turns, faults, totals=None) -> dict:
    state = faults.get("state", "done")
    record = RC.build(
        proof="green", recipe="empty",
        script=_script_of_the_tree(),
        project={}, tier="cheap", claude_version="2.1.332", total_usd=60.0,
        state=state,
        stop={"reason": "" if state == "done" else faults.get("stop_reason", "needs_person"),
              "detail": "", "resume": ""},
        phase="feature", turns=turns, snapshots=6,
        origin={"state": faults.get("origin", "passed"), "reason": "held"},
        checks=([{"name": "origin_driver", "group": "enforceable", "ok": False,
                  "text": "broken", "counted": True}]
                if faults.get("record_check") else []),
        totals=dict(totals or {}), kept=7, watch_faults=[], commit=COMMIT, dirty=False,
    )
    if faults.get("no_checks"):
        record.pop("checks")
        record.pop("origin")
    if faults.get("proof") is not None:
        record["proof"] = faults["proof"]
    if faults.get("bad_commit"):
        record["commit"] = "not-a-commit"
    if faults.get("turns_not_list"):
        record["turns"] = 5
    if faults.get("totals_not_dict"):
        record["totals"] = [1]
    return record


# --------------------------------------------------------------------------
# The readers of the report.


def judged(tmp_path, *, max_prompts=0, max_escape=None, **faults) -> dict:
    import uuid

    run = world(Path(tmp_path) / f"w-{uuid.uuid4().hex[:8]}", **faults)
    return GC.judge(run, max_prompts=max_prompts, max_escape=max_escape)


def by_name(report: dict) -> dict:
    return {row["name"]: row for row in report["checks"]}


def ok_report(tmp_path, **faults) -> dict:
    report = judged(tmp_path, **faults)
    assert report["ok"], json.dumps(report["checks"], indent=1)
    return report


def failed(tmp_path, name: str, **faults) -> dict:
    report = judged(tmp_path, **faults)
    row = by_name(report)[name]
    assert not row["ok"], f"expected {name} to fail: {row['text']}"
    return report


def not_measurable(tmp_path, name: str, **faults) -> dict:
    report = judged(tmp_path, **faults)
    row = by_name(report)[name]
    assert row["text"].startswith("not measurable"), f"{name}: {row['text']}"
    return report


def run_C(run: Path, *args: str) -> subprocess.CompletedProcess:
    """`C R` as a child process, through the command of 1.4, with ``-B``."""
    import os
    import sys

    next_dir = Path(GC.NEXT)
    environment = dict(os.environ)
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        [sys.executable, "-B", str(GC.PROOFS / "green_checks.py"), str(run), *args],
        cwd=next_dir, capture_output=True, text=True, env=environment, timeout=300,
    )


# --------------------------------------------------------------------------
# 1.4's ordinary use, and the keys of the report.


def test_paths(tmp_path):
    """3.1's table: the exit code and the key set on every path; no
    run.json, no proof.json, proof `brown-bare`: exit 2, no file. The CLI's
    limits are ints and rates of 0..1 and reach the stored report; --json
    prints only the object."""
    run = world(tmp_path / "main")
    report = GC.judge(run)
    assert set(report) == {"proof", "ok", "failed", "commit", "tier", "limits",
                           "sessions", "checks", "figures", "not_shown"}
    done = run_C(run)
    assert done.returncode == 0, done.stderr + done.stdout
    assert (run / GC.REPORT).is_file()
    # the CLI's limits reach the checks and the stored report (WR-4: through C)
    limited = world(tmp_path / "limited", denial=7)
    out = run_C(limited, "--max-prompts", "1", "--max-escape", "0.5")
    assert out.returncode == 0, out.stdout + out.stderr
    stored = json.loads((limited / GC.REPORT).read_text(encoding="utf-8"))
    assert stored["limits"] == {"max_prompts": 1, "max_escape": 0.5}
    assert stored["checks"][0]["name"] == "record"
    # a usage error: a negative count, a rate out of range or not finite
    for word in ("-3", "nan", "inf", "1.5", "x"):
        with pytest.raises(SystemExit) as bound:
            GC.main(["whatever", "--max-escape", word])
        assert bound.value.code == 2, word
    for word in ("-1", "2.5", "x"):
        with pytest.raises(SystemExit) as bound:
            GC.main(["whatever", "--max-prompts", word])
        assert bound.value.code == 2, word
    import argparse

    for word in ("0", "0.5", "1"):
        assert GC._escape_limit(word) == float(word)
    for word in ("-3", "nan", "inf", "1.5", "x"):
        with pytest.raises(argparse.ArgumentTypeError):
            GC._escape_limit(word)
    bad = run_C(world(tmp_path / "rate", no_tag=True), "--max-escape", "nan")
    assert bad.returncode == 2, f"--max-escape nan: {bad.stdout + bad.stderr}"
    assert "max-escape" in bad.stderr
    bad = run_C(world(tmp_path / "count", no_tag=True), "--max-prompts", "-1")
    assert bad.returncode == 2, f"--max-prompts -1: {bad.stdout + bad.stderr}"
    # --json: the whole output parses as one object (WR-3)
    import uuid

    jsony = world(tmp_path / "jsony" / f"r-{uuid.uuid4().hex[:6]}")
    out = run_C(jsony, "--json")
    assert out.returncode == 0, out.stdout + out.stderr
    parsed = json.loads(out.stdout)
    assert set(parsed) == {"proof", "ok", "failed", "commit", "tier", "limits",
                           "sessions", "checks", "figures", "not_shown"}
    # R1: each unusable directory
    for index, fault in enumerate(({"no_run_json": True}, {"no_proof_json": True},
                                   {"proof": "brown-bare"})):
        break_run = world(tmp_path / f"case-{index}", **fault)
        if fault.get("no_run_json"):
            (break_run / "run.json").unlink()
        if fault.get("no_proof_json"):
            (break_run / "proof.json").unlink()
        out = run_C(break_run)
        assert out.returncode == 2, out.stderr + out.stdout
        assert "green_checks:" in out.stderr and "pass the directory" in out.stderr
        assert not (break_run / GC.REPORT).exists()
    bare = GC.judge(world(tmp_path / "brown", proof="brown-bare"))
    assert set(bare) == {"proof", "ok", "failed", "commit", "tier", "limits",
                         "sessions", "checks", "figures", "not_shown"}
    assert bare["not_shown"] == []
    assert bare["checks"] == [{"name": "record", "group": "", "ok": False,
                               "counted": True,
                               "text": bare["checks"][0]["text"]}]
    # the no-attempt refusal of R1 (WR-4: the guard has a test that fails)
    empty = world(tmp_path / "noattempts", proof="green")
    record = RC.read(empty)
    record["turns"] = []
    (empty / "proof.json").write_text(json.dumps(record), encoding="utf-8")
    import shutil

    for directory in sorted(empty.glob("attempt-*")):
        shutil.rmtree(directory)
    out = run_C(empty)
    assert out.returncode == 2, out.stdout + out.stderr
    assert "no attempt" in out.stderr
    # R2: a violated assertion exits 1 and still writes the report
    done = run_C(world(tmp_path / "violated", no_tag=True))
    assert done.returncode == 1, done.stdout + done.stderr
    assert (tmp_path / "violated" / "run" / GC.REPORT).is_file()
    report = GC.judge(run, max_prompts=4, max_escape=0.5)
    assert report["limits"] == {"max_prompts": 4, "max_escape": 0.5}
    assert report["sessions"] and set(report["sessions"][0]) == {
        "n", "typed", "session_id", "exit_code", "cost_usd", "agent_starts"}


def test_clean_world(tmp_path):
    """Row 1, through `C` as a child process, and again: the same bytes."""
    run = world(tmp_path)
    first = run_C(run)
    assert first.returncode == 0, first.stdout + first.stderr
    assert "every counted check passed" in first.stdout
    body = (run / GC.REPORT).read_bytes()
    second = run_C(run)
    assert second.returncode == 0
    assert (run / GC.REPORT).read_bytes() == body


def test_table():
    """`CHECKS` holds `Check`s named as 3.3, in its order; a raising check
    is reported under that name."""
    names = [check.name for check in GC.CHECKS]
    assert names == ["record", "driver_ok", "hooks_healthy", "caps", "sessions",
                     "three_decisions", "config_by_code", "scaffold_alone",
                     "driver_resumed", "route_done", "feature_delta",
                     "feature_effect", "prompts_wave",
                     "escape_rate", "agent_starts"]
    for check in GC.CHECKS:
        assert isinstance(check, GC.Check)
    evidence = PB.Evidence(run_dir=Path("."), project=Path("."), plugin=Path("."),
                           tier="cheap")
    seen = PB.run_checks(evidence, (GC.Check("booms", _boom),))
    assert seen[0].name == "booms" and not seen[0].ok
    assert "not measurable" in seen[0].text


def _boom(_evidence):
    raise RuntimeError("the stand-in check boomed")


# --------------------------------------------------------------------------
# The checks, one world fault at a time. Each test first shows the check ok
# on the clean world.


def test_driver_ok(tmp_path):
    ok_report(tmp_path)  # the clean world holds it
    report = failed(tmp_path, "driver_ok", state="stopped")
    assert "needs_person" in by_name(report)["driver_ok"]["text"]
    report = failed(tmp_path, "driver_ok", origin="failed")
    assert "failed" in by_name(report)["driver_ok"]["text"]
    report = failed(tmp_path, "driver_ok", record_check=True)
    assert "counted check of the record" in by_name(report)["driver_ok"]["text"]
    ok_report(tmp_path, state="stopped", stop_reason="until")
    # the record's own counted check ok leaves the check ok
    ok_report(tmp_path, record_check=False)


def test_record(tmp_path):
    ok_report(tmp_path)
    report = failed(tmp_path, "record", bad_commit=True)
    assert "40 hex" in by_name(report)["record"]["text"]


#: A `rule.timeout` line in the shape the real record carries it (the third
#: greenfield rehearsal: a lifecycle-log deadline on SubagentStart, the
#: machine's own cause, ORCH-168); the session id is made up.
LOAD_DEADLINE = {"type": "rule.timeout", "rule": "lifecycle-log",
                 "event": "SubagentStart", "ms": 1793, "cause": "load",
                 "error": "deadline", "fail": "closed",
                 "agent_type": "vsdd-factory:adversary", "session_id": "s-hook-1"}


def test_hooks_deadline(tmp_path):
    """The ruling on the machine's deadlines (widen-proof-green-r4-hooks-
    deadline): a `rule.timeout` of cause `load` is counted and printed and
    fails `hooks_healthy` only above MAX_LOAD_DEADLINES in a leg; a cause of
    `rule`, a line with no cause, and every other bad type fail as the
    probe's check reads them; the sparing reaches only the probe's failure
    on exactly those lines, so the probe's not-measurable answer and its
    session-liveness failure stand word for word even when the log holds a
    load deadline."""
    # one load deadline passes, and the answer names rule, hook event and ms
    report = ok_report(tmp_path, hook_events=[LOAD_DEADLINE])
    row = by_name(report)["hooks_healthy"]
    assert row["ok"], row["text"]
    for word in ("lifecycle-log", "SubagentStart", "1793"):
        assert word in row["text"], row["text"]
    # the figure holds the same line, and its count
    figure = report["figures"]["hooks"]
    assert figure == {"load_deadlines": [{"rule": "lifecycle-log",
                                          "event": "SubagentStart", "ms": 1793}],
                      "count": 1}, figure
    # three load deadlines fail the check: the probe's own answer stands
    report = judged(tmp_path, hook_events=[
        LOAD_DEADLINE,
        {**LOAD_DEADLINE, "rule": "session-guard", "event": "PreToolUse", "ms": 2101},
        {**LOAD_DEADLINE, "rule": "lifecycle-log", "event": "PostToolUse", "ms": 2400},
    ])
    row = by_name(report)["hooks_healthy"]
    assert not row["ok"] and "3 event line(s) of rule.timeout" in row["text"], row["text"]
    # a deadline the rule itself caused fails
    report = judged(tmp_path, hook_events=[{**LOAD_DEADLINE, "cause": "rule",
                                            "ms": 3000}])
    row = by_name(report)["hooks_healthy"]
    assert not row["ok"], row["text"]
    # a line written before ORCH-168 carries no cause: it fails
    naked = {key: value for key, value in LOAD_DEADLINE.items() if key != "cause"}
    report = judged(tmp_path, hook_events=[naked])
    row = by_name(report)["hooks_healthy"]
    assert not row["ok"], row["text"]
    # a rule.error beside a load deadline fails the whole check
    report = judged(tmp_path, hook_events=[
        LOAD_DEADLINE,
        {"type": "rule.error", "rule": "session-guard", "event": "SessionStart",
         "error": "boom", "session_id": "s-hook-1"}])
    row = by_name(report)["hooks_healthy"]
    assert not row["ok"], row["text"]
    # the probe's not-measurable answer stands word for word
    row = by_name(not_measurable(tmp_path, "hooks_healthy", no_events=True))[
        "hooks_healthy"]
    assert "not measurable" in row["text"]
    # the sparing reaches only the probe's failure on the deadline lines: a
    # run of no attempts is answered with the probe's own words, though the
    # log still holds its one load deadline (widen-proof-green-r4-hooks-
    # deadline, the confirm's first measurement)
    run = world(tmp_path / "no-attempts", hook_events=[LOAD_DEADLINE])
    evidence = PB.collect(run)
    evidence.attempts = []
    answer = GC._check_hooks_healthy(evidence)
    assert not answer.ok, answer.text
    assert answer.text == "not measurable: the run holds no attempt", answer.text
    # and so is its session-liveness failure: the last attempt's session
    # gone from the event log is not spared by the deadline the log holds
    # (the confirm's second measurement)
    run = world(tmp_path / "no-session", hook_events=[LOAD_DEADLINE])
    evidence = PB.collect(run)
    last = evidence.attempts[-1]
    folder = run / "project" / ".factory" / "local" / "events"
    for path in sorted(folder.glob("*.jsonl")):
        kept = []
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                row_data = json.loads(line)
            except ValueError:
                kept.append(line)
                continue
            if isinstance(row_data, dict) and row_data.get("session_id") == last.session_id:
                continue
            kept.append(line)
        path.write_text("".join(f"{line}\n" for line in kept), encoding="utf-8")
    report = GC.judge(run)
    row = by_name(report)["hooks_healthy"]
    assert not row["ok"], row["text"]
    assert row["text"] == (f"attempt-{last.n}: no event line carries the "
                           "session's id"), row["text"]


def test_sessions(tmp_path):
    ok_report(tmp_path)
    failed(tmp_path, "sessions", second_drive=True)
    # `row_drive` lays a driver row `drive` in the phase BUILD (a rescue's
    # re-drive of the product cycle): it fails with today's sentence. The
    # feature phase's own row `drive` is in the clean world and passes
    # (ORCH-643; gt::feature_phase_drive)
    report = failed(tmp_path, "sessions", row_drive=True)
    assert by_name(report)["sessions"]["text"] == "turn 10: the driver row is 'drive'", \
        by_name(report)["sessions"]["text"]
    report = failed(tmp_path, "sessions", killed_at=5)
    assert "killed" in by_name(report)["sessions"]["text"]
    report = failed(tmp_path, "sessions", zero_turns=7)
    assert "typed nothing" in by_name(report)["sessions"]["text"]
    row = not_measurable(tmp_path, "sessions", typed_spec=True)["checks"]
    assert by_name({"checks": row})["sessions"]["text"].startswith("not measurable")
    report = failed(tmp_path, "sessions", terminal_config=True)
    assert "terminal" in by_name(report)["sessions"]["text"]
    report = failed(tmp_path, "sessions", say=True)
    assert "say" in by_name(report)["sessions"]["text"]
    # the session's own end: the exit code and the result's error flag (WR-4)
    report = failed(tmp_path, "sessions", exit_fail=8)
    assert "exited 1" in by_name(report)["sessions"]["text"]
    report = failed(tmp_path, "sessions", result_error=8)
    assert "error" in by_name(report)["sessions"]["text"]
    # an act outside 5.4 cannot measure (5.1; WR-8)
    row = by_name(not_measurable(tmp_path, "sessions", act_weird=5))["sessions"]
    assert "the act 'ssh' is outside" in row["text"]
    # a reply of blanks is no prompt the grammar grants (WR-6)
    row = not_measurable(tmp_path, "sessions", blank_reply=True)["checks"]
    assert by_name({"checks": row})["sessions"]["text"].startswith("not measurable")
    # a session the platform ended on a server error before its first model
    # answer, its row played again, is no session of the proof (ORCH-370,
    # ORCH-412): passed over, and named in the answer
    report = ok_report(tmp_path, api_error={"before": "setup"})
    assert "api_error" in by_name(report)["sessions"]["text"]
    assert "'setup'" in by_name(report)["sessions"]["text"]
    report = ok_report(tmp_path, api_error={"before": "drive-open"})
    rows_ = by_name(report)
    assert rows_["three_decisions"]["ok"] and rows_["driver_resumed"]["ok"], \
        json.dumps(rows_, indent=1)
    assert "api_error" in rows_["sessions"]["text"]
    assert "'drive-open'" in rows_["sessions"]["text"]
    # the pass-over needs a later turn of its row ...
    report = failed(tmp_path, "sessions", api_error={"lonely": True})
    assert "exited 1" in by_name(report)["sessions"]["text"]
    # ... and a result with no model answer
    report = failed(tmp_path, "sessions", api_error={"answered": True})
    assert "exited 1" in by_name(report)["sessions"]["text"]
    # each gate of the rule has a case that fails on its break (ORCH-412):
    # the stored origin is read -- a turn of the ordinary origin {passed,
    # held} with no model answer and a later turn of its row is judged, and
    # its exit 1 fails the check
    report = failed(tmp_path, "sessions",
                    api_error={"before": "setup", "origin": "passed"})
    assert "exited 1" in by_name(report)["sessions"]["text"]
    # the later turn repeats the PROMPT, not only the row: a dead decide turn
    # whose brief prompt no later turn repeats, laid before the spec decision,
    # is judged as today
    report = failed(tmp_path, "sessions",
                    api_error={"before": "decide",
                               "prompt": "/vsdd-factory:decide spec approve",
                               "lay_prompt": "/vsdd-factory:decide brief approve"})
    assert "exited 1" in by_name(report)["sessions"]["text"]
    # a model answer stands only on num_turns and modelUsage together: the two
    # mixed results are passed over either way
    report = ok_report(tmp_path, api_error={"before": "setup", "num_turns": 0,
                                            "usage": True})
    assert "api_error" in by_name(report)["sessions"]["text"]
    report = ok_report(tmp_path, api_error={"before": "setup", "num_turns": 1,
                                            "usage": False})
    assert "api_error" in by_name(report)["sessions"]["text"]
    # a failed answer names the turns passed over too (WR-proof-green-C2-1)
    report = failed(tmp_path, "sessions", api_error={"before": "setup"},
                    result_error=5)
    text = by_name(report)["sessions"]["text"]
    assert "api_error" in text and "'setup'" in text
    assert "ended in an error" in text


def test_feature_phase_drive(tmp_path):
    """ORCH-643: the feature command's session ends with its run; the
    driver's own row `drive` follows in a new session and the feature's
    release decision is typed into that one -- the real shape, the clean
    world's tail. It passes `sessions` once, after a turn of the feature
    phase that ended of its own with a workflow as next; the drive session
    of the proof stays the build phase's."""
    report = ok_report(tmp_path)
    rows = by_name(report)
    assert rows["sessions"]["text"] == \
        "every session ended of its own, by the grammar of 5.4", rows["sessions"]["text"]
    for name in ("three_decisions", "driver_resumed", "route_done", "feature_delta"):
        assert rows[name]["ok"], json.dumps(rows[name], indent=1)
    # the record holds the tail as the driver plays it
    typed = [(turn["phase"], turn["row"], turn["act"], turn["session_id"], turn["into"])
             for turn in RC.read(world(tmp_path / "tail"))["turns"]][-3:]
    assert typed == [("feature", "feature", "session", FEATURE, ""),
                     ("feature", "drive", "session", FEATURE_DRIVE, ""),
                     ("feature", "decide", "reply", FEATURE_DRIVE, FEATURE_DRIVE)], typed
    # a second row `drive` of the feature phase: the driver typed drive again
    report = failed(tmp_path, "sessions", feature_drives=2)
    assert by_name(report)["sessions"]["text"] == \
        "/vsdd-factory:drive was typed 2 times in the feature phase"
    report = failed(tmp_path, "sessions", feature_drives=4)
    assert "typed 4 times in the feature phase" in by_name(report)["sessions"]["text"]
    # the turn before it did not end of its own: exit 1, or killed
    for end in ({"exit_code": 1}, {"killed": True}):
        report = failed(tmp_path, "sessions", before_drive=end)
        text = by_name(report)["sessions"]["text"]
        assert "the driver row is 'drive' and turn 11 before it did not end of its own" \
            in text, text
    # the turn before it ended of its own but names no workflow as next
    report = failed(tmp_path, "sessions", feature_waits=True)
    text = by_name(report)["sessions"]["text"]
    assert "the snapshot after turn 10 before it names 'human' as next" in text, text
    report = failed(tmp_path, "sessions", feature_snapshot_gone=True)
    assert "does not read" in by_name(report)["sessions"]["text"]
    # no new session: the row `drive` typed as a reply into the feature session
    report = failed(tmp_path, "sessions", feature_drive_act="reply")
    assert "and it is no new session" in by_name(report)["sessions"]["text"]
    # a row `drive` whose prompt is not the drive command
    report = failed(tmp_path, "sessions",
                    feature_drive_prompt="/vsdd-factory:feature intent=enhancement")
    assert "its prompt is not /vsdd-factory:drive" in by_name(report)["sessions"]["text"]
    # no turn of the feature phase before it
    report = failed(tmp_path, "sessions", drive_first=True)
    assert "no turn of the feature phase stands before it" in \
        by_name(report)["sessions"]["text"]
    # the drive session is the build phase's: a second build-phase drive is
    # still counted, the feature phase's is not
    rows = by_name(judged(tmp_path, row_drive=True))
    assert "2 turns typed /vsdd-factory:drive, not one" in rows["three_decisions"]["text"]
    assert "2 turns typed /vsdd-factory:drive, not one" in rows["driver_resumed"]["text"]
    # every other test of a turn holds for the feature phase's drive as for any
    run = world(tmp_path / "drive-error", result_error=11)
    report = GC.judge(run)
    assert "turn 11's session ended in an error" in by_name(report)["sessions"]["text"]


def test_drive_outside_build(tmp_path):
    """ORCH-706: every session that types the drive skill counts, whatever
    the row that typed it and whatever the phase's name. One more session
    typing the drive skill by a row that is not `drive`, laid after the
    driver's own drive and before the feature's release decision, the turns
    numbered in order, fails `sessions`, `three_decisions` and
    `driver_resumed`, each with the exact sentence; in a phase of another
    name, beside two taken merges, before the feature command, in a turn
    with no phase key, and by the row `drive` in a phase of another name,
    each as it fails. The clean world, the world of two taken merges and
    the pass-over's dead drive still pass."""
    outside_session = ("/vsdd-factory:drive was typed by 1 turn(s) outside the build "
                       "phase beside the driver's own: turn 12 by the row 'redrive' in "
                       "the phase 'feature'")
    outside_where = ("not measurable: 2 turns typed /vsdd-factory:drive, not one: "
                     "outside the build phase turn 12 by the row 'redrive' in the "
                     "phase 'feature'")
    # the phase feature, one more session, the turns numbered in order
    report = failed(tmp_path, "three_decisions", redrive={"times": 1})
    rows = by_name(report)
    assert not rows["sessions"]["ok"] and not rows["driver_resumed"]["ok"]
    assert rows["sessions"]["text"] == outside_session, rows["sessions"]["text"]
    assert rows["three_decisions"]["text"] == outside_where, rows["three_decisions"]["text"]
    assert rows["driver_resumed"]["text"] == outside_where, rows["driver_resumed"]["text"]
    # three of them: every turn named, in the order the record holds them
    report = failed(tmp_path, "sessions", redrive={"times": 3})
    rows = by_name(report)
    assert rows["sessions"]["text"] == (
        "/vsdd-factory:drive was typed by 3 turn(s) outside the build phase beside the "
        "driver's own: turn 12 by the row 'redrive' in the phase 'feature'; turn 13 by "
        "the row 'redrive' in the phase 'feature'; turn 14 by the row 'redrive' in the "
        "phase 'feature'"), rows["sessions"]["text"]
    assert rows["three_decisions"]["text"] == (
        "not measurable: 4 turns typed /vsdd-factory:drive, not one: outside the build "
        "phase turn 12 by the row 'redrive' in the phase 'feature'; turn 13 by the row "
        "'redrive' in the phase 'feature'; turn 14 by the row 'redrive' in the phase "
        "'feature'"), rows["three_decisions"]["text"]
    assert rows["driver_resumed"]["text"] == rows["three_decisions"]["text"]
    # a phase of another name
    report = failed(tmp_path, "three_decisions", redrive={"phase": "rescue"})
    rows = by_name(report)
    assert rows["sessions"]["text"] == (
        "/vsdd-factory:drive was typed by 1 turn(s) outside the build phase beside the "
        "driver's own: turn 12 by the row 'redrive' in the phase 'rescue'"), \
        rows["sessions"]["text"]
    assert rows["three_decisions"]["text"] == (
        "not measurable: 2 turns typed /vsdd-factory:drive, not one: outside the build "
        "phase turn 12 by the row 'redrive' in the phase 'rescue'"), \
        rows["three_decisions"]["text"]
    # beside two taken merges
    report = failed(tmp_path, "three_decisions", redrive={"times": 1},
                    merges=TWO_MERGES)
    rows = by_name(report)
    assert rows["sessions"]["text"] == (
        "/vsdd-factory:drive was typed by 1 turn(s) outside the build phase beside the "
        "driver's own: turn 14 by the row 'redrive' in the phase 'feature'"), \
        rows["sessions"]["text"]
    assert rows["three_decisions"]["text"] == (
        "not measurable: 2 turns typed /vsdd-factory:drive, not one: outside the build "
        "phase turn 14 by the row 'redrive' in the phase 'feature'"), \
        rows["three_decisions"]["text"]
    # before the feature command
    report = failed(tmp_path, "three_decisions", redrive={"where": "before_feature"})
    rows = by_name(report)
    assert rows["sessions"]["text"] == (
        "/vsdd-factory:drive was typed by 1 turn(s) outside the build phase beside the "
        "driver's own: turn 10 by the row 'redrive' in the phase 'feature'"), \
        rows["sessions"]["text"]
    assert rows["three_decisions"]["text"] == (
        "not measurable: 2 turns typed /vsdd-factory:drive, not one: outside the build "
        "phase turn 10 by the row 'redrive' in the phase 'feature'"), \
        rows["three_decisions"]["text"]
    # in a turn with no phase key: the build phase's second, by the count
    report = failed(tmp_path, "sessions", redrive={"phase": None})
    rows = by_name(report)
    assert rows["sessions"]["text"] == \
        "/vsdd-factory:drive was typed 2 times in the build phase", rows["sessions"]["text"]
    assert rows["three_decisions"]["text"] == \
        "not measurable: 2 turns typed /vsdd-factory:drive, not one", \
        rows["three_decisions"]["text"]
    assert rows["driver_resumed"]["text"] == \
        "not measurable: 2 turns typed /vsdd-factory:drive, not one", \
        rows["driver_resumed"]["text"]
    # the row `drive` in a phase of another name: the row test's sentence, as
    # today, and the count's where-clause
    report = failed(tmp_path, "sessions", redrive={"row": "drive", "phase": "rescue"})
    rows = by_name(report)
    assert rows["sessions"]["text"] == "turn 12: the driver row is 'drive'", \
        rows["sessions"]["text"]
    assert rows["three_decisions"]["text"] == (
        "not measurable: 2 turns typed /vsdd-factory:drive, not one: outside the build "
        "phase turn 12 by the row 'drive' in the phase 'rescue'"), \
        rows["three_decisions"]["text"]
    # the one turn that remains stands outside the build phase: no turn of
    # the build phase typed the drive skill, and the sentence names that turn
    report = failed(tmp_path, "three_decisions", no_drive=True, redrive={"times": 1})
    rows = by_name(report)
    assert rows["sessions"]["text"] == "no turn of the build phase typed " \
        "/vsdd-factory:drive", rows["sessions"]["text"]
    assert rows["three_decisions"]["text"] == (
        "not measurable: no turn of the build phase typed /vsdd-factory:drive: one "
        "typed it outside the build phase (turn 11 by the row 'redrive' in the phase "
        "'feature')"), rows["three_decisions"]["text"]
    # r7-C1-1: the drive skill typed with trailing blanks -- the grammar of
    # 5.4 grants it (TYPED_RE reads `\s*$`) and the driver plays a script
    # row's text verbatim, so every session that types the drive skill
    # counts, whatever blanks rode behind it; the build phase's count and the
    # drive session stay the exact prompt. A turn of the build phase (or of
    # no phase) that types it with trailing blanks is no `drove` and no
    # stray outside the build phase: r7-C2-1 gives it a sentence of its own
    for trail in (" ", "\t", "\n"):
        for phase, named in (("feature", "'feature'"), ("rescue", "'rescue'"),
                             ("build", "'build'"), (None, "''")):
            report = failed(
                tmp_path, "sessions",
                redrive={"times": 1, "phase": phase,
                         "prompt": GC.DRIVE_PROMPT + trail})
            rows = by_name(report)
            counted = "not measurable: 2 turns typed /vsdd-factory:drive, not one"
            if phase in ("feature", "rescue"):
                stray = ("/vsdd-factory:drive was typed by 1 turn(s) outside the build "
                         "phase beside the driver's own: turn 12 by the row 'redrive' "
                         "in the phase " + named)
                counted += (": outside the build phase turn 12 by the row "
                            "'redrive' in the phase " + named)
            else:
                stray = ("/vsdd-factory:drive was typed with trailing blanks in the "
                         "build phase: turn 12 by the row 'redrive' in the phase "
                         + named)
            assert rows["sessions"]["text"] == stray, \
                (trail, phase, rows["sessions"]["text"])
            assert rows["three_decisions"]["text"] == counted, \
                (trail, phase, rows["three_decisions"]["text"])
            assert rows["driver_resumed"]["text"] == counted, \
                (trail, phase, rows["driver_resumed"]["text"])
    # r7-C1-1: the build phase's one drive turn typed the drive skill with
    # trailing blanks and not DRIVE_PROMPT itself (the world's no_drive): the
    # drive session is not taken, and the sentence says what was measured --
    # the turn holds its session id, so the sentence of a lost id would be
    # false; `sessions` says the same (r7-C2-1), no `no turn of the build
    # phase typed ...` over a turn that typed the skill
    for trail in (" ", "\t", "\n"):
        for phase, named in (("build", "'build'"), (None, "''")):
            report = failed(
                tmp_path, "three_decisions",
                no_drive=True,
                redrive={"times": 1, "phase": phase,
                         "prompt": GC.DRIVE_PROMPT + trail})
            rows = by_name(report)
            blanks = ("/vsdd-factory:drive was typed with trailing blanks in the "
                      "build phase: turn 11 by the row 'redrive' in the phase "
                      + named)
            assert rows["sessions"]["text"] == blanks, \
                (trail, phase, rows["sessions"]["text"])
            measured = ("not measurable: the build phase's turn 11 typed the drive "
                        "skill with trailing blanks, not /vsdd-factory:drive itself "
                        "(turn 11 by the row 'redrive' in the phase " + named + ")")
            assert rows["three_decisions"]["text"] == measured, \
                (trail, phase, rows["three_decisions"]["text"])
            assert rows["driver_resumed"]["text"] == measured, \
                (trail, phase, rows["driver_resumed"]["text"])
    # what still passes: the clean world, the world of two taken merges, the
    # pass-over's dead drive played again (ORCH-412)
    ok_report(tmp_path)
    ok_report(tmp_path, merges=TWO_MERGES)
    ok_report(tmp_path, api_error={"before": "drive-open"})


def test_three_decisions(tmp_path):
    ok_report(tmp_path)
    report = failed(tmp_path, "three_decisions", merge=True)
    assert "fourth stop" in by_name(report)["three_decisions"]["text"]
    report = failed(tmp_path, "three_decisions", release_open=True)
    assert "open" in by_name(report)["three_decisions"]["text"]
    report = failed(tmp_path, "three_decisions", other_session=True)
    assert "outside the driving session" in by_name(report)["three_decisions"]["text"]
    report = failed(tmp_path, "three_decisions", twice=True)
    assert "typed decisions are" in by_name(report)["three_decisions"]["text"]
    report = failed(tmp_path, "three_decisions", other_settler=True)
    assert "not settled by the drive session" in by_name(report)["three_decisions"]["text"]
    # two cycles of kind product cannot measure (5.1; WR-4)
    row = by_name(not_measurable(tmp_path, "three_decisions",
                                 second_product=True))["three_decisions"]
    assert "2 cycles of kind product" in row["text"]
    # a decision record that does not read cannot measure (5.1; WR-4)
    row = by_name(not_measurable(tmp_path, "three_decisions",
                                 bad_decision=True))["three_decisions"]
    assert row["text"].startswith("not measurable")
    # more than one turn typed the drive skill: the answer says how many
    # (r2-C1-1), where 'no turn typed' lied
    report = judged(tmp_path, second_drive=True)
    rows = by_name(report)
    assert "2 turns typed /vsdd-factory:drive, not one" \
        in rows["three_decisions"]["text"], rows["three_decisions"]["text"]
    assert "2 turns typed /vsdd-factory:drive, not one" \
        in rows["driver_resumed"]["text"], rows["driver_resumed"]["text"]
    # the one turn that typed the drive skill holds no session id: not
    # measurable, each check naming the missing id (r2-C2-1) -- not a
    # comparison against an id that is not there
    report = judged(tmp_path, drive_no_id=True)
    rows = by_name(report)
    for name in ("three_decisions", "driver_resumed"):
        row = rows[name]
        assert not row["ok"] and "not measurable" in row["text"], row["text"]
        assert "the turn that typed /vsdd-factory:drive holds no session id" \
            in row["text"], row["text"]


def _merges(**change) -> list:
    """TWO_MERGES with the first one's keys changed."""
    first = dict(TWO_MERGES[0])
    first.update(change)
    return [first, dict(TWO_MERGES[1])]


def test_taken_merges(tmp_path):
    """ORCH-653 (the orchestrating session's ruling): the merge decisions the
    product's dependency rule opened and the script's own merge row answered
    are taken beside the three, each counted and named; every other merge,
    and every other fourth stop, fails as before."""
    # the leg's shape: two taken merges between spec and release
    report = ok_report(tmp_path, merges=TWO_MERGES)
    rows = by_name(report)
    text = rows["three_decisions"]["text"]
    assert text.startswith("brief, spec and release settled approved, typed into the "
                           "drive session; taken beside them, 2 merge decision(s)"), text
    for word in ("merge.S-9.01 (story S-9.01: dependency pypi:setuptools >=61)",
                 "merge.S-9.03 (story S-9.03: pyproject.toml is not read as a manifest "
                 "(the rest of the manifest changed))"):
        assert word in text, text
    assert rows["driver_resumed"]["ok"], rows["driver_resumed"]["text"]
    # both forms in one wait line, joined by `; `: taken, the reasons named
    report = ok_report(tmp_path, merges=[{"story": "S-9.01", "wait": (
        WAIT_MANIFEST + "; dependency pypi:setuptools >=61")}])
    assert "1 merge decision(s)" in by_name(report)["three_decisions"]["text"]
    # a person's stop is no dependency change: the fourth stop, with the reason
    for wait, reason in ((WAIT_PROTECTED, "protected path .github/workflows/ci.yml"),
                         (WAIT_HUMAN, 'delivery.merge = "human"')):
        report = failed(tmp_path, "three_decisions", merges=_merges(wait=wait))
        text = by_name(report)["three_decisions"]["text"]
        assert text.startswith("a fourth stop, by kind: merge (merge.S-9.01@c-1 is not "
                               "taken: the product opened it for " + reason), text
    # a wait line the summary cap cut, with no whole line beside it
    cut = WAIT_DEPENDENCY[:60] + "…"
    report = failed(tmp_path, "three_decisions", merges=_merges(wait=cut))
    assert "its packet's line of reasons is cut" in by_name(report)["three_decisions"]["text"]
    # ORCH-707: a person's stop joined to an entry by the list's comma is no
    # dependency reason; the merge is not taken, the whole reason named
    report = failed(tmp_path, "three_decisions", merges=_merges(
        wait=WAIT_DEPENDENCY + ", protected path .github/workflows/ci.yml"))
    text = by_name(report)["three_decisions"]["text"]
    assert text == ("a fourth stop, by kind: merge (merge.S-9.01@c-1 is not taken: the "
                    "product opened it for dependency pypi:setuptools >=61, protected "
                    "path .github/workflows/ci.yml)"), text
    # nor is a protected path dressed as the manifest form: the form's head
    # takes a path that holds no blank, and nothing else
    report = failed(tmp_path, "three_decisions", merges=_merges(
        wait="waits for a person's merge decision: protected path ci.yml is not read "
             "as a manifest (no)"))
    text = by_name(report)["three_decisions"]["text"]
    assert text == ("a fourth stop, by kind: merge (merge.S-9.01@c-1 is not taken: the "
                    "product opened it for protected path ci.yml is not read as a "
                    "manifest (no))"), text
    # the forms refuse the other stops wherever they stand, and an ecosystem
    # the product does not read; they take the leg's comma spec and two
    # entries with the note
    assert not GC._dependency_reason(
        "dependency pypi:setuptools >=61, protected path .github/workflows/ci.yml")
    assert not GC._dependency_reason('dependency pypi:x >=1; delivery.merge = "human"')
    assert not GC._dependency_reason(
        "dependency pypi:x >=1 (merge.S-9.01 was approved for another patch)")
    assert not GC._dependency_reason("dependency ruby:rails >=1.0")
    assert not GC._dependency_reason("protected path ci.yml is not read as a manifest (no)")
    # the manifest form's path holds no blank: a reason for a path with a
    # blank in it is outside the two forms, wherever it is met (ORCH-707)
    assert not GC._dependency_reason(
        "my notes.toml is not read as a manifest (the file moved)")
    assert GC._dependency_reason("dependency pypi:ruff >=0.5,<1")
    assert GC._dependency_reason(
        "dependency pypi:setuptools >=61, pypi:ruff >=0.5,<1 (pinned by hand)")
    # r7-C1-2: the product writes an entry with no spec for an unpinned
    # requirement (`_pypi_entry` takes the rest of a requirement after its
    # name, whitespace removed, and `entry_text` lays one blank after the
    # name; the reason's join in `governed.py::measure` strips that blank,
    # the record's `dependencies` keep it), and the judge reads a packet's
    # lines stripped: the bare name, with nothing behind it as the product
    # writes the reason now, or with the writer's trailing blank, is taken
    assert GC._dependency_reason("dependency pypi:setuptools")
    assert GC._dependency_reason("dependency pypi:setuptools ")
    # co-final-product-158-C2-1: a record written before co-final-product-158
    # holds the reason as the join wrote it then, the writer's blank behind
    # every bare name (each string measured on the base 51ab7404 through
    # the delivery's own function): before a comma behind the first entry
    # and behind the second of three, at the line's end, and beside the
    # note's own blank; the judge's form takes each of these seven as it
    # takes the line the product lays now
    for before in ("dependency pypi:requests , pypi:ruff >=0.5",
                   "dependency pypi:ruff >=0.5, pypi:requests ",
                   "dependency pypi:requests , pypi:flask ",
                   "dependency pypi:requests  (dependencies.toml is absent)",
                   "dependency pypi:ruff , pypi:flask  (dependencies.toml is absent)",
                   "dependency pypi:ruff >=0.5, pypi:requests , pypi:flask ",
                   "dependency pypi:ruff , pypi:flask , pypi:rich  "
                   "(dependencies.toml is absent)"):
        assert GC._dependency_reason(before), before
    # and the judged worlds: the product's own wait line for a lone unpinned
    # requirement (`test_merge_forms_tie` pins it as the product lays it),
    # the script's merge row answering it, is a taken merge; and so are the
    # lines an older record carries
    for wait in ("waits for a person's merge decision: dependency pypi:requests",
                 "waits for a person's merge decision: dependency pypi:requests ",
                 "waits for a person's merge decision: dependency pypi:requests  "
                 "(dependencies.toml is absent)",
                 "waits for a person's merge decision: dependency pypi:requests , pypi:flask "):
        report = ok_report(tmp_path, merges=[{"story": "S-9.01", "wait": wait}])
        assert "1 merge decision(s)" in by_name(report)["three_decisions"]["text"], wait
    # ORCH-707: a whole wait line and, beside it, a cut line no whole line of
    # the same packet is the beginning of: the merge is not taken
    run = world(tmp_path / "cut-line", merges=TWO_MERGES)
    packet = next(run.rglob("merge.S-9.01.md"))
    packet.write_text(packet.read_text(encoding="utf-8") + "\n- " + MERGE_CUT_LINE + "\n",
                      encoding="utf-8")
    report = GC.judge(run)
    text = by_name(report)["three_decisions"]["text"]
    assert text == ("a fourth stop, by kind: merge (merge.S-9.01@c-1 is not taken: its "
                    "packet holds a cut line of reasons that no whole line begins "
                    "with)"), text
    # settled at a terminal, or by another session: fails as the three do
    for settler in ("", "s-clerk"):
        report = failed(tmp_path, "three_decisions", merges=_merges(settler=settler))
        assert "merge.S-9.01@c-1 was not settled by the drive session" in \
            by_name(report)["three_decisions"]["text"]
    # typed by a row that is not the driver's `decide` (a rescue's), or twice
    report = failed(tmp_path, "three_decisions", merges=_merges(row="unblock-merge"))
    text = by_name(report)["three_decisions"]["text"]
    assert "fourth stop, by kind: merge" in text and "not the script's row decide" in text, text
    report = failed(tmp_path, "three_decisions", merges=_merges(typed=2))
    text = by_name(report)["three_decisions"]["text"]
    assert "2 turn(s) of the build phase typed it, not one" in text, text
    # typed as a new session, or into another session than the drive session
    report = failed(tmp_path, "three_decisions", merges=_merges(act="session"))
    assert "not the script's row decide" in by_name(report)["three_decisions"]["text"]
    report = failed(tmp_path, "three_decisions", merges=_merges(into="s-other"))
    assert "not the script's row decide" in by_name(report)["three_decisions"]["text"]
    # r6-2 (1): a merge of the story S-9.01 opened through the store with a
    # bare packet (no wait line), typed once by the driver's row decide
    # between spec and release, approved by the drive session: not taken
    report = failed(tmp_path, "three_decisions", merges=_merges(bare=True))
    assert by_name(report)["three_decisions"]["text"] == (
        "a fourth stop, by kind: merge (merge.S-9.01@c-1 is not taken: its packet "
        "holds no line \"waits for a person's merge decision:\")"), \
        by_name(report)["three_decisions"]["text"]
    # r6-2 (2): the same merge opened as the product opens it, its packet
    # removed afterwards: the product's reasons are gone, not taken
    report = failed(tmp_path, "three_decisions", merges=_merges(packet_gone=True))
    assert by_name(report)["three_decisions"]["text"] == (
        "a fourth stop, by kind: merge (merge.S-9.01@c-1 is not taken: its packet "
        "does not read)"), by_name(report)["three_decisions"]["text"]
    # r6-2 (3): the record approved, but the typed turn's decision chose
    # reject, or is of another kind than merge: no answer of the merge row
    for change in ({"choice": "reject"}, {"kind": "blocked"}):
        report = failed(tmp_path, "three_decisions", merges=_merges(decision=change))
        assert by_name(report)["three_decisions"]["text"] == (
            "a fourth stop, by kind: merge (merge.S-9.01@c-1 is not taken: turn 9 "
            "typed it, not the script's row decide approving it into the drive "
            "session)"), (change, by_name(report)["three_decisions"]["text"])
    # typed before spec or after release: the typed list
    report = failed(tmp_path, "three_decisions", merges=_merges(where="before_spec"))
    assert "typed decisions are brief, merge.S-9.01, spec, merge.S-9.03, release" in \
        by_name(report)["three_decisions"]["text"]
    report = failed(tmp_path, "three_decisions", merges=_merges(where="after_release"))
    assert "typed decisions are brief, spec, merge.S-9.03, release, merge.S-9.01" in \
        by_name(report)["three_decisions"]["text"]
    # a fourth stop of another kind beside taken merges, as before
    report = failed(tmp_path, "three_decisions", merges=TWO_MERGES, plan_decision=True)
    assert by_name(report)["three_decisions"]["text"] == "a fourth stop, by kind: plan"


def test_merge_relaunch(tmp_path):
    """ORCH-653 (3): after a taken merge's `decision.recorded` line the next
    `workflow.launched` line is the drive session's, not a resume, and
    `wave`; the three are held on the lines that remain."""
    report = ok_report(tmp_path, merges=TWO_MERGES)
    assert by_name(report)["driver_resumed"]["text"] == \
        "each decision relaunched the driving session"
    report = failed(tmp_path, "driver_resumed",
                    merges=_merges(launch={"workflow": "verify"}))
    assert by_name(report)["driver_resumed"]["text"] == \
        "expected a launch of wave after merge.S-9.01, got 'verify'"
    report = failed(tmp_path, "driver_resumed", merges=_merges(launch={"resume": True}))
    assert by_name(report)["driver_resumed"]["text"] == \
        "after merge.S-9.01 the launch of 'wave' resumed a session"
    report = failed(tmp_path, "driver_resumed",
                    merges=_merges(launch={"session": "s-other"}))
    assert by_name(report)["driver_resumed"]["text"] == \
        "after merge.S-9.01 a launch of 'wave' outside the driving session"
    report = failed(tmp_path, "driver_resumed", merges=_merges(no_line=True))
    assert by_name(report)["driver_resumed"]["text"] == \
        "no decision.recorded line of merge.S-9.01"
    # r6-2 (4): a taken merge whose decision.recorded line is the event log's
    # last line: no launch stands after it, so no wave was launched again
    report = judged(tmp_path, merges=_merges(last_line=True))
    rows = by_name(report)
    assert rows["three_decisions"]["ok"], rows["three_decisions"]["text"]
    assert not rows["driver_resumed"]["ok"]
    assert rows["driver_resumed"]["text"] == "no launch after merge.S-9.01", \
        rows["driver_resumed"]["text"]
    # a merge that is not taken is held as before: its wave stands where the
    # release's launch is awaited
    report = failed(tmp_path, "driver_resumed", merges=_merges(wait=WAIT_PROTECTED))
    assert by_name(report)["driver_resumed"]["text"] == \
        "expected a launch of release, got 'wave'"
    report = failed(tmp_path, "driver_resumed", merges=_merges(settler="s-clerk"))
    assert by_name(report)["driver_resumed"]["text"] == \
        "expected a launch of release, got 'wave'"


def test_merge_forms_tie(tmp_path):
    """ORCH-653: the judge's two forms of a dependency reason and its reading
    of a merge packet are held to the product's own sentences: a real
    dependency change on a story branch, measured by `governed.measure`,
    whose detail the judge takes (the scaffold's build backend, a manifest's
    rest, both in one line, a note, a line the packet's summary cap cuts)
    and refuses (`delivery.merge = "human"`, a protected path). The world's
    wait lines are these measured lines, word for word."""
    from tests.unit import delivery_fixtures as fx
    from tests.unit import delivery_governed_fixtures as gf
    from vsdd.config import load
    from vsdd.delivery import governed
    from vsdd.state.surveys.packet import open_unit_decision

    ns = fx.deliverable(tmp_path / "delivery")

    def detail(head: str) -> str:
        config = load(ns.root / ".factory" / "factory.toml")
        need = governed.measure(ns.root, config, story=fx.STORY, cycle=fx.CYCLE,
                                tree=ns.tree, base=ns.base, head=head,
                                against="refs/heads/develop", target="develop")
        assert need.detail.startswith(GC.MERGE_WAIT), need
        return need.detail

    def reasons(line: str) -> list:
        return line[len(GC.MERGE_WAIT):].split("; ")

    def head_of() -> str:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ns.tree, check=True,
                              capture_output=True, text=True).stdout.strip()

    approved = gf.dependencies_toml(ns.root, [{"ecosystem": "pypi", "name": "pytest",
                                               "version": "*"}])
    gf.worktree_write(ns.root, "pyproject.toml",
                      '[project]\nname = "tally"\nversion = "0.1.0"\n\n'
                      '[tool.setuptools]\npackages = ["tally"]\n')
    manifest = detail(head_of())
    gf.worktree_write(ns.root, "requirements.txt", "setuptools>=61\n")
    both = detail(head_of())
    _git(ns.tree, "rm", "-q", "pyproject.toml")
    _git(ns.tree, "commit", "-qm", "the manifest's rest taken back")
    alone = head_of()
    dependency = detail(alone)
    # the world's wait lines are the product's, word for word
    assert manifest == WAIT_MANIFEST and dependency == WAIT_DEPENDENCY, (manifest, dependency)
    assert both == WAIT_MANIFEST + "; dependency pypi:setuptools >=61", both
    for line in (manifest, both, dependency):
        assert all(GC._dependency_reason(one) for one in reasons(line)), line
    # ORCH-707: the judge's four ecosystems are the product's own; the spec's
    # comma (the real leg's ruff pin) and two entries in one reason are the
    # product's own measures, and the forms take them
    from vsdd.delivery.dependencies import ECOSYSTEMS as PRODUCT_ECOSYSTEMS

    assert GC.ECOSYSTEMS == PRODUCT_ECOSYSTEMS, GC.ECOSYSTEMS
    gf.worktree_write(ns.root, "requirements.txt", "ruff>=0.5,<1\n")
    comma = detail(head_of())
    assert comma == "waits for a person's merge decision: dependency pypi:ruff >=0.5,<1", \
        comma
    gf.worktree_write(ns.root, "requirements.txt", "setuptools>=61\nruff>=0.5,<1\n")
    two = detail(head_of())
    assert two == ("waits for a person's merge decision: dependency pypi:setuptools "
                   ">=61, pypi:ruff >=0.5,<1"), two
    for line in (comma, two):
        assert all(GC._dependency_reason(one) for one in reasons(line)), line
    # r7-C1-2: the requirement unpinned -- the reason the product's join
    # writes shows the entry as the bare name (the join strips the writer's
    # one trailing blank; the record keeps entry_text whole): alone, before
    # and behind a pinned entry, and every reason taken as the product lays
    # it
    gf.worktree_write(ns.root, "requirements.txt", "requests\n")
    lone = detail(head_of())
    assert lone == ("waits for a person's merge decision: "
                    "dependency pypi:requests"), lone
    gf.worktree_write(ns.root, "requirements.txt", "requests\nruff>=0.5\n")
    before_pinned = detail(head_of())
    assert before_pinned == ("waits for a person's merge decision: "
                             "dependency pypi:requests, pypi:ruff >=0.5"), before_pinned
    gf.worktree_write(ns.root, "requirements.txt", "ruff>=0.5\nrequests\n")
    after_pinned = detail(head_of())
    assert after_pinned == ("waits for a person's merge decision: "
                            "dependency pypi:ruff >=0.5, pypi:requests"), after_pinned
    gf.worktree_write(ns.root, "requirements.txt", "requests\nflask\n")
    unpinned = detail(head_of())
    assert unpinned == ("waits for a person's merge decision: "
                        "dependency pypi:requests, pypi:flask"), unpinned
    for line in (lone, before_pinned, after_pinned, unpinned):
        assert all(GC._dependency_reason(one) for one in reasons(line)), line
    gf.worktree_write(ns.root, "requirements.txt", "setuptools>=61\n")
    # a person's stops are none of the two forms
    from tests.unit._repo import set_keys

    set_keys(ns.root, "delivery", merge="human")
    human = detail(alone)
    set_keys(ns.root, "delivery", merge="auto")
    gf.worktree_write(ns.root, ".github/workflows/ci.yml", "ci: x\n")
    protected = detail(head_of())
    assert human == WAIT_HUMAN and protected == WAIT_PROTECTED, (human, protected)
    for line, stop in ((human, 'delivery.merge = "human"'),
                       (protected, "protected path .github/workflows/ci.yml")):
        assert stop in reasons(line) and not GC._dependency_reason(stop), line
    # the approved list absent: the product's note rides the dependency form
    approved.unlink()
    noted = detail(alone)
    assert noted.startswith(WAIT_DEPENDENCY + " ("), noted
    assert all(GC._dependency_reason(one) for one in reasons(noted)), noted
    # r7-C1-2: the note rides an unpinned entry too; the join strips the
    # writer's blank, so the note's one space follows the bare name
    gf.worktree_write(ns.root, "requirements.txt", "requests\n")
    noted_unpinned = detail(head_of())
    assert noted_unpinned == ("waits for a person's merge decision: protected path "
                              ".github/workflows/ci.yml; dependency pypi:requests "
                              "(dependencies.toml is absent)"), noted_unpinned
    assert GC._dependency_reason(reasons(noted_unpinned)[-1]), noted_unpinned
    gf.worktree_write(ns.root, "requirements.txt", "setuptools>=61\n")
    # the packet the product's own writer lays for a long wait (as the
    # survey's checkpoint hands it the detail): the summary cap cuts the
    # head's line, the review line stands whole, and the judge reads the
    # reasons the product wrote
    _git(ns.tree, "rm", "-q", ".github/workflows/ci.yml")
    gf.worktree_write(ns.root, "requirements.txt", "".join(
        f"package-with-a-long-name-{i}>=1.0\n" for i in range(6)))
    long_line = detail(head_of())
    open_unit_decision(ns.root, cycle=fx.CYCLE, kind="merge", unit=fx.STORY,
                       detail={"summary": long_line, "review": [long_line]})
    packet = (ns.root / ".factory" / "cycles" / fx.CYCLE / "decisions"
              / f"merge.{fx.STORY}.md").read_text(encoding="utf-8")
    assert any(line.startswith(GC.MERGE_WAIT) and line.endswith("…")
               for line in packet.splitlines()), packet
    found, fault = GC._merge_reasons(ns.root, fx.CYCLE, f"merge.{fx.STORY}")
    assert fault == "" and found == reasons(long_line), (found, fault)
    assert all(GC._dependency_reason(one) for one in found), found


def test_dead_turn_pass_over(tmp_path):
    """ORCH-445: a leg whose server error fell on a decision's turn has its
    row played again, and the dead turn is spared everywhere the turns are
    read: the typed list, the drive session and route_done."""
    # a dead turn before the brief decision's turn, as a session and as a
    # reply into the drive session: every check ok, the typed list holds the
    # three decisions, and sessions names the turn
    for fault in ({"before": "decide"}, {"before": "decide", "reply": True}):
        report = ok_report(tmp_path, api_error=fault)
        rows = by_name(report)
        assert rows["three_decisions"]["ok"], json.dumps(rows, indent=1)
        assert "api_error" in rows["sessions"]["text"]
        assert "'decide'" in rows["sessions"]["text"]
    # a dead turn before the release decision's turn: the snapshot stays on
    # the live turn, and route_done reads it
    report = ok_report(tmp_path,
                       api_error={"before": "decide",
                                  "prompt": "/vsdd-factory:decide release approve"})
    assert by_name(report)["route_done"]["ok"], json.dumps(
        by_name(report)["route_done"], indent=1)
    # a dead decide turn with NO later turn of its row and prompt: judged as
    # today -- sessions failed, and the typed list counts the dead decision
    report = failed(tmp_path, "sessions",
                    api_error={"before": "decide",
                               "prompt": "/vsdd-factory:decide spec approve",
                               "lay_prompt": "/vsdd-factory:decide brief approve"})
    assert "exited 1" in by_name(report)["sessions"]["text"]
    rows = by_name(report)
    assert "brief, brief, spec, release" in rows["three_decisions"]["text"]
    # a dead FEATURE turn ran in a session of its own (the rehearsal's dead
    # turn 8 ran in a7c0e84d, a session of the dead turn alone): the pass-over
    # spares it, feature_delta reads the live turn, and sessions names it
    report = ok_report(tmp_path, api_error={"before": "feature"})
    rows = by_name(report)
    assert rows["feature_delta"]["ok"], json.dumps(rows, indent=1)
    assert "turn 10 of row 'feature'" in rows["sessions"]["text"], \
        rows["sessions"]["text"]


def test_config_by_code(tmp_path):
    ok_report(tmp_path)
    report = failed(tmp_path, "config_by_code", foreign_key=True)
    assert "not a key of the four" in by_name(report)["config_by_code"]["text"]
    report = failed(tmp_path, "config_by_code", toolchain_value=True)
    assert "toolchain" in by_name(report)["config_by_code"]["text"]
    report = failed(tmp_path, "config_by_code", key_in_a=True)
    assert "first commit" in by_name(report)["config_by_code"]["text"]
    report = failed(tmp_path, "config_by_code", nothing_changed=True)
    assert "nothing changed" in by_name(report)["config_by_code"]["text"]
    # a key of the four tables the toolchain does not name is a by-hand
    # command, and passes no more (WR-1, branch 3)
    report = failed(tmp_path, "config_by_code", unnamed_key=True)
    assert "not a key the toolchain names" in by_name(report)["config_by_code"]["text"]
    # a factory whose commands.test was dropped does not hold the toolchain's
    # value (WR-4: the value rule has a failing case)
    report = failed(tmp_path, "config_by_code", drop_test=True)
    assert "does not hold the toolchain's value" in \
        by_name(report)["config_by_code"]["text"]
    # a factory whose commands.test is emptied cannot pass: 3.3, commands.test set
    report = failed(tmp_path, "config_by_code", blank_test=True)
    assert "commands.test is not set" in by_name(report)["config_by_code"]["text"]
    # a toolchain naming a key the factory does not hold: the plan is pending
    report = failed(tmp_path, "config_by_code", toolchain_extra=True)
    assert "still plans" in by_name(report)["config_by_code"]["text"]
    # ORCH-555: the world's first commit takes the real init's template --
    # `docs` detected and `source` the catch-all `["**"]` -- and the check
    # follows the product's rule: the catch-all counts as unset for the
    # class `source` alone, so its replacement by code reads as coded.
    report = ok_report(tmp_path, toolchain_source=True)
    assert by_name(report)["config_by_code"]["ok"], \
        by_name(report)["config_by_code"]["text"]
    # the catch-all replaced by a value the toolchain does not name
    report = failed(tmp_path, "config_by_code", catchall_swapped=True)
    assert "is not a key the toolchain names" in \
        by_name(report)["config_by_code"]["text"]
    # the catch-all replaced by a value the toolchain does not hold
    report = failed(tmp_path, "config_by_code", toolchain_source=True,
                    source_retitled=True)
    assert "does not hold the toolchain's value" in \
        by_name(report)["config_by_code"]["text"]
    # a first commit that carried `src/**` detected, changed: as before
    report = failed(tmp_path, "config_by_code", detected_source=True,
                    source_retitled=True)
    assert "paths.source was already set in the first commit" in \
        by_name(report)["config_by_code"]["text"]
    # a detected `docs`, changed: still a person's edit
    report = failed(tmp_path, "config_by_code", docs_edited=True)
    assert "paths.docs was already set in the first commit" in \
        by_name(report)["config_by_code"]["text"]
    # widen-proof-green-r5-C1-1: [flags.approved], the table F-FILL alone
    # writes (config/flags.md `Who writes it`), is a code table: the
    # survey's mirror of the approved toolchain's [flags] reads as coded
    report = ok_report(tmp_path, flags_filled=True)
    assert by_name(report)["config_by_code"]["ok"], \
        by_name(report)["config_by_code"]["text"]
    # a [flags.approved] value that differs from the toolchain's [flags]
    report = failed(tmp_path, "config_by_code", flags_filled=True,
                    flags_diverged=True)
    assert "does not hold the toolchain's value" in \
        by_name(report)["config_by_code"]["text"]
    # widen-proof-green-r5-C1-1 (a): `enabled` is the approval's own
    # decision (F-FILL, `_decide_enabled`), not a value mirrored from the
    # toolchain: a toolchain [flags] naming enabled = true over a mirror
    # holding enabled = false -- the decision declined -- reads as coded
    report = ok_report(tmp_path, flags_filled=True, flags_declined=True)
    assert by_name(report)["config_by_code"]["ok"], \
        by_name(report)["config_by_code"]["text"]
    # widen-proof-green-r5-C1-1 (b, the ruling): [flags] itself is a
    # person's table and no code table, so a key of it factory.toml gains
    # is the person's edit the check fails -- the four tables' sentence
    report = failed(tmp_path, "config_by_code", flags_filled=True,
                    flags_hand=True)
    assert "flags.require is not a key of the four code tables" in \
        by_name(report)["config_by_code"]["text"]
    # widen-proof-green-r5-C1-1 (1): a person's key of [flags] that holds
    # the toolchain's value is the one world where the ruling's judge and
    # the sealed judge disagree: the sealed judge passed it (flags was a
    # code table), the ruling's judge fails it as the person's edit
    report = failed(tmp_path, "config_by_code", flags_filled=True,
                    flags_declined=True, flags_person_enabled=True)
    assert "flags.enabled is not a key of the four code tables" in \
        by_name(report)["config_by_code"]["text"]
    # the catch-all standing, the toolchain naming no source: the world
    # reads as it always did
    report = ok_report(tmp_path)
    assert by_name(report)["config_by_code"]["ok"]


def test_config_by_code_passes_the_key_the_product_sets(tmp_path):
    """(T3, co-final-product-396-C1-2): the judge takes the key the product
    sets by code -- the world J1, a manifest named by the toolchain and
    standing before the application, while the application itself waits
    before a first release: the key is placed as the release's start places
    it once a released cycle stands -- and the judge refuses any other value
    of the key with a text of its own; the plain world passes as today."""
    report = ok_report(tmp_path, manifests_named=True)
    assert by_name(report)["config_by_code"]["ok"], \
        by_name(report)["config_by_code"]["text"]
    # a value of the key the detection does not answer: another file
    report = failed(tmp_path, "config_by_code", manifests_named=True,
                    version_files_other=True)
    assert "release.version_files does not hold the detection's answer" in \
        by_name(report)["config_by_code"]["text"]
    # the plain world, the key never touched: as today
    report = ok_report(tmp_path)
    assert by_name(report)["config_by_code"]["ok"]


def test_config_by_code_refuses_a_persons_first_commit_value(tmp_path):
    """(co-final-product-396-C1-2, the ruled condition's other side): the
    key passes exactly where it was unset in the state branch's first
    commit. A first commit that already holds a person's
    `release.version_files`, replaced by the run with the detection's
    answer, fails with the judge's own text: the forbidden direction of
    (N4), a person's value overwritten."""
    report = failed(tmp_path, "config_by_code", manifests_named=True,
                    version_files_a=True)
    assert "release.version_files was already set in the first commit" in \
        by_name(report)["config_by_code"]["text"]


def test_catch_all_follows_the_product(tmp_path):
    """ORCH-555: the judge's catch-all reading is the product's own, on
    both sides of `exactly when`. Through the product's own planner, a
    toolchain whose `source` is named over a configuration that holds the
    catch-all plans the replacement exactly when the judge reads the
    first-commit value as unset; and over a configuration whose first
    commit carries the detected `src/**`, the product plans no `source`
    line exactly when the judge reads the value as set. The world lays one
    file the toolchain's class classes (`tally/a.py`) before the plan is
    read, so the planner plans the replacement instead of waiting for one
    (ORCH-1550): the missing line is no skip but a failure that prints the
    plan -- its waited sentences among it -- since a skip here hid the
    test on every tree behind a reason that was false. The judge states
    the rule itself (`CATCH_ALL_SOURCE`): it runs from trees with and
    without it. The toolchain is laid before the world's approval and left
    unapplied, so the plan still measures the held values."""
    from vsdd.state import toolchain as TC

    root = _project(Path(tmp_path) / "run",
                    {"toolchain_source": True, "no_apply": True})
    # ORCH-1550: one file the toolchain's glob classes, laid before the
    # plan is read (untracked suffices: the class reads the tree)
    (root / "tally").mkdir()
    (root / "tally" / "a.py").write_text("value = 1\n", encoding="utf-8")
    plan = TC.toolchain_plan(root)
    planned = [line for line in plan.get("lines", [])
               if line.get("key") == "source"]
    # no skip stands here (ORCH-1550): a tree whose product plans no
    # `source` line over this world fails with the plan printed, its
    # waited sentences among it, instead of passing silently
    assert planned, ("the tree's product plans no source line over the "
                     "catch-all world; the plan: "
                     + json.dumps(plan, sort_keys=True, default=str))
    assert planned[0].get("note") == "replaces the catch-all init wrote"
    # the two sides of the biconditional, where the tree has both
    assert planned and GC._unset_in_first_commit(
        "paths.source", GC.CATCH_ALL_SOURCE)
    assert GC.CATCH_ALL_SOURCE == ["**"]
    # every other first-commit value is a person's or the loader's, and the
    # blank template's values are unset on both readings
    assert not GC._unset_in_first_commit("paths.source", ["src/**"])
    assert not GC._unset_in_first_commit("paths.docs",
                                         ["README.md", "CLAUDE.md"])
    assert not GC._unset_in_first_commit("paths.tests", ["tests/**"])
    assert GC._unset_in_first_commit("paths.harness", [])
    assert GC._unset_in_first_commit("paths.ci", GC._MISSING)
    # the other side: over a configuration whose first commit carries the
    # detected `src/**`, the product plans no `source` line (D39: a
    # detected path class is set, never overridden), and the judge reads
    # the same value as set
    detected = _project(Path(tmp_path) / "detected",
                        {"detected_source": True, "toolchain_source": True,
                         "no_apply": True})
    others = TC.toolchain_plan(detected)
    assert not [line for line in others.get("lines", [])
                if line.get("key") == "source"]
    assert not GC._unset_in_first_commit("paths.source", ["src/**"])
    # a toolchain whose own source is the catch-all replaces nothing
    # (r4-C1-2): the value equal, nothing is planned
    again = _project(Path(tmp_path) / "again",
                     {"toolchain_source_catchall": True, "no_apply": True})
    same = TC.toolchain_plan(again)
    assert not [line for line in same.get("lines", [])
                if line.get("key") == "source"]


def test_scaffold_alone(tmp_path):
    ok_report(tmp_path)
    report = failed(tmp_path, "scaffold_alone", two_stories=True)
    assert "2 stories" in by_name(report)["scaffold_alone"]["text"]
    report = failed(tmp_path, "scaffold_alone", feature_story=True)
    assert "implement method" in by_name(report)["scaffold_alone"]["text"]
    report = failed(tmp_path, "scaffold_alone", other_subject=True)
    assert "before the wave" in by_name(report)["scaffold_alone"]["text"]
    # the clean world holds the real record's shape: the scaffold story alone
    # before the first wave's first recorded step, a later wave's story after
    # it, and the wave's step one of its reviews (ORCH-494)
    report = judged(tmp_path)
    row = by_name(report)["scaffold_alone"]
    assert row["ok"] and "ran alone before the first wave's first step" in row["text"], \
        row["text"]
    # no story step before the gate cannot measure (5.1; WR-4)
    row = by_name(not_measurable(tmp_path, "scaffold_alone",
                                 no_story_steps=True))["scaffold_alone"]
    assert "no step.recorded line of story" in row["text"]
    # no story file cannot measure (5.1; WR-4)
    row = by_name(not_measurable(tmp_path, "scaffold_alone",
                                 no_story_file=True))["scaffold_alone"]
    assert "no story file" in row["text"]
    # no step of the first wave cannot measure (5.1; WR-4)
    row = by_name(not_measurable(tmp_path, "scaffold_alone",
                                 no_wave_step=True))["scaffold_alone"]
    assert "no step of the first wave" in row["text"]


#: The real record's shapes (the third greenfield rehearsal, kept), reduced
#: to what the check scaffold_alone reads: the `step.recorded` lines of
#: workflow story and wave from the first wave's first story step to the
#: second wave's first story step, and the plan closure's `waves` mapping.
#: Every session, agent and run id is a made-up value of the same shape; no
#: line carries an absolute path, a session transcript, a prompt or a record
#: of the platform; no id is a real session's, agent's or run's.
REAL_WAVES = {"W-01": ["S-0.01"], "W-02": ["S-0.02"]}
REAL_RECORD_STEPS = [
    {"type": "step.recorded", "workflow": "story", "subject": "S-0.01",
     "name": "implement", "agent_id": "ag-imp-1", "session_id": "s-keep-1"},
    {"type": "step.recorded", "workflow": "story", "subject": "S-0.01",
     "name": "review-adversary-l1-p1", "agent_id": "ag-rev-1",
     "session_id": "s-keep-1"},
    {"type": "step.recorded", "workflow": "wave", "subject": "W-01",
     "name": "review-adversary-l1-p1", "agent_id": "ag-rev-1",
     "session_id": "s-keep-1"},
    {"type": "step.recorded", "workflow": "story", "subject": "S-0.02",
     "name": "implement", "agent_id": "ag-imp-2", "session_id": "s-keep-1"},
]


def test_scaffold_alone_real_record(tmp_path):
    """ORCH-494 on the real record's shapes: a real wave's first recorded
    step is one of its reviews (`review-adversary-l1-p1`, subject W-01) and
    no real wave writes an integration-r<k> line -- the check answers ok
    where the sealed walk read `a story step of S-0.02 ran before the wave`."""
    run = world(tmp_path / "realshapes")
    root = run / "project"
    from vsdd.events import EventLog
    from vsdd.state.cycles import closure_update

    closure_update(root, "c-1", "plan", "", lambda rec, _w=REAL_WAVES:
                   rec.update({"waves": _w}))
    story = root / ".factory" / "stories" / "E-0" / "S-0.01.md"
    story.parent.mkdir(parents=True, exist_ok=True)
    story.write_text("\n".join(_STORY_LINES)
                     .replace("id: S-9.01", "id: S-0.01"), encoding="utf-8")
    events = root / ".factory" / "local" / "events"
    for path in events.glob("*.jsonl"):
        path.unlink()
    log = EventLog(events, "s-keep-1")
    for line in REAL_RECORD_STEPS:
        one = dict(line)
        log.log(one.pop("type"), **one)
    report = GC.judge(run)
    row = by_name(report)["scaffold_alone"]
    assert row["ok"], json.dumps(row, indent=1)
    assert "S-0.01 ran alone" in row["text"], row["text"]
    # a record that holds no step of the first wave at all -- the scaffold
    # story's steps, then none of the wave -- stays not measurable, its
    # sentence saying what was looked for
    for path in events.glob("*.jsonl"):
        path.unlink()
    log = EventLog(events, "s-keep-1")
    for line in REAL_RECORD_STEPS:
        if line.get("workflow") == "wave" or line.get("subject") == "S-0.02":
            continue
        one = dict(line)
        log.log(one.pop("type"), **one)
    report = GC.judge(run)
    row = by_name(report)["scaffold_alone"]
    assert not row["ok"] and "no step of the first wave" in row["text"], row["text"]


def test_driver_resumed(tmp_path):
    ok_report(tmp_path)
    report = failed(tmp_path, "driver_resumed", launch_session="s-x")
    assert "outside the driving session" in by_name(report)["driver_resumed"]["text"]
    report = failed(tmp_path, "driver_resumed", no_launch_after=True)
    assert "no launch after a decision" in by_name(report)["driver_resumed"]["text"]
    report = failed(tmp_path, "driver_resumed", wrong_workflow="plan")
    assert "expected a launch of spec" in by_name(report)["driver_resumed"]["text"]
    report = failed(tmp_path, "driver_resumed", wrong_workflow="")
    assert "got ''" in by_name(report)["driver_resumed"]["text"]
    # a launch that resumed cannot pass: the decisions are typed, not resumed (WR-4)
    report = failed(tmp_path, "driver_resumed", resumed=True)
    assert "resumed" in by_name(report)["driver_resumed"]["text"]
    # a launch before the first decision is no one's await (WR-8)
    ok_report(tmp_path, early_launch=True)


def test_route_done(tmp_path):
    ok_report(tmp_path)
    report = failed(tmp_path, "route_done", route_workflow=True)
    assert "workflow" in by_name(report)["route_done"]["text"]
    report = failed(tmp_path, "route_done", cycle_open=True)
    assert "still open" in by_name(report)["route_done"]["text"]
    report = failed(tmp_path, "route_done", driver_on=True)
    assert "'on'" in by_name(report)["route_done"]["text"]
    # a status with no next cannot measure (5.1; WR-4)
    row = by_name(not_measurable(tmp_path, "route_done",
                                 status_no_next=True))["route_done"]
    assert "a status with no next" in row["text"]
    # ORCH-502-judge: a delivered feature types a second `release` decision
    # of its own in the phase `feature` -- into the driver's own drive of
    # that phase, the real shape the clean world's tail holds (ORCH-643); the
    # proof means the product cycle's, and route_done reads the build phase's
    # turn, whose snapshot reads done, whatever the feature phase's turn
    # carries: under `feature_release` its snapshot reads a route not done
    report = ok_report(tmp_path, feature_release=True)
    row = by_name(report)["route_done"]
    assert row["ok"] and "the route is done" in row["text"], row["text"]
    # a record whose turn rows carry no phase -- none is known -- reads as
    # today: the newest release turn's snapshot, which on the clean world is
    # the build phase's
    run = world(tmp_path / "nophase")
    record = RC.read(run)
    for turn in record["turns"]:
        if isinstance(turn, dict):
            turn.pop("phase", None)
    (run / "proof.json").write_text(json.dumps(record), encoding="utf-8")
    report = GC.judge(run)
    row = by_name(report)["route_done"]
    assert row["ok"] and "the route is done" in row["text"], row["text"]


def test_feature_delta(tmp_path):
    ok_report(tmp_path)
    ok_report(tmp_path, baseline="v0.1.0")
    report = failed(tmp_path, "feature_delta", no_tag=True)
    assert "does not resolve" in by_name(report)["feature_delta"]["text"]
    report = failed(tmp_path, "feature_delta", tag_format=True, baseline="v0.1.0")
    assert "neither" in by_name(report)["feature_delta"]["text"]
    report = failed(tmp_path, "feature_delta", no_baseline=True)
    assert "no baseline" in by_name(report)["feature_delta"]["text"]
    report = failed(tmp_path, "feature_delta", route_standard=True)
    assert "route" in by_name(report)["feature_delta"]["text"]
    report = failed(tmp_path, "feature_delta", no_feature=True)
    assert "no feature cycle" in by_name(report)["feature_delta"]["text"]
    # the delta opened after the close, never before it (WR-4)
    report = failed(tmp_path, "feature_delta", early_feature=True)
    assert "opened before the product cycle closed" in \
        by_name(report)["feature_delta"]["text"]
    # the feature launch in its own phase's session (WR-4)
    report = failed(tmp_path, "feature_delta", no_feature_launch=True)
    assert "no launch of feature" in by_name(report)["feature_delta"]["text"]


def test_prompts(tmp_path):
    report = ok_report(tmp_path)
    assert by_name(report)["prompts_wave"]["ok"]
    assert report["figures"]["prompts"] == {"count": 0, "other": 0, "by_class": []}
    report = judged(tmp_path, denial=7)
    assert report["figures"]["prompts"]["count"] == 1
    # the denial arrives in the platform's real keys (r2-C2-2): the command
    # is read and classed, not a '?' tool refusal
    rows = {(row["class"], row["form"]): row
            for row in report["figures"]["prompts"]["by_class"]}
    assert rows[GC.CLASS_READ, "ls"]["count"] == 1, rows
    report = judged(tmp_path, refused={"attempts": [7]})
    figure = report["figures"]["prompts"]
    assert figure["count"] == 1, figure
    report = judged(tmp_path, refused={"attempts": [7, 8]})
    assert report["figures"]["prompts"]["count"] == 1, report["figures"]["prompts"]
    # ORCH-495: a session that spans three turns holds its subagent records
    # whole in every attempt folder -- the refusal is one, and the rows by
    # class are built from the counted refusals themselves, so their sum is
    # the count and the sentence prints the true rows
    report = judged(tmp_path, refused={"attempts": [7, 8]}, max_prompts=99)
    figure = report["figures"]["prompts"]
    assert figure["count"] == 1, figure
    assert sum(row["count"] for row in figure["by_class"]) == figure["count"], figure
    report = judged(tmp_path, refused={"attempts": [7, 8, 9]}, max_prompts=99)
    figure = report["figures"]["prompts"]
    assert figure["count"] == 1, figure
    assert sum(row["count"] for row in figure["by_class"]) == figure["count"], figure
    row = by_name(report)["prompts_wave"]
    assert "a read program 1" in row["text"], row["text"]
    assert "a read program 3" not in row["text"], row["text"]
    report = ok_report(tmp_path, refused={"attempts": [7], "source": "hook"})
    assert report["figures"]["prompts"]["count"] == 0
    report = ok_report(tmp_path, refused={"attempts": [7], "agent": "a-spec"})
    figure = report["figures"]["prompts"]
    assert figure["count"] == 0 and figure["other"] == 1, figure
    row = by_name(not_measurable(tmp_path, "prompts_wave", no_transcript=[7]))["prompts_wave"]
    assert "no transcript" in row["text"]
    row = by_name(not_measurable(tmp_path, "prompts_wave", tools_set=True))["prompts_wave"]
    assert "allowedTools" in row["text"]
    # the ceiling the user set: 1 passes with the count 1, and the limit is stored
    report = GC.judge(world(tmp_path, denial=7), max_prompts=1)
    assert by_name(report)["prompts_wave"]["ok"]
    assert report["limits"]["max_prompts"] == 1
    report = failed(tmp_path, "prompts_wave", denial=7)
    assert "above the ceiling" in by_name(report)["prompts_wave"]["text"]
    # two sessions launching wave cannot measure (5.1, D5; WR-4)
    row = by_name(not_measurable(tmp_path, "prompts_wave",
                                 two_wave_sessions=True))["prompts_wave"]
    assert "2 session(s) launched wave" in row["text"]
    # a result without its permission_denials list cannot measure (5.1; WR-4)
    row = by_name(not_measurable(tmp_path, "prompts_wave",
                                 no_denials_field=7))["prompts_wave"]
    assert "no permission_denials list" in row["text"]


def test_prompts_by_class(tmp_path):
    """ORCH-441: every counted refusal is classified into the classes of the
    rehearsal's reading, and a refusal of a command a method names fails the
    check at any ceiling."""
    run = world(tmp_path / "classed")
    project = run / "project"
    cases = [
        {"agent": "a-more", "command": f"cd {project} && make 2>&1 | tee log"},
        {"agent": "a-git", "command": f"cd {project} && git add ."},
        {"agent": "a-push", "command": "git push origin main"},
        {"agent": "a-rm", "command": "rm -rf build"},
        {"agent": "a-py", "command": "python -c 'print(1)'"},
        {"agent": "a-ls", "command": "ls -la"},
        {"agent": "a-write", "tool": "Write"},
        {"agent": "a-curl", "command": "curl -sS https://example.invalid"},
    ]
    for index, case in enumerate(cases):
        _write_refusal(run, f"tu-{index}", case)
    figure = GC.judge(run)["figures"]["prompts"]
    assert figure["count"] == 8 and figure["other"] == 0, figure
    rows = {(row["class"], row["form"]): row for row in figure["by_class"]}
    assert rows[GC.CLASS_MORE_AROUND, "make"]["count"] == 1
    assert rows[GC.CLASS_MORE_AROUND, "make"]["method_named"] is False
    assert rows[GC.CLASS_GIT_SHAPE, "git add"]["form"] == "git add"
    assert rows[GC.CLASS_GIT_VERB, "git push"]["form"] == "git push"
    assert rows[GC.CLASS_FILE_MOVE, "rm"]["form"] == "rm"
    assert rows[GC.CLASS_INTERPRETER, "python"]["method_named"] is False
    assert rows[GC.CLASS_READ, "ls"]["form"] == "ls"
    assert rows[GC.CLASS_TOOL, "Write (the platform's permission)"]["tool"] == "Write"
    assert rows[GC.CLASS_OTHER, "curl"]["method_named"] is False
    assert sum(row["count"] for row in figure["by_class"]) == figure["count"]
    # every row names its agent's type where the attempt records it
    assert all(row["agent"] == "unknown" for row in figure["by_class"])

    # the forms the methods name: the command sentence, the git sentence and
    # the plugin's own tool, each flagged whatever class the shape falls in
    run_named = world(tmp_path / "named")
    project = run_named / "project"
    named = [
        {"agent": "a-make", "command": f"cd {project} && make"},
        {"agent": "a-log", "command": f"git -C {project} log -1 --format=%H"},
        {"agent": "a-vsdd", "command": f"vsdd -C {project} status"},
        {"agent": "a-filter",
         "command": f"cd {project} && python -m pytest -q 2>&1 | tail -n 20"},
    ]
    for index, case in enumerate(named):
        _write_refusal(run_named, f"tu-{index}", case)
    figure = GC.judge(run_named)["figures"]["prompts"]
    assert figure["count"] == 4, figure
    rows = {(row["class"], row["form"]): row for row in figure["by_class"]}
    assert rows[GC.CLASS_OTHER, "make"]["method_named"] is True
    assert rows[GC.CLASS_OTHER, "git log"]["method_named"] is True
    assert rows[GC.CLASS_OTHER, "vsdd"]["method_named"] is True
    assert rows[GC.CLASS_INTERPRETER, "python"]["method_named"] is True

    # the second limit at any ceiling: the failing result names the form
    report = GC.judge(run_named)
    row = by_name(report)["prompts_wave"]
    assert not row["ok"] and "a method names" in row["text"], row["text"]
    for form in ("make", "git log", "vsdd", "python"):
        assert form in row["text"], row["text"]
    report = GC.judge(run_named, max_prompts=99)
    assert not by_name(report)["prompts_wave"]["ok"]
    # the ceiling alone: the failing sentence reads by class
    stray = [{"agent": "a-ls", "command": "ls -la"}]
    run_stray = world(tmp_path / "stray")
    for index, case in enumerate(stray):
        _write_refusal(run_stray, f"tu-{index}", case)
    report = GC.judge(run_stray)
    row = by_name(report)["prompts_wave"]
    assert not row["ok"] and "above the ceiling of 0 given" in row["text"]
    assert "a read program 1" in row["text"]
    report = GC.judge(run_stray, max_prompts=1)
    row = by_name(report)["prompts_wave"]
    assert row["ok"] and "none of a command a method names" in row["text"]
    assert "a read program 1" in row["text"]
    # a multi-session leg reads by class under each session id
    report = judged(tmp_path, refusals=stray, two_wave_sessions=True)
    figure = report["figures"]["prompts"]
    assert "2 session(s) launched wave" in figure["error"]
    assert set(figure["by_class"]) == {DRIVE, FEATURE}

    # the main session's denials arrive in the platform's real keys
    # (tool_name, tool_input.command, r2 ORCH-441): a refusal of the plugin's
    # own tool is method-named at any ceiling, and a read program is classed
    project = tmp_path / "real" / "run" / "project"
    report = GC.judge(world(tmp_path / "real", real_denial={
        "attempt": 7, "command": f"vsdd -C {project} status"}), max_prompts=99)
    row = by_name(report)["prompts_wave"]
    assert not row["ok"] and "a method names" in row["text"], row["text"]
    assert "vsdd" in row["text"], row["text"]
    report = GC.judge(world(tmp_path / "real-ls", real_denial={
        "attempt": 7, "command": "ls -la"}), max_prompts=99)
    figure = report["figures"]["prompts"]
    assert figure["count"] == 1, figure
    rows = {(row["class"], row["form"]): row for row in figure["by_class"]}
    assert rows[GC.CLASS_READ, "ls"]["count"] == 1
    assert by_name(report)["prompts_wave"]["ok"]

    # the story agents work in the project's worktrees: the cd target of the
    # command sentence is the project or any of its worktrees, quoted or not
    # (ORCH-441)
    run_wt = world(tmp_path / "wt")
    project = run_wt / "project"
    wt_cases = [
        {"agent": "a-wt",
         "command": f"cd {project}/.worktrees/S-9.01 && python -m pytest -q"},
        {"agent": "a-wt-tail",
         "command": f"cd {project}/.worktrees/S-9.01 && python -m pytest -q "
                    "2>&1 | tail -n 5"},
        {"agent": "a-quote", "command": f"cd '{project}' && make"},
    ]
    for index, case in enumerate(wt_cases):
        _write_refusal(run_wt, f"tu-{index}", case)
    report = GC.judge(run_wt, max_prompts=99)
    row = by_name(report)["prompts_wave"]
    assert not row["ok"] and "a method names" in row["text"], row["text"]
    assert "python" in row["text"] and "make" in row["text"], row["text"]

    # a worktree of the project the worktree list names, outside
    # .worktrees/: its cd target is accepted too (r2-C2-2), read from
    # `git -C <project> worktree list --porcelain`
    run_where = world(tmp_path / "where")
    project = run_where / "project"
    elsewhere = tmp_path / "elsewhere"
    subprocess.run(["git", "-C", str(project), "worktree", "add", str(elsewhere)],
                   check=True, capture_output=True, text=True)
    _write_refusal(run_where, "tu-else",
                   {"agent": "a-else", "command": f"cd {elsewhere} && make"})
    report = GC.judge(run_where, max_prompts=99)
    row = by_name(report)["prompts_wave"]
    assert not row["ok"] and "a method names" in row["text"], row["text"]
    assert "make" in row["text"], row["text"]

    # the by-class sentence names the classes in CLASS_ORDER's order
    # (r2-C2-2): the trio below separates CLASS_ORDER's order from both
    # alphabetical readings of the class names -- the order `_class_rows`
    # sorts its rows in and its reverse -- so the test fails also when the
    # CLASS_ORDER lookup itself is lost to either of them
    run_order = world(tmp_path / "ordered")
    _write_refusal(run_order, "tu-order-git",
                   {"agent": "a-gitshape", "command": "cd build && git status"})
    _write_refusal(run_order, "tu-order-rm",
                   {"agent": "a-rm", "command": "rm -rf build"})
    _write_refusal(run_order, "tu-order-ls",
                   {"agent": "a-ls", "command": "ls -la"})
    report = GC.judge(run_order, max_prompts=99)
    row = by_name(report)["prompts_wave"]
    assert row["ok"], row["text"]
    assert "git after cd or two verbs in one 1, " \
        "a plain file move (rm, mkdir, mv, cp) 1, a read program 1" \
        in row["text"], row["text"]

    # the rule's code is read from the platform's `reasonCode` (ORCH-441)
    run_code = world(tmp_path / "coded")
    _write_refusal(run_code, "tu-coded", {"agent": "a-read", "tool": "Read",
                                          "code": "workingDir"})
    figure = GC.judge(run_code)["figures"]["prompts"]
    rows = {(row["class"], row["form"]): row for row in figure["by_class"]}
    assert rows[GC.CLASS_TOOL, "Read (workingDir)"]["count"] == 1

    # two rows of one class read that class once, with the sum (ORCH-441)
    run_sum = world(tmp_path / "summed")
    _write_refusal(run_sum, "tu-sum-1", {"agent": "a-ls-1", "command": "ls -la"})
    _write_refusal(run_sum, "tu-sum-2", {"agent": "a-ls-2", "command": "cat notes.md"})
    report = GC.judge(run_sum, max_prompts=5)
    row = by_name(report)["prompts_wave"]
    assert row["ok"] and "a read program 2" in row["text"], row["text"]
    assert "a read program 1" not in row["text"]


def test_worktree_paths_hold_the_callers_git_dir(tmp_path, monkeypatch):
    """ORCH-1104, part (1): the judge's own `git worktree list` child runs
    through `_git_child`, with the caller's repository-choosing git
    variables dropped. With GIT_DIR naming another repository, set after
    the world is built in the child's own environment, a command whose `cd`
    names a worktree of the project is still a command a method names."""
    run = world(tmp_path / "gitdir")
    project = run / "project"
    elsewhere = tmp_path / "elsewhere"
    subprocess.run(
        ["git", "-C", str(project), "worktree", "add", str(elsewhere)],
        check=True, capture_output=True, text=True)
    stranger = tmp_path / "stranger"
    subprocess.run(["git", "init", "-q", "-b", "main", str(stranger)],
                   check=True, capture_output=True, text=True)
    # after the world is built, in the child's own environment: the caller's
    # GIT_DIR must not choose the repository the judge's child reads
    monkeypatch.setenv("GIT_DIR", str(stranger / ".git"))
    _write_refusal(run, "tu-stranger",
                   {"agent": "a-else", "command": f"cd {elsewhere} && make"})
    report = GC.judge(run, max_prompts=99)
    row = by_name(report)["prompts_wave"]
    assert not row["ok"] and "a method names" in row["text"], row["text"]


def test_worktree_list_past_its_bound_is_not_measurable(tmp_path, monkeypatch):
    """co-final-product-255-C1-1: the judge's `git worktree list` child that
    runs past its bound is raised, not answered with the empty set --
    run_checks reads prompts_wave not measurable with the child named, as
    the base's uncaught `TimeoutExpired` answered before ORCH-1104 part (1)
    (ORCH-838: a child past its bound never passes a check it cannot
    measure)."""
    run = world(tmp_path / "bound")
    project = run / "project"
    elsewhere = tmp_path / "elsewhere"
    subprocess.run(
        ["git", "-C", str(project), "worktree", "add", str(elsewhere)],
        check=True, capture_output=True, text=True)
    import os
    import shutil

    bindir = tmp_path / "bin"
    bindir.mkdir()
    real_git = shutil.which("git")  # read before the PATH is led
    standin = bindir / "git"
    standin.write_text("#!/bin/sh\n"
                       "case \"$*\" in\n"
                       "*\" worktree list \"*)\n"
                       "  exec /bin/sleep 10\n"
                       "  ;;\n"
                       "esac\n"
                       f'exec {real_git} "$@"\n')
    standin.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bindir}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setattr(GC, "GIT_BOUND_SECONDS", 2)
    _write_refusal(run, "tu-slow",
                   {"agent": "a-else", "command": f"cd {elsewhere} && make"})
    report = GC.judge(run, max_prompts=99)
    row = by_name(report)["prompts_wave"]
    assert not row["ok"], row["text"]
    assert row["text"].startswith("not measurable"), row["text"]
    assert "worktree list" in row["text"], row["text"]


def test_worktree_paths_answer_none_where_git_answers_none(tmp_path, monkeypatch):
    """co-final-product-255-C2-1: the two exits of `_worktree_paths` that
    answer the empty set are held by a test -- a project that is no
    repository (the child exits otherwise than answered) and a machine
    with no git on it (the child does not run). The docstring and the
    ruling (V2)(1) keep both at the empty set, as before."""
    plain = tmp_path / "plain"
    plain.mkdir()
    GC._worktree_paths.cache_clear()
    assert GC._worktree_paths(str(plain)) == frozenset()
    run = world(tmp_path / "nogit")
    empty = tmp_path / "no-bin"
    empty.mkdir()
    monkeypatch.setenv("PATH", str(empty))
    GC._worktree_paths.cache_clear()
    assert GC._worktree_paths(str(run / "project")) == frozenset()


def test_worktree_paths_hold_the_callers_git_common_dir(tmp_path, monkeypatch):
    """The GIT_DIR test's world with GIT_COMMON_DIR in its place
    (co-final-product-255's report, ruling (J-b)): the child of
    `_git_child` drops that variable of the caller's too, so a command
    whose `cd` names a worktree of the project is still a command a method
    names with a stranger's common directory set."""
    run = world(tmp_path / "commondir")
    project = run / "project"
    elsewhere = tmp_path / "elsewhere"
    subprocess.run(
        ["git", "-C", str(project), "worktree", "add", str(elsewhere)],
        check=True, capture_output=True, text=True)
    stranger = tmp_path / "stranger"
    subprocess.run(["git", "init", "-q", "-b", "main", str(stranger)],
                   check=True, capture_output=True, text=True)
    monkeypatch.setenv("GIT_COMMON_DIR", str(stranger / ".git"))
    _write_refusal(run, "tu-common",
                   {"agent": "a-else", "command": f"cd {elsewhere} && make"})
    report = GC.judge(run, max_prompts=99)
    row = by_name(report)["prompts_wave"]
    assert not row["ok"] and "a method names" in row["text"], row["text"]


def test_worktree_list_reads_a_path_that_is_no_utf8(tmp_path):
    """ORCH-1549, ratified as built by (J-b): the worktree list is read as
    bytes and decoded with replacement, so a worktree whose path holds a
    byte that is no UTF-8 is known beside the clean ones and the listing
    never empties -- the command sentence in the clean worktree stays a
    command a method names, where the sealed judge's reader caught the
    decode and answered no worktree of the project at all.

    ORCH-1963: a file system that refuses a name that is no UTF-8 can
    hold no such worktree (the hosted macOS legs: git's child ends with
    `Illegal byte sequence`); there, and only there, the test is skipped
    and says so, and the reader's decoding is held on every platform by
    the test that follows. Every other failure of git's child, and that
    one on any other platform, fails the test as before."""
    import os
    import sys

    run = world(tmp_path / "nonutf8")
    project = run / "project"
    clean = tmp_path / "elsewhere"
    subprocess.run(["git", "-C", str(project), "worktree", "add", str(clean)],
                   check=True, capture_output=True)
    odd = os.fsencode(str(tmp_path / "odd")) + b"\xff"
    # git's child is the folder's only maker: the in-process wrappers of
    # the suite refuse a name that is no UTF-8 (tests/conftest.py), a
    # subprocess does not
    made = subprocess.run(["git", "-C", str(project), "worktree", "add",
                           os.fsdecode(odd)], check=False, capture_output=True)
    if (made.returncode != 0 and sys.platform == "darwin"
            and b"Illegal byte sequence" in made.stderr):
        pytest.skip("this file system refuses a name that is no UTF-8 "
                    "(git's child: Illegal byte sequence), so no worktree "
                    "of such a name can stand here (ORCH-1963)")
    made.check_returncode()  # every other failure fails the test, as before
    marked_odd = odd.decode("utf-8", "replace")
    listed = GC._worktree_paths(str(project))
    assert os.path.normpath(str(clean)) in listed
    assert os.path.normpath(marked_odd) in listed
    _write_refusal(run, "tu-nonutf8",
                   {"agent": "a-else", "command": f"cd {clean} && make"})
    report = GC.judge(run, max_prompts=99)
    row = by_name(report)["prompts_wave"]
    assert not row["ok"] and "a method names" in row["text"], row["text"]
    assert "make" in row["text"], row["text"]


def test_worktree_list_decodes_a_listing_that_is_no_utf8(tmp_path, monkeypatch):
    """ORCH-1963, the half of the test above that needs no file system:
    git's porcelain listing is handed to the reader in bytes by a stand-in
    git (the bound test's form: a script first on the PATH, every other
    call handed to the real git), with the project's own line, one clean
    path and one path whose last byte is no UTF-8. The reader names all
    three, the odd one with a replacement character in the byte's place:
    the listing never empties (ORCH-1549)."""
    import os
    import shutil

    project = tmp_path / "project"
    project.mkdir()
    clean = tmp_path / "elsewhere"
    odd = os.fsencode(str(tmp_path / "odd")) + b"\xff"
    entry = b"\nHEAD " + b"0" * 40 + b"\nbranch refs/heads/"
    listing = tmp_path / "listing"
    listing.write_bytes(
        b"worktree " + os.fsencode(str(project)) + entry + b"main\n\n"
        + b"worktree " + os.fsencode(str(clean)) + entry + b"elsewhere\n\n"
        + b"worktree " + odd + entry + b"odd\n\n")
    bindir = tmp_path / "bin"
    bindir.mkdir()
    real_git = shutil.which("git")  # read before the PATH is led
    standin = bindir / "git"
    standin.write_text("#!/bin/sh\n"
                       "case \"$*\" in\n"
                       "*\" worktree list \"*)\n"
                       f"  exec /bin/cat '{listing}'\n"
                       "  ;;\n"
                       "esac\n"
                       f'exec {real_git} "$@"\n')
    standin.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bindir}{os.pathsep}{os.environ['PATH']}")
    GC._worktree_paths.cache_clear()
    listed = GC._worktree_paths(str(project))
    marked_odd = odd.decode("utf-8", "replace")
    assert marked_odd.endswith("odd\ufffd"), marked_odd
    assert listed == frozenset(
        os.path.normpath(one)
        for one in (str(project), str(clean), marked_odd)), listed


def test_judging_lays_no_platform_into_the_run(tmp_path, monkeypatch):
    """ORCH-1548: the greenfield judge collects read-only
    (`PB.collect(run_dir, copy=False)`, as the brownfield judge does), so
    the run folder's entries -- files and folders alike -- are equal
    before and after a judging but for proof-green.json and the
    docstring's one-write sentence holds. Every attempt of the world
    lacks its platform folder here; the session's own folder stands under
    a stand-in home, read where it lies."""
    import shutil

    run = world(tmp_path / "readonly")
    home_projects = tmp_path / "home" / "projects" / "legs"
    for attempt_dir in sorted(run.glob("attempt-*")):
        # the world's platform folders hold only empty directories: one
        # record apiece, so a copy the judging makes is visible in the run
        # folder's entries at all
        (attempt_dir / "platform" / "workflows" / "kept.jsonl").write_text(
            json.dumps({"kept": attempt_dir.name}) + "\n", encoding="utf-8")
        laid = json.loads(
            (attempt_dir / "result.json").read_text(encoding="utf-8"))
        folder = home_projects / str(laid.get("session_id", "s-x"))
        folder.parent.mkdir(parents=True, exist_ok=True)
        # an id the run resumed lays in two attempts: the session folder
        # one, its platform contents merged, as the copy would have merged
        shutil.copytree(attempt_dir / "platform", folder, dirs_exist_ok=True)
        shutil.rmtree(attempt_dir / "platform")
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "home"))
    before = sorted(one.relative_to(run).as_posix() for one in run.rglob("*"))
    GC.judge(run)
    after = sorted(one.relative_to(run).as_posix() for one in run.rglob("*"))
    assert [one for one in after if one != "proof-green.json"] == before


def _move_platforms_to_home(run: Path, home: Path) -> None:
    """Every attempt's platform folder moved into the session's own folder
    under a stand-in home, the laying test's move (ORCH-1548): the
    session's own folder then holds the attempts' merged records, and no
    attempt's platform folder stands, so the collection reads where it
    lies and the walk of ORCH-1715 has something to walk."""
    import shutil

    home_projects = home / "projects" / "legs"
    for attempt_dir in sorted(run.glob("attempt-*")):
        (attempt_dir / "platform" / "workflows" / "kept.jsonl").write_text(
            json.dumps({"kept": attempt_dir.name}) + "\n", encoding="utf-8")
        laid = json.loads(
            (attempt_dir / "result.json").read_text(encoding="utf-8"))
        folder = home_projects / str(laid.get("session_id", "s-x"))
        folder.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(attempt_dir / "platform", folder, dirs_exist_ok=True)
        shutil.rmtree(attempt_dir / "platform")


def _session_id_of(run: Path, n: int) -> str:
    """The session id the world recorded for attempt `n`."""
    return json.loads(
        (run / f"attempt-{n}" / "result.json").read_text(encoding="utf-8")
    )["session_id"]


def _lowest_attempt_of_session(run: Path, session_id: str) -> int:
    """The least number of the run's attempts whose recorded session id is
    the one named: the walk refuses at the first attempt that holds a
    refusal, and the bare sentence says that attempt's number."""
    numbers = []
    for one in run.glob("attempt-*"):
        if _session_id_of(run, int(one.name[len("attempt-"):])) == session_id:
            numbers.append(int(one.name[len("attempt-"):]))
    return min(numbers)


def _lay_session_fault(folder: Path, fault: str) -> Path | None:
    """One fault of the report's grid, laid on a session folder the
    collection reads where it lies: a transcript of mode 000, a subagents
    or workflows folder of mode 000, the session folder itself of mode
    000, and a subagents or workflows folder that is a link to a folder
    beside it. The path whose mode the laying changed is returned, so
    that the caller puts the mode back in a `finally`."""
    import os
    import shutil

    if fault == "unreadable-transcript":
        victim = folder / "subagents" / "agent-a-story.jsonl"
        os.chmod(victim, 0o000)
        return victim
    if fault == "unlistable-subagents":
        os.chmod(folder / "subagents", 0o000)
        return folder / "subagents"
    if fault == "unlistable-session-folder":
        os.chmod(folder, 0o000)
        return folder
    if fault == "subagents-a-linked-folder":
        shutil.move(str(folder / "subagents"), str(folder / "subagents-real"))
        (folder / "subagents").symlink_to("subagents-real")
        return None
    if fault == "workflows-a-linked-folder":
        shutil.move(str(folder / "workflows"), str(folder / "workflows-real"))
        (folder / "workflows").symlink_to("workflows-real")
        return None
    raise AssertionError(f"no such fault: {fault}")


#: The report's six plays where the sealed judge's `ok` moved from false
#: to true while the run's own records say not ok (ORCH-1715): the world's
#: faults, the fault laid on a session folder of attempt 7's id, and the
#: entry the bare sentence names, word for word.
REFUSAL_WORLDS = [
    pytest.param(
        {"refused": {"attempts": [7]}}, "unreadable-transcript",
        "unreadable 'subagents/agent-a-story.jsonl'",
        marks=pytest.mark.skipif(
            os.geteuid() == 0,
            reason="the judging process reads every file: "
                   "a file of mode 000 is no fault")),
    pytest.param(
        {"refused": {"attempts": [7]}}, "unlistable-subagents",
        "unlistable 'subagents'",
        marks=pytest.mark.skipif(
            os.geteuid() == 0,
            reason="the judging process reads every file: "
                   "a folder of mode 000 is no fault")),
    pytest.param(
        {"refused": {"attempts": [7]}}, "unlistable-session-folder",
        "unlistable '.'",
        marks=pytest.mark.skipif(
            os.geteuid() == 0,
            reason="the judging process reads every file: "
                   "a folder of mode 000 is no fault")),
    pytest.param(
        {"refused": {"attempts": [7]}}, "subagents-a-linked-folder",
        "linked-folder 'subagents'"),
    pytest.param(
        {"no_transcript": [7]}, "unlistable-session-folder",
        "unlistable '.'",
        marks=pytest.mark.skipif(
            os.geteuid() == 0,
            reason="the judging process reads every file: "
                   "a folder of mode 000 is no fault")),
    pytest.param(
        {"no_transcript": [7]}, "workflows-a-linked-folder",
        "linked-folder 'workflows'"),
]


@pytest.mark.parametrize("world_fault, fault, expected", REFUSAL_WORLDS)
def test_judge_refuses_what_the_copy_refused_in_session_folders(
        tmp_path, monkeypatch, world_fault, fault, expected):
    """ORCH-1715: where the read-only collection read a session folder
    where it lies, the judge walks it as the sealed judge's copy was
    walked and refuses the run at the first entry the copy would have
    refused -- the bare report that names the attempt, the fault and the
    entry. These are the report's six plays whose `ok` moved from false
    to true while the run's own records say not ok; every world is judged
    twice and both judgings answer the bare sentence. Where the
    collection itself refuses the world -- under the 3.11 floor its own
    glob refuses an unlistable folder, and a probe that refuses a record
    it cannot read (ORCH-1716) refuses the transcript and the folders of
    mode 000 -- the guard says that refusal before the walk is reached:
    the bare report all the same, and since ORCH-1889 the guard's sentence
    for the collection's own OSError names the attempt, the fault and the
    entry as the walk does, so this one sentence, the walk's, is held word
    for word in all six worlds, whoever refuses first."""
    run = world(tmp_path / fault.replace("-", "_"), **world_fault)
    home = tmp_path / "home"
    session_id = _session_id_of(run, 7)
    _move_platforms_to_home(run, home)
    laid = _lay_session_fault(home / "projects" / "legs" / session_id, fault)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(home))
    attempt_n = _lowest_attempt_of_session(run, session_id)
    sentence = (f"the run's attempts do not read: attempt {attempt_n} "
                f"session folder {expected}")
    try:
        for _play in range(2):
            report = GC.judge(run)
            assert not report["ok"], report["checks"][0]["text"]
            assert report["failed"] == ["record"], report["failed"]
            assert report["checks"][0]["text"] == sentence, \
                report["checks"][0]["text"]
    finally:
        if laid is not None:
            os.chmod(laid, 0o700 if laid.is_dir() else 0o600)


@pytest.mark.skipif(
    os.geteuid() == 0,
    reason="the judging process reads every file: "
           "a file or a folder of mode 000 is no fault")
def test_the_walk_refuses_by_itself_what_a_louder_collection_hides(tmp_path):
    """ORCH-1715, the walk asked directly: on a tree whose collection
    itself refuses a record it cannot read (ORCH-1716) the judge's guard
    answers before the walk is reached, so the walk's own refusals of a
    file that cannot be opened and of a folder that cannot be listed are
    held here on the helper, whatever the collection of the tree does:
    the sentence names the attempt, the fault and the entry relative to
    the folder walked, and a folder of plain readable entries is refused
    nothing."""
    folder = tmp_path / "session"
    (folder / "subagents").mkdir(parents=True)
    (folder / "subagents" / "agent-a.jsonl").write_text(
        "{}\n", encoding="utf-8")
    (folder / "notes.dat").write_bytes(b"x")
    assert GC._session_entry_refusal(folder, ".", 7) is None
    head = "the run's attempts do not read: attempt 7 session folder "
    os.chmod(folder / "notes.dat", 0o000)
    try:
        assert GC._session_entry_refusal(folder, ".", 7) == \
            head + "unreadable 'notes.dat'"
    finally:
        os.chmod(folder / "notes.dat", 0o600)
    os.chmod(folder / "subagents", 0o000)
    try:
        assert GC._session_entry_refusal(folder, ".", 7) == \
            head + "unlistable 'subagents'"
    finally:
        os.chmod(folder / "subagents", 0o700)
    # a nested entry is named with its folder (ORCH-1909): the walk's
    # sentence carries the entry relative to the session folder, wherever
    # under it the entry lies
    (folder / "subagents" / "notes.dat").write_bytes(b"x")
    os.chmod(folder / "subagents" / "notes.dat", 0o000)
    try:
        assert GC._session_entry_refusal(folder, ".", 7) == \
            head + "unreadable 'subagents/notes.dat'"
    finally:
        os.chmod(folder / "subagents" / "notes.dat", 0o600)
    os.chmod(folder, 0o000)
    try:
        assert GC._session_entry_refusal(folder, ".", 7) == \
            head + "unlistable '.'"
    finally:
        os.chmod(folder, 0o700)


@pytest.mark.skipif(
    os.geteuid() == 0,
    reason="the judging process reads every file: "
           "a file of mode 000 is no fault")
@pytest.mark.parametrize("pipe", [False, True], ids=["plain", "fifo"])
def test_judge_keeps_the_repr_for_an_error_outside_the_session_folders(
        tmp_path, monkeypatch, pipe):
    """ORCH-1889, the bound's other half: the guard's new sentence is won
    by the error's own file name, which only chooses the folder walked
    among the run's own session folders and attempts' platform folders.
    The collection here refuses over attempt 7's ``result.json``, which
    lies in the run's own attempt folder and in no session folder, so the
    bare report keeps the repr the guard has always answered -- with and
    without a named pipe in attempt 1's session folder, an entry the
    error never named, whatever a walk without the error's bounds would
    answer instead. The judge never raises, over the helper's own reads
    among them: :func:`GC._attempt_roots` reads the same ``result.json``
    again through ``PB._json_quiet``, and its PermissionError is held by
    the guard's except. Every world is judged twice; the mode is put back
    in a `finally`."""
    run = world(tmp_path / ("fifo" if pipe else "plain"))
    home = tmp_path / "home"
    _move_platforms_to_home(run, home)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(home))
    os.chmod(run / "attempt-7" / "result.json", 0o000)
    if pipe:
        os.mkfifo(str(home / "projects" / "legs"
                      / _session_id_of(run, 1) / "x.fifo"))
    sentence = ("the run's attempts do not read: "
                "PermissionError(13, 'Permission denied')")
    try:
        for _play in range(2):
            report = GC.judge(run)
            assert not report["ok"], report["checks"][0]["text"]
            assert report["failed"] == ["record"], report["failed"]
            assert report["checks"][0]["text"] == sentence, \
                report["checks"][0]["text"]
    finally:
        os.chmod(run / "attempt-7" / "result.json", 0o644)


@pytest.mark.skipif(
    os.geteuid() == 0,
    reason="the judging process reads every file: "
           "a file or a folder of mode 000 is no fault")
@pytest.mark.parametrize("fault, expected", [
    ("transcript000", "unreadable 'subagents/agent-a-story.jsonl'"),
    ("subagents000", "unlistable 'subagents'"),
])
def test_judge_names_the_fault_in_the_platform_folder_in_place(
        tmp_path, monkeypatch, fault, expected):
    """ORCH-1889, the in-place placement beside the six moved worlds: the
    world's attempt 7 keeps its platform folder where it stands, the
    collection reads it there and refuses an entry of mode 000 in it, and
    the guard's sentence names the attempt, the fault and the entry
    relative to that platform folder -- the folder ::_attempt_roots
    answers for an attempt whose platform stands, with an empty home
    beside it naming no session folder of its own. Every world is judged
    twice; the mode is put back in a `finally`."""
    run = world(tmp_path / fault, refused={"attempts": [7]})
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(home))
    platform = run / "attempt-7" / "platform"
    if fault == "transcript000":
        victim = platform / "subagents" / "agent-a-story.jsonl"
        back = 0o644
    else:
        victim = platform / "subagents"
        back = 0o755
    os.chmod(victim, 0o000)
    sentence = (f"the run's attempts do not read: attempt 7 "
                f"session folder {expected}")
    try:
        for _play in range(2):
            report = GC.judge(run)
            assert not report["ok"], report["checks"][0]["text"]
            assert report["failed"] == ["record"], report["failed"]
            assert report["checks"][0]["text"] == sentence, \
                report["checks"][0]["text"]
    finally:
        os.chmod(victim, back)


#: The copy's other refusals, one case its own param (ORCH-1715): the
#: fault, the entry's name and the shape of the laid world. The case of
#: mode 000 carries its skip and its reason, so that under a judging
#: process that reads every file the case skips by that reason and never
#: passes silently.
OTHER_REFUSALS = [
    pytest.param("special", "extra.fifo", "fifo"),
    pytest.param("absent", "dan\ngling", "dangling"),
    pytest.param("unreadable", "notes.dat", "mode-000",
                 marks=pytest.mark.skipif(
                     os.geteuid() == 0,
                     reason="the judging process reads every file: "
                            "a file of mode 000 is no fault")),
]


@pytest.mark.parametrize("fault, name, shape", OTHER_REFUSALS)
def test_judge_refuses_the_copy_s_other_refusals(
        tmp_path, monkeypatch, fault, name, shape):
    """ORCH-1715: the walk refuses what the sealed judge's copy refused
    where no record is hidden: an entry that is neither a plain file nor
    a folder (a named pipe, judged by its kind and never opened), a link
    that leads nowhere -- named with a line feed, the marked form one
    line holds -- and a file of mode 000 that is no record. Every world
    is judged twice and both judgings answer the bare sentence; the mode
    the case changed is put back in a finally."""
    import os

    run = world(tmp_path / shape)
    home = tmp_path / "home" / shape
    _move_platforms_to_home(run, home)
    folder = (home / "projects" / "legs"
              / _session_id_of(run, 1))
    if shape == "fifo":
        os.mkfifo(str(folder / name))
    elif shape == "dangling":
        (folder / name).symlink_to(tmp_path / "no-such-target")
    else:
        (folder / name).write_text("no record of the run\n",
                                   encoding="utf-8")
        os.chmod(folder / name, 0o000)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(home))
    marked = "dan\\ngling" if shape == "dangling" else name
    sentence = (f"the run's attempts do not read: attempt 1 "
                f"session folder {fault} '{marked}'")
    try:
        for _play in range(2):
            report = GC.judge(run)
            assert not report["ok"], report["checks"][0]["text"]
            assert report["failed"] == ["record"], report["failed"]
            assert report["checks"][0]["text"] == sentence, \
                report["checks"][0]["text"]
            assert "\n" not in report["checks"][0]["text"], \
                report["checks"][0]["text"]
    finally:
        if shape == "mode-000":
            os.chmod(folder / name, 0o600)


def test_judge_passes_a_readable_link_as_the_copy_did(tmp_path, monkeypatch):
    """ORCH-1715: a link to a plain file the judge can open is read as the
    copy read it, and where every entry of every session folder is a plain
    file the judge can open or a folder it can list the judging answers
    the report the plain world answers, byte for byte."""
    plain = world(tmp_path / "plain")
    linked = world(tmp_path / "linked")
    plain_home = tmp_path / "home-plain"
    linked_home = tmp_path / "home-linked"
    _move_platforms_to_home(plain, plain_home)
    _move_platforms_to_home(linked, linked_home)
    folder = linked_home / "projects" / "legs" / _session_id_of(linked, 1)
    (folder / "note.lnk").symlink_to(folder / "workflows" / "kept.jsonl")
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(plain_home))
    judged_plain = GC.judge(plain)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(linked_home))
    judged_linked = GC.judge(linked)
    assert judged_plain["ok"], judged_plain["checks"]
    assert judged_plain == judged_linked


def test_judge_reads_a_run_folder_it_cannot_write(tmp_path, monkeypatch):
    """(Y2, ratified as built): a kept leg's folder is read-only, and the
    judge reads the records where they lie: where the attempts' folders
    cannot be written, the judging answers the records' own answer and no
    entry of the run folder moves -- what the sealed judge's copy, which
    wrote into the attempt, could not. The world's platform folders stand
    in the session folders alone when the read-only phase is judged (the
    copy the first judging may have laid is taken out again), and the
    modes are put back in a `finally`."""
    import os
    import shutil

    run = world(tmp_path / "run-read-only")
    home = tmp_path / "home"
    _move_platforms_to_home(run, home)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(home))
    writable = GC.judge(run)
    assert writable["ok"], writable["checks"]
    attempts = sorted(run.glob("attempt-*"))
    for attempt in attempts:
        if (attempt / "platform").is_dir():
            shutil.rmtree(attempt / "platform")
    before = sorted(one.relative_to(run).as_posix() for one in run.rglob("*"))
    if os.geteuid() == 0:
        pytest.skip("the judging process reads every file: "
                    "a read-only run folder is no fault")
    for attempt in attempts:
        os.chmod(attempt, 0o500)
    try:
        for _play in range(2):
            report = GC.judge(run)
            assert report == writable, report
        after = sorted(one.relative_to(run).as_posix()
                       for one in run.rglob("*"))
        assert [one for one in after if one != "proof-green.json"] == before
    finally:
        for attempt in attempts:
            os.chmod(attempt, 0o700)


def test_judge_walks_every_session_folder_of_the_id(tmp_path, monkeypatch):
    """ORCH-1715: every session folder the id names is walked, not the
    first alone -- an entry the copy would have refused in a second
    project's folder of the same id refuses the run. A named pipe lies in
    the id's folder under a second project; the world is judged twice and
    both judgings answer the bare sentence."""
    run = world(tmp_path / "second-project")
    home = tmp_path / "home"
    session_id = _session_id_of(run, 1)
    _move_platforms_to_home(run, home)
    other = home / "projects" / "other" / session_id
    other.mkdir(parents=True, exist_ok=True)
    os.mkfifo(str(other / "x.fifo"))
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(home))
    attempt_n = _lowest_attempt_of_session(run, session_id)
    sentence = (f"the run's attempts do not read: attempt {attempt_n} "
                f"session folder special 'x.fifo'")
    for _play in range(2):
        report = GC.judge(run)
        assert not report["ok"], report["checks"][0]["text"]
        assert report["failed"] == ["record"], report["failed"]
        assert report["checks"][0]["text"] == sentence, \
            report["checks"][0]["text"]


def test_judge_walks_no_session_folder_of_an_in_place_attempt(
        tmp_path, monkeypatch):
    """ORCH-1715, the in-place twin: an attempt whose platform folder
    stands in the run is read where it lies, and no session folder under
    the home is walked for it -- a fault in a session folder of the id
    under the home moves no answer while the platform stands. The report
    of the world with the fault under its home equals the report of the
    same world judged with an empty home, byte for byte, and both
    judgings answer ok."""
    run = world(tmp_path / "in-place")
    session_id = _session_id_of(run, 1)
    home = tmp_path / "home"
    holder = home / "projects" / "legs" / session_id
    holder.mkdir(parents=True)
    (holder / "d").symlink_to(tmp_path / "no-such-target")
    empty = tmp_path / "home-plain"
    empty.mkdir()
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(home))
    faulted = GC.judge(run)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(empty))
    without = GC.judge(run)
    assert faulted["ok"], faulted["checks"]
    assert faulted == without


def test_judge_names_the_first_refused_entry_in_sorted_order(
        tmp_path, monkeypatch):
    """ORCH-1715: the walk enters each folder in sorted order and stops at
    the first entry it refuses, so the bare sentence names the
    alphabetically first of the entries the session folder holds, not the
    last laid nor any other. Four dangling links lie in attempt 1's
    session folder; every world is judged twice and both judgings answer
    the bare sentence."""
    run = world(tmp_path / "sorted-order")
    home = tmp_path / "home"
    session_id = _session_id_of(run, 1)
    _move_platforms_to_home(run, home)
    folder = home / "projects" / "legs" / session_id
    for name in ("m-link", "z-link", "a-link", "q-link"):
        (folder / name).symlink_to(tmp_path / "no-such-target")
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(home))
    attempt_n = _lowest_attempt_of_session(run, session_id)
    sentence = (f"the run's attempts do not read: attempt {attempt_n} "
                f"session folder absent 'a-link'")
    for _play in range(2):
        report = GC.judge(run)
        assert not report["ok"], report["checks"][0]["text"]
        assert report["failed"] == ["record"], report["failed"]
        assert report["checks"][0]["text"] == sentence, \
            report["checks"][0]["text"]


@pytest.mark.skipif(
    os.geteuid() == 0,
    reason="the judging process reads every file: "
           "a folder without the search bit is no fault")
def test_judge_names_an_unsearchable_folder_by_its_name(
        tmp_path, monkeypatch):
    """ORCH-1715: a folder of a session folder that can be listed but not
    searched is refused by its own name, relative to its session folder --
    the walk's one sentence, and never the guard's repr of the error the
    search's refusal raises. The mode is put back in a finally; the world
    is judged twice and both judgings answer the bare sentence. Under the
    3.11 floor the collection's own glob can be loud as the unlistable
    worlds' is, so the walk's own word is held where the collection is
    quiet."""
    import sys

    run = world(tmp_path / "unsearchable")
    home = tmp_path / "home"
    session_id = _session_id_of(run, 1)
    _move_platforms_to_home(run, home)
    folder = home / "projects" / "legs" / session_id
    os.chmod(folder / "workflows", 0o444)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(home))
    attempt_n = _lowest_attempt_of_session(run, session_id)
    sentence = (f"the run's attempts do not read: attempt {attempt_n} "
                f"session folder unlistable 'workflows'")
    strict = sys.version_info >= (3, 12)
    try:
        for _play in range(2):
            report = GC.judge(run)
            assert not report["ok"], report["checks"][0]["text"]
            assert report["failed"] == ["record"], report["failed"]
            if strict:
                assert report["checks"][0]["text"] == sentence, \
                    report["checks"][0]["text"]
            else:
                text = report["checks"][0]["text"]
                assert text.startswith(
                    "the run's attempts do not read: "), text
    finally:
        os.chmod(folder / "workflows", 0o700)


def test_git_fallback(monkeypatch):
    """r2-C1-2: where the tree offers no `vsdd.rules.auto_allow` table, the
    git sentence reads the fallback verbs, through the handler narrowed to
    the import's own failures. The module's attribute is hidden as well as
    the module's entry (an earlier test's import has set the attribute), and
    the fallback is distinct, so the break of the fallback path fails in the
    whole file's run and not only alone."""
    import importlib
    import sys

    monkeypatch.setitem(sys.modules, "vsdd.rules.auto_allow", None)
    monkeypatch.delattr(importlib.import_module("vsdd.rules"), "auto_allow",
                        raising=False)
    monkeypatch.setattr(GC, "GIT_FALLBACK", ("sentinel",))
    assert GC._git_verbs() == frozenset({"sentinel"})


def test_method_named_ties_to_the_sentences():
    """ORCH-441: the closed list is read from the methods' own sentences,
    pinned word for word by tests/lint/test_method_command_spelling.py on
    the tree that holds it; it runs for the first time at the join."""
    sentence_file = Path(GC.NEXT) / "tests" / "lint" / "test_method_command_spelling.py"
    if not sentence_file.is_file():
        pytest.skip("fix-method-command-spelling: the two sentences land at the join")
    import ast

    tree = ast.parse(sentence_file.read_text(encoding="utf-8"))
    constants = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name):
            constants[node.targets[0].id] = node.value
    command_sentence = ast.literal_eval(constants["COMMAND_SENTENCE"])
    git_sentence = ast.literal_eval(constants["GIT_SENTENCE"])
    for word in ("cd <worktree> &&", "2>&1", *GC.NAMED_FILTERS):
        assert word in command_sentence, word
    for word in ("one verb a call", *(f"`{verb}`" for verb in GC.GIT_FALLBACK)):
        assert word in git_sentence, word


def test_escape_examples(tmp_path):
    report = ok_report(tmp_path, findings=[[], [], []])
    assert report["figures"]["escape"] is None
    two_unit = [[_finding("k1", "unit"), _finding("k2", "unit")], [], []]
    report = ok_report(tmp_path, findings=two_unit)
    assert report["figures"]["escape"] == 0.0
    grown = [[_finding("k1", "unit")], [_finding("k2", "integration")], []]
    report = ok_report(tmp_path, findings=grown)
    assert report["figures"]["escape"] == 0.0
    escaped = [[_finding("k1", "unit")], [_finding("k2", "unit")], []]
    report = ok_report(tmp_path, findings=escaped)
    assert report["figures"]["escape"] == pytest.approx(0.5)
    shared = [[_finding("k1", "unit")], [_finding("k1", "unit")], []]
    report = ok_report(tmp_path, findings=shared)
    assert report["figures"]["escape"] == 0.0
    at_release = [[], [], [_finding("k1", "unit"), _finding("k2", "integration"),
                           _finding("k3", "system")]]
    report = ok_report(tmp_path, findings=at_release)
    assert report["figures"]["escape"] == pytest.approx(2 / 3)
    # scope `spec` is left out of the count: the rate is 1 of 2, not 1 of 3
    # (WR-4: the example fails if spec were counted)
    with_spec = [[_finding("k1", "unit"), _finding("k2", "spec")],
                 [_finding("k2", "unit"), _finding("k3", "unit")], []]
    report = ok_report(tmp_path, findings=with_spec)
    assert report["figures"]["escape"] == pytest.approx(0.5)
    report = GC.judge(world(tmp_path, findings=escaped), max_escape=0.5)
    assert by_name(report)["escape_rate"]["ok"]
    report = failed(tmp_path, "escape_rate", findings=escaped, max_escape=0.4)
    assert "above" in by_name(report)["escape_rate"]["text"]
    # a perimeter with no review record cannot measure (5.1; WR-4)
    row = by_name(not_measurable(tmp_path, "escape_rate",
                                 no_verify_record=True))["escape_rate"]
    assert "no review record of release" in row["text"]


def test_escape_kept(tmp_path):
    import shutil

    run = world(tmp_path)
    shutil.rmtree(run / "project" / ".factory" / "local" / "runs")
    report = GC.judge(run)
    figure = report["figures"]["escape"]
    assert not isinstance(figure, dict), figure
    assert by_name(report)["escape_rate"]["ok"]


def test_money(tmp_path):
    """The report's money comes from `RC.read` alone (ORCH-189): a drive
    session of three attempts with running totals books the largest each
    reported, and a session's row carries what that turn spent."""
    # the drive session's 0.20, and 0.05 booked by each of the four other
    # sessions: setup, brief, the feature's, the feature phase's own drive
    # (ORCH-643: the real tail)
    report = ok_report(tmp_path, running_costs=True)
    assert math.isclose(report["figures"]["cost_usd"], 0.40, abs_tol=1e-6)
    spent = [session["cost_usd"] for session in report["sessions"]
             if session["session_id"] == DRIVE]
    assert spent == [pytest.approx(0.05)] * 4
    # a turn whose figure is no number never raises (WR-2); it counts 0
    report = judged(tmp_path, costs_na=8)
    assert report["figures"]["cost_usd"] == pytest.approx(0.25)
    rows = [session for session in report["sessions"] if session["n"] == 8]
    assert rows[0]["cost_usd"] == 0.0


def test_agent_starts(tmp_path):
    report = ok_report(tmp_path)
    figure = report["figures"]["agent_starts"]
    # the wave's own steps carry the wave id; its story's agent is the story's
    assert figure == {"w1": {"starts": 2, "stories": 1, "per_story": {"S-9.01": 1}},
                      "w2": {"starts": 0, "stories": 0, "per_story": {}}}, figure
    # D7 by hand on seven lines, per wave of the closure (WR-5): the wave
    # script gives the wave's steps the wave id as subject.
    figure = GC._agent_starts(_evidence_of(tmp_path))
    assert figure == {"w1": {"starts": 4, "stories": 2,
                             "per_story": {"S-1": 1, "S-2": 2}},
                      "w2": {"starts": 2, "stories": 0, "per_story": {}}}, figure
    # 900 starts do not fail and are counted once each (item 22)
    many = world(tmp_path / "many")
    from vsdd.events import EventLog

    log = EventLog(many / "project" / ".factory" / "local" / "events", "s")
    for i in range(900):
        log.log("step.recorded", workflow="wave", subject="w1",
                name=f"wave-agent-{i}", agent_id=f"a-many-{i}", session_id="s")
    big = GC._agent_starts(PB.collect(many))
    assert big["w1"]["starts"] == 902, big


def _evidence_of(tmp_path) -> PB.Evidence:
    base = tmp_path / "byhand"
    base.mkdir(exist_ok=True)
    from vsdd.events import EventLog
    from tests.e2e.fixtures.load import make_ready

    log = EventLog(base / ".factory" / "local" / "events", "s")
    lines = [
        ("wave", "w1", "a-1"), ("story", "S-1", "a-2"), ("wave", "w1", "a-2"),
        ("story", "S-2", "a-3"), ("wave", "w2", "a-4"), ("story", "S-2", "a-4"),
        ("wave", "w2", "a-2"),
    ]
    for workflow, subject, agent in lines:
        log.log("step.recorded", workflow=workflow, subject=subject, name="n",
                agent_id=agent, session_id="s")
    make_ready(base, cycle="c-1", title="t", waves={"w1": ["S-1", "S-2"], "w2": []},
               session="s", flush=False)
    return PB.Evidence(run_dir=base, project=base, plugin=base, tier="cheap")


# --------------------------------------------------------------------------
# When it cannot measure (5.1), corruption without a traceback, and the data
# no path segment makes.


def test_not_measurable(tmp_path):
    """5.1, row by row: the check ok false, `not measurable: <what>`, and
    the exit 1."""
    rows = [
        ("driver_ok", {"no_checks": True}),
        ("sessions", {"missing_attempt": 3}),
        ("three_decisions", {"no_drive": True}),
        ("config_by_code", {"no_state_branch": True}),
        ("config_by_code", {"no_toolchain": True}),
        ("config_by_code", {"plan_refused": True}),
        ("config_by_code", {"root_no_factory": True}),
        ("config_by_code", {"root_bad_toml": True}),
        ("scaffold_alone", {"no_events": True}),
        ("driver_resumed", {"no_events": True}),
        ("route_done", {"no_snapshot": True}),
        ("feature_delta", {"no_version": True}),
        ("prompts_wave", {"scope_off": True}),
        ("prompts_wave", {"no_transcript": [7]}),
        ("escape_rate", {"no_reviews": True}),
        ("three_decisions", {"no_product": True}),
        ("scaffold_alone", {"no_product": True}),
        ("scaffold_alone", {"no_closure": True}),
        ("scaffold_alone", {"no_wave": True}),
        ("feature_delta", {"bad_factory": True}),
    ]
    for name, fault in rows:
        row = by_name(not_measurable(tmp_path, name, **fault))[name]
        assert not row["ok"], name
    # the two closure rows name their own refusal (WR-proof-green-4), and
    # the tag's format is not read from a factory the loader refuses
    # (WR-proof-green-C1-2)
    row = by_name(not_measurable(tmp_path, "scaffold_alone", no_closure=True))[
        "scaffold_alone"]
    assert "no plan closure" in row["text"], row["text"]
    row = by_name(not_measurable(tmp_path, "scaffold_alone", no_wave=True))[
        "scaffold_alone"]
    assert "no wave in the plan closure" in row["text"], row["text"]
    row = by_name(not_measurable(tmp_path, "feature_delta", bad_factory=True))[
        "feature_delta"]
    assert "unknown section" in row["text"], row["text"]


def test_git_missing(tmp_path, monkeypatch):
    """5.1, `git` failing and `git` missing: the check cannot measure."""
    import subprocess

    def boom(*args, **kwargs):
        raise FileNotFoundError("no git on this machine")

    run = world(tmp_path)
    monkeypatch.setattr(subprocess, "run", boom)
    report = GC.judge(run)
    row = by_name(report)["config_by_code"]
    assert row["text"].startswith("not measurable"), row["text"]


def test_corrupt(tmp_path):
    """Corruption is reported, never raised: no traceback anywhere (WR-2,
    five cases, one per guard)."""
    report = judged(tmp_path, bad_step_file=True)
    row = by_name(report)["escape_rate"]
    assert not row["ok"] and "not measurable" in row["text"]
    # an event line that parses to a list is no event
    report = judged(tmp_path, event_list=True)
    figure = report["figures"]["prompts"]
    assert figure["count"] == 0 and figure["other"] == 0, figure
    # the record's turns no list: the directory is not usable (M1, exit 2)
    run = world(tmp_path / "turns5")
    record = RC.read(run)
    record["turns"] = 5
    (run / "proof.json").write_text(json.dumps(record), encoding="utf-8")
    out = run_C(run)
    assert out.returncode == 2, out.stdout + out.stderr
    assert "turns are no list" in out.stderr
    # run.json's attempts no list: the same, before PB.collect can raise
    run = world(tmp_path / "attempts")
    record = json.loads((run / "run.json").read_text(encoding="utf-8"))
    record["attempts"] = "x"
    (run / "run.json").write_text(json.dumps(record), encoding="utf-8")
    out = run_C(run)
    assert out.returncode == 2, out.stdout + out.stderr
    assert "attempts are no list" in out.stderr
    # a turn's cost that is no number never raises
    report = judged(tmp_path, costs_na=8)
    assert report["ok"], json.dumps(report["checks"], indent=1)
    # the record's totals no object: the figure is an error, not a traceback
    report = judged(tmp_path, totals_not_dict=True)
    assert report["figures"]["cost_usd"] == {"error": "the record's totals are no object"}
    run = world(tmp_path / "cut-record", missing_attempt=True)
    (run / "proof.json").write_text("{ cut", encoding="utf-8")
    report = GC.judge(run)
    assert report["failed"] == ["record"]
    run = world(tmp_path / "list-record")
    (run / "run.json").write_text("[1, 2]", encoding="utf-8")
    report = GC.judge(run)
    assert report["failed"] == ["record"]
    # the guard is over the call, not over one shape (WR-proof-green-2):
    # shapes of the driver's files the read raises on, each measured alone;
    # every one is M1's third row -- exit 2, no traceback, no report. The
    # last seven of the fourteen (ORCH-768) are the judge's own reading, not
    # the probe's raise: the last attempt's entry a text, an exit_code a
    # text, and the five JSON nulls a null that is no absence refuses (r8;
    # `attempts` r9)
    for index, mutate in enumerate((
            lambda r: r.update({"agent_budget": "x"}),
            lambda r: r.update({"attempts": [1]}),
            lambda r: r["attempts"][0].update({"seconds": "x"}),
            lambda r: r["attempts"][0].update({"cost_usd": "n/a"}),
            lambda r: r.update({"agent_budget": float("inf")}),
            lambda r: r["attempts"][0].update({"seconds": 10 ** 400}),
            lambda r: r["attempts"][0].update({"cost_usd": 10 ** 400}),
            lambda r: r["attempts"].append("x"),
            lambda r: r["attempts"][0].update({"exit_code": "0"}),
            lambda r: r.update({"agent_budget": None}),
            lambda r: r["attempts"][0].update({"n": None}),
            lambda r: r["attempts"][0].update({"seconds": None}),
            lambda r: r["attempts"][0].update({"cost_usd": None}),
            lambda r: r.update({"attempts": None}),
    )):
        run = world(tmp_path / f"collect-{index}")
        record = json.loads((run / "run.json").read_text(encoding="utf-8"))
        mutate(record)
        (run / "run.json").write_text(json.dumps(record), encoding="utf-8")
        out = run_C(run)
        assert out.returncode == 2, f"shape {index}: {out.stdout + out.stderr}"
        assert "Traceback" not in out.stderr, out.stderr
        assert "green_checks:" in out.stderr and "pass the directory" in out.stderr
        assert not (run / GC.REPORT).exists()
    # the deep shapes (WR-proof-green-2, 5 to 7): nesting no stack reads back,
    # in result.json (RecursionError in PB._attempt_from_dir), run.json and
    # proof.json (RecursionError in _unusable), each guarded by the one broad
    # except of judge. deep-run-json and deep-proof the judge's own readers
    # refuse on every tree; a deep result.json the landed probe of
    # co-final-product-11 reads as a result absent -- no refusal, a report
    # whose own check fails, and never a traceback
    deep_arrays = "[" * 200000 + "]" * 200000
    deep_object = '{"a":' * 200000 + "1" + "}" * 200000
    for index, (name, leaf, body) in enumerate((
            ("deep-result", "attempt-1/result.json", deep_arrays),
            ("deep-run-json", "run.json", deep_object),
            ("deep-proof", "proof.json", deep_object),
    )):
        run = world(tmp_path / name)
        (run / leaf).write_text(body, encoding="utf-8")
        out = run_C(run)
        assert "Traceback" not in out.stderr, f"shape {index}: {out.stderr}"
        if name == "deep-result":
            assert out.returncode in (1, 2), \
                f"shape {index}: {out.stdout + out.stderr}"
        else:
            assert out.returncode == 2, \
                f"shape {index}: {out.stdout + out.stderr}"
        if out.returncode == 2:
            assert "green_checks:" in out.stderr and "pass the directory" in out.stderr
            assert not (run / GC.REPORT).exists()
        else:
            report = json.loads((run / GC.REPORT).read_text(encoding="utf-8"))
            assert not report["ok"] and report["failed"], (index, report["failed"])
    # a result.json that is no object
    run = world(tmp_path / "result-list")
    (run / "attempt-1" / "result.json").write_text("[1]", encoding="utf-8")
    out = run_C(run)
    assert out.returncode in (1, 2), out.stdout + out.stderr
    assert "Traceback" not in out.stderr, out.stderr
    if out.returncode == 2:
        assert not (run / GC.REPORT).exists()
    else:
        report = json.loads((run / GC.REPORT).read_text(encoding="utf-8"))
        assert not report["ok"] and report["failed"], report["failed"]


def test_refusal_without_the_probe(tmp_path, monkeypatch):
    """ORCH-768: the judge reads the driver's own values of run.json itself,
    before the probe is asked -- a record whose `agent_budget` is no
    integer, whose attempts hold an entry that is no object, or whose
    entry's `n`, `exit_code`, `seconds` or `cost_usd` is present and no
    finite number of its kind, is refused (M1's third row) even where the
    probe reads such values as defaults and does not raise, as the landed
    co-final-product-11's probe does: the refusal stands on this base, where
    the probe still raises, and on the join that holds the landed probe
    alike. A JSON null is no absence (r8): only an attempt's `exit_code` may
    stand with one, and `attempts` standing with one is refused with the
    non-list's own sentence (r9). Every shape here is red when its value
    check is taken out."""
    clean = world(tmp_path / "plain")
    evidence = PB.collect(clean)
    # the judge's collection is read-only since ORCH-1548: the stub takes
    # the call's `copy` keyword and answers the one evidence
    monkeypatch.setattr(GC.PB, "collect", lambda _run_dir, copy=True: evidence)
    for index, (mutate, why) in enumerate((
            (lambda r: r.update({"agent_budget": "x"}),
             "agent_budget is no integer"),
            (lambda r: r.update({"agent_budget": float("inf")}),
             "agent_budget is no integer"),
            (lambda r: r.update({"attempts": [1]}),
             "an entry that is no object"),
            (lambda r: r["attempts"][0].update({"n": "1"}),
             "whose n is no integer"),
            (lambda r: r["attempts"][0].update({"exit_code": "0"}),
             "whose exit_code is no integer"),
            (lambda r: r["attempts"][0].update({"seconds": "x"}),
             "whose seconds is no number"),
            (lambda r: r["attempts"][0].update({"seconds": 10 ** 400}),
             "whose seconds is no number"),
            (lambda r: r["attempts"][0].update({"cost_usd": "n/a"}),
             "whose cost_usd is no number"),
            (lambda r: r["attempts"][0].update({"cost_usd": 10 ** 400}),
             "whose cost_usd is no number"),
            (lambda r: r["attempts"].append("x"),
             "an entry that is no object"),
            # the nulls (r8): a JSON null is no absence, save exit_code's
            (lambda r: r.update({"agent_budget": None}),
             "agent_budget is no integer"),
            (lambda r: r["attempts"][0].update({"n": None}),
             "whose n is no integer"),
            (lambda r: r["attempts"][0].update({"seconds": None}),
             "whose seconds is no number"),
            (lambda r: r["attempts"][0].update({"cost_usd": None}),
             "whose cost_usd is no number"),
            # `attempts` standing with the null (r9): a value, no absence,
            # refused with the non-list's own sentence
            (lambda r: r.update({"attempts": None}),
             "attempts are no list"),
            # a JSON bool is no integer of the driver's (r8-C1-1)
            (lambda r: r.update({"agent_budget": True}),
             "agent_budget is no integer"),
            (lambda r: r["attempts"][0].update({"n": True}),
             "whose n is no integer"),
            (lambda r: r["attempts"][0].update({"exit_code": False}),
             "whose exit_code is no integer"),
    )):
        run = world(tmp_path / f"defaults-{index}")
        record = json.loads((run / "run.json").read_text(encoding="utf-8"))
        mutate(record)
        (run / "run.json").write_text(json.dumps(record), encoding="utf-8")
        report = GC.judge(run)
        assert report["failed"] == ["record"], (index, report["failed"])
        text = report["checks"][0]["text"]
        assert why in text, (index, text)
        assert "Traceback" not in text, (index, text)
    # an entry's exit_code null reads (the killed attempt's, r8): the one
    # null the driver may lay, judged ok under the same stand-in
    run = world(tmp_path / "null-exit_code")
    record = json.loads((run / "run.json").read_text(encoding="utf-8"))
    record["attempts"][0]["exit_code"] = None
    (run / "run.json").write_text(json.dumps(record), encoding="utf-8")
    report = GC.judge(run)
    assert report["ok"], report["failed"]
    # an absent `attempts` key still reads (N1, r9): the record without the
    # key is judged ok under the same stand-in, as on the base and at the
    # sealed commit
    run = world(tmp_path / "absent-attempts")
    record = json.loads((run / "run.json").read_text(encoding="utf-8"))
    record.pop("attempts")
    (run / "run.json").write_text(json.dumps(record), encoding="utf-8")
    report = GC.judge(run)
    assert report["ok"], report["failed"]
    # the tie (r9): every key of the judge's own reading stood with the
    # JSON null in turn, refused but for `exit_code`'s -- a key that reads
    # the null as an absence through a line of its own turns this red
    for place, keys in JUDGE_NULL_KEYS:
        for key in keys:
            run = world(tmp_path / f"tie-{key}")
            record = json.loads((run / "run.json").read_text(encoding="utf-8"))
            place(record)[key] = None
            (run / "run.json").write_text(json.dumps(record), encoding="utf-8")
            report = GC.judge(run)
            if key == "exit_code":
                assert report["ok"], report["failed"]
                continue
            assert report["failed"] == ["record"], (key, report["failed"])
            assert "Traceback" not in report["checks"][0]["text"], key
    # the clean world itself is judged whole under the same stand-in
    report = GC.judge(clean)
    assert report["ok"], report["failed"]


def test_not_shown(tmp_path):
    """ORCH-446: the report names what E3 does not show for a product with
    nothing to start. The clean world's factory.toml holds no `[commands]
    run` -- the builder's TOOLCHAIN lays build, test and test_report, and
    the template's run key stays empty, as the proof's recipe has none."""
    report = ok_report(tmp_path)
    assert report["not_shown"] == [
        "no demo evidence: the product has nothing to start",
        "no holdout evaluation at a wave's gate or at verify: a product with "
        "nothing to start has no evaluated hidden scenario in 1.0",
    ]
    # a world whose toolchain lays a run command: nothing is withheld
    report = ok_report(tmp_path, run_command=True)
    assert report["not_shown"] == []
    # a configuration that does not read: the one sentence, and the checks
    # judge as today
    report = judged(tmp_path, bad_factory=True)
    sentences = report["not_shown"]
    assert len(sentences) == 1 and "does not read" in sentences[0]
    assert by_name(report)["feature_delta"]["text"].startswith("not measurable")
    # the key never raises (r2 ORCH-446): bytes no reader decodes, and a
    # value nested deeper than any stack, are the one sentence through C,
    # with a report written and no traceback
    run_bytes = world(tmp_path / "ns-bytes")
    (run_bytes / "project" / ".factory" / "factory.toml").write_bytes(
        b"schema = 1\n# \xff\n")
    out = run_C(run_bytes)
    assert out.returncode == 1, out.stdout + out.stderr
    assert "Traceback" not in out.stderr, out.stderr
    assert (run_bytes / GC.REPORT).is_file()
    stored = json.loads((run_bytes / GC.REPORT).read_text(encoding="utf-8"))
    assert len(stored["not_shown"]) == 1, stored["not_shown"]
    assert "does not read" in stored["not_shown"][0]
    run_deep = world(tmp_path / "ns-deep")
    (run_deep / "project" / ".factory" / "factory.toml").write_text(
        "[project]\nname = " + "[" * 5000 + "]" * 5000 + "\n", encoding="utf-8")
    out = run_C(run_deep)
    assert out.returncode == 1, out.stdout + out.stderr
    assert "Traceback" not in out.stderr, out.stderr
    assert (run_deep / GC.REPORT).is_file()
    stored = json.loads((run_deep / GC.REPORT).read_text(encoding="utf-8"))
    assert len(stored["not_shown"]) == 1, stored["not_shown"]
    assert "does not read" in stored["not_shown"][0]
    # the printed line, one per sentence, after the checks' lines
    run = world(tmp_path / "printed")
    out = run_C(run)
    assert out.returncode == 0, out.stdout + out.stderr
    lines = out.stdout.splitlines()
    assert "  not shown: no demo evidence: the product has nothing to start" \
        in lines
    assert "  not shown: no holdout evaluation at a wave's gate or at verify: " \
           "a product with nothing to start has no evaluated hidden scenario " \
           "in 1.0" in lines
    assert lines[-2].startswith("  not shown: ") and lines[-1].startswith("  not shown: ")
    assert "agent_starts" in lines[-3] and "ok" in lines[-3]


def test_odd_names(tmp_path):
    """A finding key or a tag with a space or an é is data, never a path
    segment (5.1). An odd tag_format is the person's edit of `release` that
    config_by_code exists to catch, and an odd story id draws the product's
    own `vsdd validate` refusal (the `caps` check's honest text) -- and both
    stay data to every reader of GC: no path segment, no traceback."""
    findings = [[_finding("code:a b:é", "unit"), _finding("code:x:y", "unit")],
                [_finding("code:a b:é", "integration")], []]
    report = ok_report(tmp_path, findings=findings)
    assert report["figures"]["escape"] == 0.0
    # the odd tag_format: a person's edit, and data to the readers of the tag
    report = judged(tmp_path, findings=findings, odd_tag=True)
    rows = by_name(report)
    assert not rows["config_by_code"]["ok"]
    assert "release.tag_format" in rows["config_by_code"]["text"]
    assert report["figures"]["escape"] == 0.0
    # the odd story id: the product refuses it, the checks read it as data
    report = judged(tmp_path, findings=findings, odd_story=True, odd_tag=True)
    rows = by_name(report)
    assert not rows["caps"]["ok"] and "validate" in rows["caps"]["text"]
    assert report["figures"]["escape"] == 0.0
    assert report["figures"]["agent_starts"]["w1"]["per_story"]["S-9-é1"] == 1
    for row in rows.values():
        assert "Traceback" not in row["text"], row["text"]


def test_remedy(tmp_path):
    """M1's remedy, as a person types it: the refused command names the
    directory, and the remedy's run exits 0 or 1."""
    broke = world(tmp_path, proof="brown-bare")
    out = run_C(broke)
    assert out.returncode == 2
    assert str(broke) in out.stderr
    good = world(tmp_path / "again")
    fixed = run_C(good)
    assert fixed.returncode in (0, 1), fixed.stderr + fixed.stdout


def test_report_atomic(tmp_path, monkeypatch):
    """5.2: a kill between leaves the old report or none; the next call
    writes the same bytes."""
    run = world(tmp_path)
    assert run_C(run).returncode == 0
    body = (run / GC.REPORT).read_bytes()

    def die(*_args, **_kwargs):
        raise KeyboardInterrupt  # the kill, between the two writes

    monkeypatch.setattr(GC.os, "replace", die)
    with pytest.raises(KeyboardInterrupt):
        GC._write(run, GC.judge(run))
    monkeypatch.undo()
    assert (run / GC.REPORT).read_bytes() == body
    assert run_C(run).returncode == 0
    assert (run / GC.REPORT).read_bytes() == body


def test_writes_one_file(tmp_path):
    """5.3: GC deletes nothing and writes only its own name."""
    run = world(tmp_path)
    before = sorted(str(path) for path in run.rglob("*"))
    assert run_C(run).returncode == 0
    after = sorted(str(path) for path in run.rglob("*"))
    fresh = [path for path in after if path not in before]
    assert fresh == [str(run / GC.REPORT)]
    assert not list(run.glob("*.tmp"))
    assert before == [path for path in after if path not in fresh]


def test_concurrent(tmp_path, monkeypatch):
    """Two concurrent `C` runs on one directory both write the report: each
    process brings its own temporary name (WR-8). Two writers held at a
    barrier -- the lockstep arm -- never share one temporary name either."""
    run = world(tmp_path)
    import os
    import sys

    environment = dict(os.environ)
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    command = [sys.executable, "-B", str(GC.PROOFS / "green_checks.py"), str(run)]
    going = [subprocess.Popen(command, cwd=Path(GC.NEXT), stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True, env=environment)
             for _ in range(2)]
    answers = [process.communicate(timeout=300) for process in going]
    codes = sorted(process.returncode for process in going)
    assert codes == [0, 0], answers
    for _stdout, stderr in answers:
        assert "Traceback" not in stderr, stderr
    assert (run / GC.REPORT).is_file()
    assert not list(run.glob("*.tmp"))

    # the lockstep arm: two writers of this process, released together, are
    # spied at `os.replace` -- each must carry its own temporary name, so
    # that the second writer's replace can never find its file moved away.
    import threading

    report = GC.judge(run)
    barrier = threading.Barrier(2)
    seen = []
    lock = threading.Lock()
    real_replace = os.replace

    def spy(tmp, target, **kwargs):
        with lock:
            seen.append(str(tmp))
        return real_replace(tmp, target, **kwargs)

    monkeypatch.setattr(os, "replace", spy)

    def writer() -> None:
        barrier.wait()
        GC._write(run, report)

    threads = [threading.Thread(target=writer) for _ in range(2)]
    for one in threads:
        one.start()
    for one in threads:
        one.join()
    assert len(seen) == 2 and len(set(seen)) == 2, seen
    assert (run / GC.REPORT).is_file()
    assert not list(run.glob("*.tmp"))


def test_typed_grammar():
    """A second reader, written from PG's sentence `Runs` -- a split of the
    line, not a copy of the pattern -- agrees with `_prompt_grants` over
    generated lines (WR-6: `drive` bare, no empty replies, no leading
    blanks on a typed command)."""
    import random

    def second_reader(line: str) -> bool:
        """PG: `/vsdd-factory:drive`, or one of the other four skills with
        an argument, typed at the first character; a reply, which is not
        empty and does not start with `/` once leading blanks are gone; or
        the terminal row's `vsdd init --auto-allow extended`."""
        if line == "vsdd init --auto-allow extended":
            return True
        stripped = line.strip()
        if not stripped:
            return False  # an empty line is no prompt at all
        if not line.startswith("/"):
            # a reply, or a padded typed command, which no grammar grants
            return not stripped.startswith("/")
        words = stripped.split(" ", 1)
        if not stripped.startswith("/vsdd-factory:") or len(words) > 2:
            return False
        skill = words[0].removeprefix("/vsdd-factory:")
        if skill == "drive":
            return len(words) == 1 or not words[1].strip()  # bare, blanks may trail
        return skill in ("setup", "brief", "decide", "feature")

    words = ["/vsdd-factory:setup", "/vsdd-factory:brief notes.md", "/vsdd-factory:drive",
             "/vsdd-factory:drive now", "/vsdd-factory:decide brief approve",
             "/vsdd-factory:feature x intent=y",
             "extended", "No to each of the four offers.", "vsdd init --auto-allow extended",
             "/vsdd-factory:nope", "/vsdd-factory:", "/factory:drive", "",
             "   ", "vsdd config set commands.lint x", "vsdd init --auto-allow",
             " /vsdd-factory:setup", " /vsdd-factory:spec", "  /vsdd-factory:drive",
             " /vsdd-factory:drive", "/vsdd-factory:setup ", "Going on."]
    for line in words:
        assert (GC._prompt_grants(line) == "") == second_reader(line), repr(line)
    # generated lines agree too
    rng = random.Random(7)
    skills = ("setup", "brief", "drive", "decide", "feature", "spec", "nope")
    for _ in range(300):
        skill = rng.choice(skills)
        argument = rng.choice(["", " x", " y z", " "])
        line = f"/vsdd-factory:{skill}{argument}"
        if rng.random() < 0.25:
            line = " " * rng.randint(1, 2) + line
        elif rng.random() < 0.15:
            line = line + " "
        assert (GC._prompt_grants(line) == "") == second_reader(line), repr(line)


def test_starts_nothing(tmp_path, monkeypatch):
    """A `claude` first on PATH that writes a marker leaves none: the
    command starts no session."""
    pen = tmp_path / "pen"
    pen.mkdir()
    marker = pen / "marker"
    pen_program = pen / "claude"
    pen_program.write_text(f"#!/bin/sh\necho invoked >> {marker}\nexit 0\n",
                           encoding="utf-8")
    pen_program.chmod(0o755)
    run = world(tmp_path / "wr")
    import os

    environment = dict(os.environ)
    environment["PATH"] = f"{pen}:{environment.get('PATH', '')}"
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    import subprocess
    import sys

    done = subprocess.run(
        [sys.executable, "-B", str(GC.PROOFS / "green_checks.py"), str(run)],
        cwd=Path(GC.NEXT), capture_output=True, text=True, env=environment, timeout=300,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    assert not marker.exists()


def test_prompt_tie(tmp_path):
    """4.3: GC's own reader and `PB.refused_step_calls` answer the same
    count over one attempt."""
    run = world(tmp_path, refused={"attempts": [7]})
    evidence = PB.collect(run)
    attempt = {attempt.n: attempt for attempt in evidence.attempts}[7]
    mine = GC._refused_pairs(attempt)
    theirs = PB.refused_step_calls(attempt)
    assert len(mine) == len(theirs) == 1


#: The shapes of the f-string relaxations PEP 701 (Python 3.12) added, each
#: fed to the same reader the guard test walks the unit's files with, and
#: what Python 3.11 -- the hosted legs' floor -- answers for it. Measured
#: against CPython 3.11.17 on 2026-12-05: the five refused, the last read.
FLOOR_SHAPES = (
    ("multi-line", 'x = f"{len([1,\\\n2])}"', True),
    ("reused-quote", 'x = f"{d["a"]}"', True),
    ("backslash-in-field", "x = f\"{'\\n'.join(x)}\"", True),
    ("rf-multi-line", 'x = rf"{len([1,\\\n 2])}"', True),
    ("nested-same-quotes", 'x = f"{f"{1}"}"', True),
    ("nested-other-quotes", "x = f\"{f'{1}'}\"", False),
    # widen-proof-green-r4-C2-1: the shapes the fourth round's guard read
    # while the floor refuses them, each expected as CPython 3.11.17
    # answers it, and the two controls the floor reads
    ("reuse-two-levels", 'x = f"{f\'{f"{1}"}\'}"', True),
    ("reuse-as-string", 'x = f"{f\'{"a"}\'}"', True),
    ("reuse-in-triple", "x = f'{f\"{f\'\'\'{1}\'\'\'}\"}'", True),
    ("backslash-in-nested-middle", 'x = f"{f\'\\n\'}"', True),
    ("plain-newline-multiline", 'x = f"{len([1,\n2])}"', True),
    ("comment-in-field", 'x = f"""{1 # c\n}"""', True),
    ("triple-multiline-control", 'x = f"""{len([1,\n2])}"""', False),
    ("triple-reuse-control", 'x = f"""{d["a"]}"""', False),
    # widen-proof-green-r5-C1-2: a replacement field opened inside a
    # format spec that is itself inside a format spec -- CPython 3.11
    # answers `f-string: expressions nested too deeply`
    ("nested-spec-two-levels", 'x = f"{x:{y:{z}}}"', True),
    ("nested-spec-two-levels-triple", 'x = f"""{x:{y:{z}}}"""', True),
    ("nested-spec-two-levels-inner", "x = f\"{f'{x:{y:{z}}}'}\"", True),
    # widen-proof-green-r5-C2-1: the brackets of a field's own expression
    # -- a dict or a set literal, a lambda, a slice -- are the field's
    # own, and CPython 3.11.17 (measured 2026-12-07) reads each of these
    ("dict-in-field", "x = f\"{ {'a': {'b': {'c': 1}}} }\"", False),
    ("nested-dict-in-field", 'x = f"{ {1: {2: {3}}} }"', False),
    ("dict-in-spec", 'x = f"{x:{ {1: {2}}[1] }}"', False),
    ("lambda-dict-in-field", 'x = f"{(lambda a: {a: {1: {2}}})(1)}"', False),
    ("dict-comp-in-field", 'x = f"{ {k: {v: {0}} for k, v in d} }"', False),
    # co-final-product-248-C1-1: the closing half of the depth rule and the
    # inner f-string's own field list -- a `}` at a depth above 0 lowers the
    # depth, a `)` or `]` lowers it, an ended f-string pops its fields --
    # each answer measured against CPython 3.11.17 (2026-12-07)
    ("dict-closes-then-two-specs", 'x = f"{ {1:2}[1]:{y:{z}}}"', True),
    ("dict-closes-then-dict-nests", 'x = f"{ {1:2}[{a:{b:{c}}}] }"', False),
    ("slice-then-two-specs", 'x = f"{a[1:2]:{b:{c}}}"', True),
    ("paren-then-two-specs", 'x = f"{(a):{y:{z}}}"', True),
    ("inner-fstring-then-two-levels", "x = f\"{x:{f'{a}'}{y:{z}}}\"", True),
    ("inner-fstring-field-then-two-specs", "x = f\"{f'{a}':{y:{z}}}\"", True),
)


def _reused_open_quote(text: str, enclosing: list) -> str | None:
    """The quote a token of a replacement field carries that one of the
    enclosing f-strings is delimited by -- the reuse of a quote Python 3.11
    cannot read inside an f-string (its parser ends the literal at the
    first same-quote character, whatever nest it sits in) -- or None when
    the token reuses none. The refusal names the quote found in the token,
    not the innermost open one."""
    for quote, _row in enclosing:
        if quote in text:
            return quote
    return None


def _floor_refusal(source: str) -> str | None:
    """The first place in `source` that Python 3.11, the hosted legs' floor,
    refuses to read, or None when the floor reads it all. Under a floor
    interpreter the running parser refuses the shapes itself; from 3.12 on,
    where the PEP 701 parser reads them all, the guard walks the tokenizer's
    stream: until an f-string's FSTRING_END it refuses a non-triple
    f-string whose end sits on another row than its start, and inside a
    replacement field a comment, a backslash, a STRING, an FSTRING_START or
    a nested FSTRING_MIDDLE that reuses any enclosing quote, and -- the
    fallback's depth rule (widen-proof-green-r5-C1-2) -- a replacement
    field opened inside a format spec that is itself inside a format spec,
    while the brackets of a field's own expression are counted for
    themselves (widen-proof-green-r5-C2-1: a dict's or a set's braces, a
    slice's or a lambda's colon are the field's own and are no nesting).
    A nested FSTRING_MIDDLE is part of the enclosing field, so the
    comment, backslash and quote checks hold for it too; a top-level
    f-string's own literal part is no field and is skipped."""
    import ast
    import io
    import sys
    import tokenize

    if sys.version_info < (3, 12):
        try:
            ast.parse(source)
        except SyntaxError as exc:
            return f"line {exc.lineno}: {exc.msg}"
        return None

    open_fstrings: list[tuple[str, int]] = []  # (closing quote, start row)
    # per open f-string, its open replacement fields, each a
    # ["expr" | "spec", bracket depth] of its own
    fields_stack: list[list[list]] = []
    for tok in tokenize.generate_tokens(io.StringIO(source).readline):
        kind, text, start, end = tok.type, tok.string, tok.start, tok.end
        if kind == tokenize.FSTRING_END and open_fstrings:
            quote, first_row = open_fstrings.pop()
            fields_stack.pop()
            if len(quote) == 1 and end[0] != first_row:
                return (f"line {first_row}: a non-triple f-string whose "
                        f"formatted value runs to line {end[0]}")
            continue
        if kind == tokenize.FSTRING_START:
            reused = _reused_open_quote(text, open_fstrings)
            if reused is not None:
                return (f"line {start[0]}: {text} reuses the open "
                        f"{reused}")
            open_fstrings.append((text.lstrip("fFrRbBuU"), start[0]))
            fields_stack.append([])
        elif open_fstrings:
            if kind == tokenize.OP:
                # the fallback's depth rule: a replacement field opened
                # inside a format spec that is itself inside a format
                # spec -- CPython 3.11 answers `f-string: expressions
                # nested too deeply`. The brackets of the field's own
                # expression are the field's own (the bracket depth of
                # widen-proof-green-r5-C2-1): a `(`, `[` or `{` opened in
                # expression state raises the field's depth and its
                # closer lowers it, a `{` opens a field only in spec
                # state, a `:` starts a format spec only at depth 0
                # (`:=` is one token and never starts one), and a `}` at
                # depth 0 closes the field.
                cur = fields_stack[-1]
                if text == "{":
                    if not cur or cur[-1][0] == "spec":
                        cur.append(["expr", 0])
                        if sum(one[0] == "spec" for one in cur) >= 2:
                            return (f"line {start[0]}: expressions nested "
                                    f"too deeply")
                    else:
                        cur[-1][1] += 1
                elif text in ("(", "[") and cur \
                        and cur[-1][0] == "expr":
                    cur[-1][1] += 1
                elif text in (")", "]") and cur and cur[-1][1] > 0:
                    cur[-1][1] -= 1
                elif text == ":" and cur and cur[-1][0] == "expr" \
                        and cur[-1][1] == 0:
                    cur[-1][0] = "spec"
                elif text == "}" and cur:
                    if cur[-1][1] > 0:
                        cur[-1][1] -= 1
                    else:
                        cur.pop()
                continue
            if kind == tokenize.FSTRING_MIDDLE and len(open_fstrings) == 1:
                continue
            # a nested FSTRING_MIDDLE is part of the outer field: its own
            # f-string's quote is no enclosure for it
            enclosing = open_fstrings[:-1] \
                if kind == tokenize.FSTRING_MIDDLE else open_fstrings
            if kind == tokenize.COMMENT:
                return f"line {start[0]}: a comment inside an f-string"
            if "\\" in text:
                return f"line {start[0]}: a backslash inside an f-string"
            if kind in (tokenize.STRING, tokenize.FSTRING_MIDDLE):
                reused = _reused_open_quote(text, enclosing)
                if reused is not None:
                    return (f"line {start[0]}: {text} reuses the open "
                            f"{reused}")
    return None


def _floor_interpreter() -> tuple:
    """A real Python 3.11, the hosted legs' floor, as ``(command, "")``,
    or ``(None, why)``: `python3.11` from PATH, else
    `uv python find --no-python-downloads 3.11`. Never downloads and never
    installs; the callers feed sources to it on stdin."""
    import shutil

    exe = shutil.which("python3.11")
    if exe is not None:
        return exe, ""
    try:
        found = subprocess.run(
            ["uv", "python", "find", "--no-python-downloads", "3.11"],
            capture_output=True, text=True, timeout=120)
    except FileNotFoundError:
        return None, "no uv on PATH"
    if found.returncode != 0:
        return None, found.stderr.strip()
    return found.stdout.strip(), ""


def test_unit_python_parses_under_the_floor():
    """widen-proof-green-r4-py311: every Python file of the unit parses
    under the hosted legs' floor (Python 3.11). A real 3.11 interpreter
    answers whenever one is found (widen-proof-green-r5-C1-2: the whole
    file is parsed, so no construct the table of shapes lacks can slip
    through); the tokenizer walk `_floor_refusal` stands in only where no
    3.11 is found, and the assertion message says which answerer spoke.
    Measured 2026-12-05 on CPython 3.12.3: ``ast.parse(source,
    feature_version=(3, 11))`` alone ACCEPTS the f-string whose formatted
    value spans lines -- PEP 701's relaxation is not gated by
    ``feature_version``."""
    files = [Path(GC.PROOFS) / "green_checks.py",
             Path(GC.NEXT) / "tests" / "unit" / "test_proof_green_checks.py",
             Path(GC.NEXT) / "tests" / "cross" / "test_proof_drivers__proof_green.py"]
    exe, why = _floor_interpreter()
    for path in files:
        source = path.read_text(encoding="utf-8")
        if exe is None:
            refusal = _floor_refusal(source)
            assert refusal is None, (
                f"{path.name}: {refusal} (the tokenizer walk stood in: no "
                f"3.11 interpreter was found on this machine, {why})")
            continue
        done = subprocess.run(
            [exe, "-I", "-c", "import ast,sys; ast.parse(sys.stdin.read())"],
            input=source, capture_output=True, text=True, timeout=120)
        assert done.returncode == 0, (
            f"{path.name}: {done.stderr.strip()} (a real 3.11, "
            f"{exe})")


@pytest.mark.parametrize("name, source, refused", FLOOR_SHAPES,
                         ids=[shape[0] for shape in FLOOR_SHAPES])
def test_floors_five_shapes(name, source, refused):
    """The shapes of PEP 701's relaxations the fourth round's confirm and
    this round's (widen-proof-green-r4-C2-1) measured under CPython 3.11.17
    -- the refused and the read -- through the same helper the guard test
    walks the unit's files with."""
    refusal = _floor_refusal(source)
    assert (refusal is not None) == refused, f"{name}: {refusal}"


def test_floor_refusal_agrees_with_the_floor():
    """widen-proof-green-r4-C2-1: the guard's answer is the floor's own
    word. Every FLOOR_SHAPES source is fed to a real 3.11 interpreter, and
    its refusal must equal `_floor_refusal`'s. Skipped, with the reason,
    where no 3.11 interpreter is installed."""
    exe, why = _floor_interpreter()
    if exe is None:
        pytest.skip("no 3.11 interpreter on this machine: " + why)
    for name, source, refused in FLOOR_SHAPES:
        done = subprocess.run(
            [exe, "-I", "-c",
             "import ast,sys; ast.parse(sys.stdin.read())"],
            input=source, capture_output=True, text=True, timeout=120)
        floor_refused = done.returncode != 0
        walked = _floor_refusal(source)
        assert (walked is not None) == floor_refused, (
            name, walked, done.stderr.strip())
        assert floor_refused == refused, (name, done.stderr.strip())


def test_floor_reuse_refusal_names_the_reused_quote():
    """widen-proof-green-r5-C1-2: the reuse refusal names the open quote the
    token reuses -- the one found in the token, the enclosing f-string's --
    and not the innermost open one. Measured 2026-12-07: the walk under the
    venv's CPython 3.14.10 answers both sentences beside CPython 3.11.17's
    own refusals of the two shapes. The sentences are the walk's, which
    runs from Python 3.12 on: under the floor itself the running parser
    refuses both shapes in its own words (measured 2026-12-08 under
    CPython 3.11.17: `line 1: f-string: unterminated string`), so there
    the test holds exactly those words for each shape: the helper hands
    on the parser's line and message unchanged (the repair of the report
    of co-final-product-255: the test asserted the walk's sentence under
    every interpreter and was red on the hosted legs' floor)."""
    import sys

    if sys.version_info < (3, 12):
        for shape in ('x = f"{f\'{"a"}\'}"', 'x = f"{f\'{f"{1}"}\'}"'):
            refusal = _floor_refusal(shape)
            assert refusal == "line 1: f-string: unterminated string", \
                (shape, refusal)
        return
    assert _floor_refusal('x = f"{f\'{"a"}\'}"') == \
        'line 1: "a" reuses the open "'
    assert _floor_refusal('x = f"{f\'{f"{1}"}\'}"') == \
        'line 1: f" reuses the open "'


def test_again(tmp_path):
    """A second judge of the same directory answers the same report."""
    run = world(tmp_path)
    first = GC.judge(run)
    second = GC.judge(run)
    assert first == second
