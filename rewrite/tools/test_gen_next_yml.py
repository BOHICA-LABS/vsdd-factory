#!/usr/bin/env python3
"""Tests for rewrite/tools/gen_next_yml.py (decision D39, answer 15, revised plan).

Run with the system python (unittest and PyYAML only; the generator's own
checks need nothing else):

  python3 -B rewrite/tools/test_gen_next_yml.py

Every test works on scratch copies; none writes the real root file.  The
heart is the property: for every source in a corpus of spellings, the
generator either exits 2 or writes a text whose parse equals the expected
document -- where the expected document is computed by THIS file's own
transform, from the list in check 3 of the plan, and not imported from the
generator.
"""
from __future__ import annotations

import contextlib
import copy
import importlib.util
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
GENERATOR = REPO / "rewrite" / "tools" / "gen_next_yml.py"
SOURCE = REPO / "next" / ".github" / "workflows" / "ci.yml"
REAL_OUT = REPO / ".github" / "workflows" / "next.yml"

BRANCH = "rewrite/v1"
BRANCHES = [BRANCH, "check/**"]
SETUP_UV = "astral-sh/setup-uv"
MARKER = "# Jobs added by later units go below this line, one job each."


def _load_generator():
    spec = importlib.util.spec_from_file_location("gen_next_yml_under_test", GENERATOR)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_generator_from(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


GEN = _load_generator()


_LOADER, _DUPLICATE_KEY = GEN.make_loader(yaml)


def parse(text: str) -> dict:
    """The test's own reader, through the same loader the generator judges
    with: every scalar mapping key as its raw text, the way GitHub reads
    keys (`on` stays "on", `yes` stays "yes"), so the transform and the
    proof see the same document.  A duplicated key raises ValueError, as
    stock PyYAML's silent last-one-wins would hide it.
    """
    try:
        doc = yaml.load(text, Loader=_LOADER)
    except _DUPLICATE_KEY as exc:
        raise ValueError(f"duplicate mapping key: {exc}") from exc
    assert isinstance(doc, dict), "the document is not a mapping"
    return doc


def _unshared(value):
    """A copy without alias sharing: each PyYAML alias becomes an independent
    copy, the way GitHub documents anchors.  copy.deepcopy would keep the
    sharing."""
    if isinstance(value, dict):
        return {_unshared(k): _unshared(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_unshared(v) for v in value]
    return value


def expected_doc(src: dict) -> dict:
    """The document the output must be (check 3), implemented here from that
    list: name next; on exactly {push: {branches: [rewrite/v1, check/**]}}; the group
    with next- for ci-; defaults.run.working-directory next; for each
    setup-uv step with.working-directory next; each prefix value with next/
    before it; everything else equal.  Anchors are read as copies: the
    transform works on an unshared tree."""
    doc = _unshared(src)
    doc["name"] = "next"
    doc["on"] = {"push": {"branches": list(BRANCHES)}}
    conc = doc.get("concurrency")
    if isinstance(conc, dict) and isinstance(conc.get("group"), str) \
            and conc["group"].startswith("ci-"):
        conc["group"] = "next-" + conc["group"][len("ci-"):]
    defaults = doc.get("defaults")
    if not isinstance(defaults, dict):
        defaults = {}
    run = defaults.get("run")
    if not isinstance(run, dict):
        run = {}
    run["working-directory"] = "next"
    defaults["run"] = run
    doc["defaults"] = defaults
    for job in (doc.get("jobs") or {}).values():
        if not isinstance(job, dict):
            continue
        for step in job.get("steps") or []:
            if not isinstance(step, dict):
                continue
            uses = step.get("uses")
            action = uses.partition("@")[0].strip().lower() if isinstance(uses, str) else ""
            if action == SETUP_UV:
                with_block = dict(step["with"]) if isinstance(step.get("with"), dict) else {}
                with_block["working-directory"] = "next"
                step["with"] = with_block
            elif isinstance(step.get("with"), dict):
                step["with"] = dict(step["with"])
            if action.endswith("setup-node") and isinstance(step.get("with"), dict):
                for key in ("node-version-file", "cache-dependency-path"):
                    if isinstance(step["with"].get(key), str):
                        step["with"][key] = "next/" + step["with"][key]
    return doc


# ------------------------------------------------------------ corpus of spellings
#
# A re-spelling of ci.yml, built from its parsed document so that the spelling
# carries no information.  `lossless` cases must parse exactly as the
# original; the others are sources in their own right.


def _q(s: str) -> str:
    return "'" + s.replace("'", "''") + "'"


def _dq(s: str) -> str:
    return json.dumps(s)


def _scalar(v, double: bool = False) -> str:
    if v is True:
        return "true"
    if v is False:
        return "false"
    if v is None:
        return "null"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, str):
        return _dq(v) if double else _q(v)
    raise AssertionError(f"no scalar emitter for {v!r}")


def _flow(v, double: bool = False) -> str:
    """A value in flow style: a list or a mapping inside a list (the matrix's `exclude` rows) as well as a scalar."""
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k}: {_flow(x, double)}" for k, x in v.items()) + "}"
    if isinstance(v, list):
        return "[" + ", ".join(_flow(x, double) for x in v) + "]"
    return _scalar(v, double)


def _literal(v: str, indent: int, double: bool = False) -> list[str]:
    """Body lines of a block scalar holding `v` (the caller places the
    indicator on the key line)."""
    ends = v.endswith("\n")
    body_source = v[:-1] if ends else v
    return [((" " * indent + line) if line else "") for line in body_source.split("\n")]


def _nested(v, indent: int, double: bool = False) -> list[str]:
    pad = " " * indent
    if isinstance(v, dict):
        out = []
        for key, item in v.items():
            if isinstance(item, dict):
                out.append(f"{pad}{key}:")
                out.extend(_nested(item, indent + 2, double))
            elif isinstance(item, list):
                out.append(f"{pad}{key}: " + _flow(item, double))
            else:
                out.append(f"{pad}{key}: {_scalar(item, double)}")
        return out
    raise AssertionError(f"no nested emitter for {v!r}")


def _emit_step(step: dict, dash_col: int, *, flow: bool = False, bare: bool = False,
               name_first: bool = False, with_first: bool = False,
               quoted_keys: bool = False, double: bool = False) -> list[str]:
    """One step in the chosen spelling, keys at dash_col+2 (or all on one line)."""
    key = lambda k: ('"' + k + '"') if quoted_keys else k  # noqa: E731
    entries = []
    if name_first and "name" in step:
        entries.append(("name", step["name"]))
    if with_first and "with" in step:
        entries.append(("with", step["with"]))
    for k, v in step.items():
        if (name_first and k == "name") or (with_first and k == "with"):
            continue
        entries.append((k, v))
    if flow:
        parts = []
        for k, v in entries:
            if isinstance(v, dict):
                inner = ", ".join(f"{wk}: {_scalar(wv, double)}" for wk, wv in v.items())
                parts.append(f"{k}: {{{inner}}}")
            elif isinstance(v, str) and "\n" in v:
                parts.append(f"{k}: {_dq(v)}")
            else:
                parts.append(f"{k}: {_scalar(v, double)}")
        return [" " * dash_col + "- {" + ", ".join(parts) + "}"]
    ind = " " * (dash_col + 2)
    lines: list[str] = []
    for i, (k, v) in enumerate(entries):
        head_key = (" " * dash_col + "- " + key(k)) if (i == 0 and not bare) else (ind + key(k))
        if isinstance(v, dict):
            lines.append(head_key + ":")
            for wk, wv in v.items():
                lines.append(ind + "  " + wk + ": " + _scalar(wv, double))
        elif isinstance(v, str) and "\n" in v and not double:
            ends = v.endswith("\n")
            lines.append(head_key + ": " + ("|" if ends else "|-"))
            lines.extend(_literal(v, dash_col + 4, double))
        else:
            lines.append(head_key + ": " + _scalar(v, double))
    if bare:
        lines.insert(0, " " * dash_col + "-")
    return lines


def _emit_job_steps(steps: list, *, mode: str) -> list[str]:
    """The steps: list of one job, in the spelling `mode` names."""
    lines = ["    steps:"]
    for step in steps:
        action = ""
        uses = step.get("uses")
        if isinstance(uses, str):
            action = uses.partition("@")[0].strip().lower()
        if mode == "block":
            lines.extend(_emit_step(step, 6))
        elif mode == "name-first":
            lines.extend(_emit_step(step, 6, name_first=True))
        elif mode == "quoted-keys":
            lines.extend(_emit_step(step, 6, quoted_keys=True))
        elif mode == "bare-dash":
            lines.extend(_emit_step(step, 6, bare=True))
        elif mode == "with-first":
            lines.extend(_emit_step(step, 6, with_first=True))
        elif mode == "flow-simple":
            if action == SETUP_UV:
                lines.extend(_emit_step(step, 6))
            else:
                lines.extend(_emit_step(step, 6, flow=True, double=True))
        elif mode == "flow-uv":
            lines.extend(_emit_step(step, 6, flow=(action == SETUP_UV), double=True))
        elif mode == "double":
            lines.extend(_emit_step(step, 6, double=True))
        else:
            raise AssertionError(mode)
    return lines


