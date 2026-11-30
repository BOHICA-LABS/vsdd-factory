"""Package K2 unit tests: the tool side of the four skills
(plan ``rewrite/plans/widen/wave-3/skills-authoring.md`` sections 1.4, 7).

Every case drives the real dispatcher in process, through the importable
helper ``tests.unit.test_registers_ideas_support.vsdd``, on the factory
project whose path holds a space and an ``é`` that the same helper builds --
the project path a typed session would have (5.1). The skill's lines are
composed and run by ``sh -c`` where the plan says so (c1), through the same
helper ``_sh``: the plugin's ``bin/`` first on ``PATH``, the template's
environment otherwise (c1, c2, c5, c6). No test starts a session; no test
pins a listing a later unit extends.

- c1 ``defer add``: the odd title stored as typed, the body added by Edit and
  validated, ``exists`` and line 2, the busy retry against a held lock, 5.2's
  kill point; the break composes line 1 -- filled from the shipped file's
  block -- with double quotes, which no caller marker reads.
- c2 ``defer list``: the keys and the empty register's answer; the break runs
  line 3 without ``--json``, which prints the indented reply instead of the
  compact object the skill's line reads.
- c3 ``resolve``: the listed path retires, a contract and a README are
  ``not_deletable`` and still there; the break gives ``vsdd retire`` the slug.
- c4 ``brief``: the status cycle, ``new brief`` both ways, the seven-heading
  draft validating, ``final`` and the size cap refused, ``checkpoint brief``
  safe twice; the break misspells the command.
- c5 ``conform``: validate's problems, a path with ``%`` and ``é`` as typed,
  the encoded form refused; the breaks run line 1 without ``--json``, which
  prints the indented reply, and encode a path.
- c6 ``diagram``: the default target and its ``mkdir`` read from the shipped
  author file, the directory made and the render run; an output under the
  state directory refused, nothing written; an ``.excalidraw`` source is
  exit 0 with ``rendered`` false; the break aims the default under the state
  directory.
- c7 ``review``: each lens answers the table's agent and method and a report
  path by its pattern; ``code`` in a story project carries the patch; the
  refusals; the break swaps two rows of the constant and the prepare answers
  then differ.
- wr9 (WR-skills-authoring-9, fixed in the third round): ``validate`` (S1)
  and ``retire`` (S6) read a relative ``.factory/...`` path against the
  project root when the call's directory holds no such file, and answer from
  the project root, and from a call's directory that holds the file, as they
  did before. Beside it, a plain test holds the composition the measurement
  needs: from a directory below the project root the child runs with the
  project's environment (``env=_env(project), cwd=sub``), where the
  environment built from the subdirectory itself stops the launcher's root
  walk below ``HOME`` and answers exit 2.
"""

from __future__ import annotations

import json
import subprocess

import pytest

from tests.unit import story_ready
from tests.unit import test_skills_authoring_support as S
from tests.unit.test_registers_ideas_support import vsdd  # noqa: F401


@pytest.fixture
def project(tmp_path):
    """The factory project whose path holds a space and an é."""
    from tests.unit.test_registers_ideas_support import project as make_project

    return make_project(tmp_path)


SUBJECT = "S-9.01"

DEFER_LINE_1 = S.BLOCK_LINES["defer"][0]


def _env(root):
    """The template's environment with the plugin's ``bin/`` first on PATH."""
    from tests.unit.test_registers_ideas_support import environ_for

    env = dict(environ_for(root))
    env["PATH"] = f"{S.PLUGIN / 'bin'}:{env['PATH']}"
    env["VSDD_FACTORY_ROOT"] = str(S.PLUGIN)
    env["PYTHONDONTWRITEBYTECODE"] = "1"  # no bytecode under the shipped tree
    return env


def _child(root, line: str, cwd=None) -> subprocess.CompletedProcess:
    """One skill line, run by ``sh`` with the environment of the project
    ``root`` (the plugin's ``bin/`` first on the path), from ``cwd`` -- the
    project root when no directory is given, or the directory below the root
    a typed session's Bash call may run in."""
    return subprocess.run(
        ["sh", "-c", line], capture_output=True, text=True, cwd=str(cwd or root), env=_env(root)
    )


