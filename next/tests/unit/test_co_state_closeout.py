"""The close-out round of the state and gate code (worktree co-state): one
test per finding the round fixes, plus the reader of the round's table of
breaks. The findings:

- WB-artifacts-rule-6: ``taken`` compares item ids through the item's mint.
- WB-flags-core-8: the artifacts rule's ``frontmatter_invalid`` remedy states
  the case-folding fact on a folded path.
- JR-5: the trial cut by a job's deadline adds no kill of its own (ORCH-12).
- WB-init-detect-1: a :class:`GitError` passes out of ``detect_values``.
- S4R-delivery-C2-1: ``for_record`` names a holder by its exact path.
- WR-baseline-F1-1: the schema checker, the node harness and the baseline
  schema speak ``pattern``.
(WB-artifacts-rule-5, the tie of the class names, is held by
``test_artifacts_rule_lock.py::test_l_tie`` and is not made twice here.)

The second round on the batch (co-state-r2) adds: the ``id_mismatch`` remedy
states the case-folding fact on a folded path (WB-flags-core-8, the fact now
set for every error of a folded form); ``detect_values`` and
``detect_and_render`` raise on a directory that is no repository
(WB-init-detect-1, the first git call under ``check=True``); the subset
checker demands the anchored pattern form and the two copies of the baseline
schema agree on it (co-state-C1-2); a holder's spelling is replaced only
where it ends a path component (co-state-C1-5). The guard of
``test_schema.py`` naming every unsupported keyword is restored there
(co-state-C1-1).

The third round on the batch (co-state-r3) adds: the holder's spelling is
replaced before every terminator — the end of the text, a separator, a
quote, whitespace of every kind, ':', ',', ';' and ')' — and at a
sentence-ending '.', while a longer path that only begins with the spelling
still stands (co-state-C1-5); and the anchored pattern is one whole group,
whose inner text compiles by itself (co-state-C1-2).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

import tests.unit.state_fixtures as fx
from tests.design import design_path
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from tests.tree import tree_path
from vsdd.delivery import local as delivery_local
from vsdd.hooks import registry
from vsdd.state import artifact_lock as AL
from vsdd.state import detection
from vsdd.state.gitrun import GitError

ROW = {row.id: row for row in registry.RULES}["artifacts"]


def _bare_repo(tmp_path: Path, name: str = "proj") -> Path:
    root = tmp_path / name
    root.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    subprocess.run(
        ["git", "-C", str(root), "config", "user.name", "Factory Test"], check=True
    )
    subprocess.run(
        ["git", "-C", str(root), "config", "user.email", "factory@example.test"],
        check=True,
    )
    (root / "README.md").write_text("# proj\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "README.md"], check=True)
    subprocess.run(
        ["git", "-C", str(root), "commit", "-qm", "a readme"], check=True, capture_output=True
    )
    return root


# ------------------------------------------------- WB-artifacts-rule-6: taken --


def _domain(root: Path) -> tuple[Path, str, str]:
    d = root / ".factory/specs/product/domain"
    d.mkdir(parents=True)
    first = d / "capabilities.md"
    first.write_text("---\ntitle: Capabilities\n---\n\n## CAP-001: Ingestion\n", encoding="utf-8")
    return root, first.relative_to(root).as_posix(), (d / "other-capabilities.md").relative_to(
        root
    ).as_posix()


def test_taken_compares_ids_through_the_mint(tmp_path):
    """One number in two spellings is one id: a heading CAP-0001 is already
    taken by a neighbour's CAP-001, the message names the mint's spelling,
    and the next free id follows the number (WB-artifacts-rule-6)."""
    root, first, second = _domain(tmp_path)
    problems = AL.taken(root, second, "---\ntitle: More\n---\n\n## CAP-0001: Again\n")
    assert [(p.code, p.message) for p in problems] == [
        (
            "id_mismatch",
            f"CAP-001 is already taken: {first} defines it; the next free id is CAP-002",
        )
    ], problems


def test_taken_mint_comparison_runs_both_ways(tmp_path):
    """The comparison is symmetric: whichever spelling the neighbour holds,
    the mint's spelling names the clash."""
    root, _first, second = _domain(tmp_path)
    neighbour = root / ".factory/specs/product/domain/capabilities.md"
    neighbour.write_text(
        "---\ntitle: Capabilities\n---\n\n## CAP-0001: Ingestion\n", encoding="utf-8"
    )
    problems = AL.taken(root, second, "---\ntitle: More\n---\n\n## CAP-001: Again\n")
    assert len(problems) == 1, problems
    assert problems[0].message.startswith("CAP-001 is already taken: "), problems


