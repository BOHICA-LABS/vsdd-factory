"""`release.yml` held to the tree (plan release-tools.md 3.3, the wf tests):
the rules G1 to G7 of the ci lint over every job but the reusable call, the
job graph of 3.3, and the lines the release waits on. The file is text until
cutover step X5 (RP 6.4): its first run on GitHub's runners is the user's."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import yaml

NEXT = Path(__file__).resolve().parents[2]
RY = NEXT / ".github" / "workflows" / "release.yml"

_spec = importlib.util.spec_from_file_location(
    "vsdd_ci_workflow_rt", NEXT / "tests" / "lint" / "test_ci_workflow.py"
)
CI = importlib.util.module_from_spec(_spec)
assert _spec is not None and _spec.loader is not None
_spec.loader.exec_module(CI)


def load_release() -> dict:
    """`release.yml`, parsed, PyYAML's ``True`` back as ``on``."""
    import yaml

    doc = yaml.safe_load(RY.read_text(encoding="utf-8"))
    assert isinstance(doc, dict), "release.yml is not a mapping"
    if True in doc and "on" not in doc:
        doc["on"] = doc.pop(True)
    return doc


#: The reusable call is a job of `uses:` and no steps: G1 to G7 do not hold
#' it (the called workflow's own jobs carry them), so `wf::general` reads
#: "G1 to G7 without `e2e`".
CALL_JOBS = ("e2e",)


def general_problems_without_the_call(doc: dict) -> list[str]:
    return [
        problem
        for problem in CI.general_problems(doc)
        if not any(f"job {name}" in problem for name in CALL_JOBS)
    ]


def test_general():
    doc = load_release()
    problems = general_problems_without_the_call(doc)
    assert problems == [], "\n".join(problems)


def test_triggers_and_concurrency():
    doc = load_release()
    on = doc["on"]
    assert set(on["push"]["branches"]) == {"main", "develop"}
    inputs = on["workflow_dispatch"]["inputs"]
    assert inputs["skip_e2e"]["type"] == "boolean"
    assert inputs["skip_e2e"]["default"] is False
    assert doc["permissions"] == {"contents": "read"}
    assert doc["concurrency"]["group"] == "release"
    assert doc["concurrency"]["cancel-in-progress"] is False, "a release is never cancelled"


def job(doc: dict, name: str) -> dict:
    return doc["jobs"][name]


def test_graph():
    doc = load_release()
    jobs = doc["jobs"]
    assert set(jobs) == {"check", "verify", "e2e", "tested", "untested", "tag", "release",
                         "marketplace"}
    assert "mode" in job(doc, "check")["outputs"]
    # The tags are why check's checkout is deep: the shallow clone holds no
    # refs/tags (RP 6.2 fact 2, WR-release-tools-20).
    checkouts = [step for step in job(doc, "check")["steps"]
                 if str(step.get("uses", "")).startswith("actions/checkout@")]
    assert checkouts[0]["with"]["fetch-depth"] == 0
    # The `full` gate and the `e2e` gate are the same gate on both consumers.
    assert job(doc, "verify")["if"] == "needs.check.outputs.mode == 'full'"
    assert job(doc, "e2e")["if"] == "needs.check.outputs.mode == 'full' && !inputs.skip_e2e"
    assert job(doc, "tested")["needs"] == ["check", "e2e"]
    assert job(doc, "tested")["if"] == "needs.check.outputs.mode == 'full' && !inputs.skip_e2e"
    assert job(doc, "untested")["if"] == "needs.check.outputs.mode == 'full' && inputs.skip_e2e"
    # tag: OK && F && ok(verify) && (ok(tested) || ok(untested)), in steps' words.
    tag_if = job(doc, "tag")["if"]
    assert "!cancelled()" in tag_if and "!failure()" in tag_if
    assert "needs.verify.result == 'success'" in tag_if
    assert "needs.tested.result == 'success'" in tag_if
    assert "needs.untested.result == 'success'" in tag_if
    assert "needs.check.outputs.mode == 'full'" in tag_if
    assert job(doc, "tag")["needs"] == ["check", "verify", "tested", "untested"]
    # release: OK && (ok(tag) || mode == 'finish').
    release_if = job(doc, "release")["if"]
    assert "needs.tag.result == 'success'" in release_if
    assert "needs.check.outputs.mode == 'finish'" in release_if
    assert job(doc, "release")["needs"] == ["check", "tag"]
    # marketplace: not cancelled, and the release made.
    assert job(doc, "marketplace")["if"] == "!cancelled() && needs.release.result == 'success'"
    assert job(doc, "release")["permissions"] == {"contents": "write"}
    assert job(doc, "tag")["permissions"] == {"contents": "write"}


def test_verify_is_statics_setup_and_carries_the_notes_step():
    doc = load_release()
    steps = job(doc, "verify")["steps"]
    uses = [str(step.get("uses", "")) for step in steps]
    assert any(use.startswith("astral-sh/setup-uv@") for use in uses), "the pinned setup-uv"
    assert any(use.startswith("actions/setup-node@") for use in uses)
    node = next(step for step in steps if str(step.get("uses", "")).startswith("actions/setup-node@"))
    assert node["with"]["node-version-file"] == ".nvmrc"
    runs = [str(step.get("run", "")) for step in steps if "run" in step]
    assert any("uv sync --frozen" in line for line in runs)
    # The notes step, before the whole check (RP 3.4 item 5): a version with
    # no section stops before the tag.
    notes_at = next(index for index, line in enumerate(runs) if "release.py notes --out" in line)
    check_at = next(index for index, line in enumerate(runs) if line.endswith("tools/check.py"))
    assert notes_at < check_at, "the notes step runs before the check"


