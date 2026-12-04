#!/usr/bin/env python3
r"""Generates the repository-root workflow .github/workflows/next.yml from
next/.github/workflows/ci.yml (decision D39, answer 15; the one file the
rewrite creates outside next/; deleted at cutover step X3).

While the rewrite lives on its branch, the root workflow runs the jobs of
ci.yml on every push of rewrite/v1, with next/ as the working directory of
every run step.  ci.yml is written for the layout after the cutover, where
next/ is the repository root.  The generated file differs from ci.yml in
exactly these places, and nowhere else:

  - the first comment line gives way to a header comment;
  - `name:` is `next` (the old root workflow is `ci` as well);
  - `on:` is a single push, of rewrite/v1 or of a branch check/<n> (pushed
    to see every hosted leg before a landing) -- no pull_request, and no
    workflow_dispatch: GitHub documents that a workflow_dispatch trigger
    only works from the default branch, which this file is not on;
  - the concurrency group's `ci-` prefix becomes `next-`;
  - `defaults.run` gains `working-directory: next`;
  - `uses:` steps get their workspace paths prefixed or relocated, from the
    action table below: setup-node reads `.nvmrc` at the workspace root and
    has no working-directory input, so its value becomes `next/.nvmrc`;
    setup-uv has a `working-directory` input, which the generator adds as
    `next` so that its version search (`uv.toml`, then `pyproject.toml`) and
    its cache globs see what they see after the cutover.

Note: setup-node v7 also starts npm caching by itself when a `package.json`
at the workspace root carries a `packageManager` or `devEngines` field, and
neither that read nor its lock-file search has a relocation input.  The
generator cannot see a file ci.yml does not name: when a Node project file
first lands under next/, regenerate the root file before the next push.

HOW IT DECIDES WHAT IT MAY CARRY -- the text rules above write the output,
so every other line stays byte for byte as ci.yml has it; but the text rules
alone do not make the output safe.  Before anything is written, two checks
on PARSED documents must pass.  Both load through a subclass of PyYAML's
safe loader that reads every scalar mapping key as its raw text, the way
GitHub does (`on` stays "on", `yes` stays "yes": PyYAML alone would fold
them into one boolean), and that refuses a duplicated mapping key (PyYAML
keeps the last one silently).  Quoting, flow style, indentation and key
order then no longer matter to safety, because the parser normalises them.

THE SOURCE SCAN -- a walk of the parsed source.  Every refusal exits 2,
names the place as a path in the document (jobs.unit.steps[3].with.cache)
and, where the parser's node marks give it, the line, and says what a person
must decide.  It refuses:

  a. a top-level key outside name, on, permissions, concurrency, defaults,
     env, jobs; a concurrency group that does not begin `ci-`; anything
     under `defaults` but `run`, and anything under `run` but `shell` (so a
     working-directory there is refused);
  b. in a job: a `defaults:` key; a `uses:` key at job level (a reusable
     workflow call); on any step a `working-directory` key; a step's `uses:`
     that is a local action (`./...`) or `docker://...`; an action (the text
     before @) the action table does not know; a `with:` key the table does
     not list for that action, or one it marks refuse -- the table keeps its
     kinds: plain (carried), prefix (a workspace path: the value must be a
     plain relative path with no `..` segment, no leading `next/`, and
     becomes next/<value>), wd (the action resolves it against its own
     working-directory input: carried), refuse.  For actions/checkout the
     keys path, repository and sparse-checkout are refuse: a person decides,
     and today's ci.yml uses none.  For astral-sh/setup-uv a
     working-directory already in the source is refuse.  The rule about
     setup-node's `cache` without `cache-dependency-path` stays;
  c. a mapping key named `volumes` anywhere under jobs, at any depth;
  d. any string anywhere in the document, keys and values, run texts and
     `if:` expressions among them, that holds `hashFiles(` in any letter
     case, `github.workspace` or `github['workspace']` in any letter case,
     or `GITHUB_WORKSPACE`;
  e. a line of a run text that holds the word `git`: the stripped line is
     searched for the word -- `git` not part of a longer word and not after
     a dot -- so `/usr/bin/git`, `\git`, `$(git ...`, `"git"`, `${GIT:-git}`
     and `git-lfs` all count, while `.git`, `github`, `gitk` and `legit` do
     not; a false hit (`--git-dir`, `git=1`) costs a person a look.  A `#`
     does not always start a shell comment (`${VAR#prefix}`, `$#`, a URL
     fragment), so the line is not cut at one: a comment that mentions git
     is flagged too.  The assignment in `G=git; $G status` is flagged (the
     word stands on the line); indirection whose value is spelled elsewhere
     (`$G` from an env: block, `run: ${{ matrix.cmd }}`), and letters spliced
     apart (`g"it"`), are not.  An interpreter call is caught only when the
     word git stands on the line: `python3 -c 'subprocess.run(["git", ...])'`
     is, `python3 -c 'subprocess.run([program])'` is not.  Excepted: lines in
     REVIEWED_GIT_LINES (below, a frozenset of exact stripped lines, the
     union of one named set a job of ci.yml: six lines of the job git-floor
     since 2026-12-02, four of the job team since 2026-12-03).  A git command's paths may be relative to the repository's top
     level, which on this branch is not the working directory; a person
     reads the line and adds it to REVIEWED_GIT_LINES if it behaves the same
     from next/.  No other analysis of run texts is made.

Besides the shapes above, the scan refuses, wherever the parser sees them:
a duplicated mapping key -- GitHub reads every mapping key as a string, so
`on:` and `"on":` are one key written twice, not two -- and a `<<` merge key
(not supported by GitHub Actions).  A `concurrency:` that is not a mapping
is refused as well: the prefix rule needs a `group:` key to prefix.  Job ids
PyYAML alone would fold into one boolean (`yes`, `on`, `off`, `no`, `null`)
need no refusal: the loader reads every scalar mapping key as its raw text,
the way GitHub does, so they stay the distinct jobs they are.

The scan refuses nothing because of how something is spelled, and nothing
that the list above does not name: a block-style matrix of quoted strings, a
`ports:` list, `runs-on:` as a list, a `container:` with image and options,
`services:` without volumes, a matrix include entry that holds a container
value, and run lines such as `uv lock --check`, `python3 -B tools/build.py
--check`, `node --check x.mjs` or `jq --raw-output` are all carried.

THE OUTPUT PROOF -- from the parsed source the generator computes, on the
data, the document the output must be: name next; on exactly
{push: {branches: [rewrite/v1, check/**]}}; the group with next- for ci-;
defaults.run.working-directory next; for each setup-uv step
with.working-directory next; each prefix value with next/ before it;
everything else equal.  Anchors and aliases are read the way GitHub
documents them, as copies: the expected document is computed on an unshared
tree (each alias an independent copy), and identical edits the rules queue
at several alias sites are applied once.  It then parses the text the text
rules wrote, with the same loader, and if the two documents differ in any
way it exits 2 and writes nothing: the text rules did not produce the
document they must -- the source has a shape they do not handle and they
must be extended.  So a flow-style step, a name-first step, a quoted key, an
odd indent or anything else the rules mishandle can never reach the file:
either the rules handle it and the proof passes, or the generator refuses.

A source with a carriage return or a tab is refused, and a block scalar or a
comment is never rewritten.

Needs PyYAML where the generator runs (it is pinned in next/pyproject.toml).
Run from anywhere:

  python3 -B rewrite/tools/gen_next_yml.py                  # write the file
  python3 -B rewrite/tools/gen_next_yml.py --check          # 0 current / 1 stale / 2 refusal

Arguments: --source (default next/.github/workflows/ci.yml under the
repository this script lies in), --out (default .github/workflows/next.yml
there), --check (write nothing; compare instead).
"""
from __future__ import annotations

