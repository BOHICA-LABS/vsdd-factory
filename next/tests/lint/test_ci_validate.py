"""The validate job's comparison of the validator's report against the roster.

One file, two lives. Under pytest it is tests T13 to T17. In the ``validate``
job of ``next/.github/workflows/ci.yml`` the step "What the plugin provides is
in the roster" runs it as a script:

    python3 -B tests/lint/test_ci_validate.py <report.json> [--complete]

so its imports are standard library only (the job installs no environment).

The comparison is one-sided while the packages are built (L-ROSTER): a provided
name the roster lacks is a problem; a roster name nothing provides becomes one
through ``--complete``, which `lint-close` (6) switches on when every package
is built.  A failed validation is reported as failure: what a validator that
failed provides is not worth comparing, and the strict step fails the job
before this script runs anyway.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
ROSTER_PATH = NEXT / "tests" / "lint" / "roster.toml"
MANIFEST_PATH = NEXT / "plugins" / "vsdd-factory" / ".claude-plugin" / "plugin.json"

USAGE = "usage: test_ci_validate.py <report.json> [--complete]"
ROSTER_DISPLAY = "tests/lint/roster.toml"  # as the problem lines name it (plan, section 3.3)
KINDS = ("agents", "skills", "workflows")
NAME_RE = re.compile(r"[a-z0-9][a-z0-9-]*\Z")


class ReportError(ValueError):
    """The report sits outside the grammar of the plan's section 5.4 item 1."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


def _provided_name(entry: object, plugin: str) -> str:
    """`<plugin>:<name>`, with <name> of [a-z0-9][a-z0-9-]*; the entry itself is returned."""
    if not isinstance(entry, str) or not entry:
        raise ReportError(f"a provided name is not a non-empty string: {entry!r}")
    if not entry.startswith(plugin + ":"):
        raise ReportError(f"the provided name {entry!r} does not name the plugin {plugin}")
    name = entry[len(plugin) + 1:]
    if not NAME_RE.fullmatch(name):
        raise ReportError(f"the name in {entry!r} does not match [a-z0-9][a-z0-9-]*")
    return name


def compare(report: object, roster: dict, plugin: str, *, complete: bool = False) -> list[str]:
    """The problems of one report against the roster; empty means the job passes."""
    if not isinstance(report, dict):
        raise ReportError("the report is not an object")
    if not isinstance(report.get("success"), bool):
        raise ReportError("success is not a boolean")
    provides = report.get("provides")
    if not isinstance(provides, dict):
        raise ReportError("provides is not an object")

    provided: dict[str, list[str]] = {}
    for kind in KINDS:
        entries = provides.get(kind)
        if not isinstance(entries, list):
            raise ReportError(f"provides.{kind} is not a list")
        provided[kind] = [_provided_name(entry, plugin) for entry in entries]

    if not report["success"]:
        return ["the validator reported failure"]

    problems: list[str] = []
    for kind in KINDS:
        roster_names = roster.get(kind, {})
        for name in provided[kind]:
            if name not in roster_names:
                problems.append(f"not in {ROSTER_DISPLAY}: {kind}: {plugin}:{name}")
    if complete:
        for kind in KINDS:
            missing = set(roster.get(kind, {})) - set(provided[kind])
            for name in roster.get(kind, {}):
                if name in missing:
                    problems.append(f"in the roster, not provided: {kind}: {name}")
    return problems


