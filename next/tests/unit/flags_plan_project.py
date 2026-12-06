"""The flags-plan project (plan widen/wave-3/flags-plan.md 2, test
support): the planning-gate project with a flag proposal — the toolchain
file's ``[flags]`` table, the decision record F-CHOICE's headings demand and
the four contract stories — and the commits on the integration branch the
scans read.

Everything runs through the real stores and the real git; no stand-in of
another unit is copied here (ORDER rule 4).
"""

from __future__ import annotations

import tomllib
from pathlib import Path

from . import state_fixtures
from ._repo import set_keys
from .gate_plan_project import project as _base_project
from .gate_plan_project import story_md
from .state_fixtures import spec_file

TOOLCHAIN_REL = ".factory/specs/architecture/toolchain.toml"
ADR_REL = ".factory/specs/architecture/decisions/ADR-010.md"
ADR = "ADR-010"

_PROPOSAL_TABLE = {
    "enabled": True,
    "detected": False,
    "source": "named",
    "decision": ADR,
    "standard": "openfeature",
    "interface": ["src/flags/**"],
    "read_patterns": ['flag\\("(?P<key>[a-z0-9_.-]+)"(, (?P<default>[^)]*))?\\)'],
    "bypass_patterns": ["FLAGS_(?P<key>[A-Z0-9_]+)"],
    "test_patterns": ['get_bool\\("(?P<key>[a-z0-9_.-]+)"\\)'],
    "definitions": ["defs/flags/**"],
    "definition_patterns": [],
    "definitions_check": "",
    "runbook": "docs/runbook.md",
    "key_env": [],
    "key_patterns": [],
    "override_env": "FLAGS_OVERRIDE",
    "kill_switch_seconds": 30,
    "removal": "human",
    "contracts": {
        "fallback": "BC-1.01.001",
        "startup": "BC-1.01.001",
        "kill_switch": "BC-1.01.001",
        "offline": "BC-1.01.001",
    },
}

ADR_MD = """---
id: ADR-010
title: The flag system
status: proposed
subsystems: [SS-01]
---

## Source of the choice
The brief names a system, so the source is named.

## Interface
The one interface is src/flags, whose files hold the reads.

## Where flags are evaluated
On the server, one component.

## Defaults and failure
The source was never reached: the startup contract. Lost after the start:
the last value, for a minute. Slow: five seconds. Restart: the default.

## Tests and local runs
An in-process double set through FLAGS_OVERRIDE, installed suite wide.

## Kill switch
The operator sets the flag in the source; it takes effect within thirty
seconds, as the runbook documents.

## Definitions and keys
The definitions live in defs/flags; the pipeline applies them; the
repository is authoritative; a difference is a dry run in the pipeline.
Removal waits for a person. No secret keys are used here.

## Existing flag reads
None: the code has no flag mechanism yet.
"""

RUNBOOK = "# Runbook\nTurn the flag off in the source.\n"


def proposal(root: Path, **keys) -> Path:
    """The valid proposal: the toolchain file's ``[flags]`` table, the
    decision record with F-CHOICE's headings, the runbook. Keyword
    arguments override the table's keys. Idempotent: a proposal already on
    the tree is not written again, so the tracked state sees no second
    identical commit."""
    table = dict(_PROPOSAL_TABLE)
    table.update(keys)
    lines = ["[flags]"]
    for key, value in table.items():
        if value is None:
            continue
        if isinstance(value, bool):
            lines.append(f"{key} = {'true' if value else 'false'}")
        elif isinstance(value, int):
            lines.append(f"{key} = {value}")
        elif isinstance(value, list):
            items = ", ".join(_quoted(one) for one in value)
            lines.append(f"{key} = [{items}]")
        elif isinstance(value, dict):
            lines.append(f"{key} = {{ " + ", ".join(
                f"{name} = {_quoted(one)}" for name, one in value.items()) + " }")
        else:
            lines.append(f"{key} = {_quoted(value)}")
    text = "\n".join(lines) + "\n"
    path = Path(root) / TOOLCHAIN_REL
    if path.is_file() and path.read_text(encoding="utf-8") == text:
        return path
    return spec_file(root, TOOLCHAIN_REL, text)


