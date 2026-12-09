"""Surveys at a hub (plan widen/wave-4/hub-state.md 3.6, 3.7; the ``f`` and
``r`` rows of section 7, through the real frame machine): the ``--repo``
refusals and their remedies (M1, M3, M9), the member's ``project_dir`` and
scope, the ``multi`` frame and checkpoint, and the route's rows at a hub by
hand. A skipped test waits for another unit's fix round; its reason names
the entry."""

from __future__ import annotations

import json

import pytest

from tests.unit.hub_project import SESSION, make_hub, vsdd
from tests.unit.story_ready import write_caller


def _data(out: str) -> dict:
    return json.loads(out)


def _survey(hub, *extra: str, tmp=None, **kw):
    key = kw.pop("key", None) or write_caller(hub, session_id=SESSION)
    return vsdd(hub, "survey", *extra, "--json", key=key, tmp=tmp, **kw)


def test_f_refused(tmp_path):
    """Row 15: `--repo` in a single project (M1), absent for `wave` (M3),
    given to `verify` (M9), each exit 2 with the M-text and nothing written."""
    from tests.unit._repo import make_project

    single = make_project(tmp_path)
    code, out, _err = _survey(single, "wave", "--repo", "api", tmp=tmp_path)
    assert code == 2
    assert _data(out)["error"] == "--repo api: this project is not a hub"

    hub = make_hub(tmp_path)
    code, out, _err = _survey(hub, "wave", tmp=tmp_path)
    assert code == 2
    assert _data(out)["error"] == (
        "survey wave at a hub needs --repo <name> (members: api, web)"
    )
    code, out, _err = _survey(hub, "verify", "--repo", "api", tmp=tmp_path)
    assert code == 2
    assert _data(out)["error"] == (
        "survey verify runs once at the hub: run it without --repo"
    )
    # M1's remedy: the same line typed without --repo runs the hub walk
    # (verify at the hub level is row 9 of 1.4; refused without --repo is
    # its accepted form)
    code, out, _err = _survey(hub, "verify", tmp=tmp_path)
    assert code in (0, 1)  # it ran, refused by its own preconditions at most


def _hub_story_ready(hub, tmp) -> None:
    """The hub with its cycle open, its [commands] set and the member story
    written — the preconditions the story survey checks before its frames."""
    from tests.unit.story_ready import run_vsdd

    code, out, err = run_vsdd(hub, "config", "set", "commands.test", "true",
                              environ={"HOME": str(tmp)})
    assert code == 0, (out, err)
    code, out, err = run_vsdd(hub, "config", "set", "commands.test_report",
                              "junit:report.xml", environ={"HOME": str(tmp)})
    assert code == 0, (out, err)
    from tests.e2e.fixtures.load import make_ready

    make_ready(hub, cycle="c-1", title="Hub cycle",
               waves={"W-01": ["S-1.01"]}, session=SESSION, flush=False)
    _member_story(hub)


def test_f_story(tmp_path):
    """Row 4: a member's story runs in the member: `project_dir` the
    member's directory, the scope the member's. The story file carries
    `repo = "api"`."""
    hub = make_hub(tmp_path)
    _hub_story_ready(hub, tmp_path)
    code, out, _err = _survey(hub, "story", "--subject", "S-1.01", tmp=tmp_path)
    data = _data(out)
    assert code == 0, data
    assert data["project_dir"] == str(hub / "repos/api")


def test_f_multi(tmp_path):
    """Row 8: `survey multi` and `checkpoint multi` answer the members and
    close no unit (3.6)."""
    hub = make_hub(tmp_path)
    key = write_caller(hub, session_id=SESSION)
    code, out, _err = vsdd(hub, "survey", "multi", "--json", key=key, tmp=tmp_path)
    data = _data(out)
    assert code == 0, data
    frame = data["config"]["frame"]
    names = [row["name"] for row in frame["repos"]]
    assert names == ["api", "web"]
    assert frame["order"] == ["api", "web"]
    assert all(row["state"] == "present" for row in frame["repos"])
    code, out, _err = vsdd(
        hub, "checkpoint", "multi", "--run", data["run_id"], "--json", key=key,
        tmp=tmp_path)
    close = _data(out)
    # The checkpoint closes no unit; the answer's next is the route's at the
    # hub: no member baselined yet, so `ingest` with no member named (3.7)
    assert close["status"] == "done", close
    assert close["next"]["command"] == "ingest", close
    assert close["next"]["args"] == {}, close
    # --stage of a stage no row is due for is refused loudly (r::row3's law)
    code, out, _err = vsdd(
        hub, "survey", "multi", "--stage", "no-such-stage", "--json", key=key,
        tmp=tmp_path)
    assert code == 2
    assert "is not a due stage" in _data(out)["error"]