def _emit_whole_file(steps_mode: str | None = None, *,
                     head: str | None = None,
                     job_mutations: dict | None = None) -> str:
    """A full variant of ci.yml: the parsed jobs re-emitted in `steps_mode`,
    with an optional per-job mutation applied first."""
    src = parse(SOURCE.read_text(encoding="utf-8"))
    if head is None:
        whole = SOURCE.read_text(encoding="utf-8")
        head = whole[:whole.index("\njobs:\n") + 1] + "jobs:\n"
    jobs = copy.deepcopy(src["jobs"])
    if job_mutations:
        for job_id, mutation in job_mutations.items():
            mutation(jobs[job_id])
    body: list[str] = []
    for job_id, job in jobs.items():
        body.append(f"  {job_id}:")
        steps = job.pop("steps")
        lines = []
        for k, v in job.items():
            if isinstance(v, dict):
                lines.append(f"    {k}:")
                lines.extend(_nested(v, 6))
            elif isinstance(v, list):
                lines.append(f"    {k}: [" + ", ".join(_scalar(x) for x in v) + "]")
            else:
                lines.append(f"    {k}: {_scalar(v)}")
        if steps_mode == "flow-list":
            parts = []
            for step in steps:
                parts.append("{" + ", ".join(
                    f"{k}: {_dq(v) if isinstance(v, str) and chr(10) in v else _scalar(v, False)}"
                    if not isinstance(v, dict)
                    else "with: {" + ", ".join(f"{wk}: {_scalar(wv)}" for wk, wv in v.items()) + "}"
                    for k, v in step.items()) + "}")
            lines.append("    steps: [" + ", ".join(parts) + "]")
        else:
            lines.extend(_emit_job_steps(steps, mode=steps_mode or "block"))
        body.extend(lines)
    return head + "\n".join(body) + "\n"


def _real_text() -> str:
    return SOURCE.read_text(encoding="utf-8")


# A job whose reviewed lines were confirmed before the unit that brings the job has landed: the branch its
# ci.yml is read from WHILE the trunk's ci.yml has no such job. Once the trunk's file holds the job, only the
# trunk's file is read (the branch may be gone), and an entry here is dead and may be removed.
JOB_BROUGHT_BY = {"team": "widen/team-harness"}


def _text_with_job(job: str) -> tuple[str, str]:
    """(the text of the ci.yml that holds `job`, where it was read): the trunk's own file when it has the job,
    else the file on the branch of the unit that brings it. A job that stands in neither is an AssertionError:
    a set of reviewed lines must rest on a real file."""
    real = _real_text()
    if job in (yaml.safe_load(real).get("jobs") or {}):
        return real, "the trunk's ci.yml"
    branch = JOB_BROUGHT_BY.get(job)
    assert branch, f"the job {job} is not in the trunk's ci.yml and no unit is named that brings it"
    shown = subprocess.run(
        ["git", "-C", str(REPO), "show", f"refs/heads/{branch}:next/.github/workflows/ci.yml"],
        capture_output=True, text=True)
    assert shown.returncode == 0, (
        f"the job {job} is not in the trunk's ci.yml and the branch {branch} that brings it cannot be read: "
        f"{shown.stderr.strip()}")
    text = shown.stdout
    assert job in (yaml.safe_load(text).get("jobs") or {}), f"{branch}'s ci.yml holds no job {job}"
    return text, f"{branch}'s ci.yml"


def _matched_run_lines(job: dict) -> set[str]:
    """The stripped run lines of one job that the generator's own word rule matches."""
    out: set[str] = set()
    for step in job.get("steps") or []:
        run = step.get("run")
        if isinstance(run, str):
            out |= {stripped for stripped in (line.strip() for line in run.split("\n"))
                    if GEN._GIT_WORD.search(stripped)}
    return out


def _replace(text: str, old: str, new: str) -> str:
    """A scratch edit that must hit: every fixture splice goes through here,
    so a target that no longer occurs fails loudly instead of leaving the
    test running on the unedited source."""
    count = text.count(old)
    assert count == 1, f"fixture target occurs {count} times: {old!r}"
    return text.replace(old, new, 1)


# ------------------------------------------------------------ alias and dup sources
#
# Complete sources in their own right, each exercising one alias or duplicate
# shape.  `must-zero` says whether the generator must exit 0 on it.

_ANCHOR_CONCURRENCY = """# CI
name: ci
on:
  push:
concurrency: &c
  group: ci-${{ github.ref }}
defaults:
  run:
    shell: bash
jobs:
  a:
    runs-on: ubuntu-latest
    concurrency: *c
    steps:
      - run: echo hi
"""

_ANCHOR_MATRIX_INCLUDE = """# CI
name: ci
on:
  push:
concurrency:
  group: ci-${{ github.ref }}
defaults:
  run:
    shell: bash
jobs:
  a:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        include:
          - &uv
            uses: astral-sh/setup-uv@1db35dd8eee11c5894872e0b383ae6c406cf738d
    steps:
      - uses: actions/checkout@v6
      - *uv
"""

_ANCHOR_DEFAULTS_RUN = """# CI
name: ci
on:
  push:
env: &r
  shell: bash
concurrency:
  group: ci-${{ github.ref }}
defaults:
  run: *r
jobs:
  a:
    runs-on: ubuntu-latest
    steps:
      - run: echo hi
"""

_ANCHOR_ENV_GROUP = """# CI
name: ci
on:
  push:
env: &cc {group: 'ci-${{ github.ref }}'}
concurrency: *cc
defaults:
  run:
    shell: bash
jobs:
  a:
    runs-on: ubuntu-latest
    steps:
      - run: echo hi
"""

_REUSE_STEPS = """# CI
name: ci
on:
  push:
concurrency:
  group: ci-${{ github.ref }}
defaults:
  run:
    shell: bash
jobs:
  a:
    runs-on: ubuntu-latest
    steps:
      - &su
        uses: astral-sh/setup-uv@1db35dd8eee11c5894872e0b383ae6c406cf738d
      - uses: actions/setup-node@v7
        with:
          node-version-file: .nvmrc
      - *su
"""

_REUSE_JOB = _REUSE_STEPS.replace("""jobs:
  a:
    runs-on: ubuntu-latest
    steps:
      - &su
        uses: astral-sh/setup-uv@1db35dd8eee11c5894872e0b383ae6c406cf738d
      - uses: actions/setup-node@v7
        with:
          node-version-file: .nvmrc
      - *su
""", """jobs:
  a: &aj
    runs-on: ubuntu-latest
    steps:
      - &su
        uses: astral-sh/setup-uv@1db35dd8eee11c5894872e0b383ae6c406cf738d
      - uses: actions/setup-node@v7
        with:
          node-version-file: .nvmrc
  b: *aj
""")

_ON_TWICE = """# CI
name: ci
on:
  push:
    branches: [main]
"on":
  pull_request:
concurrency:
  group: ci-${{ github.ref }}
defaults:
  run:
    shell: bash
jobs:
  a:
    runs-on: ubuntu-latest
    steps:
      - run: echo hi
"""

_ON_TWICE_REVERSED = """# CI
name: ci
"on":
  pull_request:
on:
  push:
    branches: [main]
concurrency:
  group: ci-${{ github.ref }}
defaults:
  run:
    shell: bash
jobs:
  a:
    runs-on: ubuntu-latest
    steps:
      - run: echo hi
"""

_FLOW_JOB_NO_UV = """# CI
name: ci
on:
  push:
concurrency:
  group: ci-${{ github.ref }}
defaults:
  run:
    shell: bash
jobs:
  fluvial: {name: fluvial, runs-on: ubuntu-latest, timeout-minutes: 10, steps: [{uses: 'actions/checkout@v6'}, {run: 'echo hi'}]}
"""

_FLOW_JOB_WITH_UV = _FLOW_JOB_NO_UV.replace(
    "steps: [{uses: 'actions/checkout@v6'}, {run: 'echo hi'}]}",
    "steps: [{uses: 'astral-sh/setup-uv@1db35dd8eee11c5894872e0b383ae6c406cf738d'}, {run: 'echo hi'}]}",
)

# NY2-C1-1: job ids stock PyYAML folds into one boolean.  GitHub keeps them
# apart as strings, so a `yes` job and a `true` job are two jobs, and a job
# id `on` is not the trigger key.  Each source exits 2 (the proof catches a
# rule's missed edit in the formerly-dropped job), never 0 with a lost job.
_COLLIDING_JOB_IDS = """# CI
name: ci
on:
  push:
concurrency:
  group: ci-${{ github.ref }}
defaults:
  run:
    shell: bash
jobs:
  yes:
    runs-on: ubuntu-latest
    steps:
      - {uses: astral-sh/setup-uv@1db35dd8eee11c5894872e0b383ae6c406cf738d}
      - uses: actions/setup-node@v7
        with: {node-version-file: .nvmrc}
  true:
    runs-on: ubuntu-latest
    steps:
      - run: echo hi
"""

_COLLIDING_JOB_IDS_ALIAS = """# CI
name: ci
on:
  push:
concurrency: &c
  group: ci-${{ github.ref }}
defaults:
  run:
    shell: bash
jobs:
  on:
    runs-on: ubuntu-latest
    concurrency: *c
    steps:
      - run: echo hi
  yes:
    runs-on: ubuntu-latest
    steps:
      - run: echo hi
"""


def _colliding_job_ids_appended() -> str:
    """The same collision on today's ci.yml, below the marker: a job `on`
    with a flow-style setup-uv step, then a job `yes`."""
    extra = (
        "  on:",
        "    name: on",
        "    runs-on: ubuntu-latest",
        "    steps:",
        "      - uses: actions/checkout@v6",
        "      - {uses: astral-sh/setup-uv@1db35dd8eee11c5894872e0b383ae6c406cf738d}",
        "      - run: uv run --frozen pytest -q tests/on",
        "  yes:",
        "    name: yes",
        "    runs-on: ubuntu-latest",
        "    steps:",
        "      - run: echo hi",
    )
    return _real_text() + "\n".join(extra) + "\n"


def _upload_job_appended(path_line: str = "          path: ~/smoke/report.json") -> str:
    """Today's ci.yml with one more job below the marker: a step that uploads
    one file with actions/upload-artifact (the unit e2e-smoke brings the first
    use: its job uploads ~/smoke/report.json, a file under the runner's home)."""
    extra = (
        "  upload:",
        "    name: upload",
        "    runs-on: ubuntu-latest",
        "    steps:",
        "      - run: echo hi",
        "      - name: Upload the report",
        "        if: always()",
        "        uses: actions/upload-artifact@v4",
        "        with:",
        "          name: a-report",
        path_line,
    )
    return _real_text() + "\n".join(extra) + "\n"


