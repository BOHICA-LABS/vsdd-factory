"""The ``red`` lookup by patch id (decision D5, plan widen wave-2
verdicts-rest.md 3.3): the latest passing or re-freeze record whose
``patch_id`` equals the story's diff at a commit of
``git rev-list --first-parent <base>..<head>``, at most ``RED_WALK`` of
them. The environment is the template's (plan 4, "Facts about tools"): a
branch from B with commits R, then I; a message-only amend keeps the patch
id, a changed test does not; a clean rebase keeps it once the base is
re-recorded."""

from __future__ import annotations

import subprocess

from vsdd.state import gate_evidence, runs
from vsdd.state.gate_evidence import patch_id

from . import story_ready

SUBJECT = "S-9.01"


def _git(root, *args: str, check=True) -> str:
    proc = subprocess.run(["git", "-C", str(root), *args], check=check, capture_output=True, text=True)
    return proc.stdout.strip()


def _commit(root, message, name="f.txt"):
    (root / name).write_text(f"{message}\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", message)
    return _git(root, "rev-parse", "HEAD")


def _ready(tmp_path):
    root = story_ready.make_project(tmp_path)
    base = _git(root, "rev-parse", "develop")
    tree = root / ".worktrees" / SUBJECT
    subprocess.run(
        ["git", "-C", str(root), "worktree", "add", "-b", f"story/{SUBJECT}", str(tree), base],
        check=True, capture_output=True,
    )
    run = runs.run_open(root, workflow="story", cycle="c-1", session="sess", subject=SUBJECT)

    from vsdd.state import cycles

    cycles.closure_update(
        root, "c-1", "story", SUBJECT,
        lambda record: record.setdefault("delivery", {}).update({"base": base}),
    )
    return root, tree, base, run["id"]


def _red(root, tree, base, sha, **extra):
    record = {
        "gate": "red",
        "subject": SUBJECT,
        "sha": sha,
        "passed": True,
        "frozen": [],
        "tests": [],
        "criteria": {},
    }
    if "patch_id" not in extra:
        record["patch_id"] = patch_id(tree, base, sha)
    record.update(extra)
    return gate_evidence.evidence_write(root, record)


def test_examples(tmp_path):
    """(a) the record at the head; (c) its commit amended in message only;
    not found: (d) a changed test, (g) an empty patch id rewritten, (h) a
    failing record with the id. (b) a record under a later commit answers by
    ancestry."""
    root, tree, base, run = _ready(tmp_path)
    head = _commit(tree, "r work")
    _red(root, tree, base, head, log="ok")
    # (a) the record at the head.
    found = gate_evidence.evidence(root, "red", SUBJECT)
    assert found is not None and found["sha"] == head
    # (c) amended in message only: the same diff, found again.
    _git(tree, "commit", "--amend", "-qm", "r work renamed")
    amended = _git(tree, "rev-parse", "HEAD")
    assert amended != head
    found = gate_evidence.evidence(root, "red", SUBJECT)
    assert found is not None and found["sha"] == head, found

    # (d) amended with a changed test: another patch id, nothing found.
    (tree / "t.txt").write_text("changed\n", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "--amend", "-qm", "r work renamed again")
    assert _git(tree, "rev-list", "--first-parent", f"{base}..HEAD").count("\n") == 0
    assert gate_evidence.evidence(root, "red", SUBJECT) is None

    # (h) a failing record with the matching id is not the answer.
    head_now = _git(tree, "rev-parse", "HEAD")
    failing = {
        "gate": "red", "subject": SUBJECT, "sha": head_now, "passed": False,
        "patch_id": patch_id(tree, base, head_now),
    }
    gate_evidence.evidence_write(root, failing)
    assert gate_evidence.evidence(root, "red", SUBJECT) is None

    # (g) a record whose patch id is empty is never matched: this one sits
    # on no commit the branch can name.
    _red(root, tree, base, "f" * 40, log="ok", patch_id="")
    assert gate_evidence.evidence(root, "red", SUBJECT) is None


