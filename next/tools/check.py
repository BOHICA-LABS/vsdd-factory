#!/usr/bin/env python3
"""Static checks for the vsdd-factory 1.0 rewrite.

Run from the repository root that `next/` stages:

    cd next && uv run --no-sync python tools/check.py [static | e2e-smoke]

The check list grows with the build: each package adds the checks for what it
ships (B1: manifest and MCP lint; B2: shell and launcher checks; B6: the full
lint suite over every shipped file). Every check is a function registered
below; tests/lint/ runs the same functions, so pytest and this script can
never disagree.

Standard library only. Exit 0 when every tier passed, 1 when a step failed,
and 2 on a usage error or a tier that is not built. e2e-smoke returns the
smoke runner's own exit, one of the codes of ``SMOKE_EXITS`` (0 passed, 1
failed, 2 refused, 130 interrupted); a runner exit outside them, or a runner
that cannot start, is a step failure that cannot measure.
"""

from __future__ import annotations

import ast
import importlib.util
import io
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import tokenize
import tomllib
from pathlib import Path
from urllib.parse import urlparse

sys.dont_write_bytecode = True  # the plugin tree stays free of generated files

NEXT = Path(__file__).resolve().parent.parent
PLUGIN = NEXT / "plugins" / "vsdd-factory"
OLD_REPO_ROOT = NEXT.parent  # the checkout that stages next/; holds the canonical LICENSE
ROSTER_PATH = NEXT / "tests" / "lint" / "roster.toml"  # [platform] is where the floors live (B6)


def _spec_dir_home() -> Path:
    """rewrite/spec beside this tree, in either layout: beside the checkout that
    stages ``next/`` before the promotion (X3), beside ``next/``'s children
    after it, when ``next/*`` has become the repository root."""
    for base in (NEXT.parent, NEXT):
        if (base / "rewrite" / "spec").is_dir():
            return base / "rewrite" / "spec"
    return NEXT.parent / "rewrite" / "spec"  # not found: the spec test fails loudly


SPEC_DIR = _spec_dir_home()

REGISTRY: list = []


#: The one switch of the two-sided checks (decision D2 of the lint's close):
#: on, so every half holds both ways -- the unit that adds a name, a command,
#: a schema or a row on one side only fails here at its sync.
#: ``tests/lint/shipped_lint.py`` re-exports it (``SL.COMPLETE`` is this
#: object); ``lint-close`` (B6) turned it on.
COMPLETE = True


def check(fn):
    """Register a check function. Each prints nothing and raises AssertionError on failure."""
    REGISTRY.append(fn)
    return fn


class CheckError(Exception):
    pass


def expect(condition: bool, message: str) -> None:
    if not condition:
        raise CheckError(message)


def read_bytes(path: Path) -> bytes:
    expect(path.is_file(), f"missing file: {path.relative_to(NEXT)}")
    return path.read_bytes()


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise CheckError(f"{path.relative_to(NEXT)} is not valid JSON: {exc}") from exc


def run(cmd: list[str], **kwargs):
    return subprocess.run(
        cmd, capture_output=True, text=True, timeout=60, check=False, **kwargs
    )


# ---------------------------------------------------------------------------
# B0: the staged repository skeleton


SKELETON_DIRS = (
    "workflow-lib",
    "tools",
    "docs",
    ".github/workflows",
    "tests/unit",
    "tests/hooks",
    "tests/lint",
    "tests/workflows",
    "tests/conformance",
    "tests/e2e",
    "plugins/vsdd-factory",
)

PLUGIN_DIRS = (
    "agents",
    "skills",
    "methods",
    "workflows",
    "schemas",
    "hooks",
    "templates",
    "observability",
    "assets/design-system",
    "assets/demo",
    "assets/scaffold",
    "py",
    "bin",
)


def assert_survives_fresh_clone(directory: Path, name: str) -> None:
    """Git does not track empty directories: a required directory must hold at least
    one file (a .gitkeep where nothing is shipped yet) or the layout check fails on
    every fresh clone, worktree and CI checkout."""
    expect(
        any(p.is_file() for p in directory.iterdir()),
        f"{name}/ holds no file; git does not track empty directories "
        "(add a .gitkeep so the directory survives a fresh clone)",
    )


@check
def skeleton_layout() -> None:
    for name in (
        "README.md",
        "CLAUDE.md",
        "CONTRIBUTING.md",
        "RELEASING.md",
        "CHANGELOG.md",
        "LICENSE",
        "pyproject.toml",
        "uv.lock",
        ".nvmrc",
        ".gitignore",
        ".semgrep.yml",
    ):
        expect((NEXT / name).is_file(), f"missing next/{name}")
    for rel in SKELETON_DIRS:
        expect((NEXT / rel).is_dir(), f"missing next/{rel}/")
        assert_survives_fresh_clone(NEXT / rel, f"next/{rel}")
    expect(
        re.fullmatch(r"\d+", (NEXT / ".nvmrc").read_text(encoding="utf-8").strip()) is not None,
        "next/.nvmrc must hold a bare Node major version",
    )
    pyproject = read_json_toml_section()
    expect(pyproject.get("package") is False, "[tool.uv] package = false is required")


def read_json_toml_section() -> dict:
    # Minimal read of [tool.uv] from pyproject.toml; tomllib is 3.11+, the floor.
    import tomllib

    data = tomllib.loads((NEXT / "pyproject.toml").read_text(encoding="utf-8"))
    return (data.get("tool") or {}).get("uv") or {}


# ---------------------------------------------------------------------------
# B1: manifest, plugin layout, MCP configuration, licence
#
# The manifest is compared against the whole design literal (packaging.md 2.4):
# "exactly the fields in 2.4" means a substituted or extra field is a defect,
# not a tolerated one.


MANIFEST_HOSTS = [
    "api.perplexity.ai",
    "mcp.tavily.com",
    "mcp.context7.com",
    "registry.npmjs.org",
    "github.com",
    "api.github.com",
    "*.githubusercontent.com",
    "*.docker.io",
    "*.docker.com",
]

MANIFEST_DESCRIPTION = (
    "Verified Spec-Driven Development for Claude Code: specifications, stories, test-first "
    "delivery, adversarial review, holdout evaluation and release gating, run by workflows "
    "and enforced by hooks."
)

USERCONFIG = {
    "perplexity_api_key": {
        "title": "Perplexity API key",
        "description": "Lets research agents search with Perplexity. Optional: leave empty to work without it.",
    },
    "tavily_api_key": {
        "title": "Tavily API key",
        "description": "Lets research agents search and extract with Tavily. Optional.",
    },
    "context7_api_key": {
        "title": "Context7 API key",
        "description": "Lets agents fetch current library documentation from Context7. Optional.",
    },
}

MANIFEST_OMITTED = (
    "$schema",
    "agents",
    "skills",
    "workflows",
    "hooks",
    "mcpServers",
    "commands",
    "dependencies",
    "defaultEnabled",
    # Deliberately omitted optional fields (packaging.md 2.4): the defaults are
    # right or the feature is unused.
    "privacyPolicyUrl",
    "termsOfServiceUrl",
    "metadata",
    "channels",
    "types",
    "lspServers",
    "outputStyles",
    "experimental",
)


def _release_module():
    """tools/release.py, loaded by path: the release's version form
    (``VERSION_RE``) and its reading of the newest released heading of
    CHANGELOG.md (``_newest_released``) have their one home there, and
    ``plugin_manifest`` reads both from it, never a copy (RT-F7,
    WR-lint-close-8)."""
    spec = importlib.util.spec_from_file_location("vsdd_release_check", NEXT / "tools" / "release.py")
    release = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(release)
    return release


def newest_released_version(text: str) -> str | None:
    """The newest released ``## <x.y.z>`` heading of a changelog's text, as
    ``tools/release.py`` reads it when ``prepare`` moves the version; None
    when it has none."""
    return _release_module()._newest_released(text)


@check
def plugin_manifest() -> None:
    path = PLUGIN / ".claude-plugin" / "plugin.json"
    manifest = read_json(path)
    # Exactly the top-level fields of the design literal, no more, no fewer.
    expect(
        sorted(manifest)
        == sorted(
            [
                "name",
                "displayName",
                "version",
                "description",
                "author",
                "homepage",
                "repository",
                "license",
                "keywords",
                "icon",
                "documentationUrl",
                "supportUrl",
                "engines",
                "network",
                "userConfig",
            ]
        ),
        f"plugin.json must hold exactly the fields of packaging.md 2.4, got {sorted(manifest)}",
    )
    expect(manifest["name"] == "vsdd-factory", "plugin.json name must be 'vsdd-factory'")
    expect(manifest["displayName"] == "VSDD Factory", "plugin.json displayName must be 'VSDD Factory'")
    # RT-F7: no pin of 1.0.0, so a release pull request's `prepare` passes:
    # the version is <x.y.z> and, where CHANGELOG.md has a released heading,
    # the newest of them -- both as tools/release.py reads them.
    version = manifest["version"]
    expect(
        isinstance(version, str) and _release_module().VERSION_RE.fullmatch(version) is not None,
        f"plugin.json version must be <x.y.z>, got {version!r}",
    )
    changelog = NEXT / "CHANGELOG.md"
    expect(changelog.is_file(), "cannot measure: CHANGELOG.md is missing, so the version has no heading to agree with")
    newest = newest_released_version(changelog.read_text(encoding="utf-8"))
    expect(
        newest is None or version == newest,
        f"plugin.json version {version} is not the newest released heading of CHANGELOG.md, "
        f"## {newest}: a release moves both (tools/release.py prepare <x.y.z>)",
    )
    expect(
        manifest["description"] == MANIFEST_DESCRIPTION,
        "plugin.json description must be the design literal (packaging.md 2.4)",
    )
    author = manifest["author"]
    expect(
        sorted(author) == ["name", "url"],
        f"plugin.json author must hold exactly name and url, got {sorted(author)}",
    )
    expect(author.get("name") == "Bohica Labs", "plugin.json author.name must be 'Bohica Labs'")
    expect(author.get("url") == "https://github.com/bohica-labs", "plugin.json author.url mismatch")
    expect(
        manifest["homepage"] == "https://github.com/bohica-labs/vsdd-factory#readme",
        "plugin.json homepage mismatch",
    )
    expect(
        manifest["repository"] == "https://github.com/bohica-labs/vsdd-factory",
        "plugin.json repository mismatch",
    )
    expect(manifest["license"] == "MIT", "plugin.json license must be MIT")
    expect(
        manifest["keywords"]
        == ["vsdd", "spec-driven", "tdd", "sdlc", "workflows", "adversarial-review"],
        "plugin.json keywords must be the six from the design, in order",
    )
    expect(
        manifest["icon"] == "./.claude-plugin/icon.png",
        "plugin.json icon must be ./.claude-plugin/icon.png",
    )
    expect(
        manifest["engines"] == {"claude-code": f">={roster_platform()['min_claude_code']}"},
        "plugin.json engines must pin the Claude Code floor of tests/lint/roster.toml [platform]",
    )
    expect(
        manifest["documentationUrl"] == "https://github.com/bohica-labs/vsdd-factory/tree/main/docs",
        "plugin.json documentationUrl mismatch",
    )
    expect(
        manifest["supportUrl"] == "https://github.com/bohica-labs/vsdd-factory/issues",
        "plugin.json supportUrl mismatch",
    )
    expect(
        sorted(manifest["network"]) == ["hosts"],
        f"plugin.json network must hold exactly hosts, got {sorted(manifest['network'])}",
    )
    expect(
        sorted(manifest["network"]["hosts"]) == sorted(MANIFEST_HOSTS),
        "plugin.json network.hosts must be the nine design hosts",
    )
    user_config = manifest["userConfig"]
    expect(
        sorted(user_config) == ["context7_api_key", "perplexity_api_key", "tavily_api_key"],
        "plugin.json userConfig must hold exactly the three API keys",
    )
    for key, spec in user_config.items():
        expect(
            sorted(spec) == ["description", "sensitive", "title", "type"],
            f"userConfig.{key} must hold exactly type, sensitive, title and description",
        )
        expect(spec["sensitive"] is True, f"userConfig.{key} must be sensitive")
        expect(spec["type"] == "string", f"userConfig.{key} must be a string")
        expect(
            spec["title"] == USERCONFIG[key]["title"],
            f"userConfig.{key}.title must be {USERCONFIG[key]['title']!r}",
        )
        expect(
            spec["description"] == USERCONFIG[key]["description"],
            f"userConfig.{key}.description must be the design literal",
        )
    for omitted in MANIFEST_OMITTED:
        expect(omitted not in manifest, f"plugin.json must omit {omitted}")


