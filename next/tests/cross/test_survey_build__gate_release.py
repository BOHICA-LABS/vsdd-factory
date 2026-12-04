"""The cross test of ``survey-build`` and ``gate-release`` (plan RG3 Q2, Q3;
written by ``gate-release``, first run when both units are on the trunk).

Q2: a hotfix cycle's delivery head is ``worktrees.target_of``'s — the local
``hotfix/<version>`` at the release tag, made when absent — read by
``GR._target`` alone, for ``measure`` and for ``standing``; a story is
delivered to the hotfix branch and the gate answers through the real
command.

Q3: ``surveys.verify.required_checks(route, kind, first_release).checks``
names ``security``, ``ui-review`` and ``scenarios`` exactly when ``security``,
``ui`` and ``scenarios`` are in ``GR.reviews(route)``, for the cycle routes
the route-data schema declares (its route enum, without the empty value).
"""

import json
import subprocess
from pathlib import Path

import pytest

PROMISE = ("survey-build promise: worktrees.target_of(root, config, cycle) "
           "-> (branch, head) and surveys.verify.required_checks "
           "(wave-3/ORDER.md 6.1, promises 2 and 3)")

try:  # survey-build's hunks: the state module gains target_of
    from vsdd.state import worktrees as _worktrees

    HAS_SURVEY_BUILD = hasattr(_worktrees, "target_of")
except ImportError:  # pragma: no cover
    _worktrees = None
    HAS_SURVEY_BUILD = False

try:
    from vsdd.state.surveys import verify as _verify_surveys

    HAS_VERIFY = hasattr(_verify_surveys, "required_checks")
except ImportError:  # pragma: no cover
    _verify_surveys = None
    HAS_VERIFY = False


def test_hotfix_cycle_delivery_target(tmp_path):
    """Q2, from the real hotfix opening to the real gate: a change request
    is opened and named (a hotfix opens with one), a story is delivered to
    the hotfix branch, and ``gate release --only baseline`` through the real
    command answers at the branch's head."""
    if not HAS_SURVEY_BUILD:
        pytest.skip(f"survey-build is not landed: {PROMISE}")
    from vsdd.gates import gate_release as gr
    from vsdd.state import cycles, requests as _requests
    from tests.unit import release_project as rp

    ns = rp.make(tmp_path, stories=None,
                 commands={"build": "true", "lint": "true"})
    # the sample's own test command: it writes its JUnit report in the
    # measured tree, so the suite row passes (the review's finding 19 — a
    # stand-in ``true`` command with a report it never wrote fails the row)
    tag_commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ns.root,
                                capture_output=True, text=True).stdout.strip()
    subprocess.run(["git", "tag", "v1.0.0"], cwd=ns.root, check=True)
    # a hotfix opens with a queued change request (D4): the review's
    # finding 19 — ``request=''`` is refused bad_request
    queued = _requests.request_new(ns.root, title="The critical fix",
                                   body="The fix the hotfix carries.")
    cycle = cycles.cycle_open(ns.root, kind="hotfix", title="The hotfix",
                              request=queued["id"], id="hotfix-1.0.1",
                              baseline="v1.0.0")
    branch, head = _worktrees.target_of(ns.root, _config(ns), cycle)
    assert branch == "hotfix/1.0.1"
    # a story is delivered to the hotfix branch: a commit on it, the
    # branch's head past the stand-in's
    head = _deliver(ns, branch)
    reading = gr._target(ns.root, _config(ns), cycle)
    assert reading[0] == branch and reading[1] == head
    st = gr.standing(ns.root, cycle["id"])
    assert st["ok"] is True, st["error"]
    assert st["sha"] == head
    # the base of the cycle is an ancestor of the hotfix head
    assert st["base"] == tag_commit or _ancestor(ns.root, st["base"], head)
    # the gate answers through the real command, at the branch's head
    code, result, err = _release(ns, cycle["id"])
    assert code == 0, (result, err)
    assert result["passed"] is True, result.get("failures")
    assert result["sha"] == head


def _deliver(ns, branch: str) -> str:
    """One commit on the hotfix branch (plumbing: the main checkout stays on
    its own branch), the integration worktree forced to it; the new head."""
    lines = _git(ns.root, "ls-tree", "-r", branch).splitlines()
    payload = {one.split("\t")[1]: one.split("\t")[0].split()[2] for one in lines}
    payload["hotfix-fix.py"] = _blob(ns, "x = 1\n")
    tree = _mktree(ns, payload)
    commit = _git(ns.root, "commit-tree", tree, "-p", branch, "-m", "the hotfix fix")
    _git(ns.root, "update-ref", f"refs/heads/{branch}", commit)
    from vsdd.state import worktrees

    worktrees.set_integration(ns.root, commit)
    return commit