def test_f_paths(tmp_path):
    """Rows 8 and 9, one case per row of 3.6's table (WR-hub-state-10):
    every answer's exit, `project_dir`, `head` and `config.frame` are
    asserted unconditionally — the member frames answer the member, the
    hub-level frames the root with `SH.head`, and `config.frame` carries
    `repo`, `repos` at the hub level."""
    hub = make_hub(tmp_path)
    key = write_caller(hub, session_id=SESSION)
    from vsdd.state.locks import lock_entries

    # spike, --repo optional: the root and SH.head, the member's name in
    # the frame beside every member's
    code, out, _err = vsdd(hub, "survey", "spike", "--repo", "api", "--json",
                           key=key, tmp=tmp_path)
    data = _data(out)
    assert code == 0, data
    assert data["project_dir"] == str(hub)
    # re-pinned by fix-hub-head (ORCH-207; the old text pinned the hub's own
    # site into the set: `SH.head([SH.site(hub, ""), SH.site(hub, "api"),
    # SH.site(hub, "web")])`): P1's string over the members alone, computed
    # by hand — every `[[repo]]` entry's integration branch head. The hand
    # computation is a plain loop with the imports local to this test: the
    # module block stays byte for byte the base's (fix-hub-head-C1-1; the
    # floor is 3.11 and a nested multi-line f-string is 3.12+ syntax).
    import hashlib
    import subprocess

    member_lines = []
    for name, rel in (("api", "repos/api"), ("web", "repos/web é")):
        head = subprocess.run(
            ["git", "-C", str(hub / rel), "rev-parse", "main"],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
        member_lines.append(f"{name} {head}")
    member_lines.sort()
    assert data["head"] == hashlib.sha1(
        "\n".join(member_lines).encode("utf-8")
    ).hexdigest()
    frame = data["config"]["frame"]
    assert frame["repo"] == "api" and frame["repos"] == ["api", "web"], frame

    # multi --repo api: the member's lock scope is the run's (D5); the
    # frame's own repos table stands beside the run's member name
    code, out, _err = vsdd(hub, "survey", "multi", "--repo", "api", "--json",
                           key=key, tmp=tmp_path)
    data = _data(out)
    assert code == 0, data
    assert data["project_dir"] == str(hub)
    frame = data["config"]["frame"]
    assert frame["repo"] == "api", frame
    assert [row["name"] for row in frame["repos"]] == ["api", "web"], frame
    held = [row for row in lock_entries(hub) if row.get("run") == data["run_id"]]
    assert held and held[0]["scope"] == "api:main", held
    code, out, _err = vsdd(hub, "checkpoint", "multi", "--run", data["run_id"],
                           "--json", key=key, tmp=tmp_path)
    assert code == 0
    assert lock_entries(hub) == []

    # ingest at the hub level: the root, both members named
    code, out, _err = vsdd(hub, "survey", "ingest", "--json", key=key, tmp=tmp_path)
    data = _data(out)
    assert code == 0, data
    assert data["project_dir"] == str(hub)
    frame = data["config"]["frame"]
    assert frame["repo"] == "" and frame["repos"] == ["api", "web"], frame

    # verify at the hub level: rows met with the wave closed, the root again
    # (the ingest run's lock released first: one run at a time, D5)
    code, out, _err = vsdd(hub, "lock", "release", "--json", key=key, tmp=tmp_path)
    assert code in (0, 1), out
    _wave_closed_for_verify(hub, tmp_path)
    code, out, _err = vsdd(hub, "survey", "verify", "--json", key=key, tmp=tmp_path)
    data = _data(out)
    assert code == 0, data
    assert data["project_dir"] == str(hub)
    frame = data["config"]["frame"]
    assert frame["repo"] == "" and frame["repos"] == ["api", "web"], frame

    # maintain --repo api: the member frame answers the member's directory
    code, out, _err = vsdd(hub, "lock", "release", "--json", key=key, tmp=tmp_path)
    assert code in (0, 1), out
    code, out, _err = vsdd(hub, "survey", "maintain", "--repo", "api", "--json",
                           key=key, tmp=tmp_path)
    data = _data(out)
    assert code == 0, data
    assert data["project_dir"] == str(hub / "repos" / "api"), data
    frame = data["config"]["frame"]
    assert frame["repo"] == "api", frame

    # a single project's answer stands: no hub keys in the frame
    from tests.unit._repo import make_project

    single = make_project(tmp_path)
    skey = write_caller(single, session_id=SESSION)
    code, out, _err = vsdd(single, "survey", "maintain", "--json", key=skey,
                           tmp=tmp_path)
    data = _data(out)
    assert code in (0, 1), data  # it ran; its own rows' refusal at worst
    frame = data.get("config", {}).get("frame", {})
    assert "repo" not in frame and "repos" not in frame, frame


def _wave_closed_for_verify(hub, tmp) -> None:
    """The verify row's arrangement: the commands set, the cycle's plan
    closed with the wave, its one part closed — verify_ready met."""
    from tests.unit.story_ready import run_vsdd
    from vsdd.state.cycles import closure_update

    for key, value in (("commands.test", "true"),
                       ("commands.test_report", "junit:report.xml")):
        code, out, err = run_vsdd(hub, "config", "set", key, value,
                                  environ={"HOME": str(tmp)})
        assert code == 0, (out, err)
    from tests.e2e.fixtures.load import make_ready

    make_ready(hub, cycle="c-1", title="Hub cycle",
               waves={"W-01": ["S-1.01"]}, session=SESSION, flush=False)
    _member_story(hub)  # the wave's story artifact: owes_part reads its repo
    closure_update(hub, "c-1", "wave", "W-01.api",
                   lambda record: record.update({"state": "closed"}))


def _reference(hub, name: str) -> None:
    """``.reference/<name>``: a clone of the member's remote — the snapshot
    the ingest's ``reference_present`` row reads for a named subject."""
    import subprocess

    from vsdd.config import load as load_config
    from vsdd.hub import NAME_RE, entries

    config = load_config(hub / ".factory" / "factory.toml")
    url = next(
        str(entry.get("url", ""))
        for entry in entries(config)
        if NAME_RE.fullmatch(str(entry.get("name", ""))) and str(entry.get("name", "")) == name
    )
    subprocess.run(
        ["git", "clone", "-q", url, str(hub / ".reference" / name)],
        check=True, capture_output=True, text=True,
    )


def test_f_wave(tmp_path):
    """Row 5: `survey wave --repo api` then `web` — the subject is the
    member's part `W-NN.<repo>` (D4, WR-hub-state-1), `config.frame` gives
    `{wave, repo}` unconditionally, each `checkpoint wave` keys only its
    part's closure, and the wave is closed only when both parts are."""
    hub = make_hub(tmp_path)
    _hub_story_ready(hub, tmp_path)
    _second_story(hub)
    # the plan lists both members' stories in the wave: each owes a part
    from vsdd.state.cycles import closure_read, closure_update

    closure_update(
        hub, "c-1", "plan", "",
        lambda record: record.update(
            {"waves": {"W-01": ["S-1.01", "S-1.02"]}}),
    )
    key = write_caller(hub, session_id=SESSION)
    subjects = {}
    for name in ("api", "web"):
        code, out, _err = _survey(hub, "wave", "--repo", name, tmp=tmp_path)
        data = _data(out)
        assert code == 0, data  # WR-hub-state-1: the part's run starts
        subjects[name] = data["subject"]
        assert data["subject"] == "W-01." + name, data
        frame = data.get("config", {}).get("frame", {})
        assert frame.get("wave") == "W-01" and frame.get("repo") == name, frame
        # the run's own checkpoint keys its part's closure: the part's
        # closure is written, and no closure appears that the part's run
        # did not carry (a subject of '' would be every member's shared one)
        before = {
            other: closure_read(hub, "c-1", "wave", "W-01." + other) is not None
            for other in ("api", "web")
        }
        code, out, _err = vsdd(
            hub, "checkpoint", "wave", "--run", data["run_id"], "--json",
            key=key, tmp=tmp_path)
        assert _data(out)["status"] in ("partial", "blocked", "done", "failed")
        assert closure_read(hub, "c-1", "wave", "W-01." + name) is not None
        for other in ("api", "web"):
            if other != name and not before[other]:
                assert closure_read(hub, "c-1", "wave", "W-01." + other) is None
    assert subjects["api"] != subjects["web"]  # two parts, not one subject
    # the parts close separately; the wave closes when both are closed.
    # (The close itself is the close rule's, whose wave gate's hub half
    # hub-gates builds; here the states stand for a passed close.)
    from vsdd.state import hub as SH

    closure_update(hub, "c-1", "wave", "W-01.api",
                   lambda record: record.update({"state": "closed"}))
    assert SH.wave_closed(hub, "c-1", "W-01") is False
    closure_update(hub, "c-1", "wave", "W-01.web",
                   lambda record: record.update({"state": "closed"}))
    assert SH.wave_closed(hub, "c-1", "W-01") is True


def _second_story(hub, repo: str = "web", story: str = "S-1.02") -> None:
    """The web member's story of the wave, of the row 5 arrangement."""
    epic = "E-1"
    path = hub / ".factory" / "stories" / epic / f"{story}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(
            [
                "---",
                f"id: {story}",
                "title: Member story",
                "status: draft",
                "cycle: c-1",
                "kind: fix",
                "priority: P1",
                "criticality: medium",
                "contracts: [BC-1.00.001]",
                "demo: false",
                f"repo: {repo}",
                "---",
                "",
                "## Acceptance criteria",
                "",
                "### AC-1 (BC-1.00.001)",
                "",
                "The member story holds.",
                "",
            ]
        ),
        encoding="utf-8",
    )
    from vsdd.state.commits import flush

    result = flush(hub, "the second member's story file")
    assert result["state"] in ("committed", "clean"), result


