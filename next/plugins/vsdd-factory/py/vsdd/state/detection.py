"""The values ``vsdd init`` detects, and the rendered ``factory.toml``
(state-core.md, decision 4; init-detect plan 3.2).

At slice depth init writes every key of every fixed section: the detected
values where detection has an answer, the loader's strict defaults elsewhere.
The defaults come from ``vsdd.config.SPECS`` — decision 5 makes it the one key
list, so this module states no key or default a second time. Commands stay
empty and are listed in ``undetected`` — the survey fills them from an
approved toolchain file, never by guessing. ``delivery.protected_paths`` is
left out of the file: the loader computes it from ``[release]`` (the AU-T2-15
fix), and a written copy would freeze it at init time.

Since the widening's ``init-detect`` unit: the ``[commands]`` keys the key
table marks "detected" get a candidate from the build files, each candidate
runs once (:func:`run_trials`, D1) and a command whose trial started is
written into the file; ``detect_and_render`` ties it together and reports the
four checks through :func:`check_fields`.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import signal
import tempfile
import time
import tomllib
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

from ..config import SPECS
from ..state.gitrun import GitError, git

__all__ = []

_RELEASE_BRANCHES = ("main", "master")
_INTEGRATION_BRANCHES = ("develop",)


def _branch_exists(root: Path, branch: str) -> bool:
    """GitError passes: a repository whose git fails is an error, never a
    branch that is absent (WB-init-detect-1)."""
    return bool(git(root, "show-ref", "--verify", f"refs/heads/{branch}", check=False).strip())


def _current_branch(root: Path) -> str:
    """The checked-out branch; an empty answer (a detached head) is ``main``.
    GitError passes (WB-init-detect-1)."""
    return git(root, "symbolic-ref", "--short", "HEAD", check=False).strip() or "main"


def _languages(root: Path) -> list[str]:
    languages: list[str] = []
    markers = (
        ("pyproject.toml", "python"),
        ("requirements.txt", "python"),
        ("Cargo.toml", "rust"),
        ("go.mod", "go"),
        ("package.json", "typescript"),
    )
    for marker, language in markers:
        if (root / marker).is_file() and language not in languages:
            languages.append(language)
    return languages


#: The one home of the repository's root configuration file names
#: (ORCH-478): the files detection classes as ``repo_config``, and the
#: non-dotted names among them the plan gate's classifier reads as root
#: tool configurations beside its dot rule (``gates.planlib._is_root_config``).
REPO_CONFIG_NAMES = (".gitignore", ".editorconfig", ".flake8", "rustfmt.toml", "clippy.toml")


def _paths(root: Path) -> dict[str, list[str]]:
    paths: dict[str, list[str]] = {name: [] for name in (
        "tests", "harness", "ci", "repo_config", "manifests", "docs", "source"
    )}
    if (root / "tests").is_dir() or (root / "test").is_dir():
        paths["tests"].append("tests/**")
    for harness_dir in ("fuzz", "benches", "proofs"):
        if (root / harness_dir).is_dir():
            paths["harness"].append(f"{harness_dir}/**")
    if (root / ".github").is_dir():
        paths["ci"].append(".github/**")
    paths["repo_config"] = [name for name in REPO_CONFIG_NAMES if (root / name).is_file()]
    manifests = (
        "package.json", "package-lock.json", "Cargo.toml", "Cargo.lock",
        "pyproject.toml", "uv.lock", "poetry.lock", "go.mod", "go.sum",
    )
    paths["manifests"] = [name for name in manifests if (root / name).is_file()]
    if (root / "docs").is_dir():
        paths["docs"].append("docs/**")
    # Detection always puts README.md and CLAUDE.md in paths.docs (VSA-17).
    paths["docs"].extend(["README.md", "CLAUDE.md"])
    if (root / "src").is_dir():
        paths["source"].append("src/**")
    else:
        paths["source"].append("**")
    return paths


def _has_ci(root: Path) -> bool:
    return (
        (root / ".github" / "workflows").is_dir()
        or (root / ".gitlab-ci.yml").is_file()
        or (root / "Jenkinsfile").is_file()
        or (root / ".circleci").is_dir()
    )


def detect_values(root: Path) -> tuple[dict, list[str]]:
    """The detected values as ``dotted.key -> value``, and the undetected keys.

    A :class:`~vsdd.state.gitrun.GitError` passes (WB-init-detect-1): the
    caller — ``init``, the importer — refuses a repository whose git fails
    instead of receiving a plausible configuration."""
    root = Path(root)
    detected: dict = {}
    # The first git call runs with check=True (WB-init-detect-1): `git remote`
    # exits 0 in any repository, with or without remotes, and non-zero only
    # when git fails (128 where there is no repository), so a GitError passes
    # to the caller instead of a plausible configuration.
    # _branch_exists and _current_branch keep check=False for their lawful
    # non-zero answers (an absent ref, a detached head).
    has_remote = bool(git(root, "remote", check=True).strip())
    detected["project.name"] = root.name
    detected["project.languages"] = _languages(root)
    integration = next(
        (b for b in _INTEGRATION_BRANCHES if _branch_exists(root, b)), _current_branch(root)
    )
    release = next((b for b in _RELEASE_BRANCHES if _branch_exists(root, b)), _current_branch(root))
    detected["branches.integration"] = integration
    detected["branches.release"] = release
    # The detected release branch is the one worth protecting (finding
    # S3R-23): a project releasing from master must not leave it exposed.
    detected["branches.protected"] = [release]
    detected["delivery.mode"] = "pr" if has_remote else "local"
    detected["delivery.ci"] = "required" if _has_ci(root) else "none"
    detected["state.push"] = has_remote
    classes = _paths(root)
    if not _has_ci(root) and has_remote:
        # ORCH-585, the ci class of a project with no pipeline: no pipeline
        # file stands, so detection gives the class no glob, and the CI
        # chore's own files would match no class and be refused at the
        # write. Init writes the glob the write hook's own refusal names;
        # ``delivery.ci`` stays ``none`` and a class that matches no file
        # costs nothing.
        classes["ci"] = [".github/**"]
    for section, globs in classes.items():
        detected[f"paths.{section}"] = globs
    undetected = [f"commands.{key}" for key in SPECS["commands"]]
    return detected, undetected


def _toml_value(value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        # ensure_ascii=False: tomllib rejects the \u escapes of a character
        # outside the BMP (fact F6; the widening's init-detect fix (b)), and
        # a person editing the file wants the letters it can read.
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, list):
        return "[" + ", ".join(_toml_value(item) for item in value) + "]"
    if isinstance(value, dict):
        return "{ " + ", ".join(f"{k} = {_toml_value(v)}" for k, v in value.items()) + " }"
    raise TypeError(f"cannot render {type(value).__name__} into factory.toml")


def render_config(
    root: Path, auto_allow: str | None = None, *, values: tuple[dict, list[str]] | None = None
) -> tuple[str, dict, list[str]]:
    """The whole ``factory.toml``: every fixed section of ``config.SPECS``,
    with the detected values laid over the loader's defaults.

    ``auto_allow`` is the ``--auto-allow`` answer, written into
    ``[hooks.rules.auto-allow]``. ``values`` spares the detection of
    :func:`detect_values`: ``(detected, undetected)`` as that function
    returns them — ``detect_and_render`` passes the values its trials settled.
    Returns ``(text, detected, undetected)``. ``delivery.protected_paths`` is
    not written: the loader computes it from ``[release]``, so a person's edit
    of ``release.changelog`` moves it.
    """
    if values is None:
        detected, undetected = detect_values(root)
    else:
        detected, undetected = values

    lines: list[str] = ["schema = 1", ""]
    for section, keys in SPECS.items():
        if section == "project":
            continue  # written last, as the file's closing section
        lines.append(f"[{section}]")
        for key, spec in keys.items():
            dotted = f"{section}.{key}"
            if dotted == "delivery.protected_paths":
                continue  # the loader derives it from [release] (AU-T2-15)
            if dotted == "hooks.rules":
                continue  # a composite the loader fills; [hooks.rules.*] below
            value = detected.get(dotted, spec[0])
            lines.append(f"{key} = {_toml_value(value)}")
        lines.append("")
    lines.append("[project]")
    for key, spec in SPECS["project"].items():
        value = detected.get(f"project.{key}", spec[0])
        lines.append(f"{key} = {_toml_value(value)}")
    lines.append("")
    if auto_allow is not None:
        lines.append("[hooks.rules.auto-allow]")
        lines.append(f"scope = {_toml_value(auto_allow)}")
        lines.append("")
    return "\n".join(lines), detected, undetected


# ---------------------------------------------------------------------------
# Command detection with trial runs (init-detect plan 3.2, D1-D4)

#: The ``[commands]`` keys detection may fill from a build file, in the order
#: their trials run.
TRIAL_KEYS = ("build", "test", "lint", "format_check")
#: Seconds one trial runs before its process group is killed (D1).
TRIAL_SECONDS = 12
#: Lists in a reply stop here, the total beside them (D9).
LIST_CAP = 50
#: Characters of a trial's output kept (D9).
TAIL_CHARS = 400

#: The JUnit ``test_report`` prefix and its path rule have their one home in
#: :mod:`..gates.gatelib` (:func:`..gates.gatelib.report_relative`);
#: :func:`_report_path` calls it, so a second spelling of ``junit:`` cannot
#: drift apart.

#: `$VSDD_PORT` or `${VSDD_PORT`, in either case not followed by a name
#: character: `${VSDD_PORT}`, `${VSDD_PORT:-80}` and a plain `$VSDD_PORT` read
#: as the port's home; `$VSDD_PORTAL` does not (5.4 S2).
_PORT_VAR_RE = re.compile(r"\$\{?VSDD_PORT(?![A-Za-z0-9_])")

#: A Makefile/justfile target the D4 table names (5.4 S1). The lookahead
#: keeps the assignment spellings out: `build ::= x`, `build :::= x` and
#: `build := x` are variable assignments, not rules.
_TARGET_RE = re.compile(r"^(build|lint|format-check|fmt-check)([ \t][^:=\n]*)?:(?!:*=)")

#: A target-specific variable after the colon (`lint: X = 1`, `lint: X += 1`),
#: in any of make's spellings: a directive keyword before the name (`lint:
#: export X = 1`, `build: override X = 1`, `lint: private X = 1`, `unexport`),
#: a modifier (`+`, `?`, `!`), a `:=`/`::=` colon run, or a double-colon
#: target (`build:: X = 1` — the colon run is stripped before matching).
#: An assignment, never a rule (5.4 S1, amended). A `=` anywhere else is part
#: of a rule: `build: $(OBJS:.o=.c)` substitutes inside a prerequisite,
#: `lint: ; @echo --select=E` is an inline recipe — both real rules make
#: 3.81 runs.
_TSVAR_RE = re.compile(r"\s*(?:(?:export|override|private|unexport)\s+)*[^\s:;#=]+\s*(?:[+?!]|:{1,3})?=")


def _target_of(line: str) -> str | None:
    """The D4 target a Makefile/justfile line defines, or ``None``.

    A target-specific variable after the colon is not a rule: `lint: X = 1`
    sets a variable and builds nothing (5.4 S1, the finding on the broken
    command written as a rule); a ``=`` farther inside the line is. The
    colon run after the target is stripped first, so `build:: X = 1` reads
    as an assignment too.
    """
    found = _TARGET_RE.match(line)
    if found is None:
        return None
    after = line[line.find(":") + 1 :].lstrip(":")
    if _TSVAR_RE.match(after):
        return None
    return found.group(1)

_TARGET_TOOLS = (("Makefile", "make"), ("justfile", "just"), ("Justfile", "just"))

_TOOLCHAINS = (
    ("make", ("Makefile",)),
    ("make", ("justfile", "Justfile")),
    ("cargo", None),
    ("python", None),
    ("node", None),
    ("go", None),
)


@dataclass(frozen=True)
class Detection:
    """What one run of detection settled: the rendered file, the values, the
    trials and the two facts the checks need before ``init`` writes."""

    # text, detected, undetected: as render_config returns them
    text: str
    detected: dict
    undetected: list[str]
    trials: list[dict]
    #: the ``test-report`` check as {"status", "message"}
    report: dict
    #: what the trials left, or None when not measured
    leftovers: list[str] | None


#: A build file over this many bytes is no candidate (5.1 row 1): detection
#: reads it for two strings and must not pay for anybody's generated dump.
_BUILD_FILE_MAX = 1_000_000


def _read_small(path: Path) -> str:
    """The text of a build file, refusing one over the size cap (5.1 row 1)."""
    size = path.stat().st_size
    if size > _BUILD_FILE_MAX:
        raise ValueError(f"{path} is {size} bytes, over the {_BUILD_FILE_MAX}-byte cap")
    return path.read_text(encoding="utf-8")


def _walk(table, *keys):
    current = table
    for key in keys:
        if not isinstance(current, dict):
            return None
        current = current.get(key)
    return current


def _make_reader(root: Path, markers) -> dict:
    for marker in markers:
        path = root / marker
        if not path.is_file():
            continue
        text = _read_small(path)
        tool = dict(_TARGET_TOOLS)[marker]
        targets = set()
        for line in text.splitlines():
            found = _target_of(line)
            if found:
                targets.add(found)
        row: dict[str, str] = {}
        if "build" in targets:
            row["commands.build"] = f"{tool} build"
        if "lint" in targets:
            row["commands.lint"] = f"{tool} lint"
        if "format-check" in targets:
            row["commands.format_check"] = f"{tool} format-check"
        elif "fmt-check" in targets:
            row["commands.format_check"] = f"{tool} fmt-check"
        return row
    return {}


def _nextest_junit(root: Path) -> str | None:
    """The report path ``.config/nextest.toml`` names, relative and safe."""
    path = root / ".config" / "nextest.toml"
    if not path.is_file():
        return None
    data = tomllib.loads(_read_small(path))
    relative = _walk(data, "profile", "ci", "junit", "path")
    if not isinstance(relative, str) or not relative:
        return None
    if os.path.isabs(relative) or ".." in Path(relative).parts:
        return None
    return f"target/nextest/ci/{relative}"


def _cargo_reader(root: Path, markers) -> dict:
    path = root / "Cargo.toml"
    if not path.is_file():
        return {}
    tomllib.loads(_read_small(path))  # a broken or over-large file: no candidate
    row = {
        "commands.build": "cargo build --workspace",
        "commands.lint": "cargo clippy --workspace --all-targets -- -D warnings",
        "commands.format_check": "cargo fmt --check --all",
    }
    try:
        junit = _nextest_junit(root)
    except (OSError, ValueError):
        # A nextest file that is unreadable, over-large or malformed costs
        # the test pair only, never the whole cargo row (5.1 row 1).
        return row
    if junit is not None:
        row["commands.test"] = "cargo nextest run --workspace --profile ci"
        row["commands.test_report"] = f"junit:{junit}"
    return row


def _python_reader(root: Path, markers) -> dict:
    path = root / "pyproject.toml"
    if not path.is_file():
        return {}
    data = tomllib.loads(_read_small(path))
    ruff = isinstance(_walk(data, "tool", "ruff"), dict) or (
        (root / "ruff.toml").is_file() or (root / ".ruff.toml").is_file()
    )
    pytest_found = isinstance(_walk(data, "tool", "pytest"), dict) or (
        (root / "pytest.ini").is_file() or (root / "conftest.py").is_file()
    )
    if (root / "uv.lock").is_file():
        py = "uv run "
    elif (root / "poetry.lock").is_file():
        py = "poetry run "
    else:
        py = "python3 -m "
    row: dict[str, str] = {}
    if ruff:
        row["commands.lint"] = f"{py}ruff check ."
        row["commands.format_check"] = f"{py}ruff format --check ."
    if pytest_found:
        row["commands.test"] = f"{py}pytest --junitxml=build/junit.xml"
        row["commands.test_report"] = "junit:build/junit.xml"
    return row


def _node_reader(root: Path, markers) -> dict:
    path = root / "package.json"
    if not path.is_file():
        return {}
    data = json.loads(_read_small(path))
    if not isinstance(data, dict):
        return {}  # a JSON list or string is nobody's package.json (5.1 row 1)
    scripts = data.get("scripts")
    if not isinstance(scripts, dict):
        scripts = {}

    def has(name: str) -> bool:
        for key in ("dependencies", "devDependencies"):
            group = data.get(key)
            if isinstance(group, dict) and name in group:
                return True
        return False

    if (root / "pnpm-lock.yaml").is_file():
        pm = "pnpm"
    elif (root / "yarn.lock").is_file():
        pm = "yarn"
    else:
        pm = "npm"
    row: dict[str, str] = {}
    for script, cell in (("build", "commands.build"), ("lint", "commands.lint"),
                         ("format:check", "commands.format_check")):
        value = scripts.get(script)
        if isinstance(value, str):  # a table for a string: no candidate (5.1 row 1)
            row[cell] = f"{pm} run {script}"
    if isinstance(scripts.get("test"), str) and has("jest-junit"):
        row["commands.test"] = f"{pm} test"
        row["commands.test_report"] = "junit:junit.xml"
    return row


def _go_reader(root: Path, markers) -> dict:
    path = root / "go.mod"
    if not path.is_file():
        return {}
    _read_small(path)
    row = {
        "commands.build": "go build ./...",
        "commands.lint": "go vet ./...",
        "commands.format_check": 'test -z "$(gofmt -l .)"',
    }
    if shutil.which("go-junit-report"):
        row["commands.test"] = "go test -v ./... 2>&1 | go-junit-report -set-exit-code > junit.xml"
        row["commands.test_report"] = "junit:junit.xml"
    return row


_READERS = {"make": _make_reader, "cargo": _cargo_reader, "python": _python_reader,
            "node": _node_reader, "go": _go_reader}


def candidates(root) -> dict[str, str]:
    """The detected command texts, ``commands.<key>`` -> command, before any
    trial (D4): for each key the first row with a candidate wins. A build
    file that is unreadable, over-large, not UTF-8 or malformed yields no
    candidate (5.1 row 1); this never raises for one."""
    root = Path(root)
    found: dict[str, str] = {}
    for kind, markers in _TOOLCHAINS:
        try:
            row = _READERS[kind](root, markers)
        except (OSError, ValueError):
            continue
        for dotted, text in row.items():
            found.setdefault(dotted, text)
    return found


def version_files(root, manifests, *, reader=None) -> tuple[list[dict], str]:
    """The ``release.version_files`` value the project's manifests support,
    and why none when none (ORCH-644, the key's re-detection where the
    manifest comes to stand).

    Returns ``([entry], "")`` — ``entry`` the ``{"path", "key"}`` table the
    release's own readers and writers serve — when exactly one versioned
    manifest stands among ``manifests`` (names or globs, read against
    ``root``) of a kind the release writes
    (:data:`..gates.release_files.MANIFEST_VERSION_KEYS`) and holds a
    version string; ``([], "")`` when no versioned manifest stands; and
    ``([], why)`` when one stands and no one answer comes from it — a
    dynamic version, or two candidates, sets nothing and says why.

    A name the manifests hold twice (a bare name beside a glob that
    reaches it) is one candidate: the hits are de-duplicated by their path
    below ``root``, and the walk stops only when a second candidate stands
    — two misses never hide a candidate behind them. ``reader`` is the
    text of a candidate by its path below ``root``; the default reads the
    working tree's file. The release's start reads at the approved commit
    instead (the release's own checks do): a manifest on disk that the
    approved commit does not hold is no candidate there — the key must
    name a file the release's own checks can read at ``A``.
    """
    from ..gates.release_files import MANIFEST_VERSION_KEYS, version_key_of

    root = Path(root)
    hits: list[Path] = []
    for name in manifests:
        name = str(name)
        if not name or name.startswith("/") or ".." in Path(name).parts:
            continue
        here = root / name
        try:
            found = [here] if here.is_file() else [
                one for one in sorted(root.glob(name)) if one.is_file()
            ]
        except (OSError, ValueError):  # an unusable glob is one miss, not a stop
            found = []
        hits.extend(one for one in found
                    if one.name in MANIFEST_VERSION_KEYS
                    and not _under_one_of(one, root, (".git", ".factory")))
    seen: dict[str, Path] = {}
    for one in hits:
        seen.setdefault(one.relative_to(root).as_posix(), one)
    found: list[dict] = []
    whys: list[str] = []
    for below, one in seen.items():
        if len(found) > 1:
            break  # the answer is already "two": their names below need two
        try:
            text = one.read_text(encoding="utf-8") if reader is None \
                else reader(below)
        except (OSError, UnicodeDecodeError, ValueError) as exc:
            whys.append(f"{below}: {exc}")
            continue
        key, why = version_key_of(text, one.name)
        if key is None:
            whys.append(why)
            continue
        found.append({"path": below, "key": key})
    if len(found) == 1:
        return found, ""
    if len(found) > 1:
        names = ", ".join(one["path"] for one in found[:2])
        return [], (f"two manifests hold a version ({names}): name one under "
                    "release.version_files")
    return [], (whys[0] if whys else "")


def _under_one_of(path: Path, root: Path, parts) -> bool:
    """Whether any name on ``path``'s way below ``root`` is one of ``parts``."""
    try:
        way = path.relative_to(root).parts
    except ValueError:
        return True
    return any(part in parts for part in way[:-1])


def run_port_check(command: str) -> str:
    """``unset``, ``ok`` or ``missing`` for a ``commands.run`` value (5.4 S2)."""
    text = command or ""
    if not text.strip():
        return "unset"
    if "{port}" in text or _PORT_VAR_RE.search(text):
        return "ok"
    return "missing"


def _kill_group(pids) -> None:
    """SIGKILL each of the trial's process groups.

    Called on the interrupt path (the runner has not reaped the child); the
    deadline-cut path needs no kill of its own, ``ctx.run``'s deadline branch
    having KILLed and reaped the whole group (ORCH-12, JR-5). A group with no
    member left answers ``ESRCH``, which is caught — there is nothing of the
    trial's left to signal.
    """
    for pid in pids:
        try:
            os.killpg(pid, signal.SIGKILL)
        except OSError:
            pass  # ESRCH: no member of the group is left to signal


def _tail_of(path: Path) -> str:
    """The last :data:`TAIL_CHARS` characters of a trial's output,
    replacement-decoded (D9: a tail of characters, not of bytes).

    Only the tail is read: the file is sought, never taken wholly into
    memory. The longest UTF-8 character is four bytes, so seeking
    ``4 * TAIL_CHARS`` back always spans the tail, and the slice below cuts
    the surplus — together with any replacement character the seek's split
    of a character left at the read's start.
    """
    try:
        with open(path, "rb") as handle:
            handle.seek(0, os.SEEK_END)
            size = handle.tell()
            handle.seek(max(0, size - 4 * TAIL_CHARS))
            raw = handle.read()
    except OSError:
        return ""
    return raw.decode("utf-8", "replace")[-TAIL_CHARS:]


def _one_trial(root: Path, key: str, command: str, seconds: float) -> dict:
    trial = {"key": key, "command": command, "tail": "", "started": False,
             "cut": False, "exit": None}
    seen: list[int] = []
    with tempfile.TemporaryDirectory(prefix="vsdd-detect-") as tmp:
        out_path = Path(tmp) / "output"
        from ..gates.jobs import JobContext, JobTimeout

        ctx = JobContext(
            root=root,
            key="detect",
            args={},
            config=_config_loads("schema = 1\n"),
            log=Path(tmp) / "log",
            deadline=time.monotonic() + seconds,
            guard={},
            limit_seconds=seconds,
            on_command=seen.append,
        )
        try:
            result = ctx.run(command, cwd=root, output=out_path)
        except JobTimeout:
            # 5.1 row 3, and 5.3 as amended: the deadline branch of
            # ``ctx.run`` (ORCH-12) sent TERM to the whole group, granted the
            # grace with the leader unreaped, KILLed the group in every case
            # and reaped the leader — the trial needs no kill of its own
            # (JR-5): a second kill of the same group can only meet an empty
            # one, and once no member lives the id is free. The trial is
            # cut, and the command it ran has started by definition.
            trial["cut"] = True
            trial["started"] = True
            trial["tail"] = _tail_of(out_path)
            return trial
        except BaseException as exc:  # noqa: BLE001 - kills the group, then decides
            _kill_group(seen)
            if isinstance(exc, OSError):
                # 5.1 row 2: the command never ran; its error is the tail.
                trial["tail"] = str(exc)
                return trial
            raise
        trial["exit"] = result.returncode
        trial["started"] = result.returncode not in (126, 127)
        trial["tail"] = _tail_of(out_path)
    return trial


def run_trials(root, found, *, seconds=TRIAL_SECONDS, before_trial=None) -> list[dict]:
    """Run each candidate of :data:`TRIAL_KEYS` once (D1): one
    ``JobContext.run`` per candidate, at most ``seconds`` long. Returns one
    ``{key, command, tail, started, cut, exit}`` per trial. A
    ``KeyboardInterrupt`` kills the trial's process group first and is raised
    again (5.2). ``before_trial``, when given, is called with a candidate's
    dotted key immediately before that trial runs — the pair rule takes the
    report's stamp there, not before all the trials."""
    root = Path(root)
    trials = []
    for key in TRIAL_KEYS:
        dotted = f"commands.{key}"
        command = found.get(dotted)
        if not command:
            continue
        if before_trial is not None:
            before_trial(dotted)
        trials.append(_one_trial(root, dotted, command, seconds))
    return trials


def _report_stamp(path: Path | None):
    if path is None:
        return None
    try:
        st = path.stat()
    except OSError:
        return None
    return (st.st_size, st.st_mtime_ns)


def _report_path(root: Path, report_value: str) -> Path | None:
    """The report file a ``junit:`` value names, under ``root``.

    The one derivation is :func:`..gates.gatelib.report_relative` — it
    decides the prefix, the strip and the safety of the relative path (the
    finding on the doubled constant and the two derivations). An absolute
    value, one climbing out of the project, an empty one or a value without
    the prefix names no file (5.1 row 1).
    """
    from ..gates.gatelib import report_relative

    config = SimpleNamespace(command=lambda _key: report_value)
    relative = report_relative(config)
    if not relative:
        return None
    return root / relative


def _pair_check(root: Path, found: dict, trials: list[dict], written: dict, before=None) -> dict:
    """Decide the ``test``/``test_report`` pair and the ``test-report``
    check (D3): they are written together or not at all. ``before`` is the
    report's stamp taken immediately before the test trial ran — not before
    all of them, whose build may have written the report itself — so "the
    trial left a new report" means absent then, or a changed size or mtime
    now."""
    if not found.get("commands.test"):
        return {"status": "unset", "message": ""}
    report_value = found.get("commands.test_report", "")
    trial = next((t for t in trials if t["key"] == "commands.test"), None)
    if trial is None:
        return {"status": "unset", "message": ""}
    if trial["cut"]:
        written["commands.test"] = trial["command"]
        written["commands.test_report"] = report_value
        return {"status": "unmeasured", "message": "the trial was cut; the red gate measures the report"}
    if not trial["started"]:
        # A trial that never ran (exit 126 or 127) left nothing to compare
        # the report against: the pair is dropped (D3, 5.1 row 2).
        return {"status": "absent", "message": "the test trial did not start"}
    reason = _report_reason(_report_path(root, report_value), before)
    if reason is None:
        written["commands.test"] = trial["command"]
        written["commands.test_report"] = report_value
        return {"status": "ok", "message": ""}
    return {"status": "absent", "message": reason}


def _report_reason(path: Path | None, before) -> str | None:
    """Why the pair is dropped, or ``None`` when the report is good (D3)."""
    if path is None:
        return "the detected report names no path"
    now = _report_stamp(path)
    if now is None:
        return "the trial left no report"
    if now == before:
        return "the trial left the report unchanged"
    from ..gates.junit import JUnitError, read_report

    try:
        cases = read_report(path)
    except JUnitError as exc:
        return f"the report does not parse: {exc}"
    if not cases:
        return "the report holds no test"
    return None


def _leftovers_difference(root: Path, text: str, before: set[str] | None):
    """What the trials left: ``dirty_files`` after the trials and not before
    (D5), the written configuration in force after. ``None`` — the check is
    unmeasured — when the status failed after the trials, and equally when
    ``before`` is ``None`` because the status before them failed: the
    person's own dirty files are never reported as the trials' doing (5.1
    row 5, the finding on the stand-in empty set)."""
    if before is None:
        return None
    from ..gates.gatelib import dirty_files

    try:
        after = set(dirty_files(root, _config_loads(text)))
    except (GitError, UnicodeDecodeError):  # git blind, or a path gitrun cannot decode
        return None
    return sorted(after - before)


def detect_and_render(root, auto_allow=None) -> Detection:
    """Candidates, trials, the rendered file and the trial facts in one call
    (plan 3.2). Nothing here writes into the project: the trials run with
    their output in a temporary directory, and the caller writes the text."""
    root = Path(root)
    from ..gates.gatelib import dirty_files

    base_detected, base_undetected = detect_values(root)
    found = candidates(root)
    try:
        before = set(dirty_files(root, None))
    except (GitError, UnicodeDecodeError):
        # Git blind, or a path gitrun cannot decode (5.1 row 5): the check
        # comes out unmeasured. An empty stand-in set would report the
        # person's own dirty files as the trials' doing.
        before = None
    report_value = found.get("commands.test_report", "")
    stamp = {"before": None}

    def stamp_report(dotted: str) -> None:
        # The stamp the pair rule compares against is taken immediately
        # before the test trial: a report an earlier trial (the build) wrote
        # is not new (D3, the finding on the pre-trial stamp).
        if dotted == "commands.test":
            stamp["before"] = _report_stamp(_report_path(root, report_value))

    trials = run_trials(root, found, before_trial=stamp_report)
    written: dict[str, str] = {}
    for trial in trials:
        # D2: a candidate whose trial started is written; one that does not
        # start stays empty, in undetected. The test pair is D3's decision.
        if trial["key"] in ("commands.test", "commands.test_report"):
            continue
        if trial["started"]:
            written[trial["key"]] = trial["command"]
    report = _pair_check(root, found, trials, written, before=stamp["before"])
    detected = dict(base_detected)
    detected.update(written)
    undetected = [
        f"commands.{key}" for key in SPECS["commands"] if f"commands.{key}" not in written
    ]
    text, _, _ = render_config(root, auto_allow, values=(detected, undetected))
    leftovers = _leftovers_difference(root, text, before)
    return Detection(
        text=text,
        detected=detected,
        undetected=undetected,
        trials=trials,
        report=report,
        leftovers=leftovers,
    )


def unclassed_files(root, config) -> list[str]:
    """Every tracked file of ``root`` in no path class; raises ``GitError``
    when ``git ls-files`` fails, and ``UnicodeDecodeError`` for a tracked
    path gitrun cannot decode — the caller unmeasures the check for either
    (5.1 rows 5 and 8)."""
    root = Path(root)
    from ..project import path_class

    out = []
    for name in git(root, "ls-files", "-z").split("\0"):
        if not name:
            continue
        if path_class(root / name, root=root, config=config) is None:
            out.append(name)
    return out


def unclassed_person_files(root, config) -> list[str]:
    """The tracked files of ``root`` in no path class that are a person's to
    class or waive: the unclassed list with the files the factory itself
    writes at a release left out (ORCH-638's rule, with its one home here).
    A release writes the change log and the configured version files itself,
    so naming them sends the person to ``factory.toml`` for a file no agent
    may class. The paths are compared normalised as posix paths, and the
    doctor, ``init`` and the status check all read this one answer. Raises
    like :func:`unclassed_files`."""
    import posixpath

    from ..gates.release_files import release_files

    written = {posixpath.normpath(name) for name in release_files(config)}
    return [
        name
        for name in unclassed_files(root, config)
        if posixpath.normpath(name) not in written
    ]


_CHECK_IDS = ("test-report", "run-port", "path-classes", "trial-leftovers")


def _check(id: str, status: str, message: str = "") -> dict:  # noqa: A002 - the check's own name
    return {"id": id, "status": status, "message": message}


def _leftovers_check(detection) -> tuple[dict, list[str]]:
    """The ``trial-leftovers`` check from a detection, or ``unset`` when no
    trial ran."""
    if detection is None or not detection.trials:
        return _check("trial-leftovers", "unset"), []
    if detection.leftovers is None:
        return _check("trial-leftovers", "unmeasured", "git status failed around the trials"), []
    leftovers = detection.leftovers
    status = "left" if leftovers else "ok"
    message = "" if not leftovers else (
        f"{len(leftovers)} file(s) left by the trials: {', '.join(leftovers[:10])}"
    )
    return _check("trial-leftovers", status, message), leftovers


def check_fields(root, *, config=None, problem="", detection=None) -> dict:
    """The four checks of plan 3.1 and their capped lists and total counts.

    A ``problem`` given by the caller — the loader's message, or the path's
    own "nothing was measured" — puts all four checks into ``unmeasured``
    with that message and empties the lists. Without one, this loads
    ``<root>/.factory/factory.toml`` itself; an unreadable file unmeasures
    the three checks that read it (the trials' leftovers answer ``unset``:
    no trial ran), with the loader's message (5.1 row 6).
    """
    root = Path(root)
    if problem:
        checks = [_check(i, "unmeasured", problem) for i in _CHECK_IDS]
        return {"checks": checks, "unclassed": [], "leftovers": [],
                "unclassed_count": 0, "leftovers_count": 0}

    from ..config import ConfigError, load as _config_load

    loader_message = ""
    if config is None:
        try:
            config = _config_load(root / ".factory" / "factory.toml")
        except (OSError, ConfigError) as exc:
            loader_message = str(exc)

    if config is None:
        report_check = _check("test-report", "unmeasured", loader_message)
        port, port_message = "unmeasured", loader_message
        class_status, class_message = "unmeasured", loader_message
        unclassed = []
    else:
        test_cmd = config.command("test")
        trial_ran_test = detection is not None and any(
            t["key"] == "commands.test" for t in detection.trials
        )
        if trial_ran_test:
            # The trial's own verdict first: a dropped pair leaves test=""
            # in the written file, and only this order reports `absent` with
            # its reason instead of a bare `unset` (the finding on the lost
            # reason).
            report_check = {"id": "test-report", **detection.report}
        elif not test_cmd:
            report_check = _check("test-report", "unset")
        else:
            report_check = _check(
                "test-report", "unmeasured", "commands.test is set and no trial ran"
            )
        run_cmd = config.command("run")
        port = run_port_check(run_cmd)
        port_message = ""
        if port == "missing":
            port_message = (
                "commands.run names neither {port} nor $VSDD_PORT: "
                f"write PORT=$VSDD_PORT {run_cmd} or {run_cmd} --port {{port}}"
            )
        try:
            unclassed = unclassed_person_files(root, config)
            class_status = "unclassed" if unclassed else "ok"
            class_message = "" if not unclassed else (
                f"{len(unclassed)} tracked file(s) fall in no path class"
            )
        except (GitError, UnicodeDecodeError) as exc:
            # git failing, or a tracked path gitrun cannot decode (5.1 row 8
            # and the latin-1 finding): the check is unmeasured, never an
            # internal error.
            class_status, class_message = "unmeasured", str(exc)
            unclassed = []
    leftover_check, leftovers = _leftovers_check(detection)
    checks = [
        report_check,
        _check("run-port", port, port_message),
        _check("path-classes", class_status, class_message),
        leftover_check,
    ]
    return {
        "checks": checks,
        "unclassed": list(unclassed)[:LIST_CAP],
        "leftovers": list(leftovers)[:LIST_CAP],
        "unclassed_count": len(unclassed),
        "leftovers_count": len(leftovers),
    }


def _config_loads(text: str):
    """``config.loads`` by a late import: config stays off the module graph."""
    from ..config import loads

    return loads(text)
