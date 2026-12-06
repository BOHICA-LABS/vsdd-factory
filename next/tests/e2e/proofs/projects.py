"""The recipes: the project a proof runs on (plan 3.4; RD 3.2).

A recipe is the directory ``tests/e2e/fixtures/<name>/`` holding
``recipe.toml`` beside its sources, each named ``<name>.txt`` (D6: shapes
with no factory state are built without ``load``, which runs ``init``; the
sources are data the harness's static checks never import). ``empty`` has
no directory: its build is here.

A recipe holds the keys ``base`` (``"sample"``, another recipe's name, or
``""``), ``remove`` (paths taken away before ``[files]``), ``remote``
(``true``: the bare origin of the run and the ``gh`` double seeded on it),
``[files]`` (destination = source, laid into the checkout, then one
commit), ``[state]`` (destination = source, one parentless commit of
``factory-artifacts`` mounted at ``.factory`` by ``git worktree add``) and,
in ``hub`` alone, ``[[member]]`` rows (``name``, ``base``, ``remove``,
``[member.files]``, built at ``repos/<name>`` from the member's own bare
repository under ``<run>/remotes/``).

Every refusal is made before anything is created: an unknown key, a
destination that is absolute, holds ``..`` or lies under ``.git`` or
``.factory``, and a source that is no file are :class:`Refused` (exit 2);
a build step that fails is :class:`Failed` (exit 1, the directory left).
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import tomllib
from pathlib import Path

from tests.e2e.fixtures.load import REFUSED_CHARACTERS, REMOTE_ADDRESS

E2E = Path(__file__).resolve().parent.parent          # next/tests/e2e
FIXTURES = E2E / "fixtures"
NEXT = E2E.parent                                      # next/

#: The recipe name to its directory; ``empty`` ships no directory (RD 3.2).
RECIPES = {
    "empty": None,
    "brownfield": FIXTURES / "brownfield",
    "no-tests": FIXTURES / "no-tests",
    "legacy-tally": FIXTURES / "legacy-tally",
    "hub": FIXTURES / "hub",
}

SAMPLE_NAME = "sample"
HUB_NAME = "hub"


class Refused(Exception):
    """A recipe or directory the build refuses (exit 2, nothing made)."""


class Failed(Exception):
    """A build step that failed (exit 1, the directory left). ``code``
    carries the failing step's return code where one is known (WR-C1-2)."""

    def __init__(self, step: str, reason: str, code: int | None = None):
        super().__init__(f"{step}: {reason}")
        self.step = step
        self.reason = reason
        self.code = code


# --------------------------------------------------------------------------
# Refusals, made before anything is created


def directory_problem(path: Path) -> str | None:
    """What makes ``path`` unusable as a recipe's project, or ``None``. The
    same grammar the loader's command answers exit 2 with (the tie of 4.2):
    a character the caller's grammar refuses, a directory that holds files
    already, and a path inside a git work tree."""
    path = Path(path)
    text = str(path)
    found = REFUSED_CHARACTERS.search(text)
    if found:
        return (
            f"the directory path holds a character the caller's grammar refuses "
            f"({found.group()!r}): {text}"
        )
    if path.exists() and any(path.iterdir()):
        return f"the directory is not empty: {text}"
    if _inside_git_work_tree(path):
        return f"the directory lies inside a git work tree: {text}"
    return None


def _inside_git_work_tree(target: Path) -> bool:
    probe = Path(target).expanduser().resolve()
    for _ in range(128):
        if (probe / ".git").exists():
            return True
        if probe == probe.parent:
            break
        probe = probe.parent
    return False


def check_destination(destination: str, where: str) -> None:
    if not destination:
        raise Refused(f"{where}: an empty destination")
    candidate = Path(destination)
    if candidate.is_absolute():
        raise Refused(f"{where}: the destination {destination!r} is absolute")
    if ".." in candidate.parts:
        raise Refused(f"{where}: the destination {destination!r} holds '..'")
    for forbidden in (".git", ".factory"):
        if forbidden in candidate.parts:
            raise Refused(f"{where}: the destination {destination!r} lies under {forbidden}")


