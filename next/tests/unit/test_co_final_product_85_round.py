"""The round co-final-product-85 (ORCH-710, ruled way (A) on 2026-12-06
11:11): the flag choice F-CHOICE judged on an empty integration head.

What the finding held: with the local integration branch absent — or its
ref there and reading no commit id — ``integration_head`` answers ``""``,
and F-CHOICE judges neither the runbook nor the scan: a pass with nothing
measured, ``enabled = true`` and ``detected = true`` included. Measured on
the base through the play's cells on 2026-12-06: s-nobranch, s-badref,
h-nobranch and h-badref all answered head ``''``, counts 0 0 0, no
finding, and the command exited 0.

The ruling: with ``enabled = true`` an empty head is judged as the table
reads — the runbook is not on it, and, with ``detected = true``, the
patterns match nothing on it (the ``nothing_matched`` finding, titled for
the member at a hub) — while a project before its first commit
(``detected = false``) keeps its zeros. A ref that does not read is told
apart from an absent branch and is an unmeasured line, ``the integration
head cannot be read``. The bound: every project and member that HAS an
integration head answers the base's bytes.

Every world is built from the landed fixtures (``flags_plan_project``,
``hub_project``, ``story_ready``); the command runs through the shipped
``bin/vsdd`` in a single project and through the suite's dispatcher at a
hub, as the landed tests of the two shapes do.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path

from tests.unit.flags_plan_project import decision_record, proposal, project
from tests.unit.hub_project import admitted_story, caller, make_hub, vsdd
from vsdd.flags import plan_checks as PC

IDENTITY = ["-c", "user.email=factory@example.test",
            "-c", "user.name=Factory Test"]
RUNBOOK = "CLAUDE.md"
ZEROS = {"keyed": 0, "unkeyed": 0, "bypasses": 0}
RUNBOOK_TITLE = "the runbook is not on the integration head"


def _git(root, *args, check=True):
    return subprocess.run(["git", *IDENTITY, *args], cwd=root, check=check,
                          capture_output=True, text=True)


def _commit(root, rel, text):
    path = Path(root) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", f"round: {rel}")
    _git(root, "push", "-q", "origin", "HEAD:main", check=False)


def _hub(tmp_path, *, runbook_in=("api", "web")):
    """The hub world of tests/unit/test_fix_hub_flag_scan.py: the hub's
    toolchain file proposes flags with ``detected = true``, each member
    holds one read in its interface file and the runbook unless a keyword
    takes it away."""
    hub = make_hub(tmp_path)
    proposal(hub, detected=True, interface=["interface/i.py"],
             contracts=None, runbook=RUNBOOK)
    decision_record(hub)
    for name, rel in (("api", "repos/api"), ("web", "repos/web é")):
        _commit(hub / rel, "interface/i.py", f'VALUE = flag("{name}-key")\n')
        if name == "web":
            _commit(hub / rel, "lib/b.py", "FLAGS_WEB = 1\n")
        if name in runbook_in:
            _commit(hub / rel, RUNBOOK,
                    f"# {name}\nTurn the flag off in the source.\n")
    return hub


def _drop_branch(root, branch=None):
    """The play's s-nobranch construction: detach and delete the
    integration branch. At a member the branch is the pushed ``main``."""
    if branch is None:
        from vsdd.state import hub as SH

        branch = SH.site(root).branch
    _git(root, "checkout", "-q", "--detach")
    _git(root, "branch", "-D", branch)


def _break_ref(root, branch=None):
    """The play's s-badref construction: the branch's ref file holds no
    commit id."""
    if branch is None:
        from vsdd.state import hub as SH

        branch = SH.site(root).branch
    _git(root, "checkout", "-q", "--detach")
    _git(root, "pack-refs", "--all", check=False)
    packed = Path(root) / ".git" / "packed-refs"
    if packed.is_file():
        packed.write_text(
            "".join(line for line in packed.read_text().splitlines(True)
                    if not line.rstrip().endswith(f"refs/heads/{branch}")),
            encoding="utf-8")
    ref = Path(root) / ".git" / "refs" / "heads" / branch
    ref.parent.mkdir(parents=True, exist_ok=True)
    ref.write_text("this is no commit id\n", encoding="utf-8")


def _single_command(root, *args, tmp=None):
    """`vsdd gate spec --json` of a single project through the shipped
    launcher; the F- rows of the answer come back beside the exit code."""
    bin_vsdd = Path(__file__).resolve().parents[2] \
        / "plugins/vsdd-factory/bin/vsdd"
    from tests.unit.story_ready import write_caller

    marker = write_caller(root)
    home = tempfile.mkdtemp(prefix="home-", dir=str(tmp))
    done = subprocess.run(
        [str(bin_vsdd), "-C", str(root), "gate", "spec", "--json", *args],
        capture_output=True, text=True, timeout=300,
        env={**os.environ, "HOME": home, "VSDD_CALLER": marker},
        stdin=subprocess.DEVNULL)
    answer = json.loads(done.stdout)
    rows = [one for one in answer.get("findings", [])
            if str(one.get("key", "")).startswith("F-")]
    return done.returncode, answer, rows


def _hub_command(hub, tmp_path):
    """`vsdd gate spec --only flags --json` at the hub, the cycle already
    open, as tests/unit/test_fix_hub_flag_scan.py runs it."""
    code, out, _err = vsdd(hub, "gate", "spec", "--only", "flags", "--json",
                           key=caller(hub),
                           tmp=Path(tempfile.mkdtemp(dir=str(tmp_path))))
    answer = json.loads(out)
    rows = [one for one in answer.get("findings", [])
            if str(one.get("key", "")).startswith("F-")]
    return code, answer, rows


def _open_cycle(hub, tmp_path):
    """The cycle the spec gate refuses to run without. Before the member's
    ref is bent: the story's opening fetches, and a fetch meets a broken
    ref."""
    home = Path(tempfile.mkdtemp(dir=str(tmp_path)))
    admitted_story(hub, home, story="S-1.01", repo="api")


# ------------------------------------------------- an absent branch, judged ---


def test_s_nobranch_the_runbook_is_judged(tmp_path):
    """A single project, flags proposed, integration branch deleted: the
    zeros stay (the project may not have committed yet) and the runbook is
    judged as the table reads — not on the integration head; the command
    no longer passes with nothing measured."""
    root = project(tmp_path)
    _drop_branch(root)
    outcome = PC.choice(root)
    assert outcome.metrics["head"] == "", outcome.metrics
    assert outcome.metrics["counts"] == ZEROS, outcome.metrics
    assert outcome.metrics["unmeasured"] == [], outcome.metrics
    keys = [one["key"] for one in outcome.findings]
    assert [key.split(":")[1] for key in keys] == ["runbook"], outcome.findings
    assert outcome.findings[0]["title"] == \
        "the runbook 'docs/runbook.md' is not on the integration head", \
        outcome.findings
    code, _answer, rows = _single_command(root, "--only", "flags",
                                          tmp=tmp_path)
    assert code == 1, rows
    assert [one["title"] for one in rows] == \
        ["the runbook 'docs/runbook.md' is not on the integration head"], rows
    whole, _answer, _rows = _single_command(root, tmp=tmp_path)
    assert whole == 1, _rows


def test_s_nobranch_detected_true_adds_nothing_matched(tmp_path):
    """``detected = true`` and no integration head: the empty head is an
    empty tree — the patterns match nothing on it, so the nothing_matched
    finding stands beside the runbook's, at counts of zeros."""
    root = project(tmp_path)
    proposal(root, detected=True)
    decision_record(root)
    _drop_branch(root)
    outcome = PC.choice(root)
    assert outcome.metrics["head"] == "", outcome.metrics
    assert outcome.metrics["counts"] == ZEROS, outcome.metrics
    keys = [one["key"].split(":")[1] for one in outcome.findings]
    assert keys == ["runbook", "nothing_matched"], outcome.findings
    assert outcome.findings[1]["title"] == \
        ("detected = true and the read and bypass patterns match nothing "
         "on the integration head"), outcome.findings
    code, _answer, rows = _single_command(root, "--only", "flags",
                                          tmp=tmp_path)
    assert code == 1, rows
    assert len(rows) == 2, rows


