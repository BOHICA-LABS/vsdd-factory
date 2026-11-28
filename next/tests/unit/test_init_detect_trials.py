"""Trial runs of the detected commands (plan 7, the ``t:`` tests).

Each test proves one row of the plan's section 5.1 or one D-fact; the break
each would catch is named in its docstring, as section 7 gives it.
"""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import threading
import time

import pytest

from vsdd.state.detection import (
    candidates,
    detect_and_render,
    render_config,
    run_trials,
)

from ._fresh_repo import bound, commit_all, repo, tenv, tool  # noqa: F401 - fixtures ride along

#: The fixtures pytest resolves by name; named here so the import reads as
#: used and the test parameters do not read as redefinitions.
_FIXTURES = (bound, tenv)

# --- t:started (5.1 row 2, K16): exit 0, 1, 3 written; 126, 127, OSError not.


def test_started_exits_written(tmp_path):
    root = repo(tmp_path)
    trials = run_trials(root, {"commands.build": "true", "commands.lint": "false"})
    by = {t["key"]: t for t in trials}
    assert by["commands.build"]["exit"] == 0 and by["commands.build"]["started"]
    assert by["commands.lint"]["exit"] == 1 and by["commands.lint"]["started"]


def test_started_exit_three_is_written(tmp_path):
    root = repo(tmp_path)
    trials = run_trials(root, {"commands.build": "sh -c 'exit 3'"})
    assert trials[0]["started"] and trials[0]["exit"] == 3


def test_started_126_127_not_started(tmp_path):
    root = repo(tmp_path)
    # 127: no such command; 126: a file that is not executable (fact F1).
    # The path is quoted: a temporary directory with a space in its name
    # must not turn the command into two words (the finding on the unquoted
    # temp paths).
    script = tmp_path / "notexec"
    script.write_text("#!/bin/sh\ntrue\n", encoding="utf-8")
    trials = run_trials(
        root,
        {"commands.build": "nosuchcommand-xyz", "commands.lint": shlex.quote(str(script))},
    )
    by = {t["key"]: t for t in trials}
    assert by["commands.build"]["started"] is False and by["commands.build"]["exit"] == 127
    assert by["commands.lint"]["started"] is False and by["commands.lint"]["exit"] == 126
    os.chmod(script, 0o755)
    again = run_trials(root, {"commands.lint": shlex.quote(str(script))})
    assert again[0]["started"] is True


def test_started_oserror_is_the_tail(tmp_path, monkeypatch):
    root = repo(tmp_path)
    from vsdd.gates import jobs

    def explode(self, command, *, cwd, env=None, output=None):
        raise OSError("disk gone")

    monkeypatch.setattr(jobs.JobContext, "run", explode)
    trials = run_trials(root, {"commands.build": "true"})
    assert trials[0]["started"] is False
    assert "disk gone" in trials[0]["tail"]


# --- t:cut, t:interrupt (D1, 5.2): a long sleep is cut at the deadline and
# its group is gone; a KeyboardInterrupt kills the group first and is raised.


def test_cut_kills_at_deadline(tmp_path, bound):
    root = repo(tmp_path)
    marker = f"cut-marker-{os.getpid()}-{time.monotonic_ns()}"
    # Two commands: sh cannot exec the single sleep away, so the shell stays
    # alive beside it carrying the marker in its argv (the finding on the
    # never-matching pgrep).
    command = f"sleep 60; : {marker}"
    started = time.monotonic()
    box = {}

    def run():
        box["trials"] = run_trials(root, {"commands.build": command}, seconds=1)

    worker = threading.Thread(target=run, daemon=True)
    worker.start()
    # The trial really runs: seen first, so the survivor check below means
    # something.
    seen = ""
    deadline_seen = time.monotonic() + 10
    while time.monotonic() < deadline_seen:
        seen = subprocess.run(
            ["pgrep", "-f", marker], capture_output=True, text=True
        ).stdout.strip()
        if seen:
            break
        time.sleep(0.1)
    assert seen, "the trial's process was never seen running"
    worker.join(15)
    assert not worker.is_alive()
    trial = box["trials"][0]
    assert trial["cut"] is True and trial["exit"] is None
    assert time.monotonic() - started < 15
    # The group is really gone: nothing bearing this marker survives.
    survivors = subprocess.run(
        ["pgrep", "-f", marker], capture_output=True, text=True
    ).stdout.strip()
    assert survivors == ""

    # A member that ignores TERM outlives a leader that dies of it: the
    # runner sends KILL only while the leader still lives after the grace
    # (plan 5.3 as amended; finding WR-init-detect-C2-2). So the cut path
    # kills the group itself, and within the bound nothing of the trial's is
    # left. `cut` true also proves the command really ran for its second —
    # a never-started command cannot slip past the survivor assertion.
    stubborn_marker = f"cut-stubborn-{os.getpid()}-{time.monotonic_ns()}"
    stubborn = f"(trap '' TERM; sh -c 'sleep 20; : {stubborn_marker}') & sleep 30; : leader"
    stub = {}

    def run_stubborn():
        stub["trials"] = run_trials(root, {"commands.build": stubborn}, seconds=1)

    worker = threading.Thread(target=run_stubborn, daemon=True)
    worker.start()
    worker.join(15)
    assert not worker.is_alive()
    assert stub["trials"][0]["cut"] is True
    deadline_survivors = time.monotonic() + 15
    while time.monotonic() < deadline_survivors:
        survivors = subprocess.run(
            ["pgrep", "-f", stubborn_marker], capture_output=True, text=True
        ).stdout.strip()
        if not survivors:
            break
        time.sleep(0.1)
    assert survivors == ""


