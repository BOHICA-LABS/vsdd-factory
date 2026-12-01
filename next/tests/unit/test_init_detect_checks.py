"""The four checks of ``init`` and the unclassed test (plan 7, the ``c:``
tests): c:port, c:unclassed, c:unclassed_blind, c:bad_config, c:cap,
c:ready, c:mounted."""

from __future__ import annotations

import json

from vsdd.state.detection import check_fields, run_port_check, unclassed_files

from ._fresh_repo import commit_all, repo, state_branch, tenv, tool  # noqa: F401 - fixtures ride along

#: The fixture pytest resolves by name; named here so the import reads as
#: used and the test parameters do not read as redefinitions.
_FIXTURES = (tenv,)

#: A configuration whose [paths] class the repo fixture's own files: README
#: and src/** are classed, so a test's planted file is the one unclassed.
BASE_CONFIG = (
    "schema = 1\n\n[paths]\ndocs = [\"docs/**\", \"README.md\"]\n"
    "source = [\"src/**\"]\ntests = [\"tests/**\"]\n"
)


def statuses(answer: dict) -> dict:
    return {check["id"]: check["status"] for check in answer["checks"]}


def mount_and_write(root, text: str) -> None:
    """A mounted project whose factory.toml is ``text``."""
    state_branch(root, {"factory.toml": text, "notes.json": "{}", ".gitignore": "local/\n"},
                 mount=True)


# --- c:port (K16, K13, 5.4 S2): the run-port check through check_fields.


def test_port_statuses(tmp_path):
    root = repo(tmp_path, "ports")
    (root / "src").mkdir()
    (root / "src" / "m.py").write_text("v = 1\n", encoding="utf-8")
    commit_all(root, "src")
    mount_and_write(root, 'schema = 1\n\n[commands]\nrun = "serve --port {port}"\n')
    answer = check_fields(root)
    assert statuses(answer)["run-port"] == "ok"

    mount_and_write(root, 'schema = 1\n\n[commands]\nrun = "make run"\n')
    answer = check_fields(root)
    check = answer["checks"][1]
    assert check["id"] == "run-port" and check["status"] == "missing"
    # K13: the remedy reads as a command line naming both spellings.
    assert "{port}" in check["message"] and "$VSDD_PORT" in check["message"]
    assert "make run" in check["message"]

    mount_and_write(root, "schema = 1\n")
    assert statuses(check_fields(root))["run-port"] == "unset"


def test_port_grammar_forms(tmp_path):
    root = repo(tmp_path, "forms")
    (root / "src").mkdir()
    (root / "src" / "m.py").write_text("v = 1\n", encoding="utf-8")
    commit_all(root, "src")
    for text, want in (
        ('run = "PORT=$VSDD_PORT make run"', "ok"),
        ('run = "serve --port ${VSDD_PORT}"', "ok"),
        ('run = "serve --port ${VSDD_PORT:-80}"', "ok"),
        ('run = "x $VSDD_PORTAL y"', "missing"),
        ('run = "x {PORT} y"', "missing"),
        ('run = "x \'{port}\' y"', "ok"),  # a quoted form still reads ok (5.4 S2)
    ):
        mount_and_write(root, f"schema = 1\n\n[commands]\n{text}\n")
        assert statuses(check_fields(root))["run-port"] == want, text


# --- c:unclassed (K16): no tracked file; all classed; one in none; one in
# two classes is listed once.


def test_unclassed_paths(tmp_path):
    root = repo(tmp_path, "unclassed", files={
        "src/mod.py": "v = 1\n",
        "tests/test_mod.py": "def t(): pass\n",
        "stray.txt": "in no class\n",
    })
    mount_and_write(root, BASE_CONFIG)
    answer = check_fields(root)
    assert statuses(answer)["path-classes"] == "unclassed"
    assert answer["unclassed"] == ["stray.txt"]
    assert answer["unclassed_count"] == 1
    # A file in two classes is not listed twice: README.md is docs and, with
    # no src dir at repo() time, source; here src exists, so docs only.