import argparse
import difflib
import math
import re
import shlex
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DEFAULT_SOURCE = REPO / "next" / ".github" / "workflows" / "ci.yml"
DEFAULT_OUT = REPO / ".github" / "workflows" / "next.yml"

BRANCH = "rewrite/v1"
# 2026-12-03, by the user's word of that day: a branch `check/<n>` is pushed so that the hosted runners show every
# leg (the macOS legs above all, which no local machine of the rewrite runs) BEFORE a landing; it carries the tree
# a landing would make and is thrown away afterwards. The concurrency group holds the ref, so a check branch's
# run and the trunk's never cancel each other.
CHECK_BRANCHES = "check/**"
BRANCHES = [BRANCH, CHECK_BRANCHES]
WORKING_DIRECTORY = "next"

HEADER = (
    "# Generated by rewrite/tools/gen_next_yml.py from next/.github/workflows/ci.yml; not edited by hand.",
    "# Decision D39, answer 15; deleted at cutover step X3.",
)

ON_BLOCK = (
    "on:",
    "  push:",
    f"    branches: [{BRANCH}, '{CHECK_BRANCHES}']",
)

GROUP_PREFIX_FROM = "ci-"
GROUP_PREFIX_TO = "next-"

TOP_LEVEL_KEYS = {"name", "on", "permissions", "concurrency", "defaults", "env", "jobs"}

# A prefixed value must be a plain relative path in the parsed data: anything
# else (an absolute path, a `..` segment, a `next/` prefix, an expression, a
# multi-line block scalar, a path with escapes) the scan refuses, because the
# text rules prefix unconditionally and could not be shown to do it rightly.
_PLAIN_PATH = re.compile(r"[A-Za-z0-9._/+-]+\Z")

# Workspace-root references, whatever their letter case: the runner's
# expression engine registers its functions and context properties without
# regard to case, so `hashFiles`, `HashFiles` and `HASHFILES` all reach it.
_HASHFILES = re.compile(r"hashfiles\s*\(", re.IGNORECASE)
_GITHUB_WORKSPACE = re.compile(
    r"github\s*(?:\.\s*workspace\b|\[\s*'workspace'\s*\]|\[\s*\"workspace\"\s*\])",
    re.IGNORECASE,
)

# Reviewed git lines: exact stripped lines of run texts that a person has
# read and found to behave the same with next/ as working directory.  A refusal
# of (e) above names this set.
#
# 2026-12-02, the six lines of ci.yml's job `git-floor` (team-sync, finding WR-team-sync-14), each read by the
# orchestrating session at the landing of forty-four levels and CONFIRMED BY THE USER on 2026-12-02 (12:39): none names a
# path relative to the repository's top level. Two are no git command at all (a line of package names for
# apt-get; a mkdir of absolute directories, where the word stands in /srv/git); two ask the version; one makes a
# bare repository at an absolute path; one echoes a URL into $GITHUB_ENV. Each behaves the same from next/.
REVIEWED_GIT_FLOOR: frozenset[str] = frozenset({
    "git openssh-client openssh-server ca-certificates",
    "git --version",
    "git --version | grep -E '^git version 2\\.34(\\.[0-9]+)?$'",
    'mkdir -p /root/.ssh "$HOME/.ssh" /run/sshd /srv/git',
    "git init -q --bare /srv/git/probe.git",
    'echo "VSDD_SSHD_URL=ssh://root@127.0.0.1/srv/git/probe.git" >> "$GITHUB_ENV"',
})