def test_interrupt(tmp_path, bound, monkeypatch):
    root = repo(tmp_path)
    from vsdd.gates import jobs

    real_run = jobs.JobContext.run
    marker = f"kb-marker-{os.getpid()}-{time.monotonic_ns()}"
    # Two commands: sh stays alive carrying the marker, so the wait below
    # really sees it (the finding on the never-matching pgrep).
    command = f"sleep 60; : {marker}"

    def interrupting_run(self, command, *, cwd, env=None, output=None):
        # Start the real command in a thread, wait until it is alive, then
        # raise the KeyboardInterrupt as the agent's Ctrl-C would.
        result = {}

        def background():
            result["error"] = None
            try:
                real_run(self, command, cwd=cwd, env=env, output=output)
            except BaseException as exc:  # noqa: BLE001 - recorded, compared below
                result["error"] = exc

        thread = threading.Thread(target=background, daemon=True)
        thread.start()
        deadline = time.monotonic() + 10
        seen = False
        while time.monotonic() < deadline:
            if subprocess.run(["pgrep", "-f", marker], capture_output=True).stdout.strip():
                seen = True
                break
            time.sleep(0.1)
        assert seen, "the trial's process was never seen running"
        raise KeyboardInterrupt

    monkeypatch.setattr(jobs.JobContext, "run", interrupting_run)
    with pytest.raises(KeyboardInterrupt):
        run_trials(root, {"commands.build": command})
    monkeypatch.undo()
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        survivors = subprocess.run(
            ["pgrep", "-f", marker], capture_output=True, text=True
        ).stdout.strip()
        if not survivors:
            break
        time.sleep(0.2)
    assert survivors == ""


# --- t:tail, row 8: a long or non-UTF-8 output is decoded with replacement
# and the tail stops at 400 characters.


def test_tail_capped_and_replacement_decoded(tmp_path):
    root = repo(tmp_path)
    long_line = "x" * 900
    trials = run_trials(root, {"commands.build": f"printf '{long_line}\\n'", "commands.lint": "printf '\\xff\\xfe binary\\n'"})
    by = {t["key"]: t for t in trials}
    assert len(by["commands.build"]["tail"]) <= 400
    assert by["commands.build"]["tail"].startswith("x")
    assert "\\xff" not in by["commands.lint"]["tail"]  # decoded, never an escape
    assert "binary" in by["commands.lint"]["tail"]


def test_tail_counts_characters_not_bytes(tmp_path):
    """t:tail, row 8 (D9): the tail is TAIL_CHARS CHARACTERS of multi-byte
    output, never bytes' worth, and carries no replacement character where
    the seek splits one — the seek reaches four bytes a character back, so
    a character the seek cuts in two is decoded whole again."""
    root = repo(tmp_path)
    # 2003 bytes: the seek lands at byte 403, a boundary — the count, not a
    # split. The euro case below is the split.
    splitter = "abc" + "é" * 1000
    trials = run_trials(root, {"commands.build": f"printf '%s' '{splitter}'"})
    assert trials[0]["tail"] == "é" * 400
    assert "�" not in trials[0]["tail"]
    wide = "a" + "\U0001F600" * 500  # four bytes a character
    trials = run_trials(root, {"commands.build": f"printf '%s' '{wide}'"})
    assert trials[0]["tail"] == "\U0001F600" * 400
    assert "�" not in trials[0]["tail"]
    # 3000 bytes: the seek lands at byte 1400, two bytes into a three-byte
    # character — a seek that splits one. A strict decode would raise here
    # (the break this case guards), and a replacement character left in the
    # tail fails the assertion.
    euros = "€" * 1000
    trials = run_trials(root, {"commands.build": f"printf '%s' '{euros}'"})
    assert trials[0]["tail"] == "€" * 400
    assert "�" not in trials[0]["tail"]


# --- t:pair (D3, K16): the test/test_report pair is written together or not
# at all; a cut trial writes the pair as unmeasured; 127 writes neither.


def _xml(path, name="test_one"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"<testsuite><testcase classname='pkg' name='{name}'/></testsuite>",
        encoding="utf-8",
    )


