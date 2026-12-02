"""The tests-first rule in process (plan rules.md section 7).

The row is passed as ``entries`` until it lands in the registry; the runner
then loads the rule module by the row's id. The story worktree is a real
survey's, from ``rule_projects.story_project``.
"""

from __future__ import annotations

from tests.hooks import runner_helpers as helpers
from tests.hooks import rule_projects
from tests.hooks.runner_helpers import run_hook
from tests.hooks.test_runner import base_env
from vsdd.hooks.model import RuleEntry

ATOMS = ("Edit", "Write", "MultiEdit", "NotebookEdit", "Bash")

ROW = RuleEntry(
    id="tests-first",
    on=(("PreToolUse", ATOMS),),
    kind="gate",
    fail="closed",
    spike_exempt=True,
    summary="fixture row for the tests-first tests",
)


def call(p, agent_type: str, *, file_path: str | None = None, command: str | None = None,
         cwd=None):
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Edit" if file_path else "Bash",
        "session_id": "sess-rules",
        "agent_type": agent_type,
        "cwd": str(cwd if cwd is not None else p.worktree),
        "tool_input": (
            {"command": command}
            if command
            else {"file_path": file_path, "old_string": "a", "new_string": "b"}
        ),
    }
    code, out, err = run_hook(payload, "gate", entries=(ROW,),
                              env=base_env(p.root))
    # fix-walls-anchor-r2-C2-4: under the machine's load the rule's runner
    # once missed its 4 s deadline and the answer came back tagged
    # 'tests-first/runner_timeout'. That answer is repeated once and the
    # assertion is made on the second answer; a real timeout repeats and
    # still fails.
    if "tests-first/runner_timeout" in err:
        code, out, err = run_hook(payload, "gate", entries=(ROW,),
                                  env=base_env(p.root))
    return code, err


def test_source_before_and_after_red(tmp_path):
    p = rule_projects.story_project(tmp_path)
    source = str(p.worktree / "src" / "lib.rs")

    # Before red: the implementer and the main session are blocked, the
    # test writer's before-red grant is not.
    assert call(p, "vsdd-factory:implementer", file_path=source)[0] == 10
    assert call(p, "", file_path=source)[0] == 10
    code, err = call(p, "vsdd-factory:test-writer", file_path=source)
    assert code == 0, err

    rule_projects.red(p)
    # After red: the implementer writes source, the test writer's grant is spent.
    code, err = call(p, "vsdd-factory:implementer", file_path=source)
    assert code == 0, err
    code, err = call(p, "vsdd-factory:test-writer", file_path=source)
    assert code == 10, err
    assert "red_already_recorded" in err, err
    code, err = call(p, "", file_path=source)
    assert code == 0, err

    # The record holds across the implementer's own commits: the lookup is
    # not tied to the head commit, so a real commit happens here
    # (S4R-rules-18).
    rule_projects.commit(p)
    later = str(p.worktree / "src" / "other.rs")
    assert call(p, "vsdd-factory:implementer", file_path=later)[0] == 0


def test_frozen_tests(tmp_path):
    p = rule_projects.story_project(tmp_path)
    rule_projects.freeze(p.root, ["tests/test_sample.py"])
    rule_projects.red(p, frozen=["tests/test_sample.py"])

    frozen = str(p.worktree / "tests" / "test_sample.py")
    free = str(p.worktree / "tests" / "test_other.py")

    # The test writer may change a frozen test (its row grants tests:frozen).
    code, err = call(p, "vsdd-factory:test-writer", file_path=frozen)
    assert code == 0, err
    # The implementer and the verifier get red_test_frozen on it...
    for agent in ("vsdd-factory:implementer", "vsdd-factory:verifier", ""):
        code, err = call(p, agent, file_path=frozen)
        assert code == 10, (agent, err)
        assert "red_test_frozen" in err, err
    # ...and an unfrozen test file passes.
    code, err = call(p, "vsdd-factory:verifier", file_path=free)
    assert code == 0, err
    # src/parser/tests.rs is a test file: the tests glob wins the precedence.
    nested = str(p.worktree / "src" / "parser" / "tests.rs")
    code, err = call(p, "vsdd-factory:test-writer", file_path=nested)
    assert code == 0, err
    # The fix sends the implementer and the verifier back blocked, with the
    # test named for data.test_defects (S4R-rules-16) — not to the refreeze
    # command their rows cannot run.
    code, err = call(p, "vsdd-factory:implementer", file_path=frozen)
    assert "data.test_defects" in err, err
    assert "tests/test_sample.py" in err, err
    assert "Instead: Return blocked again" in err, err


