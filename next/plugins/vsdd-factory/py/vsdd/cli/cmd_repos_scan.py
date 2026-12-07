"""The ``vsdd repos scan`` command (plan widen/wave-5 hub-run.md 3.3;
RESOLUTIONS-hub.md T3).

The person's listing before ``init --hub``: every directory to depth 3
under the start that holds a ``.git`` directory and that git, held to the
folder's own directory, reads as a repository (ORCH-777) — and the start
when it holds one and a manifest. It enters no repository found and no
``node_modules`` or dot directory, and stops at 2,000 directories, saying
so. ``--list`` prints one line a repository, the ``--member`` word as
typed; ``--count`` the number. A list or a count that found repositories
exits 2 — the report asks the person to confirm it; none found exits 0.

The reply ``{ok, error, root, repos, unread}`` is the plain form's: each
repository ``{name, path, url, manifests, depends_on}``, ``name`` the base
name in lower case (``""`` outside ``NAME_RE``), ``url`` through the reader
``init`` reads with (D1's, not a second one), ``manifests`` the manifest
files it holds, ``depends_on`` the member repositories its manifests name.
Faults of the walk stand in ``unread``: ``{path, why}``.
"""

from __future__ import annotations

from pathlib import Path

from ..cli.dispatch import Command, Refuse, Reply

_SUMMARY = "list the repositories the project root holds, as the --hub members they could be"

_START_MAX = 2_000  # the walk's stop: directories visited, not found (T3)
_DEPTH = 3
_CAP = 1_000_000  # a manifest over this is named in unread and never parsed
_MANIFESTS = ("Cargo.toml", "package.json", "pyproject.toml", "go.mod")


def _configure(parser) -> None:
    parser.add_argument("--list", action="store_true",
                        help="one line a repository, the --member word as typed")
    parser.add_argument("--count", action="store_true", help="the number of repositories")


def _run(inv, args) -> Reply:
    reply = scan(inv)
    listed = bool(getattr(args, "list", False)) or bool(getattr(args, "count", False))
    if listed and reply["repos"]:
        # The report asks the person to confirm it (T3: both forms, exit 2;
        # none found: exit 0). The message is the report; the plain form's
        # JSON carries the object.
        raise Refuse(_text_of(reply, args))
    if listed and not reply["repos"]:
        reply = {**reply, "error": ""}
        text = "0" if getattr(args, "count", False) else ""
        return Reply(ok=True, data={"error": "", "root": reply["root"], "repos": [],
                                    "unread": reply["unread"]},
                     text=text or None)
    return Reply.of({**reply, "ok": True}, 0)


# ------------------------------------------------------------------ the walk ---


def scan(inv) -> dict:
    """The one path to a scan: the walk, the manifests, the edges (T3).
    Never raises for what it reads: a fault is one line of ``unread``.
    A listed repository is what git, held to the folder's own directory,
    reads as one — a ``.git`` directory that is no repository (an emptied
    one, an init another process is still making) is never answered by the
    repository around the folder, and is not listed (ORCH-777)."""
    from .. import hub as vh
    from ..state.cmd_init import _member_url
    from ..state.hub import member_is_repository

    start = Path(inv.start).resolve()
    unread: list[dict] = []
    seen_repos: dict[str, dict] = {}
    visited = 0
    stop = False
    for directory, depth in _walk(start, unread):
        del depth  # the walk bounds itself; the consumer only counts
        visited += 1
        if visited > _START_MAX:
            stop = True
            break
        holds_git = (directory / ".git").is_dir() and member_is_repository(
            start, directory
        )
        at_start = directory == start
        manifests = _manifests_of(directory, unread)
        if at_start:
            if not (holds_git and manifests):
                continue
        elif not holds_git:
            continue
        name = _name_of(directory, vh)
        row = {
            "name": name,
            "path": _display(start, directory),
            "url": _url_of(start, directory, name, _member_url, unread),
            "manifests": manifests,
            "depends_on": [],
            "_abs": str(directory),
        }
        seen_repos[row["path"]] = row
    if stop:
        unread.append({"path": _display(start, start),
                       "why": f"the walk stopped at {_START_MAX} directories"})
    rows = [seen_repos[key] for key in sorted(seen_repos)]
    _edges(rows, unread)
    return {
        "ok": True,
        "error": "",
        "root": str(start),
        "repos": rows,
        "unread": unread,
    }


def _walk(start, unread):
    """The directories of the walk, shallower first (T3): the start, then to
    depth 3 under it. A repository found is listed but not entered: its
    children are walked no further. Neither ``node_modules`` nor a dot
    directory is entered; a link out of the tree is not followed and named
    in ``unread`` — the tree is the scanned start."""
    agenda = [(start, 0)]
    while agenda:
        directory, depth = agenda.pop(0)
        entered_git = depth and (directory / ".git").is_dir()
        yield directory, depth
        if entered_git or depth >= _DEPTH:
            continue  # a repository found is not entered
        try:
            children = sorted(directory.iterdir())
        except OSError as exc:
            unread.append({"path": _display(start, directory),
                           "why": f"cannot be read: {exc}"})
            continue
        for child in children:
            if child.is_symlink():
                try:
                    child.resolve().relative_to(start)
                except (ValueError, OSError):
                    unread.append({"path": _display(start, child),
                                   "why": "a link out of the tree: not followed"})
                continue  # a link is never followed, in or out of the tree
            if not child.is_dir():
                continue
            name = child.name
            if name.startswith(".") or name == "node_modules":
                continue
            agenda.append((child, depth + 1))


