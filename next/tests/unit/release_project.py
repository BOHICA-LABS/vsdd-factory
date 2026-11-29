"""The release-gate sample (plan gate-release.md 2, "Test support"): the
project the ``test_gate_release_*`` files run on.

Built on gate-wave's ``wave_project`` and the wave checks'
``wave_checks_project`` (``make``, ``deliver``, ``job_context``, ``run``),
so every store, worktree and artifact is real and no record JSON is written
by hand. Property artifacts are written by ``catalogue.stamp``; the fake
tools are ``cp <a file the test wrote> {report}``, ``true`` and ``exit 3``.
No fixture file.
"""

from __future__ import annotations

import json
from pathlib import Path

from tests.unit import wave_checks_project, wave_project
from tests.unit.gate_project import STORY

IMPL = wave_project.IMPL


class Release(wave_project.Wave):
    """The sample project with the helpers its tests need."""

    def set_route(self, route: str) -> None:
        from vsdd.state.cycles import cycle_read, cycle_write

        record = cycle_read(self.root, self.cycle) or {}
        record["route"] = route
        cycle_write(self.root, record)


def make(tmp_path, *, route: str = "", stories=(), commands=None, modules=None,
         properties=None, changes=None, name: str = "proj") -> Release:
    """The project with ``stories`` admitted and delivered, ``commands`` set
    under ``[commands]``, the module map written, the property artifacts
    stamped, and the cycle's route set. Answers the sample with ``.scope``
    set aside (a real ``treejob.Scope`` is built per call by the gate)."""
    members = list(stories) if stories is not None else [STORY]
    ns = wave_project.make(tmp_path, members, name=name)
    ns.__class__ = Release
    base = _head(ns.root)
    for story in members:
        files = dict((changes or {}).get(story, {}))
        wave_project.deliver(ns, story, files)
    if commands:
        wave_project.set_keys(ns.root, "commands", **commands)
    if modules is not None:
        wave_checks_project.write_modules(ns.root, modules)
    ns.properties = []
    for values in properties or []:
        ns.properties.append(stamp_property(ns.root, values))
    if route:
        ns.set_route(route)
    ns.base = base
    ns.head = _head(ns.root)
    from vsdd.state import worktrees

    worktrees.set_integration(ns.root, ns.head)
    return ns


def stamp_property(root, values: dict) -> dict:
    """One verification-property artifact, written where the registry's glob
    holds it (the sample's specification set is approved and locked, so the
    registry's stamp refuses it): frontmatter of ``method``, ``module``,
    ``status`` and an id minted from the directory's count."""
    root = Path(root)
    directory = root / ".factory/specs/architecture/properties"
    directory.mkdir(parents=True, exist_ok=True)
    made = []
    for path in sorted(directory.glob("VP-*.md")):
        made.append(path)
    number = len(made) + 1
    ident = f"VP-{number:03d}"
    values = dict(values)
    status = values.pop("status", "draft")
    method = values.pop("method", "proof")
    module = values.pop("module", "")
    extra = "".join(f"{key}: {value}\n" for key, value in values.items())
    path = directory / f"{ident}.md"
    path.write_text(
        "---\n"
        f"id: {ident}\n"
        "title: 'The property'\n"
        f"status: {status}\n"
        "contracts: []\n"
        f"method: {method}\n"
        f"module: {module}\n"
        "harness: ''\n"
        f"{extra}---\n\nThe property holds.\n",
        encoding="utf-8")
    return {"kind": "verification-property", "id": ident, "path": str(path.relative_to(root)),
            "created": True}


def set_property(ns, ident: str, **fields) -> None:
    """Flat frontmatter keys on a stamped property (``status``, ``module``,
    ``method``)."""
    path = Path(ns.root) / ".factory/specs/architecture/properties" / f"{ident}.md"
    text = path.read_text(encoding="utf-8")
    head, rest = text.split("---\n", 2)[1], text.split("---\n", 2)[2]
    lines = head.splitlines()
    for key, value in fields.items():
        line = f"{key}: {value}"
        for index, one in enumerate(lines):
            if one.startswith(f"{key}:"):
                lines[index] = line
                break
        else:
            lines.append(line)
    Path(path).write_text("---\n" + "\n".join(lines) + "\n---\n" + rest,
                          encoding="utf-8")


def write_harness(ns, ident: str, *, relative: str = "") -> Path:
    """A tracked ``harness``-class file that names one property id: the
    verifier's harness directory, ``paths.harness`` of the sample."""
    root = Path(ns.root)
    target = root / (relative or "proofs")
    target.mkdir(parents=True, exist_ok=True)
    path = target / f"{ident.lower()}.py"
    path.write_text(f"# harness for {ident}\ndef proof():\n    return '{ident}'\n",
                    encoding="utf-8")
    _git(ns.root, "add", "-A")
    _git(ns.root, "commit", "-q", "--allow-empty", "-m", f"harness {ident}")
    from vsdd.state import worktrees

    ns.head = _head(ns.root)
    worktrees.set_integration(ns.root, ns.head)
    return path