def test_unicode_name(tmp_path):
    """The plan's test file named with a space and an accent: git's quoting
    does not disturb the patch id, so an amended message still answers."""
    root, tree, base, run = _ready(tmp_path)
    head = _commit(tree, "r work", name="a é.txt")
    _red(root, tree, base, head, log="ok")
    _git(tree, "commit", "--amend", "-qm", "r work renamed")
    found = gate_evidence.evidence(root, "red", SUBJECT)
    assert found is not None and found["sha"] == head, found


def test_rev_list_fails(tmp_path):
    """(5.1) When git cannot walk — the base is no commit — the lookup is
    ``None``, not a crash."""
    root, tree, base, run = _ready(tmp_path)
    head = _commit(tree, "r work")
    _red(root, tree, base, head, log="ok")
    from vsdd.state import cycles

    cycles.closure_update(
        root, "c-1", "story", SUBJECT,
        lambda record: record["delivery"].update({"base": "f" * 40}),
    )
    assert gate_evidence.evidence(root, "red", SUBJECT) is None


def test_no_candidate_no_walk(tmp_path, monkeypatch):
    """No passing or re-freeze record carries a patch id: the walk does not
    run, so a red miss costs no git calls (5.1)."""
    root, tree, base, run = _ready(tmp_path)
    _commit(tree, "r work")
    # A passing record on no commit the branch can name, holding an empty
    # patch id: the only answer is through the walk, and there is nothing
    # for the walk to match against.
    _red(root, tree, base, "e" * 40, log="ok", patch_id="")
    calls = []
    original = gate_evidence.patch_id

    def counted(*args, **kwargs):
        calls.append(args)
        return original(*args, **kwargs)

    monkeypatch.setattr(gate_evidence, "patch_id", counted)
    assert gate_evidence.evidence(root, "red", SUBJECT) is None
    assert calls == []


def test_delivery(tmp_path):
    """The delivery checks' red seam (``D/checks.red_record``) answers through
    the same lookup: the record follows a message-only amend."""
    root, tree, base, run = _ready(tmp_path)
    head = _commit(tree, "r work")
    _red(root, tree, base, head, log="ok")
    _git(tree, "commit", "--amend", "-qm", "r work amended")
    from vsdd.delivery.checks import red_record

    record, refusal = red_record(root, SUBJECT, base, _git(tree, "rev-parse", "HEAD"))
    assert refusal is None, refusal
    assert record is not None and record["sha"] == head, record


def test_under_later_commit(tmp_path):
    """(b) the record's commit is an ancestor of the head: found by
    ancestry."""
    root, tree, base, run = _ready(tmp_path)
    head = _commit(tree, "r work")
    _red(root, tree, base, head, log="ok")
    _commit(tree, "i work")
    found = gate_evidence.evidence(root, "red", SUBJECT)
    assert found is not None and found["sha"] == head


def test_rebase(tmp_path):
    """(e) rebased under a later commit with the base re-recorded: found. (f)
    the base not re-recorded: none."""
    root, tree, base, run = _ready(tmp_path)
    first = _commit(tree, "r work")
    _red(root, tree, base, first, log="ok")
    _commit(tree, "i work")

    # The integration branch moves (the project root is its checkout); the
    # story branch is rebased onto it.
    moved = _commit(root, "n work", name="n.txt")
    _git(tree, "rebase", "develop")

    # (f) the base not re-recorded: the walk's diffs include the moved
    # branch's work, no match.
    assert gate_evidence.evidence(root, "red", SUBJECT) is None

    # (e) the base re-recorded: the rebased commit carries the record's diff.
    from vsdd.state import cycles

    cycles.closure_update(
        root, "c-1", "story", SUBJECT,
        lambda record: record["delivery"].update({"base": moved}),
    )
    found = gate_evidence.evidence(root, "red", SUBJECT)
    assert found is not None and found["sha"] == first, found