def test_f_remedies(tmp_path):
    """Every refusal names its remedy, and the remedy is the text a person
    runs as typed (WR-hub-state-20)."""
    hub = make_hub(tmp_path)
    _hub_story_ready(hub, tmp_path)
    key = write_caller(hub, session_id=SESSION)

    # M4's remedy, typed: status --fix brings the member back
    import shutil

    shutil.move(hub / "repos/api", hub.parent / "moved-api")
    code, out, _err = _survey(hub, "story", "--subject", "S-1.01", tmp=tmp_path)
    data = _data(out)
    text = data.get("error", "")
    assert "member api is not cloned" in text and "run vsdd status --fix" in text
    fixer = vsdd(hub, "status", "--fix", "--json", key=key, tmp=tmp_path)
    assert fixer[0] in (0, 1), fixer
    assert (hub / "repos/api" / ".git").exists()

    # a story naming an unknown member carries the members in its remedy
    story_path = hub / ".factory" / "stories" / "E-1" / "S-1.09.md"
    story_path.write_text(
        (hub / ".factory" / "stories" / "E-1" / "S-1.01.md").read_text(
            encoding="utf-8"
        ).replace("id: S-1.01", "id: S-1.09").replace("repo: api", "repo: nosuch"),
        encoding="utf-8",
    )
    from vsdd.state.commits import flush

    flush(hub, "the story file with an unknown member")
    code, out, _err = _survey(hub, "story", "--subject", "S-1.09", tmp=tmp_path)
    data = _data(out)
    text = data.get("error", "")
    assert "is no [[repo]] entry" in text
    assert "set repo = api" in text and "web" in text
    assert "in its frontmatter" in text

    # that refusal's remedy, typed as an edit: the frontmatter corrected,
    # the file commits and the story is admitted for the legs that follow
    story_path.write_text(
        story_path.read_text(encoding="utf-8").replace("repo: nosuch", "repo: api"),
        encoding="utf-8",
    )
    flush(hub, "the unknown-member story corrected")

    # the mismatch refusal: a --repo that is not the story's own is refused,
    # and its remedy runs as typed (WR-hub-state-20)
    code, out, _err = _survey(hub, "story", "--subject", "S-1.01", "--repo",
                              "web", tmp=tmp_path)
    assert code == 2
    text = _data(out).get("error", "")
    assert "--repo web: story S-1.01 runs in api" in text, text
    assert "run survey story --subject S-1.01 without --repo" in text, text
    # the remedy, typed: the same survey without --repo answers the story
    code, out, _err = _survey(hub, "story", "--subject", "S-1.01", tmp=tmp_path)
    data = _data(out)
    assert code == 0, data
    assert data["project_dir"] == str(hub / "repos/api")

    # a non-string repo is refused with the members named, and the remedy —
    # correcting the frontmatter — is the text a person edits as typed
    from vsdd.state.cycles import closure_update

    closure_update(
        hub, "c-1", "plan", "",
        lambda record: record.update({"waves": {"W-01": ["S-1.01", "S-1.08"]}}),
    )
    story_path = hub / ".factory" / "stories" / "E-1" / "S-1.08.md"
    story_path.write_text(
        (hub / ".factory" / "stories" / "E-1" / "S-1.01.md").read_text(
            encoding="utf-8"
        ).replace("id: S-1.01", "id: S-1.08").replace("repo: api", "repo: 3"),
        encoding="utf-8",
    )
    from vsdd.state.commits import flush

    flush(hub, "the story file with a non-string repo")
    code, out, _err = _survey(hub, "story", "--subject", "S-1.08", tmp=tmp_path)
    data = _data(out)
    text = data.get("error", "")
    assert "repo is int, not a string" in text, text
    assert "set repo = api" in text and "web" in text and "in its frontmatter" in text
    # the remedy, typed as an edit: the frontmatter corrected, the story runs
    story_path.write_text(
        story_path.read_text(encoding="utf-8").replace("repo: 3", "repo: api"),
        encoding="utf-8",
    )
    flush(hub, "the story file with its member corrected")
    # the member's scope is free again before the story runs (the admitted
    # S-1.01 run of the mismatch remedy holds it live)
    code, out, _err = vsdd(hub, "lock", "release", "--json", key=key, tmp=tmp_path)
    assert code in (0, 1), out
    code, out, _err = _survey(hub, "story", "--subject", "S-1.08", tmp=tmp_path)
    data = _data(out)
    assert code == 0, data

    # the ingest refusal for a member whose baseline stands: its remedy is
    # the command without --repo
    from vsdd.state.cycles import STANDING, closure_update
    from vsdd.gates.baseline import create as bl_create
    from vsdd.state import hub as SH

    # the cell's arrangement (the pass co-final-product-298-r2-2): web's
    # baseline record is written before the closure is closed by hand, so
    # the one reader reads web baselined — closed with its record — and
    # what the survey prints is refused at exit 2 with every landed text,
    # as on since. Where the closure reads closed with no record behind it
    # the one reader names the member and what the survey prints is
    # accepted when typed — that cell stands in test_co_final_product_
    # 298_round.py::test_the_one_reader_reads_the_import_cell_alike.
    bl_create(hub, "ingest", head=SH.hub_heads(hub)["web"], repo="web")
    closure_update(
        hub, STANDING, "ingest", "web",
        lambda record: record.update({"state": "closed"}),
    )
    code, out, _err = _survey(hub, "ingest", "--repo", "web", tmp=tmp_path)
    assert code == 2
    text = _data(out).get("error", "")
    # leveled with the approved specification (the round
    # co-final-product-298's M2, ORCH-1567's cell (i)): the refusal names
    # the members that hold no baseline for their own runs, never the
    # hub-level run the gate refuses — the base's 'run survey ingest
    # without --repo' remedy stood where the specification was not approved
    assert "its baseline stands" in text
    assert "the specification is approved" in text and "without --repo" not in text, text
    assert "vsdd survey ingest --repo api" in text, text
    # the standing baseline is this test's arrangement: reopened for the
    # tests that follow
    closure_update(hub, STANDING, "ingest", "web",
                   lambda record: record.update({"state": "open"}))