def _mktree(ns, payload: dict) -> str:
    """The tree of the delivered branch, built through a temporary index:
    the branch's recursive paths carry slashes ``git mktree`` refuses."""
    import os
    import subprocess

    index_path = ns.root / ".factory" / "local" / "tmp" / "mktree.index"
    index_path.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, GIT_INDEX_FILE=str(index_path))

    def run(*args):
        done = subprocess.run(list(args), cwd=ns.root, env=env,
                              capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        return done

    run("git", "read-tree", "--empty")
    for name, sha in sorted(payload.items()):
        run("git", "update-index", "--add", "--cacheinfo",
            f"100644,{sha},{name}")
    return run("git", "write-tree").stdout.strip()


def _blob(ns, text: str) -> str:
    import subprocess

    done = subprocess.run(["git", "hash-object", "-w", "--stdin"], cwd=ns.root,
                          input=text, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def _git(root, *args, input_=None):
    done = subprocess.run(["git", *args], cwd=root, input=input_,
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def _release(ns, cycle_id: str):
    """``gate release --only baseline`` through the real dispatcher."""
    from tests.unit.story_ready import write_caller
    from vsdd.cli import dispatch
    from vsdd.state import runs

    opened = runs.run_open(ns.root, workflow="verify", cycle=cycle_id,
                           session="sess-cross")
    run_id = str(opened["id"])
    home = Path(ns.root).parents[1]
    o, e = _io(), _io()
    code = dispatch.main(
        ["-C", str(ns.root), "gate", "release", "--only", "baseline",
         "--run", run_id, "--wait", "540", "--json"],
        stdout=o, stderr=e, stdin_tty=True,
        # A run command: a fresh shipped marker per call (the origin gate,
        # ORDER 1.2's rule 2).
        environ={"HOME": str(home), "VSDD_CALLER": write_caller(ns.root)})
    out = o.getvalue()
    return code, (json.loads(out) if out else {}), e.getvalue()


def _io():
    import io

    return io.StringIO()


def _config(ns):
    from vsdd.config import load

    return load(ns.root / ".factory" / "factory.toml")


def _ancestor(root, base, head) -> bool:
    from vsdd.state import worktrees

    return worktrees.is_ancestor(root, base, head)


def _declared_routes() -> tuple:
    """The cycle routes from their one shipped declaration: the ``route``
    enum of the route-data schema, without the empty value (the review's
    finding 19: the Q3 test reads them, it does not type them)."""
    for parent in Path(__file__).resolve().parents:
        candidate = (parent / "plugins" / "vsdd-factory" / "schemas"
                     / "route-data.schema.json")
        if candidate.is_file():
            with candidate.open(encoding="utf-8") as handle:
                declared = json.load(handle)["properties"]["route"]["enum"]
            return tuple(one for one in declared if one)
    return ()


def test_required_checks_follow_reviews(tmp_path):
    """Q3: for the cycle routes the route-data schema declares (its route
    enum, without the empty value), ``security``, ``ui-review`` and
    ``scenarios`` are in ``checks`` exactly when ``security``, ``ui`` and
    ``scenarios`` are in ``GR.reviews(route)``."""
    if not HAS_VERIFY:
        pytest.skip(f"survey-build is not landed: {PROMISE}")
    from vsdd.gates import gate_release as gr

    routes = _declared_routes()
    assert routes, "the route declaration names the cycle routes"
    # the routes read are exactly the shipped enum's non-empty values: a
    # reader that misses one route fails here (the review's finding 19)
    for parent in Path(__file__).resolve().parents:
        schema = (parent / "plugins" / "vsdd-factory" / "schemas"
                  / "route-data.schema.json")
        if schema.is_file():
            with schema.open(encoding="utf-8") as handle:
                declared = [one for one in
                            json.load(handle)["properties"]["route"]["enum"]
                            if one]
            break
    else:
        pytest.fail("the route-data schema is not in the tree")
    assert tuple(routes) == tuple(declared), (routes, declared)
    for route in routes:
        reviews = gr.reviews(route)
        checks = _verify_surveys.required_checks(route, "feature", False).checks
        assert ("security" in checks) == ("security" in reviews), route
        assert ("ui-review" in checks) == ("ui" in reviews), route
        assert ("scenarios" in checks) == ("scenarios" in reviews), route
