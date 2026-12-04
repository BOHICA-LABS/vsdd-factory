#!/usr/bin/env python3
"""The release tool (package R1; spec packaging/plugin-release.md).

    from the tree's root: uv run --no-sync python tools/release.py prepare <x.y.z>
    from the tree's root: uv run --no-sync python tools/release.py status [--github-output FILE]
    from the tree's root: uv run --no-sync python tools/release.py notes [<x.y.z>] [--out FILE]

Every subcommand takes ``--root DIR`` (the repository the tool works on: the
checkout that stages ``next/`` before the promotion, the repository root
after it) and answers one JSON object on stdout, ``_result`` built, on every
path, with ``ok``, ``state`` and ``problems``. Nothing is written before
every refusal has passed, and each write lands through a temporary file and
a rename, so a kill between two writes is finished by running the same
command again (plan 5.2).

``prepare`` edits three files and nothing else:

- ``plugins/vsdd-factory/.claude-plugin/plugin.json``: the one version line;
- ``CHANGELOG.md``: ``## <v> — <date>`` under ``## [Unreleased]``, whose
  entries then stand under the new heading;
- ``plugins/vsdd-factory/py/vsdd/doctor/checks_origin.py``: the one line
  matching ``TESTED_THROUGH``, from the Claude Code on this machine.

Standard library only. Exit 0 prepared or answered, 1 refused or failed, 2
unmeasured or misused.
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

NEXT = Path(__file__).resolve().parent.parent
PLUGIN_JSON_REL = Path("plugins") / "vsdd-factory" / ".claude-plugin" / "plugin.json"
CHANGELOG_REL = Path("CHANGELOG.md")
ORIGIN_REL = Path("plugins") / "vsdd-factory" / "py" / "vsdd" / "doctor" / "checks_origin.py"

TESTED_RE = re.compile(r'(?m)^TESTED_THROUGH = "(\d+\.\d+\.\d+)?"$')
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
HEADING_RE = re.compile(r"(?m)^## (?P<name>\[Unreleased\]|[0-9]+\.[0-9]+\.[0-9]+)")

USAGE = "usage: release.py {prepare <x.y.z> | status | notes [<x.y.z>]} [--root DIR] ..."

# The tag form, applied to every release of the plugin (RP 6.2 fact 1).
TAG_PREFIX = "vsdd-factory--v"


def tag_name(version: str) -> str:
    """The one tag form: ``vsdd-factory--v<x.y.z>`` (RP 6.2 fact 1)."""
    return f"{TAG_PREFIX}{version}"


class ReleaseError(Exception):
    """A named failure of the tool: ``code`` is the process exit and
    ``message`` the line a person reads. ``main`` never raises."""

    def __init__(self, code: int, message: str, *, state: str = "unmeasured"):
        super().__init__(message)
        self.code = code
        self.message = message
        self.state = state


# --------------------------------------------------------------- small parts


def _run(argv: list[str], root: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        argv, cwd=str(root), capture_output=True, text=True, timeout=120,
        stdin=subprocess.DEVNULL,
    )


def _git(root: Path, *arguments: str) -> subprocess.CompletedProcess:
    return _run(["git", *arguments], root)


def _plugin_version(root: Path) -> str:
    """The version line of plugin.json: exactly one, or ``unmeasured``."""
    text = (root / PLUGIN_JSON_REL).read_text(encoding="utf-8")
    matches = re.findall(r'(?m)^\s*"version": "([^"]+)"\s*,?\s*$', text)
    if len(matches) != 1:
        raise ReleaseError(
            2,
            f"{PLUGIN_JSON_REL}: expected exactly one version line, found {len(matches)}"
            " — nothing was written",
        )
    return matches[0]


def _atomic_write(path: Path, text: str) -> None:
    """One write, a temporary name beside the file and a rename: a kill
    leaves the old file or the new one, never a torn one (plan 5.2)."""
    handle, name = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".", suffix=".tmp")
    with open(handle, "w", encoding="utf-8") as stream:
        stream.write(text)
    Path(name).replace(path)


def _result(
    ok: bool, state: str, version: str, *, problems: list[str] | None = None,
    files: dict | None = None, **keys,
) -> dict:
    result = {
        "ok": ok,
        "state": state,
        "version": version,
        "tag": tag_name(version) if VERSION_RE.match(version) else "",
        "date": "",
        "tested_through": "",
        "files": files or {},
        "problems": problems or [],
    }
    result.update(keys)
    return result


# -------------------------------------------------------------------- prepare


def _section_re(version: str) -> "re.Pattern[str]":
    """The version's own heading, with or without the ` — <date>` suffix."""
    return re.compile(rf"(?m)^## {re.escape(version)}(?:\s*[—-].*)?\s*$")