def _read_recipe(name: str, seen: tuple[str, ...] = ()) -> dict:
    """One recipe, validated: no file of the recipe's is read into a
    project before every refusal has passed."""
    if name not in RECIPES:
        raise Refused(f"unknown recipe: {name}")
    if name in seen:
        raise Refused(f"the recipe base chains into itself: {name}")
    directory = RECIPES[name]
    if directory is None:
        return {"name": name, "base": "", "remove": [], "files": {}, "state": {},
                "members": (), "remote": False, "dir": None}
    path = directory / "recipe.toml"
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise Refused(f"{name}: the recipe holds no recipe.toml") from exc
    except tomllib.TOMLDecodeError as exc:
        raise Refused(f"{name}: recipe.toml is not TOML: {exc}") from exc
    unknown = set(data) - {"base", "remove", "remote", "files", "state", "member"}
    if unknown:
        raise Refused(f"{name}: unknown key {sorted(unknown)[0]!r}")
    where = f"recipe {name}"
    spec = {
        "name": name,
        "dir": directory,
        "base": str(data.get("base", SAMPLE_NAME)),
        "remove": _sources_of(data.get("remove", []), where, listing=True),
        "files": _map_of(data.get("files", {}), where),
        "state": _map_of(data.get("state", {}), f"{where} [state]"),
        "remote": bool(data.get("remote", False)),
        "members": (),
    }
    if spec["base"] and spec["base"] != SAMPLE_NAME and spec["base"] not in RECIPES:
        raise Refused(f"{where}: unknown base {spec['base']!r}")
    members = data.get("member", [])
    if not isinstance(members, list):
        raise Refused(f"{where}: [[member]] rows")
    specs = []
    for index, member in enumerate(members):
        member_where = f"{where} member {index}"
        if not isinstance(member, dict):
            raise Refused(f"{member_where}: a table")
        unknown = set(member) - {"name", "base", "remove", "files"}
        if unknown:
            raise Refused(f"{member_where}: unknown key {sorted(unknown)[0]!r}")
        member_name = str(member.get("name", ""))
        if not member_name or member_name != "".join(
            part for part in member_name if part.isalnum() or part in "-_"
        ):
            raise Refused(f"{member_where}: a member names itself plainly")
        member_base = str(member.get("base", SAMPLE_NAME))
        if member_base != SAMPLE_NAME and member_base not in RECIPES:
            raise Refused(f"{member_where}: unknown base {member_base!r}")
        specs.append({
            "name": member_name,
            "base": member_base,
            "remove": _sources_of(member.get("remove", []), member_where, listing=True),
            "files": _map_of(member.get("files", {}), f"{member_where} [files]"),
        })
    spec["members"] = tuple(specs)
    return spec


def _map_of(table, where: str) -> dict:
    if not isinstance(table, dict):
        raise Refused(f"{where}: a table of destination = source")
    out = {}
    for destination, source in table.items():
        check_destination(str(destination), where)
        if not isinstance(source, str):
            raise Refused(f"{where}: the source of {destination!r} is a name")
        out[str(destination)] = source
    return out


def _sources_of(value, where: str, listing: bool = False) -> list:
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise Refused(f"{where}: a list of paths")
    return list(value)


def _check_source(directory: Path | None, source: str, where: str) -> Path:
    path = (directory / source) if directory else Path(source)
    if not path.is_file():
        raise Refused(f"{where}: the source {source!r} is no file")
    return path


def commit_source(recipe: str, stem: str, where: str) -> Path:
    """The file a ``commit`` row lays: the recipe's ``<stem>.txt`` beside its
    ``recipe.toml`` (D6; WR-1: the row's source is the bare stem, the file
    carries ``.txt``). A source that is no file is a :class:`Refused`."""
    directory = RECIPES.get(recipe)
    if directory is None:
        raise Refused(f"{where}: the recipe {recipe!r} holds no sources")
    path = directory / f"{stem}.txt"
    if not path.is_file():
        raise Refused(f"{where}: the source {stem!r} is no file "
                      f"({path} does not stand)")
    return path


def _validate(spec: dict, seen: tuple[str, ...] = ()) -> None:
    where = f"recipe {spec['name']}"
    base_chain = seen + (spec["name"],)
    if spec["base"] and spec["base"] != SAMPLE_NAME:
        _validate(_read_recipe(spec["base"], base_chain), base_chain)
    for removed in spec["remove"]:
        check_destination(removed, f"{where} remove")
    directory = spec["dir"]
    for destination, source in spec["files"].items():
        _check_source(directory, source, f"{where} [files] {destination}")
    for destination, source in spec["state"].items():
        _check_source(directory, source, f"{where} [state] {destination}")
    for member in spec["members"]:
        member_chain = base_chain
        if member["base"] and member["base"] != SAMPLE_NAME:
            _validate(_read_recipe(member["base"], member_chain), member_chain)
        for destination, source in member["files"].items():
            _check_source(directory, source, f"member {member['name']} [files] {destination}")


# --------------------------------------------------------------------------
# The build


