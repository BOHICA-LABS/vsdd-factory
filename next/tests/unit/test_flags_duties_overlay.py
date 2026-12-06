"""The story-behind-flag overlay and its loader (plan flags-duties.md 3.5,
7; rows ``ov``): the load ends with the flag system on; the four shared
files are story-ready's byte for byte (D5); F-CHOICE and F-PLAN find
nothing; the oracle is red on the load and green on the reference change;
and 5.1's to 5.3's refusals are loud.

Every test builds its own project with the real loader in its own
temporary directory, the way the leg's driver does; no test starts a
session. The loads run the sample's tools, so each is given minutes (7).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.e2e.fixtures import flag_layer
from tests.e2e.fixtures.load import LoadFailed

FIXTURES = Path(flag_layer.__file__).resolve().parent
OVERLAY = FIXTURES / "story-behind-flag"
#: The overlay's flag record carries its boolean default as the text
#: ``"false"``: the form the write judge takes and F-RECORD parses
#: (WB-flags-duties-1, cut by ORCH-360), so F-PLAN finds nothing.

REFERENCE_MEDIAN = '''

def median(values):
    """The median of BC-1.01.001, behind the flag `median`."""
    from tally.flags import value as _value

    if not _value("median", False):
        raise NotImplementedError("the median flag is not on")
    items = sorted(values)
    count = len(items)
    if not count:
        raise ValueError("median() requires at least one value")
    middle = count // 2
    return items[middle] if count % 2 else (items[middle - 1] + items[middle]) / 2
'''


def _load(tmp_path: Path, **kw):
    return flag_layer.load(tmp_path / "proj", local=True, **kw)


# --------------------------------------------------------------------------
# ov::load -- the load, and the flags on


def test_load(tmp_path):
    """`flag_layer.py <dir> --local` loads the project and the flags are on:
    the spec decision settled `approve` with `flags=named` and
    `accepted=["ADR-001"]` (D6, the real route), `[flags.approved]` equal to
    the toolchain's proposal, and the loader's summary."""
    summary = _load(tmp_path)
    assert summary["ok"] is True and summary["flags"] == "on", summary
    assert summary["story"] == "S-1.01" and summary["cycle"] == "c-1"
    assert summary["branch"] == "main" and summary["mode"] == "local"
    project = Path(summary["directory"])

    from vsdd.config import load as config_load
    from vsdd.flags import settings as flags_settings
    from vsdd.state.decisions import decisions_list

    records = [record for _qualified, record in decisions_list(project, kind="spec")]
    assert records[0]["status"] == "approved", records
    assert records[0]["values"] == {"flags": "named"}, records
    assert records[0]["accepted"] == ["ADR-001"], records

    config = config_load(project / ".factory" / "factory.toml")
    assert flags_settings.state(config.data["flags"]) == "on"
    approved = config.data["flags"]["approved"]
    assert approved["decision"] == "ADR-001" and approved["source"] == "named"
    assert approved["enabled"] is True and approved["kill_switch_seconds"] == 30

    # The product layer stands in the checkout and the load is committed:
    # a clean checkout on main, as 3.5's post-check demanded.
    assert (project / "tally" / "flags.py").is_file()
    assert (project / "tally" / "flags.json").is_file()
    status = subprocess.run(
        ["git", "status", "--porcelain"], cwd=project, capture_output=True, text=True
    )
    assert status.stdout.strip() == "", status.stdout


def test_load_remote_pushes_the_product_commit(tmp_path):
    """3.5: with a remote, the product commit is pushed -- ``origin/main``
    is ``main``."""
    bare = tmp_path / "origin.git"
    summary = flag_layer.load(tmp_path / "proj", local=False, remote=str(bare))
    project = Path(summary["directory"])
    head = subprocess.run(
        ["git", "rev-parse", "main"], cwd=project, capture_output=True, text=True
    ).stdout.strip()
    pushed = subprocess.run(
        ["git", "rev-parse", "origin/main"], cwd=project, capture_output=True, text=True
    ).stdout.strip()
    assert head == pushed, (head, pushed)
    assert summary["mode"] == "pr", summary


def test_load_a_plain_approve_is_refused(tmp_path, monkeypatch):
    """D6/F-APPROVE through the loader: an ``approve`` with no ``flags``
    value is refused by the settle check -- step `approve`, nothing made
    quiet."""
    from vsdd.state import decisions as decisions_module

    real_settle = decisions_module.settle_decision

    def plain_settle(project, id, choice, values, note, session_id, **kw):
        return real_settle(project, id, choice, [], note, session_id, **kw)

    monkeypatch.setattr(decisions_module, "settle_decision", plain_settle)
    with pytest.raises(LoadFailed) as excinfo:
        flag_layer.load(tmp_path / "proj", local=True)
    assert excinfo.value.step == "approve", excinfo.value


def test_load_used_directory_is_refused(tmp_path, capsys):
    """5.2: a load is made fresh, never resumed -- a used directory is the
    loader's own refusal, exit 2, one ``load:`` line, no traceback."""
    used = tmp_path / "proj"
    first = flag_layer.main([str(used), "--local"])
    assert first == 0
    second = flag_layer.main([str(used), "--local"])
    assert second == 2
    err = capsys.readouterr().err
    assert "load: the directory is not empty" in err, err
    assert "Traceback" not in err, err


