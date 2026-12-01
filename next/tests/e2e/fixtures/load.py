#!/usr/bin/env python3
"""The story-ready loader: builds a project a factory run can start in
(plan first-run.md 3.1; packaging/sample-project.md, the ``story-ready``
fixture).

    cd next && uv run --no-sync python -B tests/e2e/fixtures/load.py \\
        story-ready <directory> --local

``<overlay>`` is a name under ``tests/e2e/fixtures/`` or a path to an overlay
directory. The overlay is data only (decision D2: the shipped sample carries
``factory.toml``; a second copy would drift; decision D3: records are made,
never copied). The loader runs the real ``init`` and the real stores:

1. ``sh tests/e2e/make_sample_repo.sh -n <directory>`` -- the sample without
   ``.factory/``, one commit on ``main``, a local identity, signing off, no
   remote: that is what ``--local`` means. With ``--remote <dir>`` the bare
   repository is made at ``<dir>`` instead, addressed
   ``https://github.com/acme/tally.git`` through ``url.<bare>.insteadOf``,
   remote ``origin``, ``main`` pushed with its upstream; the delivery mode
   stays the sample's ``pr``.
2. ``vsdd init`` in process; the answer must be ``state: ready``.
3. ``.factory/factory.toml`` becomes the sample's own, with the form's keys
   set by ``set_key``. With ``--local``: ``delivery.mode = "local"`` and
   ``delivery.ci = "none"`` (finding VSA-15), and ``state.push = false`` --
   there is no remote to push. With ``--remote``: ``delivery.ci =
   "required"`` and ``state.push = false``. Always: ``spikes.per_step = 0``
   and ``spikes.per_run = 0`` (decision D34).
4. The overlay's ``factory/**`` is copied onto ``.factory/``; a target that
   exists is a failure. Directories passed as ``extra`` are laid over after
   the overlay's own, each holding ``factory/**``.
5. ``make_ready``: the cycle, the brief and spec decisions, the closed plan
   closure -- the recipe ``tests/unit/story_ready.py`` also calls (decision
   D1) -- then ``commits.flush``.
6. Post-checks, each a failure by name: ``artifacts.check_paths`` finds
   nothing; ``spec_approved`` holds; every precondition of the story is met;
   the checkout is on ``main`` with an empty ``git status --porcelain``;
   with ``--remote``, ``main``'s upstream is the remote.

It prints ``{ok, directory, story, cycle, branch, base, state_commit,
spec_digest, mode, remote}`` and exits 0. Exit 2 means refused before
anything was created (unknown overlay; a call with neither or both of
``--local`` and ``--remote``; a directory that is not empty, lies inside a
git work tree, or holds a character the caller's grammar refuses -- an
apostrophe, until fix-hook-caller closes, or a control character; the hook
marks the call with ``shlex.quote`` since the prelude's fifth round
(widen-prelude-r5-C1-3), so a space and accented letters are carried). Exit
1 means a step failed: one line ``load: <step>: <reason>`` on standard
error, the directory left for reading.

Standard library and ``vsdd`` only. Not imported by the shipped plugin.
"""

from __future__ import annotations

import json
import re
import secrets
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

FIXTURES = Path(__file__).resolve().parent
E2E = FIXTURES.parent
NEXT = E2E.parent.parent  # .../next: holds plugins/ and tests/e2e

#: The address the remote form is read at; held equal to
#: ``tests/unit/delivery_pr_fixtures.ADDRESS`` by ``sl::remote``.
REMOTE_ADDRESS = "https://github.com/acme/tally.git"

#: The characters a ``vsdd -C <directory>`` call cannot carry, since the
#: prelude's fifth round made the hook mark the call with ``shlex.quote``
#: (widen-prelude-r5-C1-3): an apostrophe, until fix-hook-caller closes, and
#: a control character. A space and accented letters are carried, quoted.
REFUSED_CHARACTERS = re.compile(r"[\x00-\x1f\x7f']")