def _quoted(text: str) -> str:
    return '"' + str(text).replace("\\", "\\\\").replace('"', '\\"') + '"'


def decision_record(root: Path, *, body: str = ADR_MD) -> Path:
    """The decision record the proposal names. Idempotent, as the
    proposal is."""
    path = Path(root) / ADR_REL
    if path.is_file() and path.read_text(encoding="utf-8") == body:
        return path
    return spec_file(root, ADR_REL, body)


def approve(root: Path, flags: str | None = None, *,
            decision: str | None = None) -> dict:
    """The cycle's ``spec`` decision settled ``approved`` — ``accepted``
    holds the proposal's decision record and ``values`` the ``flags``
    value through the settle's own door (plan D11). F-APPROVE's row
    enforces the value, so the default carries it where this project's
    toolchain proposes the flag system, named as the proposal's source
    says; a test that needs a record without the value says ``flags=""``.
    A decline is typed with its words, which the row takes on the
    ``existing`` source alone, so the proposal is written again with
    ``source="existing"``; ``decision`` names a revised proposal's own
    decision record, the one confirmation the row honours it for."""
    from vsdd.state import decisions, digests

    accepted = [decision] if decision else [ADR]
    digest, files = digests.spec_digest(root)
    decisions.decision_open(
        root, cycle="c-1", kind="spec", packet="# Spec\n", digest=digest,
        files=files, accepted=accepted)
    if flags is None:
        table = tomllib.loads(
            (Path(root) / TOOLCHAIN_REL).read_text(encoding="utf-8")
        ).get("flags", {})
        # a proposal whose enabled is false confirms nothing: the value
        # would be refused unasked
        flags = (str(table.get("source", ""))
                 if table.get("enabled") is True else "")
    if flags == "decline":
        values = {"flags": "decline"}
        note = "the team declines"
    else:
        values = {"flags": flags} if flags else {}
        note = ""
    return decisions.settle_decision(
        root, "spec", "approve", values, note, "fixture-session")


def decline(root: Path) -> dict:
    """The approval that declines the flag system: the value ``decline``."""
    return approve(root, flags="decline")


def product(root: Path, files: dict[str, str]) -> str:
    """Commit ``files`` on the integration branch and answer the commit id:
    the head the scanner reads. One path may be ``sp ace/é.py``."""
    branch = state_fixtures.integration_branch(root)
    for name, text in files.items():
        path = Path(root) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        _commit(root, name)
    from vsdd.state.gitrun import git

    return git(root, "rev-parse", branch)


def _commit(root: Path, name: str) -> None:
    from vsdd.state.gitrun import git

    git(root, "add", "-A", "--", name)
    git(root, "-c", "user.name=Factory Test", "-c", "user.email=f@example.com",
        "commit", "-m", f"product: {name}")


def project(tmp_path, *, flags: bool = True, product_files: bool = True) -> Path:
    """The planning-gate project with the flag proposal: the proposal, its
    decision record, the runbook on the integration branch and product
    sources with one read, one bypass constant and one test. ``flags``
    clears the proposal when false: the toolchain file then stands without
    a ``[flags]`` table — the registered file the spec gate asks for, with
    no proposal in it."""
    root = _base_project(tmp_path)
    set_keys(root, "paths", source=["src/**", "defs/**"], tests=["tests/**"],
             docs=["docs/**"])
    if flags:
        proposal(root)
        decision_record(root)
    else:
        # ORCH-484 (a): the file the unit's checks take — the empty
        # repository's three, and no [flags] proposal in it. The world's
        # factory.toml already holds a test command, so the minimum is not
        # asked; the shape check takes the file as it stands.
        spec_file(root, TOOLCHAIN_REL,
                  '[commands]\ntest = "pytest"\ntest_report = "junit:report.xml"\n'
                  '\n[paths]\ntests = ["tests/**"]\n')
    if product_files and flags:
        product(root, {
            "src/flags/api.py": 'def flag(key, default=None):\n    '
                                'return FLAGS.get(key, default)\n',
            "src/app.py": 'FLAGS = {}\n\n\ndef read():\n    '
                          'return flag("wizard", False)\n',
            "tests/test_flags.py": 'def test_read():\n    '
                                   'assert get_bool("wizard") is False\n\n\n'
                                   'def get_bool(key):\n    return False\n',
            "docs/runbook.md": RUNBOOK,
        })
    return root