# --------------------------------------------------------------------------
# ov::shared -- D5, the four files byte for byte


def test_shared_files_equal_story_ready(tmp_path):
    """D5: the overlay keeps story-ready's contract, subsystem, capabilities
    and epic byte for byte -- the prompt, STORY_ID, the kills and the title
    check stand, only the oracle differs."""
    pairs = [
        ("factory/specs/product/contracts/1.01/BC-1.01.001.md",),
        ("factory/specs/architecture/SS-01.md",),
        ("factory/specs/product/domain/capabilities.md",),
        ("factory/stories/E-1/epic.md",),
    ]
    for (relative,) in pairs:
        mine = (OVERLAY / relative).read_bytes()
        theirs = (FIXTURES / "story-ready" / relative).read_bytes()
        assert mine == theirs, relative
    manifest = (OVERLAY / "overlay.toml").read_text(encoding="utf-8")
    assert 'story = "S-1.01"' in manifest and 'id = "c-1"' in manifest


# --------------------------------------------------------------------------
# ov::checks -- F-CHOICE and F-PLAN over the loaded project


def test_checks_find_nothing(tmp_path):
    """The loaded project is a sound flag system: F-CHOICE finds nothing
    and F-PLAN finds nothing. The knot WB-flags-duties-1 is cut (ORCH-360):
    the registry's [flag.frontmatter] ``default`` cell stays the
    string-only ``str?``, the overlay's record carries ``default: "false"``
    through the write judge, and F-RECORD parses that text as the boolean
    it names -- so no finding is accepted here any more."""
    summary = _load(tmp_path)
    project = Path(summary["directory"])

    from vsdd.flags import plan_checks

    choice = plan_checks.choice(project)
    assert not choice.findings, [one.get("key") for one in choice.findings]
    plan = plan_checks.plan(project, summary["cycle"])
    keys = [one.get("key") for one in plan.findings]
    assert keys == [], keys


# --------------------------------------------------------------------------
# ov::oracle -- red on the load, green on a reference change


def _run_oracle(project: Path, env: dict | None = None) -> subprocess.CompletedProcess:
    """The oracle the way the story probe runs it
    (``check_integration_holds_change``): the driver's own environment --
    whose TALLY_FLAGS, if any, is popped, since no leg, tier or workflow
    sets it -- plus ``UV_OFFLINE=1``. The oracle sets the two states'
    overrides in its own process (WR-flags-duties-1)."""
    environment = dict(os.environ)
    environment.pop("TALLY_FLAGS", None)
    environment["UV_OFFLINE"] = "1"
    environment.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    if env:
        environment.update(env)
    return subprocess.run(
        [sys.executable, "-B", str(OVERLAY / "oracle.py")],
        cwd=project, capture_output=True, text=True, timeout=120, env=environment,
    )