# ---------------------------------------------------- an unreadable ref era ---


def test_s_badref_an_unreadable_ref_is_unmeasured(tmp_path):
    """A ref file that holds no commit id is not the branch's absence: the
    head cannot be measured, the line says so, the counts are held back
    and no clause guesses at what the head holds."""
    root = project(tmp_path)
    _break_ref(root)
    outcome = PC.choice(root)
    assert outcome.metrics["head"] == "", outcome.metrics
    assert outcome.metrics["counts"] is None, outcome.metrics
    lines = outcome.metrics["unmeasured"]
    assert len(lines) == 1, outcome.metrics
    assert lines[0].startswith("the integration head cannot be read:"), lines
    assert "reads no commit id" in lines[0], lines
    assert len(outcome.findings) == 1, outcome.findings
    assert outcome.findings[0]["key"].startswith("F-CHOICE:unmeasured:"), \
        outcome.findings
    assert "the integration head cannot be read" \
        in outcome.findings[0]["observed"], outcome.findings
    code, _answer, rows = _single_command(root, "--only", "flags",
                                          tmp=tmp_path)
    assert code == 1, rows
    assert len(rows) == 1, rows
    assert rows[0]["key"].startswith("F-CHOICE:unmeasured:"), rows


def test_h_badref_is_titled_for_the_member(tmp_path):
    """api's integration ref does not read: the unmeasured line is filed
    under api's name, web is measured, and the hub's command fails by
    api's unmeasured line — no more exit 0 with a member unmeasured."""
    hub = _hub(tmp_path)
    _open_cycle(hub, tmp_path)
    _break_ref(hub / "repos" / "api", branch="main")
    out_api = PC.choice(hub, repo="api")
    assert out_api.metrics["head"] == "", out_api.metrics
    assert out_api.metrics["counts"] is None, out_api.metrics
    lines = out_api.metrics["unmeasured"]
    assert len(lines) == 1, out_api.metrics
    assert lines[0].startswith("the integration head cannot be read:"), lines
    out_web = PC.choice(hub, repo="web")
    assert out_web.metrics["unmeasured"] == [], out_web.metrics
    assert out_web.metrics["counts"] == \
        {"keyed": 1, "unkeyed": 0, "bypasses": 1}, out_web.metrics
    code, answer, rows = _hub_command(hub, tmp_path)
    assert code == 1, rows
    assert len(rows) == 1, answer
    assert rows[0]["key"].startswith("F-CHOICE:unmeasured:"), rows
    assert "the integration head cannot be read" in rows[0]["observed"], rows
    assert str(rows[0]["title"]).startswith("api: "), rows
    flags = (answer.get("metrics") or {}).get("flags") or {}
    assert len(flags.get("unmeasured") or ()) == 1, flags