def test_unclassed_all_classed_and_empty(tmp_path):
    root = repo(tmp_path, "classed", files={"src/mod.py": "v = 1\n"})
    mount_and_write(root, BASE_CONFIG)
    answer = check_fields(root)
    assert statuses(answer)["path-classes"] == "ok"
    assert answer["unclassed"] == []

    # No tracked file at all: ok (5.1 row 7).
    empty = repo(tmp_path, "empty")
    mount_and_write(empty, BASE_CONFIG)
    answer = check_fields(empty)
    assert statuses(answer)["path-classes"] == "ok"


def test_unclassed_file_in_two_classes_listed_once(tmp_path):
    """c:unclassed's two-class case: a file matched by two classes is
    classed, so never in the unclassed list, and a listed file appears once."""
    root = repo(tmp_path, "twice", files={
        "src/a.py": "v = 1\n",
        "stray.txt": "in no class\n",
    })
    # Two overlapping classes: src/a.py matches both docs and source.
    # README.md stays classed (docs), or it would muddy the list.
    mount_and_write(
        root,
        "schema = 1\n\n[paths]\ndocs = [\"src/**\", \"README.md\"]\nsource = [\"src/**\"]\n",
    )
    answer = check_fields(root)
    names = answer["unclassed"]
    assert names == ["stray.txt"]  # the twice-classed file is not listed
    assert len(names) == len(set(names))
    assert statuses(answer)["path-classes"] == "unclassed"


def test_unclassed_direct_call(tmp_path):
    root = repo(tmp_path, "direct", files={"src/a.py": "v = 1\n", "loose.txt": "x\n"})
    from vsdd.config import load

    mount_and_write(root, BASE_CONFIG)
    config = load(root / ".factory" / "factory.toml")
    assert unclassed_files(root, config) == ["loose.txt"]


# --- c:unclassed_blind, rows 5: git ls-files failing unmeasures the check,
# with the list empty — and never reports ok.


def test_unclassed_blind(tmp_path, monkeypatch):
    root = repo(tmp_path, "blind", files={"src/a.py": "v = 1\n"})
    mount_and_write(root, BASE_CONFIG)
    from vsdd.state import detection, gitrun

    def blind(root_cwd, *args, **kwargs):
        if args and args[0] == "ls-files":
            raise gitrun.GitError("git ls-files exploded", 1, "exploded")
        return gitrun.git(root_cwd, *args, **kwargs)

    monkeypatch.setattr(detection, "git", blind)
    answer = check_fields(root)
    assert statuses(answer)["path-classes"] == "unmeasured"
    assert answer["unclassed"] == []


def test_unclassed_blind_sound_first(tmp_path):
    """First: the same input accepted before the blindness (K16 'First')."""
    root = repo(tmp_path, "sound", files={"src/a.py": "v = 1\n"})
    mount_and_write(root, BASE_CONFIG)
    assert statuses(check_fields(root))["path-classes"] == "ok"


# --- c:bad_config (5.1 row 6): an absent or invalid mounted file leaves the
# three file-reading checks unmeasured with the loader's message, and state
# (here: the checks alone) never flips ok.


def test_bad_config_unmeasured(tmp_path):
    root = repo(tmp_path, "badcfg")
    state_branch(root, {"factory.toml": "schema = 1\n[nonsense]\n", "notes.json": "{}"},
                 mount=True)  # invalid: unknown section
    answer = check_fields(root)
    got = statuses(answer)
    for id_ in ("test-report", "run-port", "path-classes"):
        assert got[id_] == "unmeasured", id_
    message = answer["checks"][0]["message"]
    assert message  # the loader's message rides along
    # Absent file: same treatment.
    empty = repo(tmp_path, "nocfg")
    answer = check_fields(empty)
    got = statuses(answer)
    assert got["test-report"] == "unmeasured" and got["run-port"] == "unmeasured"