def test_f_cross_hold(tmp_path):
    """Row 11: a `cross_repo` delta in the feature closure holds the close
    while the named repository has no admitted story (WR-hub-state-13)."""
    hub = make_hub(tmp_path)
    from types import SimpleNamespace

    from vsdd.state.cycles import closure_update
    from vsdd.state.surveys.row_hub import hub_cross_hold

    closure_update(
        hub, "c-1", "feature", "",
        lambda record: record.update({"delta": {"cross_repo": ["web"]}}),
    )
    # no admitted story of web yet: the hold names the member
    ctx = SimpleNamespace(root=hub, cycle="c-1", hold=[], errors=[])
    hub_cross_hold(ctx)
    assert any("web" in line for line in ctx.hold), ctx.hold
    # the member's story admitted the tool's way: the close is not held
    from tests.unit.hub_project import admitted_story

    admitted_story(hub, tmp_path, story="S-1.02", repo="web")
    ctx = SimpleNamespace(root=hub, cycle="c-1", hold=[], errors=[])
    hub_cross_hold(ctx)
    assert ctx.hold == [], ctx.hold
    assert ctx.errors == [], ctx.errors


def test_f_ingest(tmp_path):
    """Row 7 through the real command: every member's inventory rows, the
    member's path in the prefix (3.6), `--repo web` alone keyed by the
    member's name (WR-hub-state-C1-2), the gated stage reported not done
    by the ingest gate's own joined answer — the widening's hub-gates
    measures the gate at a hub, so the old hold note is gone — and the
    amendment held once the specification is approved. Breaks: listing the
    hub's own directories, dropping the prefix, `subject = ''`."""
    hub = make_hub(tmp_path)
    key = write_caller(hub, session_id=SESSION)
    from tests.unit.story_ready import run_vsdd

    for key_, value in (("commands.test", "true"),
                        ("commands.test_report", "junit:report.xml")):
        code, out, err = run_vsdd(hub, "config", "set", key_, value,
                                  environ={"HOME": str(tmp_path)})
        assert code == 0, (out, err)

    def release_previous(run_id: str) -> None:
        # the hub-level run holds every member's scope until it is released
        # (5.2); the next run's member scope waits on it. Released, not
        # checkpointed: the hub-level run writes no standing closure here,
        # so the member runs' keying shows alone.
        code, out, _err = vsdd(hub, "lock", "release", "--json", key=key,
                               tmp=tmp_path)
        assert code in (0, 1), out

    code, out, _err = vsdd(hub, "survey", "ingest", "--json", key=key,
                           tmp=tmp_path)
    data = _data(out)
    assert code == 0, data
    frame = data["config"]["frame"]
    assert frame["mode"] == "project"
    # the frame's members: every [[repo]] entry a name and its path under
    # the root (the widening's WR-hub-gates-C1-6), the hub sentence of
    # ingest.js's prompts fed by the real survey
    assert frame["members"] == [{"name": "api", "path": "repos/api"},
                                {"name": "web", "path": "repos/web é"}], frame
    assert data["subject"] == ""  # no reference subject: the member run is project
    dirs = [row["dir"] for row in frame["inventory"]]
    assert dirs, frame
    assert all(row.startswith("repos/api/") or row.startswith("repos/web")
               for row in dirs), dirs
    # the gated coverage stage is not done, its reason named, ok answers
    assert "coverage" not in data["done"]
    # since the widening's hub-gates the ingest gate measures at a hub —
    # once a member, the answers joined — so the hub refusal that fed the
    # survey's hold note (WR-hub-state-4) is gone; a failure the gate
    # measured is no note, and the stage stays undone by the gate's own
    # joined answer, its failures named for the members
    assert data["config"]["notes"] == [], data["config"]["notes"]
    _gate_code, gate_out, _gate_err = vsdd(hub, "gate", "ingest", "--run",
                                           data["run_id"], "--json", key=key,
                                           tmp=tmp_path)
    gate_data = _data(gate_out)
    assert gate_data["state"] == "joined", gate_data
    assert gate_data["passed"] is False, gate_data
    assert any(one.startswith("api: ") for one in gate_data["failures"]), gate_data
    assert any(one.startswith("web: ") for one in gate_data["failures"]), gate_data
    release_previous(data["run_id"])

    # --repo web alone: the web rows, no reference clone in the arrangement,
    # the run and its closure keyed by the member's name (WR-hub-state-C1-2)
    code, out, _err = vsdd(hub, "survey", "ingest", "--repo", "web", "--json",
                           key=key, tmp=tmp_path)
    data = _data(out)
    assert code == 0, data
    frame = data["config"]["frame"]
    assert frame["mode"] == "project"
    assert data["subject"] == "web", data  # the member's name, not ''
    assert frame["inventory"]
    assert all(row["dir"].startswith("repos/web") for row in frame["inventory"])
    assert not any(row["dir"].startswith("repos/api") for row in frame["inventory"])
    code, out, _err = vsdd(hub, "checkpoint", "ingest", "--run", data["run_id"],
                           "--json", key=key, tmp=tmp_path)
    assert code in (0, 1), out
    from vsdd.state.cycles import STANDING, closure_read

    assert closure_read(hub, STANDING, "ingest", "web") is not None
    assert closure_read(hub, STANDING, "ingest", "") is None  # keyed per member

    # the amendment: with the specification approved the run holds it
    from tests.unit.test_hub_state_misc import _approve_spec

    _approve_spec(hub)
    code, out, _err = vsdd(hub, "survey", "ingest", "--repo", "api", "--json",
                           key=key, tmp=tmp_path)
    data = _data(out)
    assert code == 0, data
    assert data["subject"] == "api", data
    from vsdd.state.runs import run_read

    record = run_read(hub, data["run_id"])
    assert record is not None and record.get("amendment") is True, record


