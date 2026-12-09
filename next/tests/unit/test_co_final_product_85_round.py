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

import inspect
import json
import os
import pytest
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


# -------------------------------------------- a symbolic ref, asked of git ---
# (co-final-product-85-C2-2: the reader asks git whether the branch's ref
# stands and what it is; the loose file's bytes no longer say. One dangling
# symbolic ref answers one way in its three spellings, and a chain of
# symbolic refs that ends in a ref that is there and reads no commit id is
# the unmeasured line. Measured on git 2.43.0 and on the floor 2.34.1:
# `git symbolic-ref --quiet` exits 0 for each spelling of the dangling ref
# and prints refs/heads/nowhere, and exits 128 "No such ref" where it reads
# no ref at all.)


def test_the_three_symbolic_spellings_are_one_dangling_answer(tmp_path):
    """One dangling symbolic ref, three spellings — spaced, none and a tab
    after ``ref:``: the absent branch's findings at zeros, no unmeasured
    line, the way the reader answers the spaced spelling. Git reads the
    three spellings as the same ref; the bytes test read the other two as
    refs that read no commit id."""
    for name, spelling in (("none", b"ref:refs/heads/nowhere\n"),
                           ("tab", b"ref:\trefs/heads/nowhere\n"),
                           ("spaced", b"ref: refs/heads/nowhere\n")):
        from vsdd.state import hub as SH

        root = project(tmp_path / name)
        branch = SH.site(root).branch
        _git(root, "checkout", "-q", "--detach")
        (Path(root) / ".git" / "refs" / "heads" / branch).write_bytes(
            spelling)
        outcome = PC.choice(root)
        assert outcome.metrics["head"] == "", (name, outcome.metrics)
        assert outcome.metrics["counts"] == ZEROS, (name, outcome.metrics)
        assert outcome.metrics["unmeasured"] == [], (name, outcome.metrics)
        assert [one["key"].split(":")[1] for one in outcome.findings] \
            == ["runbook"], (name, outcome.findings)


def test_a_symbolic_ref_to_a_ref_of_text_is_unmeasured(tmp_path):
    """A symbolic ref whose target is there and reads no commit id —
    ``ref: refs/heads/cfp85-other`` and the target holds text: the chain
    ends in a ref that is there and reads no commit id, so the choice
    holds the counts back and says the head cannot be read, never the
    absent branch's zeros (co-final-product-85-C2-2, over ORCH-710)."""
    from vsdd.state import hub as SH

    root = project(tmp_path)
    branch = SH.site(root).branch
    _git(root, "checkout", "-q", "--detach")
    heads = Path(root) / ".git" / "refs" / "heads"
    (heads / "cfp85-other").write_bytes(b"garbage\n")
    (heads / branch).write_bytes(b"ref: refs/heads/cfp85-other\n")
    outcome = PC.choice(root)
    _is_the_unmeasured_head(outcome, "a symbolic ref to a ref of text")
    assert "reads no commit id" in outcome.metrics["unmeasured"][0], \
        outcome.metrics


def test_an_unreachable_refs_folder_is_unmeasured(tmp_path):
    """The folder ``refs/heads`` of mode 000, the branch's ref inside it
    sound: no Python of the product may mistake the branch for absent on
    that account — the unmeasured line. Measured on git 2.43.0: git's own
    ``symbolic-ref --quiet`` exits 128 "No such ref" here, before any
    stat of the reader's own, so the answer is the same on 3.11 to 3.15
    and no branch of the reader depends on whether ``Path.is_file``
    raises (it swallows the error from 3.13 on and raises it before).
    Root searches any folder, so the world cannot be built by root."""
    import pytest
    from vsdd.state import hub as SH

    if os.geteuid() == 0:
        pytest.skip("root searches a folder of mode 000")
    root = project(tmp_path)
    branch = SH.site(root).branch
    _break_ref(root, branch)
    ref = Path(root) / ".git" / "refs" / "heads" / branch
    ref.write_text(_git(root, "rev-parse", "HEAD").stdout, encoding="utf-8")
    heads = ref.parent
    heads.chmod(0)
    try:
        outcome = PC.choice(root)
    finally:
        heads.chmod(0o755)
    _is_the_unmeasured_head(outcome, "a folder of mode 000")
    assert "reads no commit id" in outcome.metrics["unmeasured"][0], \
        outcome.metrics


def test_a_packed_line_with_no_id_is_unmeasured(tmp_path):
    """A packed-refs line that names the integration ref and holds no id,
    no loose file beside it: git's two verifies exit 1 and git's listing
    answers nothing at all, yet the ref stands — the unmeasured line,
    never the absent branch's zeros (co-final-product-85-C2-2). The line
    is put where the refname sorts, as git's own pack-refs writes the
    file."""
    from vsdd.state import hub as SH

    root = project(tmp_path)
    branch = SH.site(root).branch
    _git(root, "checkout", "-q", "--detach")
    _git(root, "pack-refs", "--all")
    packed = Path(root) / ".git" / "packed-refs"
    lines = [f"this-is-no-id refs/heads/{branch}\n"
             if line.rstrip().endswith(f" refs/heads/{branch}") else line
             for line in packed.read_text().splitlines(True)]
    packed.write_text("".join(lines), encoding="utf-8")
    assert not (Path(root) / ".git" / "refs" / "heads" / branch).is_file()
    outcome = PC.choice(root)
    _is_the_unmeasured_head(outcome, "a packed line with no id")
    assert "reads no commit id" in outcome.metrics["unmeasured"][0], \
        outcome.metrics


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