def test_refrozen_set_stays_frozen(tmp_path):
    p = rule_projects.story_project(tmp_path)
    rule_projects.freeze(p.root, ["tests/test_sample.py"])
    rule_projects.red(p, frozen=["tests/test_sample.py"])

    # The test writer changes one frozen test; the re-freeze record lists the
    # whole set, one file added in the fix included (P3SEAM-15). A real
    # commit separates the two records, so both exist and the frozen set is
    # the latest record's (S4R-rules-17).
    rule_projects.commit(p)
    rule_projects.freeze(p.root, ["tests/test_added.py"])
    rule_projects.red(
        p,
        frozen=["tests/test_sample.py", "tests/test_added.py"],
        refreeze=True,
    )

    for name in ("tests/test_sample.py", "tests/test_added.py"):
        frozen = str(p.worktree / name)
        code, err = call(p, "vsdd-factory:implementer", file_path=frozen)
        assert code == 10, (name, err)
        assert "red_test_frozen" in err, err


def test_frozen_test_through_symlinked_parent(tmp_path):
    """A parent directory that is a symlink — macOS /tmp, a linked home —
    leaves the resolved path in another spelling of the same worktree; the
    frozen test is still the frozen test (S4R-rules-2). The call goes through
    Bash, whose write targets keep the spelling they were given: an ``Edit``
    target is resolved by the runner, and both spellings would coincide."""
    p = rule_projects.story_project(tmp_path)
    rule_projects.freeze(p.root, ["tests/test_sample.py"])
    rule_projects.red(p, frozen=["tests/test_sample.py"])

    alias = tmp_path / "aliased"
    alias.symlink_to(tmp_path, target_is_directory=True)
    worktree = alias / p.worktree.relative_to(tmp_path)
    assert worktree != p.worktree  # the two spellings really differ
    command = "echo x > tests/test_sample.py"
    code, err = call(
        p, "vsdd-factory:verifier", command=command, cwd=worktree
    )
    assert code == 10, err
    assert "red_test_frozen" in err, err


def test_story_lookups_taken_once(tmp_path, monkeypatch):
    """The per-story lookups (the kind's red gate, the red record) are taken
    once per story, not once per written path: one multi-path Bash write in
    one story costs one lookup of each (S4R-rules-19)."""
    p = rule_projects.story_project(tmp_path)
    rule_projects.red(p)

    from vsdd.state import gate_evidence, story_unit

    counts = {"kind": 0, "evidence": 0}
    real_kind = story_unit.story_kind
    real_evidence = gate_evidence.evidence

    def counting_kind(project, story):
        counts["kind"] += 1
        return real_kind(project, story)

    def counting_evidence(project, gate, story):
        counts["evidence"] += 1
        return real_evidence(project, gate, story)

    monkeypatch.setattr(story_unit, "story_kind", counting_kind)
    monkeypatch.setattr(gate_evidence, "evidence", counting_evidence)

    sources = " ".join(
        f"{p.worktree}/src/{name}.rs" for name in ("one", "two", "three")
    )
    command = f"sed -i 's/a/b/' {sources}"
    code, err = call(p, "vsdd-factory:implementer", command=command)
    assert code == 0, err  # after red, every path passes and is judged
    assert counts["kind"] == 1, counts
    assert counts["evidence"] == 1, counts