def add_remote(tree: Path, bare: Path, address: str, branch: str) -> None:
    """The remote form (as the loader's own step leaves it): a bare
    repository made at ``bare`` -- it did not exist -- addressed ``address``
    through ``url.<bare>.insteadOf``, remote ``origin``, ``branch`` pushed
    with its upstream."""
    tree, bare = Path(tree), Path(bare)
    done = subprocess.run(
        ["git", "init", "--bare", "-b", branch, str(bare)], capture_output=True, text=True
    )
    if done.returncode != 0:
        raise Failed("remote", f"git init --bare failed: {done.stderr.strip()}")
    for argv in (
        ("config", f"url.{bare}.insteadOf", address),
        ("remote", "add", "origin", address),
        ("push", "-u", "origin", branch),
    ):
        done = subprocess.run(["git", *argv], cwd=tree, capture_output=True, text=True)
        if done.returncode != 0:
            raise Failed("remote", f"git {argv[0]} failed: {done.stderr.strip()}")


def build(recipe: str, run_dir) -> dict:
    """Build one recipe's project at ``<run>/project`` and return the
    summary of 3.4."""
    if recipe not in RECIPES:
        raise Refused(f"unknown recipe: {recipe}")
    run_dir = Path(run_dir)
    project = run_dir / "project"
    problem = directory_problem(project)
    if problem:
        raise Refused(problem)
    spec = _read_recipe(recipe)
    _validate(spec)
    run_dir.mkdir(parents=True, exist_ok=True)
    try:
        if recipe == "empty":
            project.mkdir(parents=True)
            _fresh_repository(project)
            _lay_files(E2E / "briefs", project, {"notes/tally.md": "tally.md"})
            _commit(project, "Add the brief's notes")
        else:
            _lay_recipe(spec, project)
            for member in spec["members"]:
                _build_member(run_dir, project, member)
        base = heads_of(project)
        remote = ""
        bare = run_dir / "origin.git"
        if spec["remote"]:
            add_remote(project, bare, REMOTE_ADDRESS, "main")
            remote = REMOTE_ADDRESS
        double = run_dir / "gh-double"
        from tests.doubles.gh import control

        control.seed(double, "" if not spec["remote"] else bare)
        summary = {
            "recipe": recipe,
            "directory": str(project),
            "slug": _slug(project),
            "remote": remote,
            "double": str(double),
            "members": [
                {"name": member["name"],
                 "path": str(project / "repos" / member["name"]),
                 "remote": f"{run_dir / 'remotes' / (member['name'] + '.git')}"}
                for member in spec["members"]
            ],
            "base": base,
        }
        return summary
    except Refused:
        raise
    except Failed:
        raise
    except Exception as exc:  # a step that failed for its own reason
        raise Failed("build", f"{type(exc).__name__}: {exc}") from exc


def _lay_recipe(spec: dict, project: Path) -> None:
    base = spec["base"]
    if base == "":
        _fresh_repository(project)
    elif base == SAMPLE_NAME:
        _make_sample(project)
    else:
        _lay_recipe(_read_recipe(base), project)
    _apply_layer(spec, project)


def _apply_layer(spec: dict, project: Path) -> None:
    """One layer's remove, files and state, then its commit."""
    for removed in spec["remove"]:
        victim = project / removed
        if victim.is_dir():
            shutil.rmtree(victim)
        elif victim.exists():
            victim.unlink()
    _lay_files(spec["dir"], project, spec["files"])
    if spec["state"]:
        _lay_state(spec["dir"], project, spec["state"])
    _commit(project, f"Add the {spec['name']}'s files")


def _make_sample(project: Path) -> None:
    done = subprocess.run(
        ["sh", str(E2E / "make_sample_repo.sh"), "-n", str(project)],
        capture_output=True, text=True,
    )
    if done.returncode != 0:
        raise Failed("make_sample_repo", done.stderr.strip() or f"exit {done.returncode}")


def _fresh_repository(project: Path) -> None:
    """``git init -b main`` with the sample script's identity and its
    ``commit.gpgsign false``."""
    done = subprocess.run(["git", "init", "-q", "-b", "main", str(project)],
                          capture_output=True, text=True)
    if done.returncode != 0:
        raise Failed("init", done.stderr.strip())
    git(project, "config", "user.name", "vsdd-factory e2e")
    git(project, "config", "user.email", "e2e@example.invalid")
    git(project, "config", "commit.gpgsign", "false")


def _lay_files(directory: Path | None, project: Path, files: dict) -> None:
    for destination, source in files.items():
        source_path = _check_source(directory, source, f"[files] {destination}")
        target = project / destination
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source_path, target)