def test_a_failing_check_ref_format_is_unmeasured(tmp_path, monkeypatch):
    """The ruled guard of ORCH-1061: a fault of `git check-ref-format`
    alone (a timeout, a signal) is not exit 1, and exit 1 is all the
    absent branch is — the stand-in answers only the check-ref-format
    call with exit 128 and passes every other call to the real git. With
    the re-raise out the failed check reads as a name that can be no
    branch and the absent branch's zeros are answered where the counts
    are withheld."""
    from vsdd.state import gitrun
    from vsdd.state import hub as SH

    root = project(tmp_path)
    branch = SH.site(root).branch
    _drop_branch(root, branch)
    real = gitrun.git
    asked = []

    def stand_in(cwd, *args, **kwargs):
        if args == ("check-ref-format", f"refs/heads/{branch}"):
            asked.append(args)
            raise gitrun.GitError(
                "git check-ref-format exited 128: a third failure",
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


# -------------------------------------- the standing question's own arms ---
# (co-final-product-122-C1-2, co-final-product-122-C1-3: the loose-file
# arms of ``_ref_stands`` are reached by no world git builds by itself —
# git answers a regular ref file "No such ref" (exit 128) before the
# reader's stat — so each arm is held through PC.choice with ``Path.stat``
# standing in for the file system, and a row of the table takes each out.
# A name under a plain file is the branch's absence, as git reads
# ENOTDIR: measured on 2.43.0, both verifies and ``symbolic-ref
# --quiet`` exit 1 there.)


def _stat_standing_in(real_stat, suffix, answer):
    """``Path.stat``'s stand-in for the guards below: a path that ends in
    ``suffix`` gets ``answer()`` (which may raise), whatever else the
    caller hands; every other path goes to the real ``Path.stat`` with
    the caller's own arguments. It takes what the method takes: on
    Python 3.11 to 3.13 pathlib's own ``lstat`` and ``is_symlink`` hand
    ``Path.stat`` ``follow_symlinks=False`` (measured), and a stand-in of
    ``self`` alone ended three tests in a TypeError before any assertion
    once the state tree's walk asked ``is_symlink`` (ORCH-1608)."""

    def fake_stat(self, *args, **kwargs):
        if str(self).endswith(suffix):
            return answer()
        return real_stat(self, *args, **kwargs)

    return fake_stat


def test_the_stand_in_takes_what_path_stat_takes(tmp_path, monkeypatch):
    """ORCH-1608, held on every Python: laid over ``Path.stat``, the
    stand-in is asked as 3.11's pathlib asks it. A link asked with
    ``follow_symlinks=False`` answers the link itself, asked plainly the
    file it points to, and the named path answers the planted answer
    either way. With the stand-in narrowed to ``self`` alone the keyword
    is refused; with the arguments dropped the link reads as its file.
    And this file's syntax tree is walked: the method's name stands as a
    string (the bare name, or a dotted one that ends in it) only as the
    argument a call of the helper follows, no keyword argument and no
    assigned attribute bears it, and every call of the helper is handed
    ``Path.stat`` first. Two families bind beside those, the class of
    the second look, one mutant a cell and every cell walked by the
    same rules: the two names the walk relies on, the helper's and
    ``Path``, may be bound only where the module binds them (no stored
    or deleted name, nested def or class, argument, import alias or
    ``except ... as`` of either name), and the real method may not be
    narrowed in place: nothing stored on or deleted from an attribute
    of ``.stat``, and an attribute load that ends in ``.stat`` stands
    only as a call's own func, as the base of a further attribute
    load, as the helper's first argument or as an argument of a call
    named ``signature`` (``inspect.signature`` in this file) — as an
    assigned or walrus value, a keyword's value, a container's element
    or the argument of any other call, named or keyed, it reads as a
    narrowing. Every site that lays the stand-in binds
    ``inspect.signature(Path.stat)`` with ``follow_symlinks=False``
    twice. Each of the three guards binds before the laying and while
    the stand-in stands. This test binds before the laying and, the
    second time, behind the undo and the landed assertion: that
    binding binds the method as the undo restores it, not the
    stand-in, and refuses no narrow form of the stand-in; a row that
    narrows the stand-in is read by the landed assertion first, with
    its landed message (ruled at the seal of co-final-product-347).
    In each of the three guards, right behind the laying the laid
    method is called once on a path outside the suffix with the
    keyword: the call runs through the helper's stand-in into whatever
    it wraps, so a narrow method the helper wraps raises the TypeError
    on 3.14 as on 3.11, whoever laid it and however it is spelled.
    Each binding reads what stands at its own line and nothing laid
    behind it; what stands above a binding it refuses on 3.14 and 3.11
    alike: above the first, a narrow stand-in laid through the
    ``pathlib`` module by a name made at run time, which the helper
    would wrap; above a guard's second, the method's code narrowed in
    place, and a narrow form laid over the helper's stand-in by a name
    or a dotted target made at run time. Seen by the walk, each
    measured to
    fail a guard on Python 3.11 by the TypeError while this file passed
    on 3.14 before it: the helper's name bound anew inside a guard,
    ``Path`` shadowed inside a guard by a narrower class so that the
    helper is handed that class's ``stat`` under the spelling
    ``Path.stat``, and a ``setattr`` over an attribute of ``Path.stat``
    such as its ``__code__``, by position or by keyword, direct or
    through an alias — and, since the remainder of ORCH-1738 was cured
    (ORCH-1854), the method's own ``__setattr__`` or ``__delattr__``
    called on a chain that ends in it, and the method handed to a call
    named ``signature`` that is not ``inspect``'s: the exemption stands
    for ``inspect.signature`` alone. HELD on 3.14 now, by the probe
    behind the laying or by the walk, each measured green here and on
    the guards before the cure: a narrow stand-in laid by a function of
    another module, or the method's code narrowed through a name made
    at run time, between a site's first binding and its laying; the
    method's own ``__setattr__`` called on it between the bindings; a
    ``signature``-named call that is not ``inspect``'s. NOT HELD on
    3.14, named and not promised: a laying behind the last probe and
    before the guard's own call, and a stand-in laid and wrapped wholly
    inside another file's own source. On 3.11 the hosted measure reads
    these, the leg unit (ubuntu-latest, py3.11, unit-1)."""
    import ast
    import stat
    import types

    plain = tmp_path / "plain.txt"
    plain.write_text("x", encoding="utf-8")
    link = tmp_path / "link"
    link.symlink_to(plain)
    named = tmp_path / "named" / "nothing-stands-here"
    planted = types.SimpleNamespace(st_mode=0o100644)
    itself, pointed = os.lstat(link), os.stat(plain)
    # the two bindings every laying site makes: the signature of the
    # method as it stands before the laying, and — behind the landed
    # assertion, so a row that narrows the stand-in is read by the
    # assertion first, with its landed message (ruled at the seal of
    # co-final-product-347) — the signature of the method as the undo
    # restores it. The asks are this site's probe: each call of the laid
    # method with the keyword runs through the stand-in into whatever it
    # wraps, as the guards' own probe behind the laying does.
    inspect.signature(Path.stat).bind_partial(follow_symlinks=False)
    monkeypatch.setattr(Path, "stat", _stat_standing_in(
        Path.stat, "/named/nothing-stands-here", lambda: planted))
    asks = {"link, not followed": (link, {"follow_symlinks": False}),
            "link, plainly": (link, {}),
            "named, not followed": (named, {"follow_symlinks": False}),
            "named, plainly": (named, {})}
    got = {}
    for name, (path, keywords) in asks.items():
        try:
            got[name] = path.stat(**keywords)
        except (TypeError, OSError) as error:
            got[name] = f"refused: {error!r}"
    monkeypatch.undo()
    assert [name for name in got if isinstance(got[name], str)] == [], got
    inspect.signature(Path.stat).bind_partial(follow_symlinks=False)
    assert stat.S_ISLNK(got["link, not followed"].st_mode), got
    assert got["link, not followed"].st_ino == itself.st_ino, got
    assert got["link, plainly"].st_ino == pointed.st_ino != itself.st_ino, got
    assert got["named, not followed"] is planted, got
    assert got["named, plainly"] is planted, got
    # the method's name is read off the object: as a string here it is astray
    method, helper = os.stat.__name__, _stat_standing_in.__name__

    def made(node):
        return isinstance(node, ast.Call) and \
            getattr(node.func, "id", "") == helper

    # the dotted chain of an attribute node, innermost name last
    def chained(node):
        parts = []
        while isinstance(node, ast.Attribute):
            parts.append(node.attr)
            node = node.value
        return list(reversed(parts))

    names = (helper, "Path")

    # the walk over one tree: where the method's name stands astray, where
    # either name is bound anew than where the module binds it, and where
    # the real method is narrowed in place
    def scan(tree):
        nodes = list(ast.walk(tree))
        followed = {id(before) for node in nodes if isinstance(node, ast.Call)
                    for before, arg in zip(node.args, node.args[1:])
                    if made(arg)}
        own_def = None
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                    and node.name == helper and own_def is None:
                own_def = id(node)
        # the module binds Path by its own bare import of it
        own_alias = {id(one) for node in tree.body
                     if isinstance(node, ast.ImportFrom)
                     for one in node.names
                     if one.name == "Path" and one.asname is None}
        # where the real method may stand as a value: as a call's own
        # func, as the base of a further attribute load, as the helper's
        # first argument, or as the argument of inspect.signature. An
        # attribute load that ends in the method's name anywhere else —
        # an assigned or walrus value, a keyword's value, a container's
        # element, another call's argument, named or keyed alike — reads
        # as a narrowing of the real method in place.
        standing = set()
        for node in nodes:
            if isinstance(node, ast.Call):
                standing.add(id(node.func))
                if made(node) and node.args:
                    standing.add(id(node.args[0]))
                if isinstance(node.func, ast.Attribute) \
                        and node.func.attr == "signature" \
                        and isinstance(node.func.value, ast.Name) \
                        and node.func.value.id == "inspect":
                    for one in node.args:
                        standing.add(id(one))
                    for one in node.keywords:
                        standing.add(id(one.value))
            elif isinstance(node, ast.Attribute):
                standing.add(id(node.value))
        astray, bound, narrowed = [], [], []
        for node in nodes:
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                found = id(node) not in followed and (
                    node.value == method
                    or node.value.endswith("." + method))
                if found:
                    astray.append(node.lineno)
            elif isinstance(node, ast.keyword):
                if node.arg == method:
                    astray.append(node.lineno)
            elif isinstance(node, ast.Call):
                if made(node) and [ast.unparse(arg) for arg in
                                   node.args[:1]] != ["Path." + method]:
                    astray.append(node.lineno)
                # the method's own call: __setattr__ or __delattr__ called
                # on a chain that ends in the method reads as a narrowing,
                # though the chain itself stands as a further load's base
                if isinstance(node.func, ast.Attribute) \
                        and node.func.attr in ("__setattr__",
                                               "__delattr__") \
                        and chained(node.func.value)[-1:] == [method]:
                    narrowed.append(node.func.value.lineno)
            elif isinstance(node, ast.Attribute):
                if isinstance(node.ctx, ast.Load):
                    if chained(node)[-1:] == [method] \
                            and id(node) not in standing:
                        narrowed.append(node.lineno)
                elif node.attr == method:
                    astray.append(node.lineno)
                elif method in chained(node)[:-1]:
                    narrowed.append(node.lineno)
            elif isinstance(node, ast.Subscript):
                if isinstance(node.ctx, (ast.Store, ast.Del)) and \
                        method in chained(node.value):
                    narrowed.append(node.lineno)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef,
                                   ast.ClassDef)):
                if node.name in names and id(node) != own_def:
                    bound.append((node.name, node.lineno))
            elif isinstance(node, ast.Name):
                if node.id in names and isinstance(
                        node.ctx, (ast.Store, ast.Del)):
                    bound.append((node.id, node.lineno))
            elif isinstance(node, ast.arg):
                if node.arg in names:
                    bound.append((node.arg, node.lineno))
            elif isinstance(node, ast.alias):
                if (node.asname or node.name) in names \
                        and id(node) not in own_alias:
                    bound.append((node.asname or node.name, node.lineno))
            elif isinstance(node, ast.ExceptHandler):
                if node.name in names:
                    bound.append((node.name, node.lineno))
            elif isinstance(node, (ast.MatchAs, ast.MatchStar)):
                if node.name in names:
                    bound.append((node.name, node.lineno))
            elif isinstance(node, ast.MatchMapping):
                if node.rest in names:
                    bound.append((node.rest, node.lineno))
        return astray, bound, narrowed

    astray, bound, narrowed = scan(ast.parse(
        Path(__file__).read_text(encoding="utf-8")))
    assert astray == [], \
        f"Path.stat laid over by other than {helper}(Path.stat, ...): {astray}"
    assert bound == [], \
        f"a name of the walk bound anew in this file: {bound}"
    assert narrowed == [], \
        f"the real Path.stat narrowed in place: {narrowed}"

    # the class, one mutant a cell: the ways either name can be bound anew
    # in this file and the ways the real method can be narrowed in place
    # that the walk reads (the docstring names the ways it does not), each
    # cell walked by the same rules this walk lays on the file. The
    # cells that carry a stand-in of self alone put the TypeError back under
    # 3.11 with the unbroken file green on the worker's Python; the table of
    # breaks holds a row of its own for the four the second look found (H1,
    # H2, P1, X1), for the run-time forms the guards' own signature holds
    # (R1, R2 and the dotted target made at run time), and for the keyword,
    # alias and wrap-around-the-helper forms the second cure added (E1, E2
    # and E3, which is the O1 kind). A cell that cannot put the TypeError
    # back is named as left out; a harmless form the walk flags is named
    # and not loosened.
    cells = (
        ("bound anew, guard 3, a nested def (H1)",
         "def guard():\n    def _stat_standing_in(real, suffix, answer):\n"
         "        return real\n", "bound"),
        ("bound anew, guard 3, a plain assignment (H2)",
         "def guard():\n    _stat_standing_in = maker\n", "bound"),
        ("bound anew, guard 3, an annotated assignment",
         "def guard():\n    _stat_standing_in: object = maker\n", "bound"),
        ("bound anew, guard 3, a walrus",
         "def guard():\n    made = (_stat_standing_in := maker)\n", "bound"),
        ("bound anew, guard 3, a tuple target",
         "def guard():\n    narrow, _stat_standing_in = maker, maker\n",
         "bound"),
        ("bound anew, guard 3, a star target (the list is no callable)",
         "def guard():\n    first, *_stat_standing_in = (maker,)\n", "bound"),
        ("bound anew, guard 3, a for target",
         "def guard():\n    for _stat_standing_in in (maker,):\n        pass\n",
         "bound"),
        ("bound anew, guard 3, a with-as (left out of the rows: the "
         "context's value is no stand-in)",
         "def guard():\n    with opener() as _stat_standing_in:\n        pass\n",
         "bound"),
        ("bound anew, guard 3, a comprehension's target",
         "wound = [one for _stat_standing_in in (maker,)]\n", "bound"),
        ("bound anew, guard 3, a del (left out of the rows: a del lays no "
         "stand-in)",
         "def guard():\n    del _stat_standing_in\n", "bound"),
        ("bound anew, guard 3, a def's argument",
         "def guard(_stat_standing_in=None):\n    return _stat_standing_in\n",
         "bound"),
        ("bound anew, guard 3, a lambda's argument",
         "keep = lambda _stat_standing_in=None: None\n", "bound"),
        ("bound anew, guard 3, a keyword-only starred argument",
         "def guard(*args, _stat_standing_in=None, **kwargs):\n    return args\n",
         "bound"),
        ("bound anew, guard 3, a starred argument",
         "def guard(*_stat_standing_in):\n    return _stat_standing_in\n",
         "bound"),
        ("bound anew, guard 3, an import alias (left out of the rows: the "
         "module is no stand-in)",
         "import functools as _stat_standing_in\n", "bound"),
        ("bound anew, guard 3, a from-import's alias",
         "from types import SimpleNamespace as Path\n", "bound"),
        ("bound anew, guard 3, a nested bare from-import",
         "def elsewhere():\n    from pathlib import Path\n    return Path\n",
         "bound"),
        ("bound anew, guard 3, an except-as (left out of the rows: the "
         "bound exception is no stand-in)",
         "try:\n    pass\nexcept OSError as _stat_standing_in:\n    pass\n",
         "bound"),
        ("bound anew, guard 3, a match's capture (left out of the rows: the "
         "capture binds no stand-in)",
         "match one:\n    case _stat_standing_in:\n        pass\n", "bound"),
        ("bound anew, a global with a later store",
         "def widen():\n    global _stat_standing_in\n"
         "    _stat_standing_in = maker\n", "bound"),
        ("bound anew, a nonlocal with a later store",
         "def outer():\n    _stat_standing_in = maker\n"
         "    def inner():\n        nonlocal _stat_standing_in\n"
         "        _stat_standing_in = maker\n    inner()\n", "bound"),
        ("bound anew at module level a second time",
         "def _stat_standing_in(real, suffix, answer):\n    return real\n\n"
         "def _stat_standing_in(real, suffix, answer):\n    return real\n",
         "bound"),
        ("bound anew, guard 3, Path shadowed by a narrower class (P1)",
         "import pathlib\nwide = pathlib.Path.stat\n\n"
         "class Path(type(pathlib.Path())):\n    def stat(self):\n"
         "        return wide(self)\n", "bound"),
        ("narrowed in place, guard 3, a setattr over the code (X1)",
         "monkeypatch.setattr(Path.stat, \"__code__\", made.__code__)\n",
         "narrowed"),
        ("narrowed in place, guard 3, a keyword setattr over the code (E1)",
         "monkeypatch.setattr(target=Path.stat, name=\"__code__\", "
         "value=made.__code__)\n", "narrowed"),
        ("narrowed in place, guard 3, the method aliased and narrowed (E2)",
         "def guard():\n    real = Path.stat\n"
         "    monkeypatch.setattr(real, \"__code__\", made.__code__)\n",
         "narrowed"),
        ("narrowed in place, the code assigned",
         "Path.stat.__code__ = made.__code__\n", "narrowed"),
        ("narrowed in place, the defaults assigned",
         "Path.stat.__defaults__ = ()\n", "narrowed"),
        ("narrowed in place, the keyword defaults assigned",
         "Path.stat.__kwdefaults__ = {}\n", "narrowed"),
        ("narrowed in place, the wrapper assigned",
         "Path.stat.__wrapped__ = made\n", "narrowed"),
        ("narrowed in place, the dict assigned",
         "Path.stat.__dict__[\"laid\"] = made\n", "narrowed"),
        ("narrowed in place, guard 3, a delattr",
         "delattr(Path.stat, \"__code__\")\n", "narrowed"),
        ("narrowed in place, the builtin setattr",
         "setattr(Path.stat, \"__code__\", made.__code__)\n", "narrowed"),
        ("narrowed in place, mock.patch.object over the method",
         "import unittest.mock\n"
         "unittest.mock.patch.object(Path.stat, \"__code__\", "
         "made.__code__)\n", "narrowed"),
        ("narrowed in place, object.__setattr__",
         "object.__setattr__(Path.stat, \"__code__\", made.__code__)\n",
         "narrowed"),
        ("narrowed in place, handed to functools.wraps",
         "import functools\nfunctools.wraps(Path.stat)\n", "narrowed"),
        ("narrowed in place, handed to update_wrapper",
         "import functools\nfunctools.update_wrapper(laid, Path.stat)\n",
         "narrowed"),
        ("narrowed in place, guard 3, the method's own __setattr__ "
         "(Q4, ORCH-1854)",
         "Path.stat.__setattr__(\"__code__\", made.__code__)\n", "narrowed"),
        ("narrowed in place, guard 3, the method's own __delattr__ "
         "(the same spelling, read and not played)",
         "Path.stat.__delattr__(\"__code__\")\n", "narrowed"),
        ("narrowed in place, guard 3, a call named signature that is "
         "not inspect's (Q5, ORCH-1854)",
         "ns.signature(Path.stat)\n", "narrowed"),
        ("harmless and green, the probe behind each laying",
         "Path.stat(root, follow_symlinks=False)\n", "green"),
        ("harmless and green, the signature the guards bind",
         "seen = inspect.signature(Path.stat).bind_partial(\n"
         "    follow_symlinks=False)\n", "green"),
        ("harmless and green (B1), the stand-in taking the keyword by name",
         "def fake_stat(self, follow_symlinks=True):\n"
         "    return real_stat(self, follow_symlinks=follow_symlinks)\n",
         "green"),
        ("harmless and green (K5), the dotted string before the helper",
         "monkeypatch.setattr(\"pathlib.Path.stat\", _stat_standing_in(\n"
         "    Path.stat, one, two))\n", "green"),
        ("harmless and flagged by design (K1), a keyword-only argument",
         "made = _stat_standing_in(Path.stat, one, two, stat=three)\n",
         "astray"),
        ("harmless and flagged by design (K2), the helper's value to "
         "setattr as a keyword",
         "monkeypatch.setattr(Path, \"stat\", value=_stat_standing_in("
         "Path.stat, one, two))\n", "astray"),
        ("harmless and flagged by design (K3), a message that ends in the "
         "method's name",
         "said = \"a message that ends in .stat\"\n", "astray"),
        ("harmless and flagged by design (K4), a wide os.stat through the "
         "helper",
         "made = _stat_standing_in(os.stat, one, two)\n", "astray"),
        ("bound anew, an augmented assignment (left out of the rows: a "
         "callable does not add)",
         "def guard():\n    _stat_standing_in += one\n", "bound"),
        ("left out, the module's own import again (the same object binds)",
         "from pathlib import Path\n", "green"),
    )
    for said, source, look in cells:
        touched = scan(ast.parse(source))
        if look == "green":
            assert not any(touched), (said, touched)
        else:
            assert dict(zip(("astray", "bound", "narrowed"),
                            touched))[look], (said, touched)


