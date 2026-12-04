"""The formal checks (plan gate-release.md D12, 3.6, 3.9): which property is
due, the harness token rule, the proofs and fuzz commands, and ``proven``."""


from tests.unit import release_project as rp
from tests.unit import wave_project
from vsdd.gates import treejob
from vsdd.gates.checks import properties

KEYS = {}

PROPS = [
    {"method": "proof", "module": "core"},
    {"method": "fuzz", "module": "core"},
    {"method": "model-check", "module": "core"},
    {"method": "manual", "module": "core"},
    {"method": "unit", "module": "core"},
    {"method": "proof", "module": "core", "status": "withdrawn"},
]


def _scope(ns, key="frm00000tests000"):
    from vsdd.config import load
    from vsdd.state import worktrees

    return treejob.Scope(root=ns.root, gate="release", subject=ns.cycle,
                         cycle=ns.cycle, base=ns.base, head=ns.head,
                         tree=worktrees.integration_path(ns.root),
                         config=load(ns.root / ".factory" / "factory.toml"),
                         stories=[], key=key)


def _run(ns, scope, row_name):
    from tests.unit.wave_project import job_context

    built = treejob.load([(row_name, _TARGET[row_name])])
    ctx = job_context(ns.root, key=scope.key)
    return treejob.run_checks(ctx, scope, built)


_TARGET = {
    "harness": "vsdd.gates.checks.formal:HARNESS",
    "proofs": "vsdd.gates.checks.formal:PROOFS",
    "fuzz": "vsdd.gates.checks.formal:FUZZ",
}


def test_due_examples(tmp_path):
    """D12: draft and changed, due; withdrawn, not; unchanged, not; no
    module, due; no map, due; unknown method, due with a problem; manual and
    unit listed, never proven."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS),
                 modules=[{"name": "core", "paths": ["tally/**"],
                           "criticality": "high"}],
                 properties=[])
    rp.stamp_property(ns.root, {"method": "proof", "module": "core"})       # VP-001
    rp.stamp_property(ns.root, {"method": "fuzz", "module": "core"})        # VP-002
    rp.stamp_property(ns.root, {"method": "proof", "module": "core"})       # VP-003
    rp.stamp_property(ns.root, {"method": "manual", "module": "core"})      # VP-004
    rp.stamp_property(ns.root, {"method": "unit", "module": "core"})        # VP-005
    rp.stamp_property(ns.root, {"method": "proof", "module": ""})           # VP-006 no module
    rp.stamp_property(ns.root, {"method": "deduction", "module": "core"})   # VP-007 unknown
    wave_project.deliver(ns, "S-9.01", {"tally/blade.py": "x = 1\n"})
    ns.head = _head(ns.root)
    answer = properties.due(_scope(ns))
    ids = set(answer.ids)
    assert {"VP-001", "VP-002", "VP-003", "VP-006", "VP-007"} <= ids, ids
    assert set(answer.manual) == {"VP-004", "VP-005"}
    assert any("unknown method" in one for one in answer.problems)
    # unchanged properties are not due: the range below changes nothing
    ns.head = ns.base
    scope = _scope(ns)
    scope.head = ns.base
    still = properties.due(scope)
    # the no-module and the unknown-method property stay due (D12, 5.1 h)
    assert set(still.ids) == {"VP-006", "VP-007"}, still.ids


def test_unreadable_properties(tmp_path, tmp_path_factory):
    """5.1 h, the review's findings 6 and 7: a property file that does not
    load is a problem naming the file, and every active property is due —
    formal never passes blind; withdrawn and retired properties are
    excluded; a module map that cannot be read leaves every active property
    due."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS),
                 modules=[{"name": "core", "paths": ["tally/**"],
                           "criticality": "high"},
                          {"name": "other", "paths": ["ledgers/**"],
                           "criticality": "low"}],
                 properties=[])
    wave_project.deliver(ns, "S-9.01", {"tally/blade.py": "x = 1\n"})
    rp.stamp_property(ns.root, {"method": "proof", "module": "core"})     # VP-001
    rp.stamp_property(ns.root, {"method": "proof", "module": "other"})    # VP-002
    rp.stamp_property(ns.root, {"method": "proof", "module": "core",
                                "status": "withdrawn"})                   # VP-003
    rp.stamp_property(ns.root, {"method": "fuzz", "module": "core",
                                "status": "retired"})                     # VP-004
    broken = (ns.root / ".factory/specs/architecture/properties/VP-005.md")
    broken.write_text("---\nid: VP-005\ntitle: Broken\nfrontmatter that never"
                      " closes\n", encoding="utf-8")
    ns.head = _head(ns.root)
    answer = properties.due(_scope(ns))
    # the unreadable entry is a problem naming the file, and every active
    # property is due whatever the range says (5.1 h)
    assert any("VP-005.md" in one and "does not load" in one
               for one in answer.problems), answer.problems
    assert answer.ids == ["VP-001", "VP-002"], answer.ids

    # a module map that cannot be read: every active property is due
    other_ns = rp.make(tmp_path_factory.mktemp("nomap"), stories=None,
                       commands=dict(KEYS), properties=[])
    other_ns.head = _head(other_ns.root)
    rp.stamp_property(other_ns.root, {"method": "proof", "module": "core"})
    still = properties.due(_scope(other_ns, "frm00020tests000"))
    assert len(still.ids) == 1, still.ids
    assert still.problems == [] or all("does not load" not in one
                                       for one in still.problems)


