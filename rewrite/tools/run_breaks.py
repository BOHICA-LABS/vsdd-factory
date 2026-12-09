"""run_breaks.py <unit key> <table.json> [--only ID ...] [--timeout SECONDS] [--keep]

A test that guards a line must fail when the line is broken. This tool measures it: it applies each break of a
table to a scratch copy of a unit's tree and runs the tests the break names. A break whose named tests all still
pass is NOT HELD: the tests do not guard what the break changes.

The table is a JSON array, kept beside the unit's tests. Each entry:
    {"id": "B7",
     "file": "next/plugins/vsdd-factory/py/vsdd/state/sync.py",   repository-relative
     "old": "<text that stands in the file exactly once>",
     "new": "<the text that replaces it: the break>",
     "tests": ["tests/unit/test_team_sync_combine.py::test_leading_space"],   relative to next/
     "runner": "pytest",          optional; "node" runs `node --test <tests>`
     "build": false,              optional; true runs tools/build.py in the copy after the break
     "why": "one sentence: what the test must notice"}

How it works. The copy is a `git clone --local` of the unit's worktree at its HEAD, with the worktree's
uncommitted changes laid over it (the diff against HEAD and the untracked files), so it is a git work tree that
equals the worktree as it stands; nothing is written in the worktree, the main checkout or any ref. Tests run
from the copy's next/ with the unit's own interpreter (<worktree>/next/.venv). First every named test runs
unbroken, once: a test that fails there is a CONTROL failure, and its breaks are not judged. Then each break is
applied, its tests run, and the file is put back.

A break is HELD when pytest exits 1 (a test failed). Any other exit is reported as it is: 0 is NOT HELD; 2, 3 or 4
mean the break did not let the tests be collected or run.

A BREAK WHOSE BROKEN TEXT IS NO PYTHON MEASURES NOTHING AND IS NEVER HELD (ORCH-1541, since 2026-12-08): where a row's
file is a Python file, the text with `old` replaced by `new` is parsed by the unit's own interpreter before a test
runs; a text that does not parse is counted apart, under does_not_parse, named in a line of its own and in the last
line (does_not_parse_rows), and its tests are not run: a module that no longer loads fails every test that imports
it, whatever the row's condition is, so such a row says nothing of the condition it names. Make the row again in a
form that parses (the body line's place takes `pass`, or the row's own narrower form).

Exit status: 0 when every break is held; 1 otherwise; 3 when THE SCRATCH COPY VANISHED while the table ran (another
process removed it: ORCH-216): the copy is looked at before and after every run of a test, and a run whose copy is
gone when it ends is no measurement, whatever pytest answered; the line before the counts says so, and every break
not judged by then is counted under not_run: run the table again. The last line printed is a JSON object with the
counts, in every case.
Standard library only. Run by the orchestrating session, and by a fixer or a confirmer of a round whose notes
say so; it starts no session and reaches no network."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

UNITS = Path(os.environ.get("UNIT_ROOT", "/Users/jmagady/dev2/vsdd-factory-units"))


def _covered(cmd):
    """The command behind the queue's cover (rewrite/tools/test_slot.py::shielded: the person's real gh and real
    claude cannot be executed), or the command itself where that cannot be done. Since 2026-12-04 (ORCH-417, ORCH-420):
    a row that takes a refusal out of the proofs' driver made its test start a real session on the person's login."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from test_slot import shielded
        return shielded(list(cmd))
    except Exception:
        return cmd
    finally:
        if sys.path and sys.path[0] == str(Path(__file__).resolve().parent):
            del sys.path[0]


def run(cmd, cwd, timeout, env=None):
    try:
        done = subprocess.run(_covered(cmd), cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)
        return done.returncode, (done.stdout or "") + (done.stderr or "")
    except subprocess.TimeoutExpired as exc:
        out = (exc.stdout or b"")
        return 124, (out.decode("utf-8", "replace") if isinstance(out, bytes) else str(out)) + "\n[timed out]"