def _sh(root, line: str, cwd=None):
    """``_child``'s run, its stdout read as one JSON object (``{}`` if none)."""
    proc = _child(root, line, cwd=cwd)
    payload = json.loads(proc.stdout) if proc.stdout.strip() else {}
    return proc.returncode, payload, proc.stderr


def _bare_vs_compact(root, line_without_json: str) -> None:
    """The flagless line prints the reply indented; with ``--json`` the same
    call prints the compact one-line object the skill's reading leans on."""
    bare = _child(root, line_without_json)
    packed = _child(root, line_without_json.rstrip() + " --json")
    assert "\n  " in bare.stdout, bare.stdout
    json.loads(bare.stdout)
    assert "\n" not in packed.stdout.strip(), packed.stdout
    json.loads(packed.stdout)


def _edit_below_frontmatter(path, body: str) -> None:
    """The skill's Edit: the body below the frontmatter."""
    text = path.read_text(encoding="utf-8")
    marker = "---\n"
    second = text.index(marker, text.index(marker) + len(marker)) + len(marker)
    path.write_text(text[:second] + body + "\n" + text[second:], encoding="utf-8")


# --- c1 ---------------------------------------------------------------------


def test_c1_defer_add(tmp_path, project):  # noqa: F811
    """W1, M4, 5.2: the odd title reads back; the body validates; ``exists``
    answers line 2; ``busy`` against a held lock retries the same line."""
    title_encoded = "don%27t ship 100%25 \"it\"; rm *; café"
    title_plain = "don't ship 100% \"it\"; rm *; café"
    line = S.fill(
        DEFER_LINE_1,
        title=title_encoded,
        target=S.SAMPLE["target"],
        source=S.SAMPLE["source"],
        severity=S.SAMPLE["severity"],
    )
    code, reply, err = _sh(project, line)
    assert code == 0, (reply, err)
    assert reply["ok"] is True and reply["count"] == 1
    stored_rel = reply["path"]
    stored = project / stored_rel
    assert stored.is_file()
    code, listing, err = vsdd(project, "defer", "list")
    assert code == 0, err
    assert listing["entries"][0]["title"] == title_plain

    # The body by Edit, then line 5: the entry validates.
    _edit_below_frontmatter(stored, "Revisit when the wave lands.")
    code, checked, err = vsdd(project, "validate", stored_rel)
    assert code == 0 and checked["problems"] == [], (code, checked, err)

    # 5.2, killed after the add: `exists`, M4's answer, line 2 with a slug.
    code, again, err = _sh(project, line)
    assert code == 1 and again["code"] == "exists", (again, err)
    slug_line = "vsdd defer add --title 'second try' --slug 'second-try' --json"
    code, second, err = _sh(project, slug_line)
    assert code == 0 and second["slug"] == "second-try", (second, err)

    # `busy`: the register's lock held in a child, line 1 answers `busy`, and
    # the line runs once more -- `exists`, the entry of the first add.
    from tests.unit.test_registers_ideas_support import held_flush_lock

    with held_flush_lock(project):
        code, busy, err = _sh(project, line)
        assert code == 1 and busy["code"] == "busy", (busy, err)
    code, retried, err = _sh(project, line)
    assert code == 1 and retried["code"] == "exists", (retried, err)

    # The break: the same line composed with double quotes is outside the
    # grammar -- no caller marker reads a double-quoted value (fact 1).
    from vsdd.hooks import caller, shell

    doubled = line.replace(f"'{title_encoded}'", f'"{title_encoded}"')
    assert doubled != line and '"' in doubled
    assert caller.is_vsdd_call(shell.parse(doubled, str(project))) is False
    assert caller.is_vsdd_call(shell.parse(line, str(project))) is True