# 2026-12-03, the four lines of ci.yml's job `team` (unit team-harness), read by the orchestrating session and
# CONFIRMED BY THE USER on 2026-12-03 (15:35, shown to them word for word): a line of package names for apt-get
# in the bare container of the leg linux-git-floor, the version asked into a variable, and the two arms of the
# `case` that fail the leg unless it is macOS or that leg with git 2.34. None names a path; each behaves the
# same from next/.
REVIEWED_TEAM: frozenset[str] = frozenset({
    "apt-get install -y -q --no-install-recommends git openssh-server ca-certificates curl",
    'have="$(git --version)"',
    'macos:* | linux-git-floor:"git version 2.34."*) echo "$have" ;;',
    '*) echo "This leg must run git 2.34, the floor of team use; it has: $have"; exit 1 ;;',
})

# Each reviewed set under the job of ci.yml whose run lines it holds: the generator's tests hold every set to the
# matched run lines of its job, so a line that leaves the job, or a line reviewed for no job, fails there.
REVIEWED_BY_JOB: dict[str, frozenset[str]] = {
    "git-floor": REVIEWED_GIT_FLOOR,
    "team": REVIEWED_TEAM,
}

# What the rule (e) reads: the union. A refusal names this set.
REVIEWED_GIT_LINES: frozenset[str] = frozenset().union(*REVIEWED_BY_JOB.values())

# The word `git` on a run line: not part of a longer word, not after a dot --
# so `/usr/bin/git`, `\git`, `$(git ...`, `"git"`, `${GIT:-git}` and `git-lfs`
# all match, while `.git`, `github`, `gitk` and `legit` do not.
_GIT_WORD = re.compile(r"(?<![\w.])git(?!\w)")

# Behaviour of every documented `with:` key of the actions ci.yml uses, read
# from each action's action.yml at the ref ci.yml pins (v6 of checkout, the
# pinned commit of setup-uv, v7 of setup-node):
#   "prefix"  the value is a path under the workspace root; the generated step
#             reads it under next/ (the action has no working-directory input).
#   "wd"      the action resolves the value against its own working-directory
#             input, and the generator inserts working-directory: next, so the
#             value is carried unchanged.
#   "plain"   not a workspace path; carried unchanged.
#   "refuse"  a key a person must decide about (checkout's path, repository
#             and sparse-checkout; setup-uv's own working-directory).
#   "outside" a path the step reads outside the workspace: carried unchanged
#             when the value starts with `~/` (the runner's home, which the
#             action expands itself), refused in every other spelling (a
#             relative value would be a workspace path, which the generated
#             step would have to read under next/; a person must decide).
ACTIONS: dict[str, dict[str, str]] = {
    "actions/checkout": {
        "allow-unsafe-pr-checkout": "plain",
        "clean": "plain",
        "filter": "plain",
        "fetch-depth": "plain",
        "fetch-tags": "plain",
        "github-server-url": "plain",
        "lfs": "plain",
        "path": "refuse",
        "persist-credentials": "plain",
        "ref": "plain",
        "repository": "refuse",
        "set-safe-directory": "plain",
        "sparse-checkout": "refuse",
        "sparse-checkout-cone-mode": "plain",
        "ssh-key": "plain",
        "ssh-known-hosts": "plain",
        "ssh-strict": "plain",
        "ssh-user": "plain",
        "submodules": "plain",
        "show-progress": "plain",
        "token": "plain",
    },
    "astral-sh/setup-uv": {
        "activate-environment": "plain",
        "add-problem-matchers": "plain",
        "cache-dependency-glob": "wd",
        "cache-local-path": "wd",
        "cache-python": "plain",
        "cache-suffix": "plain",
        "checksum": "plain",
        "download-from-astral-mirror": "plain",
        "enable-cache": "plain",
        "github-token": "plain",
        "ignore-empty-workdir": "plain",
        "ignore-nothing-to-cache": "plain",
        "manifest-file": "plain",
        "no-project": "plain",
        "prune-cache": "plain",
        "python-arch": "plain",
        "python-version": "plain",
        "quiet": "plain",
        "require-checksums": "plain",
        "resolution-strategy": "plain",
        "restore-cache": "plain",
        "save-cache": "plain",
        "tool-bin-dir": "wd",
        "tool-dir": "wd",
        "venv-path": "wd",
        "version": "plain",
        "version-file": "wd",
        "working-directory": "refuse",
    },
    # v4 of upload-artifact (its action.yml at the tag, read on 2026-12-04: seven
    # inputs). The unit e2e-smoke brings the first use: the job e2e-smoke uploads
    # ~/smoke/report.json, a file under the runner's home and not the workspace.
    "actions/upload-artifact": {
        "compression-level": "plain",
        "if-no-files-found": "plain",
        "include-hidden-files": "plain",
        "name": "plain",
        "overwrite": "plain",
        "path": "outside",
        "retention-days": "plain",
    },
    "actions/setup-node": {
        "architecture": "plain",
        "cache": "plain",  # refused unless the step also sets cache-dependency-path
        "cache-dependency-path": "prefix",
        "check-latest": "plain",
        "mirror": "plain",
        "mirror-token": "plain",
        "node-version": "plain",
        "node-version-file": "prefix",
        "package-manager-cache": "plain",
        "registry-url": "plain",
        "scope": "plain",
        "token": "plain",
    },
}


def import_yaml():
    """The one import the generator needs beyond the standard library."""
    import yaml
    return yaml


def require_yaml(command_tail: str = ""):
    try:
        return import_yaml()
    except ImportError:
        tail = f" {command_tail}" if command_tail else ""
        print("gen_next_yml.py: PyYAML is not importable; remedy: cd next &&"
              f" uv run --no-sync python -B ../rewrite/tools/gen_next_yml.py{tail}",
              file=sys.stderr)
        raise SystemExit(2)