@check
def plugin_layout() -> None:
    for rel in PLUGIN_DIRS:
        expect((PLUGIN / rel).is_dir(), f"missing plugin directory {rel}/")
        assert_survives_fresh_clone(PLUGIN / rel, f"plugins/vsdd-factory/{rel}")
    expect(
        not (PLUGIN / "package.json").exists(),
        "no package.json at the plugin root (an install-time package run is unwanted)",
    )
    expect(
        not (PLUGIN / "CLAUDE.md").exists(),
        "no CLAUDE.md at the plugin root (the platform does not load it; the validator warns)",
    )
    expect(
        not (PLUGIN / "settings.json").exists(),
        "no settings.json at the plugin root (the plugin ships no settings of its own)",
    )
    expect(
        (PLUGIN / "README.md").is_file(),
        "missing plugins/vsdd-factory/README.md (the platform links the plugin README)",
    )
    for rel in ("py/launch.sh", "py/find-root.sh", "py/hook.py", "py/cli.py", "bin/vsdd"):
        expect((PLUGIN / rel).is_file(), f"missing plugin file {rel}")
    expect(os.access(PLUGIN / "bin" / "vsdd", os.X_OK), "bin/vsdd must be executable")

    icon = PLUGIN / ".claude-plugin" / "icon.png"
    raw = read_bytes(icon)
    expect(raw[:8] == b"\x89PNG\r\n\x1a\n", "icon.png is not a PNG")
    expect(raw[12:16] == b"IHDR", "icon.png lacks an IHDR chunk")
    width = int.from_bytes(raw[16:20], "big")
    height = int.from_bytes(raw[20:24], "big")
    expect(width == height == 512, f"icon must be a square 512 px PNG, got {width}x{height}")


@check
def licence_parity() -> None:
    staged = (NEXT / "LICENSE").read_bytes()
    plugin_copy = (PLUGIN / "LICENSE").read_bytes()
    expect(staged == plugin_copy, "plugin LICENSE must be byte-identical to the root LICENSE (lint)")
    # Staging-only: the checkout that stages next/ holds the canonical LICENSE.
    # After promotion (CO2), NEXT is the repository root and the comparison above
    # is the whole check; OLD_REPO_ROOT then points outside the repository.
    old_root_licence = OLD_REPO_ROOT / "LICENSE"
    if OLD_REPO_ROOT != NEXT and old_root_licence.is_file():
        expect(old_root_licence.read_bytes() == plugin_copy, "staged LICENSE must match the repository LICENSE")
    expect(plugin_copy.lstrip().startswith(b"MIT License"), "the licence is MIT")


MCP_SERVER_KEYS = ["perplexity", "tavily", "context7", "playwright"]


@check
def mcp_configuration() -> None:
    path = PLUGIN / ".mcp.json"
    data = read_json(path)
    servers = data.get("mcpServers") or {}
    expect(sorted(servers) == sorted(MCP_SERVER_KEYS), f".mcp.json servers must be {MCP_SERVER_KEYS}")

    perplexity = servers["perplexity"]
    expect(perplexity.get("command") == "npx", "perplexity server runs through npx")
    pargs = perplexity.get("args") or []
    expect(
        len(pargs) == 2 and pargs[0] == "-y" and re.fullmatch(r"@perplexity-ai/mcp-server@\d+\.\d+\.\d+", pargs[1]),
        f"perplexity must pin an exact release (@perplexity-ai/mcp-server@<exact>), got {pargs}",
    )

    tavily = servers["tavily"]
    expect(tavily.get("type") == "http", "tavily is an http server")
    expect(tavily.get("url") == "https://mcp.tavily.com/mcp/", "tavily URL mismatch")
    expect(
        (tavily.get("headers") or {}).get("Authorization") == "Bearer ${user_config.tavily_api_key}",
        "tavily must take its bearer token from user configuration",
    )

    context7 = servers["context7"]
    expect(context7.get("type") == "http", "context7 is an http server")
    expect(context7.get("url") == "https://mcp.context7.com/mcp", "context7 URL mismatch")
    expect(
        (context7.get("headers") or {}).get("CONTEXT7_API_KEY")
        == "${user_config.context7_api_key}",
        "context7 must take its key from user configuration",
    )

    playwright = servers["playwright"]
    expect(playwright.get("command") == "npx", "playwright server runs through npx")
    wargs = playwright.get("args") or []
    expect(
        len(wargs) == 2 and wargs[0] == "-y" and re.fullmatch(r"@playwright/mcp@\d+\.\d+\.\d+", wargs[1]),
        f"playwright must pin an exact release (@playwright/mcp@<exact>), got {wargs}",
    )
    for arg in pargs + wargs:
        expect("@latest" not in arg, "a lint rule rejects @latest: pin exact versions")

    text = path.read_text(encoding="utf-8")
    manifest = read_json(PLUGIN / ".claude-plugin" / "plugin.json")
    refs = set(re.findall(r"\$\{user_config\.([a-z0-9_]+)\}", text))
    expect(refs == set(manifest.get("userConfig") or {}), ".mcp.json must substitute exactly the userConfig keys")

    # L-MCP: every remote host a server contacts is declared in network.hosts.
    hosts = (manifest.get("network") or {}).get("hosts") or []
    for name, server in servers.items():
        url = server.get("url")
        if server.get("type") == "http" and url:
            host = urlparse(url).netloc
            expect(
                host in hosts,
                f".mcp.json server {name!r} contacts {host!r}, which plugin.json network.hosts does not declare",
            )

    # No loosened file access through the environment either: the reader below
    # holds the banned flag out of args, and its env equivalent out of the
    # environment (D11).
    problems = mcp_value_problems(servers, set((manifest.get("userConfig") or {})))
    expect(not problems, "; ".join(problems))


#: A value that names one configuration variable, alone or after `Bearer `
#: (D11): the whole value, so anything beside or inside it is a literal.
_USER_CONFIG_VALUE_RE = re.compile(r"(?:Bearer )?\$\{user_config\.([a-z0-9_]+)\}")


def mcp_value_problems(servers, declared) -> list[str]:
    """D11: each string under a server's ``env`` or ``headers`` is exactly
    ``${user_config.<declared key>}``, alone or after one ``Bearer ``; the
    banned ``--allow-unrestricted-file-access`` flag stays out of ``args``,
    and the environment variable whose effect equals it is not set."""
    problems: list[str] = []
    for name, server in servers.items():
        for section in ("env", "headers"):
            for key, value in sorted((server.get(section) or {}).items()):
                found = _USER_CONFIG_VALUE_RE.fullmatch(str(value))
                if found is None:
                    problems.append(
                        f".mcp.json server {name!r} {section}.{key} is a literal value; "
                        "only ${user_config.<key>} (optionally after 'Bearer ') is admitted"
                    )
                    continue
                if found.group(1) not in declared:
                    problems.append(
                        f".mcp.json server {name!r} {section}.{key} substitutes "
                        f"user_config.{found.group(1)}, which plugin.json userConfig does not declare"
                    )
        if "--allow-unrestricted-file-access" in (server.get("args") or []):
            problems.append(
                f".mcp.json server {name!r} must not pass --allow-unrestricted-file-access in args: "
                "at the pinned version navigation to file:// URLs is blocked by default and that flag loosens it"
            )
        env = server.get("env") or {}
        expect_dict = env if isinstance(env, dict) else {}
        if "PLAYWRIGHT_MCP_ALLOW_UNRESTRICTED_FILE_ACCESS" in expect_dict:
            problems.append(
                f".mcp.json server {name!r} must not set PLAYWRIGHT_MCP_ALLOW_UNRESTRICTED_FILE_ACCESS "
                "in env: it loosens file access like the banned flag"
            )
    return problems


# ---------------------------------------------------------------------------
# B2: shell sources and launcher behaviour


def shell_sources(plugin: Path = PLUGIN) -> list[Path]:
    """L-SH's scope (D13): every regular ``*.sh`` under the plugin and every
    regular file of ``bin/``, sorted; none: cannot measure."""
    sources: list[Path] = []
    if plugin.is_dir():
        sources.extend(path for path in plugin.rglob("*.sh") if path.is_file())
        bin_dir = plugin / "bin"
        if bin_dir.is_dir():
            sources.extend(path for path in sorted(bin_dir.iterdir()) if path.is_file())
    sources = sorted(set(sources), key=lambda p: p.relative_to(plugin).as_posix())
    if not sources:
        raise CheckError(f"cannot measure: no shell source under {plugin}")
    return sources


SYSPATH_INSERT = "sys.path.insert(0, str(Path(__file__).resolve().parent))"


@check
def entries_self_register_on_sys_path() -> None:
    """PYTHONSAFEPATH=1 keeps `uv run --script` from putting the entry's directory on
    sys.path, so a sibling `import vsdd` (B3 and later) only resolves when each entry
    inserts its own directory before any vsdd import (hooks.md 2.2, 2.4)."""
    for name in ("hook.py", "cli.py"):
        text = (PLUGIN / "py" / name).read_text(encoding="utf-8")
        at = text.find(SYSPATH_INSERT)
        expect(at != -1, f"{name} must carry its own sys.path insertion: {SYSPATH_INSERT}")
        head = text[:at]
        expect(
            "import vsdd" not in head and "from vsdd" not in head,
            f"{name} imports the vsdd package before inserting its directory on sys.path",
        )


@check
def shell_syntax() -> None:
    interpreters = [["sh"], ["bash", "--posix"]]
    if shutil.which("dash"):
        interpreters.append(["dash"])
    for script in shell_sources():
        text = script.read_text(encoding="utf-8")
        expect(text.startswith("#!/bin/sh\n"), f"{script.name} must be POSIX sh (#!/bin/sh shebang)")
        for interp in interpreters:
            result = run(interp + ["-n", str(script)])
            expect(
                result.returncode == 0,
                f"{script.name} fails {interp[0]} -n: {result.stderr.strip()}",
            )


@check
def shell_lint() -> None:
    """L-SH: shellcheck passes on the launcher sources. It fails when shellcheck is
    absent: a missing linter must not silently pass the lint tier."""
    shellcheck = shutil.which("shellcheck")
    expect(
        shellcheck is not None,
        "shellcheck is not installed; L-SH requires it (brew install shellcheck)",
    )
    for script in shell_sources():
        result = run([shellcheck, "-s", "sh", "-x", "-P", "SCRIPTDIR", str(script)])
        expect(
            result.returncode == 0,
            f"shellcheck rejected {script.relative_to(NEXT)}:\n{(result.stdout + result.stderr).strip()}",
        )