def _defaults_run_flow() -> str:
    """defaults.run in flow style: the rules' edit lands over-indented and
    the generated text does not parse -- the proof's other half must refuse
    it (NY2-C1-3)."""
    return _real_text().replace(
        "defaults:\n  run:\n    shell: bash", "defaults:\n  run: {shell: bash}", 1)


class Scratch(unittest.TestCase):
    """Scratch plumbing: run the generator on scratch copies only."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.scratch = Path(self.tmp.name)

    def source_copy(self, text: str) -> Path:
        path = self.scratch / "ci-src.yml"
        path.write_text(text, encoding="utf-8")
        return path

    def generate_text(self, text: str) -> str:
        """The generated text for `text` (exits 2 on a refusal)."""
        return GEN.generate(text, "ci-src.yml")

    def generate_into(self, text: str, name: str = "next-out.yml") -> Path:
        out = self.scratch / name
        argv = ["--source", str(self.source_copy(text)), "--out", str(out)]
        code = GEN.main(argv)
        self.assertEqual(code, 0, "generation refused")
        return out

    def refusal(self, text: str) -> str:
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as taken:
                GEN.generate(text, "ci-src.yml")
        self.assertEqual(taken.exception.code, 2, "a refusal exits 2")
        return err.getvalue()

    def assert_lossless(self, text: str) -> None:
        self.assertEqual(parse(text), parse(_real_text()),
                         "the variant must parse exactly as today's ci.yml")


class TestOutputMatchesCiExceptRuleTwo(Scratch):
    """Today's output parses and equals ci.yml but for the named differences."""

    def setUp(self) -> None:
        super().setUp()
        self.text = self.generate_text(_real_text())
        self.doc = parse(self.text)
        self.src = parse(_real_text())

    def test_named_differences(self):
        self.assertEqual(self.doc["name"], "next")
        self.assertEqual(self.doc["on"], {"push": {"branches": BRANCHES}})
        self.assertEqual(self.doc["permissions"], self.src["permissions"])
        self.assertEqual(self.doc["defaults"],
                         {"run": {"shell": "bash", "working-directory": "next"}})
        self.assertEqual(self.doc["concurrency"]["group"],
                         self.src["concurrency"]["group"].replace("ci-", "next-", 1))
        self.assertEqual(self.doc["concurrency"]["cancel-in-progress"],
                         self.src["concurrency"]["cancel-in-progress"])

    def test_equals_the_own_transform(self):
        self.assertEqual(self.doc, expected_doc(self.src),
                         "the output document is the test transform's document")

    def test_header_comment(self):
        first = self.text.splitlines()[0]
        self.assertTrue(first.startswith("# Generated by rewrite/tools/gen_next_yml.py"))
        self.assertIn("D39", self.text)
        self.assertIn("X3", self.text)
        self.assertIn("not edited by hand", self.text)

    def test_the_trigger_is_the_trunk_and_the_check_branches(self):
        # 2026-12-03: a push of rewrite/v1 or of a branch check/<n> starts the
        # workflow and nothing else does; the group still holds the ref, so
        # a check branch's run and the trunk's never share a group
        self.assertIn("\non:\n  push:\n    branches: [rewrite/v1, 'check/**']\n", self.text)
        self.assertEqual(self.doc["on"], {"push": {"branches": ["rewrite/v1", "check/**"]}})
        self.assertEqual(list(self.doc["on"]), ["push"], "one trigger: no pull_request, no workflow_dispatch")
        self.assertEqual(GEN.BRANCHES, ["rewrite/v1", "check/**"])
        group = self.doc["concurrency"]["group"]
        self.assertTrue(group.startswith("next-"), group)
        self.assertIn("github.ref", group, "the concurrency group holds the ref")

    def test_blank_line_after_the_on_block_is_kept(self):
        self.assertIn(f"    branches: [{BRANCH}, 'check/**']\n\npermissions:", self.text)

    def test_setup_node_reads_next_nvmrc(self):
        for job in self.doc["jobs"].values():
            for step in job.get("steps") or []:
                if str(step.get("uses", "")).partition("@")[0].endswith("setup-node"):
                    self.assertEqual(step.get("with"), {"node-version-file": "next/.nvmrc"})

    def test_setup_uv_works_in_next(self):
        # read from the source this test parses, not a constant: each
        # setup-uv step's `with` in the output is that step's own `with` of
        # the parsed source with working-directory: next added, so a key a
        # later unit gives the step does not make this expectation stale
        checked = 0
        for job_id, src_job in self.src["jobs"].items():
            src_steps = src_job.get("steps") or []
            out_steps = self.doc["jobs"][job_id].get("steps") or []
            self.assertEqual(len(out_steps), len(src_steps),
                             f"jobs.{job_id}.steps are carried in order")
            for src_step, step in zip(src_steps, out_steps):
                if str(step.get("uses", "")).partition("@")[0] == SETUP_UV:
                    checked += 1
                    expected = dict(src_step.get("with") or {})
                    expected["working-directory"] = "next"
                    self.assertEqual(step.get("with"), expected)
        self.assertGreater(checked, 0,
                           "the source holds setup-uv steps and every one was judged")

    def test_marker_line_is_carried(self):
        self.assertIn(MARKER, self.text)


class TestThePropertyOverACorpusOfSpellings(Scratch):
    """The heart: for every corpus source, the generator either exits 2 or
    writes a text whose parse equals the expected document -- the test's own
    transform on the source's own parse.  No case may exit 0 with a
    different document."""

    def cases(self) -> list[tuple[str, str, bool]]:
        """(name, source text, must exit 0).  Lossless cases assert they
        parse as the original; the property below is what every case owes."""
        real = _real_text()
        cases: list[tuple[str, str, bool]] = [("today", real, True)]
        for mode, must_zero in (
            ("block", True),
            ("name-first", True),
            ("quoted-keys", True),
            ("bare-dash", True),
            ("with-first", True),
            ("flow-simple", True),
            ("flow-uv", False),
            ("double", True),
            ("flow-list", False),
        ):
            text = _emit_whole_file(steps_mode=mode)
            if mode != "flow-list":
                self.assert_lossless(text)
            cases.append((f"steps-{mode}", text, must_zero))
        cases.append(("quoted-top-keys", self._quoted_head_variant(), True))
        cases.append(("other-indents", self._other_indents_variant(), True))
        cases.append(("flow-on", self._flow_on_variant(), True))
        cases.append(("setup-uv-with-block", self._setup_uv_with_variant(), True))
        cases.append(("trailing-comments", self._comments_variant(), True))
        cases.append(("quoted-values", self._quoted_values_variant(), True))
        cases.append(("flow-job", _FLOW_JOB_NO_UV, True))
        cases.append(("flow-job-with-setup-uv", _FLOW_JOB_WITH_UV, False))
        cases.append(("on-twice", _ON_TWICE, False))
        cases.append(("on-twice-reversed", _ON_TWICE_REVERSED, False))
        cases.append(("anchor-concurrency", _ANCHOR_CONCURRENCY, False))
        cases.append(("anchor-matrix-include", _ANCHOR_MATRIX_INCLUDE, False))
        cases.append(("anchor-defaults-run", _ANCHOR_DEFAULTS_RUN, False))
        cases.append(("anchor-env-group", _ANCHOR_ENV_GROUP, False))
        cases.append(("reuse-steps", _REUSE_STEPS, True))
        cases.append(("reuse-job", _REUSE_JOB, True))
        cases.append(("colliding-job-ids", _COLLIDING_JOB_IDS, False))
        cases.append(("colliding-job-ids-alias", _COLLIDING_JOB_IDS_ALIAS, False))
        cases.append(("colliding-job-ids-appended", _colliding_job_ids_appended(), False))
        cases.append(("defaults-run-flow", _defaults_run_flow(), False))
        return cases

    def _quoted_head_variant(self) -> str:
        head = (
            '# Continuous integration (package B7). Every job starts from a fresh checkout.\n'
            '"name": ci\n\n'
            '"on":\n'
            '  "push":\n'
            '    "branches": [main, develop]   # develop goes at cutover step X6\n'
            '  "pull_request":\n\n'
            '"permissions":\n'
            '  "contents": read\n\n'
            '"concurrency":\n'
            '  "group": ci-${{ github.ref }}\n'
            '  "cancel-in-progress": ${{ github.event_name == \'pull_request\' }}\n\n'
            '"defaults":\n'
            '  "run":\n'
            '    "shell": bash\n\n'
            "jobs:\n"
        )
        text = _emit_whole_file(steps_mode="block", head=head)
        self.assert_lossless(text)
        return text

    def _other_indents_variant(self) -> str:
        head = (
            '# Continuous integration (package B7). Every job starts from a fresh checkout.\n'
            'name: ci\n\n'
            'on:\n'
            '    push:\n'
            '        branches: [main, develop]   # develop goes at cutover step X6\n'
            '    pull_request:\n\n'
            'permissions:\n'
            '    contents: read\n\n'
            'concurrency:\n'
            '        group: ci-${{ github.ref }}\n'
            '        cancel-in-progress: ${{ github.event_name == \'pull_request\' }}\n\n'
            'defaults:\n'
            '      run:\n'
            '          shell: bash\n\n'
            "jobs:\n"
        )
        text = _emit_whole_file(steps_mode="block", head=head)
        self.assert_lossless(text)
        return text

    def _flow_on_variant(self) -> str:
        head = (
            '# Continuous integration (package B7). Every job starts from a fresh checkout.\n'
            'name: ci\n\n'
            'on: {push: {branches: [main, develop]}, pull_request: null}\n\n'
            'permissions:\n  contents: read\n\n'
            'concurrency:\n  group: ci-${{ github.ref }}\n'
            '  cancel-in-progress: ${{ github.event_name == \'pull_request\' }}\n\n'
            'defaults:\n  run:\n    shell: bash\n\n'
            "jobs:\n"
        )
        text = _emit_whole_file(steps_mode="block", head=head)
        self.assert_lossless(text)
        return text

    def _setup_uv_with_variant(self) -> str:
        text = _emit_whole_file(steps_mode="block", job_mutations={
            "static": lambda job: job["steps"][1].update(
                {"with": {"enable-cache": True, "cache-suffix": "-ci"}}),
        })
        # not lossless: the case exists to give setup-uv a with: block
        return text

    def _comments_variant(self) -> str:
        text = _real_text()
        text = text.replace("name: ci\n", "name: ci   # the old root workflow\n", 1)
        text = text.replace("  group: ci-${{ github.ref }}\n",
                            "  group: ci-${{ github.ref }}   # one group per ref\n", 1)
        text = text.replace("          node-version-file: .nvmrc\n",
                            "          node-version-file: .nvmrc   # the one home\n", 1)
        text = text.replace("    shell: bash\n", "    shell: bash   # what the steps run under\n", 1)
        return text

    def _quoted_values_variant(self) -> str:
        text = _real_text()
        text = text.replace("name: ci\n", "name: 'ci'\n", 1)
        text = text.replace("          node-version-file: .nvmrc\n",
                            '          node-version-file: ".nvmrc"\n', 1)
        return text

    def test_the_property(self):
        cases = self.cases()
        for name, text, must_zero in cases:
            with self.subTest(case=name):
                tmp = tempfile.TemporaryDirectory()
                self.addCleanup(tmp.cleanup)
                scratch = Path(tmp.name)
                try:
                    expected = expected_doc(parse(text))
                except ValueError:
                    expected = None  # the on-twice sources: parse itself refuses
                source = scratch / "ci-src.yml"
                source.write_text(text, encoding="utf-8")
                out_path = scratch / "prop-out.yml"
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    try:
                        code = GEN.main(["--source", str(source), "--out", str(out_path)])
                    except SystemExit as exc:
                        code = exc.code
                if expected is None:
                    self.assertEqual(code, 2, "an unparseable source must refuse")
                    self.assertFalse(out_path.exists(), "a refusal writes nothing")
                elif must_zero:
                    self.assertEqual(code, 0, "this case must generate")
                    self.assertEqual(parse(out_path.read_text(encoding="utf-8")), expected,
                                     "exit 0 with a different document")
                else:
                    if code == 0:
                        self.assertEqual(parse(out_path.read_text(encoding="utf-8")), expected,
                                         "exit 0 with a different document")
                    else:
                        self.assertEqual(code, 2)
                        self.assertFalse(out_path.exists(), "a refusal writes nothing")

    def test_every_declared_zero_case_does_generate(self):
        zeros = [name for name, _text, must_zero in self.cases() if must_zero]
        self.assertIn("today", zeros)
        self.assertIn("steps-name-first", zeros)
        self.assertIn("steps-quoted-keys", zeros)
        self.assertIn("steps-bare-dash", zeros)
        self.assertIn("steps-with-first", zeros)
        self.assertIn("flow-on", zeros)
        self.assertIn("trailing-comments", zeros)
        self.assertIn("quoted-values", zeros)
        self.assertIn("flow-job", zeros)
        self.assertIn("reuse-steps", zeros)
        self.assertIn("reuse-job", zeros)
        self.assertGreater(len(zeros), 5, "the corpus must do real work at exit 0")