# Run as a script, the shipped package is found beside the repository's next/;
# the harness and the plugin itself each insert their own path (B2's rule).
if __package__ in (None, ""):
    sys.path.insert(0, str(NEXT / "plugins" / "vsdd-factory" / "py"))


class LoadRefused(Exception):
    """The load was refused before anything was created (exit 2)."""


class LoadFailed(Exception):
    """A step of the load failed (exit 1); ``step`` names the step."""

    def __init__(self, step: str, reason: str):
        super().__init__(f"load: {step}: {reason}")
        self.step = step
        self.reason = reason


# --------------------------------------------------------------------------
# The recipe steps


def load(
    overlay: str,
    directory: str | Path,
    *,
    local: bool,
    remote: str | Path | None = None,
    keys: tuple = (),
    extra: tuple = (),
) -> dict:
    """Build one overlay project and return the summary ``main`` prints.

    Exactly one of ``local`` and ``remote`` (L1). ``keys`` are
    ``(section, key, literal)`` rows applied through :func:`set_key` after
    the form's own. ``extra`` are directories whose ``factory/**`` is laid
    over ``.factory/`` after the overlay's own, before ``make_ready``.
    """
    overlay_dir = _resolve_overlay(overlay)
    if local == (remote is not None):
        raise LoadRefused("pass --local, or --remote <directory>, not both")
    for section, key, literal in tuple(keys):
        if "\\" in str(literal):
            raise LoadRefused(
                f"a config literal carries a backslash ([{section}] {key} = {literal}); "
                "write the value without one"
            )
    target = Path(directory)
    _refuse_bad_directory(target)
    remote_path = _refuse_remote(remote)
    _refuse_extra(extra)
    spec = tomllib.loads((overlay_dir / "overlay.toml").read_text(encoding="utf-8"))

    _step_make_sample_repo(target)
    _step_init(target)
    _step_config(target, local=local, keys=keys)
    _step_overlay_copy(overlay_dir, target, extra)
    story, cycle = str(spec["story"]), str(spec["cycle"]["id"])
    waves = {str(k): list(v) for k, v in spec["plan"]["waves"].items()}
    make_ready(
        target,
        cycle=cycle,
        title=str(spec["cycle"]["title"]),
        waves=waves,
    )
    if remote_path is not None:
        _step_remote(target, remote_path)
    _step_post_checks(target, story=story, cycle=cycle, remote=remote_path)
    return _summary(target, story=story, cycle=cycle, remote=remote_path)


def make_ready(
    root: str | Path,
    *,
    cycle: str,
    title: str,
    waves: dict,
    session: str = "",
    flush: bool = True,
) -> dict:
    """Make ``root`` a ready project: the record-writing recipe of 3.1.

    The one description of a ready project (decision D1): the loader owns
    these steps and ``tests/unit/story_ready.py`` calls this in their place.
    The cycle is written (``kind: product``, ``route: standard``); the brief
    decision is opened and approved; the spec decision is opened with
    ``digests.spec_digest``, computed then -- the overlay stores no digest --
    and approved; the plan closure is set to ``state: closed`` with
    ``waves``. With ``flush``, ``commits.flush`` runs and must answer
    ``committed`` or ``clean`` with nothing rejected; its result is returned.
    """
    from vsdd.state.commits import flush as commit_flush
    from vsdd.state.cycles import closure_update, cycle_write
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.digests import spec_digest
    from vsdd.state.store import now

    session = session or f"load-{secrets.token_hex(4)}"
    root = Path(root)
    cycle_write(
        root,
        {
            "id": cycle,
            "kind": "product",
            "title": title,
            "route": "standard",
            "opened": now(),
            "baseline": "",
            "request": "brief",
        },
    )
    decision_open(root, cycle=cycle, kind="brief", packet="# Brief approved")
    settle_decision(root, "brief", "approve", [], "", session)

    digest, _files = spec_digest(root)
    decision_open(root, cycle=cycle, kind="spec", packet="# Specification approval", digest=digest)
    settle_decision(root, "spec", "approve", [], "", session)

    def close_plan(record: dict) -> None:
        record["state"] = "closed"
        record["waves"] = {key: list(value) for key, value in waves.items()}

    closure_update(root, cycle, "plan", "", close_plan)

    if not flush:
        return {"ok": True, "state": "unflushed", "commit": "", "files": [], "rejected": []}
    result = commit_flush(root, "story ready")
    if result.get("state") not in ("committed", "clean") or result.get("rejected"):
        raise LoadFailed("make_ready", f"the state flush did not settle: {result}")
    return result