GENERATED_SUFFIXES = {".pyc", ".pyo", ".swp", ".orig", ".rej"}


@check
def nothing_generated_under_plugin() -> None:
    """The plugin root changes with every version: no runtime or editor droppings
    travel with it (packaging.md 2.3). Bytecode goes to the user's cache via
    PYTHONPYCACHEPREFIX."""
    for path in sorted(PLUGIN.rglob("*")):
        rel = path.relative_to(NEXT)
        expect(path.name != "__pycache__", f"generated directory under the plugin: {rel}")
        expect(path.name != ".DS_Store", f"generated file under the plugin: {rel}")
        expect(path.suffix not in GENERATED_SUFFIXES, f"generated file under the plugin: {rel}")


def _git(arguments: list[str], input_text: str | None = None) -> "subprocess.CompletedProcess":
    """One git call of the ignore-rule reader; git absent is not a crash but
    a cannot-measure (5.1, WR-lint-4)."""
    try:
        return run(["git", *arguments], input=input_text)
    except FileNotFoundError as exc:
        raise CheckError(f"cannot measure: git is not installed: {exc}") from exc


def ignored_shipped_files(next_dir: Path, plugin: Path = PLUGIN) -> None:
    """A shipped file that an ignore rule matches vanishes from every fresh
    clone without warning: next/.gitignore becomes the repository root
    .gitignore at promotion, and the old root ignores an unanchored
    `.mcp.json`. A tree that is no work tree cannot measure (D3)."""
    probe = _git(["-C", str(next_dir), "rev-parse", "--show-toplevel"])
    if probe.returncode != 0:
        raise CheckError(
            f"cannot measure: {next_dir} is not inside a git work tree, so no ignore rule can be "
            "read. Run the checks in a clone or a worktree, not in a copy."
        )
    files = sorted(p.relative_to(next_dir).as_posix() for p in plugin.rglob("*") if p.is_file())
    expect(files, "the plugin directory holds no files")
    result = _git(["-C", str(next_dir), "check-ignore", "-z", "--stdin"],
                  input_text="\0".join(files) + "\0")
    if result.returncode == 1:
        return  # exit 1: no path is ignored
    expect(result.returncode == 0, f"git check-ignore failed: {result.stderr.strip()}")
    ignored = [line for line in result.stdout.split("\0") if line.strip()]
    expect(
        not ignored,
        "shipped files match an ignore rule and would vanish on a fresh clone: "
        + ", ".join(ignored),
    )


@check
def shipped_files_are_not_gitignored() -> None:
    """The check form over this tree (D3): see ignored_shipped_files."""
    ignored_shipped_files(NEXT, PLUGIN)


@check
def shipped_python_is_offline_stdlib() -> None:
    banned = {"socket", "ssl", "http", "urllib", "ftplib", "smtplib", "telnetlib", "xmlrpc"}
    shipped = sorted((PLUGIN / "py").glob("*.py")) + sorted((PLUGIN / "py" / "vsdd").rglob("*.py"))
    for py in shipped:
        tree = ast.parse(py.read_text(encoding="utf-8"))
        names: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names |= {alias.name.split(".")[0] for alias in node.names}
            elif isinstance(node, ast.ImportFrom):
                if node.level == 0 and node.module:
                    names.add(node.module.split(".")[0])
        for name in sorted(names):
            expect(
                name in sys.stdlib_module_names or name == "vsdd",
                f"{py.name} imports {name!r}: shipped Python is standard library only",
            )
            expect(name not in banned, f"{py.name} imports {name!r}: shipped Python never opens a network connection")


def launcher_env(base: Path, **overrides) -> dict:
    env = dict(os.environ)
    env.pop("VSDD_FACTORY_HOOKS", None)
    env["CLAUDE_PROJECT_DIR"] = str(base)
    # ORCH-19: keep the launcher's bytecode out of the person's real cache.
    # Assigned, not defaulted: an inherited XDG_CACHE_HOME must not win.
    cache = base / ".cache"
    cache.mkdir(parents=True, exist_ok=True)
    env["XDG_CACHE_HOME"] = str(cache)
    env.update(overrides)
    return env


def launch(process_args: list[str], base: Path, stdin_text: str = "", **env_overrides):
    return run(
        ["sh", str(PLUGIN / "py" / "launch.sh")] + process_args,
        input=stdin_text,
        cwd=str(base),
        env=launcher_env(base, **env_overrides),
    )