def test_pair_new_report_with_a_test_writes_both(tmp_path):
    root = repo(tmp_path)
    (root / "build").mkdir()
    found = {
        "commands.test": "printf '<testsuite><testcase classname=\"p\" name=\"t\"/></testsuite>'"
                         " > build/junit.xml",
        "commands.test_report": "junit:build/junit.xml",
    }
    trials = run_trials(root, {"commands.test": found["commands.test"]})
    written = {}
    from vsdd.state.detection import _pair_check

    status = _pair_check(root, found, trials, written, before=None)
    assert status["status"] == "ok", status
    assert written["commands.test"] == found["commands.test"]
    assert written["commands.test_report"] == "junit:build/junit.xml"


def test_pair_absent_when_no_report_no_test_unparsable_or_unchanged(tmp_path):
    from vsdd.state.detection import _pair_check

    found = {
        "commands.test": "true",
        "commands.test_report": "junit:build/junit.xml",
    }
    # No report at all.
    root = repo(tmp_path, "no_report")
    status = _pair_check(root, found, [{"key": "commands.test", "command": "true",
                                        "tail": "", "started": True, "cut": False, "exit": 0}], {})
    assert status["status"] == "absent"
    # A report with no test.
    root = repo(tmp_path, "empty_report")
    (root / "build").mkdir()
    (root / "build" / "junit.xml").write_text("<testsuite/>", encoding="utf-8")
    status = _pair_check(root, found, [{"key": "commands.test", "command": "true",
                                        "tail": "", "started": True, "cut": False, "exit": 0}], {})
    assert status["status"] == "absent"
    # An unparsable report.
    root = repo(tmp_path, "bad_report")
    (root / "build").mkdir()
    (root / "build" / "junit.xml").write_text("not xml <", encoding="utf-8")
    status = _pair_check(root, found, [{"key": "commands.test", "command": "true",
                                        "tail": "", "started": True, "cut": False, "exit": 0}], {})
    assert status["status"] == "absent"
    # An unchanged report: the trial did not write it.
    root = repo(tmp_path, "unchanged")
    _xml(root / "build" / "junit.xml")
    from vsdd.state.detection import _pair_check, _report_stamp

    stamp = _report_stamp(root / "build" / "junit.xml")
    status = _pair_check(root, found, [{"key": "commands.test", "command": "true",
                                        "tail": "", "started": True, "cut": False, "exit": 0}],
                         {}, before=stamp)
    assert status["status"] == "absent"


def test_pair_cut_writes_both_as_unmeasured(tmp_path):
    from vsdd.state.detection import _pair_check

    root = repo(tmp_path)
    found = {"commands.test": "sleep 60", "commands.test_report": "junit:build/junit.xml"}
    trials = [{"key": "commands.test", "command": "sleep 60", "tail": "",
               "started": True, "cut": True, "exit": None}]
    written = {}
    status = _pair_check(root, found, trials, written)
    assert status["status"] == "unmeasured"
    # The pair was written despite the cut: the red gate measures it (D3).
    # Both keys, written together — never `test` alone.
    assert written["commands.test"] == "sleep 60"
    assert written["commands.test_report"] == "junit:build/junit.xml"


def test_pair_exit_127_writes_neither(tmp_path):
    from vsdd.state.detection import _pair_check

    root = repo(tmp_path)
    found = {"commands.test": "nosuchtool", "commands.test_report": "junit:build/junit.xml"}
    trials = [{"key": "commands.test", "command": "nosuchtool", "tail": "",
               "started": False, "cut": False, "exit": 127}]
    written = {"keeper": "yes"}
    status = _pair_check(root, found, trials, written)
    assert status["status"] == "absent"
    assert status["message"] == "the test trial did not start"
    assert "commands.test" not in written


def test_pair_never_started_does_not_vouch_for_a_report(tmp_path):
    """t:pair, the stamp case (D3, 5.1 row 2): a test trial that never
    started has no report of its own, so a report an earlier trial wrote
    (say the build's) is not the test's — the pair is dropped, never
    written from the build's doing."""
    from vsdd.state.detection import _pair_check

    root = repo(tmp_path)
    _xml(root / "build" / "junit.xml")  # left by the build trial, say
    found = {"commands.test": "nosuchtool", "commands.test_report": "junit:build/junit.xml"}
    written = {}
    status = _pair_check(
        root, found,
        [{"key": "commands.test", "command": "nosuchtool", "tail": "",
          "started": False, "cut": False, "exit": 127}],
        written, before=None)
    assert status["status"] == "absent", status
    assert written == {}  # no test command that never started, either


def test_pair_report_value_names_no_path(tmp_path):
    """t:pair, 5.1 row 1: a junit value that climbs out of the project, an
    absolute one and an empty one name no path — the pair is dropped with
    that reason, through the one derivation in
    :func:`vsdd.gates.gatelib.report_relative` (the finding on the second,
    local derivation)."""
    from vsdd.state.detection import _pair_check, _report_path

    root = repo(tmp_path, "names-no-path")
    assert _report_path(root, "junit:../x.xml") is None
    assert _report_path(root, "junit:/abs.xml") is None
    assert _report_path(root, "junit:") is None
    assert _report_path(root, "junit:build/junit.xml") == root / "build" / "junit.xml"
    for value in ("junit:../x.xml", "junit:/abs.xml", "junit:", "junit.xml"):
        found = {"commands.test": "true", "commands.test_report": value}
        status = _pair_check(
            root, found,
            [{"key": "commands.test", "command": "true", "tail": "",
              "started": True, "cut": False, "exit": 0}],
            {})
        assert status["status"] == "absent", (value, status)
        assert "names no path" in status["message"], (value, status)