def test_c2_defer_list(project):  # noqa: F811
    """W2: the entry's keys; the empty register's answer; the break runs
    line 3 without ``--json`` through the skill's own environment, and the
    indented reply shows the flag is what pins the compact object."""
    code, empty, err = vsdd(project, "defer", "list")
    assert code == 1, (empty, err)
    assert empty["error"] == "the deferred-work register is empty"

    # The break: line 3 without --json prints the indented form, not the
    # compact object the skill's --json line reads; the flag pins the form.
    _bare_vs_compact(project, "vsdd defer list")

    code, reply, err = vsdd(project, "defer", "add", "--title", "first", "--json")
    assert code == 0, err
    code, listing, err = _sh(project, "vsdd defer list --json")
    assert code == 0, err
    entry = listing["entries"][0]
    for key in ("path", "slug", "title", "target", "severity", "decided", "problem"):
        assert key in entry, key


def test_c3_resolve(project):  # noqa: F811
    """W2, R4, 5.3: the listed path retires; outside ``deferred`` the refusal
    is ``not_deletable`` and the file stays; the break gives the slug."""
    code, added, err = vsdd(project, "defer", "add", "--title", "to resolve", "--json")
    assert code == 0, err
    path = added["path"]
    code, retired, err = vsdd(project, "retire", path)
    assert code == 0 and retired["ok"] is True, (retired, err)
    assert not (project / path).exists()

    contract = project / ".factory" / "specs" / "product" / "note.md"
    contract.parent.mkdir(parents=True, exist_ok=True)
    contract.write_text("a contract\n", encoding="utf-8")
    readme = project / "README.md"
    readme.write_text("# project\n", encoding="utf-8")
    for outside in (".factory/specs/product/note.md", "README.md"):
        code, refused, err = vsdd(project, "retire", outside)
        assert code == 1 and refused["code"] == "not_deletable", (outside, refused, err)
        assert (project / outside).exists()

    # The break: the slug is not the path; the class is judged first, so the
    # slug is unclassified and nothing retires.
    code, broken, err = vsdd(project, "retire", "to-resolve")
    assert code == 1 and broken["code"] == "not_deletable", (broken, err)


# --- c4 ---------------------------------------------------------------------

DRAFT = """\
---
title: "The rig bench"
status: draft
---
## What it is
A bench that measures the one number.
## Who it is for
The bench engineer who waits for the rig.
## Why it matters
The rig waits hours for a number a minute buys.
## What makes it different
The existing benches measure three things, slowly.
## Scope
In: the rig driver, the one number, the report page
Out: the rig firmware
## Success
The rig's wait drops from hours to minutes on two tracked runs.
## Constraints
The rig's protocol is closed; the number is the protocol's own.
"""


def test_c4_brief(tmp_path, project):  # noqa: F811
    """W3, 5.1, 5.2: the status cycle, ``new brief`` both ways, the draft
    validating with the seven headings, ``final`` and a long line refused,
    ``checkpoint brief`` safe twice; the break misspells the command."""
    code, status, err = vsdd(project, "status")
    assert code == 0 and "cycle" in status, (status, err)
    assert status["cycle"] is None or status["cycle"]["id"], status
    code, new, err = vsdd(project, "new", "brief")
    assert code == 0 and new["created"] is True, (new, err)
    # 5.2, killed at the section: the second `new brief` answers `created`
    # false with exit 1, and the draft goes on at the first empty heading.
    code, again, err = vsdd(project, "new", "brief")
    assert code == 1 and again["created"] is False, (again, err)
    draft = project / ".factory" / "specs" / "product" / "brief.md"
    draft.write_text(DRAFT, encoding="utf-8")
    code, checked, err = vsdd(project, "validate", ".factory/specs/product/brief.md")
    assert code == 0 and checked["problems"] == [], (checked, err)

    # 5.1: `status: final` is frontmatter_invalid; a long line is size_cap.
    draft.write_text(
        "---\ntitle: \"b\"\nstatus: final\n---\n" + DRAFT, encoding="utf-8"
    )
    code, refused, err = vsdd(project, "validate", ".factory/specs/product/brief.md")
    assert any("frontmatter_invalid" in str(problem) for problem in refused["problems"]), refused
    long_line = "word " * 300
    draft.write_text(DRAFT + long_line + "\n", encoding="utf-8")
    code, sized, err = vsdd(project, "validate", ".factory/specs/product/brief.md")
    assert any("size_cap" in str(problem) for problem in sized["problems"]), sized

    # 5.2: the checkpoint is safe twice; the decision opens.
    draft.write_text(DRAFT, encoding="utf-8")
    code, first, err = vsdd(project, "checkpoint", "brief")
    assert code == 0 and first["ok"] is True, (first, err)
    code, second, err = vsdd(project, "checkpoint", "brief")
    assert code == 0 and second["ok"] is True, (second, err)
    code, status, err = vsdd(project, "status")
    assert status["cycle"] is not None and status["cycle"]["id"], status

    # The break: `new briefs` is no command; the error shows (5.1).
    code, broken, err = vsdd(project, "new", "briefs")
    assert code == 2 and broken.get("ok") is False and broken.get("error"), (broken, err)