def make_project(tmp: Path, factory: bool = True, legacy: bool = False) -> Path:
    base = tmp / ("factory-project" if factory else "plain-project")
    (base / ".factory").mkdir(parents=True, exist_ok=True)
    if factory:
        (base / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    if legacy:
        (base / ".factory" / "STATE.md").write_text("# pre-1.0 state\n", encoding="utf-8")
    return base


@check
def launcher_inert_outside_factory_projects() -> None:
    """The inert path judged by what it does, not by the clock (WR-team-core-C1-2):
    no factory project -> exit 0, silent, no interpreter started and nothing
    written (hooks-inert: "no uv, no Python, no file created"). The old 500 ms
    wall-clock bound failed only under this machine's load and passed alone."""
    with tempfile.TemporaryDirectory(prefix="vsdd-check-") as td:
        td = Path(td)
        base = make_project(td, factory=False, legacy=False)
        # Stand-in uv, python and python3 ahead of the system's PATH: the inert
        # path must start none of them, and any call lands in the leg's log.
        probe_bin = td / "probe-bin"
        probe_bin.mkdir()
        probe_text = "#!/bin/sh\nprintf '%s\\n' \"$0 $*\" >> \"$VSDD_LAUNCHER_PROBE_LOG\"\nexit 99\n"
        for name in ("uv", "python", "python3"):
            probe = probe_bin / name
            probe.write_text(probe_text, encoding="utf-8")
            probe.chmod(0o755)

        def probe_env_of(log: Path) -> dict:
            return {
                "PATH": f"{probe_bin}{os.pathsep}/usr/bin{os.pathsep}/bin",
                "VSDD_LAUNCHER_PROBE_LOG": str(log),
            }

        def probe_calls(log: Path) -> list[str]:
            if not log.is_file():
                return []
            return [line for line in log.read_text(encoding="utf-8").splitlines() if line.strip()]

        def tree_state(root: Path) -> dict:
            state = {}
            for p in sorted(root.rglob("*")):
                st = p.stat()
                state[p.relative_to(root).as_posix()] = (st.st_size, st.st_mtime_ns)
            return state

        gate_log = td / "probe-gate.log"
        # The environment's own priming — the scratch cache of ORCH-19 — runs
        # before the walk, so the comparison holds the launcher to what it does
        # and not the harness's preparatory mkdir.
        launcher_env(base, **probe_env_of(gate_log))
        started_tree = tree_state(base)
        result = launch(["hook", "gate"], base, stdin_text='{"tool_name":"Bash"}', **probe_env_of(gate_log))
        expect(result.returncode == 0, f"inert gate must exit 0, got {result.returncode}: {result.stderr!r}")
        expect(result.stdout == "", f"inert gate must print nothing on stdout, got {result.stdout!r}")
        expect(result.stderr == "", f"inert gate must print nothing on stderr, got {result.stderr!r}")
        expect(probe_calls(gate_log) == [], "the inert path must start no interpreter "
                                            f"(uv, python, python3), got {probe_calls(gate_log)}")
        expect(tree_state(base) == started_tree, "the inert path must touch nothing under the project")
        # A session inside a linked worktree of an unrelated repository is inert too:
        # the worktree's .git file points at the main checkout, which has no factory state.
        worktree = td / "linked-worktree"
        worktree.mkdir()
        (worktree / ".git").write_text(
            f"gitdir: {td}/main-repo/.git/worktrees/story-x\n", encoding="utf-8"
        )
        (td / "main-repo" / ".git" / "worktrees" / "story-x").mkdir(parents=True)
        worktree_log = td / "probe-worktree.log"
        launcher_env(worktree, **probe_env_of(worktree_log))
        worktree_tree = tree_state(worktree)
        main_tree = tree_state(td / "main-repo")
        result = launch(["hook", "gate"], worktree, stdin_text="{}", **probe_env_of(worktree_log))
        expect(result.returncode == 0 and result.stdout == "" and result.stderr == "",
               "a linked worktree of a non-factory repository must stay inert")
        expect(probe_calls(worktree_log) == [], "the worktree leg of the inert path must start "
                                                f"no interpreter, got {probe_calls(worktree_log)}")
        expect(tree_state(worktree) == worktree_tree and tree_state(td / "main-repo") == main_tree,
               "the worktree leg of the inert path must touch nothing")


@check
def launcher_blocks_without_uv() -> None:
    """uv missing -> exit 2, message names the fix (the loud-failure contract)."""
    with tempfile.TemporaryDirectory(prefix="vsdd-check-") as td:
        base = make_project(Path(td))
        # gate: exit 2 with the fault and the fix on stderr.
        result = launch(
            ["hook", "gate"], base, stdin_text="{}", PATH="/usr/bin:/bin", VSDD_FACTORY_SELFTEST_NO_UV="1"
        )
        expect(result.returncode == 2, f"uv-missing gate must exit 2, got {result.returncode}")
        expect("uv is not installed" in result.stderr, f"gate message must name the fault: {result.stderr!r}")
        expect("brew install uv" in result.stderr, "gate message must name the fix")
        # brief: exit 0 with the fixed down briefing, person and model both told.
        result = launch(
            ["hook", "brief"], base, stdin_text="{}", PATH="/usr/bin:/bin", VSDD_FACTORY_SELFTEST_NO_UV="1"
        )
        expect(result.returncode == 0, f"uv-missing brief must exit 0, got {result.returncode}")
        briefing = json.loads(result.stdout)
        expect("systemMessage" in briefing, "the down briefing must carry a systemMessage")
        expect("gates are down" in briefing["hookSpecificOutput"]["additionalContext"],
               "the down briefing must tell the model the gates are off")
        # notify: silent exit 0.
        result = launch(
            ["hook", "notify"], base, stdin_text="{}", PATH="/usr/bin:/bin", VSDD_FACTORY_SELFTEST_NO_UV="1"
        )
        expect(result.returncode == 0, f"uv-missing notify must exit 0, got {result.returncode}")


def _arm_quarantine(base: Path, rule: str, env: dict | None = None) -> None:
    """Two ``rule.timeout`` lines for ``rule`` in the event log arm the
    quarantine (HD5, ``VSDD_FACTORY_HOOKS_QUARANTINE``): the gate leg's retry
    then skips the rule and measures the launcher and the runner's allow path
    (fix-story-pr-note-C2-1). The lines go where the runner reads them —
    ``VSDD_EVENTS_DIR`` when the launch environment sets one, else
    ``.factory/local/events`` under the project (``events.events_dir_of``).
    The day file's name does not matter: the runner reads the two newest
    ``*.jsonl`` files in the directory, whichever day, local or UTC, their
    names carry."""
    directory = Path((env or {}).get("VSDD_EVENTS_DIR")
                     or base / ".factory" / "local" / "events")
    directory.mkdir(parents=True, exist_ok=True)
    line = json.dumps({"type": "rule.timeout", "rule": rule, "error": "deadline"}) + "\n"
    with (directory / f"{time.strftime('%Y-%m-%d')}.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(line * 2)


@check
def launcher_modes_on_a_live_project() -> None:
    """With uv present: gate allows through the stub runner, cli answers --version."""
    uv = shutil.which("uv")
    if uv is None:
        for candidate in ("/opt/homebrew/bin/uv", "/usr/local/bin/uv"):
            if Path(candidate).is_file():
                uv = candidate
                break
    if uv is None:
        raise CheckError("uv is not installed; install it to run the launcher checks")

    with tempfile.TemporaryDirectory(prefix="vsdd-check-") as td:
        base = make_project(Path(td))
        # A full PreToolUse payload (HD11): the runner reads hook_event_name,
        # and a payload without it is bad input that blocks.
        gate_payload = json.dumps(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Bash",
                "tool_input": {"command": "echo ok"},
                "session_id": "check-session",
                "cwd": str(base),
            }
        )
        # fix-story-pr-note-C2-1: the leg judges what the launcher does — it
        # reaches the runner and the runner's allow path answers for
        # `echo ok` — not whether a rule finishes inside its 4 s wall-clock
        # deadline on a shared machine. A runner_timeout block is the
        # documented answer of a reached runner under load (HD3); the allow
        # is then asserted on a retry with the timed-out rule quarantined
        # (HD5, two fault lines arm the quarantine), so the retry still
        # measures the launcher and the runner's allow path.
        result = launch(["hook", "gate"], base, stdin_text=gate_payload)
        if result.returncode != 0 and "runner_timeout" in result.stderr:
            timed_out = sorted(set(re.findall(r"([\w-]+)/runner_timeout", result.stderr)))
            # The arming goes through the same environment the retry's runner
            # reads, so a VSDD_EVENTS_DIR it names is where the fault lines
            # land (fix-story-pr-note-C2-1).
            for rule in timed_out:
                _arm_quarantine(base, rule, env=launcher_env(base))
            result = launch(
                ["hook", "gate"], base, stdin_text=gate_payload,
                VSDD_FACTORY_HOOKS_QUARANTINE=timed_out[0],
            )
        expect(result.returncode == 0, "gate through the runner must allow `echo ok`, got "
                                       f"{result.returncode}: {result.stderr!r}")

        result = launch(["hook", "brief"], base, stdin_text="{}")
        expect(result.returncode == 0, "brief on a live project must exit 0")

        # The emergency switch silences every mode; brief explains it.
        result = launch(["hook", "gate"], base, stdin_text="{}", VSDD_FACTORY_HOOKS="off")
        expect(result.returncode == 0 and result.stdout == "", "VSDD_FACTORY_HOOKS=off must silence gate")
        result = launch(["hook", "brief"], base, stdin_text="{}", VSDD_FACTORY_HOOKS="off")
        expect(result.returncode == 0 and "VSDD_FACTORY_HOOKS=off" in result.stdout,
               "brief must announce the emergency switch")

        # cli entry: --version through the launcher and through bin/vsdd; the
        # version is the manifest's, never a pin of 1.0.0 (RT-F7).
        wanted = f"vsdd {read_json(PLUGIN / '.claude-plugin' / 'plugin.json')['version']}"
        result = launch(["cli", "--version"], base)
        expect(result.returncode == 0, f"cli --version must exit 0, got {result.returncode}: {result.stderr!r}")
        expect(result.stdout.strip() == wanted, f"unexpected --version output: {result.stdout!r}, wanted {wanted!r}")

        # ORCH-85: the direct bin/vsdd calls run under the scratch cache
        # environment too, as the launch() calls beside them have — the
        # launcher's bytecode belongs under the check's own scratch project,
        # never under the person's real ~/.cache/vsdd-factory.
        result = run([str(PLUGIN / "bin" / "vsdd"), "--version"], cwd=str(base),
                     env=launcher_env(base))
        expect(result.returncode == 0, f"bin/vsdd --version must exit 0, got {result.returncode}: {result.stderr!r}")
        expect(result.stdout.strip() == wanted, f"unexpected bin/vsdd output: {result.stdout!r}, wanted {wanted!r}")

        result = run([str(PLUGIN / "bin" / "vsdd", )], cwd=str(base),
                     env=launcher_env(base))
        expect(result.returncode == 2, f"bin/vsdd with no subcommand must exit 2, got {result.returncode}")

        # Legacy project: inert everywhere except the session-start briefing.
        legacy_base = make_project(Path(td), factory=False, legacy=True)
        result = launch(["hook", "gate"], legacy_base, stdin_text="{}")
        expect(result.returncode == 0 and result.stdout == "", "legacy gate stays inert")
        result = launch(["hook", "brief"], legacy_base, stdin_text="{}")
        expect(result.returncode == 0, "legacy brief must exit 0")
        expect("pre-1.0" in result.stdout, "legacy brief must print the one migration line")


# ---------------------------------------------------------------------------
# B4a: the workflow prelude, its stamped copies, and the generated agent texts
#
# The build (tools/build.py) regenerates the marked sub-blocks inside
# workflow-lib/prelude.js from the roster and the schemas, stamps the prelude
# into every workflow, and stamps the shared block and the severity table into
# every agent file. These checks hold the committed tree to all of that
# (packaging.md 2.5; blueprint 4.14) without duplicating build.py's logic.

B4A_ROSTER_AGENTS = (
    "product-owner", "architect", "ux-designer", "story-writer", "codebase-analyzer",
    "researcher", "spike-runner", "test-writer", "implementer", "verifier",
    "demo-recorder", "technical-writer", "devops", "adversary", "code-reviewer",
    "security-reviewer", "holdout-evaluator", "ui-reviewer", "scenario-reviewer", "clerk",
)

PRELUDE_TABLE_MARKERS = ("// >>> generated:tables", "// <<< generated:tables")
PRELUDE_SCHEMA_MARKERS = ("// >>> generated:schemas", "// <<< generated:schemas")
PRELUDE_STAMP_MARKERS = ("// >>> stamped:prelude", "// <<< stamped:prelude")


def _strip_region(text: str, markers: tuple[str, str]) -> str:
    start = text.find(markers[0])
    end = text.find(markers[1])
    if start < 0 or end < 0:
        return text
    # Trim the seam newlines: the region is replaced wholesale, so the count
    # must measure the prelude's own lines, not the splice offsets.
    return text[:start].rstrip("\n") + "\n\n" + text[end + len(markers[1]):].lstrip("\n")


@check
def roster_parses_and_matches_the_blueprint() -> None:
    """tests/lint/roster.toml: four tiers, the 20 agents, and the two roster overrides."""
    roster = tomllib.loads((NEXT / "tests" / "lint" / "roster.toml").read_text())
    expect(set(roster["tiers"]) == {"planner", "builder", "reviewer", "clerk"}, "roster must have the four tiers")
    expect(roster["tiers"]["clerk"] == {"model": "sonnet", "effort": "low", "color": "yellow"}, "the clerk tier is sonnet at low effort, yellow")
    expect(roster["tiers"]["reviewer"] == {"model": "opus", "effort": "xhigh", "color": "red"}, "the reviewer tier is opus at xhigh, red")
    expect(roster["tiers"]["planner"] == {"model": "fable", "effort": "xhigh", "color": "blue"}, "the planner tier is fable at xhigh, blue")
    expect(roster["tiers"]["builder"] == {"model": "sonnet", "effort": "xhigh", "color": "green"}, "the builder tier is sonnet at xhigh, green")
    expect(set(roster["agents"]) == set(B4A_ROSTER_AGENTS), "roster agents must be the 20 of blueprint 4.3")
    expect(
        roster["overrides"] == {"ingest/map": "builder", "ingest/analyze": "builder"},
        "the roster's [overrides] carries exactly the two ingest inventory stages (D5)",
    )


def _build_module():
    """tools/build.py, loaded fresh: the checks read its constants and mappings."""
    spec = importlib.util.spec_from_file_location("vsdd_build", NEXT / "tools" / "build.py")
    build = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(build)
    return build


@check
def build_is_current() -> None:
    """tools/build.py --check: no stamped or generated copy has drifted."""
    build = _build_module()
    drifted, problems = build.build(check_only=True)
    expect(not problems, "; ".join(problems[:5]))
    expect(not drifted, f"{len(drifted)} file(s) drifted; run tools/build.py: {', '.join(drifted[:5])}")


@check
def prelude_respects_platform_constraints() -> None:
    """Declarations only; no clocks; at most 400 non-generated code lines (packaging.md 2.5)."""
    text = (NEXT / "workflow-lib" / "prelude.js").read_text()
    body = _strip_region(_strip_region(text, PRELUDE_TABLE_MARKERS), PRELUDE_SCHEMA_MARKERS)
    # Drop whole-line comments before searching: the header comment legitimately names the banned calls.
    code = re.sub(r"^\s*//.*$", "", body, flags=re.M)
    for pattern in (r"^import\s", r"^export\s", r"\bDate\.now\(", r"\bMath\.random\(", r"new Date\(\)"):
        expect(re.search(pattern, code, re.M) is None, f"prelude must not contain {pattern}")
    # ORCH-1706: the cap bounds the code the designer writes, so it counts code lines alone;
    # a whole-line comment and a blank line cost nothing.
    counted = [line for line in code.splitlines() if line.strip()]
    expect(
        len(counted) <= 400,
        f"prelude exceeds the cap of 400 code lines ({len(counted)}; whole-line comments and blank lines are not counted)",
    )
    expect(text.count(PRELUDE_STAMP_MARKERS[0]) == 0, "the prelude source must not carry the stamped marker")


@check
def workflow_scripts_have_the_layout_rule_shape() -> None:
    """Line 1 opens meta, a lone } closes it, and exactly one marker pair follows."""
    directories = [PLUGIN / "workflows", NEXT / "tests" / "workflows" / "toys"]
    for directory in directories:
        for path in sorted(directory.glob("*.js")):
            lines = path.read_text().splitlines()
            expect(lines and lines[0] == "export const meta = {", f"{path}: line 1 must open the meta literal")
            closes = [i for i, line in enumerate(lines) if line == "}"]
            expect(closes, f"{path}: the meta object never closes on a lone }} line")
            rest = [line for line in lines[closes[0] + 1:] if line.strip()]
            expect(
                bool(rest) and rest[0].startswith(PRELUDE_STAMP_MARKERS[0]),
                f"{path}: the stamped prelude marker must follow the meta object",
            )
            text = path.read_text()
            expect(text.count(PRELUDE_STAMP_MARKERS[0]) == 1 and text.count(PRELUDE_STAMP_MARKERS[1]) == 1,
                   f"{path}: exactly one stamped marker pair expected")


@check
def agent_texts_are_stamped_variants_of_one_source() -> None:
    """agent-shared.md and severity.md exist, carry the marker contract, and prelude imports nothing."""
    shared = NEXT / "workflow-lib" / "agent-shared.md"
    severity = NEXT / "workflow-lib" / "severity.md"
    expect(shared.is_file() and severity.is_file(), "workflow-lib must ship agent-shared.md and severity.md")
    expect("## Ground rules" in shared.read_text(), "the shared block must open its ground rules")
    for row in ("critical", "high", "medium", "low"):
        expect(row in severity.read_text(), f"the severity table is missing the {row} row")
    # The other two stamped texts have one source each (SL1-53, D5): the clerk's
    # three-line block, and the finding key rule reviewers carry.
    clerk_block = NEXT / "workflow-lib" / "agent-shared-clerk.md"
    keyrule = NEXT / "workflow-lib" / "finding-key.md"
    expect(clerk_block.is_file(), "workflow-lib must ship agent-shared-clerk.md, the clerk's block")
    expect(keyrule.is_file(), "workflow-lib must ship finding-key.md, the reviewers' key rule")
    if clerk_block.is_file():
        text = clerk_block.read_text()
        expect(text.startswith("## Ground rules"), "the clerk's block must open its ground rules")
        expect("Do not interpret, repair or summarise" in text, "the clerk's block carries its one command rule")
    if keyrule.is_file():
        expect("`<category>:<path>:<symbol or clause>`" in keyrule.read_text(), "the key rule names the key's shape")


# ---------------------------------------------------------------------------
# B3: the shared core package, and C1: the result schemas
#
# Real behaviour lives in tests/unit/; these checks cover what the shipped tree
# must look like even before anyone runs pytest.

CORE_MODULES = ("project.py", "config.py", "frontmatter.py", "events.py", "schema.py")


@check
def shared_core_modules_present() -> None:
    pkg = PLUGIN / "py" / "vsdd"
    expect((pkg / "__init__.py").is_file(), "missing py/vsdd/__init__.py")
    for name in CORE_MODULES:
        expect((pkg / name).is_file(), f"missing py/vsdd/{name}")


def roster_platform() -> dict:
    """The roster's [platform] table: the floors, stated once (B6)."""
    return tomllib.loads(ROSTER_PATH.read_text())["platform"]


#: The 51 schemas of the design (wave 2 ORDER section 3, item 2): the 30 shipped
#: at this seam and the 21 the widening's units ship on top of it (the seven
#: prelude literals of item 1 and the fourteen NON_PRELUDE_SCHEMAS rows). One
#: list, held to rewrite/spec/schemas/ by tests/lint/test_seam_2_schema_names.py.
DESIGN_SCHEMAS = frozenset({
    "finding.schema.json",
    "architecture-data.schema.json",
    "gate-result.schema.json",
    "pending-output.schema.json",
    "caller-marker.schema.json",
    "review-data.schema.json",
    "claim.schema.json",
    "fix-data.schema.json",
    "ruling-data.schema.json",
    "holdout-data.schema.json",
    "intake-data.schema.json",
    "implement-data.schema.json",
    "story-unit.schema.json",
    "story-draft-data.schema.json",
    "spike-request.schema.json",
    "spike-finding.schema.json",
    "step-result.schema.json",
    "verdict.schema.json",
    "workflow-result.schema.json",
    "survey.schema.json",
    "checkpoint-result.schema.json",
    "delivery-data.schema.json",
    "wave-gate-data.schema.json",
    "event.schema.json",
    "run-record.schema.json",
    "step-record.schema.json",
    "evidence-record.schema.json",
    "closure-record.schema.json",
    "cycle-record.schema.json",
    "decision-record.schema.json",
    "lock.schema.json",
    "delta-data.schema.json",
    "outline-data.schema.json",
    "module-map-data.schema.json",
    "score-data.schema.json",
    "sweep-data.schema.json",
    "release-result.schema.json",
    "repos-split-result.schema.json",
    "baseline.schema.json",
    "clone.schema.json",
    "config.schema.json",
    "config-fingerprint.schema.json",
    "driver-flag.schema.json",
    "env-result.schema.json",
    "holdout-evaluation.schema.json",
    "job-record.schema.json",
    "notes.schema.json",
    "route-data.schema.json",
    "spike-admission.schema.json",
    "status.schema.json",
    "work-claim.schema.json",
    "workflow-launch.schema.json",
})


#: Whether this interpreter's tokenizer makes f-string tokens (Python 3.12
#: and newer, PEP 701). Where it does not — Python 3.11 itself — the parse
#: at the floor already refuses the 3.12-only field constructs and the
#: reader is not asked.
HAS_FSTRING_TOKENS = hasattr(tokenize, "FSTRING_START")


def fstring_fields_needing_floor(source):
    """The replacement fields of ``source``'s f-strings that Python 3.11
    refuses and Python 3.12 accepts (PEP 701): a list of ``(first line, last
    line, why)``, the why joined from the marks the field carries. The one
    home of the reading, shared by this check and the lint
    tests/lint/test_fix_packet_py311.py (ORCH-583): a field nested in a
    format specification is read as a field of its own, its expression span
    ending at the nested field's own first ``:`` or ``!`` at its depth, and
    a specification nested past Python 3.11's two levels is named
    (fix-packet-py311-C1-1). The fields themselves are read from the
    tokens: a quote, a backslash or a hash in the literal part of a
    string, in a comment outside it or in a specification is another token
    and is never mistaken for a field's. The string's own quote
    (co-final-product-8-C1-3, every open level by co-final-product-8-C2-1)
    is read the way Python 3.11 reads an f-string before it looks into its
    fields, on the source text: from just after the opening quote the
    plain-string rule walks — a backslash takes the next character, and
    the string ends at the first unescaped quote of its kind, the
    character for a one-character quote, the triple for a triple-quoted
    one. When that end falls before the tokenizer's closing quote, the
    field open at that position carries "the string's own quote": between
    the opening and the closing quote of an f-string its own quote can
    stand nowhere but escaped in the literal text or the format
    specification, and the scan sees a quote finished over two tokens — a
    string, or a nested f-string's closing, that ends in the quote
    character and is followed at once by an empty string of it — which no
    one token holds. The rule never asks an f-string's own specification
    about itself — there the escaped quote of a format specification stands
    (co-final-product-8-C1-3), and the escape's backslash is the
    plain-string rule's to step over — so an f-string like ``f"{'\"'}"`` is
    named by the backslash mark alone."""
    if not HAS_FSTRING_TOKENS:
        raise RuntimeError("the tokenizer of Python 3.12 or newer makes the f-string tokens")
    lines = io.StringIO(source).readlines()

    def text(start, end):
        (line1, col1), (line2, col2) = start, end
        if line1 == line2:
            return lines[line1 - 1][col1:col2]
        return lines[line1 - 1][col1:] + "".join(lines[line1:line2 - 1]) + lines[line2 - 1][:col2]

    starts, at = [], 0
    for line in lines:
        starts.append(at)
        at += len(line)

    def offset(position):
        """The source offset of a tokenizer ``(line, column)`` position."""
        line, column = position
        return starts[line - 1] + column

    def own_quote_spot(begin, end, quote, holes=()):
        """Where Python 3.11's plain reading of the f-string ends, on the
        source text: the first unescaped ``quote`` from ``begin`` — the
        character for a one-character quote, the triple for a
        triple-quoted one — a backslash taking the next character, or
        ``None`` when no such end stands before ``end``, the closing
        quote. ``holes`` are spans the walk skips; the breaks table's row
        co-final-product-8-nested-literal-left-out drives it with the
        f-strings nested in the one read, which the ordinary reading reads
        through."""
        i = begin
        while i < end:
            if any(low <= i < high for low, high in holes):
                i += 1
                continue
            if source[i] == "\\":
                i += 2
                continue
            if source.startswith(quote, i):
                return i
            i += 1
        return None

    found, open_strings = [], []
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.FSTRING_START:
            quote = token.string[-3:] if token.string[-3:] in ('"""', "'''") else token.string[-1]
            open_strings.append({
                "quote": quote,
                "begin": offset(token.end),      # just after the opening quote
                "kids": [],
                "frames": [{"depth": 0, "start": None, "expr_end": None,
                            "why": set(), "level": 0}],
                "completed": [],
            })
            continue
        if token.type == tokenize.FSTRING_END:
            done = open_strings.pop()
            spot = own_quote_spot(done["begin"], offset(token.start), done["quote"])
            if spot is not None:
                # the field open at that position carries the mark: the
                # string's own quote (co-final-product-8-C1-3)
                for record in done["completed"]:
                    if record["begin"] <= spot < record["end"]:
                        record["why"].add("the string's own quote")
                        break
            for record in done["completed"]:
                if record["why"]:
                    found.append((record["first"], record["last"],
                                  ", ".join(sorted(record["why"]))))
            if open_strings:
                open_strings[-1]["kids"].append((done["begin"], offset(token.end)))
            continue
        if not open_strings:
            continue
        stack = open_strings[-1]
        top = stack["frames"][-1]
        if token.type == tokenize.OP and token.string in "([{":
            if token.string == "{" and top["start"] is None:
                top["start"], top["expr_end"], top["why"] = token.start, None, set()
                top["depth"] = 1                  # the field's own brace
                continue
            if (token.string == "{" and top["expr_end"] is not None
                    and top["depth"] == 1):
                # a field nested in the format specification: read as a
                # field of its own (fix-packet-py311-C1-1); a field two
                # specifications deep is past Python 3.11's two levels
                stack["frames"].append({"depth": 1, "start": token.start,
                                        "expr_end": None, "why": set(),
                                        "level": top["level"] + 1})
                if stack["frames"][-1]["level"] >= 2:
                    stack["frames"][-1]["why"].add("nested too deeply")
                continue
            top["depth"] += 1
            continue
        if top["depth"] == 0:
            continue                                # the literal part of the string
        if token.type == tokenize.COMMENT:
            top["why"].add("a comment")
        if (token.type == tokenize.OP and top["depth"] == 1 and top["expr_end"] is None
                and token.string in (":", "!")):
            top["expr_end"] = token.start           # the conversion or the format specification begins
        if token.type == tokenize.OP and token.string in ")]}":
            top["depth"] -= 1
            if top["depth"] == 0:
                body = text(top["start"], token.end)
                expression = text(top["start"], top["expr_end"] or token.start)
                why = set(top["why"])
                if len(stack["quote"]) == 1 and "\n" in body:
                    why.add("a line break")
                if "\\" in expression:
                    why.add("a backslash")
                if len(stack["frames"]) > 1:
                    # a nested field's marks roll up into the level-0
                    # field's own: the reader answers one entry a field
                    # spans, as it does for a field of the outer kind
                    stack["frames"][-2]["why"] |= why
                    stack["frames"].pop()
                    continue
                stack["completed"].append({
                    "first": top["start"][0], "last": token.end[0],
                    "begin": offset(top["start"]), "end": offset(token.end),
                    "why": why})
                stack["frames"][-1] = {"depth": 0, "start": None, "expr_end": None,
                                       "why": set(), "level": 0}
    return found


def shipped_package_compiles_on_the_floor(plugin: Path, floor) -> None:
    """One package's ``py`` tree parses at the floor and — where the
    tokenizer makes the f-string tokens — carries no replacement field
    Python 3.11 refuses. The body of the L-PY check, taking the package
    root as its argument so a test can point it at a scratch tree."""
    for py in sorted((plugin / "py").rglob("*.py")):
        source = py.read_text(encoding="utf-8")
        try:
            ast.parse(source, filename=str(py), feature_version=floor)
        except SyntaxError as exc:
            raise CheckError(
                f"{py.relative_to(plugin.parent.parent)} does not parse on "
                f"Python {floor[0]}.{floor[1]}: {exc.msg} (line {exc.lineno})"
            ) from exc
        if HAS_FSTRING_TOKENS:
            for first, last, why in fstring_fields_needing_floor(source):
                span = str(first) if first == last else f"{first}-{last}"
                raise CheckError(
                    f"{py.relative_to(plugin.parent.parent)}:{span}: "
                    f"f-string field Python {floor[0]}.{floor[1]} refuses: {why}"
                )


@check
def python_compiles_on_the_floor() -> None:
    """L-PY: the shipped package parses on the Python floor of
    tests/lint/roster.toml [platform] (packaging.md, assigned to B3). ast
    feature_version refuses syntax newer than the floor, so a 3.12-only
    construct cannot reach a user whose uv resolved 3.11; where the
    tokenizer makes the f-string tokens, the f-string field reader runs
    beside the parse, which feature_version never reaches (ORCH-583)."""
    floor_text = roster_platform()["python_floor"]
    floor = tuple(int(part) for part in floor_text.split("."))
    shipped_package_compiles_on_the_floor(PLUGIN, floor)


def schema_name_problems(shipped: set[str], complete: bool) -> list:
    """The shipped schema names against the design's list ``DESIGN_SCHEMAS``
    (wave 2 ORDER section 3, item 2). As built the check is one-sided: a
    shipped file outside the list is a problem, a listed name whose unit has
    not shipped it yet is not. With ``complete`` the waiting halves hold too:
    every name of the design's list is shipped, and every name the build's
    mappings cover has its shipped file (``tools/build.py``'s
    ``_mapping_problems``, two-sided)."""
    problems: list[str] = []
    extra = shipped - DESIGN_SCHEMAS
    if extra:
        problems.append(
            "shipped schemas outside the design's list DESIGN_SCHEMAS: "
            + ", ".join(sorted(extra))
            + "; a new schema is added to rewrite/spec/schemas/ first, then to "
            "DESIGN_SCHEMAS and to LITERAL_NAMES or NON_PRELUDE_SCHEMAS in tools/build.py"
        )
    if complete:
        missing = DESIGN_SCHEMAS - shipped
        if missing:
            problems.append(
                "design schemas with no shipped file, COMPLETE holds the other half: "
                + ", ".join(sorted(missing))
            )
        problems.extend(_build_module()._mapping_problems(complete=True))
    return problems


@check
def schemas_are_the_single_source() -> None:
    """Every shipped schema parses, is draft 2020-12, and its $id matches the
    file name; every $ref resolves to a sibling schema file; and the shipped
    set stays within the design's schema list (wave 2 ORDER section 3, item 2):
    a listed name not yet shipped is no problem — its unit is coming — while a
    shipped file outside the list is one."""
    schemas = sorted((PLUGIN / "schemas").glob("*.schema.json"))
    expect(schemas, "no schemas shipped")
    shipped = {p.name for p in schemas}
    problems = schema_name_problems(shipped, COMPLETE)
    expect(not problems, "; ".join(problems))
    names: set[str] = set()
    texts: dict[str, str] = {}
    for path in schemas:
        schema = read_json(path)
        expect(
            schema.get("$schema") == "https://json-schema.org/draft/2020-12/schema",
            f"{path.name} must declare the draft 2020-12 meta-schema",
        )
        expect(schema.get("$id") == path.name, f"{path.name} must carry its file name as $id")
        expect(isinstance(schema.get("type"), str), f"{path.name} must type its root")
        names.add(path.name)
        texts[path.name] = json.dumps(schema)
    for name, text in texts.items():
        start = 0
        while True:
            at = text.find('"$ref": "', start)
            if at == -1:
                break
            end = text.find('"', at + 9)
            target = text[at + 9 : end]
            expect(target in names, f"{name}: $ref {target!r} does not resolve to a shipped schema")
            start = end


@check
def schema_fixtures_exist_and_round_trip() -> None:
    """Every schema has valid and invalid fixtures, and the shipped checker
    agrees with both sides (C1's guarantee, exercised without pytest)."""
    sys.dont_write_bytecode = True  # the plugin tree must stay free of __pycache__
    sys.path.insert(0, str(PLUGIN / "py"))
    from vsdd.schema import load_registry, validate  # noqa: E402

    fixtures = NEXT / "tests" / "unit" / "fixtures" / "schemas"
    registry = load_registry(PLUGIN / "schemas")
    expect(bool(registry), "the schema registry is empty")
    for name in sorted(registry):
        stem = name[: -len(".schema.json")]
        directory = fixtures / stem
        expect(directory.is_dir(), f"no fixture directory for {name}")
        valid = sorted(directory.glob("valid_*.json"))
        invalid = sorted(directory.glob("invalid_*.json"))
        expect(valid, f"no valid fixture for {name}")
        expect(invalid, f"no invalid fixture for {name}")
        for path in valid:
            instance = read_json(path)
            errors = validate(instance, registry[name], registry)
            expect(not errors, f"valid fixture {path.name} fails {name}: {errors}")
        for path in invalid:
            instance = read_json(path)
            errors = validate(instance, registry[name], registry)
            expect(errors, f"invalid fixture {path.name} unexpectedly passes {name}")
            sidecar = path.parent / (path.stem + ".expect.txt")
            expect(sidecar.is_file(), f"invalid fixture {path.name} lacks its {sidecar.name} sidecar")
            expected = sidecar.read_text(encoding="utf-8").strip()
            rendered = "\n".join(str(e) for e in errors)
            expect(expected in rendered, f"{sidecar.name}: {expected!r} not in {rendered!r}")


@check
def frontmatter_reader_smoke() -> None:
    """The shipped reader parses a representative flat block and refuses a
    construct outside the subset (hooks.md 2.4)."""
    sys.dont_write_bytecode = True  # the plugin tree must stay free of __pycache__
    sys.path.insert(0, str(PLUGIN / "py"))
    from vsdd.frontmatter import FrontmatterError, parse  # noqa: E402

    meta = parse("---\nid: S-9.01\nstatus: draft\ncontracts: [BC-9.02.001]\n---\nbody")
    expect(
        meta == {"id": "S-9.01", "status": "draft", "contracts": ["BC-9.02.001"]},
        "the frontmatter reader misparsed a flat block",
    )
    try:
        parse("---\nratio: 1.5\n---\n")
    except FrontmatterError:
        pass
    else:
        raise CheckError("frontmatter reader accepted a float outside the subset")


@check
def relayed_outputs_require_every_property() -> None:
    """A command a script relays prints every field of its output schema on
    every exit (topics/result-schemas.md), so set(required) == set(properties)
    for each relayed output schema: a missing required field is a field the
    script reads into the void (CATCHUP-R3). A relayed name no unit ships yet
    is skipped (wave 2 ORDER section 3, item 3): the unit that ships it owes
    the relay rule, and until then there is no file to read."""
    relayed = (
        "survey",
        "checkpoint-result",
        "delivery-data",
        "story-unit",
        "wave-gate-data",
        "pending-output",
        "release-result",
        "repos-split-result",
    )
    for name in relayed:
        path = PLUGIN / "schemas" / f"{name}.schema.json"
        if not path.is_file():
            if COMPLETE:
                expect(
                    False,
                    f"{name}.schema.json is relayed by a script and not shipped: "
                    "the relay rule needs the schema file",
                )
            continue  # not shipped yet; listed so the arriving schema cannot dodge the rule
        schema = read_json(path)
        properties = set(schema.get("properties") or {})
        required = set(schema.get("required") or [])
        expect(
            required == properties,
            f"{name}.schema.json: the relay rule needs required == properties; "
            f"missing from required: {sorted(properties - required)}, not a property: {sorted(required - properties)}",
        )


def _without_descriptions(node):
    """A copy of a schema node with every description annotation dropped."""
    if isinstance(node, list):
        return [_without_descriptions(x) for x in node]
    if not isinstance(node, dict):
        return node
    return {k: _without_descriptions(v) for k, v in node.items() if k != "description"}


def _property(schema_name: str, prop: str):
    schema = read_json(PLUGIN / "schemas" / f"{schema_name}.schema.json")
    return _without_descriptions((schema.get("properties") or {}).get(prop))


@check
def composed_schemas_match_their_sources() -> None:
    """The compositions the old prelude built from $ref are copied by hand
    between the shipped files (CATCHUP-R9); each copied property must equal its
    source property, descriptions aside, so one side cannot change alone."""
    for prop in ("status", "progress", "decisions", "next"):
        expect(
            _property("checkpoint-result", prop) == _property("workflow-result", prop),
            f"checkpoint-result.{prop} has drifted from workflow-result.{prop}",
        )
    expect(
        _property("survey", "next") == _property("workflow-result", "next"),
        "survey.next has drifted from workflow-result.next",
    )
    gate_props = read_json(PLUGIN / "schemas" / "gate-result.schema.json").get("properties") or {}
    for prop in gate_props:
        expect(
            _property("gate-result", prop) == _property("wave-gate-data", prop),
            f"wave-gate-data.{prop} has drifted from gate-result.{prop}",
        )


def spec_markdown() -> list[tuple[str, Path]]:
    """The design's Markdown pages the two spec readers judge (RT-F8), each
    with its label: every ``*.md`` under ``SPEC_DIR`` while the spec stands;
    after cutover step X8, when the copies of the design's directories stand
    under ``tests/design`` (its ``MANIFEST.toml``'s ``dirs``) and the spec is
    gone, every ``*.md`` under ``tests/design``. Neither, or copies holding
    no page: cannot measure (``CheckError``), never a silent pass."""
    if SPEC_DIR.is_dir():
        pages = sorted(SPEC_DIR.rglob("*.md"))
        expect(pages, f"cannot measure: the spec at {SPEC_DIR} holds no Markdown page")
        return [(f"rewrite/spec/{path.relative_to(SPEC_DIR).as_posix()}", path) for path in pages]
    copies = NEXT / "tests" / "design"
    manifest = copies / "MANIFEST.toml"
    dirs = tomllib.loads(manifest.read_text(encoding="utf-8")).get("dirs", []) if manifest.is_file() else []
    expect(
        any((copies / str(name)).is_dir() for name in dirs),
        f"cannot measure: no spec at {SPEC_DIR} and no copy of the design under tests/design "
        "(cutover step X8 makes the copies before rewrite/ goes: "
        "uv run --no-sync python -B tests/design/fill.py --write)",
    )
    pages = sorted(copies.rglob("*.md"))
    expect(pages, "cannot measure: the copies of the design under tests/design hold no Markdown page")
    return [(f"tests/design/{path.relative_to(copies).as_posix()}", path) for path in pages]


@check
def spec_literals_are_the_generated_set() -> None:
    """Every S_* identifier in a spec code block or a workflow body is a literal
    the build generates from <plugin>/schemas/*.schema.json (CATCHUP-R1): a
    ported script that names a deleted composite must fail here, not with a
    ReferenceError on the platform."""
    spec = importlib.util.spec_from_file_location("vsdd_build_check", NEXT / "tools" / "build.py")
    build = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(build)
    generated = set(build.LITERAL_NAMES.values())
    token_re = re.compile(r"(?<![A-Za-z0-9_])(S_[A-Z0-9_]+)(?![A-Za-z0-9_])")
    fence_re = re.compile(r"^```", re.M)

    def fenced_code_blocks(text: str):
        parts = fence_re.split(text)
        for part in parts[1::2]:  # odd slices are inside fences
            yield part

    offenders: dict[str, set] = {}

    for label, path in spec_markdown():
        text = path.read_text(encoding="utf-8")
        found = {t for block in fenced_code_blocks(text) for t in token_re.findall(block)}
        unknown = found - generated
        if unknown:
            offenders.setdefault(label, set()).update(unknown)

    for path in build._workflow_files():
        text = path.read_text()
        start, end = text.find("// >>> stamped:prelude"), text.find("// <<< stamped:prelude")
        body = text[:start] + text[end + len("// <<< stamped:prelude"):] if start >= 0 and end >= 0 else text
        unknown = set(token_re.findall(body)) - generated
        if unknown:
            offenders.setdefault(str(path), set()).update(unknown)

    expect(
        not offenders,
        "S_* names that are not generated literals: "
        + "; ".join(f"{p}: {sorted(n)}" for p, n in sorted(offenders.items())),
    )


CHECKPOINT_CALL_RE = re.compile(r"(vsdd checkpoint[^\n`]*)")
FENCE_SPLIT_RE = re.compile(r"^```", re.M)


def _checkpoint_problems(call: str, in_fence: bool) -> list[str]:
    """One invocation against commands/checkpoint.md's syntax,
    `vsdd checkpoint <workflow> --run <id> [--outcome failed]` (--json last). The
    script texts' conditional, `${failed ? ' --outcome failed' : ''}`, is resolved
    first; any other interpolation is a value placeholder."""
    call = re.sub(r"\$\{failed[^}]*' --outcome failed'[^}]*\}", " --outcome failed", call)
    call = re.sub(r"\$\{[^}]*\}", "V", call)
    tokens = call.replace("[", " ").replace("]", " ").split()
    rest = tokens[2:] if tokens[:2] == ["vsdd", "checkpoint"] else []
    if not rest:
        return []  # the command named with nothing invoked
    if rest[0] == "brief":
        return []  # the brief variant: [[command:checkpoint-brief]], no --run
    if not in_fence and not any(token.startswith("--") for token in rest):
        return []  # a prose mention ("vsdd checkpoint releases it"), no invocation to grammar
    problems: list[str] = []
    i = 1
    while i < len(rest):
        token = rest[i]
        if token == "--run":
            if i + 1 >= len(rest):
                problems.append("--run carries no run id")
                break
            i += 2
            continue
        if token == "--outcome":
            value = rest[i + 1] if i + 1 < len(rest) else ""
            if value != "failed":
                problems.append(f"--outcome must be failed, got {value!r} (commands/checkpoint.md)")
            i += 2
            continue
        if token == "--json":
            break  # the command ends here; the rest of the line is the script's JS
        if token.startswith("--"):
            problems.append(
                f"flag {token!r} is not in the syntax `vsdd checkpoint <workflow> --run <id> "
                "[--outcome failed]`"
            )
            i += 1
            continue
        problems.append(f"unexpected argument {token!r}")
        i += 1
    return problems


@check
def checkpoint_calls_match_the_signature() -> None:
    """Every `vsdd checkpoint` invocation in a spec file or a toy body matches
    commands/checkpoint.md (P3SEAM-10, P3COV-10, CATCHUP-R10): a `--subject` a
    parser would refuse, or an `--outcome` other than failed, stalls the closing
    command and holds the run's lock. Inside a fenced code block or a toy body
    every call is grammar-checked; in prose only a candidate that carries flags is
    one, so a mention of the command is never mistaken for an invocation."""
    sources: list[tuple[str, str, bool]] = []
    for label, path in spec_markdown():
        sources.append((label, path.read_text(encoding="utf-8"), True))
    for path in sorted((NEXT / "tests" / "workflows" / "toys").glob("*.js")):
        sources.append((f"next/tests/workflows/toys/{path.name}", path.read_text(), False))
    problems: list[str] = []
    for label, text, is_markdown in sources:
        if is_markdown:
            # Fence-split: the odd slices are inside ``` pairs and are code.
            slices = FENCE_SPLIT_RE.split(text)
            segments = [(segment, index % 2 == 1) for index, segment in enumerate(slices)]
        else:
            segments = [(text, True)]
        for segment, fenced in segments:
            for match in CHECKPOINT_CALL_RE.finditer(segment):
                for problem in _checkpoint_problems(match.group(1), fenced):
                    problems.append(f"{label}: {problem} (in {match.group(1)!r})")
    expect(not problems, "; ".join(problems[:10]))


PRODUCT_CLASS_KEYS = ["tests", "harness", "ci", "repo-config", "manifests", "docs", "source"]


def policy_constants() -> dict:
    """The person-only and governed subcommands, read from the code that
    enforces them (GG-3): ``vsdd.rules.gate_guard.HUMAN_ONLY`` and
    ``vsdd.rules.merge_guard.GOVERNED`` are the single copies."""
    if str(PLUGIN / "py") not in sys.path:
        sys.path.insert(0, str(PLUGIN / "py"))
    from vsdd.rules.gate_guard import HUMAN_ONLY
    from vsdd.rules.merge_guard import GOVERNED

    return {"HUMAN_ONLY": tuple(HUMAN_ONLY), "GOVERNED": tuple(GOVERNED)}


# ---------------------------------------------------------------------------
# CI-F2: the one home of the design's files, before and after the promotion

#: The first home wins: release-tools copies the design's tables and fixtures
#: under next/tests/design/ (CI-F2); until then they are read from the spec.
DESIGN_DIRS = (NEXT / "tests" / "design", SPEC_DIR)


def design_path(rel: str, dirs: tuple[Path, ...] = DESIGN_DIRS) -> Path:
    """The design file ``rel``, from the first home that holds it. Neither
    home: cannot measure (``CheckError``)."""
    for base in dirs:
        candidate = base / rel
        if candidate.exists():
            return candidate
    raise CheckError(
        f"cannot measure: the design file {rel} is in neither next/tests/design nor rewrite/spec"
    )


@check
def policy_tables_are_consistent() -> None:
    """The three shipped policy tables (C2) parse and cross-reference: a wall
    row may only name classes, vsdd groups, and command families the design's
    command-families table defines, every row denies the runs class, the
    person-only and governed constants are the single copies in the design's
    tables/callers.toml, and the reveals vocabulary is the artifact registry's."""
    policy_dir = PLUGIN / "py" / "vsdd" / "policy"
    artifacts = tomllib.loads((policy_dir / "artifacts.toml").read_text())
    classes = tomllib.loads((policy_dir / "classes.toml").read_text())
    walls = tomllib.loads((policy_dir / "walls.toml").read_text())

    computed = {"own-worktree", "project", "tmp", "outside"}
    class_names = {name for name in classes if name != "_product"} | computed
    groups = walls.get("callers", {})
    rows = {
        name: row
        for name, row in walls.items()
        if isinstance(row, dict) and name not in ("callers", "reveals")
    }
    expect("main" in rows and "other" in rows, "walls.toml must carry the main and other rows")
    kinds = {name for name, row in artifacts.items() if isinstance(row, dict)}

    for name, row in rows.items():
        for key in ("read_deny", "read_allow", "write"):
            unknown = {str(grant).split(":")[0] for grant in row.get(key, [])} - class_names
            expect(
                not unknown,
                f"walls.toml [{name}] {key} names undefined path classes: {sorted(unknown)}",
            )
        unknown_groups = set(row.get("vsdd", [])) - set(groups)
        expect(
            not unknown_groups,
            f"walls.toml [{name}] holds undefined vsdd groups: {sorted(unknown_groups)}",
        )
        expect(
            "runs" in row.get("read_deny", []),
            f"walls.toml [{name}] does not deny the runs class (wall W3, every row)",
        )

    for name, row in rows.items():
        expect(
            "relaxed_by" not in row or name == "main",
            f"walls.toml [{name}] carries relaxed_by; only the main row may (decision D6)",
        )
        if name.startswith("vsdd-factory:") and name not in (
            "vsdd-factory:spike-runner", "vsdd-factory:clerk"
        ):
            expect(
                row.get("dispatch") == ["vsdd-factory:spike-runner"],
                f"walls.toml [{name}] must dispatch the spike runner and nothing else",
            )
    command_families = set(
        tomllib.loads(design_path("tables/command-families.toml").read_text())["families"]
    ) | {"*"}
    for name, row in rows.items():
        unknown = set(row.get("commands", [])) - command_families
        expect(
            not unknown,
            f"walls.toml [{name}] commands name undefined command families: {sorted(unknown)} "
            "(tables/command-families.toml is the one list of family names)",
        )

    measure_holders = {n for n, r in rows.items() if "measure" in r.get("vsdd", [])}
    expect(
        measure_holders == {"vsdd-factory:clerk"},
        f"only the clerk's row holds the measure group: {sorted(measure_holders)}",
    )
    # The person-only and governed constants have one home each since the hook
    # rules ship: the code the gates run (GG-3). The design's tables/callers.toml
    # is prose now; the shipped tables are held to the shipped constants.
    human_only = set(policy_constants()["HUMAN_ONLY"])
    governed = set(policy_constants()["GOVERNED"])
    granted_subcommands = {sub for members in groups.values() for sub in members}
    expect(
        not human_only & granted_subcommands,
        "a [callers] group carries a person-only subcommand: "
        + ", ".join(sorted(human_only & granted_subcommands)),
    )
    for gov in sorted(governed):
        expect(
            any(entry == gov or gov.startswith(entry) for entry in granted_subcommands),
            f"the governed subcommand {gov!r} matches no granted group entry, so merge-guard's "
            "route list would bite on nothing",
        )
    expect(not governed & human_only, "a subcommand is both person-only and governed")

    for key, revealed in walls.get("reveals", {}).items():
        if key.startswith("list "):
            kind = key[len("list "):]
            expect(
                kind in kinds,
                f"reveals key {key!r} matches no artifact kind in artifacts.toml",
            )
        unknown = set(revealed) - class_names
        expect(not unknown, f"reveals key {key!r} names undefined classes: {sorted(unknown)}")

    for name in PRODUCT_CLASS_KEYS:
        row = classes.get(name)
        expect(isinstance(row, dict), f"classes.toml is missing the {name} class")
        expect(
            str(row.get("from_config", "")).startswith("paths."),
            f"classes.toml [{name}] must take its globs from the project configuration",
        )
    precedence = classes.get("_product", {}).get("precedence", [])
    expect(
        precedence == PRODUCT_CLASS_KEYS,
        f"classes.toml [_product] precedence must be {PRODUCT_CLASS_KEYS}, got {precedence}",
    )
    expect(
        precedence.index("tests") < precedence.index("source"),
        "the precedence must resolve tests before source, or src/**/tests.rs is source",
    )


@check
def event_schema_is_the_shipped_file() -> None:
    """The event log's schema is the shipped JSON file, loaded by the writer
    (CATCHUP-R15): the file is the single source, the log's line admits what the
    launcher writes, and the documented type list lives in its table."""
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(PLUGIN / "py"))
    from vsdd.events import EVENT_SCHEMA  # noqa: E402

    shipped = read_json(PLUGIN / "schemas" / "event.schema.json")
    expect(
        EVENT_SCHEMA == shipped,
        "py/vsdd/events.py must load its schema from plugins/vsdd-factory/schemas/event.schema.json "
        "(an inline copy has drifted from the shipped file)",
    )
    expect(
        shipped.get("properties", {}).get("session_id", {}).get("type") == ["string", "null"],
        "the event schema must admit the launcher's null session_id",
    )