#: A delivered median that ignores the flag: it serves the value with the
#: flag off, the delivery AC-5 refuses.
IGNORE_FLAG_MEDIAN = '''

def median(values):
    """The median of BC-1.01.001, the flag ignored."""
    items = sorted(values)
    count = len(items)
    if not count:
        raise ValueError("median() requires at least one value")
    middle = count // 2
    return items[middle] if count % 2 else (items[middle - 1] + items[middle]) / 2
'''


def test_oracle_red_on_the_load_green_on_a_reference_change(tmp_path):
    """The oracle is red on the load -- the delivery is not there, and the
    flag-off state of AC-5 cannot be judged -- and green once the
    reference change is in: the oracle turns the flag off and on itself,
    in the environment the probe gives it, which sets no override. A
    delivery that serves ``median`` while the flag is off is red at the
    AC-5 check (WR-flags-duties-1)."""
    summary = _load(tmp_path)
    project = Path(summary["directory"])

    red = _run_oracle(project)
    assert red.returncode == 1, red.stdout + red.stderr
    assert "NotImplementedError" in red.stdout, red.stdout

    stats = project / "tally" / "stats.py"
    base_stats = stats.read_text(encoding="utf-8")
    stats.write_text(base_stats + REFERENCE_MEDIAN)
    init = project / "tally" / "__init__.py"
    base_init = init.read_text(encoding="utf-8")
    init.write_text(base_init.replace(
        "from .stats import mean, variance", "from .stats import mean, median, variance"
    ))

    green = _run_oracle(project)
    assert green.returncode == 0, green.stdout + green.stderr
    assert "oracle: every vector holds" in green.stdout, green.stdout

    # The flag off is checked, not assumed: a change that ignores the
    # flag -- median served with the override empty -- misses AC-5.
    stats.write_text(base_stats + IGNORE_FLAG_MEDIAN)
    ignored = _run_oracle(project)
    assert ignored.returncode == 1, ignored.stdout + ignored.stderr
    assert "raises NotImplementedError" in ignored.stdout, ignored.stdout
    assert "(returned" in ignored.stdout, ignored.stdout


# --------------------------------------------------------------------------
# ov::not_on, ov::inside -- 5.1 and 5.3


def test_not_on_and_a_precondition_unmet_are_refused(tmp_path, monkeypatch):
    """5.1: a fill that answers ``refused`` is step `flags`; a story
    precondition unmet is step `post` -- each one line, nothing quiet."""
    from vsdd.flags import fill as fill_module
    from vsdd.state import preconditions as preconditions_module

    def refused_fill(root, *, now=None):
        return {"state": "refused", "error": "the store is busy"}

    monkeypatch.setattr(fill_module, "fill", refused_fill)
    with pytest.raises(LoadFailed) as excinfo:
        flag_layer.load(tmp_path / "proj-flags", local=True)
    assert excinfo.value.step == "flags", excinfo.value
    assert "busy" in excinfo.value.reason, excinfo.value

    def unmet(root, workflow, **kw):
        return [{"name": "story_admitted", "met": False, "detail": "for the test"}]

    monkeypatch.setattr(preconditions_module, "check", unmet)
    with pytest.raises(LoadFailed) as excinfo:
        flag_layer.load(tmp_path / "proj-post", local=True)
    assert excinfo.value.step == "post", excinfo.value
    assert "story_admitted" in excinfo.value.reason, excinfo.value