def git(args, cwd, check=True):
    done = subprocess.run(["git", *args], cwd=cwd, capture_output=True)
    if check and done.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed in {cwd}: {done.stderr.decode('utf-8', 'replace')[:400]}")
    return done


def scratch_base(worktree: Path) -> str:
    """The folder the scratch copy is made in: the caller's temp folder, unless that stands on another device than the
    worktree. Since 2026-12-07 the queue (test_slot.py) holds a line's temp folder in memory where TMPDIR names an own
    empty folder; a `git clone --local` into such a folder cannot link the object store and would copy all of it
    (gigabytes, past what a line's folder in memory may hold). The copy then stands beside that temp folder, on the
    worktree's device, else in /tmp; the tests the breaks name still take their temp files from TMPDIR."""
    temp = tempfile.gettempdir()
    try:
        want = os.stat(worktree).st_dev
    except OSError:
        return temp
    for folder in (temp, os.path.dirname(os.path.abspath(temp)), "/tmp"):
        try:
            if os.stat(folder).st_dev == want and os.access(folder, os.W_OK | os.X_OK):
                return folder
        except OSError:
            continue
    return temp


def make_copy(worktree: Path, scratch: Path) -> Path:
    """A clone of the worktree's HEAD with its uncommitted state laid over it."""
    copy = scratch / worktree.name
    git(["clone", "-q", "--local", "--no-checkout", str(worktree), str(copy)], cwd=scratch)
    head = git(["rev-parse", "HEAD"], cwd=worktree).stdout.decode().strip()
    git(["fetch", "-q", str(worktree), head], cwd=copy)
    git(["checkout", "-q", "--detach", "FETCH_HEAD"], cwd=copy)
    diff = git(["diff", "--binary", "HEAD"], cwd=worktree).stdout
    if diff.strip():
        applied = subprocess.run(["git", "apply", "--whitespace=nowarn", "-"], cwd=copy, input=diff, capture_output=True)
        if applied.returncode != 0:
            raise SystemExit("the worktree's uncommitted changes did not apply to the copy: "
                             + applied.stderr.decode("utf-8", "replace")[:400])
    others = git(["ls-files", "--others", "--exclude-standard", "-z"], cwd=worktree).stdout.split(b"\0")
    for raw in others:
        if not raw:
            continue
        rel = raw.decode("utf-8", "surrogateescape")
        source, target = worktree / rel, copy / rel
        if source.is_file() and not source.is_symlink():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
    # The copy gets the unit's own environment by a link (2026-12-02, the confirmer of ci-tool-path): a test that
    # starts the product's launcher lets uv look for a `.venv` from the copy upwards, and without one in the copy
    # it finds whatever stands above the temp root (a stray, broken /private/tmp/.venv made three breaks answer
    # CONTROL FAILED). `.venv` is ignored by git, so the copy stays a clean work tree.
    venv = worktree / "next" / ".venv"
    link = copy / "next" / ".venv"
    if venv.is_dir() and not link.exists() and not link.is_symlink():
        link.symlink_to(venv, target_is_directory=True)
    return copy


class CopyGone(Exception):
    """The scratch copy does not stand whole any more: nothing measured on it from here on is a measurement."""


def stands(copy: Path, files=()) -> bool:
    """The copy is a git work tree with its next/ and with every file named (the file a break changes, the files of
    the tests it runs) still in it."""
    return (copy / ".git").exists() and (copy / "next").is_dir() and all(f.is_file() for f in files)


def test_files(entry, nxt: Path) -> list:
    """The files of an entry's tests that stand in the copy now (a test id is `<path>::<name>`; a node test is a path)."""
    found = []
    for test in entry["tests"]:
        path = nxt / test.split("::")[0]
        if path.is_file() and path not in found:
            found.append(path)
    return found


def test_command(entry, python: Path):
    tests = list(entry["tests"])
    if entry.get("runner", "pytest") == "node":
        return ["node", "--test", *tests]
    return [str(python), "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-x", *tests]