# ---------------------------------------------------------------------------
# The command: check.py [static | e2e-smoke] (CI-F1, packaging/check-command.md)
#
# With no word the three tiers run, each whatever the one before gave. A step
# that cannot measure fails the tier (D3). e2e-smoke runs the smoke runner
# (ES-1) and answers with the runner's own exit.


def _run_registry() -> bool:
    """Every registered check, printed as today. True when all passed."""
    failures: list[tuple[str, str]] = []
    for fn in REGISTRY:
        name = fn.__name__
        try:
            fn()
        except CheckError as exc:
            failures.append((name, str(exc)))
            print(f"FAIL {name}: {exc}")
        except AssertionError as exc:
            failures.append((name, str(exc)))
            print(f"FAIL {name}: {exc}")
        except Exception as exc:  # noqa: BLE001 - a check crash is a failure, not a traceback for the reader
            failures.append((name, f"{type(exc).__name__}: {exc}"))
            print(f"FAIL {name}: {type(exc).__name__}: {exc}")
        else:
            print(f"PASS {name}")
    print(f"{len(REGISTRY) - len(failures)}/{len(REGISTRY)} checks passed"
          + ("" if not failures else f" ({len(failures)} failed)"))
    return not failures


RUFF_SCOPE = ("plugins/vsdd-factory/py", "tools")