def test_product_paths_resolve_inside_the_checkout(tmp_path, monkeypatch):
    """5.3: the product layer replaces files only inside the checkout -- a
    symlink in the product tree, and a path that resolves outside it, are
    step `product`'s refusal, and nothing was copied."""
    scratch = tmp_path / "overlay"
    import shutil

    shutil.copytree(OVERLAY, scratch, symlinks=True)
    outside = tmp_path / "outside.txt"
    outside.write_text("outside", encoding="utf-8")
    (scratch / "product" / "tally" / "escape.py").symlink_to(outside)

    monkeypatch.setattr(flag_layer, "PRODUCT", scratch / "product")
    with pytest.raises(LoadFailed) as excinfo:
        flag_layer.load(tmp_path / "proj", local=True)
    assert excinfo.value.step == "product", excinfo.value
    assert "symlink" in excinfo.value.reason, excinfo.value
    project = tmp_path / "proj"
    assert not (project / "tally" / "flags.py").exists(), "something was copied"
    assert (project / "tally" / "stats.py").is_file()  # the sample stands

    # A relative source that climbs out of the product layer is refused too,
    # by the resolve, before anything is copied.
    scratch2 = tmp_path / "overlay2"
    shutil.copytree(OVERLAY, scratch2, symlinks=True)
    climb = scratch2 / "product" / "tally" / "climb.py"
    climb.write_text("climb\n", encoding="utf-8")
    climb.resolve()  # a regular file that the copy would place under tally/
    monkeypatch.setattr(flag_layer, "PRODUCT", scratch2 / "product")
    monkeypatch.setattr(
        flag_layer, "_inside", lambda path, root: path.name != "climb.py"
    )
    with pytest.raises(LoadFailed) as excinfo:
        flag_layer.load(tmp_path / "proj2", local=True)
    assert excinfo.value.step == "product", excinfo.value
    assert "outside" in excinfo.value.reason, excinfo.value
    assert not (tmp_path / "proj2" / "tally" / "flags.py").exists()

    # A symlinked directory of the layer is a link, not a directory to
    # skip (WR-flags-duties-6): refused like the linked file, before
    # is_dir() reads through it.
    scratch3 = tmp_path / "overlay3"
    shutil.copytree(OVERLAY, scratch3, symlinks=True)
    (scratch3 / "product" / "linked").symlink_to(tmp_path)
    monkeypatch.setattr(flag_layer, "PRODUCT", scratch3 / "product")
    with pytest.raises(LoadFailed) as excinfo:
        flag_layer.load(tmp_path / "proj3", local=True)
    assert excinfo.value.step == "product", excinfo.value
    assert "symlink" in excinfo.value.reason, excinfo.value
    assert not (tmp_path / "proj3" / "tally" / "flags.py").exists()


def test_step_product_refuses_a_destination_outside_the_checkout(tmp_path):
    """5.3 with the real ``_inside`` (WR-flags-duties-5, the 'no resolve'
    break): a destination that resolves outside the checkout -- the
    checkout's ``tally/`` is a symlink to a scratch directory -- is step
    `product`'s refusal, and nothing was written through the link."""
    import subprocess as sp

    proj = tmp_path / "proj"
    (proj / "tally").mkdir(parents=True)
    (proj / "README.md").write_text("the sample\n", encoding="utf-8")
    for argv in (["init", "-q"], ["config", "user.email", "e2e@example"],
                 ["config", "user.name", "e2e"], ["add", "--", "."],
                 ["commit", "-q", "-m", "base"]):
        sp.run(["git", *argv], cwd=proj, check=True, capture_output=True)

    # The guard is silent while every destination resolves inside.
    flag_layer._step_product(proj, push=False)
    assert (proj / "tally" / "flags.py").is_file()

    # A destination that resolves outside: the checkout's tally/ is a
    # symlink to a scratch directory beside the checkout.
    held = tmp_path / "held"
    (proj / "tally").rename(held)
    away = tmp_path / "away"
    away.mkdir()
    (proj / "tally").symlink_to(away)

    with pytest.raises(LoadFailed) as excinfo:
        flag_layer._step_product(proj, push=False)
    assert excinfo.value.step == "product", excinfo.value
    assert "outside the checkout" in excinfo.value.reason, excinfo.value
    assert not list(away.iterdir()), "the product layer was copied through the link"