# --------------------------------------------------------------- a hub cell ---


def test_h_nobranch_is_titled_for_the_member(tmp_path):
    """api's integration branch is deleted: api's answer holds the runbook
    finding and, ``detected = true``, the nothing_matched finding, both
    titled for api at the command; web's measured counts stand."""
    hub = _hub(tmp_path)
    _open_cycle(hub, tmp_path)
    _drop_branch(hub / "repos" / "api", branch="main")
    out_api = PC.choice(hub, repo="api")
    assert out_api.metrics["head"] == "", out_api.metrics
    assert out_api.metrics["counts"] == ZEROS, out_api.metrics
    keys = [one["key"].split(":")[1] for one in out_api.findings]
    assert keys == ["runbook", "nothing_matched"], out_api.findings
    out_web = PC.choice(hub, repo="web")
    assert out_web.metrics["unmeasured"] == [], out_web.metrics
    assert out_web.metrics["counts"] == \
        {"keyed": 1, "unkeyed": 0, "bypasses": 1}, out_web.metrics
    code, answer, rows = _hub_command(hub, tmp_path)
    assert code == 1, rows
    assert [one["title"] for one in rows] == [
        "api: the runbook 'CLAUDE.md' is not on the integration head",
        "api: detected = true and the read and bypass patterns match "
        "nothing on the integration head"], rows
    flags = (answer.get("metrics") or {}).get("flags") or {}
    assert flags.get("members") == ["api", "web"], flags
    assert flags.get("unmeasured") == [], flags