def test_f_corrupt(tmp_path):
    """5.1: a corrupt factory.toml is the caller's row as built (exit 1, the
    survey's row naming the fault), never a silent carry-on
    (WR-hub-state-13)."""
    hub = make_hub(tmp_path)
    (hub / ".factory" / "factory.toml").write_text("schema = 1\n[nope\n", encoding="utf-8")
    code, out, _err = _survey(hub, "wave", tmp=tmp_path)
    assert code == 1
    assert "could not finish" in _data(out).get("error", "")


def _member_story(hub, repo: str = "api", story: str = "S-1.01") -> None:
    """A story artifact naming its member, flushed (row 4's arrangement)."""
    epic = "E-1"
    path = hub / ".factory" / "stories" / epic / f"{story}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(
            [
                "---",
                f"id: {story}",
                "title: Member story",
                "status: draft",
                "cycle: c-1",
                "kind: fix",
                "priority: P1",
                "criticality: medium",
                "contracts: [BC-1.00.001]",
                "demo: false",
                f"repo: {repo}",
                "---",
                "",
                "## Acceptance criteria",
                "",
                "### AC-1 (BC-1.00.001)",
                "",
                "The member's story holds.",
                "",
            ]
        ),
        encoding="utf-8",
    )
    from vsdd.state.commits import flush

    result = flush(hub, "hub story file")
    assert result["state"] in ("committed", "clean"), result