def make_loader(yaml):
    """PyYAML's safe loader with two GitHub-facing adjustments.

    Every scalar mapping key is constructed as its raw text, the way GitHub
    reads keys: `on` stays "on", `yes` stays "yes" -- PyYAML alone would fold
    `on`, `yes` and `true` into one boolean and silently drop all but the
    last of two job ids so folded, and the proof would then be blind to a
    rule's missed edit in the dropped job.  And a duplicated key is refused
    (PyYAML keeps the last one silently); since the comparison is on the raw
    text, `on` and `"on"` are one key written twice.
    """

    class _DuplicateKey(Exception):
        pass

    class Loader(yaml.SafeLoader):
        def construct_mapping(self, node, deep=False):
            mapping = {}
            for key_node, value_node in node.value:
                if isinstance(key_node.value, str):
                    key = key_node.value
                else:
                    key = self.construct_object(key_node, deep=True)
                value = self.construct_object(value_node, deep=deep)
                try:
                    duplicate = key in mapping
                except TypeError:
                    raise yaml.constructor.ConstructorError(
                        "while constructing a mapping", node.start_mark,
                        "found an unhashable key; GitHub Actions mapping keys"
                        " are strings", key_node.start_mark)
                if duplicate:
                    raise _DuplicateKey(
                        f"duplicate mapping key `{key}` at line"
                        f" {key_node.start_mark.line + 1}")
                mapping[key] = value
            return mapping

    return Loader, _DuplicateKey


class Refusals:
    """Collected refusals; each names the place as a document path and a line."""

    def __init__(self, source: str) -> None:
        self.source = source
        self.list: list[str] = []

    def add(self, path: str, line: int | None, message: str) -> None:
        at = f"{self.source}:{line}" if line is not None else self.source
        self.list.append(f"{at}: {path}: {message}")

    def raise_if_any(self) -> None:
        if self.list:
            for line in dict.fromkeys(self.list):  # one line per distinct refusal
                print(f"gen_next_yml.py: refusal: {line}", file=sys.stderr)
            raise SystemExit(2)


# --------------------------------------------------------------- the source scan

def _pairs(node):
    return node.value if isinstance(node.value, list) else []


def _entry_map(node) -> dict:
    """The mapping node's pairs keyed by the keys' raw text.  Reached only
    after the scan, which refuses a duplicated key, so no spelling collapses
    onto another."""
    return {(_text(k) or "?"): (k, v) for k, v in _pairs(node)}


def _text(node) -> str | None:
    """The string of a scalar node (the raw text: `on` and `"on"` are both `on`)."""
    if node is not None and node.value is not None and isinstance(node.value, str):
        return node.value
    return None


def _content_end(node) -> int:
    """The 0-based last line that holds content of this node."""
    if isinstance(node.value, str) and node.style in ("|", ">"):
        return node.end_mark.line - 1
    kids: list = []
    if isinstance(node.value, list):
        if hasattr(node, "tag") and node.tag.endswith("map"):
            for k, v in node.value:
                kids.extend([k, v])
        else:
            kids = list(node.value)
    if not kids:
        return node.start_mark.line
    return max(_content_end(k) for k in kids)


def _scan_mapping_keys(node, path: str, ref: Refusals) -> None:
    """A duplicated key and a `<<` merge key, wherever the parser sees them.

    GitHub reads every mapping key as a string, so `on:` and `"on":` are one
    key written twice, not two keys (PyYAML would read the bare word as the
    boolean True and keep both silently).
    """
    seen: set[str] = set()
    for k, _v in _pairs(node):
        key = _text(k)
        if key is None:
            continue
        if key == "<<":
            ref.add(f"{path}.<<", k.start_mark.line + 1,
                    "`<<` merge keys are not supported by GitHub Actions; a person must decide")
        elif key in seen:
            ref.add(f"{path}.{key}", k.start_mark.line + 1,
                    f"`{key}` is written twice (GitHub reads mapping keys as strings, whatever their quoting): one key, two spellings; a person must decide")
        seen.add(key)


def _walk_strings(node, path: str, ref: Refusals, under_jobs: bool, is_run: bool = False) -> None:
    """Rules (c), (d) and (e) on the walk: every string, keys and values, and
    a duplicated or merge key at every mapping."""
    if isinstance(node.value, str):
        s = node.value
        line = node.start_mark.line + 1
        if _HASHFILES.search(s):
            ref.add(path, line, "`hashFiles(` globs from the workspace root whatever the working directory; a person must decide how the line reads after the cutover")
        if _GITHUB_WORKSPACE.search(s):
            ref.add(path, line, "`github.workspace` is the workspace root, which shifts to next/ at the cutover; a person must decide")
        if "GITHUB_WORKSPACE" in s:
            ref.add(path, line, "`GITHUB_WORKSPACE` is the workspace root, which shifts to next/ at the cutover; a person must decide")
        if is_run:
            _scan_git_lines(node, path, ref)
    if isinstance(node.value, list):
        if node.tag.endswith("map"):
            _scan_mapping_keys(node, path, ref)
            for k, v in _pairs(node):
                key = _text(k)
                if under_jobs and key == "volumes":
                    ref.add(f"{path}.{key}", k.start_mark.line + 1, "`volumes:` maps host paths, which shift with the workspace root; a person must decide")
                _walk_strings(k, f"{path}.{key}", ref, under_jobs)
                _walk_strings(v, f"{path}.{key}", ref, under_jobs, is_run=key == "run")
        else:
            for i, item in enumerate(node.value):
                _walk_strings(item, f"{path}[{i}]", ref, under_jobs)