def test_a_chain_ending_in_a_packed_line_with_no_id_is_unmeasured(tmp_path):
    """A symbolic ref whose target stands only in packed-refs, in a line
    that holds no id: ``refs/heads/<branch>`` reads ``ref:
    refs/heads/cfp122-target``, the target's packed line holds
    ``this-is-no-id`` in its sorted place among the other lines and no
    loose file stands for it. ``symbolic-ref --quiet`` answers the
    chain's end (exit 0), the target stands in the reader's packed
    question, and the choice says the head cannot be read, naming the
    target, the counts held back (co-final-product-122-C1-2). With the
    follow out the first reader answers the absent branch's zeros."""
    from vsdd.state import hub as SH

    root = project(tmp_path)
    branch = SH.site(root).branch
    _git(root, "checkout", "-q", "--detach")
    _git(root, "branch", "cfp122-target", "HEAD")
    _git(root, "pack-refs", "--all")
    packed = Path(root) / ".git" / "packed-refs"
    lines = ["this-is-no-id refs/heads/cfp122-target\n"
             if line.rstrip().endswith(" refs/heads/cfp122-target") else line
             for line in packed.read_text().splitlines(True)]
    packed.write_text("".join(lines), encoding="utf-8")
    assert not (Path(root) / ".git" / "refs" / "heads"
                / "cfp122-target").exists()
    (Path(root) / ".git" / "refs" / "heads" / branch).write_text(
        "ref: refs/heads/cfp122-target\n", encoding="utf-8")
    outcome = PC.choice(root)
    _is_the_unmeasured_head(outcome, "a chain ending in a packed line")
    assert "refs/heads/cfp122-target" in outcome.metrics["unmeasured"][0], \
        outcome.metrics