def set_key(text: str, section: str, key: str, literal: str) -> str:
    """Replace the one line of ``key`` in ``[section]`` with ``key = literal``.

    Fails loudly (``LoadFailed``) unless the section holds exactly one line
    of that key: the sample ships every key, so a miss is a drift to name.
    The section is sliced out first and the ``^key\\s*=`` lines of that slice
    are counted, so a duplicate key inside one section is refused here
    instead of surfacing later from ``tomllib`` under the wrong reason
    (S6R-first-run-20).
    """
    section_pattern = re.compile(
        rf"^(\[{re.escape(section)}\][ \t]*\n(?:(?!^\[).)*)$", re.M | re.S
    )
    match = section_pattern.search(text)
    if not match:
        raise LoadFailed("config", f"[{section}]: no such section")
    body_start = match.start(1)
    body = match.group(1)
    key_lines = re.findall(rf"^{re.escape(key)}\s*=.*$", body, flags=re.M)
    if len(key_lines) != 1:
        raise LoadFailed(
            "config",
            f"[{section}] {key}: expected exactly one line, found {len(key_lines)}",
        )
    replacement = re.sub(
        rf"^{re.escape(key)}\s*=.*$", f"{key} = {literal}", key_lines[0], count=1, flags=re.M
    )
    return text[:body_start] + body.replace(key_lines[0], replacement, 1) + text[match.end(1):]


# --------------------------------------------------------------------------
# Steps


def _step_make_sample_repo(target: Path) -> None:
    if target.exists() and any(target.iterdir()):
        raise LoadFailed("make_sample_repo", f"the directory is not empty: {target}")
    target.mkdir(parents=True, exist_ok=True)
    done = subprocess.run(
        ["sh", str(E2E / "make_sample_repo.sh"), "-n", str(target)],
        capture_output=True,
        text=True,
    )
    if done.returncode != 0:
        raise LoadFailed("make_sample_repo", done.stderr.strip() or f"exit {done.returncode}")


def _step_init(target: Path) -> None:
    from vsdd.cli import dispatch
    from vsdd.state.mount import detect

    out, err = _io_out(), _io_out()
    code = dispatch.main(
        ["-C", str(target), "init"],
        stdout=out,
        stderr=err,
        stdin_tty=True,
        environ={"HOME": str(target.parent)},
    )
    if code != 0:
        raise LoadFailed("init", err.getvalue().strip() or f"exit {code}")
    condition = detect(target)
    if condition != "ready":
        raise LoadFailed("init", f"the project is {condition!r}, not ready")


def _form_keys(local: bool) -> tuple:
    """The keys of one form, applied through :func:`set_key` over the
    sample's own file (L2). With ``--local``: local delivery, no CI to wait
    for, no remote to push (VSA-15); the spike limits of decision D34. With
    ``--remote``: the CI the pull request waits for; the delivery mode
    stays the sample's ``pr``."""
    if local:
        return (
            ("delivery", "mode", '"local"'),
            ("delivery", "ci", '"none"'),
            ("state", "push", "false"),
            ("spikes", "per_step", "0"),
            ("spikes", "per_run", "0"),
        )
    return (
        ("delivery", "ci", '"required"'),
        ("state", "push", "false"),
        ("spikes", "per_step", "0"),
        ("spikes", "per_run", "0"),
    )


