#!/usr/bin/env python3
"""Generate the committed copies that cannot drift from their sources.

Generates, in this order (packaging.md 2.5, as corrected by P3BLD-21):

1. the ``TIER``/``ROLE``/``OVERRIDE`` tables inside ``workflow-lib/prelude.js``, from
   ``tests/lint/roster.toml``;
2. the schema literals inside ``workflow-lib/prelude.js``, from ``<plugin>/schemas/*.schema.json``
   (``$ref`` is inlined, so scripts compose shapes without refs);
3. the stamped prelude region of every workflow file (``<plugin>/workflows/*.js`` and the harness's
   toy workflows under ``tests/workflows/toys/*.js``);
4. the stamped shared block in every agent file (``<plugin>/agents/*.md``) — the spike-runner and
   clerk variants receive their own blocks (agents-skills.md 2.7) — and the stamped severity table
   plus finding-key rule in every reviewer agent file (an agent the roster's tier makes a reviewer);
5. ``<plugin>/hooks/hooks.json``, from the rule registry (``vsdd/hooks/registry.py``, B4b) — a rule
   cannot be registered and unwired, which is what happened to the old pre-compaction hooks;
6. ``<plugin>/py/vsdd/hooks/workflow-scripts.toml``, the workflow manifest (O-MANIFEST in
   ``packaging/workflow-manifest.md``; the rules are ``vsdd/hooks/workflow_manifest.py``), from
   ``<plugin>/workflows/*.js``.

``--check`` changes nothing and exits 1, naming each problem and each drifting file, when any
generated copy differs or a marker pair is not exactly one opening followed by one closing in place.

Standard library only. Run from ``next/``: ``uv run --no-sync python tools/build.py [--check]``.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Mapping

NEXT = Path(__file__).resolve().parent.parent
PLUGIN = NEXT / "plugins" / "vsdd-factory"

sys.dont_write_bytecode = True
sys.path.insert(0, str(PLUGIN / "py"))

PRELUDE_SRC = NEXT / "workflow-lib" / "prelude.js"
ROSTER = NEXT / "tests" / "lint" / "roster.toml"

WORKFLOW_DIRS = [PLUGIN / "workflows", NEXT / "tests" / "workflows" / "toys"]
AGENTS_DIR = PLUGIN / "agents"

TABLE_MARKERS = ("// >>> generated:tables", "// <<< generated:tables")
SCHEMA_MARKERS = ("// >>> generated:schemas", "// <<< generated:schemas")
PRELUDE_MARKERS = ("// >>> stamped:prelude", "// <<< stamped:prelude")
SHARED_MARKERS = ("<!-- >>> stamped:shared -->", "<!-- <<< stamped:shared -->")
SEVERITY_MARKERS = ("<!-- >>> stamped:severity -->", "<!-- <<< stamped:severity -->")
KEYRULE_MARKERS = ("<!-- >>> stamped:keyrule -->", "<!-- <<< stamped:keyrule -->")


def _marker_problems(text: str, markers: tuple[str, str], label: str) -> list[str]:
    """Exactly one opening and one closing marker, opening before closing."""
    opening, closing = markers
    problems: list[str] = []
    openings = text.count(opening)
    closings = text.count(closing)
    if openings != 1:
        problems.append(f"{label}: {openings} opening markers {opening!r}, exactly 1 expected")
    if closings != 1:
        problems.append(f"{label}: {closings} closing markers {closing!r}, exactly 1 expected")
    if openings == 1 and closings == 1:
        if text.find(opening) > text.find(closing):
            problems.append(f"{label}: the opening marker comes after the closing marker")
    return problems


def _replace_between(text: str, markers: tuple[str, str], inner: str) -> str:
    """The text with the region between the markers replaced by ``inner``.

    Validates the pair first: a missing or duplicated marker is a named
    problem, never a silent rewrite that keeps a tail of the file.
    """
    problems = _marker_problems(text, markers, "region")
    if problems:
        raise MarkerProblem("; ".join(problems))
    opening, closing = markers
    start = text.find(opening) + len(opening)
    end = text.find(closing)
    return text[:start] + "\n" + inner.rstrip("\n") + "\n" + text[end:]


class MarkerProblem(ValueError):
    """A marker pair is missing, duplicated or out of order; nothing is written."""


def _lines(label: str, obj) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False)


def _strip_schema_node(node, by_id: dict, *, in_properties: bool = False):
    """Remove $schema/$id/description decoration and inline $ref siblings.

    Annotation keywords are stripped only where they are keywords: a property
    literally named ``description`` inside a ``properties`` mapping is a field
    of the data, not an annotation, and survives.
    """
    if isinstance(node, list):
        return [_strip_schema_node(x, by_id) for x in node]
    if not isinstance(node, dict):
        return node
    if "$ref" in node:
        ref = node["$ref"].split("/")[-1]
        if ref not in by_id:
            raise ValueError(f"unresolvable $ref {node['$ref']!r}")
        if set(node) - {"$ref"}:
            raise ValueError(f"$ref with siblings is not supported: {sorted(node)}")
        return _strip_schema_node(by_id[ref], by_id)
    out = {}
    for key, value in node.items():
        if key == "properties" and isinstance(value, dict):
            out[key] = {
                name: _strip_schema_node(sub, by_id, in_properties=True)
                for name, sub in value.items()
            }
            continue
        if in_properties and key in ("description", "$id", "$schema"):
            # A property named like an annotation is data; only an annotation
            # sitting beside other schema keys is decoration.
            rest = {k: v for k, v in node.items() if k != key}
            if set(rest) & {"type", "properties", "required", "enum", "items"}:
                out[key] = _strip_schema_node(value, by_id, in_properties=in_properties)
                continue
        if key in ("$schema", "$id", "description") and not in_properties:
            continue
        out[key] = _strip_schema_node(value, by_id, in_properties=in_properties)
    return out


# Generated block 1: the tier, role and override tables from the roster.


def _generate_tables() -> str:
    roster = tomllib.loads(ROSTER.read_text())
    tiers = {name: {"model": tier["model"], "effort": tier["effort"]} for name, tier in roster["tiers"].items()}
    roles = dict(roster["agents"])
    overrides = dict(roster.get("overrides", {}))
    # D33-32 part 1, D5: one home for the close reserve, V/config.py; the
    # prelude declares it nowhere else. A value that is no non-negative int
    # is a build problem, nothing written.
    from vsdd.config import CLOSE_RESERVE as reserve

    if not isinstance(reserve, int) or isinstance(reserve, bool) or reserve < 0:
        raise MarkerProblem(
            f"py/vsdd/config.py: CLOSE_RESERVE is not a non-negative int: {reserve!r}"
        )
    out = (
        f"const TIER = {_lines('TIER', tiers)};\n"
        f"const ROLE = {_lines('ROLE', roles)};\n"
        "// The only steps that run off their agent's tier (decision D5). step() consults it by \"<workflow>/<stage>\";\n"
        "// a script cannot mark one of its own, and lint rejects any override the roster does not list.\n"
        f"const OVERRIDE = {_lines('OVERRIDE', overrides)};\n"
        "// The agent budget a run's close is held against, from V/config.py (D33-32).\n"
        f"const CLOSE_RESERVE = {reserve};"
    )
    return out


# Generated block 2: the schema literals from <plugin>/schemas/*.json.

LITERAL_NAMES = {
    "finding.schema.json": "S_FINDING",
    "architecture-data.schema.json": "S_ARCHITECTURE_DATA",
    "gate-result.schema.json": "S_GATE",
    "pending-output.schema.json": "S_PENDING_OUTPUT",
    "review-data.schema.json": "S_REVIEW_DATA",
    "claim.schema.json": "S_CLAIM",
    "fix-data.schema.json": "S_FIX_DATA",
    "ruling-data.schema.json": "S_RULING_DATA",
    "holdout-data.schema.json": "S_HOLDOUT_DATA",
    "intake-data.schema.json": "S_INTAKE_DATA",
    "implement-data.schema.json": "S_IMPLEMENT_DATA",
    "story-unit.schema.json": "S_STORY_UNIT",
    "story-draft-data.schema.json": "S_STORY_DRAFT_DATA",
    "spike-request.schema.json": "S_SPIKE_REQUEST",
    "spike-finding.schema.json": "S_SPIKE_FINDING",
    "step-result.schema.json": "S_STEP_RESULT",
    "verdict.schema.json": "S_VERDICT",
    "workflow-result.schema.json": "S_WORKFLOW_RESULT",
    "survey.schema.json": "S_SURVEY",
    "checkpoint-result.schema.json": "S_CLOSE",
    "delivery-data.schema.json": "S_DELIVERY",
    "wave-gate-data.schema.json": "S_WAVE_GATE",
    "delta-data.schema.json": "S_DELTA_DATA",
    "outline-data.schema.json": "S_OUTLINE_DATA",
    "module-map-data.schema.json": "S_MODULE_MAP_DATA",
    "score-data.schema.json": "S_SCORE_DATA",
    "sweep-data.schema.json": "S_SWEEP_DATA",
    "release-result.schema.json": "S_RELEASE",
    "repos-split-result.schema.json": "S_REPOS_SPLIT",
}


def _generate_schemas() -> str:
    by_id = _shipped_schemas()
    parts = []
    for filename, name in LITERAL_NAMES.items():
        # Not shipped yet: a mapped name with no file is no problem
        # (_mapping_problems is one-sided). A mapping typo of a design name is
        # caught by tests/lint/test_seam_2_schema_names.py, whose union test
        # holds the two name sets to check.DESIGN_SCHEMAS.
        if filename not in by_id:
            continue
        schema = _strip_schema_node(by_id[filename], by_id)
        parts.append(f"const {name} = {_lines(name, schema)};")
    return "\n".join(parts)


def _shipped_schemas() -> dict[str, dict]:
    return {p.name: json.loads(p.read_text()) for p in sorted((PLUGIN / "schemas").glob("*.schema.json"))}


# Shipped schemas that are not prelude literals: the event log line is the
# Python writer's schema (py/vsdd/events.py loads the file), not a workflow's,
# and the caller marker is the runner's own file (HD13; record caller-marker).
# The rest of the list names the design's schemas no unit ships yet (wave 2
# ORDER section 3, item 1): a mapped name with no shipped file is no problem,
# and a unit that ships one leaves its row here.
NON_PRELUDE_SCHEMAS = {
    "event.schema.json",
    "caller-marker.schema.json",
    "run-record.schema.json",
    "step-record.schema.json",
    "evidence-record.schema.json",
    "closure-record.schema.json",
    "cycle-record.schema.json",
    "decision-record.schema.json",
    "lock.schema.json",
    "baseline.schema.json",
    "clone.schema.json",
    "config.schema.json",
    "config-fingerprint.schema.json",
    "driver-flag.schema.json",
    "env-result.schema.json",
    "holdout-evaluation.schema.json",
    "job-record.schema.json",
    "notes.schema.json",
    "route-data.schema.json",
    "spike-admission.schema.json",
    "status.schema.json",
    "work-claim.schema.json",
    "workflow-launch.schema.json",
}

HAND_LITERAL_RE = re.compile(r"^\s*const\s+(S_[A-Z0-9_]+)\s*=", re.M)


def _hand_literal_problems(path: Path, text: str, regions: list[tuple[str, str]]) -> list[str]:
    """Every hand-written `const S_* =` outside the generated or stamped regions.

    The build generates every S_* literal from <plugin>/schemas/*.schema.json;
    one written by hand in prelude.js's own code or in a workflow body is a
    second source that --check cannot see (result-schemas.md: no S_* literal is
    written by hand).
    """
    outside = text
    for opening, closing in regions:
        start = outside.find(opening)
        end = outside.find(closing)
        if start < 0 or end < 0:
            continue
        outside = outside[:start] + outside[end + len(closing):]
    return [
        f"{path}: hand-written schema literal {name} "
        "(the build alone writes S_* constants, into the generated block)"
        for name in HAND_LITERAL_RE.findall(outside)
    ]


def _mapping_problems(complete: bool = False) -> list[str]:
    """The name sets describe the design's schemas (wave 2 ORDER section 3, item 1).

    One-sided while the build runs: a mapped name with no shipped file is no
    problem (its unit has not shipped the schema yet, and `_generate_schemas`
    skips it), a shipped file in neither set is one, and a name in both sets
    is one. With ``complete`` the waiting half holds: every mapped name has
    its shipped file.
    """
    shipped = set(_shipped_schemas())
    literals = set(LITERAL_NAMES)
    problems: list[str] = []
    uncovered = shipped - literals - NON_PRELUDE_SCHEMAS
    if uncovered:
        problems.append(
            "shipped schemas no literal mapping covers (add to LITERAL_NAMES or NON_PRELUDE_SCHEMAS): "
            + ", ".join(sorted(uncovered))
        )
    both = literals & NON_PRELUDE_SCHEMAS
    if both:
        problems.append(
            "names in both LITERAL_NAMES and NON_PRELUDE_SCHEMAS: " + ", ".join(sorted(both))
        )
    if complete:
        unshipped = (literals | NON_PRELUDE_SCHEMAS) - shipped
        if unshipped:
            problems.append(
                "mapped schemas with no shipped file, COMPLETE holds the other half: "
                + ", ".join(sorted(unshipped))
            )
    return problems


# Generated block 3: the stamped prelude region of every workflow.


def _workflow_files() -> list[Path]:
    files: list[Path] = []
    for directory in WORKFLOW_DIRS:
        files.extend(sorted(directory.glob("*.js")))
    return files


def meta_ok(text: str, path: Path) -> list[str]:
    """The layout rule, kept simple so no JavaScript parser is needed (packaging.md 2.5)."""
    problems = []
    lines = text.splitlines()
    if not lines or lines[0] != "export const meta = {":
        problems.append(f"{path}: line 1 must be exactly 'export const meta = {{'")
        return problems
    try:
        end = lines.index("}", 1)
    except ValueError:
        problems.append(f"{path}: the meta object never closes on a lone '}}' line")
        return problems
    rest = [line for line in lines[end + 1 :] if line.strip()]
    if not rest or not rest[0].startswith(PRELUDE_MARKERS[0]):
        problems.append(f"{path}: the opening prelude marker must follow the meta object")
    return problems


def generate_workflow_body(path: Path, prelude: str) -> str:
    text = path.read_text()
    if PRELUDE_MARKERS[0] in text:
        return _replace_between(text, PRELUDE_MARKERS, prelude)
    return insert_after_meta(text, prelude)


def insert_after_meta(text: str, prelude: str) -> str:
    """Insert the stamped region after the meta object.

    The region is produced by the same `_replace_between` that later replaces
    it, so insert and replace are byte-identical and the next ``--check`` is
    clean. The provenance note rides on the closing marker line as a comment.
    """
    lines = text.splitlines()
    end = lines.index("}", 1)
    preamble = "\n".join(lines[: end + 1]) + "\n"
    rest = "\n".join(lines[end + 1 :])
    synthetic = (
        PRELUDE_MARKERS[0]
        + "\n"
        + PRELUDE_MARKERS[1]
        + " // generated from workflow-lib/prelude.js by tools/build.py; do not edit between the markers\n"
        + rest
    )
    replaced = _replace_between(synthetic, PRELUDE_MARKERS, prelude)
    return preamble + replaced


# Generated block 4: the shared block (per variant) and the reviewer stamps in agent files.


def _stamp_shared(text: str, shared: str) -> str:
    if SHARED_MARKERS[0] in text:
        return _replace_between(text, SHARED_MARKERS, shared)
    return text.rstrip("\n") + "\n\n" + SHARED_MARKERS[0] + "\n" + shared.rstrip("\n") + "\n" + SHARED_MARKERS[1] + "\n"


def _stamp_region(text: str, markers: tuple[str, str], inner: str) -> str:
    stamped = f"{markers[0]}\n{inner.rstrip(chr(10))}\n{markers[1]}"
    if markers[0] in text:
        return _replace_between(text, markers, inner)
    return text.rstrip("\n") + "\n\n" + stamped + "\n"


def _frontmatter_field(text: str, field: str) -> str:
    """One frontmatter value; the scan stops at the closing fence."""
    inside = False
    for line in text.splitlines():
        if line.strip() == "---":
            if inside:
                break
            inside = True
            continue
        if inside and line.strip().startswith(f"{field}:"):
            return line.split(":", 1)[1].strip()
    return ""


def _spike_runner_variant(shared: str) -> str:
    """The shared block less the first bullet of ``When you cannot proceed``.

    The spike-runner omits the dispatch bullet, because a spike cannot start a
    spike (agents-skills.md 2.7). The bullet is the first ``- `` line after the
    heading and its wrapped continuations, which are indented.
    """
    lines = shared.splitlines()
    try:
        heading = lines.index("## When you cannot proceed")
    except ValueError as exc:
        raise MarkerProblem("the shared block has no '## When you cannot proceed' heading") from exc
    first = next((n for n in range(heading + 1, len(lines)) if lines[n].startswith("- ")), None)
    if first is None:
        raise MarkerProblem("the shared block's '## When you cannot proceed' carries no bullet")
    last = first + 1
    while last < len(lines) and lines[last].startswith("  "):
        last += 1
    return "\n".join(lines[:first] + lines[last:]).rstrip("\n")


def _reviewer_variant(name: str) -> str:
    """The shared-block variant an agent receives (agents-skills.md 2.7).

    The clerk carries the three-line block of ``agent-shared-clerk.md``; the
    spike-runner's is the shared block less one bullet; every other agent gets
    the full block. ``finding-key.md`` is the key rule's single source, with no
    fallback constant to drift from it (SL1-53, D5).
    """
    if name == "clerk":
        return (NEXT / "workflow-lib" / "agent-shared-clerk.md").read_text().rstrip("\n")
    shared = (NEXT / "workflow-lib" / "agent-shared.md").read_text()
    if name == "spike-runner":
        return _spike_runner_variant(shared)
    return shared.rstrip("\n")


def _has_severity_heading(text: str) -> bool:
    """Whether the text carries a line that is exactly the severity heading
    (AS-2): the mark of an agent whose result carries findings."""
    return any(line.rstrip("\n") == "## Severity" for line in text.splitlines())


def is_reviewer(name: str, roster: dict, text: str = "") -> bool:
    """Whether an agent file takes the reviewer stamps (severity table, key rule).

    The one decision the build and the roster lint both call. A file whose
    text carries a line that is exactly ``## Severity`` is a reviewer by the
    heading (AS-2, WB-agents-support-2): the stamps follow the heading. A
    rostered agent without the heading is a reviewer when its tier is, which
    the model comparison cannot express ('reviewer' is a tier name, not a
    model); the model is the fallback only for an agent no roster row lists.
    The tier clause stays until one table says which methods return findings
    (D6 of the prelude's plan).
    """
    if _has_severity_heading(text):
        return True
    tier = roster.get("agents", {}).get(name)
    if tier is not None:
        return tier == "reviewer"
    reviewer_model = roster["tiers"]["reviewer"]["model"]
    return bool(text) and _frontmatter_field(text, "model") == reviewer_model


def _display(path: Path) -> str:
    """The path for a report: under next/ relative, else the full path."""
    try:
        return str(path.relative_to(NEXT))
    except ValueError:
        return str(path)


def _severity_block(severity: str, keyrule: str) -> str:
    """The two reviewer regions as they lie under a `## Severity` heading,
    laid out as agents/adversary.md carries them (AS-2)."""
    return (
        f"{SEVERITY_MARKERS[0]}\n{severity.rstrip(chr(10))}\n{SEVERITY_MARKERS[1]}\n\n"
        f"{KEYRULE_MARKERS[0]}\n{keyrule.rstrip(chr(10))}\n{KEYRULE_MARKERS[1]}\n\n"
    )


def _stamp_under_heading(text: str, severity: str, keyrule: str) -> str:
    """The two regions inserted directly under the `## Severity` heading of a
    file that carries no markers yet (AS-2); a later build replaces in place."""
    lines = text.split("\n")
    index = next(i for i, line in enumerate(lines) if line.rstrip("\n") == "## Severity")
    rest = "\n".join(lines[index + 1:]).lstrip("\n")
    head = "\n".join(lines[: index + 1])
    return head + "\n" + _severity_block(severity, keyrule) + rest


def _stamp_agents(problems: list[str], drifted: list[str], check_only: bool) -> None:
    roster = tomllib.loads(ROSTER.read_text())
    severity = (NEXT / "workflow-lib" / "severity.md").read_text()
    keyrule = (NEXT / "workflow-lib" / "finding-key.md").read_text().rstrip("\n")
    agent_files = sorted(AGENTS_DIR.glob("*.md")) if AGENTS_DIR.is_dir() else []
    for path in agent_files:
        text = path.read_text()
        name = path.stem
        reviewer = is_reviewer(name, roster, text)
        wanted = _stamp_shared(text, _reviewer_variant(name))
        if reviewer:
            try:
                if SEVERITY_MARKERS[0] not in wanted and _has_severity_heading(wanted):
                    wanted = _stamp_under_heading(wanted, severity, keyrule)
                else:
                    wanted = _stamp_region(wanted, SEVERITY_MARKERS, severity)
                    wanted = _stamp_region(wanted, KEYRULE_MARKERS, keyrule)
            except MarkerProblem as exc:
                problems.append(f"{path}: {exc}")
                continue
        if wanted != text:
            drifted.append(_display(path))
            if not check_only:
                path.write_text(wanted)


def _hooks_json() -> tuple[str, list[str]]:
    """The generated ``hooks/hooks.json`` from the rule registry (B4b)."""
    from vsdd.hooks import registry

    return registry.hooks_json(), []


# Generated block 6: the workflow manifest (O-MANIFEST). The rules of name,
# digest and text are workflow_manifest.py's; this file holds the writing, the
# git call and the --check.

MANIFEST_TMP = ".workflow-scripts.toml.tmp"

# The two remedies a carriage-return fault may name, one script at a time
# (4.4 c, as WR-origin-manifest-5 and WR-origin-manifest-C1-1 widen it): the
# checkout of the committed bytes only when git holds the script tracked and
# unchanged and the committed bytes hold no carriage return of their own, so a
# new or edited script — and one whose committed text is already at fault — is
# never destroyed; otherwise one that keeps the text. Every fault of git while
# the questions are asked falls back to the remedy that keeps the text, and the
# path is spelled quoted, once, for the shell.
CR_CHECKOUT_FIX = ("remove any line for *.js from .git/info/attributes, then in the directory "
                   "that holds tools/ run: rm {path} && git checkout -- {path}")
CR_KEEP_FIX = ("its text can be kept: in the directory that holds tools/ run: "
               "tr -d '\\r' < {path} > {path}.lf && mv {path}.lf {path}")
ATTR_FIX = (
    "Restore 'plugins/vsdd-factory/workflows/*.js -text' in .gitattributes; "
    "remove any line for *.js from .git/info/attributes"
)


def _cr_remedy(relative: str, next_root: Path, environ: Mapping[str, str] | None) -> str:
    """The remedy one carriage-return fault names (4.4 c): the checkout of the
    committed bytes only when git holds the path tracked and unchanged and the
    committed blob holds no carriage return of its own; any fault of git, an
    untracked path, a committed edit or a committed carriage return names the
    remedy that keeps the text and repairs the line endings in place. The
    status and cat-file questions run under ``--no-optional-locks`` so a
    ``--check`` never takes ``.git/index.lock`` and never rewrites the index
    (WR-origin-manifest-C1-1). The blob question spells an index path;
    ``:<path>`` git reads from the repository's top level, so the path is
    spoken from the directory ``-C`` sets, ``:./<path>``, which is the only
    form that answers when ``next_root`` is a subdirectory of the repository
    (WR-origin-manifest-C2-1)."""
    quoted = shlex.quote(relative)
    keep = CR_KEEP_FIX.format(path=quoted)
    tracked = _git_run(["git", "-C", str(next_root), "ls-files", "--", relative], environ)
    if not (isinstance(tracked, subprocess.CompletedProcess) and tracked.returncode == 0
            and tracked.stdout.strip()):
        return keep
    status = _git_run(["git", "-C", str(next_root), "--no-optional-locks", "status",
                       "--porcelain", "--", relative], environ)
    if not (isinstance(status, subprocess.CompletedProcess) and status.returncode == 0
            and not status.stdout.strip()):
        return keep
    blob = _git_run(["git", "-C", str(next_root), "--no-optional-locks", "cat-file", "blob",
                     f":./{relative}"], environ)
    if not (isinstance(blob, subprocess.CompletedProcess) and blob.returncode == 0
            and b"\r" not in blob.stdout):
        return keep
    return CR_CHECKOUT_FIX.format(path=quoted)


def _undecodable_workflows(problems: list[str]) -> set[Path]:
    """The workflow files whose bytes are no UTF-8 text or that cannot be
    read at all, which the loop below must not read as text. A toy is
    reported here, for a fault of either kind; a script of the plugin's own
    ``workflows/`` is reported by the manifest product."""
    skip: set[Path] = set()
    for path in _workflow_files():
        try:
            path.read_bytes().decode("utf-8")
        except UnicodeDecodeError:
            if path.parent != PLUGIN / "workflows":
                problems.append(f"{_display(path)}: not-utf8")
            skip.add(path)
        except OSError:
            if path.parent != PLUGIN / "workflows":
                problems.append(f"{_display(path)}: unreadable")
            skip.add(path)
    return skip


def _fault_line(problem: str, datas: dict[str, bytes], remedies: dict[str, str]) -> str:
    """A fault of :func:`workflow_manifest_product` with its line number and,
    for a carriage return, the one script's remedy of the checkout facts
    (4.4 c, as WR-origin-manifest-5 widens it)."""
    name, _, word = problem.partition(": ")
    if word not in ("carriage-return", "nul", "non-ascii"):
        return problem
    number = None
    if word == "non-ascii":
        index = next((i for i, byte in enumerate(datas.get(name, b"")) if byte >= 0x80), -1)
    else:
        index = datas.get(name, b"").find(b"\r" if word == "carriage-return" else b"\x00")
    if index >= 0:
        number = datas.get(name, b"")[:index].count(b"\n") + 1
    line = f" (line {number})" if number is not None else ""
    fix = f". {remedies[name]}" if word == "carriage-return" else ""
    return f"{problem}{line}{fix}"


def _git_run(args: list[str], environ: Mapping[str, str] | None) -> "subprocess.CompletedProcess[bytes] | str":
    """One git run with ``LC_ALL=C``, a closed standard input and 30 s; a
    string is why it could not be run at all."""
    env = dict(os.environ if environ is None else environ)
    env["LC_ALL"] = "C"
    try:
        return subprocess.run(args, capture_output=True, timeout=30, env=env, input=b"")
    except subprocess.TimeoutExpired:
        return "git did not answer inside 30 s"
    except FileNotFoundError:
        return "there is no git on PATH"
    except OSError as exc:
        return f"git could not be started: {type(exc).__name__}"


def _text_attribute_answers(next_root: Path, names: dict[str, str], environ: Mapping[str, str] | None,
                            problems: list[str]) -> dict[str, str]:
    """git's answer for the ``text`` attribute of every script (4.4 b).

    ``names`` maps a script's name to its path under ``next_root``; the answer
    dict maps the name back. Outside a work tree nothing is asked (D7); any
    other fault of git is a problem of the table row ``git could not answer``.
    """
    answers: dict[str, str] = {}
    if not names:
        return answers
    why = "git could not answer for the text attribute: %s"
    probe = _git_run(["git", "-C", str(next_root), "rev-parse", "--is-inside-work-tree"], environ)
    if isinstance(probe, str):
        problems.append(why % probe)
        return answers
    if probe.returncode == 128 and b"not a git repository" in probe.stderr:
        return answers
    if probe.returncode != 0:
        text = probe.stderr.decode("utf-8", "replace").strip()
        problems.append(why % (text.splitlines()[0] if text else f"git exited {probe.returncode}"))
        return answers
    if probe.stdout.decode("utf-8", "replace").strip() != "true":
        return answers  # inside .git or a bare repository: not a work tree
    done = _git_run(
        ["git", "-C", str(next_root), "check-attr", "-z", "text", "--", *sorted(names.values())],
        environ,
    )
    if isinstance(done, str):
        problems.append(why % done)
        return answers
    if done.returncode != 0:
        text = done.stderr.decode("utf-8", "replace").strip()
        problems.append(why % (text.splitlines()[0] if text else f"git exited {done.returncode}"))
        return answers
    parts = done.stdout.split(b"\0")
    if parts and parts[-1] == b"":
        parts.pop()
    if not parts or len(parts) % 3:
        problems.append(why % "the answer is not NUL-separated triples")
        return answers
    for index in range(0, len(parts), 3):
        relative = parts[index].decode("utf-8", "surrogateescape")
        attribute = parts[index + 1].decode("utf-8", "surrogateescape")
        answer = parts[index + 2].decode("utf-8", "surrogateescape")
        if attribute == "text":
            answers[Path(relative).stem] = answer
    for name, relative in sorted(names.items()):
        if name not in answers:
            problems.append(why % f"no answer for {relative}")
    return answers


def workflow_manifest_product(plugin: Path, next_root: Path, *, check_only: bool,
                              environ: Mapping[str, str] | None = None,
                             ) -> tuple[list[str], list[str]]:
    """The seventh product (O-MANIFEST): the workflow manifest of ``plugin``.

    Reads the bytes of every ``*.js`` directly under ``<plugin>/workflows/``
    after the stamping, judges each by :mod:`vsdd.hooks.workflow_manifest`,
    asks git for the ``text`` attribute of each script, and writes the
    manifest to ``MANIFEST_TMP`` beside it before renaming (5.2). Under
    ``--check`` nothing is written and the drifted line names the scripts
    that changed, were added or were removed. Returns ``(drifted, problems)``.
    """
    from vsdd.hooks import workflow_manifest as manifest_rules

    def disp(path: Path) -> str:
        try:
            return str(path.relative_to(next_root))
        except ValueError:
            return str(path)

    drifted: list[str] = []
    problems: list[str] = []
    manifest_path = plugin / manifest_rules.MANIFEST_REL
    manifest_disp = disp(manifest_path)
    tmp_path = manifest_path.parent / MANIFEST_TMP

    datas: dict[str, bytes] = {}
    faults: list[str] = []
    directory = plugin / manifest_rules.SCRIPTS_REL
    if not directory.is_dir():
        problems.append(f"{disp(directory)}: not a directory")
        return [], problems  # untouched: there is nothing to measure the manifest from
    for name, path in sorted(manifest_rules.script_files(plugin).items()):
        try:
            datas[name] = path.read_bytes()
        except OSError:
            faults.append(f"{name}: unreadable")

    entries, text_faults = manifest_rules.entries_for(datas)
    faults.extend(text_faults)
    names = {}
    for name in datas:
        try:
            names[name] = str((directory / f"{name}.js").relative_to(next_root))
        except ValueError:
            names[name] = str(directory / f"{name}.js")
    remedies = {name: _cr_remedy(names[name], next_root, environ)
                for name, _, word in (one.partition(": ") for one in faults)
                if word == "carriage-return"}
    problems.extend(_fault_line(one, datas, remedies) for one in faults)
    if faults:  # D6: a stale manifest refuses, never admits
        return [], problems

    if check_only and tmp_path.exists():
        problems.append(f"{disp(tmp_path)}: left by an interrupted build; run tools/build.py")

    answers = _text_attribute_answers(next_root, names, environ, problems)
    for name in sorted(datas):
        answer = answers.get(name)
        if answer is not None and answer != "unset":
            problems.append(f"{name}: git answers {answer!r} for the text attribute. {ATTR_FIX}")

    wanted_text = manifest_rules.render(entries)
    old_manifest = None
    old_text: str | None = None
    old_fail = "missing"
    if manifest_path.is_file():
        try:
            old_text = manifest_path.read_bytes().decode("utf-8")
            old_manifest = manifest_rules.parse(old_text, manifest_disp)
        except UnicodeDecodeError:
            old_fail = "unparseable"
        except manifest_rules.ManifestUnreadable as exc:
            old_fail = exc.reason
        except OSError:
            old_fail = "unreadable"
    elif manifest_path.exists():
        old_fail = "unreadable"

    if old_text == wanted_text:
        if not check_only and tmp_path.exists():
            # A build killed before its rename leaves the temporary file
            # behind (5.2); a write build clears it even when the manifest
            # itself is already current (WR-origin-manifest-1).
            try:
                tmp_path.unlink()
            except OSError:
                pass
        return drifted, problems

    if check_only:
        if old_manifest is None:
            drifted.append(f"{manifest_disp} (unreadable: {old_fail})")
            return drifted, problems
        diffs = []
        for name in sorted(set(old_manifest.scripts) | set(entries)):
            before, after = old_manifest.scripts.get(name), entries.get(name)
            if before is None:
                diffs.append(f"{name}: added")
            elif after is None:
                diffs.append(f"{name}: removed")
            elif before.sha256 != after.sha256 or before.size != after.size:
                diffs.append(f"{name}: changed")
        drifted.append(f"{manifest_disp} ({', '.join(diffs) or 'changed'})")
        return drifted, problems

    try:
        tmp_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path.write_text(wanted_text, encoding="utf-8")
        try:
            os.replace(tmp_path, manifest_path)
        except FileNotFoundError:
            # A build running beside this one renamed the shared temporary
            # file first (5.2, as WR-origin-manifest-18 widens it): the
            # manifest on disk is then already the wanted text and the end
            # state is right.
            if manifest_path.read_bytes() != wanted_text.encode("utf-8"):
                raise
    except OSError as exc:
        problems.append(
            f"{manifest_disp}: the manifest could not be written: {type(exc).__name__}: {exc}")
        return drifted, problems
    drifted.append(manifest_disp)
    return drifted, problems


def build(*, check_only: bool = False) -> tuple[list[str], list[str]]:
    """Regenerate everything; return the drifted files and the problems."""
    problems: list[str] = []

    prelude_src = PRELUDE_SRC.read_text()
    problems.extend(_mapping_problems())
    wanted_schemas = _generate_schemas()
    problems.extend(_hand_literal_problems(PRELUDE_SRC, prelude_src, [TABLE_MARKERS, SCHEMA_MARKERS]))
    try:
        # The tables' own generation can raise (a bad CLOSE_RESERVE in the
        # configuration): inside the try, so --check reports a problem line
        # and exits 1 instead of a traceback.
        wanted_tables = _generate_tables()
        assembled = _replace_between(
            _replace_between(prelude_src, TABLE_MARKERS, wanted_tables),
            SCHEMA_MARKERS,
            wanted_schemas,
        )
    except MarkerProblem as exc:
        problems.append(f"{PRELUDE_SRC.relative_to(NEXT)}: {exc}")
        assembled = prelude_src

    drifted: list[str] = []

    if assembled != prelude_src:
        drifted.append(str(PRELUDE_SRC.relative_to(NEXT)))
        if not check_only:
            PRELUDE_SRC.write_text(assembled)

    skip = _undecodable_workflows(problems)
    for path in _workflow_files():
        if path in skip:
            continue
        text = path.read_text()
        problems.extend(_hand_literal_problems(path, text, [PRELUDE_MARKERS]))
        try:
            wanted = generate_workflow_body(path, assembled)
        except MarkerProblem as exc:
            problems.append(f"{path}: {exc}")
            continue
        # The layout rule judges the post-insert text, so a fresh workflow
        # passes it too (U3-R8).
        problems.extend(meta_ok(wanted, path))
        if wanted != text:
            drifted.append(_display(path))
            if not check_only:
                path.write_text(wanted)

    _stamp_agents(problems, drifted, check_only)

    # Step 5 (B4b): hooks.json, generated from the rule registry.
    try:
        wanted_hooks, hook_problems = _hooks_json()
        problems.extend(hook_problems)
        hooks_path = PLUGIN / "hooks" / "hooks.json"
        if not hooks_path.exists() or hooks_path.read_text() != wanted_hooks:
            drifted.append("plugins/vsdd-factory/hooks/hooks.json")
            if not check_only:
                hooks_path.parent.mkdir(parents=True, exist_ok=True)
                hooks_path.write_text(wanted_hooks)
    except Exception as exc:  # a registry fault names itself at the build
        problems.append(f"hooks/hooks.json: the registry could not be generated: {exc}")

    # Step 6 (O-MANIFEST): the workflow manifest, after the stamping.
    manifest_drift, manifest_problems = workflow_manifest_product(PLUGIN, NEXT, check_only=check_only)
    drifted.extend(manifest_drift)
    problems.extend(manifest_problems)

    # Guard: a stamped prelude marker appears only in files the build stamps,
    # scanned over the whole of next/ (excluding virtual environments and
    # caches), looking for both the opening and the closing marker.
    allowed = {p.resolve() for p in _workflow_files()} | {PRELUDE_SRC.resolve()}
    allowed |= {NEXT / "tools" / "build.py", NEXT / "tools" / "check.py"}
    # The harness strips stamped regions by indexOf, and the build's own
    # regression tests quote the marker strings in fixtures.
    allowed |= {
        NEXT / "tests" / "workflows" / "harness.mjs",
        NEXT / "tests" / "workflows" / "universal.test.mjs",
        NEXT / "tests" / "workflows" / "prelude.test.mjs",
        NEXT / "tests" / "lint" / "test_build.py",
        NEXT / "tests" / "lint" / "test_prelude_build.py",
        NEXT / "tests" / "unit" / "test_prelude_tool.py",
    }
    # The design's homes (release-tools, CI-F2): the process record and the
    # copies of the design's directories carry stamped spec markers and are
    # read, never stamped. Folded into the one guard statement, the copies'
    # skip limited to the manifest's directories under tests/design
    # (WR-release-tools-19).
    for path in sorted(NEXT.rglob("*")):
        if not path.is_file() or path.suffix not in (".js", ".mjs", ".md", ".json", ".py", ".toml", ".sh", ".yml", ".yaml"):
            continue
        if (
            any(part in (".venv", "node_modules", "__pycache__", ".pytest_cache", ".ruff_cache", ".git") for part in path.parts)
            or (NEXT / "rewrite") in path.parents
            or (
                (NEXT / "tests" / "design") in path.parents
                and path.relative_to(NEXT / "tests" / "design").parts[0]
                in tomllib.loads((NEXT / "tests" / "design" / "MANIFEST.toml").read_text(encoding="utf-8"))["dirs"]
            )
        ):
            continue
        if path.resolve() in allowed:
            continue
        try:
            text = path.read_text()
        except (UnicodeDecodeError, OSError):
            continue
        for marker in PRELUDE_MARKERS:
            if marker in text:
                problems.append(f"{path}: stamped marker outside the stamping scope")

    return sorted(set(drifted)), problems


def main(argv: list[str]) -> int:
    check_only = "--check" in argv
    drifted, problems = build(check_only=check_only)
    for line in problems:
        print(f"ERROR {line}")
    if check_only:
        if problems:
            print(f"build --check: {len(problems)} problem(s), see the ERROR lines above")
            return 1
        if drifted:
            for name in drifted:
                print(f"DRIFT {name}")
            print(f"build --check: {len(drifted)} file(s) drifted; run tools/build.py")
            return 1
        print("build --check: all generated copies are current")
        return 0
    for name in drifted:
        print(f"WROTE {name}")
    print(f"build: {len(drifted)} file(s) regenerated")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
