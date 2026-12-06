"""The round fix-hub-flag-scan (ORCH-631): at a hub the flag choice's scan
lists and reads the member's head in the member's own repository.

What the round found: the landed test held only that the two scan readers
were *asked* with the member's name; it never held that the scan measured.
On the base, ``plan_checks._scan_counts`` handed the readers the hub's root
with the member's head as ``rev``, and a member's commit is no object in the
hub's repository: both readers answered ``cannot measure: the source files
cannot be listed (git ls-tree ... exited 128: fatal: not a tree object)``,
cannot measure is a failure, and a hub whose toolchain file enables flags
could not pass the spec gate at all. These worlds hold the measured bound:

(a) a valid member's scan measures the member's own counts (red first, by
    the ``not a tree object`` line the unmeasured lists carry);
(b) the classes of the scan are the member's own view's, as the glob
    clause's ``_head_class_files`` answers them;
(c) a refusal stays a refusal, word for word and titled for its member;
(d) nothing matched is the proposal's own finding, not a fault of the scan;
(e) the readers are handed the member's git directory, never the hub's
    root; a single repository's answers do not move;
(f) the scan reads the head, not the checkout.

Every world is built from the landed fixtures (``hub_project``,
``flags_plan_project``); the runbook is named CLAUDE.md, never a spelling
of a file the fixture seeds; the second member is asked for by name.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
import tomllib
from pathlib import Path

from tests.unit._repo import _dump
from tests.unit.flags_plan_project import decision_record, proposal, project
from tests.unit.hub_project import (
    MEMBERS,
    admitted_story,
    caller,
    make_hub,
    vsdd,
    _git,
)

from vsdd.flags import plan_checks as PC

RUNBOOK = "CLAUDE.md"
IDENTITY = ["-c", "user.email=factory@example.test",
            "-c", "user.name=Factory Test"]
REL = dict(MEMBERS)


def _member_commit(member, rel: str, text: str) -> None:
    path = member / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    subprocess.run(["git", *IDENTITY, "add", "-A"], cwd=member, check=True,
                   capture_output=True)
    subprocess.run(["git", *IDENTITY, "commit", "-qm", f"probe: {rel}"],
                   cwd=member, check=True, capture_output=True)
    subprocess.run(["git", "push", "-q", "origin", "HEAD:main"], cwd=member,
                   check=True, capture_output=True)


def _hub(tmp_path, *, narrow_web=False, read_in=("api", "web"),
         runbook_in=("api", "web"), interface="interface/i.py",
         web_source=("src/**",)):
    """A hub whose toolchain file proposes flags: the play's worlds, each
    member reading ``flag("<name>-key")`` in its interface file and holding
    the runbook on its head unless a keyword takes it away."""
    hub = make_hub(tmp_path)
    proposal(hub, detected=True, interface=[interface], contracts=None,
             runbook=RUNBOOK)
    decision_record(hub)
    if narrow_web:
        factory = hub / ".factory" / "factory.toml"
        data = tomllib.loads(factory.read_text(encoding="utf-8"))
        for entry in data["repo"]:
            if entry["name"] == "web":
                entry["paths"] = {"source": list(web_source), "tests": [],
                                  "docs": [RUNBOOK], "harness": [], "ci": [],
                                  "manifests": [], "repo_config": []}
        factory.write_text("\n".join(_dump(data)) + "\n", encoding="utf-8")
    for name, rel in MEMBERS:
        if name in read_in:
            _member_commit(hub / rel, interface,
                           f'VALUE = flag("{name}-key")\n')
            if name == "web" and not narrow_web:
                _member_commit(hub / rel, "lib/b.py", "FLAGS_WEB = 1\n")
            if name == "web" and narrow_web:
                _member_commit(hub / rel, "lib/x.py",
                               'OTHER = flag("outside-key")\n')
        if name in runbook_in:
            _member_commit(hub / rel, RUNBOOK,
                           f"# {name}\nTurn the flag off in the source.\n")
    return hub


def _record_trees(monkeypatch, seen: list) -> None:
    """Record the tree every scan reader is handed, beside the landed
    test's recording of the ``repo`` keyword."""
    from vsdd.flags import story_checks as SCK

    real_reads, real_bypasses = SCK.reads, SCK.bypasses

    def reads_rec(tree, config, **kwargs):
        seen.append(("reads", Path(tree)))
        return real_reads(tree, config, **kwargs)

    def bypasses_rec(tree, config, **kwargs):
        seen.append(("bypasses", Path(tree)))
        return real_bypasses(tree, config, **kwargs)

    monkeypatch.setattr(SCK, "reads", reads_rec)
    monkeypatch.setattr(SCK, "bypasses", bypasses_rec)