def _manifests_of(directory, unread) -> list[str]:
    found = []
    for name in _MANIFESTS:
        path = directory / name
        if not path.is_file():
            continue
        found.append(name)
        _over_cap(path, unread)
    return found


def _over_cap(path, unread) -> bool:
    """Whether the manifest is over the 1 MB cap: named in ``unread`` and,
    for the edges, never parsed (the cap is the walk's defence)."""
    try:
        if path.stat().st_size > _CAP:
            unread.append({"path": str(path), "why": "the manifest is over 1 MB"})
            return True
    except OSError as exc:
        unread.append({"path": str(path), "why": f"cannot be read: {exc}"})
        return True
    return False


def _name_of(directory, vh):
    name = directory.name.lower()
    try:
        vh.check_name(name)
    except Exception:
        return ""
    return name


def _url_of(root, directory, name, reader, unread) -> str:
    """D1's reader, named: ``cmd_init._member_url`` — the tracked remote's
    url, else the one remote's, every call held to the folder's own
    repository (ORCH-777). Its refusal (no remote) is not the scan's:
    the listing says ``no remote`` (T3)."""
    if not name:
        return ""
    try:
        return reader(root, directory, name)
    except Exception:
        return ""


def _edges(rows, unread) -> None:
    """An edge: one repository's manifest names another's package name
    (T3's grammar). All else gives none, and the person confirms the list."""
    packages: dict[str, str] = {}  # package name -> the repo path that owns it
    for row in rows:
        own, referenced = _package_names(row["_abs"], row, unread)
        row["_packages"] = referenced
        for one in own:
            packages.setdefault(one, row["path"])
    for row in rows:
        row["depends_on"] = sorted({
            packages[name] for name in row.pop("_packages")
            if name in packages and packages[name] != row["path"]
        })
        del row["_abs"]


def _package_names(path: str, row: dict, unread):
    import json
    import re
    import tomllib

    names: set = set()
    own: set = set()
    for manifest in row["manifests"]:
        full = f"{path}/{manifest}"
        try:
            if Path(full).stat().st_size > _CAP:
                continue  # over the cap: named in unread by the walk, never parsed
        except OSError:
            pass  # the read below answers its own fault
        try:
            with open(full, encoding="utf-8") as handle:
                text = handle.read()
        except (OSError, UnicodeDecodeError) as exc:
            unread.append({"path": full, "why": f"the manifest cannot be read: {exc}"})
            continue
        try:
            if manifest == "package.json":
                data = json.loads(text)
                own.add(str(data.get("name", "")))
                for key in ("dependencies", "devDependencies", "peerDependencies"):
                    value = data.get(key)
                    if isinstance(value, dict):
                        names |= {str(one) for one in value}
            elif manifest == "Cargo.toml":
                data = tomllib.loads(text)
                if isinstance(data.get("package"), dict):
                    own.add(str(data["package"].get("name", "")))
                for section in ("dependencies", "dev-dependencies", "build-dependencies"):
                    value = data.get(section)
                    if isinstance(value, dict):
                        names |= {str(one) for one in value}
            elif manifest == "pyproject.toml":
                data = tomllib.loads(text)
                project = data.get("project") or {}
                if isinstance(project.get("name"), str):
                    own.add(project["name"])
                for one in (project.get("dependencies") or []):
                    if isinstance(one, str):
                        names.add(re.split(r"[<>=!\[;\s]", one, maxsplit=1)[0].strip())
            elif manifest == "go.mod":
                in_require = False
                for line in text.splitlines():
                    line = line.strip()
                    if line.startswith("module "):
                        own.add(line.split(None, 1)[1].strip())
                    elif line.startswith("require ("):
                        in_require = True
                    elif line.startswith(")"):
                        in_require = False
                    elif line.startswith("require ") and not in_require:
                        # the single-line form: require example.com/mod v1.2.3
                        parts = line.split()
                        if len(parts) >= 2:
                            names.add(parts[1])
                    elif in_require and line and not line.startswith("//"):
                        names.add(line.split()[0])
        except Exception as exc:  # a manifest that does not parse: in unread
            unread.append({"path": full, "why": f"the manifest does not parse: {exc}"})
    return {one for one in own if one}, {one for one in names if one}


def _display(start, directory) -> str:
    try:
        return str(Path(directory).relative_to(Path(start)))
    except ValueError:
        return str(directory)


def _text_of(reply: dict, args) -> str:
    if getattr(args, "count", False):
        return str(len(reply["repos"]))
    lines = []
    for row in reply["repos"]:
        name = row["name"]
        if not name:
            lines.append(f"# {row['path']}: give it a name")
            continue
        member = f"{name}={row['path']}"
        url = row["url"] or "no remote"
        lines.append(f"'{member}'  {url}")
    return "\n".join(lines)


COMMANDS = (
    Command(
        words=("repos", "scan"),
        summary=_SUMMARY,
        run=_run,
        configure=_configure,
        needs="none",
    ),
)