def _newest_released(changelog: str, version: str = "") -> str | None:
    """The highest released heading; the version's own section counts as
    already prepared, not released, only while ``plugin.json`` holds the
    version -- ``prepare`` passes that version here, and the empty string
    otherwise (WR-release-tools-12, plan D6)."""
    names = [
        match.group("name")
        for match in HEADING_RE.finditer(changelog)
        if match.group("name") != "[Unreleased]" and match.group("name") != version
    ]
    return max(names, key=_tuple) if names else None


_E2E_RUN = None


def _e2e_run():
    """The e2e driver's module, loaded once by path (the tool runs before
    and after the promotion, where ``tests`` is importable or is not): its
    version reading and its floor are the one home (plan 4.1)."""
    global _E2E_RUN
    if _E2E_RUN is None:
        run_py = NEXT / "tests" / "e2e" / "run.py"
        import importlib.util

        spec = importlib.util.spec_from_file_location("_vsdd_release_e2e_run", run_py)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        _E2E_RUN = module
    return _E2E_RUN


def _claude_version(binary: str) -> str | None:
    """The Claude Code the releaser runs, the driver's reading (one home).

    Plan 4.1 named this ``RN.claude_version``; the driver's definition is
    ``tests/e2e/run.py::_claude_version``, private as it stands. Recorded
    here (the fixer round WR-release-tools-16): this tool reads the private
    name, and the public one is E2's to make, in that file."""
    return _e2e_run()._claude_version(binary)


def _refusal(
    root: Path, version: str, claude: str, changelog_text: str,
) -> tuple[list[str], str, str]:
    """R1 to R6 in order; the first refusal wins, nothing is written."""
    problems: list[str] = []
    plugin_version = _plugin_version(root)
    tagged = _git(
        root, "rev-parse", "-q", "--verify", f"refs/tags/{tag_name(version)}^{{commit}}"
    ).returncode == 0

    # D6: the version's own heading is a released heading to refuse at (R1)
    # only while the version is not the release itself: plugin.json holds it
    # and its tag does not exist -- the rerun of a prepare whose commit is
    # not merged yet, whose heading is 'already', not released. With the tag
    # standing, the version is released, and preparing it again is R1
    # (WR-release-tools-12).
    newest = _newest_released(
        changelog_text, version if plugin_version == version and not tagged else ""
    )
    if newest is not None and _tuple(version) <= _tuple(newest):
        problems.append(
            f"R1: {version} is not above the newest released heading {newest} "
            "(CHANGELOG.md): choose a higher version"
        )
    elif _tuple(version) < _tuple(plugin_version):
        problems.append(
            f"R1: {version} is not above the version {plugin_version} of {PLUGIN_JSON_REL}: "
            "choose a higher version"
        )
    if problems:
        return problems, plugin_version, ""

    if tagged:
        problems.append(
            f"R2: the tag {tag_name(version)} already exists: choose a higher version"
        )
        return problems, plugin_version, ""

    unreleased = re.search(r"(?m)^## \[Unreleased\]\s*$", changelog_text)
    section = _section_re(version).search(changelog_text)
    if unreleased is None and section is None:
        problems.append(
            "R3: CHANGELOG.md holds neither '## [Unreleased]' nor '## "
            f"{version}': write the entries under '## [Unreleased]'"
        )
        return problems, plugin_version, ""
    if section is None and unreleased is not None:
        tail = changelog_text[unreleased.end():]
        nxt = re.search(r"(?m)^## ", tail)
        body = tail[: nxt.start()] if nxt else tail
        if not body.strip():
            problems.append(
                "R4: '## [Unreleased]' holds no entry: write the entries under "
                "'## [Unreleased]'"
            )
            return problems, plugin_version, ""

    found = _claude_version(claude)
    if found is None:
        problems.append(
            f"R5: '{claude} --version' printed no version: pass --claude <path>"
        )
        return problems, plugin_version, ""
    floor = _min_claude_code()
    if _tuple(found) < _tuple(floor):
        problems.append(
            f"R6: claude {found} is below the roster's min_claude_code {floor}: "
            "update Claude Code"
        )
        return problems, plugin_version, found
    return problems, plugin_version, found


def _tuple(version: str) -> tuple:
    return tuple(int(part) for part in version.split(".")[:3])


def _min_claude_code() -> str:
    """The roster's floor, read where the roster is read (one home: RN)."""
    return _e2e_run().MIN_CLAUDE_CODE