def test_a_regular_ref_file_makes_the_ref_stand(tmp_path, monkeypatch):
    """The loose-file arm of the standing question: a regular file at the
    ref's path means the ref stands, whichever way git's exit fell out.
    With the branch absent, ``symbolic-ref --quiet`` answers "not
    symbolic" (exit 1, measured) and ``Path.stat`` standing in for the
    file system answers a regular file, the choice says the head cannot
    be read, never the absent branch's zeros (co-final-product-122-C1-2).
    With the regular-file test out the reader falls to packed-refs and
    answers the absent branch."""
    import types
    from vsdd.state import hub as SH

    root = project(tmp_path)
    branch = SH.site(root).branch
    _drop_branch(root, branch)
    # the two bindings, as at every laying site (see the walk test)
    inspect.signature(Path.stat).bind_partial(follow_symlinks=False)
    monkeypatch.setattr(Path, "stat", _stat_standing_in(
        Path.stat, f"refs/heads/{branch}",
        lambda: types.SimpleNamespace(st_mode=0o100644)))
    Path.stat(root, follow_symlinks=False)
    inspect.signature(Path.stat).bind_partial(follow_symlinks=False)
    outcome = PC.choice(root)
    _is_the_unmeasured_head(outcome, "a regular ref file")
    assert "reads no commit id" in outcome.metrics["unmeasured"][0], \
        outcome.metrics


