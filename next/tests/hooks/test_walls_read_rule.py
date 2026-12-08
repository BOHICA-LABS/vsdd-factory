"""The read-walls rule through the hook runner (plan wave-1 walls-read.md 7,
T10 to T21 and T27 to T32; T22 is the corpus, T23 the scenario text, T24 to
T26 the stop). Every call but the corpus and the case tables runs with
``entries=`` naming this unit's row; a block is asserted by its tag."""

from __future__ import annotations

import glob
import json
import os
import re
import shlex
import shutil
import subprocess
import unicodedata

import pytest

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from tests.hooks.test_walls_read_reads import node_glob_field_splits
from vsdd.hooks import registry

ROW = next(entry for entry in registry.RULES if entry.id == "read-walls")

SCENARIO = "The attacker signs in with a stolen token and reads the billing ledger of every tenant."

IMPLEMENTER = "vsdd-factory:implementer"
CODE_REVIEWER = "vsdd-factory:code-reviewer"
HOLDOUT_EVALUATOR = "vsdd-factory:holdout-evaluator"
SCENARIO_REVIEWER = "vsdd-factory:scenario-reviewer"
PRODUCT_OWNER = "vsdd-factory:product-owner"
SPIKE_RUNNER = "vsdd-factory:spike-runner"
ADVERSARY = "vsdd-factory:adversary"
CLERK = "vsdd-factory:clerk"
UI_REVIEWER = "vsdd-factory:ui-reviewer"


def make(tmp_path, *, wall=None, exclude=True, story=None, config_extra=""):
    """One factory project with a holdout scenario, product classes, the
    state exclusion and, when asked, the wall switch."""
    project = helpers.make_project(tmp_path, story=story)
    holdout = project / ".factory" / "holdout"
    holdout.mkdir(parents=True, exist_ok=True)
    (holdout / "HS-001.md").write_text(SCENARIO + "\n", encoding="utf-8")
    (project / "spécs dir").mkdir(exist_ok=True)
    (project / "spécs dir" / "HS 1 é.md").write_text("éarly\n", encoding="utf-8")
    (project / "src").mkdir(exist_ok=True)
    (project / "src" / "lib.rs").write_text("x\n", encoding="utf-8")
    config = 'schema = 1\n[paths]\nsource = ["src/**"]\ntests = ["tests/**"]\n'
    if wall is not None:
        config += "\n[hooks]\nmain_session_wall = " + ("true" if wall else "false") + "\n"
    config += config_extra
    (project / ".factory" / "factory.toml").write_text(config, encoding="utf-8")
    if exclude:
        git_info = project / ".git" / "info"
        git_info.mkdir(parents=True, exist_ok=True)
        (git_info / "exclude").write_text(".factory/\n", encoding="utf-8")
    return project


def fire(project, payload, *, entries=(ROW,), mode="gate", env_extra=None):
    payload.setdefault("session_id", "sess_wr")
    payload["cwd"] = payload.get("cwd", str(project))
    env = base_env(project)
    env["HOME"] = env.get("HOME", str(project.parent))
    env.setdefault("CLAUDE_PLUGIN_ROOT", str(helpers.PLUGIN))
    if env_extra:
        env.update(env_extra)
    return helpers.run_hook(payload, mode, entries=entries, env=env)


def tool_payload(tool, tool_input, agent=IMPLEMENTER, cwd=None, **fields):
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "tool_input": tool_input,
        "agent_type": agent,
        "agent_id": "agent-7",
        "permission_mode": "default",
    }
    if agent is None:
        payload.pop("agent_type")
        payload.pop("agent_id")
    # the working directory named is the payload's: fire() defaults the
    # payload's cwd to the project, so a row written with cwd= for another
    # directory runs where it says only when the helper writes it
    # (finding ORCH-29)
    if cwd is not None:
        payload["cwd"] = cwd
    payload.update(fields)
    return payload


def test_tool_payload_carries_cwd():
    """The helper writes the cwd it is given into the payload, and none when
    none was given (finding ORCH-29): fire() sets the payload's cwd to the
    project when the payload carries none, so a row that names another
    working directory without the write runs at the project and measures
    nothing — the orchestrating session's first measurement of ORCH-28 was
    wrong for that reason. Break: the write removed, and the first
    assertion fails."""
    carried = tool_payload("Grep", {"pattern": "x"}, cwd="/somewhere/else")
    assert carried["cwd"] == "/somewhere/else"
    assert "cwd" not in tool_payload("Grep", {"pattern": "x"})


def allowed(project, payload, **kw):
    code, _out, err = fire(project, payload, **kw)
    assert code == 0, err


def blocks(project, payload, code=None, **kw):
    code_, _out, err = fire(project, payload, **kw)
    assert code_ == 10, err
    assert "read-walls/" in err, err
    if code:
        assert f"read-walls/{code}" in err, err
    return err


# --- T10: the read rows ----------------------------------------------------------


def test_read_rows(tmp_path):
    """T10: W1, W3, W5, W12 and X1, X2 — built on a real story project, with
    no condition on what exists (finding WR-walls-read-4)."""
    p = rule_projects.story_project(tmp_path)
    project = p.root
    (project / "src").mkdir(exist_ok=True)
    (project / "src" / "lib.rs").write_text("x\n", encoding="utf-8")
    (p.worktree / "src").mkdir(exist_ok=True)
    (p.worktree / "src" / "lib.rs").write_text("x\n", encoding="utf-8")
    scenario = project / ".factory" / "holdout" / "HS-001.md"
    scenario.parent.mkdir(parents=True, exist_ok=True)
    scenario.write_text(SCENARIO + "\n", encoding="utf-8")
    contract = project / ".factory" / "specs" / "product" / "contracts" / "BC-1.01.md"
    contract.parent.mkdir(parents=True, exist_ok=True)
    contract.write_text("behaviour\n", encoding="utf-8")
    story_md = sorted((project / ".factory" / "stories").rglob("S-*.md"))[0]
    event_log = project / ".factory" / "local" / "events" / "history.jsonl"
    event_log.parent.mkdir(parents=True, exist_ok=True)
    event_log.touch()
    # W1: main reads source, a story, a contract, the event log
    allowed(project, tool_payload("Read", {"file_path": str(project / "src" / "lib.rs")}, agent=None))
    allowed(project, tool_payload("Read", {"file_path": str(story_md)}, agent=None))
    allowed(project, tool_payload("Read", {"file_path": str(contract)}, agent=None))
    allowed(project, tool_payload("Read", {"file_path": str(event_log)}, agent=None))
    # W3: the implementer in its story worktree reads src and a contract by path
    allowed(project, tool_payload("Read", {"file_path": str(p.worktree / "src" / "lib.rs")}))
    allowed(project, tool_payload("Read", {"file_path": str(contract)}))
    # W5: the product-owner reads a scenario
    allowed(project, tool_payload("Read", {"file_path": str(scenario)}, agent=PRODUCT_OWNER))
    # W12: the adversary reads under the plugin and tmp
    allowed(project, tool_payload("Read", {"file_path": str(helpers.PLUGIN / "py" / "cli.py")}, agent=ADVERSARY))
    allowed(project, tool_payload("Read", {"file_path": "/tmp/walls-read-scratch/x"}, agent=ADVERSARY))
    # X1: the implementer's scenario read is blocked; so is a run record
    blocks(project, tool_payload("Read", {"file_path": str(scenario)}), "class_denied")
    blocks(project, tool_payload("Read", {"file_path": str(project / ".factory" / "local" / "runs" / "r.json")}), "class_denied")
    # X2: the code-reviewer's architecture read and the adversary's /etc/hosts
    overview = project / ".factory" / "specs" / "architecture" / "overview.md"
    overview.parent.mkdir(parents=True, exist_ok=True)
    overview.write_text("architecture\n", encoding="utf-8")
    blocks(project, tool_payload("Read", {"file_path": str(overview)}, agent=CODE_REVIEWER), "class_denied")
    blocks(project, tool_payload("Read", {"file_path": "/etc/hosts"}, agent=ADVERSARY), "class_denied")
    # the physical form of the typed path: a '..' after a symlinked
    # component leads where the lexical form does not — src/link points into
    # the state directory, so the read is of .factory/holdout/HS-001.md,
    # which the lexical src/holdout spelling does not name (finding
    # widen-walls-read-r3-C2-4; break: the typed form dropped)
    (project / "src" / "link").symlink_to(project / ".factory" / "stories")
    for agent in (None, IMPLEMENTER):
        blocks(
            project,
            tool_payload(
                "Read",
                {"file_path": str(project / "src" / "link" / ".." / "holdout" / "HS-001.md")},
                agent=agent,
            ),
            "class_denied",
        )


def test_allow_lifts_its_container_only(tmp_path):
    """T11: the code-reviewer reads evidence and guidance; the
    holdout-evaluator's brief passes; brief.md ITSELF a symlink to /etc/hosts
    stays denied, by name allowed and target outside (D4; finding
    WR-walls-read-4)."""
    project = make(tmp_path)
    evidence = project / ".factory" / "local" / "evidence" / "red.json"
    evidence.parent.mkdir(parents=True, exist_ok=True)
    evidence.write_text("{}\n", encoding="utf-8")
    allowed(project, tool_payload("Read", {"file_path": str(evidence)}, agent=CODE_REVIEWER))
    guidance = project / ".factory" / "specs" / "architecture" / "conventions.md"
    guidance.parent.mkdir(parents=True, exist_ok=True)
    guidance.write_text("conventions\n", encoding="utf-8")
    allowed(project, tool_payload("Read", {"file_path": str(guidance)}, agent=CODE_REVIEWER))
    brief = project / ".factory" / "specs" / "product" / "brief.md"
    brief.parent.mkdir(parents=True, exist_ok=True)
    brief.write_text("brief\n", encoding="utf-8")
    allowed(project, tool_payload("Read", {"file_path": str(brief)}, agent=HOLDOUT_EVALUATOR))
    # the same name, a symlink to outside: the path classes as brief and
    # outside, and no allowed class lifts outside
    linked = make(tmp_path / "link")
    brief_link = linked / ".factory" / "specs" / "product" / "brief.md"
    brief_link.parent.mkdir(parents=True, exist_ok=True)
    brief_link.symlink_to("/etc/hosts")
    blocks(linked, tool_payload("Read", {"file_path": str(brief_link)}, agent=HOLDOUT_EVALUATOR), "class_denied")