def test_bash_writes(tmp_path):
    p = rule_projects.story_project(tmp_path)
    before = f"sed -i 's/a/b/' {p.worktree}/src/main.rs"
    before_e = f"sed -i -e 's/a/b/' {p.worktree}/src/main.rs"
    redirect = f"echo x > {p.worktree}/tests/test_sample.py"
    rm_glob = f"rm {p.worktree}/build/*.o"

    # Before red, the implementer's sed on source is the edit it stands for,
    # with the script as an option too (S4R-rules-1).
    code, err = call(p, "vsdd-factory:implementer", command=before)
    assert code == 10, err
    assert "no_red_evidence" in err, err
    code, err = call(p, "vsdd-factory:implementer", command=before_e)
    assert code == 10, err
    assert "no_red_evidence" in err, err

    rule_projects.freeze(p.root, ["tests/test_sample.py"])
    rule_projects.red(p)

    # After red the same sed passes, a redirect into a frozen test does not,
    # and rm of an unclassified glob is free.
    code, err = call(p, "vsdd-factory:implementer", command=before)
    assert code == 0, err
    code, err = call(p, "vsdd-factory:implementer", command=before_e)
    assert code == 0, err
    code, err = call(p, "vsdd-factory:implementer", command=redirect)
    assert code == 10, err
    assert "red_test_frozen" in err, err
    code, err = call(p, "vsdd-factory:implementer", command=rm_glob)
    assert code == 0, err


def test_unreadable_write_is_the_edit_it_could_be(tmp_path):
    """The command string of ``sh -c``/``bash -c`` is read when it is itself
    a plain readable command (decision ORCH-8, step4-rules-fix-3-C2-2): a
    frozen-test target is held after red, a source target before red. A
    string the rule cannot read passes, silently — the green and red gates
    are the guarantee."""
    p = rule_projects.story_project(tmp_path)
    implementer = "vsdd-factory:implementer"
    readable = 'sh -c "sed -i s/a/b/ src/lib.rs"'
    readable_bash = "bash -ec 'sed -i s/a/b/ src/lib.rs'"
    split = 'env -S "sed -i s/a/b/ src/lib.rs"'
    opaque_string = 'sh -c "sed -i s/a/b/ $TARGET"'

    # Before red the readable command strings are read: product source.
    for command in (readable, readable_bash):
        code, err = call(p, implementer, command=command)
        assert code == 10, (command, err)
        assert "no_red_evidence" in err, (command, err)
    # The test writer's before-red grant covers the same read.
    code, err = call(p, "vsdd-factory:test-writer", command=readable)
    assert code == 0, err
    # A string that is not plainly readable passes, silently.
    for command in (split, opaque_string,
                    'sh -c "sed -i s/a/b/ $(pick a file)"'):
        code, err = call(p, implementer, command=command)
        assert code == 0, (command, err)

    rule_projects.freeze(p.root, ["tests/test_sample.py"])
    rule_projects.red(p)

    # After red, a readable string that writes the frozen test is held.
    for command in ('sh -c "echo x > tests/test_sample.py"',
                    "bash -c 'sed -i s/a/b/ tests/test_sample.py'",
                    'sh -c "cp other.py tests/test_sample.py"'):
        code, err = call(p, implementer, command=command)
        assert code == 10, (command, err)
        assert "red_test_frozen" in err, (command, err)
    # The readable source write passes as ever, as do the unreadable ones.
    for command in (readable, readable_bash, split, opaque_string):
        code, err = call(p, implementer, command=command)
        assert code == 0, (command, err)


def test_an_opaque_command_string_passes_before_red(tmp_path):
    """A command string is read to the end since decision D2: what a
    segment runs inside itself is read at parse time, so the writes the
    once-opaque string held are held like plain ones (plan rules-order 2,
    the corrected expectation)."""
    p = rule_projects.story_project(tmp_path)
    implementer = "vsdd-factory:implementer"
    for command in (
        "sh -c 'echo $(date) > src/x.py'",
        'sh -c "sh -c \'echo x > src/x.py\'"',
    ):
        code, err = call(p, implementer, command=command)
        assert code == 10, (command, err)
        assert "no_red_evidence" in err, (command, err)