def test_an_erroring_stat_does_not_read_the_ref_absent(tmp_path,
                                                       monkeypatch):
    """The loose-file arm's OSError side: a stat that fails short of the
    ref's absence is a ref that stands. With the branch absent,
    ``symbolic-ref --quiet`` answers "not symbolic" (exit 1, measured)
    and ``Path.stat`` made to raise PermissionError at the ref's path,
    the choice says the head cannot be read, never the absent branch's
    zeros (co-final-product-122-C1-2; no world git builds by itself
    reaches the arm, a folder of mode 000 being answered first by git's
    exit 128). With the arm out the reader answers the absent branch."""
    from vsdd.state import hub as SH

    root = project(tmp_path)
    branch = SH.site(root).branch
    _drop_branch(root, branch)

    def barred():
        raise PermissionError(13, "stat barred")

    # the two bindings, as at every laying site (see the walk test)
    inspect.signature(Path.stat).bind_partial(follow_symlinks=False)
    monkeypatch.setattr(Path, "stat", _stat_standing_in(
        Path.stat, f"refs/heads/{branch}", barred))
    Path.stat(root, follow_symlinks=False)
    inspect.signature(Path.stat).bind_partial(follow_symlinks=False)
    outcome = PC.choice(root)
    _is_the_unmeasured_head(outcome, "an erroring stat")
    assert "reads no commit id" in outcome.metrics["unmeasured"][0], \
        outcome.metrics