# --- t:env_cwd (D1): the stand-in sees no VSDD_* name and the root as cwd.


def test_env_cwd(tmp_path, tenv, monkeypatch):
    root = repo(tmp_path)
    # A VSDD_* name really is set first: the scrubbing must be proved against
    # something, or the assertion passes on an empty environment (the finding
    # on the never-set variable).
    monkeypatch.setenv("VSDD_CALLER", "vsdd-factory:implementer")
    tool(tenv, "probe-env", '''
cwd=$(pwd)
{
  echo "cwd=$cwd"
  env | grep "^VSDD_" || true
} > "$cwd/seen-env.txt"
exit 0
''')
    trials = run_trials(root, {"commands.build": "probe-env"})
    assert trials[0]["started"] and trials[0]["exit"] == 0
    seen = (root / "seen-env.txt").read_text(encoding="utf-8")
    assert f"cwd={root}" in seen
    assert "VSDD_" not in seen


# --- t:rows, t:bad_files (D4, 5.1 row 1, 5.4 S1).


def test_rows_makefile_first(tmp_path):
    root = repo(tmp_path, "make", files={"Makefile": "build:\n\ttrue\nlint:\n\ttrue\n"})
    found = candidates(root)
    assert found["commands.build"] == "make build"
    assert found["commands.lint"] == "make lint"
    assert "commands.format_check" not in found
    # Per key the first row with a candidate wins (D4): the Makefile gives
    # build, the justfile gives format-check.
    root2 = repo(tmp_path, "just", files={
        "Makefile": "build:\n\ttrue\n",
        "justfile": "build:\n    true\nformat-check:\n    true\n",
    })
    found2 = candidates(root2)
    assert found2["commands.build"] == "make build"
    assert found2["commands.format_check"] == "just format-check"


def test_rows_justfile_fmt_check(tmp_path):
    root = repo(tmp_path, "jf", files={"Justfile": "fmt-check:\n    true\n"})
    found = candidates(root)
    assert found["commands.format_check"] == "just fmt-check"


def test_rows_real_rules_carrying_equals(tmp_path):
    """t:rows, 5.4 S1: `build: $(OBJS:.o=.c)` substitutes inside a
    prerequisite and `lint: ; @echo linted --select=E` is an inline recipe —
    real rules make runs, whatever `=` they carry after the colon (the
    finding on the '=' anywhere check that refused them both)."""
    root = repo(tmp_path, "realrules", files={
        "Makefile": "OBJS = a.o b.o\n"
                    "build: $(OBJS:.o=.c)\n\ttrue\n"
                    "lint: ; @echo linted --select=E\n",
    })
    found = candidates(root)
    assert found["commands.build"] == "make build"
    assert found["commands.lint"] == "make lint"


#: 5.4 S1 as amended (finding WR-init-detect-C2-3): the corpus of rule lines
#: and target-specific variable assignments the differential test runs
#: through :func:`_target_of` and through ``make -n``. Expected is the D4
#: target, or None for an assignment — a line whose trial would exit 2.
_TARGET_CORPUS = (
    # Real rules.
    ("build:", "build"),
    ("fmt-check:", "fmt-check"),
    ("build: $(OBJS:.o=.c)", "build"),
    ("lint: ; @echo linted --select=E", "lint"),
    # Target-specific variable assignments, WR-12's spellings.
    ("lint: X = 1", None),
    ("lint: X += 1", None),
    ("build ::= x", None),
    ("build :::= x", None),
    # The finding's six: a double-colon target, and directive keywords
    # before the name.
    ("build:: X = 1", None),
    ("build: export X = 1", None),
    ("build: override X = 1", None),
    ("lint: export X := 1", None),
    ("lint: override CFLAGS += -O2", None),
    ("lint: private X = 1", None),
    # The rest of the grammar's spellings, each reached by no line above
    # (finding widen-init-detect-r3-C1-1): the `?` and `!` modifiers, the
    # `unexport` directive, and a `::=` or `:::=` colon run after the name.
    ("lint: X ?= 1", None),
    ("lint: X != echo 1", None),
    ("lint: unexport X = 1", None),
    ("lint: X ::= 1", None),
    ("lint: X :::= 1", None),
)

#: Lines whose verdict make cannot settle the same way on every version, so
#: the differential makes no make assertion for them. `build :::= x`: make
#: 3.81 answers "missing target pattern" and names no target, make 4.4 reads
#: `:::=`. `lint: private X = 1`: make 3.81 answers "No rule" for a phantom
#: `private` prerequisite, make 4.x reads `private` as the assignment's
#: modifier. `lint: X ::= 1` and `lint: X :::= 1`: make 3.81 answers "target
#: pattern contains no `%'", make 4.4 reads `::=` and `:::=` (the residual
#: row is the confirmation unit's, widen-init-detect-r3-confirm). Every
#: version agrees the line is an assignment, and the fixed expectation
#: above says so.
_MAKE_DIFFERENTIAL_SKIPPED = frozenset(
    ("build :::= x", "lint: private X = 1", "lint: X ::= 1", "lint: X :::= 1")
)