def test_not_applied(tmp_path):    # A story whose kind has no red gate, a write outside any story worktree,
    # and a path in no class: the rule does not apply.
    p = rule_projects.story_project(tmp_path, kind="facade")
    assert call(p, "vsdd-factory:implementer", file_path=str(p.worktree / "src" / "lib.rs"))[0] == 0

    # A docs story has no red gate either (S4R-rules-26).
    docs = rule_projects.story_project(tmp_path, kind="docs")
    assert call(docs, "vsdd-factory:implementer", file_path=str(docs.worktree / "src" / "lib.rs"))[0] == 0

    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "session_id": "sess-rules",
        "cwd": str(p.root),
        "tool_input": {"command": f"echo x > {p.root}/src/main.rs"},
    }
    code, _out, err = run_hook(payload, "gate", entries=(ROW,), env=base_env(p.root))
    assert code == 0, err

    unclassified = str(p.worktree / "notes" / "scratch.txt")
    assert call(p, "vsdd-factory:implementer", file_path=unclassified)[0] == 0

    # A spike worktree is exempt (the row's spike_exempt): a source-shaped
    # path under .worktrees/spike-probe passes. The case documents the
    # exemption's reach, it cannot fail by itself: a spike directory is no
    # story, so the rule is silent there with or without the exemption
    # (S4R-rules-26). The runner's skip itself is hooked-runner's to prove.
    spike = p.root / ".worktrees" / "spike-probe"
    (spike / "src").mkdir(parents=True, exist_ok=True)
    (spike / "src" / "probe.rs").write_text("fn main() {}\n", encoding="utf-8")
    assert call(p, "vsdd-factory:implementer", file_path=str(spike / "src" / "probe.rs"),
                cwd=spike)[0] == 0


def test_read_only_mentions_of_writers_pass(tmp_path):
    """A command the rule reads that mentions a writer without writing is no
    write: it passes after red and before red alike (decision ORCH-8,
    step4-rules-fix-3-C2-3). ``git mv`` and ``git rm`` are judged by their
    operands, so moving or removing product source after red is the
    implementer's ordinary work."""
    p = rule_projects.story_project(tmp_path)
    implementer = "vsdd-factory:implementer"
    read_only = (
        "grep -rn rm src",
        "grep -rw sed tests",
        "which sed",
        "python3 -c 'print(1)' touch",
    )
    for command in read_only:
        code, err = call(p, implementer, command=command)
        assert code == 0, (command, err)

    # Before red, git rm and git mv of product source are the writes their
    # operands name.
    for command in ("git mv src/module.py src/module2.py",
                    "git rm -q src/module.py"):
        code, err = call(p, implementer, command=command)
        assert code == 10, (command, err)
        assert "no_red_evidence" in err, (command, err)

    rule_projects.freeze(p.root, ["tests/test_sample.py"])
    rule_projects.red(p, frozen=["tests/test_sample.py"])

    for command in read_only:
        code, err = call(p, implementer, command=command)
        assert code == 0, (command, err)
    for command in ("git mv src/module.py src/module2.py",
                    "git rm -q src/module.py",
                    "git checkout -- src/lib.rs",
                    "git restore src/lib.rs"):
        code, err = call(p, implementer, command=command)
        assert code == 0, (command, err)
    # The same verbs on a frozen test are the writes they stand for.
    for command in ("git rm -q tests/test_sample.py",
                    "git mv tests/test_sample.py tests/test_other.py",
                    "git checkout -- tests/test_sample.py",
                    "git restore tests/test_sample.py",
                    "git checkout tests/test_sample.py"):
        code, err = call(p, implementer, command=command)
        assert code == 10, (command, err)
        assert "red_test_frozen" in err, (command, err)
    # A writer word inside a commit message is message text, not a write.
    message = 'git commit -m "$(cat <<\'MSG\'\nteach rm and touch patience\nMSG)"'
    code, err = call(p, implementer, command=message)
    assert code == 0, (message, err)