def test_a_name_under_a_plain_file_is_the_absent_branch(tmp_path):
    """``[branches].integration = '<branch>/x'`` while the branch
    ``<branch>`` stands: the ref's path runs under a plain file. git
    reads ENOTDIR as the ref's absence — measured on 2.43.0, both
    verifies and ``symbolic-ref --quiet`` exit 1 — so the choice answers
    the absent branch, the runbook finding at zeros and no unmeasured
    line (co-final-product-122-C1-3). Read as a standing ref the choice
    would say ``refs/heads/<branch>/x is there and reads no commit
    id``."""
    from tests.unit._repo import set_keys
    from vsdd.state import hub as SH

    root = project(tmp_path)
    branch = SH.site(root).branch
    set_keys(root, "branches", integration=f"{branch}/x")
    outcome = PC.choice(root)
    assert outcome.metrics["head"] == "", outcome.metrics
    assert outcome.metrics["counts"] == ZEROS, outcome.metrics
    assert outcome.metrics["unmeasured"] == [], outcome.metrics
    assert [one["key"].split(":")[1] for one in outcome.findings] \
        == ["runbook"], outcome.findings


# -------------------------- a symbolic target that is no full ref name ---
# (ORCH-1060, ruling (Y1): after `git symbolic-ref --quiet` exits 0, a
# target that begins with `refs/` is judged by the same steps; any other
# target is never handed to a verify, whose search of tags, branches and
# remote branches answers another ref's commit where the base refused —
# it is read where git reads it, at the top of the git directory, and
# answers the unmeasured line when something stands there and the absent
# branch when nothing does. Measured on git 2.43.0: both verifies of the
# integration ref exit 1 for each such world, `symbolic-ref --quiet`
# prints the short target, and `rev-parse --git-path <short name>`
# answers `<git dir>/<short name>`.


def _bent_to_a_short_target(root, branch, target, plant):
    """The round's project detached, the bearers planted and the
    integration branch's ref bent into a symbolic ref of the short
    target by git itself. Answers the commit ``target`` resolves to."""
    _git(root, "checkout", "-q", "--detach")
    if plant is not None:
        plant(root)
    _git(root, "symbolic-ref", f"refs/heads/{branch}", target)
    other = _git(root, "rev-parse", "--verify", "--quiet", target,
                 check=False)
    assert other.returncode == 0 and other.stdout.strip(), target
    return other.stdout.strip()


def test_a_short_target_that_a_branch_bears_is_the_absent_branch(tmp_path):
    """A dangling symbolic ref made by git whose target is a short name a
    BRANCH bears: the absent branch's findings at zeros, never the other
    branch's commit (ORCH-1060)."""
    from vsdd.state import hub as SH

    root = project(tmp_path)
    branch = SH.site(root).branch
    _bent_to_a_short_target(
        root, branch, "cfp122-short",
        lambda root: _git(root, "branch", "cfp122-short", "HEAD"))
    outcome = PC.choice(root)
    assert outcome.metrics["head"] == "", outcome.metrics
    assert outcome.metrics["counts"] == ZEROS, outcome.metrics
    assert outcome.metrics["unmeasured"] == [], outcome.metrics
    assert [one["key"].split(":")[1] for one in outcome.findings] \
        == ["runbook"], outcome.findings


def test_a_short_target_that_a_tag_bears_is_the_absent_branch(tmp_path):
    """A dangling symbolic ref whose target is a short name a TAG bears:
    the absent branch's findings at zeros, never the tag's commit."""
    from vsdd.state import hub as SH

    root = project(tmp_path)
    branch = SH.site(root).branch
    _bent_to_a_short_target(
        root, branch, "cfp122-short",
        lambda root: _git(root, "tag", "cfp122-short", "HEAD"))
    outcome = PC.choice(root)
    assert outcome.metrics["head"] == "", outcome.metrics
    assert outcome.metrics["counts"] == ZEROS, outcome.metrics
    assert outcome.metrics["unmeasured"] == [], outcome.metrics
    assert [one["key"].split(":")[1] for one in outcome.findings] \
        == ["runbook"], outcome.findings


def test_a_short_target_that_begins_with_refs_is_the_absent_branch(tmp_path):
    """A dangling symbolic ref whose target begins with `refs` but is no
    full ref name (`refsx`, borne by a tag): the full-name guard takes the
    slash into account, so the target is never handed to a verify, whose
    search of tags, branches and remote branches would answer the tag's
    commit — the absent branch's findings at zeros (ORCH-1060, ruling
    (Y1)'s edge)."""
    from vsdd.state import hub as SH

    root = project(tmp_path)
    branch = SH.site(root).branch
    _bent_to_a_short_target(
        root, branch, "refsx",
        lambda root: _git(root, "tag", "refsx", "HEAD"))
    outcome = PC.choice(root)
    assert outcome.metrics["head"] == "", outcome.metrics
    assert outcome.metrics["counts"] == ZEROS, outcome.metrics
    assert outcome.metrics["unmeasured"] == [], outcome.metrics
    assert [one["key"].split(":")[1] for one in outcome.findings] \
        == ["runbook"], outcome.findings