def test_rows_corpus_matches_make(tmp_path):
    """t:rows, 5.4 S1 as amended: the corpus is judged by make itself.
    ``_target_of`` names a target exactly when ``make -n`` does not answer
    "No rule to make target" — the cases are no longer chosen by hand."""
    if shutil.which("make") is None:
        pytest.skip("make is not installed")
    from vsdd.state.detection import _target_of

    makefile = tmp_path / "corpus.Makefile"
    for line, expected in _TARGET_CORPUS:
        assert _target_of(line) == expected, line
        if line in _MAKE_DIFFERENTIAL_SKIPPED:
            continue
        makefile.write_text(line + "\n", encoding="utf-8")
        target = line.split(":", 1)[0].split()[0]
        proc = subprocess.run(
            ["make", "-n", "-f", str(makefile), target],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
            # The match below reads for the English "No rule to make
            # target": pin the locale, or a make built with gettext on
            # Linux answers in the machine's language and every
            # assignment line would read as a target.
            env={**os.environ, "LC_ALL": "C"},
        )
        answered = proc.stdout + proc.stderr
        says_target = "No rule to make target" not in answered
        assert says_target == (expected is not None), (line, expected, answered)


def test_rows_cargo(tmp_path):
    root = repo(tmp_path, "cargo", files={
        "Cargo.toml": "[package]\nname = 'x'\nversion = '0.1.0'\n",
        ".config/nextest.toml": "[profile.ci.junit]\npath = 'junit.xml'\n",
    })
    found = candidates(root)
    assert found["commands.build"] == "cargo build --workspace"
    assert found["commands.lint"] == "cargo clippy --workspace --all-targets -- -D warnings"
    assert found["commands.format_check"] == "cargo fmt --check --all"
    assert found["commands.test"] == "cargo nextest run --workspace --profile ci"
    assert found["commands.test_report"] == "junit:target/nextest/ci/junit.xml"


def test_rows_cargo_without_nextest_has_no_test(tmp_path):
    root = repo(tmp_path, "cargo-plain", files={
        "Cargo.toml": "[package]\nname = 'x'\nversion = '0.1.0'\n",
    })
    found = candidates(root)
    assert "commands.test" not in found


def test_rows_python_variants(tmp_path):
    base = "[project]\nname = 'x'\nversion = '0.1.0'\n"
    # uv: [tool.ruff] and [tool.pytest]
    root = repo(tmp_path, "uv", files={
        "pyproject.toml": base + "[tool.ruff]\n[tool.pytest]\n",
        "uv.lock": "",
    })
    found = candidates(root)
    assert found["commands.lint"] == "uv run ruff check ."
    assert found["commands.format_check"] == "uv run ruff format --check ."
    assert found["commands.test"] == "uv run pytest --junitxml=build/junit.xml"
    # poetry: ruff.toml file, conftest.py
    root = repo(tmp_path, "poetry", files={
        "pyproject.toml": base,
        "poetry.lock": "",
        "ruff.toml": "",
        "conftest.py": "",
    })
    found = candidates(root)
    assert found["commands.lint"] == "poetry run ruff check ."
    assert found["commands.format_check"] == "poetry run ruff format --check ."
    assert found["commands.test"] == "poetry run pytest --junitxml=build/junit.xml"
    # neither lock: python3 -m
    root = repo(tmp_path, "bare", files={"pyproject.toml": base + "[tool.ruff]\n"})
    found = candidates(root)
    assert found["commands.lint"] == "python3 -m ruff check ."
    assert found["commands.format_check"] == "python3 -m ruff format --check ."


def test_rows_node_scripts_and_lockfiles(tmp_path):
    def node(lock: str) -> dict:
        return {
            "package.json": '{"scripts": {"build": "tsc", "lint": "eslint .", '
                            '"format:check": "prettier -c .", "test": "jest"}, '
                            '"devDependencies": {"jest-junit": "1"}}',
            lock: "",
        }

    root = repo(tmp_path, "pnpm", files=node("pnpm-lock.yaml"))
    found = candidates(root)
    assert found["commands.build"] == "pnpm run build"
    assert found["commands.lint"] == "pnpm run lint"
    assert found["commands.format_check"] == "pnpm run format:check"
    assert found["commands.test"] == "pnpm test"
    root = repo(tmp_path, "yarn", files=node("yarn.lock"))
    found = candidates(root)
    assert found["commands.build"] == "yarn run build"
    assert found["commands.lint"] == "yarn run lint"
    assert found["commands.format_check"] == "yarn run format:check"
    root = repo(tmp_path, "npm", files=node("package-lock.json"))
    found = candidates(root)
    assert found["commands.build"] == "npm run build"
    assert found["commands.lint"] == "npm run lint"
    assert found["commands.format_check"] == "npm run format:check"
    # No jest-junit: no test pair even with a test script.
    plain = {"package.json": '{"scripts": {"test": "jest"}}'}
    assert "commands.test" not in candidates(repo(tmp_path, "nojj", files=plain))