def test_f_lock_free_at_hub(tmp_path):
    """3.6's lock-free rows at a hub (WR-hub-state-3): `survey spike` and
    `survey discover` run unlocked — with and without `--repo` (its refusal
    for `discover` is M9) — and hold no lock entry. Breaks: the hub_join
    lock-free guard removed, the run joins nothing and dies at the lock."""
    hub = make_hub(tmp_path)
    key = write_caller(hub, session_id=SESSION)
    from vsdd.state.locks import lock_entries

    for extra in ([], ["--repo", "api"]):
        code, out, _err = vsdd(hub, "survey", "spike", *extra, "--json",
                               key=key, tmp=tmp_path)
        assert code == 0, out
        assert lock_entries(hub) == []
        code, out, _err = vsdd(hub, "survey", "discover", *extra, "--json",
                               key=key, tmp=tmp_path)
        if extra and code == 2:
            # M9: discover runs once at the hub
            assert "runs once at the hub" in _data(out).get("error", "")
        else:
            assert code == 0, out
        assert lock_entries(hub) == []
    # and no lock record was ever written for the lock-free runs
    code, out, _err = vsdd(hub, "survey", "discover", "--json", key=key,
                           tmp=tmp_path)
    assert code == 0 and lock_entries(hub) == []


def test_f_delivered_fault_notes(tmp_path):
    """WR-hub-state-16, _delivered's fault leg: a delivered story whose file
    cannot be read is the multi answer's named note (the story's name in it),
    and the survey still answers. Break: the append dropped, the note
    vanishes and the answer reads whole."""
    hub = make_hub(tmp_path)
    key = write_caller(hub, session_id=SESSION)
    from vsdd.state.cycles import STANDING, closure_update

    closure_update(
        hub, STANDING, "story", "S-1.01",
        lambda record: record.update({"delivery": {"merged_sha": "a" * 12}}),
    )
    code, out, _err = vsdd(hub, "survey", "multi", "--json", key=key,
                           tmp=tmp_path)
    data = _data(out)
    assert code == 0, data
    noted = data.get("config", {}).get("notes") or []
    notes = " | ".join(noted)
    assert "story S-1.01:" in notes, noted