def test_token_examples(tmp_path):
    """D12, the token rule over the bytes: the property id as a whole token,
    five spellings (plan 4)."""

    from vsdd.gates.checks.properties import token_re

    def found(text, ident="VP-012"):
        return bool(token_re(ident).search(text.encode("utf-8")))

    assert found("// VP-012: property")
    assert found("the harness of VP-012.")
    assert not found("xVP-012 is here")
    assert not found("VP-0123 tails a digit")
    assert not found("A-VP-012 prefixed")
    # the review's finding 20: the boundaries are word characters and
    # hyphens, so a tail or a head that spells one token is another
    assert not found("VP-012a tails a letter")
    assert not found("_VP-012 led by an underscore")
    assert not found("VP-012_x follows")
    assert not found("VP-012-1 continues")


def test_token_differential():
    """5.4 (3), the review's finding 7: over 300 generated strings,
    ``token_re`` agrees with the boundary rule read by hand."""
    import random

    from vsdd.gates.checks.properties import token_re

    rng = random.Random(20261129)
    ident = "VP-012"
    alphabet = "abcXY012-_ .:/"
    matched = 0
    for _ in range(300):
        text = "".join(rng.choice(alphabet) for _ in range(rng.randrange(0, 14)))
        spellings = [text, text + ident, ident + text, text + ident + text]
        for one in rng.sample(spellings, rng.randrange(1, len(spellings) + 1)):
            hit = bool(token_re(ident).search(one.encode("utf-8")))
            before = one.rfind(ident)
            head = one[before - 1:before] if before > 0 else ""
            tail = one[before + len(ident):before + len(ident) + 1] \
                if before >= 0 else ""
            boundary = before >= 0 and (not head or head not in "abcXYZ0123456789-_") \
                and (not tail or tail not in "abcXYZ0123456789-_")
            assert hit == boundary, (one, hit, boundary)
            matched += 1 if hit else 0
    assert matched


def test_harness_row(tmp_path):
    """D12: a property with no harness fails the harness row with 3.9's
    line; a tracked harness file naming the id passes it."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS),
                 modules=[{"name": "core", "paths": ["tally/**"],
                           "criticality": "high"}])
    wave_project.deliver(ns, "S-9.01", {"tally/blade.py": "x = 1\n"})
    rp.stamp_property(ns.root, {"method": "proof", "module": "core"})
    wave_project.set_keys(ns.root, "paths", harness=["proofs/**"])
    ns.head = _head(ns.root)
    answer = _run(ns, _scope(ns), "harness")
    assert any("property VP-001 has no harness" in one for one in answer.failures)
    assert any("a tracked file under paths.harness must name VP-001" in one
               for one in answer.failures)
    rp.write_harness(ns, "VP-001")
    answer = _run(ns, _scope(ns), "harness")
    assert not answer.failures, answer.failures
    assert answer.metrics["checks"]["harness"]["properties"] == ["VP-001"]


def test_harness_sources(tmp_path):
    """N4, the review's finding 8 part 3: only a tracked ``harness``-class
    file names a property into harness — an untracked one and a tracked file
    of another class do not. Break: ``harnessed`` reading every file of the
    tree instead of the tracked harness-class files."""
    import subprocess

    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS),
                 modules=[{"name": "core", "paths": ["tally/**"],
                           "criticality": "high"}])
    wave_project.deliver(ns, "S-9.01", {"tally/blade.py": "x = 1\n"})
    rp.stamp_property(ns.root, {"method": "proof", "module": "core"})
    wave_project.set_keys(ns.root, "paths", harness=["proofs/**"])
    ns.head = _head(ns.root)
    # an untracked file naming the id is no harness
    loose = ns.root / "proofs" / "loose.py"
    loose.parent.mkdir(parents=True, exist_ok=True)
    loose.write_text("# harness for VP-001\n", encoding="utf-8")
    answer = _run(ns, _scope(ns), "harness")
    assert any("VP-001 has no harness" in one for one in answer.failures), \
        answer.failures
    # a tracked file of another class naming the id is no harness either
    note = ns.root / "tally" / "checked.py"
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text("# harness for VP-001\n", encoding="utf-8")
    for args in (["add", "tally/checked.py"],
                 ["commit", "-q", "--allow-empty", "-m", "note"]):
        done = subprocess.run(["git", *args], cwd=ns.root, capture_output=True,
                              text=True)
        assert done.returncode == 0, done.stderr
    ns.head = _head(ns.root)
    from vsdd.state import worktrees

    worktrees.set_integration(ns.root, ns.head)
    answer = _run(ns, _scope(ns), "harness")
    assert any("VP-001 has no harness" in one for one in answer.failures), \
        answer.failures
    # the tracked harness-class file passes the row
    rp.write_harness(ns, "VP-001")
    answer = _run(ns, _scope(ns), "harness")
    assert not answer.failures, answer.failures


def test_commands(tmp_path):
    """P3COV-04 part 2: ``commands.proofs`` runs for a proof in scope and a
    failing one fails the row; ``commands.fuzz`` takes ``{seconds}`` filled
    with ``limits.fuzz_seconds`` (300), judged through ``run_checks`` — the
    row, not a direct call of the shell helper."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS),
                 modules=[{"name": "core", "paths": ["tally/**"],
                           "criticality": "high"}])
    wave_project.deliver(ns, "S-9.01", {"tally/blade.py": "x = 1\n"})
    rp.stamp_property(ns.root, {"method": "proof", "module": "core"})
    rp.stamp_property(ns.root, {"method": "fuzz", "module": "core"})
    ns.head = _head(ns.root)
    wave_project.set_keys(ns.root, "commands", proofs="exit 3",
                          fuzz="run --seconds {seconds}")
    answer = _run(ns, _scope(ns), "proofs")
    assert answer.failures, "a failing proof fails the row"
    assert any("exit 3" in one for one in answer.failures)
    ns_scope = _scope(ns)
    from vsdd.gates.checks.formal import _fuzz_shell

    text = _fuzz_shell(ns_scope)
    assert text == "run --seconds 300", text
    # the fuzz row through its real command: ``{seconds}`` is filled from
    # the limits, so the command runs and passes; with the shell dropped the
    # literal ``{seconds}`` reaches sh and the row fails (RG3 Q5)
    wave_project.set_keys(ns.root, "commands", fuzz="test {seconds} -eq 300")
    answer = _run(ns, _scope(ns, "frm00030fuzz0000"), "fuzz")
    assert not answer.failures, answer.failures
    assert answer.metrics["checks"]["fuzz"]["passed"] is True