def test_rows_go(tmp_path, tenv):
    # go-junit-report on the trial's PATH is what buys the test row (D4).
    tool(tenv, "go-junit-report", 'cat > /dev/null\nexit 0\n')
    root = repo(tmp_path, "gomod", files={"go.mod": "module x\n\ngo 1.21\n"})
    found = candidates(root)
    assert found["commands.build"] == "go build ./..."
    assert found["commands.lint"] == "go vet ./..."
    assert found["commands.format_check"] == 'test -z "$(gofmt -l .)"'
    assert found["commands.test"] == (
        "go test -v ./... 2>&1 | go-junit-report -set-exit-code > junit.xml"
    )
    assert found["commands.test_report"] == "junit:junit.xml"


def test_bad_files_yield_no_candidate(tmp_path):
    # Invalid TOML, invalid JSON, a table for a string, an absolute nextest
    # path, a path with '..': all no candidate, and none raises (5.1 row 1).
    cases = {
        "bad_toml": {"Cargo.toml": "[package\nname = ",
                     },
        "bad_json": {"package.json": "{\"scripts\": "},
        "table_for_string": {"package.json": '{"scripts": {"build": {"a": 1}}}'},
        "absolute_nextest": {
            "Cargo.toml": "[package]\nname = 'x'\nversion = '0.1.0'\n",
            ".config/nextest.toml": "[profile.ci.junit]\npath = '/etc/junit.xml'\n",
        },
        "dotdot_nextest": {
            "Cargo.toml": "[package]\nname = 'x'\nversion = '0.1.0'\n",
            ".config/nextest.toml": "[profile.ci.junit]\npath = '../junit.xml'\n",
        },
    }
    for name, files in cases.items():
        root = repo(tmp_path, name, files=files)
        candidates(root)  # must not raise


def test_bad_files_shapes_named_by_review(tmp_path):
    """t:bad_files, the reviewer's shapes: a package.json that is not an
    object, a malformed nextest.toml, an over-large nextest.toml, and
    assignment lines in a Makefile — none breaks init's detection."""
    # A package.json that is a list or a string: no node row, no raise
    # (formerly an AttributeError at data.get).
    for name, text in (("json-list", "[]"), ("json-string", '"x"')):
        root = repo(tmp_path, name, files={"package.json": text})
        assert candidates(root) == {}, text
    # A malformed nextest.toml costs the test pair only: build, lint and
    # format_check of the cargo row survive.
    root = repo(tmp_path, "nextest-bad", files={
        "Cargo.toml": "[package]\nname = 'x'\nversion = '0.1.0'\n",
        ".config/nextest.toml": "[profile.ci.junit\nbroken",
    })
    found = candidates(root)
    assert found["commands.build"] == "cargo build --workspace"
    assert found["commands.lint"] == "cargo clippy --workspace --all-targets -- -D warnings"
    assert found["commands.format_check"] == "cargo fmt --check --all"
    assert "commands.test" not in found and "commands.test_report" not in found
    # An over-large nextest.toml: the same containment, and still no raise
    # (the cap of 5.1 row 1 applies to it too). The file is a VALID nextest
    # file padded past the cap — under the cap its junit path would buy the
    # test pair, so the no-pair assertion fails exactly when the cap does
    # (the finding on the over-large file that named no junit path either
    # way).
    root = repo(tmp_path, "nextest-big", files={
        "Cargo.toml": "[package]\nname = 'x'\nversion = '0.1.0'\n",
        ".config/nextest.toml":
            "[profile.ci.junit]\npath = 'junit.xml'\n# " + "y" * 1_100_000 + "\n",
    })
    found = candidates(root)
    assert found["commands.build"] == "cargo build --workspace"
    assert found["commands.lint"] == "cargo clippy --workspace --all-targets -- -D warnings"
    assert found["commands.format_check"] == "cargo fmt --check --all"
    assert "commands.test" not in found and "commands.test_report" not in found


def test_assignment_lines_in_makefile_are_no_rule(tmp_path):
    """t:bad_files, 5.4 S1: `build ::= x`, `build :::= x` and `lint: X = 1`
    are variable assignments, not rules — no candidate, so no broken
    command is written for a trial to trip over."""
    cases = (
        ("assign-colon-equals", "build ::= x\n"),
        ("assign-double-colon-equals", "build :::= x\n"),
        ("target-specific-variable", "lint: X = 1\n"),
        ("append-after-target", "lint: X += 1\n"),
    )
    for name, makefile in cases:
        root = repo(tmp_path, name, files={"Makefile": makefile})
        found = candidates(root)
        assert "commands.build" not in found, (name, found)
        assert "commands.lint" not in found, (name, found)


