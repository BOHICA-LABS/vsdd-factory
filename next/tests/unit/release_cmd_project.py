"""The project builder the release tests start from (plan
widen/wave-4/release.md section 2).

On ``survey_build_project``, ``survey_upkeep_project``, ``story_ready`` and,
for ``pr`` mode, the ``gh`` double of the delivery-pr fixtures. Real stores
throughout; every project lives under ``tmp_path``.
"""

from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace

from . import delivery_fixtures as fx
from . import survey_build_project as sb
from . import survey_upkeep_project as sup
from .story_ready import SESSION  # noqa: F401 - re-exported

STORY = fx.STORY
CYCLE = fx.CYCLE

#: The non-ASCII names one project holds (plan section 2).
PACKAGE_DIR = "pkg é"
CHANGELOG_DIR = "docs é"
PACKAGE_JSON = f"{PACKAGE_DIR}/package.json"
CHANGELOG_MD = f"{CHANGELOG_DIR}/CHANGE LOG.md"


def _git(root, *args: str, check: bool = True) -> str:
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    if check and done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {done.stderr}")
    return done.stdout


def write_release_files(root, *, version: str = "1.0.0") -> None:
    """The version file and the change log a release writes into, committed
    on the target branch: ``pkg é/package.json`` and ``docs é/CHANGE LOG.md``."""
    root = Path(root)
    package = root / PACKAGE_DIR
    package.mkdir(exist_ok=True)
    (package / "package.json").write_text(
        json.dumps({"name": "tally", "version": version}, ensure_ascii=False,
                   indent=2) + "\n",
        encoding="utf-8",
    )
    docs = root / CHANGELOG_DIR
    docs.mkdir(exist_ok=True)
    (docs / "CHANGE LOG.md").write_text("# Changelog\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "the release files")
    from ._repo import set_keys

    set_keys(root, "release", version_files=[
        {"path": PACKAGE_JSON, "key": "version"},
    ], changelog=CHANGELOG_MD)


def config_release(root, *, publish=(), tag_format: str = "v{version}") -> None:
    from ._repo import set_keys

    set_keys(root, "release", publish=list(publish), tag_format=tag_format)


def target_of(root) -> tuple[str, str]:
    """The target branch and its head (the cycle's target, hotfix aware)."""
    from vsdd.config import load
    from vsdd.state.cycles import cycles_open

    record = (cycles_open(root) or [{}])[0]
    return wt_target_of(root, load(Path(root) / ".factory" / "factory.toml"), record)


def hs_commit(root, message: str) -> str:
    """One person's commit on the integration branch, in the main checkout."""
    root = Path(root)
    (root / "hs-note.txt").write_text(message + "\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", message)
    return _git(root, "rev-parse", "HEAD").strip()


def wt_target_of(root, config, record):
    from vsdd.state.worktrees import target_of as wt_target

    return wt_target(root, config, record)


def approve(root, cycle: str = CYCLE, *, commit: str = "") -> str:
    """``release@<cycle>`` approved at the target's head, or at ``commit``."""
    from vsdd.state.decisions import decision_open, settle_decision

    digest = commit or target_of(root)[1]
    branch, _head = target_of(root)
    decision_open(
        root, cycle=cycle, kind="release",
        packet=f"# release@{cycle}\n\nthe release of the cycle\n",
        digest=digest, ref=f"refs/heads/{branch}",
    )
    settle_decision(root, f"release@{cycle}", "approve", [], "", session_id="")
    return digest


def approve_release(root, cycle: str = CYCLE, *, commit: str = "") -> str:
    """:func:`approve` under the name ``make`` calls it (its parameter
    ``approve`` shadows the function inside)."""
    return approve(root, cycle, commit=commit)


def open_run(root, cycle: str = CYCLE, *, workflow: str = "release") -> str:
    """A release run of the cycle, opened the way the tool opens one."""
    from vsdd.state.runs import run_open

    return str(run_open(root, workflow=workflow, cycle=cycle,
                        session=SESSION)["id"])


def make(tmp_path, *, mode: str = "local", kind: str = "feature",
         route: str = "standard", version_files: bool = True,
         publish=(), released=(), primordial: bool = False,
         remote: bool = False, approve: bool = True) -> SimpleNamespace:
    """The release project: a delivered story, the release files committed,
    ``release@<C>`` approved at the target's head and a ``release`` run open.

    ``released`` names the versions pre-released beside the default one
    ``v1.2.0`` of the upkeep builder; an empty ``released`` leaves it.
    ``primordial`` builds the project before any release: no released cycle
    stands, and the open cycle names no baseline. With ``remote`` (or a
    ``pr`` mode, which needs one) a bare repository takes ``develop`` with
    its upstream. ``approve`` false leaves ``release@<C>`` open, for a test
    that commits on the target before the approval."""
    if primordial:
        root = sb.make(tmp_path)
    else:
        root = sup.make(tmp_path)
    for version in released:
        # its own tag: tag_format is v{version} and the default v1.2.0 stands
        sup.released(root, version=version, tag=f"v{version}")
    write_release_files(root)
    config_release(root, publish=publish)
    from ._repo import set_keys

    set_keys(root, "delivery", mode=mode)
    if remote or mode == "pr":
        bare = Path(tmp_path) / "remote.git"
        _git(root, "init", "--bare", "-b", "develop", str(bare))
        # the configured address is the github one; the transport is the
        # bare, rewritten (plan delivery-pr.md 2, D3's fact)
        address = "https://github.com/acme/tally.git"
        _git(root, "config", f"url.{bare}.insteadOf", address)
        _git(root, "remote", "add", "up", address)
        _git(root, "push", "-u", "up", "develop")
    head = _deliver_story(root)
    if kind != "feature" and kind is not None:
        _set_kind(root, kind)
    if route is not None:
        _set_route(root, route)
    if approve:
        approve_release(root)
    run = open_run(root)
    return SimpleNamespace(root=root, run=run, cycle=CYCLE, story=STORY, head=head,
                           target=target_of(root)[0])


def _set_kind(root, kind: str) -> None:
    from vsdd.state.cycles import cycle_read, cycle_write

    record = cycle_read(root, CYCLE)
    record["kind"] = kind
    cycle_write(root, record)


def _set_route(root, route: str) -> None:
    from vsdd.state.cycles import cycle_read, cycle_write

    record = cycle_read(root, CYCLE)
    record["route"] = route
    cycle_write(root, record)


def _deliver_story(root) -> str:
    """The story's closure delivered, at the checkout's head (the cheap side
    of a delivery; the release reads the closure and the story's title)."""
    head = _git(root, "rev-parse", "HEAD").strip()
    sb.deliver(root, head=head)
    return head


def hotfix_opened(tmp_path) -> SimpleNamespace:
    """The hotfix world of rows 3, 4 and 7 (the notes' ruling
    widen-survey-build-r4-C1-2): the real opening of survey-upkeep — a
    critical request beside the released line — opens ``hotfix-1.2.1``; its
    release decision approved at the hotfix branch's head; a release run
    open."""
    ns = make(tmp_path, released=())
    root = ns.root
    # the hotfix's base is the tag the released cycle names: annotate it at
    # the head that holds the release files, as a released line would stand
    _git(root, "tag", "-d", sup.RELEASE_TAG)
    _git(root, "tag", "-a", sup.RELEASE_TAG, "-m", sup.RELEASE_TAG)
    key = _caller_key(root)
    from . import survey_plan_project as spp

    code, out, err = sb.vsdd(
        root, "survey", "feature", "--severity", "critical",
        "--request-uri", spp.encode("the sign endpoint leaks memory"),
        "--json", key=key,
    )
    if code != 0:
        raise AssertionError(f"the hotfix opening failed ({code}): {err} {out}")
    payload = json.loads(out)
    cycle = _hotfix_cycle_id(root, payload)
    from vsdd.config import load
    from vsdd.state.cycles import cycle_read
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.worktrees import target_of as wt_target

    record = cycle_read(root, cycle)
    branch, head = wt_target(root, load(root / ".factory" / "factory.toml"), record)
    decision_open(
        root, cycle=cycle, kind="release",
        packet=f"# release@{cycle}\n\nthe hotfix release\n",
        digest=head, ref=f"refs/heads/{branch}",
    )
    settle_decision(root, f"release@{cycle}", "approve", [], "", session_id="")
    run = open_run(root, cycle)
    return SimpleNamespace(root=root, run=run, cycle=cycle, story=STORY,
                           head=head, target=branch, base=ns)


def _hotfix_cycle_id(root, payload) -> str:
    from vsdd.state.cycles import cycles_open

    for record in cycles_open(root):
        if str(record.get("kind", "")) == "hotfix":
            return str(record.get("id", ""))
    raise AssertionError(f"the critical survey opened no hotfix cycle: {payload}")


def _caller_key(root) -> str:
    from .story_ready import write_caller

    return write_caller(root)


def work(root, cycle: str, run: str, *, seconds: float = 600.0) -> dict:
    """One in-process run of the release work function: the job context the
    delivery fixtures build, with the release's argument names."""
    from vsdd.config import load
    from vsdd.gates.jobs import JobContext
    from vsdd.gates.release import work

    log = Path(root) / ".factory" / "local" / "jobs" / "release-test.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.touch()
    ctx = JobContext(
        root=Path(root),
        key="releasetest",
        args={"cycle": cycle, "run": run, "session": SESSION},
        config=load(Path(root) / ".factory" / "factory.toml"),
        log=log,
        deadline=time.monotonic() + seconds,
        guard={},
    )
    return work(ctx)


def job_of(root, run: str, cycle: str = CYCLE, *, seconds: float = 600.0):
    """The job context itself, for the tests that kill inside ``work``."""
    from vsdd.config import load
    from vsdd.gates.jobs import JobContext

    log = Path(root) / ".factory" / "local" / "jobs" / "release-test.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.touch()
    return JobContext(
        root=Path(root),
        key="releasetest",
        args={"cycle": cycle, "run": run, "session": SESSION},
        config=load(Path(root) / ".factory" / "factory.toml"),
        log=log,
        deadline=time.monotonic() + seconds,
        guard={},
    )


def vsdd(root, *args: str, **kw):
    """One ``vsdd`` call through the dispatcher (HOME outside the project)."""
    return sb.vsdd(root, *args, **kw)


def closure(root, cycle: str = CYCLE) -> dict:
    from vsdd.state.cycles import closure_read

    return closure_read(root, cycle, "release", "") or {}


def release_of(root, cycle: str = CYCLE) -> dict:
    return dict(closure(root, cycle).get("release") or {})