def prepare(
    root: Path, version: str, *, claude: str = "claude", date: str | None = None,
) -> dict:
    """The one preparation: three edits or none (plan 3.1). The keyword is
    ``date`` (plan 3.1's interface), shadowing the module's
    ``datetime`` import on purpose."""
    if not VERSION_RE.match(version):
        raise ReleaseError(2, f"not a version \\d+.\\d+.\\d+: {version!r}")
    root = Path(root)
    if not root.is_dir():
        raise ReleaseError(2, f"no repository at {root}: pass --root DIR")

    plugin_path = root / PLUGIN_JSON_REL
    changelog_path = root / CHANGELOG_REL
    origin_path = root / ORIGIN_REL
    readable: dict[str, str] = {}
    for path, label in ((plugin_path, "plugin_json"), (changelog_path, "changelog"), (origin_path, "tested_through")):
        try:
            readable[label] = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise ReleaseError(2, f"{path}: cannot be read: {exc} — nothing was written") from exc

    done = _git(root, "rev-parse", "--is-inside-work-tree")
    if done.returncode != 0 or done.stdout.strip() != "true":
        raise ReleaseError(
            2, f"{root} is not a git work tree — nothing was written"
        )

    shape = TESTED_RE.findall(readable["tested_through"])
    if len(shape) != 1:
        raise ReleaseError(
            2,
            f"{ORIGIN_REL}: expected exactly one TESTED_THROUGH line, found {len(shape)}"
            " — nothing was written",
        )

    problems, _plugin_version_before, found = _refusal(root, version, claude, readable["changelog"])
    if problems:
        files = {key: "unchanged" for key in ("plugin_json", "changelog", "tested_through")}
        return _result(False, "refused", version, problems=problems, files=files, tested_through=found)

    files: dict[str, str] = {}
    when = date or datetime.date.today().isoformat()

    # plugin.json: the one version line.
    plugin_text = readable["plugin_json"]
    plugin_new = re.sub(
        r'(?m)^(\s*"version": )"([^"]+)"(\s*,?\s*)$',
        fr'\g<1>"{version}"\g<3>',
        plugin_text,
        count=1,
    )
    files["plugin_json"] = "already" if plugin_new == plugin_text else "written"
    if files["plugin_json"] == "written":
        _atomic_write(plugin_path, plugin_new)

    # CHANGELOG.md: the heading goes under '## [Unreleased]', whose entries
    # then stand under it, after a blank line (the Keep a Changelog form).
    changelog_text = readable["changelog"]
    heading = f"## {version} — {when}"
    if _section_re(version).search(changelog_text):
        files["changelog"] = "already"
    else:
        unreleased = re.search(r"(?m)^## \[Unreleased\][ \t]*$", changelog_text)
        tail = changelog_text[unreleased.end():]
        entries = tail.lstrip("\n")
        spliced = changelog_text[: unreleased.end()] + "\n" + heading + "\n\n" + entries
        files["changelog"] = "already" if spliced == changelog_text else "written"
        if files["changelog"] == "written":
            _atomic_write(changelog_path, spliced)

    # checks_origin.py: the one TESTED_THROUGH line, rewritten alone when the
    # Claude Code differs (the remedy of the exit-1 path of C tested, RP 2.3).
    # The match's own group decides, never a substring test: a comment that
    # holds the line's text is not the line (WR-release-tools-16).
    origin_text = readable["tested_through"]
    line = f'TESTED_THROUGH = "{found}"'
    matched = TESTED_RE.search(origin_text)
    if matched is not None and matched.group(1) == found:
        files["tested_through"] = "already"
    else:
        origin_new, count = TESTED_RE.subn(lambda _match: line, origin_text, count=1)
        if count != 1:
            raise ReleaseError(
                2, f"{ORIGIN_REL}: expected exactly one TESTED_THROUGH line — nothing was written"
            )
        files["tested_through"] = "written"
        _atomic_write(origin_path, origin_new)

    state = "already" if all(value == "already" for value in files.values()) else "prepared"
    return _result(
        True, state, version, files=files, tested_through=found, date=when,
    )


# --------------------------------------------------------------------- status