def test_f_member_missing_stops(tmp_path):
    """5.1's M4 row at a hub level (WR-hub-state-16): a hub-level survey
    with a member not cloned exits 1 with M4, keeps no lock and writes
    nothing. Break: the hub-level Stop replaced by a pass."""
    hub = make_hub(tmp_path)
    key = write_caller(hub, session_id=SESSION)
    import shutil

    shutil.move(hub / "repos/api", hub.parent / "moved-api")
    code, out, _err = vsdd(hub, "survey", "multi", "--json", key=key,
                           tmp=tmp_path)
    data = _data(out)
    assert code == 1, data
    text = data.get("error", "")
    assert "member api is not cloned at" in text, text
    assert "run vsdd status --fix" in text, text
    assert data.get("run_id", "") == ""  # no run begun, so no lock held
    from vsdd.state.locks import lock_entries

    assert lock_entries(hub) == []
    runs = hub / ".factory" / "local" / "runs"
    assert not runs.exists() or not any(runs.iterdir()), \
        "no run record was written"


def test_f_worktree_corrupt_config_loud(tmp_path, monkeypatch):
    """WR-hub-state-16: a worktree call at a hub with a corrupt
    factory.toml raises ``WorktreeError('git')`` and runs no git."""
    hub = make_hub(tmp_path)
    (hub / ".factory" / "factory.toml").write_text("schema = 1\n[nope\n",
                                                   encoding="utf-8")
    from vsdd.state import gitrun
    from vsdd.state import worktrees as WT

    calls = []

    def no_git(*args, **kw):
        calls.append(args)
        raise AssertionError("git ran at a hub with an unreadable configuration")

    monkeypatch.setattr(gitrun, "git", no_git)
    with pytest.raises(WT.WorktreeError) as excinfo:
        WT.integration_path(hub, "")
    assert excinfo.value.code == "git"
    with pytest.raises(WT.WorktreeError) as excinfo:
        WT.remove_story(hub, "S-1.01", repo="api")
    assert excinfo.value.code == "git"
    assert calls == []  # no git ran