def ruff_findings(root: Path = NEXT) -> list:
    """Ruff over the shipped Python and the two tools (D2), as the JSON list of
    findings. Anything but exit 0 (clean) or 1 (findings) with a JSON list of
    objects cannot measure (5.1). The child has no time limit and a closed
    standard input (3.1)."""
    paths = [str(root / rel) for rel in RUFF_SCOPE]
    result = subprocess.run(
        [sys.executable, "-m", "ruff", "check", "--no-cache", "--output-format", "json"] + paths,
        capture_output=True, text=True, check=False, cwd=str(root), stdin=subprocess.DEVNULL,
    )
    if result.returncode not in (0, 1):
        raise CheckError(
            f"cannot measure: ruff exited {result.returncode}: {(result.stderr or result.stdout).strip()[:400]}"
        )
    try:
        findings = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise CheckError(f"cannot measure: ruff printed no JSON list: {exc}") from exc
    if not isinstance(findings, list):
        raise CheckError("cannot measure: ruff printed no JSON list of objects")
    return findings


def ruff_problems(findings, known, root: Path = NEXT) -> list[str]:
    """The findings outside ``RUFF_KNOWN`` (D2): a file-and-code pair passes
    while its count is at most the table's ``known[file][code]``; a pair the
    table lacks fails. The message counts and lists only the findings of the
    failing pairs, their paths relative to the root ruff ran on. LINT-F1
    carries the cleaning to the owners."""
    counted: dict = {}
    for finding in findings:
        rel = _under_root(root, finding["filename"])
        bucket = counted.setdefault(rel, {})
        bucket[finding["code"]] = bucket.get(finding["code"], 0) + 1
    failing_pairs = {
        (rel, code)
        for rel, codes in counted.items()
        for code, count in codes.items()
        if count > int((known.get(rel) or {}).get(code, 0))
    }
    problems: list[str] = []
    for rel, codes in sorted(counted.items()):
        for code, count in sorted(codes.items()):
            allowed = int((known.get(rel) or {}).get(code, 0))
            if allowed == 0:
                problems.append(f"{rel}: {code} is not in RUFF_KNOWN")
            elif count > allowed:
                problems.append(f"{rel}: {count} x {code}, over the RUFF_KNOWN count of {allowed}")
    if problems:
        failing = [
            (rel, finding)
            for finding in findings
            for rel in [_under_root(root, finding["filename"])]
            if (rel, finding["code"]) in failing_pairs
        ]
        problems.extend(f"{rel}:{f['location']['row']}: {f['code']} {f['message']}" for rel, f in failing)
        problems.append(
            f"ruff: {len(failing)} finding(s) outside RUFF_KNOWN. See them: "
            "uv run --no-sync ruff check --no-cache " + " ".join(RUFF_SCOPE)
        )
    return problems