def flag_record(root: Path, key: str, **fields) -> Path:
    """One flag record (the tests' former ``_record``, the one home since
    finding WR-flags-plan-21): the defaults a temporary boolean inherits,
    every field overridable."""
    front = {"id": key, "title": key, "status": "active", "type": "boolean",
             "default": "false", "origin": "new", "story": "S-1.01",
             "lifetime": "temporary", "remove_when": "date:2027-01-31"}
    front.update(fields)
    import json as _json

    lines = ["---"]
    for name, value in front.items():
        if value is None:
            lines.append(f"{name}: ~")
        elif isinstance(value, bool):
            lines.append(f"{name}: {'true' if value else 'false'}")
        elif isinstance(value, str):
            # the default rides as the judged text (ORCH-360 part 2: the
            # judge refuses the bare boolean, so the records the tests
            # write carry `default: "false"`); the other bare texts are
            # quoted unless the bare text is one of the subset's own
            # spellings: a bare 'off' would make the record unreadable
            if name == "default" and value in ("true", "false"):
                lines.append(f"{name}: {_json.dumps(value)}")
            elif value in ("true", "false", "null"):
                lines.append(f"{name}: {value}")
            else:
                lines.append(f"{name}: {_json.dumps(value, ensure_ascii=False)}")
        else:
            lines.append(f"{name}: {value!r}")
    lines.append("---\n\n## Notes\nThe flag of S-1.01.\n")
    from .state_fixtures import spec_file

    return spec_file(root, f".factory/stories/flags/{key}.md", "\n".join(lines))


def flagged_story(story: str, *, flag: str = "", flag_exempt: str = "",
                  flag_change: str = "", flag_irreversible: str = "",
                  security: str = "", **kw) -> str:
    """One story file whose frontmatter names the flag keys: the gate reads
    the frontmatter, not the body, for these."""
    text = story_md(story, **kw)
    fm = []
    if flag:
        fm.append(f"flag: {flag}")
    if flag_exempt:
        fm.append(f"flag_exempt: {flag_exempt}")
    if flag_change:
        fm.append(f"flag_change: {flag_change}")
    if flag_irreversible:
        fm.append(f"flag_irreversible: {flag_irreversible}")
    if security:
        fm.append(f"security: {security}")
    if not fm:
        return text
    lines = text.split("\n")
    lines.insert(1, "\n".join(fm))
    return "\n".join(lines)


def on_project(tmp_path, **kw) -> Path:
    """The project with the proposal approved and the fill run: flags are
    on, the approved table and the inherited records are on the tree."""
    root = project(tmp_path, **kw)
    approve(root, flags="named")
    from vsdd.flags.fill import fill

    fill(root)
    return root


def write_story(root: Path, story: str, text: str) -> Path:
    """The gate-plan builder's writer, made idempotent: a story already on
    the tree with exactly this text is not committed again."""
    group = story.split("-")[1].split(".")[0]
    rel = Path(root) / f".factory/stories/E-{group}/{story}.md"
    if rel.is_file() and rel.read_text(encoding="utf-8") == text:
        return rel
    from .gate_plan_project import write_story as gp_write_story

    return gp_write_story(root, story, text)


def factory_table(root: Path) -> dict:
    """The ``[flags]`` tables of the project's factory.toml as parsed."""
    data = tomllib.loads(
        (Path(root) / ".factory" / "factory.toml").read_text(encoding="utf-8"))
    return data.get("flags", {})