def _scan_git_lines(node, path: str, ref: Refusals) -> None:
    """Rule (e): a line of a run text that holds the word git, unless reviewed.

    The whole stripped line is searched, not a cut at the first `#`: a `#`
    starts a shell comment only at the start of a word and outside quotes,
    and `${VAR#prefix}`, `$#` and URL fragments sit on the same line as the
    git call that uses them.  A comment that mentions git is therefore
    flagged too, and pays a person a look.
    """
    s = node.value
    base = node.start_mark.line
    offset = 1 if node.style in ("|", ">") else 0
    for i, raw in enumerate(s.split("\n")):
        stripped = raw.strip()
        if _GIT_WORD.search(stripped) and stripped not in REVIEWED_GIT_LINES:
            ref.add(path, base + offset + i + 1,
                    f"a git command (`{stripped}`): a git command's paths may be relative to the repository's top level, which on this branch is not the working directory; a person reads the line and adds it to REVIEWED_GIT_LINES if it behaves the same from next/")


def _check_uses(value_node, path: str, ref: Refusals) -> str | None:
    """The step's uses: action, or None when refused; names the path."""
    where = f"{path}.uses"
    line = value_node.start_mark.line + 1
    s = _text(value_node)
    if s is None:
        ref.add(where, line, "a `uses:` that is not a string; a person must decide")
        return None
    s = s.strip()
    if s.startswith("docker://"):
        ref.add(where, line, "a `docker://` action runs a container image whose paths a person must weigh; a person must decide")
        return None
    if s.startswith("./") or s.startswith("../") or s == ".":
        ref.add(where, line, "a local action (`./...`) resolves against the workspace root; a person must decide")
        return None
    action = _action_of(s)
    if action not in ACTIONS:
        ref.add(where, line, f"action `{action}` is not in the generator's table; read its action.yml and add its with: keys")
        return None
    return action


def _scan_with(with_node, action: str, path: str, ref: Refusals) -> None:
    table = ACTIONS[action]
    seen: set[str] = set()
    cache_node = None
    for k, v in _pairs(with_node):
        key = _text(k)
        if key is None:
            continue
        seen.add(key)
        kind = table.get(key, "unknown")
        where = f"{path}.with.{key}"
        if kind == "unknown":
            ref.add(where, k.start_mark.line + 1, f"`{key}` is not a documented with: key of `{action}`; read the action's action.yml and add it to the table")
        elif kind == "refuse":
            ref.add(where, k.start_mark.line + 1, f"`{key}` of `{action}` needs a person's decision (the generator cannot relocate it); a person must decide")
        elif kind == "outside":
            s = _text(v)
            if s is None or not s.startswith("~/") or "\n" in s or ".." in s.split("/") or "${{" in s:
                ref.add(where, k.start_mark.line + 1, f"`{key}` of `{action}` is carried only as one path under the runner's home (`~/...`, no `..` segment, no expression); any other value may be a workspace path, which the generated step would read under `{WORKING_DIRECTORY}/`; a person must decide")
        elif kind == "prefix":
            s = _text(v)
            if (s is None or s.startswith("/")
                    or not _PLAIN_PATH.fullmatch(s)
                    or s == WORKING_DIRECTORY or s.startswith(WORKING_DIRECTORY + "/")
                    or ".." in s.split("/")):
                ref.add(where, k.start_mark.line + 1, f"`{key}` of `{action}` must be a plain relative workspace path, with no `..` segment, no leading `{WORKING_DIRECTORY}/`, and no surrounding space (`{v.value!r}`); a person must decide")
        if key == "cache":
            cache_node = k
    if action == "actions/setup-node" and "cache" in seen and "cache-dependency-path" not in seen:
        line = cache_node.start_mark.line + 1 if cache_node is not None else with_node.start_mark.line + 1
        ref.add(f"{path}.with.cache", line,
                "`cache` of setup-node without `cache-dependency-path` searches for the lock file at the workspace root; a person must decide")


def _scan_document(root, ref: Refusals) -> None:
    if root is None or not isinstance(root.value, list) or not root.tag.endswith("map"):
        ref.add("$", None, "the document is not a mapping; a person must decide")
        return
    _scan_mapping_keys(root, "$", ref)
    for key_node, value in _pairs(root):
        key = _text(key_node)
        if key is None:
            ref.add("$", key_node.start_mark.line + 1,
                    "a non-string top-level key; a person must decide")
            continue
        if key not in TOP_LEVEL_KEYS:
            ref.add(key, key_node.start_mark.line + 1,
                    f"unknown top-level key `{key}`; a person must decide")
        if key == "concurrency":
            _scan_concurrency(value, key, ref)
            _walk_strings(value, key, ref, under_jobs=False)
        elif key == "defaults":
            _scan_defaults(value, key, ref)
            _walk_strings(value, key, ref, under_jobs=False)
        elif key == "jobs":
            _scan_jobs(value, ref)
        else:
            _walk_strings(value, key, ref, under_jobs=False)


def _scan_concurrency(node, path: str, ref: Refusals) -> None:
    if not isinstance(node.value, list) or not node.tag.endswith("map"):
        ref.add(path, node.start_mark.line + 1,
                "the concurrency group the generator prefixes is not a mapping; a person must decide")
        return
    grouped = False
    for k, v in _pairs(node):
        if _text(k) == "group":
            grouped = True
            s = _text(v)
            if s is None or not s.strip().startswith(GROUP_PREFIX_FROM):
                ref.add(f"{path}.group", v.start_mark.line + 1, f"the concurrency group does not start with `{GROUP_PREFIX_FROM}`: `{s!r}`; a person must decide")
    if not grouped:
        ref.add(path, node.start_mark.line + 1,
                "the concurrency block holds no `group`; the generator's prefix rule needs one; a person must decide")