class TestRefusals(Scratch):
    """Each refusal of the source scan, in block style and another spelling."""

    def _line_of(self, text: str, needle: str) -> int:
        for number, line in enumerate(text.splitlines(), start=1):
            if needle in line:
                return number
        self.fail(f"{needle!r} not in the scratch source")
        return 0

    def assert_refusal(self, text: str, path_fragment: str, line_needle: str | None = None):
        stderr = self.refusal(text)
        self.assertIn(path_fragment, stderr, stderr)
        if line_needle is not None:
            self.assertIn(f"ci-src.yml:{self._line_of(text, line_needle)}", stderr, stderr)
        return stderr

    def test_unknown_top_level_key(self):
        text = _real_text().replace("permissions:", "surprises:", 1)
        self.assert_refusal(text, "surprises", "surprises:")
        # a quoted spelling refuses the same way
        text_q = _real_text().replace("permissions:", '"surprises":', 1)
        self.assert_refusal(text_q, "surprises", '"surprises":')

    def test_concurrency_group_without_ci_prefix(self):
        text = _real_text().replace("group: ci-${{ github.ref }}",
                                    "group: build-${{ github.ref }}", 1)
        self.assert_refusal(text, "concurrency.group", "group: build-")
        text_q = _real_text().replace("group: ci-${{ github.ref }}",
                                      "group: 'build-${{ github.ref }}'", 1)
        self.assert_refusal(text_q, "concurrency.group", "'build-${{ github.ref }}'")

    def test_extra_key_under_defaults(self):
        text = _real_text().replace(
            "defaults:\n  run:\n    shell: bash",
            "defaults:\n  run:\n    shell: bash\n  env: {A: b}", 1)
        self.assert_refusal(text, "defaults.env", "env: {A: b}")
        text_f = _real_text().replace(
            "defaults:\n  run:\n    shell: bash",
            "defaults: {run: {shell: bash}, env: {A: b}}", 1)
        self.assert_refusal(text_f, "defaults.env", "env: {A: b}")

    def test_extra_key_under_defaults_run(self):
        text = _real_text().replace(
            "    shell: bash",
            "    shell: bash\n    working-directory: elsewhere", 1)
        self.assert_refusal(text, "defaults.run.working-directory", "working-directory: elsewhere")
        text_f = _real_text().replace(
            "defaults:\n  run:\n    shell: bash",
            "defaults:\n  run: {shell: bash, working-directory: elsewhere}", 1)
        self.assert_refusal(text_f, "defaults.run.working-directory", "working-directory: elsewhere")

    def test_job_level_defaults(self):
        text = _real_text().replace(
            "  workflows:\n    name: workflows",
            "  workflows:\n    name: workflows\n    defaults:\n      run:\n        shell: bash", 1)
        self.assert_refusal(text, "jobs.workflows.defaults", "    defaults:")
        text_q = _real_text().replace(
            "  workflows:\n    name: workflows",
            "  workflows:\n    name: workflows\n    \"defaults\":\n      run:\n        shell: bash", 1)
        self.assert_refusal(text_q, "jobs.workflows.defaults", '    "defaults":')

    def test_job_level_uses(self):
        text = _real_text().replace(
            "  workflows:\n    name: workflows",
            "  workflows:\n    name: workflows\n    uses: ./.github/workflows/other.yml", 1)
        self.assert_refusal(text, "jobs.workflows.uses", "uses: ./.github")
        text_q = _real_text().replace(
            "  workflows:\n    name: workflows",
            "  workflows:\n    name: workflows\n    \"uses\": ./.github/workflows/other.yml", 1)
        self.assert_refusal(text_q, "jobs.workflows.uses", '    "uses":')

    def test_step_working_directory(self):
        text = _real_text().replace(
            "      - name: Install the locked environment\n        run: uv sync --frozen",
            "      - name: Install the locked environment\n"
            "        working-directory: somewhere\n        run: uv sync --frozen", 1)
        self.assert_refusal(text, "steps[3].working-directory", "working-directory: somewhere")
        # the same refusal behind a bare dash (another spelling)
        text_d = _real_text().replace(
            "      - name: Install the locked environment",
            "      -\n        name: Install the locked environment\n"
            "        working-directory: somewhere", 1)
        self.assert_refusal(text_d, "steps[3].working-directory", "working-directory: somewhere")

    def test_local_action(self):
        text = _real_text().replace("      - uses: actions/checkout@v6",
                                    "      - uses: ./actions/local", 1)
        stderr = self.assert_refusal(text, "steps[0].uses", "./actions/local")
        self.assertIn("local action", stderr, "the refusal names the rule: a local action")
        text_q = _real_text().replace("      - uses: actions/checkout@v6",
                                      "      - 'uses': ./actions/local", 1)
        self.assert_refusal(text_q, "steps[0].uses", "./actions/local")

    def test_docker_action(self):
        text = _real_text().replace("      - uses: actions/checkout@v6",
                                    "      - uses: docker://alpine:3", 1)
        stderr = self.assert_refusal(text, "steps[0].uses", "docker://alpine:3")
        self.assertIn("docker://", stderr, "the refusal names the rule: a docker:// action")
        text_q = _real_text().replace("      - uses: actions/checkout@v6",
                                      "      - uses: 'docker://alpine:3'", 1)
        self.assert_refusal(text_q, "steps[0].uses", "docker://alpine:3")

    def test_unknown_action(self):
        text = _real_text().replace("      - uses: actions/checkout@v6",
                                    "      - uses: someone/unknown@v1", 1)
        self.assert_refusal(text, "steps[0].uses", "someone/unknown")
        text_f = _real_text().replace("      - uses: actions/checkout@v6",
                                      "      - {uses: someone/unknown@v1}", 1)
        self.assert_refusal(text_f, "steps[0].uses", "someone/unknown")

    def test_unknown_with_key(self):
        text = _real_text().replace(
            "          node-version-file: .nvmrc",
            "          node-version-file: .nvmrc\n          frobnicate: 1", 1)
        self.assert_refusal(text, "with.frobnicate", "frobnicate: 1")
        text_flow = _real_text().replace(
            "        with:\n          node-version-file: .nvmrc",
            "        with: {node-version-file: .nvmrc, frobnicate: 1}", 1)
        self.assert_refusal(text_flow, "with.frobnicate", "frobnicate: 1")

    def test_upload_artifact_path_that_may_be_a_workspace_path(self):
        # The table's kind `outside`: one path under the runner's home is
        # carried; every other spelling may be a workspace path, which the
        # generated step would have to read under next/, and is refused.
        for value in ("report.json", "next/report.json", "/tmp/report.json",
                      "~/../report.json", "${{ runner.temp }}/report.json"):
            text = _upload_job_appended(f"          path: {value}")
            stderr = self.assert_refusal(text, "with.path", f"path: {value}")
            self.assertIn("under the runner's home", stderr, value)
        block = _upload_job_appended("          path: |\n            ~/a.json\n            ~/b.json")
        self.assert_refusal(block, "with.path", "path: |")

    def test_upload_artifact_unknown_key(self):
        text = _upload_job_appended() + "          frobnicate: 1\n"
        self.assert_refusal(text, "with.frobnicate", "frobnicate: 1")

    def test_checkout_path_and_repository_refused(self):
        text = _real_text().replace(
            "      - uses: actions/checkout@v6",
            "      - uses: actions/checkout@v6\n        with:\n"
            "          repository: BOHICA-LABS/other\n          path: src", 1)
        self.assert_refusal(text, "with.repository", "repository: BOHICA-LABS/other")
        self.assert_refusal(text, "with.path", "path: src")
        text_f = _real_text().replace(
            "      - uses: actions/checkout@v6",
            "      - uses: actions/checkout@v6\n        with: "
            "{repository: BOHICA-LABS/other, path: src}", 1)
        self.assert_refusal(text_f, "with.repository", "repository: BOHICA-LABS/other")
        self.assert_refusal(text_f, "with.path", "path: src")

    def test_sparse_checkout_refused(self):
        text = _real_text().replace(
            "      - uses: actions/checkout@v6",
            "      - uses: actions/checkout@v6\n        with:\n          sparse-checkout: next", 1)
        self.assert_refusal(text, "with.sparse-checkout", "sparse-checkout: next")
        text_f = _real_text().replace(
            "      - uses: actions/checkout@v6",
            "      - uses: actions/checkout@v6\n        with: {sparse-checkout: next}", 1)
        self.assert_refusal(text_f, "with.sparse-checkout", "sparse-checkout: next")

    def test_setup_uv_working_directory_in_source(self):
        # job static's setup-uv step: the landed source already holds `with:`
        # with `enable-cache: false` under the `uses` line (that pair occurs
        # three times), so the refused key is spliced INSIDE the existing
        # block, through a target -- the block plus the step after it -- that
        # occurs once: job static's
        tail = ("      - uses: actions/setup-node@v7\n"
                "        with:\n"
                "          node-version-file: .nvmrc\n"
                "      - name: Install the locked environment")
        text = _replace(_real_text(),
                        "          enable-cache: false\n" + tail,
                        "          enable-cache: false\n"
                        "          working-directory: .\n" + tail)
        self.assert_refusal(text, "with.working-directory", "working-directory: .")
        flow = _replace(_real_text(),
                        "        with:\n          enable-cache: false\n" + tail,
                        "        with: {enable-cache: false, working-directory: .}\n"
                        + tail)
        self.assert_refusal(flow, "with.working-directory", "working-directory: .")

    def test_setup_node_cache_without_cache_dependency_path(self):
        text = _real_text().replace(
            "          node-version-file: .nvmrc",
            "          node-version-file: .nvmrc\n          cache: npm", 1)
        self.assert_refusal(text, "with.cache", "cache: npm")
        text_f = _real_text().replace(
            "        with:\n          node-version-file: .nvmrc",
            "        with: {node-version-file: .nvmrc, cache: npm}", 1)
        self.assert_refusal(text_f, "with.cache", "cache: npm")

    def test_prefix_value_not_a_plain_relative_path(self):
        # NY2-R-6: the one check-1 rule with no proof fallback; pinned in two
        # spellings, each naming the document path and the line.
        text = _real_text().replace(
            "          node-version-file: .nvmrc",
            "          node-version-file: ${{ env.F }}", 1)
        stderr = self.assert_refusal(text, "jobs.static.steps[2].with.node-version-file",
                                     "node-version-file: ${{ env.F }}")
        self.assertIn("plain relative workspace path", stderr)
        text_f = _real_text().replace(
            "        with:\n          node-version-file: .nvmrc",
            "        with: {node-version-file: /etc/.nvmrc}", 1)
        self.assert_refusal(text_f, "jobs.static.steps[2].with.node-version-file",
                            "/etc/.nvmrc")

    def test_prefix_value_with_surrounding_space(self):
        text = _real_text().replace(
            "          node-version-file: .nvmrc",
            "          node-version-file: ' .nvmrc'", 1)
        self.assert_refusal(text, "with.node-version-file", "' .nvmrc'")

    def test_prefix_value_with_dotdot_segment(self):
        text = _real_text().replace(
            "          node-version-file: .nvmrc",
            "          node-version-file: ../.nvmrc", 1)
        self.assert_refusal(text, "with.node-version-file", "../.nvmrc")
        text_f = _real_text().replace(
            "        with:\n          node-version-file: .nvmrc",
            "        with: {node-version-file: ../.nvmrc}", 1)
        self.assert_refusal(text_f, "with.node-version-file", "../.nvmrc")

    def test_prefix_value_already_prefixed(self):
        text = _real_text().replace(
            "          node-version-file: .nvmrc",
            "          node-version-file: next/.nvmrc", 1)
        stderr = self.assert_refusal(text, "with.node-version-file", "next/.nvmrc")
        self.assertIn("no leading `next/`", stderr,
                      "the refusal says why an already-prefixed value needs a person")

    def test_volumes_under_jobs(self):
        job = (
            "  boxed:",
            "    name: boxed",
            "    runs-on: ubuntu-latest",
            "    container:",
            "      image: git:latest",
            "      volumes:",
            "        - /mnt/store:/mnt/store",
            "    steps:",
            "      - uses: actions/checkout@v6",
            "      - run: echo hello",
        )
        text = _real_text() + "\n".join(job) + "\n"
        self.assert_refusal(text, "jobs.boxed.container.volumes", "volumes:")
        # flow spelling, and one level deeper under services:
        job2 = (
            "  boxed2:",
            "    name: boxed2",
            "    runs-on: ubuntu-latest",
            "    services:",
            "      redis:",
            "        image: redis:7",
            "        volumes: ['/mnt/store:/mnt/store']",
            "    steps:",
            "      - uses: actions/checkout@v6",
            "      - run: echo hello",
        )
        text2 = _real_text() + "\n".join(job2) + "\n"
        self.assert_refusal(text2, "volumes", "volumes: ['")

    def test_hash_files(self):
        text = _real_text().replace(
            "        run: uv sync --frozen",
            "        run: echo \"${{ hashFiles('x') }}\"", 1)
        self.assert_refusal(text, "jobs.static.steps[3].run", "hashFiles(")
        text_upper = _real_text().replace(
            "        run: uv sync --frozen",
            "        run: echo \"${{ HASHFILES('x') }}\"", 1)
        self.assert_refusal(text_upper, "jobs.static.steps[3].run", "HASHFILES(")

    def test_hash_files_on_a_key(self):
        # rule (d) holds for keys too, not only values
        text = _real_text().replace(
            "permissions:\n  contents: read",
            "permissions:\n  contents: read\nenv:\n  'hashFiles(hint)': see the readme", 1)
        self.assert_refusal(text, "env.hashFiles(hint)", "hashFiles(hint)")
        text_f = _real_text().replace(
            "permissions:\n  contents: read",
            "permissions:\n  contents: read\nenv: {'hashFiles(hint)': see the readme}", 1)
        self.assert_refusal(text_f, "env.hashFiles(hint)", "hashFiles(hint)")

    def test_github_workspace_spellings(self):
        for spelling in ("github.workspace", "github.Workspace", "github['workspace']",
                         'github["workspace"]'):
            text = _real_text().replace(
                "        run: uv sync --frozen",
                "        run: echo \"${{ " + spelling + " }}\"", 1)
            self.assert_refusal(text, "jobs.static.steps[3].run", spelling)
        text = _real_text().replace(
            "        run: uv sync --frozen", "        run: echo \"$GITHUB_WORKSPACE\"", 1)
        self.assert_refusal(text, "jobs.static.steps[3].run", "GITHUB_WORKSPACE")
        text_q = _real_text().replace(
            "        run: uv sync --frozen", "        run: \"echo $GITHUB_WORKSPACE\"", 1)
        self.assert_refusal(text_q, "jobs.static.steps[3].run", "GITHUB_WORKSPACE")

    def test_colliding_job_ids_are_never_dropped(self):
        # NY2-C1-1: job ids PyYAML alone would fold into one value (yes /
        # true / on / off / no / null) stay the distinct jobs GitHub runs.
        # Each source refuses at the dropped job's path -- never exit 0 with
        # a job silently missing from the generated file.
        stderr = self.refusal(_COLLIDING_JOB_IDS)
        self.assertIn("jobs.yes.steps[0]", stderr, stderr)
        stderr = self.refusal(_COLLIDING_JOB_IDS_ALIAS)
        self.assertIn("jobs.on.concurrency", stderr, stderr)
        stderr = self.refusal(_colliding_job_ids_appended())
        self.assertIn("jobs.on.steps[1]", stderr, stderr)

    def test_git_command_line(self):
        text = _real_text().replace("        run: uv sync --frozen",
                                    "        run: git status -s", 1)
        stderr = self.assert_refusal(text, "run", "git status -s")
        self.assertIn("REVIEWED_GIT_LINES", stderr, stderr)
        text_block = _real_text().replace(
            "        run: uv sync --frozen",
            "        run: |\n          uv sync --frozen\n          git diff --name-only HEAD~1", 1)
        self.assert_refusal(text_block, "run", "git diff --name-only HEAD~1")

    def test_git_tokenisation_edge_shapes(self):
        # NY2-C1-4: git spelled through substitution, grouping, command
        # substitution, a quoted interpreter argument, or quoting of its own
        # -- each is refused, not carried unreviewed.
        # (the first line was `have="$(git --version)"` until 2026-12-03, when
        # that very line of the job team was reviewed; the shape, git inside
        # a command substitution in an assignment, is kept)
        for line in (
            'have="$(git rev-parse --short HEAD)"',
            "(git status)",
            "`git rev-parse HEAD`",
            "bash -c 'git status'",
            '"git" status',
        ):
            self.assertNotIn(line, GEN.REVIEWED_GIT_LINES, "a fixture's line must not be a reviewed line")
            text = _real_text().replace(
                "        run: uv sync --frozen", "        run: |-\n          " + line, 1)
            self.assert_refusal(text, "jobs.static.steps[3].run", line)

    def test_git_word_match_catches_more_spellings(self):
        # NY2-C1-5: the word git on the line decides, not the token shape.
        for line in (
            "${GIT:-git} diff --name-only",
            "python3 -c 'import subprocess; subprocess.run([\"git\", \"diff\", \"--name-only\"])'",
            'python3 -c "import subprocess; subprocess.run([\'git\', \'diff\'])"',
            "git-lfs pull",
        ):
            text = _real_text().replace(
                "        run: uv sync --frozen", "        run: |-\n          " + line, 1)
            self.assert_refusal(text, "jobs.static.steps[3].run", line)

    def test_git_indirection(self):
        # the assignment line holds the word git, so it is flagged; a use
        # site whose value is spelled elsewhere (G from an env: block) is not
        text = _real_text().replace(
            "        run: uv sync --frozen", "        run: |-\n          G=git; $G status", 1)
        self.assert_refusal(text, "jobs.static.steps[3].run", "G=git; $G status")
        inherited = _real_text().replace(
            "        run: uv sync --frozen", "        run: |-\n          \"$G\" status", 1)
        out = self.generate_into(inherited)
        self.assertEqual(parse(out.read_text(encoding="utf-8")),
                         expected_doc(parse(inherited)),
                         "a use site whose value is spelled elsewhere is carried")

    def test_git_line_where_a_hash_is_not_a_comment(self):
        # NY2-R-3: a `#` inside a word does not start a shell comment, so the
        # line is scanned whole and the git call on it is not overlooked.
        for line in (
            'ref="${GITHUB_REF#refs/heads/}"; git checkout "$ref"',
            "test $# -eq 0 || git diff --stat",
            "curl -fsSL https://x.test/a#b && git log -1",
        ):
            text = _real_text().replace(
                "        run: uv sync --frozen", "        run: |-\n          " + line, 1)
            self.assert_refusal(text, "jobs.static.steps[3].run", line)

    def test_git_called_by_path_or_backslash(self):
        # NY2-R-4: the token's basename decides, so these are git calls too.
        for line in ("/usr/bin/git status", "\\git status"):
            text = _real_text().replace(
                "        run: uv sync --frozen", "        run: |-\n          " + line, 1)
            self.assert_refusal(text, "jobs.static.steps[3].run", line)

    def test_git_as_an_argument_token(self):
        # NY2-B-1 / NY2-R-5: the broad match flags any token `git`; the escape
        # hatch is a person's REVIEWED_GIT_LINES entry, not silent carrying.
        # (the line was `... git openssh-server ca-certificates curl` until
        # 2026-12-03, when that very line of the job team was reviewed; the
        # fixture keeps its shape, git as one argument among package names)
        line = "apt-get install -y -q --no-install-recommends git rsync ca-certificates"
        self.assertNotIn(line, GEN.REVIEWED_GIT_LINES, "the fixture's line must not be a reviewed line")
        text = _real_text().replace(
            "        run: uv sync --frozen", "        run: |-\n          " + line, 1)
        stderr = self.assert_refusal(text, "jobs.static.steps[3].run", line)
        self.assertIn("REVIEWED_GIT_LINES", stderr, stderr)
        self.addCleanup(setattr, GEN, "REVIEWED_GIT_LINES", GEN.REVIEWED_GIT_LINES)
        # the set under test is the shipped set joined with the line, not a
        # replacement for it: the landed source's own reviewed lines must stay
        GEN.REVIEWED_GIT_LINES = GEN.REVIEWED_GIT_LINES | {line}
        out = self.generate_into(text)
        self.assertEqual(parse(out.read_text(encoding="utf-8")),
                         expected_doc(parse(text)),
                         "a reviewed argument line is carried and the proof passes")

    def test_on_written_twice_both_orders(self):
        # NY2-R-1: `on:` and `"on":` are one key to GitHub, whatever PyYAML
        # makes of the bare word; either order refuses, naming the path.
        for source, label in ((_ON_TWICE, "bare first"), (_ON_TWICE_REVERSED, "quoted first")):
            with self.subTest(order=label):
                stderr = self.refusal(source)
                self.assertIn("$.on", stderr, stderr)
                self.assertIn("one key", stderr, stderr)

    def test_reviewed_git_line_passes(self):
        text = _real_text().replace("        run: uv sync --frozen",
                                    "        run: git status -s", 1)
        self.addCleanup(setattr, GEN, "REVIEWED_GIT_LINES", GEN.REVIEWED_GIT_LINES)
        # the set under test is the shipped set joined with the line, not a
        # replacement for it: the landed source's own reviewed lines must stay
        GEN.REVIEWED_GIT_LINES = GEN.REVIEWED_GIT_LINES | {"git status -s"}
        out = self.generate_into(text)
        self.assertEqual(parse(out.read_text(encoding="utf-8")),
                         expected_doc(parse(text)),
                         "a reviewed line is carried and the proof passes")

    def test_reviewed_set_is_the_git_floor_lines_of_the_source(self):
        # the shipped set is held to its lines, one named set a job: every
        # member of a job's set is a stripped run line of THAT job that the
        # generator's own word rule matches, in the real ci.yml -- or, for a
        # job a unit brings that has not landed yet (JOB_BROUGHT_BY), in that
        # unit's ci.yml, read only while the trunk's file has no such job --
        # so a line that leaves its job fails here, and so does a member of a
        # job that stands in no file; and every matched run line of the real
        # source is a member, which the generator's acceptance of the real
        # file (test_real_file_is_current) shows the same way.  Measured at
        # 16a3b5c2 on 2026-12-02: six members, all of the job git-floor; on
        # 2026-12-03 four more, of the job team (not asserted).
        src = parse(_real_text())
        self.assertIn("git-floor", src["jobs"], "the job git-floor is in the source")
        self.assertEqual(set(GEN.REVIEWED_GIT_LINES),
                         set().union(*GEN.REVIEWED_BY_JOB.values()),
                         "the shipped set is the union of the sets of its jobs and nothing else")
        self.assertEqual(set(GEN.REVIEWED_BY_JOB["git-floor"]), set(GEN.REVIEWED_GIT_FLOOR))
        self.assertEqual(set(GEN.REVIEWED_BY_JOB["team"]), set(GEN.REVIEWED_TEAM))
        on_the_trunk: set[str] = set()
        for job, members in GEN.REVIEWED_BY_JOB.items():
            with self.subTest(job=job):
                text, where = _text_with_job(job)
                doc = parse(text)
                matched = _matched_run_lines(doc["jobs"][job])
                self.assertTrue(matched, f"the job {job} holds run lines the word rule matches ({where})")
                self.assertEqual(set(members), matched,
                                 f"the set of the job {job} is exactly that job's matched lines ({where})")
                if job in src["jobs"]:
                    on_the_trunk |= matched
                else:
                    # the unit's file is a source in its own right: every
                    # matched run line of it is a member of the shipped set
                    everywhere_there: set[str] = set()
                    for other in doc["jobs"].values():
                        everywhere_there |= _matched_run_lines(other)
                    self.assertEqual(everywhere_there - set(GEN.REVIEWED_GIT_LINES), set(),
                                     f"every matched run line of {where} is a member")
        self.assertEqual(on_the_trunk, set().union(
            *(members for job, members in GEN.REVIEWED_BY_JOB.items() if job in src["jobs"])))
        everywhere: set[str] = set()
        for job in src["jobs"].values():
            everywhere |= _matched_run_lines(job)
        self.assertEqual(everywhere, on_the_trunk,
                         "every matched run line of the real source is a member, of the set of its job")

    def test_removing_a_reviewed_line_refuses_the_real_source(self):
        # the break behind the test above: with any one member taken out of
        # the shipped set, the ci.yml that holds the member's job no longer
        # generates -- the refusal names the now-unreviewed line and
        # REVIEWED_GIT_LINES.  That file is the real ci.yml for a job the
        # trunk holds, and the bringing unit's ci.yml for a job it does not
        # hold yet (with the whole set, that file generates: shown first).
        shipped = GEN.REVIEWED_GIT_LINES
        self.assertTrue(shipped, "the shipped set holds reviewed lines")
        self.addCleanup(setattr, GEN, "REVIEWED_GIT_LINES", shipped)
        tried: set[str] = set()
        for job, members in GEN.REVIEWED_BY_JOB.items():
            text, where = _text_with_job(job)
            GEN.REVIEWED_GIT_LINES = shipped
            self.generate_text(text)  # the whole set carries the file (a refusal would exit here)
            for member in sorted(members):
                with self.subTest(job=job, member=member, source=where):
                    GEN.REVIEWED_GIT_LINES = shipped - {member}
                    stderr = self.refusal(text)
                    self.assertIn(member, stderr, stderr)
                    self.assertIn("REVIEWED_GIT_LINES", stderr, stderr)
                    tried.add(member)
        self.assertEqual(tried, set(shipped), "every member of the shipped set was taken out once")

    def test_duplicate_mapping_key(self):
        text = _real_text().replace("permissions:\n  contents: read",
                                    "permissions:\n  contents: read\n\npermissions:\n  contents: write", 1)
        stderr = self.refusal(text)
        self.assertIn("duplicate mapping key", stderr, stderr)
        self.assertIn("$.permissions", stderr, "the refusal names the key's document path")

    def test_merge_key_refused(self):
        text = _real_text().replace("permissions:\n  contents: read",
                                    "permissions:\n  <<: {contents: read}", 1)
        stderr = self.refusal(text)
        self.assertIn("merge key", stderr, stderr)
        self.assertIn("permissions", stderr, "the refusal names the place")

    def test_carriage_return(self):
        text = _real_text().replace("\n", "\r\n")
        stderr = self.refusal(text)
        self.assertIn("carriage return", stderr, stderr)
        self.assertIn("ci-src.yml:1", stderr, stderr)

    def test_tab(self):
        text = _real_text().replace("    shell: bash", "\tshell: bash", 1)
        stderr = self.refusal(text)
        self.assertIn("tab", stderr, stderr)

    def test_refused_generation_writes_nothing(self):
        out = self.scratch / "never.yml"
        text = _real_text().replace("permissions:", "surprises:", 1)
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                GEN.main(["--source", str(self.source_copy(text)), "--out", str(out)])
        self.assertFalse(out.exists(), "a refused generation writes nothing")

    def test_refused_generation_leaves_a_prewritten_out_untouched(self):
        out = self.generate_into(_real_text())
        before = out.read_bytes()
        text = _real_text().replace("permissions:", "surprises:", 1)
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                GEN.main(["--source", str(self.source_copy(text)), "--out", str(out)])
        self.assertEqual(out.read_bytes(), before,
                         "a refusal never rewrites an existing --out")