def test_call():
    e2e = job(load_release(), "e2e")
    assert e2e["uses"] == "./.github/workflows/e2e.yml"
    assert "with" not in e2e, "the called workflow takes no input"
    assert e2e["secrets"] == {"ANTHROPIC_API_KEY": "${{ secrets.ANTHROPIC_API_KEY }}"}
    # What it calls declares the secret: the workflow_call block of e2e.yml.
    called = yaml.safe_load((NEXT / ".github" / "workflows" / "e2e.yml").read_text(encoding="utf-8"))
    if True in called and "on" not in called:
        called["on"] = called.pop(True)
    assert called["on"]["workflow_call"]["secrets"]["ANTHROPIC_API_KEY"]["required"] is True


def test_tested_installs_nothing_but_uv():
    steps = job(load_release(), "tested")["steps"]
    runs = "\n".join(str(step.get("run", "")) for step in steps if "run" in step)
    uses = [str(step.get("uses", "")) for step in steps]
    assert not any("install.sh" in run for run in runs), "no Claude Code is installed here"
    assert not any(use.startswith("actions/setup-node@") for use in uses), "no Node"
    download = next(step for step in steps if str(step.get("uses", "")).startswith("actions/download-artifact@"))
    assert download["with"]["pattern"] == "e2e-*"
    assert download["with"]["path"] == "e2e-artifacts"
    assert any(
        "tests/e2e/origin/run.py tested --artifacts e2e-artifacts" in str(step.get("run", ""))
        for step in steps
    )


def test_untested_summaries_the_skip():
    steps = job(load_release(), "untested")["steps"]
    runs = "\n".join(str(step.get("run", "")) for step in steps if "run" in step)
    assert "skip_e2e: a person skipped the end-to-end run;" in runs
    assert "the Claude Code version this release was tested through was not checked." in runs
    assert "$GITHUB_STEP_SUMMARY" in runs


def test_tag_sets_the_identity_before_it_tags():
    steps = job(load_release(), "tag")["steps"]
    runs = [str(step.get("run", "")) for step in steps if "run" in step]
    tag_at = next(index for index, line in enumerate(runs) if "claude plugin tag" in line)
    block = runs[tag_at]
    name_at = block.index('git config user.name "github-actions[bot]"')
    mail_at = block.index('git config user.email "41898282+github-actions[bot]@users.noreply.github.com"')
    assert name_at < block.index("claude plugin tag")
    assert mail_at < block.index("claude plugin tag")
    installer = next(step for step in steps if "install.sh" in str(step.get("run", "")))
    assert "bash -s latest" in str(installer["run"]), "the release's run installs the newest"


def test_no_force_and_no_delete():
    text = RY.read_text(encoding="utf-8")
    assert "--force" not in text
    assert "tag -d" not in text and "push --delete" not in text
    assert "claude plugin tag plugins/vsdd-factory --push" in text


def test_pin():
    steps = job(load_release(), "marketplace")["steps"]
    runs = "\n".join(str(step.get("run", "")) for step in steps if "run" in step)
    text = RY.read_text(encoding="utf-8")
    # The two warning lines, by hand command, when the secret is empty.
    assert text.count("::warning::") == 2
    command = "python3 tools/catalog-pin.py --name vsdd-factory --tag \"$TAG\" --audience public --write"
    assert command in runs
    # The warning's by-hand command is the step's command, word for word
    # (WR-release-tools-20): the remedy is exactly what the job would run.
    # The echo line carries the shell's escaped quotes around $TAG; the
    # command's words stand after they are unescaped.
    warning_line = next(
        line for line in text.splitlines() if "Move the pin by hand" in line
    )
    assert command in warning_line.replace("\\", ""), warning_line
    # The open pin's pull request is asked of the remote, never of the local
    # checkout of claude-mp's main, made at depth 1 (WR-release-tools-6).
    assert 'git ls-remote --exit-code --heads origin "$branch"' in runs
    assert "rev-parse" not in runs
    assert "BOHICA-LABS/claude-mp" in text
    assert "pin-vsdd-factory-$TAG" in runs
    assert "gh pr create -R BOHICA-LABS/claude-mp" in runs
    checkout = next(step for step in steps if str(step.get("with", {}).get("repository", "")))
    assert checkout["with"]["repository"] == "BOHICA-LABS/claude-mp"
    assert checkout["with"]["ref"] == "main"
    assert checkout["with"]["token"] == "${{ secrets.CLAUDE_MP_PAT }}"


def test_secrets():
    text = RY.read_text(encoding="utf-8")
    import re

    named = set(re.findall(r"secrets\.([A-Z_]+)", text))
    assert named == {"ANTHROPIC_API_KEY", "CLAUDE_MP_PAT"}, named