def _under_root(root: Path, filename: str) -> str:
    """The finding's path relative to the root ruff ran on; a finding outside
    it keeps its absolute path."""
    path = Path(filename)
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


#: The findings ruff reports on the tree today, made by the builder with
#: `uv run --no-sync python -m ruff check --no-cache --output-format json` over
#: the scope (D2, held current both ways by D18: every row is a finding ruff
#: reports at that count, and every finding is a row). Empty since
#: origin-refusals' sync round (2026-12-04): the one row of LINT-F1's
#: cleaning, the binding `stored =` of rules/step_results.py, went with that
#: unit's change of the call. T15 holds the table both ways.
RUFF_KNOWN: dict = {}


def _run_ruff() -> bool:
    try:
        findings = ruff_findings()
    except CheckError as exc:
        print(f"FAIL ruff: {exc}")
        return False
    problems = ruff_problems(findings, RUFF_KNOWN)
    for problem in problems:
        print(problem)
    if problems:
        print("FAIL ruff: findings outside RUFF_KNOWN")
        return False
    return True


_PYTEST_BASE = [
    "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
    "--deselect", "tests/lint/test_check.py::TestRepositoryChecks::test_every_registered_check",
]


def _run_pytest_suite(lint: bool) -> bool:
    """The pytest tier: the lint suite for `static` (D1: it deselects the test
    that runs this registry again), everything but it for `unit`. The child has
    no time limit (3.1). A run that was interrupted, died of an internal or
    usage error, collected nothing, or could not start at all cannot measure
    (5.1); a run whose tests failed did measure."""
    command = [sys.executable] + _PYTEST_BASE
    if lint:
        command.append("tests/lint")
    else:
        command.append("--ignore-glob=tests/lint/*")
    result = subprocess.run(
        command, capture_output=True, text=True, check=False, cwd=str(NEXT),
        stdin=subprocess.DEVNULL,
    )
    if result.returncode != 0:
        tail = (result.stdout + result.stderr).strip().splitlines()[-10:]
        print("\n".join(tail))
        if "No module named pytest" in (result.stdout + result.stderr):
            print("FAIL pytest: cannot measure: pytest is not installed")
            return False
        why = {
            2: "the run was interrupted",
            3: "pytest stopped on an internal error",
            4: "pytest answered a usage error",
            5: "no test file was collected",
        }.get(result.returncode)
        if why is not None:
            print(f"FAIL pytest: cannot measure: {why}")
            return False
        print("FAIL pytest: the test run failed")
        return False
    return True