def test_heredoc_opener_line_keeps_its_tail(tmp_path, monkeypatch):
    """A redirect, a pipe or a joiner after a here-document opener runs
    there (step4-rules-fix-3-C2-1): a frozen test overwritten through it is
    held after red, a source write before red is held, and after red the
    implementer's ``cat <<'EOF' > src`` is the ordinary write it is. The
    runner's 4 s deadline is taken out of what the test measures (the
    finding widen-gate-guard-r4-C2-3): the event's deadline is widened for
    these calls, and the runner's own tests keep measuring it."""
    import dataclasses

    from vsdd.hooks import registry

    widened = tuple(
        dataclasses.replace(spec, deadline=120.0) if spec.name == "PreToolUse" else spec
        for spec in registry.EVENTS
    )
    monkeypatch.setattr(registry, "EVENTS", widened)
    p = rule_projects.story_project(tmp_path)
    implementer = "vsdd-factory:implementer"
    onto_frozen = "cat <<'EOF' > tests/test_sample.py\nx\nEOF"
    through_tee = "cat <<'EOF' | tee tests/test_sample.py\nx\nEOF"

    # Before red, a source write through the opener line is read.
    code, err = call(p, implementer,
                     command="cat <<'EOF' > src/late_module.py\nx\nEOF")
    assert code == 10, err
    assert "no_red_evidence" in err, err

    rule_projects.freeze(p.root, ["tests/test_sample.py"])
    rule_projects.red(p, frozen=["tests/test_sample.py"])

    for command in (onto_frozen, through_tee):
        code, err = call(p, implementer, command=command)
        assert code == 10, (command, err)
        assert "red_test_frozen" in err, (command, err)
    code, err = call(p, implementer,
                     command="cat <<'EOF' > src/late_module.py\nx\nEOF")
    assert code == 0, err
    # The reverse order of the redirect and the opener reads the same.
    code, err = call(p, implementer,
                     command="cat > src/late_module.py <<'EOF'\nx\nEOF")
    assert code == 0, err


def test_a_write_behind_a_cd_passes_unread(tmp_path):
    """A write behind a cd the parse cannot follow passes, silently
    (decision ORCH-8): the rule blocks what it positively reads, and the
    green and red gates catch whatever else changes a frozen test or makes
    product source. The same write read plainly is still held."""
    p = rule_projects.story_project(tmp_path)
    implementer = "vsdd-factory:implementer"
    rule_projects.freeze(p.root, ["tests/test_sample.py"])
    rule_projects.red(p, frozen=["tests/test_sample.py"])

    # The subshell's write is read since decision D2 (inner_targets): the
    # frozen test behind the cd is held, where it once passed unread.
    code, err = call(
        p, implementer,
        command=f"(cd {p.worktree} && sed -i 's/a/b/' tests/test_sample.py)",
        cwd=p.root,
    )
    assert code == 10, err
    assert "red_test_frozen" in err, err

    for command in (
        f"(cd {p.root.parent / 'untouched'} && sed -i 's/a/b/' notes.txt)",
        "for f in tests/*.py; do sed -i 's/a/b/' \"$f\"; done",
        "find tests -exec sed -i 's/a/b/' {} +",
    ):
        code, err = call(p, implementer, command=command, cwd=p.root)
        assert code == 0, (command, err)
    # A ``cd`` inside the command string is threaded by the parse, so the
    # string is readable to the end: its frozen-test target is held.
    code, err = call(
        p, implementer,
        command=f"sh -c 'cd {p.worktree} && sed -i s/a/b/ tests/test_sample.py'",
        cwd=p.root,
    )
    assert code == 10, err
    assert "red_test_frozen" in err, err
    # The plain, readable write is judged for what it writes.
    code, err = call(
        p, implementer, command="sed -i 's/a/b/' tests/test_sample.py"
    )
    assert code == 10, err
    assert "red_test_frozen" in err, err
    code, err = call(p, implementer, command="sed -i 's/a/b/' notes.txt")
    assert code == 0, err