def _step_config(target: Path, *, local: bool, keys: tuple = ()) -> None:
    from vsdd.config import load as config_load

    path = target / ".factory" / "factory.toml"
    sample = E2E / "sample-project" / ".factory" / "factory.toml"
    if not path.is_file():
        raise LoadFailed("config", "init wrote no factory.toml")
    shutil.copyfile(sample, path)
    text = path.read_text(encoding="utf-8")
    for section, key, literal in _form_keys(local) + tuple(keys):
        text = set_key(text, section, key, literal)
    path.write_text(text, encoding="utf-8")
    try:
        config_load(path)
    except Exception as exc:  # a ConfigError, or anything the loader adds
        raise LoadFailed("config", f"the written factory.toml does not load: {exc}") from exc


def _step_overlay_copy(overlay_dir: Path, target: Path, extra: tuple = ()) -> None:
    source = overlay_dir / "factory"
    if not source.is_dir():
        raise LoadFailed("overlay", f"the overlay holds no factory/ directory: {overlay_dir}")
    layers = [(source, "overlay")] + [
        (Path(directory) / "factory", f"extra:{directory}") for directory in tuple(extra)
    ]
    for source, name in layers:
        for path in sorted(source.rglob("*")):
            if path.is_dir():
                continue
            rel = path.relative_to(source)
            destination = target / ".factory" / rel
            if destination.exists():
                raise LoadFailed(name, f"{destination.relative_to(target)} already exists")
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, destination)


def _step_remote(target: Path, remote: Path) -> None:
    """The remote form (3.5): a bare repository made at ``remote`` -- it did
    not exist, the load refused that -- addressed :data:`REMOTE_ADDRESS`
    through ``url.<bare>.insteadOf``, remote ``origin``, ``main`` pushed
    with its upstream."""
    done = subprocess.run(
        ["git", "init", "--bare", "-b", "main", str(remote)], capture_output=True, text=True
    )
    if done.returncode != 0:
        raise LoadFailed("remote", f"git init --bare failed: {done.stderr.strip()}")
    for argv in (
        ("config", f"url.{remote}.insteadOf", REMOTE_ADDRESS),
        ("remote", "add", "origin", REMOTE_ADDRESS),
        ("push", "-u", "origin", "main"),
    ):
        done = subprocess.run(["git", *argv], cwd=target, capture_output=True, text=True)
        if done.returncode != 0:
            raise LoadFailed("remote", f"git {argv[0]} failed: {done.stderr.strip()}")


def _step_post_checks(target: Path, *, story: str, cycle: str, remote=None) -> None:
    from vsdd.config import load as config_load
    from vsdd.state.artifacts import check_paths
    from vsdd.state.decisions import spec_approved
    from vsdd.state.preconditions import check as preconditions_check

    config = config_load(target / ".factory" / "factory.toml")
    problems = check_paths(target, config=config)
    if problems:
        raise LoadFailed(
            "post",
            "artifacts.check_paths found "
            + "; ".join(f"{p.rel}: {p.problem}" for p in problems[:5]),
        )
    ok, detail = spec_approved(target)
    if not ok:
        raise LoadFailed("post", f"the specification is not approved: {detail}")
    for row in preconditions_check(target, "story", subject=story, cycle=cycle):
        if not row["met"]:
            raise LoadFailed("post", f"{row['name']}: {row['detail']}")
    branch = _git(target, "rev-parse", "--abbrev-ref", "HEAD").strip()
    if branch != "main":
        raise LoadFailed("post", f"the checkout is on {branch!r}, not main")
    status = _git(target, "status", "--porcelain").strip()
    if status:
        raise LoadFailed("post", f"the checkout is not clean:\n{status}")
    if remote is not None:
        upstream = _git(target, "rev-parse", "--abbrev-ref", "main@{upstream}").strip()
        if upstream != "origin/main":
            raise LoadFailed("post", f"main's upstream is {upstream!r}, not origin/main")


def _summary(target: Path, *, story: str, cycle: str, remote=None) -> dict:
    from vsdd.config import load as config_load
    from vsdd.state.digests import spec_digest

    base = _git(target, "rev-parse", "refs/heads/main").strip()
    state_commit = _git(target, "rev-parse", "refs/heads/factory-artifacts").strip()
    digest, _files = spec_digest(target)
    config = config_load(target / ".factory" / "factory.toml")
    return {
        "ok": True,
        "directory": str(target),
        "story": story,
        "cycle": cycle,
        "branch": "main",
        "base": base,
        "state_commit": state_commit,
        "spec_digest": digest,
        "mode": config.get("delivery", "mode"),
        "remote": str(remote) if remote is not None else "",
    }