# The close's verdict device, the round's own fixture (co-final-product-298):
# the frames world's hub-level close reads the verdict it stands in. The
# import is read by name through @pytest.mark.usefixtures below (C1-2: no
# unused import, no parameter shadowing it).
from tests.unit.test_co_final_product_298_round import (  # noqa: E402, F401
    plan_review_ok_local,
)


@pytest.mark.usefixtures("plan_review_ok_local")
def test_m2_the_baselined_members_refusal_levels_with_the_approval(
        tmp_path):
    """The round co-final-product-298's M2: the refusal of a member whose
    baseline stands — where the specification is not approved it stands
    byte for byte as the base gave it; where it is approved, the remedy
    names the members that hold no baseline for their own runs, never the
    hub-level run the gate refuses."""
    from tests.unit.test_co_final_product_298_round import (
        _add_member,
        _closed_hub,
    )
    from tests.unit.story_ready import run_vsdd

    hub, key, _run = _closed_hub(tmp_path, "m2", approve=False)
    # settle the open decision revise: the waits row's 'ingest waits on
    # decision spec' is no refusal of the hub rows', and the specification
    # is not approved here — the base's wording's own world
    code, out, err = run_vsdd(hub, "decide", "spec", "revise", "--",
                              "redo the recovery", "--json",
                              environ={"HOME": str(tmp_path / "home")})
    assert code == 0, (out, err)
    code, out, err = run_vsdd(hub, "survey", "ingest", "--repo", "api",
                              "--json",
                              environ={"HOME": str(tmp_path / "home"),
                                       "VSDD_CALLER": key})
    assert code == 2, (out, err)
    assert ("--repo api: its baseline stands; ingest runs once at a member: "
            "run survey ingest without --repo") in out, out

    # the leveled cell, in the world where the specification is approved:
    # a second closed hub, a member added after the approval — the refusal
    # names the members that hold no baseline for their own runs
    hub2, key2, _run2 = _closed_hub(tmp_path, "m2approved")
    _add_member(tmp_path, hub2, "db")
    code, out, err = run_vsdd(hub2, "survey", "ingest", "--repo", "api",
                              "--json",
                              environ={"HOME": str(tmp_path / "home"),
                                       "VSDD_CALLER": key2})
    assert code == 2, (out, err)
    assert "--repo api: its baseline stands" in out, out
    assert "run survey ingest without --repo" not in out, out
    assert "vsdd survey ingest --repo db" in out, out