def test_taken_two_spellings_in_one_file_are_one_id_twice(tmp_path):
    """The same number twice in one file is ``defined more than once`` in its
    mint spelling, whatever the spellings (WB-artifacts-rule-6)."""
    root, _first, second = _domain(tmp_path)
    problems = AL.taken(
        root, second, "---\ntitle: More\n---\n\n## CAP-0001: A\n\n## CAP-001: B\n"
    )
    assert [(p.code, p.message) for p in problems] == [
        ("id_mismatch", "CAP-001 is defined more than once by this file")
    ], problems


def test_taken_same_heading_twice_still_counts(tmp_path):
    """Two headings with the identical id are one id twice: the mint spelling
    is counted per heading, not per distinct spelling (WB-artifacts-rule-6,
    caught by r::taken's twice-in-the-text case)."""
    root, _first, second = _domain(tmp_path)
    problems = AL.taken(
        root, second, "---\ntitle: More\n---\n\n## CAP-002: A\n\n## CAP-002: B\n"
    )
    assert [(p.code, p.message) for p in problems] == [
        ("id_mismatch", "CAP-002 is defined more than once by this file")
    ], problems


def test_taken_free_ids_still_pass(tmp_path):
    """A free id, tight or wider than the mint's minimum, draws no problem."""
    root, _first, second = _domain(tmp_path)
    assert AL.taken(root, second, "---\ntitle: More\n---\n\n## CAP-002: Next\n") == []
    assert AL.taken(root, second, "---\ntitle: More\n---\n\n## CAP-1000: Next\n") == []


# --------------------------------------------- WB-flags-core-8: the fold fact --


FLAG_RECORD = (
    "---\nid: auto-allow\ntitle: Auto allow\nstatus: active\ntype: boolean\n"
    "origin: new\nlifetime: permanent\n---\n\nThe flag's body.\n"
)


def _run_rule(root, target, content):
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Write",
        "session_id": "sess_co_state",
        "agent_type": "vsdd-factory:story-writer",
        "agent_id": "agent-1",
        "cwd": str(root),
        "tool_input": {"file_path": str(target), "content": content},
    }
    code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=base_env(root))
    return code, err


@pytest.mark.skipif(
    sys.platform != "darwin",
    reason="the remedy speaks where the platform folds case; elsewhere the write lands nowhere else",
)
def test_folded_path_remedy_states_the_case_folding_fact(tmp_path):
    """A content mismatch on a folded path: the rule's remedy states the
    measured platform fact and names the file the write lands in
    (WB-flags-core-8)."""
    root = fx.make_project(tmp_path)
    flags = root / ".factory/stories/flags"
    flags.mkdir(parents=True)
    (flags / "auto-allow.md").write_text(FLAG_RECORD, encoding="utf-8")
    bad = FLAG_RECORD.replace("status: active\n", "")  # a required key gone
    code, err = _run_rule(root, flags / "Auto-Allow.md", bad)
    assert code == 10, err
    assert "artifacts/frontmatter_invalid" in err, err
    assert "differs only in case" in err, err
    assert "auto-allow.md" in err, err


def test_unfolded_path_remedy_carries_no_case_folding_fact(tmp_path):
    """Without a folded twin on disk the remedy is the plain one (the fact is
    stated only where the fold is the story, WB-flags-core-8)."""
    root = fx.make_project(tmp_path)
    flags = root / ".factory/stories/flags"
    flags.mkdir(parents=True)
    (flags / "auto-allow.md").write_text(FLAG_RECORD, encoding="utf-8")
    bad = FLAG_RECORD.replace("status: active\n", "").replace(
        "id: auto-allow", "id: other-key"
    )
    code, err = _run_rule(root, flags / "other-key.md", bad)
    assert code == 10, err
    assert "artifacts/frontmatter_invalid" in err, err
    assert "differs only in case" not in err, err