class TestCarriedShapes(Scratch):
    """Shapes and run lines the scan must carry: each exits 0, proof passing."""

    def _carried(self, text: str, label: str):
        out = self.generate_into(text, name=f"carried-{label}.yml")
        self.assertEqual(parse(out.read_text(encoding="utf-8")), expected_doc(parse(text)),
                         f"{label}: the proof must pass")

    def test_upload_artifact_of_a_file_under_the_home(self):
        text = _upload_job_appended()
        self._carried(text, "upload-home")
        out = self.generate_text(text)
        self.assertIn("        uses: actions/upload-artifact@v4\n        with:\n          name: a-report\n"
                      "          path: ~/smoke/report.json\n", out,
                      "the step is carried word for word: no next/ before a path under the home")
        seven = dict(GEN.ACTIONS["actions/upload-artifact"])
        self.assertEqual(sorted(seven), ["compression-level", "if-no-files-found", "include-hidden-files",
                                         "name", "overwrite", "path", "retention-days"],
                         "the seven inputs of upload-artifact v4's action.yml")
        self.assertEqual(seven.pop("path"), "outside")
        self.assertEqual(set(seven.values()), {"plain"})

    def test_matrix_of_quoted_strings(self):
        text = _real_text().replace(
            "        os: [ubuntu-latest, macos-latest]",
            "        os: ['ubuntu-latest', 'macos-latest']", 1)
        self._carried(text, "quoted-matrix")

    def test_matrix_of_quoted_strings_block_style(self):
        text = _real_text().replace(
            "        os: [ubuntu-latest, macos-latest]",
            "        os:\n          - 'ubuntu-latest'\n          - \"macos-latest\"", 1)
        self._carried(text, "quoted-matrix-block")

    def test_nan_env_value_carried(self):
        # NaN is not equal to itself; the proof compares it as equal anyway.
        text = _real_text().replace(
            "permissions:\n  contents: read",
            "env:\n  X: .nan\npermissions:\n  contents: read", 1)
        self._carried(text, "nan-env")

    def test_empty_with_block_carried(self):
        # a null `with:` on a step the rules do not touch stays null; the
        # splice is the validate job's checkout, whose next line is the step
        # after it (NY2-C1-2: the old target did not occur, and the test ran
        # on the unedited file, hiding a null-with: becoming {})
        text = _replace(
            _real_text(),
            "      - uses: actions/checkout@v6\n      - name: Install Claude Code",
            "      - uses: actions/checkout@v6\n        with:\n"
            "      - name: Install Claude Code")
        self._carried(text, "empty-with")

    def test_runs_on_as_a_list(self):
        text = _real_text().replace("    runs-on: ubuntu-latest\n    timeout-minutes: 15",
                                    "    runs-on: [ubuntu-latest]\n    timeout-minutes: 15", 1)
        self._carried(text, "runs-on-list")

    def test_container_with_ports_and_options(self):
        job = (
            "  boxed:",
            "    name: boxed",
            "    runs-on: ubuntu-latest",
            "    container:",
            "      image: ubuntu:22.04",
            "      options: --cap-add=NET_ADMIN",
            "      ports:",
            "        - 8080:80",
            "    steps:",
            "      - uses: actions/checkout@v6",
            "      - run: echo hello",
        )
        self._carried(_real_text() + "\n".join(job) + "\n", "container-ports-options")

    def test_services_without_volumes(self):
        job = (
            "  serviced:",
            "    name: serviced",
            "    runs-on: ubuntu-latest",
            "    services:",
            "      redis:",
            "        image: redis:7",
            "    steps:",
            "      - uses: actions/checkout@v6",
            "      - run: echo hello",
        )
        self._carried(_real_text() + "\n".join(job) + "\n", "services")

    def test_matrix_include_with_container(self):
        text = _real_text().replace(
            "        claude: [\"2.1.331\", latest]   # the roster's floor; the newest release",
            "        claude: [\"2.1.331\", latest]   # the roster's floor; the newest release\n"
            "        include:\n"
            "          - claude: latest\n"
            "            container: git:latest", 1)
        self._carried(text, "matrix-include-container")

    def test_run_lines_without_git_analysis(self):
        for i, line in enumerate((
            "uv lock --check",
            "python3 -B tools/build.py --check",
            "node --check x.mjs",
            "jq --raw-output '.x' a.json",
            "uv run --no-sync python tools/check.py static",
        )):
            text = _real_text().replace("        run: uv sync --frozen",
                                        "        run: " + line, 1)
            self._carried(text, f"run-line-{i}")

    def test_scheme_url_is_not_a_pathspec(self):
        text = _real_text().replace(
            "        run: uv sync --frozen",
            "        run: curl -fsSL https://example.test/install.sh", 1)
        self._carried(text, "scheme-url")