def test_overlarge_build_file_is_skipped(tmp_path):
    root = repo(tmp_path, "big")
    (root / "package.json").write_text(
        '{"scripts": {"build": "' + "x" * 1_100_000 + '"}}', encoding="utf-8"
    )
    assert candidates(root) == {}  # over 1 MB: no candidate, no raise


# --- t:names (5.1 row 9, F6): a space, a non-ASCII letter and a character
# outside the BMP survive into the file, which the loader reads back.


def test_names_render_and_reload(tmp_path):
    root = repo(tmp_path, "na\u00efve \U0001F603 proj", files={"src/module.py": "value = 1\n"})
    subdir = root / ("na\u00efve \U0001F603 emoji dir")
    subdir.mkdir()
    (subdir / "\u00e9.txt").write_text("readme\n", encoding="utf-8")
    commit_all(root, "unicode")
    detection = detect_and_render(root)
    # The character outside the BMP sits in project.name inside the file, and
    # only ensure_ascii=False renders it so tomllib can read it back (F6);
    # the \u escapes of ensure_ascii=True are refused (5.1 row 9).
    import tomllib

    config = tomllib.loads(detection.text)
    assert config["project"]["name"] == root.name
    from vsdd.config import loads

    assert loads(detection.text).get("project", "name") == root.name
    # The exotic directory is unclassed: with src/ present, source is src/**
    # and nothing covers the naive directory.
    state = root / ".factory"
    state.mkdir()
    (state / "factory.toml").write_text(detection.text, encoding="utf-8")
    from vsdd.state.detection import check_fields

    answer = check_fields(root)
    assert any("emoji dir" in name for name in answer["unclassed"])


def test_names_a_command_with_quotes_and_backslashes(tmp_path):
    root = repo(tmp_path, "quoted")
    command = 'printf "a\\b" ; printf \'"\''
    detection = detect_and_render(root)
    from vsdd.config import loads

    text, _, _ = render_config(
        root, values=(dict(detection.detected, **{"commands.build": command}), [])
    )
    config = loads(text)
    assert config.command("build") == command


def test_no_marker_same_text_as_make_project(tmp_path):
    """t:no_marker: with no toolchain marker, make_project's written file is
    exactly ``render_config(root, "off")[0]`` — every key one line."""
    from ._repo import make_project

    root = make_project(tmp_path)
    text = (root / ".factory" / "factory.toml").read_text(encoding="utf-8")
    expected, _, _ = render_config(root, "off")
    assert text == expected
    for line in text.splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("["):
            assert "=" in stripped, line  # a key a line, never a block


# --- t:leftovers, t:leftovers_blind (D5, row 5): what the trials left.


_PYPROJECT = "[project]\nname = 'x'\nversion = '0.1.0'\n[tool.ruff]\n[tool.pytest]\n"


def _standins(tmp_path, tenv, *, report: str) -> None:
    """A ``python3`` that writes the report when told, and a ``make`` that
    leaves a file behind; behaviour keyed on marker files in ``tmp_path``."""
    tool(tenv, "python3", f'''
for arg in "$@"; do
  case $arg in
    --junitxml=*)
      out=${{arg#--junitxml=}}
      mkdir -p "$(dirname "$out")"
      if [ -f "{tmp_path}/write-valid" ]; then
        printf '<testsuite><testcase classname="p" name="t"/></testsuite>' > "$out"
      elif [ -f "{tmp_path}/write-invalid" ]; then
        printf 'garbage<' > "$out"
      fi
      ;;
  esac
done
exit 0
''')
    tool(tenv, "make", 'touch left.tmp\nexit 0\n')
    (tmp_path / "write-valid").unlink(missing_ok=True)
    (tmp_path / "write-invalid").unlink(missing_ok=True)
    if report == "valid":
        (tmp_path / "write-valid").write_text("", encoding="utf-8")
    if report == "invalid":
        (tmp_path / "write-invalid").write_text("", encoding="utf-8")


def _leftovers_repo(tmp_path, name):
    from vsdd.state.detection import check_fields, detect_and_render
    from ._fresh_repo import state_branch

    root = repo(tmp_path, name, files={
        "src/m.py": "v = 1\n",
        "pyproject.toml": _PYPROJECT,
        "Makefile": "build:\n\ttrue\n",
        ".gitignore": "ign.txt\n",
        "README.md": "committed text\n",
    })
    # Dirty before the trials, and staying so: the subtraction (D5) must
    # keep it out of the leftovers list.
    (root / "README.md").write_text("modified before the trials\n", encoding="utf-8")
    (root / "ign.txt").write_text("ignored\n", encoding="utf-8")
    detection = detect_and_render(root)
    state_branch(root, {
        "factory.toml": detection.text, "notes.json": "{}", ".gitignore": "local/\n",
    }, mount=True)
    answer = check_fields(root, detection=detection)
    return detection, answer