@pytest.mark.skipif(
    sys.platform != "darwin",
    reason="the remedy speaks where the platform folds case; elsewhere the write lands nowhere else",
)
def test_id_mismatch_remedy_states_the_case_folding_fact(tmp_path):
    """A content clash on a folded path: the ``id_mismatch`` remedy states the
    case-folding fact too (WB-flags-core-8). With auto-allow.md on disk, the
    write to Auto-Allow.md of the record whose id is Auto-Allow is refused
    ``artifacts/id_mismatch``, and the remedy names the file the write lands
    in (measured through the hook runner before the fix: the remedy was the
    plain 'Correct that and write the file again.')."""
    root = fx.make_project(tmp_path)
    flags = root / ".factory/stories/flags"
    flags.mkdir(parents=True)
    (flags / "auto-allow.md").write_text(FLAG_RECORD, encoding="utf-8")
    content = FLAG_RECORD.replace("id: auto-allow", "id: Auto-Allow")
    code, err = _run_rule(root, flags / "Auto-Allow.md", content)
    assert code == 10, err
    assert "artifacts/id_mismatch" in err, err
    assert "differs only in case" in err, err
    assert "auto-allow.md" in err, err


def test_folded_twin_reads_the_call_spelling():
    """The twin is the file the call's spelling folds onto: the call names one
    spelling, the file on disk is spelled differently (WB-flags-core-8)."""
    from types import SimpleNamespace

    from vsdd.rules.artifacts import _folded_twin

    def ctx(name):
        return SimpleNamespace(
            target_literal=None if name is None else Path(f"/r/.factory/stories/flags/{name}")
        )

    assert (
        _folded_twin(ctx("Auto-Allow.MD"), ".factory/stories/flags/auto-allow.md")
        == "auto-allow.md"
    )
    assert _folded_twin(ctx("auto-allow.md"), ".factory/stories/flags/auto-allow.md") == ""
    assert (
        _folded_twin(ctx("other-key.md"), ".factory/stories/flags/auto-allow.md")
        == ""
    )
    assert _folded_twin(ctx(None), ".factory/stories/flags/auto-allow.md") == ""


# ------------------------------------------------------ JR-5: the spare kill ---


def test_deadline_cut_adds_no_kill_of_its_own(tmp_path, monkeypatch):
    """The deadline branch of ``ctx.run`` TERMs, graces, KILLs and reaps the
    whole group (ORCH-12); the trial cut by the deadline calls
    ``_kill_group`` no more (JR-5)."""
    calls: list[int] = []
    monkeypatch.setattr(detection, "_kill_group", calls.append)
    root = _bare_repo(tmp_path)
    trial = detection._one_trial(root, "commands.test", "sleep 30", 1.0)
    assert trial["cut"] is True, trial
    assert trial["started"] is True, trial
    assert calls == [], calls


# --------------------------------------- WB-init-detect-1: GitError passes out --


@pytest.mark.parametrize("subcommand", ["remote", "show-ref", "symbolic-ref"])
def test_detect_values_lets_a_git_fault_pass(tmp_path, monkeypatch, subcommand):
    """Git failing inside detection is an error, never a plausible
    configuration (WB-init-detect-1)."""
    root = _bare_repo(tmp_path)
    real_git = detection.git

    def blind(cwd, *args, **kwargs):
        if args and args[0] == subcommand:
            raise GitError(f"git {subcommand} exploded", 1, "exploded")
        return real_git(cwd, *args, **kwargs)

    monkeypatch.setattr(detection, "git", blind)
    with pytest.raises(GitError):
        detection.detect_values(root)