def _run_node_suite() -> bool:
    """The `workflows` tier: node --test over the workflow and conformance
    suites (ci.md 3.2). The child has no time limit (3.1). Either list empty,
    or node absent: cannot measure."""
    workflow_files = sorted(str(p.relative_to(NEXT)) for p in (NEXT / "tests" / "workflows").glob("*.test.mjs"))
    conformance_files = sorted(str(p.relative_to(NEXT)) for p in (NEXT / "tests" / "conformance").glob("*.test.mjs"))
    if not workflow_files or not conformance_files:
        print("FAIL node: cannot measure: a test glob matched nothing")
        return False
    try:
        result = subprocess.run(
            ["node", "--test"] + workflow_files + conformance_files,
            capture_output=True, text=True, check=False, cwd=str(NEXT),
            stdin=subprocess.DEVNULL,
        )
    except FileNotFoundError:
        print("FAIL node: cannot measure: node is not installed")
        return False
    if result.returncode != 0:
        tail = (result.stdout + result.stderr).strip().splitlines()[-10:]
        print("\n".join(tail))
        print("FAIL node: the workflow suite failed")
        return False
    return True


def _run_gen_reference() -> bool:
    """The reference pages are held current by their generator (package D2):
    ``--check`` exits 0, drift is named and fails, and with the generator
    missing, or measuring anything but drift, the step cannot measure."""
    script = NEXT / "tools" / "gen_reference.py"
    if not script.is_file():
        print("FAIL gen_reference: cannot measure: tools/gen_reference.py is missing")
        return False
    result = subprocess.run(
        [sys.executable, "-B", str(script), "--check"],
        capture_output=True, text=True, check=False, cwd=str(NEXT),
        stdin=subprocess.DEVNULL,
    )
    if result.returncode == 1:
        print((result.stdout + result.stderr).strip())
        print("FAIL gen_reference: the generated reference pages have drifted")
        return False
    if result.returncode != 0:
        print(f"FAIL gen_reference: cannot measure: tools/gen_reference.py exited {result.returncode}")
        return False
    return True


#: The smoke runner (ES-1): the command `check.py e2e-smoke` runs it as a
#: child and answers with its exit. The runner is `e2e-smoke`'s (package E1);
#: until that unit ships it, the step refuses with the remedy printed.
SMOKE_RUNNER = NEXT / "tests" / "e2e" / "smoke" / "run.py"

#: The exits `check.py e2e-smoke` answers with, the runner's own codes (3.2):
#: the word after `check: e2e-smoke` for each code. docs-contrib's
#: `tf::check_exits` reads the keys.
SMOKE_EXITS: dict[int, str] = {0: "passed", 1: "failed", 2: "refused", 130: "interrupted"}


def _smoke() -> int:
    """Run the smoke runner as a child and return its exit, one of
    ``SMOKE_EXITS``' keys. The child runs with ``-B``, a closed standard
    input, the output inherited, no argument and no time limit (3.1). The
    parent ignores SIGINT while the child runs and restores its handler
    after: Ctrl-C sends the signal to the whole foreground group, and the
    runner's own interrupt path -- stopping its sessions and writing its
    report -- is what answers with exit 130; a parent that took the
    KeyboardInterrupt would cut that path short with a kill. The runner's
    exit is the step's; an exit outside the table, or a child that cannot
    start, cannot measure (exit 1); the runner absent is a refusal that
    names the package which ships it (exit 2). The last line of each path
    is the table of 3.2's."""
    if not SMOKE_RUNNER.is_file():
        print(
            "check.py e2e-smoke cannot run: tests/e2e/smoke/run.py is absent "
            "(package E1). Nothing was run."
        )
        return 2
    try:
        child = subprocess.Popen(
            [sys.executable, "-B", str(SMOKE_RUNNER)],
            cwd=str(NEXT),
            stdin=subprocess.DEVNULL,
        )
    except OSError as exc:
        print(f"FAIL e2e-smoke: cannot measure: the runner cannot start: {exc}")
        return 1
    previous = signal.getsignal(signal.SIGINT)
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    try:
        code = child.wait()
    finally:
        signal.signal(signal.SIGINT, previous)
    if code not in SMOKE_EXITS:
        print(
            f"FAIL e2e-smoke: cannot measure: the runner exited {code}, "
            f"outside the exits of SMOKE_EXITS {sorted(SMOKE_EXITS)}"
        )
        return 1
    if code == 2:
        print("check: e2e-smoke refused: see the runner's line above")
    else:
        print(f"check: e2e-smoke {SMOKE_EXITS[code]}")
    return code


def _static() -> bool:
    steps = (
        ("registry", _run_registry),
        ("ruff", _run_ruff),
        ("pytest", lambda: _run_pytest_suite(lint=True)),
        ("gen_reference", _run_gen_reference),
    )
    return _run_steps(steps)


def _unit() -> bool:
    return _run_steps((("pytest", lambda: _run_pytest_suite(lint=False)),))


def _workflows() -> bool:
    return _run_steps((("node", _run_node_suite),))


def _run_steps(steps) -> bool:
    ok = True
    for name, step in steps:
        try:
            passed = step()
        except CheckError as exc:
            print(f"FAIL {name}: {exc}")
            passed = False
        except Exception as exc:  # noqa: BLE001 - a step crash is a failure, not a traceback
            print(f"FAIL {name}: {type(exc).__name__}: {exc}")
            passed = False
        ok = ok and passed
    return ok


#: The real table of tiers. `main(tiers=...)` replaces it in the tests.
TIERS = {"static": _static, "unit": _unit, "workflows": _workflows}


def _finish(results) -> int:
    """The last line and the exit code, on every path."""
    words = ", ".join(f"{name}{' passed' if ok else ' failed'}" for name, ok in results)
    print(f"check: {words}")
    return 0 if all(ok for _, ok in results) else 1


def main(argv: list[str] | None = None, *, tiers=None) -> int:
    """`check.py [static | e2e-smoke]`. No word: the three tiers, each run
    whatever the one before gave. `static` runs the static tier alone;
    e2e-smoke runs the smoke runner and answers with its exit (3.2); an
    unknown or a second word -- which takes the tiers' own names, `unit` and
    `workflows` too -- exits 2."""
    words = list(sys.argv[1:] if argv is None else argv)
    if len(words) > 1 or (words and words[0] not in ("static", "e2e-smoke")):
        print("usage: check.py [static | e2e-smoke]")
        return 2
    if words and words[0] == "e2e-smoke":
        return _smoke()
    table = TIERS if tiers is None else tiers
    results = []
    for name in (words or ["static", "unit", "workflows"]):
        results.append((name, bool(table[name]())))
    return _finish(results)


if __name__ == "__main__":
    sys.exit(main())
