#!/usr/bin/env python3
"""The cutover of the eight projects (package CO1; spec
packaging/cutover-projects.md).

    from the tree's root: uv run --no-sync python tools/cutover.py plan [--json]
    from the tree's root: uv run --no-sync python tools/cutover.py apply <project> [--force] [--retire]

The installs it knows are the entries of ``vsdd-factory@claude-mp`` in
``${CLAUDE_CONFIG_DIR:-~/.claude}/plugins/installed_plugins.json``.
``plan`` changes nothing; ``apply`` is one loop of small steps, each
finished by running the same command again after a kill (plan 5.2). The
tool reads git itself: ``import --dry-run`` writes a report and ``plan``
changes nothing (plan 4, ``co::tie``), so the NUL listings are the
importer's, read here in the same form.

Standard library only. Exit 0 applied or answered, 1 blocked or failed, 2
refused or unmeasured. It edits no project's ``CLAUDE.md`` and no hook: the
residue is printed, with the one command to run next in a session there.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

NEXT = Path(__file__).resolve().parent.parent
PLUGIN = NEXT / "plugins" / "vsdd-factory"

#: The release tool holds the one copy of the shared helpers (plan 4, "one
#: home"): this tool binds them instead of defining its own.
_release_spec = importlib.util.spec_from_file_location("vsdd_release_tool", NEXT / "tools" / "release.py")
_release_tool = importlib.util.module_from_spec(_release_spec)
assert _release_spec is not None and _release_spec.loader is not None
_release_spec.loader.exec_module(_release_tool)
VERSION_RE = _release_tool.VERSION_RE
_atomic_write = _release_tool._atomic_write

NAME = "vsdd-factory@claude-mp"
OLD_KEYS = ("agent", "vsdd-factory")
SETTINGS_NAME = "settings.local.json"
BACKUP_SUFFIX = ".pre-1.0"
FINAL = "1.0.0"

#: The steps of a retire, in order: the rerun past the uninstall answers
#: with these names, each did:false (WR-release-tools-C2-2).
RETIRE_STEPS = ("backup", "keys", "uninstall", "read-back")

#: The argv the update step runs in the project, and the uninstall's: the
#: tracked double answers both in the tests, a real `claude` on the machine.
UPDATE_ARGV = ("plugin", "update", NAME, "--scope", "project")
UNINSTALL_ARGV = ("plugin", "uninstall", NAME, "--scope", "project")

#: The next command a person runs in the project, printed by the reply.
SETUP_COMMAND = "/vsdd-factory:setup"

BLOCKED_MESSAGE = (
    "commit or discard these on rc.25, then run apply again; --force goes on over them"
)
UPDATE_REMEDY = "merge the marketplace pull request, then run apply again"

USAGE = "usage: cutover.py plan [--json] | apply <project> [--force] [--retire] [--claude BIN]"

DEAD_WORDS = NEXT / "tests" / "lint" / "dead-words.toml"


class CutoverError(Exception):
    """A named failure of the tool: ``code`` is the process exit and
    ``message`` the line a person reads, as ``ReleaseError`` in
    ``tools/release.py``. ``main`` never raises."""

    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


# ------------------------------------------------------------- record reading


def installs_record(environ: dict | None = None) -> tuple[Path, dict]:
    """The installs record's path and content; every malformed shape is a
    refusal (5.1), never a skip."""
    environ = dict(os.environ if environ is None else environ)
    config = environ.get("CLAUDE_CONFIG_DIR") or str(Path.home() / ".claude")
    path = Path(config) / "plugins" / "installed_plugins.json"
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise CutoverError(2, f"{path}: cannot be read: {exc}") from exc
    try:
        record = json.loads(text)
    except json.JSONDecodeError as exc:
        raise CutoverError(2, f"{path}: not valid JSON: {exc}") from exc
    if not isinstance(record, dict) or record.get("version") != 2:
        raise CutoverError(2, f"{path}: expected an object whose version is 2")
    plugins = record.get("plugins", {})
    if not isinstance(plugins, dict) or NAME not in plugins:
        raise CutoverError(2, f"{path}: no entry for {NAME}")
    rows = plugins[NAME]
    if not isinstance(rows, list):
        raise CutoverError(2, f"{path}: the entry of {NAME} is not a list")
    for row in rows:
        if not isinstance(row, dict) or "projectPath" not in row:
            raise CutoverError(2, f"{path}: an entry of {NAME} holds no projectPath")
    return path, record


def _same_path(left: str, right: str) -> bool:
    """Whether two spellings name one project directory: a relative path
    typed at the prompt and the record's absolute spelling are the same
    install (WR-release-tools-2)."""
    try:
        return Path(left).expanduser().resolve() == Path(right).expanduser().resolve()
    except OSError:
        return left == right


def _pick(record: dict, project: str) -> dict:
    """One install by path or by folder name; none, or two, is refused. The
    path is resolved before the match, so a relative spelling of a listed
    project picks it (WR-release-tools-2)."""
    rows = record["plugins"][NAME]
    found = [row for row in rows if _same_path(str(row.get("projectPath", "")), project)]
    if not found:
        found = [row for row in rows if Path(str(row.get("projectPath", ""))).name == project]
    if not found:
        raise CutoverError(2, f"no install of {project!r}: tools/cutover.py plan lists them")
    if len(found) > 1:
        raise CutoverError(
            2, f"{len(found)} installs of {project!r}: tools/cutover.py plan lists them"
        )
    return found[0]


# ------------------------------------------------------------------ git reads


def _git(root: Path, *arguments: str) -> subprocess.CompletedProcess:
    """One git read in ``root``, on the inherited environment plus
    ``GIT_OPTIONAL_LOCKS=0``. A read like ``status`` otherwise refreshes the
    cached stat data through an optional lock and rewrites the ``.git/index``
    of the project and of every story worktree, taking ``index.lock`` that a
    session at work there may be holding (ORCH-321). The variable, and not
    ``--no-optional-locks`` before the verb: one spelling covers every verb
    this reader serves, at the one call site."""
    try:
        return subprocess.run(
            ["git", *arguments], cwd=str(root), capture_output=True, text=True, timeout=120,
            stdin=subprocess.DEVNULL, env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
        )
    except subprocess.TimeoutExpired as exc:
        # A hung git read is a named failure of the tool, never an escape
        # past the reader wrapper (WR-release-tools-C2-4).
        raise CutoverError(
            2, f"git {' '.join(arguments)} did not end within 120 s in {root}"
        ) from exc


def _nul(output: str) -> list[str]:
    """A NUL listing as the importer reads it: whole names, spaces and stars
    and accents inside (``co::names``)."""
    return [part for part in output.split("\0") if part]


def _dirty(directory: Path, *, ignore_local_untracked: bool = False) -> list[str]:
    """The uncommitted paths of one work tree, read at itself, the importer's
    reading of the same NUL listing (RP 6.3b): a rename's second path is
    consumed, and the mount's own local/ untracked files are not dirt. A tree
    git cannot read is never clean by default: its failure is named
    (WR-release-tools-7)."""
    done = _git(directory, "status", "--porcelain=v1", "-z", "-uall")
    if done.returncode != 0:
        raise CutoverError(2, f"git status failed in {directory}: {(done.stderr or done.stdout).strip()}")
    out: list[str] = []
    words = _nul(done.stdout)
    index = 0
    while index < len(words):
        word = words[index]
        state, path = word[:2], word[3:]
        index += 1
        if ignore_local_untracked and path.startswith("local/") and state == "??":
            continue
        out.append(path)
        if state[0] in ("R", "C") and index < len(words):
            index += 1  # the rename's second path
    return out


def _uncommitted(root: Path) -> list[str]:
    """The uncommitted work the importer's blocked row counts (plan 4,
    ``co::tie``): the old state's mount and each story worktree, each read at
    itself -- never the parent listing, which the importer does not read."""
    names: list[str] = []
    mount = root / ".factory"
    if mount.is_dir():
        names.extend(_dirty(mount, ignore_local_untracked=True))
    for tree in _worktrees(root):
        path = Path(tree["path"])
        if path.is_dir():
            names.extend(f"{path.relative_to(root)}/{name}" for name in _dirty(path))
    return names


def _is_repository(root: Path) -> bool:
    return _git(root, "rev-parse", "--is-inside-work-tree").stdout.strip() == "true"


def _branch(root: Path) -> str:
    done = _git(root, "rev-parse", "--abbrev-ref", "HEAD")
    return done.stdout.strip() if done.returncode == 0 else ""


def _unpushed(root: Path, branch: str) -> int:
    if not branch:
        return 0
    done = _git(root, "rev-list", "--count", f"origin/{branch}..{branch}")
    return int(done.stdout.strip()) if done.returncode == 0 and done.stdout.strip() else 0


def _worktrees(root: Path) -> list[dict]:
    """The story worktrees of the project, whole names, clean or dirty; the
    main worktree is not one of them."""
    done = _git(root, "worktree", "list", "--porcelain", "-z")
    if done.returncode != 0:
        raise CutoverError(2, f"git worktree list failed in {root}: {done.stderr.strip()}")
    words = _nul(done.stdout)
    trees: list[dict] = []
    current: dict | None = None
    for word in words:
        if word.startswith("worktree "):
            current = {"path": word[len("worktree "):]}
            trees.append(current)
        elif word.startswith("branch ") and current is not None:
            current["branch"] = word[len("branch "):]
    wanted = (root / ".worktrees").resolve()
    trees = [
        tree for tree in trees
        if Path(tree["path"]).resolve().parent == wanted
    ]
    for tree in trees:
        tree["dirty"] = bool(_dirty(Path(tree["path"]))) if Path(tree["path"]).is_dir() else False
        tree["name"] = Path(tree["path"]).name
    return trees


# ------------------------------------------------------------------- residue


def old_terms(text: str, words: dict) -> list[str]:
    """The old process terms the project's CLAUDE.md still names: the phrases
    and the dropped names of ``tests/lint/dead-words.toml`` (one home), read
    exactly as L-DEAD reads them -- a phrase as a substring, a dropped name
    as a whole token."""
    found: list[str] = []
    for phrase in words.get("phrases") or []:
        if phrase in text:
            found.append(phrase)
    tokens = set(re.findall(r"[A-Za-z0-9_-]+", text))
    for name in list(words.get("agents") or []) + list(words.get("skills") or []):
        if name in tokens:
            found.append(name)
    return found


def _settings_object(root: Path) -> dict:
    """The project's settings file as an object, read strictly: absent is an
    empty object; a path that is no file, no JSON, or a JSON value that is no
    object raises ``CutoverError`` (5.1, WR-release-tools-C1-1) -- the row's
    problem, never a silent skip."""
    settings = _settings_path(root)
    if not settings.exists():
        return {}
    if not settings.is_file():
        raise CutoverError(1, f"{settings}: not a JSON object")
    try:
        document = json.loads(settings.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise CutoverError(1, f"{settings}: not a JSON object: {exc}") from exc
    except UnicodeDecodeError as exc:
        raise CutoverError(1, f"{settings}: not a JSON object: {exc}") from exc
    if not isinstance(document, dict):
        raise CutoverError(1, f"{settings}: not a JSON object")
    return document


def _residue(root: Path, settings: dict | None = None) -> dict:
    """What the tool reports and does not touch: old terms, project hooks
    that call into .factory/, bundled servers already shipped, and the stale
    agent key that names another tool (plan D4). ``settings`` is the
    project's settings file as an object, read once by the caller and read
    strictly when not given (WR-release-tools-C1-1)."""
    problems: list[str] = []
    terms: list[str] = []
    try:
        words = tomllib.loads(DEAD_WORDS.read_text(encoding="utf-8"))
        page = root / "CLAUDE.md"
        if page.is_file():
            terms = old_terms(page.read_text(encoding="utf-8", errors="replace"), words)
    except OSError as exc:
        problems.append(f"the dead words could not be read: {exc}")

    document = _settings_object(root) if settings is None else settings

    def hooks_of(block) -> list[str]:
        found: list[str] = []
        if not isinstance(block, dict):
            return found
        for entries in block.values():
            for entry in entries if isinstance(entries, list) else []:
                for hook in entry.get("hooks", []) if isinstance(entry, dict) else []:
                    command = str(hook.get("command", ""))
                    if ".factory/" in command:
                        found.append(command)
        return found

    hooks = hooks_of(document.get("hooks"))
    shared = root / ".claude" / "settings.json"
    if shared.is_file():
        try:
            parsed = json.loads(shared.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            problems.append(f"{shared}: not valid JSON: {exc}")
        else:
            hooks.extend(hooks_of(parsed.get("hooks") if isinstance(parsed, dict) else None))

    bundled: list[str] = []
    plugin_servers = PLUGIN / ".mcp.json"
    if plugin_servers.is_file():
        try:
            shipped = json.loads(plugin_servers.read_text(encoding="utf-8"))
            servers_block = shipped.get("mcpServers") if isinstance(shipped, dict) else None
            if isinstance(servers_block, dict):
                bundled = sorted(servers_block)
        except json.JSONDecodeError:
            pass
    servers: list[str] = []
    project_servers = root / ".mcp.json"
    if project_servers.is_file():
        try:
            mine = json.loads(project_servers.read_text(encoding="utf-8"))
            my_block = mine.get("mcpServers") if isinstance(mine, dict) else None
            if isinstance(my_block, dict):
                # The two names meet inside the mcpServers mappings, not at
                # the top level, where both documents hold only that one key
                # (WR-release-tools-5).
                servers = sorted(set(my_block) & set(bundled))
        except json.JSONDecodeError:
            problems.append(f"{project_servers}: not valid JSON")

    return {"terms": terms, "hooks": hooks, "servers": servers, "old_key": "",
            "problems": problems}


def _agent_key(document: dict) -> tuple[str, str]:
    """The project's agent setting, from the settings document the caller
    read once: its value, and the stale key as the residue it is reported
    under when it names another tool (D4 -- apply removes it only when its
    value names the old plugin; that key is apply's to remove, never
    residue; another tool's is kept and named)."""
    value = str(document.get("agent", ""))
    foreign = value if value and not value.startswith("vsdd-factory:") else ""
    return value, foreign


def _final(version: str) -> bool:
    """D5: a final x.y.z of 1.0.0 or later; an rc or an older line is not."""
    if not VERSION_RE.match(version):
        return False
    return tuple(int(part) for part in version.split(".")) >= tuple(
        int(part) for part in FINAL.split(".")
    )


# --------------------------------------------------------------------- plan/row


def _state_detect(root: Path) -> str:
    """The project's condition, the one reader (``vsdd.state.detect``)."""
    if str(PLUGIN / "py") not in sys.path:
        sys.path.insert(0, str(PLUGIN / "py"))
    from vsdd.state import mount

    return mount.detect(root)


def _blank_row(project: Path, install: dict, problems: list[str]) -> dict:
    """One row's whole shape, every key on every path (plan 3.4,
    WR-release-tools-1): a gone project's row carries the same keys as a
    read one."""
    return {
        "project": str(project),
        "version": str(install.get("version", "")),
        "scope": str(install.get("scope", "")),
        "state": "", "branch": "", "state_md_bytes": 0,
        "uncommitted": 0, "unpushed": 0,
        "worktrees": {"clean": 0, "dirty": 0, "names": []},
        "agent": "",
        "residue": {"terms": [], "hooks": [], "servers": [], "old_key": ""},
        "done": False,
        "problems": problems,
    }


def row(install: dict) -> dict:
    """Every key on every row, whatever the project answers (plan 3.4). One
    rule for every reader (WR-release-tools-7): a read that fails --
    ``CutoverError``, ``OSError``, ``UnicodeDecodeError`` or
    ``JSONDecodeError`` -- leaves its key blank and names the row's
    problem."""
    project = Path(str(install.get("projectPath", "")))
    problems: list[str] = []
    answer = _blank_row(project, install, problems)
    failed: list[str] = []

    def reader(key: str, do) -> None:
        try:
            answer[key] = do()
        except (CutoverError, OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            failed.append(key)
            problems.append(
                exc.message if isinstance(exc, CutoverError) else f"{type(exc).__name__}: {exc}"
            )

    if not project.is_dir():
        problems.append(f"the project folder {project} is gone")
        return answer
    try:
        in_git = _is_repository(project)
    except CutoverError as exc:
        # _is_repository reads git too, so its failure is the row's problem
        # as any reader's is (WR-release-tools-C2-4).
        problems.append(exc.message)
        return answer
    if not in_git:
        problems.append(f"{project} is not a git repository")
        return answer

    reader("state", lambda: _state_detect(project))
    reader("branch", lambda: _branch(project))

    def state_md() -> int:
        page = project / ".factory" / "STATE.md"
        return page.stat().st_size if page.is_file() else 0

    reader("state_md_bytes", state_md)
    reader("uncommitted", lambda: len(_uncommitted(project)))
    reader("unpushed", lambda: _unpushed(project, answer["branch"]))

    def trees() -> dict:
        found = _worktrees(project)
        return {
            "clean": sum(1 for tree in found if not tree["dirty"]),
            "dirty": sum(1 for tree in found if tree["dirty"]),
            "names": [tree["name"] for tree in found],
        }

    reader("worktrees", trees)

    # The agent key in its own reader, the residue's other files in a second
    # one (WR-release-tools-C2-3): a file the residue reads that fails -- an
    # unreadable .mcp.json, say -- leaves the agent key measured, and done
    # stands on the agent's own read alone, never on a blank agent. The
    # settings document is read once and handed on (widen-release-tools-
    # r3-C1-1): a file that is no JSON object is named once, by the agent's
    # reader, and the residue reads on with an empty document.
    document_box: list[dict] = []

    def agent_of() -> str:
        document = _settings_object(project)
        document_box.append(document)
        return _agent_key(document)[0]

    def residue_of() -> dict:
        document = document_box[0] if document_box else {}
        residue = _residue(project, document)
        residue["old_key"] = _agent_key(document)[1]
        problems.extend(residue.pop("problems", []))
        return residue

    reader("agent", agent_of)
    reader("residue", residue_of)
    answer["done"] = "agent" not in failed and bool(
        _final(answer["version"]) and not answer["agent"].startswith("vsdd-factory:")
    )
    return answer


def plan(*, as_json: bool = False) -> int:
    """One row a project; nothing changes; exit 1 when a row has problems."""
    _path, record = installs_record()
    rows = [row(install) for install in record["plugins"][NAME]]
    if as_json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
    else:
        if not rows:
            print(f"no installs of {NAME} recorded")
        for entry in rows:
            print(
                f"{Path(entry['project']).name}: version {entry['version'] or '?'}"
                f" scope {entry['scope'] or '?'} state {entry['state'] or '?'}"
                f" branch {entry['branch'] or '-'}"
                f" STATE.md {entry['state_md_bytes']}B"
                f" uncommitted {entry['uncommitted']} unpushed {entry['unpushed']}"
                f" worktrees clean {entry['worktrees']['clean']}, dirty {entry['worktrees']['dirty']}"
                f" agent {entry['agent'] or '-'} done {entry['done']}"
            )
            residue = entry["residue"]
            noted = [
                f"old terms: {', '.join(residue['terms'])}" if residue["terms"] else "",
                f"hooks into .factory/: {len(residue['hooks'])}" if residue["hooks"] else "",
                f"bundled servers: {', '.join(residue['servers'])}" if residue["servers"] else "",
                f"the agent key names another tool: {residue['old_key']}" if residue.get("old_key") else "",
            ]
            for line in (line for line in noted if line):
                print(f"  {line}")
            for problem in entry["problems"]:
                print(f"  problem: {problem}")
    return 1 if any(entry["problems"] for entry in rows) else 0


# ---------------------------------------------------------------------- apply


def _settings_path(root: Path) -> Path:
    return root / ".claude" / SETTINGS_NAME


def _reply(state: str, project: Path, *, steps: list | None = None,
           blocked: list | None = None, residue: dict | None = None,
           next_command: str = "", problems: list[str] | None = None,
           ok: bool = True) -> dict:
    return {
        "ok": ok,
        "state": state,
        "project": str(project),
        "steps": steps or [],
        "blocked": blocked or [],
        "residue": residue or {},
        "next": next_command,
        "problems": problems or [],
    }


class CutoverReplyFailed(Exception):
    def __init__(self, problems: list[str]):
        super().__init__("; ".join(problems))
        self.problems = problems


def _run_child(argv: tuple[str, ...], project: Path, claude: str) -> None:
    """The child the update step runs, in the project; a failure is named.
    A binary that cannot be started, or that hangs, is the same failed reply
    as a refusal by the child, never an escape to the broad except
    (WR-release-tools-4)."""
    try:
        done = subprocess.run(
            [claude, *argv], cwd=str(project), capture_output=True, text=True, timeout=600,
            stdin=subprocess.DEVNULL,
        )
    except OSError as exc:
        raise CutoverReplyFailed(
            [f"{claude}: could not be run: {exc}", "pass --claude <path>"]
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise CutoverReplyFailed(
            [f"{claude} {' '.join(argv)} did not end within 600 s", "pass --claude <path>"]
        ) from exc
    if done.returncode != 0:
        raise CutoverReplyFailed(
            [f"{' '.join([claude, *argv])} failed: {(done.stderr or done.stdout).strip()}"]
        )


def _read_back(argv: tuple[str, ...], project: Path, record_path: Path) -> tuple[bool, list[str]]:
    """The record read back: True when the entry's version is final (retire:
    True when the tool is not installed any more)."""
    try:
        text = record_path.read_text(encoding="utf-8")
    except OSError:
        if argv[1] == "uninstall":
            return True, []  # no record at all: nothing of the tool is installed
        return False, [f"{record_path}: the record could not be read back"]
    try:
        record = json.loads(text)
    except json.JSONDecodeError as exc:
        return False, [f"{record_path}: the record could not be read back: {exc}"]
    rows = [row for row in record.get("plugins", {}).get(NAME, [])
            if _same_path(str(row.get("projectPath", "")), str(project))]
    if argv[1] == "uninstall":
        return not rows, ([] if not rows else [f"{record_path}: {NAME} is still installed"])
    if not rows:
        return False, [f"{record_path}: no entry for {project}"]
    if not _final(str(rows[0].get("version", ""))):
        return False, [f"{record_path}: no final version is recorded: {UPDATE_REMEDY}"]
    return True, []


def apply(install: dict, *, force: bool = False, retire: bool = False, claude: str = "claude") -> dict:
    """The mechanical part, one loop of steps; a kill at any gap is finished
    by running the same command again (plan 5.2). ``install`` is the row of
    the installs record; ``main`` does the picking (plan 3.4's interface,
    WR-release-tools-4)."""
    record_path, _record = installs_record()
    root = Path(str(install.get("projectPath", "")))

    if not root.is_dir():
        return _reply("failed", root, problems=[f"the project folder {root} is gone"], ok=False)
    if not _is_repository(root):
        return _reply("failed", root, problems=[f"{root} is not a git repository"], ok=False)

    done = _reply("", root)
    settings = _settings_path(root)
    try:
        # The proof of 5.3 first: the settings are read as an object before
        # anything is changed, so a file that is no JSON object fails the run
        # with nothing behind it -- no backup, no rewrite
        # (WR-release-tools-13).
        document = _settings_object(root)
    except CutoverError as exc:
        return _reply("failed", root, problems=[exc.message], ok=False)
    residue = _residue(root, document)
    agent_value, foreign = _agent_key(document)
    residue["old_key"] = foreign
    done["residue"] = {key: value for key, value in residue.items() if key != "agent"}

    if retire:
        return _retire(root, claude, record_path, done)

    version_final = _final(str(install.get("version", "")))
    if version_final and not agent_value.startswith("vsdd-factory:"):
        done["state"] = "already"
        done["next"] = SETUP_COMMAND
        return done

    dirt: list[str] = []
    try:
        uncommitted = _uncommitted(root)
    except CutoverError as exc:
        return _reply("failed", root, residue=done["residue"], problems=[exc.message], ok=False)
    if uncommitted:
        dirt.append(f"{len(uncommitted)} uncommitted change(s) on rc.25")
    try:
        trees = _worktrees(root)
    except CutoverError as exc:
        return _reply("failed", root, residue=done["residue"], problems=[exc.message], ok=False)
    dirty_trees = [tree["name"] for tree in trees if tree["dirty"]]
    if dirty_trees:
        dirt.append("story worktrees with uncommitted work: " + ", ".join(dirty_trees))
    if dirt and not force:
        done["state"] = "blocked"
        done["blocked"] = dirt
        done["problems"] = [BLOCKED_MESSAGE]
        done["ok"] = False
        return done

    steps: list[dict] = []

    def step(name: str, needed: bool, do) -> None:
        entry = {"name": name, "did": bool(needed)}
        if needed:
            do()
        steps.append(entry)

    def do_backup() -> None:
        backup = settings.parent / (SETTINGS_NAME + BACKUP_SUFFIX)
        if settings.is_file() and not backup.exists():
            shutil.copyfile(settings, backup)

    def do_settings() -> None:
        value = document.get("agent")
        if isinstance(value, str) and value.startswith("vsdd-factory:"):
            document.pop("agent")
            _atomic_write(settings, json.dumps(document, indent=2, ensure_ascii=False) + "\n")

    def do_update() -> None:
        _run_child(UPDATE_ARGV, root, claude)

    def do_read_back() -> None:
        ok, problems = _read_back(UPDATE_ARGV, root, record_path)
        if not ok:
            raise CutoverReplyFailed(problems)

    try:
        step("backup", settings.is_file(), do_backup)
        step("settings", settings.is_file(), do_settings)
        step("update", True, do_update)
        step("read-back", True, do_read_back)
    except CutoverReplyFailed as exc:
        done["steps"] = steps
        done["state"] = "failed"
        done["problems"] = exc.problems
        done["ok"] = False
        return done
    done["steps"] = steps
    done["state"] = "applied"
    done["next"] = SETUP_COMMAND
    done["ok"] = True
    return done


def _settings_document(root: Path) -> dict:
    """The project's settings file as an object, for the step context: a
    file that holds no JSON object is a named failure of the run, never a
    silent skip (5.3, plan 5.1). The one strict read is
    ``_settings_object``'s; the skin of the failure is the step's."""
    try:
        return _settings_object(root)
    except CutoverError as exc:
        raise CutoverReplyFailed([exc.message]) from exc


def _retire(root: Path, claude: str, record_path: Path, reply: dict) -> dict:
    """Uninstall, with the old keys out first and a backup standing: the
    steps RETIRE_STEPS of 5.2, each needed re-measured on the run, so a kill
    at any gap is finished by running the same command again
    (WR-release-tools-2)."""
    steps: list[dict] = []
    settings = _settings_path(root)
    backup = settings.parent / (SETTINGS_NAME + BACKUP_SUFFIX)

    def step(name: str, needed: bool, do) -> None:
        entry = {"name": name, "did": bool(needed)}
        if needed:
            do()
        steps.append(entry)

    def keys_present_now() -> bool:
        """The proof of 5.3 first: a settings file that is no JSON object is
        a named failure before anything is changed."""
        document = _settings_document(root) if settings.is_file() else {}
        return any(key in document for key in OLD_KEYS)

    def do_backup() -> None:
        if settings.is_file() and not backup.exists():
            shutil.copyfile(settings, backup)

    def do_keys() -> None:
        document = _settings_document(root)
        removed = False
        for key in OLD_KEYS:
            if key == "agent":
                value = document.get(key)
                if isinstance(value, str) and value.startswith("vsdd-factory:"):
                    document.pop(key)
                    removed = True
            elif key in document:
                document.pop(key)
                removed = True
        if removed:
            _atomic_write(settings, json.dumps(document, indent=2, ensure_ascii=False) + "\n")

    def installed_now() -> bool:
        try:
            record = json.loads(record_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return False
        rows = record.get("plugins", {}).get(NAME, []) if isinstance(record, dict) else []
        return any(
            _same_path(str(row.get("projectPath", "")), str(root))
            for row in rows if isinstance(row, dict)
        )

    def do_uninstall() -> None:
        _run_child(UNINSTALL_ARGV, root, claude)

    def do_read_back() -> None:
        ok, problems = _read_back(UNINSTALL_ARGV, root, record_path)
        if not ok:
            raise CutoverReplyFailed(problems)

    try:
        # The keys step comes before the uninstall: the settings are safe (a
        # backup beside them) before the record loses the entry, so no kill
        # leaves the record clean and the keys behind.
        keys_present = keys_present_now()
        installed = installed_now()
        step("backup", settings.is_file() and not backup.exists(), do_backup)
        step("keys", keys_present, do_keys)
        step("uninstall", installed, do_uninstall)
        step("read-back", installed, do_read_back)
    except CutoverReplyFailed as exc:
        return _reply("failed", root, steps=steps, problems=exc.problems, ok=False)
    reply["steps"] = steps
    reply["state"] = "retired" if any(entry["did"] for entry in steps) else "already"
    reply["ok"] = True
    return reply


# ----------------------------------------------------------------------- main


def _retire_finished(root: Path) -> bool:
    """Whether a path the record no longer lists has nothing of the old state
    left: its settings hold no old key, and no backup is waiting to be made
    (WR-release-tools-2). Only such a path may answer already without the
    record's name."""
    settings = _settings_path(root)
    backup = settings.parent / (SETTINGS_NAME + BACKUP_SUFFIX)
    if settings.is_file() and not backup.exists():
        return False
    try:
        document = _settings_object(root)
    except CutoverError:
        return False
    return not any(key in document for key in OLD_KEYS)


def main(argv: list[str] | None = None) -> int:
    """One command; a JSON reply for apply, lines or JSON for plan; never
    raises. ``main`` picks the install; ``apply`` takes the row (plan 3.4)."""
    args: argparse.Namespace | None = None
    try:
        parser = argparse.ArgumentParser(
            prog="cutover.py", description=__doc__.splitlines()[0]
        )
        part = parser.add_subparsers(dest="command", required=True)
        plan_parser = part.add_parser("plan")
        plan_parser.add_argument("--json", dest="as_json", action="store_true")
        apply_parser = part.add_parser("apply")
        apply_parser.add_argument("project")
        apply_parser.add_argument("--force", action="store_true")
        apply_parser.add_argument("--retire", action="store_true")
        apply_parser.add_argument("--claude", default="claude")
        args = parser.parse_args(list(sys.argv[1:] if argv is None else argv))
        if args.command == "plan":
            return plan(as_json=args.as_json)
        if len(sys.argv[1:] if argv is None else argv) < 2:
            print(USAGE, file=sys.stderr)
            return 2
        _record_path, record = installs_record()
        try:
            install = _pick(record, args.project)
        except CutoverError as exc:
            typed = Path(args.project)
            if (args.retire and typed.is_dir() and _is_repository(typed)
                    and _retire_finished(typed)):
                # Retire past the uninstall: the record no longer names the
                # project. _retire_finished refuses a settings file that
                # stands without its backup, and a project with no settings
                # file answers already from the installs record, which no
                # longer lists it: the four steps, each did:false, and the
                # residue (WR-release-tools-2, the reply's shape
                # WR-release-tools-C2-2).
                document = _settings_object(typed)
                residue = _residue(typed, document)
                _value, foreign = _agent_key(document)
                residue["old_key"] = foreign
                result = _reply(
                    "already", typed,
                    steps=[{"name": name, "did": False} for name in RETIRE_STEPS],
                    residue=residue,
                )
                print(json.dumps(result, ensure_ascii=False))
                return 0
            remedy = [exc.message]
            if args.retire:
                # A path or name the record does not carry: after a finished
                # retire the record lists nothing, so the remedy names the
                # path form alone (WR-release-tools-C2-2).
                remedy.append(
                    "after a finished retire the record lists nothing:"
                    " give the project's absolute path"
                )
            result = _reply("refused", typed, problems=remedy, ok=False)
            print(json.dumps(result, ensure_ascii=False))
            return 2
        result = apply(
            install, force=args.force, retire=args.retire, claude=args.claude,
        )
    except SystemExit as exc:  # argparse's misuse: the usage line, exit 2
        code = exc.code if isinstance(exc.code, int) else 2
        if code:
            print(USAGE, file=sys.stderr)
        return code
    except CutoverError as exc:
        result = _reply("refused", Path(getattr(args, "project", "") or "."),
                        problems=[exc.message], ok=False)
        print(json.dumps(result, ensure_ascii=False))
        return exc.code
    except Exception as exc:  # one broad except a tool, in main (plan 5.1)
        # The failed reply's eight keys on this path too, at exit 1: an
        # unexpected failure is 'failed', not a bare refusal
        # (WR-release-tools-4).
        result = _reply("failed", Path(getattr(args, "project", "") or "."),
                        problems=[f"{type(exc).__name__}: {exc}"], ok=False)
        print(json.dumps(result, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