def test_init_refuses_when_detection_git_blind(tmp_path, monkeypatch):
    """``init`` refuses (exit 2) when the git detection reads through fails,
    and leaves no state branch behind (WB-init-detect-1)."""
    root = _bare_repo(tmp_path)
    real_git = detection.git

    def blind(cwd, *args, **kwargs):
        if args and args[0] == "remote":
            raise GitError("git remote exploded", 1, "exploded")
        return real_git(cwd, *args, **kwargs)

    monkeypatch.setattr(detection, "git", blind)
    import io

    from vsdd.cli import dispatch

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), "init", "--json"],
        stdout=out,
        stderr=err,
        stdin_tty=True,
        environ={"HOME": str(root.parent)},
    )
    assert code == 2, err.getvalue()
    assert "exploded" in err.getvalue(), err.getvalue()
    branches = subprocess.run(
        ["git", "-C", str(root), "for-each-ref", "refs/heads"],
        capture_output=True,
        text=True,
    ).stdout
    assert "factory-artifacts" not in branches


# ------------------------------------- S4R-delivery-C2-1: the exact holder path --


def test_for_record_names_the_holder_by_its_exact_path(tmp_path):
    """The holder of a dirty checkout is named by the exact spellings of
    ``git worktree list``: a holder whose path holds a space is stored whole,
    under its right basename (S4R-delivery-C2-1)."""
    root = _bare_repo(tmp_path)
    holder = tmp_path / "outside co"
    subprocess.run(
        ["git", "-C", str(root), "worktree", "add", str(holder), "-b", "elsewhere"],
        check=True,
        capture_output=True,
    )
    dirty = delivery_local.for_record(
        root,
        f"the merge of S-9.01 would overwrite uncommitted changes in {holder}: "
        "commit or stash them there",
    )
    assert str(holder) not in dirty
    assert "a checkout outside the project (outside co)" in dirty, dirty


def test_for_record_leaves_a_tool_line_alone(tmp_path):
    """An absolute path in git's or a hook's own line is no checkout: it stays
    as it was written (S4R-delivery-C2-1)."""
    root = _bare_repo(tmp_path)
    line = "error: /usr/local/bin/black: not found"
    assert delivery_local.for_record(root, line) == line
    referenced = "unable to access '/Users/name/.config/git/attributes'"
    assert delivery_local.for_record(root, referenced) == referenced


def test_for_record_still_drops_this_projects_path(tmp_path):
    """D33-21's own half stands: this project's absolute path is gone from the
    stored detail, outside holders named or not (S4R-delivery-C2-1)."""
    root = _bare_repo(tmp_path)
    text = f"locked at {root}/.factory/local/delivery/S-9.01.lock: held"
    stored = delivery_local.for_record(root, text)
    assert str(root) not in stored
    assert "delivery/S-9.01.lock" in stored


def test_outside_holders_leaves_the_projects_own_worktree_out(tmp_path):
    """The main checkout is a worktree of the list: it is not an outside
    holder (S4R-delivery-C2-1)."""
    root = _bare_repo(tmp_path)
    holders = delivery_local.outside_holders(root)
    assert str(root) not in holders and f"{root}/".rstrip("/") not in holders
    holder = tmp_path / "away"
    subprocess.run(
        ["git", "-C", str(root), "worktree", "add", str(holder), "-b", "away"],
        check=True,
        capture_output=True,
    )
    holders = delivery_local.outside_holders(root)
    assert holders == [str(holder)] or str(holder) in holders
    assert str(root) not in holders


# ------------------------------------------ WR-baseline-F1-1: the pattern keyword --


HEX = "[0-9a-f]{40}|[0-9a-f]{64}"


def test_validate_enforces_a_pattern_on_strings():
    from vsdd import schema

    schema_obj = {"type": "string", "pattern": HEX}
    assert schema.is_valid("a" * 64, schema_obj)
    assert schema.is_valid("b" * 40, schema_obj)
    errors = schema.validate("z" * 40, schema_obj)
    assert len(errors) == 1 and "does not match the pattern" in str(errors[0])
    errors = schema.validate(("a" * 64) + "z", schema_obj)
    assert len(errors) == 1  # a full match is required, not a search
    # a pattern constrains strings only: a null instance passes it untouched
    nullable = {"type": ["string", "null"], "pattern": HEX}
    assert schema.validate(None, nullable) == []