def _scan_defaults(node, path: str, ref: Refusals) -> None:
    if not isinstance(node.value, list) or not node.tag.endswith("map"):
        ref.add(path, node.start_mark.line + 1,
                "`defaults:` is not a mapping; the generator cannot add defaults.run.working-directory to it; a person must decide")
        return
    for k, v in _pairs(node):
        key = _text(k)
        if key != "run":
            ref.add(f"{path}.{key}", k.start_mark.line + 1, f"`{key}` under `defaults`: only `run` is allowed; a person must decide")
            continue
        if not isinstance(v.value, list) or not v.tag.endswith("map"):
            ref.add(f"{path}.run", v.start_mark.line + 1,
                    "`defaults.run` is not a mapping; the generator cannot add a working-directory to it; a person must decide")
            continue
        for rk, rv in _pairs(v):
            rkey = _text(rk)
            if rkey != "shell":
                ref.add(f"{path}.run.{rkey}", rk.start_mark.line + 1, f"`{rkey}` under `defaults.run`: only `shell` is allowed (the generator adds the working-directory); a person must decide")


def _scan_jobs(node, ref: Refusals) -> None:
    if not isinstance(node.value, list) or not node.tag.endswith("map"):
        ref.add("jobs", node.start_mark.line + 1, "`jobs:` is not a mapping; a person must decide")
        return
    for job_key, job in _pairs(node):
        jid = _text(job_key) or "?"
        path = f"jobs.{jid}"
        if not isinstance(job.value, list) or not job.tag.endswith("map"):
            ref.add(path, job.start_mark.line + 1, "the job is not a mapping; a person must decide")
            continue
        entries = _entry_map(job)
        for jkey, (jk, _jv) in entries.items():
            if jkey == "defaults":
                ref.add(f"{path}.defaults", jk.start_mark.line + 1, "a job-level `defaults:`: whether the workflow-level working-directory survives it is not settled by the documentation; a person must decide")
            elif jkey == "uses":
                ref.add(f"{path}.uses", jk.start_mark.line + 1, "a job-level `uses:` is a reusable workflow call; a person must decide")
        steps = entries.get("steps")
        if steps is not None:
            _scan_steps(steps[1], f"{path}.steps", ref)
        _walk_strings(job, path, ref, under_jobs=True)


def _scan_steps(node, path: str, ref: Refusals) -> None:
    if not isinstance(node.value, list) or node.tag.endswith("map"):
        ref.add(path, node.start_mark.line + 1, "`steps:` is not a list; a person must decide")
        return
    for i, step in enumerate(node.value):
        spath = f"{path}[{i}]"
        if not isinstance(step.value, list) or not step.tag.endswith("map"):
            ref.add(spath, step.start_mark.line + 1, "the step is not a mapping; a person must decide")
            continue
        entries = _entry_map(step)
        for skey, (sk, _sv) in entries.items():
            if skey == "working-directory":
                ref.add(f"{spath}.{skey}", sk.start_mark.line + 1, "`working-directory:` on a step: the generator inserts the defaults.run one; an explicit one needs a person's decision")
        action = None
        if "uses" in entries:
            action = _check_uses(entries["uses"][1], spath, ref)
        with_entry = entries.get("with")
        if with_entry is not None and action is not None:
            if isinstance(with_entry[1].value, list) and with_entry[1].tag.endswith("map"):
                _scan_with(with_entry[1], action, spath, ref)


# ------------------------------------------------------------------ the text rules

def _comment_tail(raw: str, from_col: int) -> str:
    """The trailing `# ...` of a rewritten line, spacing preserved."""
    at = raw.find("#", from_col)
    if at == -1:
        return ""
    spaces = len(raw[:at]) - len(raw[:at].rstrip(" "))
    return " " * spaces + raw[at:]


def _root_pair(root, name: str):
    for k, v in _pairs(root):
        if _text(k) == name:
            return k, v
    return None


def _mapping_value(node, name: str):
    """The value node of `name` in a mapping node, or None."""
    for k, v in _pairs(node):
        if _text(k) == name:
            return v
    return None


def _action_of(uses: str) -> str:
    """The owner/repository of a `uses:` value, lower-cased, before the @."""
    return uses.strip().partition("@")[0].strip().lower()