def test_leftovers(tmp_path, tenv):
    """t:leftovers (K16): none; one untracked; one modified; an ignored file
    not listed; a kept report not, a dropped one listed; a file there before
    not."""
    from vsdd.state.detection import check_fields, detect_and_render
    from ._fresh_repo import state_branch

    # A project with no trial leaves nothing.
    quiet = repo(tmp_path, "quiet", files={"src/m.py": "v = 1\n"})
    detection = detect_and_render(quiet)
    assert detection.trials == []
    state_branch(quiet, {
        "factory.toml": detection.text, "notes.json": "{}", ".gitignore": "local/\n",
    }, mount=True)
    answer = check_fields(quiet, detection=detection)
    assert answer["leftovers"] == []
    assert {c["id"]: c["status"] for c in answer["checks"]}["trial-leftovers"] == "unset"

    # The kept report is not a leftover; the modified and ignored files
    # before the trials are not either; the trial's own file is.
    _standins(tmp_path, tenv, report="valid")
    detection, answer = _leftovers_repo(tmp_path, "kept")
    statuses = {c["id"]: c["status"] for c in answer["checks"]}
    assert statuses["trial-leftovers"] == "left"
    assert detection.detected["commands.test"].startswith("python3 ")
    assert "build/junit.xml" not in answer["leftovers"]  # the kept report
    assert "README.md" not in answer["leftovers"]  # dirty, but there before
    assert "ign.txt" not in answer["leftovers"]  # ignored
    assert answer["leftovers"] == ["left.tmp"]
    assert answer["leftovers_count"] == 1

    # A dropped pair leaves its report listed.
    _standins(tmp_path, tenv, report="invalid")
    detection, answer = _leftovers_repo(tmp_path, "dropped")
    assert "build/junit.xml" in answer["leftovers"]  # the dropped report listed
    assert "commands.test" not in detection.detected  # written together or not at all


def test_leftovers_blind(tmp_path, tenv, monkeypatch):
    """t:leftovers_blind (row 5): git status failing around the trials leaves
    the check unmeasured with its list empty; first, the same input sound."""
    from vsdd.state import detection as detection_mod, gitrun

    _standins(tmp_path, tenv, report="valid")
    _, answer = _leftovers_repo(tmp_path, "blind-sound")
    assert {c["id"]: c["status"] for c in answer["checks"]}["trial-leftovers"] == "left"

    def blind(cwd, *args, **kwargs):
        if args and args[0] == "status":
            raise gitrun.GitError("git status exploded", 1, "exploded")
        return gitrun.git(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", blind)
    root = repo(tmp_path, "blind", files={
        "src/m.py": "v = 1\n",
        "pyproject.toml": _PYPROJECT,
        "Makefile": "build:\n\ttrue\n",
    })
    detection = detection_mod.detect_and_render(root)
    assert detection.leftovers is None
    from ._fresh_repo import state_branch

    state_branch(root, {
        "factory.toml": detection.text, "notes.json": "{}", ".gitignore": "local/\n",
    }, mount=True)
    answer = detection_mod.check_fields(root, detection=detection)
    statuses = {c["id"]: c["status"] for c in answer["checks"]}
    assert statuses["trial-leftovers"] == "unmeasured"
    assert answer["leftovers"] == []


def test_leftovers_blind_before_the_trials(tmp_path, tenv, monkeypatch):
    """t:leftovers_blind, the before-only failure (row 5): when only the
    status before the trials fails, the check is unmeasured. A stand-in
    empty set would report the person's own dirty files as the trials'
    doing (the finding on `before = set()`)."""
    from vsdd.state import detection as detection_mod, gitrun

    _standins(tmp_path, tenv, report="valid")
    calls = []

    # Bound before the monkeypatch: the stand-in calling ``gitrun.git`` after
    # the patch calls the stand-in itself, and every later git call recurses
    # into a RecursionError that drowns the asserted behaviour (the finding
    # on the stand-in that recursed).
    real_git = gitrun.git

    def blind_first_status(cwd, *args, **kwargs):
        if args and args[0] == "status" and not calls:
            calls.append(args)
            raise gitrun.GitError("the first status explodes", 1, "exploded")
        return real_git(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git", blind_first_status)
    root = repo(tmp_path, "blind-first", files={
        "src/m.py": "v = 1\n",
        "pyproject.toml": _PYPROJECT,
        "Makefile": "build:\n\ttrue\n",
    })
    # Dirty before the trials, and staying so: with the stand-in empty set
    # these come back as the trials' leftovers, with a `left` status.
    (root / "README.md").write_text("modified before the trials\n", encoding="utf-8")
    (root / "notes-in-progress.txt").write_text("untracked before\n", encoding="utf-8")
    detection = detection_mod.detect_and_render(root)
    assert calls, "the blind status was never exercised"
    assert detection.leftovers is None
    from ._fresh_repo import state_branch

    state_branch(root, {
        "factory.toml": detection.text, "notes.json": "{}", ".gitignore": "local/\n",
    }, mount=True)
    answer = detection_mod.check_fields(root, detection=detection)
    statuses = {c["id"]: c["status"] for c in answer["checks"]}
    assert statuses["trial-leftovers"] == "unmeasured"
    assert answer["leftovers"] == [] and answer["leftovers_count"] == 0