def test_the_subset_checker_admits_pattern():
    """The admitted spelling is the anchored form (co-state-C1-2), and an
    unsupported keyword beside a good pattern is still named."""
    from vsdd import schema

    schema.check_subset({"type": "string", "pattern": "^(?:x)$"})
    with pytest.raises(ValueError) as excinfo:
        schema.check_subset({"type": "string", "format": "uri", "pattern": "^(?:x)$"})
    assert "$.format" in str(excinfo.value)


def test_the_subset_checker_demands_a_compiling_pattern():
    """A pattern that compiles but is refused on its form fails there; a
    pattern of the anchored form that does not compile is still named
    'invalid pattern' (co-state-C1-2), and a non-string is no pattern."""
    from vsdd import schema

    with pytest.raises(ValueError) as excinfo:
        schema.check_subset({"type": "string", "pattern": "^(?:x))$"})
    assert "invalid pattern" in str(excinfo.value)
    with pytest.raises(ValueError) as excinfo:
        schema.check_subset({"type": "string", "pattern": 5})
    assert "not a string" in str(excinfo.value)


def test_shipped_schemas_still_load():
    """The shipped schemas are the single source: the registry they build
    admits ``pattern`` and the whole shipped set still loads
    (WR-baseline-F1-1)."""
    from vsdd import schema

    registry_ = schema.load_registry(Path(__file__).resolve().parents[2] / "plugins" /
                                    "vsdd-factory" / "schemas")
    assert "baseline.schema.json" in registry_


def test_baseline_head_pattern():
    """The baseline summary's ``head`` carries its lexical bound in the schema:
    40 or 64 lowercase hex digits, nothing else (WR-baseline-F1-1)."""
    from vsdd import schema

    path = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "schemas" / \
        "baseline.schema.json"
    summary = json.loads(path.read_text(encoding="utf-8"))["oneOf"][0]
    instance = {
        "kind": "summary",
        "v": 1,
        "source": "ingest",
        "head": "a" * 64,
        "release_tag": "",
        "facts": {"suite": None, "junit": None, "ci": False},
        "contracts": {"count": 0, "pages": 0, "digest": ""},
        "parts": {},
    }
    assert schema.validate(instance, summary, {}) == []
    for bad in ("", "z" * 40, ("a" * 64) + "b", "A" * 40):
        instance["head"] = bad
        errors = schema.validate(instance, summary, {})
        assert errors, bad
        assert "does not match the pattern" in " ".join(str(e) for e in errors), bad