# ---------------------------------------------------------------- the bound ---


def test_bound_single_and_hub_heads_stand_unmoved(tmp_path):
    """Every project and member that HAS an integration head answers the
    base's bytes: heads stand, the counts are measured, no finding, and
    the commands pass."""
    root = project(tmp_path)
    from vsdd.state import hub as SH

    head = _git(root, "rev-parse", SH.site(root).branch).stdout.strip()
    outcome = PC.choice(root)
    assert outcome.metrics["head"] == head, outcome.metrics
    assert list(outcome.findings) == [], outcome.findings
    assert outcome.metrics["counts"] == \
        {"keyed": 1, "unkeyed": 0, "bypasses": 0}, outcome.metrics
    assert outcome.metrics["unmeasured"] == [], outcome.metrics
    code, _answer, rows = _single_command(root, "--only", "flags",
                                          tmp=tmp_path)
    assert code == 0, rows
    assert rows == [], rows
    hub = _hub(tmp_path)
    out_api = PC.choice(hub, repo="api")
    assert out_api.metrics["unmeasured"] == [], out_api.metrics
    assert list(out_api.findings) == [], out_api.findings
    assert out_api.metrics["counts"] == \
        {"keyed": 1, "unkeyed": 0, "bypasses": 0}, out_api.metrics
    out_web = PC.choice(hub, repo="web")
    assert out_web.metrics["counts"] == \
        {"keyed": 1, "unkeyed": 0, "bypasses": 1}, out_web.metrics
    _open_cycle(hub, tmp_path)
    code, answer, rows = _hub_command(hub, tmp_path)
    assert code == 0, (rows, answer)
    assert rows == [], rows


# ------------------------------------------------- the twelve ref spellings ---


def _pack_missing_or_tree(root, branch, kind):
    """The packed spellings: the branch packed, then its id in
    packed-refs swapped for a tree's id or for an id whose object is gone
    (the loose ref file is gone with the pack)."""
    _git(root, "checkout", "-q", "--detach")
    _git(root, "pack-refs", "--all", check=False)
    packed = Path(root) / ".git" / "packed-refs"
    tree = _git(root, "rev-parse", "HEAD^{tree}").stdout.strip()
    sha = tree if kind == "tree" else "1" * 40
    lines = []
    for line in packed.read_text(encoding="utf-8").splitlines(True):
        if line.rstrip().endswith(f" refs/heads/{branch}"):
            lines.append(f"{sha} refs/heads/{branch}\n")
        elif line.startswith("^"):
            pass
        else:
            lines.append(line)
    packed.write_text("".join(lines), encoding="utf-8")