def _roster() -> dict:
    import tomllib  # inside: the script must reach main()'s version guard on Python 3.9 (WR-ci-3)

    try:
        return tomllib.loads(ROSTER_PATH.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise ReportError(f"the roster is not valid TOML: {exc}") from exc
    except UnicodeDecodeError as exc:
        raise ReportError(f"the roster is not valid UTF-8: {exc}") from exc
    except OSError as exc:
        raise ReportError(f"the roster cannot be read: {exc}") from exc


def _plugin_name() -> str:
    try:
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ReportError(f"the manifest is not valid JSON: {exc}") from exc
    except OSError as exc:
        raise ReportError(f"the manifest cannot be read: {exc}") from exc
    except UnicodeDecodeError as exc:
        raise ReportError(f"the manifest is not valid UTF-8: {exc}") from exc
    if not isinstance(manifest, dict) or not isinstance(manifest.get("name"), str):
        raise ReportError("the manifest has no name")
    return manifest["name"]


def evaluate(report_path: str, complete: bool = False) -> tuple[int, list[str]]:
    """The one builder of every result: (exit code, lines to print)."""
    try:
        roster = _roster()
        plugin = _plugin_name()
        try:
            text = Path(report_path).read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise ReportError(f"the report is not valid UTF-8: {exc}") from exc
        except OSError as exc:
            raise ReportError(f"the report cannot be read: {exc}") from exc
        try:
            report = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ReportError(f"the report is not valid JSON: {exc}") from exc
        except RecursionError as exc:
            raise ReportError(f"the report nests too deeply to parse: {exc}") from exc
        problems = compare(report, roster, plugin, complete=complete)
    except ReportError as exc:
        return 2, [f"cannot measure: {exc.reason}"]
    if not problems:
        counts = ", ".join(f"{len(report['provides'][kind])} {kind}" for kind in KINDS)
        return 0, [f"ok: {counts} provided, all in the roster"]
    return 1, problems


def main(argv: list[str], version_info=sys.version_info) -> int:
    """The script's entry point; it prints the lines of evaluate() and never raises."""
    if tuple(version_info[:2]) < (3, 11):
        print("cannot measure: Python 3.11 or newer is needed")
        return 2
    complete = False
    positional: list[str] = []
    for argument in argv:
        if argument == "--complete":
            complete = True
        elif argument.startswith("-"):
            print(USAGE)
            return 2
        else:
            positional.append(argument)
    if len(positional) != 1:
        print(USAGE)
        return 2
    code, lines = evaluate(positional[0], complete)
    for line in lines:
        print(line)
    return code


# --------------------------------------------------------------------- T13.


def test_compare_examples() -> None:
    """T13: C1 to C7, the worked examples of the plan's section 7.

    compare() returns problems and nothing else (WR-ci-7): a clean report is
    the empty list; the ok line is evaluate()'s, held by T14 and T17.
    """
    roster = _roster()
    plugin = _plugin_name()
    assert plugin == "vsdd-factory", "the manifest names this plugin"

    nothing = {"success": True, "provides": {"agents": [], "skills": [], "workflows": []}}
    assert compare(nothing, roster, plugin) == []  # C1

    clerk = {"success": True, "provides": {"agents": ["vsdd-factory:clerk"], "skills": [], "workflows": []}}
    assert compare(clerk, roster, plugin) == []  # C2

    ghost = {"success": True, "provides": {"agents": ["vsdd-factory:clerk", "vsdd-factory:ghost"],
                                           "skills": [], "workflows": []}}                     # C3
    assert compare(ghost, roster, plugin) == ["not in tests/lint/roster.toml: agents: vsdd-factory:ghost"]

    toy = {"success": True, "provides": {"agents": [], "skills": [],
                                         "workflows": ["vsdd-factory:toy-build"]}}              # C4
    assert compare(toy, roster, plugin) == ["not in tests/lint/roster.toml: workflows: vsdd-factory:toy-build"]

    every = {"success": True, "provides": {kind: [f"{plugin}:{name}" for name in roster[kind]]
                                           for kind in KINDS}}                                  # C5
    assert compare(every, roster, plugin) == []
    assert compare(every, roster, plugin, complete=True) == []

    nineteen = {"success": True, "provides": {"agents": [f"{plugin}:{name}" for name in
                                                         list(roster["agents"])[:19]],
                                              "skills": [f"{plugin}:{name}" for name in roster["skills"]],
                                              "workflows": [f"{plugin}:{name}" for name in roster["workflows"]]}}
    assert compare(nineteen, roster, plugin) == []                                              # C6
    missing = set(roster["agents"]) - set(list(roster["agents"])[:19])
    assert compare(nineteen, roster, plugin, complete=True) == [
        f"in the roster, not provided: agents: {missing.pop()}"
    ]

    empty_complete = compare(nothing, roster, plugin, complete=True)                            # C7
    assert len(empty_complete) == 45, "20 agents, 13 skills, 12 workflows are not provided"
    assert all(line.startswith("in the roster, not provided: ") for line in empty_complete)


# --------------------------------------------------------------------- T14.


def _script_row(tmp_path, report_text, *arguments):
    report = tmp_path / "report.json"
    if report_text is not None:
        report.write_text(report_text, encoding="utf-8")
    argv = [sys.executable, "-B", str(Path(__file__).resolve()), *[str(report) if a == "REPORT" else a
                                                                  for a in arguments]]
    environment = {"LC_ALL": "C", "HOME": str(tmp_path), "PATH": ""}
    environment["PATH"] = str(Path(shutil.which("python3")).resolve().parent) + os.pathsep + "/usr/bin:/bin"
    done = subprocess.run(argv, stdin=subprocess.DEVNULL, timeout=120, capture_output=True,
                          text=True, cwd=str(NEXT), env=environment)
    return done.returncode, done.stdout.splitlines()[0] if done.stdout.strip() else ""


def test_script_paths(tmp_path) -> None:
    """T14: each row of the plan's section 3.3 through `python -B <file>`: exit code, first line."""
    report = json.dumps({"success": True, "provides": {"agents": [], "skills": [], "workflows": []}})
    assert _script_row(tmp_path, report, "REPORT") == (
        0, "ok: 0 agents, 0 skills, 0 workflows provided, all in the roster")

    ghost = json.dumps({"success": True, "provides": {"agents": ["vsdd-factory:ghost"],
                                                      "skills": [], "workflows": []}})
    assert _script_row(tmp_path, ghost, "REPORT") == (
        1, "not in tests/lint/roster.toml: agents: vsdd-factory:ghost")

    assert _script_row(tmp_path, report, "REPORT", "--complete") == (
        1, "in the roster, not provided: agents: product-owner")

    failed = json.dumps({"success": False, "provides": {"agents": [], "skills": [], "workflows": []}})
    assert _script_row(tmp_path, failed, "REPORT") == (1, "the validator reported failure")

    missing_dir = tmp_path / "absent"
    code, first = _script_row(tmp_path, None, str(missing_dir))
    assert (code, first) == (2, f"cannot measure: the report cannot be read: "
                                f"[Errno 2] No such file or directory: '{missing_dir}'"), first

    code, first = _script_row(tmp_path, "NOT JSON {{", "REPORT")
    assert (code, first[:len("cannot measure: the report is not valid JSON")]) == (
        2, "cannot measure: the report is not valid JSON")

    for arguments in ([], ["REPORT", "extra.json"], ["--called", "REPORT"], ["--complete"]):
        code, first = _script_row(tmp_path, None, *[
            str(tmp_path / "report.json") if a == "REPORT" else a for a in arguments])
        assert (code, first) == (2, USAGE), (arguments, code, first)


def test_script_copy_rows(tmp_path) -> None:
    """T14 continued (WR-ci-3, WR-ci-6): the script's rows for the roster, the
    manifest and a report that is not UTF-8, each in a scratch next-tree that
    carries a copy of this file beside scratch roster and manifest files.  A
    module-level manifest read or a short-circuit in _plugin_name fails the
    manifest rows; a deleted handler fails its row."""
    root = tmp_path / "next"
    lint = root / "tests" / "lint"
    lint.mkdir(parents=True)
    script = lint / "test_ci_validate.py"
    script.write_text(Path(__file__).resolve().read_text(encoding="utf-8"), encoding="utf-8")
    manifest_path = root / "plugins" / "vsdd-factory" / ".claude-plugin" / "plugin.json"
    manifest_path.parent.mkdir(parents=True)
    roster_path = lint / "roster.toml"
    report_path = tmp_path / "report.json"
    OK_REPORT = b'{"success": true, "provides": {"agents": [], "skills": [], "workflows": []}}'

    def run():
        done = subprocess.run([sys.executable, "-B", str(script), str(report_path)],
                              stdin=subprocess.DEVNULL, timeout=120, capture_output=True,
                              text=True, cwd=str(tmp_path),
                              env={"LC_ALL": "C", "HOME": str(tmp_path),
                                   "PATH": str(Path(shutil.which("python3")).resolve().parent)
                                           + os.pathsep + "/usr/bin:/bin"})
        first = done.stdout.splitlines()[0] if done.stdout.strip() else ""
        return done.returncode, first

    KEEP = "KEEP"

    def row(roster=KEEP, manifest=KEEP, report=KEEP):
        """Leave each scratch file as it is (KEEP), delete it (None) or write it; run the copy."""
        for path, state in ((roster_path, roster), (manifest_path, manifest), (report_path, report)):
            if state is None:
                path.unlink(missing_ok=True)
            elif state == "REAL":
                if path is roster_path:
                    path.write_bytes(ROSTER_PATH.read_bytes())
                else:
                    path.write_text('{"name": "vsdd-factory"}', encoding="utf-8")
            elif state is not KEEP:
                path.write_bytes(state)
        return run()

    # The happy scratch tree first: real roster and manifest, an empty report.
    code, first = row(roster="REAL", manifest="REAL", report=OK_REPORT)
    assert (code, first) == (0, "ok: 0 agents, 0 skills, 0 workflows provided, all in the roster"), first

    # The manifest rows (the module used to read the manifest before main()).
    code, first = row(manifest=None)  # no manifest at all
    assert code == 2 and first.startswith("cannot measure: the manifest cannot be read"), first
    code, first = row(manifest=b"NOT JSON {{")
    assert code == 2 and first.startswith("cannot measure: the manifest is not valid JSON"), first
    code, first = row(manifest=b'{"named": "vsdd-factory"}')
    assert (code, first) == (2, "cannot measure: the manifest has no name"), first

    # The roster rows.
    code, first = row(roster=None)  # no roster at all
    assert code == 2 and first.startswith("cannot measure: the roster cannot be read"), first
    code, first = row(roster=b"[platform]\n\xff\xfe not utf-8\n")
    assert code == 2 and first.startswith("cannot measure: the roster is not valid UTF-8"), first

    # The report that is not UTF-8, in a tree that can read everything else.
    code, first = row(roster="REAL", manifest="REAL", report=b"\xff{not utf-8\xfe")
    assert code == 2 and first.startswith("cannot measure: the report is not valid UTF-8"), first


def test_script_runs_on_old_python(tmp_path) -> None:
    """T14 continued (WR-ci-3): the version guard is reached from the script itself.

    The row runs this file as the job does, with ``tomllib`` disabled and
    ``sys.version_info`` reporting 3.9.6, so it exercises the whole script the
    way a Python 3.9 interpreter would: the version guard of ``main`` prints
    ``cannot measure: Python 3.11 or newer is needed`` and exits 2.  Moving
    ``import tomllib`` back to the module top kills the run at the import --
    ModuleNotFoundError, exit 1, no line on standard output -- and the row
    fails; T16's in-process row with ``version_info=(3, 10, 0)`` cannot see
    that, the module having been imported long before.
    """
    report = tmp_path / "report.json"
    report.write_text('{"success": true, "provides": {"agents": [], "skills": [], "workflows": []}}',
                      encoding="utf-8")
    wrapper = ("import runpy, sys; sys.modules['tomllib'] = None; "
               "sys.version_info = (3, 9, 6, 'final', 0); "
               "s = sys.argv[1]; sys.argv = sys.argv[1:]; runpy.run_path(s, run_name='__main__')")
    done = subprocess.run(
        [sys.executable, "-B", "-c", wrapper, str(Path(__file__).resolve()), str(report)],
        stdin=subprocess.DEVNULL, timeout=120, capture_output=True, text=True, cwd=str(NEXT),
        env={"LC_ALL": "C", "HOME": str(tmp_path),
             "PATH": str(Path(shutil.which("python3")).resolve().parent) + os.pathsep + "/usr/bin:/bin"})
    first = done.stdout.splitlines()[0] if done.stdout.strip() else ""
    assert (done.returncode, first) == (2, "cannot measure: Python 3.11 or newer is needed"), \
        (done.returncode, first, done.stderr[-800:])


# --------------------------------------------------------------------- T15.


def test_second_checker(tmp_path) -> None:
    """T15: the grammar and the comparison, held against a second checker over 300 reports."""
    import random

    roster = _roster()
    plugin = _plugin_name()
    rng = random.Random(7)
    ghosts = ["zz-shadow", "aa-standin", "mm-double"]
    pools = {kind: list(roster.get(kind, {})) + ghosts for kind in KINDS}

    def second(report, complete):
        """Set arithmetic straight from the spec's sentence; no shared code with compare()."""
        if not report["success"]:
            return ["the validator reported failure"]
        problems = []
        for kind in KINDS:
            have = {name.split(":", 1)[1] for name in report["provides"][kind]}
            want = set(roster.get(kind, {}))
            problems.extend(f"not in tests/lint/roster.toml: {kind}: {plugin}:{name}" for name in have - want)
            if complete:
                problems.extend(f"in the roster, not provided: {kind}: {name}" for name in want - have)
        return problems

    for index in range(300):
        entries = {kind: [f"{plugin}:{name}" for name in rng.sample(pool, rng.randint(0, len(pool)))]
                   for kind, pool in pools.items()}
        success = rng.random() > 0.1
        report = {"success": success, "provides": entries}
        complete = index % 3 == 0
        try:
            mine = compare(report, roster, plugin, complete=complete)
        except ReportError:
            continue  # a grammar refusal is compare's, exercised by T16
        theirs = sorted(second(report, complete))
        assert sorted(mine) == theirs, f"report {index}: {sorted(mine)} != {theirs}"


# --------------------------------------------------------------------- T16.


_MALFORMATIONS = [
    ("[]", "the report is not an object"),
    ("{'success': true}", "the report is not valid JSON"),
    ("{\"success\": \"yes\", \"provides\": {}}", "success is not a boolean"),
    ("{\"provides\": {\"agents\": [], \"skills\": [], \"workflows\": []}}", "success is not a boolean"),
    ("{\"success\": true}", "provides is not an object"),
    ("{\"success\": true, \"provides\": {\"agents\": \"clerk\", \"skills\": [], \"workflows\": []}}",
     "provides.agents is not a list"),
    ("{\"success\": true, \"provides\": {\"agents\": [42], \"skills\": [], \"workflows\": []}}",
     "a provided name is not a non-empty string"),
    ("{\"success\": true, \"provides\": {\"agents\": [\"\"], \"skills\": [], \"workflows\": []}}",
     "a provided name is not a non-empty string"),
    ("{\"success\": true, \"provides\": {\"agents\": [\"clerk\"], \"skills\": [], \"workflows\": []}}",
     "does not name the plugin"),
    ("{\"success\": true, \"provides\": {\"agents\": [\"vsdd-factory:Clerk\"], \"skills\": [], \"workflows\": []}}",
     "does not match [a-z0-9][a-z0-9-]*"),
]


def test_cannot_measure(tmp_path) -> None:
    """T16: every row of the plan's section 5.1 exits 2 through main(), which never raises."""
    import contextlib
    import io

    for text, reason in _MALFORMATIONS:
        report = tmp_path / "bad.json"
        report.write_text(text, encoding="utf-8")
        sink = io.StringIO()
        with contextlib.redirect_stdout(sink):
            code = main([str(report)])
        assert code == 2, (text, sink.getvalue())
        assert sink.getvalue().startswith("cannot measure: "), (text, sink.getvalue())
        assert reason in sink.getvalue(), (text, sink.getvalue())

    absent = tmp_path / "no.json"
    with contextlib.redirect_stdout(io.StringIO()) as sink:
        code = main([str(absent)])
    assert code == 2 and "cannot measure: the report cannot be read" in sink.getvalue()

    # WR-ci-6: the version guard of main, held from both sides.
    with contextlib.redirect_stdout(io.StringIO()) as sink:
        code = main([str(absent)], version_info=(3, 10, 0))
    assert code == 2 and "cannot measure: Python 3.11 or newer is needed" in sink.getvalue()
    with contextlib.redirect_stdout(io.StringIO()) as sink:
        code = main([str(absent)], version_info=(3, 11, 0))
    assert code == 2 and "Python 3.11" not in sink.getvalue()

    # WR-ci-3: a report nested deeper than the interpreter can parse is a measured refusal.
    deep = tmp_path / "deep.json"
    deep.write_text("[" * 200_000 + "]" * 200_000, encoding="utf-8")
    with contextlib.redirect_stdout(io.StringIO()) as sink:
        code = main([str(deep)])
    assert code == 2, sink.getvalue()
    assert "cannot measure: the report nests too deeply" in sink.getvalue(), sink.getvalue()

    # The report, the roster and the manifest may each be malformed or absent.
    module = sys.modules[__name__]
    saved_roster, saved_manifest = module.ROSTER_PATH, module.MANIFEST_PATH
    try:
        garbage = tmp_path / "roster.toml"
        garbage.write_text("[[broken\n", encoding="utf-8")
        module.ROSTER_PATH = garbage
        with contextlib.redirect_stdout(io.StringIO()) as sink:
            code = main([str(tmp_path / "whatever.json")])
        assert code == 2 and "cannot measure: the roster is not valid TOML" in sink.getvalue()

        # WR-ci-6: _plugin_name reads the manifest anew, so an absent one is measured.
        module.ROSTER_PATH = saved_roster
        module.MANIFEST_PATH = tmp_path / "absent" / "plugin.json"
        with contextlib.redirect_stdout(io.StringIO()) as sink:
            code = main([str(tmp_path / "whatever.json")])
        assert code == 2 and "cannot measure: the manifest cannot be read" in sink.getvalue()
    finally:
        module.ROSTER_PATH, module.MANIFEST_PATH = saved_roster, saved_manifest


# --------------------------------------------------------------------- T17.


# Captured on 2026-11-25 from `claude plugin validate --strict --json` on this
# tree (Claude Code 2.1.332), with its ``manifest`` and ``target`` keys left
# out: the comparison reads ``success`` and ``provides``, and ignores the rest.
BASE_REPORT = {
    "success": True,
    "provides": {
        "modules": [],
        "hooks": [
            {
                "event": "SessionStart",
                "type": "command",
                "command": "sh -c 'f=\"${CLAUDE_PLUGIN_ROOT}/py/launch.sh\"; [ -r \"$f\" ] && exec sh \"$f\" hook brief; d=\"${CLAUDE_PROJECT_DIR:-$PWD}\"; case \"$d\" in /*) ;; *) exit 0;; esac; h=\"${HOME%/}\"; while [ -n \"$d\" ] && [ \"$d\" != \"$h\" ] && [ \"$d\" != / ]; do [ -f \"$d/.factory/factory.toml\" ] && { printf \"{\\\"continue\\\":true,\\\"hookSpecificOutput\\\":{\\\"hookEventName\\\":\\\"SessionStart\\\",\\\"additionalContext\\\":\\\"vsdd-factory: the plugin files are missing, so the factory gates are blocking. Reinstall the plugin.\\\"},\\\"systemMessage\\\":\\\"vsdd-factory: the plugin files are missing; every guarded call is blocked\\\"}\\n\"; exit 0 ; }; d=\"${d%/*}\"; done; exit 0'",
            },
            {
                "event": "PreToolUse",
                "matcher": "Bash|Edit|Write|MultiEdit|NotebookEdit|StructuredOutput",
                "type": "command",
                "command": "sh -c 'f=\"${CLAUDE_PLUGIN_ROOT}/py/launch.sh\"; [ -r \"$f\" ] && exec sh \"$f\" hook gate; d=\"${CLAUDE_PROJECT_DIR:-$PWD}\"; case \"$d\" in /*) ;; *) exit 0;; esac; h=\"${HOME%/}\"; while [ -n \"$d\" ] && [ \"$d\" != \"$h\" ] && [ \"$d\" != / ]; do [ -f \"$d/.factory/factory.toml\" ] && { printf \"vsdd-factory: the plugin files are missing, so the factory gates cannot run. Reinstall the plugin.\\n\" >&2; exit 2 ; }; d=\"${d%/*}\"; done; exit 0'",
            },
            {
                "event": "SessionEnd",
                "type": "command",
                "command": "sh -c 'f=\"${CLAUDE_PLUGIN_ROOT}/py/launch.sh\"; [ -r \"$f\" ] && exec sh \"$f\" hook notify; d=\"${CLAUDE_PROJECT_DIR:-$PWD}\"; case \"$d\" in /*) ;; *) exit 0;; esac; h=\"${HOME%/}\"; while [ -n \"$d\" ] && [ \"$d\" != \"$h\" ] && [ \"$d\" != / ]; do [ -f \"$d/.factory/factory.toml\" ] && { exit 0 ; }; d=\"${d%/*}\"; done; exit 0'",
            },
        ],
        "mcpServers": [
            {"name": "context7", "type": "http", "target": "https://mcp.context7.com/mcp"},
            {"name": "perplexity", "type": "stdio", "target": "npx", "args": ["-y", "@perplexity-ai/mcp-server@1.3.0"]},
            {"name": "playwright", "type": "stdio", "target": "npx", "args": ["-y", "@playwright/mcp@0.0.86"]},
            {"name": "tavily", "type": "http", "target": "https://mcp.tavily.com/mcp/"},
        ],
        "lspServers": [],
        "monitors": [],
        "skills": [],
        "commands": [],
        "agents": [
            "vsdd-factory:adversary",
            "vsdd-factory:architect",
            "vsdd-factory:clerk",
            "vsdd-factory:demo-recorder",
            "vsdd-factory:devops",
            "vsdd-factory:implementer",
            "vsdd-factory:security-reviewer",
            "vsdd-factory:technical-writer",
            "vsdd-factory:test-writer",
            "vsdd-factory:verifier",
        ],
        "outputStyles": [],
        "themes": [],
        "workflows": [],
        "bin": ["vsdd"],
    },
}


def test_sample_report(tmp_path) -> None:
    """T17: the report the base really produces passes the real roster (exit 0)."""
    roster = _roster()
    report = tmp_path / "base-report.json"
    report.write_text(json.dumps(BASE_REPORT), encoding="utf-8")
    code, lines = evaluate(str(report))
    assert (code, lines) == (0, ["ok: 10 agents, 0 skills, 0 workflows provided, all in the roster"]), lines

    # The literal stays the truth: every name it provides is a roster name.
    for kind in KINDS:
        for entry in BASE_REPORT["provides"][kind]:
            assert entry.split(":", 1)[1] in roster[kind], entry


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