def test_walk_bound(tmp_path):
    """Thirty commits are walked; a matching commit one deeper than the walk
    is not — and an empty patch id among the walked commits fills no slot of
    the budget, so the walk is bounded by commits, not by ids found (5.1,
    ``red::walk_bound``; WR-verdicts-rest-12 (1))."""
    root, tree, base, run = _ready(tmp_path)
    deep = _commit(tree, "c1")
    # The second commit's tree is the base's tree: its patch id is empty.
    (tree / "f.txt").unlink()
    _git(tree, "add", "-A")
    _git(tree, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "c2 empty")
    for index in range(3, 32):
        _commit(tree, f"c{index}")
    head = _git(tree, "rev-parse", "HEAD")
    depth = _git(tree, "rev-list", "--first-parent", f"{base}..{head}").split()
    assert len(depth) == 31
    # The empty patch id sits among the 30 walked commits; the deepest
    # commit's diff from the base is the record's.
    assert patch_id(tree, base, depth[-2]) == ""
    assert patch_id(tree, base, deep) != ""

    # The matching commit is the deepest: the walk takes 30 and stops one
    # short of it, on this 31-commit branch, where the 30 it takes carry only
    # 29 patch ids — the empty one is no id. The record's commit is the
    # rebase-orphaned one, so only the patch-id pass can answer.
    _red(root, tree, base, "e" * 40, log="ok", patch_id=patch_id(tree, base, deep))
    assert gate_evidence.evidence(root, "red", SUBJECT) is None

    # Within the bound the record answers: a second branch of thirty commits
    # whose oldest sits at the thirtieth walked — a walk of 29 would miss it.
    root2, tree2, base2, run2 = _ready(tmp_path / "bounded")
    oldest2 = None
    for index in range(1, 31):
        if index == 1:
            oldest2 = _commit(tree2, f"c{index}")
        else:
            _commit(tree2, f"c{index}")
    _red(root2, tree2, base2, "e" * 40, log="ok", patch_id=patch_id(tree2, base2, oldest2))
    found = gate_evidence.evidence(root2, "red", SUBJECT)
    assert found is not None and found["passed"], found


def test_patch_id_trouble_is_no_crash(tmp_path, monkeypatch):
    """(5.1) Git trouble inside the walk is no lookup fault: a patch id that
    cannot be computed leaves the walk empty and the lookup ``None``
    (WR-verdicts-rest-12 (3))."""
    root, tree, base, run = _ready(tmp_path)
    head = _commit(tree, "r work")
    _red(root, tree, base, "e" * 40, log="ok", patch_id=patch_id(tree, base, head))

    from vsdd.state.store import StoreRefused

    def refusing(*args, **kwargs):
        raise StoreRefused("git_failed")

    monkeypatch.setattr(gate_evidence, "patch_id", refusing)
    assert gate_evidence.evidence(root, "red", SUBJECT) is None


def test_rev_list_lines_held_to_hex(tmp_path, monkeypatch):
    """(5.4 (3)) Git's lines are held to 40- or 64-character hex: a stray
    non-hex line before a real commit never reaches ``patch_id``
    (WR-verdicts-rest-12 (4))."""
    import vsdd.state.store as store_module

    root, tree, base, run = _ready(tmp_path)
    head = _commit(tree, "r work")
    _red(root, tree, base, "e" * 40, log="ok", patch_id=patch_id(tree, base, head))

    original = store_module.git

    def with_stray(tree_arg, *args, **kwargs):
        out = original(tree_arg, *args, **kwargs)
        if args and args[0] == "rev-list":
            return "not-a-commit\n" + out
        return out

    monkeypatch.setattr(store_module, "git", with_stray)

    calls = []
    real = gate_evidence.patch_id

    def counting(tree_arg, base_arg, commit):
        calls.append(commit)
        return real(tree_arg, base_arg, commit)

    monkeypatch.setattr(gate_evidence, "patch_id", counting)
    assert gate_evidence.evidence(root, "red", SUBJECT) is not None
    assert calls, "the walk ran"
    assert all(len(c) in (40, 64) and set(c) <= set("0123456789abcdef") for c in calls), calls