def test_proven_needs_three_rows(tmp_path):
    """D12: ``proven`` is the set when harness, proofs and fuzz all pass;
    one failing row of the three, and the ids are not proven."""
    from vsdd.gates.gate_release import _proven

    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS),
                 modules=[{"name": "core", "paths": ["tally/**"],
                           "criticality": "high"}])
    wave_project.deliver(ns, "S-9.01", {"tally/blade.py": "x = 1\n"})
    rp.stamp_property(ns.root, {"method": "proof", "module": "core"})
    ns.head = _head(ns.root)
    wave_project.set_keys(ns.root, "paths", harness=["proofs/**"])
    rp.write_harness(ns, "VP-001")
    scope = _scope(ns)
    statuses = {"formal": "passed"}
    assert _proven(scope, statuses) == ["VP-001"]
    statuses = {"formal": "failed"}
    assert _proven(scope, statuses) == []


def _head(root):
    import subprocess

    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=root,
                          capture_output=True, text=True).stdout.strip()


def test_unreadable_property_through_dispatch(tmp_path):
    """5.1 h, the review's finding 6: with one unreadable property file and
    no parseable one, ``gate release --only formal`` does not pass blind —
    it exits 1 and the answer names the file that does not load."""
    import io
    import json as _json
    from pathlib import Path

    from vsdd.cli import dispatch

    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS),
                 modules=[{"name": "core", "paths": ["tally/**"],
                           "criticality": "high"}],
                 properties=[])
    wave_project.deliver(ns, "S-9.01", {"tally/blade.py": "x = 1\n"})
    stamped = rp.stamp_property(ns.root, {"method": "fuzz", "module": "core"})
    broken = ns.root / stamped["path"]
    broken.write_text("---\nid: VP-001\ntitle: Broken\nfrontmatter that never"
                      " closes\n", encoding="utf-8")
    ns.head = _head(ns.root)
    home = Path(ns.root).parents[1]
    out, err = io.StringIO(), io.StringIO()
    from tests.unit.story_ready import write_caller

    code = dispatch.main(
        ["-C", str(ns.root), "gate", "release", "--only", "formal",
         "--run", ns.run, "--json"],
        stdout=out, stderr=err, stdin_tty=True,
        environ={"HOME": str(home), "VSDD_CALLER": write_caller(ns.root)})
    result = _json.loads(out.getvalue())
    assert code == 1, (result, err.getvalue())
    assert result["passed"] is False
    assert any("the property file" in one and "VP-001.md" in one
               and "does not load" in one for one in result["failures"]), \
        result["failures"]