def _collect_ops(root, lines: list[str]) -> list[tuple[int, int, tuple[str, ...]]]:
    """Edits as (start, end_exclusive, replacement lines) over source lines.

    The parser's node marks give each rule its coordinates in the text, so
    the rules place their edits however the source spells the key: quoted,
    flow style, name-first, at another indent.  A rule that cannot place its
    edit stays silent: the output proof catches the shortfall.  Aliases make
    one node reachable from several places; identical edits are collapsed
    downstream, in generate().
    """
    ops: list[tuple[int, int, tuple[str, ...]]] = []

    # the header, in place of the first comment line (or above the first line)
    if lines and lines[0].lstrip().startswith("#"):
        ops.append((0, 1, tuple(HEADER)))
    else:
        ops.append((0, 0, tuple(HEADER)))

    # name
    pair = _root_pair(root, "name")
    if pair is not None:
        k, v = pair
        line = k.start_mark.line
        tail = _comment_tail(lines[line], v.start_mark.column)
        ops.append((line, line + 1, (" " * k.start_mark.column + "name: next" + tail,)))

    # the on: block, replaced whole
    pair = _root_pair(root, "on")
    if pair is not None:
        k, v = pair
        ops.append((k.start_mark.line, _content_end(v) + 1, tuple(ON_BLOCK)))

    # the concurrency group's prefix
    pair = _root_pair(root, "concurrency")
    if pair is not None:
        _, cval = pair
        for k, v in _pairs(cval):
            if _text(k) == "group" and isinstance(v.value, str):
                line = v.start_mark.line
                at = lines[line].find(GROUP_PREFIX_FROM, v.start_mark.column)
                if at != -1:
                    done = lines[line][:at] + GROUP_PREFIX_TO + lines[line][at + len(GROUP_PREFIX_FROM):]
                    ops.append((line, line + 1, (done,)))
                break

    # defaults.run gains working-directory: next, after its last child
    pair = _root_pair(root, "defaults")
    if pair is not None:
        for k, v in _pairs(pair[1]):
            if _text(k) == "run":
                if isinstance(v.value, list) and _pairs(v):
                    after = _content_end(v)
                    col = _pairs(v)[0][0].start_mark.column
                else:
                    after = k.start_mark.line
                    col = k.start_mark.column + 2
                ops.append((after + 1, after + 1,
                            (" " * col + f"working-directory: {WORKING_DIRECTORY}",)))
                break

    # each setup-uv step gains with.working-directory: next; each prefix value
    # becomes next/<value>
    jobs = _root_pair(root, "jobs")
    if jobs is not None:
        for _jk, job in _pairs(jobs[1]):
            if not (isinstance(job.value, list) and job.tag.endswith("map")):
                continue
            step_list = _mapping_value(job, "steps")
            if step_list is None or not isinstance(step_list.value, list):
                continue
            for step in step_list.value:
                if not (isinstance(step.value, list) and step.tag.endswith("map")):
                    continue
                entries = _entry_map(step)
                uses = entries.get("uses")
                action = None
                if uses is not None and isinstance(uses[1].value, str):
                    action = _action_of(uses[1].value)
                with_entry = entries.get("with")
                if action == "astral-sh/setup-uv" and not step.flow_style:
                    if with_entry is not None and isinstance(with_entry[1].value, list) \
                            and with_entry[1].tag.endswith("map") and not with_entry[1].flow_style:
                        wval = with_entry[1]
                        if _pairs(wval):
                            after = _content_end(wval)
                            col = _pairs(wval)[0][0].start_mark.column
                            ops.append((after + 1, after + 1,
                                        (" " * col + f"working-directory: {WORKING_DIRECTORY}",)))
                        else:
                            after = with_entry[0].start_mark.line
                            col = with_entry[0].start_mark.column + 2
                            ops.append((after + 1, after + 1,
                                        (" " * col + f"working-directory: {WORKING_DIRECTORY}",)))
                    elif with_entry is None:
                        after = _content_end(step)
                        col = _pairs(step)[0][0].start_mark.column
                        ops.append((after + 1, after + 1,
                                    (" " * col + "with:",
                                     " " * (col + 2) + f"working-directory: {WORKING_DIRECTORY}")))
                if action is not None and with_entry is not None \
                        and isinstance(with_entry[1].value, list) \
                        and with_entry[1].tag.endswith("map"):
                    for wk, wv in _pairs(with_entry[1]):
                        if ACTIONS.get(action, {}).get(_text(wk)) == "prefix" \
                                and isinstance(wv.value, str):
                            line = wv.start_mark.line
                            col = wv.start_mark.column
                            # inside a quoted value: next/ must sit within the
                            # quotes, or the quote turns into literal text
                            at = col + 1 if lines[line][col:col + 1] in ("'", '"') else col
                            done = lines[line][:at] + WORKING_DIRECTORY + "/" + lines[line][at:]
                            ops.append((line, line + 1, (done,)))
    return ops