def _lay_state(directory: Path, project: Path, state: dict) -> None:
    """One parentless commit of ``factory-artifacts``, mounted at
    ``.factory`` by ``git worktree add`` (the importer fixtures' plumbing).
    The scratch index is staged under a temporary directory of its own, not
    beside the project (WR-24: the run directory keeps only what 5.3
    lists)."""
    if (project / ".factory").exists():
        raise Failed("state", ".factory exists already")
    temp = Path(tempfile.mkdtemp(prefix="proof-drivers-state-"))
    try:
        index_env = {**os.environ, "GIT_INDEX_FILE": str(temp / "index")}

        def run_git(*args, **kw):
            return git(project, *args, **kw)

        run_git("read-tree", "--empty", env=index_env)
        for destination, source in state.items():
            source_path = _check_source(directory, source, f"[state] {destination}")
            blob = subprocess.run(
                ["git", "hash-object", "-w", "--stdin", "--path", str(source_path)],
                cwd=project, input=source_path.read_bytes(), capture_output=True,
            )
            if blob.returncode != 0:
                raise Failed("state", blob.stderr.decode(errors="replace").strip())
            sha = blob.stdout.decode().strip()
            run_git("update-index", "--add", "--cacheinfo",
                    f"100644,{sha},{destination}", env=index_env)
        tree = run_git("write-tree", env=index_env).strip()
        commit = git(project, "commit-tree", tree, "--no-gpg-sign", "-m",
                     "Add the state of the pre-1.0 project").strip()
        git(project, "update-ref", "refs/heads/factory-artifacts", commit, "")
        git(project, "worktree", "add", "--quiet", str(project / ".factory"),
            "factory-artifacts")
    finally:
        # our own mkdtemp path, also on a failed step (WR-24; a deletion
        # 5.3's sentence gains with this round)
        shutil.rmtree(temp, ignore_errors=True)


def _build_member(run_dir: Path, project: Path, member: dict) -> None:
    name = member["name"]
    # The member is built in a scratch tree of its own (WR-24: nothing a
    # 5.3 does not list is left in the run directory) and pushed from
    # there; the scratch tree is removed also on a failed step.
    staging = Path(tempfile.mkdtemp(prefix=f"proof-drivers-member-{name}-"))
    try:
        if member["base"] == SAMPLE_NAME:
            _make_sample(staging)
        else:
            _lay_recipe(_read_recipe(member["base"]), staging)
        _apply_layer({"dir": RECIPES[HUB_NAME], "name": name, "base": "",
                      "remove": member["remove"], "files": member["files"],
                      "state": {}, "remote": False, "members": ()}, staging)
        bare = run_dir / "remotes" / f"{name}.git"
        done = subprocess.run(["git", "init", "--bare", "-q", "-b", "main",
                               str(bare)], capture_output=True, text=True)
        if done.returncode != 0:
            raise Failed("member", done.stderr.strip())
        git(staging, "push", "-q", str(bare), "main")
    finally:
        shutil.rmtree(staging, ignore_errors=True)  # our own mkdtemp path
    target = project / "repos" / name
    target.parent.mkdir(parents=True, exist_ok=True)
    git(project, "clone", "-q", str(bare), str(target))
    git(target, "config", "user.name", "vsdd-factory e2e")
    git(target, "config", "user.email", "e2e@example.invalid")
    git(target, "config", "commit.gpgsign", "false")
    exclude = project / ".git" / "info" / "exclude"
    exclude.parent.mkdir(parents=True, exist_ok=True)
    lines = exclude.read_text(encoding="utf-8") if exclude.exists() else ""
    if "repos/" not in lines:
        with open(exclude, "a", encoding="utf-8") as handle:
            handle.write(("" if lines.endswith("\n") or not lines else "\n") + "repos/\n")


def _commit(project: Path, message: str) -> None:
    git(project, "add", "-A")
    if not git(project, "status", "--porcelain").strip():
        return  # a layer that changes nothing commits nothing
    done = subprocess.run(
        ["git", "commit", "-q", "-m", message], cwd=project, capture_output=True, text=True
    )
    if done.returncode != 0:
        raise Failed("commit", done.stderr.strip())


def git(tree: Path, *args: str, env: dict | None = None,
        stdin: int | None = None) -> str:
    """One git call. ``env``, when given, is the WHOLE environment of the
    call (WR-22: the commit act passes the driver's cleaned environment, so
    no ``VSDD_*`` or ``CLAUDE*`` variable reaches a hook); ``stdin``, when
    given, is the call's standard input (the commit act closes it)."""
    merged = dict(os.environ) if env is None else dict(env)
    done = subprocess.run(["git", *args], cwd=tree, capture_output=True, text=True,
                          env=merged, stdin=stdin)
    if done.returncode != 0:
        raise Failed("git", f"git {' '.join(args)} failed: {done.stderr.strip()}",
                     code=done.returncode)
    return done.stdout


def heads_of(project: Path) -> dict:
    done = subprocess.run(
        ["git", "for-each-ref", "refs/heads", "refs/tags",
         "--format=%(refname) %(objectname)"],
        cwd=project, capture_output=True, text=True,
    )
    heads = {}
    if done.returncode == 0:
        for line in done.stdout.splitlines():
            ref, _, sha = line.partition(" ")
            heads[ref.removeprefix("refs/")] = sha
    return heads


def _slug(project: Path) -> str:
    from tests.e2e.probe import project_slug

    return project_slug(Path(project))
