"""The read-walls rule through the hook runner (plan wave-1 walls-read.md 7,
T10 to T21 and T27 to T32; T22 is the corpus, T23 the scenario text, T24 to
T26 the stop). Every call but the corpus and the case tables runs with
``entries=`` naming this unit's row; a block is asserted by its tag."""

from __future__ import annotations

import json
import os
import shlex

import pytest

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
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
    payload.update(fields)
    return payload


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
    for glob_pattern in ("*.rs", "**/*.md"):
        allowed(project, tool_payload("Grep", {"pattern": "x", "glob": glob_pattern}, agent=None, cwd=str(project)))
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
    assert "Add the line .factory/ to .git/info/exclude" in err, err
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


def test_spike_row_refused(tmp_path, monkeypatch):
    """T21: a spike row's project path is blocked; `tmp` and the plugin
    pass (break: `_spike_block` removed). The fake temp root keeps the
    project, which pytest parks under the system temporary directory, out of
    `tmp`."""
    import tempfile as tempfile_

    fake_tmp = tmp_path / "temproot"
    fake_tmp.mkdir()
    monkeypatch.setattr(tempfile_, "tempdir", str(fake_tmp))
    project = make(tmp_path)
    blocks(project, tool_payload("Read", {"file_path": str(project / "src" / "lib.rs")}, agent=SPIKE_RUNNER), "spike_walls_unbuilt")
    allowed(project, tool_payload("Read", {"file_path": str(fake_tmp / "walls-read-spike" / "x")}, agent=SPIKE_RUNNER))
    allowed(project, tool_payload("Read", {"file_path": str(helpers.PLUGIN / "py" / "cli.py")}, agent=SPIKE_RUNNER))
    # a spike Glob that climbs out of a wildcard component is refused with
    # the climb reason before the spike branch judges where it starts
    # (finding widen-walls-read-r3-C2-1; break: the climb check placed after
    # the spike branch)
    for pattern in (
        "*/../../../proj/factory-project/.factory/holdout/*.md",
        "**/../../../proj/factory-project/.factory/holdout/*.md",
    ):
        err = blocks(
            project,
            tool_payload("Glob", {"path": str(fake_tmp / "a"), "pattern": pattern}, agent=SPIKE_RUNNER),
            "spike_walls_unbuilt",
        )
        assert "climbs with .." in err, err
    # the climb built by a brace standing beside a literal '.': the
    # expansion climbs where the text holds no '..' (finding
    # WR-walls-read-C1-3; break: the expansion skipped)
    err = blocks(
        project,
        tool_payload(
            "Glob",
            {"path": str(fake_tmp / "a"), "pattern": "*/{.,x}./{.,x}./" + project.name + "/.factory/holdout/*.md"},
            agent=SPIKE_RUNNER,
        ),
        "spike_walls_unbuilt",
    )
    assert "climbs with .." in err, err
    # an unbalanced brace, or a rest past the expansion cap, is refused in
    # the braces sentence, not the climb's — the pattern holds no '..' the
    # spike branch could name (finding fix-walls-read-C2-1; break: the
    # climb sentence kept on the spike branch)
    nine_groups = "/".join(["{a,b}"] * 9) + "/*.md"
    for pattern in ("/tmp/*.{rs,toml", nine_groups):
        err = blocks(
            project,
            tool_payload("Glob", {"path": str(fake_tmp / "a"), "pattern": pattern}, agent=SPIKE_RUNNER),
            "spike_walls_unbuilt",
        )
        assert "braces cannot be read" in err, err
        assert "climbs with .." not in err, err
    # a search root spelled through a linked component is judged at its
    # physical form, where the '..' binds to the link's target: the lexical
    # spelling stays inside tmp and the physical form is in the state
    # directory (finding fix-walls-read-C1-1; break: the spike branch given
    # forms[0] alone)
    (fake_tmp / "a").mkdir()
    (fake_tmp / "a" / "l").symlink_to(project / ".factory" / "stories")
    for path_field, pattern in (
        (str(fake_tmp / "a" / "l" / ".." / "holdout"), "*.md"),
        (str(fake_tmp / "a"), "l/../holdout/*.md"),
    ):
        blocks(
            project,
            tool_payload("Glob", {"path": path_field, "pattern": pattern}, agent=SPIKE_RUNNER),
            "spike_walls_unbuilt",
        )
    # the row's Read through the same link: the typed physical form is given
    # beside the lexical target, whose spelling has popped the '..' before
    # the link could bind (finding fix-walls-read-C1-4; break: the lexical
    # target alone)
    blocks(
        project,
        tool_payload("Read", {"file_path": str(fake_tmp / "a" / "l" / ".." / "holdout" / "HS-001.md")}, agent=SPIKE_RUNNER),
        "spike_walls_unbuilt",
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