def _unshared(value):
    """A copy of parsed data without alias sharing: each PyYAML alias becomes
    an independent copy, the way GitHub documents anchors (equivalent to
    writing the YAML out).  copy.deepcopy would keep the sharing, and an edit
    at an anchor would then drag every alias site with it, unseen."""
    if isinstance(value, dict):
        return {_unshared(k): _unshared(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_unshared(v) for v in value]
    return value


def _expected_document(source_doc):
    """The document the output must be, computed on the data (check 3)."""
    doc = _unshared(source_doc)
    doc["name"] = "next"
    doc["on"] = {"push": {"branches": list(BRANCHES)}}
    conc = doc.get("concurrency")
    if isinstance(conc, dict):
        group = conc.get("group")
        if isinstance(group, str) and group.startswith(GROUP_PREFIX_FROM):
            conc["group"] = GROUP_PREFIX_TO + group[len(GROUP_PREFIX_FROM):]
    defaults = doc.get("defaults")
    if not isinstance(defaults, dict):
        defaults = {}
    run = defaults.get("run")
    if not isinstance(run, dict):
        run = {}
    run["working-directory"] = WORKING_DIRECTORY
    defaults["run"] = run
    doc["defaults"] = defaults
    jobs = doc.get("jobs")
    if isinstance(jobs, dict):
        for job in jobs.values():
            if not isinstance(job, dict):
                continue
            steps = job.get("steps")
            if not isinstance(steps, list):
                continue
            for step in steps:
                if not isinstance(step, dict):
                    continue
                uses = step.get("uses")
                action = _action_of(uses) if isinstance(uses, str) else ""
                if action == "astral-sh/setup-uv":
                    with_block = dict(step["with"]) if isinstance(step.get("with"), dict) else {}
                    with_block["working-directory"] = WORKING_DIRECTORY
                    step["with"] = with_block
                elif isinstance(step.get("with"), dict):
                    # an unshared copy, so the prefix edits below cannot reach
                    # an alias partner of this step
                    step["with"] = dict(step["with"])
                table = ACTIONS.get(action)
                if table is not None and isinstance(step.get("with"), dict):
                    for key, kind in table.items():
                        if kind == "prefix" and isinstance(step["with"].get(key), str):
                            step["with"][key] = WORKING_DIRECTORY + "/" + step["with"][key]
    return doc


def _first_difference(expected, actual, path: str = "$"):
    """The first path where the two parsed documents differ, as a message."""
    if isinstance(expected, dict) and isinstance(actual, dict):
        for key in expected:
            if key not in actual:
                return f"{path}: expected {_pretty(expected[key])} at `{key}`, found nothing"
        for key in actual:
            if key not in expected:
                return f"{path}: found an unexpected key `{key}`: {_pretty(actual[key])}"
        for key in expected:
            hit = _first_difference(expected[key], actual[key], f"{path}.{key}")
            if hit:
                return hit
        return None
    if isinstance(expected, list) and isinstance(actual, list):
        if len(expected) != len(actual):
            return (f"{path}: expected {len(expected)} items, found {len(actual)}"
                    f" ({_pretty(expected)} vs {_pretty(actual)})")
        for i, (e, a) in enumerate(zip(expected, actual)):
            hit = _first_difference(e, a, f"{path}[{i}]")
            if hit:
                return hit
        return None
    if type(expected) is type(actual) and expected == actual:
        return None
    if isinstance(expected, float) and isinstance(actual, float) \
            and math.isnan(expected) and math.isnan(actual):
        return None  # NaN is not equal to NaN, but the two are the same value here
    if expected == actual and isinstance(expected, (int, float, bool)) \
            and isinstance(actual, (int, float, bool)):
        return None
    return f"{path}: expected {_pretty(expected)}, found {_pretty(actual)}"


def _pretty(value) -> str:
    text = repr(value)
    return text if len(text) <= 80 else text[:77] + "..."


def generate(source_text: str, source_name: str) -> str:
    """The text of the root workflow from the text of ci.yml (exits 2 on refusals)."""
    yaml = require_yaml()
    Loader, DuplicateKey = make_loader(yaml)
    ref = Refusals(source_name)
    lines = source_text.split("\n")

    if "\r" in source_text:
        first = next(i for i, line in enumerate(lines, 1) if "\r" in line)
        ref.add("$", first, "--source holds a carriage return (\\r): the rewritten lines"
                           " would end LF while the carried ones keep CRLF; re-save the file"
                           " with Unix line endings")
    if "\t" in source_text:
        first = next(i for i, line in enumerate(lines, 1) if "\t" in line)
        ref.add("$", first, "--source holds a tab; the output mixes tabs into the indents;"
                            " re-save the file with space indents")
    if ref.list:
        ref.raise_if_any()
    source_doc = None
    try:
        root = yaml.compose(source_text)
        _scan_document(root, ref)
        source_doc = yaml.load(source_text, Loader=Loader)
    except yaml.YAMLError as exc:
        print(f"gen_next_yml.py: refusal: {source_name}: not valid YAML: {exc}",
              file=sys.stderr)
        raise SystemExit(2)
    except DuplicateKey as exc:
        ref.add("$", None, str(exc))
    ref.raise_if_any()

    ops = _collect_ops(root, lines)
    for start, end, replacement in sorted(dict.fromkeys(ops), key=lambda o: (-o[0], -o[1])):
        lines[start:end] = replacement
    generated = "\n".join(lines).rstrip("\n") + "\n"

    # The output proof: the text the rules wrote must parse to the document
    # computed from the source, whatever the source's spelling.
    try:
        output_doc = yaml.load(generated, Loader=Loader)
    except (yaml.YAMLError, DuplicateKey) as exc:
        print(f"gen_next_yml.py: refusal: the text rules wrote text that does not parse"
              f" ({exc}); the source has a shape they do not handle and they must be"
              f" extended", file=sys.stderr)
        raise SystemExit(2)
    difference = _first_difference(_expected_document(source_doc), output_doc)
    if difference:
        print(f"gen_next_yml.py: refusal: the text rules did not produce the document they"
              f" must: {difference}; the source has a shape the text rules do not handle"
              f" and they must be extended", file=sys.stderr)
        raise SystemExit(2)
    return generated


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE,
                        help="the ci.yml to read (default %(default)s)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT,
                        help="the root workflow to write (default %(default)s)")
    parser.add_argument("--check", action="store_true",
                        help="write nothing; exit 0 when --out is current, 1 with a diff when not")
    args = parser.parse_args(argv)
    effective_argv = sys.argv[1:] if argv is None else list(argv)
    require_yaml(" ".join(shlex.quote(a) for a in effective_argv))

    try:
        source_text = args.source.read_bytes().decode("utf-8")
    except OSError as exc:
        print(f"gen_next_yml.py: cannot read --source {args.source}: {exc}", file=sys.stderr)
        return 2
    except UnicodeDecodeError as exc:
        print(f"gen_next_yml.py: --source {args.source} is not UTF-8: {exc}", file=sys.stderr)
        return 2

    generated = generate(source_text, str(args.source))

    if not args.check:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w", encoding="utf-8", newline="") as fh:
            fh.write(generated)
        print(f"wrote {args.out} ({len(generated.splitlines())} lines)")
        return 0

    try:
        current = args.out.read_bytes()
    except FileNotFoundError:
        print(f"{args.out}: does not exist; the generated file follows.")
        print(generated, end="")
        return 1
    if current == generated.encode("utf-8"):
        print(f"{args.out} is up to date")
        return 0
    if current.decode("utf-8", errors="replace").splitlines() == generated.splitlines():
        print(f"{args.out}: differs from the generated file only in line endings or other"
              f" invisible bytes; regenerate it")
        return 1
    diff = difflib.unified_diff(
        current.decode("utf-8", errors="replace").splitlines(), generated.splitlines(),
        fromfile=f"{args.out} (on disk)", tofile=f"{args.out} (generated)",
        lineterm="",
    )
    print("\n".join(diff))
    return 1


if __name__ == "__main__":
    sys.exit(main())