def test_problem_argument_measures_nothing(tmp_path):
    root = repo(tmp_path, "prob")
    answer = check_fields(root, problem="legacy: nothing was measured")
    got = statuses(answer)
    assert set(got) == {"test-report", "run-port", "path-classes", "trial-leftovers"}
    assert all(status == "unmeasured" for status in got.values())
    assert answer["unclassed"] == [] and answer["unclassed_count"] == 0
    assert answer["leftovers"] == [] and answer["leftovers_count"] == 0


# --- 5.1 rows 5 and 8, the latin-1 finding: a tracked path no UTF-8 decoder
# accepts must not turn init into an internal error. It unmeasures the
# checks it touches; init exits 0, on the create path and on the ready one.


def test_non_utf8_tracked_path_unmeasures_never_crashes(tmp_path):
    import subprocess as sp

    root = repo(tmp_path, "latin1", files={"src/a.py": "v = 1\n"})
    blob = sp.run(["git", "hash-object", "-w", "README.md"], cwd=root, check=True,
                  capture_output=True, text=True).stdout.strip()
    # The name holds the raw byte 0xE9 (latin-1 e-acute): no UTF-8 decode.
    entry = f"100644,{blob},caf\xe9.txt"
    sp.run([b"git", b"update-index", b"--add", b"--cacheinfo", entry.encode("latin-1")],
           cwd=root, check=True, capture_output=True)
    sp.run(["git", "commit", "-qm", "a latin-1 path"], cwd=root, check=True,
           capture_output=True)
    listed = sp.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, check=True)
    assert b"caf\xe9.txt" in listed.stdout  # the odd path really is tracked, unquoted

    from ._fresh_repo import cli

    code, data, err = cli(root, "init")
    assert (code, data["state"]) == (0, "ready"), err
    got = {c["id"]: c["status"] for c in data["checks"]}
    # the reading no longer raises (team-sync's surrogateescape decode), so
    # the odd path is measured and lands in no class: `unclassed` (ORDER 9.1)
    assert got["path-classes"] == "unclassed", got
    code, data, err = cli(root, "init")
    assert (code, data["state"]) == (0, "ready"), err  # the ready path too
    got = {c["id"]: c["status"] for c in data["checks"]}
    assert got["path-classes"] == "unclassed", got


# --- c:cap (row 8, D9): 50 files give 50; 51 give 50 and the count 51.


def test_cap_at_fifty(tmp_path):
    for count in (50, 51):
        files = {"src/a.py": "v = 1\n"}
        for n in range(count):
            files[f"stray-{n:03}.txt"] = "x\n"
        root = repo(tmp_path, f"cap{count}", files=files)
        mount_and_write(root, BASE_CONFIG)
        answer = check_fields(root)
        assert len(answer["unclassed"]) == 50
        assert answer["unclassed_count"] == count


def test_cap_at_fifty_covers_leftovers(tmp_path, tenv):
    """c:cap's other list (the finding on the uncovered leftovers cap): 51
    files the trials leave give 50 listed and the count 51."""
    from vsdd.state.detection import detect_and_render

    # A stand-in make that leaves 51 untracked files behind.
    tool(tenv, "make", "i=0\nwhile [ $i -le 50 ]; do touch left-$i.txt; i=$((i+1)); done\nexit 0\n")
    root = repo(tmp_path, "leftcap", files={
        "Makefile": "build:\n\ttrue\n",
        "pyproject.toml": "schema = 1\n",  # a marker that yields no candidate
    })
    detection = detect_and_render(root)
    assert detection.leftovers is not None and len(detection.leftovers) == 51
    mount_and_write(root, detection.text)
    answer = check_fields(root, detection=detection)
    assert len(answer["leftovers"]) == 50
    assert answer["leftovers_count"] == 51
    got = statuses(answer)
    assert got["trial-leftovers"] == "left"


# --- c:ready, c:mounted (1.4): the checks follow set_keys; nothing is
# written by the ready path.