def test_unreadable_kind_is_strict(tmp_path):
    p = rule_projects.story_project(tmp_path)
    # The story file is gone: the kind cannot be read, and the rule stays
    # strict (decision D4) instead of opening the gate.
    (p.root / ".factory" / "stories" / "E-9" / f"{p.story}.md").unlink()
    source = str(p.worktree / "src" / "lib.rs")
    code, err = call(p, "vsdd-factory:implementer", file_path=source)
    assert code == 10, err
    assert "no_red_evidence" in err, err


def test_ordinary_reader_commands_pass_before_and_after_red(tmp_path):
    """The ordinary read-only commands pass in a story worktree, before and
    after red alike — the five the fourth confirmation measured blocked
    included (step4-rules-fix-4-C2-4, decision ORCH-8)."""
    p = rule_projects.story_project(tmp_path)
    implementer = "vsdd-factory:implementer"
    commands = (
        "grep -E 'git push|git pull' src",
        "grep -rn 'git push; git pull' .",
        "rg -n 'git checkout|git switch' src tests",
        'python3 -c "print(\'a\'); print(\'use git to push\')"',
        'python3 -c "import sys; print(\'run git push origin develop\')"',
        "rg -n todo src",
        "ls src",
        "cat src/main.rs",
        "wc -l src/main.rs",
        "head -5 src/main.rs",
        "python -m pytest -q",
        "uv run pytest -q",
        'python3 -c "print(1)"',
        "find . -name '*.rs'",
        "printf '%s\\n' hello",
        "echo done reading",
    )
    for command in commands:  # before red
        code, err = call(p, implementer, command=command)
        assert code == 0, (command, err)
    rule_projects.red(p)
    for command in commands:  # after red
        code, err = call(p, implementer, command=command)
        assert code == 0, (command, err)


def test_mid_word_hash_hides_no_write(tmp_path):
    """A ``#`` inside a word after a here-document opener is no comment
    (step4-rules-fix-4-C2-1): the write behind it is still read — a frozen
    test after red, product source before red."""
    p = rule_projects.story_project(tmp_path)
    implementer = "vsdd-factory:implementer"
    heredoc = "cat <<'EOF' > notes.md\nbody\nEOF\n"

    # Before red, the source write behind the mid-word # is read.
    for command in (
        heredoc + "echo v#1 > src/lib.rs",
        heredoc + "echo ${#x} > src/lib.rs",
    ):
        code, err = call(p, implementer, command=command)
        assert code == 10, (command, err)
        assert "no_red_evidence" in err, (command, err)
    # A tests-class write passes while no record freezes it yet.
    code, err = call(p, implementer,
                     command=heredoc + "echo v#1 > tests/test_sample.py")
    assert code == 0, err

    rule_projects.freeze(p.root, ["tests/test_sample.py"])
    rule_projects.red(p, frozen=["tests/test_sample.py"])

    for command in (
        heredoc + "echo v#1 > tests/test_sample.py",
        heredoc + "echo ${#x} > tests/test_sample.py",
    ):
        code, err = call(p, implementer, command=command)
        assert code == 10, (command, err)
        assert "red_test_frozen" in err, (command, err)


def test_an_arithmetic_command_hides_no_write(tmp_path):
    """ORCH-10: an arithmetic command holding a ``${...}`` span, ``$#`` or an
    array subscript opens no here-document — the frozen-test write on the
    next line is still read after red."""
    p = rule_projects.story_project(tmp_path)
    implementer = "vsdd-factory:implementer"
    rule_projects.freeze(p.root, ["tests/test_sample.py"])
    rule_projects.red(p, frozen=["tests/test_sample.py"])

    for first in ("(( ${#a} << 1 ))", "(( a[0] << 1 ))", "(( $# << 1 ))"):
        command = f"{first}\necho x > tests/test_sample.py"
        code, err = call(p, implementer, command=command)
        assert code == 10, (command, err)
        assert "red_test_frozen" in err, (command, err)
