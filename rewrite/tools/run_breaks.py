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
mean the break did not let the tests be collected or run (a break that is a syntax error measures nothing).

Exit status: 0 when every break is held; 1 otherwise. The last line printed is a JSON object with the counts.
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


def run(cmd, cwd, timeout, env=None):
    try:
        done = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)
        return done.returncode, (done.stdout or "") + (done.stderr or "")
    except subprocess.TimeoutExpired as exc:
        out = (exc.stdout or b"")
        return 124, (out.decode("utf-8", "replace") if isinstance(out, bytes) else str(out)) + "\n[timed out]"


def git(args, cwd, check=True):
    done = subprocess.run(["git", *args], cwd=cwd, capture_output=True)
    if check and done.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed in {cwd}: {done.stderr.decode('utf-8', 'replace')[:400]}")
    return done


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


def test_command(entry, python: Path):
    tests = list(entry["tests"])
    if entry.get("runner", "pytest") == "node":
        return ["node", "--test", *tests]
    return [str(python), "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-x", *tests]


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
    scratch = Path(tempfile.mkdtemp(prefix=f"run-breaks-{key}-"))
    counts = {"breaks": len(chosen), "held": 0, "not_held": 0, "control_failed": 0, "cannot_apply": 0, "not_run": 0}
    try:
        copy = make_copy(worktree, scratch)
        nxt = copy / "next"
        # the control: every named test, unbroken, once a (runner, test)
        control = {}
        for entry in chosen:
            runner = entry.get("runner", "pytest")
            for test in entry["tests"]:
                if (runner, test) in control:
                    continue
                code, out = run(test_command({"tests": [test], "runner": runner}, python), nxt, timeout, env)
                control[(runner, test)] = (code, last_line(out))
        for entry in chosen:
            runner = entry.get("runner", "pytest")
            bad = [(t, control[(runner, t)]) for t in entry["tests"] if control[(runner, t)][0] != 0]
            if bad:
                counts["control_failed"] += 1
                print(f"{entry['id']} CONTROL FAILED: unbroken, {bad[0][0]} exits {bad[0][1][0]}: {bad[0][1][1]}")
                continue
            target = copy / entry["file"]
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
            target.write_text(text.replace(entry["old"], entry["new"]), encoding="utf-8")
            try:
                if entry.get("build"):
                    code, out = run([str(python), "-B", "tools/build.py"], nxt, timeout, env)
                    if code != 0:
                        counts["not_run"] += 1
                        print(f"{entry['id']} NOT RUN: tools/build.py exits {code} on the broken tree: {last_line(out)}")
                        continue
                code, out = run(test_command(entry, python), nxt, timeout, env)
            finally:
                target.write_text(text, encoding="utf-8")
                if entry.get("build"):
                    run([str(python), "-B", "tools/build.py"], nxt, timeout, env)
            if code == 1 or (runner == "node" and code not in (0, 124)):
                counts["held"] += 1
                print(f"{entry['id']} held: {last_line(out)}")
            elif code == 0:
                counts["not_held"] += 1
                print(f"{entry['id']} NOT HELD: every named test passes on the break ({', '.join(entry['tests'])})")
            else:
                counts["not_run"] += 1
                print(f"{entry['id']} NOT RUN: the tests exit {code} on the break, which is no failing test: {last_line(out)}")
    finally:
        if keep:
            print(f"kept: {scratch}")
        else:
            shutil.rmtree(scratch, ignore_errors=True)
    print(json.dumps(counts))
    return 0 if counts["held"] == counts["breaks"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