# --------------------------------------------------------------------------
# Command line


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    overlay, directory, remote = "", "", None
    local = False
    rest = list(argv)
    while rest:
        token = rest.pop(0)
        if token == "--local":
            local = True
        elif token == "--remote":
            if not rest:
                print("load: --remote names no directory", file=sys.stderr)
                return 2
            remote = rest.pop(0)
        elif token in ("-h", "--help"):
            print(__doc__)
            return 0
        elif not overlay:
            overlay = token
        elif not directory:
            directory = token
        else:
            print(f"load: unexpected argument {token!r}", file=sys.stderr)
            return 2
    if not overlay or not directory:
        print("usage: load.py <overlay> <directory> --local | --remote <dir>", file=sys.stderr)
        return 2
    try:
        summary = load(overlay, directory, local=local, remote=remote)
    except LoadRefused as exc:
        print(f"load: {exc}", file=sys.stderr)
        return 2
    except LoadFailed as exc:
        print(f"load: {exc.step}: {exc.reason}", file=sys.stderr)
        return 1
    print(json.dumps(summary))
    return 0


def _resolve_overlay(overlay: str) -> Path:
    candidate = Path(overlay)
    if not candidate.is_dir():
        named = FIXTURES / overlay
        if not named.is_dir():
            raise LoadRefused(f"unknown overlay: {overlay} (no directory {named})")
        candidate = named
    if not (candidate / "overlay.toml").is_file():
        raise LoadRefused(f"the overlay {candidate} holds no overlay.toml")
    return candidate


def _refuse_bad_directory(target: Path) -> None:
    text = str(target)
    found = REFUSED_CHARACTERS.search(text)
    if found:
        raise LoadRefused(
            f"the directory path holds a character the caller's grammar refuses "
            f"({found.group()!r}: an apostrophe, or a control character): {text}"
        )
    if target.exists() and any(target.iterdir()):
        raise LoadRefused(f"the directory is not empty: {text}")
    if _inside_git_work_tree(target):
        raise LoadRefused(f"the directory lies inside a git work tree: {text}")


def _refuse_remote(remote) -> Path | None:
    """The remote's own refusals, before anything is created: it must not
    exist, and it is judged by the same grammar as the run directory. A
    relative path is resolved against the caller's working directory here,
    once: the bare repository is made, addressed and pushed at that absolute
    path, whatever working directory the later steps run in
    (WR-e2e-story-9)."""
    if remote is None:
        return None
    path = Path(remote).expanduser().absolute()
    if path.exists():
        raise LoadRefused(
            f"the remote repository exists already: {path} (pass a new --remote directory)"
        )
    _refuse_bad_directory(path)
    return path


def _refuse_extra(extra) -> None:
    """Each ``extra`` directory holds ``factory/``; refused before anything
    is created."""
    for directory in tuple(extra or ()):
        path = Path(directory)
        if not (path / "factory").is_dir():
            raise LoadRefused(
                f"the extra directory holds no factory/ directory: {path} "
                "(pass a directory whose factory/** is laid over .factory/)"
            )


def _inside_git_work_tree(target: Path) -> bool:
    """Whether the directory lies inside a git work tree. The path is
    resolved first (S6R-first-run-19): a relative path walked from an
    unresolved cwd answered falsely from inside a checkout."""
    probe = Path(target).expanduser().resolve()
    for _ in range(128):
        if (probe / ".git").exists():
            return True
        if probe == probe.parent:
            break
        probe = probe.parent
    return False


def _git(root: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    if done.returncode != 0:
        raise LoadFailed("git", f"git {' '.join(args)} failed: {done.stderr.strip()}")
    return done.stdout


def _io_out():
    return __import__("io").StringIO()


if __name__ == "__main__":
    sys.exit(main())