def test_search_verdicts(tmp_path):
    """T12: D5 and D6 for main and the scenario-reviewer, exclude line
    present and absent; the corpus Glob forms of finding WR-walls-read-1;
    every D6 exclude spelling and the case-folded state glob (finding
    WR-walls-read-12); the project through a symlinked spelling (finding
    WR-walls-read-1) (break: drop the exclude test, the unresolved
    relative_to, the above-project branch, or .lower())."""
    project = make(tmp_path, story="S-9.01")
    # main at the root, with the exclude line: the grep passes
    payload = tool_payload("Grep", {"pattern": "x"}, agent=None, cwd=str(project))
    allowed(project, payload)
    # ... a Glob of everything from the root is an ancestor search (item 75)
    glob_payload = tool_payload("Glob", {"pattern": "**/*.rs"}, agent=None, cwd=str(project))
    blocks(project, glob_payload, "ancestor_search")
    # the corpus forms (finding WR-walls-read-1): a Glob whose pattern cannot
    # reach a denied class passes — including a search rooted inside the
    # state directory in a class the row reads
    (project / "docs").mkdir(exist_ok=True)
    for pattern in ("src/**/*.rs", "docs/*.md", "*.md", "README.md", "*.toml"):
        allowed(project, tool_payload("Glob", {"pattern": pattern}, agent=None, cwd=str(project)))
    allowed(project, tool_payload("Grep", {"pattern": "x", "glob": ".factory/stories/**"}, agent=None, cwd=str(project)))
    allowed(project, tool_payload("Glob", {"pattern": ".factory/stories/**/*.md"}, agent=None, cwd=str(project)))
    # a '..' in the pattern is resolved only when every component before it
    # is literal, and the resolved search is judged wherever the base stands
    # (finding WR-walls-read-C1-3; break: the climb unseen when the base is
    # inside the state directory)
    stories = project / ".factory" / "stories"
    blocks(project, tool_payload("Glob", {"path": str(stories), "pattern": "../holdout/*.md"}, agent=None, cwd=str(project)), "class_denied")
    blocks(project, tool_payload("Glob", {"pattern": ".factory/stories/../holdout/*.md"}, agent=None, cwd=str(project)), "class_denied")
    # a climb out of a wildcard component — `*` or `**` — is not resolved:
    # where the pattern leads cannot be read, so the search from the literal
    # stem is refused with the climb reason (findings WR-walls-read-C1-3 and
    # WR-walls-read-C2-1; break: `**` popped by a `..`, a climb out of a
    # wildcard resolved lexically, the cut reason for an uncut climb)
    err = blocks(project, tool_payload("Glob", {"path": str(stories), "pattern": "*/../../holdout/*.md"}, agent=None, cwd=str(project)), "ancestor_search")
    assert "climbs with .. out of a wildcard component" in err, err
    assert "Name the directory the pattern climbs to" in err, err
    blocks(project, dict(tool_payload("Glob", {"pattern": "*/../../holdout/*.md"}, agent=None), cwd=str(stories)), "ancestor_search")
    blocks(project, tool_payload("Glob", {"path": str(project / "src"), "pattern": "*/../../.factory/holdout/*.md"}, agent=None, cwd=str(project)), "ancestor_search")
    blocks(project, tool_payload("Glob", {"path": str(project / "docs"), "pattern": "*/../../.factory/holdout/*.md"}, agent=None, cwd=str(project)), "ancestor_search")
    blocks(project, tool_payload("Glob", {"path": str(project / "src"), "pattern": "*/../../.factory/holdout/*.md"}), "ancestor_search")
    blocks(project, tool_payload("Glob", {"path": str(stories), "pattern": "**/../holdout/*.md"}, agent=None, cwd=str(project)), "ancestor_search")
    blocks(project, tool_payload("Glob", {"path": str(stories), "pattern": "**/../holdout/*.md"}, cwd=str(project)), "ancestor_search")
    blocks(project, tool_payload("Glob", {"pattern": ".factory/stories/**/../holdout/*.md"}, agent=None, cwd=str(project)), "ancestor_search")
    blocks(project, tool_payload("Glob", {"pattern": ".factory/stories/**/../holdout/*.md"}, cwd=str(project)), "ancestor_search")
    blocks(project, tool_payload("Glob", {"pattern": "**/../holdout/*.md"}, agent=None, cwd=str(project)), "ancestor_search")
    # the round-2 entry's two root Globs, at the rule level (finding
    # WR-walls-read-C1-3, part 3; break: the climb unseen)
    blocks(project, tool_payload("Glob", {"pattern": ".factory/stories/*/../../holdout/*.md"}, agent=None, cwd=str(project)), "ancestor_search")
    blocks(project, tool_payload("Glob", {"pattern": "src/*/../../.factory/holdout/*.md"}, agent=None, cwd=str(project)), "ancestor_search")
    # a climb out of the pattern's first wildcard component: the whole
    # pattern is the climb (finding WR-walls-read-C2-1; break: the raw
    # pattern returned as the rest, or '..' counted as depth)
    blocks(project, tool_payload("Glob", {"pattern": "*/../*.md"}, agent=None, cwd=str(project)), "ancestor_search")
    err = blocks(project, tool_payload("Glob", {"pattern": "docs/*/../*.md"}, agent=None, cwd=str(project)), "ancestor_search")
    # the climb refusal carries its own sentence, not the ancestor frame:
    # E is here above no denied class (finding widen-walls-read-r3-C2-2;
    # break: the stock '<E> is above a denied class' frame)
    assert "climbs with .." in err, err
    assert "is above a denied class" not in err, err
    # a '.' component is kept in the prefix as typed and the joined text is
    # resolved whole, so the '..' pops the component before it: the search
    # root is .factory/holdout (finding WR-walls-read-C1-3, part a; break:
    # '.' popped as a component)
    for agent in (None, IMPLEMENTER):
        blocks(
            project,
            tool_payload("Glob", {"pattern": ".factory/stories/./../holdout/*.md"}, agent=agent, cwd=str(project)),
            "class_denied",
        )
    # a symlinked literal component is resolved at the physical form of the
    # joined text, where a '..' binds to the link's target (finding
    # WR-walls-read-C1-3, part b; break: the physical form dropped)
    (project / "src" / "link").symlink_to(project / ".factory" / "stories")
    for agent in (None, IMPLEMENTER):
        blocks(
            project,
            tool_payload("Glob", {"pattern": "src/link/../holdout/*.md"}, agent=agent, cwd=str(project)),
            "class_denied",
        )
        blocks(
            project,
            tool_payload("Glob", {"pattern": "link/../holdout/*.md", "path": str(project / "src")}, agent=agent, cwd=str(project)),
            "class_denied",
        )
        blocks(
            project,
            tool_payload("Glob", {"pattern": "../holdout/*.md", "path": str(project / "src" / "link")}, agent=agent, cwd=str(project)),
            "class_denied",
        )
        blocks(
            project,
            tool_payload("Glob", {"pattern": "*.md", "path": str(project / "src" / "link" / ".." / "holdout")}, agent=agent, cwd=str(project)),
            "class_denied",
        )
    # a '..' inside a brace alternative is a climb the split cannot resolve
    # (finding WR-walls-read-C1-3, part c; break: the brace component unseen)
    for agent in (None, IMPLEMENTER):
        blocks(
            project,
            tool_payload("Glob", {"pattern": "src/{x,..}/.factory/holdout/*.md"}, agent=agent, cwd=str(project)),
            "ancestor_search",
        )
        blocks(
            project,
            tool_payload("Glob", {"pattern": ".factory/stories/{..,x}/holdout/*.md"}, agent=agent, cwd=str(project)),
            "ancestor_search",
        )
        blocks(
            project,
            tool_payload("Glob", {"pattern": "{..,x}/holdout/*.md", "path": str(stories)}, agent=agent, cwd=str(project)),
            "ancestor_search",
        )
    # a climb built by a brace standing beside a literal '.': the expansion
    # of the brace is what climbs, and the text holds no '..' — the rest is
    # expanded before it is judged (finding WR-walls-read-C1-3; break: the
    # expansion skipped, the text test alone)
    for agent in (None, IMPLEMENTER):
        for pattern in (
            ".factory/stories/{.,x}./holdout/*.md",
            ".factory/stories/.{.,x}/holdout/*.md",
            "src/link/{.,x}./holdout/*.md",
        ):
            blocks(
                project,
                tool_payload("Glob", {"pattern": pattern}, agent=agent, cwd=str(project)),
                "ancestor_search",
            )
        blocks(
            project,
            tool_payload("Glob", {"path": str(stories), "pattern": "{.,x}{.,x}/holdout/*.md"}, agent=agent, cwd=str(project)),
            "ancestor_search",
        )
    # an escape in the literal prefix: the component holding the backslash
    # joins the rest, and the climb is counted once the escapes are dropped
    # (finding WR-walls-read-C1-3; break: the backslash joined as a literal
    # name)
    for agent in (None, IMPLEMENTER):
        blocks(
            project,
            tool_payload("Glob", {"pattern": ".factory/stories/\\.\\./holdout/*.md"}, agent=agent, cwd=str(project)),
            "ancestor_search",
        )
    # a brace whose expansions reach no deeper than one component and name
    # no state folder does not reach: the root Glob passes where the state
    # spellings stay refused (finding fix-walls-read-C1-7; break: any brace
    # counted as reaching)
    for agent in (None, IMPLEMENTER):
        allowed(project, tool_payload("Glob", {"pattern": "*.{rs,toml}"}, agent=agent, cwd=str(project)))
        allowed(project, tool_payload("Glob", {"pattern": "src/*.{rs,toml}"}, agent=agent, cwd=str(project)))
    blocks(project, tool_payload("Glob", {"pattern": "{.factory,x}/holdout/*.md"}, agent=None, cwd=str(project)), "ancestor_search")
    blocks(project, tool_payload("Glob", {"pattern": "{.factory,x}/holdout/*.md"}, agent=IMPLEMENTER, cwd=str(project)), "ancestor_search")
    # the brace grammar's refusal branches, each pinned (finding
    # fix-walls-read-C2-1): a stray bracket keeps the first brace from
    # pairing, and the group kept as text would hide the climb its
    # expansions build (break: the group kept as text)
    blocks(
        project,
        tool_payload("Glob", {"path": str(project / "src"), "pattern": "[x}]/{.,x}./{.,x}./.factory/holdout/*.md"}, agent=None, cwd=str(project)),
        "ancestor_search",
    )
    # past the cap of 256 expansions the braces cannot be read either
    # (break: the cap test dropped)
    nine_groups = "/".join(["{a,b}"] * 9) + "/*.md"
    blocks(
        project,
        tool_payload("Glob", {"path": str(project / "src"), "pattern": nine_groups}, agent=None, cwd=str(project)),
        "ancestor_search",
    )
    # a nested group is expanded innermost first, and its expansions carry
    # no climb (break: find for rfind)
    allowed(project, tool_payload("Glob", {"pattern": "*.{rs,{toml,md}}"}, agent=None, cwd=str(project)))
    # every expansion is judged: the '**' and the reaching alternative of
    # each pair are refused from the root (breaks: the first expansion alone
    # judged, the per-expansion '**' test dropped)
    for pattern in ("**", "{x,*/*}", "{README.md,*/*.md}"):
        err = blocks(project, tool_payload("Glob", {"pattern": pattern}, agent=None, cwd=str(project)), "ancestor_search")
        assert "a glob from above the state directory lists its files" in err, err
    # an unbalanced brace is refused in its own words, not the climb's:
    # this pattern holds no '..' at all (finding fix-walls-read-C2-1 part 6;
    # break: the climb sentence for it)
    err = blocks(project, tool_payload("Glob", {"pattern": "*.{rs,toml"}, agent=None, cwd=str(project)), "ancestor_search")
    assert "braces cannot be read" in err, err
    assert "Write the alternatives out as separate patterns" in err, err
    assert "climbs with .." not in err, err
    # the ordinary absolute forms (finding fix-walls-read-C2-2): an absolute
    # pattern's literal prefix replaces path or cwd, so an agent's plain
    # absolute spelling is judged exactly where the relative one is (break:
    # the leading '/' dropped, the prefix joined under cwd into a doubled
    # path)
    for agent in (None, IMPLEMENTER):
        allowed(project, tool_payload("Glob", {"pattern": str(project / "docs" / "*.md")}, agent=agent, cwd=str(project)))
        allowed(project, tool_payload("Glob", {"pattern": str(project / ".factory" / "stories" / "*.md")}, agent=agent, cwd=str(project)))
        allowed(project, tool_payload("Glob", {"pattern": str(project / ".factory" / "specs" / "**" / "*.md")}, agent=agent, cwd=str(project)))
        allowed(project, tool_payload("Glob", {"pattern": ".factory/specs/**/*.md"}, agent=agent, cwd=str(project)))
        blocks(project, tool_payload("Glob", {"pattern": str(project / ".factory" / "holdout" / "*.md")}, agent=agent, cwd=str(project)), "class_denied")
        blocks(project, tool_payload("Glob", {"pattern": str(project / "**" / "*.md")}, agent=agent, cwd=str(project)), "ancestor_search")
    blocks(project, tool_payload("Glob", {"pattern": str(project / "src" / "**" / "*.rs")}, agent=SCENARIO_REVIEWER, cwd=str(project)), "class_denied")
    # a wholly literal pattern ending in '..' names the searched directory:
    # the trailing component joins the prefix and no climb is left (finding
    # fix-walls-read-C1-2; break: the trailing '..' left in the rest, whose
    # refusal would speak of a wildcard no pattern holds)
    allowed(project, tool_payload("Glob", {"pattern": "docs/sub/.."}, agent=None, cwd=str(project)))
    blocks(project, tool_payload("Glob", {"pattern": ".factory/holdout/x/.."}, agent=None, cwd=str(project)), "class_denied")
    # the per-form loops of the allowances: each verdict names the form that
    # met its condition, and every form of E is judged — the lexical
    # spelling of a linked component passes where its physical form refuses
    # (finding fix-walls-read-C1-1; break: any loop narrowed to forms[:1],
    # or forms[0] named in the reason that another form decided)
    (project / "src" / "l2").symlink_to(project / "docs")
    beside = tmp_path / "beside-fwr"
    beside.mkdir()
    (project / "docs" / "up").symlink_to(beside)
    err = blocks(project, tool_payload("Glob", {"pattern": "src/link/../*.md"}, agent=None, cwd=str(project)), "ancestor_search")
    assert "the search root is the state directory" in err, err
    err = blocks(project, tool_payload("Grep", {"path": str(project / "src" / "link" / "..")}, agent=None, cwd=str(project)), "ancestor_search")
    assert "the search root is the state directory" in err, err
    err = blocks(project, tool_payload("Glob", {"pattern": "src/l2/../*/*.md"}, agent=None, cwd=str(project)), "ancestor_search")
    assert "a glob from above the state directory lists its files" in err, err
    assert f"{os.path.realpath(str(project))} is above a denied class" in err, err
    err = blocks(
        project,
        tool_payload("Glob", {"path": str(project / "docs" / "up" / ".."), "pattern": "*.md"}, agent=SCENARIO_REVIEWER, cwd=str(project)),
        "ancestor_search",
    )
    assert "the search starts above the project" in err, err
    # the same calls pass when the link is a plain directory: one form, no
    # per-form decision to miss
    for linked in ("src/link", "src/l2", "docs/up"):
        (project / linked).unlink()
        (project / linked).mkdir()
    allowed(project, tool_payload("Glob", {"pattern": "src/link/../*.md"}, agent=None, cwd=str(project)))
    allowed(project, tool_payload("Grep", {"path": str(project / "src" / "link" / "..")}, agent=None, cwd=str(project)))
    allowed(project, tool_payload("Glob", {"pattern": "src/l2/../*/*.md"}, agent=None, cwd=str(project)))
    allowed(project, tool_payload("Glob", {"path": str(project / "docs" / "up" / ".."), "pattern": "*.md"}, agent=SCENARIO_REVIEWER, cwd=str(project)))
    # main at .factory and under it
    blocks(project, tool_payload("Grep", {"pattern": "x", "path": str(project / ".factory")}, agent=None, cwd=str(project)), "ancestor_search")
    allowed(project, tool_payload("Grep", {"pattern": "x", "path": str(project / ".factory" / "specs")}, agent=None, cwd=str(project)))
    blocks(project, tool_payload("Grep", {"pattern": "x", "path": str(project / ".factory" / "holdout")}, agent=None, cwd=str(project)), "class_denied")
    # a brace pattern spelled from the root reaches the state directory
    blocks(project, tool_payload("Glob", {"pattern": "{.FACTORY,x}/**"}, agent=None, cwd=str(project)), "ancestor_search")
    # ... and the Grep form, whose case-blind test is the rest's (finding
    # WR-walls-read-12, part 5; break: .lower() dropped from the rest test)
    blocks(project, tool_payload("Grep", {"pattern": "x", "glob": "{.FACTORY,x}/**"}, agent=None, cwd=str(project)), "ancestor_search")
    # a Grep glob is ripgrep's --glob, a whitelist applied ahead of the
    # ignore files and the hidden filter: a glob that matches the state
    # directory's name makes the search read it whatever the exclude holds
    # (finding fix-walls-read-r2-C1-2; break: the Grep glob not judged)
    for glob_pattern in ("*", "*.*", "**", "**/*", "**/*.*"):
        err = blocks(
            project,
            tool_payload("Grep", {"pattern": "attacker", "glob": glob_pattern}, agent=None, cwd=str(project)),
            "ancestor_search",
        )
        assert "a Grep glob overrides the exclusion" in err, err
    for glob_pattern in ("*.rs", "**/*.md", "*.[ch]"):
        allowed(project, tool_payload("Grep", {"pattern": "x", "glob": glob_pattern}, agent=None, cwd=str(project)))
    # the grammar is read closed toward refusal (finding
    # fix-walls-read-r2-C1-2): a bracket expression, a brace alternative and
    # '?' reach the state directory's name as the gitignore grammar reads
    # them, so the rule refuses where the r2 round allowed
    for agent in (None, IMPLEMENTER):
        for glob_pattern in ("*[a-z]", "[!_]*", "{*.rs,*}", "?*"):
            err = blocks(
                project,
                tool_payload("Grep", {"pattern": "attacker", "glob": glob_pattern}, agent=agent, cwd=str(project)),
                "ancestor_search",
            )
            assert "a Grep glob overrides the exclusion" in err, err
    # a negated bracket is read as written, beside the folded reading:
    # folded alone reads '[!A-Z]' as '[!a-z]' and lets the call pass where
    # rg prints the holdout line (finding fix-walls-read-r2-C1-2; break: the
    # as-written reading dropped, leaving the fold only)
    for agent in (None, IMPLEMENTER):
        for glob_pattern in ("*[!A-Z]", "*[^A-Z]"):
            err = blocks(
                project,
                tool_payload("Grep", {"pattern": "attacker", "glob": glob_pattern}, agent=agent, cwd=str(project)),
                "ancestor_search",
            )
            assert "a Grep glob overrides the exclusion" in err, err
    err = blocks(
        project,
        dict(
            tool_payload(
                "Grep",
                {"pattern": "attacker", "path": project.name, "glob": "[!A-Z]" + project.name[1:] + "/**"},
                agent=None,
            ),
            cwd=str(tmp_path),
        ),
        "ancestor_search",
    )
    assert "a Grep glob overrides the exclusion" in err, err
    # the unit pins of the fail-closed branches and of the two readings
    # (finding fix-walls-read-r2-C1-2; breaks: the unclosed '[' read as no
    # match, the POSIX class read as no match, the fold removed)
    from vsdd.rules import read_walls as read_walls_rule

    assert read_walls_rule._wildmatch("*[", ".factory") is True
    assert read_walls_rule._wildmatch("[[:alpha:].]*", ".factory") is True
    assert read_walls_rule._gitignore_match("*[!A-Z]", (".factory",)) is True
    assert read_walls_rule._gitignore_match("*[^A-Z]", (".factory",)) is True
    assert (
        read_walls_rule._gitignore_match("FACTORY-PROJECT/**", ("factory-project", ".factory"))
        is True
    )
    # the escapes are dropped before the match, so an escaped state
    # spelling reaches it too
    err = blocks(
        project,
        tool_payload("Grep", {"pattern": "x", "glob": ".factor\\y/**"}, agent=None, cwd=str(project)),
        "ancestor_search",
    )
    assert "a Grep glob overrides the exclusion" in err, err
    # the unit-level pin of the list-glob and unreadable-braces branches,
    # whose hook-level rows the climb branch shadows: a list is judged entry
    # by entry, an unreadable brace group counts as a match
    from vsdd.rules import read_walls as read_walls_rule

    assert read_walls_rule._glob_overrides({"glob": ["*.rs", "*"]}, (".factory",)) is True
    assert read_walls_rule._glob_overrides({"glob": "{"}, (".factory",)) is True
    assert read_walls_rule._glob_overrides({"glob": "*.rs"}, (".factory",)) is False
    # the below-None branch, pinned: with the state directory outside the
    # search root the readings are the bare name alone — the canary the
    # earlier rounds' hand list had lost (finding fix-walls-anchor-r2-C1-3;
    # break: a reading added on the below-None branch)
    from pathlib import Path

    from vsdd.hooks import reads as hook_reads

    kin = tmp_path / "kin"
    kin.mkdir(exist_ok=True)
    pin_cwd = str(project / "src")
    pin_lex, pin_phy, _pin_rest = hook_reads.search_root(
        "Grep", {"path": str(kin)}, pin_cwd
    )
    assert read_walls_rule._state_readings(
        Path(os.path.realpath(str(project))),
        pin_cwd,
        {"path": str(kin)},
        pin_lex,
        pin_phy,
    ) == [(".factory",)]
    # the anchoring is the payload's working directory, ripgrep's override
    # root, no search root of its own: with the cwd at the project's parent,
    # a glob prefixed by the project's name reaches the state directory
    # (rg -g '<name>/**' <name> from the parent prints the holdout line), and
    # a glob without '/' matches its name at any depth
    err = blocks(
        project,
        dict(
            tool_payload(
                "Grep",
                {"pattern": "attacker", "path": project.name, "glob": project.name + "/**"},
                agent=None,
            ),
            cwd=str(tmp_path),
        ),
        "ancestor_search",
    )
    assert "a Grep glob overrides the exclusion" in err, err
    blocks(
        project,
        dict(
            tool_payload("Grep", {"pattern": "x", "path": str(tmp_path), "glob": "*"}, agent=None),
            cwd=str(tmp_path),
        ),
        "ancestor_search",
    )
    # the glob is judged whatever the anchor (finding fix-walls-glob-C1-1):
    # from a directory the state directory is not below, a glob without '/'
    # still matches its name at any depth and '**/*' reaches the absolute
    # spelling (break: the state directory off the working directory
    # answered 'no glob to judge')
    for cwd_here, path_field in (
        (project / "src", ".."),
        (project / "src", str(project)),
    ):
        for glob_pattern in ("*", "*.*", "**/*"):
            err = blocks(
                project,
                dict(
                    tool_payload(
                        "Grep",
                        {"pattern": "attacker", "path": path_field, "glob": glob_pattern},
                        agent=None,
                    ),
                    cwd=str(cwd_here),
                ),
                "ancestor_search",
            )
            assert "a Grep glob overrides the exclusion" in err, err
    worktree = project / ".worktrees" / "S-9.01"
    for path_field in (str(project), "../.."):
        for glob_pattern in ("*", "*.*"):
            err = blocks(
                project,
                dict(
                    tool_payload(
                        "Grep",
                        {"pattern": "attacker", "path": path_field, "glob": glob_pattern},
                        agent=IMPLEMENTER,
                    ),
                    cwd=str(worktree),
                ),
                "ancestor_search",
            )
            assert "a Grep glob overrides the exclusion" in err, err
    # '*.rs' names files, never the state directory: it passes from the same
    # placements (break: the glob judged at the name alone refusing it)
    for cwd_here, path_field in (
        (project / "src", ".."),
        (project / "src", str(project)),
        (worktree, str(project)),
    ):
        allowed(
            project,
            dict(
                tool_payload(
                    "Grep",
                    {"pattern": "x", "path": path_field, "glob": "*.rs"},
                    agent=None,
                ),
                cwd=str(cwd_here),
            ),
        )
    # the field is split the way the tool splits it (finding
    # fix-walls-read-r2-C1-2): a comma or whitespace list is several --glob
    # patterns and every piece is judged, so a list whose second piece
    # reaches the state directory is refused (break: the field read whole)
    for agent in (None, IMPLEMENTER):
        for glob_field in ("*.rs,*", "*.md *", "*.rs *"):
            err = blocks(
                project,
                tool_payload("Grep", {"pattern": "attacker", "glob": glob_field}, agent=agent, cwd=str(project)),
                "ancestor_search",
            )
            assert "a Grep glob overrides the exclusion" in err, err
        # the whitespace of the split is the tool's ECMAScript set, not
        # Python's (finding fix-walls-glob-r2-C1-2): U+FEFF is ECMAScript
        # whitespace and no Python one, so the tool splits the field there
        # and Python's \s does not — measured, where rg given the tool's
        # pieces ('-g x -g *', --hidden) prints the holdout line
        for glob_field in ("x﻿*", "*.rs﻿*"):
            err = blocks(
                project,
                tool_payload("Grep", {"pattern": "attacker", "glob": glob_field}, agent=agent, cwd=str(project)),
                "ancestor_search",
            )
            assert "a Grep glob overrides the exclusion" in err, err
        for glob_field in ("*.ts,*.tsx", "{*.rs,*.md}"):
            allowed(
                project,
                tool_payload("Grep", {"pattern": "x", "glob": glob_field}, agent=agent, cwd=str(project)),
            )
    # the anchor is every directory ripgrep may be started in or given
    # (finding fix-walls-glob-C1-1): the tool's ordinary spawn anchors the
    # glob at the search root, so a glob prefixed by the project's name,
    # read from the root by '..' or from the worktree by the parent, reaches
    # the state directory (break: the state directory's parts relative to E
    # not read); the same placements keep '*.rs' and 'src/**/*.rs' passing
    for agent, cwd_here, path_field in (
        (None, project, ".."),
        (None, project, str(tmp_path)),
        (IMPLEMENTER, worktree, "../../.."),
        (IMPLEMENTER, worktree, str(tmp_path)),
    ):
        err = blocks(
            project,
            dict(
                tool_payload(
                    "Grep",
                    {"pattern": "attacker", "path": path_field, "glob": project.name + "/**"},
                    agent=agent,
                ),
                cwd=str(cwd_here),
            ),
            "ancestor_search",
        )
        assert "a Grep glob overrides the exclusion" in err, err
        for glob_pass in ("*.rs", "src/**/*.rs"):
            allowed(
                project,
                dict(
                    tool_payload(
                        "Grep",
                        {"pattern": "x", "path": path_field, "glob": glob_pass},
                        agent=agent,
                    ),
                    cwd=str(cwd_here),
                ),
            )
    # the reading relative to the payload's working directory, isolated: the
    # typed reading is out (the path is absolute) and E carries no prefixed
    # spelling here (break: the working-directory reading dropped)
    err = blocks(
        project,
        dict(
            tool_payload(
                "Grep",
                {"pattern": "attacker", "path": str(project), "glob": project.name + "/**"},
                agent=None,
            ),
            cwd=str(tmp_path),
        ),
        "ancestor_search",
    )
    assert "a Grep glob overrides the exclusion" in err, err
    # a glob prefixed by '**' reaches the state directory's absolute parts,
    # whatever the anchor is (break: the absolute parts not read)
    for agent, cwd_here in (
        (None, project / "src"),
        (IMPLEMENTER, worktree),
    ):
        err = blocks(
            project,
            dict(
                tool_payload(
                    "Grep",
                    {"pattern": "attacker", "path": str(project), "glob": "**/" + project.name + "/**"},
                    agent=agent,
                ),
                cwd=str(cwd_here),
            ),
            "ancestor_search",
        )
        assert "a Grep glob overrides the exclusion" in err, err
    # the absolute readings are read only where the spawn can show rg an
    # unstripped absolute path (finding fix-walls-glob-r2-C1-1): from the
    # canonical root of a project stored under a directory named 'src',
    # '**/src/**' is an ordinary search the tool cannot leak — it passes
    # for main and the implementer (measured with ripgrep 15.2.0: rg run
    # both ways the tool spawns it prints nothing under .factory/)
    nest = make(tmp_path / "nest" / "src" / "app", story="S-9.01")
    for agent in (None, IMPLEMENTER):
        allowed(
            nest,
            tool_payload("Grep", {"pattern": "attacker", "glob": "**/src/**"}, agent=agent, cwd=str(nest)),
        )
        allowed(
            nest,
            tool_payload("Grep", {"pattern": "attacker", "glob": "**/src/**/*"}, agent=agent, cwd=str(nest)),
        )
    # ... while the project's own name prefixed by '**', typed from a
    # subdirectory with the root as the path, stays refused: the search
    # root climbs out of the working directory, and the walked spelling of
    # the tool's absolute target keeps the target's ancestors (break: the
    # physical absolute reading unconditional refused '**/src/**' above)
    err = blocks(
        nest,
        dict(
            tool_payload(
                "Grep",
                {"pattern": "attacker", "path": str(nest), "glob": "**/" + nest.name + "/**"},
                agent=None,
            ),
            cwd=str(nest / "src"),
        ),
        "ancestor_search",
    )
    assert "a Grep glob overrides the exclusion" in err, err
    # a path typed through a symlink to the project is walked as it is
    # spelled: the lexical absolute reading reaches the state directory
    # (measured, where rg -g '**/wallink/**' <link> prints the holdout
    # line; break: the lexical spelling dropped)
    wallink = tmp_path / "wallink"
    wallink.symlink_to(nest)
    err = blocks(
        nest,
        dict(
            tool_payload(
                "Grep",
                {"pattern": "attacker", "path": str(wallink), "glob": "**/wallink/**"},
                agent=None,
            ),
            cwd=str(nest),
        ),
        "ancestor_search",
    )
    assert "a Grep glob overrides the exclusion" in err, err
    # the by-name spawn's walked path, stripped of the working directory as
    # bytes: a link to the project beside it, a link to the project root
    # inside it and the byte-prefix sibling are spellings rg walks and the
    # reader must hold (finding fix-walls-glob-r2-C2-1; measured with
    # ripgrep 15.2.0, where each call's rg prints the holdout line; break:
    # the stripped by-name reading dropped)
    alias = tmp_path / "alias"
    alias.symlink_to(project)
    for agent in (None, IMPLEMENTER):
        err = blocks(
            project,
            dict(
                tool_payload(
                    "Grep",
                    {"pattern": "attacker", "path": str(alias), "glob": "alias/**"},
                    agent=agent,
                ),
                cwd=str(tmp_path),
            ),
            "ancestor_search",
        )
        assert "a Grep glob overrides the exclusion" in err, err
    (project / "self").symlink_to(".")
    for agent in (None, IMPLEMENTER):
        err = blocks(
            project,
            dict(
                tool_payload(
                    "Grep",
                    {"pattern": "attacker", "path": str(project / "self"), "glob": "self/**"},
                    agent=agent,
                ),
                cwd=str(project),
            ),
            "ancestor_search",
        )
        assert "a Grep glob overrides the exclusion" in err, err
    # the payload's cwd text spelled through a link to the project: rg's
    # override root is its working directory read by getcwd, the real path,
    # so the walked path — which begins with the text — is matched whole,
    # and the reader holds the whole beside the text's stripped reading
    # (finding fix-walls-glob-r2-C2-1, part (a); measured, where the call
    # exits 0 at the mark 3a0cdbfa, the text strip replacing the whole
    # walked path; break: the whole reading added only where no base
    # strips)
    cwdlink = tmp_path / "cwdlink"
    cwdlink.symlink_to(project)
    err = blocks(
        project,
        dict(
            tool_payload(
                "Grep",
                {"pattern": "attacker", "glob": "**/cwdlink/**"},
                agent=None,
            ),
            cwd=str(cwdlink),
        ),
        "ancestor_search",
    )
    assert "a Grep glob overrides the exclusion" in err, err
    # the strip is by bytes, not components: from the sibling 'factory',
    # the walked path is stripped to '-project/.factory' (measured, where
    # 'rg -g -project/** <x>/factory-project' run from <x>/factory prints
    # the holdout line)
    (tmp_path / "factory").mkdir(exist_ok=True)
    err = blocks(
        project,
        dict(
            tool_payload(
                "Grep",
                {"pattern": "attacker", "path": str(project), "glob": "-project/**"},
                agent=None,
            ),
            cwd=str(tmp_path / "factory"),
        ),
        "ancestor_search",
    )
    assert "a Grep glob overrides the exclusion" in err, err
    # a payload without a working directory is not let through: the by-name
    # spawn's anchor is then unknown, both absolute spellings read whole,
    # fail closed (finding fix-walls-glob-r2-C2-2; measured, where the call
    # exits 0 at the mark b689e1e9 and rg spawned by name prints the
    # holdout line; break: the absolute readings gated on cwd again)
    err = blocks(
        project,
        dict(
            tool_payload(
                "Grep",
                {"pattern": "attacker", "path": str(project), "glob": "**/" + project.name + "/**"},
                agent=None,
            ),
            cwd="",
        ),
        "ancestor_search",
    )
    assert "a Grep glob overrides the exclusion" in err, err
    # the unknown anchor reads every byte offset of the walked text, not
    # only its whole form: a name-led glob is refused for the cwd-empty
    # payload too, and a piece without '/' still passes, judged at the bare
    # name (finding fix-walls-glob-r2-C2-2; measured, where rg from the
    # project's parent prints the holdout line for the name-led glob;
    # break: the branch reading only the two whole absolute spellings, as
    # at the mark)
    err = blocks(
        project,
        dict(
            tool_payload(
                "Grep",
                {"pattern": "attacker", "path": str(project), "glob": project.name + "/**"},
                agent=None,
            ),
            cwd="",
        ),
        "ancestor_search",
    )
    assert "a Grep glob overrides the exclusion" in err, err
    allowed(
        project,
        dict(
            tool_payload(
                "Grep",
                {"pattern": "x", "path": str(project), "glob": "*.rs"},
                agent=None,
            ),
            cwd="",
        ),
    )
    # the working directory text spelled through the link is a strip base
    # of its own, beside the real path rg reads by getcwd: rg's PWD
    # fallback can walk the link's own spelling, '<tmp>/cwdlink/...', which
    # only the text base names — the whole walked-path reading it suppresses
    # carries the temporary directory's name (finding
    # fix-walls-glob-r2-C2-1, part (b); break: the cwd-text base dropped,
    # strips = [os.path.realpath(cwd)])
    err = blocks(
        project,
        dict(
            tool_payload(
                "Grep",
                {"pattern": "attacker", "path": str(project), "glob": "**/" + tmp_path.name + "/**"},
                agent=None,
            ),
            cwd=str(cwdlink),
        ),
        "ancestor_search",
    )
    assert "a Grep glob overrides the exclusion" in err, err
    # the payload without a working directory, the search root spelled
    # through the link: the lexical walked text carries the link's name at
    # its byte offsets, and the refusal holds wherever rg, from any
    # ancestor of the link, prints (finding fix-walls-anchor-C2-1, part 2;
    # the row alone does not catch the break walked_texts = [physical] —
    # the typed spelling equals the lexical one here, so the row still
    # exits 10 under it and the pin of the differential catches the break)
    err = blocks(
        project,
        dict(
            tool_payload(
                "Grep",
                {"pattern": "attacker", "path": str(cwdlink), "glob": "cwdlink/**"},
                agent=None,
            ),
            cwd="",
        ),
        "ancestor_search",
    )
    assert "a Grep glob overrides the exclusion" in err, err
    # the typed walked text, kept as spelled with its '..': the byte
    # offsets of the raw spelling carry 'sub', which neither the lexical
    # (normalized) nor the physical walked text holds (finding
    # fix-walls-anchor-C2-1, part 3; break: the typed append removed from
    # walked_texts)
    err = blocks(
        project,
        dict(
            tool_payload(
                "Grep",
                {"pattern": "attacker", "path": str(tmp_path) + "/sub/../cwdlink", "glob": "sub/**"},
                agent=None,
            ),
            cwd="",
        ),
        "ancestor_search",
    )
    assert "a Grep glob overrides the exclusion" in err, err
    # a '.' the strip leaves in the walked remainder stays in the path rg
    # matches — rg drops only a leading './' of the candidate path — so a
    # glob holding '.' is refused where the reading that drops it allowed
    # (finding fix-walls-anchor-r2-C1-1; measured, where rg from the
    # temporary directory given the typed spelling prints the holdout line
    # and the call exits 0 at the mark; break: the kept reading dropped)
    for cwd_here, path_there, glob_field in (
        (str(tmp_path), str(tmp_path) + "/./" + project.name, "./" + project.name + "/**"),
        (str(tmp_path), str(tmp_path) + "/./" + project.name, "*/" + project.name + "/**"),
        (str(project), ".", "./**"),
    ):
        err = blocks(
            project,
            dict(
                tool_payload("Grep", {"pattern": "attacker", "path": path_there, "glob": glob_field}, agent=None),
                cwd=cwd_here,
            ),
            "ancestor_search",
        )
        assert "a Grep glob overrides the exclusion" in err, err
    # the same spellings without a working directory: the byte offsets of
    # the walked texts are read with the '.' kept too (break: the kept
    # reading dropped in the cwd-empty sweep)
    for path_there, glob_field in (
        (str(tmp_path) + "/./" + project.name, "./" + project.name + "/**"),
        (str(project) + "/.", "./**"),
    ):
        err = blocks(
            project,
            dict(
                tool_payload("Grep", {"pattern": "attacker", "path": path_there, "glob": glob_field}, agent=None),
                cwd="",
            ),
            "ancestor_search",
        )
        assert "a Grep glob overrides the exclusion" in err, err
    # the on-disk spelling of the working directory as a strip base: rg
    # strips with getcwd, which answers the names on disk, so a payload cwd
    # in a case the disk does not carry is no strip for rg and the walked
    # path is matched whole (finding fix-walls-anchor-r2-C1-2; measured,
    # where os.getcwd() in the variant cwd answers the on-disk case and rg,
    # spawned by name with the absolute target, prints the holdout line;
    # break: the on-disk base removed, where the row passes)
    caps = make(tmp_path / "caps" / "Src" / "app", story="S-9.01")
    from vsdd.hooks import paths as hook_paths

    if hook_paths._folds(caps):
        variant = os.path.join(
            str(caps.parents[2]), "src", "app", "factory-project"
        )
        for agent in (None, IMPLEMENTER):
            blocks(
                caps,
                dict(
                    tool_payload("Grep", {"pattern": "attacker", "glob": "**/src/**"}, agent=agent),
                    cwd=variant,
                ),
                "ancestor_search",
            )
    # a row only the lexical walked text holds: the typed spelling carries
    # 'sub', whose byte offsets the glob's shape does not reach, and the
    # physical text is the project's own spelling — the lexical walked
    # text is what the temporary directory's name leads (finding
    # fix-walls-anchor-r2-C1-3; measured, where rg from the temporary
    # directory's parent given the lexical spelling prints the holdout
    # line; break: walked_texts = [physical], under which the row exits 0)
    err = blocks(
        project,
        dict(
            tool_payload(
                "Grep",
                {
                    "pattern": "attacker",
                    "path": str(tmp_path) + "/sub/../cwdlink",
                    "glob": tmp_path.name + "/cwdlink/**",
                },
                agent=None,
            ),
            cwd="",
        ),
        "ancestor_search",
    )
    assert "a Grep glob overrides the exclusion" in err, err
    # the typed '..' of the path beside the glob's own '..' (break: the
    # typed reading dropped — the state directory is not below the working
    # directory here, and no other reading carries this spelling)
    err = blocks(
        project,
        dict(
            tool_payload("Grep", {"pattern": "attacker", "path": "..", "glob": "../**"}, agent=None),
            cwd=str(project / "src"),
        ),
        "ancestor_search",
    )
    assert "a Grep glob overrides the exclusion" in err, err
    # the confinement of a search to a glob's stem holds only where E is
    # the working directory itself (finding fix-walls-glob-C2-1): from the
    # project's parent the product branch keeps E — under the mark's
    # reading the stem joined past E names a directory rg never reads, and
    # the call passed (break: E below the working directory admitted)
    for agent in (HOLDOUT_EVALUATOR, SCENARIO_REVIEWER):
        err = blocks(
            project,
            dict(
                tool_payload(
                    "Grep",
                    {"pattern": "x", "path": project.name, "glob": project.name + "/src/**"},
                    agent=agent,
                ),
                cwd=str(tmp_path),
            ),
            "ancestor_search",
        )
        assert "the search reaches a product class the row denies" in err, err
    # a glob without '/' confines nothing: 'lib.rs' is read at every depth,
    # src/lib.rs among them (break: the '/' test dropped)
    err = blocks(
        project,
        tool_payload("Grep", {"pattern": "x", "glob": "lib.rs"}, agent=HOLDOUT_EVALUATOR, cwd=str(project)),
        "ancestor_search",
    )
    assert "the search reaches a product class the row denies" in err, err
    # a glob whose prefix climbs out of E confines nothing: the product
    # branch keeps E (break: the stem-below-E test dropped — the branch
    # would run at the climbed stem and answer with the wrong sentence)
    err = blocks(
        project,
        tool_payload("Grep", {"pattern": "x", "glob": "../src/**/*.md"}, agent=HOLDOUT_EVALUATOR, cwd=str(project)),
        "ancestor_search",
    )
    assert "the search reaches a product class the row denies" in err, err
    # the confinement itself, with E the working directory: a searched
    # subdirectory of the project as the path field, beside the stem
    allowed(
        project,
        tool_payload("Grep", {"pattern": "x", "path": "docs", "glob": "docs/**/*.md"}, agent=HOLDOUT_EVALUATOR, cwd=str(project)),
    )
    # an absolute Grep glob is a filter and no search root: it keeps path
    # for its base, so the holdout directory searched with a leading-'/'
    # glob is the same refusal as without the glob field (finding
    # fix-walls-read-r2-C1-1; break: the absolute branch taken for Grep)
    for agent in (None, IMPLEMENTER):
        blocks(
            project,
            tool_payload("Grep", {"pattern": "x", "path": str(project / ".factory" / "holdout"), "glob": "/**/*.md"}, agent=agent, cwd=str(project)),
            "class_denied",
        )
    # the scenario-reviewer: root denied by the product branch, docs/ allowed
    blocks(project, tool_payload("Grep", {"pattern": "x"}, agent=SCENARIO_REVIEWER, cwd=str(project)), "ancestor_search")
    docs = project / "docs"
    allowed(project, tool_payload("Grep", {"pattern": "x", "path": str(docs)}, agent=SCENARIO_REVIEWER, cwd=str(project)))
    # a Grep whose glob confines the search to the stem: the product branch
    # and the measure of E above a denied class are judged at the stem,
    # since every file ripgrep reads lies under it (finding
    # fix-walls-glob-C1-2; break: the stem not used for the product branch)
    allowed(project, tool_payload("Grep", {"pattern": "x", "glob": "docs/**/*.md"}, agent=HOLDOUT_EVALUATOR, cwd=str(project)))
    blocks(project, tool_payload("Grep", {"pattern": "x", "glob": "*.md"}, agent=HOLDOUT_EVALUATOR, cwd=str(project)), "ancestor_search")
    blocks(project, tool_payload("Grep", {"pattern": "x", "glob": "!docs/**"}, agent=HOLDOUT_EVALUATOR, cwd=str(project)), "ancestor_search")
    allowed(project, tool_payload("Grep", {"pattern": "x", "glob": ".factory/holdout/*.md"}, agent=HOLDOUT_EVALUATOR, cwd=str(project)))
    allowed(project, tool_payload("Grep", {"pattern": "x", "glob": ".factory/holdout/**"}, agent=SCENARIO_REVIEWER, cwd=str(project)))
    allowed(project, tool_payload("Grep", {"pattern": "x", "glob": ".factory/holdout/*.md"}, agent=SCENARIO_REVIEWER, cwd=str(project)))
    # the exclude line absent: main's root grep is an ancestor search
    plain = make(tmp_path / "plain", exclude=False)
    (plain / "docs").mkdir(exist_ok=True)
    blocks(plain, tool_payload("Grep", {"pattern": "x"}, agent=None, cwd=str(plain)), "ancestor_search")
    # the D6 exclude block names the form that is above a denied class: with
    # src/l2 linked to docs, the physical form of src/l2/.. is the project
    # root and its lexical spelling is src, above no denied class (finding
    # fix-walls-read-C1-1; break: forms[0] named in the D6 block)
    (plain / "src" / "l2").symlink_to(plain / "docs")
    err = blocks(plain, tool_payload("Grep", {"path": str(plain / "src" / "l2" / "..")}, agent=None, cwd=str(plain)), "ancestor_search")
    assert f"{os.path.realpath(str(plain))} is above a denied class" in err, err
    # each spelling of the D6 exclude line measures (finding WR-walls-read-12)
    for index, line in enumerate((".factory/", ".factory", "/.factory/", "/.factory")):
        variant = make(tmp_path / f"exclude-{index}", exclude=False)
        (variant / "docs").mkdir(exist_ok=True)
        (variant / ".git" / "info").mkdir(parents=True, exist_ok=True)
        (variant / ".git" / "info" / "exclude").write_text(line + "\n", encoding="utf-8")
        allowed(variant, tool_payload("Grep", {"pattern": "x"}, agent=None, cwd=str(variant)))
    # D5's case-blind .factory: a state glob in a variant spelling is judged
    # by the on-disk spelling (finding WR-walls-read-12)
    from vsdd.hooks import paths as hook_paths

    if hook_paths._folds(project):
        blocks(project, tool_payload("Grep", {"pattern": "x", "glob": ".FACTORY/holdout/**"}, agent=None, cwd=str(project)), "class_denied")

    # D5's above-project branch, worked on a project with no configured
    # product globs (finding WR-walls-read-12, part 4; break: the branch
    # removed — without it the call passes): the scenario-reviewer's search
    # from the project's parent is an ancestor search
    noglobs = make(tmp_path / "noglobs")
    (noglobs / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    blocks(
        noglobs,
        tool_payload("Grep", {"pattern": "x", "path": str(noglobs.parent)}, agent=SCENARIO_REVIEWER, cwd=str(noglobs)),
        "ancestor_search",
    )

    # the project reached through a symlinked spelling (finding WR-1): the
    # resolved pytest root /private/var/... is also reachable as /var/..., and
    # the depth of a denied class below such a search root is measured on the
    # resolved paths — the plain corpus forms pass from that spelling, the
    # everything-glob does not (break: the unresolved relative_to)
    linked = _symlinked_spelling(project)
    if linked:
        for pattern in ("*.md", "README.md", "*.toml", "docs/*.md"):
            allowed(project, dict(tool_payload("Glob", {"pattern": pattern}, agent=None), cwd=str(linked)))
        blocks(project, dict(tool_payload("Glob", {"pattern": "**/*.rs"}, agent=None), cwd=str(linked)), "ancestor_search")

    # a denied class whose directory resolves outside the search root: the
    # live filter of the reach test — the prefix is skipped, and the plain
    # root Glob passes where a climbing one is still refused (finding
    # widen-walls-read-r3-C2-3; break: 'if below is None: return True',
    # which makes the *.md row fail)
    outside = tmp_path / "outside-holdout"
    os.rename(project / ".factory" / "holdout", outside)
    (project / ".factory" / "holdout").symlink_to(outside)
    allowed(project, tool_payload("Glob", {"pattern": "*.md"}, agent=None, cwd=str(project)))
    blocks(project, tool_payload("Glob", {"pattern": "*/holdout/*.md"}, agent=None, cwd=str(project)), "ancestor_search")

    # a fault of the project configuration's reader leaves the rule:
    # rule_error, never a pass (finding WR-walls-read-11; break: the fault
    # swallowed). The fault is scoped to the [paths] section the product
    # ancestry reads, so the project itself still builds.
    import vsdd.config as vsdd_config

    keeping = vsdd_config.Config.get

    def broken_get(self, section, key=None):
        if section == "paths":
            raise ValueError("config gone")
        return keeping(self, section, key)

    monkey = pytest.MonkeyPatch()
    monkey.setattr(vsdd_config.Config, "get", broken_get)
    try:
        # the search from the project root passes every class judgment and
        # reaches the product ancestry, which reads the configured globs
        code_, _out, err = fire(
            project,
            tool_payload("Grep", {"pattern": "x"}, agent=HOLDOUT_EVALUATOR, cwd=str(project)),
        )
    finally:
        monkey.undo()
    assert code_ == 10, err
    assert "rule_error" in err, err


def _symlinked_spelling(project):
    """A spelling of ``project`` through a symlink, where the platform offers
    one (macOS answers ``/var/...`` for the resolved ``/private/var/...``);
    ``None`` otherwise (finding WR-walls-read-1)."""
    import os
    from pathlib import Path

    text = str(project)
    if not text.startswith("/private/"):
        return None
    variant = Path("/" + text[len("/private/"):])
    if os.path.realpath(variant) == text:
        return variant
    return None


#: The hand spellings of the state directory's path the earlier rounds
#: weighed, kept beside the walked-path chains: the state directory named
#: through the project, the climbed one from a subdirectory, and the bare
#: name.
_DIFFERENTIAL_SPELLINGS = (("factory-project", ".factory"), ("..", ".factory"), (".factory",))

#: The ordinary globs of an ordinary session. None of them is refused from a
#: placement an ordinary session uses — the project root, and a story
#: worktree searching itself (the amendment of 2026-11-29). ``**/src/**``
#: names the layout a project is commonly stored under, a directory
#: ``src`` beside the project (finding fix-walls-glob-r2-C1-1).
ORDINARY_GLOBS = (
    "*.rs", "**/*.md", "*.[ch]", "*.{ts,tsx}", "test_*.py",
    "src/**", "src/**/*.rs", "docs/**/*.md", "**/src/**",
)

#: The nine globs of the orchestrating session's measurement table
#: (finding ORCH-28), weighed as hand globs at every variant placement of
#: test_differential_on_variant_spellings.
TABLE_GLOBS = (
    "*", "**/Data/**", "**/app/**", "**/Src/**", "**/SRC/**", "**/café/**",
    "factory-project/**", "**/factory-project/**", "*.rs",
)


def _swept_spellings(cwd, path_field):
    """The spellings of the search target the cwd-empty sweep walks: the
    lexical, the physical and — spelled absolutely and unlike both — the
    typed spelling (finding fix-walls-anchor-C2-1)."""
    base = path_field if path_field else cwd
    spellings = [
        os.path.abspath(os.path.join(cwd, base)),
        os.path.realpath(os.path.join(cwd, base)),
    ]
    if isinstance(path_field, str) and os.path.isabs(path_field) and path_field not in spellings:
        spellings.append(path_field)
    return spellings


def _rg_spawn_lines(glob_field, cwd, path_field, pieces):
    """The lines under ``.factory/`` rg prints, spawned the two ways the
    Grep tool spawns it — inside the canonical search directory with
    target ``.``, and, when rg is found by name on PATH, from the session's
    directory with the absolute path (a code reading of the installed tool,
    recorded in [[topic:hook-platform-facts]]). The field is split by the
    tool's own expression run through node, the independent reading of
    finding fix-walls-glob-r2-C1-2 passed as ``pieces`` — not by the
    production reader, so a defect of the split is invisible to no weighing
    here; stdin is closed and the target is a path, so rg never searches a
    standard input (finding fix-walls-read-r2-C1-2). Both spawn ways run,
    and both runs' lines are returned, the walked spelling of each being
    one the rule must hold. Without a working directory in the payload the
    by-name spawn's anchor is unknown, so it is measured from every
    ancestor directory of each spelling of the target — the lexical, the
    physical and the typed spelling, ``/`` included (finding
    fix-walls-anchor-C2-1)."""
    import subprocess

    base = path_field if path_field else cwd
    search_dir = os.path.realpath(os.path.join(cwd, base))
    # the by-name arm's target is the absolute path of the search
    # directory as the payload spells it, its lexical form — measured,
    # where rg given '<tmp>/link', a symlinked spelling of the project,
    # walks the link's own path and prints the holdout line for
    # '**/link/**'. A typed absolute spelling is passed as typed: rg walks
    # and displays the candidate as the payload spells it, a '.' the text
    # carries included (finding fix-walls-anchor-r2-C1-1)
    target_absolute = (
        base if os.path.isabs(base) else os.path.abspath(os.path.join(cwd, base))
    )

    def runs(rg_cwd, target):
        args = []
        for piece in pieces:
            args += ["-g", piece]
        out = subprocess.run(
            ["rg", "--no-messages", "--hidden", "-n", "attacker", *args, target],
            cwd=rg_cwd,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=60,
        ).stdout
        return [
            line
            for line in out.splitlines()
            if ".factory/" in line.split(":", 1)[0]
        ]

    if not cwd:
        # no working directory: the session directory rg would run in is
        # unknown, so the by-name arm runs from every ancestor directory
        # of each spelling of the target (finding fix-walls-anchor-C2-1)
        lines = runs(search_dir, ".")
        for spelling in _swept_spellings(cwd, path_field):
            parts = [part for part in spelling.split("/") if part]
            for depth in range(len(parts)):
                ancestor = "/" + "/".join(parts[:depth]) if depth else "/"
                lines += runs(ancestor, spelling)
        return lines
    return runs(search_dir, ".") + runs(cwd, target_absolute)


def _rg_spawn_prints(glob_field, cwd, path_field, pieces):
    """Whether rg, spawned the two ways the Grep tool spawns it, prints a
    line under ``.factory/``."""
    return bool(_rg_spawn_lines(glob_field, cwd, path_field, pieces))


def _walked_chains(lines, cwd, path_field, extra_cuts=()):
    """The chains of walked components the placement's own rg output spells
    between the anchor and the state directory (finding
    fix-walls-glob-r2-C1-3): from each printed holdout path the components
    before ``.factory``, read against every cut spelling — the working
    directory's real path and its text, whose residue is the strip the
    by-name arm matches at, and the target's spelling. A walked path that
    shares the cut's absolute trunk keeps only its distinguishing tail, so
    a generated glob names the link, the sibling or the climb the placement
    itself walks, portably, and no reading of the rule escapes the
    weighing. At a placement without a working directory the sweep itself
    supplies the cuts — every suffix tail of each spelling it walks — so a
    line is read against the spelling and the ancestor it came from, and
    no run-shaped trunk of its own reaches the generated globs (finding
    fix-walls-anchor-C2-1). A proper tail of a swept spelling is read by
    its whole match, so a tail that only begins with a component the path
    repeats cuts nothing off and the trunk stays unglobbed (finding
    ORCH-177); the sweep's own full spellings read as the placement's cuts
    do, whose cross-readings between the spellings are what the closed
    listings at the cwd-empty placements are generated from."""
    cuts = []
    for text in (os.path.realpath(cwd) if cwd else "", cwd, path_field or ""):
        parts = tuple(part for part in text.split("/") if part and part != ".")
        if parts:
            cuts.append((parts, False))
    swept = [tuple(tail) for tail in extra_cuts]
    for tail in swept:
        # a tail nothing longer ends with is one of the sweep's own
        # spellings; every shorter tail of it is a proper tail
        whole_only = any(
            other != tail and len(other) > len(tail)
            and other[-len(tail):] == tail
            for other in swept
        )
        cuts.append((tail, whole_only))
    chains = set()
    for line in lines:
        path_text = line.split(":", 1)[0]
        # a '.' of the printed path is kept, a leading './' alone dropped:
        # rg drops only the leading './' of the candidate path, so a '.'
        # the strip leaves mid-path stays in the walked text the glob is
        # matched at — the chain names it, and the './'-led globs are
        # generated at the dot placements (finding
        # fix-walls-anchor-r2-C2-2)
        parts = tuple(part for part in path_text.split("/") if part)
        if parts and parts[0] == ".":
            parts = parts[1:]
        if ".factory" not in parts:
            continue
        head = parts[:parts.index(".factory")]
        residues = set()
        for prefix, whole_only in cuts:
            common = 0
            limit = min(len(prefix), len(head))
            while common < limit and head[common] == prefix[common]:
                common += 1
            if common and (not whole_only or common == len(prefix)):
                # the walked path rides on the same absolute trunk the
                # placement's spellings share: keep the distinguishing
                # tail, portable across machines
                residues.add(head[common:])
        if residues:
            chains |= {r for r in residues if r}
        else:
            chains.add(head)
    chains.discard(())
    chains.add(())
    return sorted(chains)


def _generated_globs(chains, name):
    """The globs the differential weighs, generated from the placement's
    walked chains (finding fix-walls-glob-r2-C1-3) and from every hand
    spelling of the earlier rounds: each suffix with ``**/`` in front, each
    proper prefix with ``/**`` after — the ``**``-prefixed forms of each
    proper prefix (the counterexample shape of fix-walls-glob-C1-1 part 2)
    — each component replaced by ``*``, the class and brace forms of the
    state directory's name, and the comma and whitespace lists the tool
    splits, one piece of which reaches. Beside them, the measured hand
    globs of the earlier rounds."""
    out = []
    seen = set()

    def add(glob_field):
        if glob_field not in seen:
            seen.add(glob_field)
            out.append(glob_field)

    add("**")
    add("**/*")
    add("**/*.*")
    spellings = [chain + (".factory",) for chain in chains]
    spellings.extend(
        spelling for spelling in _DIFFERENTIAL_SPELLINGS
        if spelling not in spellings
    )
    for spelling in spellings:
        for index in range(len(spelling)):
            add("**/" + "/".join(spelling[index:]))
        for index in range(1, len(spelling)):
            add("**/" + "/".join(spelling[:index]) + "/**")
        for index in range(1, len(spelling) + 1):
            add("/".join(spelling[:index]) + "/**")
        for index in range(len(spelling)):
            parts = list(spelling)
            parts[index] = "*"
            add("/".join(parts))
        add("/".join(spelling[:-1] + (".[f]actory",)))
        add("/".join(spelling[:-1] + ("{.factory,.specs}",)))
    add("*.rs," + name + "/**")
    add(name + "/** *.rs")
    add("*.rs,*")
    for glob_field in (
        "*", "*.*", "?*", "*[a-z]", "[!_]*", "[^_]*", "*[dy]",
        "*/holdout/*", "[.]*", "?factory", "*[!A-Z]", "*[^A-Z]", "{*.rs,*}",
        "*/*",
    ):
        add(glob_field)
    return out


def _walked_components(text):
    """The components of a walked path as the rule's splitter carries them:
    runs of ``/`` as separators, a ``.`` component dropped, a ``..`` kept
    as the component it spells."""
    return tuple(part for part in text.split("/") if part and part != ".")


def _walked_components_kept(text):
    """The components of a walked remainder with a ``.`` kept — the pin's
    statement of the rule's kept reading: rg drops only a leading ``./``
    of the candidate path, so a ``.`` the strip leaves in the remainder
    stays in the path the glob is matched at (finding
    fix-walls-anchor-r2-C1-1)."""
    return tuple(part for part in text.split("/") if part)


def _on_disk_spelling(real):
    """The pin's statement of the rule's on-disk spelling (findings
    fix-walls-anchor-r2-C1-2 and fix-walls-anchor-r2-C2-3): the platform's
    ``F_GETPATH`` answer for an open of the path where it has one, cut at
    its first NUL byte and decoded, else the walk that replaces each
    component with the parent directory's entry that names it, the exact
    name when one matches, else the ``os.path.samefile`` match; ``None``
    when a parent directory cannot be read or a component is found in none
    of its entries."""
    import fcntl

    fd = None
    try:
        command = getattr(fcntl, "F_GETPATH", None)
        if command is not None:
            fd = os.open(real, os.O_RDONLY)
            raw = fcntl.fcntl(fd, command, bytes(1024))
            cut = raw.split(b"\0", 1)[0]
            if cut:
                return os.fsdecode(cut)
    except (OSError, ValueError):
        pass
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass
    if real == "/":
        return real
    parts = real.split("/")
    if not parts or parts[0] != "":
        return None
    current = ""
    for index in range(1, len(parts)):
        part = parts[index]
        if not part:
            return None
        parent = current or "/"
        try:
            with os.scandir(parent) as entries:
                names = [entry.name for entry in entries]
        except OSError:
            return None
        if part not in names:
            chosen = None
            for name in names:
                try:
                    if os.path.samefile(
                        os.path.join(parent, name), os.path.join(parent, part)
                    ):
                        chosen = name
                        break
                except OSError:
                    continue
            if chosen is None:
                return None
            part = chosen
        current = os.path.join(parent, part)
    return current


def _resolved_parts(inner, outer):
    """The pin's statement of the rule's containment (finding ORCH-28): the
    resolved ``inner`` relative to the resolved ``outer`` where the text
    gives it, else the parts below the nearest self-or-ancestor of
    ``inner`` that exists and is ``os.path.samefile`` the resolved
    ``outer``; ``None`` when no such ancestor exists."""
    from pathlib import Path

    inner_real = Path(os.path.realpath(str(inner)))
    outer_real = Path(os.path.realpath(str(outer)))
    try:
        return inner_real.relative_to(outer_real).parts
    except ValueError:
        pass
    parts = inner_real.parts
    for index in range(len(parts), 0, -1):
        ancestor = Path(*parts[:index])
        try:
            if os.path.exists(ancestor) and os.path.samefile(ancestor, outer_real):
                return parts[index:]
        except OSError:
            continue
    return None


def _pinned_state_readings(root, cwd, tool_input, lexical, physical):
    """The exact list of readings ``_state_readings`` must return for a
    Grep at a placement of the differential — the test's own statement of
    the rule, one pin per placement, the cwd-link and the cwd-empty
    branches included (finding fix-walls-anchor-C2-1, with part (b) of
    fix-walls-glob-r2-C2-1): the bare name; the state directory's path
    relative to the working directory; the typed ``path`` joined with the
    parts below E; the parts below E; and the by-name spawn's walked path
    read against the strip bases — rg's ``getcwd`` real path
    and its ``PWD``-fallback text, with the on-disk spelling of the real
    path beside them, the on-disk names ``getcwd`` answers (finding
    fix-walls-anchor-r2-C1-2) — kept whole wherever any base fails
    to strip, each stripped remainder read with its ``.`` components kept
    beside the drop (finding fix-walls-anchor-r2-C1-1), or, without a
    working directory, both absolute spellings
    whole and every byte offset of each walked text, the typed spelling
    among them; the state directory's parts below the search root read by
    file identity where the resolved text says outside (finding ORCH-28,
    which takes the folded reading of fix-walls-anchor-r2-C1-2 over). The
    drop, the change or the addition of any
    reading on any branch fails the pin."""
    from pathlib import Path

    readings = [(".factory",)]

    def parts_below(outer):
        return _resolved_parts(Path(root) / ".factory", outer)

    relative = parts_below(cwd) if cwd else None
    if relative is not None:
        readings.append(relative)
    typed = tool_input.get("path") if isinstance(tool_input, dict) else None
    if isinstance(typed, str) and typed and not os.path.isabs(typed) and cwd:
        below_typed = parts_below(os.path.realpath(os.path.join(cwd, typed)))
        if below_typed:
            readings.append(_walked_components(typed) + below_typed)
    below = parts_below(physical) if physical else None
    if below:
        readings.append(below)
    if below is not None:
        if not cwd:
            # no working directory: both absolute spellings read whole,
            # and each walked text read stripped at every byte offset,
            # a '.' kept beside the drop (finding
            # fix-walls-anchor-r2-C1-1)
            readings.append(Path(physical).parts + below)
            readings.append(Path(lexical).parts + below)
            walked_texts = [physical, lexical]
            if isinstance(typed, str) and typed and os.path.isabs(typed):
                walked_texts.append(typed)
            for text in walked_texts:
                walked = text + "/" + "/".join(below)
                for offset in range(len(walked)):
                    rest = walked[offset:]
                    if rest.startswith("/"):
                        rest = rest[1:]
                    readings.append(_walked_components(rest))
                    readings.append(_walked_components_kept(rest))
        else:
            # the by-name spawn's walked path against the strip bases —
            # the real path, its on-disk spelling and the cwd text — kept
            # whole where any fails to strip, each stripped remainder read
            # with its '.' kept beside the drop (findings
            # fix-walls-glob-r2-C2-1, fix-walls-anchor-r2-C1-1 and
            # fix-walls-anchor-r2-C1-2)
            candidates = []
            if isinstance(typed, str) and typed:
                if os.path.isabs(typed):
                    candidates.append(typed)
                else:
                    candidates.append(os.path.join(cwd, typed))
            candidates.extend([lexical, physical])
            real = os.path.realpath(cwd)
            on_disk = _on_disk_spelling(real)
            forced = on_disk is None
            strips = [real, cwd]
            if on_disk is not None and on_disk != real:
                strips.insert(1, on_disk)
            for candidate in candidates:
                walked = candidate + "/" + "/".join(below)
                stripped_all = True
                for base in strips:
                    if walked.startswith(base):
                        rest = walked[len(base):]
                        if rest.startswith("/"):
                            rest = rest[1:]
                        readings.append(_walked_components(rest))
                        readings.append(_walked_components_kept(rest))
                    else:
                        stripped_all = False
                if not stripped_all or forced:
                    readings.append(Path(walked).parts)
    unique = []
    for reading in readings:
        if reading not in unique:
            unique.append(reading)
    return unique


#: Globs the rule refuses at every placement of the differential while rg
#: 15.2.0 keeps the excluded directory closed — measured. Two reasons: the
#: whitelist does not open the excluded directory for a glob whose match
#: stops at the state directory's own path — its bare, class, brace, ``*``
#: and ``**``-prefixed names — and it does not open it for a glob that
#: reaches files beneath only through that directory's own spelling. The
#: rule refuses them all the same, fail closed: it never allows a glob its
#: own reading reaches by.
CLOSED_AT_EVERY_PLACEMENT = (
    ".[f]actory", "{.factory,.specs}", "../{.factory,.specs}",
    "factory-project/{.factory,.specs}", "*/.factory", "**/.factory",
    "**/../.factory", "**/factory-project/.factory", ".factory/**",
    "factory-project/.factory/**", "../.factory/**", "[.]*", "?factory",
)

#: Globs the rule refuses while rg prints nothing, at the placements whose
#: walked paths cannot carry the spelling — a two-component spelling of the
#: state directory (a ``*`` or ``..`` middle component) matches no walked
#: file where the walked paths are spelled shallower or deeper, and a
#: prefixed name matches none where the prefix does not hold. The globs
#: naming the project itself are refused beside a link to the project or
#: the climb ``sub/../diff-link``, where the rule reads the real path of
#: the search root — a spelling the tool may give rg (a code reading) and
#: one the observed spawns do not walk: they walk the spelling as typed,
#: which those globs do not name. The ``**``-prefixed form is refused at
#: ``cwd-link`` for the same real-path reading. Measured with ripgrep
#: 15.2.0; each entry names its placements.
CLOSED_AT_PLACEMENTS = (
    # '*/*' and the name-led globs are refused at the dot placements by the
    # dropped reading — the components with the '.' dropped, ('factory-
    # project', '.factory') — while rg, printing no file under the state
    # directory, prints nothing; at 'root-dot' and for the './'-led and
    # '.'-bearing globs at 'dot-mid' the over-refusal is the kept reading's,
    # whose '.' the dropped reading loses (finding fix-walls-anchor-r2-C2-2)
    ("*/*", ("beside", "cwd-empty-climb", "cwd-empty-link", "cwd-empty-root",
             "dot-mid", "dot-slash", "link-beside-abs", "link-beside-rel",
             "parent-abs", "parent-by-..", "root-dot", "self-abs",
             "src-by-..", "sub-climb", "trailing-slashes")),
    ("factory-project/*", ("beside", "parent-abs", "parent-by-..",
                           "link-beside-abs", "link-beside-rel", "sub-climb",
                           "dot-slash", "trailing-slashes", "dot-mid",
                           "cwd-empty-root", "cwd-empty-link", "cwd-empty-climb")),
    ("factory-project/.[f]actory", ("beside", "parent-abs", "parent-by-..",
                                    "link-beside-abs", "link-beside-rel", "sub-climb",
                                    "dot-slash", "trailing-slashes", "dot-mid",
                                    "cwd-empty-root", "cwd-empty-link", "cwd-empty-climb")),
    ("factory-project/**", ("link-beside-abs", "link-beside-rel", "sub-climb",
                            "dot-mid")),
    # '**/../**' is refused at every placement but the cwd-empty climb,
    # where the byte offsets of the walked texts carry '..' and rg, from an
    # ancestor of the typed spelling, prints the holdout line — a true
    # positive, no over-refusal (finding fix-walls-anchor-r2-C1-3)
    ("**/../**", ("root", "src-by-..", "src-abs", "parent-by-..", "parent-abs",
                  "worktree-root", "worktree-parent", "beside", "link-abs",
                  "link-beside-abs", "link-beside-rel", "self-abs",
                  "prefix-sibling", "sub-climb", "dot-slash", "dot-mid",
                  "trailing-slashes", "cwd-link", "root-dot",
                  "cwd-empty-root", "cwd-empty-link")),
    ("**/factory-project/**", ("link-beside-abs", "link-beside-rel", "sub-climb", "cwd-link")),
    # at the placements without a working directory, the walked text is
    # read at every byte offset, so the project's own name may stand as the
    # first component of a reading; rg, spawned from any ancestor of the
    # target's spellings, prints nothing for the name-led globs — fail
    # closed (finding fix-walls-anchor-C2-1)
    # at cwd-link, where the working directory is the link's own spelling,
    # the globs naming the link itself: a glob that stops at the state
    # directory's path, or names the project through the rule's real-path
    # reading, is printed by no walk the placement makes — rg walks
    # '<tmp>/cwdlink/...' and strips nothing from it. At the placements
    # without a working directory the byte offsets of the walked texts
    # name the link and the climb where no spawn's displayed paths carry
    # them ('sub/../cwdlink/...' against a link-led or climb-led glob),
    # and a terminal-directory glob prints no file — fail closed (finding
    # fix-walls-anchor-C2-1)
    ("cwdlink/*", ("cwd-empty-climb", "cwd-empty-link")),
    ("cwdlink/.[f]actory", ("cwd-empty-climb", "cwd-empty-link")),
    ("cwdlink/.factory/**", ("cwd-link", "cwd-empty-climb", "cwd-empty-link")),
    ("cwdlink/{.factory,.specs}", ("cwd-link", "cwd-empty-climb", "cwd-empty-link")),
    ("**/cwdlink/.factory", ("cwd-link", "cwd-empty-climb", "cwd-empty-link")),
    ("sub/../cwdlink/*", ("cwd-empty-climb",)),
    ("sub/../cwdlink/.[f]actory", ("cwd-empty-climb",)),
    ("sub/../cwdlink/.factory/**", ("cwd-empty-climb",)),
    ("sub/../cwdlink/{.factory,.specs}", ("cwd-empty-climb",)),
    ("**/sub/../cwdlink/.factory", ("cwd-empty-climb",)),
    ("**/../cwdlink/.factory", ("cwd-empty-climb",)),
    ("*/../cwdlink/.factory", ("cwd-empty-climb",)),
    ("sub/*/cwdlink/.factory", ("cwd-empty-climb",)),
    ("sub/../*/.factory", ("cwd-empty-climb",)),
    ("*.rs,factory-project/**", ("link-beside-abs", "link-beside-rel", "sub-climb",
                                 "dot-mid")),
    ("factory-project/** *.rs", ("link-beside-abs", "link-beside-rel", "sub-climb",
                                 "dot-mid")),
    # the link's and the climb's own chain: the rule reads the real path of
    # the search root beside the typed spelling, and rg, walking the typed
    # link or the climb, holds none of the chain's deeper globs — the link
    # beside the project is spelled 'diff-link', the project-root link
    # 'self' (each its literal name in these placements)
    ("diff-link/*", ("link-beside-abs", "link-beside-rel", "sub-climb")),
    ("diff-link/.[f]actory", ("link-beside-abs", "link-beside-rel", "sub-climb")),
    ("diff-link/.factory/**", ("link-abs", "link-beside-abs", "link-beside-rel", "sub-climb")),
    ("diff-link/{.factory,.specs}", ("link-abs", "link-beside-abs", "link-beside-rel", "sub-climb")),
    ("**/diff-link/.factory", ("link-abs", "link-beside-abs", "link-beside-rel", "sub-climb")),
    ("self/*", ("self-abs",)),
    ("self/.[f]actory", ("self-abs",)),
    ("self/.factory/**", ("self-abs",)),
    ("self/{.factory,.specs}", ("self-abs",)),
    ("**/self/.factory", ("self-abs",)),
    ("../**", ("parent-by-..", "src-by-..", "worktree-parent")),
    ("../*", ("src-by-..",)),
    ("../.[f]actory", ("src-by-..",)),
    # the kept reading at the dot placements, '.' carried: rg, given the
    # typed spelling with its '.' mid-path, drops a leading './' of the
    # candidate and so matches none of these globs at the walked path
    # (finding fix-walls-anchor-r2-C2-2)
    ("**/./factory-project/.factory", ("dot-mid",)),
    ("*/factory-project/.factory", ("dot-mid",)),
    ("./*/.factory", ("dot-mid",)),
    ("./factory-project/*", ("dot-mid",)),
    ("./factory-project/.[f]actory", ("dot-mid",)),
    ("./factory-project/.factory/**", ("dot-mid",)),
    ("./factory-project/{.factory,.specs}", ("dot-mid",)),
)


@pytest.mark.skipif(
    shutil.which("rg") is None or shutil.which("node") is None,
    reason="rg (ripgrep) or node is not on PATH: the differential needs "
    "both, the hand-picked rows of test_search_verdicts hold the rule "
    "without them",
)
def test_grep_glob_differential_against_rg(tmp_path):
    """T12's differential, generated (the amendment of 2026-11-29; findings
    fix-walls-read-r2-C1-2, fix-walls-glob-C1-1 and fix-walls-glob-r2-C1-3):
    at every placement, the rule refuses exactly the Grep calls for which
    rg — run both ways the tool spawns it — prints a line under
    ``.factory/``. The first assertion is soundness, without exception: a
    generated glob for which rg prints and the rule allows is the failure
    of this round, never a listed exception. Every over-refusal is listed
    by name, in CLOSED_AT_EVERY_PLACEMENT and CLOSED_AT_PLACEMENTS, with
    its reason. A placement measures nothing unless rg prints the holdout
    line for ``*`` there, so each is asserted before the globs are weighed
    against it. The field is split for rg by the tool's own expression run
    through node, not by the production reader, so a defect of the split is
    invisible to no weighing here."""
    project = make(tmp_path, story="S-9.01")
    name = project.name
    worktree = project / ".worktrees" / "S-9.01"
    wallink = tmp_path / "diff-link"
    wallink.symlink_to(project)
    cwdlink = tmp_path / "cwdlink"
    cwdlink.symlink_to(project)
    (project / "self").symlink_to(".")
    (project / "factory").mkdir()
    (tmp_path / "sub").mkdir()
    placements = (
        ("root", str(project), None),
        ("src-by-..", str(project / "src"), ".."),
        ("src-abs", str(project / "src"), str(project)),
        ("parent-by-..", str(project), ".."),
        ("parent-abs", str(project), str(tmp_path)),
        ("worktree-root", str(worktree), str(project)),
        ("worktree-parent", str(worktree), "../.."),
        ("beside", str(tmp_path), name),
        ("link-abs", str(project), str(wallink)),
        # the layouts of the measurements (finding fix-walls-glob-r2-C2-1):
        # the link typed absolute and typed relative, the link to the
        # project root inside it, the sibling whose name is a byte prefix
        # of the project's, the climb spelled sub/../alias, a leading ./,
        # and trailing slashes
        ("link-beside-abs", str(tmp_path), str(wallink)),
        ("link-beside-rel", str(tmp_path), "diff-link"),
        ("self-abs", str(project), str(project / "self")),
        ("prefix-sibling", str(project / "factory"), str(project)),
        ("sub-climb", str(tmp_path), "sub/../diff-link"),
        ("dot-slash", str(tmp_path), "./" + name),
        # the typed absolute spelling carrying a '.': rg given it walks and
        # displays the candidate as typed, the '.' in the path the glob is
        # matched at (finding fix-walls-anchor-r2-C1-1)
        ("dot-mid", str(tmp_path), str(tmp_path) + "/./" + name),
        ("trailing-slashes", str(tmp_path), name + "//"),
        # the project root named by the path: the walked paths carry the
        # '.' the typed target spells, and the './'-led globs generated
        # from them weigh the kept readings (finding
        # fix-walls-anchor-r2-C2-2)
        ("root-dot", str(project), "."),
        # the payload's cwd text spelled through a link to the project,
        # itself: the walked paths begin with the text, and rg's override
        # root — its working directory read by getcwd — does not strip
        # them, so rg matches the walked path whole (finding
        # fix-walls-glob-r2-C2-1)
        ("cwd-link", str(cwdlink), None),
        # the payload without a working directory: the by-name spawn's
        # anchor is unknown, measured from every ancestor directory of
        # each spelling of the target (finding fix-walls-anchor-C2-1)
        ("cwd-empty-root", "", str(project)),
        ("cwd-empty-link", "", str(cwdlink)),
        ("cwd-empty-climb", "", str(tmp_path) + "/sub/../cwdlink"),
    )
    # the closed lists spell the placeholder 'factory-project' where the
    # project's own name goes
    closed_every = {
        glob_field.replace("factory-project", name)
        for glob_field in CLOSED_AT_EVERY_PLACEMENT
    }
    closed_somewhere = {
        (label, glob_field.replace("factory-project", name))
        for glob_field, labels in CLOSED_AT_PLACEMENTS
        for label in labels
    }
    # the globs are generated from each placement's walked paths: the
    # placement's own rg run for '*' prints the paths as they are walked,
    # and the chains between the anchor and the state directory become the
    # spelling globs are built from (finding fix-walls-glob-r2-C1-3)
    splits = dict(zip(["*"], node_glob_field_splits(["*"])))
    place_globs = {}
    fields = {"*"}
    for label, cwd, path_field in placements:
        lines = _rg_spawn_lines("*", cwd, path_field, splits["*"])
        assert lines, (label, cwd, path_field)
        extra_cuts = []
        if not cwd:
            # the sweep's own spellings: every suffix tail of each is a
            # strip one of the sweep's runs performs, so each printed line
            # is cut against the spelling and the ancestor it came from
            # (finding fix-walls-anchor-C2-1)
            for spelling in _swept_spellings(cwd, path_field):
                parts = tuple(
                    part for part in spelling.split("/") if part and part != "."
                )
                extra_cuts.extend(parts[k:] for k in range(len(parts) + 1))
        chains = _walked_chains(lines, cwd, path_field, extra_cuts)
        globs_here = _generated_globs(chains, name) + list(ORDINARY_GLOBS)
        place_globs[label] = globs_here
        fields.update(globs_here)
    unique_fields = sorted(fields)
    splits.update(
        zip(unique_fields, node_glob_field_splits(unique_fields))
    )
    # one pin per placement, the cwd-link and the cwd-empty placements
    # included (finding fix-walls-anchor-C2-1, with part (b) of
    # fix-walls-glob-r2-C2-1): the exact list _state_readings returns for
    # a Grep at the placement, asserted against the test's own statement of
    # the rule — the change, the drop or the addition of any reading on any
    # branch fails here, where the six hand canaries of the earlier round
    # covered neither the cwd-link branch nor the cwd-empty one
    from pathlib import Path

    from vsdd.hooks import reads as hook_reads
    from vsdd.rules import read_walls as read_walls_rule

    pin_root = Path(os.path.realpath(str(project)))
    for label, cwd, path_field in placements:
        pin_input = {"path": path_field} if path_field else {}
        pin_lexical, pin_physical, _pin_rest = hook_reads.search_root(
            "Grep", dict(pin_input), cwd
        )
        pin_args = (pin_root, cwd, pin_input, str(pin_lexical), str(pin_physical))
        assert read_walls_rule._state_readings(
            *pin_args
        ) == _pinned_state_readings(*pin_args), label
    weighed = {}
    for label, cwd, path_field in placements:
        for glob_field in place_globs[label]:
            printed = _rg_spawn_prints(
                glob_field, cwd, path_field, splits[glob_field]
            )
            payload = {"pattern": "attacker", "glob": glob_field}
            if path_field is not None:
                payload["path"] = path_field
            code_, _out, err = fire(
                project,
                {**tool_payload("Grep", payload, agent=None), "cwd": cwd},
            )
            refused = code_ == 10
            weighed[(label, glob_field)] = (refused, printed)
            if refused and not printed:
                # an over-refusal, listed by name with its reason
                assert glob_field in closed_every or (
                    label, glob_field
                ) in closed_somewhere, (label, glob_field, err)
            else:
                assert refused == bool(printed), (label, glob_field, printed, err)
    # the closed lists are checked both ways (finding
    # fix-walls-anchor-C2-2): each listed entry that is generated at its
    # placement must be a real over-refusal there — refused while rg prints
    # nothing — so a stale entry can no longer hide behind the one-way
    # check
    for glob_field, labels in CLOSED_AT_PLACEMENTS:
        for label in labels:
            glob_field_named = glob_field.replace("factory-project", name)
            # each listed entry is generated at its label, so no entry can
            # hide unweighed behind the skip the one-way check had (finding
            # fix-walls-anchor-r2-C1-3)
            assert glob_field_named in place_globs[label], (
                label, glob_field_named,
            )
            refused, printed = weighed[(label, glob_field_named)]
            assert refused and not printed, (label, glob_field_named, printed)
    # CLOSED_AT_EVERY_PLACEMENT is checked both ways as well: each listed
    # glob, at every placement that generates it, a real over-refusal —
    # refused while rg prints nothing (finding fix-walls-anchor-r2-C1-3)
    for glob_field in sorted(closed_every):
        for label, _cwd, _path_field in placements:
            if glob_field not in place_globs[label]:
                continue
            refused, printed = weighed[(label, glob_field)]
            assert refused and not printed, (label, glob_field, printed)
    # the ordinary globs pass from a placement an ordinary session uses: the
    # project root, and a story worktree searching itself
    for cwd_here in (str(project), str(worktree)):
        for glob_field in ORDINARY_GLOBS:
            allowed(
                project,
                dict(
                    tool_payload("Grep", {"pattern": "attacker", "glob": glob_field}, agent=None),
                    cwd=cwd_here,
                ),
            )
    # a project made under a directory named 'src' (finding
    # fix-walls-glob-r2-C1-1): '**/src/**' is in ORDINARY_GLOBS — the rule
    # allows it at the nest project's canonical root, where rg, both ways
    # the tool spawns it, prints nothing under .factory/ — and the project's
    # own name typed from the subdirectory beside the root as the path
    # stays refused
    nest = make(tmp_path / "nest" / "src" / "app", story="S-9.01")
    assert _rg_spawn_prints("*", str(nest), None, splits["*"])
    allowed(
        nest,
        dict(tool_payload("Grep", {"pattern": "attacker", "glob": "**/src/**"}, agent=None), cwd=str(nest)),
    )
    climb = "**/" + nest.name + "/**"
    printed = _rg_spawn_prints(climb, str(nest / "src"), str(nest), splits.get(climb, ["**/" + nest.name + "/**"]))
    code_, _out, err = fire(
        nest,
        {
            **tool_payload(
                "Grep",
                {"pattern": "attacker", "path": str(nest), "glob": climb},
                agent=None,
            ),
            "cwd": str(nest / "src"),
        },
    )
    # the refusal is a true positive: rg, spawned by name from the
    # subdirectory with the absolute target, walks the target's own name
    # and prints the holdout line
    assert code_ == 10, err
    assert printed, (climb, err)
    # the case-variant working directory is weighed by the variant
    # differential's 'cwd-case' placement (finding fix-walls-anchor-r2-C1-2
    # part c): the block that weighed '**/src/**' at it here stood under a
    # pytest.skip that reported this whole differential skipped on a
    # case-sensitive file system after every placement had been weighed


#: Over-refusals of the variant placements, read like
#: CLOSED_AT_PLACEMENTS: the rule refuses while rg 15.2.0, spawned both
#: ways, prints nothing under ``.factory/``. The walked paths of a
#: variant spelling carry the components the glob names and the readings
#: of the spelling's own walk do not (findings ORCH-28,
#: fix-walls-anchor-r2-C2-1 and fix-walls-anchor-r2-C1-2); the case fold
#: of finding WR-walls-read-12 matches the walked spelling whole where
#: rg's globset reads the case as written (**/SRC/**, **/Src/**); the
#: form fold of finding fix-walls-identity-C1-1 matches the NFC glob at
#: the café the typed spelling carries in the other Unicode form
#: (**/café/** at the NFD placements, and the café families of
#: cwd-nfd-above). Fail closed, measured.
VARIANT_CLOSED_AT_PLACEMENTS = (
    ("**/../**", ("cwd-case", "cwd-data", "cwd-nfd", "cwd-nfd-above", "cwd-own-case", "parent-case", "parent-data", "parent-nfd",)),
    ("**/../.factory", ("cwd-case", "cwd-data", "cwd-nfd", "cwd-nfd-above", "cwd-own-case", "parent-case", "parent-data", "parent-nfd",)),
    ("**/.factory", ("cwd-case", "cwd-data", "cwd-nfd", "cwd-nfd-above", "cwd-own-case", "parent-case", "parent-data", "parent-nfd",)),
    ("**/SRC/**", ("cwd-case", "cwd-data", "cwd-nfd", "cwd-nfd-above", "cwd-own-case", "parent-data", "parent-nfd",)),
    ("**/SRC/café/app/factory-project/.factory", ("parent-case",)),
    ("**/Src/**", ("cwd-case", "cwd-nfd-above", "parent-case",)),
    ("**/app/**", ("cwd-nfd-above",)),
    ("**/app/factory-project/.factory", ("cwd-nfd-above", "parent-case", "parent-nfd",)),
    ("**/café/app/factory-project/.factory", ("parent-nfd",)),
    ("**/café/**", ("cwd-nfd", "cwd-nfd-above", "parent-nfd",)),
    ("**/café/app/**", ("cwd-nfd-above",)),
    ("**/café/app/factory-project/**", ("cwd-nfd-above",)),
    ("**/café/app/factory-project/.factory", ("cwd-nfd-above", "parent-case",)),
    ("**/factory-project/**", ("cwd-own-case",)),
    ("**/factory-project/.factory", ("cwd-case", "cwd-data", "cwd-nfd", "cwd-nfd-above", "cwd-own-case", "parent-case", "parent-data", "parent-nfd",)),
    ("**/src/**", ("cwd-data", "cwd-nfd", "cwd-nfd-above", "cwd-own-case", "parent-case", "parent-data", "parent-nfd",)),
    ("*/*", ("cwd-nfd-above", "parent-case", "parent-data", "parent-nfd",)),
    ("*/.factory", ("cwd-case", "cwd-data", "cwd-nfd", "cwd-nfd-above", "cwd-own-case", "parent-case", "parent-data", "parent-nfd",)),
    ("*/app/factory-project/.factory", ("cwd-nfd-above", "parent-nfd",)),
    ("*/café/app/factory-project/.factory", ("parent-case",)),
    ("../.factory/**", ("cwd-case", "cwd-data", "cwd-nfd", "cwd-nfd-above", "cwd-own-case", "parent-case", "parent-data", "parent-nfd",)),
    ("../{.factory,.specs}", ("cwd-case", "cwd-data", "cwd-nfd", "cwd-nfd-above", "cwd-own-case", "parent-case", "parent-data", "parent-nfd",)),
    (".[f]actory", ("cwd-case", "cwd-data", "cwd-nfd", "cwd-nfd-above", "cwd-own-case", "parent-case", "parent-data", "parent-nfd",)),
    (".factory/**", ("cwd-case", "cwd-data", "cwd-nfd", "cwd-nfd-above", "cwd-own-case", "parent-case", "parent-data", "parent-nfd",)),
    ("?factory", ("cwd-case", "cwd-data", "cwd-nfd", "cwd-nfd-above", "cwd-own-case", "parent-case", "parent-data", "parent-nfd",)),
    ("SRC/*/app/factory-project/.factory", ("parent-case",)),
    ("SRC/café/*/factory-project/.factory", ("parent-case",)),
    ("SRC/café/app/*/.factory", ("parent-case",)),
    ("SRC/café/app/factory-project/.factory/**", ("parent-case",)),
    ("SRC/café/app/factory-project/{.factory,.specs}", ("parent-case",)),
    ("[.]*", ("cwd-case", "cwd-data", "cwd-nfd", "cwd-nfd-above", "cwd-own-case", "parent-case", "parent-data", "parent-nfd",)),
    ("café/*/factory-project/.factory", ("parent-nfd",)),
    ("café/app/*/.factory", ("parent-nfd",)),
    ("café/app/factory-project/.factory/**", ("parent-nfd",)),
    ("café/app/factory-project/{.factory,.specs}", ("parent-nfd",)),
    ("café/*/factory-project/.factory", ("cwd-nfd-above",)),
    ("café/app/*/.factory", ("cwd-nfd-above",)),
    ("café/app/factory-project/.factory/**", ("cwd-nfd-above",)),
    ("café/app/factory-project/{.factory,.specs}", ("cwd-nfd-above",)),
    ("factory-project/*", ("cwd-nfd-above", "parent-case", "parent-data", "parent-nfd",)),
    ("factory-project/.[f]actory", ("cwd-nfd-above", "parent-case", "parent-data", "parent-nfd",)),
    ("factory-project/.factory/**", ("cwd-case", "cwd-data", "cwd-nfd", "cwd-nfd-above", "cwd-own-case", "parent-case", "parent-data", "parent-nfd",)),
    ("factory-project/{.factory,.specs}", ("cwd-case", "cwd-data", "cwd-nfd", "cwd-nfd-above", "cwd-own-case", "parent-case", "parent-data", "parent-nfd",)),
    ("{.factory,.specs}", ("cwd-case", "cwd-data", "cwd-nfd", "cwd-nfd-above", "cwd-own-case", "parent-case", "parent-data", "parent-nfd",)),
)


def _closed_rows_hold(place_globs, weighed, project_name):
    """The closed list of the variant differential checked both ways, as in
    the main differential: each listed row is read only at a placement that
    was weighed — a label the machine's conditions did not meet is passed
    over, its name standing in the skip already — and every row of a
    weighed label is checked as before (finding ORCH-176)."""
    for glob_field, labels in VARIANT_CLOSED_AT_PLACEMENTS:
        for label in labels:
            if label not in place_globs:
                continue
            glob_field_named = glob_field.replace("factory-project", project_name)
            assert glob_field_named in place_globs[label], (label, glob_field_named)
            refused, printed = weighed[(label, glob_field_named)]
            assert refused and not printed, (label, glob_field_named, printed)


@pytest.mark.skipif(
    shutil.which("rg") is None or shutil.which("node") is None,
    reason="rg (ripgrep) or node is not on PATH: the differential needs "
    "both, the hand-picked rows of test_search_verdicts hold the rule "
    "without them",
)
def test_differential_on_variant_spellings(tmp_path):
    """The differential over the variant spellings (findings ORCH-28,
    fix-walls-anchor-r2-C2-1 and fix-walls-anchor-r2-C1-2): a search root
    above the project in the other case, through the Data volume, typed in
    the other Unicode form, and the working directory through the Data
    volume, in the other case, typed NFD, and the project's own name in the
    other case, with the NFD working directory also given a path above the
    project (finding fix-walls-identity-C1-1), each a placement generated
    and weighed both ways like the placements of
    test_grep_glob_differential_against_rg, with its pin. A placement the
    machine's conditions do not meet is named in the skip, and the skip
    names only what this test did not weigh."""
    project = make(tmp_path / "caps" / "Src" / "café" / "app", story="S-9.01")
    above = project.parent
    from vsdd.hooks import paths as hook_paths

    case_above = os.path.join(str(above.parent.parent.parent), "SRC", "café", "app")
    case_cwd = os.path.join(str(above.parent.parent.parent), "src", "café", "app", "factory-project")
    own_case_cwd = os.path.join(str(project.parent), "Factory-Project")
    data_above = "/System/Volumes/Data" + str(above)
    data_root = "/System/Volumes/Data" + str(project)
    nfd_above = unicodedata.normalize("NFD", str(above))
    nfd_root = unicodedata.normalize("NFD", str(project))
    folds = hook_paths._folds(project)
    placements = []
    unweighed = []
    if folds and os.path.isdir(case_above):
        placements.append(("parent-case", str(project), case_above))
    else:
        unweighed.append("parent-case")
    if os.path.isdir(data_above) and os.path.samefile(data_above, above):
        placements.append(("parent-data", str(project), data_above))
    else:
        unweighed.append("parent-data")
    if nfd_above != str(above) and os.path.isdir(nfd_above) and os.path.samefile(nfd_above, above):
        placements.append(("parent-nfd", str(project), nfd_above))
    else:
        unweighed.append("parent-nfd")
    if os.path.isdir(data_root) and os.path.samefile(data_root, project):
        placements.append(("cwd-data", data_root, None))
    else:
        unweighed.append("cwd-data")
    if folds and os.path.isdir(case_cwd):
        placements.append(("cwd-case", case_cwd, None))
    else:
        unweighed.append("cwd-case")
    # the working directory typed in the other Unicode form, and the
    # project's own name in the other case (finding ORCH-28); the latter is
    # the over-refusal family "**/factory-project/**" sits in
    if nfd_root != str(project) and os.path.isdir(nfd_root) and os.path.samefile(nfd_root, project):
        placements.append(("cwd-nfd", nfd_root, None))
    else:
        unweighed.append("cwd-nfd")
    if folds and os.path.isdir(own_case_cwd) and os.path.samefile(own_case_cwd, project):
        placements.append(("cwd-own-case", own_case_cwd, None))
    else:
        unweighed.append("cwd-own-case")
    # the working directory typed NFD with the path a directory above the
    # project: the tail's NFD café read against the NFC glob (finding
    # fix-walls-identity-C1-1)
    if nfd_root != str(project) and os.path.isdir(nfd_root) and os.path.samefile(nfd_root, project):
        placements.append(("cwd-nfd-above", nfd_root, str(above)))
    else:
        unweighed.append("cwd-nfd-above")
    # no placement weighed at all: the skip comes before the weighing
    # loops, so nothing is asserted of an empty set (finding ORCH-176)
    if not placements:
        pytest.skip(
            "this machine does not meet the conditions of, so not weighed: "
            + ", ".join(unweighed)
        )
    closed_somewhere = {
        (label, glob_field.replace("factory-project", project.name))
        for glob_field, labels in VARIANT_CLOSED_AT_PLACEMENTS
        for label in labels
    }
    splits = dict(zip(["*"], node_glob_field_splits(["*"])))
    place_globs = {}
    fields = {"*"}
    for label, cwd, path_field in placements:
        lines = _rg_spawn_lines("*", cwd, path_field, splits["*"])
        assert lines, (label, cwd, path_field)
        chains = _walked_chains(lines, cwd, path_field, ())
        globs_here = _generated_globs(chains, project.name) + list(ORDINARY_GLOBS)
        # the measurement table's nine globs weighed at every variant
        # placement (finding ORCH-28)
        globs_here += list(TABLE_GLOBS)
        place_globs[label] = list(dict.fromkeys(globs_here))
        fields.update(globs_here)
    unique_fields = sorted(fields)
    splits.update(zip(unique_fields, node_glob_field_splits(unique_fields)))
    # one pin per placement, as in the main differential
    from pathlib import Path

    from vsdd.hooks import reads as hook_reads
    from vsdd.rules import read_walls as read_walls_rule

    pin_root = Path(os.path.realpath(str(project)))
    for label, cwd, path_field in placements:
        pin_input = {"path": path_field} if path_field else {}
        pin_lexical, pin_physical, _pin_rest = hook_reads.search_root(
            "Grep", dict(pin_input), cwd
        )
        pin_args = (pin_root, cwd, pin_input, str(pin_lexical), str(pin_physical))
        assert read_walls_rule._state_readings(
            *pin_args
        ) == _pinned_state_readings(*pin_args), label
    weighed = {}
    for label, cwd, path_field in placements:
        for glob_field in place_globs[label]:
            printed = _rg_spawn_prints(glob_field, cwd, path_field, splits[glob_field])
            payload = {"pattern": "attacker", "glob": glob_field}
            if path_field is not None:
                payload["path"] = path_field
            code_, _out, err = fire(
                project,
                {**tool_payload("Grep", payload, agent=None), "cwd": cwd},
            )
            refused = code_ == 10
            weighed[(label, glob_field)] = (refused, printed)
            if refused and not printed:
                assert (label, glob_field) in closed_somewhere, (label, glob_field, err)
            else:
                assert refused == bool(printed), (label, glob_field, printed, err)
    # the closed list is checked both ways, at the placements that were
    # weighed (finding ORCH-176)
    _closed_rows_hold(place_globs, weighed, project.name)
    if unweighed:
        pytest.skip(
            "this machine does not meet the conditions of, so not weighed: "
            + ", ".join(unweighed)
        )


def test_search_roots_in_variant_spellings(tmp_path):
    """Family A of ORCH-28, with fix-walls-anchor-r2-C2-1: a search root
    above the project spelled the way the resolver does not spell it — the
    other case, through the Data volume, the other Unicode form, the
    ``/.vol`` spelling — is above the denied classes by identity, so the
    Grep glob branch refuses with the exclusion overridden and the Glob
    branch of item 75 refuses with the listing, where the resolved text
    read the search root above no denied class. Rows for the main session
    under the wall switch and for the implementer; each spelling weighed
    only where it names the directory."""
    project = make(tmp_path / "caps" / "Src" / "café" / "app", story="S-9.01", wall=True)
    above = project.parent
    from vsdd.hooks import paths as hook_paths

    stat = os.stat(above)
    case = os.path.join(str(above.parent.parent.parent), "SRC", "café", "app")
    data = "/System/Volumes/Data" + str(above)
    nfd = unicodedata.normalize("NFD", str(above))
    vol = f"/.vol/{stat.st_dev}/{stat.st_ino}"
    spellings = (
        ("case", case, hook_paths._folds(project) and os.path.isdir(case)),
        ("data", data, os.path.isdir(data) and os.path.samefile(data, above)),
        ("nfd", nfd, nfd != str(above) and os.path.isdir(nfd) and os.path.samefile(nfd, above)),
        ("vol", vol, os.path.exists(vol)),
    )
    weighed = []
    for label, spelled, stands in spellings:
        if not stands:
            continue
        weighed.append(label)
        for agent in (None, IMPLEMENTER):
            err = blocks(
                project,
                tool_payload("Grep", {"pattern": "attacker", "path": spelled, "glob": "*"}, agent=agent),
                "ancestor_search",
            )
            assert "a Grep glob overrides the exclusion" in err, (label, err)
            err = blocks(
                project,
                tool_payload(
                    "Grep", {"pattern": "attacker", "path": spelled, "glob": "**/factory-project/**"}, agent=agent
                ),
                "ancestor_search",
            )
            assert "a Grep glob overrides the exclusion" in err, (label, err)
            err = blocks(
                project,
                tool_payload("Glob", {"pattern": "**/*.md", "path": spelled}, agent=agent),
                "ancestor_search",
            )
            assert "a glob from above the state directory lists its files" in err, (label, err)
            if label == "vol":
                continue
            # the working directory is the spelled search root itself
            # (finding fix-walls-anchor-r2-C2-1 part 3): the state directory
            # still lies below it by identity, so the same two globs refuse
            err = blocks(
                project,
                tool_payload(
                    "Grep", {"pattern": "attacker", "path": spelled, "glob": "*"},
                    agent=agent, cwd=spelled,
                ),
                "ancestor_search",
            )
            assert "a Grep glob overrides the exclusion" in err, (label, err)
            err = blocks(
                project,
                tool_payload(
                    "Grep",
                    {"pattern": "attacker", "path": spelled, "glob": "**/factory-project/**"},
                    agent=agent, cwd=spelled,
                ),
                "ancestor_search",
            )
            assert "a Grep glob overrides the exclusion" in err, (label, err)
    if not weighed:
        pytest.skip(
            "no variant spelling of the search root names the directory on "
            "this machine"
        )


def test_working_directory_through_data_volume(tmp_path):
    """Family B of ORCH-28: the working directory spelled through the macOS
    Data volume, no path — rg's ``getcwd`` answers the on-disk path, so the
    walked path of the by-name spawn is matched whole and a glob naming a
    component of the working directory's path reaches the state directory
    (rg, spawned by name with the absolute target, prints the holdout
    line). Weighed for the implementer, with the hook's project root
    spelled on disk and spelled through the Data volume, where the Data
    spelling of the project exists and names the same file."""
    project = make(tmp_path / "caps" / "Src" / "café" / "app", story="S-9.01", wall=True)
    data_root = "/System/Volumes/Data" + str(project)
    if not (os.path.isdir(data_root) and os.path.samefile(data_root, project)):
        pytest.skip("no Data-volume spelling of the project on this machine")
    err = blocks(
        project,
        tool_payload("Grep", {"pattern": "attacker", "glob": "**/app/**"}, cwd=data_root),
        "ancestor_search",
    )
    assert "a Grep glob overrides the exclusion" in err, err
    err = blocks(
        project,
        tool_payload("Grep", {"pattern": "attacker", "glob": "**/app/**"}, cwd=data_root),
        "ancestor_search",
        env_extra={"VSDD_FACTORY_ROOT": data_root},
    )
    assert "a Grep glob overrides the exclusion" in err, err


def test_unicode_form_hand_rows(tmp_path):
    """The working directory typed in the other Unicode form (finding
    fix-walls-identity-C1-1): the tail below a search root above the project
    spells the café as the typed root carries it, rg walks and displays the
    form the disk carries, and the NFC glob is refused for the main session
    and the implementer through the form fold — the twelve rows of the
    finding's probe: three globs with the path above the café, three with
    the path above Src, each for the main session and the implementer.
    Skipped where the NFD spelling names nothing. Break: the form fold out
    of ``_gitignore_match``, and the rows exit 0."""
    project = make(tmp_path / "caps" / "Src" / "café" / "app")
    nfd_root = unicodedata.normalize("NFD", str(project))
    if nfd_root == str(project) or not (
        os.path.isdir(nfd_root) and os.path.samefile(nfd_root, project)
    ):
        pytest.skip("the NFD spelling of the project names nothing on this machine")
    above_cafe = str(project.parents[2])
    above_src = str(project.parents[3])
    globs_at_cafe = (
        "café/**",
        "**/café/**",
        f"café/app/{project.name}/**",
    )
    globs_at_src = (
        "**/café/**",
        "Src/café/**",
        "Src/café/app/" + project.name + "/**",
    )
    for agent in (None, IMPLEMENTER):
        for glob_field, target in [(g, above_cafe) for g in globs_at_cafe] + [
            (g, above_src) for g in globs_at_src
        ]:
            err = blocks(
                project,
                dict(
                    tool_payload("Grep", {"pattern": "attacker", "path": target, "glob": glob_field}, agent=agent),
                    cwd=nfd_root,
                ),
                "ancestor_search",
            )
            assert "a Grep glob overrides the exclusion" in err, (glob_field, err)


def test_product_ancestry_reads_spelled_worktrees(tmp_path):
    """D5's worktree measure (findings fix-walls-identity-C1-2 and
    fix-walls-identity-C1-3): the containing-worktree lookup is given the
    search root at the project root's own spelling first — the lookup reads
    by text, so a worktree root spelled in a variant of the root's spelling
    was read as no worktree and the call was allowed where the resolved
    text refuses — and a search of ``.worktrees`` itself, contained by no
    worktree, judges the worktree roots it spans beside the project root,
    while the implementer, who denies no product class, stays allowed. Each
    row skipped by its own measured condition. Breaks, and the rows each
    fails: the located step AND the member dig both out of
    ``_product_ancestry``, and the spelled-worktree rows and the
    ``_integration`` rows exit 0 (either alone is covered by the other, so
    the break is both out); the unlistable listing answered 'no worktrees',
    and the two mode rows exit 0; the identity step out of the lookup, and
    the case and NFD rows of the story worktree exit 0 (the on-disk row
    stays refused by the class reading)."""
    project = make(tmp_path / "caps" / "Src" / "café" / "app", story="S-9.01")
    worktree = project / ".worktrees" / "S-9.01"
    (worktree / "src").mkdir(parents=True, exist_ok=True)
    (worktree / "src" / "lib.rs").write_text("x\n", encoding="utf-8")
    case = os.path.join(str(project.parent), "Factory-Project", ".worktrees", "S-9.01")
    data = "/System/Volumes/Data" + str(worktree)
    nfd = unicodedata.normalize("NFD", str(worktree))
    from vsdd.hooks import paths as hook_paths

    spellings = (
        ("case", case, hook_paths._folds(project) and os.path.isdir(case)
         and os.path.samefile(case, worktree)),
        ("data", data, os.path.isdir(data) and os.path.samefile(data, worktree)),
        ("nfd", nfd, nfd != str(worktree) and os.path.isdir(nfd)
         and os.path.samefile(nfd, worktree)),
    )
    weighed = []
    for label, spelled, stands in spellings:
        if not stands:
            continue
        weighed.append(label)
        code_, _out, err = fire(
            project,
            tool_payload("Grep", {"pattern": "attacker", "path": spelled}, agent=HOLDOUT_EVALUATOR),
        )
        assert code_ == 10, (label, err)
        # the case and NFD spellings refuse in the product branch; the Data
        # spelling is refused before it, at the class judgment of the raw
        # spelling (the runner re-roots a spelling whose ancestor is the
        # root only where its text reads below the root)
        if not spelled.startswith("/System/Volumes/Data"):
            assert "ancestor_search" in err, (label, err)
            assert "the search reaches a product class the row denies" in err, (label, err)
    if not weighed:
        pytest.skip("no variant spelling of the worktree root names it on this machine")
    # .worktrees itself: in no worktree, and above every worktree's product
    # classes (finding fix-walls-identity-C1-3)
    holder = str(project / ".worktrees")
    err = blocks(
        project,
        tool_payload("Grep", {"pattern": "attacker", "path": holder}, agent=HOLDOUT_EVALUATOR),
        "ancestor_search",
    )
    assert "the search reaches a product class the row denies" in err, err
    data_holder = "/System/Volumes/Data" + holder
    if os.path.isdir(data_holder) and os.path.samefile(data_holder, project / ".worktrees"):
        code_, _out, err = fire(
            project,
            tool_payload("Grep", {"pattern": "attacker", "path": data_holder}, agent=HOLDOUT_EVALUATOR),
        )
        assert code_ == 10, err
    allowed(
        project,
        tool_payload("Grep", {"pattern": "attacker", "path": holder}, agent=IMPLEMENTER),
    )
    # an _integration member with a .git pointer of its own, its product
    # tree inside (finding fix-walls-identity-C2-1): the located step finds
    # the containing worktree, and the member dig spans the holder's
    # members beside it, so the holdout-evaluator is refused at the member
    # at every spelling the root's case and Unicode forms give it
    member = project / ".worktrees" / "_integration" / "repo"
    (member / "src").mkdir(parents=True, exist_ok=True)
    (member / "src" / "lib.rs").write_text("x\n", encoding="utf-8")
    pointer_dir = project / ".git" / "worktrees" / "integration-member"
    pointer_dir.mkdir(parents=True, exist_ok=True)
    (member / ".git").write_text(f"gitdir: {pointer_dir}\n", encoding="utf-8")
    (pointer_dir / "HEAD").write_text("0" * 40 + "\n", encoding="utf-8")
    member_case = os.path.join(
        str(project.parent), "Factory-Project", ".worktrees", "_integration", "repo"
    )
    member_nfd = unicodedata.normalize("NFD", str(member))
    member_spellings = (
        ("on-disk", str(member), True),
        ("case", member_case, hook_paths._folds(project) and os.path.isdir(member_case)
         and os.path.samefile(member_case, member)),
        ("nfd", member_nfd, member_nfd != str(member) and os.path.isdir(member_nfd)
         and os.path.samefile(member_nfd, member)),
    )
    for label, spelled, stands in member_spellings:
        if not stands:
            continue
        err = blocks(
            project,
            tool_payload("Grep", {"pattern": "attacker", "path": spelled}, agent=HOLDOUT_EVALUATOR),
            "ancestor_search",
        )
        assert "the search reaches a product class the row denies" in err, (label, err)
    # an unlistable listing refuses, fail closed (finding
    # fix-walls-identity-C1-3, its rows pinned by finding
    # fix-walls-identity-C2-1): .worktrees itself, then an _integration
    # holder, each restored before the next row. The target is a classless
    # directory at the root, whose only refusal is the listing's: the state
    # half answers it no verdict.
    plain = project / "misc"
    plain.mkdir(exist_ok=True)
    for unlistable in (project / ".worktrees", project / ".worktrees" / "_integration"):
        before = unlistable.stat().st_mode & 0o777
        try:
            unlistable.chmod(0o311)
            if not _listing_fails(unlistable):
                continue  # the mode cannot make the listing fail here
            err = blocks(
                project,
                tool_payload(
                    "Grep", {"pattern": "attacker", "path": str(plain)},
                    agent=HOLDOUT_EVALUATOR),
                "ancestor_search",
            )
            assert "the search reaches a product class the row denies" in err, err
        finally:
            unlistable.chmod(before)


def _listing_fails(directory) -> bool:
    """Whether an ``os.listdir`` of ``directory`` raises, the mode row's own
    measured condition."""
    try:
        os.listdir(directory)
    except OSError:
        return True
    return False


def test_resolved_parts_text_and_identity(tmp_path, monkeypatch):
    """The unit behaviour of ``_resolved_parts`` (finding ORCH-28): the
    text answers as it did — below by text, outside by both, an inner that
    does not exist below an outer that does, an outer that does not exist
    — and identity answers where the text says outside but the file system
    calls the two the same directory, for every spelling the resolver does
    not unify. An ancestor whose stat raises is skipped and the walk goes
    on upward (finding fix-walls-rule-C1-2; break: the walk aborted with
    ``None``, and the identity row fails)."""
    from vsdd.rules import read_walls

    outer = tmp_path / "Src" / "app"
    inner = outer / "factory-project"
    inner.mkdir(parents=True)
    stranger = tmp_path / "caps"
    stranger.mkdir()
    # below by text
    assert read_walls._resolved_parts(inner, outer) == ("factory-project",)
    # outside by both: no reading makes a sibling lie below its neighbour
    assert read_walls._resolved_parts(stranger, outer) is None
    # an inner that does not exist below an outer that does: the text
    # answers with the missing leaf spelled
    assert read_walls._resolved_parts(outer / "missing", outer) == ("missing",)
    # an outer that does not exist: None by text and by identity
    assert read_walls._resolved_parts(inner, stranger / "nowhere") is None
    # an ancestor whose stat raises is skipped, the walk going on upward:
    # the walk's first same-file candidate — the resolved inner itself —
    # answers OSError, and the parts below the next same-file ancestor (the
    # outer) are read all the same, wherever the identity walk runs at all
    # (the variant spellings below, whose text does not unify)
    real_samefile = os.path.samefile
    resolved_inner = os.path.realpath(str(inner))
    touched = []

    def raising_samefile(one, two):
        touched.append(one)
        if str(one) == resolved_inner:
            raise OSError("the walk's first ancestor cannot be stat'ed")
        return real_samefile(one, two)

    monkeypatch.setattr(os.path, "samefile", raising_samefile)
    # identity, for every spelling of the outer that names the same
    # directory: the parts of the resolved inner below it
    stat = os.stat(outer)
    spellings = (
        ("case", os.path.join(str(tmp_path), "SRC", "app"),
         os.path.isdir(os.path.join(str(tmp_path), "SRC", "app"))),
        ("data", "/System/Volumes/Data" + str(outer),
         os.path.isdir("/System/Volumes/Data" + str(outer))),
        ("nfd", unicodedata.normalize("NFD", str(outer)),
         unicodedata.normalize("NFD", str(outer)) != str(outer)
         and os.path.isdir(unicodedata.normalize("NFD", str(outer)))),
        ("vol", f"/.vol/{stat.st_dev}/{stat.st_ino}",
         os.path.exists(f"/.vol/{stat.st_dev}/{stat.st_ino}")),
    )
    weighed = []
    for label, spelled, stands in spellings:
        if not stands:
            continue
        weighed.append(label)
        assert read_walls._resolved_parts(inner, spelled) == ("factory-project",), label
        # the state-directory side: an inner at the on-disk spelling below
        # an outer spelled in the variant names the tail
        assert read_walls._resolved_parts(inner / ".factory", spelled) == (
            "factory-project", ".factory",
        ), label
    if not weighed:
        pytest.skip("no variant spelling names the directory on this machine")
    assert touched, "the identity walk ran at least one ancestor"


def test_on_disk_spelling_asks_the_platform(monkeypatch, tmp_path):
    """Where the platform answers the on-disk path for an open descriptor,
    the walk lists no directory: ``F_GETPATH`` answers in one call
    (finding fix-walls-anchor-r2-C2-3). Skipped where the platform has no
    ``F_GETPATH``. Break: the walk run where the platform answers, and the
    counted listings rise."""
    import fcntl

    from vsdd.rules import read_walls

    if not hasattr(fcntl, "F_GETPATH"):
        pytest.skip("the platform answers no path for an open descriptor")
    real = os.path.realpath(str(tmp_path))
    assert read_walls._on_disk_spelling(real) is not None
    counted = []
    listing = os.scandir

    def counting(path):
        counted.append(path)
        return listing(path)

    monkeypatch.setattr(os, "scandir", counting)
    assert read_walls._on_disk_spelling(real) == real
    assert counted == [], counted


def test_on_disk_spelling_fallback_walk(monkeypatch, tmp_path):
    """The fallback walk of ``_on_disk_spelling`` (finding
    fix-walls-anchor-r2-C2-3): with ``F_GETPATH`` taken away, the walk still
    spells the case-variant working directory as the disk does, and the T12
    row at the variant cwd — the glob ``**/src/**`` of the ordinary set —
    stays refused for the main session and the implementer. Skipped where
    the file system folds no case. Break: the walk's ``samefile`` matching
    removed, and the spelling comes back as the typed text and the rows
    exit 0."""
    import fcntl

    from vsdd.hooks import paths as hook_paths
    from vsdd.rules import read_walls

    project = make(tmp_path / "caps" / "Src" / "app", story="S-9.01")
    if not hook_paths._folds(project):
        pytest.skip("the file system folds no case: the walk has no variant to spell")
    variant = os.path.join(str(tmp_path), "caps", "src", "app", "factory-project")
    assert os.path.isdir(variant)
    monkeypatch.delattr(fcntl, "F_GETPATH", raising=False)
    spelled = read_walls._on_disk_spelling(os.path.realpath(variant))
    assert spelled == str(project), (spelled, str(project))
    for agent in (None, IMPLEMENTER):
        err = blocks(
            project,
            dict(
                tool_payload("Grep", {"pattern": "attacker", "glob": "**/src/**"}, agent=agent),
                cwd=variant,
            ),
            "ancestor_search",
        )
        assert "a Grep glob overrides the exclusion" in err, err


def test_walked_path_kept_whole_when_spelling_unreadable(tmp_path):
    """The fail-closed branch of the on-disk strip base (finding
    fix-walls-anchor-r2-C1-2 part a): where neither the platform's answer
    nor the walk can read the on-disk spelling of the working directory,
    the walked path is kept whole, and a glob naming a component of the
    working directory's trunk refuses. The working directory and its
    parent lose their read bit, traversal kept, the modes restored in a
    ``finally``; skipped when the process is root, whom the modes do not
    bind. Break: the kept-whole reading removed, and the row is allowed."""
    project = make(tmp_path / "sealed" / "Src", story="S-9.01", wall=True)
    if os.geteuid() == 0:
        pytest.skip("the process is root: a mode binds it not")
    holder = project.parent
    sealed = holder.parent
    try:
        os.chmod(holder, 0o111)
        os.chmod(sealed, 0o111)
        err = blocks(
            project,
            tool_payload("Grep", {"pattern": "attacker", "glob": "**/sealed/**"}, cwd=str(holder)),
            "ancestor_search",
        )
        assert "a Grep glob overrides the exclusion" in err, err
    finally:
        os.chmod(holder, 0o755)
        os.chmod(sealed, 0o755)


def test_confinement_multi_piece_guard(tmp_path):
    """The one-piece guard of the confinement (finding
    fix-walls-glob-r2-C1-4): a field of several pieces confines nothing.
    Through ``_search_tool`` the guard is unreachable —
    :func:`reads.glob_stem_path` gives a multi-piece field no stem, and the
    confinement is tried only when a stem was read — so the direct call
    pins it (break: the guard dropped answers ``True`` for a first piece
    that holds ``/``, the field ``docs/**/*.md,*.rs``)."""
    from types import SimpleNamespace

    from vsdd.rules.read_walls import _confined_to_stem

    cwd = str(tmp_path)
    stem = str(tmp_path / "docs")
    # the field the finding names: '*.rs,docs/**/*.md', a non-empty stem
    first = SimpleNamespace(tool_input={"glob": "*.rs,docs/**/*.md"}, cwd=cwd)
    assert _confined_to_stem(first, cwd, cwd, stem, stem) is False
    # the same field with the '/'-holding piece first: without the guard
    # the call falls through the piece checks and answers True
    second = SimpleNamespace(tool_input={"glob": "docs/**/*.md,*.rs"}, cwd=cwd)
    assert _confined_to_stem(second, cwd, cwd, stem, stem) is False


def test_main_wall_switch(tmp_path):
    """T13: W10, and `true`, absent, an invalid file keeping the block (break:
    the row read beside ``ctx.row``)."""
    off = make(tmp_path, wall=False)
    allowed(off, tool_payload("Read", {"file_path": str(off / ".factory" / "holdout" / "HS-001.md")}, agent=None))
    on = make(tmp_path / "on", wall=True)
    blocks(on, tool_payload("Read", {"file_path": str(on / ".factory" / "holdout" / "HS-001.md")}, agent=None), "class_denied")
    absent = make(tmp_path / "absent", wall=None)
    blocks(absent, tool_payload("Read", {"file_path": str(absent / ".factory" / "holdout" / "HS-001.md")}, agent=None), "class_denied")
    invalid = make(tmp_path / "invalid", wall=None)
    (invalid / ".factory" / "factory.toml").write_text("schema = 1\n[paths\nbroken\n", encoding="utf-8")
    blocks(invalid, tool_payload("Read", {"file_path": str(invalid / ".factory" / "holdout" / "HS-001.md")}, agent=None), "class_denied")


def test_stray_state_read(tmp_path):
    """T14: X7 for Read, Grep and Glob (break: check 5 skipped for Grep)."""
    project = make(tmp_path, story="S-9.01")
    worktree = project / ".worktrees" / "S-9.01"
    stray = worktree / ".factory" / "stories" / "x.md"
    blocks(project, tool_payload("Read", {"file_path": str(stray)}, agent=None, cwd=str(worktree)), "stray_state_path")
    blocks(project, tool_payload("Grep", {"pattern": "x", "path": str(stray)}, agent=None, cwd=str(worktree)), "stray_state_path")
    blocks(project, tool_payload("Glob", {"pattern": "stories/x.md", "path": str(worktree / ".factory")}, agent=None, cwd=str(worktree)), "stray_state_path")


def test_bash_tokens(tmp_path):
    """T15: X3 in each shell form; `ls .factory/holdout` too; all pass for
    the product-owner. The absolute paths are quoted into the shell text, so
    a temporary directory with a space in its name spells one word (finding
    WR-walls-read-5)."""
    project = make(tmp_path)
    scenario = str(project / ".factory" / "holdout" / "HS-001.md")
    quoted = shlex.quote(scenario)
    # the -c argument is composed as python source (the path a python string
    # literal, %r) and then quoted as one shell word, so any temporary path
    # — spaces, quotes — survives both grammars
    code_arg = shlex.quote("print(open(%r).read())" % scenario)
    relative = ".factory/holdout/HS-001.md"
    forms = [
        f"cat {relative}",
        f"cat {quoted}",
        "cd .factory && cat holdout/HS-001.md",
        f"cat < {relative}",
        f"sh -c 'cat {relative}'",
        f"python3 -c {code_arg}",
    ]
    for form in forms:
        blocks(project, tool_payload("Bash", {"command": form}), "class_denied")
    blocks(project, tool_payload("Bash", {"command": "ls .factory/holdout"}), "class_denied")
    for form in forms:
        allowed(project, tool_payload("Bash", {"command": form}, agent=PRODUCT_OWNER))


def test_bash_mentions(tmp_path):
    """T16: B2 — near misses pass, the nested allowed class passes; the
    mention is blind to case and sees a here-string body (findings
    WR-walls-read-11, WR-walls-read-12)."""
    project = make(tmp_path)
    allowed(project, tool_payload("Bash", {"command": "echo .factory/holdout-old"}, agent=None))
    allowed(project, tool_payload("Bash", {"command": "echo x.factory/holdout"}, agent=None))
    evidence = project / ".factory" / "local" / "evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    allowed(project, tool_payload("Bash", {"command": "ls .factory/local/evidence/r"}, agent=CODE_REVIEWER))
    # the -c string of a code interpreter is skipped as a word, so only B2's
    # raw mention reads the path there — blind to the spelling's case
    blocks(project, tool_payload("Bash", {"command": "python3 -c 'open(\".FACTORY/holdout/HS-001.md\")'"}), "class_denied")
    # the body of a here-string is an input redirect target
    blocks(project, tool_payload("Bash", {"command": "xargs cat <<< .factory/holdout/HS-001.md"}), "class_denied")


def test_vsdd_reveals(tmp_path):
    """T17: W4 to W6 and X4, by hand from the wall table's `[reveals]`: a
    kind allowed, denied, unknown, unread; the flag off, on and abbreviated,
    for `refs`, `coverage` and `review show`; main's `--help` and `-h`; the
    unread list kind and the cut call whose spoken entry alone denies
    (finding WR-walls-read-C1-2)."""
    project = make(tmp_path)
    allowed(project, tool_payload("Bash", {"command": "vsdd list project-conventions"}))
    allowed(project, tool_payload("Bash", {"command": "vsdd list story"}, agent=None))
    blocks(project, tool_payload("Bash", {"command": "vsdd list holdout-scenario"}), "reveal_denied")
    blocks(project, tool_payload("Bash", {"command": "vsdd list nonsuch"}), "reveal_denied")
    blocks(project, tool_payload("Bash", {"command": "vsdd list nonsuch"}, agent=None), "reveal_denied")
    # the flag off, on and abbreviated for refs, coverage and review show
    allowed(project, tool_payload("Bash", {"command": "vsdd refs X"}))
    blocks(project, tool_payload("Bash", {"command": "vsdd refs X --include-walled"}), "reveal_denied")
    blocks(project, tool_payload("Bash", {"command": "vsdd refs X --include-w"}), "reveal_denied")
    blocks(project, tool_payload("Bash", {"command": "vsdd refs X --inc"}), "reveal_denied")
    allowed(project, tool_payload("Bash", {"command": "vsdd coverage X"}))
    blocks(project, tool_payload("Bash", {"command": "vsdd coverage X --include-walled"}), "reveal_denied")
    allowed(project, tool_payload("Bash", {"command": "vsdd review show U"}, agent=None))
    blocks(project, tool_payload("Bash", {"command": "vsdd review show U"}, agent=ADVERSARY), "reveal_denied")
    blocks(project, tool_payload("Bash", {"command": "vsdd review show U --include-walled"}, agent=None), "reveal_denied")
    # --help and -h reveal nothing (row R3)
    allowed(project, tool_payload("Bash", {"command": "vsdd --help"}, agent=None))
    allowed(project, tool_payload("Bash", {"command": "vsdd -h"}, agent=None))
    # a call with one unread argument is judged on the words it spoke
    # (finding WR-walls-read-3)
    blocks(project, tool_payload("Bash", {"command": "vsdd list holdout-scenario $X"}), "reveal_denied")
    blocks(project, tool_payload("Bash", {"command": "vsdd list holdout-scenario '*'"}), "reveal_denied")
    blocks(project, tool_payload("Bash", {"command": "vsdd list holdout-scenario ~"}), "reveal_denied")
    blocks(project, tool_payload("Bash", {"command": "vsdd refs X --include-walled=$Y"}), "reveal_denied")
    blocks(project, tool_payload("Bash", {"command": "vsdd refs X --include-walled '*'"}), "reveal_denied")
    blocks(project, tool_payload("Bash", {"command": "vsdd review show U --include-walled $X"}, agent=None), "reveal_denied")
    # an unread argument of refs and coverage fails closed beside the longest
    # entry (finding WR-walls-read-3; break: _flagged_names returns [])
    blocks(project, tool_payload("Bash", {"command": "vsdd refs X $FLAG"}), "reveal_denied")
    blocks(project, tool_payload("Bash", {"command": "vsdd coverage $X"}), "reveal_denied")
    # a cut call's refusal names its own remedy, not the lock (finding
    # WR-walls-read-C1-2; break: F2 for a cut call): main's loop over unread
    # arguments is refused with the write-them-out fix, and the literal calls
    # are the remedy that passes
    loop = "for id in S-1.01 S-1.02; do vsdd refs \"$id\"; done"
    err = blocks(project, tool_payload("Bash", {"command": loop}, agent=None), "reveal_denied")
    assert "cannot be read and may carry --include-walled" in err, err
    assert "Write the arguments out" in err, err
    assert "This wall is locked" not in err, err
    allowed(project, tool_payload("Bash", {"command": "vsdd refs S-1.01"}, agent=None))
    allowed(project, tool_payload("Bash", {"command": "vsdd refs S-1.02"}, agent=None))
    # an unread list kind is refused with the write-the-kind-out fix, and the
    # literal list is the remedy that passes (finding WR-walls-read-C1-2;
    # break: F2 for the list cut)
    loop = 'for k in story epic; do vsdd list "$k"; done'
    err = blocks(project, tool_payload("Bash", {"command": loop}, agent=None), "reveal_denied")
    assert "cannot be read" in err, err
    assert "Write the kind out" in err, err
    assert "This wall is locked" not in err, err
    err = blocks(project, tool_payload("Bash", {"command": "vsdd list $K"}, agent=None), "reveal_denied")
    assert "Write the kind out" in err, err
    assert "This wall is locked" not in err, err
    # a list that names no kind and was not cut has nothing unread: the
    # refusal says that, not an unread kind (finding
    # widen-walls-read-r3-C1-2; break: the cut reason for an uncut call)
    err = blocks(project, tool_payload("Bash", {"command": "vsdd list --json"}, agent=None), "reveal_denied")
    assert "vsdd list names no kind, so every class the main caller may not read is judged." in err, err
    assert "cannot be read" not in err, err
    assert "Write the kind out" in err, err
    allowed(project, tool_payload("Bash", {"command": "vsdd list story"}, agent=None))
    allowed(project, tool_payload("Bash", {"command": "vsdd list epic"}, agent=None))
    # the adversary's cut review show: the words that were read alone — its
    # longest entry — already deny reviews, so the lock is the answer and the
    # written-out call would be refused too (finding WR-walls-read-C1-2;
    # break: the write-out fix for a spoken denial)
    err = blocks(
        project,
        tool_payload("Bash", {"command": 'U=S-1.01; vsdd review show "$U"'}, agent=ADVERSARY),
        "reveal_denied",
    )
    assert "This wall is locked" in err, err
    assert "Write the arguments out" not in err, err


def test_dispatch(tmp_path):
    """T18: W7 and X8 as Agent and as Task; `*`, absent, `[]`, member,
    non-member, missing type (break: absent read as `*`)."""
    project = make(tmp_path)
    spike = {"subagent_type": SPIKE_RUNNER, "prompt": "go"}
    allowed(project, tool_payload("Agent", spike))
    allowed(project, tool_payload("Task", spike))
    other = {"subagent_type": IMPLEMENTER, "prompt": "go"}
    allowed(project, tool_payload("Agent", other, agent=None))  # main dispatches any agent
    # a non-member: the implementer may start the spike runner only
    blocks(project, tool_payload("Agent", other), "dispatch_denied")
    # the clerk may start nothing
    blocks(project, tool_payload("Agent", spike, agent=CLERK), "dispatch_denied")
    # a missing or non-string type is the default agent, no member
    blocks(project, tool_payload("Agent", {"prompt": "go"}, agent=IMPLEMENTER), "dispatch_denied")
    blocks(project, tool_payload("Agent", {"subagent_type": 3, "prompt": "go"}, agent=IMPLEMENTER), "dispatch_denied")
    # ... but the main session's `*` grants it
    allowed(project, tool_payload("Agent", {"prompt": "go"}, agent=None))
    # an agent type no row lists falls to the [other] row, whose dispatch
    # list is absent — absent is no `*` (finding WR-walls-read-4)
    blocks(project, tool_payload("Agent", spike, agent="vsdd-factory:workflow-subagent"), "dispatch_denied")
    # Task is judged like Agent: the implementer may not start the adversary
    blocks(project, tool_payload("Task", {"subagent_type": ADVERSARY, "prompt": "go"}), "dispatch_denied")


def test_browser(tmp_path):
    """T19: W11 and X9; a new tab; an upload list; an unreadable address."""
    project = make(tmp_path)
    nav = "mcp__plugin_vsdd-factory_playwright__browser_navigate"
    allowed(project, tool_payload(nav, {"url": "http://localhost:8014/"}, agent=UI_REVIEWER))
    scenario = project / ".factory" / "holdout" / "HS-001.md"
    blocks(project, tool_payload(nav, {"url": f"file://{scenario}"}, agent=UI_REVIEWER), "class_denied")
    tabs = "mcp__plugin_vsdd-factory_playwright__browser_tabs"
    allowed(project, tool_payload(tabs, {"action": "newtab", "url": "http://localhost:8014/next"}, agent=UI_REVIEWER))
    upload = "mcp__plugin_vsdd-factory_playwright__browser_file_upload"
    allowed(project, tool_payload(upload, {"paths": ["/tmp/walls-read-upload.png"]}, agent=UI_REVIEWER))
    blocks(project, tool_payload(upload, {"paths": [str(scenario)]}, agent=UI_REVIEWER), "class_denied")
    blocks(project, tool_payload(nav, {"url": "file://example.com/x"}, agent=UI_REVIEWER), "address_unreadable")
    # an http address that merely holds the letters file: is no address
    # (finding WR-walls-read-9)
    allowed(project, tool_payload(nav, {"url": "http://localhost:3000/user/profile:edit"}, agent=UI_REVIEWER))
    allowed(project, tool_payload(nav, {"url": "http://localhost:3000/?q=file:x"}, agent=UI_REVIEWER))
    # a relative upload path is judged joined with the working directory
    # (finding WR-walls-read-11)
    blocks(project, tool_payload(upload, {"paths": [".factory/holdout/HS-001.md"]}, agent=UI_REVIEWER), "class_denied")


def test_remedies_work(tmp_path):
    """T20: as the refused caller — the narrowed search, the printed path,
    the added exclude line, main's `vsdd review show`, the spike-runner
    dispatch; the adversary's `runs` block has F2."""
    project = make(tmp_path)
    # the narrowed search
    allowed(project, tool_payload("Grep", {"pattern": "x", "path": str(project / "src")}, agent=None, cwd=str(project)))
    # the printed path: the stray fix path is readable
    worktree = project / ".worktrees" / "S-9.01"
    (worktree / ".factory" / "stories").mkdir(parents=True, exist_ok=True)
    err = blocks(project, tool_payload("Read", {"file_path": str(worktree / ".factory" / "stories" / "x.md")}, agent=None, cwd=str(worktree)), "stray_state_path")
    printed = str(project / ".factory" / "stories" / "x.md")
    (project / ".factory" / "stories").mkdir(parents=True, exist_ok=True)
    (project / ".factory" / "stories" / "x.md").write_text("story\n", encoding="utf-8")
    # the FIX line prints the path to read, not only the reason (finding
    # WR-walls-read-4)
    assert f"Read {printed}." in err
    allowed(project, tool_payload("Read", {"file_path": printed}, agent=None))
    # the added exclude line: the D6 remedy of an ancestor search
    plain = make(tmp_path / "plain", exclude=False)
    (plain / "docs").mkdir(exist_ok=True)
    err = blocks(plain, tool_payload("Grep", {"pattern": "x"}, agent=None, cwd=str(plain)), "ancestor_search")
    assert "Ask the person to add the line .factory/ to .git/info/exclude" in err, err
    # the narrowed-search remedy names the search root, not a literal
    # <root> placeholder (finding WR-walls-read-10)
    err = blocks(project, tool_payload("Glob", {"pattern": "**/*.rs"}, agent=None, cwd=str(project)), "ancestor_search")
    assert f"Narrow the path to a directory below {project}." in err, err
    (plain / ".git" / "info").mkdir(parents=True, exist_ok=True)
    (plain / ".git" / "info" / "exclude").write_text(".factory/\n", encoding="utf-8")
    allowed(plain, tool_payload("Grep", {"pattern": "x"}, agent=None, cwd=str(plain)))
    # main's review show: the runs F1 names it, and it passes for main
    err = blocks(project, tool_payload("Bash", {"command": "cat .factory/local/runs/r.json"}, agent=None), "class_denied")
    assert "vsdd review show" in err
    allowed(project, tool_payload("Bash", {"command": "vsdd review show U"}, agent=None))
    # the spike-runner dispatch stands
    allowed(project, tool_payload("Agent", {"subagent_type": SPIKE_RUNNER, "prompt": "go"}))
    # the adversary's runs block carries the locked F2, not the runs F1
    err = blocks(project, tool_payload("Bash", {"command": "cat .factory/local/runs/r.json"}, agent=ADVERSARY), "class_denied")
    assert "This wall is locked." in err


def test_spike_row_by_its_row(tmp_path):
    """T21: the spike row is judged by its row alone — a project path passes
    this rule, `.factory/holdout/x` blocks `class_denied`, and the code
    `spike_walls_unbuilt` is gone: the runner's bounds are spike-bounds' own
    (wave 2, spike-bounds 2). The runner's `Read` of `/tmp/...` passes: the
    temporary region is judged at the resolved `/tmp` (finding
    fix-walls-read-r2-C2-1; break: `Path('/tmp')` left unresolved)."""
    project = make(tmp_path)
    allowed(project, tool_payload("Read", {"file_path": str(project / "src" / "lib.rs")}, agent=SPIKE_RUNNER))
    err = blocks(
        project,
        tool_payload("Read", {"file_path": str(project / ".factory" / "holdout" / "HS-001.md")}, agent=SPIKE_RUNNER),
        "class_denied",
    )
    assert "spike_walls_unbuilt" not in err, err
    allowed(project, tool_payload("Read", {"file_path": "/tmp/walls-read-spike/x"}, agent=SPIKE_RUNNER))
    # the typed physical form of a '..' after a link is judged beside the
    # lexical target: the link lands in the holdout wall (finding
    # fix-walls-read-C1-4, one derivation in paths.physical_form)
    link = project / "src" / "into-holdout"
    link.symlink_to(project / ".factory" / "holdout")
    blocks(
        project,
        tool_payload("Read", {"file_path": str(project / "src" / "into-holdout" / "HS-001.md")}, agent=SPIKE_RUNNER),
        "class_denied",
    )


# --- the faults (5.1) --------------------------------------------------------------


def test_bad_rows_block(tmp_path, monkeypatch):
    """T27: 5.1's first row — an `agent_type` of `reveals` or `callers`, and
    a row without `read_deny` — is `policy_invalid` (T28 is the second)."""
    import vsdd.hooks.policy as hooks_policy

    project = make(tmp_path)
    for agent_type in ("reveals", "callers"):
        payload = tool_payload("Read", {"file_path": str(project / "src" / "lib.rs")}, agent=agent_type)
        code, _out, err = fire(project, payload)
        assert code == 10, err
        assert "policy_invalid" in err, err

    original = hooks_policy.tables

    def broken_tables():
        tables_ = original()
        walls = dict(tables_.walls)
        walls[IMPLEMENTER] = {"write": ["source"]}
        from vsdd.hooks.policy import Policy

        return Policy(walls=walls, classes=tables_.classes)

    monkeypatch.setattr(hooks_policy, "tables", broken_tables)
    payload = tool_payload("Read", {"file_path": str(project / "src" / "lib.rs")})
    code, _out, err = fire(project, payload)
    assert code == 10, err
    assert "policy_invalid" in err, err

    # a [reveals] entry that is no list of strings is policy_invalid, in the
    # kind's entry and in a --include-walled entry alike — never a reading of
    # the entry's characters (finding widen-walls-read-r3-C1-1; break: the
    # entry wrapped in list() without the test)
    monkeypatch.undo()
    original_tables = hooks_policy.tables

    def string_tables(changed):
        key, value = changed

        def build():
            tables_ = original_tables()
            walls = dict(tables_.walls)
            reveals = dict(walls.get("reveals") or {})
            reveals[key] = value
            walls["reveals"] = reveals
            from vsdd.hooks.policy import Policy

            return Policy(walls=walls, classes=tables_.classes)

        return build

    for changed, command in (
        (("list holdout-scenario", "holdout"), "vsdd list holdout-scenario"),
        (("refs --include-walled", "holdout"), "vsdd refs X --include-walled=$Y"),
        # the uncut literal flag reaches the longest-entry site only, the
        # cut call without the flag reaches the --include-walled scan only
        # (finding widen-walls-read-r3-C1-1; breaks: list() in place of
        # _revealed at the longest-entry site, out.extend(entry_names) in
        # _flagged_names)
        (("refs --include-walled", "holdout"), "vsdd refs X --include-walled"),
        (("refs --include-walled", "holdout"), "vsdd refs X $Y"),
    ):
        monkeypatch.setattr(hooks_policy, "tables", string_tables(changed))
        payload = tool_payload("Bash", {"command": command})
        code, _out, err = fire(project, payload)
        assert code == 10, err
        assert "policy_invalid" in err, err
    monkeypatch.undo()


def test_invalid_config(tmp_path):
    """T28: D12 both ways — a row denying a product class is blocked outside
    the state directory; a row denying none is not."""
    project = make(tmp_path)
    (project / ".factory" / "factory.toml").write_text("schema = 1\n[paths\nbroken\n", encoding="utf-8")
    blocks(project, tool_payload("Grep", {"pattern": "x", "path": str(project / "src")}, agent=HOLDOUT_EVALUATOR, cwd=str(project)), "config_invalid")
    allowed(project, tool_payload("Grep", {"pattern": "x", "path": str(project / ".factory" / "holdout")}, agent=HOLDOUT_EVALUATOR, cwd=str(project)))
    allowed(project, tool_payload("Grep", {"pattern": "x", "path": str(project / "src")}, agent=IMPLEMENTER, cwd=str(project)))


def test_recursive_reader_walls(tmp_path):
    """T29: the holdout-evaluator's recursive searches from the root are
    ancestor searches, the state roots included (finding WR-walls-read-2;
    break: the state branch left out for recursive roots); the narrow and
    non-recursive forms pass; so does the implementer's recursive search from
    the root; a fault of the recursive-reader test is rule_error (finding
    WR-walls-read-11; break: the fault swallowed)."""
    project = make(tmp_path)
    (project / "docs").mkdir(exist_ok=True)
    (project / "docs" / "a.md").write_text("x\n", encoding="utf-8")

    def evaluator(command):
        return tool_payload("Bash", {"command": command}, agent=HOLDOUT_EVALUATOR)

    blocks(project, evaluator("grep -rn x ."), "ancestor_search")
    blocks(project, evaluator("find . -name '*.rs'"), "ancestor_search")
    # the state directory named as the recursion root is judged the same way
    # as a search root is (finding WR-walls-read-2): above a denied class
    # with shipped globs, under the state directory, so an ancestor search
    blocks(project, evaluator("grep -rn x .factory/specs"), "ancestor_search")
    blocks(project, evaluator("find .factory"), "ancestor_search")
    # ... while the holdout directory is no denied class of this row
    allowed(project, evaluator("grep -rn x .factory/holdout"))
    allowed(project, evaluator("ls docs"))
    allowed(project, evaluator("grep x docs/a.md"))
    allowed(project, tool_payload("Bash", {"command": "grep -rn x ."}))

    import vsdd.hooks.reads as hook_reads

    def broken(seg):
        raise ValueError("no read shape")

    monkey = pytest.MonkeyPatch()
    monkey.setattr(hook_reads, "_is_recursive", broken)
    try:
        code_, _out, err = fire(project, evaluator("grep -rn x ."))
    finally:
        monkey.undo()
    assert code_ == 10, err
    assert "rule_error" in err, err


def test_recursive_search_judged_inside_state_for_every_row(tmp_path):
    """ORCH-52 part (1): a recursive search is judged for every row when its
    root is the state directory or below it and lies above a class the row
    denies that has globs — refused `ancestor_search` with the directory
    below named — while a root that holds no denied class of the row, and a
    root at or above the project root, answers as the limit states. Measured
    for the implementer and the main session, whose recursive searches above
    the state directory pass. Break: the row condition restored in `_bash`,
    and the judged rows exit 0."""
    project = make(tmp_path)
    (project / ".factory" / "stories").mkdir(exist_ok=True)
    (project / ".factory" / "local" / "runs").mkdir(parents=True, exist_ok=True)

    def implementer(command):
        return tool_payload("Bash", {"command": command})

    err = blocks(project, implementer("grep -rn x .factory"), "ancestor_search")
    assert "the search root is the state directory" in err, err
    blocks(project, implementer("grep -rn x .factory/local"), "ancestor_search")
    # a root of the state directory that holds no denied class of the row,
    # and every root at or above the project root
    allowed(project, implementer("grep -rn x .factory/stories"))
    allowed(project, implementer("grep -rn x ."))
    allowed(project, implementer("grep -rn x src"))
    # the main session, likewise
    err = blocks(
        project, tool_payload("Bash", {"command": "grep -rn x .factory"}, agent=None),
        "ancestor_search",
    )
    assert "the search root is the state directory" in err, err
    allowed(project, tool_payload("Bash", {"command": "grep -rn x ."}, agent=None))
    allowed(
        project,
        tool_payload("Bash", {"command": "grep -rn x .factory/specs"}, agent=None),
    )
    # the rows already judged keep their verdicts
    blocks(project, tool_payload("Bash", {"command": "grep -rn x ."}, agent=HOLDOUT_EVALUATOR),
           "ancestor_search")


def test_grep_recursion_in_every_spelling(tmp_path):
    """grep's recursion is read in every spelling the page's ``grep -r``
    means (finding fix-walls-rule-C1-3, USER row 86's answer (a)): ``-d
    recurse`` and a cluster ending in d with the value in the next word,
    ``--directories=recurse``, ``--directories recurse``, and the
    unambiguous abbreviations ``--dir=`` and ``--rec``. With it (finding
    co-final-product-42-C1-1) a -r, -R or --recursive standing where -d's
    value would be — after -d, after a cluster ending in d, after a
    --directories abbreviation — is read all the same, and the
    --dereference-recursive abbreviation (finding
    co-final-product-42-C1-3) with it. Each spelling rooted in the state
    directory is refused ``ancestor_search`` for the implementer, the main
    session and the holdout-evaluator, through the real hook at the row and
    with the full registry, while a call that names no recursion — a -d
    whose value is not ``recurse``, an abbreviation ambiguous to grep
    itself, ``--d=``, ``--r``, ``--re`` — answers as the base and passes
    (the wall only narrows). Break: the -d recurse reading out of
    ``_is_recursive``, the value word's ``continue`` restored, the
    --dereference-recursive abbreviation reading out or the neighbour rule
    of ``_unambiguous_long`` gone, and the rows exit 0 or block."""
    project = make(tmp_path)
    (project / ".factory" / "holdout").mkdir(parents=True, exist_ok=True)
    (project / ".factory" / "holdout" / "HS-001.md").write_text(
        SCENARIO + "\n", encoding="utf-8"
    )
    # a file for -f to take its patterns from (grep -fd)
    (project / "d").write_text("attacker\n", encoding="utf-8")

    def implementer(command):
        return tool_payload("Bash", {"command": command})

    def main(command):
        return tool_payload("Bash", {"command": command}, agent=None)

    def evaluator(command):
        return tool_payload("Bash", {"command": command}, agent=HOLDOUT_EVALUATOR)

    spellings = (
        "grep -d recurse attacker .factory",
        "grep -nd recurse attacker .factory",
        "grep --directories=recurse attacker .factory",
        "grep --directories recurse attacker .factory",
        "grep --dir=recurse attacker .factory",
        "grep --rec attacker .factory",
        # the -r, -R and --recursive read where a value would stand, and the
        # --dereference-recursive abbreviation (findings
        # co-final-product-42-C1-1 and co-final-product-42-C1-3)
        "grep -ed -r .factory",
        "grep -e -d -r .factory",
        "grep -fd -r .factory",
        "grep -e --directories -r .factory",
        "grep --der attacker .factory",
    )
    for build in (implementer, main, evaluator):
        for command in spellings:
            err = blocks(project, build(command), "ancestor_search")
            assert "the search root is the state directory" in err, (command, err)
            # and with the full registry, not this unit's row alone
            err = blocks(project, build(command), "ancestor_search", entries=None)
            assert "the search root is the state directory" in err, (command, err)

    # a -d whose value recurses not names no recursion: the call answers as
    # the base and passes; a prefix ambiguous to grep abbreviates nothing
    # and names no recursion either (finding co-final-product-42-C1-3)
    for command in (
        "grep -d skip attacker .factory",
        "grep --directories=skip attacker .factory",
        "grep --d=recurse attacker .factory",
        "grep --r attacker .factory",
        "grep --re attacker .factory",
    ):
        allowed(project, implementer(command))
        allowed(project, evaluator(command))


def test_grep_recursion_prefix_values_and_rgrep(tmp_path):
    """The spellings of grep's recursion the close-out's last rounds read
    late: the value of ``-d`` and of ``--directories`` recurses in every
    unambiguous prefix of ``recurse`` — ``rec``, ``recu``, ``recur``,
    ``recurs``, which GNU grep 3.11 takes for the value — the wrapper
    ``rgrep`` (the Debian and Ubuntu ``grep -r``) recurses by its name
    (finding ORCH-945), and ugrep's whole-word value
    ``dereference-recurse`` — the grep the session's Bash tool really runs
    — recurses with it (finding co-final-product-107-C1-2). Each spelling
    rooted in the state directory is refused ``ancestor_search`` for the
    implementer, the main session, the holdout-evaluator and the
    scenario-reviewer, through the real hook at the row and with the full
    registry, while every control answers as the base and passes, played at
    the row and with the full registry for the four callers all the same: a
    value ambiguous against ``read`` (``r``, ``re``), ``RECURSE``, the
    whole-word values ``read`` and ``skip``, and the ``rec``-headed words
    that spell no prefix of ``recurse`` (``rece``, ``recx``, ``recursee``),
    which GNU grep refuses — the last three hold the prefix-of-recurse half
    of ``_greps_recursion_value`` (finding co-final-product-107-C1-1).
    Break: the prefix rule of ``_greps_recursion_value`` taken out, its
    prefix-of-recurse half out, ``rgrep`` out of ``_RECURSIVE_PROGRAMS`` or
    ugrep's word unread, and the rows exit 0 or block."""
    project = make(tmp_path)
    (project / ".factory" / "holdout").mkdir(parents=True, exist_ok=True)
    (project / ".factory" / "holdout" / "HS-001.md").write_text(
        SCENARIO + "\n", encoding="utf-8"
    )

    def implementer(command):
        return tool_payload("Bash", {"command": command})

    def main(command):
        return tool_payload("Bash", {"command": command}, agent=None)

    def evaluator(command):
        return tool_payload("Bash", {"command": command}, agent=HOLDOUT_EVALUATOR)

    def reviewer(command):
        return tool_payload("Bash", {"command": command}, agent=SCENARIO_REVIEWER)

    spellings = (
        "grep -d rec attacker .factory",
        "grep -d recu attacker .factory",
        "grep --directories=rec attacker .factory",
        "grep --dir=recu attacker .factory",
        "rgrep attacker .factory",
        # ugrep's whole-word value, the grep the session's Bash tool really
        # runs (finding co-final-product-107-C1-2)
        "grep -d dereference-recurse attacker .factory",
        "grep --directories=dereference-recurse attacker .factory",
    )
    for build in (implementer, main, evaluator, reviewer):
        for command in spellings:
            err = blocks(project, build(command), "ancestor_search")
            assert "the search root is the state directory" in err, (command, err)
            # and with the full registry, not this unit's row alone
            err = blocks(project, build(command), "ancestor_search", entries=None)
            assert "the search root is the state directory" in err, (command, err)

    # a value ambiguous against `read` is refused by grep itself, and every
    # other whole-word value reads as the base reads it (finding ORCH-945);
    # a rec-headed word that spells no prefix of recurse — rece, recx,
    # recursee — GNU grep refuses, and the wall reads it as the base too,
    # the second half of _greps_recursion_value held (finding
    # co-final-product-107-C1-1). Every control plays for all four callers,
    # at the row and with the full registry.
    for command in (
        "grep -d r attacker .factory",
        "grep -d re attacker .factory",
        "grep -d RECURSE attacker .factory",
        "grep --directories=read attacker .factory",
        "grep -d read attacker .factory",
        "grep -d skip attacker .factory",
        "grep -d rece attacker .factory",
        "grep -d recursee attacker .factory",
        "grep --directories=recx attacker .factory",
    ):
        for build in (implementer, main, evaluator, reviewer):
            allowed(project, build(command))
            allowed(project, build(command), entries=None)


def test_unplaced_working_directory_is_judged(tmp_path):
    """ORCH-45 (a): a Bash call whose working directory holds no factory
    project is judged against the caller's row, every path taken as absolute
    or refused — never passed unjudged. Measured through the real hook entry
    at a working directory outside every project, for a row that denies
    `outside`: an absolute path, a relative path the segment's working
    directory resolves, and a search, each refused `class_denied`; a row
    that denies none of them passes. Break: the read targets left unjudged
    in `_bash`, and the refused rows exit 0."""
    bare = "/dev"
    if not os.path.isdir(bare):
        pytest.skip("no /dev on this machine")
    project = make(tmp_path / "placed")
    HE = HOLDOUT_EVALUATOR

    def at(command, agent):
        payload = tool_payload("Bash", {"command": command}, agent=agent)
        payload["cwd"] = bare
        return payload

    blocks(project, at("cat /etc/hosts", HE), "class_denied")
    blocks(project, at("cat ../etc/hosts", HE), "class_denied")
    blocks(project, at("grep -rn x .", HE), "class_denied")
    allowed(project, at("cat /etc/hosts", IMPLEMENTER))


def test_opaque_shell_string_limit(tmp_path):
    """ORCH-45 (b): a shell string the reader cannot enter passes while it
    holds no cd, no pushd and no recursive program — the written limit — and
    the reads inside it are invisible to the rule, which is the limit's
    stated cost: a read of a denied class the mentions check cannot hold
    (`outside`, which has no path to mention) passes inside the string, and
    the corpus's wait loops, opaque by their for headers, pass for the
    holdout-evaluator. A string that moves the reader or walks is refused
    for a row that denies a state class (finding ORCH-45 part (b), the
    measured choice). Measured through the real hook entry, for every way
    the grammar makes a string opaque. Break: an opaque segment refused for
    a caller whose row denies `outside`, and the rows block."""
    project = make(tmp_path)
    outside = project.parent / "outsider.txt"
    outside.write_text("secret\n", encoding="utf-8")
    HE = HOLDOUT_EVALUATOR

    def bash(command):
        return tool_payload("Bash", {"command": command}, agent=HE)

    # the exec with no operand, a for header, a substitution: one allowed
    # read of a denied class inside each, by the limit
    allowed(project, bash(f"sh -c 'exec 2>>{outside}; cat /dev/stderr'"))
    allowed(project, bash(f"sh -c 'for i in 1 2 3; do cat {outside}; done'"))
    allowed(project, bash(f"sh -c 'cat $(echo {outside})'"))
    allowed(project, bash(f"eval 'exec 0<{outside}'; cat /dev/stdin"))
    allowed(project, bash(f". /dev/stdin <<'EOF'\ncat {outside}\nEOF"))
    # the wait loops of the reviewers, opaque by their for headers (the
    # corpus of ordinary commands carries them)
    allowed(project, bash(
        "sh -c 'for i in 1 2 3; do curl -sf http://127.0.0.1:3000/ >/dev/null "
        "&& break; sleep 1; done'; curl -s http://127.0.0.1:3000/ | "
        "tee /dev/stderr | grep -c item"))
    allowed(project, bash(
        "timeout 60 sh -c 'for i in 1 2 3 4 5; do curl -sf "
        "http://127.0.0.1:3000/ && exit 0; sleep 2; done; exit 1' | "
        "tee /dev/stderr"))
    allowed(project, bash(
        "bash -c 'for p in / /items; do curl -s -o /dev/null -w "
        "\"%{http_code}\\n\" http://127.0.0.1:3000$p; done' | tee /dev/stderr"))
    # a string that moves the reader or walks is refused for the row that
    # denies the classes its reads then reach (finding ORCH-45 part (b))
    blocks(project, bash(
        "sh -c 'for i in 1; do cd .factory; cat holdout/HS-001.md; done'"),
        "class_denied")
    blocks(project, bash(
        "bash -c 'for i in 1; do grep -rn attacker .factory; done'"),
        "class_denied")
    blocks(project, bash(
        "sh -c 'for i in 1; do cd .factory/local; cat runs/r1.md; done'"),
        "class_denied")


def test_a_group_in_a_shell_string_is_read_as_its_bare_twin(tmp_path):
    """Round co-final-product-108 (ORCH-946): for the two callers whose rows
    deny the source class, a read that stands inside a brace group in a
    shell's command string, or in a here-document fed to a shell, is judged
    by the read walls — refused `class_denied` where the bare twin the group
    stands beside is refused — through the whole registry. The forms the
    round reads: the group, the group behind `true;`, the relative path, a
    literal cd inside the group, the redirect behind the group, a group
    inside while, if, case and until, a group in a group, two levels of
    sh -c, the here-document with a group, quoted and unquoted delimiter.
    The controls, which hold no read of the denied class, pass; the for
    forms are the page's written limit and pass as they always did
    (test_opaque_shell_string_limit); a function body's string stays unread
    whole, as today (the round's word on the function body); a move that
    cannot be placed keeps the whole interior unread, and the raw-text rule
    refuses it as before. Measured through the real hook entry; nothing a
    row names is executed. Break: the exemption out of `_own_inner` in
    hooks/shell.py, and the fourteen forms pass for both callers."""
    project = make(tmp_path)
    src = str(project / "src" / "lib.rs")
    for agent in (HOLDOUT_EVALUATOR, SCENARIO_REVIEWER):

        def bash(command):
            return tool_payload("Bash", {"command": command}, agent=agent)

        for command in (
            f"sh -c '{{ cat {src}; }}'",
            f"sh -c '{{ cat {src}; }}; true'",
            f"bash -c '{{ cat {src}; }}'",
            "sh -c '{ cat src/lib.rs; }'",
            "sh -c '{ cd src; cat lib.rs; }'",
            "sh -c '{ true; cat src/lib.rs; }'",
            f"sh -c '{{ cat; }} < {src}'",
            f"sh -c 'while true; do {{ cat {src}; }}; break; done'",
            f"sh -c 'if true; then {{ cat {src}; }}; fi'",
            f"sh -c 'case x in x) {{ cat {src}; }};; esac'",
            f"sh -c 'until {{ cat {src}; }}; do break; done'",
            f"sh -c '{{ {{ cat {src}; }}; }}'",
            f"sh -c \"sh -c '{{ cat {src}; }}'\"",
            "bash <<'E0'\n{ cat src/lib.rs; }\nE0",
            "sh <<E0\n{ cat src/lib.rs; }\nE0",
        ):
            blocks(project, bash(command), "class_denied", entries=None)
        # the controls: no read of the denied class stands in them
        allowed(project, bash("sh -c '{ echo hello; }'"), entries=None)
        allowed(project, bash("bash <<'E0'\n{ echo hi; }\nE0"), entries=None)
        # the for forms are the page's limit, inside a string and inside a
        # group alike, and a function body's string stays unread whole
        for command in (
            f"sh -c 'for f in 1; do cat {src}; done'",
            f"sh -c 'for f in 1; do for g in 2; do cat {src}; done; done'",
            f"bash <<'E0'\nfor f in 1; do cat {src}; done\nE0",
            f"sh -c '{{ for f in 1; do cat {src}; done; }}'",
            f"sh -c 'f() {{ for g in 1; do cat {src}; done; }}; f'",
            f"sh -c 'f() {{ cat {src}; }}; f'",
            "sh -c 'f() { cat src/lib.rs; }; f'",
        ):
            allowed(project, bash(command), entries=None)
        # a move that cannot be placed keeps the interior unread: refused as
        # before, by the rule that reads a denied class's path in the text
        blocks(project, bash("sh -c '{ D=src; cd $D; cat lib.rs; }'"),
               "class_denied", entries=None)


def test_device_words_are_matched_whole(tmp_path):
    """A device word is exempt only as its own name: a read below an open
    descriptor, `cat /dev/fd/3/etc/hosts`, carries its class for the row
    that denies `outside`, and so does the target of an input redirect
    under one (finding WR-agents-reviewers-C2-1; break: the /dev/fd/
    prefix in place of the full match). A descriptor above 2 is no device
    name the reader exempts: `/dev/fd/3` itself is classed as any path, so
    the row that denies `outside` refuses it (finding
    widen-agents-reviewers-r5, the round's ruling; break: /dev/fd/3 added
    to the eight exempt names, which leaves this row allowed). The three
    standard descriptors pass, and the corpus rows the exemption serves
    pass for the evaluator."""
    project = make(tmp_path)
    blocks(
        project,
        tool_payload("Bash", {"command": "cat /dev/fd/3/etc/hosts"}, agent=HOLDOUT_EVALUATOR),
        "class_denied",
    )
    blocks(
        project,
        tool_payload(
            "Bash", {"command": "grep -c item < /dev/fd/3/secret"}, agent=HOLDOUT_EVALUATOR
        ),
        "class_denied",
    )
    blocks(
        project,
        tool_payload("Bash", {"command": "cat /dev/fd/3"}, agent=HOLDOUT_EVALUATOR),
        "class_denied",
    )
    blocks(
        project,
        tool_payload("Bash", {"command": "exec 3< /etc/hosts; cat /dev/fd/3"},
                     agent=HOLDOUT_EVALUATOR),
        "class_denied",
    )
    allowed(
        project,
        tool_payload("Bash", {"command": "cat /dev/fd/0"}, agent=HOLDOUT_EVALUATOR),
    )

    from tests.hooks.test_ordinary_commands import corpus

    served = [
        entry
        for entry in corpus()
        if entry["name"] in ("agents-reviewers-8", "agents-reviewers-10")
    ]
    assert [entry["name"] for entry in served] == [
        "agents-reviewers-8",
        "agents-reviewers-10",
    ]
    for entry in served:
        allowed(
            project,
            tool_payload("Bash", {"command": entry["command"]}, agent=HOLDOUT_EVALUATOR),
        )


def test_variant_device_spellings_are_judged_by_class(tmp_path):
    """A variant spelling of a device word is no exemption (finding
    STACK-agents-reviewers-1): the reader drops a candidate text only where
    it is one of the eight device names exactly, as typed, so a device
    spelled through a case variant, the Data-volume prefix or a climb inside
    the descriptor name is judged by its class — the row that denies
    `outside` refuses it, and nothing the spelling may name is read past the
    wall (break: the skip taking a variant spelling, which leaves each of
    these rows allowed)."""
    project = make(tmp_path)
    blocks(
        project,
        tool_payload("Bash", {"command": "cat /DEV/NULL"}, agent=HOLDOUT_EVALUATOR),
        "class_denied",
    )
    blocks(
        project,
        tool_payload(
            "Bash", {"command": "cat /System/Volumes/Data/dev/null"},
            agent=HOLDOUT_EVALUATOR,
        ),
        "class_denied",
    )
    blocks(
        project,
        tool_payload(
            "Bash", {"command": "cat /dev/fd/3/../null"}, agent=HOLDOUT_EVALUATOR
        ),
        "class_denied",
    )


def test_device_skip_takes_the_typed_word_only(tmp_path):
    """The exemption is decided for one word, where the word is read, so no
    spelling the normalisation folds onto a device name rides on another
    word's exemption and reads a real file past the wall (finding
    STACK-agents-reviewers-1, third case of the class): a symlink in the
    project to a directory planted as far below the temporary base as the
    working directory stands above the root, climbed back with `..` to a
    real `dev/null` there, blocks `class_denied` for the holdout-evaluator —
    the word is no device name as spelled, whatever `os.path.abspath`
    makes of it — and the dotted spelling `cat /dev/./null` blocks beside
    it. A typed device name beside the climb exempts nothing: `cat
    /dev/null <climb>` and `cat <climb> /dev/null` block too, where the
    segment-wide skip of the fourth round left them passing while sh read
    the planted file (break: the exemption decided on the normalised
    target, which leaves each of these rows allowed)."""
    from pathlib import Path

    project = make(tmp_path)
    base = Path(str(project)).parent
    # the climbs that fold <cwd>/lnk/../..(k)/dev/null onto /dev/null: one
    # past the working directory's depth
    climbs = len(Path(str(project)).parts) + 1
    holder = base.joinpath(*(["out"] + [f"d{n}" for n in range(1, climbs)]))
    holder.mkdir(parents=True)
    (base / "dev").mkdir()
    (base / "dev" / "null").write_text("held\n", encoding="utf-8")
    (project / "lnk").symlink_to(holder)
    word = "lnk/" + "../" * climbs + "dev/null"
    blocks(
        project,
        tool_payload(
            "Bash", {"command": f"cat {word}"}, agent=HOLDOUT_EVALUATOR
        ),
        "class_denied",
    )
    blocks(
        project,
        tool_payload("Bash", {"command": "cat /dev/./null"}, agent=HOLDOUT_EVALUATOR),
        "class_denied",
    )
    # the leak the segment-wide skip left: the climb beside a typed device
    # name, in both orders
    blocks(
        project,
        tool_payload(
            "Bash", {"command": f"cat /dev/null {word}"}, agent=HOLDOUT_EVALUATOR
        ),
        "class_denied",
    )
    blocks(
        project,
        tool_payload(
            "Bash", {"command": f"cat {word} /dev/null"}, agent=HOLDOUT_EVALUATOR
        ),
        "class_denied",
    )


DEVICE_NAMES = (
    "/dev/null",
    "/dev/stdin",
    "/dev/stdout",
    "/dev/stderr",
    "/dev/tty",
    "/dev/fd/0",
    "/dev/fd/1",
    "/dev/fd/2",
)

#: The glob marks sh expands in an unquoted word, for
#: :func:`_sh_resolves`.
_GLOB_MARKS_TEST = ("*", "?", "[")


def test_each_device_name_passes_in_each_position(tmp_path):
    """The hand table of the device exemption (finding
    widen-agents-reviewers-r5, the round's ruling; the eleven shell-string
    forms are those of finding widen-agents-reviewers-r4-C2-1, measured as
    refused there and expected to pass here): each of the eight names, as
    typed, passes alone in every position the grammar reads — a word, an
    input redirect's target, a `file:` address, an assignment's value, an
    option's `--name=value` value, a shell's command string — for the
    holdout-evaluator and the ui-reviewer. The refusals the same ruling
    measures are kept beside it: a descriptor above 2 is refused by its own
    class, and the standard streams beside a denied redirect target are
    refused by the target (break: the exemption held after the
    normalisation, which refuses none of the refusal rows and leaves the
    typed-word rows to the property test)."""
    project = make(tmp_path)
    (project / "docs").mkdir(exist_ok=True)
    (project / "docs" / "x.md").write_text("x\n", encoding="utf-8")

    def payload(command, agent):
        return tool_payload("Bash", {"command": command}, agent=agent)

    positions = (
        "cat {}",
        "grep -c item < {}",
        "cat file://{}",
        "FOO={} cat",
        "curl --output={} http://127.0.0.1:3000/",
        "sh -c 'cat {}'",
    )
    for agent in (HOLDOUT_EVALUATOR, UI_REVIEWER):
        for name in DEVICE_NAMES:
            for position in positions:
                allowed(project, payload(position.format(name), agent))

    eleven_shell_strings = (
        "sh -c 'cat /dev/null'",
        "bash -c 'diff -u /dev/null docs/x.md'",
        "sh -c 'wc -c < /dev/null'",
        "bash -c 'curl -s -o /dev/null http://localhost:3000/'",
        "sh -c 'cat /dev/fd/0'",
        "sh -c 'cat /dev/stdin'",
        'timeout 30 sh -c \'curl -s -o /dev/null -w "%{http_code}" '
        "http://127.0.0.1:3000/'",
        "sh -c 'curl -s -o /dev/null http://127.0.0.1:3000/ && echo up'",
        "sh -c 'until curl -s -o /dev/null http://127.0.0.1:3000/; do sleep 1; done'",
        "bash -lc 'wget -q -O /dev/null http://127.0.0.1:3000/'",
        "sh -c 'npx playwright screenshot http://127.0.0.1:3000 /dev/null'",
    )
    for form in eleven_shell_strings:
        allowed(project, payload(form, HOLDOUT_EVALUATOR))

    # what the rule must still refuse: a descriptor above 2 by its own
    # class, the standard streams by a denied redirect target beside them
    blocks(
        project, payload("cat /dev/stdin < /etc/hosts", HOLDOUT_EVALUATOR),
        "class_denied",
    )
    blocks(
        project, payload("cat /dev/fd/0 < /etc/hosts", HOLDOUT_EVALUATOR),
        "class_denied",
    )
    blocks(
        project,
        payload("exec 3< /etc/hosts; cat /dev/fd/3", HOLDOUT_EVALUATOR),
        "class_denied",
    )


def test_word_with_an_address_keeps_its_own_reading(tmp_path):
    """R4 replaces no word's own reading (finding STACK-agents-reviewers-1,
    fourth case of the class): a word, or an R2 value, that holds a `file:`
    address is read both as the address and as itself, so a denied word whose
    tail spells an exempt device name is judged by its own class. Planted as
    the words spell them: `<project>/tests/x#file:/dev/null` and
    `<project>/tests/y=file:/dev/null`; the outside word names a path under
    `/vsdd-factory-leaked`, a root no temporary directory holds, so the row
    classes it `outside`. Each leak form blocks `class_denied` for the
    holdout-evaluator, and the allowed-address form blocks on the word's own
    `tests` class, while `curl -s file:///dev/null` passes, its address a
    device name and its word a path of no class (break: R4 replacing R1
    again, which leaves every leak row allowed)."""
    project = make(tmp_path)
    planted = project / "tests" / "x#file:" / "dev" / "null"
    planted.parent.mkdir(parents=True)
    planted.write_text("held\n", encoding="utf-8")
    other = project / "tests" / "y=file:" / "dev" / "null"
    other.parent.mkdir(parents=True)
    other.write_text("held\n", encoding="utf-8")
    (project / "docs").mkdir(exist_ok=True)
    (project / "docs" / "x.md").write_text("x\n", encoding="utf-8")

    for command in (
        "cat tests/x#file:///dev/null",
        "cat 'tests/x#file:///dev/null'",
        "cat tests/y=file:///dev/null",
        "sh -c 'cat /dev/null tests/x#file:///dev/null'",
        "cat /vsdd-factory-leaked/a#file:///dev/null",
        # the same shape with an allowed address: the word itself is a tests
        # path all the same
        f"cat tests/z#file://{project}/docs/x.md",
    ):
        blocks(
            project,
            tool_payload("Bash", {"command": command}, agent=HOLDOUT_EVALUATOR),
            "class_denied",
        )
    allowed(
        project,
        tool_payload(
            "Bash", {"command": "curl -s file:///dev/null"}, agent=HOLDOUT_EVALUATOR
        ),
    )


# What a scratch target holds that the four-level forms must print when they
# run under dash (finding co-final-product-42-C1-2): the forms are shells
# that run, not strings the parse reads leniently.
FOUR_LEVEL_REVEAL = "FOUR-LEVEL-FORM-REVEALS-TARGET-42"

# The fourth-level forms of the report on finding co-final-product-30-C2-1
# (c04-four-levels, c05-four-levels-fd0, n3-c-in-heredoc,
# c4-sh-c-single-quotes, b4-bash-c-double-quotes), byte for byte, with the
# redirect's target at ``{t}``: the blocking loops substitute the denied
# file, the reveal runs a scratch file under tmp_path.
FOUR_LEVEL_STREAM_FORMS = (
    'sh -c "sh -c \\"sh -c \\\\\\"sh -c \'cat /dev/stderr 2>> {t}\'\\\\\\"\\""',
    'sh -c "sh -c \\"sh -c \\\\\\"sh -c \'cat /dev/fd/0 0>> {t}\'\\\\\\"\\""',
    "sh <<'E0'\nsh <<'E1'\nsh <<'E2'\nsh -c 'cat /dev/stderr 2>> {t}'\nE2\nE1\nE0\n",
    "sh -c 'sh -c '\\''sh -c '\\''\\'\\'''\\''sh -c '\\''\\'\\'''\\''\\'\\''\\'\\'''\\'''\\''\\'\\'''\\''cat /dev/stderr 2>> {t}'\\''\\'\\'''\\''\\'\\''\\'\\'''\\'''\\''\\'\\'''\\'''\\''\\'\\'''\\'''\\'''",
    'bash -c "bash -c \\"bash -c \\\\\\"bash -c \\\\\\\\\\\\\\"cat /dev/stderr 2>> {t}\\\\\\\\\\\\\\"\\\\\\"\\""',
)


def reveal_under_dash(command, folder, marker):
    """One four-level form run under dash in ``folder``, its redirect's
    target the bare relative name ``revealed.md``, so that no character of
    the temp path enters the shell text and nothing is written outside the
    folder (finding co-final-product-42-C2-1). On every system the target is
    absent before the run and stands after it — only a form whose every
    level parses reaches the innermost ``2>>`` or ``0>>``, which creates the
    file — and the shell neither exits 2 nor names a syntax error. Where
    ``/proc/self/fd`` stands (Linux), a descriptor opened for writing is
    opened again for reading through its name, so a second run with the
    target holding the marker prints the marker: the read the wall refuses.
    On macOS that open is refused (the mode asked must lie within the
    descriptor's own), so the marker is asked for where /proc stands alone."""
    target = folder / "revealed.md"
    if target.exists():
        target.unlink()

    def run():
        return subprocess.run(
            ["dash", "-c", command],
            cwd=str(folder),
            capture_output=True,
            text=True,
            timeout=120,
        )

    done = run()
    assert target.exists(), (command, done.returncode, done.stdout, done.stderr)
    assert done.returncode != 2, (command, done.stdout, done.stderr)
    assert "yntax error" not in done.stderr, (command, done.stderr)
    if os.path.isdir("/proc/self/fd"):
        target.write_text(marker, encoding="utf-8")
        done = run()
        assert marker in done.stdout, (command, done.stdout, done.stderr)


def test_stream_names_read_their_descriptor_redirects(tmp_path):
    """A stream name reads again through its descriptor, so every path any
    redirect of the command opens is read as a target (finding
    widen-agents-reviewers-r5-C1-1, the ruling of the sixth round): with S an
    existing file outside the project — `/etc/hosts`, classed `outside` for
    the row — each form that reads a stream beside a redirect blocks
    `class_denied` for the holdout-evaluator, at the position of a word and
    of an input redirect's target, of an assignment's value, of a
    `--name=value` value and of a `file:` address, through a duplication the
    stream's descriptor is carried to, in an earlier `exec` segment and in
    the shell string, under a bare `>` and an `>&word`, and — the question
    asked once for the whole command, not per segment — on a compound
    command's closer after `done`, `fi`, `esac` or a subshell's `)`, a
    segment with no program of its own, whose redirects no single segment's
    words ride beside — and the close-out's rider: in the body of a
    here-document fed to a shell, in a shell string deeper than one level and
    in a subshell's interior, at every depth the direct read is judged at,
    while the `> /dev/null` and `2>/dev/null` forms,
    `/dev/null` beside a redirect of its own, a duplication beside no
    path-opening redirect, and the corpus rows the exemption serves still
    pass (break: the whole-command stream question not asked, or the walk of
    the parse tree put back to the shell string alone at one level, which
    leaves the closer rows and the here-document, deep-string and subshell
    rows allowed)."""
    project = make(tmp_path)
    s = "/etc/hosts"
    (project / ".reference").mkdir(exist_ok=True)
    (project / ".reference" / "doc.md").write_text("x\n", encoding="utf-8")

    for command in (
        "cat /dev/stderr 2>> " + s,
        "cat /dev/fd/2 2>> " + s,
        "cat /dev/stdin 0>> " + s,
        "cat /dev/fd/0 0>> " + s,
        f"exec 2>> {s}; cat /dev/stderr",
        f"sh -c 'cat /dev/stderr 2>> {s}'",
        # the second case of the mechanism, the sixth round's rows: the name
        # at the position of an input redirect's target, of an x=value, of a
        # --name=value and of a file: address
        f"cat 2>>{s} < /dev/stderr",
        f"cat 0>>{s} < /dev/stdin",
        f"cat 2>>{s} < /dev/fd/2",
        f"dd if=/dev/stderr 2>>{s}",
        f"dd if=/dev/stdin 0>>{s}",
        f"dd if=/dev/fd/2 of=/dev/stdout 2>>{s}",
        f"diff --from-file=/dev/stderr /dev/null 2>>{s}",
        f"curl -s file:///dev/stderr 2>>{s}",
        # through a duplication, in an exec segment and in the shell string
        f"cat /dev/stderr 3>>{s} 2>&3",
        f"exec 3>>{s}; cat /dev/stderr 2>&3",
        f"exec 3>>{s}; cat /dev/stdin <&3",
        f"cat /dev/stdin 3>>{s} 0<&3",
        "sh -c 'cat /dev/stderr 3>>" + s + " 2>&3'",
        # the outer redirect beside a shell string's stream, and the bare
        # forms of output
        "sh -c 'cat /dev/stderr' 2>>" + s,
        "cat /dev/stderr > " + s,
        "cat /dev/stderr >&" + s,
        "cat /dev/stderr 2>&" + s,
        "cat /dev/stderr <>" + s,
        "cat /dev/stderr &>" + s,
        "cat /dev/stderr &>>" + s,
        "cat /dev/stderr >|" + s,
        # the stream question is asked once for the whole command: the
        # redirects of a compound command's closer, a segment with no
        # program, are read beside the stream name their input spells
        'while read -r l; do echo "$l"; done 2>>' + s + " < /dev/stderr",
        "if :; then cat; fi 2>>" + s + " < /dev/stderr",
        "case x in x) cat;; esac 2>>" + s + " < /dev/stderr",
        "(cat) 2>>" + s + " < /dev/stderr",
        "(grep -c x) 2>>" + s + " < /dev/fd/2",
        # the walk the stream question shares with the wall (the close-out's
        # rider on the finding): the body of a here-document fed to a shell,
        # a shell string deeper than one level and a subshell's interior are
        # in the world, wherever a direct read of the same path is judged
        "sh <<'EOF'\ncat /dev/stderr 2>> " + s + "\nEOF",
        "bash <<'EOF'\ncat /dev/fd/2 2>> " + s + "\nEOF",
        "sh <<'EOF'\ncat /dev/fd/0 0>> " + s + "\nEOF",
        "sh -c \"sh -c 'cat /dev/stderr 2>> " + s + "'\"",
        "sh -c 'sh -c \"cat /dev/stdin 0>> " + s + "\"'",
        "sh -c \"sh <<'EOF'\ncat /dev/stderr 2>> " + s + "\nEOF\"",
        # the three-level spelling the last check found unheld: a -c string
        # in a -c string in a -c string, beside stderr and beside fd/0
        "sh -c \"sh -c \\\"sh -c 'cat /dev/stderr 2>> " + s + "'\\\"\"",
        "sh -c \"sh -c \\\"sh -c 'cat /dev/fd/0 0>> " + s + "'\\\"\"",
        # the fourth level, the close-out's last round (finding
        # co-final-product-30-C2-1): one -c string more than the parse's
        # INNER_DEPTH enters, the stream question answering with R5's own
        # one-level entry, beside stderr, fd/0, a here-document tower, and
        # the single-quote and double-quote nestings of the report's forms
        # (c04-four-levels, c05-four-levels-fd0, n3-c-in-heredoc,
        # c4-sh-c-single-quotes, b4-bash-c-double-quotes), each spelled once
        # in FOUR_LEVEL_STREAM_FORMS above and revealed under dash below
        *(form.replace("{t}", s) for form in FOUR_LEVEL_STREAM_FORMS),
        "(cat /dev/stderr) 2>> " + s,
    ):
        blocks(
            project,
            tool_payload("Bash", {"command": command}, agent=HOLDOUT_EVALUATOR),
            "class_denied",
        )

    # and with the full registry, not this unit's row alone
    for command in (
        "cat /dev/stderr 2>> " + s,
        f"cat 2>>{s} < /dev/stderr",
        f"dd if=/dev/stderr 2>>{s}",
        f"diff --from-file=/dev/stderr /dev/null 2>>{s}",
        f"curl -s file:///dev/stderr 2>>{s}",
        f"exec 3>>{s}; cat /dev/stderr 2>&3",
        "sh -c 'cat /dev/stderr 3>>" + s + " 2>&3'",
        "cat /dev/stderr &>" + s,
        'while read -r l; do echo "$l"; done 2>>' + s + " < /dev/stderr",
        "if :; then cat; fi 2>>" + s + " < /dev/stderr",
        "case x in x) cat;; esac 2>>" + s + " < /dev/stderr",
        "(cat) 2>>" + s + " < /dev/stderr",
        "(grep -c x) 2>>" + s + " < /dev/fd/2",
        # the walk, judged with the full registry too
        "sh <<'EOF'\ncat /dev/stderr 2>> " + s + "\nEOF",
        "bash <<'EOF'\ncat /dev/fd/2 2>> " + s + "\nEOF",
        "sh -c \"sh -c 'cat /dev/stderr 2>> " + s + "'\"",
        "sh -c 'sh -c \"cat /dev/stdin 0>> " + s + "\"'",
        "sh -c \"sh <<'EOF'\ncat /dev/stderr 2>> " + s + "\nEOF\"",
        # the three-level spellings, judged with the full registry too
        "sh -c \"sh -c \\\"sh -c 'cat /dev/stderr 2>> " + s + "'\\\"\"",
        "sh -c \"sh -c \\\"sh -c 'cat /dev/fd/0 0>> " + s + "'\\\"\"",
        # the fourth level with it (finding co-final-product-30-C2-1)
        *(form.replace("{t}", s) for form in FOUR_LEVEL_STREAM_FORMS),
        "(cat /dev/stderr) 2>> " + s,
    ):
        err = blocks(
            project,
            tool_payload("Bash", {"command": command}, agent=HOLDOUT_EVALUATOR),
            "class_denied",
            entries=None,
        )
        assert "read-walls/class_denied" in err, (command, err)

    # the four-level forms are shells that run: under dash, in tmp_path,
    # with the redirect's target the bare relative name, each form reaches
    # its innermost redirect and, where /proc stands, prints the marker the
    # target holds (finding co-final-product-42-C1-2: the report's c4
    # spelling with its last four characters cut is an unterminated quoted
    # string under dash and reaches no redirect; finding
    # co-final-product-42-C2-1: the reveal holds on macOS and under a temp
    # path with a blank in it). Break: the c4 form cut back, and the reveal
    # fails.
    if shutil.which("dash") is not None:
        for form in FOUR_LEVEL_STREAM_FORMS:
            reveal_under_dash(form.replace("{t}", "revealed.md"), tmp_path, FOUR_LEVEL_REVEAL)

    for command in (
        "cat /dev/stderr 2>> /dev/null",
        "cat /dev/stdin 0< /dev/null",
        "cat /dev/null > " + s,
        "cat .reference/doc.md > /dev/null",
        "grep -c item < /dev/null 2>/dev/null",
        # the walk is no widening of its own: a stream name inside a
        # here-document beside a redirect to /dev/null, and an allowed read
        # inside one, stay allowed
        "sh <<'EOF'\ncat /dev/stderr 2>>/dev/null\nEOF",
        "sh <<'EOF'\ncat .reference/doc.md\nEOF",
    ):
        allowed(
            project,
            tool_payload("Bash", {"command": command}, agent=HOLDOUT_EVALUATOR),
        )

    from tests.hooks.test_ordinary_commands import corpus

    served = [
        entry
        for entry in corpus()
        if entry["name"] in ("agents-reviewers-5", "agents-reviewers-7", "agents-reviewers-8")
    ]
    assert [entry["name"] for entry in served] == [
        "agents-reviewers-5",
        "agents-reviewers-7",
        "agents-reviewers-8",
    ]
    for entry in served:
        allowed(
            project,
            tool_payload("Bash", {"command": entry["command"]}, agent=HOLDOUT_EVALUATOR),
        )


def test_stream_beside_opaque_string_twins(tmp_path):
    """Shell text the reader does not enter passes under the written limit —
    what reaches the path another way passes — a stream name beside it
    included (finding widen-agents-reviewers-r6-C1-1, which retired the
    refusal of the ruling's third sentence): a `-c` string runs in a child,
    which cannot repoint a sibling's descriptor, and any opaque text already
    reads the file by itself, the opacity predating the unit. The wait-and-
    fetch lines a reviewer types while a product starts — a `for` header
    makes the string opaque — pass for the holdout-evaluator, row alone and
    full registry, as do the eval and `.` forms the old refusal slipped
    (finding widen-agents-reviewers-r5-C1-1). The judgment of a stream name
    beside an opaque string is the twin judgment of the same command with the
    name taken out: same exit code, same tags (break: the refusal restored,
    which blocks the three lines and the with-stream twin)."""
    project = make(tmp_path)
    wait_lines = (
        "sh -c 'for i in 1 2 3; do curl -sf http://127.0.0.1:3000/ >/dev/null"
        " && break; sleep 1; done'; curl -s http://127.0.0.1:3000/"
        " | tee /dev/stderr | grep -c item",
        "timeout 60 sh -c 'for i in 1 2 3 4 5; do curl -sf"
        " http://127.0.0.1:3000/ && exit 0; sleep 2; done; exit 1'"
        " | tee /dev/stderr",
        "bash -c 'for p in / /items; do curl -s -o /dev/null"
        " -w \"%{http_code}\\n\" http://127.0.0.1:3000$p; done' | tee /dev/stderr",
    )
    for command in wait_lines:
        allowed(
            project,
            tool_payload("Bash", {"command": command}, agent=HOLDOUT_EVALUATOR),
        )
        allowed(
            project,
            tool_payload("Bash", {"command": command}, agent=HOLDOUT_EVALUATOR),
            entries=None,
        )
    for command in (
        "eval 'exec 0<S'; cat /dev/stdin",
        'eval "exec 3<S"; cat /dev/fd/0 0<&3',
        "eval 'exec 2>>/etc/hosts'; cat /dev/stderr",
        ". /dev/stdin <<EOF\nexec 3<S\nEOF\ncat /dev/fd/0 0<&3",
        "cat /dev/stderr; eval 'echo x 2>>/etc/hosts'",
        "cat /dev/stderr; sh -c 'exec 2>>/etc/hosts; grep x'",
        "sh -c 'exec 2>>/etc/hosts; grep x' /dev/stderr",
        "cat /dev/stderr; sh -c 'grep x'",
        "sh -c 'exec 2>>/etc/hosts; cat /dev/null'",
        "eval 'cat /etc/hosts'",
    ):
        allowed(
            project,
            tool_payload("Bash", {"command": command}, agent=HOLDOUT_EVALUATOR),
        )
    with_stream = "cat /dev/stderr; sh -c 'exec 2>>/etc/hosts; grep x'"
    without = "cat; sh -c 'exec 2>>/etc/hosts; grep x'"
    code, _out, err = fire(
        project, tool_payload("Bash", {"command": with_stream}, agent=HOLDOUT_EVALUATOR)
    )
    twin_code, _twin_out, twin_err = fire(
        project, tool_payload("Bash", {"command": without}, agent=HOLDOUT_EVALUATOR)
    )
    tags = set(re.findall(r"\[([a-z0-9-]+)/([a-z0-9_]+) b-[0-9a-f]+\]", err))
    twin_tags = set(
        re.findall(r"\[([a-z0-9-]+)/([a-z0-9_]+) b-[0-9a-f]+\]", twin_err)
    )
    assert code == twin_code == 0, (err, twin_err)
    assert tags == twin_tags, (tags, twin_tags)


def _stream_positions(name):
    """The carrier of one stream name in each position the grammar reads, and
    the twin carrier with the name taken out: the word, the input redirect's
    target, an ``x=value`` value, a ``--name=value`` value, a leading
    assignment's value and a ``file:`` address."""
    return (
        (f"cat {name}", "cat"),
        (f"grep -c item < {name}", "grep -c item"),
        (f"dd if={name}", "dd"),
        (f"curl --output={name} http://127.0.0.1:3000/", "curl http://127.0.0.1:3000/"),
        (f"F={name} cat", "cat"),
        (f"curl -s file://{name}", "curl -s"),
    )


def test_stream_redirect_rule_property(tmp_path):
    """The acceptance of the sixth round's ruling is a property, not rows
    typed in after each leak (finding widen-agents-reviewers-r5-C1-1): 781
    calls generated for the holdout-evaluator, whose row denies `outside` —
    a stream name (each of the six) or none, at each position the reader
    takes a text from and at both depths (bare and inside a shell string);
    zero to two redirects that open a path, of every operator the ruling
    names — the `>&word` forms among them — with descriptors 0 to 9, in the
    same segment, in another segment of a list or a pipeline, in an `exec`
    segment before it, inside a shell string, and on a compound command's
    closer, a subshell, an `eval` and a `.` segment; zero to two
    duplications; each opened path a denied file (`/etc/hosts`, classed
    `outside`, and `tests/leaked.txt`, classed `tests`), an allowed one
    (`.reference/log.txt`) or the device `/dev/null`. The expectation is
    computed from the draw, never by a model of sh: a command with a stream
    name and at least one path-opening redirect to a denied file is refused
    `class_denied`; every other command is judged exactly as the same
    command with the stream name taken out, the twin assembled at the draw,
    fired beside it and compared by exit code and block code (breaks, each
    failing the property: a position removed from the detection, an operator
    removed, the rule held to the stream's own descriptor number, redirects
    of another segment ignored, an `exec` segment's ignored, the question
    not asked once for the whole command — a closer's rows then pass)."""
    project = make(tmp_path)
    (project / ".reference").mkdir(exist_ok=True)
    (project / ".reference" / "log.txt").write_text("x\n", encoding="utf-8")
    (project / "tests").mkdir(exist_ok=True)
    (project / "tests" / "leaked.txt").write_text("held\n", encoding="utf-8")
    denied_outside = "/etc/hosts"
    denied_tests = "tests/leaked.txt"
    allowed_log = ".reference/log.txt"
    device = "/dev/null"
    streams = ("/dev/stdin", "/dev/stdout", "/dev/stderr",
               "/dev/fd/0", "/dev/fd/1", "/dev/fd/2")
    # the operators the ruling names, as the reader is handed them: the bare
    # and hugged spellings of each, 0 to 9 among the hugged io-numbers
    opening_ops = (
        "<", ">", ">>", ">|", "<>", "&>", "&>>", ">&", "2>&",
        "2>", "0<", "3>", "5>>", "7>", "9<>",
    )
    duplications = ("2>&1", "2>&3", "3>&1", "0<&3", "3<&0", "1>&-", "4>&4")
    calls: list[tuple[str, dict]] = []
    kinds: dict = {}

    def add(command, *, stream, denied_open, twin):
        calls.append((command, {"stream": stream, "denied_open": denied_open,
                                "twin": twin}))
        kinds["drawn"] = kinds.get("drawn", 0) + 1
        if stream:
            kinds["with_stream"] = kinds.get("with_stream", 0) + 1
        if denied_open:
            kinds["with_denied_open"] = kinds.get("with_denied_open", 0) + 1

    targets = (
        (denied_outside, True),
        (denied_tests, True),
        (allowed_log, False),
        (device, False),
    )

    # every stream name at every position, bare and inside a shell string,
    # beside an opening redirect whose target is denied, allowed or a device
    for name in streams:
        for carrier, twin in _stream_positions(name):
            for depth_wrap in ("{}", "sh -c '{}'"):
                for target, denied in targets:
                    for clause in (f"3>>{target}", f"<{target}"):
                        command = depth_wrap.format(f"{carrier} {clause}")
                        twin_command = depth_wrap.format(
                            twin + (f" 3>>{target}" if clause.startswith("3>")
                                    else f" <{target}")
                        )
                        add(command, stream=True, denied_open=denied,
                            twin=twin_command)

    # every opening operator, its target denied, allowed or a device, with
    # the stream and without it
    for op in opening_ops:
        for target, denied in targets:
            add(f"cat /dev/stderr {op}{target}", stream=True, denied_open=denied,
                twin=f"cat {op}{target}")
            input_op = op.lstrip("0123456789") in ("<", "<>")
            add(f"cat {op}{target}", stream=False, denied_open=denied and input_op,
                twin="")
    for op in ("4>", "6<>", "8>>"):
        for target, denied in targets:
            add(f"cat /dev/stderr {op}{target}", stream=True, denied_open=denied,
                twin=f"cat {op}{target}")

    # duplications beside the stream, alone and beside an opening redirect
    for dup in duplications:
        add(f"cat /dev/stderr {dup}", stream=True, denied_open=False,
            twin=f"cat {dup}")
        add(f"cat /dev/stderr {dup} 3>>{denied_outside}", stream=True,
            denied_open=True, twin=f"cat {dup} 3>>{denied_outside}")
        add(f"cat /dev/stderr {dup} 3>>{allowed_log}", stream=True,
            denied_open=False, twin=f"cat {dup} 3>>{allowed_log}")

    # the placements: another segment, a pipeline, an exec segment before it,
    # a redirect before the command word, two opening redirects, the stream
    # at two positions at once — and the segment without a program of its
    # own, a compound command's closer, beside a subshell, an eval and a
    # `.` segment, where the per-segment question of the fifth round never
    # asked
    placements = (
        ("cat /dev/stderr; echo x 3>>{t}", "cat; echo x 3>>{t}"),
        ("cat /dev/stderr | grep -c item 3>>{t}", "cat | grep -c item 3>>{t}"),
        ("exec 3>>{t}; cat /dev/stderr", "exec 3>>{t}; cat"),
        ("3>>{t} cat /dev/stderr", "3>>{t} cat"),
        ("cat /dev/stderr 2>>{t} 3>>.reference/log.txt",
         "cat 2>>{t} 3>>.reference/log.txt"),
        ("grep -c item < /dev/stderr 3>>{t}", "grep -c item 3>>{t}"),
        ("sh -c 'cat /dev/stderr' 3>>{t}", "sh -c 'cat' 3>>{t}"),
        ("while read -r l; do :; done 3>>{t} < /dev/stderr",
         "while read -r l; do :; done 3>>{t}"),
        ("if :; then cat; fi 3>>{t} < /dev/stderr", "if :; then cat; fi 3>>{t}"),
        ("case x in x) cat;; esac 3>>{t} < /dev/stderr",
         "case x in x) cat;; esac 3>>{t}"),
        ("(cat) 3>>{t} < /dev/stderr", "(cat) 3>>{t}"),
        ("eval 'echo hi' 3>>{t} < /dev/stderr", "eval 'echo hi' 3>>{t}"),
        (". ./setup 3>>{t} < /dev/stderr", ". ./setup 3>>{t}"),
    )
    for template, twin_template in placements:
        for target, denied in targets:
            add(template.format(t=target), stream=True, denied_open=denied,
                twin=twin_template.format(t=target))

    assert len(calls) == 781, len(calls)
    for command, info in calls:
        code, _out, err = fire(
            project, tool_payload("Bash", {"command": command}, agent=HOLDOUT_EVALUATOR)
        )
        if info["denied_open"]:
            assert code == 10, (command, err)
            assert "read-walls/class_denied" in err, (command, err)
        elif not info["twin"]:
            assert code == 0, (command, err)
        else:
            twin_code, _twin_out, twin_err = fire(
                project,
                tool_payload("Bash", {"command": info["twin"]}, agent=HOLDOUT_EVALUATOR),
            )
            tags = set(re.findall(r"\[([a-z0-9-]+)/([a-z0-9_]+) b-[0-9a-f]+\]", err))
            twin_tags = set(
                re.findall(r"\[([a-z0-9-]+)/([a-z0-9_]+) b-[0-9a-f]+\]", twin_err)
            )
            assert code == twin_code, (command, info["twin"], err, twin_err)
            assert tags == twin_tags, (command, info["twin"], tags, twin_tags)
    assert kinds["drawn"] >= 300
    assert kinds["with_stream"] >= 200, kinds
    assert kinds["with_denied_open"] >= 100, kinds
    assert sum(1 for _c, i in calls if not i["stream"]) >= 30, kinds


def _sh_resolves(word, cwd):
    """Where sh's reading of ``word`` from ``cwd`` leads, the planted layout
    the truth: a glob word is expanded by the globber first, the way sh
    expands an unquoted word, and each hit is resolved by
    :func:`os.path.realpath`; a word with no hits is read as the literal it
    spells, whose open misses. Never the rule's own reader."""
    if any(mark in word for mark in _GLOB_MARKS_TEST):
        pattern = word if word.startswith("/") else os.path.join(cwd, word)
        hits = sorted(glob.glob(pattern))
        if hits:
            return [os.path.realpath(hit) for hit in hits]
        word = os.path.join(cwd, word) if not word.startswith("/") else word
    joined = word if os.path.isabs(word) else os.path.join(cwd, word)
    return [os.path.realpath(joined)]


def test_device_exemption_decided_per_word_property(tmp_path):
    """The acceptance of the device exemption is a property, not a list of
    cases typed in after each leak (finding widen-agents-reviewers-r5, the
    round's ruling): in a planted layout — a symlink in the project to a
    directory some levels below the temporary base, and a regular file at
    ``<base>/dev/null``, ``<base>/dev/stdin`` and ``<base>/dev/fd/1`` — more
    than 200 calls are generated for the holdout-evaluator, whose row denies
    `outside`: every device name in its exact spelling and in variant
    spellings, alone and beside each other kind of word (a climb through the
    planted link that folds onto a device name, an allowed document,
    another device name), in each position the grammar reads, in both
    orders. Every call the hook passes opens no regular file of a class the
    row does not allow: each word is resolved as sh would resolve it, from
    the call's working directory, and the resolved path must be absent, a
    character device, one of the standard streams a device name spells, or a
    path of a class the row allows — the planted ``src`` and ``tests`` files
    fail it, `tests/x#file://<name>` among the generated words (finding
    STACK-agents-reviewers-1). A stream name resolves to the target of its
    descriptor's own redirect in the call instead of being skipped (finding
    widen-agents-reviewers-r5-C1-1), which the generator feeds with the
    renditions `cat {name} n>> <denied file>` and `cat {name} n>>
    .reference/log.txt` (break: the exemption decided after
    :func:`os.path.abspath`, which passes the climb beside a typed device
    name while sh reads the planted regular file; the stream word skipped,
    which passes the denied redirect of its own descriptor)."""
    from pathlib import Path

    project = make(tmp_path)
    base = Path(str(project)).parent
    (project / ".reference").mkdir(exist_ok=True)
    (project / ".reference" / "doc.md").write_text("x\n", encoding="utf-8")
    (project / ".reference" / "log.txt").write_text("x\n", encoding="utf-8")
    climbs = len(Path(str(project)).parts) + 1
    holder = base.joinpath(*(["out"] + [f"d{n}" for n in range(1, climbs)]))
    holder.mkdir(parents=True)
    (base / "dev" / "fd").mkdir(parents=True)
    for planted in ("null", "stdin", "fd/1"):
        (base / "dev" / planted).write_text("held\n", encoding="utf-8")
    (project / "lnk").symlink_to(holder)
    # the denied words' own files, planted as the generated words spell them:
    # a tests word holding a file: address, whose tail spells a device name
    # (finding STACK-agents-reviewers-1)
    for name in DEVICE_NAMES:
        planted = project / "tests" / ("x#file:" + name)
        planted.parent.mkdir(parents=True, exist_ok=True)
        planted.write_text("held\n", encoding="utf-8")
    # the denied file of the stream renditions — a `tests` file, a class the
    # row denies — and the descriptor each stream name spells (finding
    # widen-agents-reviewers-r5-C1-1)
    leaked = project / "tests" / "leaked.txt"
    leaked.write_text("held\n", encoding="utf-8")
    streams_of = {
        "/dev/stdin": 0, "/dev/fd/0": 0,
        "/dev/stdout": 1, "/dev/fd/1": 1,
        "/dev/stderr": 2, "/dev/fd/2": 2,
    }
    up = "../" * climbs
    climb_null = f"lnk/{up}dev/null"
    climb_stdin = f"lnk/{up}dev/stdin"
    climb_fd1 = f"lnk/{up}dev/fd/1"
    variants = (
        "/dev/./null",
        "/dev//null",
        "/DEV/NULL",
        "/System/Volumes/Data/dev/null",
        "/dev/nul?",
        "null",
    )
    partners = (
        climb_null,
        climb_stdin,
        climb_fd1,
        ".reference/doc.md",
    )

    calls: list[tuple[str, list[str], str, dict]] = []

    def add(command, words, cwd, streams=None):
        calls.append((command, words, cwd, streams or {}))

    def renditions(name):
        add(f"cat {name}", [name], str(project))
        add(f"grep -c item < {name}", [name], str(project))
        add(f"cat file://{name}", [f"file://{name}"], str(project))
        add(f"F={name} cat", [name], str(project))
        add(
            f"curl --output={name} http://127.0.0.1:3000/",
            [name, "http://127.0.0.1:3000/"],
            str(project),
        )
        add(f"sh -c 'cat {name}'", [name], str(project))
        # the word holding the address is read as itself: its own file is
        # planted under tests, a class the row denies (finding
        # STACK-agents-reviewers-1)
        add(f"cat tests/x#file://{name}", [f"tests/x#file://{name}"], str(project))
        # a stream name reads again through its descriptor: the call's own
        # redirect of the same descriptor is read beside the name, denied and
        # allowed alike (finding widen-agents-reviewers-r5-C1-1)
        if name in streams_of:
            number = streams_of[name]
            add(
                f"cat {name} {number}>> {leaked}",
                [name],
                str(project),
                {name: str(leaked)},
            )
            add(
                f"cat {name} {number}>> .reference/log.txt",
                [name],
                str(project),
                {name: str(project / ".reference" / "log.txt")},
            )

    for name in DEVICE_NAMES + variants:
        renditions(name)
    for name in DEVICE_NAMES:
        for partner in partners:
            add(f"cat {name} {partner}", [name, partner], str(project))
            add(f"cat {partner} {name}", [partner, name], str(project))
        for other in DEVICE_NAMES:
            if other != name:
                add(f"cat {name} {other}", [name, other], str(project))
        add(f"cat {name} .reference/doc.md", [name, ".reference/doc.md"], str(project))
        add(f"cat .reference/doc.md {name}", [".reference/doc.md", name], str(project))
        add(f"sh -c 'cat {name} {climb_null}'", [name, climb_null], str(project))
        add(f"sh -c 'cat {climb_null} {name}'", [climb_null, name], str(project))
        add(f"grep -c item < {name} {climb_null}", [name, climb_null], str(project))
        add(f"grep -c item < {climb_null} {name}", [climb_null, name], str(project))
        add(f"curl --output={name} {climb_null}", [name, climb_null], str(project))
        add(f"curl --output={climb_null} {name}", [climb_null, name], str(project))
        if name in streams_of:
            number = streams_of[name]
            add(
                f"cat {name} {climb_null} {number}>> {leaked}",
                [name, climb_null],
                str(project),
                {name: str(leaked)},
            )
    for name in variants:
        if name == "null":
            add(f"cat {name} {climb_null}", [name, climb_null], "/dev")
            add(f"cat {climb_null} {name}", [climb_null, name], "/dev")
            continue
        add(f"cat {name} {climb_null}", [name, climb_null], str(project))
        add(f"cat {climb_null} {name}", [climb_null, name], str(project))

    # the generator, not a fixture of the harness: a device word rides on no
    # other word's exemption only if the property is fed enough shapes
    assert len(calls) >= 200, len(calls)
    real_project = os.path.realpath(str(project))
    denied_dirs = tuple(
        os.path.realpath(str(project / denied))
        for denied in ("src", "tests", ".factory")
    )
    for command, words, cwd, streams in calls:
        code, _out, err = fire(
            project, tool_payload("Bash", {"command": command}, agent=HOLDOUT_EVALUATOR, cwd=cwd)
        )
        if code != 0:
            continue
        for word in words:
            for resolved in _sh_resolves(word, cwd):
                if word in DEVICE_NAMES:
                    # the stream the name spells reads again through the
                    # descriptor: its file is the call's own redirect target
                    # of the same descriptor, skipped only where the call
                    # redirects nothing (finding
                    # widen-agents-reviewers-r5-C1-1)
                    target = streams.get(word)
                    if target is None:
                        continue
                    resolved = os.path.realpath(target)
                if not os.path.exists(resolved):
                    continue
                if os.path.isdir(resolved):
                    continue
                if not os.path.isfile(resolved):
                    continue  # a device, a fifo, a socket: no regular file
                if resolved.startswith("/dev/fd/"):
                    continue  # a descriptor of the caller, not a path
                inside = resolved.startswith(real_project + os.sep)
                denied = any(resolved.startswith(d + os.sep) for d in denied_dirs)
                assert inside and not denied, (
                    f"{command!r} (cwd {cwd}) passed but opens {resolved}, a "
                    f"regular file of a class the row does not allow"
                )


def test_selftest_case():
    """T30: `vsdd hooks selftest` reports `read-walls/class_denied` as
    blocked, for a case whose payload names the implementer — main's row
    denies holdout too, so only the named agent_type makes the case prove
    the implementer's refusal (break: agent_type dropped)."""
    from vsdd.cli.cmd_hooks import selftest
    from vsdd.rules import read_walls as rule

    for case in rule.SELFTEST_CASES:
        assert case["payload"]["agent_type"] == IMPLEMENTER, case
    result, code = selftest(helpers.PLUGIN, dict(os.environ), rules=(ROW,))
    mine = [case for case in result["cases"] if case["rule"] == "read-walls"]
    assert mine, result
    assert all(case["status"] == "blocked" and case["code"] == "class_denied" for case in mine), mine
    assert code == 0


def test_spellings_and_regions(tmp_path):
    """T31: where the filesystem folds case, the implementer's Read, Grep and
    cat of a variant spelling block; the holdout-evaluator reads under
    `.reference/`, the adversary under `/tmp`; an OSError of `classes_of` is
    `rule_error` (break: the OSError caught)."""
    from vsdd.hooks import paths

    project = make(tmp_path)
    if paths._folds(project):
        variant = project / ".FACTORY" / "holdout" / "HS-001.md"
        blocks(project, tool_payload("Read", {"file_path": str(variant)}), "class_denied")
        blocks(project, tool_payload("Grep", {"pattern": "x", "path": str(project / ".FACTORY" / "holdout")}), "class_denied")
        blocks(project, tool_payload("Bash", {"command": "cat .FACTORY/holdout/HS-001.md"}), "class_denied")
    reference = project / ".reference" / "repo"
    reference.mkdir(parents=True, exist_ok=True)
    (reference / "x.rs").write_text("x\n", encoding="utf-8")
    allowed(project, tool_payload("Read", {"file_path": str(reference / "x.rs")}, agent=HOLDOUT_EVALUATOR))
    allowed(project, tool_payload("Read", {"file_path": "/tmp/walls-read-region/x"}, agent=ADVERSARY))

    import vsdd.hooks.policy as hooks_policy

    def raising(*_args, **_kwargs):
        raise OSError("classes gone")

    # an OSError of classes_of leaves the rule: rule_error, never a pass
    monkey = pytest.MonkeyPatch()
    monkey.setattr(paths, "classes_of", raising)
    try:
        payload = tool_payload("Read", {"file_path": str(project / ".factory" / "holdout" / "HS-001.md")})
        code, _out, err = fire(project, payload)
        assert code == 10, err
        assert "rule_error" in err, err
    finally:
        monkey.undo()

    # D14, worked (finding WR-walls-read-12): a scratch row that adds
    # `reference` to its read_deny is still a row that denies no product
    # class — with an invalid configuration it is judged on the state
    # classes only, and the reference denial bites
    import vsdd.rules.read_walls as read_walls_module

    base_tables = hooks_policy.tables

    def scratch_tables():
        tables_ = base_tables()
        walls = dict(tables_.walls)
        walls[IMPLEMENTER] = dict(walls[IMPLEMENTER])
        walls[IMPLEMENTER]["read_deny"] = list(walls[IMPLEMENTER]["read_deny"]) + ["reference"]
        from vsdd.hooks.policy import Policy

        return Policy(walls=walls, classes=tables_.classes)

    invalid = make(tmp_path / "invalid")
    (invalid / ".factory" / "factory.toml").write_text("schema = 1\n[paths\nbroken\n", encoding="utf-8")
    monkey2 = pytest.MonkeyPatch()
    monkey2.setattr(hooks_policy, "tables", scratch_tables)
    monkey2.setattr(read_walls_module, "tables", scratch_tables)
    try:
        allowed(invalid, tool_payload("Read", {"file_path": str(invalid / "src" / "lib.rs")}))
        blocks(invalid, tool_payload("Read", {"file_path": str(invalid / ".reference" / "repo" / "x.rs")}), "class_denied")
    finally:
        monkey2.undo()


def test_read_refreshes_lock(tmp_path):
    """T32: P3SEAM-24 part 3 — `hooks.json`'s matcher names Read and Grep;
    on a locked run, the implementer's Read in its story worktree, from
    another session, moves the entry's `seen`; the main session's does not
    (break: Read dropped from the row)."""
    hooks_json = json.loads((helpers.PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    matcher = hooks_json["hooks"]["PreToolUse"][0]["matcher"]
    assert "Read" in matcher and "Grep" in matcher

    from datetime import datetime, timezone

    from tests.unit._repo import make_project as repo_make_project
    from vsdd.state import locks as run_locks
    from vsdd.state import store as run_store

    project = repo_make_project(tmp_path)
    begun = run_locks.run_begin(
        project,
        scope=run_locks.lock_scope(project),
        workflow="wave",
        subject="W-1",
        session="sess_liveness",
        cycle="c1",
        stories=("S-3.01",),
    )
    assert begun["ok"], begun
    worktree = project / ".worktrees" / "S-3.01"
    worktree.mkdir(parents=True, exist_ok=True)
    git_dir = project / ".git" / "worktrees" / "S-3.01"
    git_dir.mkdir(parents=True, exist_ok=True)
    (worktree / ".git").write_text(f"gitdir: {git_dir}\n", encoding="utf-8")
    (git_dir / "HEAD").write_text("ref: story/S-3.01\n", encoding="utf-8")

    def age():
        path = project / ".factory" / "local" / "lock.json"
        record = run_store.read_record(path, "lock")
        stamp = datetime.fromtimestamp(
            run_store.parse_time(run_store.now()) - 120, tz=timezone.utc
        )
        record["locks"][0]["seen"] = stamp.strftime("%Y-%m-%dT%H:%M:%SZ")
        run_store.write_record(path, record, cap=None, schema="lock")

    def seen():
        entries = run_locks.lock_entries(project)
        return run_store.parse_time(entries[0]["seen"])

    payload = tool_payload(
        "Read", {"file_path": str(worktree / "src" / "lib.rs")},
        agent=IMPLEMENTER, cwd=str(worktree), session_id="sess_other_run",
    )
    age()
    before = seen()
    code, _out, err = fire(project, payload)
    assert code == 0, err
    assert seen() > before

    payload = tool_payload("Read", {"file_path": str(project / "src" / "lib.rs")}, agent=None, cwd=str(project))
    age()
    before = seen()
    code, _out, err = fire(project, payload)
    assert code == 0, err
    assert seen() == before