def test_the_node_harness_enforces_the_pattern_too():
    """The harness's validator speaks the same keyword with the same full-match
    sense, so the platform and the tool cannot drift apart
    (WR-baseline-F1-1)."""
    node_script = """
import { pathToFileURL } from 'node:url'
const { validateValue } = await import(pathToFileURL(process.argv[1]))
const schema = JSON.parse(process.argv[2])
const values = JSON.parse(process.argv[3])
const out = []
for (const value of values) {
  try {
    validateValue(schema, value, '$')
    out.push('')
  } catch (err) {
    out.push(String(err.message))
  }
}
console.log(JSON.stringify(out))
"""
    harness = Path(__file__).resolve().parents[2] / "tests" / "workflows" / "harness.mjs"
    done = subprocess.run(
        [
            "node",
            "--input-type=module",
            "-e",
            node_script,
            str(harness),
            json.dumps({"type": "string", "pattern": HEX}),
            json.dumps(["a" * 64, "z" * 40, ("a" * 64) + "z"]),
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert done.returncode == 0, done.stderr
    answers = json.loads(done.stdout)
    assert answers[0] == "", answers
    assert "does not match the pattern" in answers[1], answers
    assert "does not match the pattern" in answers[2], answers


# ================================== the second round (co-state-r2) ==================================


# ---------------------------------- WB-init-detect-1, second round: a no-repository directory --


def test_detect_values_raise_on_a_plain_directory(tmp_path, monkeypatch):
    """``detect_values`` and ``detect_and_render`` on a directory that is no
    repository raise :class:`GitError` (WB-init-detect-1, second round): the
    first git call runs with ``check=True``, so a git that exits non-zero
    raises, where the ``check=False`` of the first round's break answered a
    plausible configuration (branches.integration ``main``, delivery.mode
    ``local``, state.push ``False`` — measured). The entry-point refusals are
    already pinned in tests/unit/test_init.py:
    ``test_init_not_a_repository_exits_2`` (exit 2, 'not a git repository'),
    and the remotes-blind pair ``test_other_remote_listing_blind_refuses`` /
    ``test_remotes_blind`` ('cannot list the remotes')."""
    plain = tmp_path / "plain"
    plain.mkdir()
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    with pytest.raises(GitError):
        detection.detect_values(plain)
    with pytest.raises(GitError):
        detection.detect_and_render(plain)


# --------------------------------- co-state-C1-2: the anchored pattern form --


def test_the_subset_checker_demands_the_anchored_pattern_form():
    """A shipped pattern takes the anchored form ``^(?:...)$``, under which the
    checker's whole-string sense and JSON Schema's search sense agree
    (co-state-C1-2): the unanchored ``a|b`` is refused naming ``$.pattern``,
    the anchored spelling is admitted."""
    from vsdd import schema

    schema.check_subset({"type": "string", "pattern": "^(?:a|b)$"})
    with pytest.raises(ValueError) as excinfo:
        schema.check_subset({"type": "string", "pattern": "a|b"})
    assert "$.pattern" in str(excinfo.value)


def test_the_subset_checker_demands_one_whole_anchored_group():
    """The anchored form is one group over the whole pattern: beside the
    spelling ``^(?:`` … ``)$`` the inner text must compile by itself, so the
    outer group closes at the final ')' (co-state-C1-2, third round).
    ``^(?:a)|(?:b)$`` spells the form and compiles whole, yet means two
    things — the checker's whole-string sense and JSON Schema's search sense
    disagree on 'axx' and 'xxb', measured — and is refused naming
    ``$.pattern``; so is ``^(?:a)$|^(?:b)$``, whose inner text closes the
    group early. One anchor half missing is refused as before, and the head
    pattern of the shipped baseline schema is of the form."""
    from vsdd import schema

    for pattern in ("^(?:a)|(?:b)$", "^(?:a)$|^(?:b)$", "^(?:a|b)", "(?:a|b)$"):
        with pytest.raises(ValueError) as excinfo:
            schema.check_subset({"type": "string", "pattern": pattern})
        assert "$.pattern" in str(excinfo.value), pattern
    schema.check_subset({"type": "string", "pattern": "^(?:a|b)$"})
    schema.check_subset({"type": "string", "pattern": "^(?:[)])$"})
    head = json.loads(
        (
            Path(__file__).resolve().parents[2]
            / "plugins" / "vsdd-factory" / "schemas" / "baseline.schema.json"
        ).read_text(encoding="utf-8")
    )["oneOf"][0]["properties"]["head"]["pattern"]
    schema.check_subset({"type": "string", "pattern": head})


def test_the_two_baseline_schema_copies_agree_on_the_head_pattern():
    """The shipped copy of the baseline schema and the spec copy are one
    schema: both carry the head's lexical bound in the anchored form
    (co-state-C1-2)."""
    shipped = json.loads(
        (
            Path(__file__).resolve().parents[2]
            / "plugins" / "vsdd-factory" / "schemas" / "baseline.schema.json"
        ).read_text(encoding="utf-8")
    )
    spec = json.loads(
        design_path("schemas/baseline.schema.json").read_text(encoding="utf-8")
    )
    shipped_pattern = shipped["oneOf"][0]["properties"]["head"]["pattern"]
    spec_pattern = spec["oneOf"][0]["properties"]["head"]["pattern"]
    assert shipped_pattern == spec_pattern == "^(?:[0-9a-f]{40}|[0-9a-f]{64})$"


# --------------------------------- co-state-C1-5: a holder at a component end --


def test_for_record_replaces_a_holder_only_at_a_component_end(tmp_path):
    """A path that only begins with a holder's spelling is no mention of the
    checkout: the tool line is stored unchanged, while the holder's own path
    and a path under it are still named as the checkout (co-state-C1-5;
    measured before the fix: ``<tmp>/co-venv/bin/black`` came out as 'a
    checkout outside the project (co)-venv/bin/black')."""
    root = _bare_repo(tmp_path)
    holder = tmp_path / "co"
    subprocess.run(
        ["git", "-C", str(root), "worktree", "add", str(holder), "-b", "elsewhere"],
        check=True,
        capture_output=True,
    )
    tool_line = f"error: {holder}-venv/bin/black: not found"
    assert delivery_local.for_record(root, tool_line) == tool_line
    assert "a checkout outside the project (co)" in delivery_local.for_record(
        root, f"error: {holder}: no such worktree"
    )
    assert "a checkout outside the project (co)" in delivery_local.for_record(
        root, f"error: {holder}/src/x: no such worktree"
    )


def test_for_record_replaces_a_holder_before_every_terminator(tmp_path):
    """The holder's spelling is replaced wherever it is no longer continued
    into a path: at the end of the text and before '/', '"', '\'', ' ', a
    newline inside the text, a tab, '\\r\\n', ':', ',', ';' and ')' the
    checkout is named, and a '.' that closes or ends a sentence begins no
    path ('at <holder>.', 'at <holder>. Then'). A line that continues the
    spelling into a longer path is no mention of the checkout and stays as
    it was written ('<holder>-venv/bin/black: not found' at the least, a
    '<holder>.bak' twin, a numbered '<holder>2/x', a '<holder>.-x' error line
    and a '<holder>_old' twin besides)
    (co-state-C1-5, third round; the '.-x' and '_old' strangers of
    co-state-r3-C1-1). Measured before the fix on the second
    round's terminator list: the holder's absolute path stayed in the record
    before a newline inside the text, a tab, a carriage return and a
    semicolon."""
    root = _bare_repo(tmp_path)
    holder = tmp_path / "co"
    subprocess.run(
        ["git", "-C", str(root), "worktree", "add", str(holder), "-b", "elsewhere"],
        check=True,
        capture_output=True,
    )
    mentions = [
        f"at {holder}",                                         # the end of the text
        f"at {holder}/src/x: no such worktree",                 # '/'
        f'{holder}"locked',                                     # '"'
        f"at {holder}' now",                                    # "'"
        f"at {holder} ready",                                   # ' '
        f"Preparing worktree at {holder}\nHEAD is now at abc",  # '\n' inside the text
        f"checkout:\t{holder}\tlocked",                         # '\t'
        f"at {holder}\r\nnext",                                 # '\r\n'
        f"{holder}: no such worktree",                          # ':'
        f"at {holder}, then gone",                              # ','
        f"fatal: {holder}; log: x",                             # ';'
        f"at ({holder})",                                       # ')'
        f"at {holder}.",                                        # '.' at the end
        f"at {holder}. Then it vanished",                       # '.' mid-sentence
    ]
    for text in mentions:
        stored = delivery_local.for_record(root, text)
        assert "a checkout outside the project (co)" in stored, (text, stored)
        assert str(holder) not in stored, (text, stored)
    strangers = (
        f"error: {holder}-venv/bin/black: not found",
        f"error: {holder}.bak: not found",
        f"error: {holder}2/x: not found",
        # the '-' member of the '.' arm of the lookahead: a holder followed
        # by '.-' is no path of the checkout's, and a holder continued by
        # '_old' is one longer path, not the checkout (co-state-r3-C1-1)
        f"error: {holder}.-x: not found",
        f"error: {holder}_old: not found",
    )
    for text in strangers:
        assert delivery_local.for_record(root, text) == text, text


# --------------------------------------------------------- the table of breaks --


def test_the_table_of_breaks_names_text_standing_once():
    """Every break's ``old`` stands exactly once in its file, and each break
    names the tests that guard it."""
    table = Path(__file__).resolve().parent / "co_state_breaks.json"
    for entry in json.loads(table.read_text(encoding="utf-8")):
        path = tree_path(entry["file"])
        text = path.read_text(encoding="utf-8")
        assert text.count(entry["old"]) == 1, entry["id"]
        assert entry["new"] != entry["old"], entry["id"]
        assert entry.get("tests"), entry["id"]
        assert entry.get("why"), entry["id"]