def _command(hub, tmp_path, *expect_exit):
    """The real command at the hub, a home of its own per call: a cycle is
    opened first (the gate refuses 'no open cycle' without one)."""
    home = Path(tempfile.mkdtemp(dir=str(tmp_path)))
    admitted_story(hub, home, story="S-1.01", repo="api")
    code, out, err = vsdd(hub, "gate", "spec", "--only", "flags", "--json",
                          key=caller(hub),
                          tmp=Path(tempfile.mkdtemp(dir=str(tmp_path))))
    answer = json.loads(out)
    rows = [one for one in answer.get("findings", [])
            if str(one.get("key", "")).startswith("F-")]
    if expect_exit:
        assert code == expect_exit[0], (answer, err)
    return answer, rows


def test_valid_members_measure_their_own_counts(tmp_path):
    """A member whose proposal is valid is measured in its own repository:
    no unmeasured line, the member's own counts, the gate's row silent, and
    the real command passes for both members."""
    hub = _hub(tmp_path)
    out_api = PC.choice(hub, repo="api")
    assert out_api.metrics["head"] == \
        _git(hub / REL["api"], "rev-parse", "HEAD").stdout.strip(), \
        out_api.metrics
    assert out_api.metrics["unmeasured"] == [], out_api.metrics
    assert list(out_api.findings) == [], out_api.findings
    assert out_api.metrics["counts"] == \
        {"keyed": 1, "unkeyed": 0, "bypasses": 0}, out_api.metrics
    out_web = PC.choice(hub, repo="web")
    assert out_web.metrics["unmeasured"] == [], out_web.metrics
    assert list(out_web.findings) == [], out_web.findings
    assert out_web.metrics["counts"] == \
        {"keyed": 1, "unkeyed": 0, "bypasses": 1}, out_web.metrics
    from vsdd.config import load
    from vsdd.gates import gate_spec

    found = gate_spec._f_choice({"root": hub,
                                 "config": load(hub / ".factory" /
                                                "factory.toml"),
                                 "run_flags": True})
    assert found == [], found
    answer, rows = _command(hub, tmp_path, 0)
    assert rows == [], answer
    flags = (answer.get("metrics") or {}).get("flags") or {}
    assert flags.get("members") == ["api", "web"], flags
    assert flags.get("unmeasured") == [], flags


def test_the_members_view_classes_the_scan(tmp_path, monkeypatch):
    """The scan's path classes are the member's own view's: web's narrowed
    view leaves its second read, in a file of no class, uncounted, and the
    file every counted read stands in is one of the glob clause's own
    ``source`` answers for that member. The readers are handed the member's
    view as the proposal's configuration: one project, no ``[[repo]]``
    entries — not the hub's own configuration, whose ``[[repo]]`` entries
    the classing would read again by the tree's location."""
    hub = _hub(tmp_path, narrow_web=True, interface="src/i.py",
               web_source=("src/**", "defs/**"))
    from vsdd.flags import story_checks as SCK

    captured: dict = {}
    counted: dict = {}
    real_reads, real_bypasses = SCK.reads, SCK.bypasses

    def reads_rec(tree, config, **kwargs):
        captured[kwargs.get("repo", "")] = config
        result = real_reads(tree, config, **kwargs)
        seen = counted.setdefault(kwargs.get("repo", ""), {})
        seen.setdefault("reads", []).extend(
            item.path for item in result.items)
        return result

    def bypasses_rec(tree, config, **kwargs):
        captured[kwargs.get("repo", "")] = config
        result = real_bypasses(tree, config, **kwargs)
        seen = counted.setdefault(kwargs.get("repo", ""), {})
        seen.setdefault("bypasses", []).extend(
            item.path for item in result.items)
        return result

    monkeypatch.setattr(SCK, "reads", reads_rec)
    monkeypatch.setattr(SCK, "bypasses", bypasses_rec)

    for name in ("api", "web"):
        outcome = PC.choice(hub, repo=name)
        assert outcome.metrics["unmeasured"] == [], outcome.metrics
        assert list(outcome.findings) == [], outcome.findings
        assert outcome.metrics["counts"] == \
            {"keyed": 1, "unkeyed": 0, "bypasses": 0}, outcome.metrics
        classed = PC._head_class_files(hub, outcome.metrics["head"],
                                       PC._member_config(hub, name), "source",
                                       repo=name)
        assert "src/i.py" in classed, classed
        seen = counted[name]
        for path in (*seen["reads"], *seen["bypasses"]):
            assert path in classed, (name, path, classed)
        handed = captured[name].data
        assert handed.get("project", {}).get("layout") == "single", handed
        assert "repo" not in handed, sorted(handed)
        assert handed.get("paths") == PC._member_config(hub, name).data.get(
            "paths"), (name, handed.get("paths"))
    outside = PC._head_class_files(hub, PC.choice(hub, repo="web")
                                   .metrics["head"],
                                   PC._member_config(hub, "web"), "source",
                                   repo="web")
    assert "lib/x.py" not in outside, outside