# --- c5 ---------------------------------------------------------------------


def test_c5_conform(project):  # noqa: F811
    """W5: validate's problems for a broken file, none for a valid one; the
    ``%``-and-é path as typed is read, encoded it is refused; the breaks run
    line 1 without ``--json`` and encode a path."""
    code, added, err = vsdd(project, "defer", "add", "--title", "k2 conform sample", "--json")
    assert code == 0, err
    entry_rel = added["path"]
    code, reply, err = vsdd(project, "validate", entry_rel)
    assert code == 0 and reply["problems"] == [], (reply, err)
    entry = project / entry_rel
    good_text = entry.read_text(encoding="utf-8")
    entry.write_text(good_text + ("word " * 300) + "\n", encoding="utf-8")
    code, problems, err = vsdd(project, "validate", entry_rel)
    assert problems["problems"], (code, problems, err)
    entry.write_text(good_text, encoding="utf-8")

    named = project / "notes 100% é.md"
    named.write_text("material\n", encoding="utf-8")
    code, read, err = vsdd(project, "validate", "notes 100% é.md")
    assert code == 0, (read, err)
    code, encoded, err = vsdd(project, "validate", "notes 100%25 é.md")
    assert code == 2 and "is not a file in the project" in encoded.get("error", ""), (encoded, err)

    # The break: the encoded form composed into the line is no file; the
    # bare form is read. `encode` is for the defer add options alone (F-e).
    assert S.encode("a %' b") == "a %25%27 b"
    line_typed = "vsdd validate 'notes 100% é.md' --json"
    line_wrong = "vsdd validate 'notes 100%25 é.md' --json"
    assert _sh(project, line_typed)[0] == 0
    assert _sh(project, line_wrong)[1].get("error", "") != ""

    # The second break: line 1 without --json prints the indented form of
    # the same reply; the flag pins the compact object.
    _bare_vs_compact(project, "vsdd validate 'notes 100% é.md'")


def test_c6_diagram(project):  # noqa: F811
    """W6: the default target and its ``mkdir`` are the shipped author file's
    step 6; the directory made, the render runs outside the state directory;
    an output under it is refused and nothing is written; an
    ``.excalidraw`` source is exit 0 with ``rendered`` false; the break aims
    the default target under the state directory."""
    author_text = (S.PLUGIN / "skills" / "author" / "SKILL.md").read_text(encoding="utf-8")
    assert S.DIAGRAM_DEFAULT in author_text
    assert S.DIAGRAM_MKDIR in author_text

    source = project / "system.drawio"
    source.write_text("<mxfile><diagram><mxGraphModel/></diagram></mxfile>", encoding="utf-8")
    inside = project / ".factory" / "docs" / "diagrams"
    code, refused, err = vsdd(
        project, "render", "diagram", "system.drawio", "--out", ".factory/docs/diagrams/system.svg"
    )
    assert code == 2 and refused["ok"] is False, (refused, err)
    assert not inside.exists(), "nothing is written under .factory"

    # The `.excalidraw` source with no program: the default target of step 6,
    # its directory made as the step says, the render exits 0, `rendered`
    # false, the source the deliverable.
    picture = project / "picture.excalidraw"
    picture.write_text('{"type":"excalidraw","elements":[]}', encoding="utf-8")
    target = S.DIAGRAM_DEFAULT.replace("<name>", "picture")
    mkdir = _child(project, S.DIAGRAM_MKDIR)
    assert mkdir.returncode == 0, mkdir.stderr
    code, rendered, err = _sh(
        project,
        S.fill(S.BLOCK_LINES["author"][1], source="picture.excalidraw", target=target),
    )
    assert code == 0 and rendered["rendered"] is False, (rendered, err)
    assert rendered["deliverable"].endswith("picture.excalidraw")

    # The break: the default target under the state directory is refused too.
    code, wrong, err = vsdd(
        project, "render", "diagram", "system.drawio", "--out", ".factory/here.svg"
    )
    assert code == 2 and wrong["ok"] is False