def test_the_twelve_ref_spellings(tmp_path):
    """One differential table over the twelve spellings of the
    integration branch's ref (ORCH-710, C1-1), through PC.choice: the
    absent branch, the unborn orphan and the dangling symbolic ref keep
    the empty-head findings (the runbook's, at zeros, no unmeasured
    line); every ref that is there and reads no commit id — loose or
    packed, a tree's id, an id whose object is gone, zero bytes, a blank
    line, a file that is not UTF-8, text — answers the unmeasured line
    with the counts held back; the standing head is byte-equal to the
    bound. Measured on the base 5ab7e497 on 2026-12-06: loose-zero,
    loose-blank, loose-nonutf8, packed-missing and packed-tree answered
    the absent branch's runbook finding at zeros — the five cells this
    fix moves."""
    from vsdd.state import hub as SH

    def ref_file(root, branch):
        return Path(root) / ".git" / "refs" / "heads" / branch

    def mutate_loose(content):
        def mutate(root, branch):
            ref_file(root, branch).write_bytes(content)
        return mutate

    def mutate_loose_tree(root, branch):
        ref_file(root, branch).write_bytes(
            _git(root, "rev-parse", "HEAD^{tree}").stdout.strip().encode()
            + b"\n")

    def mutate_absent(root, branch):
        _git(root, "branch", "-D", branch)

    def mutate_unborn(root, branch):
        _git(root, "branch", "-D", branch)
        _git(root, "symbolic-ref", "HEAD", f"refs/heads/{branch}")

    def mutate_dangling(root, branch):
        _git(root, "branch", "-D", branch)
        _git(root, "symbolic-ref", f"refs/heads/{branch}",
            "refs/heads/nowhere")

    table = [
        ("standing", None),
        ("absent", mutate_absent),
        ("unborn orphan", mutate_unborn),
        ("dangling symbolic ref", mutate_dangling),
        ("loose text", mutate_loose(b"this is no commit id\n")),
        ("loose zero bytes", mutate_loose(b"")),
        ("loose blank line", mutate_loose(b"\n")),
        ("loose non-UTF-8", mutate_loose(b"\xff\xfd")),
        ("loose missing object", mutate_loose(b"1" * 40)),
        ("loose tree id", mutate_loose_tree),
        ("packed missing object", "packed-missing"),
        ("packed tree id", "packed-tree"),
    ]
    for name, mutate in table:
        home = tmp_path / name.replace(" ", "_").replace("-", "_")
        root = project(home)
        branch = SH.site(root).branch
        if mutate == "packed-missing":
            _pack_missing_or_tree(root, branch, "missing")
        elif mutate == "packed-tree":
            _pack_missing_or_tree(root, branch, "tree")
        elif mutate is not None:
            _git(root, "checkout", "-q", "--detach")
            mutate(root, branch)
        outcome = PC.choice(root)
        head = outcome.metrics["head"]
        counts = outcome.metrics["counts"]
        unmeasured = outcome.metrics["unmeasured"]
        keys = [one["key"] for one in outcome.findings]
        if name == "standing":
            want = _git(root, "rev-parse", branch).stdout.strip()
            assert head == want, (name, outcome.metrics)
            assert counts == {"keyed": 1, "unkeyed": 0, "bypasses": 0}, \
                (name, outcome.metrics)
            assert unmeasured == [], (name, outcome.metrics)
            assert keys == [], (name, outcome.findings)
        elif name in ("absent", "unborn orphan", "dangling symbolic ref"):
            assert head == "", (name, outcome.metrics)
            assert counts == ZEROS, (name, outcome.metrics)
            assert unmeasured == [], (name, outcome.metrics)
            assert [key.split(":")[1] for key in keys] == ["runbook"], \
                (name, outcome.findings)
        else:
            assert head == "", (name, outcome.metrics)
            assert counts is None, (name, outcome.metrics)
            assert len(unmeasured) == 1, (name, outcome.metrics)
            assert unmeasured[0].startswith(
                "the integration head cannot be read:"), (name, unmeasured)
            assert "reads no commit id" in unmeasured[0], (name, unmeasured)
            assert [key.split(":")[1] for key in keys] == ["unmeasured"], \
                (name, outcome.findings)


# ------------------------------------------------------------------ the row ---


def test_the_row_says_the_empty_head_judging():
    """The F-CHOICE row of tables/flag-checks.toml says the judging the
    code now holds: the empty head of an absent integration branch and the
    ref that reads no commit id."""
    import tomllib

    from tests.design import design_path

    table = tomllib.loads(
        design_path("tables/flag-checks.toml").read_text(encoding="utf-8"))
    refuses = " ".join(table["F-CHOICE"]["refuses"].split())
    assert "integration branch is absent" in refuses, refuses
    assert "reads no commit id" in refuses, refuses
    assert "unmeasured" in refuses, refuses


# ------------------------------------------------ the reader's three guards ---
# (co-final-product-85-C2-1: tests only. The second pass told a ref apart by
# three branches of ``integration_head`` that no test reached; each is held
# here through PC.choice, and a row of the table takes each out.)