def status(root: Path, *, github_output: str | None = None) -> dict:
    """Where the release stands: the tag against HEAD (plan 3.2, D3)."""
    root = Path(root)
    version = _plugin_version(root)
    if not VERSION_RE.match(version):
        raise ReleaseError(
            2, f"{PLUGIN_JSON_REL}: version {version!r} is not x.y.z — nothing was written"
        )

    shallow = _git(root, "rev-parse", "--is-shallow-repository")
    if shallow.returncode != 0:
        raise ReleaseError(2, f"git failed in {root}: {(shallow.stderr or shallow.stdout).strip()}")
    if shallow.stdout.strip() == "true":
        raise ReleaseError(
            2, "this clone is shallow: fetch with fetch-depth: 0: git fetch --tags --unshallow"
        )
    done = _git(root, "rev-parse", "--is-inside-work-tree")
    if done.returncode != 0 or done.stdout.strip() != "true":
        raise ReleaseError(2, f"{root} is not a git work tree — nothing was written")

    head = _git(root, "rev-parse", "HEAD")
    if head.returncode != 0:
        raise ReleaseError(2, f"git failed in {root}: {(head.stderr or head.stdout).strip()}")
    tag = tag_name(version)
    at = _git(root, "rev-parse", "-q", "--verify", f"refs/tags/{tag}^{{commit}}")
    if at.returncode != 0:
        mode, tag_commit = "full", ""
    else:
        commit = at.stdout.strip()
        mode = "finish" if commit == head.stdout.strip() else "none"
        tag_commit = commit

    result = _result(True, mode, version, head=head.stdout.strip(), tag_commit=tag_commit)
    result["mode"] = mode
    if github_output is not None and result["ok"]:
        with open(github_output, "a", encoding="utf-8") as stream:
            stream.write(f"mode={mode}\nversion={version}\ntag={tag}\n")
    return result


# ---------------------------------------------------------------------- notes


def notes(root: Path, version: str | None = None, *, out: str | None = None) -> dict:
    """The section the release page publishes: the text between ``## <v>``
    and the next ``## `` heading (plan 3.2)."""
    root = Path(root)
    if version is None:
        version = _plugin_version(root)
    if not VERSION_RE.match(version):
        raise ReleaseError(2, f"not a version \\d+.\\d+.\\d+: {version!r}")
    changelog_path = root / CHANGELOG_REL
    try:
        text = changelog_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ReleaseError(2, f"{changelog_path}: cannot be read: {exc}") from exc
    heading = _section_re(version).search(text)
    if heading is None:
        raise ReleaseError(
            1, f"no section '## {version}' in {CHANGELOG_REL}: run tools/release.py prepare {version}",
            state="none",
        )
    tail = text[heading.end():]
    nxt = re.search(r"(?m)^## ", tail)
    body = (tail[: nxt.start()] if nxt else tail).strip("\n")
    if not body.strip():
        raise ReleaseError(
            1, f"no section '## {version}' in {CHANGELOG_REL}: run tools/release.py prepare {version}",
            state="none",
        )
    if out is not None:
        _atomic_write(Path(out), body + "\n")
    return _result(True, "cut", version, notes=body)


# ----------------------------------------------------------------------- main


def _parse(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="release.py", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare", "status", "notes"):
        part = sub.add_parser(name)
        part.add_argument("version", nargs="?")
        part.add_argument("--root", default=".")
        part.add_argument("--claude", default="claude")
        part.add_argument("--date", dest="date_str", default=None)
        part.add_argument("--github-output", default=None)
        part.add_argument("--out", default=None)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """One command, one JSON object on stdout, exit 0, 1 or 2; never raises."""
    args: argparse.Namespace | None = None
    try:
        args = _parse(list(sys.argv[1:] if argv is None else argv))
        root = Path(getattr(args, "root", ".")).resolve()
        if args.command == "prepare":
            if not args.version or not VERSION_RE.match(args.version):
                print(USAGE, file=sys.stderr)  # the usage line, no object
                return 2
            result = prepare(root, args.version, claude=args.claude, date=args.date_str)
        elif args.command == "status":
            result = status(root, github_output=args.github_output)
        else:
            if args.version is not None and not VERSION_RE.match(args.version):
                print(USAGE, file=sys.stderr)  # the usage line, no object
                return 2
            result = notes(root, args.version, out=args.out)
    except SystemExit as exc:  # argparse's misuse: the usage line, exit 2
        code = exc.code if isinstance(exc.code, int) else 2
        if code:
            print(USAGE, file=sys.stderr)
        return code
    except ReleaseError as exc:
        named = getattr(args, "version", "") or ""
        result = _result(False, exc.state, named if VERSION_RE.match(named) else "",
                         problems=[exc.message])
        if getattr(args, "command", "") == "status":
            # status's keys on every path (plan 3.2, WR-release-tools-C1-3):
            # the unmeasured answer carries head and tag_commit as ''.
            result["mode"] = "unmeasured"
            result["head"] = ""
            result["tag_commit"] = ""
        print(json.dumps(result))
        return exc.code
    except Exception as exc:  # one broad except a tool, in main (plan 5.1)
        result = _result(False, "unmeasured", "", problems=[f"{type(exc).__name__}: {exc}"])
        if getattr(args, "command", "") == "status":
            result["mode"] = "unmeasured"
            result["head"] = ""
            result["tag_commit"] = ""
        print(json.dumps(result))
        return 2
    print(json.dumps(result))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