def test_flags_step_refuses_a_state_that_is_not_on(tmp_path, monkeypatch):
    """5.1 (WR-flags-duties-5): a fill that answers ok while the flag
    system stays off is step `flags`' own refusal -- the guard after the
    fill, not the post step's."""
    from vsdd.flags import fill as fill_module

    def idle_fill(root, *, now=None):
        return {"state": "skipped", "error": ""}

    monkeypatch.setattr(fill_module, "fill", idle_fill)
    monkeypatch.setattr(flag_layer, "_flags_state", lambda target: "off")
    with pytest.raises(LoadFailed) as excinfo:
        flag_layer.load(tmp_path / "proj", local=True)
    assert excinfo.value.step == "flags", excinfo.value
    assert "not on" in excinfo.value.reason, excinfo.value


def test_post_step_refuses_a_state_that_is_not_on(tmp_path, monkeypatch):
    """5.1 (WR-flags-duties-5): the post step's own not-on guard, past a
    flags step that passed."""
    monkeypatch.setattr(flag_layer, "_step_flags", lambda target: None)
    monkeypatch.setattr(flag_layer, "_flags_state", lambda target: "off")
    with pytest.raises(LoadFailed) as excinfo:
        flag_layer.load(tmp_path / "proj", local=True)
    assert excinfo.value.step == "post", excinfo.value
    assert "not on" in excinfo.value.reason, excinfo.value


def test_post_step_refuses_a_checkout_off_main(tmp_path):
    """3.5's post-check (WR-flags-duties-5): a checkout on another branch
    is step `post`'s refusal."""
    summary = _load(tmp_path)
    project = Path(summary["directory"])
    subprocess.run(["git", "checkout", "-q", "-b", "wip"], cwd=project,
                   check=True, capture_output=True)
    with pytest.raises(LoadFailed) as excinfo:
        flag_layer._step_post_checks(
            project, story=str(summary["story"]), cycle=str(summary["cycle"]))
    assert excinfo.value.step == "post", excinfo.value
    assert "not main" in excinfo.value.reason, excinfo.value


def test_post_step_refuses_a_dirty_checkout(tmp_path):
    """3.5's post-check (WR-flags-duties-5): an untracked file is step
    `post`'s refusal."""
    summary = _load(tmp_path)
    project = Path(summary["directory"])
    (project / "tally" / "scratch.txt").write_text("untracked\n", encoding="utf-8")
    with pytest.raises(LoadFailed) as excinfo:
        flag_layer._step_post_checks(
            project, story=str(summary["story"]), cycle=str(summary["cycle"]))
    assert excinfo.value.step == "post", excinfo.value
    assert "not clean" in excinfo.value.reason, excinfo.value


def test_post_step_git_failure_names_the_post_step(tmp_path, monkeypatch):
    """A git failure in the post step is step `post`'s, not every step's
    `product` (WR-flags-duties-9)."""
    summary = _load(tmp_path)
    project = Path(summary["directory"])
    monkeypatch.setattr(
        "vsdd.state.preconditions.check", lambda *a, **kw: [])
    (project / ".git").rename(project / ".git-held")
    try:
        with pytest.raises(LoadFailed) as excinfo:
            flag_layer._step_post_checks(
                project, story=str(summary["story"]), cycle=str(summary["cycle"]))
    finally:
        (project / ".git-held").rename(project / ".git")
    assert excinfo.value.step == "post", excinfo.value
    assert "git " in excinfo.value.reason, excinfo.value


def test_main_answers_the_three_exits(tmp_path, capsys):
    """Ordinary use row 4: the loader's own command line -- a load prints
    the summary and exits 0; a used directory exits 2; the refusals carry
    ``load:``. A call with neither or both of --local/--remote is refused."""
    used = tmp_path / "proj"
    assert flag_layer.main([str(used), "--local"]) == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary["flags"] == "on", summary

    assert flag_layer.main([str(used)]) == 2
    err = capsys.readouterr().err
    assert "--local" in err, err
    assert flag_layer.main([str(used), "--local", "--remote", str(tmp_path / "r")]) == 2
    capsys.readouterr()

    broke = tmp_path / "broken"
    broke.mkdir()
    (broke / "taken.txt").write_text("x", encoding="utf-8")
    assert flag_layer.main([str(broke), "--local"]) == 2
    err = capsys.readouterr().err
    assert "load: the directory is not empty" in err and "Traceback" not in err, err