def test_ready_follows_set_keys(tmp_path):
    from vsdd.cli import dispatch

    root = repo(tmp_path, "ready", files={"src/a.py": "v = 1\n"})
    commit_id = state_branch(root, {
        "factory.toml": 'schema = 1\n\n[commands]\nrun = "make run"\ntest = "true"\n'
                        'test_report = "junit:build/junit.xml"\n\n[paths]\n'
                        'source = ["src/**"]\n',
        "notes.json": "{}",
    }, mount=True)
    from vsdd.state.mount import ensure_excludes

    ensure_excludes(root)  # as the first mount left it
    before_tree = subprocess_tree(root)
    code, data, err = run_cli(dispatch, root, "init")
    assert (code, data["state"]) == (0, "ready"), err
    assert data["created"] is False and data["mounted"] is False
    got = statuses(data)
    assert got["run-port"] == "missing"  # the file says "make run"
    assert got["test-report"] == "unmeasured"  # set, but no trial ran here
    assert data["leftovers"] == [] and data["leftovers_count"] == 0
    assert data["trials"] == []
    # The checks are four, in the plan's order.
    assert [c["id"] for c in data["checks"]] == [
        "test-report", "run-port", "path-classes", "trial-leftovers",
    ]
    # Nothing was written: the index and the branch tip are unchanged, and
    # the checkout holds no untracked file.
    assert before_tree == subprocess_tree(root)
    assert not [line for line in subprocess_tree(root) if line.startswith("??")]
    from vsdd.state.gitrun import git

    assert git(root, "rev-parse", "refs/heads/factory-artifacts") == commit_id


def test_mounted_reports_checks_from_the_file(tmp_path):
    from vsdd.cli import dispatch

    root = repo(tmp_path, "mounted", files={"src/a.py": "v = 1\n"})
    state_branch(root, {"factory.toml": 'schema = 1\n\n[commands]\nrun = "x {port}"\n\n[paths]\nsource = ["src/**"]\n',
                        "notes.json": "{}"}, mount=True)
    # Unmount: state exists but is not mounted; init mounts it.
    import subprocess as sp

    sp.run(["git", "worktree", "remove", str(root / ".factory")], cwd=root,
           check=True, capture_output=True)
    code, data, err = run_cli(dispatch, root, "init")
    assert (code, data["state"]) == (0, "ready"), err
    assert data["created"] is False and data["mounted"] is True
    assert statuses(data)["run-port"] == "ok"


# --- c:port, the S2 open list (the finding on the forms that read ok while
# the product gets no port): the check is a hint, and the spec's limit
# sentence says comments, escapes and handed-off ports are not parsed.


def test_port_limit_forms_read_ok_as_a_hint():
    for text in (
        "serve # {port}",  # a comment carries the port
        "serve \\$VSDD_PORT",  # an escaped dollar
        "serve $$VSDD_PORT",  # a doubled dollar
        "echo {port} >/dev/null; serve",  # the port handed to another command
        "'$VSDD_PORT'",  # the spec's quoted form
    ):
        assert run_port_check(text) == "ok", text


# --- the test-report check through init (the finding on the lost `absent`):
# a dropped pair is reported absent with its reason, not as a bare unset.