def test_a_short_target_that_a_remote_branch_bears_is_the_absent_branch(
        tmp_path):
    """A dangling symbolic ref whose target is a short name a
    remote-tracking branch bears (`origin/cfp122-short`): the absent
    branch's findings at zeros, never the remote branch's commit."""
    from vsdd.state import hub as SH

    root = project(tmp_path)
    branch = SH.site(root).branch
    _bent_to_a_short_target(
        root, branch, "origin/cfp122-short",
        lambda root: _git(root, "update-ref",
                          "refs/remotes/origin/cfp122-short", "HEAD"))
    outcome = PC.choice(root)
    assert outcome.metrics["head"] == "", outcome.metrics
    assert outcome.metrics["counts"] == ZEROS, outcome.metrics
    assert outcome.metrics["unmeasured"] == [], outcome.metrics
    assert [one["key"].split(":")[1] for one in outcome.findings] \
        == ["runbook"], outcome.findings


def test_a_short_target_written_by_hand_is_the_absent_branch(tmp_path):
    """`ref: heads/cfp122-short` written into the ref file by hand while
    a branch bears the name: the target is no full ref name, so it is
    never searched for — the absent branch's findings at zeros."""
    from vsdd.state import hub as SH

    root = project(tmp_path)
    branch = SH.site(root).branch
    _git(root, "checkout", "-q", "--detach")
    _git(root, "branch", "cfp122-short", "HEAD")
    (Path(root) / ".git" / "refs" / "heads" / branch).write_bytes(
        b"ref: heads/cfp122-short\n")
    outcome = PC.choice(root)
    assert outcome.metrics["head"] == "", outcome.metrics
    assert outcome.metrics["counts"] == ZEROS, outcome.metrics
    assert outcome.metrics["unmeasured"] == [], outcome.metrics
    assert [one["key"].split(":")[1] for one in outcome.findings] \
        == ["runbook"], outcome.findings


def test_a_short_target_whose_path_is_packed_is_the_absent_branch(tmp_path):
    """A short target whose name a PACKED branch bears: nothing stands at
    the target's path at the top of the git directory (packed-refs holds
    full names alone), so the absent branch's findings at zeros — never
    the packed branch's commit read through a search."""
    from vsdd.state import hub as SH

    root = project(tmp_path)
    branch = SH.site(root).branch
    _git(root, "checkout", "-q", "--detach")
    _git(root, "branch", "cfp122-short", "HEAD")
    _git(root, "pack-refs", "--all")
    assert not (Path(root) / ".git" / "refs" / "heads"
                / "cfp122-short").is_file()
    _git(root, "symbolic-ref", f"refs/heads/{branch}", "cfp122-short")
    outcome = PC.choice(root)
    assert outcome.metrics["head"] == "", outcome.metrics
    assert outcome.metrics["counts"] == ZEROS, outcome.metrics
    assert outcome.metrics["unmeasured"] == [], outcome.metrics
    assert [one["key"].split(":")[1] for one in outcome.findings] \
        == ["runbook"], outcome.findings


def test_a_short_target_whose_path_stands_is_unmeasured(tmp_path,
                                                        monkeypatch):
    """A short target whose path at the top of the git directory is a
    regular file: the chain's printed end is no full ref name and
    something stands where git reads it, so the head cannot be measured
    (ORCH-1060, ruling (Y1)). No git-built world reaches the arm — where
    the target file stands and holds a commit's id, git's own first
    verify answers it, and where it holds text git's symbolic-ref exits
    128 (measured on 2.43.0) — so ``Path.stat`` stands in for the file
    system, as the neighbouring guards of the standing question do."""
    import types
    from vsdd.state import hub as SH

    root = project(tmp_path)
    branch = SH.site(root).branch
    _git(root, "checkout", "-q", "--detach")
    _git(root, "symbolic-ref", f"refs/heads/{branch}", "cfp122-short")
    assert not (Path(root) / ".git" / "cfp122-short").exists()
    # the two bindings, as at every laying site (see the walk test)
    inspect.signature(Path.stat).bind_partial(follow_symlinks=False)
    monkeypatch.setattr(Path, "stat", _stat_standing_in(
        Path.stat, "/.git/cfp122-short",
        lambda: types.SimpleNamespace(st_mode=0o100644)))
    Path.stat(root, follow_symlinks=False)
    inspect.signature(Path.stat).bind_partial(follow_symlinks=False)
    outcome = PC.choice(root)
    _is_the_unmeasured_head(outcome, "a short target whose path stands")
    assert "cfp122-short" in outcome.metrics["unmeasured"][0], outcome.metrics


def test_a_short_target_full_name_control_answers_that_head(tmp_path):
    """The control: the same symbolic ref with the target's FULL name
    `refs/heads/cfp122-short` answers that branch's head, as today and
    as the base — git resolves it at the first verify."""
    from vsdd.state import hub as SH

    root = project(tmp_path)
    branch = SH.site(root).branch
    other = _bent_to_a_short_target(
        root, branch, "refs/heads/cfp122-short",
        lambda root: _git(root, "branch", "cfp122-short", "HEAD"))
    outcome = PC.choice(root)
    assert outcome.metrics["head"] == other, outcome.metrics
    assert outcome.metrics["counts"] == \
        {"keyed": 1, "unkeyed": 0, "bypasses": 0}, outcome.metrics
    assert outcome.metrics["unmeasured"] == [], outcome.metrics
    assert list(outcome.findings) == [], outcome.findings


def test_a_short_target_never_passes_the_command(tmp_path):
    """Once through the real command (`vsdd gate spec --json --only
    flags`): with the integration branch's ref a symbolic ref whose
    target is no full ref name, the command exits 1 with the absent
    branch's runbook finding — never a head counted (ORCH-1060)."""
    from vsdd.state import hub as SH

    root = project(tmp_path)
    branch = SH.site(root).branch
    _bent_to_a_short_target(
        root, branch, "cfp122-short",
        lambda root: _git(root, "branch", "cfp122-short", "HEAD"))
    code, _answer, rows = _single_command(root, "--only", "flags",
                                          tmp=tmp_path)
    assert code == 1, rows
    assert [one["title"] for one in rows] == \
        ["the runbook 'docs/runbook.md' is not on the integration head"], \
        rows