# --- c7 ---------------------------------------------------------------------


def _story_worktree(root, story: str = SUBJECT):
    """The story project of the plan's c7: the worktree, the run record and
    the closure's delivery base, as ``test_verdicts_rest_review`` builds it."""
    from vsdd.state import cycles, runs

    proc = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "develop"], capture_output=True, text=True, check=True
    )
    base = proc.stdout.strip()
    tree = root / ".worktrees" / story
    subprocess.run(
        ["git", "-C", str(root), "worktree", "add", "-b", f"story/{story}", str(tree), base],
        capture_output=True, text=True, check=True,
    )
    runs.run_open(root, workflow="story", cycle="c-1", session="sess-k2", subject=story)
    cycles.closure_update(
        root, "c-1", "story", story,
        lambda record: record.setdefault("delivery", {}).update({"base": base, "head": base}),
    )
    return tree, base


def test_c7_review(tmp_path):  # noqa: F811
    """W7, R6, D12: per lens the agent and method equal the row's, the report
    path by its pattern; ``code`` in a story project has a patch; an unknown
    lens and a surplus target exit 2; the break swaps two rows of the
    constant and the prepare answers then differ from the swapped table."""
    project = story_ready.make_project(tmp_path / "pro jét")
    _story_worktree(project)
    import re

    rows = {lens: (agent, method) for lens, agent, method in S.TABLE_REVIEW}
    answers = {}
    for lens, (agent, method) in rows.items():
        arguments = ("review", "prepare", lens, "--json")
        if lens == "code":
            arguments = ("review", "prepare", lens, SUBJECT, "--json")
        code, reply, err = vsdd(project, *arguments)
        assert code == 0, (lens, reply, err)
        assert (reply["agent"], reply["method"]) == rows[lens], lens
        assert re.fullmatch(r"\.factory/reviews/\d{4}-\d{2}-\d{2}-%s-\d+\.md" % lens, reply["report"]), reply
        answers[lens] = (reply["agent"], reply["method"])
    code, patched, err = vsdd(project, "review", "prepare", "code", SUBJECT, "--json")
    assert patched["patch"], (patched,)
    assert patched["base"] and patched["head"]

    # R6: an unknown lens and a surplus target refuse with exit 2.
    code, bogus, err = vsdd(project, "review", "prepare", "bogus", "--json")
    assert code == 2 and bogus["ok"] is False, (bogus, err)
    code, surplus, err = vsdd(project, "review", "prepare", "specs", "extra", "--json")
    assert code == 2 and surplus["ok"] is False, (surplus, err)

    # The break: with two rows of the constant swapped, the answers the tool
    # gave no longer match the table -- the test holds `review prepare` to it.
    swapped = dict(rows)
    swapped["specs"], swapped["stories"] = rows["stories"], rows["specs"]
    assert swapped["specs"] != rows["specs"] and swapped["stories"] != rows["stories"]
    assert answers["specs"] == rows["specs"] and answers["specs"] != swapped["specs"]
    assert answers["stories"] == rows["stories"] and answers["stories"] != swapped["stories"]


# --- WR-skills-authoring-9 ---------------------------------------------------