class TestCheckFlag(Scratch):
    """--check: 0 on a fresh output, 1 with a diff, 1 missing, 2 a refusal."""

    def test_check_zero_then_one(self):
        out = self.generate_into(_real_text())
        argv = ["--source", str(self.source_copy(_real_text())), "--out", str(out), "--check"]
        self.assertEqual(GEN.main(argv), 0)
        out.write_text(out.read_text(encoding="utf-8").replace("next", "nxxt", 1),
                       encoding="utf-8")
        self.assertEqual(GEN.main(argv), 1)

    def test_check_prints_a_diff(self):
        out = self.generate_into(_real_text())
        out.write_text(out.read_text(encoding="utf-8").replace("next", "nxxt", 1),
                       encoding="utf-8")
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            self.assertEqual(GEN.main(["--source", str(self.source_copy(_real_text())),
                                       "--out", str(out), "--check"]), 1)
        self.assertIn("---", stdout.getvalue())
        self.assertIn("+++", stdout.getvalue())

    def test_check_missing_is_one(self):
        missing = self.scratch / "absent" / "next.yml"
        self.assertEqual(GEN.main(["--source", str(self.source_copy(_real_text())),
                                   "--out", str(missing), "--check"]), 1)

    def test_check_refusal_is_two(self):
        out = self.scratch / "refused.yml"
        text = _real_text().replace("permissions:", "surprises:", 1)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as taken:
                GEN.main(["--source", str(self.source_copy(text)),
                          "--out", str(out), "--check"])
        self.assertEqual(taken.exception.code, 2, "a refusal exits 2, --check or not")
        self.assertFalse(out.exists(), "a refused --check writes nothing")

    def test_missing_source_is_two_with_a_message(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(GEN.main(["--source", str(self.scratch / "gone.yml"),
                                       "--out", str(self.scratch / "o.yml")]), 2)
        self.assertIn("cannot read --source", err.getvalue())


class TestKeptBehaviour(Scratch):
    """What still means something from the previous rounds."""

    def test_real_file_is_current(self):
        if not REAL_OUT.exists():
            self.fail(f"{REAL_OUT} does not exist; run the generator on the defaults first")
        argv = ["--source", str(SOURCE), "--out", str(REAL_OUT), "--check"]
        self.assertEqual(GEN.main(argv), 0, "the real root file is the generator's output")
        self.assertEqual(parse(REAL_OUT.read_text(encoding="utf-8")),
                         expected_doc(parse(_real_text())))

    def test_appended_job_below_the_marker_is_carried_byte_for_byte(self):
        # the appended job takes an id the source does not hold, asserted
        # against the parsed source's jobs so the fixture cannot collide again
        src_doc = parse(_real_text())
        job_id = "probe-job"
        self.assertNotIn(job_id, src_doc["jobs"],
                         "the appended id does not collide with the source's jobs")
        job = (
            f"  {job_id}:",
            f"    name: {job_id}",
            "    runs-on: ubuntu-latest",
            "    timeout-minutes: 10",
            "    container: git:latest",
            "    steps:",
            "      - uses: actions/checkout@v6",
            "      - name: One thing",
            "        run: echo hello",
        )
        text = _real_text() + "\n".join(job) + "\n"
        out = self.generate_into(text)
        out_text = out.read_text(encoding="utf-8")
        out_lines = out_text.splitlines()
        position = out_lines.index(job[0])
        self.assertEqual(out_lines[position:position + len(job)], list(job),
                         "the appended job is carried byte for byte")
        self.assertEqual(out_lines[position - 1],
                         _real_text().rstrip("\n").rsplit("\n", 1)[-1],
                         "the appended job follows the source's last line")
        # the marker line is carried, and that a job stands below it is held
        # by what the source has: the marker is followed by a blank line and
        # the id line of the source's first job below it (today `  git-floor:`)
        self.assertIn(MARKER, out_text, "the marker line is carried")
        source_lines = _real_text().splitlines()
        marker_at = source_lines.index(MARKER)
        self.assertEqual(source_lines[marker_at + 1], "",
                         "the marker line is followed by a blank line in the source")
        below = [jid for jid in src_doc["jobs"]
                 if source_lines.index(f"  {jid}:") > marker_at]
        self.assertTrue(below, "the source holds a job below the marker")
        self.assertEqual(source_lines[marker_at + 2], f"  {below[0]}:",
                         "the first job below the marker follows the blank line")

    def test_run_block_of_key_looking_lines_is_carried_byte_for_byte(self):
        deceptive = (
            "      - name: Deceptive lines",
            "        run: |",
            "          name: not-the-workflow-name",
            "          node-version-file: .nvmrc",
            "          with:",
            "          # on: a comment that looks like a trigger",
            "          working-directory: nowhere",
            "          paths: are not filters here",
        )
        text = _real_text().replace(
            "      - name: Install the locked environment",
            "\n".join(deceptive) + "\n      - name: Install the locked environment", 1)
        out = self.generate_into(text)
        out_lines = out.read_text(encoding="utf-8").splitlines()
        start = out_lines.index(deceptive[0])
        self.assertEqual(out_lines[start:start + len(deceptive)], list(deceptive),
                         "the run block's lines survive byte for byte")

    def test_deterministic(self):
        first = self.generate_into(_real_text(), "one.yml").read_bytes()
        second = self.generate_into(_real_text(), "two.yml").read_bytes()
        self.assertEqual(first, second, "two runs of the generator agree byte for byte")

    def test_check_stale_leaves_the_out_file_unchanged(self):
        out = self.generate_into(_real_text())
        stale = out.read_text(encoding="utf-8").replace("next", "nxxt", 1)
        out.write_text(stale, encoding="utf-8")
        argv = ["--source", str(self.source_copy(_real_text())), "--out", str(out), "--check"]
        self.assertEqual(GEN.main(argv), 1, "the stale file is reported stale")
        self.assertEqual(out.read_text(encoding="utf-8"), stale, "--check writes nothing")

    def test_check_crlf_only_difference_returns_one(self):
        out = self.generate_into(_real_text())
        out.write_bytes(out.read_bytes().replace(b"\n", b"\r\n"))
        argv = ["--source", str(self.source_copy(_real_text())), "--out", str(out), "--check"]
        self.assertEqual(GEN.main(argv), 1,
                         "an invisible-bytes difference is a stale file, not a current one")

    def test_appended_job_trailing_space_line_carried_byte_for_byte(self):
        job = (
            "  spaced:",
            "    name: spaced",
            "    runs-on: ubuntu-latest",
            "    steps:",
            "      - uses: actions/checkout@v6",
            "      - name: Trailing space",
            "        run: |",
            "          keep me  ",
            "          and me",
        )
        text = _real_text() + "\n".join(job) + "\n"
        out = self.generate_into(text)
        out_lines = out.read_text(encoding="utf-8").splitlines()
        position = out_lines.index(job[0])
        self.assertEqual(out_lines[position:position + len(job)], list(job),
                         "a run block's trailing-space line survives byte for byte")

    def test_generating_from_the_output_is_a_refusal(self):
        once = self.generate_into(_real_text(), "once.yml").read_text(encoding="utf-8")
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as taken:
                GEN.generate(once, "once.yml")
        self.assertEqual(taken.exception.code, 2)
        self.assertIn("defaults.run", err.getvalue(),
                      "the output's defaults.run.working-directory is not a legal input;"
                      " the generator says so")

    def test_one_final_newline_and_no_tab(self):
        for suffix, label in (("", "no final newline"), ("\n", "one"), ("\n\n", "two")):
            with self.subTest(label=label):
                text = _real_text().rstrip("\n") + suffix
                # the output ends with the built text's own last line, read
                # from that text, and exactly one newline -- the marker line
                # ceased to be the source's last line when job git-floor
                # landed below it
                last = text.rstrip("\n").rsplit("\n", 1)[-1].encode("utf-8")
                body = self.generate_into(text, f"nl-{label}.yml").read_bytes()
                self.assertTrue(body.endswith(last + b"\n"), "exactly one newline")
                self.assertFalse(body.endswith(b"\n\n"), "not two")
                self.assertNotIn(b"\t", body, "no tab anywhere")

    def test_output_directory_holds_no_stray_files(self):
        self.generate_into(_real_text())
        names = sorted(p.name for p in self.scratch.iterdir())
        self.assertEqual(names, ["ci-src.yml", "next-out.yml"])

    def test_header_notes_the_setup_node_divergence(self):
        self.assertIn("packageManager", GEN.__doc__)
        self.assertIn("devEngines", GEN.__doc__)
        self.assertIn("regenerate the root file before the next push", GEN.__doc__)


class TestMissingPyYAML(Scratch):
    """Without PyYAML the generator exits 2 with the remedy; the import sits
    behind a function the test can make fail."""

    def test_exit_two_with_remedy(self):
        def broken():
            raise ImportError("no yaml here")
        original = GEN.import_yaml
        self.addCleanup(setattr, GEN, "import_yaml", original)
        GEN.import_yaml = broken
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as taken:
                GEN.require_yaml()
        self.assertEqual(taken.exception.code, 2)
        self.assertIn("cd next && uv run --no-sync python -B ../rewrite/tools/gen_next_yml.py",
                      err.getvalue(), err.getvalue())
        self.assertEqual(err.getvalue().count("\n"), 1, "one line")

    def test_remedy_carries_the_callers_arguments(self):
        def broken():
            raise ImportError("no yaml here")
        original = GEN.import_yaml
        self.addCleanup(setattr, GEN, "import_yaml", original)
        GEN.import_yaml = broken
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as taken:
                GEN.main(["--check"])
        self.assertEqual(taken.exception.code, 2)
        self.assertIn("--check", err.getvalue(),
                      "the remedy appends the caller's argv to the command")


class TestOutputProof(Scratch):
    """With one text rule disabled in a scratch copy of the generator, the
    proof refuses and names the path; nothing is written."""

    DISABLES = {
        "defaults": ('    pair = _root_pair(root, "defaults")\n    if pair is not None:\n'
                     '        for k, v in _pairs(pair[1]):',
                     '    pair = None\n    if pair is not None:\n'
                     '        for k, v in _pairs(pair[1]):'),
        "setup-uv": ('                if action == "astral-sh/setup-uv" and not step.flow_style:',
                     '                if False:'),
        "prefix": ('if ACTIONS.get(action, {}).get(_text(wk)) == "prefix"',
                   'if False'),
    }

    def proof_refusal(self, disable: str, text: str) -> tuple[str, Path]:
        source = GENERATOR.read_text(encoding="utf-8")
        old, new = self.DISABLES[disable]
        self.assertEqual(source.count(old), 1, f"the {disable} disable is unambiguous")
        scratch_gen = self.scratch / f"gen-{disable}.py"
        scratch_gen.write_text(source.replace(old, new, 1), encoding="utf-8")
        module = _load_generator_from(scratch_gen, f"gen_disabled_{disable}")
        out = self.scratch / f"out-{disable}.yml"
        out.write_bytes(b"PRE-EXISTING\n")  # a proof refusal must leave these bytes
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as taken:
                module.main(["--source", str(self.source_copy(text)), "--out", str(out)])
        self.assertEqual(taken.exception.code, 2)
        self.assertEqual(out.read_bytes(), b"PRE-EXISTING\n",
                         "a proof refusal writes nothing: --out keeps its bytes")
        return err.getvalue(), out

    def test_defaults_rule_disabled(self):
        stderr, _ = self.proof_refusal("defaults", _real_text())
        self.assertIn("did not produce the document they must", stderr, stderr)
        self.assertIn("$.defaults.run", stderr, stderr)
        self.assertIn("`working-directory`", stderr, stderr)
        self.assertIn("must be extended", stderr, stderr)

    def test_setup_uv_rule_disabled(self):
        stderr, _ = self.proof_refusal("setup-uv", _real_text())
        self.assertIn("did not produce the document they must", stderr, stderr)
        self.assertIn("$.jobs.static.steps[1].with", stderr, stderr)
        self.assertIn("`working-directory`", stderr, stderr)

    def test_prefix_rule_disabled(self):
        stderr, _ = self.proof_refusal("prefix", _real_text())
        self.assertIn("did not produce the document they must", stderr, stderr)
        self.assertIn(".jobs.static.steps[2].with.node-version-file", stderr, stderr)

    def test_proof_parse_failure_branch(self):
        # NY2-C1-3: the rules' edit can land so that the generated text does
        # not parse at all; the proof's own half of the deal is to refuse,
        # with the message naming the shape, and --out keeps its bytes.
        out = self.scratch / "proof-parse.yml"
        out.write_bytes(b"PRE-EXISTING\n")
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as taken:
                GEN.main(["--source", str(self.source_copy(_defaults_run_flow())),
                          "--out", str(out)])
        self.assertEqual(taken.exception.code, 2)
        self.assertIn("does not parse", err.getvalue(), err.getvalue())
        self.assertEqual(out.read_bytes(), b"PRE-EXISTING\n",
                         "a proof parse failure writes nothing: --out keeps its bytes")


if __name__ == "__main__":
    unittest.main(verbosity=2)