def test_a_refusal_stays_titled_for_its_member(tmp_path):
    """api's head lacks the runbook: the same refusal as ever, word for
    word, counts null, while web is measured; the command exits 1 and its
    one finding is titled for api."""
    hub = _hub(tmp_path, runbook_in=("web",))
    out_api = PC.choice(hub, repo="api")
    assert len(out_api.findings) == 1, out_api.findings
    assert out_api.findings[0]["key"].startswith("F-CHOICE:runbook:"), \
        out_api.findings
    assert out_api.findings[0]["title"] == \
        "the runbook 'CLAUDE.md' is not on the integration head", \
        out_api.findings
    assert out_api.metrics["counts"] is None, out_api.metrics
    assert out_api.metrics["unmeasured"] == [], out_api.metrics
    out_web = PC.choice(hub, repo="web")
    assert list(out_web.findings) == [], out_web.findings
    assert out_web.metrics["unmeasured"] == [], out_web.metrics
    assert out_web.metrics["counts"] == \
        {"keyed": 1, "unkeyed": 0, "bypasses": 1}, out_web.metrics
    answer, rows = _command(hub, tmp_path, 1)
    assert len(rows) == 1, answer
    assert str(rows[0]["title"]).startswith("api: "), rows


def test_nothing_matched_is_the_proposals_finding(tmp_path):
    """``detected = true`` and no member reads a flag: each member answers
    the one nothing_matched finding, measured at zeros — the scan ran."""
    hub = _hub(tmp_path, read_in=())
    for name in ("api", "web"):
        outcome = PC.choice(hub, repo=name)
        keys = [one["key"] for one in outcome.findings]
        assert len(keys) == 1, outcome.findings
        assert keys[0].startswith("F-CHOICE:nothing_matched:"), \
            outcome.findings
        assert outcome.metrics["counts"] == \
            {"keyed": 0, "unkeyed": 0, "bypasses": 0}, outcome.metrics
        assert outcome.metrics["unmeasured"] == [], outcome.metrics


def test_the_readers_are_handed_the_members_git(tmp_path, monkeypatch):
    """The tree each reader is handed at a member is the member's own git
    directory, never the hub's root: the threading the landed test never
    held."""
    hub = _hub(tmp_path)
    seen: list = []
    _record_trees(monkeypatch, seen)
    out_api = PC.choice(hub, repo="api")
    member_git = PC._git_at(hub, "api")
    assert seen == [("reads", member_git), ("bypasses", member_git)], seen
    assert member_git != hub, member_git
    assert out_api.metrics["counts"] == \
        {"keyed": 1, "unkeyed": 0, "bypasses": 0}, out_api.metrics


def test_a_single_repository_is_unmoved(tmp_path, monkeypatch):
    """Without a member everything answers as before: the readers' tree is
    the project's root, the counts are measured, and a project whose head
    holds the proposal alone keeps its one runbook finding."""
    root = project(tmp_path)
    seen: list = []
    _record_trees(monkeypatch, seen)
    outcome = PC.choice(root)
    assert seen == [("reads", root), ("bypasses", root)], seen
    assert list(outcome.findings) == [], outcome.findings
    assert outcome.metrics["counts"] == \
        {"keyed": 1, "unkeyed": 0, "bypasses": 0}, outcome.metrics
    plain = project(tmp_path / "bare", product_files=False)
    none_out = PC.choice(plain)
    assert len(none_out.findings) == 1, none_out.findings
    assert none_out.findings[0]["key"].startswith("F-CHOICE:runbook:"), \
        none_out.findings


def test_the_scan_reads_the_head_not_the_checkout(tmp_path):
    """A read the checkout holds and the head does not is not counted: the
    scan reads the commit, as its ``rev`` says."""
    hub = _hub(tmp_path)
    member = hub / REL["api"]
    (member / "interface" / "i.py").write_text(
        'VALUE = flag("api-key")\nEXTRA = flag("spare-key")\n',
        encoding="utf-8")
    out_api = PC.choice(hub, repo="api")
    assert out_api.metrics["unmeasured"] == [], out_api.metrics
    assert out_api.metrics["counts"] == \
        {"keyed": 1, "unkeyed": 0, "bypasses": 0}, out_api.metrics