def parse_fault(text: str, name: str, python: Path) -> str:
    """'' where the row's file is no Python file or its broken text parses; else the fault, in one line. The unit's own
    interpreter is asked, in a child that reads the text from its standard input: a syntax newer than the interpreter
    this tool runs under is no fault, and nothing of the text is run."""
    if not name.endswith(".py"):
        return ""
    asked = ("import ast, sys\n"
             "try:\n"
             "    ast.parse(sys.stdin.read(), filename=sys.argv[1])\n"
             "except (SyntaxError, ValueError) as exc:\n"
             "    line = getattr(exc, 'lineno', None)\n"
             "    print(str(getattr(exc, 'msg', '') or exc) + (f' at line {line}' if line else ''))\n"
             "    sys.exit(1)\n")
    try:
        done = subprocess.run([str(python), "-B", "-c", asked, name], input=text, capture_output=True, text=True,
                              timeout=120)
    except subprocess.TimeoutExpired:
        return "the parse did not end in 120 seconds"
    if done.returncode == 0:
        return ""
    return last_line(done.stdout) or last_line(done.stderr) or f"the parse exits {done.returncode}"


def last_line(text: str) -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return lines[-1][:200] if lines else ""


def main(argv) -> int:
    args = list(argv)
    only, timeout, keep = set(), 900, False
    if "--keep" in args:
        args.remove("--keep"); keep = True
    if "--timeout" in args:
        i = args.index("--timeout"); timeout = int(args[i + 1]); del args[i:i + 2]
    if "--only" in args:
        i = args.index("--only"); only = set(args[i + 1:]); del args[i:]
    if len(args) != 2:
        print(__doc__); return 2
    key, table_path = args
    worktree = UNITS / key
    if not (worktree / "next").is_dir():
        raise SystemExit(f"no unit worktree at {worktree}")
    python = worktree / "next" / ".venv" / "bin" / "python"
    if not python.exists():
        raise SystemExit(f"the unit has no interpreter at {python}")
    table = json.loads(Path(table_path).read_text(encoding="utf-8"))
    if not isinstance(table, list):
        raise SystemExit("the table is a JSON array of breaks")
    seen = set()
    for entry in table:
        missing = [k for k in ("id", "file", "old", "new", "tests") if k not in entry]
        if missing:
            raise SystemExit(f"a break lacks {missing}: {json.dumps(entry)[:160]}")
        if entry["id"] in seen:
            raise SystemExit(f"two breaks are named {entry['id']}")
        seen.add(entry["id"])
        if entry["old"] == entry["new"]:
            raise SystemExit(f"{entry['id']}: old and new are the same text")
        if not entry["tests"]:
            raise SystemExit(f"{entry['id']}: names no test")
    chosen = [e for e in table if not only or e["id"] in only]
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    # The copy's folder carries the unit's key (2026-12-03, ORCH-247: an agent of another unit removed every
    # /tmp/run-breaks-* at its clean-up and a table of breaks in flight lost its copy). This tool removes its own
    # copy at its end; a copy that is not yours is never yours to remove.
    scratch = Path(tempfile.mkdtemp(prefix=f"run-breaks-{key}-", dir=scratch_base(worktree)))
    counts = {"breaks": len(chosen), "held": 0, "not_held": 0, "control_failed": 0, "cannot_apply": 0, "not_run": 0,
              "does_not_parse": 0}
    unparsed = []
    gone = False
    try:
        copy = make_copy(worktree, scratch)
        nxt = copy / "next"

        def measured(cmd, where, files):
            """run(), with the copy looked at before it and after it: CopyGone in place of a traceback or of an
            answer taken on a copy that was being removed."""
            if not stands(copy, files):
                raise CopyGone(where)
            try:
                code, out = run(cmd, nxt, timeout, env)
            except OSError as exc:
                if not stands(copy, files):
                    raise CopyGone(where) from exc
                raise
            if not stands(copy, files):
                raise CopyGone(where)
            return code, out

        # the control: every named test, unbroken, once a (runner, test)
        control = {}
        for entry in chosen:
            runner = entry.get("runner", "pytest")
            for test in entry["tests"]:
                if (runner, test) in control:
                    continue
                one = {"tests": [test], "runner": runner}
                code, out = measured(test_command(one, python), f"at the control of {test}", test_files(one, nxt))
                control[(runner, test)] = (code, last_line(out))
        for entry in chosen:
            runner = entry.get("runner", "pytest")
            bad = [(t, control[(runner, t)]) for t in entry["tests"] if control[(runner, t)][0] != 0]
            if bad:
                counts["control_failed"] += 1
                print(f"{entry['id']} CONTROL FAILED: unbroken, {bad[0][0]} exits {bad[0][1][0]}: {bad[0][1][1]}")
                continue
            target = copy / entry["file"]
            if not stands(copy):
                raise CopyGone(f"before the break {entry['id']}")
            try:
                text = target.read_text(encoding="utf-8")
            except OSError as exc:
                counts["cannot_apply"] += 1
                print(f"{entry['id']} CANNOT APPLY: {entry['file']}: {exc}")
                continue
            found = text.count(entry["old"])
            if found != 1:
                counts["cannot_apply"] += 1
                print(f"{entry['id']} CANNOT APPLY: the old text stands {found} times in {entry['file']}, not once")
                continue
            broken = text.replace(entry["old"], entry["new"])
            fault = parse_fault(broken, entry["file"], python)
            if fault:
                counts["does_not_parse"] += 1
                unparsed.append(entry["id"])
                print(f"{entry['id']} DOES NOT PARSE: with the break {entry['file']} is no Python ({fault}): "
                      "the row measures nothing and is never held; its tests were not run")
                continue
            where = f"at the break {entry['id']}"
            files = [target, *test_files(entry, nxt)]
            try:
                target.write_text(broken, encoding="utf-8")
            except OSError as exc:
                if not stands(copy, files):
                    raise CopyGone(where) from exc
                raise
            try:
                if entry.get("build"):
                    code, out = measured([str(python), "-B", "tools/build.py"], where, files)
                    if code != 0:
                        counts["not_run"] += 1
                        print(f"{entry['id']} NOT RUN: tools/build.py exits {code} on the broken tree: {last_line(out)}")
                        continue
                code, out = measured(test_command(entry, python), where, files)
            finally:
                try:  # the file is put back; on a copy that is gone there is nothing to put back
                    target.write_text(text, encoding="utf-8")
                    if entry.get("build"):
                        run([str(python), "-B", "tools/build.py"], nxt, timeout, env)
                except OSError:
                    if stands(copy, files):
                        raise
            if code == 1 or (runner == "node" and code not in (0, 124)):
                counts["held"] += 1
                print(f"{entry['id']} held: {last_line(out)}")
            elif code == 0:
                counts["not_held"] += 1
                print(f"{entry['id']} NOT HELD: every named test passes on the break ({', '.join(entry['tests'])})")
            else:
                counts["not_run"] += 1
                print(f"{entry['id']} NOT RUN: the tests exit {code} on the break, which is no failing test: {last_line(out)}")
    except CopyGone as exc:
        left = counts["breaks"] - sum(counts[k] for k in ("held", "not_held", "control_failed", "cannot_apply", "not_run",
                                                           "does_not_parse"))
        counts["not_run"] += left
        print(f"THE SCRATCH COPY IS GONE ({scratch}): something removed it while the table ran ({exc}); "
              f"{left} of {counts['breaks']} break(s) are not measured: run again")
        gone = True
    finally:
        if keep:
            print(f"kept: {scratch}")
        else:
            shutil.rmtree(scratch, ignore_errors=True)
    if unparsed:
        counts["does_not_parse_rows"] = unparsed
    print(json.dumps(counts))
    if gone:
        return 3
    return 0 if counts["held"] == counts["breaks"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