def deliver_story(ns, story: str, files=None, *, deps=None) -> str:
    """One more story admitted and delivered mid-test; answers the merged
    head."""
    wave_project._story_file(ns.root, story, cycle=ns.cycle, deps=deps)
    wave_project._admit(ns.root, ns.cycle, story, ns.run)
    merged = wave_project.deliver(ns, story, files)
    ns.head = merged
    return merged


def list_contracts(ns, ident: str, contracts: list) -> None:
    """Point one delivered story's ``contracts`` at contract ids."""
    listed = ", ".join(f'"{one}"' for one in contracts)
    wave_checks_project.edit_story(ns, ident, contracts=f"[{listed}]")


_SUBSYSTEM_REL = ".factory/specs/architecture/SS-01.md"
_DOMAIN_REL = ".factory/specs/product/domain/core.md"

_SUBSYSTEM = """---
id: SS-01
title: The one subsystem
status: active
---

## Boundary
Everything is here.
"""

_DOMAIN = """---
title: The domain
---

## CAP-001: The capability
The capability the contract specifies.
"""


def write_contract(ns, ident: str, *, covered: bool = True) -> str:
    """One contract artifact with its subsystem and capability, written
    where the registry's glob holds it. ``covered=False`` leaves the
    contract with no reaching criterion (the catalogue's ``uncovered``);
    ``covered=True`` gives the delivered story's criterion the cite."""
    contract_rel = f".factory/specs/product/contracts/1.01/{ident}.md"
    contract = f"""---
id: {ident}
title: The contract
status: draft
subsystem: SS-01
capability: CAP-001
origin: new
---

## Behavior
The behaviour is specified.
"""
    for relative, text in ((_SUBSYSTEM_REL, _SUBSYSTEM), (_DOMAIN_REL, _DOMAIN),
                           (contract_rel, contract)):
        path = Path(ns.root) / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return contract_rel


def write_sarif_report(ns, payloads, *, name: str = "scan-report-src.json") -> Path:
    """A SARIF file the fake scan command copies to ``{report}``."""
    path = ns.root / ".factory" / "local" / "tmp" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    runs = []
    for payload in payloads:
        runs.append(payload)
    path.write_text(json.dumps({"version": "2.1.0", "runs": runs}), encoding="utf-8")
    return path


def sarif_run(tool: str, results: list, *, rules=None) -> dict:
    """One SARIF run: the tool's name, its rules' default levels, results of
    ``{ruleId, level?, ...}``."""
    driver = {"name": tool}
    if rules:
        driver["rules"] = [{"id": rule, "defaultConfiguration": {"level": level}}
                           for rule, level in rules]
    return {"tool": {"driver": driver}, "results": results}


def baseline_with(ns, name: str, *, parts: dict, contracts=()) -> str:
    """A real baseline record named ``name`` at the sample's base, with the
    given part entries (``{part: {mode, items}}``), taken through the
    registry's own writer; answers the name. Every row of ``PARTS`` is
    seeded — a record without a part row cannot serve — the unlisted ones
    in ``none`` mode."""
    from vsdd.gates import baseline as bl
    from vsdd.state.cycles import closure_update

    base = getattr(ns, "base", None) or ns.scope.base
    bl.create(ns.root, name, head=base, release_tag="",
              contracts=contracts)
    stored = bl.read(ns.root, name)
    if stored is None:
        raise AssertionError("the baseline record was not written")

    def mutate(record: dict) -> None:
        baseline = record.get("baseline") or {}
        parts_stored = baseline.get("parts") or {}
        for row in bl.PARTS:
            entry = parts.get(row.name)
            if entry is None:
                parts_stored[row.name] = {
                    "mode": "none", "at": base, "exit": 0, "count": 0,
                    "pages": 0, "digest": bl.digest_of([]),
                    "sample": [], "reason": "",
                }
                continue
            mode = entry.get("mode", "ids")
            items = [bl.ident(one) for one in entry.get("items", [])]
            pages = bl._write_pages(ns.root, name, row.name, sorted(items))
            parts_stored[row.name] = {
                "mode": mode, "at": base, "exit": 0, "count": len(items),
                "pages": pages, "digest": bl.digest_of(sorted(items)),
                "sample": [], "reason": "",
            }
        baseline["parts"] = parts_stored
        record["baseline"] = baseline

    closure_update(ns.root, "_standing", name, "", mutate)
    return name


def set_cycle_baseline(ns, name: str) -> None:
    """The cycle's ``baseline`` names the record (5.4 (3), equality)."""
    from vsdd.state.cycles import cycle_read, cycle_write

    record = cycle_read(ns.root, ns.cycle) or {}
    record["baseline"] = name
    cycle_write(ns.root, record)


def _git(tree, *args: str) -> str:
    import subprocess

    done = subprocess.run(["git", *args], cwd=tree, capture_output=True, text=True)
    if done.returncode != 0:
        raise AssertionError(f"git {args} failed: {done.stderr}")
    return done.stdout


def _head(root) -> str:
    import subprocess

    done = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root,
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()