def test_wr9_paths_from_a_subdirectory(project):  # noqa: F811
    """From a session started below the project root, with the project's
    environment, the paths the skill's lines carry -- printed by `defer add`
    relative to the root -- are found by `retire` and `validate`."""
    code, added, err = vsdd(project, "defer", "add", "--title", "from below", "--json")
    assert code == 0, err
    entry_rel = added["path"]
    sub = project / "sub dir"
    sub.mkdir(exist_ok=True)
    code, checked, err = _sh(project, f"vsdd validate '{entry_rel}' --json", cwd=sub)
    assert code == 0 and checked["problems"] == [], (checked, err)
    code, retired, err = _sh(project, f"vsdd retire '{entry_rel}' --json", cwd=sub)
    assert code == 0 and retired["ok"] is True, (retired, err)


def test_wr9_answers_as_before(project):  # noqa: F811
    """The root reading changes no answer that resolved before: from the
    project root both commands answer as they did, and where the call's
    directory holds the file, that file, not the root's, is read."""
    code, added, err = vsdd(project, "defer", "add", "--title", "as before", "--json")
    assert code == 0, err
    entry_rel = added["path"]
    sub = project / "sub dir"
    sub.mkdir(exist_ok=True)

    # From the project root, as before.
    code, checked, err = _sh(project, f"vsdd validate '{entry_rel}' --json", cwd=project)
    assert code == 0 and checked["problems"] == [], (checked, err)
    code, retired, err = _sh(project, f"vsdd retire '{entry_rel}' --json", cwd=project)
    assert code == 0 and retired["ok"] is True, (retired, err)

    # A path the call's directory holds is read there, as before: validate
    # reads it, retire refuses it as unclassified, the file staying.
    local = sub / ".factory" / "specs" / "product"
    local.mkdir(parents=True, exist_ok=True)
    note = local / "note.md"
    note.write_text("---\ntitle: note\nstatus: draft\n---\nA note.\n", encoding="utf-8")
    code, checked, err = _sh(
        project, "vsdd validate '.factory/specs/product/note.md' --json", cwd=sub
    )
    assert code == 0, (checked, err)
    assert (sub / ".factory" / "specs" / "product" / "note.md").is_file()
    code, refused, err = _sh(
        project, "vsdd retire '.factory/specs/product/note.md' --json", cwd=sub
    )
    assert code == 1 and refused["code"] == "not_deletable", (refused, err)
    assert (sub / ".factory" / "specs" / "product" / "note.md").is_file()

    # The guard's own condition: a relative path whose first component is not
    # .factory is read against the call's directory alone, though the root
    # holds one (WR-skills-authoring-F13). From `sub dir` validate refuses,
    # retire answers with the path under `sub dir`, and the root's file is
    # kept.
    docs = project / "docs" / "x.md"
    docs.parent.mkdir(exist_ok=True)
    docs.write_text("x\n", encoding="utf-8")
    code, checked, err = _sh(project, "vsdd validate 'docs/x.md' --json", cwd=sub)
    assert code == 2 and "is not a file in the project" in checked.get("error", ""), (checked, err)
    code, retired, err = _sh(project, "vsdd retire 'docs/x.md' --json", cwd=sub)
    assert code == 1 and retired.get("ok") is False, (retired, err)
    assert retired.get("path") == str(sub / "docs" / "x.md"), (retired, err)
    assert docs.is_file()


def test_wr9_defer_list_from_a_subdirectory(project):  # noqa: F811
    """WR-skills-authoring-C1-1: from a session started below the project
    root, with the project's environment, the tool finds the root --
    `vsdd defer list --json` exits 0 and lists the entry. The break: the
    environment built from the subdirectory stops the root walk at the
    session's own directory, and the same call answers exit 2 before any
    command is reached."""
    code, added, err = vsdd(project, "defer", "add", "--title", "from below", "--json")
    assert code == 0, err
    sub = project / "sub dir"
    sub.mkdir(exist_ok=True)
    code, listing, err = _sh(project, "vsdd defer list --json", cwd=sub)
    assert code == 0, (listing, err)
    assert [entry["title"] for entry in listing["entries"]] == ["from below"], listing

    # The break: the environment of the subdirectory, not of the project.
    code, cut, err = _sh(sub, "vsdd defer list --json")
    assert code == 2 and "not an initialised" in cut.get("error", ""), (cut, err)