def _is_the_unmeasured_head(outcome, name):
    assert outcome.metrics["head"] == "", (name, outcome.metrics)
    assert outcome.metrics["counts"] is None, (name, outcome.metrics)
    lines = outcome.metrics["unmeasured"]
    assert len(lines) == 1, (name, outcome.metrics)
    assert lines[0].startswith("the integration head cannot be read:"), \
        (name, lines)
    assert [one["key"].split(":")[1] for one in outcome.findings] \
        == ["unmeasured"], (name, outcome.findings)


def test_a_third_failure_of_the_unpeeled_verify_is_unmeasured(
        tmp_path, monkeypatch):
    """The ruled guard: a git call that tells the unreadable ref from the
    absent branch and fails for a third reason is an unmeasured line too,
    never a pass. The integration branch is absent, so the peeled verify
    exits 1 by itself; the unpeeled verify is made to fail with exit 128
    (a stand-in for ``vsdd.state.gitrun.git`` that answers every other
    call with the real one). The choice says the head cannot be read and
    holds the counts back; read as the branch's absence it would answer
    the runbook finding at zeros."""
    from vsdd.state import gitrun
    from vsdd.state import hub as SH

    root = project(tmp_path)
    branch = SH.site(root).branch
    _drop_branch(root, branch)
    real = gitrun.git
    asked = []

    def stand_in(cwd, *args, **kwargs):
        if args == ("rev-parse", "--verify", "--quiet",
                    f"refs/heads/{branch}"):
            asked.append(args)
            raise gitrun.GitError(
                "git rev-parse --verify --quiet exited 128: a third failure",
                128, "fatal: a third failure")
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", stand_in)
    outcome = PC.choice(root)
    assert len(asked) == 1, asked
    _is_the_unmeasured_head(outcome, "a third failure")
    assert "a third failure" in outcome.metrics["unmeasured"][0], \
        outcome.metrics


def test_a_ref_file_that_cannot_be_read_is_unmeasured(tmp_path):
    """A loose ref file of mode 000: git reads no commit id from it and the
    reader cannot open it either. The ref is there, so the head cannot be
    measured; read as the branch's absence it would answer the runbook
    finding at zeros. Root reads any file, so the world cannot be built by
    root."""
    import pytest
    from vsdd.state import hub as SH

    if os.geteuid() == 0:
        pytest.skip("root reads a file of mode 000")
    root = project(tmp_path)
    branch = SH.site(root).branch
    _break_ref(root, branch)
    ref = Path(root) / ".git" / "refs" / "heads" / branch
    ref.write_text(_git(root, "rev-parse", "HEAD").stdout, encoding="utf-8")
    ref.chmod(0)
    try:
        outcome = PC.choice(root)
    finally:
        ref.chmod(0o644)
    _is_the_unmeasured_head(outcome, "mode 000")
    assert "reads no commit id" in outcome.metrics["unmeasured"][0], \
        outcome.metrics


def test_a_folder_in_the_refs_place_is_the_absent_branch(tmp_path):
    """The integration branch deleted and a branch ``<integration>/x``
    made: ``refs/heads/<integration>`` is a folder, and no ref of that name
    is there. It is the absent branch (the runbook finding at zeros, no
    unmeasured line), never a ref that reads no commit id."""
    from vsdd.state import hub as SH

    root = project(tmp_path)
    branch = SH.site(root).branch
    _drop_branch(root, branch)
    _git(root, "branch", f"{branch}/x", "HEAD")
    assert (Path(root) / ".git" / "refs" / "heads" / branch).is_dir()
    outcome = PC.choice(root)
    assert outcome.metrics["head"] == "", outcome.metrics
    assert outcome.metrics["counts"] == ZEROS, outcome.metrics
    assert outcome.metrics["unmeasured"] == [], outcome.metrics
    assert [one["key"].split(":")[1] for one in outcome.findings] \
        == ["runbook"], outcome.findings