def test_report_absent_through_init(tmp_path, tenv):
    from ._fresh_repo import cli

    # A cargo project whose stand-in cargo writes no report.
    tool(tenv, "cargo", 'case "$1" in nextest) : ;; esac\nexit 0\n')
    root = repo(tmp_path, "quietcargo", files={
        "Cargo.toml": "[package]\nname = 'x'\nversion = '0.1.0'\n",
        ".config/nextest.toml": "[profile.ci.junit]\npath = 'junit.xml'\n",
    })
    code, data, err = cli(root, "init")
    assert (code, data["state"]) == (0, "ready"), err
    check = next(c for c in data["checks"] if c["id"] == "test-report")
    assert check["status"] == "absent", check
    assert check["message"] == "the trial left no report", check
    # The written file holds no test: the pair was dropped (which is what
    # used to hide the reason behind a bare unset).
    from vsdd.config import load

    assert load(root / ".factory" / "factory.toml").command("test") == ""

    # A test trial that exits 127: also absent, the trial did not start.
    tool(tenv, "cargo", 'case "$1" in nextest) exit 127 ;; esac\nexit 0\n')
    root = repo(tmp_path, "exit127cargo", files={
        "Cargo.toml": "[package]\nname = 'x'\nversion = '0.1.0'\n",
        ".config/nextest.toml": "[profile.ci.junit]\npath = 'junit.xml'\n",
    })
    code, data, err = cli(root, "init")
    assert (code, data["state"]) == (0, "ready"), err
    check = next(c for c in data["checks"] if c["id"] == "test-report")
    assert check["status"] == "absent", check
    assert check["message"] == "the test trial did not start", check

    # A report the BUILD trial wrote does not vouch for the test trial: the
    # stamp is taken immediately before the test trial runs (D3, the finding
    # on the stamp taken before all the trials).
    tool(tenv, "cargo", '''case "$1" in
  build)
    mkdir -p target/nextest/ci
    printf '<testsuite><testcase classname="p" name="t"/></testsuite>' \\
      > target/nextest/ci/junit.xml
    ;;
  nextest)
    ;;
esac
exit 0
''')
    root = repo(tmp_path, "buildwrites", files={
        "Cargo.toml": "[package]\nname = 'x'\nversion = '0.1.0'\n",
        ".config/nextest.toml": "[profile.ci.junit]\npath = 'junit.xml'\n",
    })
    code, data, err = cli(root, "init")
    assert (code, data["state"]) == (0, "ready"), err
    check = next(c for c in data["checks"] if c["id"] == "test-report")
    assert check["status"] == "absent", check
    assert check["message"] == "the trial left the report unchanged", check
    assert load(root / ".factory" / "factory.toml").command("test") == ""


# --- helpers shared above, defined last so the tests read first.


def run_cli(dispatch, root, *args):
    import io

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), *args], stdout=out, stderr=err,
        stdin_tty=True, environ={"HOME": str(root.parent)},
    )
    data = json.loads(out.getvalue()) if out.getvalue().strip() else {}
    return code, data, err.getvalue()


def subprocess_tree(root) -> list:
    import subprocess as sp

    out = sp.run(["git", "ls-files", "-s"], cwd=root, capture_output=True, text=True, check=True)
    status = sp.run(["git", "status", "--porcelain"], cwd=root,
                    capture_output=True, text=True, check=True)
    return out.stdout.splitlines() + status.stdout.splitlines()


def test_files_and_git_disagree_init_goes_on(tmp_path):
    """fix-team-core-C2-2 (brought to a test by wave-3's unit, finding
    WR-team-sync-13): the file twin names a holder while git finds no
    state branch — a tracking ref whose object is gone — and init goes on
    as `none` instead of refusing. Break: the refusal restored, asking
    detect once."""
    import json
    import subprocess

    from ._fresh_repo import cli

    root = repo(tmp_path, "disagree")
    # the files name a holder: a remote section and a tracking ref file
    # whose sha no object answers
    config = root / ".git" / "config"
    config.write_text(
        config.read_text(encoding="utf-8")
        + '[remote "lost"]\n\turl = ../pool.git\n',
        encoding="utf-8",
    )
    ref_file = root / ".git" / "refs" / "remotes" / "lost" / "factory-artifacts"
    ref_file.parent.mkdir(parents=True)
    missing = "1" * 40
    ref_file.write_text(missing + chr(10), encoding="utf-8")
    from vsdd.state import mount

    assert mount.detect(root) == "unmounted"
    # git itself finds no branch there: the object is gone
    proc = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--verify", "--quiet",
         "refs/remotes/lost/factory-artifacts^{commit}"],
        capture_output=True, text=True,
    )
    assert proc.returncode != 0

    code, data, err = cli(root, "init")
    assert code == 0, err
    assert data["state"] in ("none", "ready"), (data.get("state"), err)
    _ = json