@pytest.mark.parametrize(
    "target", ["refs/heads/cfp122-late", "refs/tags/cfp122-late",
               "refs/remotes/origin/cfp122-late"])
def test_a_full_name_target_is_judged_by_the_same_steps(target, tmp_path,
                                                        monkeypatch):
    """The other side of ruling (Y1): a dangling symbolic ref whose
    printed target IS a full ref name is judged by the same steps — the
    guard takes the follow, and the follow's own peeled verify answers
    the head. The target is a full ref name under every namespace git
    prints, a branch, a tag and a remote branch alike
    (co-final-product-223-C1-1: the narrow side of the guard is held
    beside the loose side r2-c1-1 holds). In every world git
    builds the first verify has resolved the chain already, so the two
    answers cannot be told apart; the stand-in for
    ``vsdd.state.gitrun.git`` stands in for the one difference a git
    build can show, the chain's end born between the calls: it answers
    the target's peeled verify with the head and passes every other
    call to the real git. With the guard out (`if False:`), or narrowed
    to `refs/heads/` so the tag's and the remote branch's targets miss
    it, the target is read where git reads it by `_ref_stands` instead,
    nothing stands there yet, and the stand-in is never asked."""
    from vsdd.state import gitrun
    from vsdd.state import hub as SH

    root = project(tmp_path)
    branch = SH.site(root).branch
    _git(root, "checkout", "-q", "--detach")
    _git(root, "symbolic-ref", f"refs/heads/{branch}", target)
    head = _git(root, "rev-parse", "HEAD").stdout.strip()
    real = gitrun.git
    asked = []

    def stand_in(cwd, *args, **kwargs):
        if args == ("rev-parse", "--verify", "--quiet",
                    f"{target}^{{commit}}"):
            asked.append(args)
            return head
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", stand_in)
    outcome = PC.choice(root)
    assert outcome.metrics["head"] == head, outcome.metrics
    assert outcome.metrics["counts"] is not None, outcome.metrics
    assert outcome.metrics["unmeasured"] == [], outcome.metrics
    assert len(asked) == 1, asked


# ----------------- a configured name that can be no branch (ORCH-1061) ---
# (Ruling (Y2) way (a): integration_head asks git `check-ref-format
# refs/heads/<name>` FIRST; a name it refuses is the absent branch where
# nothing stands at its path under the git directory, and the unmeasured
# line where a file stands there — the ruling's amendment of 2026-12-06
# 23:51. Measured on git 2.43.0: check-ref-format exits 1 for each of the
# twelve spellings below and 0 for every valid name. The four revision
# spellings move from a head to the absent branch's answer: a configured
# integration branch is a branch's name and never a revision, so the
# parent's commit is no longer judged as the integration head.)


def _projects(tmp_path, names):
    """One fresh project per integration name, its factory.toml set to
    the name, yielded beside the name."""
    from tests.unit._repo import set_keys

    for number, name in enumerate(names):
        root = project(tmp_path / f"w{number}")
        set_keys(root, "branches", integration=name)
        yield root, name


def test_a_name_that_can_be_no_branch_is_the_absent_branch(tmp_path):
    """The eight invalid spellings of the report: the absent branch's
    findings at zeros and no unmeasured line — no sentence of the answer
    says a ref `is there` where nothing stands (ORCH-1061)."""
    from vsdd.state import hub as SH

    probe = project(tmp_path / "probe")
    branch = SH.site(probe).branch
    names = ("a b", "a..b", "a*", "a:b", "a//b", "a\\b", ".hidden",
             f"{branch}.lock")
    for root, name in _projects(tmp_path, names):
        outcome = PC.choice(root)
        assert outcome.metrics["head"] == "", (name, outcome.metrics)
        assert outcome.metrics["counts"] == ZEROS, (name, outcome.metrics)
        assert outcome.metrics["unmeasured"] == [], (name, outcome.metrics)
        assert [one["key"].split(":")[1] for one in outcome.findings] \
            == ["runbook"], (name, outcome.findings)


def test_a_revision_spelling_is_never_read_as_a_head(tmp_path):
    """The four revision spellings: the absent branch's answer, never the
    parent's or the branch's own commit — the ruled move (ORCH-1061,
    ruling (Y2) way (a))."""
    from vsdd.state import hub as SH

    probe = project(tmp_path / "probe")
    branch = SH.site(probe).branch
    parent = _git(probe, "rev-parse", f"{branch}~1").stdout.strip()
    own = _git(probe, "rev-parse", branch).stdout.strip()
    names = (f"{branch}~1", f"{branch}^", f"{branch}@{{0}}",
             f"{branch}^{{commit}}")
    for root, name in _projects(tmp_path, names):
        outcome = PC.choice(root)
        assert outcome.metrics["head"] == "", (name, outcome.metrics)
        assert outcome.metrics["head"] not in (parent, own), \
            (name, outcome.metrics)
        assert outcome.metrics["counts"] == ZEROS, (name, outcome.metrics)
        assert outcome.metrics["unmeasured"] == [], (name, outcome.metrics)
        assert [one["key"].split(":")[1] for one in outcome.findings] \
            == ["runbook"], (name, outcome.findings)


def test_the_climbing_spellings_stay_unmeasured(tmp_path):
    """The three spellings the base answers unmeasured stay the
    unmeasured line: a trailing slash and two names that climb with
    `..` are refused by `check-ref-format`, and a FILE stands at their
    path under the git directory — the reader says, as the base, that
    the ref is there and reads no commit id, and the counts are held
    back."""
    from vsdd.state import hub as SH

    probe = project(tmp_path / "probe")
    branch = SH.site(probe).branch
    names = (f"{branch}/", "../tags/cfp122-tag", f"../heads/{branch}")

    def plant_tag(root):
        _git(root, "tag", "cfp122-tag", "HEAD")

    for number, name in enumerate(names):
        root = project(tmp_path / f"c{number}")
        if number == 1:
            plant_tag(root)
        from tests.unit._repo import set_keys

        set_keys(root, "branches", integration=name)
        outcome = PC.choice(root)
        _is_the_unmeasured_head(outcome, name)
        assert "is there" in outcome.metrics["unmeasured"][0], \
            (name, outcome.metrics)
